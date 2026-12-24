#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 16: which layer rejects a correctly signed mini-app login. Sends one signed login (built here from the
# bot's own key; neither key nor login is printed) in several shapes, locally and over the public address; shows the diagnostic lines of
# the mini18 attempt, every web middleware, the gate's first lines and the proxy rules for /wk. Changes nothing (GET requests only).
set -uo pipefail
APP=/home/ubuntu/wakhan; SVC=wakhan-guard
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S16 service=$(systemctl is-active $SVC) wmini=$(sha256sum "$APP/wmini.py" | cut -c1-12) web=$(sha256sum "$APP/web.py" | cut -c1-12) wmanaged=$(sha256sum "$APP/wmanaged.py" 2>/dev/null | cut -c1-12)"
sudo journalctl -u "$SVC" --since '-60min' --no-pager -o cat 2>/dev/null | grep -E "mini 401|mini app rev" | tail -10 | cut -c1-190 | sed 's/^/S16 j| /'
cd "$APP" && sudo -u "$OWN" timeout 100 "$PY" - <<'PYF' 2>&1 | grep -E '^S16' | cut -c1-200
import re, json, time, hmac, hashlib, types, glob, urllib.parse, urllib.request, urllib.error, sys
env = {}
for l in open(".env", encoding="utf-8"):
    if "=" in l and not l.startswith("#"):
        k, v = l.strip().split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
tok, own = env["BOT_TOKEN"], int(env.get("OWNER_ID", "0") or 0)
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": own, "first_name": "check"})}
key = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(key, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
i = urllib.parse.urlencode(d)
def hide(s): return s.replace(tok, "<key>").replace(i, "<login>")
try:
    sys.path.insert(0, "."); import web
    web.B = types.SimpleNamespace(TOKEN=tok)
    print("S16 check_init accepts the signed login:", bool(web.check_init(i)), "| owner id set:", bool(own))
except Exception as e:
    print("S16 import web:", type(e).__name__)
def get(base, path, h):
    r = urllib.request.Request(base + path, headers=dict({"User-Agent": "Mozilla/5.0"}, **h))
    try:
        with urllib.request.urlopen(r, timeout=25) as x: return "%d %s" % (x.status, x.headers.get("Server", ""))
    except urllib.error.HTTPError as e: return "%d %s body=%s" % (e.code, e.headers.get("Server", ""), e.read(40).decode("utf-8", "replace").replace("\n", " "))
    except Exception as e: return "ERR " + type(e).__name__
A, Bh = {"X-Init": i}, {"X-Init-Data": i}
for name, base in (("local", "http://127.0.0.1:10003"), ("public", "https://sub.kabulcafe.uk")):
    print("S16 %s old-api X-Init-Data -> %s" % (name, get(base, "/wk/api/me", Bh)))
    print("S16 %s new-api X-Init only -> %s" % (name, get(base, "/wk/api/s/me", A)))
    print("S16 %s new-api X-Init-Data only -> %s" % (name, get(base, "/wk/api/s/me", Bh)))
    print("S16 %s new-api both -> %s" % (name, get(base, "/wk/api/s/me", dict(A, **Bh))))
for f in sorted(glob.glob("*.py")):
    for n, l in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
        if re.search(r"(app|application)\.middlewares|web\.Application\(|@web\.middleware|add_subapp|on_response_prepare", l): print("S16 mw", f, n, "|", hide(l.strip())[:120])
L = open("wmanaged.py", encoding="utf-8").read().split("\n")
for n, l in enumerate(L):
    if "async def lifecycle" in l:
        for j in range(n - 1, n + 7): print("S16 gate", j + 1, "|", hide(L[j].strip())[:150])
W = open("web.py", encoding="utf-8").read().split("\n")
for n, l in enumerate(W):
    if l.startswith("async def start"):
        for j in range(n, min(n + 34, len(W))):
            if "add_" not in W[j]: print("S16 start", j + 1, "|", hide(W[j].strip())[:120])
        break
PYF
sudo grep -rnE "10003|X-Init|auth_request|wk" /etc/nginx/sites-enabled /etc/nginx/conf.d /etc/caddy 2>/dev/null | grep -viE "key|secret|token|uuid|password" | sed -E 's/[0-9a-f]{8}-[0-9a-f-]{27,}/<id>/g' | head -12 | cut -c1-170 | sed 's/^/S16 proxy| /'
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
