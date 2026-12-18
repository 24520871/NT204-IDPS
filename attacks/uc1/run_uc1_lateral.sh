#!/usr/bin/env bash
# Attack script: UC1 - Lateral Movement & Internal Recon. Tool that: nmap (SYN scan).
# Modes:
#   dmz (default, chay tren VM3 10.0.1.10): DMZ -> LAN cong cam (22,445,80,6379,8080)
#       + DMZ -> VM6 recon + DMZ -> VM1_C2_IP egress trai ma tran 3.2.
#       Trigger CA HAI: UC1 - DMZ Matrix 3.2 Violation & UC1 - Internal Recon and New Baseline Pair.
#   lan (chay tren VM6 10.0.2.21): recon noi bo VM4 (10.0.2.10) cac cong ngoai baseline_pairs.csv.
#
# Usage:
#   bash attacks/uc1/run_uc1_lateral.sh [--mode dmz|lan] [--gt-file PATH]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# shellcheck source=../../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

MODE="dmz"
GT_FILE="${GROUND_TRUTH_LOG:-/tmp/idps_ground_truth.jsonl}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) MODE="${2:-dmz}"; shift 2 ;;
    --gt-file) GT_FILE="${2:-$GT_FILE}"; shift 2 ;;
    -h|--help) echo "Usage: $0 [--mode dmz|lan] [--gt-file PATH]"; exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

require_tool nmap "apt install nmap"
[[ $EUID -eq 0 ]] && NMAP_FLAG="-sS" || { log "CANH BAO: -sS can root, chuyen sang -sT"; NMAP_FLAG="-sT"; }

# recon TARGET "PORTS" : nmap toi mot dich voi danh sach cong cam
recon() {
  local target="$1" ports="$2"
  log "  nmap $NMAP_FLAG -p $ports $target"
  nmap -Pn "$NMAP_FLAG" -T4 --max-retries 1 -p "$ports" "$target" || true
}

EPISODE_ID="ep-uc1-lateral-${MODE}-$(date -u +%Y%m%dT%H%M%SZ)-$$"
START_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

case "$MODE" in
  dmz)
    SRC_HOST="$VM3_IP"
    DEST_HOST="$VM4_IP"
    log "[UC1 DMZ->LAN] episode=$EPISODE_ID src=$SRC_HOST -> LAN ($VM4_IP, $VM6_IP) + C2 ($VM1_C2_IP)"
    # DMZ -> LAN: ma tran 3.2 chi cho 3306 toi VM4
    recon "$VM4_IP" "21,22,23,80,135,139,445,5432,6379,8080"
    # DMZ -> may tram LAN
    recon "$VM6_IP" "22,445,3389"
    # DMZ -> EXT C2 IP: ma tran chi cho VM1_UPDATE_IP:80/443
    recon "$VM1_C2_IP" "80,443,4444"
    ;;
  lan)
    SRC_HOST="$VM6_IP"
    DEST_HOST="$VM4_IP"
    log "[UC1 Intra-LAN] episode=$EPISODE_ID src=$SRC_HOST -> $DEST_HOST cong ngoai baseline"
    recon "$VM4_IP" "21,22,23,80,135,139,1433,5432,6379,8080"
    ;;
  *) die "Invalid mode: $MODE (use dmz or lan)" ;;
esac

END_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '{"episode_id":"%s","uc":"uc1","start_time":"%s","end_time":"%s","src_host":"%s","dest_host":"%s","action":"uc1_lateral_recon_%s_nmap"}\n' \
  "$EPISODE_ID" "$START_TIME" "$END_TIME" "$SRC_HOST" "$DEST_HOST" "$MODE" >> "$GT_FILE"
log "[UC1] done; ground_truth appended to $GT_FILE"
