#!/usr/bin/env bash
# VM5 – build Splunk app tu repo roi deploy. Dung sau moi lan: git pull.
# Chay: sudo bash lab/vm5-splunk/deploy_app.sh
source "$(dirname "$0")/../common.sh"
require_root
load_env

APP=idps_lab
BUILD_DIR="$REPO_ROOT/build/$APP"

log "Build app (ghep detections/*/*.spl -> savedsearches.conf)"
bash "$REPO_ROOT/scripts/build_app.sh"

log "Deploy vao $SPLUNK_HOME/etc/apps/$APP"
mkdir -p "$SPLUNK_HOME/etc/apps/$APP"
cp -a "$BUILD_DIR/." "$SPLUNK_HOME/etc/apps/$APP/"

# props/transforms (dinh tuyen index) la cau hinh luc index: can restart
runas="$(stat -c %U "$SPLUNK_HOME")"
install -d -m 0755 -o "$runas" /opt/idps/ground_truth   # inputs.conf cua app theo doi thu muc nay
chown -R "$runas" "$SPLUNK_HOME/etc/apps/$APP"
sudo -u "$runas" "$SPLUNK_HOME/bin/splunk" restart
log "deploy xong"
