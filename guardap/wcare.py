"""WAKHAN Guard — rev 1 (30.12.2026), three things for the mini app:
  1. a message the guard removed by mistake can be put back. Only words and voice are kept, for 24 hours, and only when a lock, a forbidden word, the flood guard
     or the rule for new members took it. Pictures, films, stickers and everything the porn / Hyper Vision / anti-tabchi guards took are NEVER kept or sent again.
  2. closing and opening the group, cleaning messages, deleted accounts, bots, and the daily cleaning by button.
  3. the people who started the old bot (table «users») come into the list of the staff page, once."""
import asyncio, re, time
from collections import OrderedDict
import wkx as X

REV = 1
P = None
APP = {}
KEEP = 86400
MEM = OrderedDict()                                      # (chat, message) -> what it said; only in memory, the last 4000
JOB = {}                                                 # chat -> the cleaning that runs or has just ended
_S = {"mw": set(), "prune": 0}
FOREVER = 3650 * 86400
SPANS = (0, 1800, 3600, 7200, 28800)


def good(k):
    """was it removed for a reason after which it may come back?"""
    k = k or ""
    if "porn" in k:
        return False
    return k.startswith(("lock:", "edit:", "word", "newbie:")) and k != "newbie:ok" or k == "flood"


def never(k):
    return (k or "").startswith(("porn", "hv:", "hvreview", "drug", "tabchi", "gban", "raid", "review", "shield"))


def tables():
    with APP["db"]() as c:
        c.execute("create table if not exists wk_undo(log_id integer primary key, chat_id integer, user_id integer, name text, ts integer, what text, html text, fid text, done integer default 0, actor integer default 0)")
        c.execute("create index if not exists wk_undo_ts on wk_undo(ts)")
        c.execute("create table if not exists wk_people(user_id integer primary key, name text default '', username text default '', first integer, last integer, how text default 'app')")


# ---------------- 1. what was removed ----------------
def seen(m):
    _hook(getattr(m, "bot", None))
    u = m.from_user
    if u is None or u.is_bot or getattr(m, "sender_chat", None) is not None:
        return
    via = getattr(m, "via_bot", None)
    if via is not None and via.id in P._whisper_bots():
        return                                           # a whisper is never kept
    k = (m.chat.id, m.message_id)
    v, ht = getattr(m, "voice", None), getattr(m, "html_text", None) or X.h(getattr(m, "text", None) or "")
    if getattr(m, "text", None):
        MEM[k] = {"uid": u.id, "name": X.name(u), "what": "text", "html": ht if len(ht) <= 3500 else X.h(m.text[:3000]), "fid": ""}
    elif v:
        MEM[k] = {"uid": u.id, "name": X.name(u), "what": "voice", "html": "", "fid": v.file_id}
    else:
        MEM.pop(k, None)
        return
    while len(MEM) > 4000:
        MEM.popitem(last=False)


async def pre(m, g):
    seen(m)
    return False


def _hook(bot):
    """told of every message this bot deletes, whichever part of it does so"""
    s = getattr(bot, "session", None)
    if s is None or id(s) in _S["mw"] or not callable(getattr(s, "middleware", None)):
        return
    _S["mw"].add(id(s))

    async def gone(make, b, method):
        res = await make(b, method)
        try:
            n = type(method).__name__
            ids = [method.message_id] if n == "DeleteMessage" else list(method.message_ids) if n == "DeleteMessages" and len(method.message_ids) <= 5 else []
            for i in ids:
                d = MEM.pop((int(method.chat_id), int(i)), None) if str(method.chat_id).lstrip("-").isdigit() else None
                if d:
                    X.bg(_store(int(method.chat_id), d, int(time.time())), "undo")
        except Exception as e:  # noqa: BLE001
            P._log("undo: %s" % type(e).__name__)
        return res
    s.middleware(gone)


async def _store(cid, d, t):
    """the reason stands in the log a moment before or after; without a reason of ours nothing is kept"""
    for w in (2, 6):
        await asyncio.sleep(w)
        with APP["db"]() as c:
            L = [tuple(r) for r in c.execute("select id, kind, ts from logs where chat_id=? and user_id=? and ts between ? and ? order by abs(ts-?), id desc", (cid, d["uid"], t - 5, t + 8, t)).fetchall()]
            if any(never(k) for _, k, _ in L):
                return
            for i, k, ts in L:
                if good(k) and c.execute("insert or ignore into wk_undo(log_id, chat_id, user_id, name, ts, what, html, fid) values(?,?,?,?,?,?,?,?)",
                                         (i, cid, d["uid"], d["name"], t, d["what"], d["html"], d["fid"])).rowcount:
                    return


def plain(t, n=400):
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", t or "")).strip()[:n]


def attach(cid, items, can):
    """puts what is known of the removed message to the lines of the log"""
    ids = [i["id"] for i in items if i["id"] > 0]
    if not ids:
        return
    with APP["db"]() as c:
        D = {r[0]: tuple(r) for r in c.execute("select log_id, what, html, done, actor from wk_undo where chat_id=? and ts>=? and log_id in (%s)" % ",".join("?" * len(ids)), [cid, int(time.time()) - KEEP] + ids).fetchall()}
    for it in items:
        r = D.get(it["id"])
        if r:
            it["msg"] = {"what": r[1], "tx": plain(r[2]), "done": bool(r[3]), "can": bool(can)}


async def put_back(bot, cid, actor, i):
    """-> None when it stands in the group again, else the reason"""
    with APP["db"]() as c:
        r = c.execute("select user_id, name, what, html, fid from wk_undo where log_id=? and chat_id=? and ts>=?", (i, cid, int(time.time()) - KEEP)).fetchone()
        if not r:
            return "gone"
        r = tuple(r)
        if not c.execute("update wk_undo set done=1, actor=? where log_id=? and done=0", (actor, i)).rowcount:
            return "done"
    head = "%s <b>این پیام اشتباه پاک شده بود</b>\nاز %s" % (P.E("undo", "↩️"), X.link(r[0], r[1]))
    if r[2] == "voice":
        ok, _ = await X.call(bot, "sendVoice", chat_id=cid, voice=r[4], caption=head, parse_mode="HTML", disable_notification=True)
        if not ok:
            ok, _ = await X.call(bot, "sendVoice", chat_id=cid, voice=r[4], caption=P._plain_text(head), parse_mode="HTML", disable_notification=True)
    else:
        ok = await X.send(bot, cid, head + "\n\n" + r[3])
    if not ok:
        with APP["db"]() as c:
            c.execute("update wk_undo set done=0, actor=0 where log_id=?", (i,))
        return "send"
    return None


# ---------------- 2. close and clean ----------------
async def page(bot, cid, uid, rights, role):
    import wtools as T
    boss = role in ("developer", "owner", "assistant")
    ok, ch = await X.call(bot, "getChat", chat_id=cid)
    t = T.timer_get(cid, "lock")
    closed = bool(ok and (ch.get("permissions") or {}).get("can_send_messages") is False)
    now = int(time.time())
    T.flush()
    hrs = {}
    with APP["db"]() as c:
        for h in (1, 6, 24, 47):
            hrs[h] = {r[0]: r[1] for r in c.execute("select kind, count(*) from wk_msgidx where chat_id=? and keep=0 and ts>=? group by kind", (cid, now - h * 3600)).fetchall()}
    j = JOB.get(cid)
    return {"closed": closed, "until": T.clock(cid, t[0] - now) if closed and t and 0 < t[0] - now < 60 * 86400 else "", "kinds": [list(x) for x in T.PK], "n": hrs,
            "auto": [list(a) for a in APP["group"](cid)["s"].get("ac") or []], "job": {k: v for k, v in j.items() if k != "ids"} if j and now - j["ts"] < 600 else None,
            "can": {"lock": "settings" in rights or boss, "purge": "purge" in rights or boss, "ban": "ban" in rights or boss, "auto": bool(P.can_grant(role))}}


async def _do(bot, cid, user, j, ids):
    import wtools as T
    try:
        if j["kind"] == "msgs":
            j["n"] = await T.wipe(bot, cid, ids)
            APP["logit"](cid, user.id, "cmd:purge", str(j["n"]))
            import wtrust
            await wtrust.purged(bot, cid, user, j["n"])
        else:
            j["n"] = await T.kick(bot, cid, ids)
            APP["logit"](cid, user.id, "cmd:clean", str(j["n"]))
        j["st"] = "ok"
    except Exception as e:  # noqa: BLE001
        P._log("care %s: %s" % (j["kind"], type(e).__name__))
        j["st"] = "bad"


async def _look(bot, cid, j, bots):
    import wtools as T
    try:
        j["ids"], j["full"] = await T.people(bot, cid, bots)
        j.update(tot=len(j["ids"]), st="found")
    except Exception as e:  # noqa: BLE001
        P._log("care people: %s" % type(e).__name__)
        j["st"] = "bad"


async def act(bot, cid, user, rights, role, d):
    """-> (answer, http status)"""
    import wtools as T
    a, boss, no = str(d.get("action")), role in ("developer", "owner", "assistant"), ({"ok": False, "error": "no_right"}, 403)
    has = lambda r: r in rights or boss
    num = lambda k, z=0: int(d.get(k)) if str(d.get(k, "")).isdigit() else z
    if a in ("lock", "open"):
        if not has("settings"):
            return no
        if a == "lock":
            s = num("secs")
            if s not in SPANS:
                return {"ok": False, "error": "bad_value"}, 400
            if await T.close_for(bot, cid, s or FOREVER):
                return {"ok": False, "error": "no_bot_right"}, 400
            APP["logit"](cid, user.id, "cmd:lockall", T.span(s) if s else "")
            await X.send(bot, cid, "%s <b>گروپ قفل شد.</b>%s" % (P.E("lock", "🔒"), "\nساعت <b>%s</b> خودش باز می‌شود." % T.clock(cid, s) if s else ""), gone=min(s or 3600, 3600))
        else:
            t = T.timer_get(cid, "lock")
            ok, _ = await X.call(bot, "setChatPermissions", chat_id=cid, permissions={**T.OPEN, **{k: v for k, v in (t[1] if t else {}).items() if k.startswith("can_")}}, use_independent_chat_permissions=True)
            if not ok:
                return {"ok": False, "error": "no_bot_right"}, 400
            T.timer(cid, "lock", 0)
            APP["logit"](cid, user.id, "cmd:unlockall", "")
            await X.send(bot, cid, "%s <b>گروپ باز شد.</b>" % P.E("unlock", "🔓"), gone=60)
        return {"ok": True}, 200
    if a in ("auto_add", "auto_del"):
        if not P.can_grant(role):
            return no
        t = str(d.get("t") or "")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
            return {"ok": False, "error": "bad_value"}, 400
        ac = [x for x in APP["group"](cid)["s"].get("ac") or [] if x[0] != t]
        if a == "auto_add":
            if len(ac) >= 5:
                return {"ok": False, "error": "full"}, 400
            ac = sorted(ac + [[t, "media" if d.get("media") else "all"]])
        P._apply(cid, user.id, "پاکسازی خودکار %s%s" % (t, "" if a == "auto_add" else " حذف"), lambda s: s.update(ac=ac))
        return {"ok": True}, 200
    if a not in ("purge", "look", "kick"):
        return {"ok": False, "error": "bad_action"}, 400
    if not has("purge" if a == "purge" else "ban"):
        return no
    j = JOB.get(cid)
    if j and j["st"] in ("run", "look") and time.time() - j["ts"] < 600:
        return {"ok": False, "error": "busy"}, 409
    if a == "purge":
        mask, h = num("mask") & T.ALLK, max(1, min(47, num("hrs", 47)))
        ids = T.chosen(cid, mask, h)
        if not ids:
            return {"ok": False, "error": "nothing"}, 400
        j = JOB[cid] = {"kind": "msgs", "st": "run", "tot": len(ids), "n": 0, "ts": int(time.time())}
        X.bg(_do(bot, cid, user, j, ids), "care clean")
    elif a == "look":
        bots = bool(d.get("bots"))
        j = JOB[cid] = {"kind": "bots" if bots else "dead", "st": "look", "tot": 0, "n": 0, "ts": int(time.time()), "by": user.id}
        X.bg(_look(bot, cid, j, bots), "care look")
    else:
        if not j or j["st"] != "found" or not j.get("ids") or j.get("by") != user.id:
            return {"ok": False, "error": "old"}, 400
        ids = j.pop("ids")
        j.update(st="run", ts=int(time.time()))
        X.bg(_do(bot, cid, user, j, ids), "care kick")
    return {"ok": True}, 200


# ---------------- 3. the people of before ----------------
def old_people(c, write=True):
    """-> how many of the old table are new in the list. The columns are looked up, nothing is guessed"""
    cols = lambda t: [r[1] for r in c.execute("pragma table_info(%s)" % t).fetchall()]
    U, F = cols("users"), cols("profile_users")
    pick = lambda have, *w: next((x for x in w if x in have), None)
    uid = pick(U, "user_id", "uid", "tg_id", "id")
    if not uid:
        return 0
    t1 = pick(U, "first", "first_seen", "created", "created_at", "joined", "ts"); t2 = pick(U, "last", "last_seen", "seen", "updated", "ts") or t1
    n0, n1 = pick(U, "name", "full_name", "first_name"), pick(U, "username")
    names = {}
    fid = pick(F, "user_id", "uid", "tg_id", "id"); fn, fu = pick(F, "name", "full_name", "first_name"), pick(F, "username")
    if fid and fn:
        names = {r[0]: (r[1], r[2]) for r in c.execute("select %s, %s, %s from profile_users" % (fid, fn, fu or "''")).fetchall()}
    num = lambda x: int(x) if isinstance(x, (int, float)) and 1.4e9 < x < 4e9 else 0
    have, rows = {r[0] for r in c.execute("select user_id from wk_people").fetchall()}, []
    for r in c.execute("select %s, %s, %s, %s, %s from users" % (uid, t1 or "0", t2 or "0", n0 or "''", n1 or "''")).fetchall():
        i = r[0]
        if not isinstance(i, int) or i <= 0 or i in have:
            continue
        a = names.get(i, ("", ""))
        rows.append((i, re.sub(r"[<>&]", "", str(r[3] or a[0] or ""))[:60], str(r[4] or a[1] or "").lstrip("@")[:40], num(r[1]), num(r[2]) or num(r[1])))
        have.add(i)
    if write:
        c.executemany("insert or ignore into wk_people(user_id, name, username, first, last, how) values(?,?,?,?,?,'start')", rows)
    return len(rows)


async def tick(bot):
    _hook(bot)
    t = time.time()
    if t - _S["prune"] > 1800:
        _S["prune"] = t
        with APP["db"]() as c:
            c.execute("delete from wk_undo where ts<?", (int(t) - KEEP,))


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    if X.once(0, "people1"):
        try:
            with APP["db"]() as c:
                n = old_people(c)
            if n:
                P._log("people of before: %d" % n)
        except Exception as e:  # noqa: BLE001
            P._log("old people: %s" % type(e).__name__)
    try:
        import wlog
        wlog.CMD_FA.setdefault("clean", ("trash", "بیرون کردن اضافی‌ها"))
    except Exception:
        pass
    X.SEEN.append(seen)
    X.PRE.append(pre)
    X.TICK.append(tick)
