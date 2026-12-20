#!/usr/bin/env bash
# WAKHAN Guard — ID card v3 (no copy buttons, caption without quote box, fancy-font names readable, long titles fit)
# + every automatic custom emoji of the bot switched to the new 3D pack (old pack no longer used).
# Touches bot.py, wkidcard.py, wbrand_map.json, data/icons.json. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=18feee8dc6676b68b575156e9868f12479cebcd2
SHA_PATCH=d69633675e4a70d54d3cc58bd35d227a0004e820cb4c0d6c79ef47dc332c7131
SHA_MOD=ce9ad67c6711f041fcf8f987ac57dc4c749c928b73e6baf8a51c8c43e9b824cd
SHA_BRAND=b2ec8b77a390986862678058715989a4cf3267c2b46c6e976e253c9e27649972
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
get guardap/patch_idcard3.py "$TMP/patch_idcard3.py" "$SHA_PATCH" && get guardap/idcard/wkidcard.py "$TMP/wkidcard.py" "$SHA_MOD" \
  && get guardap/wkbrand_fix.py "$TMP/wkbrand_fix.py" "$SHA_BRAND" || { say "FAIL download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp -a "$APP/wkid_fonts" "$TMP/stage/" && cp "$TMP/wkidcard.py" "$TMP/stage/wkidcard.py" && cp -a "$APP/wkid_icons" "$TMP/stage/"
P=$(python3 "$TMP/patch_idcard3.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^IDC3_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
ALREADY=0; grep -q already <<< "$P" && ALREADY=1
chown -R "$OWN" "$TMP"
say "before: $(sudo -u "$U" python3 "$TMP/wkbrand_fix.py" "$APP" --check 2>&1 | tail -1)"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 180 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, time, io
py_compile.compile("bot.py", doraise=True)
print("PF compile=OK")
import wkidcard
from PIL import Image, ImageDraw
im = Image.new("RGB", (640, 640), (60, 90, 170)); ImageDraw.Draw(im).ellipse((200, 120, 440, 380), fill=(235, 195, 165))
b = io.BytesIO(); im.save(b, "JPEG")
d = dict(name="𝘈'𝘳𝘢𝘣𝘪 محمد", username="test", uid=123456789, role="امپراطور سازندهٔ واخان", role_kind="boss", premium=True, dc=4, msgs=1200,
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
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-idcard3-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wkidcard.py" "$APP/wbrand_map.json" "$APP/data/icons.json" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkidcard.py" "$APP/wkidcard.py"
BR=$(sudo -u "$U" python3 "$TMP/wkbrand_fix.py" "$APP" 2>&1 | tail -1); say "brand: $BR"
if ! grep -q "^BRAND_OK" <<< "$BR"; then cp -a "$BK/bot.py" "$BK/wkidcard.py" "$BK/wbrand_map.json" "$APP/"; cp -a "$BK/icons.json" "$APP/data/icons.json"; say "FAIL brand -> old files restored"; exit 1; fi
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
  say "after: $(sudo -u "$U" python3 "$TMP/wkbrand_fix.py" "$APP" --check 2>&1 | tail -1)"
  say "${G}IDCARD3_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/wkidcard.py" "$BK/wbrand_map.json" "$APP/"; cp -a "$BK/icons.json" "$APP/data/icons.json"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
