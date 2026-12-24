#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 10: what Hyper Vision v1 and the AI layer did with the LAST media in the groups
# (journal lines, hyper_result traces, Gemini ai_media rows, wk_review cards, the group's hyper settings).
# Reads code, journal and the database read-only; changes nothing; prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
RED='s/[0-9]{6,}:[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{10,}|AIza[A-Za-z0-9_-]{10,}|gsk_[A-Za-z0-9]{10,}/<redacted>/g'
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S10 service=$(systemctl is-active wakhan-guard) wkhyper=$(sha256sum "$APP/wkhyper.py" 2>/dev/null | cut -c1-12) now=$(date +%H:%M:%S)"
sudo journalctl -u wakhan-guard --since '-60min' --no-pager 2>/dev/null | grep -iE 'hyper|hv:|second opinion|specialist|wmedia|semantic|ai_media|gemini|nsfw|porn|media' | tail -40 | sed -E "$RED" | cut -c1-190 | sed 's/^/S10 j| /'
cd "$APP" && sudo -u "$OWN" timeout 60 "$PY" - <<'PYF' 2>&1 | grep -E '^S10' | cut -c1-230
import re, ast, sqlite3, time, json, os
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{10,}|AIza[A-Za-z0-9_-]{10,}|[A-Za-z0-9+/_=-]{60,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S10 " + RED.sub("<redacted>", s)[:225])
def read(f):
    try:
        return open(f, encoding="utf-8").read()
    except Exception as e:
        out("noread", f, e); return ""
now = int(time.time())
# 1) where wmedia_review.trace writes, and how bot.py consumes the Gemini 'drugs' field
s = read("wmedia_review.py"); L = s.split("\n")
for i, l in enumerate(L):
    if re.match(r"\s*(async )?def trace\b", l):
        out("trace.def", i + 1)
        for j in range(i, min(i + 18, len(L))):
            t = L[j].strip()
            if t and not t.startswith("#"):
                out("trace.l", j + 1, "|", t[:170])
        break
hits = [i + 1 for i, l in enumerate(L) if re.search(r"drugs", l)]
out("wmedia.drugs_lines", hits[:20])
for i in hits[:10]:
    out("wmedia.drugs", i, "|", L[i - 1].strip()[:170])
b = read("bot.py"); B = b.split("\n")
hits = [i + 1 for i, l in enumerate(B) if re.search(r"drugs", l)]
out("bot.drugs_lines", hits[:20])
for i in hits[:12]:
    out("bot.drugs", i, "|", B[i - 1].strip()[:170])
# 2) the database: latest Gemini rows, review cards, traces
try:
    c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
    tabs = [t for (t,) in c.execute("select name from sqlite_master where type='table'")]
    out("db.tables_media", [t for t in tabs if re.search(r"ai_|review|trace|verdict|label|clean|hv_|media", t)])
    cols = [r[1] for r in c.execute("pragma table_info(ai_media)")]
    out("db.ai_media.cols", ",".join(cols))
    for r in c.execute("select * from ai_media order by ts desc limit 6").fetchall():
        d = dict(zip(cols, r))
        d = {k: (v if not isinstance(v, str) else v[:60]) for k, v in d.items()}
        if "ts" in d: d["age_min"] = (now - int(d["ts"] or 0)) // 60
        out("db.ai_media", json.dumps(d, ensure_ascii=False)[:210])
    for r in c.execute("select id, chat_id, user_id, action, status, ts, keys from wk_review order by id desc limit 8").fetchall():
        rid, cid, uid, action, status, ts, keys = r
        extra = ""
        try:
            k = json.loads(keys or "{}")
            if isinstance(k, dict):
                extra = json.dumps({x: k[x] for x in k if x in ("score", "so", "top", "mid", "cat")}, ensure_ascii=False)
        except Exception:
            extra = "keys=" + str(keys)[:40]
        out("db.wk_review", rid, cid, "u", uid, action, status, "age_min", (now - int(ts or 0)) // 60, extra[:120])
    for t in tabs:
        if re.search(r"trace", t):
            cols2 = [r[1] for r in c.execute("pragma table_info(%s)" % t)]
            out("db.trace_table", t, ",".join(cols2)[:150])
            for r in c.execute("select * from %s order by rowid desc limit 8" % t).fetchall():
                out("db.trace", json.dumps(dict(zip(cols2, r)), ensure_ascii=False, default=str)[:200])
    # the newest active groups and their hyper settings
    gcols = [r[1] for r in c.execute("pragma table_info(groups)")]
    out("db.groups.cols", ",".join(gcols)[:200])
    scol = next((x for x in gcols if x in ("s", "settings", "json", "data", "conf")), None)
    rows = c.execute("select * from groups order by rowid desc limit 6").fetchall()
    for r in rows:
        d = dict(zip(gcols, r))
        sd = {}
        if scol:
            try:
                sd = json.loads(d.get(scol) or "{}")
            except Exception:
                sd = {}
        keep = {k: sd.get(k) for k in ("hyper", "hv_drugs", "hv_weapon", "hv_gore", "hv_violence", "graphic_violence", "porn", "porn_level", "porn_action", "ai") if k in sd}
        out("db.group", d.get("id") or d.get("chat_id"), (d.get("title") or d.get("name") or "")[:20], "paid_until_h", ((int(d.get("paid_until") or 0) - now) // 3600) if "paid_until" in d else "?", json.dumps(keep, ensure_ascii=False)[:130])
    out("db.labels_recent", c.execute("select count(*) from wakhan_moderation_labels where ts>=?", (now - 3600,)).fetchone()[0])
except Exception as e:
    out("db.err", type(e).__name__, e)
print("S10 end")
PYF
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
