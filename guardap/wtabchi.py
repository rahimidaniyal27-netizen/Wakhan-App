"""WAKHAN anti-tabchi (spam self-bots): scored signals across all Wakhan groups.

score >= 80  -> ban (+ delete messages) in every Wakhan group the account was seen in, Wakhan tabchi list 30 days
score 50-79  -> delete message, mute 24 h in this group, watch 48 h, private report to admins with buttons
score 25-49  -> watch 48 h: links / forwards / mentions are deleted silently

Signals count once per kind inside 24 h (the strongest one), except admin marks, which add up per group.
Helper signals (name, account age, empty profile) are only added on top of a real signal.
Admins, the group's exempt list, whitelisted people, bots, channels and staff are never scored.

v2 (face control + fingerprints, modelled on the big anti-spam bots): the global spammer database (api.lols.bot) at the door and on a
newcomer's first ad, joins through shared chat folders, bots added by members (removed), custom-emoji spam, referral links to bots
(deleted + 10 min silence), machine-speed posting across groups, and «hot» ads several accounts spread at once (every sender scored).
Settings (g["s"]): tb_lols, tb_folder, tb_nobots, tb_selfpromo, tb_emoji, tb_ocr (all default on), tb_uidmax (0 = off).
image_text(bot, m, g, text) — called by wkhyper.branch with the OCR text of a newcomer's photo (ads rendered as pictures).
on_edited(m, g) — the edited-message path (a harmless text edited into an ad).
"""
import asyncio, hashlib, html, logging, re, time, unicodedata
from collections import OrderedDict, deque

from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup as KM, InlineKeyboardButton as KB

VERSION = "tabchi-v2.1"
LOG = logging.getLogger("wakhan.tabchi")
APP = None
WINDOW = 86400
BAN_AT, MUTE_AT, WATCH_AT = 80, 50, 25
BLACK_DAYS, WATCH_HOURS, MUTE_HOURS = 30, 48, 24
ANON_ADMIN = 1087968824
NEW_ID = 8_900_000_000          # ids above this were created in the last months (helper signal only)

POINTS = {"dup": 60, "promo": 45, "adult": 60, "adds": 60, "hop": 40, "hop_day": 60, "hit_run": 50,
          "bio": 50, "reports": 40, "admin_mark": 50, "staff_mark": 100, "name": 20, "fresh": 15, "empty": 10,
          "lols": 100, "lols_warn": 40, "folder": 45, "machine": 40, "hot": 60, "emoji": 45, "ocr": 45}
REASON = {"dup": "یک پیام را در چند گروپ واخان فرستاد", "promo": "تازه‌وارد و پیام تبلیغی (لینک/آیدی/فوروارد)",
          "adult": "تبلیغ جنسی یا چت ناشناس", "adds": "اد کردن دسته‌جمعی اعضا", "hop": "پیوستن پشت‌سرهم به چند گروپ",
          "hop_day": "پیوستن به گروپ‌های زیاد در یک روز", "hit_run": "پیوست و زود بیرون شد (در چند گروپ)",
          "bio": "بیو تبلیغاتی", "reports": "گزارش چند عضو فعال", "admin_mark": "ادمین گروپ تبچی تشخیص داد",
          "staff_mark": "تیم واخان تبچی تشخیص داد", "name": "اسم تبلیغاتی", "fresh": "حساب خیلی تازه",
          "empty": "بدون عکس و یوزرنیم", "lols": "در پایگاه جهانی اسپمرها (LolsBot) ثبت است", "lols_warn": "سابقهٔ مشکوک در پایگاه جهانی اسپمرها",
          "folder": "از طریق پوشهٔ مشترک چت‌ها وارد شد (روش رایج تبچی‌ها)", "machine": "با سرعت ماشین در چند گروپ پیام داد",
          "hot": "همان تبلیغی که چند حساب دیگر همین حالا پخش می‌کنند", "emoji": "اسپم ایموجی سفارشی", "ocr": "تبلیغِ نوشته‌شده روی عکس"}
HELPERS = ("name", "fresh", "empty")
LOLS_URL = "https://api.lols.bot/account?id=%d"
LOLS_TTL = 6 * 3600
LOLS = OrderedDict()       # uid -> (ts, banned, spam_factor)
LOLS_STATE = {"errors": 0, "off_until": 0.0, "calls": 0, "hits": 0}
POSTS = {}                 # uid -> deque[(ts, cid)]  (machine-speed posting across groups)
HOT = OrderedDict()        # content key -> ts  (an ad several accounts are spreading right now)
HOT_TTL = 6 * 3600
EMOJI_RX = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F900-\U0001F9FF\U0001F1E6-\U0001F1FF]")
REFBOT_RX = re.compile(r"t\.me/([A-Za-z0-9_]{3,}bot)\?start", re.I)

PROMO_RX = re.compile(
    r"(عضو\s*شو|عضویت|جوین|join|لینک\s*(?:در|تو)\s*بیو|link\s*in\s*bio|پیوی|پی\s*وی|دایرکت|چت\s*ناشناس|دوست\s*یابی|"
    r"همسر\s*یابی|صیغه|کسب\s*درآمد|درآمد\s*دلاری|سیگنال|فارکس|forex|بت\s*فوروارد|شرط\s*بندی|کازینو|casino|"
    r"ممبر|فالوور|فالور|افزایش\s*ممبر|تبلیغ|vip|airdrop|ایردراپ|crypto|کریپتو|تتر\s*رایگان|free\s*money|"
    r"invest|سرمایه\s*گذاری|بیا\s*(?:گروه|گروپ|کانال)|کانال\s*ما)", re.I)
NAME_RX = re.compile(r"(t\.me/|telegram\.me|https?://|www\.|@\w{4,}|ممبر|فالوور|تبلیغ|سکس|vip|casino|crypto|signal|"
                     r"member|follower|بت|کازینو|سیگنال)", re.I)

DUP = OrderedDict()        # content key -> deque[(ts, uid, cid, promo)]
SCORES = {}                # uid -> {kind: (ts, pts, cid)} ; admin marks: kind "admin_mark:<cid>"
JOINS = {}                 # uid -> deque[(ts, cid)]
JOINED = OrderedDict()     # (cid, uid) -> ts
LEFT_FAST = {}             # uid -> {cid: ts}
ADDS = {}                  # (cid, adder) -> deque[ts]
REPORTS = {}               # (cid, target) -> {reporter: ts}
ACTED = OrderedDict()      # (uid, level) -> ts   (no repeated punishments / reports)
CACHE = {"t": 0, "black": {}, "white": set(), "watch": {}}
router = Router()


# ---------------- storage ----------------
def setup(app):
    global APP
    APP = app
    with app["db"]() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS wk_tb_black(user_id INTEGER PRIMARY KEY, until INTEGER, reason TEXT, ts INTEGER);
        CREATE TABLE IF NOT EXISTS wk_tb_white(user_id INTEGER, chat_id INTEGER, until INTEGER, PRIMARY KEY(user_id, chat_id));
        CREATE TABLE IF NOT EXISTS wk_tb_watch(user_id INTEGER PRIMARY KEY, until INTEGER);
        CREATE TABLE IF NOT EXISTS wk_tb_bans(user_id INTEGER, chat_id INTEGER, ts INTEGER, PRIMARY KEY(user_id, chat_id));
        """)


def _reload(force=False):
    now = time.time()
    if not force and now - CACHE["t"] < 60:
        return
    with APP["db"]() as c:
        CACHE["black"] = {r[0]: r[1] for r in c.execute("select user_id, until from wk_tb_black where until>?", (int(now),))}
        CACHE["white"] = {(r[0], r[1]) for r in c.execute("select user_id, chat_id from wk_tb_white where until>?", (int(now),))}
        CACHE["watch"] = {r[0]: r[1] for r in c.execute("select user_id, until from wk_tb_watch where until>?", (int(now),))}
    CACHE["t"] = now


def blacklisted(uid):
    _reload()
    return CACHE["black"].get(uid, 0) > time.time()


def whitelisted(uid, cid):
    _reload()
    return (uid, 0) in CACHE["white"] or (uid, cid) in CACHE["white"]


def watched(uid):
    _reload()
    return CACHE["watch"].get(uid, 0) > time.time()


def _put(table, sql, args):
    with APP["db"]() as c:
        c.execute(sql, args)
    CACHE["t"] = 0


def _bound(d, n=20000):
    while len(d) > n:
        d.popitem(last=False) if isinstance(d, OrderedDict) else d.pop(next(iter(d)))


# ---------------- who is protected ----------------
def mode(g):
    if not g["s"].get("tabchi", 1):
        return "off"
    v = g["s"].get("tabchi_mode", "auto")
    return v if v in ("auto", "report") else "auto"


def _staff(uid):
    try:
        return APP["OWNER"] == uid or APP["_ws"].is_staff(uid)
    except Exception:
        return APP["OWNER"] == uid


async def _protected(bot, g, user):
    uid = user.id
    if user.is_bot or uid in (APP["ME"]["id"], ANON_ADMIN, 777000) or _staff(uid):
        return True
    if uid in (g["s"].get("exempt") or []) or whitelisted(uid, g["id"]):
        return True
    try:
        return await APP["is_admin"](bot, g["id"], uid)
    except Exception:
        return True


async def _right(bot, cid, uid):
    """non-staff admins need Telegram's own 'restrict members' right to ban through Wakhan"""
    if _staff(uid):
        return True
    f = APP.get("admin_right")
    return True if f is None else await f(bot, cid, uid, "can_restrict_members")


def _on(g):
    return mode(g) != "off" and APP["active"](g)


def _opt(g, key, default=1):
    try:
        return int(g["s"].get(key, default) if g["s"].get(key) is not None else default)
    except (TypeError, ValueError):
        return default


async def lols_check(uid):
    """global spammer database (api.lols.bot, keyless). -> (banned, spam_factor) ; (False, 0) when unknown or unreachable (fail-open)"""
    now = time.time()
    hit = LOLS.get(uid)
    if hit and now - hit[0] < LOLS_TTL:
        return hit[1], hit[2]
    if now < LOLS_STATE["off_until"]:
        return False, 0.0
    banned, factor = False, 0.0
    try:
        import aiohttp
        LOLS_STATE["calls"] += 1
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4)) as sess:
            async with sess.get(LOLS_URL % int(uid), headers={"User-Agent": "WakhanGuard/2"}) as r:
                d = await r.json(content_type=None)
        if isinstance(d, dict) and d.get("ok") is not False:
            banned = d.get("banned") is True
            try:
                factor = float(d.get("spam_factor") or 0.0)
            except (TypeError, ValueError):
                factor = 0.0
            if factor <= 1.0:
                factor *= 100.0
            LOLS_STATE["errors"] = 0
            if banned:
                LOLS_STATE["hits"] += 1
        else:
            raise ValueError("bad answer")
    except asyncio.CancelledError:
        raise
    except Exception as e:  # noqa: BLE001
        LOLS_STATE["errors"] += 1
        if LOLS_STATE["errors"] >= 3:
            LOLS_STATE["off_until"] = now + 600
            LOG.info("lols.bot unreachable (%s): paused 10 min", type(e).__name__)
        return False, 0.0
    LOLS[uid] = (now, banned, factor)
    LOLS.move_to_end(uid)
    _bound(LOLS, 50000)
    return banned, factor


async def _reputation(bot, g, user, cid):
    """lols.bot verdict into the score (once per 6 h per account). True when it says «banned»"""
    if not _opt(g, "tb_lols", 1):
        return False
    banned, factor = await lols_check(user.id)
    if banned:
        _add(user.id, "lols", cid)
        return True
    if factor >= 80:
        _add(user.id, "lols_warn", cid)
    return False


# ---------------- scoring ----------------
def _add(uid, kind, cid, pts=None):
    now = time.time()
    s = SCORES.setdefault(uid, {})
    for k in [k for k, v in s.items() if now - v[0] > WINDOW]:
        s.pop(k)
    pts = POINTS[kind.split(":")[0]] if pts is None else pts
    old = s.get(kind)
    if not old or old[1] <= pts:
        s[kind] = (now, pts, cid)
    if len(SCORES) > 30000:
        for k in list(SCORES)[:5000]:
            SCORES.pop(k, None)


def score(uid):
    now = time.time()
    s = SCORES.get(uid, {})
    live = {k: v for k, v in s.items() if now - v[0] <= WINDOW and not k.startswith("_")}
    base = sum(v[1] for k, v in live.items() if k.split(":")[0] not in HELPERS)
    helper = sum(v[1] for k, v in live.items() if k.split(":")[0] in HELPERS)
    return base + (helper if base >= WATCH_AT else 0), base


def reasons(uid):
    now = time.time()
    s = SCORES.get(uid, {})
    out = []
    for k, v in sorted(s.items(), key=lambda x: -x[1][1]):
        if now - v[0] <= WINDOW and not k.startswith("_"):
            k0 = k.split(":")[0]
            if k0 in HELPERS and score(uid)[1] < WATCH_AT:
                continue
            out.append("%s (+%d)" % (REASON.get(k0, k0), v[1]))
    return out


async def _helpers(bot, user, cid):
    nm = (user.first_name or "") + " " + (user.last_name or "")
    letters = sum(ch.isalpha() for ch in nm)
    symbols = len(EMOJI_RX.findall(nm)) + sum(1 for ch in nm if unicodedata.category(ch) in ("So", "Sk", "Cf") and ch not in "\u200c\u200d")
    if NAME_RX.search(nm) or len(re.findall(r"\d", nm)) >= 7 or symbols >= 4 or (symbols >= 2 and symbols > letters):
        _add(user.id, "name", cid)
    if user.id >= NEW_ID:
        _add(user.id, "fresh", cid)
    if not user.username:
        try:
            ph = await bot.get_user_profile_photos(user.id, limit=1)
            if not ph.total_count:
                _add(user.id, "empty", cid)
        except Exception:
            pass


# ---------------- text helpers ----------------
def _norm(text):
    t = unicodedata.normalize("NFKC", text or "").casefold()
    t = t.translate(str.maketrans({"ي": "ی", "ك": "ک", "\u200c": " ", "ـ": ""}))
    t = re.sub(r"[\d۰-۹٠-٩]+", "0", t)
    t = re.sub(r"[^\w:/.@]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _fwd_key(m):
    o = getattr(m, "forward_origin", None)
    if not o:
        return None
    ch = getattr(o, "chat", None) or getattr(o, "sender_chat", None)
    if ch is not None:
        return "fwd:%s:%s" % (ch.id, getattr(o, "message_id", "") or "")
    su = getattr(o, "sender_user", None)
    return "fwdu:%s:%s" % (su.id if su else getattr(o, "sender_user_name", "?"), int(getattr(o, "date", 0).timestamp()) if getattr(o, "date", None) else 0)


def _promo(m, text):
    """returns (is_promo, is_adult)"""
    adult = False
    try:
        import wprofile_guard as P
        ev = P.evidence(text, "message")
        adult = bool(ev)
    except Exception:
        pass
    link = False
    try:
        link = APP["has_link"](m) or APP["has_tg"](m)
    except Exception:
        pass
    o = getattr(m, "forward_origin", None)
    from_channel = bool(o and getattr(o, "type", "") == "channel")
    buttons = bool(getattr(m, "reply_markup", None) and any(
        getattr(b, "url", None) for row in (m.reply_markup.inline_keyboard or []) for b in row))
    return bool(adult or link or from_channel or buttons or PROMO_RX.search(text or "")), adult


def _custom_emoji(m):
    ents = list(getattr(m, "entities", None) or []) + list(getattr(m, "caption_entities", None) or [])
    return sum(1 for e in ents if getattr(e, "type", "") == "custom_emoji")


def _refbot(m, text):
    """a referral link to a bot (t.me/xxxbot?start=…) in the text or in the link entities; the bot's own links are fine"""
    me = ((APP.get("ME") or {}).get("username") or "").lower()
    cands = [text or ""]
    for e in list(getattr(m, "entities", None) or []) + list(getattr(m, "caption_entities", None) or []):
        if getattr(e, "url", None):
            cands.append(e.url)
    for t in cands:
        for mm in REFBOT_RX.finditer(t or ""):
            if mm.group(1).lower() != me:
                return True
    return False


def _media_key(m):
    """one key for the same sticker / photo / video / animation re-sent across groups (file_unique_id)"""
    for attr in ("sticker", "animation", "video", "document", "audio", "voice"):
        o = getattr(m, attr, None)
        if o is not None and getattr(o, "file_unique_id", None):
            return "m:" + o.file_unique_id
    ph = getattr(m, "photo", None)
    if ph:
        return "m:" + ph[-1].file_unique_id
    return None


def _newcomer(cid, uid):
    ts = JOINED.get((cid, uid))
    if ts and time.time() - ts < WINDOW:
        return True
    try:
        with APP["db"]() as c:
            r = c.execute("select msgs from xp where chat_id=? and user_id=?", (cid, uid)).fetchone()
        return not r or (r[0] or 0) < 3
    except Exception:
        return False


# ---------------- actions ----------------
def _kb(uid, cid, level):
    if level == "ban":
        return KM(inline_keyboard=[[KB(text="❌ اشتباه بود، آزاد کن", callback_data="tbc:f:%d:%d" % (uid, cid))]])
    return KM(inline_keyboard=[[KB(text="✅ تبچی است، بن کن", callback_data="tbc:b:%d:%d" % (uid, cid)),
                                KB(text="❌ کاربر عادی است", callback_data="tbc:f:%d:%d" % (uid, cid))]])


async def _report(bot, g, user, level, total, extra=""):
    cid = g["id"]
    what = {"ban": "⛔️ بن شد و به لیست تبچی واخان رفت (30 روز)", "mute": "🔇 پیامش حذف و 24 ساعت سکوت شد",
            "report": "👁 فقط گزارش (حالت گزارش این گروپ)"}[level]
    text = ("🛡 <b>ضد تبچی واخان</b>\n👥 %s\n👤 <a href=\"tg://user?id=%d\">%s</a> — <code>%d</code>\n%s\n"
            "📊 امتیاز: <b>%d</b>\n<blockquote>%s</blockquote>%s") % (
        html.escape(g.get("title", str(cid))[:50]), user.id, html.escape((user.first_name or "User")[:40]), user.id,
        what, total, "\n".join(html.escape(r) for r in reasons(user.id)[:6]), extra)
    rec = set()
    try:
        rec = {a.user.id for a in await bot.get_chat_administrators(cid) if not a.user.is_bot}
    except Exception:
        pass
    if APP.get("OWNER"):
        rec.add(APP["OWNER"])
    kb = _kb(user.id, cid, "ban" if level == "ban" else "mute")
    for r in sorted(rec)[:30]:
        try:
            await bot.send_message(r, text, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
        except Exception:
            pass


async def _ban_in(bot, cid, uid):
    try:
        g = APP["group"](cid)
        if mode(g) != "auto" or not APP["active"](g) or whitelisted(uid, cid):
            return False
        if await APP["is_admin"](bot, cid, uid) or uid in (g["s"].get("exempt") or []):
            return False
        await bot.ban_chat_member(cid, uid, revoke_messages=True)
        _put("wk_tb_bans", "insert or replace into wk_tb_bans values(?,?,?)", (uid, cid, int(time.time())))
        return True
    except Exception as e:
        LOG.info("tabchi ban %s in %s: %s", uid, cid, type(e).__name__)
        return False


def _seen_in(uid):
    cids = {c for _, c in JOINS.get(uid, ())}
    for (c, u) in list(JOINED.keys()):
        if u == uid:
            cids.add(c)
    try:
        with APP["db"]() as c:
            cids |= {r[0] for r in c.execute("select chat_id from profile_members where user_id=?", (uid,))}
    except Exception:
        pass
    return cids


async def decide(bot, g, user, mid=None):
    """apply the current score of user; returns 'ban', 'mute', 'watch' or None"""
    cid = g["id"]
    total, base = score(user.id)
    if base < WATCH_AT:
        return None
    if total < BAN_AT and not SCORES.get(user.id, {}).get("_helpers_done"):
        SCORES.setdefault(user.id, {})["_helpers_done"] = (time.time(), 0, cid)
        await _helpers(bot, user, cid)
        total, base = score(user.id)
    lg_mode = mode(g)
    now = time.time()
    if total >= BAN_AT:
        level = "ban"
    elif total >= MUTE_AT:
        level = "mute"
    else:
        level = "watch"
    key = (user.id, level, cid if level != "ban" else 0)
    if now - ACTED.get(key, 0) < 3600:
        if level != "watch" and mid:
            await APP["_del"](bot, cid, mid)
        return level
    ACTED[key] = now
    _bound(ACTED, 5000)
    if level == "watch":
        _put("wk_tb_watch", "insert or replace into wk_tb_watch values(?,?)", (user.id, int(now) + WATCH_HOURS * 3600))
        APP["logit"](cid, user.id, "tabchi", "watch %d: %s" % (total, "; ".join(reasons(user.id))[:150]))
        return level
    if lg_mode == "report":
        await _report(bot, g, user, "report", total)
        APP["logit"](cid, user.id, "tabchi", "report %d" % total)
        return "report"
    if level == "mute":
        if mid:
            await APP["_del"](bot, cid, mid)
        try:
            await APP["restrict"](bot, cid, user.id, MUTE_HOURS * 3600)
        except Exception as e:
            LOG.info("tabchi mute: %s", type(e).__name__)
        _put("wk_tb_watch", "insert or replace into wk_tb_watch values(?,?)", (user.id, int(now) + WATCH_HOURS * 3600))
        APP["logit"](cid, user.id, "tabchi", "mute %d: %s" % (total, "; ".join(reasons(user.id))[:150]))
        await APP["notice"](bot, cid, "🔇 %s به خاطر رفتار تبچی 24 ساعت سکوت شد" % APP["name_of"](user), 20)
        await _report(bot, g, user, "mute", total)
        return level
    # ban everywhere it was seen
    _put("wk_tb_black", "insert or replace into wk_tb_black values(?,?,?,?)",
         (user.id, int(now) + BLACK_DAYS * 86400, "; ".join(reasons(user.id))[:300], int(now)))
    if mid:
        await APP["_del"](bot, cid, mid)
    done = [cid] if await _ban_in(bot, cid, user.id) else []
    for other in list(_seen_in(user.id) - {cid})[:60]:
        if await _ban_in(bot, other, user.id):
            done.append(other)
        await asyncio.sleep(0.05)
    APP["logit"](cid, user.id, "tabchi", "ban %d in %d groups: %s" % (total, len(done), "; ".join(reasons(user.id))[:150]))
    await APP["notice"](bot, cid, "🛡 تبچی شناسایی و بن شد: %s" % APP["name_of"](user), 20)
    await _report(bot, g, user, "ban", total, "\n🚫 بن در %d گروپ واخان" % len(done))
    return level


# ---------------- events ----------------
async def on_message(m, g):
    """called for every non-admin group message; True = message handled (deleted / user removed)"""
    if not _on(g) or not m.from_user or m.sender_chat:
        return False
    bot, user, cid = m.bot, m.from_user, g["id"]
    if await _protected(bot, g, user):
        return False
    if blacklisted(user.id):
        await APP["_del"](bot, cid, m.message_id)
        if mode(g) == "auto":
            await _ban_in(bot, cid, user.id)
        return True
    text = (m.text or m.caption or "")
    # member reports: reply «تبچی»
    if m.reply_to_message and m.reply_to_message.from_user and _norm(text) in ("تبچی", "tabchi"):
        await _member_report(m, g)
        return True
    promo, adult = _promo(m, text)
    now = time.time()
    newcomer = _newcomer(cid, user.id)
    # referral links to bots (t.me/xxxbot?start=…): self-promotion — gone at once, 10 minutes of silence
    if _opt(g, "tb_selfpromo", 1) and _refbot(m, text):
        await APP["_del"](bot, cid, m.message_id)
        try:
            await APP["restrict"](bot, cid, user.id, 600)
        except Exception as e:
            LOG.info("tabchi refbot mute: %s", type(e).__name__)
        APP["logit"](cid, user.id, "tabchi", "refbot link deleted, 10 min mute")
        if newcomer:
            _add(user.id, "promo", cid)
            await decide(bot, g, user)
        return True
    # custom-emoji spam (10+ custom emoji in one message)
    if _opt(g, "tb_emoji", 1) and _custom_emoji(m) >= 10:
        await APP["_del"](bot, cid, m.message_id)
        _add(user.id, "emoji", cid)
        APP["logit"](cid, user.id, "tabchi", "custom emoji spam deleted")
        await decide(bot, g, user)
        return True
    # machine speed: the same account posting in 3+ Wakhan groups inside one minute
    pq = POSTS.setdefault(user.id, deque(maxlen=40))
    pq.append((now, cid))
    if len(POSTS) > 30000:
        for k in list(POSTS)[:5000]:
            POSTS.pop(k, None)
    if len({c for t, c in pq if now - t <= 60}) >= 3:
        _add(user.id, "machine", cid)
    key = _fwd_key(m)
    nt = _norm(text)
    if not key and (len(nt) >= 20 or (promo and len(nt) >= 8)):
        key = "t:" + hashlib.blake2b(nt.encode(), digest_size=12).hexdigest()
    if not key:
        key = _media_key(m)
    if key:
        _fingerprint(bot, user, cid, key, promo, newcomer, nt, now)
    if promo and newcomer:
        _add(user.id, "adult" if adult else "promo", cid)
        if "lols" not in SCORES.get(user.id, {}):
            await _reputation(bot, g, user, cid)
    level = await decide(bot, g, user, m.message_id)
    if level in ("ban", "mute"):
        return True
    if watched(user.id) and mode(g) == "auto":
        o = getattr(m, "forward_origin", None)
        link = False
        try:
            link = APP["has_link"](m) or APP["has_tg"](m)
        except Exception:
            pass
        if o or link:
            await APP["_del"](bot, cid, m.message_id)
            return True
    return False


def _fingerprint(bot, user, cid, key, promo, newcomer, nt, now):
    """the same content across groups / accounts: dup for one account, «hot» for an ad several accounts spread at once"""
    dq = DUP.setdefault(key, deque(maxlen=200))
    dq.append((now, user.id, cid, promo))
    DUP.move_to_end(key)
    _bound(DUP, 20000)
    recent = [x for x in dq if now - x[0] <= 900]
    mine = [x for x in recent if x[1] == user.id]
    hot = HOT.get(key, 0) and now - HOT[key] <= HOT_TTL
    if hot:
        _add(user.id, "hot", cid)
    # the same ad in 2+ groups; plain long texts only count for newcomers (a greeting in two groups is normal)
    if len({x[2] for x in mine}) >= 2 and (any(x[3] for x in mine) or (len(nt) >= 80 and newcomer)):
        _add(user.id, "dup", cid)
    if promo:
        posters = {x[1] for x in recent if x[3]}
        chats = {x[2] for x in recent if x[3]}
        if len(posters) >= 3 and len(chats) >= 2:
            if not hot:                                       # several accounts spread this ad right now: remember it, act on all of them
                HOT[key] = now
                HOT.move_to_end(key)
                _bound(HOT, 5000)
                asyncio.ensure_future(_act_on_hot(bot, [(u_, c_) for _t, u_, c_, _p in recent if u_ != user.id and _p]))
            _add(user.id, "hot" if not newcomer else "dup", cid, None if not newcomer else 40)


OCR_AD_RX = re.compile(r"(t\.me/|telegram\.me|https?://|www\.|@[a-z0-9_]{4,}|(?<!\d)\d{9,13}(?!\d)|whatsapp|واتساپ|واتس\s*اپ)", re.I)


async def image_text(bot, m, g, text):
    """text that was read off a photo (OCR) — an ad rendered as a picture scores like a typed ad. True = acted"""
    try:
        if not _on(g) or not m.from_user or m.sender_chat or not _opt(g, "tb_ocr", 1):
            return False
        user, cid = m.from_user, g["id"]
        if await _protected(bot, g, user):
            return False
        nt = _norm(text)
        if len(nt) < 8:
            return False
        adult = False
        try:
            import wprofile_guard as PG
            adult = bool(PG.evidence(text, "message"))
        except Exception:
            pass
        promo = bool(adult or OCR_AD_RX.search(nt) or PROMO_RX.search(nt) or _refbot(m, text))
        now = time.time()
        newcomer = _newcomer(cid, user.id)
        key = "o:" + hashlib.blake2b(nt.encode(), digest_size=12).hexdigest()
        if len(nt) >= 20 or promo:
            _fingerprint(bot, user, cid, key, promo, newcomer, nt, now)
        if promo and newcomer:
            _add(user.id, "adult" if adult else "ocr", cid)
        if score(user.id)[1] < WATCH_AT:
            return False
        lvl = await decide(bot, g, user, m.message_id)
        return lvl in ("ban", "mute")
    except asyncio.CancelledError:
        raise
    except Exception as e:  # noqa: BLE001
        LOG.info("tabchi image_text: %s", type(e).__name__)
        return False


async def _act_on_hot(bot, pairs):
    """the earlier senders of an ad that just turned «hot»: score them and apply the verdict where they posted (at most 10)"""
    seen = set()
    for u_, c_ in pairs:
        if u_ in seen:
            continue
        seen.add(u_)
        if len(seen) > 10:
            break
        _add(u_, "hot", c_)
        try:
            g_ = APP["group"](c_)
            member = await bot.get_chat_member(c_, u_)
            user = getattr(member, "user", None)
            if user is None or await _protected(bot, g_, user):
                continue
            await decide(bot, g_, user)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            LOG.info("tabchi hot: %s", type(e).__name__)
        await asyncio.sleep(0.05)


async def on_edited(m, g):
    """an edited message runs through the same checks (a harmless text edited into an ad a minute later)"""
    try:
        return await on_message(m, g)
    except asyncio.CancelledError:
        raise
    except Exception as e:  # noqa: BLE001
        LOG.info("tabchi edited: %s", type(e).__name__)
        return False


async def _member_report(m, g):
    bot, cid = m.bot, g["id"]
    target, rep = m.reply_to_message.from_user, m.from_user
    await APP["_del"](bot, cid, m.message_id)
    if target.is_bot or target.id == rep.id or await _protected(bot, g, target):
        return
    try:
        with APP["db"]() as c:
            r = c.execute("select msgs from xp where chat_id=? and user_id=?", (cid, rep.id)).fetchone()
        if not r or (r[0] or 0) < 30:
            return
    except Exception:
        return
    d = REPORTS.setdefault((cid, target.id), {})
    now = time.time()
    for k in [k for k, v in d.items() if now - v > WINDOW]:
        d.pop(k)
    d[rep.id] = now
    if len(d) >= 3:
        _add(target.id, "reports", cid)
        await decide(bot, g, target, m.reply_to_message.message_id)


async def on_new_members(m, g, adder_admin):
    """service message with new members; returns ids that were removed"""
    out = set()
    if not _on(g):
        return out
    bot, cid, now = m.bot, g["id"], time.time()
    adder = m.from_user
    humans = [u for u in m.new_chat_members if not u.is_bot]
    robots = [u for u in m.new_chat_members if u.is_bot and u.id != APP["ME"]["id"]]
    if robots and adder and not adder_admin and _opt(g, "tb_nobots", 1) and mode(g) == "auto" and not await _protected(bot, g, adder):
        for b in robots:
            try:
                await bot.ban_chat_member(cid, b.id)
                out.add(b.id)
                APP["logit"](cid, adder.id, "tabchi", "bot @%s added by a member: removed" % (b.username or b.id))
            except Exception as e:
                LOG.info("tabchi bot add: %s", type(e).__name__)
        if out:
            await APP["notice"](bot, cid, "🤖 ربات را فقط ادمین‌ها می‌توانند اضافه کنند؛ ربات اضافه‌شده حذف شد.", 20)
    if adder and not adder_admin and humans and adder.id not in [u.id for u in humans]:
        dq = ADDS.setdefault((cid, adder.id), deque(maxlen=300))
        for _ in humans:
            dq.append(now)
        while dq and now - dq[0] > 300:
            dq.popleft()
        need = 25 if int(g["s"].get("fadd") or 0) else 8
        if len(dq) >= need and not await _protected(bot, g, adder):
            _add(adder.id, "adds", cid)
            await decide(bot, g, adder)
    for u in humans:
        if await join(bot, g, u):
            out.add(u.id)
    return out


async def join(bot, g, user, via_folder=False):
    """a person joined (service message or chat_member update); True = removed"""
    cid, now = g["id"], time.time()
    if not _on(g) or user.is_bot:
        return False
    last = JOINED.get((cid, user.id))
    JOINED[(cid, user.id)] = now
    JOINED.move_to_end((cid, user.id))
    _bound(JOINED, 50000)
    if last and now - last < 60:
        return False                       # same join seen twice
    if whitelisted(user.id, cid) or _staff(user.id):
        return False
    if blacklisted(user.id):
        if mode(g) == "auto" and await _ban_in(bot, cid, user.id):
            APP["logit"](cid, user.id, "tabchi", "blacklist join")
            return True
        return False
    # face control: user-id ceiling (newest accounts), set per group; 0 = off
    mx = _opt(g, "tb_uidmax", 0)
    if mx and user.id > mx and mode(g) == "auto":
        try:
            await bot.ban_chat_member(cid, user.id, until_date=int(now) + 3600)
            APP["logit"](cid, user.id, "tabchi", "uid filter: kicked 1h")
            return True
        except Exception as e:
            LOG.info("tabchi uid filter: %s", type(e).__name__)
    dq = JOINS.setdefault(user.id, deque(maxlen=60))
    dq.append((now, cid))
    if len(JOINS) > 30000:
        for k in list(JOINS)[:5000]:
            JOINS.pop(k, None)
    in30 = {c for t, c in dq if now - t <= 1800}
    inday = {c for t, c in dq if now - t <= WINDOW}
    if len(inday) >= 6:
        _add(user.id, "hop_day", cid)
    elif len(in30) >= 3:
        _add(user.id, "hop", cid)
    if via_folder and _opt(g, "tb_folder", 1):
        _add(user.id, "folder", cid)
    # the global spammer database: a known spammer is stopped at the door
    if await _reputation(bot, g, user, cid):
        lvl = await decide(bot, g, user)
        return lvl == "ban"
    if score(user.id)[1] >= WATCH_AT:
        lvl = await decide(bot, g, user)
        return lvl == "ban"
    return False


async def left(bot, g, user):
    cid, now = g["id"], time.time()
    if not _on(g) or user.is_bot:
        return
    ts = JOINED.get((cid, user.id))
    if not ts or now - ts > 180:
        return
    try:
        with APP["db"]() as c:
            r = c.execute("select msgs from xp where chat_id=? and user_id=?", (cid, user.id)).fetchone()
        if r and (r[0] or 0) > 0:
            return
    except Exception:
        pass
    d = LEFT_FAST.setdefault(user.id, {})
    for k in [k for k, v in d.items() if now - v > WINDOW]:
        d.pop(k)
    d[cid] = now
    if len(LEFT_FAST) > 30000:
        for k in list(LEFT_FAST)[:5000]:
            LEFT_FAST.pop(k, None)
    if len(d) >= 2:
        _add(user.id, "hit_run", cid)
        if score(user.id)[0] >= BAN_AT:
            await decide(bot, g, user)


async def on_member(u):
    """chat_member update (joins by link in big groups do not always send a service message)"""
    if u.chat.type not in ("group", "supergroup"):
        return
    old, new, user = u.old_chat_member.status, u.new_chat_member.status, u.new_chat_member.user
    g = APP["group"](u.chat.id)
    if old in ("left", "kicked") and new in ("member", "restricted"):
        await join(u.bot, g, user, via_folder=bool(getattr(u, "via_chat_folder_invite_link", False)))
    elif old in ("member", "restricted") and new == "left":
        await left(u.bot, g, user)


async def bio_signal(bot, cid, user, mid, ev):
    """bio / channel ad found by the profile scanner; True = handled here"""
    g = APP["group"](cid)
    if not _on(g) or await _protected(bot, g, user):
        return False
    _add(user.id, "adult" if ev.get("kind") in ("adult-ad", "anonymous-chat-ad") else "bio", cid,
         POINTS["bio"])
    lvl = await decide(bot, g, user, mid)
    return lvl in ("ban", "mute", "report")


# ---------------- admin commands (reply) ----------------
async def admin(m, g):
    """admin text commands; True = handled"""
    txt = _norm(m.text or "")
    bot, cid = m.bot, g["id"]
    if txt in ("ضد تبچی خودکار", "ضد تبچی گزارش", "تبچی", "تبچی نیست") and not await _right(bot, cid, m.from_user.id):
        if txt.startswith("ضد") or (m.reply_to_message and m.reply_to_message.from_user):
            await m.reply("⛔️ برای این کار باید در تلگرام اجازهٔ «محدود کردن اعضا» را داشته باشی.")
            return True
        return False
    if txt in ("ضد تبچی خودکار", "ضد تبچی گزارش"):
        g["s"]["tabchi"] = 1
        g["s"]["tabchi_mode"] = "auto" if txt.endswith("خودکار") else "report"
        APP["save"](g)
        await m.reply("🛡 ضد تبچی: %s" % ("خودکار (بن و سکوت)" if g["s"]["tabchi_mode"] == "auto" else "فقط گزارش به ادمین‌ها"))
        return True
    if txt not in ("تبچی", "تبچی نیست") or not m.reply_to_message or not m.reply_to_message.from_user:
        return False
    target = m.reply_to_message.from_user
    if target.is_bot or target.id == m.from_user.id:
        return True
    staff = _staff(m.from_user.id)
    if txt == "تبچی":
        if await APP["is_admin"](bot, cid, target.id):
            await m.reply("ادمین را نمی‌شود تبچی کرد.")
            return True
        _add(target.id, "staff_mark" if staff else "admin_mark:%d" % cid, cid,
             POINTS["staff_mark"] if staff else POINTS["admin_mark"])
        await APP["_del"](bot, cid, m.reply_to_message.message_id)
        lvl = await decide(bot, g, target)
        if lvl != "ban":
            await _ban_in(bot, cid, target.id)
            APP["logit"](cid, target.id, "tabchi", "admin ban by %d" % m.from_user.id)
            await m.reply("⛔️ در همین گروپ بن شد. اگر نشانه دیگری هم داشته باشد یا گروپ دیگری هم تبچی بزند، در همه گروپ‌های واخان بن می‌شود.")
        else:
            await m.reply("⛔️ تبچی در همه گروپ‌های واخان بن شد.")
        return True
    await free(bot, target.id, cid, staff)
    await m.reply("✅ آزاد شد و دیگر به عنوان تبچی بررسی نمی‌شود%s." % ("" if staff else " (در همین گروپ)"))
    return True


async def free(bot, uid, cid, everywhere):
    now = int(time.time())
    SCORES.pop(uid, None)
    for k in [k for k in ACTED if k[0] == uid]:
        ACTED.pop(k, None)
    with APP["db"]() as c:
        c.execute("delete from wk_tb_watch where user_id=?", (uid,))
        if everywhere:
            c.execute("delete from wk_tb_black where user_id=?", (uid,))
            rows = [r[0] for r in c.execute("select chat_id from wk_tb_bans where user_id=?", (uid,))]
            c.execute("delete from wk_tb_bans where user_id=?", (uid,))
            c.execute("insert or replace into wk_tb_white values(?,?,?)", (uid, 0, now + 365 * 86400))
        else:
            rows = [cid]
            c.execute("delete from wk_tb_bans where user_id=? and chat_id=?", (uid, cid))
            c.execute("insert or replace into wk_tb_white values(?,?,?)", (uid, cid, now + 365 * 86400))
    CACHE["t"] = 0
    for c_ in set(rows) | {cid}:
        try:
            await bot.unban_chat_member(c_, uid, only_if_banned=True)
        except Exception:
            pass
        try:
            await APP["unrestrict"](bot, c_, uid)
        except Exception:
            pass
        await asyncio.sleep(0.05)
    APP["logit"](cid, uid, "tabchi", "freed %s" % ("everywhere" if everywhere else "here"))


@router.callback_query(F.data.startswith("tbc:"))
async def tb_button(q: CallbackQuery):
    try:
        _, act, uid, cid = q.data.split(":")
        uid, cid = int(uid), int(cid)
    except Exception:
        return await q.answer()
    bot = q.bot
    staff = _staff(q.from_user.id)
    if not staff and not await APP["is_admin"](bot, cid, q.from_user.id):
        return await q.answer("فقط ادمین همان گروپ می‌تواند.", show_alert=True)
    if not await _right(bot, cid, q.from_user.id):
        return await q.answer("باید در تلگرام اجازهٔ «محدود کردن اعضا» را داشته باشی.", show_alert=True)
    g = APP["group"](cid)
    if act == "b":
        _add(uid, "staff_mark" if staff else "admin_mark:%d" % cid, cid,
             POINTS["staff_mark"] if staff else POINTS["admin_mark"])
        try:
            user = (await bot.get_chat_member(cid, uid)).user
        except Exception:
            user = None
        if user:
            ACTED.pop((uid, "ban", 0), None)
            lvl = await decide(bot, g, user)
            if lvl != "ban":
                await _ban_in(bot, cid, uid)
        else:
            await _ban_in(bot, cid, uid)
        note = "⛔️ بن شد"
    else:
        await free(bot, uid, cid, staff)
        note = "✅ آزاد شد" + ("" if staff else " (در همین گروپ)")
    await q.answer(note)
    try:
        await q.message.edit_reply_markup(reply_markup=None)
        await q.message.reply(note + " — " + html.escape(q.from_user.first_name or ""))
    except Exception:
        pass


def install(dp, app):
    setup(app)
    dp.include_router(router)
