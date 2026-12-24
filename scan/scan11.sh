#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 11: HOW the bot sends the Gemini key (header / query / bearer) and what Google answers to the key
# in .env on three routes (models list with header, generateContent with header, generateContent with ?key=). Prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$APP" && sudo -u "$OWN" timeout 90 "$PY" - <<'PYF' 2>&1 | grep -E '^S11' | cut -c1-210
import re, os, json, time, urllib.request, urllib.error
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{10,}|AQ\.[A-Za-z0-9_.-]{10,}|[A-Za-z0-9+/_=-]{40,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S11 " + RED.sub("<redacted>", s)[:205])
# 1) how the code sends the key
for f in ("bot.py", "wmedia_review.py", "wai.py", "wspecialist.py"):
    if not os.path.exists(f):
        continue
    L = open(f, encoding="utf-8").read().split("\n")
    hits = [(i + 1, l.strip()) for i, l in enumerate(L) if re.search(r"x-goog-api-key|Bearer|[?&]key=|generativelanguage|AI_KEY|api_key", l)]
    out("code", f, "n=", len(hits))
    for i, l in hits[:12]:
        out("code.l", f, i, "|", l[:150])
# 2) the key in .env against Google, three routes
env = {}
for line in open(".env", encoding="utf-8", errors="replace").read().split("\n"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m:
        env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
k = env.get("AI_KEY", ""); model = env.get("AI_MODEL", "gemini-flash-lite-latest")
out("key shape: len=%d prefix=%s model=%s" % (len(k), (k[:3] + "..") if k else "-", model))
def call(tag, url, headers=None, body=None):
    req = urllib.request.Request(url, data=(json.dumps(body).encode() if body else None), headers=dict({"Content-Type": "application/json"}, **(headers or {})), method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.loads(r.read().decode())
            txt = ""
            try:
                txt = d["candidates"][0]["content"]["parts"][0]["text"][:30]
            except Exception:
                pass
            out(tag, "http=200", ("models=%d" % len(d.get("models", []))) if "models" in d else ("reply=%r" % txt))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
        except Exception:
            err = {}
        reasons = [d.get("reason") for d in (err.get("details") or []) if isinstance(d, dict) and d.get("reason")]
        out(tag, "http=%d" % e.code, err.get("status", ""), reasons, str(err.get("message", ""))[:80])
    except Exception as e:
        out(tag, "ERR", type(e).__name__)
if k:
    base = "https://generativelanguage.googleapis.com/v1beta"
    body = {"contents": [{"parts": [{"text": "Reply with the single word OK"}]}], "generationConfig": {"maxOutputTokens": 5}}
    call("A models+header", base + "/models?pageSize=5", {"x-goog-api-key": k})
    call("B generate+header", base + "/models/%s:generateContent" % model, {"x-goog-api-key": k}, body)
    call("C generate+query", base + "/models/%s:generateContent?key=%s" % (model, k), None, body)
    call("D generate+bearer", base + "/models/%s:generateContent" % model, {"Authorization": "Bearer " + k}, body)
else:
    out("no AI_KEY in .env")
print("S11 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
