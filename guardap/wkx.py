"""WAKHAN Guard — common parts of the new commands (30.12.2026): sending, small notices, rights, the group's clock, the hooks into the bot, one clock
loop. wkhyper.install() calls install(); it loads wfun (bio, joke, asl, points …), wtools (cleaning, locks, limits …) and whelp (list of the
admins, the whole help). Every part is loaded on its own: when one of them fails, the others and the bot go on."""
import asyncio, html, io, re, time

REV = 3
P = None
APP = {}
ANON = 1087968824
PARTS = ("wfun", "wtools", "wtrust", "whelp")
READY = []
_T = set()
DIG = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_S = {"loop": None}
TEXT, SEEN, PRE, TICK, CB = [], [], [], [], {}       # hooks: async on_text(m, tx, g) · sync seen(m) · async pre(m, g) · async tick(bot) · {letter: async cb(q, op, parts)}


def h(x):
    return html.escape(str(x), quote=False)


def name(u, n=28):
    return h(re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:n]) or str(getattr(u, "id", ""))


def link(uid, nm):
    return '<a href="tg://user?id=%d">\u2068%s\u2069</a>' % (uid, nm)


def bg(co, what="task"):
    async def run():
        try:
            await co
        except Exception as e:  # noqa: BLE001
            P._log("%s: %s %s" % (what, type(e).__name__, str(e)[:90]))
    t = asyncio.get_running_loop().create_task(run())
    _T.add(t)
    t.add_done_callback(_T.discard)
    return t


async def call(bot, method, **k):
    """a call that waits when Telegram asks for it"""
    for _ in range(4):
        ok, res = await P.api(bot, method, _lang="fa", **k)
        mt = None if ok else re.search(r"retry after (\d+)", str(res), re.I)
        if not mt or int(mt.group(1)) > 60:
            return ok, res
        await asyncio.sleep(int(mt.group(1)) + 1)
    return ok, res


async def send(bot, cid, text, kb=None, reply=0, gone=0, strict=False):
    """a public message of the bot. gone = seconds until it goes by itself, 0 = it stays; strict: not sent when the message it answers is gone"""
    k = dict(chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb, disable_notification=True, link_preview_options={"is_disabled": True})
    if reply:
        k["reply_parameters"] = {"message_id": reply, "allow_sending_without_reply": not strict}
    ok, res = await call(bot, "sendMessage", **k)
    if not ok and P._emoji_err(res):
        k.update(text=P._plain_text(text), reply_markup=P._plain_kb(kb) if kb else None)
        ok, res = await call(bot, "sendMessage", **k)
    mid = res.get("message_id") if ok and isinstance(res, dict) else 0
    if not ok:
        P._log("send %s: %s" % (cid, str(res)[:90]))
    if mid and gone:
        later(bot, cid, [mid], gone)
    return mid


def later(bot, cid, mids, secs):
    async def bye():
        await asyncio.sleep(secs)
        await call(bot, "deleteMessages", chat_id=cid, message_ids=[x for x in mids if x])
    bg(bye(), "later")


async def note(m, text, secs=25):
    """a short answer to a command: both go away"""
    mid = await send(m.bot, m.chat.id, text, reply=m.message_id)
    later(m.bot, m.chat.id, [mid, m.message_id], secs)
    return True


async def edit(q, text, kb=None):
    msg = q.message
    ok, res = await call(q.bot, "editMessageText", chat_id=msg.chat.id, message_id=msg.message_id, text=text, parse_mode="HTML", reply_markup=kb or {"inline_keyboard": []}, link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        ok, res = await call(q.bot, "editMessageText", chat_id=msg.chat.id, message_id=msg.message_id, text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb) if kb else {"inline_keyboard": []})
    return ok


async def may(m, right):
    """True = the writer has this right («owner» = owner, senior and above); None = not an admin at all; False = told that he may not"""
    rights, role = await P.rights_of(m.bot, m.chat.id, m.from_user.id)
    if role is None:
        return None
    if (P.can_grant(role) if right == "owner" else right in rights):
        return True
    if right == "owner":
        await note(m, "این دستور برای مالک و ارشد گروپ است.")
    else:
        await P._deny(m, right)
    return False


async def protected(bot, cid, uid):
    """nobody who runs this group, no staff, none of our own accounts"""
    if uid in {APP.get("ME", {}).get("id"), ANON, 777000} | set(P._whisper_bots()):
        return True
    return await P.role_of(bot, cid, uid) is not None


async def user_of(m, arg=""):
    """the person a command is about: reply, or a number after it"""
    r = m.reply_to_message
    if r is not None and getattr(r, "sender_chat", None) is None and r.from_user is not None and getattr(r, "forum_topic_created", None) is None:
        return r.from_user
    if re.fullmatch(r"\d{4,15}", arg or ""):
        cm = await P._member(m.bot, m.chat.id, int(arg))
        return cm.user if cm is not None else None
    return None


def now(cid):
    import wstats
    return wstats.now_local(cid)


def g2s(y, m, d):
    """Gregorian -> solar"""
    a = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    y2 = y + 1 if m > 2 else y
    n = 355666 + 365 * y + (y2 + 3) // 4 - (y2 + 99) // 100 + (y2 + 399) // 400 + d + a[m - 1]
    j = -1595 + 33 * (n // 12053); n %= 12053
    j += 4 * (n // 1461); n %= 1461
    if n > 365:
        j += (n - 1) // 365; n = (n - 1) % 365
    return (j, 1 + n // 31, 1 + n % 31) if n < 186 else (j, 7 + (n - 186) // 30, 1 + (n - 186) % 30)


def once(cid, key):
    """True the first time only (also after a restart)"""
    with APP["db"]() as c:
        if c.execute("select 1 from wk_x_done where chat_id=? and k=?", (cid, key)).fetchone():
            return False
        c.execute("insert into wk_x_done(chat_id, k, ts) values(?,?,?)", (cid, key, int(time.time())))
    return True


def groups():
    with APP["db"]() as c:
        return [r[0] for r in c.execute("select chat_id from groups").fetchall()]


async def picture(bot, fid, limit=15):
    buf = io.BytesIO()
    await asyncio.wait_for(bot.download(fid, destination=buf), limit)
    return buf.getvalue()


# ---------------- short names ----------------
# short word -> the command it stands for, who it counts for ("" everybody, "a" an admin, "o" an owner); for everybody else the word is ordinary talk
CITIES = set("کابل هرات مزار بلخ قندهار ننگرهار جلال‌آباد جلال آباد کندز قندوز بدخشان فیض‌آباد تخار تالقان بغلان پلخمری بامیان غزنی گردیز خوست پکتیا هلمند لشکرگاه فراه نیمروز زرنج بادغیس غور فاریاب میمنه جوزجان شبرغان سرپل پنجشیر پروان چاریکار کاپیسا لوگر وردک زابل لغمان کنر نورستان دایکندی سمنگان ارزگان "
             "تهران مشهد اصفهان شیراز تبریز قم کرج اهواز کرمان یزد رشت زاهدان همدان ارومیه پاکستان پیشاور کویته اسلام‌آباد لاهور کراچی دهلی استانبول آنکارا دبی دوحه ریاض مکه مدینه جده بغداد نجف کربلا دوشنبه تاشکند مسکو برلین لایپزیگ هامبورگ مونیخ فرانکفورت کلن وین پاریس لندن استکهلم اسلو کپنهاگ آمستردام بروکسل رم مادرید زوریخ تورنتو نیویورک واشنگتن سیدنی ملبورن".split())
SHORT = [
    (r"امن", lambda x: "امن کردن ادمین ها", "o"), (r"خیانت", lambda x: "قانون خیانت", "o"), (r"برگشت", lambda x: "برگرداندن بن", "a"),
    (r"لیمیت (\d{1,3}) (\d{1,4})", lambda x: "لیمیت %s در %s دقیقه" % (x[1], x[2]), "a"), (r"(?:اد|ادد) (\d{1,3} \d{1,4} (?:دقیقه|ساعت|روز))", lambda x: "اد اجباری " + x[1], "a"),
    (r"آمار (\d{1,2}(?::\d{2})?|روشن|خاموش)", lambda x: "آمار خودکار " + x[1], "a"), (r"ورود (روشن|دستی|خاموش)", lambda x: "ورود با تأیید " + x[1], "a"),
    (r"(?:یاد|یادم) (\d{1,4} (?:دقیقه|ساعت|روز)(?: [\s\S]+)?)", lambda x: "یادآوری " + x[1], ""), (r"نماز(?: (.+))?", lambda x: "اوقات نماز" + (" " + x[1] if x[1] else "") if not x[1] or x[1].split(" ")[0] in CITIES else None, ""),
]
SHORT = [(re.compile(a), b, c) for a, b, c in SHORT]


async def long_name(m, tx):
    """the command behind a short name, written into the message, so that every part of the bot reads it; None = no short name"""
    for rx, f, who in SHORT:
        x = rx.fullmatch(tx)
        if not x:
            continue
        t = f(x)
        if not t:
            return None
        if who:
            role = await P.role_of(m.bot, m.chat.id, m.from_user.id)
            if role is None or (who == "o" and role not in ("owner", "developer", "assistant")):
                return None
        try:
            import wreply
            if any(r["mode"] == "exact" and r["key"] == wreply.norm_key(tx) for r in wreply.rows(m.chat.id)):
                return None                              # the group has its own answer to this word
        except Exception:
            pass
        m.__dict__["text"] = t
        return t
    return None


# ---------------- the hooks ----------------
async def _text(m):
    g = APP["group"](m.chat.id)
    tx = P._norm(m.text)
    if not tx or len(tx) > 1200:
        return False
    if APP["active"](g) and len(tx) < 700:
        tx = P._norm(await long_name(m, tx.translate(DIG)) or m.text)
    for f in TEXT:
        try:
            if await f(m, tx, g):
                return True
        except Exception as e:  # noqa: BLE001
            P._log("%s text: %s %s" % (f.__module__, type(e).__name__, str(e)[:90]))
    return False


async def _loop():
    n = 0
    while True:
        await asyncio.sleep(20)
        bot = APP.get("BOT")
        if bot is None:
            continue
        for f in TICK:
            try:
                await f(bot)
            except Exception as e:  # noqa: BLE001
                P._log("%s tick: %s %s" % (f.__module__, type(e).__name__, str(e)[:90]))
        n += 1
        if n % 180 == 1:
            try:
                with APP["db"]() as c:
                    c.execute("delete from wk_x_done where ts<?", (int(time.time()) - 40 * 86400,))
            except Exception:
                pass


def start():
    if _S["loop"] is None:
        try:
            _S["loop"] = asyncio.get_running_loop().create_task(_loop())
        except RuntimeError:
            pass


def hook():
    import wkhyper, wnewbie, wstats
    if not getattr(P.handle_text, "_wk_x", False):
        old = P.handle_text

        async def handle_text(m):
            if await _text(m):
                return True
            return await old(m)
        handle_text.__dict__.update(getattr(old, "__dict__", {}))
        handle_text._wk_x = True
        P.handle_text = handle_text
    if not getattr(wstats.observe, "_wk_x", False):
        old_o = wstats.observe

        def observe(m):
            start()
            for f in SEEN:
                try:
                    f(m)
                except Exception as e:  # noqa: BLE001
                    P._log("%s seen: %s" % (f.__module__, type(e).__name__))
            return old_o(m)
        observe._wk_x = True
        wstats.observe = observe
    if not getattr(wnewbie.check, "_wk_x", False):
        old_c = wnewbie.check

        async def check(m):
            if await old_c(m):
                return True
            for f in PRE:
                try:
                    if await f(m, APP["group"](m.chat.id)):
                        return True
                except Exception as e:  # noqa: BLE001
                    P._log("%s pre: %s %s" % (f.__module__, type(e).__name__, str(e)[:90]))
            return False
        check._wk_x = True
        wnewbie.check = check
    if not getattr(wkhyper.on_callback, "_wk_x", False):
        old_q = wkhyper.on_callback

        async def on_callback(q):
            parts = (q.data or "").split(":")
            op = parts[2] if len(parts) > 2 else ""
            f = CB.get(op[:1])
            return await (f(q, op, parts) if f else old_q(q))
        on_callback._wk_x = True
        wkhyper.on_callback = on_callback


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    with APP["db"]() as c:
        c.execute("create table if not exists wk_x_done(chat_id integer, k text, ts integer, primary key(chat_id, k))")
    hook()
    for n in PARTS:
        if n in READY:
            continue
        try:
            __import__(n).install(APP, panel)
            READY.append(n)
        except Exception as e:  # noqa: BLE001
            P._log("%s install: %s %s" % (n, type(e).__name__, str(e)[:120]))
    start()
    try:
        app["log"].info("commands rev %d ready: %s clock=%s", REV, " ".join(READY), "on" if _S["loop"] else "later")
    except Exception:
        pass
