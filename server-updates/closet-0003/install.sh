#!/usr/bin/env bash
# WAKHAN — closet, server part (2026-12-11): chat bubbles, name cards, mic waves (plan items), jewel badges
# (existing titles + «legend» at level 31) and four live profile backgrounds.
# Changes: wakhan_shop.py (new version), wakhan_me_more.py (5 closet lines added), 4 poster pictures in <WEB>/wk2/bg/.
# Backs up first and rolls back on any failure.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=946b3b4e9832bab17dba80dd0b991514fd4328a2eea9090dec498825d6b40935
MORE_SHA12=${WK_MORE12:-0dbc06dea2bd}
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/closet3-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -d' ' -f1)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_me_more.py | cut -c1-12)" = "$MORE_SHA12" ] || { say "STOP: wakhan_me_more.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
W="$A/web/wk2"; [ -d "$W/bg" ] || { say "FAIL: $W/bg missing (nothing changed)"; finish 1; }
for f in wakhan_shop.py bgl_aurora.webp bgl_neon.webp bgl_fire.webp bgl_gold.webp SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
# the new me_more, made in the temp folder and checked before anything is touched
cp wakhan_me_more.py "$TMP/wakhan_me_more.py"
"$PY" - "$TMP/wakhan_me_more.py" <<'PYX' || { say "FAIL: closet lines not found exactly once (nothing changed)"; finish 1; }
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
a = "('bg_galaxy', 'background', 'tier:premium'), ('bg_gold', 'background', 'tier:royal'),"
b = "('title_social', 'title', 'ach:friends_50'), ('title_royal', 'title', 'tier:royal'),"
assert s.count(a) == 1 and s.count(b) == 1 and 'bgl_aurora' not in s and 'title_legend' not in s
s = s.replace(a, a + "\n    ('bgl_aurora', 'background', 'tier:vip'), ('bgl_neon', 'background', 'tier:vip'), ('bgl_fire', 'background', 'tier:premium'), ('bgl_gold', 'background', 'tier:royal'),")
s = s.replace(b, b + " ('title_legend', 'title', 'level:31'),")
open(p, 'w', encoding='utf-8').write(s)
PYX
say "download + checksums + closet lines OK"
mkdir -p "$BK" && cp -a wakhan_shop.py wakhan_me_more.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$BK/wakhan_me_more.py" "$A/"; rm -f "$W"/bg/bgl_*.webp; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_me_more.py" "$A/wakhan_me_more.py" || rollback "copy me_more"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_me_more.py" 2>/dev/null
for v in aurora neon fire gold; do install -m 644 "$TMP/bgl_$v.webp" "$W/bg/bgl_$v.webp" || rollback "copy poster"; done
chown --reference="$W/bg/bg_night.webp" "$W"/bg/bgl_*.webp 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_me_more.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_me_more; assert 'bgl_fire' in wakhan_me_more.CLOSET_MAP and 'title_legend' in wakhan_me_more.CLOSET_MAP" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
D=$(code "http://127.0.0.1:10010/api/app/store/deco?u=1"); case "$D" in 404|5*|000) rollback "store/deco answers $D";; esac
E=$(code "http://127.0.0.1:10010/api/app/store/ent?u=1"); case "$E" in 404|5*|000) rollback "store/ent answers $E";; esac
V=$(code -H 'Range: bytes=0-99' "http://127.0.0.1:10010/api/app/ent/ent_car.mp4"); case "$V" in 200|206) ;; *) rollback "entrance video answers $V";; esac
P=$(code "http://127.0.0.1:10010/s/wk2/bg/bgl_fire.webp")
say "service active · store/mine $BEFORE · store/deco $D · store/ent $E · video $V · poster $P"
sleep 3; ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — closet server part installed${N}"
finish 0
