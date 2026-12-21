#!/usr/bin/env bash
# WAKHAN Guard — نجوا rev 14: card pictures through signed links (web.py WK_UP_SIGNED), «✓ خوانده شد», only «خواندن نجوا» until read. Restarts guard and ZemZema.
# Replaces wnajwa.py only. Backup first; automatic rollback.
# Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=05ecb24657f5b64e3733f4cf573f92ab3ceb9d94
SHA_MOD=f1351ef77f3b40cc9172c7150c7f22705a98f0d8e2e8c100bcb371454ec30d9c
SHA_SIG=c992ebf2719fa4fa88a83d8789c319709c814a76c367e1ac67bd55dd00094aa4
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
get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" && get guardap/patch_upsig.py "$TMP/patch_upsig.py" "$SHA_SIG" || { say "FAIL download/sha"; exit 1; }
grep -q "WK_NAJWA_V3" "$APP/bot.py" || { say "FAIL najwa v3 is not installed — nothing changed"; exit 1; }
if [ -f "$APP/wnajwa.py" ] && [ "$(sha256sum < "$APP/wnajwa.py")" = "$(sha256sum < "$TMP/wnajwa.py")" ] && grep -q WK_UP_SIGNED "$APP/web.py"; then say "already installed; nothing to do"; exit 0; fi
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/stage/wnajwa.py"
SIGR=$(python3 "$TMP/patch_upsig.py" "$TMP/stage" 2>&1 | tail -1); say "web=$SIGR"
grep -q "^UPSIG_OK" <<< "$SIGR" || { say "${R}PREFLIGHT_FAIL web.py — nothing changed${N}"; exit 1; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wnajwa.py", doraise=True)
py_compile.compile("web.py", doraise=True)
sys.path.insert(0, ".")
import wnajwa
print("PF compile=OK")
print("PF caption=" + ("OK" if wnajwa.NAJWA_REV == 14 else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF caption=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-najwa14-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"; [ -f "$APP/wnajwa.py" ] && cp -a "$APP/wnajwa.py" "$BK/"; cp -a "$APP/web.py" "$BK/"
if [ ! -s "$APP/data/up.key" ]; then ( umask 077; head -c 32 /dev/urandom | od -An -tx1 | tr -d " \n" > "$APP/data/up.key" ); chown "$OWN" "$APP/data/up.key"; chmod 600 "$APP/data/up.key"; fi
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/web.py" "$APP/web.py"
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
  PT=$(cd "$APP" && sudo -u "$U" "$PY" - <<'PYP' 2>/dev/null
import glob, os, sys, urllib.request
sys.path.insert(0, ".")
import wnajwa as N
N.APP["_dir"] = "."
url = next((l.split("=", 1)[1].strip().strip('"\'') for l in open(".env", encoding="utf-8") if l.startswith("WEBAPP_URL=")), "") or "https://sub.kabulcafe.uk/wk/"
fs = sorted(glob.glob("data/zz_up/*.jpg"), key=os.path.getmtime)
uid = int(os.path.basename(fs[-1])[:-4]) if fs else 0
try:
    r = urllib.request.urlopen(N._up_url(url.rstrip("/") + "/", uid), timeout=15)
    print("%d %s %d" % (r.status, r.headers.get("Content-Type"), len(r.read())))
except Exception as e:
    print(str(e)[:60])
PYP
)
  say "picture_test=$PT"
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
  say "${G}NAJWA14_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB najwa_errors=$NW)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback|najwa:" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; cp -a "$BK/web.py" "$APP/"; if [ -f "$BK/wnajwa.py" ]; then cp -a "$BK/wnajwa.py" "$APP/"; else rm -f "$APP/wnajwa.py"; fi; systemctl restart "$SVC"; [ "$ZZ" != none ] && systemctl restart wakhan-zemzema; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
