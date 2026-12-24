#!/usr/bin/env bash
# WAKHAN Guard — read-only check of the Gemini key in .env: shape of the value (never printed) and the answer of the
# Gemini models endpoint (HTTP code + error text). Changes nothing.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$APP" && sudo -u "$OWN" timeout 40 "$PY" - <<'PYF' 2>&1 | grep -E '^GK' | cut -c1-200
import re, json, os, time, urllib.request, urllib.error
env = {}
raw = open(".env", "rb").read()
for line in raw.decode("utf-8", "replace").split("\n"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m:
        env[m.group(1)] = m.group(2)
v = env.get("AI_KEY", "")
print("GK env_mtime=%s AI_MODEL=%s AI_KEY_present=%s" % (time.strftime("%H:%M", time.localtime(os.path.getmtime(".env"))), env.get("AI_MODEL", "").strip().strip("'\"")[:40], "yes" if "AI_KEY" in env else "NO"))
s = v.rstrip("\r")
print("GK raw_len=%d cr=%d trailing_space=%d leading_space=%d quotes=%d" % (len(v), v.count("\r"), len(s) - len(s.rstrip()), len(s) - len(s.lstrip()), s.count('"') + s.count("'")))
k = s.strip().strip("'\"").strip()
print("GK key_len=%d prefix_AIza=%s nonascii=%d allowed_chars=%s" % (len(k), "yes" if k.startswith("AIza") else "NO", sum(ord(c) > 127 for c in k), "yes" if re.fullmatch(r"[A-Za-z0-9_-]+", k or "x") else "NO"))
if not k:
    print("GK result=EMPTY_KEY")
else:
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=50", headers={"x-goog-api-key": k})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = json.loads(r.read().decode())
            names = [m.get("name", "") for m in body.get("models", [])]
            want = "models/" + (env.get("AI_MODEL", "").strip().strip("'\"") or "gemini-flash-lite-latest")
            print("GK http=200 models=%d has_configured_model=%s" % (len(names), "yes" if want in names else "NO"))
            print("GK flash_lite=%s" % ",".join(n.split("/")[-1] for n in names if "lite" in n)[:150])
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
        except Exception:
            err = {}
        print("GK http=%d status=%s msg=%s" % (e.code, err.get("status", ""), str(err.get("message", ""))[:110].replace(k, "<key>")))
        for d in err.get("details", []) or []:
            if isinstance(d, dict) and d.get("reason"):
                print("GK reason=%s domain=%s" % (d.get("reason"), d.get("domain", "")))
    except Exception as e:
        print("GK http=ERR %s" % type(e).__name__)
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
