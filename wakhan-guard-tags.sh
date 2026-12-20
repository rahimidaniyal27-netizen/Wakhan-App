#!/usr/bin/env bash
# WAKHAN Guard — «تنظیم لقب ...» / «حذف لقب» by reply: member tag for members, admin title for admins.
# Adds wktags.py; bot.py gets one hook. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=f44b001bb48a502945321d29ed8582722462b145
SHA_PATCH=a74d658ed37e2374329b6f5e27ad10086a780c3956d1708b68a3f118b89b8c01
SHA_MOD=1204773ad870505c598669b8a4cdb79ab714f8aa7f546219e267b43c963dfae4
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
get guardap/patch_tags.py "$TMP/patch_tags.py" "$SHA_PATCH" && get guardap/wktags.py "$TMP/wktags.py" "$SHA_MOD" || { say "FAIL download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wktags.py" "$TMP/stage/wktags.py"
P=$(python3 "$TMP/patch_tags.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^TAGS_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile
py_compile.compile("bot.py", doraise=True)
import wktags as T
ok = T.SET.match("تنظیم لقب سرپرست") and T.DEL.match("حذف لقب") and not T.SET.match("لقب قشنگیه") and T.clean("👑 شاه") == "شاه"
print("PF compile=OK")
print("PF tags=" + ("OK" if ok else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF tags=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-tags-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wktags.py" "$APP/wktags.py"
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
  say "${G}TAGS_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
