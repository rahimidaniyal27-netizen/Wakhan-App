#!/usr/bin/env bash
# WAKHAN Guard — read-only scan for the next mini-app rev: how wstaff (credit / assistants / payments) and «پیام روزانه» (s["sched"]) work.
# Reads code and the database read-only; changes nothing; prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$APP" && sudo -u "$OWN" timeout 60 "$PY" - <<'PYF' 2>&1 | grep -E '^S6' | cut -c1-230
import sys, inspect, re, sqlite3
sys.path.insert(0, ".")
print("S6 start")
try:
    import wstaff
    for name in ("credit_change", "credit_command", "grant", "calculate", "subscription", "assistants", "set_assistant", "owner", "is_staff", "resolve_person",
                 "pending_payment", "mark_approved", "approved", "notify_operation", "notification", "known_bot_group", "bot_added", "STATE", "CREDIT", "DAY"):
        o = getattr(wstaff, name, None)
        if o is None:
            print("S6 wstaff.%s=missing" % name); continue
        if callable(o):
            try:
                sig = str(inspect.signature(o))
            except Exception:
                sig = "(?)"
            doc = (inspect.getdoc(o) or "").split("\n")[0][:90]
            print("S6 wstaff.%s%s %s| %s" % (name, sig, "async " if inspect.iscoroutinefunction(o) else "", doc))
        else:
            v = repr(o)
            print("S6 wstaff.%s = %s" % (name, re.sub(r"\d{6,}:[A-Za-z0-9_-]{20,}", "<redacted>", v)[:160]))
except Exception as e:
    print("S6 wstaff import: %s" % e)
src = open("bot.py", encoding="utf-8").read().split("\n")
for i, l in enumerate(src):
    if l.strip().startswith('if cmd == "sched":'):
        for j in range(i, min(i + 34, len(src))):
            print("S6 sched|%s" % src[j].rstrip()[:200])
        break
for i, l in enumerate(src):
    if "def _run_sched" in l or "async def sched_loop" in l or ("sched" in l and "async def" in l):
        print("S6 schedfn|%d|%s" % (i, l.strip()[:150]))
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
try:
    print("S6 orders_status=" + ";".join("%s:%d" % (r[0], r[1]) for r in c.execute("select status, count(*) from orders group by status")))
    print("S6 orders_cur=" + ";".join("%s:%d" % (r[0], r[1]) for r in c.execute("select cur, count(*) from orders group by cur")))
    print("S6 orders_method=" + ";".join("%s:%d" % (r[0], r[1]) for r in c.execute("select method, count(*) from orders group by method")))
    print("S6 orders_plan=" + ";".join("%s:%d" % (r[0], r[1]) for r in c.execute("select plan, count(*) from orders group by plan")))
    r = c.execute("select oid, plan, days, cur, amount, method, status, ts, porn, months, promo from orders order by ts desc limit 1").fetchone()
    print("S6 orders_sample=%s" % (list(r) if r else None))
    print("S6 sce=" + ";".join("%s:%d" % (r[0], r[1]) for r in c.execute("select result, count(*) from staff_credit_events group by result")))
    r = c.execute("select operation_id, chat_id, ts, substr(request,1,120), substr(result,1,60), notified from staff_credit_events order by ts desc limit 1").fetchone()
    print("S6 sce_sample=%s" % (list(r) if r else None))
except Exception as e:
    print("S6 db: %s" % e)
try:
    import json
    rows = c.execute("select chat_id, settings from groups").fetchall()
except Exception:
    rows = []
n = 0
for cid, st in rows:
    try:
        s = json.loads(st)
    except Exception:
        continue
    if s.get("sched"):
        print("S6 sched_sample=%s" % json.dumps(s["sched"][:2], ensure_ascii=False)[:220]); n += 1
    if n >= 2:
        break
if not n:
    cols = [r[1] for r in c.execute("pragma table_info(groups)")]
    print("S6 groups_cols=%s" % ",".join(cols))
print("S6 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
