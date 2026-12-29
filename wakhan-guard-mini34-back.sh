#!/usr/bin/env bash
# WAKHAN Guard — collects why mini app 34 stays blank on the phone (read only: answers and times of the server, status codes of the web log), then puts the
# mini app of before (rev 32/33) back from its verified backup. Touches only mini.html, wmini.py, wmini_tr.py. If the start fails, rev 34 comes back.
# No token, address of a person, login data or name is printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
BK=/home/ubuntu/wakhan/backup-mini34-20261229-184826
declare -A OLD=([wmini.py]="7fa08d8f1caca866549156984fd0ef19b171aa1ef32216fb258898fdbc4ef754 96c57826991c197708aa8884f049da45e95f8bc6a33f9a7942e1ba0d531765af" [mini.html]=fd6984f079f9dbf0c98d72294966d8a4d5b34add6d46e892bbe10ddc3fccefa8 [wmini_tr.py]=a546c1e4e6557a71ff563b85447b5be978f9f908149a9a2a3ec87eceedd1e6fc)
CODE="wmini_tr.py mini.html wmini.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/([?&#][A-Za-z_]+=)[^& "]+/\1<x>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
PY="$APP/venv/bin/python"; U=$(stat -c '%U' "$APP/bot.py")
grep -q '^MINI_REV = 34$' "$APP/wmini.py" || { say "BACK_ALREADY mini app $(sed -n 's/^MINI_REV = //p' "$APP/wmini.py") is in place; nothing changed"; exit 0; }
for f in $CODE; do k=0; for x in ${OLD[$f]}; do [ "$(sha "$BK/$f")" = "$x" ] && k=1; done; [ $k = 1 ] || { say "${R}FAIL backup of $f is not complete; nothing changed${N}"; exit 1; }; done
say "bot=$(systemctl is-active $SVC) since=$(systemctl show $SVC -p ActiveEnterTimestamp --value) load=$(cut -d' ' -f1-3 /proc/loadavg)"
LG=$(cd "$APP" && sudo -u "$U" timeout 200 "$PY" - <<'PYL' 2>/dev/null | grep '^T '
import re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": own, "first_name": "check"})}
k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
init = urllib.parse.urlencode(d)
def get(p):
    t = time.time(); r = urllib.request.Request("https://sub.kabulcafe.uk" + p, headers={"User-Agent": "Mozilla/5.0", "X-Init-Data": init})
    try:
        with urllib.request.urlopen(r, timeout=30) as x: c, b, h = x.status, x.read(), x.headers
    except urllib.error.HTTPError as e: c, b, h = e.code, b"", {}
    except Exception as e: c, b, h = 0, b"", {}
    return c, b, h, time.time() - t
c, b, h, s = get("/wk/"); print("T page=%s bytes=%d sha=%s %.1fs csp=%s" % (c, len(b), hashlib.sha256(b).hexdigest()[:12], s, str(h.get("Content-Security-Policy") or "-")[:90]))
c, b, h, s = get("/wk/api/s/me")
try: me = json.loads(b)
except Exception: me = {}
print("T me=%s %.1fs lang=%s ui=%d groups=%d" % (c, s, me.get("lang"), len(me.get("ui") or {}), len(me.get("groups") or [])))
for n, g in enumerate((me.get("groups") or [])[:6]):
    c, b, h, s = get("/wk/api/s/g/%s" % g["id"])
    try: z = json.loads(b)
    except Exception: z = {}
    types = {x["k"]: type(x.get("rows")).__name__ for q in z.get("sections") or [] for x in q["items"] if x["k"] in ("sched", "reply_list")}
    print("T group%d=%s %.1fs sections=%d queue=%s days=%d sub=%s health=%s %s photo=%s" % (n + 1, c, s, len(z.get("sections") or []), type(z.get("queue")).__name__, len(z.get("days") or []), sorted((z.get("sub") or {}).keys()), type(z.get("health")).__name__, types, type(g.get("photo")).__name__))
PYL
)
while IFS= read -r l; do say "$l"; done <<< "${LG:-T no answer}"
for lf in /var/log/nginx/access.log /var/log/nginx/*access*.log /var/log/caddy/*.log; do [ -f "$lf" ] && echo "$lf"; done | sort -u | while read -r lf; do
  tail -n 4000 "$lf" | grep -E '/wk/' | grep -E 'iPhone|iOS' | grep -oE '"(GET|POST) [^" ]+ [^"]*" [0-9]{3} [0-9]+' | sed -E 's/\?[^ ]*//; s#/-?[0-9]{6,}#/N#g; s#/(mp|gp)/.*HTTP#/\1/… HTTP#' | tail -25; done | sed -E "$RED" > /var/tmp/wk-m34-web.txt
say "phone requests: $(wc -l < /var/tmp/wk-m34-web.txt)"; while IFS= read -r l; do say "  $l"; done < /var/tmp/wk-m34-web.txt; rm -f /var/tmp/wk-m34-web.txt
while IFS= read -r l; do [ -n "$l" ] && say "  j $l"; done < <(journalctl -u "$SVC" --since "2 hours ago" --no-pager -o cat 2>/dev/null | grep -E "Traceback|Error|mini: " | sort | uniq -c | sort -rn | head -8 | sed -E "$RED" | cut -c1-170)
# ---- the version of before
K="$APP/backup-mini34back-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$K" && for f in $CODE; do cp -a "$APP/$f" "$K/" && [ "$(sha "$APP/$f")" = "$(sha "$K/$f")" ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }; done
from(){ local f; for f in $CODE; do cp -a "$1/$f" "$APP/.$f.back34" && mv -f "$APP/.$f.back34" "$APP/$f" || return 1; done; }
trap 'from "$K"; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback to 34${N}"; exit 1' INT TERM
ok=0
if from "$BK"; then
  systemctl stop "$SVC"; sleep 2; SINCE=$(date '+%Y-%m-%d %H:%M:%S'); systemctl start "$SVC"
  for i in $(seq 1 60); do sleep 2; J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null); grep -q "Run polling for bot" <<< "$J" && grep -qE "mini app rev 3[23] at /wk/s" <<< "$J" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
fi
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC"; then trap - INT TERM; say "${G}MINI34_BACK_OK${N} the mini app of before is in place again"
else from "$K"; systemctl restart "$SVC"; trap - INT TERM; sleep 8; say "${R}BACK_FAIL -> rollback to 34${N} bot=$(systemctl is-active $SVC)"; exit 1; fi
