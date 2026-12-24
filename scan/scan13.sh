#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 13: the edited-message handler in bot.py (exact lines, for the anti-tabchi edited-message hook),
# where wtabchi is already wired, Tesseract/OCR availability. Changes nothing; prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S13 tesseract=$(command -v tesseract >/dev/null && tesseract --version 2>&1 | head -1 | cut -c1-40 || echo none) langs=$(tesseract --list-langs 2>/dev/null | grep -E '^(fas|eng)$' | tr '\n' ',')"
cd "$APP" && sudo -u "$OWN" timeout 60 "$PY" - <<'PYF' 2>&1 | grep -E '^S13' | cut -c1-200
import re, ast
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{10,}|AQ\.[A-Za-z0-9_.-]{10,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S13 " + RED.sub("<redacted>", s)[:195])
src = open("bot.py", encoding="utf-8").read(); L = src.split("\n")
out("wtabchi hooks:", [i + 1 for i, l in enumerate(L) if "_wtb." in l or "wtabchi" in l][:20])
out("edited refs:", [i + 1 for i, l in enumerate(L) if re.search(r"edited_message|F\.edited|edited", l)][:30])
# the handler(s) decorated for edited messages, with their first 45 non-empty lines
tree = ast.parse(src)
for node in ast.walk(tree):
    if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
        decos = [ast.get_source_segment(src, d) or "" for d in node.decorator_list]
        if any("edited" in d for d in decos) or "edited" in node.name:
            out("fn", node.name, "lines", node.lineno, "-", node.end_lineno, "| decorators:", "; ".join(d[:60] for d in decos))
            n = 0
            for i in range(node.lineno - 1, min(node.end_lineno, len(L))):
                t = L[i].rstrip()
                if not t.strip() or t.strip().startswith("#"):
                    continue
                ind = len(t) - len(t.lstrip())
                out("b", i + 1, "|", ("." * (ind // 4)) + t.strip()[:150])
                n += 1
                if n >= 45:
                    out("b", "... cut"); break
# the message handler's tabchi call and the lines around it (context for the edited hook)
for i, l in enumerate(L):
    if "_wtb.on_message" in l:
        for j in range(max(0, i - 6), min(len(L), i + 4)):
            t = L[j].rstrip(); ind = len(t) - len(t.lstrip())
            out("ctx", j + 1, "|", ("." * (ind // 4)) + t.strip()[:150])
        break
out("schedule_calls:", [i + 1 for i, l in enumerate(L) if "wmedia_review.schedule" in l or "review.schedule" in l or ".schedule(" in l][:10])
import wkocr
out("ocr available:", wkocr.available(), "stats:", dict(wkocr.STATS))
print("S13 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
