"""AFGHAN SELF — stage 1: runs on the owner's own account.
Keeps private messages that were deleted or edited, and saves any message with «ذخیره». Everything lands in Saved Messages.
Never kept: self-destructing / view-once media, auto-delete chats, protected content, bots, Telegram's own login messages.
Usage: self.py login | check | run"""
import asyncio
import datetime
import getpass
import html
import json
import logging
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

REV = 2
HOME = Path(os.environ.get("SELF_HOME") or Path(__file__).resolve().parent)
STATE = HOME / "state"
MEDIA = STATE / "media"
KEEP = 3 * 86400                 # a message is remembered for 3 days
MAX_FILE = 10 * 1024 * 1024
MAX_CACHE = 500 * 1024 * 1024
TELEGRAM = 777000                # login codes come from here: never stored
LOG = logging.getLogger("self")
KINDS = (("photo", "عکس"), ("voice", "ویس"), ("video_note", "ویدیو مسیج"), ("sticker", "استیکر"), ("gif", "گیف"), ("video", "ویدیو"),
         ("audio", "آهنگ"), ("document", "فایل"), ("contact", "مخاطب"), ("geo", "مکان"), ("poll", "نظرسنجی"))
AWAY_DEFAULT = "سلام {نام} جان 🌙\nارشاد فعلاً در دسترس نیست؛ پیامت رسید و وقتی برگشت جواب می‌دهد."
DEFAULTS = {"del": 1, "edit": 1, "skip": {},                 # protection
            "keep_days": 3, "media_mb": 10, "silent": {},    # protection options
            "away": 0, "away_text": AWAY_DEFAULT, "away_gap": 30, "typing": 1,   # secretary
            "kw_on": 1, "kw_scope": "pv"}                     # keyword replies (pv = private only)
TOGGLE_RX = re.compile(r"^ضد (حذف|ویرایش) (روشن|خاموش)$")
SKIP_RX = re.compile(r"^(حذف استثنا|استثنا) (@?\w{4,32}|\d{5,15})$")
KW_ADD_RX = re.compile(r"^پاسخ\s+(?:(هرجا|هر جا)\s+)?(.{1,40}?)\s*=\s*([\s\S]{1,1000})$")
KW_DEL_RX = re.compile(r"^حذف پاسخ\s+(.{1,40})$")
AWAY_RX = re.compile(r"^منشی (روشن|خاموش)$")
PUNCT = "؟?!.,،؛;:…~ـ "


def norm(t):
    t = (t or "").replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", t).strip().lstrip("./").strip()


def esc(x):
    return html.escape(str(x), quote=False)


def full_name(u):
    n = " ".join(x for x in (getattr(u, "first_name", None), getattr(u, "last_name", None)) if x).strip()
    return n[:40] or "کاربر"


def kind_of(m):
    for k, fa in KINDS:
        if getattr(m, k, None):
            return fa
    return ""


def keepable(m):
    """False for everything Telegram or the sender marked as not to be kept"""
    if getattr(getattr(m, "media", None), "ttl_seconds", None):
        return False
    if getattr(m, "ttl_period", None) or getattr(m, "noforwards", False) or getattr(m, "action", None):
        return False
    return True


class Store:
    def __init__(self, path):
        self.c = sqlite3.connect(str(path), timeout=30)
        self.c.row_factory = sqlite3.Row
        self.c.execute("pragma journal_mode=WAL")
        self.c.execute("pragma busy_timeout=30000")
        self.c.executescript("""
        create table if not exists msgs(msg_id integer primary key, uid integer, name text, body text, kind text, file text default '', ts integer);
        create index if not exists msgs_ts on msgs(ts);
        create table if not exists conf(k text primary key, v text);
        create table if not exists kw(id integer primary key autoincrement, key text unique, mode text default 'exact', kind text default 'text',
            body text default '', file text default '', ts integer);
        create table if not exists seen(uid integer primary key, name text, ts integer, replied integer default 0);""")
        self.c.commit()

    def conf(self):
        r = self.c.execute("select v from conf where k='s'").fetchone()
        return {**DEFAULTS, **(json.loads(r[0]) if r else {})}

    def set_conf(self, d):
        self.c.execute("insert or replace into conf values('s',?)", (json.dumps(d, ensure_ascii=False),))
        self.c.commit()

    # ---- keyword replies ----
    def kw_all(self):
        return [dict(r) for r in self.c.execute("select * from kw order by id desc").fetchall()]

    def kw_add(self, key, mode, kind, body, file):
        self.c.execute("insert into kw(key,mode,kind,body,file,ts) values(?,?,?,?,?,?) "
                       "on conflict(key) do update set mode=excluded.mode,kind=excluded.kind,body=excluded.body,file=excluded.file,ts=excluded.ts",
                       (key, mode, kind, body, file, int(time.time())))
        self.c.commit()

    def kw_del(self, key):
        n = self.c.execute("delete from kw where key=?", (key,)).rowcount
        self.c.commit()
        return n

    # ---- secretary report: who wrote while away ----
    def note_sender(self, uid, name):
        self.c.execute("insert into seen(uid,name,ts,replied) values(?,?,?,0) "
                       "on conflict(uid) do update set name=excluded.name,ts=excluded.ts", (uid, name, int(time.time())))
        self.c.commit()

    def mark_replied(self, uid):
        self.c.execute("update seen set replied=1 where uid=?", (uid,))
        self.c.commit()

    def report(self, clear=False):
        rows = [dict(r) for r in self.c.execute("select * from seen where replied=0 order by ts desc limit 50").fetchall()]
        if clear:
            self.c.execute("delete from seen")
            self.c.commit()
        return rows

    def add(self, mid, uid, name, body, kind, ts):
        self.c.execute("insert or replace into msgs(msg_id,uid,name,body,kind,ts) values(?,?,?,?,?,?)", (mid, uid, name, body, kind, ts))
        self.c.commit()

    def set_file(self, mid, f):
        n = self.c.execute("update msgs set file=? where msg_id=?", (str(f), mid)).rowcount
        self.c.commit()
        return n

    def set_body(self, mid, body):
        self.c.execute("update msgs set body=? where msg_id=?", (body, mid))
        self.c.commit()

    def get(self, mid):
        r = self.c.execute("select * from msgs where msg_id=?", (mid,)).fetchone()
        return dict(r) if r else None

    def drop(self, mid):
        self.c.execute("delete from msgs where msg_id=?", (mid,))
        self.c.commit()

    def forget(self, uid=None):
        q, a = ("where uid=?", (uid,)) if uid else ("", ())
        files = [r[0] for r in self.c.execute("select file from msgs " + q, a) if r[0]]
        n = self.c.execute("delete from msgs " + q, a).rowcount
        self.c.commit()
        for f in files:
            Path(f).unlink(missing_ok=True)
        return n

    def clean(self):
        for r in self.c.execute("select msg_id, file from msgs where ts<?", (int(time.time()) - KEEP,)).fetchall():
            if r["file"]:
                Path(r["file"]).unlink(missing_ok=True)
            self.drop(r["msg_id"])
        files = sorted((f for f in MEDIA.glob("*") if f.is_file()), key=lambda f: f.stat().st_mtime)
        size = sum(f.stat().st_size for f in files)
        while files and size > MAX_CACHE:
            f = files.pop(0)
            size -= f.stat().st_size
            f.unlink(missing_ok=True)

    def count(self):
        return self.c.execute("select count(*) from msgs").fetchone()[0]


def clock(ts):
    try:
        from zoneinfo import ZoneInfo
        d = datetime.datetime.fromtimestamp(ts, ZoneInfo("Europe/Berlin"))
    except Exception:
        d = datetime.datetime.fromtimestamp(ts)
    return d.strftime("%H:%M · %d.%m")


def who(r):
    return '<a href="tg://user?id=%d">%s</a>' % (r["uid"], esc(r["name"]))


def deleted_card(r):
    body = esc(r["body"][:3300]) if r["body"] else ""
    k = "[%s]" % r["kind"] if r["kind"] else ""
    return "🗑 <b>پیام پاک‌شده</b>\n👤 %s\n🕐 %s\n\n%s" % (who(r), clock(r["ts"]), "\n".join(x for x in (k, body) if x))


def edited_card(r, new):
    return "✏️ <b>پیام ویرایش‌شده</b>\n👤 %s\n🕐 %s\n\n<b>قبلی:</b>\n%s\n\n<b>تازه:</b>\n%s" % (
        who(r), clock(r["ts"]), esc(r["body"][:1600]) or "—", esc(new[:1600]) or "—")


def status_card(s, count):
    on = lambda v: "روشن" if v else "خاموش"
    skip = "، ".join(esc(n) for n in s["skip"].values()) or "هیچ‌کس"
    return ("<b>سلف افغان</b>\n\nضد حذف: %s · ضد ویرایش: %s · منشی: %s\nاستثنا: %s\nدر حافظه: %d پیام (تا %d روز)\n\n"
            "<b>دستورها همین‌جا</b>\n<code>منشی روشن</code> · <code>منشی خاموش</code>\n<code>پاسخ سلام = سلام، خوبی؟</code> · <code>حذف پاسخ سلام</code>\n"
            "<code>ضد حذف خاموش</code> · <code>استثنا @username</code> · <code>پاک کردن حافظه</code>\n\n"
            "<b>در هر چت</b>\nریپلای + <code>ذخیره</code>\n\n<i>برای پنل دکمه‌ای، ربات «واخان سلف» را باز کن.</i>") % (
                on(s["del"]), on(s["edit"]), on(s.get("away")), skip, count, s.get("keep_days", 3))


class Self:
    def __init__(self, client, store, me_id, gap=1.5):
        self.cl, self.st, self.me, self.gap = client, store, me_id, gap
        self.q = asyncio.Queue(maxsize=500)
        self.dl = asyncio.Semaphore(2)
        self.tasks = set()
        self.last_active = {}    # peer id -> ts of my own last message there
        self.away_cd = {}        # uid -> ts of the last away reply
        self.kw_cd = {}          # key -> ts of the last keyword reply

    def spawn(self, coro):
        t = asyncio.get_running_loop().create_task(coro)
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    def put(self, text, file=None):
        try:
            self.q.put_nowait((text, file))
        except asyncio.QueueFull:
            LOG.warning("queue full")

    async def sender(self):
        while True:
            text, file = await self.q.get()
            try:
                if file and Path(file).exists():
                    if len(re.sub(r"<[^>]+>", "", text)) <= 1000:
                        await self.cl.send_file("me", file, caption=text, parse_mode="html")
                    else:
                        await self.cl.send_message("me", text, parse_mode="html", link_preview=False)
                        await self.cl.send_file("me", file)
                else:
                    await self.cl.send_message("me", text, parse_mode="html", link_preview=False)
            except Exception as e:
                LOG.warning("send: %s", type(e).__name__)
            finally:
                if file:
                    Path(file).unlink(missing_ok=True)
                self.q.task_done()
            await asyncio.sleep(self.gap)

    async def on_private(self, ev):
        m = ev.message
        if m.out or getattr(m, "action", None):
            return
        u = await ev.get_sender()
        if u is None or getattr(u, "bot", False) or u.id in (self.me, TELEGRAM):
            return
        s = self.st.conf()
        name = full_name(u)
        # 1) silent: this person's private messages are wiped on arrival
        if str(u.id) in s.get("silent", {}):
            try:
                await m.delete()
            except Exception:
                pass
            return
        # 2) keep for anti-delete / anti-edit
        if keepable(m) and str(u.id) not in s["skip"] and (s["del"] or s["edit"]):
            kind = kind_of(m)
            if kind or m.raw_text:
                self.st.add(m.id, u.id, name, m.raw_text or "", kind, int(m.date.timestamp()))
                size = getattr(getattr(m, "file", None), "size", None) or 0
                cap = (s.get("media_mb") or 10) * 1024 * 1024
                if s["del"] and kind in ("عکس", "ویس", "ویدیو مسیج", "استیکر", "گیف", "ویدیو", "آهنگ", "فایل") and size <= cap:
                    self.spawn(self.fetch(m))
        # 3) keyword reply
        if s.get("kw_on") and m.raw_text and await self.keyword(ev, m, s):
            return
        # 4) secretary (away)
        if s.get("away") and str(u.id) not in s["skip"]:
            await self.away(ev, u, name, s)

    def _fill(self, t, name):
        return t.replace("{نام}", name).replace("{name}", name)

    async def keyword(self, ev, m, s):
        t = norm(m.raw_text)
        key = re.sub(r"[%s]+" % re.escape(PUNCT), " ", t).strip()
        if not key:
            return False
        padded = " %s " % key
        hit = None
        for r in self.st.kw_all():
            if r["mode"] == "exact" and key == r["key"]:
                hit = r
                break
        if hit is None:
            for r in self.st.kw_all():
                if r["mode"] == "any" and (" %s " % r["key"]) in padded:
                    hit = r
                    break
        if hit is None:
            return False
        if time.time() - self.kw_cd.get(hit["key"], 0) < 10:
            return True
        self.kw_cd[hit["key"]] = time.time()
        name = full_name(await ev.get_sender())
        try:
            ans = [a for a in (hit["body"] or "").split("|") if a.strip()]
            if ans:
                await ev.reply(self._fill(__import__("random").choice(ans).strip(), name))
        except Exception as e:
            LOG.warning("kw: %s", type(e).__name__)
        return True

    async def away(self, ev, u, name, s):
        gap = max(5, int(s.get("away_gap") or 30)) * 60
        now = time.time()
        if now - self.away_cd.get(u.id, 0) < gap:
            self.st.note_sender(u.id, name)
            return
        if now - self.last_active.get(u.id, 0) < gap:   # I spoke to them recently: stay quiet
            return
        self.away_cd[u.id] = now
        self.st.note_sender(u.id, name)
        try:
            if s.get("typing"):
                async with self.cl.action(ev.chat_id, "typing"):
                    await asyncio.sleep(min(4, 1 + len(s.get("away_text", "")) / 40))
            await ev.reply(self._fill(s.get("away_text") or AWAY_DEFAULT, name))
        except Exception as e:
            LOG.warning("away: %s", type(e).__name__)

    async def fetch(self, m):
        async with self.dl:
            try:
                f = await self.cl.download_media(m, file=str(MEDIA / str(m.id)))
                if f and not self.st.set_file(m.id, f):
                    Path(f).unlink(missing_ok=True)
            except Exception as e:
                LOG.warning("media: %s", type(e).__name__)

    async def on_edit(self, ev):
        m = ev.message
        if m.out:
            return
        r = self.st.get(m.id)
        new = m.raw_text or ""
        if not r or r["body"] == new:          # reactions also arrive as edits
            return
        self.st.set_body(m.id, new)
        if self.st.conf()["edit"]:
            self.put(edited_card(r, new))

    async def on_delete(self, ev):
        if getattr(ev, "chat_id", None):       # channels and supergroups: not ours
            return
        rows = [r for r in (self.st.get(i) for i in sorted(ev.deleted_ids)) if r]
        on = self.st.conf()["del"]
        for n, r in enumerate(rows):
            self.st.drop(r["msg_id"])
            if on and n < 20:
                self.put(deleted_card(r), r["file"] or None)
            elif r["file"]:
                Path(r["file"]).unlink(missing_ok=True)
        if on and len(rows) > 20:
            self.put("🗑 <b>%d پیام یک‌جا پاک شد</b>\nفقط 20 تای اول نگه داشته شد." % len(rows))

    async def on_out(self, ev):
        t = norm(ev.raw_text)
        # remember that I spoke in this private chat, so the secretary stays quiet there
        if getattr(ev, "is_private", False):
            self.last_active[ev.chat_id] = time.time()
            self.st.mark_replied(ev.chat_id)
        if t == "ذخیره" and ev.is_reply:
            return await self.save(ev)
        if ev.chat_id != self.me:
            return
        s = self.st.conf()
        if t in ("سلف", "پنل", "راهنما", "self"):
            return await ev.reply(status_card(s, self.st.count()), parse_mode="html")
        if t in ("پاک کردن حافظه", "پاکسازی حافظه"):
            return await ev.reply("✅ حافظه پاک شد: %d پیام" % self.st.forget())
        mt = AWAY_RX.match(t)
        if mt:
            s["away"] = int(mt[1] == "روشن")
            self.st.set_conf(s)
            if mt[1] == "روشن":
                return await ev.reply("✅ منشی روشن شد.")
            rows = self.st.report(clear=True)
            if not rows:
                return await ev.reply("✅ منشی خاموش شد. کسی پیام نداد.")
            lst = "\n".join("• %s — %s" % (esc(r["name"]), clock(r["ts"])) for r in rows)
            return await ev.reply("✅ منشی خاموش شد.\n<b>در نبودت %d نفر پیام دادند:</b>\n%s" % (len(rows), lst), parse_mode="html")
        mt = KW_DEL_RX.match(t)
        if mt:
            key = re.sub(r"[%s]+" % re.escape(PUNCT), " ", norm(mt[1])).strip()
            return await ev.reply("✅ پاسخ «%s» پاک شد." % esc(key) if self.st.kw_del(key) else "❌ چنین پاسخی نبود.")
        mt = KW_ADD_RX.match(t)
        if mt and "=" in ev.raw_text:
            key = re.sub(r"[%s]+" % re.escape(PUNCT), " ", norm(mt[2])).strip()
            if len(key) >= 2:
                self.st.kw_add(key, "any" if mt[1] else "exact", "text", ev.raw_text.split("=", 1)[1].strip(), "")
                return await ev.reply("✅ پاسخ «%s» ثبت شد." % esc(key))
        mt = TOGGLE_RX.match(t)
        if mt:
            s["del" if mt[1] == "حذف" else "edit"] = int(mt[2] == "روشن")
            self.st.set_conf(s)
            return await ev.reply("✅ ضد %s %s شد." % (mt[1], mt[2]))
        mt = SKIP_RX.match(t)
        if mt:
            try:
                u = await self.cl.get_entity(int(mt[2]) if mt[2].isdigit() else mt[2])
            except Exception:
                return await ev.reply("❌ این کاربر پیدا نشد.")
            if mt[1] == "استثنا":
                s["skip"][str(u.id)] = full_name(u)
                self.st.forget(u.id)
            else:
                s["skip"].pop(str(u.id), None)
            self.st.set_conf(s)
            await ev.reply("✅ %s %s." % (full_name(u), "استثنا شد؛ پیام‌هایش نگه داشته نمی‌شود" if mt[1] == "استثنا" else "از استثنا بیرون شد"))

    async def save(self, ev):
        r = await ev.get_reply_message()
        if r is None:
            return
        if ev.chat_id != self.me:
            await ev.delete()
        if not keepable(r):
            return self.put("❌ این پیام محافظت‌شده یا زمان‌دار است و ذخیره نمی‌شود.")
        try:
            await self.cl.forward_messages("me", r)
        except Exception as e:
            LOG.warning("save: %s", type(e).__name__)
            self.put("❌ این پیام ذخیره نشد؛ شاید فوروارد در آن چت بسته است.")

    async def cleaner(self):
        while True:
            try:
                self.st.clean()
            except Exception as e:
                LOG.warning("clean: %s", type(e).__name__)
            await asyncio.sleep(3600)


def make_client():
    from telethon import TelegramClient
    cfg = json.loads((STATE / "api.json").read_text())
    return TelegramClient(str(STATE / "self"), int(cfg["api_id"]), cfg["api_hash"], device_model="AFGHAN SELF", app_version=str(REV),
                          flood_sleep_threshold=120, catch_up=True, sequential_updates=True)


DIG = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def fix_phone(t):
    """0160… / 0049160… / 49160… / +49 160 … -> +49160…"""
    t = re.sub(r"[^\d+]", "", t.translate(DIG))
    if t.startswith("+"):
        d = re.sub(r"\D", "", t)
    elif t.startswith("00"):
        d = t[2:]
    elif t.startswith("0"):
        d = "49" + t[1:]
    else:
        d = t
    return "+" + (d[:2] + d[3:] if d.startswith("490") else d)


async def login():
    """interactive; the reason (never a secret) goes to state/login.txt so the installer can show it"""
    from telethon import errors
    why = "unknown"

    def done(rc, text):
        (STATE / "login.txt").write_text(text)
        print(text)
        return rc

    f = STATE / "api.json"
    if not f.exists():
        i = input("API_ID (my.telegram.org): ").strip().translate(DIG)
        h = getpass.getpass("API_HASH (hidden): ").strip()
        if not i.isdigit() or not re.fullmatch(r"[0-9a-fA-F]{32}", h):
            return done(1, "api_format_wrong")
        f.write_text(json.dumps({"api_id": int(i), "api_hash": h}))
    cl = make_client()
    try:
        await asyncio.wait_for(cl.connect(), 60)
        if await cl.is_user_authorized():
            return done(0, "ok")
        phone = sent = None
        for _ in range(3):
            phone = fix_phone(input("1) Phone number, then Enter: "))
            try:
                sent = await cl.send_code_request(phone)
                break
            except errors.PhoneNumberInvalidError:
                why = "phone_invalid"
                print("   This number is not valid, try again")
        if sent is None:
            return done(1, why)
        where = type(sent.type).__name__.replace("SentCodeType", "")
        print("   Code sent via: %s" % ("Telegram app" if where == "App" else where))
        need_pw = False
        for _ in range(4):
            code = re.sub(r"\D", "", input("2) Login code, then Enter: ").translate(DIG))
            if not code:
                why = "code_empty"
                continue
            try:
                await cl.sign_in(phone, code, phone_code_hash=sent.phone_code_hash)
                break
            except errors.PhoneCodeInvalidError:
                why = "code_wrong"
                print("   Wrong code, try again")
            except errors.PhoneCodeExpiredError:
                why = "code_expired"
                print("   Code expired, a new one is on the way")
                sent = await cl.send_code_request(phone)
            except errors.SessionPasswordNeededError:
                need_pw = True
                break
        if need_pw:
            why = "password_wrong"
            for _ in range(4):
                try:
                    await cl.sign_in(password=getpass.getpass("3) Two-step password (hidden), then Enter: "))
                    break
                except (errors.PasswordHashInvalidError, errors.PasswordEmptyError):
                    print("   Wrong password, try again")
        if await cl.is_user_authorized():
            return done(0, "ok")
        return done(1, why)
    except errors.FloodWaitError as e:
        return done(1, "wait_%d_seconds" % e.seconds)
    except EOFError:
        return done(1, "no_keyboard_input")
    except Exception as e:
        return done(1, type(e).__name__)
    finally:
        await cl.disconnect()


async def check():
    if not (STATE / "api.json").exists():
        return 1
    cl = make_client()
    await cl.connect()
    try:
        return 0 if await cl.is_user_authorized() else 1
    finally:
        await cl.disconnect()


async def run():
    from telethon import events
    cl = make_client()
    await cl.connect()
    if not await cl.is_user_authorized():
        LOG.error("not logged in")
        return 1
    me = await cl.get_me()
    (STATE / "owner.txt").write_text(str(me.id))     # the control bot reads this to answer only the owner
    b = Self(cl, Store(STATE / "self.db"), me.id)
    cl.add_event_handler(b.on_private, events.NewMessage(incoming=True, func=lambda e: e.is_private))
    cl.add_event_handler(b.on_edit, events.MessageEdited(func=lambda e: e.is_private))
    cl.add_event_handler(b.on_delete, events.MessageDeleted())
    cl.add_event_handler(b.on_out, events.NewMessage(outgoing=True))
    b.spawn(b.sender())
    b.spawn(b.cleaner())
    LOG.info("AFGHAN SELF rev %d ready", REV)
    await cl.run_until_disconnected()
    return 1


if __name__ == "__main__":
    os.umask(0o077)
    MEDIA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("telethon").setLevel(logging.WARNING)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    sys.exit(asyncio.run({"login": login, "check": check, "run": run}[cmd]()))
