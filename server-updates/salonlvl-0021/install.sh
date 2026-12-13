#!/usr/bin/env bash
# WAKHAN — salon level 1-15 (2026-12-13, for app 0.2.85): GET /api/app/salon/level, XP from presence, first visits and gifts
#   (own tables sl_*; nothing else in the database is changed). The owner's salons are kept at Lv.15 (owner request).
# Changes: wakhan_salonlevel.py (new), wakhan_shop.py (loads it; the rest is the home-0019 loader).
# wakhan_salon.py / wakhan_room_tools.py / wakhan_archive.py / wakhan_app.py / wakhan_signin.py / wakhan_community_v70.py unchanged (checked).
# Backs up first, rolls back on any failure. Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_OK="315a0cd7c9c6d47a"   # loader after home-0019
ARCH_SHA=b6fc81a055d9aa4c
SALON_SHA=eb8709f0ff94083b
ROOM_SHA=88b5f178c272c68c
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salonlvl21-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
CUR=$(sha wakhan_shop.py)
case " $SHOP_OK " in *" $CUR "*) ;; *) say "STOP: wakhan_shop.py is not an expected version ($CUR) (nothing changed)"; finish 1;; esac
say "loader before: after home-0019"
[ "$(sha wakhan_archive.py)" = "$ARCH_SHA" ] || { say "STOP: wakhan_archive.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_room_tools.py)" = "$ROOM_SHA" ] || { say "STOP: wakhan_room_tools.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_app.py)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_signin.py)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_salonlevel.py ] && { say "STOP: wakhan_salonlevel.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_salonlevel.py wakhan_shop.py rules_test.py SHA256SUMS; do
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
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_salonlevel.py"
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
FOUNDER=$("$PY" -c "import json;print(int(json.load(open('/opt/wakhan-backups/lvlmax-0020.json'))['uid']))" 2>/dev/null)
DB="$A/data/music.db"
if [ -n "$FOUNDER" ] && [ -f "$DB" ]; then
  "$PY" - "$DB" "$FOUNDER" <<'PYF' || rollback "founder setting"
import sqlite3, sys, json
c = sqlite3.connect(sys.argv[1], timeout=10)
with c:
    c.execute('CREATE TABLE IF NOT EXISTS sl_kv(k TEXT PRIMARY KEY, v TEXT)')
    c.execute("INSERT INTO sl_kv(k, v) VALUES('founders', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (json.dumps([int(sys.argv[2])]),))
n = c.execute('SELECT COUNT(*) FROM rooms WHERE owner=?', (int(sys.argv[2]),)).fetchone()[0]
print(n)
PYF
  say "founder $FOUNDER: their salons will be kept at Lv.15"
else say "founder not found (lvlmax-0020 mark missing) — salons level normally"; fi
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
for f in wakhan_salonlevel.py wakhan_shop.py; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_salonlevel.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salonlevel" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null)
echo "$LOG" | grep -q "wakhan salon level: levels 1-15" || rollback "salon level module not loaded (log: $(echo "$LOG" | grep -o 'wakhan salon level: .*' | tail -1))"
for pair in "wakhan_archshelf.py|wakhan archive shelves:" "wakhan_saldoor.py|wakhan salon door:" "wakhan_salcard.py|wakhan salon cards:" "wakhan_ytfeed.py|wakhan youtube: search" "wakhan_seatcap.py|wakhan seat cap:" "wakhan_homewhere.py|wakhan home where:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
WH=$(code "http://127.0.0.1:10010/api/app/salon/level?code=x"); case "$WH" in 404|5*|000) rollback "salon/level answers $WH";; esac
HW=$(code "http://127.0.0.1:10010/api/app/home/where"); case "$HW" in 404|5*|000) rollback "home/where answers $HW";; esac
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
RK=$(code "http://127.0.0.1:10010/api/app/home/rankings?category=overall&period=month"); case "$RK" in 404|5*|000) rollback "home/rankings answers $RK";; esac
say "service active · store/mine $BEFORE · salon/level $WH (needs sign-in) · home/where $HW · salon/home $SH · salon/discover $SD · home/rankings $RK"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
if [ -n "$FOUNDER" ]; then sleep 66
  FL=$("$PY" - "$DB" "$FOUNDER" <<'PYG'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=10)
rows = c.execute('SELECT r.code, COALESCE(x.xp,0) FROM rooms r LEFT JOIN sl_xp x ON x.code=r.code WHERE r.owner=?', (int(sys.argv[2]),)).fetchall()
print(' '.join('%s:%s' % (a, 'Lv.15' if b >= 1400000 else b) for a, b in rows) or 'no salons')
PYG
); say "owner salons now: $FL"; fi
say "${G}DONE — salon level installed${N}"
finish 0
