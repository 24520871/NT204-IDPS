#!/usr/bin/env bash
# Attack script: Basic - Port Scan (chay tren VM1 Kali: 10.0.0.10 -> VM3 DMZ: 10.0.1.10)
# Tool that: nmap (SYN scan). Trigger: detections/basic-attack-rules/port-scan.spl
# Ghi ground_truth JSONL theo docs/integration-contract.md.
#
# Usage:
#   bash attacks/basic/run_port_scan.sh [--target IP] [--ports N] [--scan syn|connect] [--gt-file PATH]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# shellcheck source=../../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

TARGET="$VM3_IP"
PORT_COUNT=30
SCAN="syn"
GT_FILE="${GROUND_TRUTH_LOG:-/tmp/idps_ground_truth.jsonl}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="${2:-$VM3_IP}"; shift 2 ;;
    --ports) PORT_COUNT="${2:-30}"; shift 2 ;;
    --scan) SCAN="${2:-syn}"; shift 2 ;;
    --gt-file) GT_FILE="${2:-$GT_FILE}"; shift 2 ;;
    -h|--help) echo "Usage: $0 [--target IP] [--ports N] [--scan syn|connect] [--gt-file PATH]"; exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

require_tool nmap "apt install nmap"

# SYN scan (-sS) can root; khong co root thi dung connect scan (-sT)
case "$SCAN" in
  syn)     [[ $EUID -eq 0 ]] || { log "CANH BAO: -sS can root, chuyen sang -sT"; SCAN=connect; } ;;
  connect) ;;
  *) die "scan phai la syn hoac connect" ;;
esac
[[ "$SCAN" == syn ]] && NMAP_FLAG="-sS" || NMAP_FLAG="-sT"

PORTS="1-${PORT_COUNT},21,22,23,25,80,443,445,3306,8080"
EPISODE_ID="ep-basic-portscan-$(date -u +%Y%m%dT%H%M%SZ)-$$"
START_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
log "[Basic Port Scan] episode=$EPISODE_ID src=$VM1_IP target=$TARGET nmap $NMAP_FLAG ports=$PORTS"

# -Pn: bo qua host discovery; -T4: nhanh; --max-retries 1: it gui lai
nmap -Pn "$NMAP_FLAG" -T4 --max-retries 1 -p "$PORTS" "$TARGET" || true

END_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '{"episode_id":"%s","uc":"basic","start_time":"%s","end_time":"%s","src_host":"%s","dest_host":"%s","action":"tcp_port_scan_%s_ports_nmap_%s"}\n' \
  "$EPISODE_ID" "$START_TIME" "$END_TIME" "$VM1_IP" "$TARGET" "$PORT_COUNT" "$SCAN" >> "$GT_FILE"
log "[Basic Port Scan] done; ground_truth appended to $GT_FILE"
