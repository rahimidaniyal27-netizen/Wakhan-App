#!/usr/bin/env bash
# WAKHAN Guard — «ایدی» answers with the WAKHAN ID card image (avatar, role, messages, rank, warns, level bar).
# Adds wkidcard.py + Vazirmatn fonts (OFL), cairocffi in the venv; bot.py gets one hook (old text card = fallback).
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=b4c239a7a1d0b245ea3a0d69d1509cb54a1af645
SHA_PATCH=d20b4e16bce1d6e512a02180c9c746b01750ccfdc33a9e82275f63c16e56b1e6
SHA_CARD=e2f4d3197b368693d8320128c306e882b8259c346ce6f59bfc9a20d4f771c7fc
FONTS="Regular:b69fd4c680b8f3f225feabcc655a2c585d97627b8f5f5c0f9985e894069f3a56 Medium:b986623e4ddef10755e04be39f8ea7bcb1dc08bfe8dd0aa6af395736f256ad4a Bold:f635fdbea28f265de395ba83b4b1570dcf2f58d13c65469e61903b1c2d2ae723 Black:df4e257be9de1574d11ba2970c69228a7db24174913ff7f776bbf00a9aa5dc1b"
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
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 90 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/patch_idcard.py "$TMP/patch_idcard.py" "$SHA_PATCH" && get guardap/idcard/wkidcard.py "$TMP/wkidcard.py" "$SHA_CARD" || { say "FAIL download/sha"; exit 1; }
mkdir -p "$TMP/fonts"
for f in $FONTS; do get "guardap/idcard/fonts/Vazirmatn-${f%%:*}.ttf" "$TMP/fonts/Vazirmatn-${f%%:*}.ttf" "${f##*:}" || { say "FAIL font ${f%%:*}"; exit 1; }; done
# drawing library: system cairo + cairocffi in the bot's venv
if ! ldconfig -p | grep -q "libcairo.so.2"; then DEBIAN_FRONTEND=noninteractive apt-get install -y -q libcairo2 >/dev/null 2>&1 || { say "FAIL apt libcairo2"; exit 1; }; fi
{ sudo -u "$U" "$APP/venv/bin/pip" install -q --disable-pip-version-check cairocffi arabic-reshaper python-bidi >/dev/null 2>&1 || "$APP/venv/bin/pip" install -q --disable-pip-version-check cairocffi arabic-reshaper python-bidi >/dev/null 2>&1; } || { say "FAIL pip cairocffi"; exit 1; } || { say "FAIL pip cairocffi"; exit 1; }
mkdir -p "$TMP/stage/wkid_fonts" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wkidcard.py" "$TMP/stage/" && cp "$TMP/fonts/"*.ttf "$TMP/stage/wkid_fonts/"
P=$(python3 "$TMP/patch_idcard.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^IDC_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, time
py_compile.compile("bot.py", doraise=True)
print("PF compile=OK")
from PIL import features, Image
import io, wkidcard
t = time.time()
png = wkidcard.render(dict(name="محمد ارشاد", username="test", uid=123456789, role="ادمین گروپ", role_kind="admin", premium=True,
                           dc=4, msgs=1200, xp=600, level="نگهبان", next_level="قهرمان پامیر", level_from=500, level_to=1500,
                           rank=3, total=90, warns=1, warn_max=3, black=False, since="1403/08/12", group="گروپ تست", avatar=None))
im = Image.open(io.BytesIO(png))
print("PF card=%s %dms raqm=%s" % ("OK" if im.size == (1280, 720) else "FAIL", (time.time() - t) * 1000, features.check("raqm")))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF card=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-idcard-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkidcard.py" "$APP/wkidcard.py"
install -d -o "$U" -g "${OWN##*:}" "$APP/wkid_fonts" && install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkid_fonts/"*.ttf "$APP/wkid_fonts/"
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
  say "${G}IDCARD_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
