#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 19: fixes the login (401), two layers: (1) the public web proxy drops the header X-Init and passes only
# X-Init-Data, so the login arrived empty; (2) wmanaged's gate for the old page's api rejected the new app's api. Changes wmini.py and
# mini.html only. Backup first; automatic rollback. Counts as live only after a real signed login over the public address works
# (login built on this server from the bot's own key, which is never printed; read-only requests).
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=cb167b3f487d7a36f073262053e4c80cab8d35f6
declare -A NEW=([wmini.py]=c4652258116132a90b02446d50f8ea11f40e6797083972138637a87edfa813cf [mini.html]=c29d3cbfcb234c618882e13acc13e54e0bc2a0009e576be23ac9f902f1d2b8bc)
declare -A OLD=([wmini.py]=718b81f4989bfe29a7da80800a9cfe28690b1a3beccc08e96b3a3a532cf39c20 [mini.html]=630efa939f8d5e632e2b7a5dfe8bd6722670e45c13643685cf20f36ecec25d4f)
CODE="wmini.py mini.html"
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
[ -f "$APP/wmini.py" ] && [ -f "$APP/wpanel.py" ] && [ -f "$APP/mini.html" ] && grep -q WK_TABCHI_V2 "$APP/bot.py" || { say "${R}FAIL mini 17 is not installed — run mini17 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}MINI19_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 17) version (sha ${c:0:12}); nothing changed${N}"; exit 1; }; done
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
print("PF rev=" + ("OK" if wmini.MINI_REV == 19 and wpanel.PANEL_REV == 26 and wkhyper.HYPER_REV == 4 and wtabchi.VERSION == "tabchi-v2.1" else "FAIL %s/%s/%s/%s" % (wmini.MINI_REV, wpanel.PANEL_REV, wkhyper.HYPER_REV, wtabchi.VERSION)))
print("PF api=" + ("OK" if all(callable(getattr(wmini, a, None)) for a in ("_session_token", "_session_user", "_why_401", "_user", "menu_for_chat", "_menu_for_chat")) and "menu_for_chat" in open("wpanel.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging, asyncio
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/", TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
from multidict import MultiDict as MD
w = wmini._wants_old
print("PF front=" + ("OK" if app.middlewares[0] is wmini._front and not w(MD()) and not w(MD(p="groups")) and not w(MD(p="staff")) and not w(MD(tgWebAppStartParam="gm100123")) and w(MD(p="arena")) and w(MD(p="plan")) and w(MD(p="me")) and w(MD(old="1")) and w(MD(tgWebAppStartParam="p0123456789ab")) and w(MD(tgWebAppStartParam="clean_m5")) else "FAIL"))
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
print("PF html=" + ("OK" if "Wakhan Panel" in html and "TG.close()" in html and '"X-Init-Data": INIT' in html and "function visionStats" in html else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review"} <= _t else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev api front routes session html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-mini19-$TS"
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
MR=$(grep -c "mini app rev 19 at /wk/s" <<< "$J")
PR=$(grep -c "panel rev 26 ready" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
kind(){ local b; b=$(curl -s --max-time 15 "$1" 2>/dev/null); if grep -q "Wakhan Panel" <<< "$b"; then echo new; elif [ ${#b} -gt 50000 ]; then echo old; else echo "?${#b}"; fi; }
PUB=https://sub.kabulcafe.uk/wk/
F1=$(kind "$PUB"); F2=$(kind "$PUB?p=staff"); F3=$(kind "$PUB?old=1"); F4=$(kind "$PUB?p=arena")
say "address: main=$F1 staff=$F2 (want new) old=$F3 games=$F4 (want old)"
LG=$(cd "$APP" && sudo -u "$U" timeout 90 "$PY" - <<'PYL' 2>/dev/null | grep -E '^LG'
import re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
def signed(age=20):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": own, "first_name": "check"})}
    k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
CK = {}
def get(path, init=None, cookie=None):
    r = urllib.request.Request("https://sub.kabulcafe.uk" + path, headers=dict({"User-Agent": "Mozilla/5.0"}, **dict({"X-Init-Data": init} if init else {}, **({"Cookie": cookie} if cookie else {}))))
    try:
        with urllib.request.urlopen(r, timeout=25) as x:
            c = x.headers.get("Set-Cookie") or ""
            if c.startswith("wk_s="): CK["v"] = c.split(";")[0]
            return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception as e: return 0, {}
i = signed()
a, me = get("/wk/api/s/me", i)
gs = me.get("groups") or []
b = get("/wk/api/s/g/%s" % gs[0]["id"], i)[0] if gs else -1
c = get("/wk/api/s/staff/overview", i)[0]
n = get("/wk/api/s/me")[0]; f = get("/wk/api/s/me", i[:-4] + "0000")[0]; s = get("/wk/api/s/staff/overview")[0]
k = get("/wk/api/s/me", None, CK["v"])[0] if CK.get("v") else "none"
ok = a == 200 and me.get("uid") == own and b in (200, -1) and c == 200 and (n, f, s) == (401, 401, 401)
print("LG login=%s me=%s groups=%d group=%s staff=%s | without=%s forged=%s staff_without=%s | session_cookie=%s" % ("OK" if ok else "FAIL", a, len(gs), b, c, n, f, s, k))
PYL
)
say "${LG:-LG login=FAIL (no answer)}"
LOK=0; grep -q "LG login=OK" <<< "$LG" && LOK=1
say "journal: polling=$ok tracebacks=$TB module_errors=$PW hyper_ready=$HV second_opinion_ready=$SO mini19=$MR panel26=$PR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$PR" = 1 ] && [ "$LOK" = 1 ] && [ "$F1$F2$F3$F4" = newnewoldold ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}MINI19_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را با ✕ ببند و دوباره باز کن ← باید گروپ‌هایت را ببینی${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  good=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (mini 17 restored)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
