#!/usr/bin/env bash
# Attack script: UC1 - Lateral Movement & Internal Recon
# Modes:
#   dmz (default, run on VM3 10.0.1.10): DMZ -> LAN prohibited ports (22, 445, 80, 6379, 8080)
#       + DMZ -> VM6 recon + unauthorized DMZ -> VM1_C2_IP egress.
#       Triggers BOTH UC1 - DMZ Matrix 3.2 Violation & UC1 - Internal Recon and New Baseline Pair.
#   lan (run on VM6 10.0.2.21): intra-LAN recon against VM4 (10.0.2.10) on ports outside baseline_pairs.csv.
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
    -h|--help)
      echo "Usage: $0 [--mode dmz|lan] [--gt-file PATH]"
      exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

probe_ports() {
  local target="$1"; shift
  local p
  for p in "$@"; do
    timeout 1 bash -c "exec 3<>/dev/tcp/${target}/${p}" 2>/dev/null || true
  done
}

EPISODE_ID="ep-uc1-lateral-${MODE}-$(date -u +%Y%m%dT%H%M%SZ)-$$"
START_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

case "$MODE" in
  dmz)
    SRC_HOST="$VM3_IP"
    DEST_HOST="$VM4_IP"
    log "[UC1 DMZ->LAN] episode=$EPISODE_ID src=$SRC_HOST -> LAN ($VM4_IP, $VM6_IP) + C2 ($VM1_C2_IP)"
    # Forbidden DMZ -> LAN ports (Matrix 3.2 allows ONLY 3306 to VM4_IP)
    probe_ports "$VM4_IP" 21 22 23 80 135 139 445 5432 6379 8080
    # Forbidden DMZ -> LAN workstation
    probe_ports "$VM6_IP" 22 445 3389
    # Forbidden DMZ -> EXT C2 IP (Matrix 3.2 allows ONLY VM1_UPDATE_IP:80/443)
    probe_ports "$VM1_C2_IP" 80 443 4444
    ;;
  lan)
    SRC_HOST="$VM6_IP"
    DEST_HOST="$VM4_IP"
    log "[UC1 Intra-LAN] episode=$EPISODE_ID src=$SRC_HOST -> $DEST_HOST non-baseline ports"
    probe_ports "$VM4_IP" 21 22 23 80 135 139 1433 5432 6379 8080
    ;;
  *)
    die "Invalid mode: $MODE (use dmz or lan)"
    ;;
esac

END_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '{"episode_id":"%s","uc":"uc1","start_time":"%s","end_time":"%s","src_host":"%s","dest_host":"%s","action":"uc1_lateral_recon_%s"}\n' \
  "$EPISODE_ID" "$START_TIME" "$END_TIME" "$SRC_HOST" "$DEST_HOST" "$MODE" >> "$GT_FILE"
log "[UC1] done; ground_truth appended to $GT_FILE"
