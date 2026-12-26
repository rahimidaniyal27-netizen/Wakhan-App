"""AFGHAN SELF — the bot beside self.py, sharing state/self.db. Two separate jobs:
1) its own chat is the shop window for everybody: buy, guide, support. No settings there.
2) the settings panel of the owner (state/owner.txt): handed over by inline mode, self.py posts it in Saved Messages.
Token in state/bot.json. Usage: selfbot.py run"""
import asyncio
import html
import json
import logging
import os
import sys
import time

from self import FONTS, REV, STATE, SWITCHES, Store, fill_time, master, styled   # one source for settings and rules

LOG = logging.getLogger("selfbot")
SUPPORT_WAIT = 1800              # after «support», the next messages of 30 minutes go to the owner
SUPPORT_PERSON, SUPPORT_ALL = 5, 60        # messages in 10 minutes
KEEP_DAYS = [1, 3, 7]
MEDIA_MB = [10, 20, 50]
GAPS = [15, 30, 60, 120]
STEPS = [5, 10, 30]
HOURS = [1, 6, 24]
ASK = {"away": ("sec", "متن تازهٔ منشی را بنویس. {نام} جای نام طرف می‌آید."),
       "kw": ("kw", "پاسخ را این‌طور بنویس:\nسلام = سلام، خوبی؟\n\nاگر کلمه هرجای جمله بود:\nهرجا سلام = سلام، خوبی؟\n\nبرای چند جواب نوبتی بین آن‌ها | بگذار."),
       "names": ("prof", "نام‌ها را با | جدا کن:\nاحمد | احمد جان"),
       "bio": ("prof", "متن بیو را بنویس، تا 70 حرف.\n{ساعت} و {تاریخ} خودشان پر می‌شوند."),
       "skip": ("skip", "شخص را از دکمه‌ها انتخاب کن.\nاگر نیست: @username او را بنویس، مخاطبش را بفرست، یا یک پیامش را اینجا فوروارد کن."),
       "silent": ("silent", "شخص را از دکمه‌ها انتخاب کن.\nاگر نیست: @username او را بنویس، مخاطبش را بفرست، یا یک پیامش را اینجا فوروارد کن.")}
SHOP = "<b>AFGHAN SELF</b>\nسلف برای حساب تلگرام خودت. یکی را انتخاب کن:"
SHOP_BUY = "<b>خرید سلف</b>\nقیمت و روش پرداخت را پشتیبانی برایت می‌نویسد. با دکمهٔ پایین، درخواستت به پشتیبانی می‌رسد."
SHOP_GUIDE = ("<b>راهنما</b>\n\n"
              "<b>محافظت پیوی:</b> پیام پاک‌شده و ویرایش‌شده در «ذخیره‌شده‌ها» می‌ماند.\n"
              "<b>منشی:</b> وقتی نیستی، یک بار جواب خودکار می‌دهد و بعد می‌گوید چه کسانی نوشتند.\n"
              "<b>پاسخ کلمه‌ای:</b> برای کلمه‌هایی که خودت تعیین می‌کنی، جواب آماده می‌فرستد.\n"
              "<b>پروفایل:</b> ساعت پشت نام، نام چرخشی و بیو.\n\n"
              "تنظیمات در پنل است: صاحب سلف در «ذخیره‌شده‌ها»ی خودش می‌نویسد: پنل\n\n"
              "<i>عکس و پیام زمان‌دار و چت محافظت‌شده ذخیره نمی‌شود. هیچ سلفی برای حساب کاملاً بی‌خطر نیست.\n"
              "کد ورود و رمز حسابت را هیچ‌وقت در این چت ننویس.</i>")
SHOP_SUPPORT = "<b>پشتیبانی</b>\nپیامت را همین‌جا بنویس؛ جواب هم همین‌جا می‌آید. کد ورود یا رمز نفرست."


HELP = {
    "del": "پیام پیوی که طرف پاک کند، با نام و زمان در «ذخیره‌شده‌ها» می‌ماند.",
    "edit": "اگر کسی پیام پیوی‌اش را ویرایش کند، متن قبلی و تازه نگه داشته می‌شود.",
    "keepdays": "پیام‌های نگه‌داشته‌شده چند روز بمانند، بعد خودشان پاک می‌شوند.",
    "mediamb": "بزرگ‌ترین حجم عکس و ویدیوی ذخیره‌شونده. بزرگ‌تر از این فقط متنش می‌ماند.",
    "skip": "افراد معاف: پیامشان نگه داشته نمی‌شود و منشی نمی‌گیرند.\nبرای افزودن، روی عدد کنارش بزن.",
    "mem": "همهٔ پیام‌های نگه‌داشته‌شده را همین حالا پاک می‌کند.",
    "away": "وقتی روشن باشد، هر کس در پیوی پیام بدهد یک بار جواب خودکار می‌گیرد.",
    "gap": "هر نفر هر چند دقیقه فقط یک بار جواب منشی بگیرد.",
    "typing": "قبل از جواب منشی، چند لحظه «در حال نوشتن…» نشان داده می‌شود تا طبیعی باشد.",
    "text": "متنی که منشی می‌فرستد. {نام} جای نام طرف می‌آید.",
    "kw": "وقتی کسی در پیوی این کلمه را بنویسد، جواب آماده می‌گیرد.",
    "silent": "پیام تازهٔ این افراد فقط از پیش تو پاک می‌شود؛ طرف خبر نمی‌شود.\nبرای افزودن، روی عدد کنارش بزن.",
    "clock": "ساعت را پشت نام خانوادگی‌ات نشان می‌دهد. با خاموش کردن، نام خودت برمی‌گردد.",
    "step": "ساعت هر چند دقیقه تازه شود. کمتر از 5 دقیقه نیست تا حسابت محدود نشود.",
    "font": "شکل عددهای ساعت در نام و بیو.",
    "names": "نام کوچکت نوبتی بین نام‌هایی که نوشتی عوض می‌شود.",
    "hours": "هر نام چند ساعت بماند.",
    "bio": "بیوی تو با این متن پر می‌شود. با خاموش کردن، بیوی خودت برمی‌گردد.",
    "off": "همهٔ کارها را خاموش می‌کند و نام و بیوی خودت برمی‌گردد. برای قطع کامل: تنظیمات تلگرام ← دستگاه‌ها.",
}


def esc(x):
    return html.escape(str(x), quote=False)


def btn(text, data):
    from aiogram.types import InlineKeyboardButton
    return InlineKeyboardButton(text=text, callback_data=data)


def kb(rows):
    from aiogram.types import InlineKeyboardMarkup
    return InlineKeyboardMarkup(inline_keyboard=rows)


def tabs(active):
    names = [("prot", "محافظت"), ("sec", "منشی"), ("prof", "پروفایل")]
    return [btn(("● " if k == active else "") + fa, "t:" + k) for k, fa in names]


def is_on(s):
    return any(s[k] for k in SWITCHES)


def home_text(s, db):
    return "<b>سلف افغان</b> · %s\nدر حافظه %d پیام · %d پاسخ کلمه‌ای · استثنا %d نفر" % (
        "روشن" if is_on(s) else "خاموش", db.count(), len(db.kw_all()), len(s["skip"]))


def short(t, n=300):
    return t if len(t) <= n else t[:n].rstrip() + "…"


def listing(tab, s, db, at):
    """a list with a delete button on each row, 8 per page"""
    if tab == "kw":
        items = [("dk:%d:%d" % (r["id"], at), r["key"] + (" (هرجا)" if r["mode"] == "any" else "")) for r in db.kw_all()]
        head, empty = "پاسخ‌های کلمه‌ای", "هنوز پاسخی نیست."
    else:
        items = [("d%s:%s:%d" % (tab, uid, at), n) for uid, n in s[tab].items()]
        head, empty = {"skip": "استثنا", "silent": "سکوت"}[tab], "هنوز کسی نیست."
    pages = max(1, (len(items) + 7) // 8)
    at = min(max(0, at), pages - 1)
    rows = [[btn("حذف", d), btn(short(n, 30), "noop")] for d, n in items[at * 8:at * 8 + 8]]
    if pages > 1:
        rows.append([btn("بعدی", "l:%s:%d" % (tab, (at + 1) % pages)), btn("%d از %d" % (at + 1, pages), "noop"),
                     btn("قبلی", "l:%s:%d" % (tab, (at - 1) % pages))])
    if tab == "kw":
        rows.append([btn("افزودن پاسخ", "a:kw")])
    else:
        rows.append([btn("افزودن شخص", "a:" + tab)])
    rows.append([btn("برگشت", "t:sec" if tab == "kw" else "t:prot")])
    return "<b>%s</b> · %d" % (head, len(items)) + ("" if items else "\n" + esc(empty)), kb(rows)


def page(tab, s, db, now=None):
    on = lambda v: "روشن ✓" if v else "خاموش"
    now = now or time.time()
    rows, more = [tabs(tab)], ""
    if tab == "sec":
        rows += [
            [btn(on(s["away"]), "x:away"), btn("روشن/خاموش", "h:away"), btn("منشی", "h:away")],
            [btn("%d دقیقه" % s["away_gap"], "x:gap"), btn("فاصله", "h:gap"), btn("هر نفر", "h:gap")],
            [btn(on(s["typing"]), "x:typing"), btn("نوشتن…", "h:typing"), btn("تایپینگ", "h:typing")],
            [btn("ویرایش", "a:away"), btn("متن منشی", "h:text")],
            [btn(on(s["kw_on"]), "x:kw_on"), btn("فهرست", "l:kw:0"), btn("پاسخ کلمه‌ای", "h:kw")],
        ]
        more = "\n\n<b>متن منشی:</b>\n" + esc(short(s["away_text"]))
    elif tab == "prof":
        rows += [
            [btn(on(s["clock"]), "x:clock"), btn("در نام", "h:clock"), btn("ساعت", "h:clock")],
            [btn("%d دقیقه" % s["clock_step"], "x:step"), btn("تازه شدن", "h:step"), btn("ساعت", "h:step")],
            [btn(styled("12:45", s["font"]), "x:font"), btn("فونت", "h:font")],
            [btn(on(s["names_on"]), "x:names_on"), btn("ویرایش", "a:names"), btn("نام چرخشی", "h:names")],
            [btn("%d ساعت" % s["names_hours"], "x:hours"), btn("هر نام", "h:hours")],
            [btn(on(s["bio_on"]), "x:bio_on"), btn("ویرایش", "a:bio"), btn("بیو", "h:bio")],
        ]
        more = "\n\n<b>نام‌ها:</b> %s\n<b>بیو:</b> %s" % (esc(short(" | ".join(s["names"]))) or "—",
                                                     esc(fill_time(s["bio"], s["font"], now)) or "—")
    else:  # protection
        tab = "prot"
        rows += [
            [btn(on(s["del"]), "x:del"), btn("روشن/خاموش", "h:del"), btn("ضد حذف", "h:del")],
            [btn(on(s["edit"]), "x:edit"), btn("روشن/خاموش", "h:edit"), btn("ضد ویرایش", "h:edit")],
            [btn("%d روز" % s["keep_days"], "x:keepdays"), btn("نگهداری", "h:keepdays"), btn("مدت", "h:keepdays")],
            [btn("تا %d MB" % s["media_mb"], "x:mediamb"), btn("رسانه", "h:mediamb"), btn("حجم", "h:mediamb")],
            [btn("%d نفر" % len(s["skip"]), "l:skip:0"), btn("استثنا", "h:skip")],
            [btn("%d نفر" % len(s["silent"]), "l:silent:0"), btn("سکوت", "h:silent")],
            [btn("پاک کردن", "c:clearmem"), btn("حافظه", "h:mem")],
        ]
    rows.append([btn("بستن", "close"), btn("خاموش کردن سلف", "c:off") if is_on(s) else btn("روشن کردن سلف", "x:on")])
    return home_text(s, db) + "\n\n" + {"prot": "محافظت پیوی", "sec": "منشی و پاسخ خودکار", "prof": "پروفایل"}[tab] + more, kb(rows)


def remove(db, tab, arg):
    x, _, at = arg.partition(":")
    if tab == "k":
        tab = "kw"
        for r in db.kw_all():
            if str(r["id"]) == x:
                db.kw_del(r["key"])
    else:
        db.update(lambda s: s[tab].pop(x, None))
    return listing(tab, db.conf(), db, int(at or 0))


def view_of(what, s, db):
    return listing(what, s, db, 0) if what in ("kw", "skip", "silent") else page(what, s, db)


def ask(what, s, db):
    """the question for a text; for people also the last writers as buttons"""
    rows = []
    if what in ("skip", "silent"):
        rows = [[btn(short(n, 30), "ap:%s:%d" % (what, uid))] for uid, n in db.recent_people() if str(uid) not in s[what]]
    back = ASK[what][0]
    return esc(ASK[what][1]), kb(rows + [[btn("برگشت", "l:%s:0" % back if back == what else "t:" + back)]])


def turn(options, v):
    return options[(options.index(v) + 1) % len(options)] if v in options else options[0]


def change(s, act):
    """one press on a value button; returns (tab, note, went through?)"""
    if act in ("del", "edit"):
        s[act] ^= 1
    elif act == "keepdays":
        s["keep_days"] = turn(KEEP_DAYS, s["keep_days"])
    elif act == "mediamb":
        s["media_mb"] = turn(MEDIA_MB, s["media_mb"])
    elif act == "off":
        master(s, False)
        return "prot", "همه خاموش شد", True
    elif act == "on":                            # what was on before; at least the protection
        master(s, True)
        return "prot", "سلف روشن شد", True
    elif act in ("away", "typing", "kw_on"):
        s[act] ^= 1
        return "sec", ("منشی روشن شد" if s["away"] else "منشی خاموش شد") if act == "away" else "✓", True
    elif act == "gap":
        s["away_gap"] = turn(GAPS, s["away_gap"])
        return "sec", "✓", True
    elif act in ("names_on", "bio_on") and not s[act] and not s[act[:-3]]:
        return "prof", "اول با «ویرایش» متنش را بنویس.", False
    elif act in ("clock", "names_on", "bio_on"):
        s[act] ^= 1
        return "prof", "تا یک دقیقهٔ دیگر در پروفایل دیده می‌شود", True
    elif act == "step":
        s["clock_step"] = turn(STEPS, s["clock_step"])
        return "prof", "✓", True
    elif act == "hours":
        s["names_hours"] = turn(HOURS, s["names_hours"])
        return "prof", "✓", True
    elif act == "font":
        s["font"] = turn(list(FONTS), s["font"])
        return "prof", "✓", True
    return "prot", "✓", True


def shop():
    return SHOP, kb([[btn("خرید سلف", "s:buy")], [btn("راهنما", "s:guide"), btn("پشتیبانی", "s:support")]])


def install(dp, db, owner):
    from aiogram import F
    from aiogram.types import InlineQueryResultArticle, InputTextMessageContent
    support = {}                 # uid -> ts: whose messages go to the owner now
    sent = []                    # (ts, uid) of the last 10 minutes
    private = F.chat.type == "private"

    def mine(ev):
        return ev.from_user and ev.from_user.id == owner

    def allowed(uid):
        now = time.time()
        sent[:] = [x for x in sent if now - x[0] < 600]
        if len(sent) >= SUPPORT_ALL or sum(x[1] == uid for x in sent) >= SUPPORT_PERSON:
            return False
        sent.append((now, uid))
        return True

    def person(u):
        return '<a href="tg://user?id=%d">%s</a>%s' % (u.id, esc(short(u.full_name, 60)), " · @" + u.username if u.username else "")

    async def to_owner(bot, u, title, message=None):
        """a card for the owner; an answer (reply) to it goes back to this person"""
        ids = [(await bot.send_message(owner, "%s\n👤 %s\n<i>برای جواب، روی این پیام ریپلای کن.</i>" % (title, person(u)), parse_mode="HTML")).message_id]
        if message is not None:
            ids.append((await message.copy_to(owner)).message_id)
        now = int(time.time())
        db.c.execute("delete from support where ts<?", (now - 30 * 86400,))
        db.c.executemany("insert or replace into support values(?,?,?)", [(i, u.id, now) for i in ids])
        db.c.commit()

    async def show(q, view):
        try:
            if q.inline_message_id:
                await q.bot.edit_message_text(view[0], inline_message_id=q.inline_message_id, reply_markup=view[1], parse_mode="HTML")
            elif q.message is not None:
                await q.message.edit_text(view[0], reply_markup=view[1], parse_mode="HTML")
        except Exception as e:                       # the same page again is not an error worth showing
            LOG.info("edit: %s", type(e).__name__)

    # ---- the panel for Saved Messages ----
    @dp.inline_query()
    async def on_inline(q):
        if not mine(q):
            return await q.answer([], cache_time=0, is_personal=True)
        tab = (q.query.split() or [""])[-1]
        text, k = view_of(tab, db.conf(), db)
        await q.answer([InlineQueryResultArticle(id="panel", title="پنل سلف", reply_markup=k, input_message_content=InputTextMessageContent(
            message_text=text, parse_mode="HTML"))], cache_time=0, is_personal=True)

    # ---- the bot's own chat: shop window ----
    @dp.message(private, F.reply_to_message, F.from_user.id == owner)
    async def on_answer(m):
        r = db.c.execute("select uid from support where mid=?", (m.reply_to_message.message_id,)).fetchone()
        if not r:
            return await m.answer("این پیام مشتری نیست؛ روی پیام خود مشتری ریپلای کن.")
        try:
            await m.copy_to(r[0])
        except Exception as e:
            LOG.info("answer: %s", type(e).__name__)
            return await m.answer("❌ نرسید؛ شاید ربات را بسته است.")
        await m.answer("✅ فرستاده شد.")

    @dp.message(private)
    async def on_message(m):
        uid = m.from_user.id
        if uid != owner and not (m.text or "").startswith("/") and time.time() - support.get(uid, 0) < SUPPORT_WAIT:
            if not allowed(uid):
                return await m.answer("پیام‌هایت زیاد شد؛ چند دقیقه بعد دوباره بنویس.")
            try:
                await to_owner(m.bot, m.from_user, "💬 <b>پیام پشتیبانی</b>", m)
            except Exception as e:
                LOG.warning("support: %s", type(e).__name__)
                return await m.answer("❌ پیام نرسید؛ کمی بعد دوباره بنویس.")
            return await m.answer("✅ به پشتیبانی رسید.")
        if uid == owner and m.text in ("پنل", "سلف", "panel"):
            return await m.answer("پنل در «ذخیره‌شده‌ها» باز می‌شود. همان‌جا بنویس: پنل")
        support.pop(uid, None)
        text, k = shop()
        await m.answer(text, reply_markup=k, parse_mode="HTML")

    @dp.callback_query(F.data.startswith("s:"))
    async def on_shop(q):
        what, uid = q.data[2:], q.from_user.id
        back = [btn("برگشت", "s:home")]
        support.pop(uid, None)
        if what == "buy":
            await show(q, (SHOP_BUY, kb([[btn("درخواست خرید", "s:order")], back])))
        elif what == "guide":
            await show(q, (SHOP_GUIDE, kb([back])))
        elif what == "support":
            if uid == owner:
                return await q.answer("پیام مشتری‌ها همین‌جا می‌آید. برای جواب، روی پیامشان ریپلای کن.", show_alert=True)
            for k in [k for k, t in support.items() if time.time() - t > SUPPORT_WAIT]:
                support.pop(k)
            support[uid] = time.time()
            await show(q, (SHOP_SUPPORT, kb([back])))
        elif what == "order":
            if uid == owner:
                return await q.answer("این دکمه برای مشتری است؛ درخواستش همین‌جا به تو می‌رسد.", show_alert=True)
            key = "order:%d" % uid
            if time.time() - db.at(key) < 3600 or not allowed(uid):
                return await q.answer("درخواستت قبلاً رسیده؛ منتظر جواب باش.", show_alert=True)
            try:
                await to_owner(q.bot, q.from_user, "🛒 <b>درخواست خرید سلف</b>")
            except Exception as e:
                LOG.warning("order: %s", type(e).__name__)
                return await q.answer("نرسید؛ کمی بعد دوباره بزن.", show_alert=True)
            db.set_at(key, time.time())
            support[uid] = time.time()
            await show(q, ("✅ درخواستت رسید. جواب همین‌جا می‌آید؛ اگر چیزی می‌خواهی اضافه کنی، بنویس.", kb([back])))
        else:
            await show(q, shop())
        await q.answer()

    # ---- buttons of the panel ----
    @dp.callback_query()
    async def on_cb(q):
        if not mine(q):
            return await q.answer("فقط صاحب سلف.", show_alert=True)
        if not q.inline_message_id:                   # a panel of an older version, still standing in the bot's chat
            await show(q, shop())
            return await q.answer("پنل حالا در «ذخیره‌شده‌ها» است. همان‌جا بنویس: پنل", show_alert=True)
        op, _, arg = (q.data or "").partition(":")
        if op == "h":
            return await q.answer(HELP.get(arg, ""), show_alert=True)
        if op == "noop":
            return await q.answer()
        db.set_val("wait", None)                      # any other button ends the waiting for a text
        note = None
        if op == "close":
            await show(q, ("پنل بسته شد. برای باز کردن بنویس: پنل", None))
        elif op == "t":
            await show(q, page(arg, db.conf(), db))
        elif op == "l":
            tab, _, at = arg.partition(":")
            if tab in ("kw", "skip", "silent"):
                await show(q, listing(tab, db.conf(), db, int(at or 0)))
        elif op == "a" and arg in ASK:
            db.set_val("wait", {"what": arg, "ts": time.time()})      # self.py takes the text from Saved Messages
            await show(q, ask(arg, db.conf(), db))
        elif op == "ap":
            tab, _, uid = arg.partition(":")
            name = dict(db.recent_people(50)).get(int(uid))
            if tab in ("skip", "silent") and name:
                db.add_person(tab, int(uid), name)
                note = "افزوده شد"
            await show(q, listing(tab, db.conf(), db, 0))
        elif op == "c" and arg in ("clearmem", "off"):
            t = "همهٔ پیام‌های نگه‌داشته‌شده پاک شود؟" if arg == "clearmem" else "همهٔ کارهای سلف خاموش شود؟"
            await show(q, (t, kb([[btn("نه", "t:prot"), btn("بله", "x:" + arg)]])))
        elif op in ("dk", "dskip", "dsilent"):
            await show(q, remove(db, op[1:], arg))
            note = "حذف شد"
        elif op == "x" and arg == "clearmem":
            note = "حافظه پاک شد: %d پیام" % db.forget()
            await show(q, page("prot", db.conf(), db))
        elif op == "x":
            res = []
            s = db.update(lambda s: res.append(change(s, arg)))
            tab, note, went = res[0]
            if not went:
                return await q.answer(note, show_alert=True)
            await show(q, page(tab, s, db))
        await q.answer(note)


async def run():
    from aiogram import Bot, Dispatcher
    tf = STATE / "bot.json"
    of = STATE / "owner.txt"
    if not tf.exists():
        LOG.error("no bot token (state/bot.json)")
        return 1
    for _ in range(60):
        if of.exists():
            break
        await asyncio.sleep(2)            # wait for self.py to log in and write the owner id
    if not of.exists():
        LOG.error("owner not known yet")
        return 1
    owner = int(of.read_text().strip())
    token = json.loads(tf.read_text())["token"]
    bot = Bot(token)
    dp = Dispatcher()
    db = Store(STATE / "self.db")
    install(dp, db, owner)
    db.set_val("bot", (await bot.get_me()).username)      # self.py opens the panel there when he writes «پنل»
    LOG.info("AFGHAN SELF control bot rev %d ready", REV)
    await dp.start_polling(bot, handle_signals=False)
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    sys.exit(asyncio.run(run()))
