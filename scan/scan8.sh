#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 8 (Hyper Vision, part 2): the existing "AI" layer (ai_text / ai_media / wmedia_review /
# wspecialist), the enforcement module (_we.enforce_media), the wk_review queue, and the edited-message media path.
# Reads code and the database read-only; changes nothing; prints no secrets (only the NAMES of .env keys, never values).
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S8 env_keys=$(sudo grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' "$APP/.env" 2>/dev/null | tr -d '=' | tr '\n' ',' | cut -c1-200)"
cd "$APP" && sudo -u "$OWN" timeout 90 "$PY" - <<'PYF' 2>&1 | grep -E '^S8' | cut -c1-230
import sys, re, ast, sqlite3, time, os
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{10,}|AIza[A-Za-z0-9_-]{10,}|gsk_[A-Za-z0-9]{10,}|[A-Za-z0-9+_-]{40,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S8 " + RED.sub("<redacted>", s)[:225])
def read(f):
    try:
        return open(f, encoding="utf-8").read()
    except Exception as e:
        out("noread", f, e); return ""
def defs(f, s, limit=40):
    try:
        tree = ast.parse(s)
    except Exception as e:
        out("parse_err", f, e); return
    n = 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            doc = (ast.get_docstring(node) or "").split("\n")[0][:60]
            out("def", f, ("async " if isinstance(node, ast.AsyncFunctionDef) else "") + node.name + "(" + ",".join(args) + ")", "|", doc)
            n += 1
            if n >= limit:
                out("def", f, "... more"); break
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            nm = node.targets[0].id
            if re.search(r"MODEL|URL|ENDPOINT|PROVIDER|CATEG|PROMPT|LIMIT|BUDGET|TIMEOUT|COST|DAILY|MAX|THRESH|REV|VERSION", nm):
                out("const", f, nm, "=", (ast.get_source_segment(s, node.value) or "")[:140])
def grep(f, s, rx, tag, limit=14):
    lines = s.split("\n")
    hits = [i + 1 for i, l in enumerate(lines) if re.search(rx, l, re.I)]
    out(tag, f, "n=", len(hits), hits[:30])
    for i in hits[:limit]:
        out(tag + ".l", f, i, "|", lines[i - 1].strip()[:170])
bot = read("bot.py")
blines = bot.split("\n")
# which modules are _we / review / wlearning / _wpg
grep("bot.py", bot, r"^(import|from) .*(as _we|as review|wlearning|as _wpg|wmedia_review|wspecialist|wupgrade|wlearning)", "bot.imports", 12)
# the AI functions in bot.py
for fn in ("ai_text", "ai_media", "ai_check", "ask_ai", "_ai", "ai_call", "ai_json"):
    for i, l in enumerate(blines):
        if re.match(r"\s*(async )?def %s\b" % re.escape(fn), l):
            out("bot.fn", fn, "line", i + 1)
            for j in range(i, min(i + 40, len(blines))):
                t = blines[j].rstrip()
                if re.search(r"http|model|openai|gemini|groq|anthropic|openrouter|together|deepseek|mistral|api_key|getenv|environ|categor|violence|drugs|sexual|insult|prompt|json|timeout|return|if |await ", t, re.I):
                    out("bot.fn.l", j + 1, "|", t.strip()[:170])
            break
# media path around the local->AI hand-off and the edited path
for a, b, tag in ((3640, 3700, "bot.ai_result"), (4017, 4052, "bot.media_path"), (4053, 4075, "bot.edited_path")):
    for j in range(a - 1, min(b, len(blines))):
        t = blines[j].strip()
        if t and not t.startswith("#"):
            out(tag, j + 1, "|", t[:170])
# the helper modules
for f in ("wmedia_review.py", "wspecialist.py", "wlearning.py", "wenforce.py", "wupgrade.py", "wprofile_guard.py"):
    if not os.path.exists(f):
        out("missing", f); continue
    s = read(f)
    out("file", f, "lines=", s.count("\n"), "|", (ast.get_docstring(ast.parse(s)) or "").split("\n")[0][:120] if s else "")
    defs(f, s, 28)
    grep(f, s, r"https?://|openai|gemini|groq|anthropic|openrouter|together\.|deepseek|mistral|model\s*=|\"model\"|'model'", f + ".api", 10)
    grep(f, s, r"wk_review|ai_media|bad_media|verdict_cache|graphic_violence|category=", f + ".keys", 10)
# who writes wk_review / enforce_media
for f in sorted(x for x in os.listdir(".") if x.endswith(".py")):
    s = read(f)
    for key in ("insert into wk_review", "def enforce_media", "def custom(", "def enforce_known", "def trace("):
        if key in s:
            i = s[:s.index(key)].count("\n") + 1
            out("where", key, "->", f, i)
# db: ai usage volume
try:
    c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
    now = int(time.time())
    out("db.ai_media_7d", c.execute("select count(*) from ai_media where ts>=?", (now - 7 * 86400,)).fetchone()[0], "30d", c.execute("select count(*) from ai_media where ts>=?", (now - 30 * 86400,)).fetchone()[0], "total", c.execute("select count(*) from ai_media").fetchone()[0])
    r = c.execute("select sexual, drugs, ts from ai_media order by ts desc limit 3").fetchall()
    out("db.ai_media_sample", r)
    out("db.bad_media_30d", c.execute("select count(*) from bad_media where ts>=?", (now - 30 * 86400,)).fetchone()[0])
    out("db.verdict_cache_sample", c.execute("select substr(k,1,40), substr(verdict,1,80), expires from wakhan_media_verdict_cache order by expires desc limit 2").fetchall())
    out("db.ai_text_tables", [t for (t,) in c.execute("select name from sqlite_master where type='table' and (name like '%ai%' or name like '%learn%' or name like '%behav%')")])
    for t in ("behavior_samples", "behavior_actions"):
        try:
            cols = [r[1] for r in c.execute("pragma table_info(%s)" % t)]
            out("db.t", t, c.execute("select count(*) from %s" % t).fetchone()[0], ",".join(cols)[:150])
        except Exception as e:
            out("db.t_err", t, e)
except Exception as e:
    out("db.err", e)
print("S8 end")
PYF
echo "S8 journal_ai_7d=$(sudo journalctl -u wakhan-guard --since '-7d' --no-pager 2>/dev/null | grep -ciE 'openai|gemini|groq|openrouter|ai:|specialist')"
sudo journalctl -u wakhan-guard --since '-7d' --no-pager 2>/dev/null | grep -iE 'specialist|ai:|ai_media|wakhan\.ai' | tail -5 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{10,}|AIza[A-Za-z0-9_-]{10,}/<redacted>/g' | cut -c1-200 | sed 's/^/S8 j| /'
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
