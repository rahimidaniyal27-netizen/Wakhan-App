"""wnewbie — newcomer period: for the first hours after joining, a new member's links, forwards and media are removed
(text, stickers and voice stay free). First removal → a private note with the end time; third → mute until the period ends.
«تایید عضو» (reply, needs the «ویژه» right) ends it early. Admins and ویژه members are never held.
Settings: s["newbie_h"] 0/6/24/72 (default 24) · s["nb_link"], s["nb_fwd"], s["nb_media"] (default on). Installed by wpanel."""
import re
import time

P = None
APP = {}
NB = {}            # (cid, uid) -> [until, hits, noted]
OK_RX = re.compile(r"^[/!]?(تایید عضو|تأیید عضو|آزاد تازه‌وارد|آزاد تازه وارد|تایید تازه‌وارد|تایید تازه وارد)(?:@\w+)?$")
LINK_RX = re.compile(r"(https?://|www\.|t\.me/|telegram\.me/|telegram\.dog/|tg://)", re.I)
MEDIA = ("photo", "video", "animation", "document", "audio", "video_note", "contact", "location", "venue", "poll", "story", "paid_media")
HOURS = (0, 6, 24, 72)


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.execute("create table if not exists wk_newbie(chat_id integer, user_id integer, until integer, hits integer default 0, primary key(chat_id, user_id))")
        c.execute("delete from wk_newbie where until<?", (int(time.time()),))
        for cid, uid, until, hits in c.execute("select chat_id, user_id, until, hits from wk_newbie").fetchall():
            NB[(cid, uid)] = [until, hits, 0]


def hours(s):
    h = s.get("newbie_h")
    return 24 if h is None else int(h)


def _clock(cid, ts):
    import datetime
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
        d, now = datetime.datetime.fromtimestamp(ts, tz), datetime.datetime.now(tz)
    except Exception:
        d, now = datetime.datetime.utcfromtimestamp(ts + 16200), datetime.datetime.utcfromtimestamp(time.time() + 16200)
    day = "" if d.date() == now.date() else "فردا " if (d.date() - now.date()).days == 1 else "%d روز دیگر، " % (d.date() - now.date()).days
    return "%s%s" % (day, d.strftime("%H:%M"))


def joined(cid, user):
    """a member joined (service message or chat_member update)"""
    try:
        if user is None or user.is_bot:
            return
        g = APP["group"](cid)
        h = hours(g["s"])
        if not h or not APP["active"](g):
            return
        until = int(time.time()) + h * 3600
        NB[(cid, user.id)] = [until, 0, 0]
        with _db() as c:
            c.execute("insert or replace into wk_newbie values(?,?,?,0)", (cid, user.id, until))
    except Exception as e:
        P._log("newbie join: %s" % e)


def release(cid, uid):
    NB.pop((cid, uid), None)
    with _db() as c:
        c.execute("delete from wk_newbie where chat_id=? and user_id=?", (cid, uid))


def _what(m, s):
    """'link' / 'forward' / 'media' when this message breaks the newcomer rules"""
    via = getattr(m, "via_bot", None)
    if via and via.id in P._whisper_bots():
        return None
    if s.get("nb_fwd", 1) and (getattr(m, "forward_origin", None) or getattr(m, "forward_from", None) or getattr(m, "forward_from_chat", None)):
        return "forward"
    if s.get("nb_media", 1) and any(getattr(m, k, None) for k in MEDIA):
        return "media"
    if s.get("nb_link", 1):
        txt = (getattr(m, "text", None) or "") + " " + (getattr(m, "caption", None) or "")
        if LINK_RX.search(txt) or any(e.type in ("url", "text_link") for e in P._ents(m)):
            return "link"
        if getattr(m, "reply_markup", None):   # inline buttons carry links
            return "link"
    return None


WHAT_FA = {"link": "لینک", "forward": "فوروارد", "media": "عکس و رسانه"}


async def check(m):
    """True when the message was removed here"""
    u = getattr(m, "from_user", None)
    if u is None or u.is_bot or getattr(m, "sender_chat", None) is not None:
        return False
    cid = m.chat.id
    v = NB.get((cid, u.id))
    if not v:
        return False
    now = time.time()
    if v[0] <= now:
        release(cid, u.id)
        return False
    g = APP["group"](cid)
    s = g["s"]
    if not hours(s) or not APP["active"](g):
        return False
    what = _what(m, s)
    if not what:
        return False
    bot = m.bot
    try:
        import wexceptions as we
        if we.special(cid, u.id):
            release(cid, u.id)
            return False
    except Exception:
        pass
    if await P.role_of(bot, cid, u.id):
        release(cid, u.id)
        return False
    await APP["_del"](bot, cid, m.message_id)
    v[1] += 1
    with _db() as c:
        c.execute("update wk_newbie set hits=? where chat_id=? and user_id=?", (v[1], cid, u.id))
    APP["logit"](cid, u.id, "newbie:" + what, str(v[1]))
    if v[1] >= 3:
        try:
            from aiogram.types import ChatPermissions
            await bot.restrict_chat_member(cid, u.id, ChatPermissions(can_send_messages=False), until_date=int(v[0]))
            name = re.sub(r"[<>&]", "", u.first_name or "")[:28] or "کاربر"
            await APP["notice"](bot, cid, "%s <b>%s</b> تا %s سکوت شد — سه بار %s فرستاد." % (P.E("mute", "🔇"), name, _clock(cid, v[0]), WHAT_FA[what]), 30)
        except Exception as e:
            P._log("newbie mute: %s" % e)
        release(cid, u.id)
        return True
    if not v[2] or now - v[2] > 300:
        v[2] = now
        free = ["متن"] + (["استیکر"] if s.get("nb_media", 1) else ["استیکر", "عکس"]) + ["ویس"]
        await P.toast(bot, cid, u.id, "%s <b>تو تازه به گروپ آمده‌ای</b>\nتا <b>%s</b> فقط %s بفرست.\n<i>%s بعد از آن آزاد می‌شود.</i>" % (
            P.E("welcome", "👋"), _clock(cid, v[0]), "، ".join(free[:-1]) + " و " + free[-1],
            "، ".join(WHAT_FA[k] for k, on in (("link", s.get("nb_link", 1)), ("forward", s.get("nb_fwd", 1)), ("media", s.get("nb_media", 1))) if on)))
    return True


async def handle_text(m, tx):
    """«تایید عضو» as a reply. True = consumed"""
    if not OK_RX.match(tx):
        return False
    bot, cid, u = m.bot, m.chat.id, m.from_user
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    await APP["_del"](bot, cid, m.message_id)
    if "special" not in rights:
        await P.toast(bot, cid, u.id, "%s برای %s حق «ویژه» لازم است؛ مالک یا ارشد می‌تواند بدهد." % (P.E("no", "⛔"), P._c("تایید عضو")))
        return True
    r = m.reply_to_message
    if r is None or r.from_user is None or r.from_user.is_bot:
        await P.toast(bot, cid, u.id, "%s روی پیام عضو تازه ریپلای بزن و بنویس %s" % (P.E("welcome", "👋"), P._c("تایید عضو")))
        return True
    tu = r.from_user
    name = re.sub(r"[<>&]", "", tu.first_name or "")[:28] or "کاربر"
    if (cid, tu.id) not in NB:
        await P.toast(bot, cid, u.id, "%s <b>%s</b> در دورهٔ تازه‌وارد نیست." % (P.E("ok", "✅"), name))
        return True
    release(cid, tu.id)
    APP["logit"](cid, u.id, "newbie:ok", str(tu.id))
    await APP["notice"](bot, cid, "%s <b>%s</b> از دورهٔ تازه‌وارد آزاد شد." % (P.E("ok", "✅"), name), 30)
    return True


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
