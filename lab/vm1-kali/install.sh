#!/usr/bin/env bash
# VM1 Kali – chay MOT LAN.
#   sudo bash lab/vm1-kali/install.sh packages    # giai doan A (can Internet)
#   sudo bash lab/vm1-kali/install.sh configure   # giai doan B (offline)
# Luu y: cac buoc INetSim chua duoc kiem chung tren may that.
MODE="${1:-all}"
source "$(dirname "$0")/../common.sh"
require_root
set -a; load_env; set +a

if want packages; then
  log "[packages]"
  apt-get update
  apt_install inetsim chrony dnsutils openssh-server iodine
fi

if want configure; then
  chrony_client "$VM2_EXT_IP"

  log "[inetsim] DNS + HTTP + HTTPS, bind moi dia chi (alias .11/.12/.13 deu tra loi)"
  conf=/etc/inetsim/inetsim.conf
  [[ -f "$conf.orig" ]] || cp "$conf" "$conf.orig"
  sed -i '/^# --- lab-managed ---/,$d' "$conf"
  sed -i -E 's/^(start_service|service_bind_address|dns_bind_port|dns_default_ip|dns_default_domainname)/#\1/' "$conf"
  cat >> "$conf" <<EOF
# --- lab-managed ---
start_service dns
start_service http
start_service https
service_bind_address 0.0.0.0
dns_bind_port 53
dns_default_ip ${VM1_IP}
dns_default_domainname lab.test
EOF
  if ss -lunp 2>/dev/null | grep -q ':53 '; then
    log "CANH BAO: cong 53 dang bi dich vu khac dung (vd systemd-resolved); INetSim co the khong khoi dong"
  fi
  systemctl enable --now inetsim || log "CANH BAO: khong bat duoc service inetsim, kiem tra: journalctl -u inetsim"

  log "[iodined] server DNS tunnel cho ${TUN_DOMAIN} tren cong ${TUN_SERVER_PORT} (UC2)"
  # Khong dung 53 vi INetSim da nghe 0.0.0.0:53; VM4 dnsmasq se forward zone tunnel toi cong nay.
  install -d -m 0750 /etc/iodine
  printf '%s' "$TUN_PASSWORD" > /etc/iodine/password
  chmod 0600 /etc/iodine/password
  cat > /etc/systemd/system/iodined-lab.service <<EOF
[Unit]
Description=iodined DNS tunnel server (NT204 lab, UC2)
After=network-online.target

[Service]
# -f: foreground; -c: bo kiem tra IP client; -p: cong nghe; subnet tunnel ${TUN_NET}
ExecStart=/usr/sbin/iodined -f -c -p ${TUN_SERVER_PORT} -P ${TUN_PASSWORD} ${TUN_NET} ${TUN_DOMAIN}
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable --now iodined-lab || log "CANH BAO: iodined chua chay (can iodine >= 0.7 ho tro -p; kiem tra: journalctl -u iodined-lab)"

  # Ghi chu: dnscat2 (tuy chon) cai tu https://github.com/iagox86/dnscat2, chay server:
  #   ruby dnscat2.rb --dns "domain=${TUN_DOMAIN},host=0.0.0.0,port=${TUN_SERVER_PORT}" --no-cache
  # INetSim HTTP tren .11/.12/.13 da nhan exfil (UC3) va beacon (UC4); khong can C2 rieng.
fi
