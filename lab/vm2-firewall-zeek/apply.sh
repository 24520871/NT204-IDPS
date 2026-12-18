#!/usr/bin/env bash
# VM2 – ap dung cau hinh tu repo (chay lai duoc nhieu lan, idempotent).
# Dung sau moi lan: git pull. Chay: sudo bash lab/vm2-firewall-zeek/apply.sh
source "$(dirname "$0")/../common.sh"
require_root
set -a; load_env; set +a
HERE="$(cd "$(dirname "$0")" && pwd)"

log "[nftables]"
VARS='${VM2_IF_EXT} ${VM2_IF_DMZ} ${VM2_IF_LAN} ${VM2_IF_MGMT} ${VM1_IP} ${VM3_IP} ${VM4_IP} ${VM5_IP} ${VM1_UPDATE_IP} ${BLOCK_AGENT_PORT} ${TUN_SERVER_PORT}'
command -v envsubst >/dev/null || die "Thieu envsubst (apt install gettext-base)"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
envsubst "$VARS" < "$HERE/nftables/ruleset.nft.tmpl" > "$tmp"
nft -c -f "$tmp"                      # kiem tra cu phap truoc khi nap
install -m 0644 "$tmp" /etc/nftables.conf
nft -f /etc/nftables.conf
systemctl enable nftables >/dev/null 2>&1 || true

log "[zeek]"
ZEEK_SITE="$ZEEK_HOME/share/zeek/site"
if [[ -x "$ZEEK_HOME/bin/zeekctl" ]]; then
  REPO_ZEEK="$REPO_ROOT/zeek"
  install -D -m 0644 "$HERE/zeek/local.zeek" "$ZEEK_SITE/local.zeek"
  install -D -m 0644 "$HERE/zeek/node.cfg" "$ZEEK_HOME/etc/node.cfg"
  install -D -m 0644 "$REPO_ZEEK/site-idps.zeek" "$ZEEK_SITE/site-idps.zeek"
  for f in "$REPO_ZEEK"/signatures/*.sig; do install -D -m 0644 "$f" "$ZEEK_SITE/signatures/$(basename "$f")"; done
  for f in "$REPO_ZEEK"/intel/*.intel; do install -D -m 0644 "$f" "$ZEEK_SITE/intel/$(basename "$f")"; done
  "$ZEEK_HOME/bin/zeekctl" check
  "$ZEEK_HOME/bin/zeekctl" deploy
else
  log "CANH BAO: khong thay $ZEEK_HOME/bin/zeekctl, bo qua cau hinh Zeek"
fi

log "[splunk forwarder]"
if [[ -x "$SPLUNK_UF_HOME/bin/splunk" ]]; then
  uf_user="$(stat -c %U "$SPLUNK_UF_HOME")"
  for f in inputs.conf outputs.conf; do
    install -D -m 0644 -o "$uf_user" "$HERE/uf/$f" "$SPLUNK_UF_HOME/etc/system/local/$f"
  done
  sudo -u "$uf_user" "$SPLUNK_UF_HOME/bin/splunk" restart
else
  log "CANH BAO: khong thay Splunk UF o $SPLUNK_UF_HOME, bo qua"
fi

log "[block-agent]"
BA_DIR=/etc/block-agent
id blockagent >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin blockagent
install -d -m 0750 -o root -g blockagent "$BA_DIR"
install -d -m 0755 -o blockagent -g blockagent /var/log/block-agent
install -D -m 0644 "$HERE/block-agent/agent.py" /opt/block-agent/agent.py
install -D -m 0644 "$HERE/block-agent/block-agent.service" /etc/systemd/system/block-agent.service
if [[ ! -s "$BLOCK_AGENT_TOKEN_FILE" ]]; then
  (umask 077; head -c 32 /dev/urandom | base64 | tr -d '\n=+/' > "$BLOCK_AGENT_TOKEN_FILE")
  log "da sinh token moi -> $BLOCK_AGENT_TOKEN_FILE (copy sang VM5: app idps_lab/local/block_agent.token)"
fi
chown root:blockagent "$BLOCK_AGENT_TOKEN_FILE"; chmod 0640 "$BLOCK_AGENT_TOKEN_FILE"
if [[ ! -s "$BA_DIR/cert.pem" ]]; then
  command -v openssl >/dev/null || die "Thieu openssl"
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=${VM2_MGMT_IP}" \
    -addext "subjectAltName=IP:${VM2_MGMT_IP}" -keyout "$BA_DIR/key.pem" -out "$BA_DIR/cert.pem" 2>/dev/null
  log "da sinh cert tu ky -> $BA_DIR/cert.pem (copy sang VM5: block_agent_ca.pem)"
fi
chown root:blockagent "$BA_DIR/key.pem" "$BA_DIR/cert.pem"; chmod 0640 "$BA_DIR/key.pem"; chmod 0644 "$BA_DIR/cert.pem"
# Allowlist: moi IP cua VM2, VM5, gateway, ca mgmt-net, admin bo sung
cat > "$BA_DIR/agent.env" <<ENVEOF
BLOCK_AGENT_BIND=${VM2_MGMT_IP}
BLOCK_AGENT_PORT=${BLOCK_AGENT_PORT}
BLOCK_AGENT_CLIENT_IP=${VM5_IP}
BLOCK_AGENT_TOKEN_FILE=${BLOCK_AGENT_TOKEN_FILE}
BLOCK_AGENT_CERT=$BA_DIR/cert.pem
BLOCK_AGENT_KEY=$BA_DIR/key.pem
BLOCK_AGENT_AUDIT_LOG=/var/log/block-agent/audit.jsonl
BLOCK_AGENT_ALLOWLIST=${VM2_EXT_IP},${VM2_DMZ_IP},${VM2_LAN_IP},${VM2_MGMT_IP},${VM5_IP},${MGMT_NET}${BLOCK_AGENT_ALLOWLIST_EXTRA:+,${BLOCK_AGENT_ALLOWLIST_EXTRA}}
ENVEOF
chown root:blockagent "$BA_DIR/agent.env"; chmod 0640 "$BA_DIR/agent.env"
systemctl daemon-reload
systemctl enable block-agent >/dev/null 2>&1 || true
systemctl restart block-agent

log "apply xong"
