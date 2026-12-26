"""AFGHAN SELF — control bot: the button panel. Runs beside self.py and shares state/self.db.
Answers ONLY the owner (state/owner.txt, written by self.py). Token in state/bot.json. Design: one tabbed table, every row a
section with its own options, ✓ = on. Usage: selfbot.py run"""
import asyncio
import html
import json
import logging
import os
import sys
import time

from self import FONTS, REV, STATE, SWITCHES, TELEGRAM, Store, fill_time, master, parse_kw, set_text, styled   # one source for settings and rules

LOG = logging.getLogger("selfbot")
WAIT = 600                       # a text is expected for 10 minutes after the button
KEEP_DAYS = [1, 3, 7]
MEDIA_MB = [10, 20, 50]
GAPS = [15, 30, 60, 120]
STEPS = [5, 10, 30]
HOURS = [1, 6, 24]
PICK = {"skip": 1, "silent": 2}  # the number Telegram sends back with the chosen people
ASK = {"away": ("sec", "متن تازهٔ منشی را بنویس. {نام} جای نام طرف می‌آید."),
       "kw": ("kw", "پاسخ را این‌طور بنویس:\nسلام = سلام، خوبی؟\n\nاگر کلمه هرجای جمله بود:\nهرجا سلام = سلام، خوبی؟\n\nبرای چند جواب نوبتی بین آن‌ها | بگذار."),
       "names": ("prof", "نام‌ها را با | جدا کن:\nاحمد | احمد جان"),
       "bio": ("prof", "متن بیو را بنویس، تا 70 حرف.\n{ساعت} و {تاریخ} خودشان پر می‌شوند.")}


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
        rows.append([btn("افزودن شخص", "p:" + tab)])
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


def install(dp, db, owner):
    from aiogram import F
    from aiogram.filters import CommandStart
    from aiogram.types import KeyboardButton, KeyboardButtonRequestUsers, ReplyKeyboardMarkup, ReplyKeyboardRemove
    wait = {}                    # what the next text of the owner is for: {"what", "ts"}

    def mine(ev):
        return ev.from_user and ev.from_user.id == owner

    async def show(q, view):
        try:
            await q.message.edit_text(view[0], reply_markup=view[1], parse_mode="HTML")
        except Exception as e:                       # the same page again is not an error worth showing
            LOG.info("edit: %s", type(e).__name__)

    @dp.message(CommandStart())
    @dp.message(F.text.in_({"پنل", "سلف", "panel"}))
    async def open_panel(m):
        if not mine(m):
            return await m.answer("این پنل فقط برای صاحب سلف است.")
        wait.clear()
        text, k = page("prot", db.conf(), db)
        await m.answer(text, reply_markup=k, parse_mode="HTML")

    @dp.message(F.users_shared)
    async def on_people(m):
        if not mine(m) or m.chat.id != owner:
            return
        tab = {v: k for k, v in PICK.items()}.get(m.users_shared.request_id)
        got = {str(u.user_id): " ".join(x for x in (u.first_name, u.last_name) if x)[:40] or "کاربر"
               for u in m.users_shared.users if u.user_id not in (owner, TELEGRAM)}
        if not tab or not got:
            return await m.answer("❌ کسی افزوده نشد.", reply_markup=ReplyKeyboardRemove())
        db.update(lambda s: s[tab].update(got))
        if tab == "skip":
            for uid in got:
                db.forget(int(uid))
        await m.answer("✅ %d نفر افزوده شد." % len(got), reply_markup=ReplyKeyboardRemove())
        text, k = listing(tab, db.conf(), db, 0)
        await m.answer(text, reply_markup=k, parse_mode="HTML")

    @dp.message(F.text == "لغو")
    async def on_cancel(m):
        if not mine(m) or m.chat.id != owner:
            return
        wait.clear()
        await m.answer("لغو شد.", reply_markup=ReplyKeyboardRemove())
        text, k = page("prot", db.conf(), db)
        await m.answer(text, reply_markup=k, parse_mode="HTML")

    @dp.message(F.text)
    async def on_text(m):
        if not mine(m) or m.chat.id != owner:
            return
        what = wait.get("what") if time.time() - wait.get("ts", 0) < WAIT else None
        if not what:
            return await m.answer("برای باز کردن پنل بنویس: پنل")
        if what == "kw":
            t = m.text.strip()
            kw = parse_kw(t if t.startswith("پاسخ ") else "پاسخ " + t)
            err = "" if kw else "درست نیست. نمونه:\nسلام = سلام، خوبی؟"
            if kw:
                db.kw_add(kw[0], kw[1], "text", kw[2], "")
        else:
            got = []
            db.update(lambda s: got.append(set_text(s, what, m.text)))
            err = got[0]
        if err:
            return await m.answer("❌ " + err, reply_markup=kb([[btn("لغو", "t:" + ("sec" if what == "kw" else ASK[what][0]))]]))
        wait.clear()
        s = db.conf()
        text, k = listing("kw", s, db, 0) if what == "kw" else page(ASK[what][0], s, db)
        await m.answer("✅ ذخیره شد.\n\n" + text, reply_markup=k, parse_mode="HTML")

    @dp.callback_query()
    async def on_cb(q):
        if not mine(q):
            return await q.answer("فقط صاحب سلف.", show_alert=True)
        op, _, arg = (q.data or "").partition(":")
        if op == "h":
            return await q.answer(HELP.get(arg, ""), show_alert=True)
        if op == "noop" or q.message is None:
            return await q.answer()
        wait.clear()                                  # any other button ends the waiting for a text
        note = None
        if op == "close":
            try:
                await q.message.delete()
            except Exception:
                pass
            return await q.answer("بسته شد")
        if op == "t":
            await show(q, page(arg, db.conf(), db))
        elif op == "l":
            tab, _, at = arg.partition(":")
            if tab in ("kw", "skip", "silent"):
                await show(q, listing(tab, db.conf(), db, int(at or 0)))
        elif op == "a" and arg in ASK:
            wait.update(what=arg, ts=time.time())
            await show(q, (esc(ASK[arg][1]), kb([[btn("لغو", "l:kw:0" if arg == "kw" else "t:" + ASK[arg][0])]])))
        elif op == "p" and arg in PICK:
            pick = KeyboardButtonRequestUsers(request_id=PICK[arg], user_is_bot=False, max_quantity=10, request_name=True)
            await q.message.answer("دکمهٔ «انتخاب شخص» را در پایین صفحه بزن و تا 10 نفر را انتخاب کن.", reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="انتخاب شخص", request_users=pick)], [KeyboardButton(text="لغو")]],
                resize_keyboard=True, one_time_keyboard=True))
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
