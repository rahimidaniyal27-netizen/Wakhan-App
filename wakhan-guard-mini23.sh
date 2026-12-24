#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 23 (works on top of rev 19-22 and contains everything of them): Telegram Stars instead of dollar and euro
# (shop, bot price card; the old page's shop leads to the new one), the group chooser on top of the protection page, the lower bar keeps its
# place when the keyboard opens. Changes wmini.py, mini.html, wmini_tr.py, two font files and small marked places in bot.py, wowner.py,
# wmenu.py, index.html. Backup first; automatic rollback; a real signed login over the public address must work (built on this server from
# the bot's own key, which is never printed; read-only requests, no order is created).
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=a5603ee1e48bbf23e29e4112bba3821a3428d4ae
declare -A NEW=([wmini.py]=b819cf185d5da3528ce6017c0e3d3b982bb669d07aff37f5c6efd05d3a08b3ac [mini.html]=c19cae1e5526264b2f7569cd75f967f99700add5f5210dd4cfdfe4482200c475 [wmini_tr.py]=497f674a1b7bca20d903949b02df5bc9ec1d3ecf7674de2641eaa340c162e68c [patch_cover.py]=8d0f2e53aca529a077109f219290d534b912c35e1cf414a137db08c9726476d7 [patch_stars.py]=a863c2c4bbe03287de41e324d84ebd429f065dd00304bc5172526e5e2c597dc3 [wk-r1.woff2]=2d1433560e813594a672c6d0de31a6a70f0e9120963ed14c4d4945f0b980d5e4 [wk-b1.woff2]=594b1de446039717285a0c4cad9dc55fa790b64a4f2dc67b66366b22b5184fec)
declare -A OLD=([wmini.py]=034cfb652eedc0de64feee5bc940c3084820ca44f44d874830c93dc083c50183 [mini.html]=fd94c513375c9462819e126492eb6b59eb6761405975db1e0323fb41ac33ab7e)
declare -A OLD20=([wmini.py]=ef1a32877fbb2ba76deedceefdc53a69b3894a6f65a0ea20d4b6afaadf39c235 [mini.html]=a3a564e72ec4491c192cd94489d05d28eee27d57737a7e2547381dbc3eab4c5a [wmini_tr.py]=75a782fbfb3b7e2f08e7b69eb10683d2ed29cdcd3cbf04094a734e76641321ad)
declare -A OLD21=([wmini.py]=64c4e0c8350ee0220bf08a379d70b98a4b968e44d7ef12e21f9fdb1a46bb9ab0 [mini.html]=3a189892f9b76f3d6e75b2e8ae44178ca270e0cc16b6f97b596739bc665f1cc8 [wmini_tr.py]=7ca84471074d3e4546fc7d96eb6ccb302b219ceaba9846ab0d169510419ee9b3)
declare -A OLD22=([wmini.py]=8606a0ea5d4babad8e62212d31817a075024a10a85a6cfaa1c11b2b900ea1c09 [mini.html]=58e6676761b86288c020d3ebdba692f4d3f5ad50ad6e1d0ce616ba781242ef1a [wmini_tr.py]=b1e64b6afd252bfdc30c970a620dc54482fcbcb927299c8c90b7372a8a6835cc)
CODE="wmini.py mini.html wmini_tr.py"
PATCHED="bot.py wowner.py wmenu.py index.html"
declare -A MARK=([bot.py]=WK_COVER_V1 [wowner.py]=WK_COVER_V1 [index.html]=WK_STARS_V1 [wmenu.py]=prices)
FONTS="wk-r1.woff2 wk-b1.woff2"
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
[ -f "$APP/wmini.py" ] && [ -f "$APP/wpanel.py" ] && [ -f "$APP/mini.html" ] && grep -q WK_TABCHI_V2 "$APP/bot.py" || { say "${R}FAIL mini 19 is not installed — run mini19 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done; for f in $PATCHED; do grep -q "${MARK[$f]}" "$APP/$f" || done_all=0; done
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}MINI23_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ -z "$c" ] && [ "$f" = wmini_tr.py ] && continue; [ "$c" = "${OLD[$f]:-none}" ] || [ "$c" = "${OLD20[$f]}" ] || [ "$c" = "${OLD21[$f]}" ] || [ "$c" = "${OLD22[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 19-22) version (sha ${c:0:12}); nothing changed${N}"; exit 1; }; done
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$APP/mini.html" "$APP/index.html" "$TMP/stage/" && for f in $CODE; do cp "$TMP/$f" "$TMP/stage/"; done
CV=$("$PY" "$TMP/patch_cover.py" "$TMP/stage/bot.py" "$TMP/stage/wowner.py" 2>&1 | tail -1); say "patch: ${CV:0:120}"
case "$CV" in COV_OK*) ;; *) say "${R}FAIL list filter could not be applied; nothing changed${N}"; exit 1;; esac
SV=$("$PY" "$TMP/patch_stars.py" "$TMP/stage/wmenu.py" "$TMP/stage/index.html" 2>&1 | tail -1); say "patch: ${SV:0:120}"
case "$SV" in STARS_OK*) ;; *) say "${R}FAIL the old shop could not be linked to the new one; nothing changed${N}"; exit 1;; esac
[ -d "$APP/wkid_fonts" ] || { say "${R}FAIL font folder is missing; nothing changed${N}"; exit 1; }
cp -a "$APP/wkid_fonts" "$TMP/stage/"; for f in $FONTS; do cp "$TMP/$f" "$TMP/stage/wkid_fonts/"; done
for m in siglip2v.onnx siglip2so.onnx hv_text.npz hv_text_so400m.npz; do ln -s "$MD/$m" "$TMP/stage/models/$m"; done
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 200 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import py_compile, sys, os, time
for f in ("wmini.py", "wmini_tr.py", "bot.py", "wowner.py", "wmenu.py", "wpanel.py", "wkhyper.py", "wtabchi.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wpanel, wkhyper, wtabchi
print("PF rev=" + ("OK" if wmini.MINI_REV == 23 and wpanel.PANEL_REV == 26 and wkhyper.HYPER_REV == 4 and wtabchi.VERSION == "tabchi-v2.1" else "FAIL %s/%s/%s/%s" % (wmini.MINI_REV, wpanel.PANEL_REV, wkhyper.HYPER_REV, wtabchi.VERSION)))
print("PF api=" + ("OK" if all(callable(getattr(wmini, a, None)) for a in ("_session_token", "_session_user", "_why_401", "_user", "menu_for_chat", "_menu_for_chat")) and "menu_for_chat" in open("wpanel.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging, asyncio
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/", TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
from multidict import MultiDict as MD
w = wmini._wants_old
print("PF front=" + ("OK" if app.middlewares[0] is wmini._front and not w(MD()) and not w(MD(p="groups")) and not w(MD(p="staff")) and not w(MD(tgWebAppStartParam="gm100123")) and w(MD(p="arena")) and not w(MD(p="plan")) and w(MD(p="me")) and w(MD(old="1")) and w(MD(tgWebAppStartParam="p0123456789ab")) and w(MD(tgWebAppStartParam="clean_m5")) else "FAIL"))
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
async def t2():
    tk = await wmini._user(R("wks:" + tok, None))
    try:
        await wmini._user(R("wks:" + tok[:-3] + "xyz", None)); return False
    except web.HTTPUnauthorized:
        return tk["id"] == 7
print("PF saved_login=" + ("OK" if asyncio.run(t2()) else "FAIL"))
import wmini_tr, wi18n
html_ = open(wmini.HTML, encoding="utf-8").read()
print("PF languages=" + ("OK" if all(set(wmini.UI) <= set(wmini_tr.UI[l]) for l in ("ps", "en")) and all(hasattr(wi18n, a) for a in ("_template", "_fill", "_get", "_h", "FA_LETTERS", "PS_LETTERS")) and wmini_tr.label("ضد پورن", "en") == "Anti-porn" else "FAIL"))
print("PF fonts=" + ("OK" if all(open("wkid_fonts/" + f, "rb").read(4) == b"wOF2" for f in ("wk-r1.woff2", "wk-b1.woff2")) else "FAIL"))
wmini._COV[-5] = ("out", 1); wmini._COV[-6] = ("in", 1)
print("PF hidden_groups=" + ("OK" if not wmini.covered(-5) and wmini.covered(-6) and wmini.covered(-7) and "WK_COVER_V1" in open("bot.py", encoding="utf-8").read() and "/wk/gp/{cid}/{uid}/{sig}" in paths and hasattr(wpanel, "_ADMS") else "FAIL"))
import ast
_fn = {n.name for n in ast.parse(open("web.py", encoding="utf-8").read()).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
print("PF shop=" + ("OK" if {"pricing", "quote", "methods_on", "porn_amount", "order", "receipt", "promo_check", "check_init", "sub_of"} <= _fn and "/wk/api/s/shop" in paths and "/wk/api/s/shop/{act}" in paths and "USD" not in wmini.SHOP_CUR and "XTR" in wmini.SHOP_CUR and "WK_STARS_V1" in open("index.html", encoding="utf-8").read() and "function pickGroup" in html_ else "FAIL"))
print("PF session=" + ("OK" if asyncio.run(t()) else "FAIL"))
html = open(wmini.HTML, encoding="utf-8").read()
print("PF html=" + ("OK" if "Wakhan Panel" in html and "TG.close()" in html and '"X-Init-Data": init' in html and "function setLang" in html and 'type="time"' not in html and "function visionStats" in html else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review"} <= _t else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev api front routes saved_login languages fonts hidden_groups shop session html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- speed over the public address, before and after (same requests; the login is built here and never printed)
cat > "$TMP/speed.py" <<'PYS'
import re, sys, json, time, hmac, hashlib, urllib.parse, urllib.request
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": own, "first_name": "check"})}
k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
init = urllib.parse.urlencode(d)
def get(path, auth=True, enc=None):
    t = time.perf_counter()
    h = {"User-Agent": "Mozilla/5.0"}
    if auth: h["X-Init-Data"] = init
    if enc: h["Accept-Encoding"] = enc
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, headers=h), timeout=40) as r:
            b = r.read(); return int((time.perf_counter() - t) * 1000), b, r.headers.get("Content-Encoding") or "plain"
    except Exception: return -1, b"", "-"
a, b, _ = get("/wk/api/s/me")
try: gid = json.loads(b)["groups"][0]["id"]
except Exception: gid = None
m = sorted(get("/wk/api/s/me")[0] for _ in range(3))[1]
g = sorted(get("/wk/api/s/g/%s" % gid)[0] for _ in range(3))[1] if gid else -1
p, pb, pe = get("/wk/", False, "gzip, br")
print("SP %s: first_open=%dms home=%dms group=%dms page=%dms/%dKB/%s" % (sys.argv[1], a, m, g, p, len(pb) // 1024, pe))
PYS
chown "$OWN" "$TMP/speed.py"
speed(){ (cd "$APP" && sudo -u "$U" timeout 200 "$PY" "$TMP/speed.py" "$1" 2>/dev/null | grep '^SP' || echo "SP $1: no answer"); }
SPT=$(date '+%Y-%m-%d %H:%M:%S')
SP0=$(speed before)
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-mini23-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE $PATCHED; do [ -f "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" || bk_ok=0; done
for f in $CODE $PATCHED; do [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ for f in $CODE $PATCHED; do [ -f "$BK/$f" ] || continue; cp -a "$BK/$f" "$APP/$f"; chown "$OWN" "$APP/$f"; done; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $FONTS; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wkid_fonts/$f" "$APP/wkid_fonts/$f" || inst_ok=0; done
for f in $CODE; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f" || inst_ok=0; done
for f in $PATCHED; do cat "$TMP/stage/$f" > "$APP/$f" && [ "$(sha "$TMP/stage/$f")" = "$(sha "$APP/$f")" ] || inst_ok=0; done
[ $inst_ok = 1 ] || { rollback; say "${R}FAIL install; old files restored${N}"; exit 1; }
sleep 2      # journalctl counts whole seconds: lines of the OLD version (it complains once per left group on every opening) must not be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
OLDN=$(journalctl -u "$SVC" --since "$SPT" --until "$SINCE" --no-pager -o cat 2>/dev/null | grep -cE "panel: admins -?[0-9]+:")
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
GONE_RX='panel: admins -?[0-9]+: .*(Forbidden|kicked|not a member|chat not found|deleted|deactivated|upgraded)'      # Telegram's answer about a group without the bot: no module error
PL=$(grep "panel:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing\|tabchi:" <<< "$J" | grep -vE "$GONE_RX")
PW=$(grep -c . <<< "$PL"); GN=$(grep -cE "$GONE_RX" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 4)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 23 at /wk/s" <<< "$J")
PR=$(grep -c "panel rev 26 ready" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
for i in $(seq 1 30); do GL=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -o "mini groups: .*" | tail -1); [ -n "$GL" ] && break; sleep 2; done
kind(){ local b; b=$(curl -s --max-time 15 "$1" 2>/dev/null); if grep -q "Wakhan Panel" <<< "$b"; then echo new; elif [ ${#b} -gt 50000 ]; then echo old; else echo "?${#b}"; fi; }
PUB=https://sub.kabulcafe.uk/wk/
F1=$(kind "$PUB"); F2=$(kind "$PUB?p=staff"); F3=$(kind "$PUB?old=1"); F4=$(kind "$PUB?p=arena"); F5=$(kind "$PUB?p=plan")
say "address: main=$F1 staff=$F2 plan=$F5 (want new) old=$F3 games=$F4 (want old)"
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
tk = me.get("tok") or ""
k = get("/wk/api/s/me", "wks:" + tk)[0] if tk else 0
kf = get("/wk/api/s/me", "wks:" + tk[:-3] + "xyz")[0] if tk else 0
pu = next((g["photo"] for g in gs if g.get("photo")), None)
def raw(path):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, b""
    except Exception: return 0, b""
ps, pb = raw(pu) if pu else (0, b"")
fo = raw("/wk/font/wk-r1.woff2")
sh, sd = get("/wk/api/s/shop", i); sn = get("/wk/api/s/shop")[0]
ok = (k, kf) == (200, 401) and sh == 200 and sn == 401 and fo[1][:4] == b"wOF2" and a == 200 and me.get("uid") == own and b in (200, -1) and c == 200 and (n, f, s) == (401, 401, 401)
print("LG login=%s me=%s groups=%d group=%s staff=%s | without=%s forged=%s staff_without=%s | saved_login=%s forged_saved=%s photo=%s font=%s | shop=%s groups=%d (owner %d) currencies=%s month=%s without=%s" % ("OK" if ok else "FAIL", a, len(gs), b, c, n, f, s, k, kf, ("%s/%dB" % (ps, len(pb))) if pu else "none", fo[0], sh, len(sd.get("groups") or []), sum(1 for g in sd.get("groups") or [] if g.get("own")), ",".join(sd.get("cur") or []) or "none", (sd.get("table") or {}).get("AFN", [[0]])[0][0], sn))
PYL
)
say "${LG:-LG login=FAIL (no answer)}"
say "$SP0"; say "$(speed after)"
say "${GL:-mini groups: not reported yet}"
HG=$(cd "$APP" && sudo -u "$U" "$PY" - <<'PYH' 2>/dev/null
import sqlite3
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
r = c.execute("select g.title, g.chat_id from groups g join wk_cover k on k.chat_id=g.chat_id where k.state='out' order by g.paid_until desc").fetchall()
print("hidden: " + (" | ".join(str(t or i)[:24] for t, i in r[:12]) + (" +%d" % (len(r) - 12) if len(r) > 12 else "") if r else "-"))
PYH
); say "${HG:-hidden: ?}"
LOK=0; grep -q "LG login=OK" <<< "$LG" && LOK=1
say "journal: polling=$ok tracebacks=$TB module_errors=$PW left_group_notes=$GN (old version during the speed test: $OLDN) hyper_ready=$HV second_opinion_ready=$SO mini23=$MR panel26=$PR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$PR" = 1 ] && [ "$LOK" = 1 ] && [ "$F1$F2$F5$F3$F4" = newnewnewoldold ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}MINI23_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را با ✕ ببند و دوباره باز کن ← تب «اشتراک» را بزن${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  [ "$PW" = 0 ] || while IFS= read -r l; do say "  ! $l"; done < <(head -6 <<< "$PL" | sed -E "$RED" | cut -c1-200)
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  good=1; for f in $CODE $PATCHED; do [ -f "$BK/$f" ] || continue; [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
