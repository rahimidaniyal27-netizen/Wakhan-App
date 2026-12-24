#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 14: why the mini app says «این صفحه فقط از داخل تلگرام باز می‌شود» (= /wk/api/s/me answered 401).
# Tests check_init with a synthetic login signed by the real token (the token itself is never printed), the local API with and without
# a login, the served page, the web-server access log. Changes nothing.
set -uo pipefail
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S14 service=$(systemctl is-active $SVC) since=$(systemctl show $SVC -p ActiveEnterTimestamp --value | cut -c1-25) date_utc=$(date -u +%H:%M:%S) mini_sha=$(sha256sum "$APP/mini.html" | cut -c1-12) wmini_sha=$(sha256sum "$APP/wmini.py" | cut -c1-12)"
echo "S14 page_has_tg_script=$(grep -c 'telegram-web-app.js' "$APP/mini.html") page_rev_marker=$(grep -o 'MINI_REV = [0-9]*' "$APP/wmini.py")"
sudo journalctl -u "$SVC" --since '-45min' --no-pager -o cat 2>/dev/null | grep -iE "wk/api|wk/s|check_init|401|init|web\.py|aiohttp|Traceback|Error" | grep -viE "hyper|tabchi|gemini|lols" | tail -16 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/<redacted>/g; s/(hash|X-Init|init)=[^& ]+/\1=<redacted>/g' | cut -c1-170 | sed 's/^/S14 j| /'
for f in /var/log/nginx/access.log /var/log/caddy/access.log; do
  [ -f "$f" ] && echo "S14 weblog $f: $(sudo grep -h 'wk/api/s/me' "$f" 2>/dev/null | tail -200 | awk '{for(i=1;i<=NF;i++) if($i ~ /^[0-9][0-9][0-9]$/){c[$i]++;break}} END{for(k in c) printf "%s=%d ", k, c[k]}') last=$(sudo grep -h 'wk/api/s/me' "$f" 2>/dev/null | tail -1 | sed -E 's/^([0-9.]+) .*\[([^]]+)\].*" ([0-9]{3}) .*/\2 -> \3/' | cut -c1-60)"
done
cd "$APP" && sudo -u "$OWN" timeout 60 "$PY" - <<'PYF' 2>&1 | grep -E '^S14' | cut -c1-200
import sys, os, time, json, hmac, hashlib, urllib.parse, urllib.request, inspect, re
sys.path.insert(0, ".")
import web
src = inspect.getsource(web.check_init)
print("S14 check_init lines=%d" % src.count("\n"))
for i, l in enumerate(src.split("\n")[:28]):
    t = l.rstrip()
    if t.strip() and not t.strip().startswith("#"):
        print("S14 ci| " + re.sub(r"\d{6,}:[A-Za-z0-9_-]{20,}", "<redacted>", t)[:150])
tok = getattr(web.B, "TOKEN", None) or ""
print("S14 token_present=%s token_shape=%s" % (bool(tok), "ok" if re.fullmatch(r"\d{6,12}:[A-Za-z0-9_-]{30,}", tok or "") else "ODD"))
def signed(age, uid=7):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": uid, "first_name": "A"}), "query_id": "AAH"}
    dcs = "\n".join("%s=%s" % (k, d[k]) for k in sorted(d))
    sk = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(sk, dcs.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
try:
    print("S14 check_init(fresh)=%s check_init(2d)=%s check_init(bad)=%s" % (bool(web.check_init(signed(60))), bool(web.check_init(signed(2 * 86400))), bool(web.check_init(signed(60) + "x"))))
except Exception as e:
    print("S14 check_init ERR %s %s" % (type(e).__name__, str(e)[:80]))
def http(path, headers=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (10003, path), headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read(200).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(120).decode("utf-8", "replace")
    except Exception as e:
        return 0, type(e).__name__
st, body = http("/wk/api/s/me")
print("S14 local /me no-login -> %s" % st)
st, body = http("/wk/api/s/me", {"X-Init": signed(60)})
print("S14 local /me synthetic-login -> %s body=%s" % (st, body[:90].replace("\n", " ")))
st, body = http("/wk/s")
print("S14 local /wk/s -> %s len=%d" % (st, len(body)))
PYF
echo "S14 public: $(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://sub.kabulcafe.uk/wk/s) /me=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://sub.kabulcafe.uk/wk/api/s/me)"
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
