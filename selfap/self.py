"""AFGHAN SELF: runs on the owner's own account.
Keeps private messages that were deleted or edited, saves any message with «ذخیره», answers while he is away, and keeps
a clock / rotating name / bio on the profile. Everything it keeps lands in Saved Messages.
Never kept: self-destructing / view-once media, auto-delete chats, protected content, bots, Telegram's own login messages.
Usage: self.py login | check | run"""
import asyncio
import copy
import datetime
import getpass
import html
import json
import logging
import os
import random
import re
import sqlite3
import sys
import time
from pathlib import Path

import selfplus as X
from selfplus import LANGS

REV = 10
WAIT = 600                       # after a button of the panel, a text is expected for 10 minutes
HOME = Path(os.environ.get("SELF_HOME") or Path(__file__).resolve().parent)
STATE = HOME / "state"
MEDIA = STATE / "media"
MAX_FILE = 10 * 1024 * 1024
MAX_CACHE = 500 * 1024 * 1024
FRESH = 120                      # older messages (e.g. caught up after a restart) never get an automatic answer
AUTO_MINUTE = 5                  # automatic answers per minute, all people together
AUTO_PERSON = 6                  # automatic answers per person in 10 minutes
AUTO_GAP = 20                    # seconds between two automatic answers to one person
PROFILE_GAP = 60                 # seconds between two profile changes
BIO_MAX = 70
NAME_MAX = 64
TELEGRAM = 777000                # login codes come from here: never stored
LOG = logging.getLogger("self")
KINDS = (("photo", "عکس"), ("voice", "ویس"), ("video_note", "ویدیو مسیج"), ("sticker", "استیکر"), ("gif", "گیف"), ("video", "ویدیو"),
         ("audio", "آهنگ"), ("document", "فایل"), ("contact", "مخاطب"), ("geo", "مکان"), ("poll", "نظرسنجی"))
AWAY_DEFAULT = "سلام {نام} جان 🌙\nارشاد فعلاً در دسترس نیست؛ پیامت رسید و وقتی برگشت جواب می‌دهد."
DEFAULTS = {"del": 1, "edit": 1, "skip": {},                 # protection
            "keep_days": 3, "media_mb": 10, "silent": {},    # protection options
            "away": 0, "away_text": AWAY_DEFAULT, "away_gap": 30, "typing": 1,   # secretary
            "kw_on": 1,                                       # keyword replies, private chats only
            "clock": 0, "clock_step": 5, "font": "plain",     # clock behind the family name
            "names_on": 0, "names": [], "names_hours": 6,     # rotating first name
            "bio_on": 0, "bio": "",
            "fmt_on": 0, "fmt": "bold", "sign_on": 0, "sign": "", "own_scope": "pv",      # my own texts: style and signature
            **X.DEFAULTS}
FORMATS = {"bold": ("ضخیم", "Bold"), "italic": ("کج", "Italic"), "underline": ("زیرخط", "Underline"), "strike": ("خط‌خورده", "Strike"), "mono": ("تایپی", "Code"),
           "spoiler": ("پنهان", "Spoiler"), "quote": ("نقل قول", "Blockquote")}
EDIT_MINUTE = 15                 # my own messages changed per minute at most
DEL_MAX = 100
UNITS = {"دقیقه": 60, "ساعت": 3600, "روز": 86400}
DEL_RX = re.compile(r"^حذف (\d{1,3})$")
TR_RX = re.compile(r"^ترجمه(?: (\S+))?$")
LATER_RX = re.compile(r"^\s*(?:سلف\s+)?(یادآوری|زمان[\s\u200c]?دار)\s+(\d{1,3})\s+(دقیقه|ساعت|روز)\s+(\S[\s\S]*)$")
SHORT_ADD_RX = re.compile(r"^میان ?بر\s+(.{1,40}?)\s*=\s*([\s\S]{1,2000})$")
SHORT_DEL_RX = re.compile(r"^حذف میان ?بر\s+(.{1,40})$")
FONTS = {"plain": "0123456789", "bold": "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗", "double": "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡", "sans": "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵", "mono": "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿",
         "small": "⁰¹²³⁴⁵⁶⁷⁸⁹", "circle": "⓪①②③④⑤⑥⑦⑧⑨"}
CLOCK_TAIL = re.compile(r"\s*[%s]{2}:[%s]{2}$" % (("".join(FONTS.values()),) * 2))
SET_RX = re.compile(r"^(متن منشی|پیام اول|بیو|امضا|نام ?ها)\s*=")
SWITCH_RX = re.compile(r"^(" + "|".join(X.SWITCH).replace(" ", " ?") + r"|ساعت|بیو|قالب|امضا|نام چرخشی|پاسخ ?ها) (روشن|خاموش)$")
SILENT_RX = re.compile(r"^(حذف سکوت|سکوت) (@?\w{4,32}|\d{5,15})$")
SWITCHES = ("del", "edit", "away", "kw_on", "clock", "names_on", "bio_on", "fmt_on", "sign_on") + tuple(X.SWITCH.values())
MASTER_RX = re.compile(r"^(?:سلف (روشن|فعال|خاموش|غیر ?فعال)|(روشن|فعال|خاموش|غیر ?فعال) سلف)$")
PANEL_WORDS = ("سلف", "پنل", "تنظیمات", "self", "panel")
TOGGLE_RX = re.compile(r"^ضد (حذف|ویرایش) (روشن|خاموش)$")
SKIP_RX = re.compile(r"^(حذف استثنا|استثنا) (@?\w{4,32}|\d{5,15})$")
KW_ADD_RX = re.compile(r"^پاسخ\s+(?:(هرجا|هر جا)\s+)?(.{1,40}?)\s*=\s*([\s\S]{1,1000})$")
KW_DEL_RX = re.compile(r"^حذف پاسخ\s+(.{1,40})$")
AWAY_RX = re.compile(r"^منشی (روشن|خاموش)$")
PUNCT = "؟?!.,،؛;:…~ـ "


def norm(t):
    t = (t or "").replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", t).strip().lstrip("./").strip()


def kw_key(t):
    return re.sub(r"[%s]+" % re.escape(PUNCT), " ", norm(t)).strip()


def parse_kw(raw):
    """«پاسخ [هرجا] X = Y» -> (key, mode, answer) or None"""
    mt = KW_ADD_RX.match(norm(raw))
    if not mt or "=" not in raw:
        return None
    key, body = kw_key(mt[2]), raw.split("=", 1)[1].strip()
    if len(key) < 2 or not [a for a in body.split("|") if a.strip()]:
        return None
    return key, "any" if mt[1] else "exact", body


def parse_short(raw):
    """«میان‌بر X = Y» -> (key, text) or an error text"""
    mt = SHORT_ADD_RX.match(norm(raw))
    if not mt or "=" not in raw:
        return "درست نیست. نمونه:\nادرس = کابل، شهر نو"
    key, body = norm(mt[1]), raw.split("=", 1)[1].strip()
    if len(key) < 2 or not body or len(body) > 2000:
        return "کلمه باید دست‌کم 2 حرف و متن تا 2000 حرف باشد."
    if is_command(key):
        return "«%s» خودش یک دستور است؛ کلمهٔ دیگری انتخاب کن." % key
    return key, body


def set_text(s, what, raw):
    """puts an owner's text into the settings; returns an error in Dari, or '' when it was accepted"""
    t = raw.strip()
    if not t:
        return "متن خالی است."
    if what == "away":
        if len(t) > 1000:
            return "متن منشی باید تا 1000 حرف باشد."
        s["away_text"] = t
    elif what == "hello":
        if len(t) > 1000:
            return "متن باید تا 1000 حرف باشد."
        s["hello_text"] = t
    elif what == "words":
        return X.set_words(s, t)
    elif what == "bio":
        t = " || ".join(x for x in (re.sub(r"\s+", " ", x).strip() for x in t.split("||")) if x)       # several texts take turns
        if not t:
            return "متن خالی است."
        n = max(tg_len(fill_time(x, "plain", 0)) for x in t.split(" || "))
        if n > BIO_MAX:
            return "بیو باید تا %d حرف باشد؛ این %d حرف است." % (BIO_MAX, n)
        s["bio"] = t
    elif what == "sign":
        if len(t) > 100:
            return "امضا باید تا 100 حرف باشد."
        s["sign"] = t
    else:
        names = [re.sub(r"\s+", " ", x).strip() for x in t.split("|")]
        names = [x for x in names if x]
        if len(names) < 2 or len(names) > 20:
            return "بین 2 تا 20 نام بنویس و با | جدا کن."
        if any(tg_len(x) > NAME_MAX for x in names):
            return "هر نام باید تا %d حرف باشد." % NAME_MAX
        s["names"] = names
    return ""


def is_command(t):
    """a written command always wins over a text the panel waits for"""
    if t.startswith("سلف ") and (t[4:] in X.PLAIN or any(r.match(t[4:]) for r in X.PLAIN_RX)):
        return True
    t = t if MASTER_RX.match(t) else re.sub(r"^سلف (?=\S)", "", t)
    return t in PANEL_WORDS + ("راهنما", "پاک کردن حافظه", "پاکسازی حافظه") or any(
        r.match(t) for r in (MASTER_RX, AWAY_RX, SWITCH_RX, TOGGLE_RX, SKIP_RX, SILENT_RX, SET_RX, KW_DEL_RX,
                           DEL_RX, TR_RX, LATER_RX, SHORT_ADD_RX, SHORT_DEL_RX) + X.RX) or t in ("ذخیره", "اطلاعات") + X.WORDS


def waiting(st):
    """what the panel is waiting for («away», «kw», «names», «bio», «skip», «silent») or None"""
    w = st.val("wait") or {}
    return w.get("what") if time.time() - w.get("ts", 0) < WAIT else None


def apply_text(st, what, raw):
    """a text that was asked for by the panel; returns the error in Dari or ''"""
    if what == "kw":
        t = raw.strip()
        kw = parse_kw(t if t.startswith("پاسخ ") else "پاسخ " + t)
        if not kw:
            return "درست نیست. نمونه:\nسلام = سلام، خوبی؟"
        st.kw_add(kw[0], kw[1], "text", kw[2], "")
        return ""
    if what == "short":
        x = parse_short(raw if norm(raw).startswith(("میان بر ", "میانبر ")) else "میانبر " + raw.strip())
        if isinstance(x, str):
            return x
        st.short_add(*x)
        return ""
    if what == "rem":
        r = X.parse_rem(raw if re.match(r"\s*هر[\s\u200c]*(?:روز|\S*[\s\u200c]*شنبه|جمعه)", raw) else "هر روز " + raw.strip())
        return st.rem_add(*r) if r else "درست نیست. نمونه:\n8:00 دوا بخور\nیا: هر جمعه 18:30 به مادر زنگ بزن"
    err = []
    st.update(lambda s: err.append(set_text(s, what, raw)))
    return err[0]


def master(s, on):
    """the whole self off, or on again with what was on before; at least the protection"""
    if on:
        back = s.pop("before_off", None) or ([] if any(s[k] for k in SWITCHES) else ["del", "edit"])
        s.update({k: 1 for k in back if k in SWITCHES})
    else:
        s["before_off"] = [k for k in SWITCHES if s[k]] or s.get("before_off", [])
        s.update({k: 0 for k in SWITCHES})


def tg_len(t):
    """Telegram counts UTF-16 units: a styled digit or an emoji is 2"""
    return len(t.encode("utf-16-le")) // 2


def esc(x):
    return html.escape(str(x), quote=False)


def full_name(u):
    n = " ".join(x for x in (getattr(u, "first_name", None), getattr(u, "last_name", None)) if x).strip()
    return n[:40] or "کاربر"


def kind_of(m):
    if getattr(m, "web_preview", None):         # the picture of a link preview is no photo
        return ""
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


class Store(X.PlusStore):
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
        self.plus_tables()
        self.c.execute("create table if not exists cd(k text primary key, ts real)")
        self.c.execute("create table if not exists short(id integer primary key autoincrement, key text unique, body text)")
        self.c.execute("create table if not exists support(mid integer primary key, uid integer, ts integer)")
        self.c.commit()

    def conf(self):
        return {**copy.deepcopy(DEFAULTS), **self.val("s", {})}

    def update(self, fn):
        """change the settings in one step: the panel and this program write the same row"""
        self.c.execute("begin immediate")
        try:
            s = self.conf()
            fn(s)
            self.c.execute("insert or replace into conf values('s',?)", (json.dumps(s, ensure_ascii=False),))
            self.c.commit()
            return s
        except BaseException:
            self.c.rollback()
            raise

    def val(self, k, default=None):
        r = self.c.execute("select v from conf where k=?", (k,)).fetchone()
        return json.loads(r[0]) if r else default

    def set_val(self, k, v):
        self.c.execute("insert or replace into conf values(?,?)", (k, json.dumps(v, ensure_ascii=False)))
        self.c.commit()

    # ---- times that must survive a restart ----
    def at(self, k):
        r = self.c.execute("select ts from cd where k=?", (k,)).fetchone()
        return r[0] if r else 0

    def set_at(self, k, ts):
        self.c.execute("insert or replace into cd values(?,?)", (k, ts))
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

    # ---- shortcuts for my own texts ----
    def short_all(self):
        return [dict(r) for r in self.c.execute("select * from short order by id desc").fetchall()]

    def short_get(self, key):
        r = self.c.execute("select body from short where key=?", (key,)).fetchone()
        return r[0] if r else None

    def short_add(self, key, body):
        self.c.execute("insert into short(key,body) values(?,?) on conflict(key) do update set body=excluded.body", (key, body))
        self.c.commit()

    def short_del(self, key):
        n = self.c.execute("delete from short where key=?", (key,)).rowcount
        self.c.commit()
        return n

    # ---- secretary report: who wrote while away ----
    def note_sender(self, uid, name):
        self.c.execute("insert into seen(uid,name,ts,replied) values(?,?,?,0) "
                       "on conflict(uid) do update set name=excluded.name,ts=excluded.ts,replied=0", (uid, name, int(time.time())))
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

    def recent_people(self, n=8):
        """who wrote lately, for the one-tap list of the panel"""
        return [(r[0], r[1]) for r in self.c.execute("select uid, name from msgs group by uid order by max(ts) desc limit ?", (n,))]

    def add_person(self, tab, uid, name):
        self.update(lambda s: s[tab].update({str(uid): name}))
        if tab == "skip":
            self.forget(uid)

    def forget(self, uid=None):
        q, a = ("where uid=?", (uid,)) if uid else ("", ())
        files = [r[0] for r in self.c.execute("select file from msgs " + q, a) if r[0]]
        n = self.c.execute("delete from msgs " + q, a).rowcount
        self.c.execute("delete from stat " + q, a)
        self.c.commit()
        for f in files:
            Path(f).unlink(missing_ok=True)
        return n

    def clean(self):
        now = int(time.time())
        self.prune_stat()
        self.c.execute("delete from cd where ts<?", (now - 86400,))
        self.c.commit()
        for r in self.c.execute("select msg_id, file from msgs where ts<?", (now - int(self.conf()["keep_days"]) * 86400,)).fetchall():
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


def local(ts):
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.fromtimestamp(ts, ZoneInfo("Europe/Berlin"))
    except Exception:
        return datetime.datetime.fromtimestamp(ts)


def clock(ts):
    return local(ts).strftime("%H:%M · %d.%m")


def styled(t, font):
    return t.translate(str.maketrans(FONTS["plain"], FONTS.get(font, FONTS["plain"])))


def fill_time(t, font, ts):
    d = local(ts)
    return t.replace("{ساعت}", styled(d.strftime("%H:%M"), font)).replace("{تاریخ}", d.strftime("%d.%m.%Y"))


def cut(t, n):
    while tg_len(t) > n:
        t = t[:-1]
    return t.rstrip()


def profile_want(s, base, now):
    """what first name, family name and bio should be now; a field is missing when its function is off"""
    step = max(5, int(s["clock_step"])) * 60
    ts = int(now // step * step)
    w = {}
    if s["names_on"] and s["names"]:
        d = local(now)
        hours = d.toordinal() * 24 + d.hour
        w["first"] = s["names"][hours // max(1, int(s["names_hours"])) % len(s["names"])]
    if s["clock"]:
        t = styled(local(ts).strftime("%H:%M"), s["font"])
        w["last"] = (cut(base.get("last") or "", NAME_MAX - tg_len(t) - 1) + " " + t).strip()
    if s["bio_on"] and s["bio"]:
        d, texts = local(now), s["bio"].split(" || ")
        w["bio"] = cut(fill_time(texts[(d.toordinal() * 24 + d.hour) // max(1, int(s["bio_hours"])) % len(texts)], s["font"], ts), BIO_MAX)
    return w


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
            "<b>دستورها همین‌جا</b>\n<code>سلف روشن</code> · <code>سلف خاموش</code>\n<code>منشی روشن</code> · <code>منشی خاموش</code>\n<code>پاسخ سلام = سلام، خوبی؟</code> · <code>حذف پاسخ سلام</code>\n"
            "<code>متن منشی = نوشتهٔ تو با {نام}</code> · <code>پاسخ‌ها خاموش</code>\n"
            "<code>ساعت روشن</code> · <code>نام‌ها = احمد | احمد جان</code> · <code>نام چرخشی روشن</code>\n"
            "<code>بیو = متن {ساعت} {تاریخ}</code> · <code>بیو روشن</code>\n<code>سکوت @username</code> · <code>حذف سکوت @username</code>\n"
            "<code>ضد حذف خاموش</code> · <code>استثنا @username</code> · <code>پاک کردن حافظه</code>\n\n"
            "<b>در هر چت</b>\nریپلای + <code>ذخیره</code> · <code>سلف ترجمه</code> · <code>سلف اطلاعات</code>\n<code>سلف حذف 10</code> · <code>سلف زمان‌دار 30 دقیقه متن</code>\n\n<i>برای پنل دکمه‌ای بنویس: پنل</i>") % (
                on(s["del"]), on(s["edit"]), on(s.get("away")), skip, count, s.get("keep_days", 3))


class Self(X.Plus):
    keyf, keep_ok, defaults = staticmethod(kw_key), staticmethod(keepable), DEFAULTS

    def __init__(self, client, store, me_id, gap=1.5):
        self.cl, self.st, self.me, self.gap = client, store, me_id, gap
        self.q = asyncio.Queue(maxsize=500)
        self.dl = asyncio.Semaphore(2)
        self.tasks = set()
        self.autos = []          # (ts, uid) of the automatic answers of the last 10 minutes
        self.said = {}           # (uid, text) -> ts: a repeated text gets no second answer
        self.shield = {}         # uid -> (ask again at, protected?)
        self.edits = []          # times of the last changes of my own messages
        self.was_away = store.val("was_away", self.away_now(store.conf()))      # survives a restart over the end of the night

    def spawn(self, coro):
        t = asyncio.get_running_loop().create_task(coro)
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    def put(self, text, file=None):
        try:
            self.q.put_nowait((text, file))
        except asyncio.QueueFull:
            LOG.warning("queue full")

    async def post(self, text, file):
        if file and Path(file).exists():
            if len(re.sub(r"<[^>]+>", "", text)) <= 1000:
                await self.cl.send_file("me", file, caption=text, parse_mode="html")
            else:
                await self.cl.send_message("me", text, parse_mode="html", link_preview=False)
                await self.cl.send_file("me", file)
        else:
            await self.cl.send_message("me", text, parse_mode="html", link_preview=False)

    async def sender(self):
        while True:
            text, file = await self.q.get()
            try:
                own = X.emo(text, self.st.val("emoji") if self.st.conf()["p_pack"] else None)       # his own pack, where Telegram has made it
                try:
                    await self.post(own, file)
                except Exception as e:
                    if own == text or getattr(e, "seconds", None):
                        raise
                    LOG.warning("send with own emoji: %s", type(e).__name__)
                    await self.post(text, file)                 # a kept message is never lost because of an emoji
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
        if str(u.id) in s.get("silent", {}) and any(s[k] for k in SWITCHES):     # whole self off: nothing is deleted
            try:
                await m.delete(revoke=False)      # only on my side
            except Exception:
                pass
            return
        if await self.locked(m, u, s):
            return
        self.st.tally("in", u.id, name)
        # 2) keep for anti-delete / anti-edit
        if keepable(m) and str(u.id) not in s["skip"] and (s["del"] or s["edit"]):
            kind = kind_of(m)
            if (kind or m.raw_text) and not await self.protected(u.id):
                self.st.add(m.id, u.id, name, m.raw_text or "", kind, int(m.date.timestamp()))
                size = getattr(getattr(m, "file", None), "size", None) or 0
                cap = (s.get("media_mb") or 10) * 1024 * 1024
                if s["del"] and kind in ("عکس", "ویس", "ویدیو مسیج", "استیکر", "گیف", "ویدیو", "آهنگ", "فایل") and size <= cap:
                    self.spawn(self.fetch(m))
        fresh = time.time() - m.date.timestamp() < FRESH
        away = self.away_now(s) and str(u.id) not in s["skip"]
        if away and fresh and s["away_off"] and await self.online():
            away = False                       # he is here himself
        if await self.private_extras(ev, m, u, name, s, fresh):
            if away:
                self.st.note_sender(u.id, name)
            return
        # 3) keyword reply
        if s.get("kw_on") and m.raw_text:
            hit = self.keyword(m.raw_text)
            if hit:
                if fresh and self.allowed(u.id, norm(m.raw_text)):
                    self.spawn(self.answer(ev, u.id, random.choice(hit), name))
                if away:
                    self.st.note_sender(u.id, name)
                return
        # 4) secretary (away)
        if away:
            self.st.note_sender(u.id, name)
            if fresh:
                self.away(ev, u, name, s)

    @staticmethod
    def away_now(s):
        return int(bool(s["away"] or X.night_now(s, time.time())))

    async def on_service(self, up):
        """a service line in a private chat, from either side: maybe «no forwarding» was switched, so ask again next time"""
        m = getattr(up, "message", None)
        if getattr(m, "action", None):
            self.shield.pop(getattr(m.peer_id, "user_id", None), None)

    async def ask_protected(self, uid):
        from telethon.tl.functions.users import GetFullUserRequest
        f = (await self.cl(GetFullUserRequest(uid))).full_user
        return bool(getattr(f, "noforwards_peer_enabled", False) or getattr(f, "noforwards_my_enabled", False) or getattr(f, "ttl_period", None))

    async def protected(self, uid):
        """content protection of the whole private chat. Asked once in 12 hours; no answer counts as protected."""
        until, yes = self.shield.get(uid, (0, True))
        if time.time() < until:
            return yes
        try:
            yes, wait = await asyncio.wait_for(self.ask_protected(uid), 10), 43200
        except Exception as e:
            yes, wait = True, max(300, getattr(e, "seconds", 0) or 0)
            LOG.warning("protected: %s", type(e).__name__)
        self.shield[uid] = (time.time() + wait, yes)
        return yes

    def _fill(self, t, name):
        return t.replace("{نام}", name).replace("{name}", name)

    def allowed(self, uid, text=None):
        """the account's protection: False when one more automatic answer would be too much. Counts it when True."""
        now = time.time()
        if now < self.st.at("flood"):
            return False
        self.autos = [a for a in self.autos if now - a[0] < 600]
        self.said = {k: t for k, t in self.said.items() if now - t < 600}
        mine = [t for t, x in self.autos if x == uid]
        if sum(now - t < 60 for t, _ in self.autos) >= AUTO_MINUTE or len(mine) >= AUTO_PERSON or (mine and now - mine[-1] < AUTO_GAP):
            return False
        if text is not None:
            if (uid, text) in self.said:
                return False
            self.said[(uid, text)] = now
        self.autos.append((now, uid))
        return True

    async def answer(self, ev, uid, text, name, typing=False):
        """runs beside the message handler, so waiting here never delays the next message"""
        try:
            if typing:
                async with self.cl.action(ev.chat_id, "typing"):
                    await asyncio.sleep(min(4, 1 + len(text) / 40))
            await ev.reply(self._fill(text, name)[:4000], parse_mode=None)
        except Exception as e:
            sec = 86400 if type(e).__name__ == "PeerFloodError" else getattr(e, "seconds", None)     # limited account: a day of rest
            if sec:
                self.st.set_at("flood", time.time() + sec + 5)
            LOG.warning("auto answer: %s", type(e).__name__)

    def keyword(self, raw):
        """the possible answers to this text, or None"""
        key = kw_key(raw)
        if not key:
            return None
        rows = self.st.kw_all()
        hit = next((r for r in rows if r["mode"] == "exact" and r["key"] == key), None) or \
            next((r for r in rows if r["mode"] == "any" and " %s " % r["key"] in " %s " % key), None)
        return [a.strip() for a in (hit["body"] or "").split("|") if a.strip()] or None if hit else None

    def away(self, ev, u, name, s):
        gap = max(5, int(s.get("away_gap") or 30)) * 60
        now = time.time()
        if now - self.st.at("away:%d" % u.id) < gap or now - self.st.at("me:%d" % u.id) < gap:   # answered, or I wrote there myself
            return
        if not self.allowed(u.id):
            return
        self.st.set_at("away:%d" % u.id, now)
        self.spawn(self.answer(ev, u.id, s.get("away_text") or AWAY_DEFAULT, name, bool(s.get("typing"))))

    # ---- secretary report when it was switched off in the panel ----
    def away_report(self):
        rows = self.st.report(clear=True)
        if not rows:
            return ""
        return "<b>در نبودت %d نفر پیام دادند:</b>\n%s" % (len(rows), "\n".join("• %s — %s" % (who(r), clock(r["ts"])) for r in rows))

    def watch_away(self):
        on = self.away_now(self.st.conf())
        if self.was_away and not on:
            t = self.away_report()
            if t:
                self.put(t)
        elif on and not self.was_away:
            self.st.report(clear=True)
        if on != self.was_away or self.st.val("was_away") != on:
            self.st.set_val("was_away", on)
        self.was_away = on

    # ---- profile: clock, rotating name, bio ----
    async def read_profile(self, bio):
        me = await self.cl.get_me()
        cur = {"first": me.first_name or "", "last": me.last_name or ""}
        if bio:
            from telethon.tl.functions.users import GetFullUserRequest
            cur["bio"] = (await self.cl(GetFullUserRequest("me"))).full_user.about or ""
        return cur

    async def write_profile(self, ch):
        from telethon.tl.functions.account import UpdateProfileRequest
        u = await self.cl(UpdateProfileRequest(first_name=ch.get("first"), last_name=ch.get("last"), about=ch.get("bio")))
        return {"first": getattr(u, "first_name", None) or "", "last": getattr(u, "last_name", None) or ""} if u else {}

    async def profile(self):
        """«base» is his own text, «set» the last two texts written here. When the profile shows something else, he changed it
        by hand: that becomes the new base. A function that is switched off gives his own text back."""
        now = time.time()
        s, p = self.st.conf(), self.st.val("prof", {})
        base, done = p.get("base", {}), p.get("set", {})
        want = profile_want(s, base, now)
        fields = [f for f in ("first", "last", "bio") if (f in want and (not done.get(f) or done[f][-1] != want[f])) or (f not in want and f in done)]
        if not fields or now < self.st.at("prof_wait"):
            return
        self.st.set_at("prof_wait", now + PROFILE_GAP)
        try:
            cur = await self.read_profile("bio" in fields)
            for f in fields:
                if cur[f] not in done.get(f, []):
                    base[f] = CLOCK_TAIL.sub("", cur[f]) if f == "last" else cur[f]
                    if f not in want:
                        done.pop(f)              # changed by hand and switched off: nothing to give back
            want = profile_want(s, base, now)
            ch = {}
            for f in fields:
                if f in want:
                    ch[f] = want[f]
                    done[f] = [want[f], cur[f] if cur[f] in done.get(f, []) else None]    # new text first: not confirmed yet, so it is tried again
                elif f in done:
                    ch[f] = base.get(f, "")
            self.st.set_val("prof", {"base": base, "set": done})      # before the change: a crash in between loses nothing
            got = {}
            ch = {f: v for f, v in ch.items() if cur[f] != v and (v or f != "first")}
            if ch:
                got = await self.write_profile(ch) or {}
            for f in fields:
                if f in want:
                    done[f] = [got.get(f, done[f][1]), want[f]]          # Telegram may have stored it slightly different
                else:
                    done.pop(f, None)
                    base.pop(f, None)
            self.st.set_val("prof", {"base": base, "set": done})
        except Exception as e:
            sec = getattr(e, "seconds", None)
            self.st.set_at("prof_wait", now + (sec + 5 if sec else 900))
            LOG.warning("profile: %s", type(e).__name__)

    async def ticker(self):
        while True:
            for f in (self.watch_away, self.profile, self.daily, self.reminders, self.jobs, self.logins):
                try:
                    x = f()
                    if x is not None:
                        await x
                except Exception as e:
                    LOG.warning("tick: %s", type(e).__name__)
            await asyncio.sleep(5)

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
        self.st.tally("edit", r["uid"], r["name"])
        if self.st.conf()["edit"]:
            self.put(edited_card(r, new))

    async def on_delete(self, ev):
        if getattr(ev, "chat_id", None):       # channels and supergroups: not ours
            return
        rows = [r for r in (self.st.get(i) for i in sorted(ev.deleted_ids)) if r]
        on = self.st.conf()["del"]
        for n, r in enumerate(rows):
            self.st.drop(r["msg_id"])
            self.st.tally("del", r["uid"], r["name"])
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
            self.st.set_at("me:%d" % ev.chat_id, time.time())
            self.st.mark_replied(ev.chat_id)
            if ev.chat_id != self.me:
                self.st.tally("out")
        if t == "ذخیره" and ev.is_reply:
            return await self.save(ev)
        if getattr(ev.message, "via_bot_id", None) or getattr(ev.message, "from_scheduled", None):
            return
        if not getattr(ev.message, "fwd_from", None) and time.time() - ev.message.date.timestamp() < FRESH and await self.tools(ev, t):
            return
        if ev.chat_id != self.me and ev.chat_id != self.st.val("panel_chat"):       # the panel's own group counts like Saved Messages
            return
        what = waiting(self.st)
        if what and not (what == "rem" and X.parse_rem(ev.raw_text or "")) and (is_command(t) or (what != "kw" and KW_ADD_RX.match(t))) and not getattr(ev.message, "fwd_from", None):
            self.st.set_val("wait", None)
        elif what:
            return await self.panel_text(ev, what, t)
        if getattr(ev.message, "fwd_from", None):       # someone else's text is never a command
            return
        s = self.st.conf()
        if t in PANEL_WORDS:
            self.st.set_val("wait", None)
            return await self.open_panel(ev, "home")
        if t == "راهنما":
            return await self.open_panel(ev, "help")
        mt = MASTER_RX.match(t)
        if mt:
            on = (mt[1] or mt[2]) in ("روشن", "فعال")
            self.st.update(lambda s: master(s, on))
            return await ev.reply("✅ سلف %s شد." % ("روشن" if on else "خاموش"))
        if t in ("پاک کردن حافظه", "پاکسازی حافظه"):
            return await ev.reply("✅ حافظه پاک شد: %d پیام" % self.st.forget())
        mt = AWAY_RX.match(t)
        if mt:
            on = int(mt[1] == "روشن")
            night = not on and X.night_now(s, time.time())
            self.was_away = self.away_now(self.st.update(lambda s: s.update(away=on, **({"night_on": 0} if night else {}))))
            self.st.set_val("was_away", self.was_away)
            if on:
                self.st.report(clear=True)
                return await ev.reply("✅ منشی روشن شد.")
            rep = self.away_report()
            return await ev.reply("✅ منشی خاموش شد." + (" «منشی شب» هم خاموش شد." if night else "") + "\n" + (rep or "کسی پیام نداد."), parse_mode="html")
        mt = SET_RX.match(t)
        if mt and "=" in ev.raw_text:
            what = {"متن منشی": "away", "بیو": "bio", "امضا": "sign", "پیام اول": "hello"}.get(mt[1], "names")
            err = []
            self.st.update(lambda s: err.append(set_text(s, what, ev.raw_text.split("=", 1)[1])))
            return await ev.reply("❌ " + err[0] if err[0] else "✅ ذخیره شد." + (
                " حالا بنویس: %s روشن" % {"bio": "بیو", "sign": "امضا", "hello": "پیام اول"}.get(what, "نام چرخشی") if what != "away" and not s[what + "_on"] else ""))
        mt = SHORT_DEL_RX.match(t)
        if mt:
            return await ev.reply("✅ میان‌بر پاک شد." if self.st.short_del(norm(mt[1])) else "❌ چنین میان‌بری نبود.")
        if SHORT_ADD_RX.match(t):
            err = apply_text(self.st, "short", ev.raw_text)
            return await ev.reply("❌ " + err if err else "✅ میان‌بر ثبت شد.", parse_mode=None)
        mt = SWITCH_RX.match(t)
        if mt:
            k = next((v for w, v in X.SWITCH.items() if w.replace(" ", "") == mt[1].replace(" ", "")), None) or {"قالب": "fmt_on", "امضا": "sign_on", "ساعت": "clock", "بیو": "bio_on", "نام چرخشی": "names_on"}.get(mt[1], "kw_on")
            on = int(mt[2] == "روشن")
            if on and k in ("bio_on", "names_on", "sign_on") and not s[k[:-3]]:
                return await ev.reply("❌ اول متنش را بنویس: %s" % {"bio_on": "بیو = متن تو", "sign_on": "امضا = متن تو"}.get(k, "نام‌ها = نام اول | نام دوم"))
            self.st.update(lambda s: s.update({k: on}))
            return await ev.reply("✅ %s %s شد." % (mt[1], mt[2]))
        mt = KW_DEL_RX.match(t)
        if mt:
            key = kw_key(mt[1])
            return await ev.reply("✅ پاسخ «%s» پاک شد." % key if self.st.kw_del(key) else "❌ چنین پاسخی نبود.")
        kw = parse_kw(ev.raw_text)
        if kw:
            self.st.kw_add(kw[0], kw[1], "text", kw[2], "")
            return await ev.reply("✅ پاسخ «%s» ثبت شد." % kw[0])
        mt = TOGGLE_RX.match(t)
        if mt:
            self.st.update(lambda s: s.update({"del" if mt[1] == "حذف" else "edit": int(mt[2] == "روشن")}))
            return await ev.reply("✅ ضد %s %s شد." % (mt[1], mt[2]))
        mt = SILENT_RX.match(t)
        if mt:
            u = await self.person(mt[2])
            if u is None:
                return await ev.reply("❌ این کاربر پیدا نشد.")
            on = mt[1] == "سکوت"
            self.st.update(lambda s: s["silent"].update({str(u.id): full_name(u)}) if on else s["silent"].pop(str(u.id), None))
            return await ev.reply("✅ %s %s" % (full_name(u), "بی‌صدا شد؛ پیام‌های تازه‌اش فقط از پیش تو پاک می‌شود." if on else "از سکوت بیرون شد."))
        mt = SKIP_RX.match(t)
        if mt:
            u = await self.person(mt[2])
            if u is None:
                return await ev.reply("❌ این کاربر پیدا نشد.")
            if mt[1] == "استثنا":
                self.st.add_person("skip", u.id, full_name(u))
            else:
                self.st.update(lambda s: s["skip"].pop(str(u.id), None))
            await ev.reply("✅ %s %s." % (full_name(u), "استثنا شد؛ پیام‌هایش نگه داشته نمی‌شود" if mt[1] == "استثنا" else "از استثنا بیرون شد"))

    async def open_panel(self, ev, tab):
        """only a bot may show buttons: his bot hands the panel over (inline mode) and it is posted right here, in Saved Messages"""
        bot = self.st.val("bot")
        if await self.group_panel(ev, tab, bot):
            return
        why = "ربات پنل هنوز روشن نیست."
        if bot:
            try:
                res = await self.cl.inline_query(bot, "panel " + tab)
                if res:
                    x = await res[0].click("me")
                    if tab == "home" and await self.no_own_emoji(x):
                        res = await self.cl.inline_query(bot, "panel " + tab)      # the same panel with ordinary emoji
                        await res[0].click("me")
                    return
                why = "ربات پنل جواب خالی داد."
            except Exception as e:
                LOG.warning("panel: %s", type(e).__name__)
                why = "ربات پنل جواب نداد. چند لحظه بعد دوباره بنویس: پنل"
                if type(e).__name__ == "BotInlineDisabledError":
                    why = "اول یک بار در @BotFather بنویس /setinline، ربات @%s را انتخاب کن و بنویس: panel" % bot
        await ev.reply("❌ پنل باز نشد.\n%s" % esc(why), parse_mode="html")
        await ev.reply(status_card(self.st.conf(), self.st.count()), parse_mode="html")      # the written commands always work

    # ---- the panel in a private group: only there may his bot show his own emoji on buttons ----
    async def panel_group(self, bot):
        """the group «پنل سلف» with nobody but him and his bot; made once"""
        from telethon import utils
        from telethon.tl.functions.channels import CreateChannelRequest, InviteToChannelRequest
        gid = self.st.val("panel_chat")
        if gid and self.st.val("panel_in"):
            return gid
        if time.time() < self.st.at("group_wait"):
            return None
        self.st.set_at("group_wait", time.time() + 3600)       # one try in an hour, whatever happens
        if not gid:
            r = await self.cl(CreateChannelRequest(title="پنل سلف", about="تنظیمات سلف. بنویس: پنل", megagroup=True))
            gid = utils.get_peer_id(r.chats[0])
            self.st.set_val("panel_chat", gid)
        try:
            await self.cl(InviteToChannelRequest(await self.cl.get_input_entity(gid), [await self.cl.get_input_entity(bot)]))
        except Exception as e:
            if type(e).__name__ != "UserAlreadyParticipantError":
                raise
        self.st.set_val("panel_in", 1)
        return gid

    async def only_us(self, gid):
        """the panel shows names and devices: only where nobody else can read it"""
        try:
            c = await self.cl.get_entity(gid)
            if type(c).__name__ == "ChannelForbidden" or getattr(c, "left", False):
                raise ValueError
        except Exception as e:
            LOG.warning("panel group: %s", type(e).__name__)
            if type(e).__name__ in ("ValueError", "ChannelPrivateError", "ChannelInvalidError"):      # he left or deleted it: a new one later
                self.st.set_val("panel_chat", None)
                self.st.set_val("panel_in", None)
            return False
        try:
            alone = not getattr(c, "username", None) and len(await self.cl.get_participants(gid, limit=3)) <= 2
        except Exception as e:
            LOG.warning("panel group members: %s", type(e).__name__)
            return False
        if not alone:
            self.put("⚠️ در گروپ «پنل سلف» کسی غیر از تو و ربات هست، یا گروپ عمومی شده. برای همین پنل در «ذخیره‌شده‌ها» باز شد.")
        return alone

    async def group_panel(self, ev, tab, bot):
        """True when the bot has posted the panel in the group"""
        if not bot or not self.st.conf()["p_group"]:
            return False
        if not self.st.val("premium"):
            if not self.st.val("premium_told"):
                self.st.set_val("premium_told", 1)
                self.put("⚙️ برای ایموجی خودت روی دکمه‌ها، حساب تو باید تلگرام پریمیوم داشته باشد. فعلاً پنل در همین‌جا با ایموجی عادی می‌ماند.")
            return False
        try:
            gid = await self.panel_group(bot)
        except Exception as e:
            LOG.warning("panel group: %s", type(e).__name__)
            self.put("❌ گروپ پنل ساخته نشد (%s). پنل همین‌جا باز می‌شود؛ یک ساعت بعد دوباره امتحان می‌کنم." % esc(type(e).__name__))
            return False
        if not gid or not await self.only_us(gid):
            return False
        n = "%d-%d" % (ev.message.id, time.time_ns())
        self.st.set_val("panel_job", {"n": n, "chat": gid, "tab": tab, "ts": time.time()})
        for _ in range(40):
            await asyncio.sleep(0.2)
            d = self.st.val("panel_done") or {}
            if d.get("n") == n:
                break
        else:
            self.st.set_val("panel_job", None)
            return False
        if not d.get("mid"):
            if d.get("gone"):                 # the bot is not in the group any more: invite it again next time
                self.st.set_val("panel_in", None)
                self.st.set_at("group_wait", 0)
            return False
        if ev.chat_id == gid:
            await ev.delete()
        else:
            await ev.reply('⚙️ پنل در گروپ «پنل سلف» باز شد: <a href="https://t.me/c/%d/%d">باز کردن پنل</a>' % (-gid - 10 ** 12, d["mid"]), parse_mode="html", link_preview=False)
        return True

    async def no_own_emoji(self, x):
        """Telegram may leave his emoji pack off the buttons without an error. Seen once, the panel goes back to ordinary emoji."""
        s = self.st.conf()
        if x is None or not (s["p_pack"] and s["p_icons"] and self.st.val("emoji")) or self.st.val("emoji_ok") is not None:
            return False
        try:
            m = await self.cl.get_messages("me", ids=x.id)
            bs = [k for r in m.reply_markup.rows for k in r.buttons]
        except Exception as e:
            LOG.warning("panel emoji: %s", type(e).__name__)
            return False
        ok = any(getattr(getattr(k, "style", None), "icon", None) for k in bs)
        if not ok and any(k.text.split(" ")[0].rstrip("\ufe0f") in self.st.val("emoji") for k in bs):
            return False                      # this page was made without the pack: nothing learned
        self.st.set_val("emoji_ok", int(ok))
        if not ok:
            self.put("⚙️ تلگرام ایموجی اختصاصی را روی دکمه‌های این پنل قبول نکرد؛ پنل با ایموجی عادی باز شد. در پیام‌های سلف، ایموجی خودت می‌ماند.")
            await self.cl.delete_messages("me", [x.id])
        return not ok

    async def panel_text(self, ev, what, t):
        """the answer to a question of the panel, written in Saved Messages"""
        tab = what + "list" if what in ("kw", "words", "react") else what
        if t == "لغو":
            self.st.set_val("wait", None)
            return await self.open_panel(ev, tab)
        m = ev.message
        if what in ("skip", "silent", "react"):
            fwd = getattr(m, "fwd_from", None)
            who_ = getattr(getattr(m, "contact", None), "user_id", None) or getattr(getattr(fwd, "from_id", None), "user_id", None)
            if not who_ and not fwd:
                x = re.fullmatch(r"(?:https?://)?(?:t\.me/)?(@?\w{4,32}|\d{5,15})", (ev.raw_text or "").strip(), re.ASCII)
                who_ = x and x[1]
            u = await self.person(str(who_)) if who_ else None
            err = "" if u else "این شخص پیدا نشد. یوزرنیمش را مثل @username بنویس، یا مخاطبش را بفرست."
            if u:
                self.st.add_person(what, u.id, full_name(u))
        elif getattr(m, "fwd_from", None):
            return                                 # someone else's text is never a setting
        else:
            err = apply_text(self.st, what, ev.raw_text or "")
        if err:
            return await ev.reply("❌ %s\n\nبرای برگشتن بنویس: لغو" % err, parse_mode=None)
        self.st.set_val("wait", None)
        await self.open_panel(ev, tab)

    async def person(self, t):
        """a real person by @username or number, never a group, a bot or myself"""
        try:
            u = await self.cl.get_entity(int(t) if t.isdigit() else t)
        except Exception:
            return None
        return u if hasattr(u, "first_name") and not getattr(u, "bot", False) and u.id != self.me else None

    # ---- tools for my own messages, in every chat ----
    async def tools(self, ev, t):
        """True when this message was a tool command or was changed here"""
        s = self.st.conf()
        saved = ev.chat_id == self.me
        full, t = t, re.sub(r"^سلف (?=\S)", "", t)
        # outside Saved Messages only «سلف حذف 10» is a command: «ترجمه» or «تاریخ» alone may be meant for the other person or the guard bot
        if not saved and t == full and ev.chat_id == self.st.val("panel_chat"):
            return False                       # answers to the panel stay exactly as he wrote them
        if not saved and t == full:
            return await self.dress(ev, full, s, saved) if any(s[k] for k in SWITCHES) else False
        try:
            mt = DEL_RX.match(t)
            if mt and int(mt[1]):
                await self.delete_mine(ev, min(int(mt[1]), DEL_MAX), saved)
                return True
            mt = LATER_RX.match((ev.raw_text or "").replace("ي", "ی").replace("ك", "ک"))
            if mt and int(mt[2]):
                await self.later(ev, mt)
                return True
            mt = TR_RX.match(t)
            if mt and ev.is_reply and (not mt[1] or mt[1] in LANGS):
                await self.translate(ev, LANGS.get(mt[1], "fa"))
                return True
            if await self.plus_tools(ev, t, saved):
                return True
            if t == "اطلاعات" and ev.is_reply:
                await self.info(ev, saved)
                return True
        except Exception as e:
            LOG.warning("tool: %s", type(e).__name__)
            self.put("❌ این دستور انجام نشد: <code>%s</code>\n%s" % (esc(t[:60]), "تلگرام گفته %d ثانیه صبر کن." % e.seconds if getattr(e, "seconds", None)
                     else "شاید در این چت اجازه نیست."))
            return True
        if waiting(self.st) and saved or not any(s[k] for k in SWITCHES):
            return False
        return await self.dress(ev, full, s, saved)

    async def delete_mine(self, ev, n, saved):
        """my own last n messages of this chat and the command itself"""
        if saved:
            return await ev.reply("❌ اینجا نه؛ یادداشت‌هایت پاک می‌شود. این دستور برای چت‌های دیگر است.")
        ids = [ev.message.id]
        # a private chat has no search by sender: look through the last 1000 messages at most
        look = {"limit": 1000} if ev.is_private else {"limit": n + 1, "from_user": "me"}
        async for m in self.cl.iter_messages(ev.chat_id, **look):
            if m.out and m.id < ev.message.id:
                ids.append(m.id)
            if len(ids) > n:
                break
        await self.cl.delete_messages(ev.chat_id, ids, revoke=True)

    async def later(self, ev, mt):
        """Telegram itself keeps the text until then, so a restart loses nothing; it can be cancelled in the chat's scheduled list"""
        when = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=int(mt[2]) * UNITS[mt[3]])
        remind = mt[1] == "یادآوری"
        if when > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=364):
            return self.put("❌ تا 364 روز می‌شود.")
        text = "⏰ یادآوری\n" + mt[4] if remind else mt[4]
        topic = None if remind else self.topic_of(ev.message)
        await self.cl.send_message("me" if remind else ev.chat_id, text[:4096], schedule=when, parse_mode=None, reply_to=topic)
        if ev.chat_id == self.me:
            return await ev.reply("✅ تنظیم شد برای %s" % clock(when.timestamp()))
        await ev.delete()
        self.put("✅ تنظیم شد برای %s" % clock(when.timestamp()))

    async def translate(self, ev, lang):
        """Telegram's own translation; the command turns into the result"""
        from telethon.tl.functions.messages import TranslateTextRequest
        r = await ev.get_reply_message()
        if r is None or not r.raw_text:
            return self.put("❌ آن پیام متن ندارد.")
        res = await self.cl(TranslateTextRequest(to_lang=lang, peer=await ev.get_input_chat(), id=[r.id]))
        text = "\n".join(x.text for x in res.result).strip()
        await ev.message.edit(text[:4096] or "❌ ترجمه نشد.", parse_mode=None)

    async def info(self, ev, saved):
        r = await ev.get_reply_message()
        u = await r.get_sender() if r else None
        if not saved:
            await ev.delete()
        if u is None or not hasattr(u, "first_name"):
            return self.put("❌ فرستندهٔ این پیام شخص نیست یا پنهان است.")
        self.put("<b>اطلاعات</b>\n👤 %s\n<b>عدد:</b> <code>%d</code>\n<b>یوزرنیم:</b> %s\n<b>پریمیوم:</b> %s\n<b>ربات:</b> %s" % (
            who({"uid": u.id, "name": full_name(u)}), u.id, "@" + u.username if getattr(u, "username", None) else "ندارد",
            "دارد" if getattr(u, "premium", False) else "ندارد", "بله" if getattr(u, "bot", False) else "نه"))

    async def dress(self, ev, t, s, saved):
        """shortcut, style and signature: the message I just sent is changed in place"""
        m, raw = ev.message, ev.raw_text or ""
        if m.media or not t or is_command(t):
            return False
        body = self.st.short_get(t)
        if body is None and raw.count("/") > 1 and not getattr(m, "entities", None):      # «خانهٔ ما: /ادرس/»
            new = re.sub(r"(?<![\w/:.])/([^/\n]{1,40})/(?![\w/])", lambda x: self.st.short_get(norm(x[1])) or x[0], raw)
            body = new if new != raw else None
        tr = s["autotr"].get(str(ev.chat_id)) if s["autotr_on"] and body is None and not getattr(m, "entities", None) and not raw.startswith(("/", ".", "!")) else None
        if tr:
            if self.may_edit():
                self.spawn(self.quiet("autotr", self.auto_translate(m, raw, tr.split("|")[0])))
            return True
        plain = not (saved or getattr(m, "entities", None) or raw.startswith(("/", ".", "!")) or (s["own_scope"] == "pv" and not ev.is_private))
        fmt, sign = plain and s["fmt_on"], plain and s["sign_on"] and s["sign"]
        if body is None and not fmt and not sign:
            return False
        if body is None and getattr(await ev.get_chat(), "bot", False):      # a bot must get exactly what I wrote
            return False
        if not self.may_edit():
            return False
        text = (body if body is not None else raw).strip()
        size = tg_len(text)
        if sign:
            text += "\n\n" + s["sign"]
        if tg_len(text) > 4096:
            return False
        self.spawn(self.change_mine(m, text, size, FORMATS.get(s["fmt"], FORMATS["bold"])[1] if fmt else ""))
        return True

    def may_edit(self):
        now = time.time()
        self.edits = [x for x in self.edits if now - x < 60]
        if len(self.edits) >= EDIT_MINUTE or now < self.st.at("edit_flood"):
            return False
        self.edits.append(now)
        return True

    async def change_mine(self, m, text, size, style):
        """the style covers the text, not the signature. Entities instead of HTML: telethon's parser does not know «spoiler»"""
        from telethon.tl import types
        try:
            await m.edit(text, parse_mode=None, formatting_entities=[getattr(types, "MessageEntity" + style)(0, size)] if style else [])
        except Exception as e:
            if getattr(e, "seconds", None):
                self.st.set_at("edit_flood", time.time() + e.seconds + 5)
            LOG.warning("edit: %s", type(e).__name__)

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
    """0 logged in, 1 not logged in, 2 Telegram not reached"""
    if not (STATE / "api.json").exists():
        return 1
    cl = make_client()
    try:
        await asyncio.wait_for(cl.connect(), 60)
        return 0 if await cl.is_user_authorized() else 1
    except Exception as e:                # no answer from Telegram says nothing about the login
        LOG.warning("check: %s", type(e).__name__)
        return 2
    finally:
        await cl.disconnect()


async def run():
    from telethon import events
    from telethon.tl.types import UpdateNewMessage
    cl = make_client()
    await cl.connect()
    if not await cl.is_user_authorized():
        LOG.error("not logged in")
        return 1
    me = await cl.get_me()
    (STATE / "owner.txt").write_text(str(me.id))     # the control bot reads this to answer only the owner
    b = Self(cl, Store(STATE / "self.db"), me.id)
    b.st.set_val("premium", bool(getattr(me, "premium", False)))
    cl.add_event_handler(b.on_service, events.Raw(UpdateNewMessage))      # NewMessage never shows service lines
    cl.add_event_handler(b.on_private, events.NewMessage(incoming=True, func=lambda e: e.is_private))
    cl.add_event_handler(b.on_edit, events.MessageEdited(func=lambda e: e.is_private))
    cl.add_event_handler(b.on_delete, events.MessageDeleted())
    cl.add_event_handler(b.on_out, events.NewMessage(outgoing=True))
    cl.add_event_handler(b.on_group, events.NewMessage(incoming=True, func=lambda e: e.is_group))
    b.spawn(b.sender())
    b.spawn(b.cleaner())
    b.spawn(b.ticker())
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
