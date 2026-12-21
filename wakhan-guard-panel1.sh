#!/usr/bin/env bash
# WAKHAN Guard — panel rev 1: «راهنما» and «تنظیمات» as private in-group panels (visible only to the opener), per-admin rights
# («دسترسی مدیران»), five-state locks (آزاد/پاک/اخطار/سکوت/بن) with 8 new lock types, presets, confirm + undo, mute/ban lists,
# «پیکربندی», «حذف N», «قفل گروپ 23 تا 7», full «ویژه» (free from every lock except porn).
# Adds wpanel.py and one hook line in bot.py. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=bc1b6c6e6afc71dd041807c4a8919c4aa7418d61
SHA_MOD=4abb7a957517c3489a8d2ffe776778cd165d3ae7b3fb5b1f2177daf6075c4306
SHA_PATCH=4fd3b9531d1436f997c5b4acbc75928fb63f21871783f537b77022a184d79ef2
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
get guardap/wpanel.py "$TMP/wpanel.py" "$SHA_MOD" || { say "FAIL download/sha wpanel"; exit 1; }
get guardap/patch_panel.py "$TMP/patch_panel.py" "$SHA_PATCH" || { say "FAIL download/sha patch"; exit 1; }
if grep -q "WK_PANEL_V1" "$APP/bot.py" && [ -f "$APP/wpanel.py" ] && [ "$(sha256sum < "$APP/wpanel.py")" = "$(sha256sum < "$TMP/wpanel.py")" ]; then say "already installed; nothing to do"; exit 0; fi
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wpanel.py" "$TMP/stage/wpanel.py"
chown -R "$OWN" "$TMP"
PATCH=$(cd "$TMP/stage" && sudo -u "$U" python3 "$TMP/patch_panel.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$PATCH"
grep -q "PANEL_OK" <<< "$PATCH" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wpanel.py", doraise=True)
sys.path.insert(0, ".")
import wpanel
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 1 else "FAIL"))
print("PF locks=%d rights=%d" % (len(wpanel.LK), len(wpanel.RIGHTS)))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel1-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"; [ -f "$APP/wpanel.py" ] && cp -a "$APP/wpanel.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wpanel.py" "$APP/wpanel.py"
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
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:" <<< "$J")
PR=$(grep -c "panel rev 1 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') restrict_table=$(q "select count(*) from sqlite_master where name='wk_restrict'")"
  say "${G}PANEL1_LIVE${N} backup=$BK"
  say "${Y}NEXT: in a group type «راهنما» and «تنظیمات» (as owner), then «قفل لینک سکوت» and «دسترسی» on an admin's message${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB panel_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; if [ -f "$BK/wpanel.py" ]; then cp -a "$BK/wpanel.py" "$APP/"; else rm -f "$APP/wpanel.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
