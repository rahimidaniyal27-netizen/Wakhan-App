#!/usr/bin/env bash
# WAKHAN — video profile background, server part (2026-12-11).
# Premium / Royal pick 10 s of a video; the server makes one small H.264 file + poster and checks it for nudity with
# NudeNet before anyone sees it.  NudeNet gets its OWN venv in /opt/wakhan-nudenet, so the app's packages stay as
# they are.  Changes: wakhan_shop.py (new version), wakhan_bgv.py (new), /var/lib/wakhan-bgv (new, the videos).
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=d0b47045aecdec7d
NN=/opt/wakhan-nudenet
VD=/var/lib/wakhan-bgv
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/bgv4-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_bgv.py ] && { say "STOP: wakhan_bgv.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { say "FAIL: ffmpeg / ffprobe missing (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_bgv.py check.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"

# ---- 1. the nudity checker, in its own venv (the app is not touched yet)
if [ ! -x "$NN/venv/bin/python" ]; then
  mkdir -p "$NN"; rm -rf "$NN/venv"
  python3 -m venv "$NN/venv" >"$TMP/venv.log" 2>&1 || { rm -rf "$NN/venv"; "$PY" -m venv "$NN/venv" >>"$TMP/venv.log" 2>&1; } || { say "FAIL: could not make the checker venv (nothing changed in the app): $(tail -2 $TMP/venv.log)"; finish 1; }
fi
"$NN/venv/bin/python" -m pip install -q --upgrade pip >"$TMP/pip.log" 2>&1
"$NN/venv/bin/python" -m pip install -q "nudenet>=3.4,<4" >>"$TMP/pip.log" 2>&1 || { say "FAIL: pip install nudenet (nothing changed in the app): $(tail -3 $TMP/pip.log)"; finish 1; }
install -m 644 "$TMP/check.py" "$NN/check.py"
mkdir -p "$TMP/fr" && ffmpeg -v error -f lavfi -i testsrc2=size=640x360:rate=5 -t 2 "$TMP/fr/f%02d.jpg" || { say "FAIL: ffmpeg test frames (nothing changed in the app)"; finish 1; }
CK=$(timeout 120 nice -n 10 "$NN/venv/bin/python" "$NN/check.py" "$TMP/fr" 2>/dev/null | tail -1)
echo "$CK" | grep -q '"ok": true' || { say "FAIL: checker test answered: $CK (nothing changed in the app)"; finish 1; }
say "checker ready: $CK  ($(du -sh $NN | cut -f1))"
# the exact ffmpeg steps the server uses, once, on a test video
ffmpeg -v error -f lavfi -i testsrc2=size=1280x720:rate=30 -t 4 -c:v libx264 -preset ultrafast "$TMP/t.mp4" &&
nice -n 10 ffmpeg -nostdin -v error -y -ss 0.5 -i "$TMP/t.mp4" -t 3 -map 0:v:0 -an -sn -dn -vf "scale='if(gte(iw,ih),min(960,iw),-2)':'if(gte(iw,ih),-2,min(960,ih))',fps=30,format=yuv420p,lutyuv=y='val*0.85'" \
  -c:v libx264 -preset veryfast -crf 27 -profile:v high -movflags +faststart -threads 2 "$TMP/o.mp4" || { say "FAIL: ffmpeg test (nothing changed in the app)"; finish 1; }
say "ffmpeg test OK ($(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 $TMP/o.mp4))"

# ---- 2. the app
U=$(systemctl show -p User "$SVC" | cut -d= -f2); [ -n "$U" ] || U=root
mkdir -p "$VD/tmp" && chown -R "$U" "$VD" && chmod 750 "$VD" || { say "FAIL: $VD (nothing changed in the app)"; finish 1; }
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE, service user: $U)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_bgv.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_bgv.py" "$A/wakhan_bgv.py" || rollback "copy bgv"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_bgv.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_bgv.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_bgv; assert wakhan_bgv.DIR.is_dir()" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
D=$(code "http://127.0.0.1:10010/api/app/store/deco?u=1"); case "$D" in 404|5*|000) rollback "store/deco answers $D";; esac
F=$(code "http://127.0.0.1:10010/api/app/bgv/1_1700000000.mp4")
V=$(code -H 'Range: bytes=0-99' "http://127.0.0.1:10010/api/app/ent/ent_car.mp4"); case "$V" in 200|206) ;; *) rollback "entrance video answers $V";; esac
say "service active · store/mine $BEFORE · store/bgv $B · store/deco $D · bgv file (none yet) $F · entrance video $V"
sleep 3; ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "disk free: $(df -h /var/lib | tail -1 | awk '{print $4}')"
say "${G}DONE — video background server part installed${N}"
finish 0
