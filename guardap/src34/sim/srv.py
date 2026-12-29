# the made-up bot of the simulation: answers what the installer asks after the start, from the files that lie in sim/app at that moment
import hmac, hashlib, json, os, re, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
S = "/home/claude/new36/m34/sim"; A = S + "/app"; TOK = "123456:SIMtokenSIMtokenSIMtokenSIMtokenSIM"
def mode():
    try: return open(S + "/mode").read().strip()
    except OSError: return ""
def good(init):
    d = dict(urllib.parse.parse_qsl(init or "")); h = d.pop("hash", "")
    k = hmac.new(b"WebAppData", TOK.encode(), hashlib.sha256).digest()
    return bool(h) and hmac.compare_digest(h, hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest())
class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def out(s, code, body=b"", ct="application/json"):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        s.send_response(code); s.send_header("Content-Type", ct); s.send_header("Content-Length", str(len(body))); s.end_headers(); s.wfile.write(body)
    def do_GET(s):
        u = urllib.parse.urlparse(s.path); p = u.path; q = dict(urllib.parse.parse_qsl(u.query)); ok = good(s.headers.get("X-Init-Data")); rev = int(re.search(r"^MINI_REV = (\d+)", open(A + "/wmini.py").read(), re.M).group(1)); m = mode()
        if p in ("/wk/s", "/wk/", "/wk"): return s.out(200, open(A + "/mini.html", "rb").read(), "text/html")
        g = re.fullmatch(r"/wk/gs/art/([a-z0-9]+)/([a-z0-9]+\.webp)", p)
        if g:
            f = A + "/wkart/" + g.group(2)
            return s.out(200, open(f, "rb").read(), "image/webp") if rev >= 34 and os.path.isfile(f) and not os.path.exists(S + "/stale") else s.out(404)
        if not p.startswith("/wk/api/s/"): return s.out(404)
        if not ok: return s.out(401)
        if p == "/wk/api/s/me":
            try: art = open(A + "/wkart/VERSION").read().strip()
            except OSError: art = ""
            return s.out(200, {"groups": [] if m == "nogroups" else [{"id": -999}, {"id": -1001}], "ui": {"t_more": "x"} if rev >= 34 else {}, "gv": {"art": art} if rev >= 34 and art else {}})
        g = re.fullmatch(r"/wk/api/s/g/(-?\d+)(?:/(\w+))?", p)
        if g:
            cid, act = int(g.group(1)), g.group(2)
            if cid != -1001: return s.out(403)
            if not act: return s.out(200, dict({"sections": []}, **({"queue": {"joins": 0, "reports": 0, "vision": 0, "cases": 0}, "members": 40} if rev >= 34 else {})))
            if act == "members": return s.out(500) if m == "members500" else (s.out(200, {"rows": [{"uid": 100}], "top": []}) if rev >= 34 else s.out(404))
            if act == "member": return s.out(200, {"lvl": {}, "last": "", "vip": False} if rev >= 34 else {})
            if act in ("stats", "queue"): return s.out(200, {})
        return s.out(404)
for port in (10077, 10078):
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    import threading; threading.Thread(target=srv.serve_forever, daemon=True).start()
import time
while True: time.sleep(3600)
