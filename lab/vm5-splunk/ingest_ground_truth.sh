#!/usr/bin/env bash
# VM5 – dua file ground truth cua cac script tan cong vao Splunk (index ground_truth).
# Cac VM tan cong (VM1/VM3/VM6) ghi vao $GROUND_TRUTH_LOG (mac dinh /tmp/idps_ground_truth.jsonl).
# VM1 o ext-net khong toi duoc VM5: chep file qua may host (shared folder/scp), roi chay tren VM5:
#   sudo bash lab/vm5-splunk/ingest_ground_truth.sh <ten-may-nguon> <file.jsonl> [...]
# Vi du: sudo bash lab/vm5-splunk/ingest_ground_truth.sh vm1 /tmp/vm1_gt.jsonl
# App idps_lab (inputs.conf) theo doi /opt/idps/ground_truth; file duoc dat ten <may>-<thoi gian>-<ten goc>
# de khong trung CRC voi file da doc. Chi dung cho file moi (khong chay lai file da nap).
set -euo pipefail
source "$(dirname "$0")/../common.sh"
require_root
load_env

DEST=/opt/idps/ground_truth
HOST_LABEL="${1:-}"; shift || true
[[ -n "$HOST_LABEL" && $# -ge 1 ]] || die "Cach dung: $0 <ten-may-nguon> <file.jsonl> [...]"
[[ "$HOST_LABEL" =~ ^[A-Za-z0-9_-]+$ ]] || die "ten-may-nguon chi gom chu/so/_/-"

runas="$(stat -c %U "$SPLUNK_HOME")"
install -d -m 0755 -o "$runas" "$DEST"
for f in "$@"; do
  [[ -s "$f" ]] || die "File rong hoac khong ton tai: $f"
  # moi dong phai la JSON hop le co episode_id, uc, start_time (theo contract)
  python3 - "$f" <<'PYEOF'
import json, sys
for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    if not line.strip():
        continue
    r = json.loads(line)
    missing = {"episode_id", "uc", "start_time", "end_time", "src_host", "dest_host", "action"} - set(r)
    if missing:
        sys.exit("%s dong %d thieu truong: %s" % (sys.argv[1], n, ",".join(sorted(missing))))
PYEOF
  out="$DEST/${HOST_LABEL}-$(date -u +%Y%m%dT%H%M%SZ)-$(basename "$f")"
  install -m 0644 -o "$runas" "$f" "$out"
  log "da dua $f -> $out"
done
log "Kiem tra: index=ground_truth | table _time episode_id uc src_host dest_host action"
