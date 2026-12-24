#!/usr/bin/env bash
# WAKHAN Guard — panel rev 20: full «ضد خیانت» (wbetray.py). Mass kick / ban / mute by an admin -> private warning to the group
# owner with «عزل» / «کارش درست است» / «برگرداندن»; past the hard limit the bot demotes the admin itself (bot-made admins only).
# Admin promoting/demoting admins, title/photo changes, the bot itself demoted or removed -> owner alerts with one-tap undo.
# «پشتیبان گروپ» / «بازگردانی»: daily snapshot of title, description, photo, permissions, admins, pinned message.
# Changes wpanel.py (19 -> 20), wlog.py (log lines), adds wbetray.py; one call site in bot.py (old abm_check) is switched off.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=745b53d601b2fafb430f8bf8eeb49699e1ff1621
SHA_OLD_MOD=ed7394252e034cb8c4f4dfaf703c074c8e5e7344ca880edd381cfd77fbf05efe
SHA_OLD_LG=f1506019abaacf1756d43cc7dfc93f3212089e082dbd20d223946dfb9dae72cb
SHA_MOD=f00d8c0140584510b5f79f8dbae631f6ebece112dee4ed28a8d8f9055f70fbf8
SHA_RK=08e8d58e7f1b8a64fef5b9d492e5c703fd45ad0724c676286be2aafe419c82c1
SHA_BT=e14032146b10494fd8af0d42654545e37f4d17c5a4e26d5c9cc330c95ddb80c7
SHA_LG=0675bcd8ace3d1e196b4d441dba9e4734bf977b44b8275ea93b4c16122f5e940
SHA_PATCH=91549d046cbb21d114f40915c7f8ac62040263a1067e95ee58fde3aac957c3a0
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
get guardap/wrank.py "$TMP/wrank.py" "$SHA_RK" || { say "FAIL download/sha wrank"; exit 1; }
get guardap/wbetray.py "$TMP/wbetray.py" "$SHA_BT" || { say "FAIL download/sha wbetray"; exit 1; }
get guardap/wlog.py "$TMP/wlog.py" "$SHA_LG" || { say "FAIL download/sha wlog"; exit 1; }
get guardap/patch_abm2.py "$TMP/patch_abm2.py" "$SHA_PATCH" || { say "FAIL download/sha patch"; exit 1; }
CUR=$(sha256sum < "$APP/wpanel.py" 2>/dev/null | cut -d' ' -f1); CUL=$(sha256sum < "$APP/wlog.py" 2>/dev/null | cut -d' ' -f1)
if [ "$CUR" = "$SHA_MOD" ] && [ "$CUL" = "$SHA_LG" ] && [ "$(sha256sum < "$APP/wbetray.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_BT" ] && grep -q WK_ABM_V2 "$APP/bot.py"; then say "${G}PANEL20_LIVE already installed${N}"; exit 0; fi
[ "$CUR" = "$SHA_OLD_MOD" ] || [ "$CUR" = "$SHA_MOD" ] || { say "${R}FAIL wpanel.py on the server is not rev 19 (unexpected code) — nothing changed${N}"; exit 1; }
[ "$CUL" = "$SHA_OLD_LG" ] || [ "$CUL" = "$SHA_LG" ] || { say "${R}FAIL wlog.py on the server differs from the known version — nothing changed${N}"; exit 1; }
[ "$(sha256sum < "$APP/wrank.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_RK" ] || { say "${R}FAIL wrank.py (rev 19) is not installed — run panel 19 first${N}"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wpanel.py" "$TMP/wrank.py" "$TMP/wbetray.py" "$TMP/wlog.py" "$TMP/stage/" && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PATCH=$(cd "$TMP/stage" && sudo -u "$U" python3 "$TMP/patch_abm2.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$PATCH"
grep -q "ABM2_OK" <<< "$PATCH" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
for f in ("bot.py", "wpanel.py", "wrank.py", "wbetray.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wrank, wbetray, wlog
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 20 and wbetray.BETRAY_REV == 1 else "FAIL"))
ok = all(wbetray.matches(x) for x in ("پشتیبان گروپ", "بازگردانی", "بازگردانی همه")) and not wbetray.matches("بن") and wbetray.DEF["abm_hard"] == 6
print("PF words=" + ("OK" if ok else "FAIL"))
import aiogram
from aiogram.types import FSInputFile, ChatPermissions
print("PF aiogram=%s" % aiogram.__version__)
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF words=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel20-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wpanel.py" "$APP/wlog.py" "$BK/"; [ -f "$APP/wbetray.py" ] && cp -a "$APP/wbetray.py" "$BK/"
for f in wpanel.py wbetray.py wlog.py bot.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
mkdir -p "$APP/data/gbk" && chown "$OWN" "$APP/data/gbk"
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
PW=$(grep -c "panel:\|rank:\|betray:" <<< "$J")
PR=$(grep -c "panel rev 20 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') tables=$(q "select count(*) from sqlite_master where name in ('wk_abm_ev','wk_abm_case','wk_gbackup')")/3 old_abm_off=$(grep -c WK_ABM_V2 "$APP/bot.py")"
  say "${G}PANEL20_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the group write «پشتیبان گروپ», then «بازگردانی»; the daily backup runs by itself from now on${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel|rank|betray" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/wpanel.py" "$BK/wlog.py" "$APP/"; if [ -f "$BK/wbetray.py" ]; then cp -a "$BK/wbetray.py" "$APP/"; else rm -f "$APP/wbetray.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
