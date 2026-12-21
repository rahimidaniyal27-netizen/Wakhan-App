"""wremind — «یادآوری»: a private picker panel or quick commands; at the time the bot replies to the same message
in the group and tags the owner, with «انجام شد» / snooze buttons. Installed by wpanel (rev 5)."""
import asyncio
import html
import re
import time
from datetime import datetime, timedelta, timezone

P = None
APP = {}
_S = {"task": None}
MAX_MEMBER, MAX_ADMIN = 5, 20
MAX_AHEAD = 30 * 86400

REM_RX = re.compile(r"^[/!]?(یادآوری|یاداوری|یادم بنداز|remind)(?:@\w+)?(?:\s+([\s\S]{1,600}))?$", re.I)
LIST_RX = re.compile(r"^[/!]?(یادآوری‌های من|یادآوری های من|یادآوریهای من|لیست یادآوری|یادآوری‌ها|یادآوری ها)$")
WHEN = [("m30", "30 دقیقه"), ("h1", "1 ساعت"), ("h3", "3 ساعت"), ("night", "امشب 21:00"), ("tmr", "فردا همین ساعت")]
UNIT = {"دقیقه": 60, "دقیقه‌": 60, "min": 60, "m": 60, "ساعت": 3600, "h": 3600, "hour": 3600, "روز": 86400, "d": 86400, "day": 86400, "هفته": 604800}


def _h(x):
    return html.escape(str(x), quote=False)


def _db():
    return APP["db"]()


def tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_remind(id integer primary key, chat_id integer, user_id integer, name text, text text, reply_mid integer default 0,
            due integer, every integer default 0, scope text default 'me', created integer, state text default 'on');
        create index if not exists wk_remind_due on wk_remind(state, due);
        """)


def tz(cid):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
    except Exception:
        return timezone(timedelta(hours=4, minutes=30))


def city(cid):
    t = APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul"
    return {"Asia/Kabul": "کابل", "Asia/Tehran": "تهران", "Asia/Dushanbe": "دوشنبه", "Europe/Istanbul": "استانبول", "Europe/Berlin": "برلین",
            "Asia/Dubai": "دبی", "Europe/London": "لندن", "America/Toronto": "تورنتو"}.get(t, t.split("/")[-1])


def at_local(cid, hh, mm, day_offset=0, now=None):
    """next local hh:mm (today, or tomorrow when it has passed) as a unix time"""
    z = tz(cid)
    n = datetime.fromtimestamp(now or time.time(), z)
    d = n.replace(hour=hh % 24, minute=mm % 60, second=0, microsecond=0) + timedelta(days=day_offset)
    if day_offset == 0 and d.timestamp() <= (now or time.time()) + 30:
        d += timedelta(days=1)
    return int(d.timestamp())


def when_of(cid, key, now=None):
    now = now or time.time()
    if key == "m30":
        return int(now + 1800)
    if key == "h1":
        return int(now + 3600)
    if key == "h3":
        return int(now + 3 * 3600)
    if key == "tmr":
        return int(now + 86400)
    if key == "night":
        return at_local(cid, 21, 0, now=now)
    return 0


def fmt_due(cid, due):
    z = tz(cid)
    d = datetime.fromtimestamp(due, z)
    n = datetime.fromtimestamp(time.time(), z)
    day = "امروز" if d.date() == n.date() else "فردا" if d.date() == (n + timedelta(days=1)).date() else "%d/%d" % (d.month, d.day)
    return "%s ساعت %02d:%02d (%s)" % (day, d.hour, d.minute, city(cid))


def ago(secs):
    secs = int(max(0, secs))
    if secs < 3600:
        return "%d دقیقه پیش" % max(1, secs // 60)
    if secs < 86400:
        return "%d ساعت پیش" % (secs // 3600)
    return "%d روز پیش" % (secs // 86400)


def parse(cid, arg, now=None):
    """(due, every, text) or None. Forms: «2 ساعت متن» «ساعت 21:30 متن» «فردا 9 متن» «امشب 22 متن» «هر روز 08:00 متن» «هر هفته 20:00 متن»"""
    a = (arg or "").strip()
    now = now or time.time()
    mt = re.match(r"^هر\s+(روز|هفته)\s+(\d{1,2})(?:[:.](\d{2}))?\s*([\s\S]*)$", a)
    if mt:
        due = at_local(cid, int(mt.group(2)), int(mt.group(3) or 0), now=now)
        return due, 86400 if mt.group(1) == "روز" else 604800, mt.group(4).strip()
    mt = re.match(r"^(\d{1,3})\s*(دقیقه|ساعت|روز|min|hour|day|[mhd])(?=\s|$)\s*([\s\S]*)$", a)
    if mt:
        secs = int(mt.group(1)) * UNIT[mt.group(2)]
        if not 60 <= secs <= MAX_AHEAD:
            return None
        return int(now + secs), 0, mt.group(3).strip()
    mt = re.match(r"^(?:ساعت\s+)(\d{1,2})(?:[:.](\d{2}))?\s*([\s\S]*)$", a) or re.match(r"^(\d{1,2})[:.](\d{2})\s*([\s\S]*)$", a)
    if mt:
        return at_local(cid, int(mt.group(1)), int(mt.group(2) or 0), now=now), 0, mt.group(3).strip()
    mt = re.match(r"^(فردا|امشب|پس\s*فردا)\s+(?:ساعت\s+)?(\d{1,2})(?:[:.](\d{2}))?\s*([\s\S]*)$", a)
    if mt:
        w = mt.group(1).replace(" ", "")
        hh = int(mt.group(2))
        if w == "امشب" and hh < 12:
            hh += 12
        z = tz(cid)
        n = datetime.fromtimestamp(now, z)
        d = n.replace(hour=hh % 24, minute=int(mt.group(3) or 0), second=0, microsecond=0) + timedelta(days={"فردا": 1, "امشب": 0, "پسفردا": 2}[w])
        if d.timestamp() <= now:
            d += timedelta(days=1)
        return int(d.timestamp()), 0, mt.group(4).strip()
    return None


def active_count(cid, uid):
    with _db() as c:
        return c.execute("select count(*) from wk_remind where chat_id=? and user_id=? and state='on'", (cid, uid)).fetchone()[0]


def add(cid, uid, name, text, reply, due, every, scope):
    with _db() as c:
        cur = c.execute("insert into wk_remind(chat_id,user_id,name,text,reply_mid,due,every,scope,created,state) values(?,?,?,?,?,?,?,?,?,'on')",
                        (cid, uid, name[:40], (text or "")[:500], int(reply or 0), int(due), int(every or 0), scope, int(time.time())))
        return cur.lastrowid


def _name(u):
    return re.sub(r"[<>&]", "", ((u.first_name or "") + " " + (u.last_name or "")).strip())[:40] or "دوست"


def _snippet(m):
    t = (getattr(m, "text", None) or getattr(m, "caption", None) or "").strip()
    if not t:
        kind = "عکس" if m.photo else "فیلم" if m.video else "ویس" if m.voice else "فایل" if m.document else "پیام"
        return "این %s" % kind
    return t[:120] + ("…" if len(t) > 120 else "")


async def _check_limits(bot, cid, uid, scope, every, rights, role):
    if scope == "all" and "tag" not in rights:
        return "یادآوری برای همهٔ گروپ فقط با حق «تگ» است."
    if every and role is None:
        return "یادآوری تکراری فقط برای ادمین‌هاست."
    if active_count(cid, uid) >= (MAX_ADMIN if role else MAX_MEMBER):
        return "سقف یادآوری‌های فعالت پر است (%d). از «یادآوری‌های من» یکی را پاک کن." % (MAX_ADMIN if role else MAX_MEMBER)
    return ""


# ---------------- panel ----------------
async def page(bot, cid, uid, note=""):
    rights, role = await P.rights_of(bot, cid, uid)
    r = (P.SESS.get((cid, uid)) or {}).get("rem") or {}
    head = ["%s <b>یادآوری</b>" % P.E("bell", "🔔")]
    if r.get("text"):
        head.append("<i>دربارهٔ:</i> «%s»" % _h(r["text"]))
    head.append("کی یادت بیاورم؟")
    if r.get("when"):
        due = when_of(cid, r["when"])
        rep = {86400: " · هر روز", 604800: " · هر هفته"}.get(r.get("every") or 0, "")
        head.append("<b>انتخاب: %s%s · %s</b>" % (fmt_due(cid, due), rep, "برای همهٔ گروپ" if r.get("scope") == "all" else "برای خودم"))
    if note:
        head.append(note)
    if not r.get("text") and not r.get("reply"):
        head.append("<i>متن را بعد از دستور بنویس یا روی یک پیام ریپلای کن. دستور سریع: «یادآوری 2 ساعت آب بخور»</i>")
    w = r.get("when")
    night_label = "امشب 21:00" if at_local(cid, 21, 0) - time.time() < 86400 - 1800 and datetime.fromtimestamp(at_local(cid, 21, 0), tz(cid)).date() == datetime.now(tz(cid)).date() else "فردا شب 21:00"
    lab = dict(WHEN)
    lab["night"] = night_label
    rows = [[P.B(("● " if w == k else "") + lab[k], "wp:r:w:" + k, "success" if w == k else None, "time") for k in ("m30", "h1", "h3")],
            [P.B(("● " if w == k else "") + lab[k], "wp:r:w:" + k, "success" if w == k else None, "night" if k == "night" else "calendar") for k in ("night", "tmr")]]
    if role:
        ev = r.get("every") or 0
        rows.append([P.B(("● " if ev == v else "") + fa, "wp:r:rp:%d" % v, "success" if ev == v else None, "calendar") for v, fa in ((0, "یک بار"), (86400, "هر روز"), (604800, "هر هفته"))])
    if "tag" in rights:
        sc = r.get("scope") or "me"
        rows.append([P.B(("● " if sc == v else "") + fa, "wp:r:sc:" + v, "success" if sc == v else None, ic) for v, fa, ic in (("me", "برای خودم", "user_add"), ("all", "برای همهٔ گروپ", "group"))])
    if w:
        rows.append([P.B("ثبت یادآوری", "wp:r:ok", "success", "bell")])
    rows.append([P.B("بستن", "wp:x", "danger", "no"), P.B("یادآوری‌های من (%d)" % active_count(cid, uid), "wp:r:ls", None, "log")])
    return "\n\n".join(head), P.KB(rows)


async def page_list(bot, cid, uid, note=""):
    with _db() as c:
        rows_db = c.execute("select id, text, due, every, scope from wk_remind where chat_id=? and user_id=? and state='on' order by due limit 20", (cid, uid)).fetchall()
    lines, rows = [], []
    for r in rows_db:
        rep = {86400: " · هر روز", 604800: " · هر هفته"}.get(r[3] or 0, "")
        t = (r[1] or "یادآوری")[:40]
        lines.append("• %s%s%s — «%s»" % (fmt_due(cid, r[2]), rep, " · همه" if r[4] == "all" else "", _h(t)))
        rows.append([P.B("حذف: %s" % t[:20], "wp:r:del:%d" % r[0], "danger", "trash")])
    rows.append([P.B("بستن", "wp:x", "danger", "no"), P.B("یادآوری تازه", "wp:r:new", None, "bell")])
    txt = "%s <b>یادآوری‌های من</b> (%d)\n\n%s" % (P.E("log", "📋"), len(lines), "\n".join(lines) or "<i>یادآوری فعالی نداری.</i>")
    if note:
        txt += "\n\n" + note
    return txt, P.KB(rows)


async def on_callback(q, parts, rights, role):
    bot, cid, uid = q.bot, q.message.chat.id, q.from_user.id
    sess = P.SESS.get((cid, uid)) or {}
    r = sess.setdefault("rem", {"text": "", "reply": 0, "when": "", "every": 0, "scope": "me"})
    act = parts[2] if len(parts) > 2 else ""
    if act == "w":
        r["when"] = parts[3]
    elif act == "rp" and role:
        r["every"] = int(parts[3])
    elif act == "sc" and "tag" in rights:
        r["scope"] = parts[3]
    elif act == "ls":
        await q.answer()
        return await P.show(bot, cid, uid, *(await page_list(bot, cid, uid)), page="r")
    elif act == "new":
        sess["rem"] = {"text": "", "reply": 0, "when": "", "every": 0, "scope": "me"}
    elif act == "del":
        with _db() as c:
            c.execute("update wk_remind set state='del' where id=? and chat_id=? and user_id=?", (int(parts[3]), cid, uid))
        await q.answer("حذف شد")
        return await P.show(bot, cid, uid, *(await page_list(bot, cid, uid)), page="r")
    elif act == "ok":
        if not r.get("when"):
            return await q.answer("اول زمان را انتخاب کن.", show_alert=True)
        err = await _check_limits(bot, cid, uid, r.get("scope") or "me", r.get("every") or 0, rights, role)
        if err:
            return await q.answer(err, show_alert=True)
        due = when_of(cid, r["when"])
        add(cid, uid, _name(q.from_user), r.get("text") or "", r.get("reply") or 0, due, r.get("every") or 0, r.get("scope") or "me")
        await q.answer("ثبت شد")
        sess["rem"] = {"text": "", "reply": 0, "when": "", "every": 0, "scope": "me"}
        return await P.show(bot, cid, uid, *(await page_list(bot, cid, uid, note="%s ثبت شد: %s" % (P.E("check", "✅"), fmt_due(cid, due)))), page="r")
    await q.answer()
    return await P.show(bot, cid, uid, *(await page(bot, cid, uid)), page="r")


# ---------------- text commands ----------------
async def handle_text(m, tx, rights, role):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    if LIST_RX.match(tx):
        await APP["_del"](bot, cid, m.message_id)
        await P.show(bot, cid, uid, *(await page_list(bot, cid, uid)), page="r", home="r")
        return True
    mt = REM_RX.match(tx)
    if not mt:
        return False
    arg = (mt.group(2) or "").strip()
    rp = m.reply_to_message
    reply = rp.message_id if rp is not None else 0
    parsed = parse(cid, arg) if arg else None
    if arg and not parsed and not rp and len(arg.split()) > 12:
        return False    # a long sentence that only starts with the word: normal chat
    await APP["_del"](bot, cid, m.message_id)
    if parsed:
        due, every, text = parsed
        text = text or (_snippet(rp) if rp is not None else "")
        err = await _check_limits(bot, cid, uid, "me", every, rights, role)
        if err:
            return await P.toast(bot, cid, uid, "%s %s" % (P.E("no", "⛔"), err)) or True
        add(cid, uid, _name(m.from_user), text, reply, due, every, "me")
        rep = {86400: " · هر روز", 604800: " · هر هفته"}.get(every, "")
        await P.toast(bot, cid, uid, "%s یادآوری ثبت شد: <b>%s</b>%s\n«%s»" % (P.E("bell", "🔔"), fmt_due(cid, due), rep, _h(text or "یادآوری")))
        return True
    key = (cid, uid)
    P.SESS.setdefault(key, {"eid": 0, "mid": 0, "page": "r", "ts": time.time(), "undo": None, "home": "r"})
    P.SESS[key]["rem"] = {"text": arg[:500] or (_snippet(rp) if rp is not None else ""), "reply": reply, "when": "", "every": 0, "scope": "me"}
    await P.show(bot, cid, uid, *(await page(bot, cid, uid)), page="r", home="r")
    return True


# ---------------- delivery ----------------
def _mention(uid, name):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name or "دوست"))


async def deliver(bot, r):
    rid, cid, uid, name, text, reply, due, every, scope, created = r
    head = "%s <b>یادآوری برای %s</b>" % (P.E("bell", "🔔"), "همهٔ گروپ" if scope == "all" else _mention(uid, name))
    if scope == "all":
        head += "\n<i>از طرف %s</i>" % _mention(uid, name)
    body = "«%s»" % _h(text) if text else ""
    foot = "<i>ثبت‌شده %s</i>" % ago(time.time() - created)
    kb = P.KB([[P.B("انجام شد", "wp:R:d:%d" % rid, "success", "check"), P.B("10 دقیقه بعد", "wp:R:s:%d:600" % rid, None, "time"),
                P.B("1 ساعت بعد", "wp:R:s:%d:3600" % rid, None, "time")]]) if scope != "all" else None
    params = dict(chat_id=cid, text="\n".join(x for x in (head, body, foot) if x), parse_mode="HTML", link_preview_options={"is_disabled": True})
    if kb:
        params["reply_markup"] = kb
    if reply:
        params["reply_parameters"] = {"message_id": reply, "allow_sending_without_reply": True}
    ok, res = await P.api(bot, "sendMessage", **params)
    if not ok and P._emoji_err(res):
        params["text"] = P._plain_text(params["text"])
        if kb:
            params["reply_markup"] = P._plain_kb(kb)
        ok, res = await P.api(bot, "sendMessage", **params)
    if not ok:
        P._log("remind %d: %s" % (rid, res))
    with _db() as c:
        if every:
            nxt = due
            while nxt <= time.time():
                nxt += every
            c.execute("update wk_remind set due=? where id=?", (nxt, rid))
        else:
            c.execute("update wk_remind set state=? where id=?", ("sent" if ok else "fail", rid))
    APP["logit"](cid, uid, "remind", "ok" if ok else str(res)[:60])


async def loop():
    while True:
        try:
            bot = APP.get("BOT")
            if bot:
                with _db() as c:
                    due = c.execute("select id, chat_id, user_id, name, text, reply_mid, due, every, scope, created from wk_remind "
                                    "where state='on' and due<=? order by due limit 30", (int(time.time()),)).fetchall()
                for r in due:
                    g = APP["group"](r[1])
                    if not APP["active"](g):
                        with _db() as c:
                            c.execute("update wk_remind set due=due+3600 where id=?", (r[0],))
                        continue
                    await deliver(bot, tuple(r))
                    await asyncio.sleep(0.4)
        except Exception as e:
            P._log("remind loop: %s" % e)
        await asyncio.sleep(20)


async def on_public_cb(q):
    """«انجام شد» / snooze on a delivered reminder (only its owner)"""
    bot = q.bot
    parts = (q.data or "").split(":")
    try:
        rid = int(parts[3])
    except Exception:
        return await q.answer()
    with _db() as c:
        r = c.execute("select id, chat_id, user_id, name, text, reply_mid, every, scope from wk_remind where id=?", (rid,)).fetchone()
    if not r:
        return await q.answer()
    if q.from_user.id != r[2]:
        return await q.answer("این یادآوری مال %s است." % (r[3] or "کس دیگر"), show_alert=True)
    msg = q.message
    if msg is None:
        return await q.answer()
    if parts[2] == "d":
        await q.answer("آفرین ✅")
        new = "%s <b>انجام شد</b> — «%s»" % (P.E("check", "✅"), _h(r[4] or "یادآوری"))
    else:
        secs = int(parts[4])
        due = int(time.time() + secs)
        add(r[1], r[2], r[3], r[4], r[5], due, 0, "me")
        await q.answer("باشه، %s" % ("10 دقیقه بعد" if secs == 600 else "1 ساعت بعد"))
        new = "%s دوباره یادت می‌آورم: <b>%s</b> — «%s»" % (P.E("time", "⏳"), fmt_due(r[1], due), _h(r[4] or "یادآوری"))
    try:
        ok, res = await P.api(bot, "editMessageText", chat_id=r[1], message_id=msg.message_id, text=new, parse_mode="HTML")
        if not ok and P._emoji_err(res):
            await P.api(bot, "editMessageText", chat_id=r[1], message_id=msg.message_id, text=P._plain_text(new), parse_mode="HTML")
    except Exception:
        pass


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(loop())
        except Exception:
            pass
