#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 9 (Hyper Vision, part 3): the exact bodies of the functions the new vision layer must
# plug into (media_pipeline / porn_media / nsfw.check / enforce_media / wmedia_review.schedule / wai), so the patch
# can be written with exact before/after pairs. Reads code and .env KEY NAMES only (never values of secrets).
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S9 ai_model=$(sudo grep -oE '^AI_MODEL=.*' "$APP/.env" 2>/dev/null | cut -c10-60) ai_key_set=$(sudo grep -cE '^AI_KEY=.{10,}' "$APP/.env" 2>/dev/null) se_user_set=$(sudo grep -cE '^SIGHTENGINE_API_USER=.{3,}' "$APP/.env" 2>/dev/null) se_daily=$(sudo grep -oE '^SIGHTENGINE_DAILY=.*' "$APP/.env" 2>/dev/null | cut -c19-)"
cd "$APP" && sudo -u "$OWN" timeout 90 "$PY" - <<'PYF' 2>&1 | grep -E '^S9' | cut -c1-230
import sys, re, ast, os
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{10,}|AIza[A-Za-z0-9_-]{10,}|[A-Za-z0-9+_-]{40,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S9 " + RED.sub("<redacted>", s)[:225])
SRC = {}
def src(f):
    if f not in SRC:
        try:
            SRC[f] = open(f, encoding="utf-8").read()
        except Exception as e:
            out("noread", f, e); SRC[f] = ""
    return SRC[f]
def body(f, name, cap=45, rx=None, tag=None):
    s = src(f)
    if not s:
        return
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
                out(tag or "b", i + 1, "|", ("." * (ind // 4)) + t.strip()[:165])
                n += 1
                if n >= cap:
                    out("b", "... cut at", cap); break
            return
    out("fn_missing", f, name)
def lines_of(f, a, b, tag):
    lines = src(f).split("\n")
    for i in range(a - 1, min(b, len(lines))):
        t = lines[i].rstrip()
        if t.strip():
            ind = len(t) - len(t.lstrip())
            out(tag, i + 1, "|", ("." * (ind // 4)) + t.strip()[:165])
# ---- bot.py
lines_of("bot.py", 36, 44, "bot.DEF")
lines_of("bot.py", 3700, 3743, "bot.pipeline_tail")
body("bot.py", "porn_media", 60)
body("bot.py", "media_of", 20)
for fn in ("punish", "notice", "logit", "porn_on", "ai_on", "active", "delete_abuse", "group"):
    s = src("bot.py")
    m = re.search(r"^\s*(async )?def %s\b[^\n]*" % re.escape(fn), s, re.M)
    out("bot.sig", m.group(0).strip()[:160] if m else fn + " ?")
m = re.search(r"^AI_WHY\s*=.*", src("bot.py"), re.M)
out("bot.AI_WHY", m.group(0)[:200] if m else "?")
# ---- wexceptions.py
for fn in ("enforce_media", "_enforce_media", "may_enforce", "media_keys", "allowed", "current", "special", "custom", "observe"):
    body("wexceptions.py", fn, 50 if fn in ("enforce_media", "_enforce_media") else 12)
s = src("wexceptions.py")
hits = [i + 1 for i, l in enumerate(s.split("\n")) if re.search(r"violence|insult|category", l)]
out("wexceptions.category_lines", hits[:40])
# ---- nsfw.py
for fn, cap in (("check", 40), ("classify_images", 40), ("_score", 25), ("classify_file", 40), ("aggregate", 25), ("read_images", 30)):
    body("nsfw.py", fn, cap)
# ---- wmedia_review.py
for fn, cap in (("schedule", 30), ("online_enabled", 12), ("frames", 25), ("_check", 36), ("sexual_hit", 10), ("trace", 12)):
    body("wmedia_review.py", fn, cap)
# ---- wai.py / wvisual.py
for f in ("wai.py", "wvisual.py"):
    s = src(f)
    if not s:
        continue
    try:
        tree = ast.parse(s)
        out("file", f, "lines=", s.count("\n"), "|", (ast.get_docstring(tree) or "").split("\n")[0][:110])
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out("def", f, ("async " if isinstance(node, ast.AsyncFunctionDef) else "") + node.name + "(" + ",".join(a.arg for a in node.args.args) + ")")
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and re.search(r"MODEL|URL|DAILY|MAX|LIMIT|BUDGET|REV", node.targets[0].id):
                out("const", f, node.targets[0].id, "=", (ast.get_source_segment(s, node.value) or "")[:120])
    except Exception as e:
        out("parse_err", f, e)
    hits = [l.strip()[:160] for l in s.split("\n") if re.search(r"generativelanguage|googleapis|https?://|gemini", l)]
    for h in hits[:6]:
        out(f + ".url", h)
body("wai.py", "should_check_text", 15)
body("wai.py", "local_insult", 12)
body("wspecialist.py", "setup", 20)
body("wspecialist.py", "ready", 8)
print("S9 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
