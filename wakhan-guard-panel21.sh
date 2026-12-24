#!/usr/bin/env bash
# WAKHAN Guard — panel rev 21: «ورود با تأیید» (wjoin.py). The group's link becomes a join request; before anyone enters, the bot
# checks the blacklist and the profile photo, then runs a small emoji captcha in its private chat (mode «کپچا») or sends the owner
# a card with «تأیید» / «رد» (mode «دستی»). Approved people skip the in-group captcha; unanswered requests are declined after 30 min.
# Changes wpanel.py (20 -> 21), wlog.py, adds wjoin.py; bot.py: chat_join_request added to allowed_updates + captcha skip (patch_join.py).
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=09f98d09eecd0130f5fb9d1b7f609cb4e3fd71b8
SHA_OLD_MOD=f00d8c0140584510b5f79f8dbae631f6ebece112dee4ed28a8d8f9055f70fbf8
SHA_OLD_LG=0675bcd8ace3d1e196b4d441dba9e4734bf977b44b8275ea93b4c16122f5e940
SHA_MOD=a8d68f1866b4362f0bdec61c8877dad3811a6f4ed80dd2b9a7c5a33bc539db42
SHA_RK=08e8d58e7f1b8a64fef5b9d492e5c703fd45ad0724c676286be2aafe419c82c1
SHA_BT=e14032146b10494fd8af0d42654545e37f4d17c5a4e26d5c9cc330c95ddb80c7
SHA_LG=29e944af9c0880a8954c1e5184e0fad45dcdc3ef99be19b78a4d791a9f055f7c
SHA_JN=7f5afeeb81b5eaf1898386a80f1cd44010585b04bbc72b43a2aa201ad811c774
SHA_PATCH=b6bf047256f938fec1f626ef94a3a58378113c8900c6909784200ff7a7ad1819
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
get guardap/wjoin.py "$TMP/wjoin.py" "$SHA_JN" || { say "FAIL download/sha wjoin"; exit 1; }
get guardap/patch_join.py "$TMP/patch_join.py" "$SHA_PATCH" || { say "FAIL download/sha patch"; exit 1; }
CUR=$(sha256sum < "$APP/wpanel.py" 2>/dev/null | cut -d' ' -f1); CUL=$(sha256sum < "$APP/wlog.py" 2>/dev/null | cut -d' ' -f1)
if [ "$CUR" = "$SHA_MOD" ] && [ "$CUL" = "$SHA_LG" ] && [ "$(sha256sum < "$APP/wjoin.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_JN" ] && grep -q WK_JOIN_V1 "$APP/bot.py"; then say "${G}PANEL21_LIVE already installed${N}"; exit 0; fi
[ "$CUR" = "$SHA_OLD_MOD" ] || [ "$CUR" = "$SHA_MOD" ] || { say "${R}FAIL wpanel.py on the server is not rev 20 (unexpected code) — nothing changed${N}"; exit 1; }
[ "$CUL" = "$SHA_OLD_LG" ] || [ "$CUL" = "$SHA_LG" ] || { say "${R}FAIL wlog.py on the server differs from the known version — nothing changed${N}"; exit 1; }
[ "$(sha256sum < "$APP/wrank.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_RK" ] && [ "$(sha256sum < "$APP/wbetray.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_BT" ] || { say "${R}FAIL rev 20 modules are not installed — run panel 20 first${N}"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wpanel.py" "$TMP/wrank.py" "$TMP/wbetray.py" "$TMP/wjoin.py" "$TMP/wlog.py" "$TMP/stage/" && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PATCH=$(cd "$TMP/stage" && sudo -u "$U" python3 "$TMP/patch_join.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$PATCH"
grep -q "JOIN_OK" <<< "$PATCH" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
for f in ("bot.py", "wpanel.py", "wrank.py", "wbetray.py", "wjoin.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wrank, wbetray, wjoin, wlog
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 21 and wjoin.JOIN_REV == 1 else "FAIL"))
ok = all(wjoin.matches(x) for x in ("ورود با تأیید", "ورود با تایید روشن", "ورود با تأیید دستی", "ورود با تأیید خاموش")) and not wjoin.matches("ورود")
src = open("bot.py", encoding="utf-8").read()
print("PF words=" + ("OK" if ok else "FAIL"))
print("PF botpy=" + ("OK" if '"chat_join_request"' in src and "_wjoin_passed" in src else "FAIL"))
import aiogram
from aiogram.types import ChatJoinRequest
print("PF aiogram=%s" % aiogram.__version__)
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF words=OK" <<< "$PF" && grep -q "PF botpy=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel21-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wpanel.py" "$APP/wlog.py" "$BK/"; [ -f "$APP/wjoin.py" ] && cp -a "$APP/wjoin.py" "$BK/"
for f in wpanel.py wjoin.py wlog.py bot.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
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
PW=$(grep -c "panel:\|rank:\|betray:\|join:" <<< "$J")
PR=$(grep -c "panel rev 21 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') join_table=$(q "select count(*) from sqlite_master where name='wk_join'") botpy=$(grep -c "WK_JOIN_V1\|\"chat_join_request\"" "$APP/bot.py")/2"
  say "${G}PANEL21_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the group write «ورود با تأیید روشن» and share the link it gives${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel|rank|betray|join" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/wpanel.py" "$BK/wlog.py" "$APP/"; if [ -f "$BK/wjoin.py" ]; then cp -a "$BK/wjoin.py" "$APP/"; else rm -f "$APP/wjoin.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
