#!/usr/bin/env bash
# WAKHAN Guard — panel rev 19: admins appointed THROUGH the bot. «ترفیع» (reply) / «ترفیع سبک» / «ترفیع <لقب>» promote with a safe
# subset of rights (never «add admins», never «change info»), so «ضد خیانت» can demote a traitor at once; «تنزل»; «ادمین‌ها» lists
# every admin as امن (bot-made) or دستی (hand-made); when the owner removes a hand-made admin, a one-tap «ادمین امن کن» offer appears.
# Changes wpanel.py (rev 18 -> 19) and adds wrank.py. bot.py is NOT touched. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=99d4ec39e28305fcf5ddcf3ede7c5febf9fb3c8f
SHA_OLD=9f0034eb69da483a8df01dbbc48db7d5c3a5b94ea93e2db5efd4e744c857ec84
SHA_MOD=ed7394252e034cb8c4f4dfaf703c074c8e5e7344ca880edd381cfd77fbf05efe
SHA_RK=08e8d58e7f1b8a64fef5b9d492e5c703fd45ad0724c676286be2aafe419c82c1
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
CUR=$(sha256sum < "$APP/wpanel.py" 2>/dev/null | cut -d' ' -f1)
if [ "$CUR" = "$SHA_MOD" ] && [ "$(sha256sum < "$APP/wrank.py" 2>/dev/null | cut -d' ' -f1)" = "$SHA_RK" ]; then say "${G}PANEL19_LIVE already installed${N}"; exit 0; fi
[ "$CUR" = "$SHA_OLD" ] || { say "${R}FAIL wpanel.py on the server is not rev 18 (unexpected code) — nothing changed${N}"; exit 1; }
for f in wtag.py wremind.py wtrans.py wgames.py wstats.py wowner.py wreport.py wnewbie.py wreply.py wfch.py wlog.py wreview.py; do [ -f "$APP/$f" ] || { say "FAIL missing $f"; exit 1; }; done
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wpanel.py" "$TMP/wrank.py" "$TMP/stage/" && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wpanel.py", doraise=True)
py_compile.compile("wrank.py", doraise=True)
sys.path.insert(0, ".")
import wpanel, wrank
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 19 and wrank.RANK_REV == 1 else "FAIL"))
ok = all(wrank.matches(x) for x in ("ترفیع", "ترفیع سبک مدیر", "تنزل", "ادمین‌ها", "لیست مدیران")) and not wrank.matches("بن") and \
     wrank._parse_promote("سبک مدیر فرهنگی") == (None, "light", "مدیر فرهنگی")
print("PF words=" + ("OK" if ok else "FAIL"))
import aiogram
print("PF aiogram=%s can_be_edited=%s" % (aiogram.__version__, "yes" if "can_be_edited" in aiogram.types.ChatMemberAdministrator.model_fields else "NO"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF words=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel19-$TS"; mkdir -p "$BK"; cp -a "$APP/wpanel.py" "$BK/"; [ -f "$APP/wrank.py" ] && cp -a "$APP/wrank.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wpanel.py" "$APP/wpanel.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wrank.py" "$APP/wrank.py"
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
PW=$(grep -c "panel:\|rank:" <<< "$J")
PR=$(grep -c "panel rev 19 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') promoted_table=$(q "select count(*) from sqlite_master where name='wk_promoted'")"
  say "${G}PANEL19_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the group, reply to someone and write «ترفیع»; then «ادمین‌ها»${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB panel_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel|rank" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/wpanel.py" "$APP/"; if [ -f "$BK/wrank.py" ]; then cp -a "$BK/wrank.py" "$APP/"; else rm -f "$APP/wrank.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
