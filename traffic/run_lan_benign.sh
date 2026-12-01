#!/usr/bin/env bash
# Benign traffic generator for LAN workstations (run on VM6; can also test from VM4).
# Generates:
#   1) Normal web browsing to INetSim (VM1_IP:80/443)
#   2) Legitimate DNS queries via internal resolver VM4 (including FP1 long CDN/SPF/DKIM domains)
#   3) Intra-LAN SMB/MySQL normal access + periodic large backup to VM4 (FP2 control for UC3)
#   4) Fixed-interval update check to VM1_UPDATE_IP (10.0.0.11) (FP3 control for UC4)
#
# Usage:
#   bash traffic/run_lan_benign.sh [--mode all|once|loop|fp-dns|fp-backup|fp-cron] [--cycles N] [--interval SEC]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
# shellcheck source=../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

MODE="once"
CYCLES=1
INTERVAL=60

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) MODE="${2:-once}"; shift 2 ;;
    --cycles) CYCLES="${2:-1}"; shift 2 ;;
    --interval) INTERVAL="${2:-60}"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--mode all|once|loop|fp-dns|fp-backup|fp-cron] [--cycles N] [--interval SEC]"
      exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

UA_BROWSER="Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
DOMAINS_FILE="$SCRIPT_DIR/domains_benign.txt"

do_web_browse() {
  local paths=("/" "/index.html" "/about.html" "/assets/app.css" "/images/logo.png")
  local p
  for p in "${paths[@]}"; do
    curl -s -k -m 5 -A "$UA_BROWSER" "http://${VM1_IP}${p}" >/dev/null || true
    curl -s -k -m 5 -A "$UA_BROWSER" "https://${VM1_IP}${p}" >/dev/null || true
    sleep 1
  done
  log "[LAN benign] web browse -> INetSim (${VM1_IP}) done"
}

do_dns_queries() {
  local line qtype domain
  while IFS= read -r line; do
    [[ -z "$line" || "$line" == \#* ]] && continue
    read -r qtype domain <<< "$line"
    dig +time=2 +tries=1 @"$VM4_RESOLVER_IP" "$domain" "$qtype" >/dev/null 2>&1 || true
    sleep 0.3
  done < "$DOMAINS_FILE"
  log "[LAN benign] DNS + FP1 long-domain queries -> resolver ${VM4_RESOLVER_IP} done"
}

do_fp_backup() {
  # FP2 control (UC3): periodic large intra-LAN backup transfer VM6 -> VM4 Samba share
  local tmp_backup
  tmp_backup="$(mktemp /tmp/benign-backup-XXXXXX.bin)"
  trap 'rm -f "$tmp_backup"' RETURN
  # 8 MB deterministic/zero-padded archive to exercise volume baseline without touching external C2/Exfil
  dd if=/dev/zero of="$tmp_backup" bs=1M count=8 status=none
  if command -v smbclient >/dev/null 2>&1; then
    smbclient "//${VM4_IP}/public" -N -c "put $tmp_backup nightly-backup.bin" >/dev/null 2>&1 || true
    log "[LAN FP2] SMB backup (8MB) -> //${VM4_IP}/public done"
  else
    # Fallback TCP transfer if smbclient is unavailable
    timeout 5 bash -c "cat '$tmp_backup' >/dev/tcp/${VM4_IP}/445" 2>/dev/null || true
    log "[LAN FP2] fallback transfer -> ${VM4_IP}:445 done"
  fi
}

do_fp_cron_update() {
  # FP3 control (UC4): fixed-period update check to benign update alias VM1_UPDATE_IP (10.0.0.11)
  curl -s -k -m 5 -A "Debian APT-HTTP/1.3 (2.7.14)" "http://${VM1_UPDATE_IP}/ubuntu/dists/jammy/Release" >/dev/null || true
  curl -s -k -m 5 -A "Debian APT-HTTP/1.3 (2.7.14)" "https://${VM1_UPDATE_IP}/ubuntu/dists/jammy/InRelease" >/dev/null || true
  log "[LAN FP3] cron update check -> ${VM1_UPDATE_IP} done"
}

run_cycle() {
  case "$MODE" in
    fp-dns) do_dns_queries ;;
    fp-backup) do_fp_backup ;;
    fp-cron) do_fp_cron_update ;;
    once|loop|all)
      do_dns_queries
      do_web_browse
      do_fp_cron_update
      do_fp_backup
      ;;
    *) die "Invalid mode: $MODE" ;;
  esac
}

if [[ "$MODE" == "loop" ]]; then
  i=1
  while [[ "$CYCLES" -eq 0 || "$i" -le "$CYCLES" ]]; do
    log "=== LAN benign cycle $i ==="
    run_cycle
    i=$((i + 1))
    [[ "$CYCLES" -eq 0 || "$i" -le "$CYCLES" ]] && sleep "$INTERVAL"
  done
else
  for ((i = 1; i <= CYCLES; i++)); do
    log "=== LAN benign cycle $i/$CYCLES ($MODE) ==="
    run_cycle
    [[ "$i" -lt "$CYCLES" ]] && sleep "$INTERVAL"
  done
fi
