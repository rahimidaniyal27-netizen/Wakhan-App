#!/usr/bin/env bash
# WAKHAN — the salon ticket, server part (cinema parts 2+3, 2026-12-11).
# Changes: wakhan_shop.py (new version, hooks it), wakhan_salcard.py (new). No new table, nothing written by it.
# The salon lists get: top 3 members (gifts this week, then people inside), friends inside, the running game.
# wakhan_salon.py / wakhan_app.py / wakhan_signin.py unchanged (checked). Backs up first and rolls back on any failure.
# Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=08a17d2d87d8d0b5
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salcard11-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_salcard.py ] && { say "STOP: wakhan_salcard.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_salon.py | cut -c1-16)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_app.py | cut -c1-16)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_signin.py | cut -c1-16)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_salcard.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_salcard.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_salcard.py" "$A/wakhan_salcard.py" || rollback "copy salcard"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_salcard.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_salcard.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salcard" ) || rollback "import"
# the rules on a throw-away database and a fake salon (no real data)
OUT=$( cd "$A" && PYTHONPATH="$A" timeout 60 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^{"hooked"' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '"hooked": \[true, true\], "top_order": \[11, 12, 14\], "old_gift_ignored": true, "friends": \["p15"\], "same_in_joined": true, "watching_kept": "watching", "guess": \["guess", "gaming"\], "ludo_host_inside": \["ludo", "gaming"\], "finished_ignored": "", "discover_response_obj": 1, "no_login": 401' || rollback "rules test: $CHK"
say "rules test: $CHK"
REAL=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import sqlite3, json, time
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
week = int(time.time()) - 7 * 86400
rooms = db.execute('SELECT COUNT(DISTINCT room) FROM wm70_cinema_gifts WHERE ts>=?', (week,)).fetchone()[0]
st = sorted({str(r[0]) for r in db.execute('SELECT status FROM wkg_matches')})
gm = sorted({str(r[0]) for r in db.execute('SELECT game FROM wkg_matches')})
print(json.dumps({'salons_with_gifts_this_week': rooms, 'match_statuses': st, 'match_games': gm}))
PYX
)
say "real data (read only, counts and names of states only): $REAL"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 3
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon cards: top members" || true)
[ "$HK" -ge 1 ] || rollback "the salon lists were not hooked (log line missing)"
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
XP=$(code -X POST "http://127.0.0.1:10010/api/app/me/export"); case "$XP" in 404|5*|000) rollback "me/export answers $XP";; esac
SV=$(code "http://127.0.0.1:10010/api/app/me/salon_invites"); case "$SV" in 404|5*|000) rollback "me/salon_invites answers $SV";; esac
LG=$(code "http://127.0.0.1:10010/api/app/me/logins"); case "$LG" in 404|5*|000) rollback "me/logins answers $LG";; esac
IV=$(code "http://127.0.0.1:10010/api/app/salon/invite?code=x"); case "$IV" in 404|5*|000) rollback "salon/invite answers $IV";; esac
say "service active · store/mine $BEFORE · salon/home $SH · salon/discover $SD · me/quiet $Q · me/export $XP · me/salon_invites $SV · me/logins $LG · salon/invite $IV"
say "salon lists hooked: yes"
IK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon invites: «nobody» is kept" || true)
say "salon invites still follow their setting: $([ "$IK" -ge 1 ] && echo yes || echo 'not seen in log')"
say "wakhan_salon.py unchanged: $([ "$(sha256sum "$A/wakhan_salon.py" | cut -c1-16)" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha256sum "$A/wakhan_app.py" | cut -c1-16)" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — the salon ticket (server part) installed${N}"
finish 0
