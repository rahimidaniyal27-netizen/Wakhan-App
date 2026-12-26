"""AFGHAN SELF: the further functions, mixed into the class Self of self.py. Rules that hold here too: nothing goes to many
people, everything automatic has a limit, private chats only touch his own side, protected content is never copied."""
import ast
import asyncio
import datetime
import html
import logging
import operator
import re
import time

LOG = logging.getLogger("self")
DEFAULTS = {"lock_on": 0, "locks": ["link"], "lock_who": "new",
            "hello_on": 0, "hello_text": "سلام {نام} جان 🌙\nپیامت رسید؛ به زودی جواب می‌دهم.",
            "react_on": 0, "react": {}, "react_emoji": "❤",
            "read_on": 0, "act_on": 0, "act": "typing",
            "night_on": 0, "night": "23-7",
            "ment_on": 0, "words_on": 0, "words": [],
            "autotr": {}, "autotr_on": 0, "report_on": 0, "login_on": 0,
            "p_icons": 1, "p_color": 1}
# word of the written switch -> setting
SWITCH = {"قفل پیوی": "lock_on", "پیام اول": "hello_on", "واکنش خودکار": "react_on", "تیک خودکار": "read_on", "اکشن": "act_on", "منشی شب": "night_on",
          "خبر منشن": "ment_on", "کلمه یاب": "words_on", "ترجمه خودکار": "autotr_on", "گزارش روزانه": "report_on", "نگهبان ورود": "login_on"}
LOCKS = {"link": "لینک", "forward": "فوروارد", "sticker": "استیکر", "gif": "گیف", "photo": "عکس", "video": "ویدیو", "voice": "ویس", "video_note": "ویدیو مسیج",
         "audio": "آهنگ", "document": "فایل"}
EMOJIS = ["❤", "👍", "🔥", "😍", "👏", "🎉", "🙏", "😁"]
ACTIONS = {"typing": "نوشتن", "record-audio": "ضبط ویس", "record-video": "ضبط ویدیو", "record-round": "ویدیو مسیج", "sticker": "انتخاب استیکر", "game": "بازی"}
NIGHTS = ["22-6", "23-7", "0-8", "1-9"]
LANGS = {"دری": "fa", "پشتو": "ps", "انگلیسی": "en", "آلمانی": "de", "المانی": "de", "ترکی": "tr", "عربی": "ar", "روسی": "ru", "اردو": "ur", "فرانسوی": "fr"}
LANG_NAME = {v: k for k, v in reversed(list(LANGS.items()))}
CLOUD_RX = re.compile(r"^ابری (\S{2,30})$")
CLOUD_DEL_RX = re.compile(r"^حذف ابری (\S{2,30})$")
TYPE_RX = re.compile(r"^تایپ (\S[\s\S]{1,59})$")
CALC_RX = re.compile(r"^حساب ([\d\s.+\-*/%()^×÷]{1,80})$")
FONT_RX = re.compile(r"^فونت (?:(\d) )?([\x20-\x7e]{1,200})$")
AUTOTR_RX = re.compile(r"^ترجمه خودکار (\S+)$")
DICE = {"تاس": "🎲", "دارت": "🎯", "بسکتبال": "🏀", "فوتبال": "⚽", "بولینگ": "🎳", "شانس": "🎰"}
FILMS = {"قلب": ["🤍", "🩷", "❤️", "❤️‍🔥", "💖", "❤️"], "ماه": ["🌑", "🌒", "🌓", "🌔", "🌕", "🌕✨"], "بارگیری": ["▱▱▱▱▱ 0%", "▰▱▱▱▱ 20%", "▰▰▱▱▱ 40%", "▰▰▰▱▱ 60%", "▰▰▰▰▱ 80%", "▰▰▰▰▰ 100% ✅"]}
WORDS = ("تاریخ", "پینگ", "گزارش")
PLAIN = ("آمار", *DICE, *FILMS)          # everyday words: a command only with «سلف» in front, in Saved Messages too
RX = (CLOUD_RX, CLOUD_DEL_RX, TYPE_RX, CALC_RX, FONT_RX, AUTOTR_RX)
MONTHS = ("حمل", "ثور", "جوزا", "سرطان", "اسد", "سنبله", "میزان", "عقرب", "قوس", "جدی", "دلو", "حوت")
DAYS = ("دوشنبه", "سه‌شنبه", "چهارشنبه", "پنج‌شنبه", "جمعه", "شنبه", "یکشنبه")
# start of A-Z, of a-z and of 0-9 in the styled alphabets; characters that Unicode keeps elsewhere are listed after it
STYLES = [(0x1D400, 0x1D41A, 0x1D7CE, {}), (0x1D468, 0x1D482, None, {}), (0x1D4D0, 0x1D4EA, None, {}), (0x1D56C, 0x1D586, None, {}),
          (0x1D5D4, 0x1D5EE, 0x1D7EC, {}), (0x1D670, 0x1D68A, 0x1D7F6, {}),
          (0x1D538, 0x1D552, 0x1D7D8, {"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"}), (0x24B6, 0x24D0, None, {})]
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}


def esc(x):
    return html.escape(str(x), quote=False)


def style(t, n):
    up, low, dig, other = STYLES[n]
    r = ""
    for c in t:
        if c in other:
            r += other[c]
        elif "A" <= c <= "Z":
            r += chr(up + ord(c) - 65)
        elif "a" <= c <= "z":
            r += chr(low + ord(c) - 97)
        elif "0" <= c <= "9" and dig:
            r += chr(dig + ord(c) - 48)
        else:
            r += c
    return r


def calc(t):
    """plain arithmetic only; None when it is no sum or too big"""
    def go(n):
        if isinstance(n, ast.Expression):
            return go(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -go(n.operand) if isinstance(n.op, ast.USub) else go(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
                raise ValueError
            r = OPS[type(n.op)](a, b)
            if isinstance(r, complex) or abs(r) > 1e30:
                raise ValueError
            return r
        raise ValueError
    try:
        t = re.sub(r"\d", lambda m: str(int(m[0])), re.sub(r"\s+", "", t)).replace("×", "*").replace("÷", "/").replace("^", "**")
        r = go(ast.parse(t, mode="eval"))
        if isinstance(r, float):
            r = round(r, 6)
            r = int(r) if r == int(r) else r
    except Exception:
        return None
    return "{:,}".format(r)


def solar(d):
    """Gregorian date -> (year, month, day) of the solar Hijri calendar"""
    gy, gm = d.year, d.month
    y2 = gy + 1 if gm > 2 else gy
    n = 355666 + 365 * gy + (y2 + 3) // 4 - (y2 + 99) // 100 + (y2 + 399) // 400 + d.day + (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)[gm - 1]
    y = -1595 + 33 * (n // 12053)
    n %= 12053
    y += 4 * (n // 1461)
    n %= 1461
    if n > 365:
        y += (n - 1) // 365
        n = (n - 1) % 365
    return (y, 1 + n // 31, 1 + n % 31) if n < 186 else (y, 7 + (n - 186) // 30, 1 + (n - 186) % 30)


def in_zone(ts, zone):
    from zoneinfo import ZoneInfo
    return datetime.datetime.fromtimestamp(ts, ZoneInfo(zone))


def date_text(ts):
    k, b = in_zone(ts, "Asia/Kabul"), in_zone(ts, "Europe/Berlin")
    y, m, d = solar(k.date())
    return "📅 %s، %d %s %d\n🗓 %s\n🇦🇫 کابل %s\n🇩🇪 آلمان %s" % (DAYS[k.weekday()], d, MONTHS[m - 1], y, k.strftime("%d.%m.%Y"), k.strftime("%H:%M"), b.strftime("%H:%M"))


def night_now(s, ts):
    if not s["night_on"]:
        return False
    a, b = (int(x) for x in s["night"].split("-"))
    h = in_zone(ts, "Europe/Berlin").hour
    return h >= a or h < b if a > b else a <= h < b


def set_words(s, raw):
    w = [re.sub(r"\s+", " ", x).strip()[:40] for x in re.split(r"[|\n]", raw)]
    w = [x for x in w if len(x) >= 2]
    if not w:
        return "دست‌کم یک کلمهٔ 2 حرفی بنویس."
    s["words"] = list(dict.fromkeys(s["words"] + w))
    if len(s["words"]) > 30:
        s["words"] = s["words"][:30]
        return "فقط 30 کلمه جا دارد."
    return ""


class PlusStore:
    def plus_tables(self):
        self.c.executescript("""create table if not exists cloud(id integer primary key autoincrement, key text unique, mid integer);
        create table if not exists stat(day text, k text, uid integer, name text, n integer, primary key(day,k,uid));
        create table if not exists first(uid integer primary key);""")

    def cloud_all(self):
        return [dict(r) for r in self.c.execute("select * from cloud order by id desc").fetchall()]

    def cloud_add(self, key, mid):
        self.c.execute("insert into cloud(key,mid) values(?,?) on conflict(key) do update set mid=excluded.mid", (key, mid))
        self.c.commit()

    def cloud_del(self, key):
        n = self.c.execute("delete from cloud where key=?", (key,)).rowcount
        self.c.commit()
        return n

    def tally(self, k, uid=0, name=""):
        day = in_zone(time.time(), "Europe/Berlin").strftime("%Y-%m-%d")
        self.c.execute("insert into stat values(?,?,?,?,1) on conflict(day,k,uid) do update set n=n+1, name=excluded.name", (day, k, uid, name))
        self.c.commit()

    def prune_stat(self):
        self.c.execute("delete from stat where day<?", (in_zone(time.time() - 7 * 86400, "Europe/Berlin").strftime("%Y-%m-%d"),))
        self.c.commit()

    def report_text(self):
        t = in_zone(time.time(), "Europe/Berlin")
        day = t.strftime("%Y-%m-%d")
        n = {k: (a, b) for k, a, b in self.c.execute("select k, sum(n), count(*) from stat where day=? group by k", (day,))}
        g = lambda k: n.get(k, (0, 0))
        top = self.c.execute("select uid, name, n from stat where day=? and k='in' order by n desc limit 5", (day,)).fetchall()
        lines = "\n".join('%d. <a href="tg://user?id=%d">%s</a> · %d' % (i, r[0], esc(r[1]), r[2]) for i, r in enumerate(top, 1))
        return ("📊 <b>گزارش پیوی · %s</b>\n\nرسیده: %d پیام از %d نفر\nفرستاده: %d پیام\nپاک‌شده: %d · ویرایش‌شده: %d" % (
            t.strftime("%d.%m"), g("in")[0], g("in")[1], g("out")[0], g("del")[0], g("edit")[0])) + ("\n\n<b>بیشترین پیام:</b>\n" + lines if lines else "")


class Plus:
    """needs from Self: cl, st, me, put, spawn, allowed, answer, may_edit, keyf"""
    started = time.time()

    def rate(self, name, n, sec):
        """True when this may happen once more"""
        now = time.time()
        d = self.__dict__.setdefault("rates", {})
        d[name] = [x for x in d.get(name, []) if now - x < sec]
        if len(d[name]) >= n:
            return False
        d[name].append(now)
        return True

    # ---- private chats ----
    async def locked(self, m, u, s):
        """a kind of message he does not want: removed on his side only"""
        if not s["lock_on"] or str(u.id) in s["skip"] or (s["lock_who"] == "new" and getattr(u, "contact", False)):
            return False
        ents = [type(e).__name__ for e in getattr(m, "entities", None) or []]
        kinds = {k for k in LOCKS if k not in ("link", "forward") and getattr(m, k, None)}
        if "gif" in kinds or "video_note" in kinds:
            kinds -= {"video", "document"}
        if len(kinds) > 1:
            kinds.discard("document")
        if any(e in ("MessageEntityUrl", "MessageEntityTextUrl") for e in ents):
            kinds.add("link")
        if getattr(m, "fwd_from", None):
            kinds.add("forward")
        if getattr(m, "web_preview", None):       # the picture of a link preview is no photo he was sent
            kinds &= {"link", "forward"}
        if not kinds & set(s["locks"]):
            return False
        try:
            await m.delete(revoke=False)
        except Exception as e:
            LOG.warning("lock: %s", type(e).__name__)
        return True

    async def is_first(self, ev, uid):
        """the very first message of this person; asked at Telegram once per person"""
        if self.st.c.execute("select 1 from first where uid=?", (uid,)).fetchone():
            return False
        try:
            old = len(await self.cl.get_messages(ev.chat_id, limit=2)) > 1
        except Exception as e:
            LOG.warning("first: %s", type(e).__name__)
            return False
        self.st.c.execute("insert or ignore into first values(?)", (uid,))
        self.st.c.commit()
        return not old

    async def private_extras(self, ev, m, u, name, s, fresh):
        """True when the person got the greeting: then no second automatic answer"""
        if not fresh:
            return False
        if s["read_on"] and self.rate("read", 20, 60):
            self.spawn(self.quiet("read", self.cl.send_read_acknowledge(ev.chat_id, m)))
        if s["react_on"] and str(u.id) in s["react"] and self.rate("react", 8, 60):
            self.spawn(self.quiet("react", self.react(ev, m, s["react_emoji"])))
        if s["act_on"] and self.rate("act", 8, 60) and self.rate("act:%d" % u.id, 1, 20):
            self.spawn(self.quiet("act", self.act(ev, s["act"])))
        if s["hello_on"] and not getattr(u, "contact", False) and str(u.id) not in s["skip"] and await self.is_first(ev, u.id) and self.allowed(u.id):
            self.spawn(self.answer(ev, u.id, s["hello_text"], name))
            return True
        return False

    async def quiet(self, what, coro):
        """an extra nobody waits for; a flood wait switches this extra off until then"""
        if time.time() < self.st.at("x:" + what):
            coro.close()
            return
        try:
            await coro
        except Exception as e:
            if getattr(e, "seconds", None):
                self.st.set_at("x:" + what, time.time() + e.seconds + 5)
            LOG.warning("%s: %s", what, type(e).__name__)

    async def react(self, ev, m, emoji):
        from telethon.tl.functions.messages import SendReactionRequest
        from telethon.tl.types import ReactionEmoji
        await self.cl(SendReactionRequest(peer=await ev.get_input_chat(), msg_id=m.id, reaction=[ReactionEmoji(emoji)]))

    async def act(self, ev, action):
        async with self.cl.action(ev.chat_id, action):
            await asyncio.sleep(5)

    # ---- groups: news for him, nothing is sent there ----
    async def on_group(self, ev):
        s = self.st.conf()
        if not s["ment_on"] and not (s["words_on"] and s["words"]):
            return
        m = ev.message
        if m.out or getattr(m, "action", None) or time.time() - m.date.timestamp() > 3600:
            return
        title = ""
        if s["ment_on"] and getattr(m, "mentioned", False):
            title = "🔔 <b>تو را صدا زدند</b>"
        elif s["words_on"] and s["words"] and m.raw_text:
            text = " %s " % self.keyf(m.raw_text)
            hit = next((w for w in s["words"] if self.keyf(w) and " %s " % self.keyf(w) in text), None)
            title = "🔎 <b>کلمهٔ «%s»</b>" % esc(hit) if hit else ""
        if not title:
            return
        u, chat = await ev.get_sender(), await ev.get_chat()
        if u is None or getattr(u, "bot", False) or not self.rate("news", 20, 600):
            return
        cid = str(ev.chat_id)
        link = "https://t.me/%s/%d" % (chat.username, m.id) if getattr(chat, "username", None) else "https://t.me/c/%s/%d" % (cid[4:], m.id) if cid.startswith("-100") else ""
        shut = getattr(chat, "noforwards", False) or getattr(m, "noforwards", False) or getattr(m, "ttl_period", None)
        body = "<i>این گروپ محافظت‌شده است؛ متن کپی نمی‌شود.</i>" if shut else esc((m.raw_text or "")[:500]) or "[بی متن]"
        name = " ".join(x for x in (getattr(u, "first_name", None), getattr(u, "last_name", None)) if x) or getattr(u, "title", None) or "کاربر"
        self.put("%s\n👥 %s\n👤 %s\n\n%s%s" % (title, esc(getattr(chat, "title", "")), esc(name[:40]), body, '\n\n<a href="%s">رفتن به پیام</a>' % link if link else ""))

    # ---- written tools ----
    async def plus_tools(self, ev, t, saved):
        """True when t was one of these commands"""
        m = ev.message
        mt = CLOUD_DEL_RX.match(t)
        if mt:
            await self.tell(ev, saved, "✅ از ابری پاک شد." if self.st.cloud_del(mt[1]) else "❌ چنین نامی در ابری نبود.")
            return True
        mt = CLOUD_RX.match(t)
        if mt:
            await self.cloud(ev, mt[1], saved)
            return True
        mt = AUTOTR_RX.match(t)
        if mt and (mt[1] in LANGS or mt[1] == "خاموش") and not saved:
            chat = await ev.get_chat()
            name = getattr(chat, "title", None) or getattr(chat, "first_name", None) or "چت"
            cid = str(ev.chat_id)
            if mt[1] == "خاموش":
                self.st.update(lambda s: s["autotr"].pop(cid, None))
            else:
                self.st.update(lambda s: s.update(autotr_on=1, autotr={**s["autotr"], cid: "%s|%s" % (LANGS[mt[1]], name[:30])}))
            await self.tell(ev, saved, "✅ ترجمهٔ خودکار در «%s»: %s" % (esc(name[:30]), mt[1]))
            return True
        mt = TYPE_RX.match(t)
        if mt:
            text = mt[1]
            n = min(8, len(text))
            await self.film(m, [text[:len(text) * i // n].rstrip() + ("▌" if i < n else "") for i in range(1, n + 1)])
            return True
        mt = CALC_RX.match(t)
        if mt:
            r = calc(mt[1])
            await m.edit("❌ حساب درست نیست." if r is None else "%s = %s" % (mt[1].strip(), r), parse_mode=None)
            return True
        mt = FONT_RX.match(t)
        if mt:
            n = int(mt[1] or 0)
            if n > len(STYLES):
                await self.tell(ev, saved, "❌ شمارهٔ فونت از 1 تا %d است." % len(STYLES))
            elif saved and not n:
                await ev.reply("\n".join("%d  %s" % (i + 1, style(mt[2], i)) for i in range(len(STYLES))), parse_mode=None)
            else:
                await m.edit(style(mt[2], max(1, n) - 1), parse_mode=None)
            return True
        if t == "تاریخ":
            await m.edit(date_text(time.time()), parse_mode=None)
            return True
        if t == "پینگ":
            a = time.time()
            await self.cl.get_me()
            up = int(time.time() - self.started)
            await m.edit("🟢 سلف بیدار است\nسرعت: %d ms\nروشن از: %d روز و %d ساعت" % ((time.time() - a) * 1000, up // 86400, up % 86400 // 3600), parse_mode=None)
            return True
        if t in PLAIN and not re.match(r"\s*سلف\s", ev.raw_text or ""):
            return False
        if t in FILMS:
            await self.film(m, FILMS[t])
            return True
        if t in DICE:
            from telethon.tl.types import InputMediaDice
            if self.rate("dice", 5, 60):
                await self.cl.send_file(ev.chat_id, InputMediaDice(DICE[t]), reply_to=self.topic_of(m))
                await ev.delete()
            return True
        if t == "آمار":
            if not self.rate("dialogs", 1, 600):
                await self.tell(ev, saved, "❌ هر 10 دقیقه یک بار می‌شود.")
                return True
            self.spawn(self.numbers(ev, saved))          # reading 1000 chats takes seconds; new messages do not wait for it
            return True
        if t == "گزارش":
            await self.tell(ev, saved, self.st.report_text())
            return True
        return False

    async def tell(self, ev, saved, text):
        """an answer only for him: here in Saved Messages, elsewhere the command disappears and the answer goes there"""
        if saved:
            return await ev.reply(text, parse_mode="html")
        await ev.delete()
        self.put(text)

    async def cloud(self, ev, key, saved):
        """«ابری X» as a reply keeps that message in Saved Messages; alone it sends the kept message as a new one"""
        if ev.is_reply:
            r = await ev.get_reply_message()
            if r is None or not self.keep_ok(r):
                return await self.tell(ev, saved, "❌ این پیام محافظت‌شده یا زمان‌دار است و ذخیره نمی‌شود.")
            if saved:
                mid = r.id
            else:
                f = await self.cl.forward_messages("me", r)
                mid = (f[0] if isinstance(f, list) else f).id
            self.st.cloud_add(key, mid)
            return await self.tell(ev, saved, "✅ در ابری ماند. برای فرستادن بنویس: <code>%sابری %s</code>" % ("" if saved else "سلف ", esc(key)))
        row = next((r for r in self.st.cloud_all() if r["key"] == key), None)
        x = await self.cl.get_messages("me", ids=row["mid"]) if row else None
        if x is None:
            return await self.tell(ev, saved, "❌ چنین نامی در ابری نیست یا پیامش پاک شده.")
        await self.cl.send_message(ev.chat_id, x, reply_to=self.topic_of(ev.message))
        await ev.delete()

    async def numbers(self, ev, saved):
        n = {"p": 0, "b": 0, "g": 0, "c": 0, "u": 0}
        try:
            async for d in self.cl.iter_dialogs(limit=1000):
                n["g" if d.is_group else "c" if d.is_channel else "b" if getattr(d.entity, "bot", False) else "p"] += 1
                n["u"] += bool(d.unread_count)
            await self.tell(ev, saved, "📈 <b>آمار حساب</b>\n\nپیوی: %d\nگروپ: %d\nکانال: %d\nربات: %d\nچت با پیام نخوانده: %d%s" % (
                n["p"], n["g"], n["c"], n["b"], n["u"], "\n<i>فقط 1000 چت اول شمرده شد.</i>" if sum(n.values()) - n["u"] >= 1000 else ""))
        except Exception as e:
            LOG.warning("numbers: %s", type(e).__name__)
            self.put("❌ آمار حساب نشد. 10 دقیقه بعد دوباره بنویس.")

    @staticmethod
    def topic_of(m):
        """the topic of a forum group this message stands in, or None"""
        r = getattr(m, "reply_to", None)
        return (getattr(r, "reply_to_top_id", None) or getattr(r, "reply_to_msg_id", None)) if getattr(r, "forum_topic", None) else None

    async def film(self, m, frames):
        """one text that changes a few times (8 at most); counted with all other changes of his messages"""
        frames = [f for i, f in enumerate(frames) if not i or f != frames[i - 1]]
        now = time.time()
        self.edits = [x for x in self.edits if now - x < 60]
        if len(self.edits) + len(frames) > 15 or now < self.st.at("edit_flood"):
            return self.put("❌ تغییر پیام‌ها زیاد شد؛ یک دقیقه بعد دوباره بنویس.")
        self.edits += [now] * len(frames)

        async def run():
            try:
                for i, f in enumerate(frames):
                    if i:
                        await asyncio.sleep(0.6)
                    await m.edit(f, parse_mode=None)
            except Exception as e:
                if getattr(e, "seconds", None):
                    self.st.set_at("edit_flood", time.time() + e.seconds + 5)
                LOG.warning("film: %s", type(e).__name__)
        self.spawn(run())

    # ---- who is logged in to this account ----
    async def logins(self):
        """every 10 minutes the list of devices; a new one is reported at once. Ending one happens only on his press in the panel"""
        kill = self.st.val("login_kill")
        if kill:
            self.st.set_val("login_kill", None)
            if time.time() - kill["ts"] > 300:        # his press is old: self.py was down meanwhile
                return self.put("❌ بیرون کردن دستگاه انجام نشد، چون سلف خاموش بود. از پنل دوباره بزن.")
            from telethon.tl.functions.account import ResetAuthorizationRequest
            try:
                await self.cl(ResetAuthorizationRequest(hash=int(kill["h"])))
                self.put("✅ آن دستگاه از حسابت بیرون شد.")
            except Exception as e:
                LOG.warning("logout: %s", type(e).__name__)
                self.put("❌ نشد. تلگرام به دستگاهی که تازه وارد شده، تا 24 ساعت اجازهٔ بیرون کردن دیگران را نمی‌دهد. از تنظیمات تلگرام ← دستگاه‌ها هم می‌شود.")
        elif not self.st.val("login_look") and (not self.st.conf()["login_on"] or time.time() < self.st.at("logins")):
            return
        self.st.set_val("login_look", None)
        self.st.set_at("logins", time.time() + 600)
        from telethon.tl.functions.account import GetAuthorizationsRequest
        try:
            res = await self.cl(GetAuthorizationsRequest())
        except Exception as e:
            self.st.set_at("logins", time.time() + max(600, getattr(e, "seconds", 0) or 0))
            raise
        known = self.st.val("logins")
        now = [{"h": str(a.hash), "n": ("%s · %s" % (a.device_model, a.app_name))[:60], "p": (a.country or "؟")[:30], "t": int(a.date_created.timestamp()),
                "me": bool(a.current)} for a in res.authorizations]
        self.st.set_val("logins", now)
        for a in now:
            if known is not None and not a["me"] and a["h"] not in {k["h"] for k in known} and self.st.conf()["login_on"]:
                self.put("🚨 <b>دستگاه تازه وارد حسابت شد</b>\n📱 %s\n🌍 %s\n🕐 %s\n\nاگر تو نیستی: پنل ← نگهبان ورود ← «پایان»، و بعد رمز دو مرحله‌ای‌ات را عوض کن." % (
                    esc(a["n"]), esc(a["p"]), in_zone(a["t"], "Europe/Berlin").strftime("%H:%M · %d.%m")))

    async def auto_translate(self, m, text, lang):
        from telethon.tl.functions.messages import TranslateTextRequest
        from telethon.tl.types import TextWithEntities
        r = await self.cl(TranslateTextRequest(to_lang=lang, text=[TextWithEntities(text, [])]))
        new = "\n".join(x.text for x in r.result).strip()
        if new and new != text:
            await m.edit(new[:4096], parse_mode=None)

    def daily(self):
        """the report of the day, once, after 22:00"""
        s = self.st.conf()
        t = in_zone(time.time(), "Europe/Berlin")
        day = t.strftime("%Y-%m-%d")
        if s["report_on"] and t.hour >= 22 and self.st.val("report_day") != day:
            self.st.set_val("report_day", day)
            self.put(self.st.report_text())
