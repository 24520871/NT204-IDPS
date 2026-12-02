#!/usr/bin/env bash
# VM2 – ap dung cau hinh tu repo (chay lai duoc nhieu lan, idempotent).
# Dung sau moi lan: git pull. Chay: sudo bash lab/vm2-firewall-zeek/apply.sh
source "$(dirname "$0")/../common.sh"
require_root
set -a; load_env; set +a
HERE="$(cd "$(dirname "$0")" && pwd)"

log "[nftables]"
VARS='${VM2_IF_EXT} ${VM2_IF_DMZ} ${VM2_IF_LAN} ${VM2_IF_MGMT} ${VM3_IP} ${VM4_IP} ${VM5_IP} ${VM1_UPDATE_IP} ${BLOCK_AGENT_PORT}'
command -v envsubst >/dev/null || die "Thieu envsubst (apt install gettext-base)"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
envsubst "$VARS" < "$HERE/nftables/ruleset.nft.tmpl" > "$tmp"
nft -c -f "$tmp"                      # kiem tra cu phap truoc khi nap
install -m 0644 "$tmp" /etc/nftables.conf
nft -f /etc/nftables.conf
systemctl enable nftables >/dev/null 2>&1 || true

log "[zeek]"
# TODO (S2): copy zeek/local.zeek, zeek/signatures/*.sig, zeek/intel/*.intel vao $ZEEK_HOME/share/zeek/site/
#   "$ZEEK_HOME/bin/zeekctl" deploy

log "[splunk forwarder]"
# TODO (S2): copy uf/inputs.conf, uf/outputs.conf vao $SPLUNK_UF_HOME/etc/system/local/ ; restart UF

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
