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

from self import FONTS, FORMATS, REV, STATE, SWITCHES, Store, fill_time, master, styled   # one source for settings and rules

LOG = logging.getLogger("selfbot")
SUPPORT_WAIT = 1800              # after «support», the next messages of 30 minutes go to the owner
SUPPORT_PERSON, SUPPORT_ALL = 5, 60        # messages in 10 minutes
KEEP_DAYS = [1, 3, 7]
MEDIA_MB = [10, 20, 50]
GAPS = [15, 30, 60, 120]
STEPS = [5, 10, 30]
HOURS = [1, 6, 24]
PEOPLE = "شخص را از دکمه‌ها انتخاب کن.\nاگر نیست: @username او را بنویس، مخاطبش را بفرست، یا یک پیامش را اینجا فوروارد کن."
ASK = {"away": "متن تازهٔ منشی را همین‌جا بنویس. {نام} جای نام طرف می‌آید.",
       "kw": "پاسخ را همین‌جا این‌طور بنویس:\nسلام = سلام، خوبی؟\n\nاگر کلمه هرجای جمله بود:\nهرجا سلام = سلام، خوبی؟\n\nبرای چند جواب نوبتی، بین آن‌ها | بگذار.",
       "names": "نام‌ها را همین‌جا بنویس و با | جدا کن:\nاحمد | احمد جان",
       "bio": "متن بیو را همین‌جا بنویس، تا 70 حرف.\n{ساعت} و {تاریخ} خودشان پر می‌شوند.",
       "short": "میان‌بر را همین‌جا این‌طور بنویس:\nادرس = کابل، شهر نو، کوچهٔ 4\n\nبعد در هر چت فقط بنویس: ادرس",
       "sign": "امضایت را همین‌جا بنویس، تا 100 حرف.",
       "skip": PEOPLE, "silent": PEOPLE}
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


# section -> (title, its switch, explanation)
SECTIONS = {
    "del": ("ضد حذف", "del", "پیام پیوی که طرف پاک کند، با نام و زمان در «ذخیره‌شده‌ها» می‌ماند. عکس و ویدیو تا حجمی که انتخاب کنی. پیام زمان‌دار و چت محافظت‌شده ذخیره نمی‌شود."),
    "edit": ("ضد ویرایش", "edit", "اگر کسی پیام پیوی‌اش را ویرایش کند، متن قبلی و تازه نگه داشته می‌شود."),
    "away": ("منشی", "away", "وقتی نیستی، هر کس در پیوی پیام بدهد یک بار جواب خودکار می‌گیرد. با خاموش کردن، نام کسانی که پیام دادند می‌آید."),
    "kw": ("پاسخ کلمه‌ای", "kw_on", "وقتی کسی در پیوی کلمه‌ای را که تعیین کردی بنویسد، جواب آماده می‌گیرد."),
    "clock": ("ساعت در نام", "clock", "ساعت را پشت نام خانوادگی‌ات نشان می‌دهد. با خاموش کردن، نام خودت برمی‌گردد. کمتر از 5 دقیقه نیست تا حسابت محدود نشود."),
    "names": ("نام چرخشی", "names_on", "نام کوچکت نوبتی بین نام‌هایی که نوشتی عوض می‌شود. با خاموش کردن، نام خودت برمی‌گردد."),
    "bio": ("بیو", "bio_on", "بیوی تو با این متن پر می‌شود. با خاموش کردن، بیوی خودت برمی‌گردد."),
    "short": ("میان‌بر", None, "در هر چت کلمهٔ کوتاه را بنویس؛ همان پیام به متن کامل تبدیل می‌شود."),
    "fmt": ("قالب متن", "fmt_on", "پیام‌هایی که خودت می‌نویسی با این قالب نشان داده می‌شود. تلگرام کنارشان «ویرایش‌شده» می‌نویسد. پیام به ربات‌ها و پیام لینک‌دار عوض نمی‌شود."),
    "sign": ("امضا", "sign_on", "زیر پیام‌هایی که خودت می‌نویسی اضافه می‌شود. تلگرام کنارشان «ویرایش‌شده» می‌نویسد."),
    "skip": ("استثنا", None, "افراد معاف: پیامشان نگه داشته نمی‌شود و منشی نمی‌گیرند."),
    "silent": ("سکوت", None, "پیام تازهٔ این افراد فقط از پیش تو پاک می‌شود؛ طرف خبر نمی‌شود."),
    "mem": ("حافظه", None, "پیام‌های پیوی چند روز اینجا می‌مانند تا اگر پاک شدند نشانت داده شوند؛ بعد خودشان پاک می‌شوند."),
}
GUIDE = {
    "prot": ("محافظت", "<code>ضد حذف روشن</code>\n<code>ضد حذف خاموش</code>\n<code>ضد ویرایش روشن</code>\n<code>ضد ویرایش خاموش</code>\n<code>پاک کردن حافظه</code>"),
    "away": ("منشی", "<code>منشی روشن</code>\n<code>منشی خاموش</code>\n<code>متن منشی = نوشتهٔ تو با {نام}</code>"),
    "kw": ("پاسخ کلمه‌ای", "<code>پاسخ سلام = سلام، خوبی؟</code>\n<code>پاسخ هرجا قیمت = برایت می‌نویسم</code>\n<code>حذف پاسخ سلام</code>\n"
                          "<code>پاسخ‌ها روشن</code>\n<code>پاسخ‌ها خاموش</code>"),
    "prof": ("پروفایل", "<code>ساعت روشن</code>\n<code>ساعت خاموش</code>\n<code>نام‌ها = احمد | احمد جان</code>\n<code>نام چرخشی روشن</code>\n<code>نام چرخشی خاموش</code>\n"
                        "<code>بیو = متن {ساعت} {تاریخ}</code>\n<code>بیو روشن</code>\n<code>بیو خاموش</code>"),
    "people": ("افراد", "<code>استثنا @username</code>\n<code>حذف استثنا @username</code>\n<code>سکوت @username</code>\n<code>حذف سکوت @username</code>"),
    "save": ("روی پیام دیگران", "روی یک پیام ریپلای کن و بنویس:\n\n<code>ذخیره</code>\nپیام به «ذخیره‌شده‌ها» می‌آید؛ در گروپ هم بی «سلف» کار می‌کند.\n\n<code>ترجمه</code>\n<code>ترجمه آلمانی</code>\n"
             "نوشته‌ات به ترجمه تبدیل می‌شود و همه در آن چت می‌بینند. زبان‌ها: دری، پشتو، انگلیسی، آلمانی، ترکی، عربی، روسی، اردو، فرانسوی.\n\n<code>اطلاعات</code>\nعدد و یوزرنیم شخص به «ذخیره‌شده‌ها» می‌آید."),
    "mine": ("پیام‌های خودم", "<code>حذف 10</code>\n10 پیام آخر خودت در آن چت برای هر دو طرف پاک می‌شود، تا 100.\n\n<code>زمان‌دار 30 دقیقه سلام</code>\nمتن بعداً در همان چت فرستاده می‌شود.\n\n"
             "<code>یادآوری 2 ساعت زنگ بزن</code>\nدر «ذخیره‌شده‌ها» یادت می‌آورد. دقیقه، ساعت و روز می‌شود.\n\n<code>میان‌بر ادرس = کابل، شهر نو</code>\n<code>حذف میان‌بر ادرس</code>\n\n"
             "<code>قالب روشن</code>\n<code>امضا = متن تو</code>\n<code>امضا روشن</code>"),
    "self": ("سلف", "<code>پنل</code>\n<code>راهنما</code>\n<code>سلف روشن</code>\n<code>سلف خاموش</code>"),
}
RED, GREEN, BLUE = "danger", "success", "primary"


def esc(x):
    return html.escape(str(x), quote=False)


def btn(text, data, style=None):
    from aiogram.types import InlineKeyboardButton
    return InlineKeyboardButton(text=text, callback_data=data, **({"style": style} if style else {}))


def kb(rows):
    from aiogram.types import InlineKeyboardMarkup
    return InlineKeyboardMarkup(inline_keyboard=rows)


def is_on(s):
    return any(s[k] for k in SWITCHES)


def short(t, n=300):
    return t if len(t) <= n else t[:n].rstrip() + "…"


def home(s, db):
    def b(sec):
        title, key, _ = SECTIONS[sec]
        n = " (%d)" % len(s[sec]) if sec in ("skip", "silent") and s[sec] else ""
        return btn(title + n + (" ✓" if key and s[key] else ""), "v:" + sec)
    on = is_on(s)
    return "<b>سلف افغان</b>\nیکی از بخش‌ها را انتخاب کن. بخش‌های روشن ✓ دارند.", kb([
        [btn("سلف: " + ("روشن" if on else "خاموش"), "noop", BLUE), btn("%d پیام" % db.count(), "v:mem", BLUE), btn("%d پاسخ" % len(db.kw_all()), "l:kw:0", BLUE)],
        [b("del"), b("edit")],
        [b("away")],
        [b("kw")],
        [b("clock"), b("names")],
        [b("bio")],
        [b("short")],
        [b("fmt"), b("sign")],
        [b("skip"), b("silent")],
        [b("mem")],
        [btn("راهنمای دستورها", "g:", BLUE)],
        [btn("خاموش کردن سلف", "c:off", RED) if on else btn("روشن کردن سلف", "x:on", GREEN)],
        [btn("بستن", "close", RED)]])


def guide(which=""):
    if which in GUIDE:
        title, text = GUIDE[which]
        return "<b>راهنمای %s</b>\n%s\n\n%s" % (title, "در پیوی همین‌طور بنویس. در گروپ اول آن «سلف» بگذار، مثل: سلف حذف 10" if which in ("save", "mine") else "این‌ها را در «ذخیره‌شده‌ها» بنویس:", text), kb([[btn("بازگشت", "g:", BLUE)]])
    b = lambda k: btn(GUIDE[k][0], "g:" + k)
    return "<b>راهنمای دستورها</b>\nبخش مورد نظرت را انتخاب کن:", kb([
        [b("prot"), b("away")], [b("kw")], [b("prof"), b("people")], [b("mine"), b("save")], [b("self")], [btn("بازگشت", "v:home", BLUE)]])


def section(sec, s, db, now=None):
    """one part of the self: what it is, on or off, and its own settings"""
    title, key, about = SECTIONS[sec]
    rows, more = [], ""
    if key:
        rows.append([btn("خاموش کردن", "x:" + sec, RED) if s[key] else btn("روشن کردن", "x:" + sec, GREEN)])
    if sec == "del":
        rows += [[btn("نگهداری: %d روز" % s["keep_days"], "x:keepdays"), btn("رسانه: تا %d MB" % s["media_mb"], "x:mediamb")]]
    elif sec == "mem":
        more = "\n<b>در حافظه:</b> %d پیام" % db.count()
        rows += [[btn("نگهداری: %d روز" % s["keep_days"], "x:keepdays:mem")], [btn("پاک کردن حافظه", "c:clearmem", RED)]]
    elif sec == "away":
        more = "\n<b>متن:</b> " + esc(short(s["away_text"]))
        rows += [[btn("ویرایش متن", "a:away", BLUE)],
                 [btn("هر نفر: %d دقیقه" % s["away_gap"], "x:gap"), btn("در حال نوشتن: " + ("روشن" if s["typing"] else "خاموش"), "x:typing")]]
    elif sec == "kw":
        more = "\n<b>پاسخ‌ها:</b> %d" % len(db.kw_all())
        rows += [[btn("افزودن پاسخ", "a:kw", BLUE), btn("فهرست پاسخ‌ها", "l:kw:0", BLUE)]]
    elif sec == "clock":
        rows += [[btn("هر %d دقیقه" % s["clock_step"], "x:step"), btn("فونت: " + styled("12:45", s["font"]), "x:font")]]
    elif sec == "names":
        more = "\n<b>نام‌ها:</b> " + (esc(short(" | ".join(s["names"]))) or "—")
        rows += [[btn("ویرایش نام‌ها", "a:names", BLUE)], [btn("هر نام: %d ساعت" % s["names_hours"], "x:hours")]]
    elif sec == "bio":
        more = "\n<b>متن:</b> " + (esc(fill_time(s["bio"], s["font"], now or time.time())) or "—")
        rows += [[btn("ویرایش بیو", "a:bio", BLUE)], [btn("فونت: " + styled("12:45", s["font"]), "x:font:bio")]]
    elif sec == "fmt":
        rows += [[btn("قالب: " + FORMATS.get(s["fmt"], FORMATS["bold"])[0], "x:fmtstyle"), btn("کجا: " + ("پیوی" if s["own_scope"] == "pv" else "همه‌جا"), "x:scope:fmt")]]
    elif sec == "sign":
        more = "\n<b>متن:</b> " + (esc(s["sign"]) or "—")
        rows += [[btn("ویرایش امضا", "a:sign", BLUE)], [btn("کجا: " + ("پیوی" if s["own_scope"] == "pv" else "همه‌جا"), "x:scope:sign")]]
    rows.append([btn("بازگشت", "v:home", BLUE)])
    state = "\n<b>وضعیت:</b> %s" % ("فعال" if s[key] else "غیرفعال") if key else ""
    return "<b>• %s</b>\n%s%s\n\n<blockquote>%s</blockquote>" % (title, state, more, about), kb(rows)


def listing(tab, s, db, at):
    """a list with a delete button on each row, 8 per page"""
    title, _, about = SECTIONS[tab]
    if tab == "kw":
        items = [("dk:%d:%d" % (r["id"], at), r["key"] + (" (هرجا)" if r["mode"] == "any" else "")) for r in db.kw_all()]
    elif tab == "short":
        items = [("dshort:%d:%d" % (r["id"], at), r["key"]) for r in db.short_all()]
    else:
        items = [("d%s:%s:%d" % (tab, uid, at), n) for uid, n in s[tab].items()]
    pages = max(1, (len(items) + 7) // 8)
    at = min(max(0, at), pages - 1)
    rows = [[btn(short(n, 30), "noop"), btn("حذف", d, RED)] for d, n in items[at * 8:at * 8 + 8]]
    if pages > 1:
        rows.append([btn("قبلی", "l:%s:%d" % (tab, (at - 1) % pages)), btn("%d از %d" % (at + 1, pages), "noop"),
                     btn("بعدی", "l:%s:%d" % (tab, (at + 1) % pages))])
    rows.append([btn({"kw": "افزودن پاسخ", "short": "افزودن میان‌بر"}.get(tab, "افزودن شخص"), "a:" + tab, GREEN)])
    rows.append([btn("بازگشت", "v:kw" if tab == "kw" else "v:home", BLUE)])
    return "<b>• %s</b>\n\n<b>تعداد:</b> %d\n\n<blockquote>%s</blockquote>" % (title, len(items), about), kb(rows)


def remove(db, tab, arg):
    x, _, at = arg.partition(":")
    if tab == "k":
        tab = "kw"
        for r in db.kw_all():
            if str(r["id"]) == x:
                db.kw_del(r["key"])
    elif tab == "short":
        for r in db.short_all():
            if str(r["id"]) == x:
                db.short_del(r["key"])
    else:
        db.update(lambda s: s[tab].pop(x, None))
    return listing(tab, db.conf(), db, int(at or 0))


def view_of(what, s, db):
    if what == "kwlist":
        return listing("kw", s, db, 0)
    if what in ("skip", "silent", "short"):
        return listing(what, s, db, 0)
    if what == "help":
        return guide()
    return section(what, s, db) if what in SECTIONS else home(s, db)


def ask(what, s, db):
    """the question for a text; for people also the last writers as buttons"""
    rows = []
    if what in ("skip", "silent"):
        rows = [[btn(short(n, 30), "ap:%s:%d" % (what, uid))] for uid, n in db.recent_people() if str(uid) not in s[what]]
    return "<b>• %s</b>\n\n%s" % (SECTIONS[what][0], esc(ASK[what])), kb(rows + [[btn("لغو", "v:" + what, RED)]])


def turn(options, v):
    return options[(options.index(v) + 1) % len(options)] if v in options else options[0]


def change(s, act):
    """one press on a value button; returns (section, note, went through?)"""
    act, _, where = act.partition(":")
    if act in SECTIONS and SECTIONS[act][1]:
        key = SECTIONS[act][1]
        if act in ("names", "bio", "sign") and not s[key] and not s[act]:
            return act, "اول با دکمهٔ «ویرایش» متنش را بنویس.", False
        s[key] ^= 1
        note = "%s %s شد" % (SECTIONS[act][0], "روشن" if s[key] else "خاموش")
        return act, note + ("؛ تا یک دقیقهٔ دیگر در پروفایل دیده می‌شود" if act in ("clock", "names", "bio") else ""), True
    if act == "off":
        master(s, False)
        return "home", "همه خاموش شد", True
    if act == "on":
        master(s, True)
        return "home", "سلف روشن شد", True
    if act == "typing":
        s["typing"] ^= 1
        return "away", "✓", True
    if act == "scope":
        s["own_scope"] = "all" if s["own_scope"] == "pv" else "pv"
        return where if where in SECTIONS else "fmt", "✓", True
    for name, key, options, sec in (("fmtstyle", "fmt", list(FORMATS), "fmt"), ("keepdays", "keep_days", KEEP_DAYS, "del"), ("mediamb", "media_mb", MEDIA_MB, "del"), ("gap", "away_gap", GAPS, "away"),
                                    ("step", "clock_step", STEPS, "clock"), ("hours", "names_hours", HOURS, "names"), ("font", "font", list(FONTS), "clock")):
        if act == name:
            s[key] = turn(options, s[key])
            return where if where in SECTIONS else sec, "✓", True
    return "home", "✓", True


def shop():
    return SHOP, kb([[btn("خرید سلف", "s:buy", GREEN)], [btn("راهنما", "s:guide"), btn("پشتیبانی", "s:support")]])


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
        async def note(mid):
            now = int(time.time())
            db.c.execute("delete from support where ts<?", (now - 30 * 86400,))
            db.c.execute("insert or replace into support values(?,?,?)", (mid, u.id, now))
            db.c.commit()
        await note((await bot.send_message(owner, "%s\n👤 %s\n<i>برای جواب، روی این پیام ریپلای کن.</i>" % (title, person(u)), parse_mode="HTML")).message_id)
        if message is not None:
            await note((await message.copy_to(owner)).message_id)

    def in_talk(uid):
        """asked for support just now, or a talk of the last 7 days goes on"""
        last = db.c.execute("select max(ts) from support where uid=?", (uid,)).fetchone()[0] or 0
        return time.time() - support.get(uid, 0) < SUPPORT_WAIT or time.time() - last < 7 * 86400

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
        if uid != owner and not (m.text or "").startswith("/") and in_talk(uid):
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
        back = [btn("بازگشت", "s:home", BLUE)]
        support.pop(uid, None)
        if what == "buy":
            await show(q, (SHOP_BUY, kb([[btn("درخواست خرید", "s:order", GREEN)], back])))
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
        if op == "noop":
            return await q.answer()
        db.set_val("wait", None)                      # any other button ends the waiting for a text
        note = None
        if op == "close":
            await show(q, ("پنل بسته شد. برای باز کردن بنویس: پنل", None))
        elif op == "v":
            await show(q, view_of(arg, db.conf(), db))
        elif op == "g":
            await show(q, guide(arg))
        elif op == "l":
            tab, _, at = arg.partition(":")
            if tab in ("kw", "skip", "silent", "short"):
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
            await show(q, (t, kb([[btn("بله", "x:" + arg, RED), btn("نه", "v:mem" if arg == "clearmem" else "v:home", BLUE)]])))
        elif op in ("dk", "dskip", "dsilent", "dshort"):
            await show(q, remove(db, op[1:], arg))
            note = "حذف شد"
        elif op == "x" and arg == "clearmem":
            note = "حافظه پاک شد: %d پیام" % db.forget()
            await show(q, section("mem", db.conf(), db))
        elif op == "x":
            res = []
            s = db.update(lambda s: res.append(change(s, arg)))
            tab, note, went = res[0]
            if not went:
                return await q.answer(note, show_alert=True)
            await show(q, view_of(tab, s, db))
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
