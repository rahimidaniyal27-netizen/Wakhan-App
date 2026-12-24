#!/usr/bin/env bash
# WAKHAN Guard — set the Gemini key (AI_KEY) in .env safely: the key is typed hidden in the terminal, never printed, never logged;
# the shape is checked, the key is tested against Google's models endpoint, .env is backed up (mode 600) and only the AI_KEY line
# is rewritten; the bot restarts; automatic rollback if the service does not come back.
set -uo pipefail
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/.env")
echo "کلید Gemini را اینجا بچسبان (نوشته نمی‌شود) و Enter بزن:"
IFS= read -rs KEY </dev/tty; echo
KEY=$(printf '%s' "$KEY" | tr -d '\r\n' | sed -E "s/^[[:space:]'\"]+//; s/[[:space:]'\"]+\$//")
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[[ "$KEY" =~ ^AIza[A-Za-z0-9_-]{35}$ ]] || [[ "$KEY" =~ ^AQ\.[A-Za-z0-9._-]{30,120}$ ]] || { say "${R}FAIL key shape wrong (len=${#KEY}; Google keys look like AIza… (39 chars) or AQ.… ) — nothing changed${N}"; exit 1; }
MODEL=$(grep -E '^\s*(export\s+)?AI_MODEL\s*=' "$APP/.env" | tail -1 | sed -E 's/^[^=]*=//; s/^[[:space:]"'"'"']+//; s/[[:space:]"'"'"']+$//')
CODE=$(WK_KEY="$KEY" WK_MODEL="$MODEL" "$PY" - <<'PYF'
import os, json, urllib.request, urllib.error
k = os.environ["WK_KEY"]; model = os.environ.get("WK_MODEL") or "gemini-flash-lite-latest"
base = "https://generativelanguage.googleapis.com/v1beta"
def call(url, body=None):
    req = urllib.request.Request(url, data=(json.dumps(body).encode() if body else None), headers={"x-goog-api-key": k, "Content-Type": "application/json"}, method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return 200, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
        except Exception:
            err = {}
        reasons = [d.get("reason") for d in (err.get("details") or []) if isinstance(d, dict) and d.get("reason")]
        return e.code, "%s %s %s" % (err.get("status", ""), ",".join(reasons), str(err.get("message", ""))[:70].replace(k, "<key>"))
    except Exception as e:
        return 0, type(e).__name__
st, d = call(base + "/models?pageSize=100")
if st != 200:
    print("KEY_FAIL http=%s %s" % (st, d)); raise SystemExit
names = [m.get("name", "").split("/")[-1] for m in d.get("models", []) if "generateContent" in (m.get("supportedGenerationMethods") or [])]
lite = [n for n in names if "lite" in n]
st2, d2 = call(base + "/models/%s:generateContent" % model, {"contents": [{"parts": [{"text": "Reply with the single word OK"}]}], "generationConfig": {"maxOutputTokens": 5}})
if st2 == 200:
    txt = ""
    try:
        txt = d2["candidates"][0]["content"]["parts"][0]["text"].strip()[:20]
    except Exception:
        pass
    print("KEY_OK models=%d model=%s reply=%r" % (len(names), model, txt))
else:
    print("KEY_OK_MODEL_FAIL models=%d model=%s http=%s %s | lite_models=%s" % (len(names), model, st2, d2, ",".join(lite[:6])))
PYF
)
say "google_test=$CODE"
[[ "$CODE" == KEY_OK* ]] || { say "${R}FAIL Google does not accept this key — nothing changed. Make a NEW key in a NEW project at https://aistudio.google.com/apikey and copy it whole${N}"; exit 1; }
[[ "$CODE" == KEY_OK_MODEL_FAIL* ]] && say "${Y}key accepted, but the configured AI_MODEL is not usable — the key is saved anyway; send this output so the model name can be changed${N}"
TS=$(date +%Y%m%d-%H%M%S); cp -a "$APP/.env" "$APP/.env.bak-$TS" && chmod 600 "$APP/.env.bak-$TS" || { say "FAIL backup of .env"; exit 1; }
WK_KEY="$KEY" WK_ENV="$APP/.env" "$PY" - <<'PYF' || { cp -a "$APP/.env.bak-$TS" "$APP/.env"; say "FAIL writing .env — old file restored"; exit 1; }
import os, re
p = os.environ["WK_ENV"]; k = os.environ["WK_KEY"]
raw = open(p, "rb").read().decode("utf-8")
lines = raw.split("\n"); done = False
for i, l in enumerate(lines):
    if re.match(r"\s*(export\s+)?AI_KEY\s*=", l):
        lines[i] = "AI_KEY=" + k; done = True
if not done:
    if lines and lines[-1] != "": lines.append("")
    lines.insert(len(lines) - 1, "AI_KEY=" + k)
tmp = p + ".tmp"
with open(tmp, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(lines))
os.chmod(tmp, 0o600); os.replace(tmp, p)
PYF
chown "$OWN" "$APP/.env"; chmod 600 "$APP/.env"
SINCE=$(date '+%Y-%m-%d %H:%M:%S'); systemctl restart "$SVC"; ok=0
for i in $(seq 1 40); do sleep 2; journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -q "Run polling for bot" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC"; then
  say "${G}GEMINI_KEY_SET${N} service=active backup=$APP/.env.bak-$TS"
  say "${Y}NEXT: send one test photo to the test group, then run scan10 again — the journal must show no 401${N}"
else
  cp -a "$APP/.env.bak-$TS" "$APP/.env"; chown "$OWN" "$APP/.env"; chmod 600 "$APP/.env"; systemctl restart "$SVC"; sleep 6
  say "${R}START_FAIL -> old .env restored${N} service=$(systemctl is-active $SVC)"
  exit 1
fi
