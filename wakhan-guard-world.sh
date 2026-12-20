#!/usr/bin/env bash
# WAKHAN Guard — world: «اوقات نماز / هوا / ساعت [شهر]» for any city on earth, «تنظیم شهر گروپ»; night mode,
# scheduled messages and daily counts follow the group's city. Adds wkworld.py + data/wkgeo.sqlite (GeoNames, CC BY)
# + data/wkcountries.json. bot.py gets small hooks. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=cdcbf54fa5ff49d35deecab0a30847f18e22a869
SHA_PATCH=c6388151f859e1b8bdd4eab816868d01db3eedcd27649225bf027143245ad15f
SHA_MOD=894f93ea52f1b5367391e56fe98cd9449dabdafab42b5444179f622ef3ebcb97
DATA_COMMIT=16f8720cc187991eaf2f7d315e4d937c3f39506b
SHA_GEO=3c7631c340cf65040e550071efb3e4518166a2b018509a2f874d335dd695d8c3
SHA_CTRY=d0135e25b7d126ea82934e207381170c53c4650fa713cba05d413dca290ef174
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
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$2" "$RAW/$4/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/patch_world.py "$TMP/patch_world.py" "$SHA_PATCH" "$CODE_COMMIT" && get guardap/world/wkworld.py "$TMP/wkworld.py" "$SHA_MOD" "$CODE_COMMIT" \
  && get wkgeo.sqlite.gz "$TMP/wkgeo.sqlite.gz" "$SHA_GEO" "$DATA_COMMIT" && get wkcountries.json "$TMP/wkcountries.json" "$SHA_CTRY" "$DATA_COMMIT" \
  || { say "FAIL download/sha"; exit 1; }
gunzip -f "$TMP/wkgeo.sqlite.gz" || { say "FAIL unzip"; exit 1; }
mkdir -p "$TMP/stage/data" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wkworld.py" "$TMP/stage/" && cp "$TMP/wkgeo.sqlite" "$TMP/wkcountries.json" "$TMP/stage/data/"
P=$(python3 "$TMP/patch_world.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^WORLD_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, asyncio
py_compile.compile("bot.py", doraise=True)
print("PF compile=OK")
import wkworld as W
ok = all(W.find(q) for q in ("کابل", "هرات", "تهران", "Hamburg", "لندن کانادا"))
c = W.find("کابل")
pt = W.prayer_times(c["lat"], c["lon"], __import__("datetime").date(2026, 12, 20), c["tz"], "karachi", True)
ref = {"fajr": "05:25", "sunrise": "06:55", "asr": "15:08", "maghrib": "16:46", "isha": "18:16"}
good = all(pt[k].strftime("%H:%M") == v for k, v in ref.items())
print("PF world=%s cities=%s prayer=%s" % ("OK" if ok and good else "FAIL", ok, good))
try:
    asyncio.run(W.weather_text(c))
    print("PF weather=OK")
except Exception as e:
    print("PF weather=NO (%s)" % type(e).__name__)
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF world=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-world-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkworld.py" "$APP/wkworld.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/wkgeo.sqlite" "$APP/data/wkgeo.sqlite"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/wkcountries.json" "$APP/data/wkcountries.json"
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
  say "${G}WORLD_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
