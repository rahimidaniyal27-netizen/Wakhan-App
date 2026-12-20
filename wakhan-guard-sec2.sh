#!/usr/bin/env bash
# WAKHAN Guard — security fixes 2: raid lock kept in the database (a restart or the old notice crash can no longer
# leave a group closed; the group's own permissions come back), supergroup upgrade keeps settings/subscription/history,
# ambiguous drug words (glass, materials, medicine, cracked apps) need a sale or contact sign, faster sqlite writes.
# Touches bot.py and nsfw.py only. Backup first; any failure restores both and restarts the old bot.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=f31b3d8640454e164edcb9492c370a81a1efba84
SHA_PATCH=4933ac745696fd4c393483b12792c839d54c1e6e8502be12e6a0dd898cd22262
SHA_EDITS=e4190c7185ac82ae21adbc82afb551a1d1806bdba3fe53b5153d437950b22ded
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
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_sec2.py" "$RAW/$CODE_COMMIT/guardap/patch_sec2.py" \
  && echo "$SHA_PATCH  $TMP/patch_sec2.py" | sha256sum -c --quiet - \
  && curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/sec2_edits.json" "$RAW/$CODE_COMMIT/guardap/sec2_edits.json" \
  && echo "$SHA_EDITS  $TMP/sec2_edits.json" | sha256sum -c --quiet - || { say "FAIL patch download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/"
P=$(python3 "$TMP/patch_sec2.py" "$TMP/stage" "$TMP/sec2_edits.json" 2>&1 | tail -1); say "patch=$P"
grep -q "^SEC2_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile
for f in ("bot.py", "nsfw.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
import nsfw as N
cases = {"شیشه داریم برای پنجره": 0, "مواد موجود است برای ساختمان": 0, "دکتر برایم ترامادول نوشت": 0, "بازی کراک شده": 0,
         "شیشه داریم پیوی": 1, "ترامادول موجوده قیمت مناسب 0799123456": 1, "حشیش داریم": 1, "سلام خوبین": 0}
bad = [t for t, w in cases.items() if bool(N.bad_drug(t)) != bool(w)]
print("PF drugs=" + ("OK" if not bad else "FAIL %d" % len(bad)))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF drugs=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
RC=$(q "select count(*) from logs where kind='raid' and ts>strftime('%s','now')-30*86400")
RX=$(journalctl -u "$SVC" --since "-30 days" --no-pager -o cat 2>/dev/null | grep -c "raid lock: gt()")
say "raids_30d=$RC closed_by_old_bug=$RX"
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-sec2-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/nsfw.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/nsfw.py" "$APP/nsfw.py"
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
  TB2=$(q "select count(*) from sqlite_master where name='raid_locks'")
  say "${G}SEC2_LIVE${N} raid_table=$TB2 backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/nsfw.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
