#!/usr/bin/env bash
# WAKHAN — archive home: «10 برتر واخان» every 5 days (first 5 at the very top) + «تازه‌ها» (cinema part 6, 2026-12-12).
# Changes: wakhan_shop.py (new version, loads it), wakhan_archshelf.py (new). One small new table: wkas_top (the lists).
# wakhan_archive.py / wakhan_salon.py / wakhan_app.py / wakhan_signin.py unchanged (checked). Backs up first, rolls back on any failure.
# Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=e93b2073c80330e4
ARCH_SHA=b6fc81a055d9aa4c
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/archshelf14-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_archive.py 2>/dev/null | cut -c1-16)" = "$ARCH_SHA" ] || { say "STOP: wakhan_archive.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_archshelf.py ] && { say "STOP: wakhan_archshelf.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_salon.py | cut -c1-16)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_app.py | cut -c1-16)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_signin.py | cut -c1-16)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_archshelf.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_archshelf.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine) (the small wkas_top table, if made, stays and is unused)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
for f in wakhan_shop.py wakhan_archshelf.py; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_archshelf.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_archshelf" ) || rollback "import"
# the rules on a throw-away database and a fake archive (no real data)
OUT=$( cd "$TMP" && PYTHONPATH="$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || rollback "rules test: $CHK"
say "rules test: $CHK"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 3
LG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -o "wakhan archive shelves: .*" | tail -1)
echo "$LG" | grep -q "10 best" || rollback "archive shelves not hooked (log: ${LG:-none})"
say "$LG"
DL=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon door: locked" || true)
[ "$DL" -ge 1 ] || rollback "salon door module not loaded any more"
LC=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -o "wakhan salon covers: .*" | tail -1)
echo "$LC" | grep -q "catalog 24" || rollback "covers module not loaded any more (log: ${LC:-none})"
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon cards: top members" || true)
[ "$HK" -ge 1 ] || rollback "the salon lists were not hooked (log line missing)"
CH=$(code "http://127.0.0.1:10010/api/app/cinema/home?cat=all&page=0"); case "$CH" in 404|5*|000) rollback "cinema/home answers $CH";; esac
CT=$(code "http://127.0.0.1:10010/api/app/cinema/title?id=x"); case "$CT" in 404|5*|000) rollback "cinema/title answers $CT";; esac
RQ=$(code "http://127.0.0.1:10010/api/app/salon/requests"); case "$RQ" in 404|5*|000) rollback "salon/requests answers $RQ";; esac
KN=$(code -X POST "http://127.0.0.1:10010/api/app/salon/knock"); case "$KN" in 5*|000) rollback "salon/knock answers $KN";; esac
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
CV=$(code "http://127.0.0.1:10010/api/app/salon/covers"); case "$CV" in 404|5*|000) rollback "salon/covers answers $CV";; esac
IM=$(code "http://127.0.0.1:10010/api/app/salcover/t_lion.jpg"); [ "$IM" = 200 ] || rollback "cover picture answers $IM"
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
say "service active · store/mine $BEFORE · cinema/home $CH · cinema/title $CT · salon/requests $RQ · salon/knock $KN · salon/home $SH · salon/discover $SD · salon/covers $CV · cover picture $IM · me/quiet $Q"
REAL=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import sqlite3, json, time
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
def n(sql, *a):
    try: return db.execute(sql, a).fetchone()[0]
    except Exception as e: return 'n/a'
print(json.dumps({'titles': n('SELECT COUNT(*) FROM wks_titles'), 'with_poster_and_picture': n("SELECT COUNT(*) FROM wks_titles WHERE cover!='' AND backdrop!=''"),
                  'top_lists_made': n('SELECT COUNT(DISTINCT cat) FROM wkas_top')}))
PYX
)
say "real data (read only, counts only): $REAL"
say "wakhan_archive.py unchanged: $([ "$(sha256sum "$A/wakhan_archive.py" | cut -c1-16)" = "$ARCH_SHA" ] && echo yes || echo NO) · wakhan_salon.py unchanged: $([ "$(sha256sum "$A/wakhan_salon.py" | cut -c1-16)" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha256sum "$A/wakhan_app.py" | cut -c1-16)" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — archive «10 best» + «new» (server part) installed${N}"
finish 0
