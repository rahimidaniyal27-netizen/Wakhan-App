"""AFGHAN SELF — control bot: the button panel. Runs beside self.py and shares state/self.db.
Answers ONLY the owner (state/owner.txt, written by self.py). Token in state/bot.json. Design: one tabbed table, every row a
section with its own options, green = on. Usage: selfbot.py run"""
import asyncio
import html
import json
import logging
import os
import sqlite3
import sys
import time
from pathlib import Path

REV = 2
HOME = Path(os.environ.get("SELF_HOME") or Path(__file__).resolve().parent)
STATE = HOME / "state"
LOG = logging.getLogger("selfbot")
TTL = 300
AWAY_DEFAULT = "سلام {نام} جان 🌙\nارشاد فعلاً در دسترس نیست؛ پیامت رسید و وقتی برگشت جواب می‌دهد."
DEFAULTS = {"del": 1, "edit": 1, "skip": {}, "keep_days": 3, "media_mb": 10, "silent": {},
            "away": 0, "away_text": AWAY_DEFAULT, "away_gap": 30, "typing": 1, "kw_on": 1, "kw_scope": "pv"}
KEEP_DAYS = [1, 3, 7]
MEDIA_MB = [10, 20, 50]
GAPS = [15, 30, 60, 120]


def esc(x):
    return html.escape(str(x), quote=False)


class DB:
    def __init__(self):
        self.c = sqlite3.connect(str(STATE / "self.db"), timeout=30)
        self.c.row_factory = sqlite3.Row
        self.c.execute("pragma journal_mode=WAL")
        self.c.execute("pragma busy_timeout=30000")
        self.c.executescript("create table if not exists conf(k text primary key, v text);"
                             "create table if not exists kw(id integer primary key autoincrement, key text unique, mode text, kind text, body text, file text, ts integer);"
                             "create table if not exists msgs(msg_id integer primary key);")
        self.c.commit()

    def conf(self):
        r = self.c.execute("select v from conf where k='s'").fetchone()
        return {**DEFAULTS, **(json.loads(r[0]) if r else {})}

    def set(self, d):
        self.c.execute("insert or replace into conf values('s',?)", (json.dumps(d, ensure_ascii=False),))
        self.c.commit()

    def msgs(self):
        try:
            return self.c.execute("select count(*) from msgs").fetchone()[0]
        except Exception:
            return 0

    def kw_count(self):
        return self.c.execute("select count(*) from kw").fetchone()[0]


HELP = {
    "del": "پیام پیوی که طرف پاک کند، با نام و زمان در «ذخیره‌شده‌ها» می‌ماند.",
    "edit": "اگر کسی پیام پیوی‌اش را ویرایش کند، متن قبلی و تازه نگه داشته می‌شود.",
    "keepdays": "پیام‌های نگه‌داشته‌شده چند روز بمانند، بعد خودشان پاک می‌شوند.",
    "mediamb": "بزرگ‌ترین حجم عکس و ویدیوی ذخیره‌شونده. بزرگ‌تر از این فقط متنش می‌ماند.",
    "skip": "افراد معاف. پیام این‌ها نه نگه داشته می‌شود نه منشی می‌گیرند.\nدر «ذخیره‌شده‌ها» بنویس: استثنا @username",
    "mem": "همهٔ پیام‌های نگه‌داشته‌شده را همین حالا پاک می‌کند.",
    "away": "وقتی روشن باشد، هر کس در پیوی پیام بدهد یک بار جواب خودکار می‌گیرد.",
    "gap": "هر نفر هر چند دقیقه فقط یک بار جواب منشی بگیرد.",
    "typing": "قبل از جواب منشی، چند لحظه «در حال نوشتن…» نشان داده می‌شود تا طبیعی باشد.",
    "text": "متن منشی را عوض کن. در «ذخیره‌شده‌ها» بنویس:\nمتن منشی = نوشتهٔ تو با {نام}",
    "kw": "پاسخ کلمه‌ای. در «ذخیره‌شده‌ها» بنویس:\nپاسخ سلام = سلام، خوبی؟\nحذف با: حذف پاسخ سلام",
    "off": "ضد حذف، ضد ویرایش و منشی را با هم خاموش می‌کند. برای قطع کامل: تنظیمات تلگرام ← دستگاه‌ها.",
}


def btn(text, data):
    from aiogram.types import InlineKeyboardButton
    return InlineKeyboardButton(text=text, callback_data=data)


def kb(rows):
    from aiogram.types import InlineKeyboardMarkup
    return InlineKeyboardMarkup(inline_keyboard=rows)


def tabs(active):
    names = [("prot", "محافظت"), ("sec", "منشی"), ("soon", "پروفایل (به‌زودی)")]
    return [btn(("● " if k == active else "") + fa, "t:" + k) for k, fa in names]


def home_text(s, db):
    act = "روشن" if (s["del"] or s["edit"] or s["away"]) else "خاموش"
    return "<b>سلف افغان</b> · %s\nدر حافظه %d پیام · %d پاسخ کلمه‌ای · استثنا %d نفر" % (act, db.msgs(), db.kw_count(), len(s["skip"]))


def page(tab, s, db):
    rows = [tabs(tab)]
    if tab == "sec":
        rows += [
            [btn("خاموش" if not s["away"] else "روشن ✓", "x:away"), btn("روشن/خاموش", "h:away"), btn("منشی", "h:away")],
            [btn("%d دقیقه" % s["away_gap"], "x:gap"), btn("فاصله", "h:gap"), btn("هر نفر", "h:gap")],
            [btn("روشن ✓" if s["typing"] else "خاموش", "x:typing"), btn("نوشتن…", "h:typing"), btn("تایپینگ", "h:typing")],
            [btn("ویرایش", "h:text"), btn("متن منشی", "h:text")],
            [btn("افزودن", "h:kw"), btn("پاسخ کلمه‌ای", "h:kw")],
        ]
    elif tab == "soon":
        rows += [[btn("ساعت در اسم، نام چرخشی، بیو، فونت — در مرحلهٔ بعد اضافه می‌شود", "noop")]]
    else:  # protection
        rows += [
            [btn("روشن ✓" if s["del"] else "خاموش", "x:del"), btn("روشن/خاموش", "h:del"), btn("ضد حذف", "h:del")],
            [btn("روشن ✓" if s["edit"] else "خاموش", "x:edit"), btn("روشن/خاموش", "h:edit"), btn("ضد ویرایش", "h:edit")],
            [btn("%d روز" % s["keep_days"], "x:keepdays"), btn("نگهداری", "h:keepdays"), btn("مدت", "h:keepdays")],
            [btn("تا %d MB" % s["media_mb"], "x:mediamb"), btn("رسانه", "h:mediamb"), btn("حجم", "h:mediamb")],
            [btn("%d نفر" % len(s["skip"]), "h:skip"), btn("استثنا", "h:skip")],
            [btn("پاک کردن", "x:clearmem"), btn("حافظه", "h:mem")],
        ]
    rows.append([btn("بستن", "close"), btn("خاموش کردن سلف", "x:off")])
    return home_text(s, db) + "\n\n" + {"prot": "محافظت پیوی", "sec": "منشی و پاسخ خودکار", "soon": "پروفایل"}[tab], kb(rows)


def install(dp, db, owner):
    from aiogram import F
    from aiogram.filters import CommandStart

    def mine(ev):
        return ev.from_user and ev.from_user.id == owner

    @dp.message(CommandStart())
    @dp.message(F.text.in_({"پنل", "سلف", "panel"}))
    async def open_panel(m):
        if not mine(m):
            return await m.answer("این پنل فقط برای صاحب سلف است.")
        text, k = page("prot", db.conf(), db)
        await m.answer(text, reply_markup=k, parse_mode="HTML")

    @dp.callback_query()
    async def on_cb(q):
        if not mine(q):
            return await q.answer("فقط صاحب سلف.", show_alert=True)
        data = q.data or ""
        s = db.conf()
        if data == "noop":
            return await q.answer()
        if data == "close":
            try:
                await q.message.delete()
            except Exception:
                pass
            return await q.answer("بسته شد")
        if data.startswith("h:"):
            return await q.answer(HELP.get(data[2:], ""), show_alert=True)
        if data.startswith("t:"):
            tab = data[2:]
            text, k = page(tab, s, db)
            try:
                await q.message.edit_text(text, reply_markup=k, parse_mode="HTML")
            except Exception:
                pass
            return await q.answer()
        if data.startswith("x:"):
            act = data[2:]
            tab = "sec" if act in ("away", "gap", "typing") else "prot"
            msg = "✓"
            if act == "del":
                s["del"] ^= 1
            elif act == "edit":
                s["edit"] ^= 1
            elif act == "away":
                s["away"] ^= 1
                msg = "منشی روشن شد" if s["away"] else "منشی خاموش شد"
            elif act == "typing":
                s["typing"] ^= 1
            elif act == "keepdays":
                s["keep_days"] = KEEP_DAYS[(KEEP_DAYS.index(s["keep_days"]) + 1) % len(KEEP_DAYS)] if s["keep_days"] in KEEP_DAYS else 3
            elif act == "mediamb":
                s["media_mb"] = MEDIA_MB[(MEDIA_MB.index(s["media_mb"]) + 1) % len(MEDIA_MB)] if s["media_mb"] in MEDIA_MB else 10
            elif act == "gap":
                s["away_gap"] = GAPS[(GAPS.index(s["away_gap"]) + 1) % len(GAPS)] if s["away_gap"] in GAPS else 30
            elif act == "clearmem":
                db.c.execute("delete from msgs")
                db.c.commit()
                msg = "حافظه پاک شد"
            elif act == "off":
                s["del"] = s["edit"] = s["away"] = 0
                msg = "همه خاموش شد"
            db.set(s)
            text, k = page(tab, s, db)
            try:
                await q.message.edit_text(text, reply_markup=k, parse_mode="HTML")
            except Exception:
                pass
            return await q.answer(msg)
        await q.answer()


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
    install(dp, DB(), owner)
    LOG.info("AFGHAN SELF control bot rev %d ready", REV)
    await dp.start_polling(bot, handle_signals=False)
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    sys.exit(asyncio.run(run()))
