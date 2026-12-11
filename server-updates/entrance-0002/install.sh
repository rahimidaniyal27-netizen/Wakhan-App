#!/usr/bin/env bash
# WAKHAN — salon entrances, fix 2 (2026-12-11): serve the entrance videos from /api/app/ent/<id>.mp4
# Changes only wakhan_shop.py.  Backs up first, rolls back on any failure.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
OLD_SHA=35c39db46a4a48efcc7ac94787848186cfee5fcd92aec0e67bf4713412798f8b
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/entrance2-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -d' ' -f1)" = "$OLD_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py SHA256SUMS; do curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/wakhan_shop.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
E=$(code "http://127.0.0.1:10010/api/app/store/ent?u=1"); case "$E" in 404|5*|000) rollback "store/ent answers $E";; esac
say "service active · store/mine $BEFORE · store/ent $E"
bad=0
for v in car unicorn phoenix lion; do
  L=$(code -H 'Range: bytes=0-99' "http://127.0.0.1:10010/api/app/ent/ent_$v.mp4")
  P=$(code -H 'Range: bytes=0-99' "https://music.kabulcafe.uk/api/app/ent/ent_$v.mp4")
  T=$(curl -s -o /dev/null -m 15 -w '%{content_type}' "http://127.0.0.1:10010/api/app/ent/ent_$v.mp4")
  say "video $v: local $L · public $P · $T"
  case "$L" in 200|206) ;; *) bad=1;; esac
done
[ $bad = 0 ] || rollback "videos not served"
say "${G}DONE — entrance videos served${N}"
finish 0
