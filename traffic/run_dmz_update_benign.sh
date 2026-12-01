#!/usr/bin/env bash
# Benign cron update traffic from DMZ Web Server (run on VM3).
# Allowed by Matrix 3.2: DMZ (10.0.1.10) -> VM1_UPDATE_IP (10.0.0.11) TCP 80/443.
# Serves as FP3 control (UC4 beaconing) and baseline traffic for DMZ egress.
#
# Usage:
#   bash traffic/run_dmz_update_benign.sh [--cycles N] [--interval SEC]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
# shellcheck source=../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

CYCLES=5
INTERVAL=60

while [[ $# -gt 0 ]]; do
  case "$1" in
    --cycles) CYCLES="${2:-5}"; shift 2 ;;
    --interval) INTERVAL="${2:-60}"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--cycles N] [--interval SEC]"
      exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

for ((i = 1; i <= CYCLES; i++)); do
  curl -s -k -m 5 -A "Debian APT-HTTP/1.3 (2.7.14)" "http://${VM1_UPDATE_IP}/ubuntu/dists/noble/Release" >/dev/null || true
  curl -s -k -m 5 -A "Debian APT-HTTP/1.3 (2.7.14)" "https://${VM1_UPDATE_IP}/ubuntu/dists/noble/InRelease" >/dev/null || true
  log "[DMZ FP3] update check $i/$CYCLES -> ${VM1_UPDATE_IP} done"
  [[ "$i" -lt "$CYCLES" ]] && sleep "$INTERVAL"
done
