#!/usr/bin/env bash
# WAKHAN Guard — dragon2-scan (READ-ONLY): show the few code lines that still put a pack emoji on a button
# (bot.py, wlinks.py, wpurge.py, wvisual.py), so the next step can remove them exactly. Changes nothing.
# Lines that could hold a secret are never printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
[ -f "$APP/bot.py" ] || { say "FAIL app layout"; exit 1; }
say "host=$(hostname) bot=$(systemctl is-active wakhan-guard)"
R=$(APP="$APP" python3 - <<'PY' 2>&1
import hashlib, os, re
app = os.environ["APP"]
bad = re.compile(r"TOKEN|SECRET|PASSW|API_KEY|\.env|\d{6,12}:[A-Za-z0-9_-]{30,}", re.I)
for f in ("bot.py", "wlinks.py", "wpurge.py", "wvisual.py", "wpanel.py"):
    p = os.path.join(app, f)
    if not os.path.isfile(p):
        print("== %s: no such file" % f); continue
    raw = open(p, "rb").read(); L = raw.decode("utf-8", "ignore").split("\n")
    hits = [i for i, l in enumerate(L) if "icon_custom_emoji_id" in l]
    print("== %s sha=%s lines=%d hits=%s" % (f, hashlib.sha256(raw).hexdigest()[:16], len(L), ",".join(str(i + 1) for i in hits)))
    if f == "wpanel.py":
        continue
    shown = set()
    for h in hits:
        for i in range(max(0, h - 7), min(len(L), h + 5)):
            if i in shown:
                continue
            shown.add(i)
            t = L[i].rstrip()
            print("%5d%s %s" % (i + 1, "*" if i == h else " ", "<hidden>" if bad.search(t) else t[:170]))
        print("   ...")
PY
)
while IFS= read -r l; do say "$l"; done <<< "$R"
say "DRAGON2_SCAN_DONE (nothing changed)"
