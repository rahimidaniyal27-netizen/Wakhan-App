#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 12 (= scan 11 + the AI helper modules): how the bot calls Gemini (wai) and Sightengine (wspecialist),
# their exact function bodies/constants/budget, and what Google answers to the key in .env on 4 routes. Prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$APP" && sudo -u "$OWN" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^S12' | cut -c1-215
import re, os, ast, json, time, urllib.request, urllib.error
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{10,}|AQ\.[A-Za-z0-9_.-]{10,}|[A-Za-z0-9+/_=-]{40,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S12 " + RED.sub("<redacted>", s)[:210])
SRC = {}
def src(f):
    if f not in SRC:
        try:
            SRC[f] = open(f, encoding="utf-8").read()
        except Exception as e:
            SRC[f] = ""
    return SRC[f]
def body(f, name, cap=40, rx=None):
    s = src(f)
    if not s:
        out("nofile", f); return
    try:
        tree = ast.parse(s)
    except Exception as e:
        out("parse_err", f, e); return
    lines = s.split("\n")
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            a, b = node.lineno, getattr(node, "end_lineno", node.lineno + cap)
            out("fn", f, name, "lines", a, "-", b)
            n = 0
            for i in range(a - 1, min(b, len(lines))):
                t = lines[i].rstrip()
                if not t.strip() or t.strip().startswith("#"):
                    continue
                if rx and i > a - 1 and not re.search(rx, t, re.I):
                    continue
                ind = len(t) - len(t.lstrip())
                out("b", i + 1, "|", ("." * (ind // 4)) + t.strip()[:160])
                n += 1
                if n >= cap:
                    out("b", "... cut at", cap); break
            return
    out("fn_missing", f, name)
def overview(f):
    s = src(f)
    if not s:
        out("nofile", f); return []
    tree = ast.parse(s)
    out("file", f, "lines=", s.count("\n"), "|", (ast.get_docstring(tree) or "").split("\n")[0][:100])
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.append(node.name)
            out("def", f, ("async " if isinstance(node, ast.AsyncFunctionDef) else "") + node.name + "(" + ",".join(a.arg for a in node.args.args) + ")")
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and re.search(r"MODEL|URL|DAILY|MAX|LIMIT|BUDGET|REV|TIMEOUT|HEADER|ENDPOINT|MODELS|CLASSES", node.targets[0].id):
            out("const", f, node.targets[0].id, "=", (ast.get_source_segment(s, node.value) or "")[:110])
    return names
# ---- wai.py: how the key is sent + the call wrapper
names = overview("wai.py")
for l in [l.strip() for l in src("wai.py").split("\n") if re.search(r"x-goog-api-key|Bearer|[?&]key=|generativelanguage|AI_KEY|api_key|headers", l)][:10]:
    out("wai.l", l[:160])
for cand in ("call", "ask", "generate", "request", "_post", "_call", "query", "complete", "media", "vision", "json_call", "_json"):
    if cand in names:
        body("wai.py", cand, 34)
# ---- wspecialist.py: Sightengine call, models requested, budget
names = overview("wspecialist.py")
for l in [l.strip() for l in src("wspecialist.py").split("\n") if re.search(r"models|api_user|sightengine\.com|DAILY|budget|count|limit", l, re.I)][:12]:
    out("wsp.l", l[:160])
for cand in ("check", "_call", "call", "_post", "classify", "budget", "allowed", "initialize", "_used", "used", "left"):
    if cand in names:
        body("wspecialist.py", cand, 30)
# ---- wmedia_review.py: check() / _check() and the schema
s = src("wmedia_review.py")
m = re.search(r"PROMPT\s*=\s*(\"\"\"|'''|\"|')", s)
if m:
    i = m.start(); out("wmr.PROMPT", s[i:i + 420].replace("\\n", " ")[:300])
for key in ("response_schema", "responseSchema", "'required'", "response_mime_type"):
    j = s.find(key)
    if j >= 0:
        out("wmr.schema", key, "|", s[j:j + 260])
for cand in ("check", "_check", "frames", "online_enabled", "_frames_for"):
    body("wmedia_review.py", cand, 36)
# ---- the key in .env against Google, four routes (key never printed)
env = {}
for line in open(".env", encoding="utf-8", errors="replace").read().split("\n"):
    mm = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if mm:
        env[mm.group(1)] = mm.group(2).strip().strip("'\"").strip()
k = env.get("AI_KEY", ""); model = env.get("AI_MODEL", "gemini-flash-lite-latest")
out("key shape: len=%d prefix=%s model=%s se_user=%s se_daily=%s" % (len(k), (k[:3] + "..") if k else "-", model, "yes" if env.get("SIGHTENGINE_API_USER") else "no", env.get("SIGHTENGINE_DAILY", "-")))
def call(tag, url, headers=None, body_=None):
    req = urllib.request.Request(url, data=(json.dumps(body_).encode() if body_ else None), headers=dict({"Content-Type": "application/json"}, **(headers or {})), method="POST" if body_ else "GET")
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
    body_ = {"contents": [{"parts": [{"text": "Reply with the single word OK"}]}], "generationConfig": {"maxOutputTokens": 5}}
    call("A models+header", base + "/models?pageSize=5", {"x-goog-api-key": k})
    call("B generate+header", base + "/models/%s:generateContent" % model, {"x-goog-api-key": k}, body_)
    call("C generate+query", base + "/models/%s:generateContent?key=%s" % (model, k), None, body_)
    call("D generate+bearer", base + "/models/%s:generateContent" % model, {"Authorization": "Bearer " + k}, body_)
else:
    out("no AI_KEY in .env")
print("S12 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
