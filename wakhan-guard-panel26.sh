#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 3 (panel 26): the full help inside the app — a «راهنما» tab with search, popular commands, every panel help
# line (8 sections, tappable commands that copy), and a «?» on each settings section that opens its help. Only wmini.py + mini.html change;
# web.py/bot.py untouched. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=16de6360fd52ae6bb613859cfb9fdf90ff7bbb34
declare -A NEW=([wmini.py]=120eeaa03640d6bada45998ab7c4db370f7483d2055d0147986bfc5413bda3e9 [mini.html]=8de4784979b23a821b6039b7c3795bd843231a0a8d1792ba8c6980bafd840ffd)
declare -A OLD=([wmini.py]=dd10d3b210f95275352022c78c504ccefa0daa2db8250085a8e37294fcc3b72d [mini.html]=a6539e01b065fa3e5815a493ab9615ea538bf7f5b25e6aa47037e2868dbc51e1)
declare -A OLD24=([wmini.py]=c89d366e6881dc726e0759906d5210b0e5b21a5edfcb7339e543341cbf7c9c8f [mini.html]=95e79270ac0e39798430573d825959ca450631670cabe6e80ddb55ffe6aa226b)
FILES="wmini.py mini.html"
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
grep -q WK_MINI_V1 "$APP/web.py" || { say "${R}FAIL web.py has no mini hook — run panel 24 first${N}"; exit 1; }
[ $done_all = 1 ] && { say "${G}PANEL26_LIVE already installed${N}"; exit 0; }
for f in $FILES; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${OLD24[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is neither the rev 24 nor the rev 25 version; nothing changed${N}"; exit 1; }; done
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $FILES; do cp "$TMP/$f" "$TMP/stage/"; done && cp -a "$APP/wkid_fonts" "$TMP/stage/"
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys, asyncio
for f in ("bot.py", "web.py", "wpanel.py", "wmini.py", "wi18n.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wmini
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 24 and wmini.MINI_REV == 3 else "FAIL"))
from aiohttp import web
import types, logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
need = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/admin", "/wk/api/s/g/{cid}/free", "/wk/api/s/g/{cid}/reply", "/wk/api/s/help", "/wk/font/{name}"]
print("PF routes=" + ("OK" if all(p in paths for p in need) else "FAIL " + ",".join(paths)))
import os
print("PF html=" + ("OK" if os.path.isfile(wmini.HTML) and "Wakhan Panel" in open(wmini.HTML, encoding="utf-8").read() else "FAIL"))
import wreply, wlog
print("PF modules=" + ("OK" if hasattr(wreply, "rows") and hasattr(wreply, "norm_key") and hasattr(wlog, "cats") and hasattr(wpanel, "_apply_preset") and hasattr(wpanel, "_listed") else "FAIL"))
hp = wmini._help_raw()
print("PF help=" + ("OK" if len(hp) == 8 and sum(len(x["lines"]) for x in hp) > 50 and all("\u27e8" not in l["html"] for x in hp for l in x["lines"]) and ("tg-emoji" in wpanel.E("mute", "x") or wpanel.E("mute", "x") == "x") else "FAIL"))
print("PF url=" + wmini.app_url())
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF routes=OK" <<< "$PF" && grep -q "PF html=OK" <<< "$PF" && grep -q "PF modules=OK" <<< "$PF" && grep -q "PF help=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel26-$TS"; mkdir -p "$BK"; for f in $FILES; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
for f in $FILES; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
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
MR=$(grep -c "mini app rev 3 at /wk/s" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/font/Vazirmatn-Regular.ttf" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
HO=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/" 2>/dev/null || echo 000)
HP=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://sub.kabulcafe.uk/wk/s" 2>/dev/null || echo 000)
say "http: page=$H1 font=$H2 api_noauth=$H3 old_page=$HO public=$HP"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ] && [ "$MR" = 1 ] && [ "$H1" = 200 ] && [ "$H2" = 200 ] && [ "$H3" = 401 ]; then
  say "${G}PANEL26_LIVE${N} backup=$BK"
  say "${Y}NEXT: close and reopen the app (☰ or «پنل») → new «راهنما» tab: search a command, tap a command to copy it; «?» on a settings section${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR mini=$MR)"
  grep -E "Error|Traceback|panel|wmini|mini app|web" <<< "$J" | tail -6 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $FILES; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
