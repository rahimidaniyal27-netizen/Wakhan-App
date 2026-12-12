#!/usr/bin/env bash
# WAKHAN — salon seats and presence (cinema part 11, 2026-12-12):
#   seats 4 / 8 / 10 / 16 only · presence automatic = seats + 25 watchers · a salon saved with another count moves up (2 -> 4).
# Changes: wakhan_seatcap.py (new), wakhan_shop.py (loads it). wakhan_salon.py / wakhan_room_tools.py / wakhan_archive.py /
# wakhan_app.py / wakhan_signin.py / wakhan_community_v70.py unchanged (checked). Backs up first (files + the seat table),
# rolls back on any failure. Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=369d8ff706f45382
YTF_SHA=6696819f9c2e0c1a
ARCH_SHA=b6fc81a055d9aa4c
SALON_SHA=eb8709f0ff94083b
ROOM_SHA=88b5f178c272c68c
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/seats18-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha wakhan_shop.py)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_ytfeed.py)" = "$YTF_SHA" ] || { say "STOP: wakhan_ytfeed.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_archive.py)" = "$ARCH_SHA" ] || { say "STOP: wakhan_archive.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_room_tools.py)" = "$ROOM_SHA" ] || { say "STOP: wakhan_room_tools.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_app.py)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_signin.py)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_seatcap.py ] && { say "STOP: wakhan_seatcap.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_seatcap.py wakhan_shop.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
# the rules first, on a throw-away database and a fake salon (no real data)
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test: $CHK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
"$PY" - "$A" "$BK/seats-before.json" <<'PYX' || { say "FAIL: backup of the seat table (nothing changed)"; finish 1; }
import sys, sqlite3, json
db = sqlite3.connect('file:%s/data/music.db?mode=ro' % sys.argv[1], uri=True, timeout=5)
json.dump(db.execute('SELECT code, seats FROM wka_room_layout').fetchall(), open(sys.argv[2], 'w'))
PYX
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_seatcap.py"
  "$PY" - "$A" "$BK/seats-before.json" <<'PYX'
import sys, sqlite3, json
db = sqlite3.connect('%s/data/music.db' % sys.argv[1], timeout=10)
with db:
    for code, n in json.load(open(sys.argv[2])):
        db.execute('UPDATE wka_room_layout SET seats=? WHERE code=?', (n, code))
PYX
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine), seat counts restored"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
for f in wakhan_seatcap.py wakhan_shop.py; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_seatcap.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_seatcap" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LS=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -o "wakhan seat cap: .*" | tail -1)
echo "$LS" | grep -q "hooked guard,presence" || rollback "seat rules not hooked everywhere (log: ${LS:-none})"
say "$LS"
for m in "wakhan archive shelves: «10 best»" "wakhan salon door: locked" "wakhan salon cards: top members" "my history use the official YouTube API"; do
  [ "$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
SP=$(code "http://127.0.0.1:10010/api/app/salon/profile?code=X"); case "$SP" in 404|5*|000) rollback "salon/profile answers $SP";; esac
RQ=$(code "http://127.0.0.1:10010/api/app/salon/requests"); case "$RQ" in 404|5*|000) rollback "salon/requests answers $RQ";; esac
CH=$(code "http://127.0.0.1:10010/api/app/cinema/home?cat=all&page=0"); case "$CH" in 404|5*|000) rollback "cinema/home answers $CH";; esac
YF=$(code "http://127.0.0.1:10010/api/app/cinema/yt/foryou?cat=all&seed=1&page=0"); case "$YF" in 404|5*|000) rollback "yt/foryou answers $YF";; esac
say "service active · store/mine $BEFORE · salon/home $SH · salon/discover $SD · salon/profile $SP · salon/requests $RQ · cinema/home $CH · yt/foryou $YF"
REAL=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import sqlite3, json, re
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
seats = dict((str(n), k) for n, k in db.execute('SELECT seats, COUNT(*) FROM wka_room_layout GROUP BY 1'))
def body(path, start, stop):
    try:
        t = open(path, encoding='utf-8').read(); i = t.find(start); j = t.find(stop, i + len(start)) if i >= 0 else -1
        return t[i:j] if i >= 0 else ''
    except Exception:
        return ''
gift = body('wakhan_community_v70.py', 'async def gift_quote', '\n    async def ') + body('wakhan_community_v70.py', 'async def gift(', '\n    async def ')
voice = open('wakhan_hall51.py', encoding='utf-8').read() if __import__('os').path.exists('wakhan_hall51.py') else ''
print(json.dumps({'salons_by_seats': seats,
                  'gift_needs_a_seat': 'yes' if 'seat' in gift else ('no' if gift else 'unknown'),
                  'voice_join_needs_a_seat': 'yes' if re.search(r"in \('join', 'sit'\) and \(not me\.seated", voice) else 'unknown'}))
PYX
)
say "real data (read only): $REAL"
echo "$REAL" | grep -q '"salons_by_seats"' || rollback "could not read the seat table after the change"
echo "$REAL" | grep -q '"2":' && rollback "a salon still has 2 seats"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_room_tools.py unchanged: $([ "$(sha "$A/wakhan_room_tools.py")" = "$ROOM_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — salon seats 4/8/10/16 and presence = seats + 25 installed${N}"
finish 0
