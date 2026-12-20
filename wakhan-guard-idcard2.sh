#!/usr/bin/env bash
# WAKHAN Guard — ID card v2: animated card (the full profile photo on the card, breathing zoom, rotating ring, light
# sweep), no caption text, copy buttons; the sent animation is reused for 30 min. Updates wkidcard.py and bot.py.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=88522f04f54d258e88cc09e2c4303f66381d9951
SHA_PATCH=c470721ec29d4acb47fde26eada53737ff71433367758c5fac6e87dd7a749921
SHA_MOD=20856c7cb321973684323a9ad88c85ba0bde3ec08dd95bf9a0fac61b1efeddfc
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/patch_idcard2.py "$TMP/patch_idcard2.py" "$SHA_PATCH" && get guardap/idcard/wkidcard.py "$TMP/wkidcard.py" "$SHA_MOD" || { say "FAIL download/sha"; exit 1; }
command -v ffmpeg >/dev/null || { say "FAIL ffmpeg missing"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp -a "$APP/wkid_fonts" "$TMP/stage/" && cp "$TMP/wkidcard.py" "$TMP/stage/wkidcard.py"
P=$(python3 "$TMP/patch_idcard2.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^IDC2_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 180 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, time, io
py_compile.compile("bot.py", doraise=True)
print("PF compile=OK")
import wkidcard
from PIL import Image, ImageDraw
im = Image.new("RGB", (640, 640), (60, 90, 170)); ImageDraw.Draw(im).ellipse((200, 120, 440, 380), fill=(235, 195, 165))
b = io.BytesIO(); im.save(b, "JPEG")
d = dict(name="محمد ارشاد", username="test", uid=123456789, role="ادمین گروپ", role_kind="admin", premium=True, dc=4, msgs=1200,
         xp=600, level="نگهبان", next_level="قهرمان پامیر", level_from=500, level_to=1500, rank=3, total=90, warns=1, warn_max=3,
         black=False, since="1403/08/12", group="گروپ تست", avatar=b.getvalue())
t = time.time()
mp4, w, h = wkidcard.render_video(d)
print("PF video=%s %.1fs %dKB %dx%d" % ("OK" if len(mp4) > 20000 and (w, h) == (960, 540) else "FAIL", time.time() - t, len(mp4) // 1024, w, h))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF video=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-idcard2-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wkidcard.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkidcard.py" "$APP/wkidcard.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  say "${G}IDCARD2_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/wkidcard.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
