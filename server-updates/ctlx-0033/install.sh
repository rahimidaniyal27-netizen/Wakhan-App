#!/usr/bin/env bash
# WAKHAN — WAKHAN CONTROL part 13 «فیلتر کلمات» server (ctlx-0033, 2026-12-13): GET/POST /api/ctlx/filter, POST /api/ctlx/filter/test.
#   Blocked / allowed words (star = every ending), 4 levels, mask / hold / do not send, other spellings, whole words only; applied to
#   room chat and private messages (the team is not filtered). A small starter list is added once (the owner can remove any word).
#   Own tables wctlx_words, wctlx_filter_log, wctlx_held; only wakhan_ctlx.py changes. Backs up first, rolls back on any failure.
#   Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_OK="4ea29a7edec62fc3"   # loader from ctlx-0025
MOD_OK="93286d0da44b18a4"    # wakhan_ctlx.py from ctlx-0032
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/ctlx33-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
CUR=$(sha wakhan_shop.py)
[ "$CUR" = "$SHOP_OK" ] || { say "STOP: wakhan_shop.py is not the expected version ($CUR) (nothing changed)"; finish 1; }
say "before: ctlx-0032"
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_app.py)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_ctlx.py)" = "$MOD_OK" ] || { say "STOP: wakhan_ctlx.py is not the ctlx-0032 version (nothing changed)"; finish 1; }
for fn in guard person handler audit target reason short; do
  grep -q "^    def $fn(" wakhan_control.py || { say "STOP: wakhan_control.py has no $fn() (nothing changed)"; finish 1; }; done
CTL_SHA=$(sha wakhan_control.py); CHAT_SHA=$(sha native_chat.py); COM_SHA=$(sha wakhan_community_v70.py)
say "wakhan_control.py $CTL_SHA (only read, not changed)"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_ctlx.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake data): $CHK"
mkdir -p "$BK" && cp -a wakhan_ctlx.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_ctlx.py" "$A/"
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_ctlx.py")
for f in wakhan_ctlx.py; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_ctlx.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_ctlx" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
CX=$(code "http://127.0.0.1:10010/api/ctlx/counts"); case "$CX" in 404|5*|000) rollback "ctlx/counts answers $CX";; esac
sleep 1
LOG=$(journalctl -u "$SVC" --since "-70 sec" --no-pager 2>/dev/null)
GL=$(echo "$LOG" | grep -o 'wakhan ctlx v9: control hooked.*' | tail -1)
[ -n "$GL" ] || rollback "control module not hooked (log: $(echo "$LOG" | grep -o 'wakhan ctlx: .*' | tail -1))"
echo "$GL" | grep -q 'filter yes' || rollback "word filter not set (log: $(echo "$LOG" | grep -o 'wakhan ctlx: .*filter.*' | tail -1))"
echo "$GL" | grep -q 'salons yes' || rollback "salon tools not set (log: $(echo "$LOG" | grep -o 'wakhan ctlx: salon.*' | tail -1))"
for pair in "wakhan_salonorder.py|wakhan salon order: rules" "wakhan_salonlevel.py|wakhan salon level: levels 1-15" "wakhan_homewhere.py|wakhan home where:" "wakhan_seatcap.py|wakhan seat cap:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
CM=$(code "http://127.0.0.1:10010/api/ctl/me"); case "$CM" in 404|5*|000) rollback "ctl/me answers $CM";; esac
CU=$(code "http://127.0.0.1:10010/api/ctl/users"); case "$CU" in 404|5*|000) rollback "ctl/users answers $CU";; esac
VH=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/v70/hall"); case "$VH" in 404|5*|000) rollback "room chat answers $VH";; esac
CS=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/app/chat/send"); case "$CS" in 404|5*|000) rollback "private chat answers $CS";; esac
SO=$(code "http://127.0.0.1:10010/api/app/salon/order?code=x"); case "$SO" in 404|5*|000) rollback "salon/order answers $SO";; esac
RQ=$(code "http://127.0.0.1:10010/api/ctlx/reports?tab=open"); case "$RQ" in 404|5*|000) rollback "ctlx/reports answers $RQ";; esac
RO=$(code "http://127.0.0.1:10010/api/app/me/report_outcomes"); case "$RO" in 404|5*|000) rollback "me/report_outcomes answers $RO";; esac
CC=$(code "http://127.0.0.1:10010/api/ctlx/coins"); case "$CC" in 404|5*|000) rollback "ctlx/coins answers $CC";; esac
OC=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/ctl/coins"); case "$OC" in 404|5*|000) rollback "ctl/coins answers $OC";; esac
XS=$(code "http://127.0.0.1:10010/api/ctlx/stats?range=7"); case "$XS" in 404|5*|000) rollback "ctlx/stats answers $XS";; esac
XT=$(code "http://127.0.0.1:10010/api/ctlx/settings"); case "$XT" in 404|5*|000) rollback "ctlx/settings answers $XT";; esac
CS2=$(code "http://127.0.0.1:10010/api/ctl/settings"); case "$CS2" in 404|5*|000) rollback "ctl/settings answers $CS2";; esac
KL=$(code "http://127.0.0.1:10010/api/ctlx/kill"); case "$KL" in 404|5*|000) rollback "ctlx/kill answers $KL";; esac
LV=$(code "http://127.0.0.1:10010/api/ctlx/live"); case "$LV" in 404|5*|000) rollback "ctlx/live answers $LV";; esac
LR=$(code "http://127.0.0.1:10010/api/ctlx/live/room?code=AAAA"); case "$LR" in 404|5*|000) rollback "ctlx/live/room answers $LR";; esac
LA=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/ctlx/live/act"); case "$LA" in 404|5*|000) rollback "ctlx/live/act answers $LA";; esac
LC=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/ctlx/live/close"); case "$LC" in 404|5*|000) rollback "ctlx/live/close answers $LC";; esac
FG=$(code "http://127.0.0.1:10010/api/ctlx/filter"); case "$FG" in 404|5*|000) rollback "ctlx/filter answers $FG";; esac
FT=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/ctlx/filter/test"); case "$FT" in 404|5*|000) rollback "ctlx/filter/test answers $FT";; esac
ST=$(curl -s -m 15 "http://127.0.0.1:10010/api/app/status"); echo "$ST" | grep -q '"repair"' || rollback "app/status answers: $(echo "$ST" | head -c 120)"
for pth in /api/app/gift/send /api/app/salon/create /api/room/new; do CC3=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010$pth"); case "$CC3" in 5*|000) rollback "$pth answers $CC3";; esac; done
say "service active · store/mine $BEFORE · ctlx/counts $CX (needs sign-in) · ctl/me $CM · ctl/users $CU · room chat $VH · private chat $CS · salon/order $SO · ctlx/reports $RQ · report_outcomes $RO · ctlx/coins $CC · ctl/coins $OC · ctlx/stats $XS · ctlx/settings $XT · ctl/settings $CS2 · ctlx/kill $KL · app/status ok · ctlx/live $LV · live/room $LR · live/act $LA · live/close $LC · ctlx/filter $FG · filter/test $FT"
say "$GL"
echo "$GL" | grep -q "/api/app/chat/send" || say "${Y}NOTE: the private chat route was still not found — mute stops room chat only${N}"
say "unchanged: wakhan_control.py $([ "$(sha "$A/wakhan_control.py")" = "$CTL_SHA" ] && echo yes || echo NO) · native_chat.py $([ "$(sha "$A/native_chat.py")" = "$CHAT_SHA" ] && echo yes || echo NO) · wakhan_community_v70.py $([ "$(sha "$A/wakhan_community_v70.py")" = "$COM_SHA" ] && echo yes || echo NO) · wakhan_salon.py $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — control part 13 (word filter) installed${N}"
finish 0
