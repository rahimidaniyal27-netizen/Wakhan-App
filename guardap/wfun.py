"""WAKHAN Guard — fun and member commands (30.12.2026): «بیو» «جوک / فکاهی» «شعر» «داستان» «دیالوگ» (nothing comes twice in a group until all were shown),
«ارز» «تاریخ» «فونت» «استیکر» «+ / -» «اصل» «تولد» «بگو». Each can be switched off in a group: «جوک خاموش»."""
import asyncio, hashlib, io, json, random, re, time
import wkx as X
from wfun_data import BIO_FA, BIOS, DIALOG, JOKE_FA, JOKES, POEM, SHORT, STORY

P = None
APP = {}
SW = {"بیو": "bio", "جوک": "joke", "فکاهی": "joke", "شعر": "poem", "داستان": "story", "دیالوگ": "dialog", "ارز": "money", "تاریخ": "date", "فونت": "font",
      "استیکر": "stick", "امتیاز": "karma", "اصل": "asl", "تولد": "birth", "بگو": "say"}
_RATE = {}
AF = ["حمل", "ثور", "جوزا", "سرطان", "اسد", "سنبله", "میزان", "عقرب", "قوس", "جدی", "دلو", "حوت"]
IR = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
GR = [("جنوری", "ژانویه"), ("فبروری", "فوریه"), ("مارچ", "مارس"), ("اپریل", "آوریل", "آپریل"), ("می", "مه"), ("جون", "ژوئن"), ("جولای", "ژوئیه"), ("اگست", "آگوست", "اوت"), ("سپتمبر", "سپتامبر"), ("اکتوبر", "اکتبر"), ("نومبر", "نوامبر"), ("دسمبر", "دسامبر")]
WD = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]


def tables():
    with APP["db"]() as c:
        c.execute("create table if not exists wk_fun_used(chat_id integer, kind text, k text, ts integer, primary key(chat_id, kind, k))")
        c.execute("create table if not exists wk_asl(chat_id integer, user_id integer, name text, body text, actor integer, actor_name text, ts integer, primary key(chat_id, user_id))")
        c.execute("create table if not exists wk_karma(chat_id integer, user_id integer, name text, n integer default 0, primary key(chat_id, user_id))")
        c.execute("create table if not exists wk_birth(chat_id integer, user_id integer, name text, cal text, mon integer, day integer, primary key(chat_id, user_id))")


def on(g, kind):
    return kind not in (g["s"].get("fun_off") or [])


def fast(cid, uid, what, secs):
    """True = too soon"""
    t = time.time(); k = (cid, uid, what)
    if t - _RATE.get(k, 0) < secs:
        return True
    if len(_RATE) > 8000:
        _RATE.clear()
    _RATE[k] = t
    return False


# ---------------- texts that do not repeat ----------------
def key(t):
    return hashlib.md5(t.encode()).hexdigest()[:10]


def pool(kind, sel=""):
    """-> [(category, text)]"""
    if kind == "bio":
        return [(c, t) for c, _, t in BIOS if sel in ("", c)]
    if kind == "joke":
        return [(c, t) for c, _, t in JOKES if sel in ("", c) or (sel == "short" and len(t) <= SHORT) or (sel == "long" and len(t) > SHORT)]
    if kind == "poem":
        return [(p, t) for t, p in POEM if not sel or sel in p]
    return [(a, b) for a, b in STORY] if kind == "story" else [("", t) for t in DIALOG]


def pick(cid, kind, sel=""):
    ps = pool(kind, sel)
    with APP["db"]() as c:
        used = {r[0]: r[1] for r in c.execute("select k, ts from wk_fun_used where chat_id=? and kind=?", (cid, kind)).fetchall()}
        free = [p for p in ps if key(p[1]) not in used]
        if not free:                                     # all were shown: from the start again, the ones of just now last
            old = sorted(ps, key=lambda p: used[key(p[1])])
            free = old[:max(1, len(old) // 2)]
            c.executemany("delete from wk_fun_used where chat_id=? and kind=? and k=?", [(cid, kind, key(p[1])) for p in free])
        p = random.choice(free)
        c.execute("insert or replace into wk_fun_used(chat_id, kind, k, ts) values(?,?,?,?)", (cid, kind, key(p[1]), int(time.time() * 1000)))
    return p


HEAD = {"bio": ("note", "📝"), "joke": ("game", "😄"), "poem": ("note", "📜"), "story": ("note", "📖"), "dialog": ("chat", "🎬")}


def view(cid, kind, sel=""):
    cat, t = pick(cid, kind, sel)
    e = P.E(*HEAD[kind])
    again = P.B("یکی دیگر", "wp:Y:fn:%s:%s" % (kind, sel), "primary")
    if kind == "bio":
        return "%s <b>بیوی %s</b>\n\n<code>%s</code>" % (e, BIO_FA[cat], X.h(t)), P.KB([[again, {"text": "کپی", "copy_text": {"text": t}, "style": "success"}]])
    if kind == "poem":
        return "%s <blockquote>%s</blockquote>\n— <b>%s</b>" % (e, X.h(t), X.h(cat)), P.KB([[again]])
    if kind == "story":
        return "%s <b>%s</b>\n\n%s" % (e, X.h(cat), X.h(t)), P.KB([[again]])
    return "%s %s" % (e, X.h(t)), P.KB([[again]])


STYLE = {"خنده دار": "funny", "خندهدار": "funny", "طنز": "funny", "فان": "funny", "خشن": "hard", "لاتی": "hard", "سنگین": "heavy", "عاشقانه": "love", "عشقی": "love", "غمگین": "sad", "دپ": "sad",
         "انگیزشی": "push", "انرژی": "push", "شاد": "happy", "خوشحال": "happy"}
JWORD = {"کوتاه": "short", "بلند": "long", "طولانی": "long", "ملا": "mulla", "ملا نصرالدین": "mulla", "ملانصرالدین": "mulla", "مکتب": "school", "مدرسه": "school", "داکتر": "doctor", "دکتر": "doctor", "داکتری": "doctor",
         "خانواده": "home", "خانوادگی": "home", "خانه": "home", "موبایل": "phone", "تلگرام": "phone"}
POETS = {"حافظ": "حافظ", "سعدی": "سعدی", "مولانا": "مولانا", "خیام": "خیام", "فردوسی": "فردوسی", "رودکی": "رودکی", "رابعه": "رابعه"}


def parse(tx):
    """«بیو غمگین» -> ("bio", "sad"); None when it is ordinary talk"""
    w, _, a = tx.partition(" ")
    if w == "بیو":
        return ("bio", "") if not a else ("bio", STYLE[a]) if a in STYLE else None
    if w in ("جوک", "فکاهی"):
        return ("joke", "") if not a else ("joke", JWORD[a]) if a in JWORD else None
    if w == "شعر":
        return ("poem", "") if not a else ("poem", POETS[a]) if a in POETS else None
    if tx in ("داستان", "داستان کوتاه"):
        return "story", ""
    return ("dialog", "") if tx == "دیالوگ" else None


async def on_callback(q, op, parts):
    cid, uid = q.message.chat.id, q.from_user.id
    if op == "fn":
        kind, sel = (parts + ["", ""])[3:5]
        if kind not in HEAD or not pool(kind, sel):
            return await q.answer()
        if cid < 0 and not (APP["active"](APP["group"](cid)) and on(APP["group"](cid), kind)):
            return await q.answer("این بخش در این گروپ خاموش است.")
        if fast(cid, uid, "again", 2) or fast(cid, 0, "again%d" % q.message.message_id, 1):
            return await q.answer("کمی آهسته‌تر.")
        t, k = view(cid, kind, sel)
        await q.answer()
        return await X.edit(q, t, k)
    if op == "fl":                                       # pages of «لیست اصل»
        if not await P.role_of(q.bot, cid, uid):
            return await q.answer("فقط ادمین‌ها.")
        t, k = asl_list(cid, int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0)
        await P.show(q.bot, cid, uid, t, k, page="fl")
        return await q.answer()
    return await q.answer()


# ---------------- money ----------------
CUR = {"دالر": "USD", "دلار": "USD", "یورو": "EUR", "افغانی": "AFN", "تومان": "TMN", "تومن": "TMN", "پوند": "GBP", "کلدار": "PKR", "درهم": "AED", "لیره": "TRY"}
CFA = {"USD": "دالر", "EUR": "یورو", "AFN": "افغانی", "TMN": "تومان", "GBP": "پوند", "PKR": "کلدار پاکستان", "AED": "درهم امارات", "TRY": "لیرهٔ ترکیه"}
_MONEY = {"t": 0, "r": {}, "try": 0}


async def _get(url):
    import aiohttp
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=9)) as s:
        async with s.get(url, headers={"User-Agent": "WakhanGuard/1"}) as r:
            return json.loads(await r.text()) if r.status == 200 else {}


async def rates():
    """how much of each one dollar is; the toman is the price of the dollar coin on the free market in Iran (the official rate is of no use)"""
    if time.time() - _MONEY["t"] < 3600 or time.time() - _MONEY["try"] < 60:
        return _MONEY["r"]
    _MONEY["try"] = time.time()

    async def world():
        r = (await _get("https://open.er-api.com/v6/latest/USD")).get("rates") or {}
        return {k: float(r[k]) for k in ("USD", "EUR", "AFN", "GBP", "PKR", "AED", "TRY") if r.get(k)}

    async def toman():
        for u in ("https://apiv2.nobitex.ir/market/stats?srcCurrency=usdt&dstCurrency=rls", "https://api.nobitex.ir/market/stats?srcCurrency=usdt&dstCurrency=rls"):
            try:
                v = float(((await _get(u)).get("stats") or {})["usdt-rls"]["latest"]) / 10
                if v > 10000:
                    return {"TMN": v}
            except Exception:
                continue
        return {}
    a, b = await asyncio.gather(world(), toman(), return_exceptions=True)
    a, b = a if isinstance(a, dict) else {}, b if isinstance(b, dict) else {}
    if a:
        _MONEY.update(t=time.time(), r={**a, **b})
    return _MONEY["r"]


def num(v):
    return "{:,.0f}".format(v) if v >= 1000 else ("%.2f" % v).rstrip("0").rstrip(".") if v >= .01 else "%.6f" % v


async def money(m, amount, cur):
    r = await rates()
    if not r or cur not in r:
        return await X.note(m, "نرخ %s همین لحظه گرفته نشد؛ چند دقیقه بعد دوباره بنویس." % (CFA.get(cur, "") if r else "ارز"))
    base = amount / r[cur]
    main = [k for k in ("USD", "EUR", "AFN", "TMN") if k in r and k != cur] + ([] if cur in ("USD", "EUR", "AFN", "TMN") and amount == 1 else []) + [k for k in ("GBP", "PKR", "AED", "TRY") if k in r and k != cur]
    t = "%s <b>%s %s</b>\n\n%s" % (P.E("credit", "💱"), num(amount), CFA[cur], "\n".join("%s: <b>%s</b>" % (CFA[k], num(base * r[k])) for k in main))
    t += "\n\n<i>نرخ جهانی است؛ صرافی شهر کمی فرق دارد.%s</i>\n<i>منبع: <a href=\"https://www.exchangerate-api.com\">Exchange Rate API</a>%s</i>" % (" تومان از بازار آزاد است." if "TMN" in r else "", " · نوبیتکس" if "TMN" in r else "")
    await X.send(m.bot, m.chat.id, t, reply=m.message_id)
    return True


# ---------------- date ----------------
def date_text(cid):
    d = X.now(cid); y, mo, dd = X.g2s(d.year, d.month, d.day)
    return "%s <b>%s، %d %s %d</b>\n\nماه ایرانی: %s\nمیلادی: %d %s %d\nساعت: %02d:%02d" % (P.E("calendar", "🗓"), WD[d.weekday()], dd, AF[mo - 1], y, IR[mo - 1], d.day, GR[d.month - 1][0], d.year, d.hour, d.minute)


# ---------------- fonts ----------------
def _shift(up, lo, dg=None, ex=None):
    ex = ex or {}

    def f(t):
        return "".join(ex.get(c) or (chr(up + ord(c) - 65) if "A" <= c <= "Z" else chr(lo + ord(c) - 97) if "a" <= c <= "z" else chr(dg + ord(c) - 48) if dg and "0" <= c <= "9" else c) for c in t)
    return f


_SC = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"))
LATIN = [_shift(0x1D400, 0x1D41A, 0x1D7CE), _shift(0x1D468, 0x1D482), _shift(0x1D4D0, 0x1D4EA), _shift(0x1D56C, 0x1D586), _shift(0x1D538, 0x1D552, 0x1D7D8, {"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"}),
         _shift(0x1D5D4, 0x1D5EE, 0x1D7EC), _shift(0x1D670, 0x1D68A, 0x1D7F6), _shift(0x24B6, 0x24D0), lambda t: "".join(_SC.get(c.lower(), c) for c in t), lambda t: " ".join(t), lambda t: "".join(c + "\u0336" for c in t)]
JOIN = set("بپتثجچحخسشصضطظعغفقکگلمنهی")


def _long(t, n=2):
    return "".join(c + "ـ" * n if c in JOIN and i + 1 < len(t) and re.match(r"[آ-ی]", t[i + 1]) else c for i, c in enumerate(t))


def _marks(t, marks):
    out, i = "", 0
    for c in t:
        out += c
        if re.match(r"[آ-ی]", c):
            out += marks[i % len(marks)]; i += 1
    return out


ARAB = [_long, lambda t: _long(t, 1), lambda t: _marks(t, "َِْ"), lambda t: _marks(_long(t, 1), "ّ"), lambda t: "꧁ %s ꧂" % t, lambda t: "✦ %s ✦" % _long(t, 1), lambda t: "『 %s 』" % t, lambda t: "•• %s ••" % _long(t), lambda t: "⟮ %s ⟯" % _marks(t, "ٰ"), lambda t: "|| %s ||" % _long(t, 1)]


def fonts(t):
    f = [x for x in (LATIN if re.search(r"[A-Za-z]", t) else [])] + (ARAB if re.search(r"[آ-ی]", t) else [])
    return list(dict.fromkeys(x(t) for x in f))


# ---------------- sticker <-> photo ----------------
def _webp(data):
    from PIL import Image, ImageOps
    im = Image.open(io.BytesIO(data)); im.draft("RGB", (1024, 1024)); im = ImageOps.exif_transpose(im).convert("RGBA")
    k = 512 / max(im.size); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    for ql in (92, 80, 60, 40):
        out = io.BytesIO(); im.save(out, "WEBP", quality=ql)
        if out.tell() < 500_000:
            break
    return out.getvalue()


def _png(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGBA"); out = io.BytesIO(); im.save(out, "PNG")
    return out.getvalue()


async def turn(m, r, to_sticker):
    """made only from a message the guard has let pass: it waits a moment, and is not sent when the message is gone by then"""
    from aiogram.types import BufferedInputFile, ReplyParameters
    bot, cid = m.bot, m.chat.id
    fid = r.photo[-1].file_id if to_sticker else r.sticker.file_id
    age = time.time() - r.date.timestamp()
    if age < 20:
        await asyncio.sleep(20 - max(0, age))
    try:
        data = await asyncio.to_thread(_webp if to_sticker else _png, await X.picture(bot, fid))
        rp = ReplyParameters(message_id=r.message_id, allow_sending_without_reply=False)
        s = await (bot.send_sticker(cid, BufferedInputFile(data, "wakhan.webp"), reply_parameters=rp, disable_notification=True) if to_sticker else bot.send_photo(cid, BufferedInputFile(data, "wakhan.png"), reply_parameters=rp, disable_notification=True))
        try:
            import wcleanup
            wcleanup.keep(cid, s.message_id)
        except Exception:
            pass
        await APP["_del"](bot, cid, m.message_id)
    except Exception as e:  # noqa: BLE001
        P._log("turn: %s" % type(e).__name__)
        await X.note(m, "نشد؛ پیام اصلی نیست یا عکس خوانده نشد.")


# ---------------- points ----------------
def karma_add(cid, uid, nm, d):
    with APP["db"]() as c:
        c.execute("insert into wk_karma(chat_id, user_id, name, n) values(?,?,?,?) on conflict(chat_id, user_id) do update set n=n+excluded.n, name=excluded.name", (cid, uid, nm, d))
        return c.execute("select n from wk_karma where chat_id=? and user_id=?", (cid, uid)).fetchone()[0]


# ---------------- asl ----------------
def asl_get(cid, uid):
    with APP["db"]() as c:
        r = c.execute("select user_id, name, body, actor_name from wk_asl where chat_id=? and user_id=?", (cid, uid)).fetchone()
    return tuple(r) if r else None


def asl_text(r):
    return "%s <b>اصل %s</b>\n<blockquote>%s</blockquote>\n%s <i>تایید: %s</i>" % (P.E("id", "🪪"), X.link(r[0], r[1]), X.h(r[2]), P.E("ok", "✅"), r[3])


def asl_list(cid, pg=0, n=15):
    with APP["db"]() as c:
        tot = c.execute("select count(*) from wk_asl where chat_id=?", (cid,)).fetchone()[0]
        pg = max(0, min(pg, (tot - 1) // n if tot else 0))
        rows = [tuple(r) for r in c.execute("select user_id, name, body from wk_asl where chat_id=? order by ts desc limit ? offset ?", (cid, n, pg * n)).fetchall()]
    t = "%s <b>اصل‌های این گروپ</b> (%d)\n\n%s" % (P.E("id", "🪪"), tot, "\n".join("%s — %s" % (X.link(u, nm), X.h(re.sub(r"\s+", " ", b)[:60])) for u, nm, b in rows) or "هنوز کسی اصل ندارد.")
    nav = ([P.B("قبلی", "wp:Y:fl:%d" % (pg - 1))] if pg else []) + ([P.B("بعدی", "wp:Y:fl:%d" % (pg + 1))] if (pg + 1) * n < tot else [])
    return t, P.KB([nav, [P.B("بستن", "wp:x", "danger")]])


async def asl(m, tx, g):
    bot, cid, u, r = m.bot, m.chat.id, m.from_user, m.reply_to_message
    if tx in ("تایید اصل", "تأیید اصل", "ثبت اصل"):
        if not await P.role_of(bot, cid, u.id):
            return False
        t = await X.user_of(m)
        if t is None or t.is_bot:
            return await X.note(m, "روی پیامی که شخص در آن خودش را معرفی کرده ریپلای کن و بنویس: تایید اصل")
        body = (r.text or r.caption or "").strip()
        if not body:
            return await X.note(m, "در آن پیام متنی نیست.")
        with APP["db"]() as c:
            c.execute("insert or replace into wk_asl(chat_id, user_id, name, body, actor, actor_name, ts) values(?,?,?,?,?,?,?)", (cid, t.id, X.name(t), body[:600], u.id, X.name(u), int(time.time())))
        APP["logit"](cid, t.id, "cmd:asl", str(u.id))
        await APP["_del"](bot, cid, m.message_id)
        await X.send(bot, cid, "%s <b>اصل %s ثبت شد.</b>\n<i>هر وقت کسی خواست، روی پیامش ریپلای کن و بنویس: اصل من</i>" % (P.E("ok", "✅"), X.link(t.id, X.name(t))), reply=r.message_id, gone=60)
        return True
    if tx in ("اصل من", "اصلم"):
        d = asl_get(cid, u.id)
        if not d:
            return await X.note(m, "اصلت ثبت نیست. خودت را در یک پیام معرفی کن؛ یک ادمین روی آن «تایید اصل» بزند.")
        if fast(cid, u.id, "asl", 5):
            return True
        await APP["_del"](bot, cid, m.message_id)
        await X.send(bot, cid, asl_text(d), reply=r.message_id if r else 0)
        return True
    if tx in ("اصل", "اصلش", "اصل بده") and r is not None:
        t = await X.user_of(m)
        if t is None or t.is_bot or t.id == u.id:
            return False
        d = asl_get(cid, t.id)
        if not d:
            await X.send(bot, cid, "اصل %s هنوز ثبت نیست. خودش را معرفی کند و یک ادمین روی پیامش «تایید اصل» بزند." % X.link(t.id, X.name(t)), reply=m.message_id, gone=30)
            return True
        if not fast(cid, u.id, "asl", 5):
            await X.send(bot, cid, asl_text(d), reply=m.message_id)
        return True
    if tx in ("حذف اصل", "حذف اصل من"):
        t = u if tx.endswith("من") or r is None else await X.user_of(m)
        if t is None:
            return False
        if t.id != u.id and not await P.role_of(bot, cid, u.id):
            return False
        with APP["db"]() as c:
            n = c.execute("delete from wk_asl where chat_id=? and user_id=?", (cid, t.id)).rowcount
        return await X.note(m, "✅ اصل %s پاک شد." % X.link(t.id, X.name(t)) if n else "اصلی ثبت نبود.")
    if tx in ("لیست اصل", "لیست اصل ها", "اصل ها"):
        if not await P.role_of(bot, cid, u.id):
            return False
        await APP["_del"](bot, cid, m.message_id)
        t, k = asl_list(cid)
        await P.show(bot, cid, u.id, t, k, page="fl", home="h")
        return True
    return False


# ---------------- birthday ----------------
def birth_parse(a):
    """«15 حمل» -> ("s", 1, 15) · «4 اپریل» -> ("g", 4, 4)"""
    mt = re.fullmatch(r"(\d{1,2})\s+(\S+)", a.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")))
    if not mt:
        return None
    d, w = int(mt.group(1)), mt.group(2)
    for names in (AF, IR):
        if w in names:
            mo = names.index(w) + 1
            return ("s", mo, d) if 1 <= d <= (31 if mo < 7 else 30) else None
    for i, ns in enumerate(GR):
        if w in ns:
            return ("g", i + 1, d) if 1 <= d <= (29 if i == 1 else 30 if i in (3, 5, 8, 10) else 31) else None
    return None


def birth_today(cid, d):
    """who has a birthday on this day; a day the year does not have is kept on the day before"""
    import datetime
    y, mo, dd = X.g2s(d.year, d.month, d.day); nx = d + datetime.timedelta(days=1); _, nm, nd = X.g2s(nx.year, nx.month, nx.day)
    want = {("s", mo, dd), ("g", d.month, d.day)}
    if nd == 1 and dd == 29 and mo == 12:
        want.add(("s", 12, 30))
    if d.month == 2 and d.day == 28 and nx.month == 3:
        want.add(("g", 2, 29))
    with APP["db"]() as c:
        return [(r[0], r[1]) for r in c.execute("select user_id, name, cal, mon, day from wk_birth where chat_id=?", (cid,)).fetchall() if (r[2], r[3], r[4]) in want]


def birth_fa(cal, mo, d):
    return "%d %s" % (d, AF[mo - 1] if cal == "s" else GR[mo - 1][0])


async def birth(m, tx, g):
    cid, u = m.chat.id, m.from_user
    if tx in ("حذف تولد", "حذف تولد من"):
        with APP["db"]() as c:
            c.execute("delete from wk_birth where chat_id=? and user_id=?", (cid, u.id))
        return await X.note(m, "✅ تاریخ تولدت پاک شد.")
    if tx in ("تولدها", "تولد ها", "لیست تولد"):
        import datetime
        d, out = X.now(cid), []
        for i in range(366):
            x = d + datetime.timedelta(days=i)
            out += [(i, *b) for b in birth_today(cid, x)]
            if len(out) >= 10:
                break
        await X.send(m.bot, cid, "🎂 <b>تولدهای نزدیک</b>\n\n" + ("\n".join("%s — %s" % (nm, "امروز 🎉" if i == 0 else "فردا" if i == 1 else "%d روز دیگر" % i) for i, _, nm in out[:10]) or "هنوز کسی ثبت نکرده. بنویس: تولد من 15 حمل"), reply=m.message_id, gone=120)
        return True
    mt = re.fullmatch(r"(?:ثبت )?تولد(?: من|م)?(?: (.+))?", tx)
    if not mt or not (mt.group(1) or tx in ("تولد من", "ثبت تولد")):
        return False
    b = birth_parse(mt.group(1) or "")
    if not b:
        return await X.note(m, "این‌طور بنویس: <b>تولد من 15 حمل</b> یا <b>تولد من 4 اپریل</b>\n<i>سال لازم نیست.</i>") if not mt.group(1) or re.match(r"\d", mt.group(1)) else False
    with APP["db"]() as c:
        c.execute("insert or replace into wk_birth(chat_id, user_id, name, cal, mon, day) values(?,?,?,?,?,?)", (cid, u.id, X.name(u), *b))
    return await X.note(m, "🎂 ثبت شد: <b>%s</b>. همان روز در گروپ تبریک می‌گویم." % birth_fa(*b))


async def tick(bot):
    with APP["db"]() as c:
        cids = [r[0] for r in c.execute("select distinct chat_id from wk_birth").fetchall()]
    for cid in cids:
        g = APP["group"](cid); d = X.now(cid)
        if d.hour != 9 or not APP["active"](g) or not on(g, "birth"):
            continue
        for uid, nm in birth_today(cid, d):
            if not X.once(cid, "birth:%d:%s" % (uid, d.strftime("%Y%m%d"))):
                continue
            cm = await P._member(bot, cid, uid)
            if cm is None or cm.status in ("left", "kicked"):
                continue
            await X.send(bot, cid, "🎂 <b>امروز تولد %s است!</b>\nتولدت مبارک؛ سال خوب و دل خوش داشته باشی. 🎉" % X.link(uid, nm))


# ---------------- the door ----------------
async def on_text(m, tx, g):
    cid, u, r = m.chat.id, m.from_user, m.reply_to_message
    if not APP["active"](g):
        return False
    if tx in ("+", "-", "−", "➕", "➖", "+1", "-1", "+ 1", "- 1", "منفی"):
        if r is None or not on(g, "karma"):
            return False
        t = await X.user_of(m)
        if t is None or t.is_bot or t.id == u.id:
            return False
        plus = tx[0] in "+➕"
        if fast(cid, u.id, "k%d" % t.id, 600):
            return await X.note(m, "به یک نفر هر 10 دقیقه یک بار.", 8)
        n = karma_add(cid, t.id, X.name(t), 1 if plus else -1)
        return await X.note(m, "%s %s: <b>%d</b> امتیاز" % (P.E("star", "⭐"), X.link(t.id, X.name(t)), n), 20)
    if len(tx) > 60 and not re.match(r"بگو ?:", tx):
        return False
    w, _, a = tx.partition(" ")
    if a in ("خاموش", "روشن") and w in SW:
        ok = await X.may(m, "settings")
        if ok is None:
            return False
        if ok:
            k = SW[w]

            def flip(s):
                off = set(s.get("fun_off") or [])
                (off.add if a == "خاموش" else off.discard)(k)
                s["fun_off"] = sorted(off)
            P._apply(cid, u.id, "%s %s" % (w, a), flip)
            await X.note(m, "%s «%s» %s شد." % (P.E("ok", "✅"), w, a))
        return True
    try:
        import wreply
        if any(x["mode"] == "exact" and x["key"] == wreply.norm_key(tx) for x in wreply.rows(cid)):      # the group has its own answer to this word
            return False
    except Exception:
        pass
    pk = parse(tx)
    if pk:
        if not on(g, pk[0]):
            return False
        if fast(cid, u.id, "fun", 5):
            return True
        t, k = view(cid, *pk)
        await X.send(m.bot, cid, t, k, reply=m.message_id)
        return True
    if "اصل" in tx and on(g, "asl") and await asl(m, tx, g):
        return True
    if "تولد" in tx and on(g, "birth") and await birth(m, tx, g):
        return True
    if tx in ("تاریخ", "تاریخ امروز", "امروز چندم است") and on(g, "date"):
        await X.send(m.bot, cid, date_text(cid), reply=m.message_id, gone=120)
        return True
    mt = re.fullmatch(r"(?:نرخ )?ارز(?: ([\d.,]{1,12}) (\S+))?|(?:نرخ|قیمت) (\S+)", tx)
    if mt and on(g, "money"):
        cur = CUR.get(mt.group(2) or mt.group(3) or "دالر")
        if not cur:
            return False
        try:
            am = float((mt.group(1) or "1").replace(",", ""))
        except ValueError:
            return False
        return True if fast(cid, u.id, "money", 5) else await money(m, am, cur) if 0 < am <= 1e9 else False
    if w == "فونت" and on(g, "font"):
        raw = re.sub(r"\s+", " ", (m.text or "").strip()).partition(" ")[2].strip() or ((r.text or "") if r else "").strip()
        if not raw or len(raw) > 30:
            return await X.note(m, "بنویس: <b>فونت Ahmad</b> یا <b>فونت احمد</b> (تا 30 حرف)")
        fs = fonts(raw)
        if not fs:
            return False
        if not fast(cid, u.id, "font", 5):
            await X.send(m.bot, cid, "%s <b>روی هر کدام بزن تا کپی شود</b>\n\n%s" % (P.E("text", "🔤"), "\n".join("<code>%s</code>" % X.h(f) for f in fs)), reply=m.message_id)
        return True
    if r is not None and on(g, "stick") and ((tx in ("استیکر", "استیکرش کن", "استیکر کن") and r.photo) or (tx in ("عکس کن", "عکسش کن", "تبدیل به عکس") and r.sticker)):
        if tx.startswith("عکس") or tx.startswith("تبدیل"):
            if r.sticker.is_animated or r.sticker.is_video:
                return await X.note(m, "فقط استیکر ثابت عکس می‌شود.")
        if not await P.role_of(m.bot, cid, u.id):        # the bot does not send for a member what he may not send himself
            import wnewbie
            if P.lock_state(g["s"], "sticker" if r.photo else "photo") != "free" or wnewbie.NB.get((cid, u.id)):
                return await X.note(m, "حالا برای تو بسته است.", 10)
        if fast(cid, u.id, "stick", 15):
            return await X.note(m, "هر 15 ثانیه یکی.", 8)
        X.bg(turn(m, r, bool(r.photo)), "turn")
        return True
    if tx in ("امتیاز من", "امتیازم") and on(g, "karma"):
        with APP["db"]() as c:
            q = c.execute("select n from wk_karma where chat_id=? and user_id=?", (cid, u.id)).fetchone()
        return await X.note(m, "%s امتیاز تو: <b>%d</b>" % (P.E("star", "⭐"), q[0] if q else 0))
    if tx in ("لیست امتیاز", "امتیازها", "امتیاز ها", "برترین امتیاز") and on(g, "karma"):
        with APP["db"]() as c:
            rows = [tuple(x) for x in c.execute("select name, n from wk_karma where chat_id=? and n>0 order by n desc limit 10", (cid,)).fetchall()]
        await X.send(m.bot, cid, "%s <b>بیشترین امتیاز</b>\n\n%s" % (P.E("star", "⭐"), "\n".join("%d. \u2068%s\u2069 — <b>%d</b>" % (i + 1, nm, n) for i, (nm, n) in enumerate(rows)) or "هنوز کسی امتیاز نگرفته. روی پیام یک نفر ریپلای کن و + بفرست."), reply=m.message_id, gone=120)
        return True
    if re.match(r"بگو ?:", tx) and on(g, "say"):         # with a colon: «بگو ببینم …» is ordinary talk
        if not await P.role_of(m.bot, cid, u.id):
            return False
        raw = re.sub(r"^\s*بگو\s*:\s*", "", m.text)[:1000].strip()
        if not raw:
            return False
        await APP["_del"](m.bot, cid, m.message_id)
        await X.send(m.bot, cid, X.h(raw), reply=r.message_id if r else 0)
        return True
    return False


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    X.TEXT.append(on_text)
    X.TICK.append(tick)
    X.CB["f"] = on_callback
