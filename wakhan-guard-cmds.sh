#!/usr/bin/env bash
# WAKHAN Guard — commands: «پینگ» (real speed), «ربات» (a different reply every time) and Afghan Dari words for
# ban / mute / kick / unban / unmute (صیک، برو ایلای، چپ باش، غالمغال نکو ...). bot.py only; backup + rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=0ad33c9e095c721900004b21da20e42f897661f9
SHA_CMDS=64cfcfe2b6a4d9a78a7c54746bf5445e2bf97babd5887213413f0ac7e97e23ce
SHA_FUN=3cd58f752791458c2b2381d7e4b8fb5dfa4365e9edf0b3f65cf0177b1eccc288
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
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_fun.py" "$RAW/$CODE_COMMIT/guardap/patch_fun.py" \
  && echo "$SHA_FUN  $TMP/patch_fun.py" | sha256sum -c --quiet - \
  && curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_cmds.py" "$RAW/$CODE_COMMIT/guardap/patch_cmds.py" \
  && echo "$SHA_CMDS  $TMP/patch_cmds.py" | sha256sum -c --quiet - || { say "FAIL download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/"
P=$(python3 "$TMP/patch_fun.py" "$TMP/stage" 2>&1 | tail -1); P2=$(python3 "$TMP/patch_cmds.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P | $P2"
grep -q "^FUN_OK" <<< "$P" && grep -q "^CMDS_OK" <<< "$P2" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P" && grep -q already <<< "$P2"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile
py_compile.compile("bot.py", doraise=True)
print("PF compile=OK")
src = open("bot.py", encoding="utf-8").read()
print("PF cmds=" + ("OK" if '"پینگ": "pingms"' in src and "async def ping_cmd" in src and "WK_CMDS_V1" in src else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF cmds=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-cmds-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"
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
  say "${G}CMDS_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
