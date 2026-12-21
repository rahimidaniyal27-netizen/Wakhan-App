#!/usr/bin/env bash
# WAKHAN Guard — نجوا rev 26: «زمزی» emoji in ZemZema notices + «افزودن نجوا» command + one-tap «add ZemZema» when the guard becomes admin + Premium lock/tick; logs why a helper could not be sent or removed; shows if @ZemZemaBot is in the groups. Replaces wnajwa.py; restarts guard and ZemZema.
# Replaces wnajwa.py only. Backup first; automatic rollback.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=a07759e308e67fe6e4a7e880a991ca8a9f6f515b
SHA_MOD=f801b48010e2f9b7ae10dedab9de14856e614dfd8e817bcd65e4b9ea6052b812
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
get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" || { say "FAIL download/sha"; exit 1; }
grep -q "WK_NAJWA_V3" "$APP/bot.py" || { say "FAIL najwa v3 is not installed — nothing changed"; exit 1; }
if [ -f "$APP/wnajwa.py" ] && [ "$(sha256sum < "$APP/wnajwa.py")" = "$(sha256sum < "$TMP/wnajwa.py")" ]; then say "already installed; nothing to do"; exit 0; fi
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/stage/wnajwa.py"
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wnajwa.py", doraise=True)
sys.path.insert(0, ".")
import wnajwa
print("PF compile=OK")
print("PF caption=" + ("OK" if wnajwa.NAJWA_REV == 26 else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF caption=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-najwa26-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"; [ -f "$APP/wnajwa.py" ] && cp -a "$APP/wnajwa.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wnajwa.py" "$APP/wnajwa.py"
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
ZZ=none
if systemctl cat wakhan-zemzema >/dev/null 2>&1; then
  systemctl restart wakhan-zemzema; sleep 8
  ZZ=$(systemctl is-active wakhan-zemzema)
  TB=$((TB + $(journalctl -u wakhan-zemzema --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)))
fi
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$NW" = 0 ] && [ "$ZZ" != failed ] && [ "$ZZ" != inactive ]; then
  say "zemzema=$ZZ"
  ZM=$(cd "$APP" && sudo -u "$U" "$PY" - <<'PYZ' 2>/dev/null
import json, sqlite3, urllib.request
tok = open("zemzema.token").read().strip()
out = []
for cid, t in sqlite3.connect("data/wakhan.db").execute("select chat_id, title from groups where title like '%Test%' limit 3"):
    try:
        r = urllib.request.urlopen(urllib.request.Request("https://api.telegram.org/bot%s/getChatMember" % tok,
            data=json.dumps({"chat_id": cid, "user_id": int(tok.split(":")[0])}).encode(), headers={"Content-Type": "application/json"}), timeout=15)
        out.append("%s:%s" % (t, json.load(r)["result"]["status"]))
    except urllib.error.HTTPError as e:
        out.append("%s:%s" % (t, json.load(e).get("description", "?")[:50]))
    except Exception as e:
        out.append("%s:%s" % (t, str(e)[:40]))
print(" ".join(out))
PYZ
)
  say "zemzema_in_group=$ZM"
  say "table=$(q "select count(*) from sqlite_master where name='najwa'")"
  INL=$(cd "$APP" && sudo -u "$U" "$PY" - <<'PYI' 2>/dev/null
import json, urllib.request
tok = next((l.split("=", 1)[1].strip() for l in open(".env", encoding="utf-8") if l.startswith("BOT_TOKEN=")), "")
try:
    d = json.load(urllib.request.urlopen("http://127.0.0.1:8081/bot%s/getMe" % tok, timeout=15))
    print("on" if d["result"].get("supports_inline_queries") else "off")
except Exception:
    print("?")
PYI
)
  say "inline=$INL"
  [ "$INL" = off ] && say "${Y}NEXT: @BotFather -> /setinline -> choose the bot -> type: متن نجوا…${N}"
  say "${G}NAJWA26_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB najwa_errors=$NW)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback|najwa:" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; if [ -f "$BK/wnajwa.py" ]; then cp -a "$BK/wnajwa.py" "$APP/"; else rm -f "$APP/wnajwa.py"; fi; systemctl restart "$SVC"; [ "$ZZ" != none ] && systemctl restart wakhan-zemzema; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
