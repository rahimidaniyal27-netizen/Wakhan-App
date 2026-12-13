#!/usr/bin/env bash
# WAKHAN — «بلیط زنده» invite (salinv-0037, 2026-12-13, approved 15:16): wakhan_salinv.py v4 — invite links with «تا کی» (30m…never) and
#   «چند نفر» (1/5/10/50/unlimited), joins counted with faces, room info for the ticket (live, now playing, people), a link from the room's
#   owner lets people into a closed room, the live-ticket page /join/<token> that opens the app. Own tables wkp_salon_links,
#   wkp_salon_link_joins. Only wakhan_salinv.py changes. Works on top of salinv-0024 or salinv-0036.
# wakhan_shop.py / wakhan_salon.py / wakhan_app.py unchanged (checked). Backs up first, rolls back on any failure.
# Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
MOD_OK="32b4acb96e89ecf8"     # wakhan_salinv.py from salinv-0024
MOD_OK2="740c4240e68055b9"    # or from salinv-0036
SHOP_OK="4ea29a7edec62fc3"   # loader from ctlx-0025
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salinv37-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
case "$(sha wakhan_salinv.py)" in "$MOD_OK"|"$MOD_OK2") ;; *) say "STOP: wakhan_salinv.py is not the salinv-0024 or salinv-0036 version (nothing changed)"; finish 1;; esac
[ "$(sha wakhan_shop.py)" = "$SHOP_OK" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
say "before: salinv $( [ "$(sha wakhan_salinv.py)" = "$MOD_OK2" ] && echo 0036 || echo 0024 )"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_salinv.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake data): $CHK"
mkdir -p "$BK" && cp -a wakhan_salinv.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_salinv.py" "$A/"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_salinv.py")
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_salinv.py" "$A/wakhan_salinv.py" || rollback "copy"
"$PY" -m py_compile "$A/wakhan_salinv.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salinv" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null)
GL=$(echo "$LOG" | grep -o 'wakhan salon invites v4: [^)]*ticket' | tail -1)
[ -n "$GL" ] || rollback "invite module v4 not hooked (log: $(echo "$LOG" | grep -o 'wakhan salon invites.*' | tail -1))"
for pair in "wakhan_salonorder.py|wakhan salon order: rules" "wakhan_salonlevel.py|wakhan salon level: levels 1-15" "wakhan_homewhere.py|wakhan home where:" "wakhan_seatcap.py|wakhan seat cap:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
GN=$(code "http://127.0.0.1:10010/api/app/salon/invites/rx"); case "$GN" in 404|5*|000) rollback "invites/rx answers $GN";; esac
OR=$(code "http://127.0.0.1:10010/api/app/salon/invite?code=x"); case "$OR" in 404|5*|000) rollback "salon/invite answers $OR";; esac
MS=$(code "http://127.0.0.1:10010/api/app/me/salon_invites"); case "$MS" in 404|5*|000) rollback "me/salon_invites answers $MS";; esac
VH=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/v70/hall"); case "$VH" in 404|5*|000) rollback "room chat answers $VH";; esac
LK=$(code "http://127.0.0.1:10010/api/app/salon/link?code=x"); case "$LK" in 404|5*|000) rollback "salon/link answers $LK";; esac
LU=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/app/salon/link/use"); case "$LU" in 404|5*|000) rollback "salon/link/use answers $LU";; esac
JP=$(curl -s -m 15 "http://127.0.0.1:10010/join/zzzzzzzz"); echo "$JP" | grep -q 'data-wk-join' || rollback "join page not served (another route answers /join/)"
say "service active · store/mine $BEFORE · invites/rx $GN (needs sign-in) · salon/invite $OR · me/salon_invites $MS · room chat $VH · salon/link $LK · link/use $LU · join page ok · $GL"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — live-ticket invite installed${N}"
finish 0
