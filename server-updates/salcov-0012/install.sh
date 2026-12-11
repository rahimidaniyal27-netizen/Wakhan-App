#!/usr/bin/env bash
# WAKHAN — salon ticket covers + bio, server part (cinema part 4, 2026-12-11).
# Changes: wakhan_shop.py (new version, loads it), wakhan_salcard.py (new version: adds cover + bio to the lists),
#          wakhan_salcover.py + salcover_catalog.json (new), 24 covers in <WEB>/wk2/covers/, folder data/salcover/.
# New tables: wksc_catalog, wksc_cover, wksc_bio. Any cover can be switched off later without an app update.
# wakhan_salon.py / wakhan_app.py / wakhan_signin.py unchanged (checked). Backs up first and rolls back on any failure.
# Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=3e1f219d191d1b14
CARD_SHA=0420c512e4ef8feb
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salcov12-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_salcard.py 2>/dev/null | cut -c1-16)" = "$CARD_SHA" ] || { say "STOP: wakhan_salcard.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_salcover.py ] && { say "STOP: wakhan_salcover.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_salon.py | cut -c1-16)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_app.py | cut -c1-16)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_signin.py | cut -c1-16)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
wk2(){ find "$@" -xdev -type d -name wk2 2>/dev/null | grep -v -i backup | while read d; do [ -d "$d/salon" ] && echo "$d"; done; }
mapfile -t WK < <(wk2 "$A")
[ "${#WK[@]}" = 0 ] && mapfile -t WK < <(wk2 ${WK_SEARCH:-/opt /srv /var/www})
[ "${#WK[@]}" = 1 ] || { say "FAIL: web folder wk2 not found exactly once (${#WK[@]}) (nothing changed)"; finish 1; }
COV="${WK[0]}/covers"; [ -e "$COV" ] && { say "STOP: $COV already exists (nothing changed)"; finish 1; }
mkdir -p "$TMP/covers"
for f in wakhan_shop.py wakhan_salcard.py wakhan_salcover.py salcover_catalog.json rules_test.py SHA256SUMS COVERS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
while read -r f; do [ -n "$f" ] && { curl -fsSL -m 60 "$BASE/covers/$f" -o "$TMP/covers/$f" || { say "FAIL: download covers/$f (nothing changed)"; finish 1; }; }; done < "$TMP/COVERS"
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
NC=$(ls "$TMP/covers" | wc -l); [ "$NC" = 48 ] || { say "FAIL: expected 48 cover files, got $NC (nothing changed)"; finish 1; }
say "download + checksums OK (covers: $NC files, $(du -sh "$TMP/covers" | cut -f1))"
mkdir -p "$BK" && cp -a wakhan_shop.py wakhan_salcard.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
DB=data/music.db; cp -a "$DB" "$BK/music.db.before" 2>/dev/null && say "database copy kept in the backup"
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$BK/wakhan_salcard.py" "$A/"; rm -f "$A/wakhan_salcover.py" "$A/salcover_catalog.json"; rm -rf "$COV"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine) (the 3 new tables, if made, stay empty and unused)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
for f in wakhan_shop.py wakhan_salcard.py wakhan_salcover.py salcover_catalog.json; do install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$A/$f" || rollback "copy $f"; done
WOWN=$(stat -c '%U:%G' "${WK[0]}/salon")
install -d -m 755 -o "${WOWN%%:*}" -g "${WOWN##*:}" "$COV" || rollback "covers folder"
install -m 644 -o "${WOWN%%:*}" -g "${WOWN##*:}" "$TMP"/covers/*.jpg "$COV/" || rollback "copy covers"
DOWN=$(stat -c '%U:%G' "$A/data"); install -d -m 755 -o "${DOWN%%:*}" -g "${DOWN##*:}" "$A/data/salcover" || rollback "photo folder"
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_salcard.py" "$A/wakhan_salcover.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salcard, wakhan_salcover" ) || rollback "import"
# the rules on a throw-away database, a fake salon and a temp folder (no real data)
OUT=$( cd "$TMP" && PYTHONPATH="$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || rollback "rules test: $CHK"
say "rules test: $CHK"
PIL=$("$PY" -c "import PIL;print('yes')" 2>/dev/null || echo no); say "photo tools (PIL): $PIL$([ "$PIL" = no ] && echo ' — Royal photos are refused until it is installed')"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 3
LG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -o "wakhan salon covers: .*" | tail -1)
echo "$LG" | grep -q "catalog 24" || rollback "covers module not loaded (log: ${LG:-none})"
say "$LG"
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon cards: top members" || true)
[ "$HK" -ge 1 ] || rollback "the salon lists were not hooked (log line missing)"
CV=$(code "http://127.0.0.1:10010/api/app/salon/covers"); case "$CV" in 404|5*|000) rollback "salon/covers answers $CV";; esac
CP=$(code -X POST "http://127.0.0.1:10010/api/app/salon/cover"); case "$CP" in 404|5*|000) rollback "salon/cover answers $CP";; esac
BI=$(code -X POST "http://127.0.0.1:10010/api/app/salon/bio"); case "$BI" in 404|5*|000) rollback "salon/bio answers $BI";; esac
IM=$(code "http://127.0.0.1:10010/api/app/salcover/t_lion.jpg"); [ "$IM" = 200 ] || rollback "cover picture answers $IM"
PUB=$(code "https://music.kabulcafe.uk/api/app/salcover/t_lion.jpg")
SH=$(code "http://127.0.0.1:10010/api/app/salon/home"); case "$SH" in 404|5*|000) rollback "salon/home answers $SH";; esac
SD=$(code "http://127.0.0.1:10010/api/app/salon/discover?f=all&q="); case "$SD" in 404|5*|000) rollback "salon/discover answers $SD";; esac
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
XP=$(code -X POST "http://127.0.0.1:10010/api/app/me/export"); case "$XP" in 404|5*|000) rollback "me/export answers $XP";; esac
say "service active · store/mine $BEFORE · salon/covers $CV · salon/cover $CP · salon/bio $BI · cover picture $IM (public $PUB) · salon/home $SH · salon/discover $SD · me/quiet $Q · me/export $XP"
REAL=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import sqlite3, json
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
c = db.execute('SELECT COUNT(*), SUM(on_) FROM wksc_catalog').fetchone()
print(json.dumps({'catalog_rows': c[0], 'catalog_on': c[1], 'covers_set': db.execute('SELECT COUNT(*) FROM wksc_cover').fetchone()[0]}))
PYX
)
say "real data (read only, counts only): $REAL"
say "wakhan_salon.py unchanged: $([ "$(sha256sum "$A/wakhan_salon.py" | cut -c1-16)" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha256sum "$A/wakhan_app.py" | cut -c1-16)" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — salon covers + bio (server part) installed${N}"
finish 0
