"""wpanel — Wakhan Guard: in-group help and settings as private (ephemeral) panels, per-admin rights,
five-state locks with punishment, mute/ban lists, presets, confirm + undo.  Installed from bot.py (WK_PANEL_V1).
Nothing here touches the private panel ('p:' callbacks) or the mini app."""
PANEL_REV = 26
import asyncio
import copy
import html
import json
import re
import time

APP = {}
SESS = {}          # (cid, uid) -> {"eid", "mid", "page", "ts", "undo", "home"}
_MEM = {}          # (cid, uid) -> (ts, ChatMember)
_ME = {}           # cid -> (ts, ChatMember of the bot)
_HIT = {}          # (cid, uid, lock) -> ts   (punish throttle)
_S = {"http": None, "task": None}
TTL = 300

RIGHTS = ("ban", "mute", "warn", "purge", "settings", "special", "pin", "locks", "tag")
R_FA = {"ban": "بن", "mute": "سکوت", "warn": "اخطار", "purge": "پاکسازی", "settings": "تنظیمات", "special": "ویژه", "pin": "سنجاق", "locks": "قفل‌ها", "tag": "تگ"}
R_ICON = {"ban": "ban", "mute": "mute", "warn": "warn", "purge": "trash", "settings": "settings", "special": "star", "pin": "pin", "locks": "lock", "tag": "megaphone"}
R_EMO = {"ban": "🚫", "mute": "🔇", "warn": "⚠️", "purge": "🗑", "settings": "⚙️", "special": "⭐", "pin": "📌", "locks": "🔒", "tag": "📣"}

# lock key, Dari name, icon, page (1 = frequent, 2 = media)
LK = [("link", "لینک", "link", 1), ("forward", "فوروارد", "forward", 1), ("tg", "تگ", "mention", 1), ("bot", "ربات", "bot", 1),
      ("hashtag", "هشتگ", "hashtag", 1), ("inline", "اینلاین", "bot", 1), ("keyboard", "کیبورد شیشه‌ای", "apps", 1),
      ("english", "انگلیسی", "text", 1), ("emoji", "ایموجی", "emoji", 1), ("edit", "ویرایش", "note", 1), ("spam", "اسپم", "spam", 1),
      ("game", "بازی", "game", 1),
      ("photo", "عکس", "photo", 2), ("video", "فیلم", "video", 2), ("gif", "گیف", "gif", 2), ("sticker", "استیکر", "sticker", 2),
      ("voice", "ویس", "voice", 2), ("music", "آهنگ", "music", 2), ("file", "فایل", "file", 2), ("contact", "مخاطب و مکان", "contact", 2),
      ("poll", "نظرسنجی", "poll", 2), ("service", "ورود و خروج", "welcome", 2)]
LK_FA = {k: fa for k, fa, _, _ in LK}
LK_ICON = {k: ic for k, _, ic, _ in LK}
LK_PAGE = {k: p for k, _, _, p in LK}
NEW_LOCKS = ["hashtag", "inline", "keyboard", "english", "emoji", "edit", "spam", "game"]
# words people type after «قفل» / «بازکردن»
LOCK_WORDS = {"لینک": "link", "لینک‌ها": "link", "تبلیغ": "link", "فوروارد": "forward", "فروارد": "forward", "تگ": "tg", "یوزرنیم": "tg", "آیدی": "tg", "ایدی": "tg",
              "منشن": "tg", "ربات": "bot", "ربات‌ها": "bot", "بات": "bot", "هشتگ": "hashtag", "اینلاین": "inline", "کیبورد": "keyboard", "کیبورد شیشه‌ای": "keyboard",
              "کیبورد شیشه ای": "keyboard", "دکمه شیشه‌ای": "keyboard", "دکمه": "keyboard", "شیشه‌ای": "keyboard", "انگلیسی": "english", "لاتین": "english",
              "ایموجی": "emoji", "اموجی": "emoji", "ویرایش": "edit", "ادیت": "edit", "اسپم": "spam", "بازی": "game", "گیم": "game", "دایس": "game",
              "عکس": "photo", "تصویر": "photo", "فیلم": "video", "ویدیو": "video", "ویدئو": "video", "فلم": "video", "گیف": "gif", "استیکر": "sticker",
              "استیکرها": "sticker", "ویس": "voice", "صدا": "voice", "صوت": "voice", "آهنگ": "music", "اهنگ": "music", "موزیک": "music", "فایل": "file",
              "مخاطب": "contact", "شماره": "contact", "نمبر": "contact", "مکان": "contact", "لوکیشن": "contact", "نظرسنجی": "poll", "رای‌گیری": "poll",
              "رایگیری": "poll", "سرویس": "service", "ورود": "service", "ورود و خروج": "service", "پیام ورود": "service", "خروج": "service",
              "link": "link", "forward": "forward", "tag": "tg", "bot": "bot", "hashtag": "hashtag", "inline": "inline", "keyboard": "keyboard",
              "english": "english", "emoji": "emoji", "edit": "edit", "spam": "spam", "game": "game", "photo": "photo", "video": "video", "gif": "gif",
              "sticker": "sticker", "voice": "voice", "music": "music", "file": "file", "contact": "contact", "poll": "poll", "service": "service"}
STATES = ["free", "delete", "warn", "mute", "ban"]
ST_FA = {"free": "آزاد", "delete": "پاک", "warn": "اخطار", "mute": "سکوت", "ban": "بن"}
ST_WORD = {"پاک": "delete", "حذف": "delete", "اخطار": "warn", "سکوت": "mute", "بن": "ban"}
ST_STYLE = {"free": "success", "delete": None, "warn": "primary", "mute": "primary", "ban": "danger"}

PRESETS = {
    "calm": ("آرام", {"link": "warn", "forward": "delete", "tg": "delete", "bot": "ban", "inline": "delete", "keyboard": "delete", "hashtag": "delete",
                      "spam": "mute", "game": "delete", "service": "delete"},
             {"porn": 1, "porn_level": 3, "porn_action": "mute", "flood": 1, "flood_n": 5, "flood_t": 8, "captcha": 1, "tabchi": 1, "raid": 1, "abm": 1,
              "warn_max": 3, "warn_action": "mute"}),
    "normal": ("معمولی", {"link": "delete", "bot": "delete", "service": "delete", "inline": "delete", "spam": "delete"},
               {"porn": 1, "porn_level": 3, "porn_action": "delete", "flood": 1, "flood_n": 6, "flood_t": 8, "captcha": 1, "tabchi": 1, "raid": 1, "abm": 1,
                "warn_max": 3, "warn_action": "mute"}),
    "open": ("آزاد", {"bot": "ban", "service": "delete"},
             {"porn": 1, "flood": 1, "flood_n": 10, "flood_t": 8, "captcha": 0, "tabchi": 1, "raid": 1, "abm": 0, "warn_max": 5, "warn_action": "mute"}),
}

AR_FA = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
                       "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9", "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6",
                       "٧": "7", "٨": "8", "٩": "9"})
EMOJI_RX = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U0001F900-\U0001F9FF]")
URLISH = re.compile(r"(https?://\S+|www\.\S+|t\.me/\S+|@\w+|#\S+)")

HELP_RX = re.compile(r"^[/!]?(راهنما|راهنمایی|دستورات|دستورها|help)(?:@\w+)?(?:\s+(.{1,40}))?$", re.I)
HELP_ONE = {"کمک", "راهنمایی", "دستورات", "دستورها"}   # these only alone; «راهنما سکوت» / «help mute» search a command
PREVIEW_RX = re.compile(r"^[/!]?(نمونه|پیش‌نمایش|پیش نمایش)\s+(انگلیسی|پشتو|english|pashto)$", re.I)
SET_RX = re.compile(r"^[/!]?(تنظیمات|پنل|مدیریت|settings|panel)(?:@\w+)?$", re.I)
LOCK_RX = re.compile(r"^[/!]?(قفل|بازکردن|باز کردن|باز|رفع قفل|حذف قفل)\s+(.+)$")
LOCKS_RX = re.compile(r"^[/!]?(قفل‌ها|قفلها|قفل ها|لیست قفل|لیست قفل‌ها|لیست قفلها|locks)(?:@\w+)?$", re.I)
LIST_RX = re.compile(r"^[/!]?(لیست سکوت|لیست بن|لیست سکوت‌ها|لیست بن‌ها|لیست محرومان|لیست مسدودی)(?:@\w+)?$")
CLEAR_RX = re.compile(r"^[/!]?(پاکسازی لیست سکوت|پاکسازی لیست بن|پاکسازی سکوت‌ها|پاکسازی بن‌ها|رفع سکوت‌ها|رفع سکوت ها|پاکسازی بن ها|پاکسازی سکوت ها)(?:@\w+)?$")
DELN_RX = re.compile(r"^[/!]?(حذف|پاک کن)\s+(\d{1,3})$")
RIGHT_RX = re.compile(r"^[/!]?(دسترسی|دسترسی‌ها|حق‌ها|حقوق|دسترسی ادمین)(?:@\w+)?(?:\s+(\d{4,15}|@\w+))?$")
CONF_RX = re.compile(r"^[/!]?(پیکربندی|همگام‌سازی|همگام سازی|پیکر بندی|sync)(?:@\w+)?$", re.I)
NIGHT_RX = re.compile(r"^[/!]?(قفل گروپ|قفل گروه|بستن گروپ|بستن گروه)\s+(\d{1,2})\s*(?:تا|-|الی)\s*(\d{1,2})$")
TOGGLE_WORDS = ("روشن", "فعال", "on", "خاموش", "غیرفعال", "off")


# ---------------- small helpers ----------------
def _h(x):
    return html.escape(str(x), quote=False)


def _norm(t):
    t = (t or "").strip().translate(AR_FA)
    return re.sub(r"[\s\u200c\u200f\u200e]+", " ", t).strip()


def _log(msg):
    try:
        APP["log"].warning("panel: %s", msg)
    except Exception:
        pass


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_restrict(chat_id integer, user_id integer, kind text, until integer default 0, actor integer default 0,
            ts integer, primary key(chat_id, user_id, kind));
        """)


def ICONS():
    try:
        return APP["icon_ids"]() or {}
    except Exception:
        return {}


def E(name, fb):
    """premium emoji in message text, plain emoji when the pack has no such icon"""
    i = ICONS().get(name)
    return '<tg-emoji emoji-id="%s">%s</tg-emoji>' % (i, fb) if i else fb


def _plain_text(t):
    return re.sub(r'<tg-emoji emoji-id="\d+">', "", t).replace("</tg-emoji>", "")


def B(text, data=None, style=None, icon=None, url=None, sw=None):
    d = {"text": text}
    if url:
        d["url"] = url
    elif sw is not None:
        d["switch_inline_query_current_chat"] = sw
    else:
        d["callback_data"] = (data or "wp:0")[:64]
    d["style"] = style or "primary"   # rev 2: every button coloured (blue by default)
    i = ICONS().get(icon) if icon else None
    if i:
        d["icon_custom_emoji_id"] = str(i)
    return d


RTL_ROWS = True   # rows are written in reading order (first button = right side); Telegram lays buttons out left to right


def KB(rows):
    return {"inline_keyboard": [list(reversed(r)) if RTL_ROWS else list(r) for r in rows if r]}


def _plain_kb(kb):
    out = {"inline_keyboard": []}
    for row in kb.get("inline_keyboard", []):
        out["inline_keyboard"].append([{k: v for k, v in b.items() if k != "icon_custom_emoji_id"} for b in row])
    return out


def _nav(home="s", back=None, undo=False):
    """reading order: بستن (right) · خانه · بازگشت (left, like the app)"""
    row = [B("بستن", "wp:x", "danger", "no"), B("خانه", "wp:" + home, None, "home")]
    if back:
        row.append(B("بازگشت", back, "primary", "back"))
    rows = [row]
    if undo:
        rows.insert(0, [B("↩ برگرداندن آخرین تغییر", "wp:u", "primary", "undo")])
    return rows


async def api(bot, method, _lang=None, **params):
    import aiohttp
    try:
        import wi18n                                    # rev 23: Pashto / English groups get translated texts and buttons
        lg = _lang or wi18n.lang_of(params.get("chat_id"))
        if lg in wi18n.LANGS and method in ("sendMessage", "editMessageText", "editEphemeralMessageText", "sendPhoto", "editMessageCaption",
                                            "sendAnimation", "sendVideo", "answerCallbackQuery"):
            params = await wi18n.localize(method, params, lg)
    except Exception as e:
        _log("i18n api: %s" % e)
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    url = bot.session.api.api_url(token=bot.token, method=method)
    try:
        async with _S["http"].post(url, json={k: v for k, v in params.items() if v is not None}) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else str(d.get("description", ""))


def _emoji_err(res):
    r = str(res).lower()
    return any(k in r for k in ("emoji", "entit", "document_invalid", "button_", "style"))


# ---------------- membership, roles, rights ----------------
async def _member(bot, cid, uid, fresh=False):
    k = (cid, uid)
    v = _MEM.get(k)
    if v and not fresh and time.time() - v[0] < 120:
        return v[1]
    try:
        cm = await bot.get_chat_member(cid, uid)
    except Exception:
        cm = None
    _MEM[k] = (time.time(), cm)
    if len(_MEM) > 5000:
        for old in list(_MEM)[:1000]:
            _MEM.pop(old, None)
    return cm


async def _me(bot, cid, fresh=False):
    v = _ME.get(cid)
    if v and not fresh and time.time() - v[0] < 600:
        return v[1]
    try:
        cm = await bot.get_chat_member(cid, APP["ME"]["id"])
    except Exception:
        cm = None
    _ME[cid] = (time.time(), cm)
    return cm


_ADMS = {}         # cid -> (ts, {uid: ChatMember})


async def admin_map(bot, cid, fresh=False):
    v = _ADMS.get(cid)
    if v and not fresh and time.time() - v[0] < 300:
        return v[1]
    try:
        lst = await bot.get_chat_administrators(cid)
        mp = {a.user.id: a for a in lst}
        _ADMS[cid] = (time.time(), mp)
        try:
            await APP["admins"](bot, cid, fresh=True)   # keep bot.py's own cache (and the creator id) in step
        except Exception:
            pass
        return mp
    except Exception as e:
        _log("admins %s: %s" % (cid, e))
        return v[1] if v else {}


async def role_of(bot, cid, uid):
    """developer / assistant / owner / senior / admin / None  (Telegram ownership is authoritative)"""
    if uid == APP.get("OWNER"):
        return "developer"
    try:
        import wstaff
        if wstaff.is_staff(uid):
            return "assistant"
    except Exception:
        pass
    mp = await admin_map(bot, cid)
    cm = mp.get(uid)
    if cm is None:
        return None
    if cm.status == "creator":
        return "owner"
    return "senior" if uid in (APP["group"](cid)["s"].get("seniors") or []) else "admin"


def _overrides(cid, uid):
    return dict((APP["group"](cid)["s"].get("rights") or {}).get(str(uid)) or {})


async def rights_of(bot, cid, uid):
    """set of rights this person has here, plus the role"""
    role = await role_of(bot, cid, uid)
    if role in ("developer", "assistant", "owner"):
        return set(RIGHTS), role
    if role is None:
        return set(), None
    s = APP["group"](cid)["s"]
    base = set()
    if role == "senior":
        base = set(RIGHTS)
    else:
        cm = (await admin_map(bot, cid)).get(uid)
        base.add("warn")
        if cm is not None:
            if getattr(cm, "can_restrict_members", False):
                base |= {"ban", "mute", "special", "tag"}
            if getattr(cm, "can_delete_messages", False):
                base.add("purge")
            if getattr(cm, "can_pin_messages", False):
                base.add("pin")
        if s.get("admins_edit"):
            base |= {"settings", "locks"}
    for k, v in _overrides(cid, uid).items():
        if k in RIGHTS:
            (base.add if v else base.discard)(k)
    return base, role


def can_grant(role):
    return role in ("developer", "assistant", "owner", "senior")


def _rights_line(rights, role):
    if role is None:
        return "👤 شما عضو عادی این گروپ هستید؛ دستورهای عمومی برایت باز است."
    if role in ("developer", "assistant", "owner"):
        who = {"developer": "سازندهٔ ربات", "assistant": "دستیار سازنده", "owner": "مالک گروپ"}[role]
        return "%s شما <b>%s</b> هستید — همهٔ حق‌ها را دارید." % (E("crown", "👑"), who)
    parts = ["%s %s" % ("✅" if r in rights else "❌", R_FA[r]) for r in RIGHTS]
    return "%s دسترسی‌های شما%s: %s" % (E("crown", "👑"), " (ارشد)" if role == "senior" else "", " · ".join(parts))


# the rights an existing bot.py command needs
CMD_RIGHT = {"ban": "ban", "unban": "ban", "kick": "ban", "mute": "mute", "unmute": "mute", "warn": "warn", "unwarn": "warn", "del": "purge",
             "purge": "purge", "pin": "pin", "unpin": "pin", "lock": "locks", "unlock": "locks", "locks": None, "lockall": "settings",
             "unlockall": "settings", "toggle": "settings", "setwelcome": "settings", "setwmedia": "settings", "delwmedia": "settings",
             "resetwelcome": "settings", "setrules": "settings", "addword": "settings", "delword": "settings", "fch": "settings", "unfch": "settings",
             "fadd": "settings", "exempt": "settings", "unexempt": "settings", "packban": "settings", "packunban": "settings", "sched": "settings",
             "unsched": "settings", "transfer": "settings", "adset": "settings", "adunset": "settings"}
SPECIAL_CMDS = {"تنظیم ویژه": "special", "حذف ویژه": "special", "پاک": "special", "لغو پاک": "special", "حذف پاک": "special"}


def _bot_cmd(text):
    """internal command name of bot.py for this text, or None"""
    try:
        tx = _norm(text)
        if not tx or len(tx) > 300:
            return None
        sl = APP["_sl"](tx)
        if sl in APP["TOGGLE_SL"]:
            return "toggle"
        mt = APP["GC_RE"].match(tx)
        if mt:
            return APP["GC_SL"].get(APP["_sl"](mt.group(1)))
        mt = APP["CMD_RE"].match(tx)
        if mt:
            return APP["CMDS"].get(mt.group(1).lower())
        m2 = re.match(r"^(تنظیم ویژه|حذف ویژه|پاک|لغو پاک|حذف پاک)(?:\s|$)", tx)
        if m2:
            return "sp:" + SPECIAL_CMDS[m2.group(1)]
    except Exception as e:
        _log("cmd match: %s" % e)
    return None


# ---------------- locks: state model + enforcement ----------------
def lock_state(s, k):
    if not (s.get("locks") or {}).get(k):
        return "free"
    return (s.get("lockp") or {}).get(k) or "delete"


def set_lock(s, k, st):
    s.setdefault("locks", {})
    lp = s.setdefault("lockp", {})
    if st == "free":
        s["locks"][k] = 0
        lp.pop(k, None)
    else:
        s["locks"][k] = 1
        if st == "delete":
            lp.pop(k, None)
        else:
            lp[k] = st


def _ents(m):
    return list(getattr(m, "entities", None) or []) + list(getattr(m, "caption_entities", None) or [])


def _whisper_bots():
    ids = {APP.get("ME", {}).get("id")}
    try:
        import wnajwa
        ids.add((wnajwa.APP.get("zz") or {}).get("id"))
    except Exception:
        pass
    return {i for i in ids if i}


def extra_hit(m, L):
    """the lock types bot.py does not know"""
    txt = ((getattr(m, "text", None) or "") + " " + (getattr(m, "caption", None) or "")).strip()
    via = getattr(m, "via_bot", None)
    whisper = bool(via) and via.id in _whisper_bots()   # whispers are never touched
    if L.get("edit") and getattr(m, "edit_date", None) and not whisper:
        return "edit"
    if L.get("inline") and via and not whisper:
        return "inline"
    if L.get("keyboard") and getattr(m, "reply_markup", None) and not whisper:
        return "keyboard"
    if L.get("game") and (getattr(m, "game", None) or getattr(m, "dice", None)):
        return "game"
    if not txt:
        return None
    ents = _ents(m)
    if L.get("hashtag") and (any(e.type == "hashtag" for e in ents) or re.search(r"(^|\s)#[^\s#]", txt)):
        return "hashtag"
    if L.get("emoji") and (any(e.type == "custom_emoji" for e in ents) or EMOJI_RX.search(txt)):
        return "emoji"
    if L.get("english") and re.search(r"[A-Za-z]{3,}", URLISH.sub(" ", txt)):
        return "english"
    if L.get("spam") and (len(txt) > 1500 or txt.count("\n") > 15 or re.search(r"(.)\1{9,}", txt)):
        return "spam"
    return None


def _after_hit(m, k):
    try:
        u = getattr(m, "from_user", None)
        if not u or u.is_bot:
            return
        g = APP["group"](m.chat.id)
        st = (g["s"].get("lockp") or {}).get(k)
        if st not in ("warn", "mute", "ban"):
            return
        key = (m.chat.id, u.id, k)
        now = time.time()
        if now - _HIT.get(key, 0) < 20:
            return
        _HIT[key] = now
        if len(_HIT) > 5000:
            _HIT.clear()
        asyncio.get_running_loop().create_task(_punish(m, g, k, st))
    except Exception as e:
        _log("after hit: %s" % e)


async def _punish(m, g, k, st):
    bot, u = m.bot, m.from_user
    txt = ""
    try:
        if st == "warn":
            try:
                txt = await APP["_wmw"].warn(bot, g, u, APP["ME"]["id"])
            except Exception as e:
                _log("warn via manual: %s" % e)
                txt = ""
            if not txt or "صلاحیت" in str(txt):
                txt = await APP["punish"](bot, g, u, "warn")
        else:
            txt = await APP["punish"](bot, g, u, st)
        APP["logit"](g["id"], u.id, "lockp:" + k, st)
        if txt:
            await APP["notice"](bot, g["id"], "%s قفل <b>%s</b>\n%s" % (E("lock", "🔒"), LK_FA.get(k, k), txt), 30)
    except Exception as e:
        _log("punish %s: %s" % (k, e))


def _patch_enforcement(app):
    old_hit = app["lock_hit"]

    def lock_hit(m, L):  # WK_PANEL_V1
        k = old_hit(m, L) or extra_hit(m, L)
        if k:
            _after_hit(m, k)
        return k
    app["lock_hit"] = lock_hit
    try:
        import wexceptions as we

        def locks(m, g):  # ویژه: free from every lock (porn, tabchi and the black list stay)
            if we.special(g["id"], m.from_user.id):
                return {}
            return dict(g["s"].get("locks") or {})
        we.locks = locks
    except Exception as e:
        _log("special patch: %s" % e)
    old_can = app["can_edit"]

    def can_edit(cid, uid):  # WK_PANEL_V1: an explicit grant or revoke of «تنظیمات» wins
        ov = _overrides(cid, uid)
        if "settings" in ov and uid != app.get("OWNER"):
            a = app["ADM"].get(cid)
            if a and len(a) > 3 and a[3] == uid:
                return True
            return bool(ov["settings"])
        return old_can(cid, uid)
    app["can_edit"] = can_edit


# ---------------- mute / ban bookkeeping (session middleware) ----------------
def _until(ud):
    if ud is None:
        return 0
    if hasattr(ud, "total_seconds"):
        return int(time.time() + ud.total_seconds())
    if hasattr(ud, "timestamp"):
        return int(ud.timestamp())
    try:
        return int(ud)
    except Exception:
        return 0


def _record(cid, uid, kind, until, actor=0):
    with _db() as c:
        c.execute("insert into wk_restrict values(?,?,?,?,?,?) on conflict(chat_id,user_id,kind) do update set until=excluded.until, ts=excluded.ts",
                  (cid, uid, kind, int(until or 0), int(actor or 0), int(time.time())))


def _forget(cid, uid, kind):
    with _db() as c:
        c.execute("delete from wk_restrict where chat_id=? and user_id=? and kind=?", (cid, uid, kind))


def _listed(cid, kind, limit=30):
    now = int(time.time())
    with _db() as c:
        c.execute("delete from wk_restrict where kind='mute' and until>0 and until<?", (now,))
        rows = c.execute("select user_id, until, ts from wk_restrict where chat_id=? and kind=? order by ts desc limit ?", (cid, kind, limit)).fetchall()
    return [dict(r) for r in rows]


def _install_session_mw(bot):
    async def mw(make_request, bot_, method):
        res = await make_request(bot_, method)
        try:
            name = type(method).__name__
            if name == "RestrictChatMember":
                cid, uid = int(method.chat_id), int(method.user_id)
                p = method.permissions
                if p is not None and getattr(p, "can_send_messages", None) is False:
                    _record(cid, uid, "mute", _until(getattr(method, "until_date", None)))
                else:
                    _forget(cid, uid, "mute")
            elif name == "BanChatMember":
                cid, uid = int(method.chat_id), int(method.user_id)
                until = _until(getattr(method, "until_date", None))
                if not until or until - time.time() > 600:   # a short ban is a kick
                    _record(cid, uid, "ban", until)
            elif name == "UnbanChatMember":
                _forget(int(method.chat_id), int(method.user_id), "ban")
        except Exception as e:
            _log("record: %s" % e)
        return res
    try:
        bot.session.middleware(mw)
    except Exception as e:
        _log("session mw: %s" % e)


# ---------------- sending private panels ----------------
async def show(bot, cid, uid, text, kb, page=None, home=None, lang=None):
    """edit this person's panel in place, or open a new private one (lang: force a language, for «نمونه انگلیسی»)"""
    key = (cid, uid)
    sess = SESS.get(key)
    if page:
        if sess:
            sess["page"] = page
    if sess and sess.get("eid"):
        ok, res = await api(bot, "editEphemeralMessageText", _lang=lang, chat_id=cid, receiver_user_id=uid, ephemeral_message_id=sess["eid"],
                            text=text, parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
        if not ok and _emoji_err(res):
            ok, res = await api(bot, "editEphemeralMessageText", _lang=lang, chat_id=cid, receiver_user_id=uid, ephemeral_message_id=sess["eid"],
                                text=_plain_text(text), parse_mode="HTML", reply_markup=_plain_kb(kb), link_preview_options={"is_disabled": True})
        if ok or "not modified" in str(res).lower():
            sess["ts"] = time.time()
            return True
        _log("edit ephemeral %s: %s" % (cid, res))
        sess["eid"] = 0
    elif sess and sess.get("mid"):
        ok, res = await api(bot, "editMessageText", _lang=lang, chat_id=cid, message_id=sess["mid"], text=text, parse_mode="HTML", reply_markup=kb,
                            link_preview_options={"is_disabled": True})
        if not ok and _emoji_err(res):
            ok, res = await api(bot, "editMessageText", _lang=lang, chat_id=cid, message_id=sess["mid"], text=_plain_text(text), parse_mode="HTML",
                                reply_markup=_plain_kb(kb), link_preview_options={"is_disabled": True})
        if ok or "not modified" in str(res).lower():
            sess["ts"] = time.time()
            return True
        sess["mid"] = 0
    new = {"eid": 0, "mid": 0, "page": page or "s", "ts": time.time(), "undo": (sess or {}).get("undo"), "home": home or (sess or {}).get("home") or "s"}
    for k, v in (sess or {}).items():   # keep extra state (e.g. the tag picker) when a new panel is opened
        new.setdefault(k, v)
    ok, res = await api(bot, "sendMessage", _lang=lang, chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb, disable_notification=True,
                        link_preview_options={"is_disabled": True}, ephemeral_message_parameters={"receiver_user_id": uid})
    if not ok and _emoji_err(res):
        ok, res = await api(bot, "sendMessage", _lang=lang, chat_id=cid, text=_plain_text(text), parse_mode="HTML", reply_markup=_plain_kb(kb),
                            disable_notification=True, link_preview_options={"is_disabled": True}, ephemeral_message_parameters={"receiver_user_id": uid})
    if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
        new["eid"] = res["ephemeral_message_id"]
        SESS[key] = new
        return True
    if ok and isinstance(res, dict) and res.get("message_id"):   # server without private messages: a public panel, only for the opener
        new["mid"] = res["message_id"]
        SESS[key] = new
        return True
    _log("send panel %s: %s" % (cid, res))
    # last resort: plain public message (older Bot API server)
    ok, res = await api(bot, "sendMessage", _lang=lang, chat_id=cid, text=_plain_text(text) + "\n\n<i>این پنل فقط برای %s کار می‌کند.</i>" % uid,
                        parse_mode="HTML", reply_markup=_plain_kb(kb), disable_notification=True)
    if ok and isinstance(res, dict) and res.get("message_id"):
        new["mid"] = res["message_id"]
        SESS[key] = new
        return True
    return False


async def close(bot, cid, uid):
    sess = SESS.pop((cid, uid), None)
    if not sess:
        return
    if sess.get("eid"):
        await api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=uid, ephemeral_message_id=sess["eid"])
    elif sess.get("mid"):
        await api(bot, "deleteMessage", chat_id=cid, message_id=sess["mid"])


async def _sweeper():
    while True:
        await asyncio.sleep(30)
        try:
            now = time.time()
            bot = APP.get("BOT")
            for key, sess in list(SESS.items()):
                if now - sess.get("ts", 0) > TTL and bot:
                    await close(bot, key[0], key[1])
        except Exception as e:
            _log("sweeper: %s" % e)


async def toast(bot, cid, uid, text):
    """a short private note (no panel): the private message disappears after 20 s"""
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", disable_notification=True,
                        ephemeral_message_parameters={"receiver_user_id": uid})
    if not ok and _emoji_err(res):
        ok, res = await api(bot, "sendMessage", chat_id=cid, text=_plain_text(text), parse_mode="HTML", disable_notification=True,
                            ephemeral_message_parameters={"receiver_user_id": uid})
    if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
        eid = res["ephemeral_message_id"]
        asyncio.get_running_loop().call_later(20, lambda: asyncio.ensure_future(
            api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=uid, ephemeral_message_id=eid)))
        return
    if ok and isinstance(res, dict) and res.get("message_id"):
        mid = res["message_id"]
        asyncio.get_running_loop().call_later(20, lambda: asyncio.ensure_future(api(bot, "deleteMessage", chat_id=cid, message_id=mid)))
        return
    try:
        await APP["notice"](bot, cid, _plain_text(text), 20)
    except Exception:
        pass


# ---------------- texts: help ----------------
def _c(x):
    return "<b>«%s»</b>" % _h(x)


def _r(right):
    return "— <i>حق %s</i>" % R_FA[right] if right in R_FA else "— <i>%s</i>" % right


HELP_SECTIONS = [("m", "مدیریت اعضا", "user_remove"), ("l", "قفل‌ها", "lock"), ("p", "محافظت", "shield"), ("r", "مقام‌ها و ادمین‌ها", "crown"),
                 ("w", "خوش‌آمد و متن‌ها", "welcome"), ("t", "ابزارها", "time"), ("f", "بازی، نجوا و سرگرمی", "game"), ("s", "اشتراک", "premium")]
MEMBER_SECTIONS = {"t", "f", "s"}


def help_lines(sec, zz=""):
    L = []
    if sec == "m":
        L = ["%s %s · %s · %s %s\n<i>هم‌معنی: چپ باش · خفه · غالمغال نکو</i>" % (E("mute", "🔇"), _c("سکوت"), _c("سکوت 30 دقیقه"), _c("سکوت 2 ساعت"), _r("mute")),
             "%s %s %s\n<i>هم‌معنی: گپ بزن · رها · آزاد</i>" % (E("unmute", "🔊"), _c("حذف سکوت"), _r("mute")),
             "%s %s · %s %s\n<i>3 اخطار = سکوت 24 ساعت؛ در تنظیمات عوض می‌شود</i>" % (E("warn", "⚠️"), _c("اخطار"), _c("حذف اخطار"), _r("warn")),
             "%s %s · %s %s\n<i>هم‌معنی: صیک · برو ایلای · بیا پس</i>" % (E("ban", "🚫"), _c("بن"), _c("حذف بن"), _r("ban")),
             "%s %s · %s — <i>آخرین بن یا سکوت این گروپ را برمی‌گرداند، هر کس زده باشد</i>" % (E("undo", "↩️"), _c("برگرداندن بن"), _c("برگرداندن سکوت")),
             "%s %s (ریپلای) · %s %s" % (E("trash", "🗑"), _c("حذف"), _c("حذف 100"), _r("purge")),
             "%s %s %s\n<i>هم‌معنی: بیرون شو · سیک</i>" % (E("kick", "🚪"), _c("اخراج"), _r("ban")),
             "%s %s · %s · %s %s\n<i>ویژه از همهٔ قفل‌ها آزاد است، جز پورن</i>" % (E("star", "⭐"), _c("تنظیم ویژه"), _c("حذف ویژه"), _c("لیست ویژه"), _r("special")),
             "%s %s (ریپلای) — <i>عضو تازه را زودتر از دورهٔ تازه‌وارد آزاد کن</i> %s" % (E("welcome", "👋"), _c("تایید عضو"), _r("special")),
             "%s %s · %s — <i>با دکمهٔ آزاد کردن</i>" % (E("log", "📋"), _c("لیست سکوت"), _c("لیست بن")),
             "%s %s · %s" % (E("purge", "🧹"), _c("پاکسازی لیست سکوت"), _c("پاکسازی لیست بن")),
             "%s %s · %s — <i>همه</i>" % (E("id", "🪪"), _c("ایدی"), _c("اطلاعات"))]
        foot = "ریپلای روی پیام شخص، یا آیدی عددی/یوزرنیم بعد از دستور."
    elif sec == "l":
        names1 = " · ".join(fa for k, fa, _, p in LK if p == 1)
        names2 = " · ".join(fa for k, fa, _, p in LK if p == 2)
        L = ["%s %s · %s %s" % (E("lock", "🔒"), _c("قفل لینک"), _c("بازکردن لینک"), _r("locks")),
             "%s %s · %s · %s\n<i>قفل با مجازات</i>" % (E("warn", "⚠️"), _c("قفل لینک اخطار"), _c("قفل لینک سکوت"), _c("قفل لینک بن")),
             "%s %s · %s · %s — <i>وضعیت قفل‌ها</i>" % (E("unlock", "🔓"), _c("قفل همه"), _c("بازکردن همه"), _c("قفل‌ها")),
             "%s %s · %s — <i>بستن چت برای همه</i> %s" % (E("night", "🌙"), _c("قفل گروپ"), _c("بازکردن گروپ"), _r("settings")),
             "%s %s — <i>حالت شبانه</i>" % (E("time", "⏰"), _c("قفل گروپ 23 تا 7")),
             "%s %s · %s · %s · %s %s" % (E("filter", "🚯"), _c("فیلتر کلمه"), _c("حذف فیلتر کلمه"), _c("لیست فیلتر"), _c("فیلتر استیکر"), _r("settings")),
             "<b>نام قفل‌ها</b> (پرکاربردترین اول):\n%s\n<b>رسانه:</b> %s" % (names1, names2)]
        foot = "هر قفل 5 حالت دارد: آزاد ← پاک ← اخطار ← سکوت ← بن."
    elif sec == "p":
        tg = ["ضد پورن", "ضد فلود", "ضد تبچی", "ضد حمله", "ضد خیانت", "کپچا", "ضد فحش", "ضد مواد", "لیست سیاه"]
        L = ["%s %s · %s %s" % (E("antiporn", "🔞"), _c("ضد پورن روشن"), _c("ضد پورن خاموش"), _r("settings")),
             "%s %s" % (E("shield", "🛡"), " · ".join(_c(x + " روشن") for x in tg[1:])),
             "%s %s — <i>وضعیت امنیت</i>" % (E("fingerprint", "🧬"), _c("امنیت")),
             "%s %s · %s — <i>نام، توضیح، عکس، اجازه‌ها، ادمین‌ها و سنجاق؛ هر روز خودکار</i> — <i>مالک</i>" % (E("undo", "↩️"), _c("پشتیبان گروپ"), _c("بازگردانی")),
             "%s %s (ریپلای) — <i>همه؛ به مدیران می‌رسد</i> · %s (ریپلای) — <i>رای‌گیری بن</i>" % (E("report", "📣"), _c("گزارش"), _c("رای بن")),
             "%s %s · %s · %s %s" % (E("channel", "📢"), _c("کانال اجباری @id"), _c("حذف کانال اجباری"), _c("اد اجباری 3"), _r("settings")),
             "%s %s · %s · %s — <i>لینک گروپ درخواستی می‌شود؛ کپچا در پیوی ربات یا تأیید مالک</i> %s" % (E("captcha", "🧩"), _c("ورود با تأیید روشن"), _c("ورود با تأیید دستی"), _c("ورود با تأیید خاموش"), _r("settings"))]
        foot = "سطح و مجازات ضد پورن و فلود را از «تنظیمات ← محافظت» با دکمه عوض کن."
    elif sec == "r":
        L = ["%s %s (ریپلای) · %s · %s — <i>مالک و ارشد</i>\n<i>ادمینِ ربات: هر وقت خیانت کند در ثانیه عزل می‌شود؛ ادمینِ دستی را ربات نمی‌تواند عزل کند</i>" % (
                 E("crown", "👑"), _c("ترفیع"), _c("ترفیع سبک"), _c("تنزل")),
             "%s %s · %s · %s — <i>مالک</i>" % (E("star", "🎖"), _c("تنظیم ارشد"), _c("حذف ارشد"), _c("لیست ارشد")),
             "%s %s (ریپلای) — <i>حق‌های یک ادمین؛ مالک و ارشد</i>" % (E("key", "🔑"), _c("دسترسی")),
             "%s %s — <i>همگام‌سازی ادمین‌ها و بررسی حق‌های ربات</i>" % (E("refresh", "🔄"), _c("پیکربندی")),
             "%s %s — <i>همه؛ امن یا دستی بودن هر ادمین</i>" % (E("group", "👥"), _c("ادمین‌ها")),
             "%s %s · %s · %s · %s · %s — <i>مالک</i>" % (E("crown", "👑"), _c("تنظیم مالک"), _c("تنظیم وزیر"), _c("تنظیم سلطان"), _c("تنظیم ملکه"), _c("تنظیم لقب")),
             "%s %s · %s — <i>سازندهٔ ربات</i>" % (E("bot", "🤖"), _c("افزودن هلپر"), _c("افزودن نجوا"))]
        foot = "حق‌های هر ادمین از «تنظیمات ← دسترسی مدیران» با یک ضربه باز یا بسته می‌شود."
    elif sec == "w":
        L = ["%s %s · %s · %s %s" % (E("welcome", "👋"), _c("تنظیم خوش‌آمد متن"), _c("خوش‌آمد روشن"), _c("خوش‌آمد خاموش"), _r("settings")),
             "%s %s · %s · %s (ریپلای روی عکس)" % (E("photo", "🖼"), _c("تست خوش‌آمد"), _c("خوش‌آمد پیش‌فرض"), _c("تنظیم عکس خوش‌آمد")),
             "%s %s · %s — <i>قوانین را همه می‌بینند</i>" % (E("rules", "📜"), _c("تنظیم قوانین متن"), _c("قوانین")),
             "%s %s — <i>کارهای ربات و مدیران در کانال خصوصی تو</i> %s" % (E("log", "📒"), _c("کانال لاگ"), _r("settings")),
             "%s %s · %s · %s · %s %s\n<i>ریپلای روی استیکر یا عکس: «پاسخ کلمه» · چند جواب با | · هر جای پیام: «پاسخ هرجا …»</i>" % (
                 E("chat", "💬"), _c("پاسخ کلمه = جواب"), _c("حذف پاسخ کلمه"), _c("پاسخ‌ها"), _c("پاسخ خودکار"), _r("settings")),
             "%s %s · %s · %s" % (E("calendar", "🗓"), _c("پیام روزانه 09:00 متن"), _c("لیست پیام‌ها"), _c("حذف پیام روزانه 1")),
             "%s %s · %s · %s" % (E("megaphone", "📣"), _c("تبلیغ"), _c("قیمت تبلیغ متن"), _c("حذف قیمت تبلیغ"))]
        foot = "در خوش‌آمد می‌توانی {name} و {group} بنویسی؛ در پاسخ خودکار {نام} و {گروپ}."
    elif sec == "t":
        L = ["%s %s · %s (ریپلای) · %s · %s %s\n<i>پنل انتخاب: فعال امروز، این هفته، همه، ادمین‌ها، تازه‌واردها، ویژه‌ها</i>" % (
                 E("megaphone", "📣"), _c("تگ"), _c("تگ"), _c("تگ متن اعلان"), _c("توقف تگ"), _r("tag")),
             "%s %s (ریپلای) · %s · %s · %s — <i>همه</i>\n<i>سر وقت روی همان پیام صدایت می‌زند</i>" % (
                 E("bell", "🔔"), _c("یادآوری"), _c("یادآوری 2 ساعت متن"), _c("یادآوری ساعت 21:30 متن"), _c("یادآوری‌های من")),
             "%s %s (ریپلای) · %s · %s — <i>همه</i>\n<i>دری به انگلیسی، بقیه به دری؛ با دکمه‌های پرچم زبان عوض می‌شود</i>" % (
                 E("lang", "🌐"), _c("ترجمه"), _c("ترجمه پشتو"), _c("ترجمه متن")),
             "%s %s · %s · %s — <i>کارت تصویری هفته و ماه</i>" % (E("stats", "📊"), _c("آمار"), _c("آمار ماهانه"), _c("آمار من")),
             "%s %s · %s" % (E("id", "🪪"), _c("ایدی"), _c("اطلاعات")) + " · " + _c("لینک گروپ"),
             "%s %s · %s · %s" % (E("stats", "📊"), _c("آمار"), _c("آمار ماهانه"), _c("دعوت‌ها")),
             "%s %s (ریپلای) · %s %s" % (E("pin", "📌"), _c("سنجاق"), _c("حذف سنجاق"), _r("pin")),
             "%s %s · %s — <i>همه</i>" % (E("time", "⏰"), _c("ساعت"), _c("ربات")),
             "%s %s · %s %s" % (E("ok", "✅"), _c("معاف"), _c("حذف معاف"), _r("settings")),
             "%s %s · %s — <i>انتقال تنظیمات به گروپ دیگر</i>" % (E("copy", "📑"), _c("انتقال تنظیمات -100..."), _c("اشتراک"))]
        foot = "بیشتر این‌ها با ریپلای روی پیام شخص کار می‌کنند."
    elif sec == "f":
        zzl = " یا در کادر پیام بنویس %s" % _c("@%s متن @یوزرنیم" % zz) if zz else ""
        L = ["%s %s — <i>همهٔ بازی‌ها در یک منو؛ یکی را بزن تا شروع شود</i>" % (E("game", "🎮"), _c("بازی")),
             "%s %s · %s · %s · %s · %s · %s — <i>فقط انیمیشن</i>" % (E("game", "🎲"), _c("تاس"), _c("دارت"), _c("بسکتبال"), _c("فوتبال"), _c("بولینگ"), _c("اسلات")) + "\n<i>تاس ریپلای روی پیام خودت می‌آید تا معلوم باشد کی انداخت؛ یا ایموجی 🎲 را خودت بفرست</i>",
             "%s %s · %s (آسان/سخت) — <i>هر کس زودتر بنویسد</i>" % (E("text", "⚡"), _c("حدس کلمه"), _c("حدس کلمه سخت")),
             "%s %s — <i>10 سوال با دسته و سطح</i> · %s · %s" % (E("help", "🧠"), _c("مسابقه"), _c("این یا آن"), _c("حقیقت یا جرأت")),
             "%s %s · %s (ریپلای) · %s" % (E("bulb" if False else "ai", "🧩"), _c("معما"), _c("عشق‌سنج"), _c("کی از همه خوش‌خنده‌تره؟")),
             "%s %s · %s · %s" % (E("note", "📜"), _c("فال حافظ"), _c("برترین‌های بازی"), _c("توقف بازی")),
             "%s %s (ریپلای) — <i>نجوا فقط برای همان شخص باز می‌شود</i>%s" % (E("chat", "🤫"), _c("نجوا"), zzl),
             "%s %s (ریپلای) — <i>درخواست چت خصوصی</i>" % (E("headset", "💬"), _c("پیوی")),
             "%s %s · %s — <i>هر کس خودش: در تگ‌ها صدایم نزن / بزن</i>" % (E("megaphone", "📣"), _c("تگ نکن"), _c("تگ کن")),
             "%s %s · %s · %s — <i>امتیاز فعالیت</i>" % (E("star", "⭐"), _c("رتبه"), _c("برترین‌ها"), _c("فعال‌ها")),
             "%s %s یا %s (ریپلای) — <i>پیام بد را به مدیران خبر بده</i>" % (E("report", "🚩"), _c("گزارش"), _c("@ادمین")),
             "%s %s — <i>روی پیام کسی که اذیت می‌کند</i>" % (E("report", "🗳"), _c("رای بن"))]
        foot = "نجواها هیچ وقت پاک نمی‌شوند."
    else:
        L = ["%s %s — <i>وضعیت اشتراک و ضد پورن</i>" % (E("premium", "💎"), _c("اشتراک")),
             "%s %s — <i>سازندهٔ ربات؛ 30 روز اضافه می‌کند</i>" % (E("credit", "💳"), _c("کریدیت 30")),
             "%s خرید و تمدید از داخل WakhanPanel" % E("apps", "📱")]
        foot = "با تمام شدن اشتراک، فقط محافظت پایه می‌ماند."
    return L, foot


HELP_INDEX = None


def _help_index():
    """command word -> (section, line) for «راهنما سکوت»"""
    global HELP_INDEX
    if HELP_INDEX is not None:
        return HELP_INDEX
    idx = {}
    for sec, _, _ in HELP_SECTIONS:
        for line in help_lines(sec)[0]:
            for w in re.findall(r"<b>«(.+?)»</b>", line):
                key = _norm(html.unescape(w)).split(" ")[0]
                idx.setdefault(key, (sec, line))
                idx.setdefault(_norm(html.unescape(w)), (sec, line))
    HELP_INDEX = idx
    return idx


def help_find(word):
    w = _norm(word)
    idx = _help_index()
    if w in idx:
        return idx[w]
    for k, v in idx.items():
        if w and (k.startswith(w) or w in k):
            return v
    return None


async def page_help(bot, cid, uid, sec=None, q=None):
    g = APP["group"](cid)
    rights, role = await rights_of(bot, cid, uid)
    zz = ""
    try:
        import wnajwa
        zz = "ZemZemaBot" if wnajwa.APP.get("zz") else ""
    except Exception:
        pass
    if q:
        hit = help_find(q)
        if not hit:
            return "%s دستوری به نام «%s» پیدا نشد.\nیک بخش را انتخاب کن:" % (E("search", "🔎"), _h(q)), KB(_help_main_kb(role))
        sec = hit[0]
    if not sec:
        head = "%s <b>راهنمای واخان</b>\n\nبخش را انتخاب کن؛ کنار هر دستور نوشته چه حقی می‌خواهد. \n\n%s\n\n<i>این پیام فقط برای شماست و 5 دقیقه بعد پاک می‌شود. راهنمای یک دستور: %s</i>" % (
            E("help", "❓"), _rights_line(rights, role), _c("راهنما سکوت"))
        return head, KB(_help_main_kb(role))
    title = dict((k, v) for k, v, _ in HELP_SECTIONS).get(sec, "")
    icon = dict((k, i) for k, _, i in HELP_SECTIONS).get(sec, "help")
    lines, foot = help_lines(sec, zz)
    if q and hit:
        lines = [hit[1]] + ["<i>بقیهٔ دستورهای این بخش:</i>"] + [l for l in lines if l != hit[1]]
    body = "<i>راهنما ← %s</i>\n%s <b>%s</b>\n\n%s\n\n<i>%s</i>" % (_h(title), E(icon, "📖"), _h(title), "\n\n".join(lines), foot)
    rows = _nav(home="h", back="wp:h")
    if sec == "l" and role:
        rows.insert(0, [B("باز کردن تنظیمات قفل‌ها", "wp:s:l1", "success", "lock")])
    return body, KB(rows)


def _help_main_kb(role):
    secs = [x for x in HELP_SECTIONS if role or x[0] in MEMBER_SECTIONS]
    rows = []
    for i in range(0, len(secs), 2):
        rows.append([B(fa, "wp:h:" + k, None, ic) for k, fa, ic in secs[i:i + 2]])
    if role:
        rows.append([B("باز کردن تنظیمات", "wp:s", "success", "settings")])
    rows.append([B("بستن", "wp:x", "danger", "no")])
    return rows


# ---------------- texts: settings ----------------
def _days_left(g):
    return max(0, int((g["paid_until"] - time.time()) / 86400 + 0.99))


def _week(cid):
    wk = int(time.time()) - 7 * 86400
    day0 = time.strftime("%Y-%m-%d", time.gmtime(wk + APP.get("KABUL", 16200)))
    try:
        with _db() as c:
            mj = c.execute("select coalesce(sum(msgs),0), coalesce(sum(joins),0) from daily where chat_id=? and day>=?", (cid, day0)).fetchone()
            d = c.execute("select count(*) from logs where chat_id=? and ts>? and (kind like 'lock%' or kind like 'porn%' or kind='word' or kind='flood' or kind like 'tabchi%')", (cid, wk)).fetchone()[0]
            p = c.execute("select count(*) from logs where chat_id=? and ts>? and kind like 'porn%'", (cid, wk)).fetchone()[0]
        return int(mj[0]), int(mj[1]), int(d), int(p)
    except Exception:
        return 0, 0, 0, 0


def _status_chips(s):
    chips = []
    for k, fa, _, p in LK:
        st = lock_state(s, k)
        if st != "free" and p == 1 and len(chips) < 4:
            chips.append("%s: %s" % (fa, ST_FA[st]))
    chips.append("ضد پورن: %s" % ({1: "ملایم", 2: "معمولی", 3: "سخت‌گیر"}.get(int(s.get("porn_level") or 3), "روشن") if s.get("porn") else "خاموش"))
    chips.append("کپچا: %s" % ("روشن" if s.get("captcha") else "خاموش"))
    return " · ".join("<b>%s</b>" % c for c in chips)


async def _bot_warnings(bot, cid):
    me = await _me(bot, cid)
    if me is None:
        return ""
    if me.status != "administrator":
        return "%s <b>واخان ادمین نیست</b> — هیچ محافظتی کار نمی‌کند." % E("alert", "🚨")
    miss = []
    if not getattr(me, "can_delete_messages", False):
        miss.append("حذف پیام")
    if not getattr(me, "can_restrict_members", False):
        miss.append("بن و سکوت")
    if not getattr(me, "can_pin_messages", False):
        miss.append("سنجاق پیام")
    if not getattr(me, "can_promote_members", False):
        miss.append("افزودن ادمین")
    if not getattr(me, "can_invite_users", False):
        miss.append("دعوت با لینک")
    if not miss:
        return ""
    return "%s ربات حق «%s» ندارد — بعضی کارها انجام نمی‌شود." % (E("alert", "🚨"), "» و «".join(miss))


def _preset_now(s):
    for name, (fa, locks, opts) in PRESETS.items():
        if all(lock_state(s, k) == (locks.get(k) or "free") for k, _, _, _ in LK) and all(str(s.get(k)) == str(v) for k, v in opts.items()):
            return name
    return None


async def page_settings(bot, cid, uid, note=""):
    g = APP["group"](cid)
    s = g["s"]
    rights, role = await rights_of(bot, cid, uid)
    m, j, d, p = _week(cid)
    warn = await _bot_warnings(bot, cid)
    title = re.sub(r"[<>&]", "", g["title"] or "")[:40]
    head = ["%s <b>تنظیمات گروپ %s</b>" % (E("settings", "⚙️"), _h(title))]
    if note:
        head.append(note)
    if APP["active"](g):
        head.append("%s اشتراک فعال — <b>%d روز</b> باقی مانده · این هفته <b>%d</b> پیام پاک شد" % (E("premium", "💎"), _days_left(g), d))
    else:
        head.append("%s اشتراک تمام شده — فقط محافظت پایه" % E("premium", "💎"))
    head.append("<i>وضعیت فعلی:</i>\n%s" % _status_chips(s))
    if warn:
        head.append(warn)
    if "settings" in rights:
        head.append("<i>این پنل فقط برای شماست و 5 دقیقه بعد پاک می‌شود.</i>")
    else:
        head.append("<i>شما حق تنظیمات ندارید؛ فقط می‌توانی ببینی. مالک یا ارشد حق می‌دهد.</i>")
    cur = _preset_now(s)
    rows = [[B(("● " if cur == k else "") + PRESETS[k][0], "wp:c:pre:" + k, "success" if cur == k else None) for k in ("normal", "calm", "open")]]
    rows += [[B("قفل‌ها", "wp:s:l1", None, "lock"), B("محافظت", "wp:s:p", None, "shield")],
             [B("اخطار و مجازات", "wp:s:w", None, "warn"), B("دسترسی مدیران", "wp:s:ad", None, "crown")],
             [B("خوش‌آمد", "wp:s:wl", None, "welcome"), B("حالت شبانه", "wp:s:n", None, "night")],
             [B("زبان و شهر", "wp:s:lang", None, "lang"), B("بازی و امتیاز", "wp:s:xp", None, "game")],
             [B("لیست سکوت", "wp:s:lm", None, "mute"), B("لیست بن", "wp:s:lb", None, "ban")],
             [B("پاسخ خودکار", "wp:A:p:0", None, "chat"), B("کانال لاگ", "wp:L:p", None, "log")],
             [B("اشتراک", "wp:s:sub", None, "premium"), B("راهنما", "wp:h", None, "help")]]
    sess = SESS.get((cid, uid)) or {}
    if sess.get("undo"):
        rows.append([B("↩ برگرداندن آخرین تغییر", "wp:u", "primary", "undo")])
    rows.append([B("بستن", "wp:x", "danger", "no")])
    return "\n\n".join(head), KB(rows)


def _crumb(*parts):
    return "<i>%s</i>" % " ← ".join(_h(p) for p in parts)


async def page_locks(bot, cid, uid, pg=1, open_key=None):
    g = APP["group"](cid)
    s = g["s"]
    rows = []
    for k, fa, ic, p in LK:
        if p != pg:
            continue
        st = lock_state(s, k)
        rows.append([B("%s  —  %s" % (fa, ST_FA[st]), "wp:s:lk:%s:%d" % ("" if open_key == k else k, pg), ST_STYLE[st] if st in ("free", "ban") else None, ic)])
        if open_key == k:
            rows.append([B(("● " if st == x else "") + ST_FA[x], "wp:s:ls:%s:%s:%d" % (k, x, pg), (ST_STYLE[x] or "success") if st == x else None) for x in STATES])
    rows.append([B("همه قفل", "wp:c:la1", None, "lock"), B("همه آزاد", "wp:c:la0", "success", "unlock")])
    if (SESS.get((cid, uid)) or {}).get("undo"):
        rows.append([B("↩ برگرداندن آخرین تغییر", "wp:u", "primary", "undo")])
    rows.append([B("بستن", "wp:x", "danger", "no"), B("خانه", "wp:s", None, "home"),
                 B("صفحهٔ 2: رسانه" if pg == 1 else "صفحهٔ 1: پرکاربردها", "wp:s:l%d" % (2 if pg == 1 else 1), "primary", "back")])
    txt = "%s\n%s <b>قفل‌ها — %s</b> <i>%d از 2</i>\n\nروی یک قفل بزن؛ پنج حالتش زیرش باز می‌شود. یک ضربه، یک انتخاب.\nآزاد ← پاک ← اخطار ← سکوت ← بن" % (
        _crumb("تنظیمات", "قفل‌ها", "پرکاربردها" if pg == 1 else "رسانه"), E("lock", "🔒"), "پرکاربردها" if pg == 1 else "رسانه", pg)
    if open_key:
        txt += "\n\n%s <b>%s</b>: حالت را انتخاب کن." % (E(LK_ICON[open_key], "▫️"), LK_FA[open_key])
    return txt, KB(rows)


def _onoff(s, k, default=1):
    return bool(s.get(k, default))


def _tg(label, s, k, icon=None, default=1, extra=""):
    on = _onoff(s, k, default)
    return B("%s: %s" % (label, "روشن" if on else "خاموش"), "wp:s:t:%s%s" % (k, extra), "success" if on else "danger", icon)


def _pick(options, cur, data):
    return [B(("● " if str(cur) == str(v) else "") + fa, "%s:%s" % (data, v), "success" if str(cur) == str(v) else None) for v, fa in options]


async def page_protect(bot, cid, uid):
    s = APP["group"](cid)["s"]
    rows = [[_tg("ضد پورن", s, "porn", "antiporn")],
            _pick([(1, "ملایم"), (2, "معمولی"), (3, "سخت‌گیر")], s.get("porn_level", 3), "wp:s:v:porn_level"),
            _pick([("delete", "فقط پاک"), ("warn", "اخطار"), ("mute", "سکوت"), ("ban", "بن")], s.get("porn_action", "delete"), "wp:s:v:porn_action"),
            [_tg("ضد فلود", s, "flood", "flood")],
            [B("+", "wp:s:v:flood_n:%d" % min(30, int(s.get("flood_n", 6)) + 1)), B("%d پیام در %d ثانیه" % (int(s.get("flood_n", 6)), int(s.get("flood_t", 8))), "wp:0"),
             B("−", "wp:s:v:flood_n:%d" % max(2, int(s.get("flood_n", 6)) - 1))],
            [_tg("ضد تبچی", s, "tabchi", "spam"), _tg("ضد حمله", s, "raid", "alert")],
            [_tg("کپچای ورود", s, "captcha", "captcha"), _tg("ضد خیانت", s, "abm", "fingerprint")],
            [_tg("قفل نام و عکس گروپ", s, "lock_info", "lock", 0)],
            [_tg("سپر مشترک", s, "shield", "shield"), _tg("بررسی کانال لینک‌ها", s, "link_check", "link")],
            [B("ورود با تأیید: %s" % {0: "خاموش", 1: "کپچا", 2: "دستی"}.get(int(s.get("join_mode", 0) or 0), "خاموش"), "wp:J:p", "success" if s.get("join_mode") else None, "captcha")],
            [_tg("ضد فحش", s, "ai", "filter"), _tg("ضد مواد", s, "drugs", "no")],
            [_tg("لیست سیاه", s, "gban", "ban"), _tg("فیلتر متن پورن", s, "porn_text", "text")],
            [B(("● " if int(1 if s.get("report") is None else s.get("report")) == v else "") + fa, "wp:s:v:report:%d" % v,
               "success" if int(1 if s.get("report") is None else s.get("report")) == v else None, "report")
             for v, fa in ((1, "گزارش‌ها: پیوی مدیران"), (2, "در گروپ"), (0, "خاموش"))]]
    nh = 24 if s.get("newbie_h") is None else int(s.get("newbie_h"))
    rows.append([B(("● " if nh == h else "") + fa, "wp:s:v:newbie_h:%d" % h, "success" if nh == h else None, "welcome" if h == 0 else None)
                 for h, fa in ((0, "تازه‌واردها: خاموش"), (6, "6 ساعت"), (24, "24 ساعت"), (72, "3 روز"))])
    if nh:
        rows.append([B("%s: %s" % (fa, "بسته" if s.get(k, 1) else "آزاد"), "wp:s:t:" + k, "success" if s.get(k, 1) else "danger", ic)
                     for k, fa, ic in (("nb_link", "لینک", "link"), ("nb_fwd", "فوروارد", "forward"), ("nb_media", "رسانه", "photo"))])
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    txt = "%s\n%s <b>محافظت</b>\n\nسبز = روشن · سرخ = خاموش · آبی = انتخاب فعلی\n\n<b>ضد پورن:</b> سطح و مجازات\n<b>ضد فلود:</b> پیام پشت‌سرهم\n<b>ضد تبچی:</b> حساب‌های تبلیغاتی خودکار\n<b>ضد خیانت:</b> ادمینی که دسته‌جمعی بیرون یا سکوت می‌کند، به مالک خبر می‌رود و از حد که گذشت عزل می‌شود\n<b>قفل نام و عکس:</b> اگر ادمینی نام یا عکس گروپ را عوض کرد، ربات خودش از پشتیبان برمی‌گرداند\n<b>ورود با تأیید:</b> کسی بی‌بررسی وارد نمی‌شود؛ کپچا در پیوی ربات یا تأیید مالک\n<b>سپر مشترک:</b> کسی که در گروپ دیگری به خاطر پورن یا تبچی گرفته شده وارد شود، به مالک خبر می‌رود\n<b>بررسی کانال لینک‌ها:</b> لینک کانال پورن پاک می‌شود، حتی وقتی لینک آزاد است\n<b>گزارش‌ها:</b> «گزارش» اعضا به کجا برسد\n<b>تازه‌واردها:</b> عضو تازه چند ساعت اول لینک، فوروارد و رسانه نمی‌فرستد" % (
        _crumb("تنظیمات", "محافظت"), E("shield", "🛡"))
    return txt, KB(rows)


async def page_warn(bot, cid, uid):
    s = APP["group"](cid)["s"]
    wm, wh = int(s.get("warn_max", 3)), int(s.get("warn_mute_hours", 24))
    rows = [[B("+", "wp:s:v:warn_max:%d" % min(10, wm + 1)), B("سقف اخطار: %d" % wm, "wp:0"), B("−", "wp:s:v:warn_max:%d" % max(1, wm - 1))],
            _pick([("mute", "سکوت"), ("ban", "بن"), ("delete", "فقط پاک")], "ban" if s.get("warn_action") == "kick" else s.get("warn_action", "mute"), "wp:s:v:warn_action"),
            [B("+", "wp:s:v:warn_mute_hours:%d" % min(720, wh * 2)), B("مدت سکوت: %d ساعت" % wh, "wp:0"), B("−", "wp:s:v:warn_mute_hours:%d" % max(1, wh // 2))]]
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    txt = "%s\n%s <b>اخطار و مجازات</b>\n\nبا رسیدن به سقف اخطار، مجازات اجرا می‌شود. اخطارها بعد از 24 ساعت آرامش یکی‌یکی کم می‌شوند." % (_crumb("تنظیمات", "اخطار و مجازات"), E("warn", "⚠️"))
    return txt, KB(rows)


async def page_night(bot, cid, uid):
    s = APP["group"](cid)["s"]
    a, b = int(s.get("night_from", 23)), int(s.get("night_to", 7))
    rows = [[_tg("حالت شبانه", s, "night", "night", 0)],
            [B("+", "wp:s:v:night_from:%d" % ((a + 1) % 24)), B("از ساعت %02d" % a, "wp:0"), B("−", "wp:s:v:night_from:%d" % ((a - 1) % 24))],
            [B("+", "wp:s:v:night_to:%d" % ((b + 1) % 24)), B("تا ساعت %02d" % b, "wp:0"), B("−", "wp:s:v:night_to:%d" % ((b - 1) % 24))]]
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    txt = "%s\n%s <b>حالت شبانه</b>\n\nدر این ساعت‌ها (به وقت کابل) پیام اعضای عادی پاک می‌شود. با دستور %s هم تنظیم می‌شود." % (_crumb("تنظیمات", "حالت شبانه"), E("night", "🌙"), _c("قفل گروپ 23 تا 7"))
    return txt, KB(rows)


async def page_welcome(bot, cid, uid):
    s = APP["group"](cid)["s"]
    rows = [[_tg("خوش‌آمد", s, "welcome", "welcome")],
            [B("تست خوش‌آمد", "wp:s:wt", "primary", "welcome"), B("متن پیش‌فرض", "wp:s:v:welcome_text:", None, "refresh")]]
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    wt = s.get("welcome_text") or ""
    txt = "%s\n%s <b>خوش‌آمد</b>\n\nمتن فعلی:\n<blockquote>%s</blockquote>\nعوض کردن: %s · عکس: ریپلای روی عکس و %s" % (
        _crumb("تنظیمات", "خوش‌آمد"), E("welcome", "👋"), _h(wt[:300]) if wt else "<i>پیش‌فرض واخان</i>", _c("تنظیم خوش‌آمد متن تازه"), _c("تنظیم عکس خوش‌آمد"))
    return txt, KB(rows)


CITIES = [("Asia/Kabul", "کابل"), ("Asia/Tehran", "تهران"), ("Asia/Dushanbe", "دوشنبه"), ("Europe/Istanbul", "استانبول"), ("Europe/Berlin", "برلین"),
          ("Asia/Dubai", "دبی"), ("Europe/London", "لندن"), ("America/Toronto", "تورنتو")]


async def page_lang(bot, cid, uid):
    g = APP["group"](cid)
    s = g["s"]
    rows = [_pick([("fa", "دری"), ("ps", "پشتو"), ("en", "English")], g["lang"], "wp:s:lg")]
    cur = s.get("city_tz") or "Asia/Kabul"
    cs = [B(("● " if cur == tz else "") + fa, "wp:s:v:city_tz:" + tz, "primary" if cur == tz else None) for tz, fa in CITIES]
    rows += [cs[i:i + 4] for i in range(0, len(cs), 4)]
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    txt = "%s\n%s <b>زبان و شهر</b>\n\nزبان پیام‌های ربات در این گروپ و شهرِ ساعت." % (_crumb("تنظیمات", "زبان و شهر"), E("lang", "🌐"))
    return txt, KB(rows)


async def page_xp(bot, cid, uid):
    s = APP["group"](cid)["s"]
    vn = int(s.get("vban_n", 5))
    dh = s.get("game_daily")
    dh = -1 if dh is None else int(dh)
    rows = [[_tg("سرگرمی و بازی‌ها", s, "games", "game")],
            [B(("● " if dh == h else "") + fa, "wp:s:v:game_daily:%d" % h, "success" if dh == h else None, "time") for h, fa in ((-1, "بازی روز: خاموش"), (20, "20:00"), (21, "21:00"), (22, "22:00"))],
            [B(("● " if int(s.get("stats_auto") or 0) == v else "") + fa, "wp:s:v:stats_auto:%d" % v, "success" if int(s.get("stats_auto") or 0) == v else None, "stats")
             for v, fa in ((0, "گزارش خودکار: خاموش"), (1, "در گروپ"), (2, "پیوی مالک"))],
            [_tg("امتیاز فعالیت", s, "xp", "star"), _tg("رای‌گیری بن", s, "vban", "report")],
            [B("+", "wp:s:v:vban_n:%d" % min(50, vn + 1)), B("رای لازم برای بن: %d" % vn, "wp:0"), B("−", "wp:s:v:vban_n:%d" % max(2, vn - 1))]]
    rows += _nav(home="s", back="wp:s", undo=bool((SESS.get((cid, uid)) or {}).get("undo")))
    txt = "%s\n%s <b>رای، امتیاز و بازی</b>\n\n<b>بازی روز:</b> هر شب سر همان ساعت (وقت گروپ) یک «حدس کلمه» خودش شروع می‌شود.\n<b>گزارش خودکار:</b> کارت آمار هر جمعه ساعت 20 و اول هر ماه ساعت 10.\n\nامتیاز: %s و %s · رای‌گیری: اعضا با %s روی پیام کسی رای می‌دهند." % (_crumb("تنظیمات", "رای و امتیاز"), E("star", "⭐"), _c("رتبه"), _c("برترین‌ها"), _c("رای بن"))
    return txt, KB(rows)


async def page_sub(bot, cid, uid):
    g = APP["group"](cid)
    fd = lambda x: time.strftime("%Y-%m-%d", time.gmtime(x)) if x > time.time() else "—"
    me = APP["ME"]["username"]
    rows = [[B("WakhanPanel", url="https://t.me/%s?startapp=g%s" % (me, str(cid).replace("-", "m")), style="success", icon="apps")]]
    rows += _nav(home="s", back="wp:s")
    txt = "%s\n%s <b>اشتراک</b>\n\nاشتراک تا: <b>%s</b> (%d روز)\nضد پورن تا: <b>%s</b>\n\nخرید و تمدید از داخل WakhanPanel." % (
        _crumb("تنظیمات", "اشتراک"), E("premium", "💎"), fd(g["paid_until"]), _days_left(g), fd(g.get("porn_until", 0)))
    return txt, KB(rows)


async def _admin_list(bot, cid, fresh=False):
    mp = await admin_map(bot, cid, fresh)
    return [a for a in mp.values() if not a.user.is_bot and a.status != "creator"]


def _uname(u):
    n = re.sub(r"[<>&]", "", ((u.first_name or "") + " " + (u.last_name or "")).strip())[:24]
    return n or ("@" + u.username if u.username else str(u.id))


async def page_admins(bot, cid, uid, target=None):
    g = APP["group"](cid)
    s = g["s"]
    rights, role = await rights_of(bot, cid, uid)
    if target:
        cm = (await admin_map(bot, cid)).get(target) or await _member(bot, cid, target)
        tu = cm.user if cm else None
        name = _uname(tu) if tu else str(target)
        tr, trole = await rights_of(bot, cid, target)
        rows = []
        for i in range(0, len(RIGHTS), 2):
            rows.append([B(R_FA[r], "wp:s:adr:%d:%s" % (target, r), "success" if r in tr else "danger", R_ICON[r]) for r in RIGHTS[i:i + 2]])
        rows.append([B("انتخاب ادمین دیگر", "wp:s:ad", "primary", "user_remove")])
        rows += _nav(home="s", back="wp:s:ad")
        ro = "" if can_grant(role) else "\n<i>فقط مالک و ارشد می‌توانند عوض کنند؛ شما فقط می‌بینی.</i>"
        kind = {"owner": "مالک گروپ", "senior": "ارشد", "admin": "ادمین", "developer": "سازنده", "assistant": "دستیار"}.get(trole, "عضو")
        txt = "%s\n%s <b>دسترسی مدیران</b>\n\nادمین: <b>%s</b> (%s) — روی هر حق بزن تا باز یا بسته شود.\nسبز: دارد · سرخ: ندارد%s" % (
            _crumb("تنظیمات", "دسترسی مدیران", name), E("crown", "👑"), _h(name), kind, ro)
        if trole in ("owner", "developer", "assistant"):
            txt += "\n\n<i>حق‌های %s گرفته نمی‌شود.</i>" % kind
        return txt, KB(rows)
    admins = await _admin_list(bot, cid, fresh=True)
    rows = []
    for a in admins[:24]:
        sen = a.user.id in (s.get("seniors") or [])
        ov = _overrides(cid, a.user.id)
        tag = " · ارشد" if sen else (" · %d تغییر" % len(ov) if ov else "")
        safe = "🛡 " if getattr(a, "can_be_edited", False) else "⚠️ "
        rows.append([B(safe + _uname(a.user) + tag, "wp:s:ad:%d" % a.user.id, "primary" if sen else None, "star" if sen else "user_add")])
    rows += _nav(home="s", back="wp:s")
    txt = "%s\n%s <b>دسترسی مدیران</b>\n\nیک ادمین را انتخاب کن تا 9 حقش را ببینی و عوض کنی: بن، سکوت، اخطار، پاکسازی، تنظیمات، ویژه، سنجاق، قفل‌ها، تگ.\n<i>پیش‌فرض از حق‌های تلگرامِ همان ادمین می‌آید؛ ارشدها همه را دارند.</i>" % (
        _crumb("تنظیمات", "دسترسی مدیران"), E("crown", "👑"))
    if not admins:
        txt += "\n\nهنوز ادمینی جز مالک نیست."
    return txt, KB(rows)


async def page_list(bot, cid, uid, kind):
    rows_db = _listed(cid, kind)
    fa = "سکوت" if kind == "mute" else "بن"
    rows = []
    lines = []
    now = time.time()
    for r in rows_db[:20]:
        cm = await _member(bot, cid, r["user_id"])
        name = _uname(cm.user) if cm and cm.user else str(r["user_id"])
        if kind == "mute" and cm and cm.status != "restricted":
            _forget(cid, r["user_id"], "mute")
            continue
        if kind == "ban" and cm and cm.status != "kicked":
            _forget(cid, r["user_id"], "ban")
            continue
        left = ""
        if kind == "mute" and r["until"]:
            left = " · %s" % APP["human_dur"]("fa", max(60, int(r["until"] - now)))
        lines.append("• <a href=\"tg://user?id=%d\">%s</a>%s" % (r["user_id"], _h(name), left))
        rows.append([B("آزاد کردن %s" % name[:18], "wp:s:%s:%d" % ("um" if kind == "mute" else "ub", r["user_id"]), "success", "unmute" if kind == "mute" else "unban")])
    if rows:
        rows.append([B("پاکسازی لیست %s" % fa, "wp:c:cl" + kind, "danger", "purge")])
    rows += _nav(home="s", back="wp:s")
    txt = "%s\n%s <b>لیست %s</b> (%d)\n\n%s" % (_crumb("تنظیمات", "لیست " + fa), E("mute" if kind == "mute" else "ban", "📋"), fa, len(lines),
                                                 "\n".join(lines) or "<i>کسی در لیست نیست.</i>")
    if kind == "mute":
        txt += "\n\n<i>فقط سکوت‌هایی که واخان خودش زده در لیست می‌آیند.</i>"
    return txt, KB(rows)


async def page_confirm(bot, cid, uid, what):
    if what.startswith("pre:"):
        name = what[4:]
        fa, locks, opts = PRESETS.get(name, ("", {}, {}))
        on = [LK_FA[k] + ": " + ST_FA[v] for k, v in locks.items()]
        txt = "%s <b>پیش‌تنظیم «%s»</b> اجرا شود؟\n\nقفل‌ها: %s\nبقیه آزاد. ضد پورن %s، ضد فلود %d پیام، کپچا %s، سقف اخطار %d." % (
            E("alert", "⚠️"), fa, "، ".join(on) or "هیچ", {1: "ملایم", 2: "معمولی", 3: "سخت‌گیر"}.get(opts.get("porn_level", 3), "روشن"), opts.get("flood_n", 6),
            "روشن" if opts.get("captcha") else "خاموش", opts.get("warn_max", 3))
        yes = B("بله، اجرا کن", "wp:d:" + what, "danger", "check")
    elif what == "la1":
        txt = "%s <b>همهٔ %d قفل بسته شود؟</b>\nاعضا فقط متن ساده می‌توانند بفرستند." % (E("alert", "⚠️"), len(LK))
        yes = B("بله، همه قفل", "wp:d:la1", "danger", "lock")
    elif what == "la0":
        txt = "%s <b>همهٔ قفل‌ها باز شود؟</b>\nلینک، فوروارد، ربات… همه آزاد می‌شود." % E("alert", "⚠️")
        yes = B("بله، همه آزاد", "wp:d:la0", "danger", "unlock")
    elif what in ("clmute", "clban"):
        fa = "سکوت" if what == "clmute" else "بن"
        txt = "%s <b>لیست %s پاک شود؟</b>\nهمهٔ این افراد آزاد می‌شوند." % (E("alert", "⚠️"), fa)
        yes = B("بله، همه آزاد", "wp:d:" + what, "danger", "purge")
    else:
        txt, yes = "؟", B("بله", "wp:d:" + what, "danger")
    return txt, KB([[B("نه، منصرف شدم", "wp:s", None, "no"), yes]])


# ---------------- changing settings ----------------
def _snapshot(cid, uid, label):
    g = APP["group"](cid)
    sess = SESS.setdefault((cid, uid), {"eid": 0, "mid": 0, "page": "s", "ts": time.time(), "undo": None, "home": "s"})
    sess["undo"] = (label, copy.deepcopy(g["s"]), time.time())


def _apply(cid, uid, label, fn):
    """fn(s) mutates the settings; the previous state stays for «برگرداندن»"""
    _snapshot(cid, uid, label)
    g = APP["group"](cid)
    fn(g["s"])
    APP["save"](g)
    APP["logit"](cid, uid, "panel", label[:80])


def _undo(cid, uid):
    sess = SESS.get((cid, uid))
    if not sess or not sess.get("undo"):
        return None
    label, before, _ = sess["undo"]
    g = APP["group"](cid)
    g["s"] = before
    APP["save"](g)
    sess["undo"] = None
    APP["logit"](cid, uid, "panel:undo", label[:80])
    return label


def _apply_preset(s, name):
    fa, locks, opts = PRESETS[name]
    for k, _, _, _ in LK:
        set_lock(s, k, locks.get(k, "free"))
    s.update(opts)


# ---------------- callbacks ----------------
async def on_callback(q):
    bot, data = q.bot, q.data or ""
    msg = getattr(q, "message", None)
    cid = msg.chat.id if msg is not None and getattr(msg, "chat", None) else None
    uid = q.from_user.id
    if cid is None:
        return await q.answer()
    sess = SESS.get((cid, uid))
    if sess is None:
        # a public fallback panel pressed by someone else, or a stale panel
        owner = next((k for k, v in SESS.items() if k[0] == cid and v.get("mid") and msg is not None and v["mid"] == getattr(msg, "message_id", -1)), None)
        if owner and owner[1] != uid:
            return await q.answer("این پنل مال شما نیست؛ خودت «تنظیمات» یا «راهنما» بنویس.", show_alert=True)
        if data not in ("wp:x",):
            await q.answer("این پنل کهنه شده؛ دوباره «تنظیمات» یا «راهنما» بنویس.", show_alert=True)
        else:
            await q.answer()
        try:
            eid = getattr(msg, "ephemeral_message_id", None) or (getattr(msg, "model_extra", None) or {}).get("ephemeral_message_id")
            if eid:
                await api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=uid, ephemeral_message_id=eid)
            elif msg is not None and getattr(msg, "message_id", 0):
                await api(bot, "deleteMessage", chat_id=cid, message_id=msg.message_id)
        except Exception:
            pass
        return
    sess["ts"] = time.time()
    parts = data.split(":")
    op = parts[1] if len(parts) > 1 else ""
    g = APP["group"](cid)
    rights, role = await rights_of(bot, cid, uid)
    if op == "L":
        import wlog
        if role is None:
            return await q.answer("فقط مدیران.", show_alert=True)
        return await wlog.on_callback(q, cid, uid, parts, rights)
    if op == "A":
        import wreply
        if role is None:
            return await q.answer("فقط مدیران.", show_alert=True)
        return await wreply.on_callback(q, cid, uid, parts, rights)
    can_set = "settings" in rights
    can_lock = "locks" in rights or can_set

    async def go(page, text_kb):
        await show(bot, cid, uid, text_kb[0], text_kb[1], page=page)
        await q.answer()

    if op == "0":
        return await q.answer()
    if op == "x":
        await q.answer("بسته شد")
        return await close(bot, cid, uid)
    if op == "gm":
        import wgames
        return await go("gm", wgames.menu_page(cid, uid))
    if op == "h":
        sec = parts[2] if len(parts) > 2 else None
        return await go("h", await page_help(bot, cid, uid, sec))
    if op == "u":
        label = _undo(cid, uid)
        await q.answer("برگشت: %s" % label if label else "چیزی برای برگرداندن نیست")
        return await show(bot, cid, uid, *await page_settings(bot, cid, uid, note="↩ <b>برگردانده شد:</b> %s" % _h(label) if label else ""), page="s")
    if op == "r":
        import wremind
        return await wremind.on_callback(q, parts, rights, role)
    if op == "g":
        import wtag
        return await wtag.on_callback(q, parts, rights, role)
    if op == "c":   # confirm screens
        what = ":".join(parts[2:])
        if what in ("la1", "la0") and not can_lock or what.startswith("pre:") and not can_set:
            return await q.answer("حق تنظیمات نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
        if what.startswith("cl") and ("mute" in what and "mute" not in rights or "ban" in what and "ban" not in rights):
            return await q.answer("این حق را نداری.", show_alert=True)
        return await go("c", await page_confirm(bot, cid, uid, what))
    if op == "d":   # do the confirmed thing
        what = ":".join(parts[2:])
        if what.startswith("pre:") and can_set:
            name = what[4:]
            _apply(cid, uid, "پیش‌تنظیم " + PRESETS[name][0], lambda s: _apply_preset(s, name))
            await q.answer("پیش‌تنظیم «%s» اجرا شد" % PRESETS[name][0])
            return await show(bot, cid, uid, *await page_settings(bot, cid, uid, note="✓ <b>پیش‌تنظیم «%s»</b> اجرا شد" % PRESETS[name][0]), page="s")
        if what in ("la1", "la0") and can_lock:
            _apply(cid, uid, "همه قفل" if what == "la1" else "همه آزاد", lambda s: [set_lock(s, k, "delete" if what == "la1" else "free") for k, _, _, _ in LK])
            await q.answer("همه قفل شد" if what == "la1" else "همه آزاد شد")
            return await go("s:l1", await page_locks(bot, cid, uid, 1))
        if what in ("clmute", "clban"):
            kind = "mute" if what == "clmute" else "ban"
            if (kind not in rights):
                return await q.answer("این حق را نداری.", show_alert=True)
            n = 0
            for r in _listed(cid, kind, 200):
                try:
                    if kind == "mute":
                        await APP["unrestrict"](bot, cid, r["user_id"])
                    else:
                        await bot.unban_chat_member(cid, r["user_id"], only_if_banned=True)
                    _forget(cid, r["user_id"], kind)
                    n += 1
                except Exception:
                    pass
            APP["logit"](cid, uid, "panel:clear_" + kind, str(n))
            await q.answer("%d نفر آزاد شد" % n)
            return await go("s:l" + kind[0], await page_list(bot, cid, uid, kind))
        return await q.answer("اجازه نداری.", show_alert=True)
    if op == "s":
        sub = parts[2] if len(parts) > 2 else ""
        if not sub:
            return await go("s", await page_settings(bot, cid, uid))
        if sub in ("l1", "l2"):
            return await go("s:" + sub, await page_locks(bot, cid, uid, int(sub[1])))
        if sub == "lk":
            k, pg = parts[3], int(parts[4])
            return await go("s:l%d" % pg, await page_locks(bot, cid, uid, pg, k or None))
        if sub == "ls":
            k, st, pg = parts[3], parts[4], int(parts[5])
            if not can_lock:
                return await q.answer("حق قفل‌ها نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
            if k in LK_FA and st in STATES:
                _apply(cid, uid, "قفل %s ← %s" % (LK_FA[k], ST_FA[st]), lambda s: set_lock(s, k, st))
                await q.answer("%s ← %s" % (LK_FA[k], ST_FA[st]))
            return await go("s:l%d" % pg, await page_locks(bot, cid, uid, pg, k))
        if sub == "p":
            return await go("s:p", await page_protect(bot, cid, uid))
        if sub == "w":
            return await go("s:w", await page_warn(bot, cid, uid))
        if sub == "n":
            return await go("s:n", await page_night(bot, cid, uid))
        if sub == "wl":
            return await go("s:wl", await page_welcome(bot, cid, uid))
        if sub == "wt":
            try:
                await APP["welcome"](bot, g, q.from_user, force=True)
            except Exception as e:
                _log("test welcome: %s" % e)
            return await q.answer("فرستاده شد")
        if sub == "lang":
            return await go("s:lang", await page_lang(bot, cid, uid))
        if sub == "lg":
            if not can_set:
                return await q.answer("حق تنظیمات نداری.", show_alert=True)
            lg = parts[3]
            if lg in ("fa", "ps", "en"):
                _snapshot(cid, uid, "زبان")
                g["lang"] = lg
                APP["save"](g)
            return await go("s:lang", await page_lang(bot, cid, uid))
        if sub == "xp":
            return await go("s:xp", await page_xp(bot, cid, uid))
        if sub == "sub":
            return await go("s:sub", await page_sub(bot, cid, uid))
        if sub == "ad":
            target = int(parts[3]) if len(parts) > 3 else None
            return await go("s:ad", await page_admins(bot, cid, uid, target))
        if sub == "adr":
            target, r = int(parts[3]), parts[4]
            if not can_grant(role):
                return await q.answer("فقط مالک و ارشد حق می‌دهند.", show_alert=True)
            trole = await role_of(bot, cid, target)
            if trole in ("owner", "developer", "assistant"):
                return await q.answer("حق‌های %s گرفته نمی‌شود." % {"owner": "مالک", "developer": "سازنده", "assistant": "دستیار"}[trole], show_alert=True)
            if trole == "senior" and role not in ("owner", "developer", "assistant"):
                return await q.answer("حق یک ارشد را فقط مالک عوض می‌کند.", show_alert=True)
            if trole is None:
                return await q.answer("این شخص دیگر ادمین نیست.", show_alert=True)
            tr, _ = await rights_of(bot, cid, target)
            new = 0 if r in tr else 1

            def fn(s):
                ov = s.setdefault("rights", {}).setdefault(str(target), {})
                ov[r] = new
            _apply(cid, uid, "حق %s برای %d: %s" % (R_FA[r], target, "داد" if new else "گرفت"), fn)
            await q.answer("%s %s" % (R_FA[r], "داده شد" if new else "گرفته شد"))
            return await go("s:ad", await page_admins(bot, cid, uid, target))
        if sub in ("lm", "lb"):
            return await go("s:" + sub, await page_list(bot, cid, uid, "mute" if sub == "lm" else "ban"))
        if sub in ("um", "ub"):
            kind = "mute" if sub == "um" else "ban"
            if kind not in rights:
                return await q.answer("این حق را نداری.", show_alert=True)
            tid = int(parts[3])
            try:
                if kind == "mute":
                    await APP["unrestrict"](bot, cid, tid)
                else:
                    await bot.unban_chat_member(cid, tid, only_if_banned=True)
                _forget(cid, tid, kind)
                APP["logit"](cid, tid, "cmd:un" + kind, str(uid))
                await q.answer("آزاد شد")
            except Exception as e:
                await q.answer("نشد: %s" % str(e)[:60], show_alert=True)
            return await go("s:l" + kind[0], await page_list(bot, cid, uid, kind))
        if sub == "t":   # toggle
            k = parts[3]
            if not can_set:
                return await q.answer("حق تنظیمات نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
            cur = bool(g["s"].get(k, 0 if k == "night" else 1))
            _apply(cid, uid, "%s %s" % (k, "خاموش" if cur else "روشن"), lambda s: s.__setitem__(k, 0 if cur else 1))
            await q.answer("خاموش شد" if cur else "روشن شد")
            return await _reload(bot, cid, uid, q)
        if sub == "v":   # set value
            k, v = parts[3], ":".join(parts[4:])
            if not can_set:
                return await q.answer("حق تنظیمات نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
            if k in ("porn_level", "flood_n", "flood_t", "warn_max", "warn_mute_hours", "night_from", "night_to", "vban_n", "game_daily", "stats_auto", "report", "newbie_h"):
                val = int(v)
            elif k in ("porn_action", "warn_action", "city_tz", "welcome_text"):
                val = v
            else:
                return await q.answer()
            _apply(cid, uid, "%s = %s" % (k, val), lambda s: s.__setitem__(k, val))
            await q.answer("ثبت شد")
            return await _reload(bot, cid, uid, q)
    return await q.answer()


async def _reload(bot, cid, uid, q):
    page = (SESS.get((cid, uid)) or {}).get("page") or "s"
    fn = {"s:p": page_protect, "s:w": page_warn, "s:n": page_night, "s:wl": page_welcome, "s:lang": page_lang, "s:xp": page_xp}.get(page)
    if fn:
        return await show(bot, cid, uid, *await fn(bot, cid, uid), page=page)
    if page.startswith("s:l") and len(page) == 4 and page[3].isdigit():
        return await show(bot, cid, uid, *await page_locks(bot, cid, uid, int(page[3])), page=page)
    return await show(bot, cid, uid, *await page_settings(bot, cid, uid), page="s")


# ---------------- group text commands handled here ----------------
async def _deny(m, right):
    try:
        await APP["_del"](m.bot, m.chat.id, m.message_id)
    except Exception:
        pass
    await toast(m.bot, m.chat.id, m.from_user.id, "%s شما حق <b>%s</b> ندارید. مالک یا ارشد گروپ از «تنظیمات ← دسترسی مدیران» می‌دهد." % (E("no", "⛔"), R_FA.get(right, right)))


async def _lock_cmd(m, g, verb, rest):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    rest = _norm(rest)
    st = None
    words = rest.split(" ")
    if verb == "قفل" and len(words) > 1 and words[-1] in ST_WORD:
        st = ST_WORD[words[-1]]
        rest = " ".join(words[:-1])
    if rest in ("همه", "all", "کل", "همه چیز"):
        k = "all"
    else:
        k = LOCK_WORDS.get(rest) or LOCK_WORDS.get(rest.replace(" ", "‌"))
        if not k and rest in ("گروپ", "گروه", "گپ", "چت"):
            return False   # «قفل گروپ» belongs to bot.py (closes the chat)
    if not k:
        return False
    rights, role = await rights_of(bot, cid, uid)
    if role is None:
        return True   # members: swallow silently like every admin command
    if "locks" not in rights and "settings" not in rights:
        await _deny(m, "locks")
        return True
    await APP["_del"](bot, cid, m.message_id)
    new = ("delete" if st is None else st) if verb == "قفل" else "free"
    if k == "all":
        _apply(cid, uid, "همه %s" % ("قفل" if verb == "قفل" else "آزاد"), lambda s: [set_lock(s, x, new) for x, _, _, _ in LK])
        await toast(bot, cid, uid, "%s همهٔ قفل‌ها: <b>%s</b>" % (E("lock", "🔒"), ST_FA[new]))
        return True
    _apply(cid, uid, "قفل %s ← %s" % (LK_FA[k], ST_FA[new]), lambda s: set_lock(s, k, new))
    extra = "" if new in ("free", "delete") else " و فرستنده <b>%s</b> می‌گیرد" % ({"warn": "اخطار", "mute": "سکوت", "ban": "بن"}[new])
    await toast(bot, cid, uid, "%s قفل <b>%s</b>: %s%s" % (E(LK_ICON[k], "🔒"), LK_FA[k], ST_FA[new], extra))
    return True


async def _locks_status(m, g):
    s = g["s"]
    on = ["%s: %s" % (LK_FA[k], ST_FA[lock_state(s, k)]) for k, _, _, _ in LK if lock_state(s, k) != "free"]
    await APP["_del"](m.bot, m.chat.id, m.message_id)
    txt = "%s <b>قفل‌های فعال</b> (%d از %d)\n%s" % (E("lock", "🔒"), len(on), len(LK), "\n".join("• " + x for x in on) or "<i>همه آزاد است.</i>")
    rows = [[B("باز کردن تنظیمات قفل‌ها", "wp:s:l1", "success", "lock")], [B("بستن", "wp:x", "danger", "no")]]
    await show(m.bot, m.chat.id, m.from_user.id, txt, KB(rows), page="s:l1", home="s")


async def _purge_n(m, n):
    bot, cid = m.bot, m.chat.id
    ids = list(range(m.message_id, m.message_id - max(1, min(n, 300)) - 1, -1))
    k = 0
    for i in range(0, len(ids), 100):
        try:
            await bot.delete_messages(cid, ids[i:i + 100])
            k += len(ids[i:i + 100])
        except Exception:
            for x in ids[i:i + 100]:
                try:
                    await bot.delete_message(cid, x)
                    k += 1
                except Exception:
                    pass
    APP["logit"](cid, m.from_user.id, "cmd:purge", str(k))
    await toast(bot, cid, m.from_user.id, "%s %d پیام پاک شد" % (E("trash", "🗑"), max(0, k - 1)))


async def _configure(m, g):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    await APP["_del"](bot, cid, m.message_id)
    mp = await admin_map(bot, cid, fresh=True)
    ids = set(mp)
    me = await _me(bot, cid, fresh=True)
    _MEM.clear()
    a = APP["ADM"].get(cid)
    cr = a[3] if a and len(a) > 3 else 0
    owner = ""
    if cr:
        cm = await _member(bot, cid, cr)
        owner = _uname(cm.user) if cm else str(cr)
    seniors = [i for i in (g["s"].get("seniors") or []) if i in ids]
    if len(seniors) != len(g["s"].get("seniors") or []):
        g["s"]["seniors"] = seniors
        APP["save"](g)
    warn = await _bot_warnings(bot, cid)
    lines = ["%s <b>پیکربندی انجام شد</b>" % E("refresh", "🔄"),
             "%s مالک: <b>%s</b>" % (E("crown", "👑"), _h(owner) or "—"),
             "%s ادمین‌ها: <b>%d</b> · ارشدها: <b>%d</b>" % (E("group", "👥"), max(0, len(ids) - 1), len(seniors)),
             "%s ربات: %s" % (E("bot", "🤖"), "ادمین با حق‌های کامل ✅" if me is not None and me.status == "administrator" and not warn else (warn or "ادمین نیست ⛔"))]
    rows = [[B("باز کردن تنظیمات", "wp:s", "success", "settings")], [B("بستن", "wp:x", "danger", "no")]]
    await show(bot, cid, uid, "\n".join(lines), KB(rows), page="s", home="s")


async def _rights_cmd(m, g, arg):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    rights, role = await rights_of(bot, cid, uid)
    if role is None:
        return
    await APP["_del"](bot, cid, m.message_id)
    target = None
    r = m.reply_to_message
    if r and r.from_user and not r.from_user.is_bot:
        target = r.from_user.id
    elif arg and arg.isdigit():
        target = int(arg)
    elif arg and arg.startswith("@"):
        try:
            import wupgrade
            u = await wupgrade.lookup_username(cid, arg[1:])
            target = u.id if u else None
        except Exception:
            target = None
    txt, kb = await page_admins(bot, cid, uid, target)
    await show(bot, cid, uid, txt, kb, page="s:ad", home="s")


async def handle_text(m):
    """returns True when the message was consumed here"""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    tx = _norm(m.text)
    g = APP["group"](cid)
    if tx and APP["active"](g):
        try:
            import wreply
            if await wreply.handle_text(m):
                return True
        except Exception as e:
            _log("reply cmd: %s" % e)
    if not tx or len(tx) > 200:
        return False
    mt = HELP_RX.match(tx)
    if (mt and (not mt.group(2) or mt.group(1).lower() in ("راهنما", "help"))) or tx in HELP_ONE:
        if not APP["active"](g) and not await role_of(bot, cid, u.id):
            return False
        await APP["_del"](bot, cid, m.message_id)
        txt, kb = await page_help(bot, cid, u.id, q=mt.group(2) if mt else None)
        await show(bot, cid, u.id, txt, kb, page="h", home="h")
        return True
    mt = PREVIEW_RX.match(tx)
    if mt:                                             # rev 23: how the settings panel reads in English / Pashto, without switching the group
        role = await role_of(bot, cid, u.id)
        if role is None:
            return False
        await APP["_del"](bot, cid, m.message_id)
        lg = "en" if mt.group(2).lower() in ("انگلیسی", "english") else "ps"
        txt, kb = await page_settings(bot, cid, u.id)
        await show(bot, cid, u.id, txt, kb, page="s", home="s", lang=lg)
        return True
    if SET_RX.match(tx):
        role = await role_of(bot, cid, u.id)
        if role is None:
            if tx in ("مدیریت",):
                return False
            await APP["_del"](bot, cid, m.message_id)
            await toast(bot, cid, u.id, "%s تنظیمات فقط برای ادمین‌های گروپ باز می‌شود." % E("no", "⛔"))
            return True
        await APP["_del"](bot, cid, m.message_id)
        if not APP["active"](g):
            await toast(bot, cid, u.id, "%s اشتراک این گروپ تمام شده؛ اول کریدیت کنین." % E("premium", "💎"))
            return True
        txt, kb = await page_settings(bot, cid, u.id)
        await show(bot, cid, u.id, txt, kb, page="s", home="s")
        return True
    if not APP["active"](g):
        return False
    try:
        import wrank                                   # rev 19: «ترفیع» / «تنزل» / «ادمین‌ها» — admins appointed through the bot
        if wrank.matches(tx) and await wrank.handle_text(m, tx):
            return True
    except Exception as e:
        _log("rank text: %s" % e)
    try:
        import wbetray                                 # rev 20: «پشتیبان گروپ» / «بازگردانی»
        if wbetray.matches(tx) and await wbetray.handle_text(m, tx):
            return True
    except Exception as e:
        _log("betray text: %s" % e)
    try:
        import wjoin                                   # rev 21: «ورود با تأیید»
        if wjoin.matches(tx) and await wjoin.handle_text(m, tx):
            return True
    except Exception as e:
        _log("join text: %s" % e)
    try:
        import wshield                                 # rev 22: «برگرداندن بن» / «برگرداندن سکوت»
        if wshield.matches(tx) and await wshield.handle_text(m, tx):
            return True
    except Exception as e:
        _log("shield text: %s" % e)
    try:
        import wstats
        if (wstats.STATS_RX.match(tx) or wstats.MONTH_RX.match(tx) or wstats.ME_RX.match(tx)) and await wstats.handle_text(m, tx):
            return True
    except Exception as e:
        _log("stats text: %s" % e)
    try:
        import wgames
        if await wgames.handle_text(m, tx):
            return True
    except Exception as e:
        _log("games text: %s" % e)
    import wtag
    if wtag.TAG_RX.match(tx) or wtag.STOP_RX.match(tx) or wtag.OPT_RX.match(tx):
        rights, role = await rights_of(bot, cid, u.id)
        if await wtag.handle_text(m, tx, rights, role):
            return True
    import wlog
    if wlog.CMD_RX.match(tx):
        if await wlog.handle_text(m, tx):
            return True
    import wnewbie
    if wnewbie.OK_RX.match(tx):
        if await wnewbie.handle_text(m, tx):
            return True
    import wreport
    if wreport.REP_RX.match(tx):
        if await wreport.handle_text(m, tx):
            return True
    import wtrans
    if wtrans.TR_RX.match(tx):
        if await wtrans.handle_text(m, tx):
            return True
    import wremind
    if wremind.REM_RX.match(tx) or wremind.LIST_RX.match(tx):
        rights, role = await rights_of(bot, cid, u.id)
        if await wremind.handle_text(m, tx, rights, role):
            return True
    mt = NIGHT_RX.match(tx)
    if mt:
        rights, role = await rights_of(bot, cid, u.id)
        if role is None:
            return False
        if "settings" not in rights:
            await _deny(m, "settings")
            return True
        a, b = int(mt.group(2)) % 24, int(mt.group(3)) % 24
        await APP["_del"](bot, cid, m.message_id)
        _apply(cid, u.id, "حالت شبانه %d-%d" % (a, b), lambda s: s.update(night=1, night_from=a, night_to=b))
        await toast(bot, cid, u.id, "%s حالت شبانه روشن شد: از %02d تا %02d (وقت کابل)" % (E("night", "🌙"), a, b))
        return True
    if LOCKS_RX.match(tx):
        if not await role_of(bot, cid, u.id):
            return False
        await _locks_status(m, g)
        return True
    mt = LOCK_RX.match(tx)
    if mt:
        return await _lock_cmd(m, g, "قفل" if mt.group(1) == "قفل" else "باز", mt.group(2))
    mt = LIST_RX.match(tx)
    if mt:
        rights, role = await rights_of(bot, cid, u.id)
        if role is None:
            return False
        kind = "mute" if "سکوت" in mt.group(1) else "ban"
        await APP["_del"](bot, cid, m.message_id)
        txt, kb = await page_list(bot, cid, u.id, kind)
        await show(bot, cid, u.id, txt, kb, page="s:l" + kind[0], home="s")
        return True
    mt = CLEAR_RX.match(tx)
    if mt:
        rights, role = await rights_of(bot, cid, u.id)
        if role is None:
            return False
        kind = "mute" if "سکوت" in mt.group(1) else "ban"
        if kind not in rights:
            await _deny(m, kind)
            return True
        await APP["_del"](bot, cid, m.message_id)
        txt, kb = await page_confirm(bot, cid, u.id, "cl" + kind)
        await show(bot, cid, u.id, txt, kb, page="c", home="s")
        return True
    mt = DELN_RX.match(tx)
    if mt:
        rights, role = await rights_of(bot, cid, u.id)
        if role is None:
            return False
        if "purge" not in rights:
            await _deny(m, "purge")
            return True
        await _purge_n(m, int(mt.group(2)))
        return True
    mt = RIGHT_RX.match(tx)
    if mt:
        await _rights_cmd(m, g, mt.group(2))
        return True
    if CONF_RX.match(tx):
        rights, role = await rights_of(bot, cid, u.id)
        if role is None:
            return False
        if not can_grant(role):
            await _deny(m, "settings")
            return True
        await _configure(m, g)
        return True
    # rights gate for the commands bot.py handles
    cmd = _bot_cmd(tx)
    if cmd:
        right = cmd[3:] if cmd.startswith("sp:") else CMD_RIGHT.get(cmd)
        if right:
            rights, role = await rights_of(bot, cid, u.id)
            if role not in (None, "developer", "assistant", "owner") and right not in rights:
                await _deny(m, right)
                return True
        if cmd in ("ban", "kick", "mute"):
            try:
                import wbetray
                await wbetray.note_cmd(m, cmd)             # «ضد خیانت» counts bans typed through the bot too
            except Exception as e:
                _log("betray note: %s" % e)
    else:
        try:
            import wreply
            if wreply.rows(cid):
                asyncio.get_running_loop().create_task(wreply.trigger(m, tx))
        except Exception as e:
            _log("reply trigger: %s" % e)
    return False


# ---------------- install ----------------
def _install_i18n(app):
    """rev 23: notices and callback answers of every module are translated for Pashto / English groups"""
    import wi18n
    orig = app["notice"]

    async def notice(bot, cid, text, after=20, **kw):   # WK_I18N
        try:
            text = await wi18n.tr(text, wi18n.lang_of(cid))
        except Exception as e:
            _log("i18n notice: %s" % e)
        return await orig(bot, cid, text, after, **kw)
    if not getattr(orig, "_wk_i18n", False):
        notice._wk_i18n = True
        app["notice"] = notice
    try:
        from aiogram.types import CallbackQuery
        oa = CallbackQuery.answer
        if not getattr(oa, "_wk_i18n", False):
            async def answer(self, text=None, show_alert=None, **kw):
                if text:
                    try:
                        cid = self.message.chat.id if getattr(self, "message", None) is not None else None
                        text = await wi18n.tr(text, wi18n.lang_of(cid))
                    except Exception as e:
                        _log("i18n answer: %s" % e)
                return await oa(self, text=text, show_alert=show_alert, **kw)
            answer._wk_i18n = True
            CallbackQuery.answer = answer
    except Exception as e:
        _log("i18n answer patch: %s" % e)


def install(dp, app):
    APP.update(app)
    try:
        import wi18n, sys
        wi18n.install(app, sys.modules[__name__])
        _install_i18n(app)
        APP["notice"] = app["notice"]
    except Exception as e:
        _log("i18n install: %s" % e)
    _tables()
    _patch_enforcement(app)
    if app.get("BOT") is not None:
        _install_session_mw(app["BOT"])
    try:   # rev 3: default welcome without the member-number / rules / respect lines
        app["GT"]["w_def"] = {
            "fa": "🌸 <b>{name}</b> جان، خوش آمدی!\nبه خانوادهٔ <b>{group}</b> خوش آمدی؛ قدمت مبارک 🌷",
            "ps": "🌸 <b>{name}</b>، ښه راغلې!\n<b>{group}</b> کورنۍ ته ښه راغلې؛ قدم دې مبارک 🌷",
            "en": "🌸 Welcome, <b>{name}</b>!\nGlad to have you in <b>{group}</b> 🌷"}
    except Exception as e:
        _log("welcome text: %s" % e)
    try:
        import wmanual_warn as _wmw
        APP["_wmw"] = _wmw
    except Exception:
        pass
    try:
        import wtag, sys
        wtag.install(app, sys.modules[__name__])
    except Exception as e:
        _log("tag install: %s" % e)
    try:
        import wreview, sys
        wreview.install(app, sys.modules[__name__])
    except Exception as e:
        _log("review install: %s" % e)
    try:
        import wkhyper, sys
        wkhyper.install(app, sys.modules[__name__])
    except Exception as e:
        _log("hyper install: %s" % e)
    try:
        import wlog, sys
        wlog.install(app, sys.modules[__name__])
    except Exception as e:
        _log("log install: %s" % e)
    try:
        import wfch, sys
        wfch.install(app, sys.modules[__name__])
    except Exception as e:
        _log("fch install: %s" % e)
    try:
        import wreply, sys
        wreply.install(app, sys.modules[__name__])
    except Exception as e:
        _log("reply install: %s" % e)
    try:
        import wnewbie, sys
        wnewbie.install(app, sys.modules[__name__])
    except Exception as e:
        _log("newbie install: %s" % e)
    try:
        import wreport, sys
        wreport.install(app, sys.modules[__name__])
    except Exception as e:
        _log("report install: %s" % e)
    try:
        import wowner, sys
        wowner.install(app, sys.modules[__name__])
    except Exception as e:
        _log("owner install: %s" % e)
    try:
        import wstats, sys
        wstats.install(app, sys.modules[__name__])
    except Exception as e:
        _log("stats install: %s" % e)
    try:
        import wgames, sys
        wgames.install(app, sys.modules[__name__])
    except Exception as e:
        _log("games install: %s" % e)
    try:
        import wtrans, sys
        wtrans.install(app, sys.modules[__name__])
    except Exception as e:
        _log("translate install: %s" % e)
    try:
        import wremind, sys
        wremind.install(app, sys.modules[__name__])
    except Exception as e:
        _log("remind install: %s" % e)
    try:
        import wrank, sys
        wrank.install(app, sys.modules[__name__])
    except Exception as e:
        _log("rank install: %s" % e)
    try:
        import wbetray, sys
        wbetray.install(app, sys.modules[__name__])
    except Exception as e:
        _log("betray install: %s" % e)
    try:
        import wjoin, sys
        wjoin.install(app, sys.modules[__name__])
    except Exception as e:
        _log("join install: %s" % e)
    try:
        import wshield, sys
        wshield.install(app, sys.modules[__name__])
    except Exception as e:
        _log("shield install: %s" % e)
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(_sweeper())
        except Exception:
            pass

    @dp.update.outer_middleware()
    async def _panel_mw(handler, event, data):
        try:
            m = getattr(event, "message", None)
            if m is not None and m.chat.type in ("group", "supergroup"):
                try:
                    import wtag
                    wtag.observe(m)
                    import wstats
                    wstats.observe(m)
                except Exception:
                    pass
            if m is not None and m.chat.type in ("group", "supergroup"):
                try:
                    if m.from_user and not m.from_user.is_bot and getattr(m, "sender_chat", None) is None:
                        import wfch
                        wfch.remember(m)
                except Exception as e:
                    _log("fch remember: %s" % e)
                try:
                    import wnewbie
                    for nu in (m.new_chat_members or []):
                        wnewbie.joined(m.chat.id, nu)
                    if not m.new_chat_members and await wnewbie.check(m):
                        return None
                except Exception as e:
                    _log("newbie: %s" % e)
            cmu = getattr(event, "chat_member", None)
            if cmu is not None and cmu.chat.type == "channel":
                try:
                    import wfch
                    await wfch.on_channel_join(data.get("bot") or APP.get("BOT"), cmu)
                except Exception as e:
                    _log("fch channel: %s" % e)
            if cmu is not None:
                try:
                    old, new = cmu.old_chat_member, cmu.new_chat_member
                    was_in = old.status in ("member", "administrator", "creator") or (old.status == "restricted" and getattr(old, "is_member", False))
                    now_in = new.status == "member" or (new.status == "restricted" and getattr(new, "is_member", False))
                    if not was_in and now_in and cmu.chat.type in ("group", "supergroup"):
                        import wnewbie
                        wnewbie.joined(cmu.chat.id, new.user)
                        try:
                            import wshield                         # rev 22: «سپر مشترک»
                            await wshield.on_join(data.get("bot") or APP.get("BOT"), cmu.chat.id, new.user)
                        except Exception as e:
                            _log("shield join: %s" % e)
                    if was_in != now_in and cmu.chat.type in ("group", "supergroup"):
                        import wlog
                        wlog.member(cmu.chat.id, new.user, now_in)
                except Exception as e:
                    _log("newbie cmu: %s" % e)
                try:
                    import wbetray                                 # rev 20: «ضد خیانت» — what admins do to members / admins
                    await wbetray.on_member(data.get("bot") or APP.get("BOT"), cmu)
                except Exception as e:
                    _log("betray cmu: %s" % e)
                try:
                    if (old.status == "administrator") != (new.status == "administrator"):
                        import wrank
                        await wrank.on_member(data.get("bot") or APP.get("BOT"), cmu)
                except Exception as e:
                    _log("rank cmu: %s" % e)
            if m is not None and m.chat.type in ("group", "supergroup") and m.from_user and not m.from_user.is_bot \
                    and getattr(m, "sender_chat", None) is None and re.search(r"t(?:elegram)?\.me/|telegram\.dog/", (m.text or m.caption or "") + " ".join(
                        (e.url or "") for e in (m.entities or []) + (m.caption_entities or []) if e.type == "text_link"), re.I):
                try:
                    import wshield                                 # rev 22: links to porn channels
                    if await wshield.check_links(m):
                        return None
                except Exception as e:
                    _log("shield links: %s" % e)
            if m is not None and m.chat.type in ("group", "supergroup") and m.from_user and not m.from_user.is_bot and m.text \
                    and getattr(m, "sender_chat", None) is None:
                if await handle_text(m):
                    return None
            cjr = getattr(event, "chat_join_request", None)
            if cjr is not None:
                try:
                    import wjoin                                   # rev 21: «ورود با تأیید»
                    await wjoin.on_request(cjr)
                except Exception as e:
                    _log("join request: %s" % e)
                return None
            q = getattr(event, "callback_query", None)
            mcm = getattr(event, "my_chat_member", None)
            if mcm is not None:
                try:
                    if mcm.chat.type in ("group", "supergroup") and mcm.new_chat_member.status == "administrator" \
                            and mcm.old_chat_member.status != "administrator":
                        import wowner
                        asyncio.get_running_loop().create_task(wowner.on_promoted(data.get("bot") or APP.get("BOT"), mcm))
                except Exception as e:
                    _log("owner mcm: %s" % e)
                try:
                    import wbetray
                    await wbetray.on_my_member(data.get("bot") or APP.get("BOT"), mcm)
                except Exception as e:
                    _log("betray mcm: %s" % e)
            if m is not None and m.chat.type in ("group", "supergroup") and (m.new_chat_title or m.new_chat_photo or getattr(m, "delete_chat_photo", False)):
                try:
                    import wbetray
                    await wbetray.on_message(m)
                except Exception as e:
                    _log("betray msg: %s" % e)
            if m is not None and m.chat.type == "private" and m.from_user and (getattr(m, "chat_shared", None) is not None or (m.text or "").startswith("/start log_")):
                try:
                    import wlog
                    if await wlog.handle_private(m):
                        return None
                except Exception as e:
                    _log("log pm: %s" % e)
            try:
                import wmini
                wmini.ensure_menu(data.get("bot") or APP.get("BOT"))
                if m is not None and m.chat.type == "private" and (m.text or "").startswith("/start"):
                    wmini.menu_for_chat(data.get("bot") or APP.get("BOT"), m.chat.id)   # bot.py's /start points this chat's «پنل» at the old app
            except Exception as e:
                _log("mini menu: %s" % e)
            if m is not None and m.chat.type == "private" and m.text and m.from_user:
                try:
                    import wowner
                    if await wowner.handle_private(m):
                        return None
                except Exception as e:
                    _log("owner pm: %s" % e)
                try:
                    import wmini
                    if await wmini.handle_private(m):
                        return None
                except Exception as e:
                    _log("mini pm: %s" % e)
            if q is not None and (q.data or "").startswith("wp:V:"):
                try:
                    import wreview
                    await wreview.on_callback(q)
                except Exception as e:
                    _log("review cb: %s" % e)
                return None
            if q is not None and (q.data or "").startswith("wp:F:"):
                try:
                    import wfch
                    await wfch.on_callback(q)
                except Exception as e:
                    _log("fch cb: %s" % e)
                return None
            if q is not None and (q.data or "").startswith("wp:P:"):
                try:
                    import wreport
                    await wreport.on_callback(q)
                except Exception as e:
                    _log("report cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:O:"):
                try:
                    import wowner
                    await wowner.on_callback(q)
                except Exception as e:
                    _log("owner cb: %s" % e)
                return None
            pa = getattr(event, "poll_answer", None)
            if pa is not None:
                try:
                    import wgames
                    await wgames.on_poll_answer(pa)
                except Exception as e:
                    _log("poll answer: %s" % e)
            if q is not None and (q.data or "").startswith("wp:S:"):
                try:
                    import wstats
                    await wstats.on_callback(q)
                except Exception as e:
                    _log("stats cb: %s" % e)
                return None
            if q is not None and (q.data or "").startswith("wp:G:"):
                try:
                    import wgames
                    await wgames.on_callback(q)
                except Exception as e:
                    _log("games cb: %s" % e)
                    try:
                        await q.answer()
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:T:"):
                try:
                    import wtrans
                    await wtrans.on_public_cb(q)
                except Exception as e:
                    _log("translate cb: %s" % e)
                return None
            if q is not None and (q.data or "").startswith("wp:R:"):
                try:
                    import wremind
                    await wremind.on_public_cb(q)
                except Exception as e:
                    _log("remind cb: %s" % e)
                return None
            if q is not None and (q.data or "").startswith("wp:H:"):
                try:
                    import wshield
                    await wshield.on_callback(q)
                except Exception as e:
                    _log("shield cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:Y:"):
                try:
                    import wkhyper
                    await wkhyper.on_callback(q)
                except Exception as e:
                    _log("hyper cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:J:"):
                try:
                    import wjoin
                    await wjoin.on_callback(q)
                except Exception as e:
                    _log("join cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:X:"):
                try:
                    import wbetray
                    await wbetray.on_callback(q)
                except Exception as e:
                    _log("betray cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:K:"):
                try:
                    import wrank
                    await wrank.on_callback(q)
                except Exception as e:
                    _log("rank cb: %s" % e)
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
            if q is not None and (q.data or "").startswith("wp:"):
                try:
                    await on_callback(q)
                except Exception as e:
                    _log("callback %s: %s" % (q.data, e))
                    try:
                        await q.answer("خطا؛ دوباره امتحان کن.")
                    except Exception:
                        pass
                return None
        except Exception as e:
            _log("mw: %s" % e)
        return await handler(event, data)
    app["log"].info("panel rev %d ready", PANEL_REV)
