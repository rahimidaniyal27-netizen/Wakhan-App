#!/usr/bin/env bash
# WAKHAN Guard — ID card v2: animated card (full profile photo, breathing zoom, rotating ring, light sweep) plus a
# designed description panel (name, username, id, join date, messages, animated 3D icons) inside the animation;
# no caption text, copy buttons; reused for 30 min. Updates wkidcard.py, wkid_icons/ and bot.py.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=f6d12cf968ecf6122a6400e2f87f75bb00dea773
SHA_PATCH=48e21b9bbb7a07927eb75fdfa21ef76568f8cf12e26dbaad039caf24a87efc62
SHA_MOD=d0e30aa9e08e428070ae8fe50266980f76cbe0f72d7958a7a0ec5d265b00e7f3
ICONS="contact:b4ea3904712ca8e77710f0957dd44421bc531c51fa69c15f20e3e57d9ccc567f id:2aacd1adaa6feb000c9d73b5c1bc3fa3af6c2b2be38b32f65943187da642902e calendar:d34a39c94d81b771894febbd9579f3f8f3ba5b984afffab73776dc0529a80c8d chat:678795e7b02b2c927454113a5580ab6a060df2fe6a2ff03f3c253f153f3c5f42"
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
mkdir -p "$TMP/icons"
for f in $ICONS; do get "guardap/idcard/icons/${f%%:*}.png" "$TMP/icons/${f%%:*}.png" "${f##*:}" || { say "FAIL icon ${f%%:*}"; exit 1; }; done
command -v ffmpeg >/dev/null || { say "FAIL ffmpeg missing"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp -a "$APP/wkid_fonts" "$TMP/stage/" && cp "$TMP/wkidcard.py" "$TMP/stage/wkidcard.py" && mkdir -p "$TMP/stage/wkid_icons" && cp "$TMP/icons/"*.png "$TMP/stage/wkid_icons/"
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
         black=False, since="1403/08/12", since_ago="2 سال", group="گروپ تست", avatar=b.getvalue())
t = time.time()
mp4, w, h = wkidcard.render_video(d, 960, 25, 3.0, False)
print("PF video=%s %.1fs %dKB %dx%d" % ("OK" if len(mp4) > 20000 and (w, h) == (960, 540) else "FAIL", time.time() - t, len(mp4) // 1024, w, h))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF video=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-idcard2-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wkidcard.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkidcard.py" "$APP/wkidcard.py"
install -d -o "$U" -g "${OWN##*:}" "$APP/wkid_icons" && install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/icons/"*.png "$APP/wkid_icons/"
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
