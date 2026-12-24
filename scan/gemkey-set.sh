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
[[ "$KEY" =~ ^AIza[A-Za-z0-9_-]{35}$ ]] || { say "${R}FAIL key shape wrong (len=${#KEY}, must start with AIza and be 39 chars) — nothing changed${N}"; exit 1; }
CODE=$(WK_KEY="$KEY" "$PY" - <<'PYF'
import os, json, urllib.request, urllib.error
k = os.environ["WK_KEY"]
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=50", headers={"x-goog-api-key": k})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        names = [m.get("name", "") for m in json.loads(r.read().decode()).get("models", [])]
        print("200 lite=%s" % ("yes" if any("flash-lite" in n for n in names) else "no"))
except urllib.error.HTTPError as e:
    try:
        err = json.loads(e.read().decode()).get("error", {})
    except Exception:
        err = {}
    print("%d %s %s" % (e.code, err.get("status", ""), str(err.get("message", ""))[:90].replace(k, "<key>")))
except Exception as e:
    print("ERR %s" % type(e).__name__)
PYF
)
say "google_test=$CODE"
[[ "$CODE" == 200* ]] || { say "${R}FAIL Google does not accept this key — nothing changed. Make a new key at https://aistudio.google.com/apikey and copy it whole${N}"; exit 1; }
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
