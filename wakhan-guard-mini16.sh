#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 16 / panel rev 26: bot.py's /start gives the chat a per-chat «پنل» menu button that opens the OLD web app;
# a per-chat button beats the default one, so after every private /start the button is pointed back at the new mini app (/wk/s).
# Changes wmini.py and wpanel.py only. Backup first; automatic rollback on any failure.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=5debea1dc4130a6fd61c0597b25a108d4a779d3e
declare -A NEW=([wmini.py]=d832885fdb209c8f8ebbc413f91c74e1739d67cde39cbc88a87b8deb013ecde1 [wpanel.py]=4cc64d9bc218a27f4e6f3ae03013641c77a85a557977ac622874a0c97b1a0de3)
declare -A OLD=([wmini.py]=25b46b30a96b4ff91ff9e9fce06c20b2f3fb6a4c6066254d6a7a3cd8fb518e56 [wpanel.py]=4dfb1f9b43cebeccf063ca2ae49ce5e2ed225b2e3da7f9dc875833b6306924e1)
CODE="wmini.py wpanel.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/AQ\.[0-9A-Za-z_.-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
MD="$APP/models"
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
[ -f "$APP/wmini.py" ] && [ -f "$APP/wpanel.py" ] && [ -f "$APP/mini.html" ] && grep -q WK_TABCHI_V2 "$APP/bot.py" || { say "${R}FAIL mini 15 is not installed — run mini15 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}MINI16_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 15) version (sha ${c:0:12}); nothing changed${N}"; exit 1; }; done
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$APP/mini.html" "$TMP/stage/" && for f in $CODE; do cp "$TMP/$f" "$TMP/stage/"; done
cp -a "$APP/wkid_fonts" "$TMP/stage/" 2>/dev/null || true
for m in siglip2v.onnx siglip2so.onnx hv_text.npz hv_text_so400m.npz; do ln -s "$MD/$m" "$TMP/stage/models/$m"; done
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 200 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import py_compile, sys, os, time
for f in ("wmini.py", "wpanel.py", "wkhyper.py", "wtabchi.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wpanel, wkhyper, wtabchi
print("PF rev=" + ("OK" if wmini.MINI_REV == 16 and wpanel.PANEL_REV == 26 and wkhyper.HYPER_REV == 4 and wtabchi.VERSION == "tabchi-v2.1" else "FAIL %s/%s/%s/%s" % (wmini.MINI_REV, wpanel.PANEL_REV, wkhyper.HYPER_REV, wtabchi.VERSION)))
print("PF api=" + ("OK" if all(callable(getattr(wmini, a, None)) for a in ("_session_token", "_session_user", "_why_401", "_user", "menu_for_chat", "_menu_for_chat")) and "menu_for_chat" in open("wpanel.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging, asyncio
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/", TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
req = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/queue", "/wk/api/s/help"]
print("PF routes=" + ("OK" if all(p in paths for p in req) else "FAIL"))
tok = wmini._session_token({"id": 7, "first_name": "T"})
class R:
    def __init__(self, init, cookie):
        self.headers = {"X-Init": init}; self.query = {}; self.cookies = {"wk_s": cookie} if cookie else {}; self.path = "/wk/api/s/me"
async def t():
    a = await wmini._user(R("ok", None)); b = await wmini._user(R("stale", tok))
    try:
        await wmini._user(R("stale", tok[:-3] + "xyz")); bad = False
    except web.HTTPUnauthorized:
        bad = True
    try:
        await wmini._user(R("", None)); none = False
    except web.HTTPUnauthorized:
        none = True
    return a["id"] == 7 and b["id"] == 7 and bool(b.get("session")) and bad and none
print("PF session=" + ("OK" if asyncio.run(t()) else "FAIL"))
html = open(wmini.HTML, encoding="utf-8").read()
print("PF html=" + ("OK" if "Wakhan Panel" in html and "TG.close()" in html and "function visionStats" in html else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review"} <= _t else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev api routes session html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-mini16-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do cp -a "$APP/$f" "$BK/" || bk_ok=0; done
for f in $CODE; do [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ for f in $CODE; do cp -a "$BK/$f" "$APP/$f"; chown "$OWN" "$APP/$f"; done; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f" || inst_ok=0; done
[ $inst_ok = 1 ] || { rollback; say "${R}FAIL install; old files restored${N}"; exit 1; }
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
for i in $(seq 1 60); do journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "second opinion (ready|unavailable)|hyper vision unavailable" >/dev/null && break; sleep 2; done; sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing\|tabchi:" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 4)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 16 at /wk/s" <<< "$J")
PR=$(grep -c "panel rev 26 ready" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
say "journal: polling=$ok tracebacks=$TB module_errors=$PW hyper_ready=$HV second_opinion_ready=$SO mini16=$MR panel26=$PR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$PR" = 1 ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}MINI16_LIVE${N} backup=$BK"
  say "${Y}بعدی: در چت ربات /start بزن، 5 ثانیه صبر کن، بعد دکمهٔ «پنل» → باید مینی‌اپ تازه (قرمز) باز شود${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  good=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (mini 15 / panel 25 restored)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
