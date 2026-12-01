#!/usr/bin/env bash
# Benign traffic generator from EXT (run on VM1 Kali).
# Simulates legitimate external visitors browsing VM3 DMZ Web Server (10.0.1.10)
# with normal browser User-Agents and normal request rates (no scanner UAs, no exploit payloads).
#
# Usage:
#   bash traffic/run_ext_benign.sh [--cycles N] [--interval SEC]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
# shellcheck source=../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

CYCLES=3
INTERVAL=15

while [[ $# -gt 0 ]]; do
  case "$1" in
    --cycles) CYCLES="${2:-3}"; shift 2 ;;
    --interval) INTERVAL="${2:-15}"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--cycles N] [--interval SEC]"
      exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done

UA_LIST=(
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
  "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
)
PATHS=("/" "/dvwa/login.php" "/dvwa/about.php" "/dvwa/instructions.php")

for ((i = 1; i <= CYCLES; i++)); do
  ua="${UA_LIST[$((i % ${#UA_LIST[@]}))]}"
  for p in "${PATHS[@]}"; do
    curl -s -m 5 -A "$ua" "http://${VM3_IP}${p}" >/dev/null || true
    sleep 1
  done
  log "[EXT benign] cycle $i/$CYCLES -> http://${VM3_IP} done"
  [[ "$i" -lt "$CYCLES" ]] && sleep "$INTERVAL"
done
