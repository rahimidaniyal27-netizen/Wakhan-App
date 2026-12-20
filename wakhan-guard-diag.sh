#!/usr/bin/env bash
# WAKHAN Guard — health check (read-only; restarts a stopped service only). Prints nothing secret.
set -uo pipefail
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
Y=$'\e[1;33m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
red(){ sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<token>/g; s/(api_hash|API_HASH|secret|SECRET)[^ ]*/<hidden>/g' | cut -c1-170; }
say "host=$(hostname) now=$(date '+%H:%M:%S')"
for s in $SVC telegram-bot-api; do
  st=$(systemctl is-active $s 2>/dev/null); since=$(systemctl show $s -p ActiveEnterTimestamp --value 2>/dev/null)
  nr=$(systemctl show $s -p NRestarts --value 2>/dev/null)
  say "$s=$st since=[$since] restarts=$nr"
done
# local Bot API answers?
API=$(sudo -u ubuntu python3 - <<'PY' 2>&1
import json, urllib.request, re
tok = ""
for l in open("/home/ubuntu/wakhan/.env", encoding="utf-8"):
    if l.startswith("BOT_TOKEN="):
        tok = l.split("=", 1)[1].strip().strip('"').strip("'")
def call(base, m):
    try:
        with urllib.request.urlopen("%s/bot%s/%s" % (base, tok, m), timeout=8) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"ok": False, "description": type(e).__name__ + ":" + re.sub(r"\d{6,12}:[\w-]{30,}", "<token>", str(e))[:80]}
me = call("http://127.0.0.1:8081", "getMe")
wh = call("http://127.0.0.1:8081", "getWebhookInfo")
print("local_api getMe=%s user=@%s pending_updates=%s webhook=%s last_error=%s" % (
    me.get("ok"), (me.get("result") or {}).get("username"), (wh.get("result") or {}).get("pending_update_count"),
    bool((wh.get("result") or {}).get("url")), (wh.get("result") or {}).get("last_error_message") or me.get("description")))
PY
)
say "$API"
J=$(journalctl -u $SVC --since "-40 min" --no-pager -o cat 2>/dev/null)
say "last40min: polling_starts=$(grep -c 'Run polling' <<< "$J") tracebacks=$(grep -c Traceback <<< "$J") errors=$(grep -ciE 'error|exception' <<< "$J") idcard_lines=$(grep -ci idcard <<< "$J")"
say "--- last errors ---"
while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Exception|Traceback|WARNING|idcard|tabchi:|Failed|failed" <<< "$J" | tail -14 | red)
say "--- last lines ---"
while IFS= read -r l; do say "  $l"; done < <(tail -12 <<< "$J" | red)
say "--- installed parts ---"
say "  $(for m in WK_SEC_V1 WK_SEC_V2 WK_TABCHI_V1 WK_SEC_V3 WK_FUN_V1 WK_CMDS_V1 WK_IDCARD_V1 WK_IDCARD_V2 WK_WORLD_V1 WK_TAGS_V1; do grep -q "$m" $APP/bot.py && printf '%s ' "$m"; done)"
say "--- groups (title, active, approved, days left) ---"
while IFS= read -r l; do say "  $l"; done < <(sudo -u ubuntu python3 - <<'PY' 2>&1 | head -12
import sqlite3, time
c = sqlite3.connect("file:/home/ubuntu/wakhan/data/wakhan.db?mode=ro", uri=True)
try:
    rows = c.execute("select g.chat_id, g.title, g.paid_until, coalesce(a.enabled, 0) from groups g left join staff_activation a on a.chat_id=g.chat_id order by g.paid_until desc limit 10").fetchall()
except Exception as e:
    rows = []; print("db:", type(e).__name__, e)
for cid, t, pu, en in rows:
    print("%s | %s | paid=%s | approved=%s | days=%d" % (cid, (t or "")[:24], "yes" if pu > time.time() else "no", "yes" if en else "no", max(0, (pu - time.time()) // 86400)))
PY
)
# a stopped service is started again (nothing else is changed)
for s in telegram-bot-api $SVC; do
  if ! systemctl is-active --quiet $s; then systemctl restart $s; sleep 6; say "restarted $s -> $(systemctl is-active $s)"; fi
done
