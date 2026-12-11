#!/usr/bin/env bash
# WAKHAN — salon entrances, server part (2026-12-11)
# Changes only: wakhan_shop.py (new version) + 4 videos in <WEB>/wk2/ent/.  Backs up first, rolls back on any failure.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
OLD_SHA=1fb2470c9fe703443e227286459ccca67cb766a31526e60a9f17fc8855eb1ca9
BASE="$1"                                   # commit-pinned raw URL of the delivery folder
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/entrance-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 10 -w '%{http_code}' "$@"; }

cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -d' ' -f1)" = "$OLD_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
wk2(){ find "$@" -xdev -type d -name wk2 2>/dev/null | grep -v -i backup | while read d; do [ -d "$d/salon" ] && echo "$d"; done; }
mapfile -t WK < <(wk2 "$A")
[ "${#WK[@]}" = 0 ] && mapfile -t WK < <(wk2 ${WK_SEARCH:-/opt /srv /var/www})
[ "${#WK[@]}" = 1 ] || { say "FAIL: web folder wk2 not found exactly once (${#WK[@]}) (nothing changed)"; finish 1; }
W="${WK[0]}"; say "web: $W"

# 1) download + verify
for f in wakhan_shop.py ent_car.mp4 ent_unicorn.mp4 ent_phoenix.mp4 ent_lion.mp4 SHA256SUMS; do
  curl -fsSL -m 120 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }
done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"

# 2) backup
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
[ -d "$W/ent" ] && cp -a "$W/ent" "$BK/ent_old"
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"

rollback(){
  say "${R}ROLLBACK: $1${N}"
  cp -a "$BK/wakhan_shop.py" "$A/wakhan_shop.py"
  rm -rf "$W/ent"; [ -d "$BK/ent_old" ] && cp -a "$BK/ent_old" "$W/ent"
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"
  finish 1
}

# 3) install
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" 2>/dev/null
mkdir -p "$W/ent" && for v in car unicorn phoenix lion; do install -m 644 "$TMP/ent_$v.mp4" "$W/ent/ent_$v.mp4" || rollback "copy video"; done
chown -R --reference="$W/salon" "$W/ent" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop" ) || rollback "import"

# 4) restart + checks
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed: $(code http://127.0.0.1:10010/api/app/store/mine) (was $BEFORE)"
E=$(code "http://127.0.0.1:10010/api/app/store/ent?u=1")
case "$E" in 404|5*|000) rollback "store/ent answers $E";; esac
say "service active · store/mine $BEFORE · store/ent $E"
for v in car unicorn phoenix lion; do
  L=$(code -H 'Range: bytes=0-99' "http://127.0.0.1:10010/s/wk2/ent/ent_$v.mp4")
  P=$(code -H 'Range: bytes=0-99' "https://music.kabulcafe.uk/s/wk2/ent/ent_$v.mp4")
  say "video $v: local $L · public $P"
done
say "${G}DONE — salon entrances installed${N}"
finish 0
