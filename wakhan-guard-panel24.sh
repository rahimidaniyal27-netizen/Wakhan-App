#!/usr/bin/env bash
# WAKHAN Guard — panel rev 24: the new mini app (wmini.py + mini.html, approved design). Served by the existing web.py at /wk/s
# (settings with switches, admins, join mode, locks, 7-day stats; sub/games tabs link to the old page). Opened from the ☰ menu button in the
# bot's private chat and with «پنل». web.py gets a 5-line hook (WK_MINI_V1); bot.py is NOT touched. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=240563ada1e7b9e2a843806f8cb4a965d14a2b40
declare -A NEW=([wpanel.py]=0f89f1eb264cece04109be65be1c3377c197c49b5b41bbb9f3c4cb88736e502f [wmini.py]=c89d366e6881dc726e0759906d5210b0e5b21a5edfcb7339e543341cbf7c9c8f
                [mini.html]=95e79270ac0e39798430573d825959ca450631670cabe6e80ddb55ffe6aa226b [patch_mini.py]=d0abf71d9435c5e5d35e5bcb42645870e6ef63592887f3bfaa328aa5e74a5c88)
OLD_WPANEL=7cd87fb54c465f356fc66c06f9eb9ec92c547afb3e28a455f6b9cdb71ab6807d
FILES="wpanel.py wmini.py mini.html"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
[ -f "$APP/web.py" ] || { say "FAIL web.py not found in $APP"; exit 1; }
[ -f "$APP/wkid_fonts/Vazirmatn-Regular.ttf" ] && [ -f "$APP/wkid_fonts/Vazirmatn-Bold.ttf" ] || { say "FAIL wkid_fonts missing (install idcard first)"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
done_all=1; for f in $FILES; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
grep -q WK_MINI_V1 "$APP/web.py" || done_all=0
[ $done_all = 1 ] && { say "${G}PANEL24_LIVE already installed${N}"; exit 0; }
c=$(sha "$APP/wpanel.py"); [ "$c" = "$OLD_WPANEL" ] || [ "$c" = "${NEW[wpanel.py]}" ] || { say "${R}FAIL wpanel.py on the server is not the rev 23 version — run panel 23 first; nothing changed${N}"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $FILES; do cp "$TMP/$f" "$TMP/stage/"; done && cp -a "$APP/wkid_fonts" "$TMP/stage/"
chown -R "$OWN" "$TMP"
PATCH=$(cd "$TMP/stage" && sudo -u "$U" "$PY" "$TMP/patch_mini.py" "$TMP/stage" 2>&1 | tail -1); say "web_patch=$PATCH"
grep -q "^MINI_OK" <<< "$PATCH" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys, asyncio
for f in ("bot.py", "web.py", "wpanel.py", "wmini.py", "wi18n.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wmini
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 24 and wmini.MINI_REV == 1 else "FAIL"))
from aiohttp import web
import types, logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
need = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/font/{name}"]
print("PF routes=" + ("OK" if all(p in paths for p in need) else "FAIL " + ",".join(paths)))
import os
print("PF html=" + ("OK" if os.path.isfile(wmini.HTML) and "Wakhan Panel" in open(wmini.HTML, encoding="utf-8").read() else "FAIL"))
print("PF url=" + wmini.app_url())
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF routes=OK" <<< "$PF" && grep -q "PF html=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel24-$TS"; mkdir -p "$BK"; for f in $FILES web.py; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
for f in $FILES web.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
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
PW=$(grep -c "panel:\|rank:\|betray:\|join:\|shield:\|i18n:\|wmini:" <<< "$J")
PR=$(grep -c "panel rev 24 ready" <<< "$J")
MR=$(grep -c "mini app rev 1 at /wk/s" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/font/Vazirmatn-Regular.ttf" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
HO=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/" 2>/dev/null || echo 000)
HP=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://sub.kabulcafe.uk/wk/s" 2>/dev/null || echo 000)
say "http: page=$H1 font=$H2 api_noauth=$H3 old_page=$HO public=$HP"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ] && [ "$MR" = 1 ] && [ "$H1" = 200 ] && [ "$H2" = 200 ] && [ "$H3" = 401 ]; then
  say "${G}PANEL24_LIVE${N} backup=$BK"
  [ "$HP" = 200 ] || say "${Y}NOTE: public https://sub.kabulcafe.uk/wk/s answered $HP — the nginx rule for /wk/ may need to pass /wk/s too${N}"
  say "${Y}NEXT: in the bot's private chat write «پنل» (or tap the ☰ menu button) → the app opens → switch a toggle on/off → close → the group's setting changed${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR mini=$MR)"
  grep -E "Error|Traceback|panel|wmini|mini app|web" <<< "$J" | tail -6 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $FILES web.py; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
