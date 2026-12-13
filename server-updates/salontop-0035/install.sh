#!/usr/bin/env bash
# WAKHAN — «برترین‌های امروز» v3 (salontop-0035, 2026-12-13): only people inside the room right now are listed (owner: like TikTok);
#   built on v2, which added GET /api/app/salon/top (top members of
#   the day per room: gifts 1 point a coin, presence 1 a minute up to 180, chat 2 a message up to 100) with its own table st_pres,
#   and the level reward texts say «اتاق». Only wakhan_salonlevel.py changes. Backs up first, rolls back on any failure.
#   Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_OK="4ea29a7edec62fc3"   # loader from ctlx-0025
MOD_OK="21e01de5608473b3"    # wakhan_salonlevel.py from salontop-0034
CTLX_OK="f7c41989677be24d"   # wakhan_ctlx.py from ctlx-0033 (not changed)
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salontop35-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha wakhan_shop.py)" = "$SHOP_OK" ] || { say "STOP: wakhan_shop.py is not the expected version ($(sha wakhan_shop.py)) (nothing changed)"; finish 1; }
[ "$(sha wakhan_salonlevel.py)" = "$MOD_OK" ] || { say "STOP: wakhan_salonlevel.py is not the salontop-0034 version ($(sha wakhan_salonlevel.py)) (nothing changed)"; finish 1; }
[ "$(sha wakhan_ctlx.py)" = "$CTLX_OK" ] || { say "STOP: wakhan_ctlx.py is not the ctlx-0033 version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_app.py)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
say "before: salontop-0034 · ctlx-0033"
CHAT_SHA=$(sha native_chat.py); COM_SHA=$(sha wakhan_community_v70.py)
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_salonlevel.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake data): $CHK"
mkdir -p "$BK" && cp -a wakhan_salonlevel.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_salonlevel.py" "$A/"
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_salonlevel.py")
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_salonlevel.py" "$A/wakhan_salonlevel.py" || rollback "copy"
"$PY" -m py_compile "$A/wakhan_salonlevel.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salonlevel" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 5
LOG=$(journalctl -u "$SVC" --since "-70 sec" --no-pager 2>/dev/null)
echo "$LOG" | grep -q 'wakhan salon level: levels 1-15 from presence, visitors and gifts · top of the day' || rollback "room level module not loaded with the top list"
GL=$(echo "$LOG" | grep -o 'wakhan ctlx v9: control hooked.*' | tail -1)
[ -n "$GL" ] || rollback "control module not hooked any more"
for pair in "wakhan_salonorder.py|wakhan salon order: rules" "wakhan_homewhere.py|wakhan home where:" "wakhan_seatcap.py|wakhan seat cap:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
SL=$(code "http://127.0.0.1:10010/api/app/salon/level?code=x"); case "$SL" in 404|5*|000) rollback "salon/level answers $SL";; esac
TP=$(code "http://127.0.0.1:10010/api/app/salon/top?code=x"); case "$TP" in 404|5*|000) rollback "salon/top answers $TP";; esac
CX=$(code "http://127.0.0.1:10010/api/ctlx/counts"); case "$CX" in 404|5*|000) rollback "ctlx/counts answers $CX";; esac
VH=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/v70/hall"); case "$VH" in 404|5*|000) rollback "room chat answers $VH";; esac
say "service active · store/mine $BEFORE · salon/level $SL · salon/top $TP (needs sign-in) · ctlx/counts $CX · room chat $VH"
say "$GL"
say "unchanged: wakhan_salon.py $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · native_chat.py $([ "$(sha "$A/native_chat.py")" = "$CHAT_SHA" ] && echo yes || echo NO) · wakhan_community_v70.py $([ "$(sha "$A/wakhan_community_v70.py")" = "$COM_SHA" ] && echo yes || echo NO) · wakhan_ctlx.py $([ "$(sha "$A/wakhan_ctlx.py")" = "$CTLX_OK" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — top members of the day: only people inside are listed${N}"
finish 0
