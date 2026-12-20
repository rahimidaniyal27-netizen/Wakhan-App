#!/usr/bin/env bash
# WAKHAN Guard — نجوا v2: whispers written and read inside the group (Telegram ephemeral messages, Bot API 10.3+).
# Adds wnajwa.py and one hook in bot.py.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=e7ad770062d8d498aae5b138620cd8164e3df011
SHA_PATCH=9f8d29507544cc321b75b383e32f5c62d06f0e8eec1808e17c8e1168e9f33787
SHA_MOD=8998eab9afef7a534718abbaf9146e0ff78895fd7afcd1dc8b133794913c116c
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
get guardap/patch_najwa.py "$TMP/patch_najwa.py" "$SHA_PATCH" && get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" || { say "FAIL download/sha"; exit 1; }
# private (ephemeral) messages need a Bot API server 10.3 or newer
BIN=$(systemctl show -p ExecStart telegram-bot-api 2>/dev/null | grep -o 'path=[^ ;]*' | head -1 | cut -d= -f2)
[ -x "${BIN:-}" ] || BIN=$(command -v telegram-bot-api || true)
VER=$("${BIN:-false}" --version 2>&1 | grep -o '[0-9]\+\.[0-9]\+' | head -1)
say "botapi=${VER:-?}"
python3 -c 'import sys;v=tuple(map(int,sys.argv[1].split(".")));sys.exit(0 if v>=(10,3) else 1)' "${VER:-0.0}" || { say "${R}FAIL Bot API server is older than 10.3 — nothing changed${N}"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/stage/wnajwa.py"
P=$(python3 "$TMP/patch_najwa.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^NAJWA_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wnajwa.py", doraise=True)
sys.path.insert(0, ".")
import wnajwa
print("PF compile=OK")
print("PF caption=" + ("OK" if "WK_NAJWA_V2" in open("bot.py", encoding="utf-8").read() else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF caption=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-najwa-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"; [ -f "$APP/wnajwa.py" ] && cp -a "$APP/wnajwa.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wnajwa.py" "$APP/wnajwa.py"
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
NW=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c "najwa:")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$NW" = 0 ]; then
  say "table=$(q "select count(*) from sqlite_master where name='najwa'")"
  say "${G}NAJWA_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB najwa_errors=$NW)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback|najwa:" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; if [ -f "$BK/wnajwa.py" ]; then cp -a "$BK/wnajwa.py" "$APP/"; else rm -f "$APP/wnajwa.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
