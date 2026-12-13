#!/usr/bin/env bash
# WAKHAN — «کتابخانهٔ واخان» server (library-0040, 2026-12-13, approved 17:15): new module wakhan_library.py — artists put their own
#   songs in (rights confirmed), the team reviews them in CONTROL, songs are prepared once with ffmpeg (AAC .m4a, fast start),
#   playing for everyone, keeping (download) only for Royal — checked on the server. SoundCloud is left out of the music tab.
#   wakhan_shop.py gets only the loader lines for the new module (ctlx-0025 version + 12 lines). Own tables wkl_tracks, wkl_plays,
#   wkl_meta; files in <app>/data/wklib. wakhan_music/, wakhan_control.py, native_chat.py, wakhan_salon.py, wakhan_app.py unchanged.
# Backs up first, rolls back on any failure. Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_OK="4ea29a7edec62fc3"    # loader from ctlx-0025 (the one on the server now)
SHOP_NEW="a834d778562b3390"            # this update's loader
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/library40-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
case "$(sha wakhan_shop.py)" in "$SHOP_OK"|"$SHOP_NEW") ;; *) say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1;; esac
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_ctlx.py ] || { say "STOP: wakhan_ctlx.py missing (CONTROL part 2 is needed for the team review)"; finish 1; }
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { say "STOP: ffmpeg/ffprobe missing (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_library.py wakhan_shop.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 240 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake songs made with ffmpeg, deleted after): $CHK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
HAD_LIB=0; [ -e wakhan_library.py ] && { cp -a wakhan_library.py "$BK/"; HAD_LIB=1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"
  if [ $HAD_LIB = 1 ]; then cp -a "$BK/wakhan_library.py" "$A/"; else rm -f "$A/wakhan_library.py"; fi
  systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_library.py" "$A/wakhan_library.py" || rollback "copy library"
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
mkdir -p "$A/data/wklib/a" "$A/data/wklib/c" "$A/data/wklib/tmp" && chown -R "$OWNER" "$A/data/wklib" || rollback "files folder"
"$PY" -m py_compile "$A/wakhan_library.py" "$A/wakhan_shop.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_library" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 25); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-70 sec" --no-pager 2>/dev/null)
GL=$(echo "$LOG" | grep -o 'wakhan library: ready[^)]*' | tail -1)
[ -n "$GL" ] || rollback "library module not ready (log: $(echo "$LOG" | grep -o 'wakhan library.*' | tail -1 | cut -c1-200))"
for w in chart search resolve listen; do echo "$GL" | grep -q "$w" || rollback "music route $w not wrapped ($GL)"; done
for pair in "wakhan_salinv.py|wakhan salon invites v4" "wakhan_salonorder.py|wakhan salon order: rules" "wakhan_salonlevel.py|wakhan salon level: levels 1-15" "wakhan_seatcap.py|wakhan seat cap:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
LM=$(code "http://127.0.0.1:10010/api/app/library/mine"); case "$LM" in 404|5*|000) rollback "library/mine answers $LM";; esac
LN=$(code "http://127.0.0.1:10010/api/app/library/new"); case "$LN" in 404|5*|000) rollback "library/new answers $LN";; esac
LU=$(code -X POST "http://127.0.0.1:10010/api/app/library/upload"); case "$LU" in 404|5*|000) rollback "library/upload answers $LU";; esac
LC=$(code "http://127.0.0.1:10010/api/ctlx/library"); case "$LC" in 404|5*|000) rollback "ctlx/library answers $LC";; esac
MC=$(code "http://127.0.0.1:10010/api/app/music/chart"); case "$MC" in 404|5*|000) rollback "music/chart answers $MC";; esac
MR=$(code "http://127.0.0.1:10010/api/app/music/resolve?id=au.1"); case "$MR" in 404|5*|000) rollback "music/resolve answers $MR";; esac
AF=$(code "http://127.0.0.1:10010/api/app/library/a/wl.000000000000.m4a?l=x"); [ "$AF" = 404 ] || rollback "song file route answers $AF (expected 404 for an unknown song)"
say "service active · store/mine $BEFORE · library/mine $LM · library/new $LN · upload $LU · team list $LC · music chart $MC · resolve $MR (all need sign-in) · unknown song $AF"
say "$GL"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO) · files folder: $(ls -ld "$A/data/wklib" | awk '{print $3}') · disk free $(df -h "$A" | tail -1 | awk '{print $4}')"
ERR=$(journalctl -u "$SVC" --since "-50 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 50 s: $ERR"
say "${G}DONE — Wakhan library server installed${N}"
finish 0
