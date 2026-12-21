"""wtag — «تگ»: a private picker panel (active today / this week / everyone / admins / newcomers / specials),
then the chosen people are mentioned 5 per message (persistent), optionally as replies to one message.
Installed by wpanel (rev 4). Uses the helper account (Telethon) for the full member list when it is connected."""
import asyncio
import html
import re
import time

P = None              # wpanel module
APP = {}
SEEN = {}             # (cid, uid) -> [ts, joined_ts, name, username]
_CACHE = {}           # cid -> (ts, {uid: info})
RUN = {}              # cid -> {"stop": bool, "by": uid}
LAST = {}             # cid -> ts of the last tag run
COOLDOWN = 1800
BATCH = 5
GAP = 3.0

GROUPS = [("today", "فعال امروز", "fire"), ("week", "فعال این هفته", "user_add"), ("all", "همه اعضا", "group"),
          ("admins", "ادمین‌ها", "crown"), ("new", "تازه‌واردها", "welcome"), ("special", "ویژه‌ها", "star")]
G_FA = {k: fa for k, fa, _ in GROUPS}

TAG_RX = re.compile(r"^[/!]?(تگ|تگ همه|تگ کردن|tag|tagall)(?:@\w+)?(?:\s+([\s\S]{1,500}))?$", re.I)
STOP_RX = re.compile(r"^[/!]?(توقف تگ|تگ توقف|stop tag)$", re.I)
OPT_RX = re.compile(r"^[/!]?(تگ نکن|تگم نکن|تگ کن|تگم کن)$")


def _h(x):
    return html.escape(str(x), quote=False)


def _db():
    return APP["db"]()


def tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_seen(chat_id integer, user_id integer, ts integer default 0, joined integer default 0, name text, username text,
            primary key(chat_id, user_id));
        create index if not exists wk_seen_ts on wk_seen(chat_id, ts);
        create table if not exists wk_tag_optout(chat_id integer, user_id integer, ts integer, primary key(chat_id, user_id));
        """)


# ---------------- who is in the group ----------------
def observe(m):
    """remember senders and newcomers (flushed to the DB every minute)"""
    try:
        cid, now = m.chat.id, int(time.time())
        people = []
        if m.from_user and not m.from_user.is_bot:
            people.append((m.from_user, False))
        for u in (getattr(m, "new_chat_members", None) or []):
            if not u.is_bot:
                people.append((u, True))
        for u, joined in people:
            k = (cid, u.id)
            v = SEEN.get(k) or [0, 0, "", ""]
            if not joined:
                v[0] = now
            else:
                v[1] = now
            v[2] = ((u.first_name or "") + " " + (u.last_name or "")).strip()[:40]
            v[3] = u.username or ""
            SEEN[k] = v
    except Exception:
        pass


def flush():
    if not SEEN:
        return
    items = list(SEEN.items())
    SEEN.clear()
    with _db() as c:
        for (cid, uid), (ts, joined, name, un) in items:
            c.execute("insert into wk_seen values(?,?,?,?,?,?) on conflict(chat_id,user_id) do update set "
                      "ts=max(wk_seen.ts, excluded.ts), joined=max(wk_seen.joined, excluded.joined), name=excluded.name, username=excluded.username",
                      (cid, uid, ts, joined, name, un))


async def flusher():
    while True:
        await asyncio.sleep(60)
        try:
            flush()
        except Exception as e:
            P._log("tag flush: %s" % e)


async def _helper_members(cid):
    """{uid: info} from the helper account, or None"""
    try:
        import wprofile_guard
        client = await asyncio.wait_for(wprofile_guard.connect(), 12)
        if not client:
            return None
        users = await asyncio.wait_for(client.get_participants(cid, limit=5000), 60)
    except Exception as e:
        P._log("tag helper: %s" % type(e).__name__)
        return None
    now = time.time()
    out = {}
    for u in users:
        if getattr(u, "bot", False) or getattr(u, "deleted", False):
            continue
        st = type(getattr(u, "status", None)).__name__
        seen = 0
        if st == "UserStatusOnline":
            seen = now
        elif st == "UserStatusOffline":
            wo = getattr(u.status, "was_online", None)
            seen = wo.timestamp() if wo else 0
        elif st == "UserStatusRecently":
            seen = now - 2 * 86400
        elif st == "UserStatusLastWeek":
            seen = now - 6 * 86400
        part = getattr(u, "participant", None)
        jd = getattr(part, "date", None)
        out[u.id] = {"name": ((u.first_name or "") + " " + (u.last_name or "")).strip()[:40], "username": u.username or "",
                     "online": seen, "joined": jd.timestamp() if jd else 0}
    return out


async def members(bot, cid, fresh=False):
    """{uid: {"name", "username", "msg", "online", "joined"}}"""
    v = _CACHE.get(cid)
    if v and not fresh and time.time() - v[0] < 600:
        return v[1]
    flush()
    out = {}
    with _db() as c:
        for r in c.execute("select user_id, ts, joined, name, username from wk_seen where chat_id=?", (cid,)):
            out[r[0]] = {"name": r[3] or "", "username": r[4] or "", "msg": r[1] or 0, "online": 0, "joined": r[2] or 0}
        try:
            for r in c.execute("select user_id, name from xp where chat_id=?", (cid,)):
                out.setdefault(r[0], {"name": r[1] or "", "username": "", "msg": 0, "online": 0, "joined": 0})
        except Exception:
            pass
    hm = await _helper_members(cid)
    if hm is not None:
        for uid, i in hm.items():
            o = out.setdefault(uid, {"name": "", "username": "", "msg": 0, "online": 0, "joined": 0})
            o["name"] = i["name"] or o["name"]
            o["username"] = i["username"] or o["username"]
            o["online"] = i["online"]
            o["joined"] = max(o["joined"], i["joined"])
        for uid in list(out):          # the helper list is the truth about who is still here
            if uid not in hm:
                out.pop(uid, None)
    try:
        for uid, a in (await P.admin_map(bot, cid)).items():
            if not a.user.is_bot:
                o = out.setdefault(uid, {"name": "", "username": "", "msg": 0, "online": 0, "joined": 0})
                o["name"] = o["name"] or ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()
                o["username"] = o["username"] or (a.user.username or "")
    except Exception:
        pass
    out.pop(APP["ME"]["id"], None)
    out = {k: v for k, v in out.items() if k > 0}
    _CACHE[cid] = (time.time(), out)
    return out


def _excluded(cid):
    now = int(time.time())
    with _db() as c:
        opt = {r[0] for r in c.execute("select user_id from wk_tag_optout where chat_id=?", (cid,))}
        bad = {r[0] for r in c.execute("select user_id from wk_restrict where chat_id=? and (kind='ban' or (kind='mute' and (until=0 or until>?)))", (cid, now))}
    return opt | bad


async def pick(bot, cid, key, mem=None):
    mem = mem if mem is not None else await members(bot, cid)
    now = time.time()
    if key == "all":
        return set(mem)
    if key == "today":
        return {u for u, i in mem.items() if max(i["msg"], i["online"]) > now - 86400}
    if key == "week":
        return {u for u, i in mem.items() if max(i["msg"], i["online"]) > now - 7 * 86400}
    if key == "new":
        return {u for u, i in mem.items() if i["joined"] > now - 7 * 86400}
    if key == "admins":
        return {u for u, a in (await P.admin_map(bot, cid)).items() if not a.user.is_bot and u != APP["ME"]["id"]}
    if key == "special":
        with _db() as c:
            try:
                return {r[0] for r in c.execute("select user_id from wakhan_special_members where chat_id=?", (cid,))}
            except Exception:
                return set()
    return set()


async def targets(bot, cid, sel, by=0):
    mem = await members(bot, cid)
    ids = set()
    for k in sel:
        ids |= await pick(bot, cid, k, mem)
    ids -= _excluded(cid)
    ids.discard(by)
    ids.discard(APP["ME"]["id"])
    return sorted(ids, key=lambda u: -max((mem.get(u) or {}).get("msg", 0), (mem.get(u) or {}).get("online", 0))), mem


# ---------------- the picker panel ----------------
async def page(bot, cid, uid, note=""):
    sess = P.SESS.get((cid, uid)) or {}
    t = sess.get("tag") or {}
    sel = t.get("sel") or set()
    mem = await members(bot, cid)
    ex = _excluded(cid)
    counts = {}
    for k, _, _ in GROUPS:
        counts[k] = len((await pick(bot, cid, k, mem)) - ex - {uid})
    total, _ = await targets(bot, cid, sel, uid) if sel else ([], None)
    head = ["%s <b>تگ کردن</b>" % P.E("megaphone", "📣"), "چه کسانی تگ شوند؟ هرچند تا خواستی انتخاب کن."]
    if t.get("text"):
        head.append("<i>متن اعلان:</i> «%s»" % _h(t["text"][:200]))
    if t.get("reply"):
        head.append("%s تگ‌ها <b>ریپلای روی همان پیام</b> می‌آیند." % P.E("chat", "↩️"))
    if not t.get("text") and not t.get("reply"):
        head.append("<i>بدون متن؛ برای متن بنویس: «تگ متن اعلان» یا روی پیامی ریپلای کن و «تگ» بزن.</i>")
    head.append("<b>انتخاب‌شده: %d نفر</b>" % len(total))
    if note:
        head.append(note)
    rows = []
    for i in range(0, len(GROUPS), 2):
        rows.append([P.B(("● " if k in sel else "") + "%s (%d)" % (fa, counts[k]), "wp:g:t:" + k, "success" if k in sel else None, ic)
                     for k, fa, ic in GROUPS[i:i + 2]])
    if total:
        rows.append([P.B("تگ کن (%d نفر)" % len(total), "wp:g:go", "success", "megaphone")])
    rows.append([P.B("بستن", "wp:x", "danger", "no")])
    return "\n\n".join(head), P.KB(rows)


async def open_panel(m, text, sel=None):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    await APP["_del"](bot, cid, m.message_id)
    if cid in RUN:
        return await P.toast(bot, cid, uid, "%s یک تگ همین حالا در جریان است؛ «توقف تگ» بزن یا صبر کن." % P.E("time", "⏳"))
    r = m.reply_to_message
    reply = r.message_id if r is not None and not getattr(r, "forum_topic_created", None) else 0
    sel = set(sel or ())
    key = (cid, uid)
    P.SESS.setdefault(key, {"eid": 0, "mid": 0, "page": "g", "ts": time.time(), "undo": None, "home": "g"})
    P.SESS[key]["tag"] = {"sel": sel, "text": (text or "").strip()[:500], "reply": reply}
    await P.show(bot, cid, uid, *(await page(bot, cid, uid)), page="g", home="g")


def _mention(uid, info):
    if info.get("username"):
        return "@" + info["username"]
    name = re.sub(r"[<>&]", "", info.get("name") or "") or "دوست"
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name[:24]))


async def run(bot, cid, uid, sel, text, reply):
    ids, mem = await targets(bot, cid, sel, uid)
    if not ids:
        return
    RUN[cid] = {"stop": False, "by": uid}
    LAST[cid] = time.time()
    chunks = [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]
    n = len(chunks)
    try:
        cm = (await P.admin_map(bot, cid)).get(uid)
        who = re.sub(r"[<>&]", "", ((cm.user.first_name or "") if cm else "")) or "ادمین"
    except Exception:
        who = "ادمین"
    sent = 0
    for i, chunk in enumerate(chunks, 1):
        if RUN.get(cid, {}).get("stop"):
            break
        parts = []
        if i == 1:
            parts.append("%s <b>%s:</b> %s" % (P.E("megaphone", "📣"), _h(who), _h(text) if text else "صدای‌تان زده شد"))
        parts.append("<i>بخش %d از %d</i>" % (i, n))
        parts.append(" · ".join(_mention(u, mem.get(u) or {}) for u in chunk))
        params = dict(chat_id=cid, text="\n".join(parts), parse_mode="HTML", link_preview_options={"is_disabled": True})
        if reply:
            params["reply_parameters"] = {"message_id": reply, "allow_sending_without_reply": True}
        for attempt in range(3):
            ok, res = await P.api(bot, "sendMessage", **params)
            if ok:
                sent += len(chunk)
                break
            mt = re.search(r"retry after (\d+)", str(res))
            if mt:
                await asyncio.sleep(int(mt.group(1)) + 1)
                continue
            if P._emoji_err(res):
                params["text"] = P._plain_text(params["text"])
                continue
            P._log("tag send: %s" % res)
            break
        if (cid, uid) in P.SESS and (i == n or i % 2 == 0):
            bar = "▰" * int(10 * i / n) + "▱" * (10 - int(10 * i / n))
            await P.show(bot, cid, uid, "%s <b>در حال تگ…</b>\n\n%d از %d نفر\n%s\n\n<i>هر %d نفر در یک پیام · %d ثانیه فاصله</i>" % (
                P.E("megaphone", "📣"), sent, len(ids), bar, BATCH, int(GAP)), P.KB([[P.B("توقف", "wp:g:stop", "danger", "no")]]), page="g")
        if i < n:
            await asyncio.sleep(GAP)
    stopped = RUN.get(cid, {}).get("stop")
    RUN.pop(cid, None)
    APP["logit"](cid, uid, "tag", "%d/%d" % (sent, len(ids)))
    if (cid, uid) in P.SESS:
        await P.show(bot, cid, uid, "%s <b>%s</b>\n\n%d نفر تگ شدند." % (P.E("check", "✅"), "تگ متوقف شد" if stopped else "تگ تمام شد", sent),
                     P.KB([[P.B("بستن", "wp:x", "danger", "no")]]), page="g")


async def on_callback(q, parts, rights, role):
    bot, cid, uid = q.bot, q.message.chat.id, q.from_user.id
    sess = P.SESS.get((cid, uid)) or {}
    t = sess.setdefault("tag", {"sel": set(), "text": "", "reply": 0})
    act = parts[2] if len(parts) > 2 else ""
    if act == "stop":
        if cid in RUN:
            RUN[cid]["stop"] = True
        return await q.answer("متوقف می‌شود")
    if "tag" not in rights:
        return await q.answer("حق تگ نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
    if act == "t":
        k = parts[3]
        if k in G_FA:
            (t["sel"].discard if k in t["sel"] else t["sel"].add)(k)
        await q.answer()
        return await P.show(bot, cid, uid, *(await page(bot, cid, uid)), page="g")
    if act == "go":
        if cid in RUN:
            return await q.answer("یک تگ همین حالا در جریان است.", show_alert=True)
        wait = COOLDOWN - (time.time() - LAST.get(cid, 0))
        if wait > 0 and role not in ("developer", "assistant"):
            return await q.answer("هر 30 دقیقه یک بار؛ %d دقیقهٔ دیگر." % (int(wait / 60) + 1), show_alert=True)
        if not t["sel"]:
            return await q.answer("اول یک گروه را انتخاب کن.", show_alert=True)
        await q.answer("شروع شد")
        asyncio.get_running_loop().create_task(run(bot, cid, uid, set(t["sel"]), t.get("text") or "", t.get("reply") or 0))
        return
    return await q.answer()


async def handle_text(m, tx, rights, role):
    """called by wpanel.handle_text; returns True when consumed"""
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    mt = OPT_RX.match(tx)
    if mt:
        await APP["_del"](bot, cid, m.message_id)
        off = "نکن" in mt.group(1)
        with _db() as c:
            if off:
                c.execute("insert or replace into wk_tag_optout values(?,?,?)", (cid, uid, int(time.time())))
            else:
                c.execute("delete from wk_tag_optout where chat_id=? and user_id=?", (cid, uid))
        await P.toast(bot, cid, uid, "%s %s" % (P.E("megaphone", "📣"), "دیگر در تگ‌های این گروپ صدایت نمی‌زنیم." if off else "دوباره در تگ‌ها صدایت می‌زنیم."))
        return True
    if STOP_RX.match(tx):
        if role is None:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if cid in RUN and ("tag" in rights or RUN[cid]["by"] == uid):
            RUN[cid]["stop"] = True
            await P.toast(bot, cid, uid, "%s تگ متوقف می‌شود." % P.E("no", "⛔"))
        return True
    mt = TAG_RX.match(tx)
    if mt:
        if role is None:
            return False
        if "tag" not in rights:
            await P._deny(m, "tag")
            return True
        arg = (mt.group(2) or "").strip()
        sel = set()
        if mt.group(1).lower() in ("تگ همه", "tagall"):
            sel = {"all"}
        elif arg == "همه" or arg.startswith("همه "):
            sel, arg = {"all"}, arg[4:].strip()
        await open_panel(m, arg, sel)
        return True
    return False


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    try:
        asyncio.get_running_loop().create_task(flusher())
    except Exception:
        pass
