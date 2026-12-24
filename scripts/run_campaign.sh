#!/usr/bin/env bash
# Chay chien dich S7/S8 theo lich chung. Chay CUNG lenh (cung --start) tren VM1, VM3, VM6;
# moi may tu cho toi gio cua minh. Dong ho cac VM phai dong bo (chrony ve VM2).
#
#   bash scripts/run_campaign.sh --role vm1|vm3|vm6 --start "YYYY-MM-DD HH:MM" --phase PHASE [--uc5-rounds N] [--dry-run]
#
# --start la gio UTC (= gio Viet Nam - 7), nen chon phut 00/15/30/45.
# PHASE:
#   smoke    1 vong moi UC + 1 chuoi UC5, de kiem tra rule                     ~20 phut
#   s7       5 vong Basic + UC1-UC4, moi vong 40 phut, xen traffic lanh tinh   ~3 gio 20
#   evasion  3 vong bien the ne tranh, moi vong 60 phut                        ~3 gio
#   benign   chi traffic lanh tinh (mau am cho FPR)                            ~1 gio 50
#   uc5      5 chuoi UC5, cach 130 phut                                        ~9 gio
#   main     s7 + evasion + benign                                             ~8 gio 10
#   all      main + uc5 (bat dau phut 510)                                     ~17 gio 20
# Truoc khi chay (tru khi do phan chan): tren VM2 `sudo systemctl stop block-agent`, xem docs/run-guide-s7-s8.md.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../lab/common.sh
source "$REPO_ROOT/lab/common.sh"
load_env

ROLE=""
START=""
PHASE=""
UC5_ROUNDS=5
DRY_RUN=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --role) ROLE="${2:-}"; shift 2 ;;
    --start) START="${2:-}"; shift 2 ;;
    --phase) PHASE="${2:-}"; shift 2 ;;
    --uc5-rounds) UC5_ROUNDS="${2:-5}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) die "Unknown argument: $1" ;;
  esac
done
[[ "$ROLE" =~ ^vm[136]$ ]] || die "Can --role vm1|vm3|vm6"
[[ "$UC5_ROUNDS" =~ ^[1-9][0-9]?$ ]] || die "--uc5-rounds phai la so nguyen duong"
T0="$(date -u -d "$START UTC" +%s 2>/dev/null)" && [[ -n "$START" ]] || die "Can --start \"YYYY-MM-DD HH:MM\" (UTC)"

JOBS=()   # "<phut tinh tu T0>|<vm>|<lenh>"
job() { JOBS+=("$1|$2|$3"); }

round_s7() {  # $1 = phut bat dau vong
  job "$1"          vm1 "bash attacks/basic/run_port_scan.sh"
  job "$(($1 + 2))" vm1 "bash attacks/basic/run_http_bruteforce.sh"
  job "$(($1 + 4))" vm6 "bash attacks/basic/run_ssh_bruteforce.sh --target ${VM4_IP:-10.0.2.10} --src ${VM6_IP:-10.0.2.21}"
  job "$1"          vm3 "bash attacks/uc1/run_uc1_lateral.sh --mode dmz"
  job "$1"          vm6 "bash attacks/uc2/run_uc2_dnstunnel.sh"
  job "$(($1 + 2))" vm6 "python3 attacks/uc3/run_exfil.py --dest-ip $VM1_EXFIL_IP --src-host $VM6_IP"
  job "$(($1 + 4))" vm6 "python3 attacks/uc4/run_beacon.py --dest-ip $VM1_C2_IP --src-host $VM6_IP"
}
round_benign() {
  job "$1" vm1 "bash traffic/run_ext_benign.sh --cycles 10 --interval 15"
  job "$1" vm3 "bash traffic/run_dmz_update_benign.sh --cycles 10 --interval 60"
  job "$1" vm6 "bash traffic/run_lan_benign.sh --mode loop --cycles 6 --interval 60"
}
phase_s7() {
  local r
  for r in 0 1 2 3 4; do round_s7 "$(($1 + r * 40))"; round_benign "$(($1 + r * 40 + 20))"; done
}
phase_evasion() {
  local r b
  for r in 0 1 2; do
    b=$(($1 + r * 60))
    job "$b"          vm1 "bash attacks/evasion/run_evasion.sh --type slow-scan"
    job "$((b + 20))" vm1 "bash attacks/evasion/run_evasion.sh --type web-variants"
    job "$b"          vm6 "bash attacks/evasion/run_evasion.sh --type slow-dns"
    job "$b"          vm6 "bash attacks/evasion/run_evasion.sh --type split-exfil"
    job "$((b + 5))"  vm6 "bash attacks/evasion/run_evasion.sh --type jitter-beacon"
  done
}
phase_benign() {
  job "$1" vm1 "timeout 6600 bash traffic/run_ext_benign.sh --cycles 9999 --interval 30"
  job "$1" vm3 "timeout 6600 bash traffic/run_dmz_update_benign.sh --cycles 9999 --interval 60"
  job "$1" vm6 "timeout 6600 bash traffic/run_lan_benign.sh --mode loop --cycles 0 --interval 60"
}
phase_uc5() {  # $1 = phut bat dau, $2 = so chuoi; episode id tinh tu gio chay nen VM1 va VM3 tu khop nhau
  local r b id
  for ((r = 0; r < $2; r++)); do
    b=$(($1 + r * 130)); id="ep-uc5-$((T0 + b * 60))"
    job "$b"         vm1 "bash attacks/uc5/run_uc5_chain.sh --role vm1 --episode $id"
    job "$((b + 2))" vm3 "bash attacks/uc5/run_uc5_chain.sh --role vm3 --episode $id"
  done
}

case "$PHASE" in
  smoke)   round_s7 0; phase_uc5 10 1 ;;
  s7)      phase_s7 0 ;;
  evasion) phase_evasion 0 ;;
  benign)  phase_benign 0 ;;
  uc5)     phase_uc5 0 "$UC5_ROUNDS" ;;
  # UC5 bat dau 130 phut sau vong evasion cuoi: cua so tuong quan 2 gio phai sach
  main)    phase_s7 0; phase_evasion 200; phase_benign 380 ;;
  all)     phase_s7 0; phase_evasion 200; phase_benign 380; phase_uc5 510 "$UC5_ROUNDS" ;;
  *) die "Can --phase smoke|s7|evasion|benign|uc5|main|all" ;;
esac

TODO=()
while IFS= read -r line; do TODO+=("$line"); done < <(
  printf '%s\n' "${JOBS[@]}" | awk -F'|' -v r="$ROLE" '$2 == r' | sort -t'|' -k1,1n -s)
[[ ${#TODO[@]} -gt 0 ]] || { log "$ROLE khong co viec trong phase $PHASE"; exit 0; }

echo "Lich $PHASE cho $ROLE (gio UTC), ${#TODO[@]} viec:"
for line in "${TODO[@]}"; do
  IFS='|' read -r off _ cmd <<< "$line"
  printf '  %s  %s\n' "$(date -u -d "@$((T0 + off * 60))" '+%m-%d %H:%M')" "$cmd"
done
[[ "$DRY_RUN" -eq 0 ]] || exit 0

cd "$REPO_ROOT"
OUT="$HOME/s7_runs/${PHASE}-$(date -u -d "@$T0" +%Y%m%dT%H%MZ)"
mkdir -p "$OUT"
export GROUND_TRUTH_LOG="$OUT/gt-${ROLE}.jsonl"
log "ground truth: $GROUND_TRUTH_LOG ; log: $OUT/${ROLE}.log"
trap 'trap - INT TERM; log "dung chien dich"; kill 0' INT TERM

for line in "${TODO[@]}"; do
  IFS='|' read -r off _ cmd <<< "$line"
  wait_s=$((T0 + off * 60 - $(date +%s)))
  if [[ "$wait_s" -lt -60 ]]; then log "BO QUA (da qua gio): $cmd" | tee -a "$OUT/${ROLE}.log"; continue; fi
  [[ "$wait_s" -le 0 ]] || sleep "$wait_s"
  log "CHAY: $cmd" | tee -a "$OUT/${ROLE}.log"
  # chay nen: vai viec evasion keo dai va chong nhau
  bash -c "$cmd" >> "$OUT/${ROLE}.log" 2>&1 &
done
wait
log "XONG. Chep $GROUND_TRUTH_LOG ve VM5 roi chay lab/vm5-splunk/ingest_ground_truth.sh $ROLE <file>" | tee -a "$OUT/${ROLE}.log"
