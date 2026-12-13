#!/usr/bin/env bash
# WAKHAN — «نظم سالون» salon order (2026-12-13, for app 0.2.85): GET/POST /api/app/salon/order, POST /api/app/salon/order/timeout,
#   banned words, auto mute, slow chat, team-only links, newcomer wait, chat timeouts and the order log (own tables so_*).
# Changes: wakhan_salonorder.py (new), wakhan_shop.py (loads it; the rest is the salonlvl-0021 loader).
# wakhan_salon.py / wakhan_room_tools.py / wakhan_archive.py / wakhan_app.py / wakhan_signin.py / wakhan_community_v70.py unchanged (checked).
# Backs up first, rolls back on any failure. Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_OK="f432fed1795bb450"   # loader after salonlvl-0021
ARCH_SHA=b6fc81a055d9aa4c
SALON_SHA=eb8709f0ff94083b
ROOM_SHA=88b5f178c272c68c
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salonord22-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
CUR=$(sha wakhan_shop.py)
case " $SHOP_OK " in *" $CUR "*) ;; *) say "STOP: wakhan_shop.py is not an expected version ($CUR) (nothing changed)"; finish 1;; esac
say "loader before: after salonlvl-0021"
[ "$(sha wakhan_archive.py)" = "$ARCH_SHA" ] || { say "STOP: wakhan_archive.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_room_tools.py)" = "$ROOM_SHA" ] || { say "STOP: wakhan_room_tools.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_app.py)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_signin.py)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_salonorder.py ] && { say "STOP: wakhan_salonorder.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_salonorder.py wakhan_shop.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake data): $CHK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_salonorder.py"
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
DB="$A/data/music.db"
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
for f in wakhan_salonorder.py wakhan_shop.py; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_salonorder.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salonorder" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null)
GL=$(echo "$LOG" | grep -o 'wakhan salon order: rules, timeouts and log (gate [^)]*)' | tail -1)
[ -n "$GL" ] || rollback "salon order module not loaded (log: $(echo "$LOG" | grep -o 'wakhan salon order: .*' | tail -1))"
echo "$GL" | grep -q "gate not found" && rollback "the salon chat check was not found, so the rules could not work"
for pair in "wakhan_archshelf.py|wakhan archive shelves:" "wakhan_saldoor.py|wakhan salon door:" "wakhan_salcard.py|wakhan salon cards:" "wakhan_ytfeed.py|wakhan youtube: search" "wakhan_seatcap.py|wakhan seat cap:" "wakhan_homewhere.py|wakhan home where:" "wakhan_salonlevel.py|wakhan salon level: levels 1-15"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
WH=$(code "http://127.0.0.1:10010/api/app/salon/order?code=x"); case "$WH" in 404|5*|000) rollback "salon/order answers $WH";; esac
LV=$(code "http://127.0.0.1:10010/api/app/salon/level?code=x"); case "$LV" in 404|5*|000) rollback "salon/level answers $LV";; esac
VH=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/v70/hall"); case "$VH" in 404|5*|000) rollback "room chat answers $VH";; esac
HW=$(code "http://127.0.0.1:10010/api/app/home/where"); case "$HW" in 404|5*|000) rollback "home/where answers $HW";; esac
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
RK=$(code "http://127.0.0.1:10010/api/app/home/rankings?category=overall&period=month"); case "$RK" in 404|5*|000) rollback "home/rankings answers $RK";; esac
say "service active · store/mine $BEFORE · salon/order $WH (needs sign-in) · salon/level $LV · room chat $VH · $GL · home/where $HW · salon/home $SH · salon/discover $SD · home/rankings $RK"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — salon order installed${N}"
finish 0
