#!/usr/bin/env bash
# Attack script: Basic - Port Scan (run on VM1 Kali: 10.0.0.10 -> VM3 DMZ: 10.0.1.10)
# Triggers: detections/basic-attack-rules/port-scan.spl
# Logs ground_truth JSONL per docs/integration-contract.md.
#
# Usage:
#   bash attacks/basic/run_port_scan.sh [--target IP] [--ports N] [--gt-file PATH]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# shellcheck source=../../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

TARGET="$VM3_IP"
PORT_COUNT=30
GT_FILE="${GROUND_TRUTH_LOG:-/tmp/idps_ground_truth.jsonl}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="${2:-$VM3_IP}"; shift 2 ;;
    --ports) PORT_COUNT="${2:-30}"; shift 2 ;;
    --gt-file) GT_FILE="${2:-$GT_FILE}"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--target IP] [--ports N] [--gt-file PATH]"
      exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

EPISODE_ID="ep-basic-portscan-$(date -u +%Y%m%dT%H%M%SZ)-$$"
START_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
log "[Basic Port Scan] episode=$EPISODE_ID src=$VM1_IP target=$TARGET ports=$PORT_COUNT"

if command -v nmap >/dev/null 2>&1; then
  nmap -Pn -sT -T4 --max-retries 1 -p "1-${PORT_COUNT},21,22,23,25,80,443,445,3306,8080" "$TARGET" >/dev/null 2>&1 || true
else
  for ((p = 20; p < 20 + PORT_COUNT; p++)); do
    timeout 0.5 bash -c "exec 3<>/dev/tcp/${TARGET}/${p}" 2>/dev/null || true
  done
fi

END_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '{"episode_id":"%s","uc":"basic","start_time":"%s","end_time":"%s","src_host":"%s","dest_host":"%s","action":"tcp_port_scan_%s_ports"}\n' \
  "$EPISODE_ID" "$START_TIME" "$END_TIME" "$VM1_IP" "$TARGET" "$PORT_COUNT" >> "$GT_FILE"
log "[Basic Port Scan] done; ground_truth appended to $GT_FILE"
