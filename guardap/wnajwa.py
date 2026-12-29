"""WAKHAN Guard — نجوا v3 (WK_NAJWA_V3): the classic inline whisper, made easy.

  1. Reply to someone and type «نجوا»: only you see a small «نوشتن نجوا» button (private message).
  2. The button puts @WakhanGuardBot into your typing field. Type the text: cards appear with the
     people you can whisper to, each with name and profile photo — the person you replied to first,
     then the people who whispered to you and the people you whispered to before.
  3. Tap a card: the whisper is posted as your own message (name via @bot) and tags them.
  4. Only the receiver can read it (Telegram's small window, up to 190 characters).
     After it is read, a «جواب» button lets them answer the same way.
Next time you only type @ and pick the bot: your people are already in the list.

Up to three people (rev 28): their ids side by side before or after the text («@a @b @c text»), or «نجوا @a @b @c». The list shows every person once: the one of my last whisper first. «🔥 text» = one-time, «⏳ text» = one hour. najwa.many=1, the people are in najwa_to; each has an own «read», and a one-time whisper burns for each alone.
"""
import asyncio, hashlib, html, json, os, re, time
from datetime import datetime, timedelta, timezone

import aiohttp

RL = "\u200f"
MAX_TO = 3       # one whisper can go to so many people
NAJWA_REV = 32   # rev 32: people can be taken out of the own list; rev 31: «شما @name، یک نجوا از طرف … دریافت کردید 💬»; rev 29: no reactions; rev 28: one whisper for up to three people; rev 27: one-time / one-hour whispers, reactions; whispers stay the sender's own message ("name via @bot")
MAX_LEN = 190
APP = {}
_S = {"http": None, "inline": None}


def _h(s):
    return html.escape(str(s or ""), quote=False)


def _plain(u):
    n = ((u.first_name or "") + (" " + u.last_name if getattr(u, "last_name", None) else "")).strip()
    return re.sub(r"[<>&\u200e\u200f]", "", n)[:30] or "User"


def _tag(uid, name):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name)) if uid else _h(name)


def _who(uid, name, username):
    """how the receiver is named inside a whisper: @username works everywhere (clickable, notifies);
    Telegram drops id links in messages sent through a bot, so they are only the fallback"""
    if username:
        return "@" + username
    return _tag(uid, name)


ZZ_ICON = {"🔒": "sealed", "🔓": "opened", "🗑": "trash", "↩️": "reply", "✍️": "sent", "📥": "inbox", "🔔": "request",
           "📊": "stats", "❓": "help", "🤫": "zemzema", "✅": "check", "⏳": "timer", "🔥": "once", "👀": "nosy", "❤️": "heart", "⭐": "star"}
_ZI = {"t": 0, "d": {}}


def zz_icons():
    """custom emoji ids of the «زمزی» pack (data/zz_icons.json, written by the upload script); {} when absent"""
    if time.time() - _ZI["t"] > 60:
        _ZI["t"] = time.time()
        try:
            _ZI["d"] = json.load(open(os.path.join(APP.get("_dir", "."), "data", "zz_icons.json")))
        except Exception:
            _ZI["d"] = {}
    return _ZI["d"]


def zz_icon(btn):
    """ZemZema buttons: the leading emoji becomes a «زمزی» icon when the pack is installed"""
    ids = zz_icons(); t = btn.get("text", "")
    if ids and " " in t:
        head, rest = t.split(" ", 1)
        k = ZZ_ICON.get(head)
        if k and ids.get(k):
            btn = dict(btn, text=rest, icon_custom_emoji_id=str(ids[k]))
    return btn


def zz_emoji(key, fallback):
    i = zz_icons().get(key)
    return '<tg-emoji emoji-id="%s">%s</tg-emoji>' % (i, fallback) if i else fallback


ZZT_OFF = {}    # sender id -> time Telegram refused «زمزی» emoji in their whisper (no Premium); retried after a day


def _zzt_ok(uid):
    t = ZZT_OFF.get(uid)
    return not (t and time.time() - t < 86400)


def _zzt(key, fallback, uid=0):
    """a «زمزی» emoji inside whisper text (ZemZema only; Telegram shows the plain emoji where it does not allow it)"""
    return zz_emoji(key, fallback) if APP.get("is_zz") and _zzt_ok(uid) else fallback


def _btn(text, data, style):
    # whisper buttons live on inline messages (sent by the user via the bot): Telegram drops custom emoji icons there,
    # so they keep their plain emoji
    if APP.get("is_zz"):
        return {"text": text, "callback_data": data, "style": style}
    try:
        return APP["btn"](text, data, style).model_dump(exclude_none=True)
    except Exception:
        return {"text": text, "callback_data": data, "style": style}


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS najwa(id TEXT PRIMARY KEY, cid INTEGER, from_id INTEGER, from_name TEXT,"
                  " to_id INTEGER, to_name TEXT, text TEXT, ts INTEGER, post_mid INTEGER DEFAULT 0, parent TEXT DEFAULT '',"
                  " seen_ts INTEGER DEFAULT 0)")
        cols = [r[1] for r in c.execute("pragma table_info(najwa)")]
        if "to_user" not in cols:
            c.execute("alter table najwa add column to_user TEXT DEFAULT ''")
        if "sent" not in cols:
            c.execute("alter table najwa add column sent INTEGER DEFAULT 0")
        if "from_user" not in cols:
            c.execute("alter table najwa add column from_user TEXT DEFAULT ''")
        for col, typ in (("mode", "TEXT DEFAULT ''"), ("expire", "INTEGER DEFAULT 0"), ("react", "TEXT DEFAULT ''"),
                         ("imid", "TEXT DEFAULT ''"), ("by_bot", "INTEGER DEFAULT 0"), ("many", "INTEGER DEFAULT 0"), ("to_hint", "INTEGER DEFAULT 0")):
            if col not in cols:
                c.execute("alter table najwa add column %s %s" % (col, typ))
        c.execute("CREATE TABLE IF NOT EXISTS najwa_nosy(wid TEXT, uid INTEGER, name TEXT, ts INTEGER, PRIMARY KEY(wid, uid))")
        c.execute("DELETE FROM najwa_nosy WHERE ts < ?", (int(time.time()) - 90 * 86400,))
        c.execute("CREATE TABLE IF NOT EXISTS najwa_people(uid INTEGER, pid INTEGER, name TEXT, username TEXT, ts INTEGER,"
                  " PRIMARY KEY(uid, pid))")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_pend(uid INTEGER PRIMARY KEY, data TEXT, ts INTEGER)")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_zzoffer(cid INTEGER PRIMARY KEY, ts INTEGER)")
        c.execute("DELETE FROM najwa WHERE ts < ? OR (sent=0 AND ts < ?)", (int(time.time()) - 90 * 86400, int(time.time()) - 2 * 86400))
        c.execute("CREATE TABLE IF NOT EXISTS najwa_to(wid TEXT, n INTEGER, uid INTEGER DEFAULT 0, name TEXT DEFAULT '', username TEXT DEFAULT '',"
                  " seen_ts INTEGER DEFAULT 0, react TEXT DEFAULT '', PRIMARY KEY(wid, n))")
        c.execute("CREATE INDEX IF NOT EXISTS najwa_to_uid ON najwa_to(uid)")
        c.execute("DELETE FROM najwa_to WHERE wid NOT IN (SELECT id FROM najwa)")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_hide(uid INTEGER, k TEXT, ts INTEGER, PRIMARY KEY(uid, k))")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_face(uid INTEGER PRIMARY KEY, ask INTEGER DEFAULT 0, done INTEGER DEFAULT 0, pid INTEGER DEFAULT 0)")
    try:      # pictures (numbers from 10^15 on) are made again when they are needed
        for f in os.listdir(APP["updir"]) if APP.get("updir") else ():
            p = os.path.join(APP["updir"], f)
            if len(f) > 15 and time.time() - os.path.getmtime(p) > 3 * 86400:
                os.remove(p)
    except OSError:
        pass


def _log(t):
    try:
        (APP.get("log") or __import__("logging").getLogger("wakhan")).warning("najwa-info: %s", str(t)[:200])
    except Exception:
        pass


def _pend_set(uid, p):
    """«نجوا» on someone's message: kept in the database so both bots (guard and ZemZema) see it"""
    with _db() as c:
        c.execute("insert or replace into najwa_pend(uid,data,ts) values(?,?,?)", (uid, json.dumps(p), int(time.time())))


def _pend_get(uid):
    with _db() as c:
        r = c.execute("select data, ts from najwa_pend where uid=?", (uid,)).fetchone()
    if not r or time.time() - r["ts"] > 900:
        return None
    try:
        return json.loads(r["data"])
    except Exception:
        return None


def _pend_pop(uid):
    p = _pend_get(uid)
    with _db() as c:
        c.execute("delete from najwa_pend where uid=? or ts<?", (uid, int(time.time()) - 900))
    return p


async def zz_api(method, **params):
    """calls of the whisper bot (@ZemZemaBot) — always on Telegram's own server"""
    z = APP.get("zz")
    if not z:
        return False, "no zz"
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    try:
        async with _S["http"].post("https://api.telegram.org/bot%s/%s" % (z["token"], method),
                                   json={k: v for k, v in params.items() if v is not None}) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else d.get("description", "")


# ---------------- up to three people ----------------
def _iso(n):
    """a name keeps its own writing direction inside a Dari line"""
    return "\u2068" + str(n) + "\u2069"


def _join(names):
    names = list(names)
    return names[0] if len(names) == 1 else "، ".join(names[:-1]) + " و " + names[-1] if names else ""


def _same(a, b):
    ua, ub = (a.get("to_user") or "").lower(), (b.get("to_user") or "").lower()
    return bool((a.get("to") and a.get("to") == b.get("to")) or (ua and ua == ub))


def _uniq(people, me=None, keep=False):
    """without doubles, bots and the sender"""
    out = []
    own = {"to": me.id, "to_user": me.username or ""} if me else {}
    bots = {(APP.get("ME") or {}).get("id"), (APP.get("zz") or {}).get("id"), 777000, 136817688, 1087968824}
    for p in people:
        un = (p.get("to_user") or "").lower()
        if not (p.get("to") or un) or p.get("to") in bots or un.endswith("bot") or (me and _same(p, own)) or any(_same(p, x) for x in out):
            continue
        out.append({"to": int(p.get("to") or 0), "to_name": p.get("to_name") or ("@" + p["to_user"] if un else str(p.get("to"))), "to_user": p.get("to_user") or ""})
        if keep and p.get("face"):
            out[-1]["face"] = p["face"]
    return out


def _tos(w):
    """the people of a whisper for several (once read from the table, kept in w)"""
    if "tos" not in w:
        with _db() as c:
            w["tos"] = [dict(r) for r in c.execute("select * from najwa_to where wid=? order by n", (w["id"],))]
    return w["tos"]


def _to_of(w, u):
    """the row of this reader, or None"""
    for t in _tos(w):
        if t["uid"] == u.id if t["uid"] else bool(u.username) and t["username"].lower() == u.username.lower():
            return t
    return None


def _pend_list(p):
    """the chosen people of a helper (old helpers hold one person)"""
    if not p:
        return []
    return p["list"] if "list" in p else [{k: p.get(k) for k in ("to", "to_name", "to_user")}]


def _pend_people(p, people):
    """rev 27 and older read the first person only"""
    f = people[0] if people else {"to": 0, "to_name": "", "to_user": ""}
    p.update(list=people, to=f["to"], to_name=f["to_name"], to_user=f["to_user"])
    return p


def _fresh(ppl):
    """today's name and @username of these people, as the guard saw them last"""
    with _db() as c:
        for x in ppl:
            try:
                if x["to"]:
                    r = c.execute("select user_id, name, username from wk_seen where user_id=? order by ts desc limit 1", (x["to"],)).fetchone()
                else:      # only a name for the eye: who may read is still decided by the @username alone
                    r = c.execute("select user_id, name, username from wk_seen where username=? collate nocase and ts>? order by ts desc limit 1",
                                  (x["to_user"], int(time.time()) - 7 * 86400)).fetchone()
            except Exception:
                r = None
            if not r:
                continue
            x["face"] = r["user_id"]
            n = re.sub(r"[<>&\u200e\u200f]", "", r["name"] or "").strip()[:30]
            if n:
                x["to_name"] = n
            if x["to"]:
                x["to_user"] = (r["username"] or "").lstrip("@")
    return ppl


def _keys(ppl):
    """under which names a person (or a group of people) is taken out of the list"""
    if len(ppl) > 1:
        return ["+" + "+".join(sorted(str(x["to"] or x["to_user"].lower()) for x in ppl))]
    x = ppl[0]
    return ([str(x["to"])] if x["to"] else []) + (["@" + x["to_user"].lower()] if x["to_user"] else [])


def _hide(uid, ppl, on=True):
    with _db() as c:
        for k in _keys(ppl):
            if on:
                c.execute("insert or replace into najwa_hide(uid,k,ts) values(?,?,?)", (uid, k, int(time.time())))
            else:
                c.execute("delete from najwa_hide where uid=? and k=?", (uid, k))


def _recent(uid, uname=""):
    """the people of this person, by their own last step (whispered to them or read their whisper), the newest first.
    An unread whisper stands in the second place. At most one group of several people"""
    ev, unread = [], []
    one = lambda i, n, un: [{"to": i or 0, "to_name": n or "", "to_user": un or ""}]
    with _db() as c:
        def now_named(i, un, hint):
            """written to by @name and not read yet: the same person may have another @name today"""
            if i or not hint:
                return i, un
            try:
                r = c.execute("select username from wk_seen where user_id=? order by ts desc limit 1", (hint,)).fetchone()
            except Exception:
                r = None
            if r is None:
                return i, un
            return (0, r["username"].lstrip("@")) if r["username"] else (hint, "")
        for r in c.execute("select to_id, to_name, to_user, to_hint, max(ts) t from najwa where from_id=? and many=0 and (sent<>0 or seen_ts>0)"
                           " group by to_id, lower(to_user) order by t desc limit 20", (uid,)):
            i, un = now_named(r["to_id"], r["to_user"], r["to_hint"])
            ev.append((r["t"], one(i, r["to_name"], un)))
        for r in c.execute("select from_id, from_name, from_user, max(s) t, min(s) o, max(ts) ts from (select from_id, from_name, from_user, seen_ts s, ts from najwa"
                           " where (to_id=? or (to_id=0 and to_user<>'' and lower(to_user)=?)) and from_id<>? and many=0 and (sent<>0 or seen_ts>0) union all select n.from_id, n.from_name, n.from_user, t.seen_ts, n.ts from najwa n"
                           " join najwa_to t on t.wid=n.id where (t.uid=? or (t.uid=0 and t.username<>'' and lower(t.username)=?)) and (n.sent<>0 or t.seen_ts>0)) group by from_id order by ts desc limit 20",
                           (uid, uname.lower(), uid, uid, uname.lower())):
            if r["o"] == 0 and r["ts"] > time.time() - 7 * 86400:
                unread.append((r["ts"], one(r["from_id"], r["from_name"], r["from_user"])))
            if r["t"]:
                ev.append((r["t"], one(r["from_id"], r["from_name"], r["from_user"])))
        for r in c.execute("select pid, name, username, ts from najwa_people where uid=? order by ts desc limit 20", (uid,)):
            ev.append((r["ts"], one(r["pid"], r["name"], r["username"])))
        for r in c.execute("select n.*, max(case when n.from_id=? then n.ts else t.seen_ts end) step from najwa n join najwa_to t on t.wid=n.id"
                           " where n.many=1 and n.sent not in (0,-1) and (n.from_id=? or t.uid=?) group by n.id having step>? order by step desc limit 1",
                           (uid, uid, uid, int(time.time()) - 7 * 86400)):
            w = dict(r)
            ppl = [{"to": t["uid"], "to_name": t["name"], "to_user": t["username"]} for t in _tos(w) if t["uid"] != uid]
            if w["from_id"] != uid:
                ppl.insert(0, {"to": w["from_id"], "to_name": w["from_name"], "to_user": w.get("from_user") or ""})
            if len(ppl) > 1:
                ev.append((w["step"] + 0.5, ppl))
    with _db() as c:
        hid = {r["k"]: r["ts"] for r in c.execute("select k, ts from najwa_hide where uid=?", (uid,))}
    if hid:      # taken out: gone until the next whisper between the two; a group goes with each of its people
        gone = lambda t, ppl: any(hid.get(k, -1) >= int(t) for k in _keys(ppl) + [k for x in ppl for k in _keys([x])])
        ev = [(t, p) for t, p in ev if not gone(t, p)]
        unread = [(t, p) for t, p in unread if not gone(t, p)]
    out = [p for _, p in sorted(ev, key=lambda e: -e[0])]
    return out[:1] + [p for _, p in unread] + out[1:]


def _cards(u, first=()):
    """the list of this person: everybody and every group once"""
    uniq = []
    for ppl in list(first) + _recent(u.id, u.username or ""):
        ppl = _uniq(_fresh(_uniq(ppl, u)), u, keep=True)[:MAX_TO]
        if ppl and not any(len(ppl) == len(x) and all(any(_same(i, j) for j in x) for i in ppl) for x in uniq):
            uniq.append(ppl)
    return uniq


# ---------------- «فهرست نجوای من»: in the private chat with the whisper bot ----------------
def _eid(ppl):
    return hashlib.sha1(_keys(ppl)[0].encode()).hexdigest()[:12]


def _title(ppl):
    return _join(_iso(x["to_name"][:16] if len(ppl) > 1 else x["to_name"]) for x in ppl)


LAST_OUT = {}     # uid -> the one taken out last


def edit_view(u, done=""):
    """text and buttons of the own list: a tap on a name takes it out"""
    cards = _cards(u)[:20]
    text = "%s<b>فهرست نجوای من</b>\n%s%s" % (RL, RL, "روی هر نام بزن تا از فهرست حذف شود." if cards else "فهرستت خالی است.")
    if done:
        text += "\n\n%s%s" % (RL, done)
    rows, row = [], []
    for ppl in cards:
        b = {"text": "✕ " + _title(ppl), "callback_data": "nj:~e" + _eid(ppl), "style": "primary"}
        if len(ppl) > 1:
            rows.append([b])
            continue
        row.append(b)
        if len(row) == 2:
            rows.append(row[::-1]); row = []
    if row:
        rows.append(row)
    if done and LAST_OUT.get(u.id):
        rows.append([{"text": "↩️ برگرداندن", "callback_data": "nj:~z", "style": "success"}])
    rows.append([{"text": "برگشت و نوشتن نجوا", "switch_inline_query": "", "style": "success"}])
    return text, {"inline_keyboard": rows}


async def on_edit(q):
    """l = show the list, e = take one out, z = bring the last one back"""
    from aiogram.types import InlineKeyboardMarkup as KM
    u, act, done = q.from_user, q.data[4], ""
    if act == "e":
        hit = next((p for p in _cards(u)[:20] if _eid(p) == q.data[5:]), None)
        if hit:
            _hide(u.id, hit)
            LAST_OUT[u.id] = hit
            done = "✓ <b>%s</b> از فهرست حذف شد" % _h(_title(hit))
    elif act == "z":
        hit = LAST_OUT.pop(u.id, None)
        if hit:
            _hide(u.id, hit, False)
            done = "<b>%s</b> برگشت" % _h(_title(hit))
    await q.answer()
    if not q.message:
        return
    text, kb = edit_view(u, done)
    try:
        await q.bot.edit_message_text(text, chat_id=q.message.chat.id, message_id=q.message.message_id, parse_mode="HTML", reply_markup=KM.model_validate(kb))
    except Exception as e:
        if "not modified" not in str(e):
            _log("list edit: %s" % type(e).__name__)


def helper_view(p, zz):
    """text and the one button of the private helper"""
    names = _join(_iso(_h(x["to_name"])) for x in _pend_list(p))
    text = "%s%s نجوا برای <b>%s</b> جان\n%sدکمه را بزن و متن نجوا را بنویس" % (RL, zz_emoji("sealed", "🔒") if zz else "🔒", names, RL)
    b = {"text": "✍️ نوشتن نجوا", "switch_inline_query_current_chat": "", "style": "success"}
    return text, {"inline_keyboard": [[zz_icon(b) if zz else b]]}


_ID = r"(?:@[A-Za-z][A-Za-z0-9_]{3,31}(?![A-Za-z0-9_])|\d{%d,15}(?!\d))"
IDS_FIRST = re.compile(r"^((?:" + _ID % 8 + r"[\s،,]*)+)(?!" + _ID % 8 + r")(?=\S)")
IDS_LAST = re.compile(r"(?:(?<![A-Za-z0-9_.])(?=@)|(?<![\w.])(?=\d))((?:" + _ID % 7 + r"[\s،,]*)+)$")


def split_ids(text):
    """(text, people) of what stands in the typing field: the ids side by side at the start, else at the end.
    An id inside the text stays text"""
    m = IDS_FIRST.search(text)
    if m:
        text, ids = text[m.end():].strip(), m.group(1)
    else:
        m = IDS_LAST.search(text)
        if not m:
            return text, []
        text, ids = text[:m.start()].strip(" \t\n،,"), m.group(1)
    return text, [{"to": int(v), "to_name": v, "to_user": ""} if v.isdigit() else {"to": 0, "to_name": v, "to_user": v[1:]}
                  for v in re.findall(r"@[A-Za-z0-9_]+|\d+", ids)]


def _get(wid):
    with _db() as c:
        r = c.execute("select * from najwa where id=?", (wid,)).fetchone()
    return dict(r) if r else None


async def api(bot, method, **params):
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    url = bot.session.api.api_url(token=bot.token, method=method)
    try:
        async with _S["http"].post(url, json={k: v for k, v in params.items() if v is not None}) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else d.get("description", "")


async def _inline_on(bot):
    if _S["inline"] is None or time.time() - _S["inline"][0] > 600:
        try:
            me = await bot.get_me()
            _S["inline"] = (time.time(), bool(me.supports_inline_queries))
        except Exception:
            return True
    return _S["inline"][1]


def _local_time(g):
    tz = None
    try:
        name = (g.get("s") or {}).get("city_tz")
        if name:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(name)
    except Exception:
        tz = None
    return datetime.now(tz or timezone(timedelta(hours=4, minutes=30))).strftime("%H:%M")


# ---------------- 1. «نجوا» on someone's message ----------------
def _targets(m):
    """everybody named by the command: the person replied to, @names, numbers"""
    r, u = m.reply_to_message, m.from_user
    out, txt = [], m.text or ""
    raw = txt.encode("utf-16-le")
    if r and r.from_user and not r.from_user.is_bot:
        out.append({"to": r.from_user.id, "to_name": _plain(r.from_user), "to_user": r.from_user.username or ""})
    for e in (m.entities or []):
        if e.type == "text_mention" and e.user and not e.user.is_bot:
            out.append({"to": e.user.id, "to_name": _plain(e.user), "to_user": e.user.username or ""})
        elif e.type == "mention":
            t = raw[e.offset * 2:(e.offset + e.length) * 2].decode("utf-16-le")
            out.append({"to": 0, "to_name": t, "to_user": t[1:]})
    out += [{"to": int(t), "to_name": t, "to_user": ""} for t in txt.split()[1:] if re.fullmatch(r"\d{4,15}", t)]
    if not out and r and r.from_user and r.from_user.is_bot:   # «نجوا» on a whisper: answer its sender
        with _db() as c:
            w = c.execute("select * from najwa where cid=? and post_mid=?", (m.chat.id, r.message_id)).fetchone()
        if w and w["to_id"] == u.id:
            out.append({"to": w["from_id"], "to_name": w["from_name"], "to_user": ""})
    return out, r.message_id if r else 0


async def start(m, g, old):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    hit, reply_mid = _targets(m)
    hit = _uniq(hit, u)
    if not hit or not await _inline_on(bot):
        return await old(m, g)
    before = _pend_get(u.id)
    hit = hit[:MAX_TO]
    for x in hit:
        if x["to"] and x["to_name"] == str(x["to"]):
            try:
                mem = (await bot.get_chat_member(cid, x["to"])).user
                x.update(to_name=_plain(mem), to_user=mem.username or "")
            except Exception:
                pass
        x["to_name"] = re.sub(r"[<>&]", "", x["to_name"])[:32]
    try:
        await APP["_del"](bot, cid, m.message_id)
    except Exception:
        pass
    if before:
        await _drop_helper(bot, u.id, before)
    pend = _pend_people({"cid": cid, "reply": reply_mid, "ts": time.time(), "eid": 0, "by": ""}, hit)
    _pend_set(u.id, pend)
    if APP.get("zz"):   # @ZemZemaBot is in this group: its button puts the short name into the typing field
        text, kb = helper_view(pend, True)
        ok, res = await zz_api("sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                               ephemeral_message_parameters={"receiver_user_id": u.id})
        if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
            pend.update(eid=res["ephemeral_message_id"], by="zz")
            _pend_set(u.id, pend)
            return
        if ok and isinstance(res, dict) and res.get("message_id"):
            await zz_api("deleteMessage", chat_id=cid, message_id=res["message_id"])
        _log("zz helper %s: %s" % (cid, res if not ok else "no ephemeral id"))
    text, kb = helper_view(pend, False)
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                        ephemeral_message_parameters={"receiver_user_id": u.id})
    if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
        pend.update(eid=res["ephemeral_message_id"], by="me")
        _pend_set(u.id, pend)
        return
    if ok and isinstance(res, dict) and res.get("message_id"):   # not private: remove at once
        await api(bot, "deleteMessage", chat_id=cid, message_id=res["message_id"])
    # app or server without private messages: a short public helper that the cleaner removes after a minute
    from aiogram.types import InlineKeyboardMarkup as KM
    try:
        await bot.send_message(cid, text, parse_mode="HTML", reply_markup=KM.model_validate(kb))
    except Exception:
        _pend_pop(u.id)
        return await old(m, g)


# ---------------- 2. typing: cards with name and photo ----------------
COLORS = [((255, 132, 94), (212, 82, 70)), ((254, 187, 91), (246, 129, 54)), ((182, 148, 249), (108, 97, 223)),
          ((154, 209, 100), (70, 186, 67)), ((91, 203, 227), (53, 154, 212)), ((92, 175, 250), (64, 138, 207)),
          ((255, 138, 172), (217, 85, 116))]


FACE = {}          # uid -> (time, picture number, state)


def _letter_avatar(uid, name):
    """a calm picture for people without a photo: colour and first letter; a figure when the name has no letter"""
    import io, os, unicodedata
    from PIL import Image, ImageDraw, ImageFont
    S = 320
    top, bottom = COLORS[uid % len(COLORS)]
    im = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(im)
    for y in range(S):
        t = y / (S - 1)
        d.line((0, y, S, y), fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    ch = next((c for c in unicodedata.normalize("NFKC", name or "") if c.isalpha()), "").upper()
    font = None
    for f in (os.path.join(APP.get("_dir", "."), "wkid_fonts", "Vazirmatn-Bold.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(f, 150)
            break
        except Exception:
            pass
    if ch and font:
        d.text((S / 2, S / 2), ch, font=font, fill=(255, 255, 255), anchor="mm")
    else:
        d.ellipse((108, 62, 212, 166), fill=(255, 255, 255))
        d.ellipse((60, 190, 260, 430), fill=(255, 255, 255))
    im = im.resize((160, 160), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def _num(*key):
    """the number under which a picture is served; new content, new number"""
    return 10 ** 15 + int(hashlib.sha1("|".join(map(str, key)).encode()).hexdigest()[:11], 16)


def _put(pid, data=None):
    """write the picture (or keep an existing one alive: the web page serves files of the last day)"""
    f = os.path.join(APP["updir"], "%d.jpg" % pid)
    if data is None:
        try:
            if time.time() - os.path.getmtime(f) > 3600:
                os.utime(f)
            return True
        except OSError:
            return False
    try:
        tmp = "%s.%s.tmp" % (f, os.urandom(3).hex())
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, f)
        return True
    except OSError:
        return False


async def _photo_of(bot, uid):
    """(version, size object to download) of someone's current photo as this bot sees it"""
    try:
        ph = await bot.get_user_profile_photos(uid, limit=1)
        if ph.photos:
            sz = ph.photos[0]
            z = sz[min(1, len(sz) - 1)]
            return z.file_unique_id, z.file_id
    except Exception:
        pass
    try:
        p = (await bot.get_chat(uid)).photo
        if p:
            return p.small_file_unique_id, p.small_file_id
    except Exception:
        pass
    return "", ""


def _ask(uid, name=None):
    """the whisper bot does not see a photo: the guard, which sits in the groups, looks too (najwa_face)"""
    with _db() as c:
        r = c.execute("select pid, done from najwa_face where uid=?", (uid,)).fetchone()
        if r is None or time.time() - r["done"] > 600:
            c.execute("insert into najwa_face(uid, ask) values(?,?) on conflict(uid) do update set ask=excluded.ask", (uid, int(time.time())))
    return r["pid"] if r else 0


async def _face(bot, uid, name):
    """the number of this person's picture: the photo of today, else a letter"""
    import io
    k = uid or name
    c = FACE.get(k)
    if c and time.time() - c[0] < (120 if c[2] else 15) and _put(c[1]):
        return c[1]
    pid, real = 0, False
    if uid:
        ver, fid = await _photo_of(bot, uid)
        if ver:
            pid = _num("p", uid, ver)
            if not _put(pid):
                try:
                    buf = io.BytesIO()
                    await bot.download(fid, destination=buf)
                    pid = pid if buf.getvalue() and _put(pid, buf.getvalue()) else 0
                except Exception as e:
                    _log("face: %s" % type(e).__name__)
                    pid = c[1] if c and c[2] and _put(c[1]) else 0
        elif APP.get("is_zz"):
            pid = _ask(uid)
            pid = pid if pid and _put(pid) else 0
        real = bool(pid)
    if not pid:
        seed = uid or int(hashlib.sha1((name or "?").lower().encode()).hexdigest()[:6], 16)
        pid = _num("l28", seed, name)
        if not _put(pid) and not _put(pid, _letter_avatar(seed, (name or "").lstrip("@"))):
            return 0
    if len(FACE) > 5000:
        FACE.clear()
    FACE[k] = (time.time(), pid, real)
    return pid


async def face_loop(bot):
    """guard side: fetch the photos the whisper bot could not see, first as the bot, then with the helper account"""
    import io
    while True:
        await asyncio.sleep(1.5)
        try:
            with _db() as c:
                rows = [r["uid"] for r in c.execute("select uid from najwa_face where ask>done limit 5")]
            for uid in rows:
                pid = 0
                ver, fid = await _photo_of(bot, uid)
                try:
                    if ver:
                        pid = _num("p", uid, ver)
                        if not _put(pid):
                            buf = io.BytesIO()
                            await bot.download(fid, destination=buf)
                            pid = pid if buf.getvalue() and _put(pid, buf.getvalue()) else 0
                    else:
                        import wprofile_guard as PG
                        cl = await asyncio.wait_for(PG.connect(), 15)
                        with _db() as c:
                            r = c.execute("select username from wk_seen where user_id=? order by ts desc limit 1", (uid,)).fetchone()
                        un = r["username"] if r else ""
                        data = None
                        if cl:
                            try:
                                ent = await asyncio.wait_for(cl.get_entity(uid), 10)
                            except Exception:
                                ent = await asyncio.wait_for(cl.get_entity(un), 10) if un else None
                            if ent is not None and getattr(ent, "id", 0) == uid:
                                data = await asyncio.wait_for(cl.download_profile_photo(ent, file=bytes, download_big=False), 20)
                        if data:
                            pid = _num("p", uid, hashlib.sha1(data).hexdigest())
                            pid = pid if _put(pid, data) else 0
                except Exception as e:
                    _log("face %s" % type(e).__name__)
                with _db() as c:
                    c.execute("update najwa_face set pid=?, done=? where uid=?", (pid, int(time.time()) + 1, uid))
        except Exception as e:
            _log("face loop: %s" % e)


async def _party_photo(bot, tos):
    """one square picture with the faces of two or three people; returns its number (0: none)"""
    try:
        import io
        ids = await asyncio.gather(*[_face(bot, x.get("face") or x["to"], x["to_name"]) for x in tos[:MAX_TO]])
        pid = _num("g", *ids)
        if _put(pid):
            return pid
        from PIL import Image, ImageOps
        ims = [Image.open(os.path.join(APP["updir"], "%d.jpg" % i)).convert("RGB") for i in ids]
        S, G = 160, 4
        h = (S - G) // 2
        boxes = [(h + G, 0, h, S), (0, 0, h, S)] if len(ims) == 2 else [(h + G, 0, h, S), (0, 0, h, h), (0, h + G, h, h)]
        out = Image.new("RGB", (S, S), (255, 255, 255))
        for im, (x, y, bw, bh) in zip(ims, boxes):
            out.paste(ImageOps.fit(im, (bw, bh), Image.LANCZOS), (x, y))
        buf = io.BytesIO()
        out.save(buf, "JPEG", quality=90)
        return pid if _put(pid, buf.getvalue()) else 0
    except Exception as e:
        _log("party photo: %s" % type(e).__name__)
        return 0


def _draft(u, tos, text, mode, cid):
    """the row of a card before it is sent. The same words to the same people get a new number once the earlier whisper is out:
    otherwise the new one would already count as read, burned or deleted"""
    now = int(time.time())
    if len(tos) == 1:
        seed = "%d|%s|%s|%s" % (u.id, tos[0]["to"], tos[0]["to_user"], text) + ("|" + mode if mode else "")
    else:
        seed = "%d|+%s|%s|%s" % (u.id, "+".join(sorted("%s:%s" % (x["to"], x["to_user"].lower()) for x in tos)), text, mode)
    with _db() as db:
        for k in range(200):
            wid = hashlib.sha1((seed + ("|#%d" % k if k else "")).encode()).hexdigest()[:12]
            r = db.execute("select sent, seen_ts from najwa where id=?", (wid,)).fetchone()
            if r is None or (r["sent"] == 0 and not r["seen_ts"]
                             and not db.execute("select 1 from najwa_to where wid=? and seen_ts>0", (wid,)).fetchone()):
                break
        many = len(tos) > 1
        f = {"to": 0, "to_name": _join(x["to_name"] for x in tos), "to_user": ""} if many else tos[0]
        if r is None:
            db.execute("insert or ignore into najwa(id,cid,from_id,from_name,to_id,to_name,text,ts,to_user,sent,from_user,mode,expire,by_bot,many,to_hint)"
                       " values(?,?,?,?,?,?,?,?,?,0,?,?,?,?,?,?)",
                       (wid, cid or 0, u.id, _plain(u), f["to"], f["to_name"], text, now, f["to_user"] or "", u.username or "", mode,
                        now + 3600 if mode == "hour" else 0, (APP.get("ME") or {}).get("id") or 0, int(many), 0 if many or f["to"] else f.get("face") or 0))
            if many:
                db.executemany("insert or ignore into najwa_to(wid,n,uid,name,username) values(?,?,?,?,?)",
                               [(wid, n, x["to"], x["to_name"], x["to_user"]) for n, x in enumerate(tos)])
        else:
            db.execute("update najwa set ts=?, expire=? where id=? and sent=0", (now, now + 3600 if mode == "hour" else 0, wid))
    return wid


def _up_url(base, uid):
    """signed picture link: Telegram can fetch it without login (web.py WK_UP_SIGNED)"""
    import hmac
    if "upkey" not in _S:
        try:
            _S["upkey"] = open(os.path.join(APP.get("_dir", "."), "data", "up.key"), "rb").read().strip()
        except Exception:
            _S["upkey"] = b""
    if not _S["upkey"]:
        return base + "up/%d.jpg" % uid
    url = base + "zp/%d.jpg" % uid
    if _S["upkey"]:
        url += "?s=" + hmac.new(_S["upkey"], str(uid).encode(), hashlib.sha256).hexdigest()[:20]
    return url


async def on_inline(q):
    from aiogram.types import (InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardMarkup as KM,
                               InlineQueryResultsButton)
    bot, u = q.bot, q.from_user
    text = (q.query or "").strip()
    text, typed = split_ids(text)
    mode = ""
    mm = re.match(r"(?:(🔥)|(⏳|⌛)\ufe0f?)\s+(?=\S)", text) or re.match(r"(?:(یک[\u200c ]?بار)|((?:1|یک)[\u200c ]?ساعته?))\s*:\s*(?=\S)", text)
    if mm:           # «🔥 text» burns after reading, «⏳ text» goes after an hour
        mode, text = "once" if mm.group(1) else "hour", text[mm.end():].strip()
        if not typed:      # «🔥 @a @b text»
            text, typed = split_ids(text)
    typed = _uniq(typed, u)
    many = len(typed) > MAX_TO
    pend = _pend_get(u.id)
    helper = _uniq(_pend_list(pend), u)
    uniq = _cards(u, [typed, helper])        # named in the text, chosen in the helper, then the last ones
    uniq = uniq[:8]
    if not many and not text and not typed and not helper and uniq and APP.get("is_zz"):      # nothing written yet: the way to the own list
        return await q.answer([], cache_time=0, is_personal=True, button=InlineQueryResultsButton(text="✕ حذف کسی از فهرست نجوا", start_parameter="edit"))
    if many or not text or len(text) > MAX_LEN or not uniq:
        if many:
            msg = "⚠️ یک نجوا برای حداکثر %d نفر" % MAX_TO
        elif not text:
            msg = "متن نجوا را بنویس"
        elif len(text) > MAX_LEN:
            msg = "%d حرف زیاد است؛ کوتاه‌ترش کن" % (len(text) - MAX_LEN)
        else:
            msg = "آیدی گیرنده را هم بنویس؛ تا %d آیدی کنار هم" % MAX_TO
        return await q.answer([], cache_time=0, is_personal=True,
                              button=InlineQueryResultsButton(text=msg, start_parameter="najwa_help"))
    base = (APP.get("WEBAPP_URL") or "https://sub.kabulcafe.uk/wk/").rstrip("/") + "/"
    photos = await asyncio.gather(*[_party_photo(bot, p) if len(p) > 1 else _face(bot, p[0].get("face") or p[0]["to"], p[0]["to_name"]) for p in uniq])
    res = []
    for ppl, ph in zip(uniq, photos):
        n = len(ppl)
        wid = _draft(u, ppl, text, mode, (pend or {}).get("cid") if helper and ppl[0]["to"] == helper[0]["to"] else 0)
        w0 = {"id": wid, "to_id": ppl[0]["to"], "to_name": ppl[0]["to_name"], "to_user": ppl[0]["to_user"], "from_id": u.id, "from_name": _plain(u), "mode": mode, "seen_ts": 0}
        if n > 1:
            w0.update(many=1, tos=[{"uid": x["to"], "name": x["to_name"], "username": x["to_user"], "seen_ts": 0, "react": ""} for x in ppl])
        desc = {"": RL + "%d نفر" % n if n > 1 else "@" + ppl[0]["to_user"] if ppl[0]["to_user"] and not ppl[0]["to_name"].startswith("@") else None,
                "once": "یک‌بار خواندنی", "hour": RL + "1 ساعت بعد پاک می‌شود"}[mode]
        res.append(InlineQueryResultArticle(
            id=wid, title=_join(_iso(x["to_name"][:16] if n > 1 else x["to_name"]) for x in ppl), description=desc,
            thumbnail_url=_up_url(base, ph) if ph else None,
            input_message_content=InputTextMessageContent(message_text=render(w0), parse_mode="HTML"),
            reply_markup=KM.model_validate(kb_whisper(wid, read=False))))
    try:
        await q.answer(res, cache_time=0, is_personal=True)
    except Exception as e:
        if "tg-emoji" not in str([r.input_message_content.message_text for r in res]):
            raise
        ZZT_OFF[u.id] = time.time()   # Telegram refused the «زمزی» emoji for this sender: plain emoji for them
        _log("zz text emoji refused: %s" % e)
        for r in res:
            r.input_message_content.message_text = re.sub(r'<tg-emoji emoji-id="\d+">(.*?)</tg-emoji>', r"\1", r.input_message_content.message_text)
        await q.answer(res, cache_time=0, is_personal=True)


# ---------------- 3. the whisper lands in the group ----------------
def _remember(uid, pid, name, username, ts=0):
    if not pid:
        return
    with _db() as c:
        c.execute("insert or replace into najwa_people(uid,pid,name,username,ts) values(?,?,?,?,?)",
                  (uid, pid, name, username or "", int(ts or time.time())))
        c.execute("delete from najwa_people where uid=? and pid not in"
                  " (select pid from najwa_people where uid=? order by ts desc limit 20)", (uid, uid))


def _remember_all(uid, w):
    if not w.get("many"):
        return _remember(uid, w["to_id"], w["to_name"], w["to_user"])
    for t in reversed(_tos(w)):
        _remember(uid, t["uid"], t["name"], t["username"])


async def on_sent(m):
    """a whisper sent via the bot: put it under the right message and remember the person"""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    try:
        data = next(b.callback_data for row in m.reply_markup.inline_keyboard for b in row
                    if (b.callback_data or "").startswith("nj:~w"))
    except Exception:
        _log("sent: no read button in message %s (markup=%s)" % (m.message_id, bool(m.reply_markup)))
        return
    wid = data[5:]
    w = _get(wid)
    if not w or w["from_id"] != u.id:
        _log("sent: whisper %s not found for %s" % (wid, u.id))
        return
    p = _pend_pop(u.id)
    if not p:
        _log("sent: no pending helper for %s" % u.id)
    post_mid = m.message_id   # stays the sender's own message ("name via @bot"); it tags the receiver
    with _db() as c:
        c.execute("update najwa set sent=1, cid=?, post_mid=?, ts=? where id=?", (cid, post_mid, int(time.time()), wid))
    _remember_all(u.id, w)
    await _drop_helper(bot, u.id, p)


async def _drop_helper(bot, uid, p):
    if not p or not p.get("eid"):
        return
    kw = dict(chat_id=p["cid"], receiver_user_id=uid, ephemeral_message_id=p["eid"])
    ok, res = None, ""
    if p.get("by") == "zz" and APP.get("zz") and not APP.get("is_zz"):
        ok, res = await zz_api("deleteEphemeralMessage", **kw)
    elif p.get("by") == ("zz" if APP.get("is_zz") else "me"):
        ok, res = await api(bot, "deleteEphemeralMessage", **kw)
    _log("helper delete by=%s ok=%s %s" % (p.get("by"), ok, "" if ok else res))


ADD_ZZ = re.compile(r"^[/!]?افزودن[\s_\u200c]+(?:نجوا|زمزمه)(?:@\w+)?$")


async def add_zz(m):
    """«افزودن نجوا»: the helper account invites @ZemZemaBot, the guard makes it an admin (delete messages only).
    Same authorization as «افزودن هلپر»: the bot owner and global assistants."""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    async def say(t):
        try:
            await m.reply(zz_emoji("zemzema", "🤫") + " " + _h(t), parse_mode="HTML")
        except Exception:
            try:
                await m.reply("🤫 " + t)
            except Exception:
                pass
    try:
        import whelper_invite as HI
        allowed = HI.allowed(u.id) if u and not u.is_bot else False
    except Exception:
        allowed = bool(u and u.id == APP.get("OWNER"))
    if not allowed:
        return await say("این دستور فقط برای سازنده و دستیارانش است.")
    z = APP.get("zz")
    if not z:
        return await say("ربات زمزمه روی سرور نصب نیست.")
    if m.chat.type != "supergroup":
        return await say("برای افزودن زمزمه، گروپ باید سوپرگروپ باشد.")
    try:
        own = await bot.get_chat_member(cid, APP["ME"]["id"])
    except Exception:
        own = None
    if not own or own.status != "administrator" or not getattr(own, "can_invite_users", False) or not getattr(own, "can_promote_members", False):
        return await say("به واخان صلاحیت دعوت اعضا و افزودن ادمین بدهین.")

    async def zz_status():
        ok, res = await zz_api("getChatMember", chat_id=cid, user_id=z["id"])
        return res.get("status") if ok and isinstance(res, dict) else ""

    async def promote():
        try:
            await bot.promote_chat_member(cid, z["id"], can_delete_messages=True)
            try:
                await bot.set_chat_administrator_custom_title(cid, z["id"], "نجوا")
            except Exception:
                pass
            return True
        except Exception as e:
            _log("zz promote %s: %s" % (cid, e))
            return False

    st = await zz_status()
    if st == "administrator":
        return await say("زمزمه از قبل در این گروپ ادمین است ✅")
    if st in ("member", "restricted"):
        return await say("زمزمه ادمین شد ✅" if await promote() else "زمزمه عضو است ولی ادمین‌کردنش نشد؛ صلاحیت‌های واخان را بررسی کنین.")
    if st == "kicked":
        try:
            await bot.unban_chat_member(cid, z["id"], only_if_banned=True)
        except Exception:
            pass
    # the helper account brings the bot in (bots cannot add bots)
    try:
        import wprofile_guard as PG
        client = await asyncio.wait_for(PG.connect(), 15)
        helper = await asyncio.wait_for(client.get_me(), 8) if client else None
    except Exception:
        client, helper = None, None
    if not client or not helper:
        return await say("اکانت کمکی وصل نیست؛ زمزمه را دستی اضافه کنین.")
    def present(x):
        return x is not None and (x.status in ("creator", "administrator", "member") or (x.status == "restricted" and getattr(x, "is_member", False)))
    try:
        hm = await bot.get_chat_member(cid, helper.id)
    except Exception:
        hm = None
    if not present(hm):
        try:
            import whelper_invite as HI
            await HI.add_helper(m.model_copy(update={"text": "افزودن هلپر"}))
        except Exception as e:
            _log("zz add: helper join %s" % e)
        try:
            hm = await bot.get_chat_member(cid, helper.id)
        except Exception:
            hm = None
        if not present(hm):
            return await say("اکانت کمکی وارد گروپ نشد؛ اول «افزودن هلپر» را بزنین.")
    try:
        from telethon import functions, types
        from telethon.errors import UserAlreadyParticipantError
        try:
            ch = await client.get_input_entity(types.PeerChannel(int(str(cid)[4:])))
        except Exception:
            await client.get_dialogs(limit=200)
            ch = await client.get_input_entity(types.PeerChannel(int(str(cid)[4:])))
        ok, me = await zz_api("getMe")
        target = await client.get_input_entity((me or {}).get("username") or "ZemZemaBot")
        try:
            await asyncio.wait_for(client(functions.channels.InviteToChannelRequest(channel=ch, users=[target])), 20)
        except UserAlreadyParticipantError:
            pass
    except Exception as e:
        secs = getattr(e, "seconds", None)
        _log("zz invite %s: %s" % (cid, type(e).__name__))
        return await say(("تلگرام محدودیت داده؛ %d ثانیه بعد دوباره بزنین." % secs) if secs else "دعوت زمزمه نشد (%s)؛ دستی اضافه‌اش کنین." % type(e).__name__)
    for _ in range(4):
        if await zz_status() in ("member", "administrator"):
            break
        await asyncio.sleep(1)
    else:
        return await say("عضویت زمزمه تأیید نشد؛ دستی اضافه‌اش کنین.")
    if await promote():
        with _db() as c:
            c.execute("insert or replace into najwa_zzoffer(cid, ts) values(?,?)", (cid, int(time.time())))
        return await say("زمزمه اضافه و ادمین شد ✅ حالا «نجوا» با @ZemZemaBot کار می‌کند.")
    return await say("زمزمه اضافه شد ولی ادمین‌کردنش نشد؛ صلاحیت «افزودن ادمین» واخان را بررسی کنین.")


async def offer_zz(bot, cid, admin_id, delay=0):
    """the guard was just made admin: offer that admin a one-tap «add ZemZema» (only they see it)"""
    if delay:
        await asyncio.sleep(delay)   # after the guard's own welcome
    z = APP.get("zz")
    if not z or not admin_id:
        return
    with _db() as c:
        r = c.execute("select ts from najwa_zzoffer where cid=?", (cid,)).fetchone()
    if r and time.time() - r["ts"] < 30 * 86400:
        return
    ok, res = await zz_api("getChatMember", chat_id=cid, user_id=z["id"])
    if ok and isinstance(res, dict) and res.get("status") in ("administrator", "creator"):
        return
    ok, me = await zz_api("getMe")
    uname = (me or {}).get("username") if ok else ""
    if not uname:
        return
    text = ("%s%s <b>زمزمه</b> را هم به این گروپ اضافه کن\n\n"
            "%sبا زمزمه اعضا همین‌جا نجوای مخفی می‌فرستند؛ فقط گیرنده متن را می‌بیند.\n"
            "%sیک لمس کافی است؛ هیچ دسترسی خاصی لازم ندارد." % (RL, zz_emoji("zemzema", "🤫"), RL, RL))
    kb = {"inline_keyboard": [[{"text": "➕ افزودن زمزمه", "url": "https://t.me/%s?startgroup=zz&admin=delete_messages" % uname,
                                "style": "success"}]]}
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                        ephemeral_message_parameters={"receiver_user_id": admin_id})
    if not ok and "tg-emoji" in text:
        text = re.sub(r'<tg-emoji emoji-id="\d+">(.*?)</tg-emoji>', r"\1", text)
        ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                            ephemeral_message_parameters={"receiver_user_id": admin_id})
    _log("zz offer %s to %s: %s" % (cid, admin_id, "ok" if ok else res))
    if ok:
        with _db() as c:
            c.execute("insert or replace into najwa_zzoffer(cid, ts) values(?,?)", (cid, int(time.time())))


async def on_chosen(r):
    """ZemZema: the person picked a card (inline feedback) — works in every group, even without the bot inside"""
    u, wid = r.from_user, r.result_id
    w = _get(wid)
    if not w or w["from_id"] != u.id:
        return
    with _db() as c:
        c.execute("update najwa set sent=1, ts=? where id=? and sent=0", (int(time.time()), wid))
        if r.inline_message_id:
            c.execute("update najwa set imid=? where id=?", (r.inline_message_id, wid))
        if w.get("mode") == "hour":
            c.execute("update najwa set expire=? where id=?", (int(time.time()) + 3600, wid))
    _remember_all(u.id, w)
    p = _pend_get(u.id)
    if p and p.get("by") == "zz":   # our own helper: remove it; the guard's helper is left for the guard to remove
        await _drop_helper(r.bot, u.id, _pend_pop(u.id))


# ---------------- 4. reading ----------------
def _is_receiver(w, u):
    if w["to_id"]:
        return u.id == w["to_id"]
    return bool(u.username) and (w["to_user"] or w["to_name"].lstrip("@")).lower() == u.username.lower()


def _sw(text, style):
    return {"text": text, "switch_inline_query_current_chat": "", "style": style}


def kb_party(w):
    """several people: «خواندن نجوا» stays on top until everybody has read it"""
    tos = _tos(w)
    n = sum(1 for t in tos if t["seen_ts"])
    if w.get("expired") or (w.get("mode") == "once" and n == len(tos)):
        return kb_whisper(w["id"], True, burned=True)
    if n == 0 or w.get("mode") == "once":
        return kb_whisper(w["id"], False)
    kb = kb_whisper(w["id"], True)["inline_keyboard"]
    if n == len(tos):
        return {"inline_keyboard": kb}
    return {"inline_keyboard": [kb_whisper(w["id"], False)["inline_keyboard"][0], kb[0][:2]]}


def _first_line(w, whom):
    """the tag notifies the receiver, and everybody sees who «شما» is"""
    return "%sشما %s، یک نجوا از طرف <b>%s</b> دریافت کردید 💬%s" % (RL, whom, _iso(_h(w.get("from_name") or "یک دوست")), RL)


def render_party(w):
    tos, mode, fid = _tos(w), w.get("mode") or "", w.get("from_id", 0)
    n, k = len(tos), sum(1 for t in tos if t["seen_ts"])
    lines = [_first_line(w, _join(_iso(_who(t["uid"], t["name"], t["username"])) for t in tos))]
    who = _join(_iso(_h(t["name"])) for t in tos if t["seen_ts"])
    if w.get("expired"):
        lines.append("%s⏳ وقت این نجوا تمام شد و پاک شد" % RL)
        return "\n".join(lines)
    if mode == "once":
        if k == 0:
            lines.append("%s🔥 یک‌بار خواندنی — هر کس فقط یک بار می‌خواند" % RL)
        elif k < n:
            lines.append("%s🔥 %s %s سوخت (%d از %d نفر)" % (RL, who, "خواند و برایش" if k == 1 else "خواندند و برایشان", k, n))
        else:
            lines.append("%s🔥 هر %d نفر خواندند و سوخت — دیگر کسی نمی‌تواند بخواند" % (RL, n))
        return "\n".join(lines)
    if k == n:
        lines.append("%s%s هر %d نفر خواندند" % (RL, _zzt("check", "✓", fid), n))
    elif k:
        lines.append("%s%s %s %s (%d از %d نفر)" % (RL, _zzt("check", "✓", fid), who, "خواند" if k == 1 else "خواندند", k, n))
    elif mode == "hour":
        lines.append("%s⏳ یک ساعت بعد خودش پاک می‌شود" % RL)
    return "\n".join(lines)


def kb_whisper(wid, read, mode="", burned=False):
    """before it is read: only «خواندن نجوا»; after: delete · answer · read; burned: only answer"""
    if burned:
        return {"inline_keyboard": [[_sw("جواب", "primary")]]}
    if not read:
        return {"inline_keyboard": [[_btn("خواندن نجوا", "nj:~w" + wid, "success")]]}
    return {"inline_keyboard": [[_btn("حذف", "nj:~x" + wid, "danger"), _sw("جواب", "primary"), _btn("خواندن", "nj:~w" + wid, "success")]]}


def _nosy(wid):
    with _db() as c:
        return [r["name"] for r in c.execute("select name from najwa_nosy where wid=? order by ts", (wid,))]


def render(w):
    """the whisper message as everyone sees it (every line ends with Dari words: iOS aligns it right)"""
    if w.get("many"):
        return render_party(w)
    mode, fid = w.get("mode") or "", w.get("from_id", 0)
    lines = [_first_line(w, _iso(_who(w["to_id"], w["to_name"], w.get("to_user"))))]
    if w.get("expired"):
        lines.append("%s⏳ وقت این نجوا تمام شد و پاک شد" % RL)
    elif mode == "once" and w.get("seen_ts"):
        lines.append("%s🔥 خوانده شد و سوخت — دیگر کسی نمی‌تواند بخواند" % RL)
    elif w.get("seen_ts"):
        lines.append("%s%s خوانده شد" % (RL, _zzt("check", "✓", fid)))
    elif mode == "once":
        lines.append("%s🔥 یک‌بار خواندنی — بعد از خواندن می‌سوزد" % RL)
    elif mode == "hour":
        lines.append("%s⏳ یک ساعت بعد خودش پاک می‌شود" % RL)
    return "\n".join(lines)


async def _redraw(q, w):
    from aiogram.types import InlineKeyboardMarkup as KM
    burned = bool(w.get("expired")) or ((w.get("mode") == "once") and bool(w.get("seen_ts")))
    if w.get("many"):
        w.pop("tos", None)      # two of them may read in the same moment: always the newest state
        kb = KM.model_validate(kb_party(w))
    else:
        kb = KM.model_validate(kb_whisper(w["id"], bool(w.get("seen_ts")), w.get("mode") or "", burned))
    for attempt in (0, 1):
        try:
            if q.inline_message_id:
                await q.bot.edit_message_text(render(w), inline_message_id=q.inline_message_id, parse_mode="HTML", reply_markup=kb)
            elif q.message:
                await q.bot.edit_message_text(render(w), chat_id=q.message.chat.id, message_id=q.message.message_id,
                                              parse_mode="HTML", reply_markup=kb)
            return
        except Exception as e:
            if attempt or "tg-emoji" not in render(w):
                return
            ZZT_OFF[w.get("from_id", 0)] = time.time()
            _log("zz text emoji refused on edit: %s" % e)


def _nosy_tail(wid, room):
    """the nosy list, only for the sender and the receiver, as much as fits in the window"""
    nosy = _nosy(wid)
    if not nosy:
        return ""
    names = "، ".join(nosy[:3]) + (" و %d نفر دیگر" % (len(nosy) - 3) if len(nosy) > 3 else "")
    for t in ("\n\nفضول‌ها: " + names, "\n\n%d نفر فضولی کردند" % len(nosy)):
        if len(t) <= room:
            return t
    return ""


def _alert(text, tail=""):
    """Telegram's window holds 200 characters"""
    room = 200 - len(tail)
    body = text if len(text) <= room else text[:max(0, room - 1)] + "…"
    return body + tail


async def _delete(q, w):
    bot, wid = q.bot, w["id"]
    if q.from_user.id != w["from_id"]:
        return await q.answer("🗑 فقط فرستنده می‌تواند این نجوا را پاک کند", show_alert=True)
    with _db() as c:
        c.execute("update najwa set text='', sent=-1 where id=?", (wid,))
        c.execute("delete from najwa_nosy where wid=?", (wid,))
    await q.answer("🗑 نجوا پاک شد")
    ok = False
    if w["cid"] and w["post_mid"]:
        try:
            ok = await bot.delete_message(w["cid"], w["post_mid"])
        except Exception:
            ok = False
    if not ok:
        try:
            txt = "%s🗑 این نجوا را فرستنده پاک کرد" % RL
            if q.inline_message_id:
                await bot.edit_message_text(txt, inline_message_id=q.inline_message_id, reply_markup=None)
            elif q.message:
                await bot.edit_message_text(txt, chat_id=q.message.chat.id, message_id=q.message.message_id, reply_markup=None)
        except Exception:
            pass


async def on_party(q, w, act):
    """taps on a whisper for several people: everybody has an own state"""
    u, wid, mode = q.from_user, w["id"], w.get("mode") or ""
    if act == "x":
        return await _delete(q, w)
    if mode == "hour" and w.get("expire") and time.time() > w["expire"]:
        await _expire(q.bot, w, q)
        return await q.answer("⏳ وقت این نجوا تمام شد", show_alert=True)
    me, tos = _to_of(w, u), _tos(w)
    if act == "r":
        await q.answer()
        return await _redraw(q, w)
    if me:
        now, name = int(time.time()), me["name"]
        if name.startswith("@") or name.isdigit():
            name = _plain(u)
        with _db() as c:      # the first tap counts, also when two come at once
            first = c.execute("update najwa_to set seen_ts=?, uid=?, name=?, username=? where wid=? and n=? and seen_ts=0",
                              (now, u.id, name, u.username or me["username"], wid, me["n"])).rowcount == 1
        if mode == "once" and not first:
            return await q.answer("🔥 این نجوا را یک بار خواندی و برایت سوخت", show_alert=True)
        try:
            if mode == "once":
                await q.answer(_alert(w["text"], "\n\nفقط همین یک بار دیده می‌شود"), show_alert=True)
            else:
                await q.answer(_alert(w["text"], _nosy_tail(wid, 200 - len(w["text"]))), show_alert=True)
        except Exception:
            if first:         # Telegram did not show it: it does not count as read
                with _db() as c:
                    c.execute("update najwa_to set seen_ts=0 where wid=? and n=?", (wid, me["n"]))
            raise
        if first:
            with _db() as c:
                if not c.execute("select 1 from najwa_to where wid=? and seen_ts=0", (wid,)).fetchone():
                    if mode == "once":
                        c.execute("update najwa set seen_ts=?, text='', sent=-2 where id=?", (now, wid))
                        c.execute("delete from najwa_nosy where wid=?", (wid,))
                    else:
                        c.execute("update najwa set seen_ts=? where id=?", (now, wid))
            _remember(w["from_id"], u.id, name, u.username, w["ts"])
            await _redraw(q, w)
        return
    if u.id == w["from_id"]:
        return await q.answer(_alert(w["text"], "" if mode == "once" else _nosy_tail(wid, 200 - len(w["text"]))), show_alert=True)
    tail = "\n\n🕵️ فرستنده و گیرنده‌ها می‌فهمند که فضولی کردی"
    msg = "🙈 فضولی نکو! این نجوا مال %s است" % _join(_iso(t["name"][:20]) for t in tos) + tail
    if len(msg.encode("utf-16-le")) // 2 > 195:
        msg = "🙈 فضولی نکو! این نجوا مال %d نفر دیگر است" % len(tos) + tail
    await q.answer(msg, show_alert=True)
    with _db() as c:
        c.execute("insert or ignore into najwa_nosy(wid,uid,name,ts) values(?,?,?,?)", (wid, u.id, _plain(u), int(time.time())))


async def on_callback(q):
    bot, u = q.bot, q.from_user
    act, wid = q.data[4], q.data[5:]
    if act in ("l", "e", "z"):
        return await on_edit(q)
    if act == "r":
        wid = q.data[6:]
    w = _get(wid)
    if w and w.get("sent") == -2:
        return await q.answer("🔥 این نجوا خوانده شد و سوخت", show_alert=True)
    if w and w.get("sent") == -3:
        return await q.answer("⏳ وقت این نجوا تمام شد", show_alert=True)
    if not w or w.get("text") is None or w.get("sent") == -1:
        return await q.answer("⌛ این نجوا دیگر نیست", show_alert=True)
    if w.get("many"):
        return await on_party(q, w, act)
    is_from, is_to = u.id == w["from_id"], _is_receiver(w, u)
    if w.get("mode") == "hour" and w.get("expire") and time.time() > w["expire"]:
        await _expire(bot, w, q)
        return await q.answer("⏳ وقت این نجوا تمام شد", show_alert=True)
    if act == "r":   # the row of reactions of an older message: it goes with the first tap
        await q.answer()
        return await _redraw(q, w)
    if act == "x":   # delete: only the sender
        return await _delete(q, w)
    # act == "w": read
    if is_to:
        if w.get("mode") == "once":
            await q.answer(_alert(w["text"], "\n\nفقط همین یک بار دیده می‌شود"), show_alert=True)
            w["seen_ts"], w["to_id"] = int(time.time()), u.id
            with _db() as c:
                c.execute("update najwa set seen_ts=?, to_id=?, text='', sent=-2 where id=?", (w["seen_ts"], u.id, wid))
                c.execute("delete from najwa_nosy where wid=?", (wid,))
            return await _redraw(q, w)
        await q.answer(_alert(w["text"], _nosy_tail(wid, 200 - len(w["text"]))), show_alert=True)
        if not w["seen_ts"]:
            w["seen_ts"], w["to_id"], w["to_user"] = int(time.time()), u.id, u.username or w.get("to_user") or ""
            with _db() as c:
                c.execute("update najwa set seen_ts=?, to_id=?, to_user=? where id=?", (w["seen_ts"], u.id, w["to_user"], wid))
            _remember(w["from_id"], u.id, w["to_name"] if w["to_name"] and not w["to_name"].startswith("@") else _plain(u), u.username, w["ts"])
            await _redraw(q, w)
        return
    if is_from:   # the sender can read their own whisper again
        return await q.answer(_alert(w["text"], "" if w.get("mode") == "once" else _nosy_tail(wid, 200 - len(w["text"]))), show_alert=True)
    # nosy: tell them off and add them to the list everyone sees
    await q.answer("🙈 فضولی نکو! این نجوا مال %s است\n\n🕵️ فرستنده و گیرنده می‌فهمند که فضولی کردی" % w["to_name"], show_alert=True)
    with _db() as c:
        c.execute("insert or ignore into najwa_nosy(wid,uid,name,ts) values(?,?,?,?)", (wid, u.id, _plain(u), int(time.time())))


# ---------------- one-hour whispers ----------------
async def _expire(bot, w, q=None):
    with _db() as c:
        c.execute("update najwa set text='', sent=-3 where id=?", (w["id"],))
        c.execute("delete from najwa_nosy where wid=?", (w["id"],))
    w["expired"] = True
    if q is not None:
        return await _redraw(q, w)
    from aiogram.types import InlineKeyboardMarkup as KM
    kb = KM.model_validate(kb_whisper(w["id"], True, "hour", True))      # the same for one and for several people
    try:
        if w.get("imid"):
            await bot.edit_message_text(render(w), inline_message_id=w["imid"], parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        if "tg-emoji" in render(w):
            ZZT_OFF[w.get("from_id", 0)] = time.time()
            try:
                await bot.edit_message_text(render(w), inline_message_id=w["imid"], parse_mode="HTML", reply_markup=kb)
            except Exception:
                pass
        else:
            _log("expire edit: %s" % e)


async def expiry_loop(bot):
    me = (APP.get("ME") or {}).get("id") or 0
    while True:
        await asyncio.sleep(60)
        try:
            with _db() as c:
                rows = [dict(r) for r in c.execute("select * from najwa where mode='hour' and sent>=0 and expire>0 and expire<? and (by_bot=? or by_bot=0) limit 50",
                                                   (int(time.time()), me))]
            for w in rows:
                await _expire(bot, w)
                await asyncio.sleep(0.3)
        except Exception as e:
            _log("expiry: %s" % e)


# ---------------- wiring ----------------
def install(dp, app):
    from aiogram import Router
    APP.update(app)
    APP["_dir"] = os.path.dirname(os.path.abspath(app.get("__file__", "bot.py")))
    APP["updir"] = os.path.join(APP["_dir"], "data", "zz_up")
    try:
        os.makedirs(APP["updir"], exist_ok=True)
    except OSError:
        pass
    _tables()
    if app.get("BOT") is not None and not _S.get("expiry"):
        try:
            _S["expiry"] = asyncio.get_running_loop().create_task(expiry_loop(app["BOT"]))
            _S["faces"] = asyncio.get_running_loop().create_task(face_loop(app["BOT"]))
        except Exception:
            pass
    try:
        tok = open(os.path.join(APP["_dir"], "zemzema.token")).read().strip()
        if re.fullmatch(r"\d{5,15}:[\w-]{30,}", tok):
            APP["zz"] = {"token": tok, "id": int(tok.split(":")[0])}
    except Exception:
        pass
    old = app["whisper_start"]

    async def whisper_start(m, g):  # WK_NAJWA_V3
        try:
            return await start(m, g, old)
        except Exception:
            return await old(m, g)
    app["whisper_start"] = whisper_start

    r = Router()

    @r.inline_query()
    async def _inline(q):
        try:
            await on_inline(q)
        except Exception as e:
            app["log"].warning("najwa inline: %s", e)
    dp.include_router(r)

    @dp.update.outer_middleware()
    async def _najwa_mw(handler, event, data):
        m = getattr(event, "message", None)
        zid = (APP.get("zz") or {}).get("id")
        mcm = getattr(event, "my_chat_member", None)
        if zid and mcm is not None:
            try:
                if (mcm.new_chat_member.status == "administrator" and mcm.old_chat_member.status != "administrator"
                        and mcm.chat.type in ("group", "supergroup") and mcm.from_user and not mcm.from_user.is_bot):
                    asyncio.create_task(offer_zz(data.get("bot"), mcm.chat.id, mcm.from_user.id, delay=4))
            except Exception as e:
                _log("zz offer: %s" % e)
        if m is not None and m.text and m.chat.type in ("group", "supergroup") and ADD_ZZ.match((m.text or "").strip()):
            try:
                await add_zz(m)
            except Exception as e:
                _log("zz add: %s" % e)
            return None
        if zid:   # our own whisper bot is never treated as a stranger bot (no kick, no captcha, no welcome)
            if m is not None and m.new_chat_members and all(x.id == zid for x in m.new_chat_members):
                return None
            cmu = getattr(event, "chat_member", None)
            if cmu is not None and cmu.new_chat_member and cmu.new_chat_member.user.id == zid:
                return None
        if m is not None and m.via_bot and m.via_bot.id in (app["ME"].get("id"), (APP.get("zz") or {}).get("id", -1)) and m.chat.type in ("group", "supergroup"):
            try:
                await on_sent(m)
            except Exception as e:
                app["log"].warning("najwa sent: %s", e)
            return None
        q = getattr(event, "callback_query", None)
        if q is not None and (q.data or "").startswith("nj:~"):
            try:
                await on_callback(q)
            except Exception:
                try:
                    await q.answer()
                except Exception:
                    pass
            return None
        return await handler(event, data)
