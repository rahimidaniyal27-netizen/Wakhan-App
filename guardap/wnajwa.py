"""WAKHAN Guard — نجوا v2 (WK_NAJWA_V2): whispers written and read inside the group.

Uses Telegram ephemeral messages (Bot API 10.2+), seen only by one user and the bot:
  1. A member replies to someone and types «نجوا» -> the bot shows ONLY the sender a prompt.
  2. The sender replies to that prompt; the reply is invisible to everyone but the bot.
  3. The bot posts a sealed whisper as a reply to the receiver's message, tagging the receiver,
     with one button «🔒 خواندن نجوا».
  4. Only the receiver can open it: the post turns into the whisper, for the receiver only
     (no 200-character limit). There the receiver can answer («جواب دادن») or close it.
Anyone else gets a private «فضولی نکو!». The old private-chat way stays as a fallback.
"""
import asyncio, html, json, re, secrets, time
from datetime import datetime, timedelta, timezone

import aiohttp

RL = "\u200f"
MAX_LEN = 3500
PEND = {}          # (chat, user) -> pending whisper being written
SEEN_PROMPT = {}   # (chat, user) -> time the last prompt was sent (old-app fallback)
APP = {}
_S = {"http": None}


def _h(s):
    return html.escape(str(s or ""), quote=False)


def _plain(u):
    n = ((u.first_name or "") + (" " + u.last_name if getattr(u, "last_name", None) else "")).strip()
    return re.sub(r"[<>&]", "", n)[:30] or "User"


def _ce(key, fb):
    try:
        return APP["_wv"].custom(key, fb, APP)
    except Exception:
        return fb


def _tag(uid, name):
    name = _h(name)
    return '<a href="tg://user?id=%d">%s</a>' % (uid, name) if uid else name


def _btn(text, data, style):
    try:
        return APP["btn"](text, data, style).model_dump(exclude_none=True)
    except Exception:
        return {"text": text, "callback_data": data}


def _db():
    return APP["db"]()


def _table():
    with _db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS najwa(id TEXT PRIMARY KEY, cid INTEGER, from_id INTEGER, from_name TEXT,"
                  " to_id INTEGER, to_name TEXT, text TEXT, ts INTEGER, post_mid INTEGER DEFAULT 0, parent TEXT DEFAULT '',"
                  " seen_ts INTEGER DEFAULT 0)")
        c.execute("DELETE FROM najwa WHERE ts < ?", (int(time.time()) - 90 * 86400,))


def _get(wid):
    with _db() as c:
        r = c.execute("select * from najwa where id=?", (wid,)).fetchone()
    return dict(r) if r else None


async def api(bot, method, **params):
    """raw Bot API call (aiogram 3.13 does not know ephemeral messages yet); returns (ok, result_or_error)"""
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    url = bot.session.api.api_url(token=bot.token, method=method)
    body = {k: v for k, v in params.items() if v is not None}
    try:
        async with _S["http"].post(url, json=body) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else d.get("description", "")


def _local_time(g):
    tz = None
    try:
        name = (g.get("s") or {}).get("city_tz")
        if name:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(name)
    except Exception:
        tz = None
    tz = tz or timezone(timedelta(hours=4, minutes=30))
    return datetime.now(tz).strftime("%H:%M")


# ---------------- texts (every line starts with a right-to-left mark and ends with Dari words) ----------------
def t_prompt(to_name, answer=False):
    if answer:
        return "%s%s جواب نجوا برای <b>%s</b> جان\n%sروی همین پیام ریپلای بزن و جوابت را بنویس" % (RL, _ce("undo", "↩️"), _h(to_name), RL)
    return "%s%s نجوا برای <b>%s</b> جان\n%sروی همین پیام ریپلای بزن و نجوایت را بنویس" % (RL, _ce("lock", "🔒"), _h(to_name), RL)


def t_post(w):
    to = _tag(w["to_id"], w["to_name"])
    if w.get("parent"):
        s = "%s%s %s جان، جواب نجوایت از <b>%s</b> رسید" % (RL, _ce("bell", "🔔"), to, _h(w["from_name"]))
    else:
        s = "%s%s %s جان، یک نجوا از <b>%s</b> داری" % (RL, _ce("bell", "🔔"), to, _h(w["from_name"]))
    if w.get("seen_ts"):
        s += "\n%s%s ساعت %s خوانده شد" % (RL, _ce("approved", "✅"), w.get("seen_hm", ""))
    return s


def kb_post(wid):
    return {"inline_keyboard": [[_btn("🔒 خواندن نجوا", "nj:~w" + wid, "success")]]}


def kb_open(wid):
    return {"inline_keyboard": [[_btn("🔒 بستن", "nj:~c" + wid, "danger"), _btn("↩️ جواب دادن", "nj:~r" + wid, "primary")]]}


# ---------------- 1. «نجوا» in the group ----------------
def _target(m):
    r = m.reply_to_message
    u = m.from_user
    for e in (m.entities or []):
        if e.type == "text_mention" and e.user and not e.user.is_bot:
            return e.user.id, _plain(e.user), r.message_id if r else 0
        if e.type == "mention":
            return 0, (m.text or "")[e.offset:e.offset + e.length], r.message_id if r else 0
    arg = ((m.text or "").split(maxsplit=1)[1:] or [""])[0].strip()
    if re.fullmatch(r"\d{4,15}", arg):
        return int(arg), arg, r.message_id if r else 0
    if r and r.from_user and not r.from_user.is_bot and r.from_user.id != u.id:
        return r.from_user.id, _plain(r.from_user), r.message_id
    if r and r.from_user and r.from_user.is_bot:   # «نجوا» on a whisper post: answer its sender
        with _db() as c:
            w = c.execute("select from_id, from_name, to_id from najwa where cid=? and post_mid=?", (m.chat.id, r.message_id)).fetchone()
        if w and w["to_id"] == u.id:
            return w["from_id"], w["from_name"], r.message_id
    return None


async def start(m, g, old):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    hit = _target(m)
    if not hit:
        return await old(m, g)
    to_id, to_name, reply_mid = hit
    me = APP.get("ME", {}).get("id")
    if to_id == u.id or to_id == me or (to_name.lower() == "@" + (u.username or "").lower()):
        return await old(m, g)
    k = (cid, u.id)
    # the same person asks twice within a minute -> their app probably cannot show private messages: old way
    if time.time() - SEEN_PROMPT.get(k, 0) < 60 and k in PEND:
        SEEN_PROMPT.pop(k, None)
        PEND.pop(k, None)
        return await old(m, g)
    if to_id and to_name == str(to_id):
        try:
            to_name = _plain((await bot.get_chat_member(cid, to_id)).user)
        except Exception:
            pass
    try:
        await APP["_del"](bot, cid, m.message_id)
    except Exception:
        pass
    ok = await _prompt(bot, cid, u.id, to_name, answer=False)
    if not ok:
        return await old(m, g)
    PEND[k] = {"to": to_id, "to_name": re.sub(r"[<>&]", "", to_name)[:32], "reply": reply_mid, "parent": "",
               "from_name": _plain(u), "ts": time.time(), "lg": g.get("lang", "fa")}
    SEEN_PROMPT[k] = time.time()


async def _prompt(bot, cid, uid, to_name, answer):
    base = dict(chat_id=cid, text=t_prompt(to_name, answer), parse_mode="HTML",
                ephemeral_message_parameters={"receiver_user_id": uid})
    ok, res = await api(bot, "sendMessage", reply_markup={"force_reply": True, "input_field_placeholder": "متن نجوا…"}, **base)
    if not ok:
        ok, res = await api(bot, "sendMessage", **base)
    if ok and isinstance(res, dict) and not res.get("ephemeral_message_id"):
        # the server did not make it private: remove it at once and use the old way
        await api(bot, "deleteMessage", chat_id=cid, message_id=res.get("message_id"))
        return False
    if ok and isinstance(res, dict):
        PEND.setdefault("_eid", {})[(cid, uid)] = res.get("ephemeral_message_id", 0)
    return ok


# ---------------- 2. the hidden reply with the whisper text ----------------
async def on_ephemeral(m):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    if not u:
        return
    k = (cid, u.id)
    p = PEND.get(k)
    eid = (m.model_extra or {}).get("ephemeral_message_id", 0)
    say = lambda text: api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML",
                           ephemeral_message_parameters={"receiver_user_id": u.id},
                           reply_parameters={"ephemeral_message_id": eid} if eid else None)
    if not p or time.time() - p["ts"] > 900:
        PEND.pop(k, None)
        return
    txt = (m.text or "").strip()
    if not txt:
        return await say("%s%s نجوا فقط می‌تواند متن باشد" % (RL, _ce("warn", "⚠️")))
    if len(txt) > MAX_LEN:
        return await say("%s%s نجوا باید کمتر از %d حرف باشد" % (RL, _ce("warn", "⚠️"), MAX_LEN))
    PEND.pop(k, None)
    SEEN_PROMPT.pop(k, None)
    wid = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")
    w = {"id": wid, "cid": cid, "from_id": u.id, "from_name": p["from_name"], "to_id": p["to"], "to_name": p["to_name"],
         "text": txt, "ts": int(time.time()), "post_mid": 0, "parent": p["parent"], "seen_ts": 0}
    with _db() as c:
        c.execute("insert into najwa(id,cid,from_id,from_name,to_id,to_name,text,ts,parent) values(?,?,?,?,?,?,?,?,?)",
                  (wid, cid, u.id, w["from_name"], w["to_id"], w["to_name"], txt, w["ts"], w["parent"]))
    from aiogram.types import InlineKeyboardMarkup as KM
    kb = KM.model_validate(kb_post(wid))
    sent = None
    try:
        sent = await bot.send_message(cid, t_post(w), reply_markup=kb, parse_mode="HTML",
                                      reply_to_message_id=p["reply"] or None, allow_sending_without_reply=True)
    except Exception:
        try:
            sent = await bot.send_message(cid, t_post(w), reply_markup=kb, parse_mode="HTML")
        except Exception:
            sent = None
    if sent:
        with _db() as c:
            c.execute("update najwa set post_mid=? where id=?", (sent.message_id, wid))
        await say("%s%s نجوایت برای <b>%s</b> فرستاده شد" % (RL, _ce("approved", "✅"), _h(w["to_name"])))
    else:
        await say("%s%s نجوا فرستاده نشد، دوباره امتحان کن" % (RL, _ce("warn", "⚠️")))
    pe = PEND.get("_eid", {}).pop(k, 0)
    if pe:
        await asyncio.sleep(1)
        await api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=u.id, ephemeral_message_id=pe)


# ---------------- 3. buttons ----------------
def _is_receiver(w, u):
    if w["to_id"]:
        return u.id == w["to_id"]
    return bool(u.username) and w["to_name"].lower() == "@" + u.username.lower()


async def on_callback(q):
    bot, u, data = q.bot, q.from_user, q.data
    act, wid = data[4], data[5:]
    w = _get(wid)
    msg = q.message
    cid = msg.chat.id if msg else (w["cid"] if w else 0)
    eid = (getattr(msg, "model_extra", None) or {}).get("ephemeral_message_id", 0) if msg else 0
    if not w:
        return await q.answer("⌛ این نجوا دیگر نیست", show_alert=True)
    if act == "c":   # close the private view
        if eid:
            await api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=u.id, ephemeral_message_id=eid)
        return await q.answer()
    if act == "r":   # answer
        if not _is_receiver(w, u):
            return await q.answer("🙈", show_alert=False)
        if eid:
            await api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=u.id, ephemeral_message_id=eid)
        ok = await _prompt(bot, cid, u.id, w["from_name"], answer=True)
        if ok:
            PEND[(cid, u.id)] = {"to": w["from_id"], "to_name": w["from_name"], "reply": w["post_mid"], "parent": wid,
                                 "from_name": _plain(u), "ts": time.time(), "lg": "fa"}
            SEEN_PROMPT[(cid, u.id)] = time.time()
        return await q.answer()
    # act == "w": read
    if _is_receiver(w, u):
        body = "\n".join(RL + _h(line) for line in w["text"].split("\n"))
        text = "%s%s <b>نجوای %s برای تو</b>\n<blockquote expandable>%s</blockquote>" % (RL, _ce("unlock", "🔓"), _h(w["from_name"]), body)
        ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", protect_content=True,
                            reply_markup=kb_open(wid),
                            ephemeral_message_parameters={"callback_query_id": q.id, "replace_callback_query_message": True})
        if ok and isinstance(res, dict) and res.get("message_id") and not res.get("ephemeral_message_id"):
            await api(bot, "deleteMessage", chat_id=cid, message_id=res.get("message_id"))
            ok = False
        if not ok:   # very long text or an old app: the short way
            try:
                await q.answer(("🔓 " + w["text"])[:195], show_alert=True)
            except Exception:
                pass
        else:
            try:
                await q.answer()
            except Exception:
                pass
        if not w["seen_ts"]:
            g = APP["group"](cid) if cid else {}
            w["seen_ts"], w["seen_hm"] = int(time.time()), _local_time(g or {})
            with _db() as c:
                c.execute("update najwa set seen_ts=?, to_id=? where id=?", (w["seen_ts"], u.id, wid))
            w["to_id"] = u.id
            if w["post_mid"]:
                from aiogram.types import InlineKeyboardMarkup as KM
                try:
                    await bot.edit_message_text(t_post(w), chat_id=cid, message_id=w["post_mid"], parse_mode="HTML",
                                                reply_markup=KM.model_validate(kb_post(wid)))
                except Exception:
                    pass
        return
    if u.id == w["from_id"]:
        return await q.answer("🔒 فقط گیرنده می‌تواند این نجوا را باز کند", show_alert=True)
    text = "%s%s <b>فضولی نکو!</b>\n%sاین نجوا مال %s است" % (RL, _ce("eye", "🙈"), RL, _h(w["to_name"]))
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML",
                      reply_markup={"inline_keyboard": [[_btn("↩️ برگشت", "nj:~c" + wid, "primary")]]},
                      ephemeral_message_parameters={"callback_query_id": q.id, "replace_callback_query_message": True})
    if ok and isinstance(res, dict) and res.get("message_id") and not res.get("ephemeral_message_id"):
        await api(bot, "deleteMessage", chat_id=cid, message_id=res.get("message_id"))
        ok = False
    try:
        await (q.answer() if ok else q.answer("🙈 فضولی نکو! این نجوا مال تو نیست", show_alert=True))
    except Exception:
        pass


# ---------------- wiring ----------------
def install(dp, app):
    APP.update(app)
    APP["APP_REF"] = app
    _table()
    old = app["whisper_start"]

    async def whisper_start(m, g):  # WK_NAJWA_V2
        try:
            return await start(m, g, old)
        except Exception:
            return await old(m, g)
    app["whisper_start"] = whisper_start

    @dp.update.outer_middleware()
    async def _najwa_mw(handler, event, data):
        m = getattr(event, "message", None)
        if m is not None and (m.model_extra or {}).get("ephemeral_message_id"):
            if m.chat and m.chat.type in ("group", "supergroup"):
                try:
                    await on_ephemeral(m)
                except Exception:
                    pass
            return None          # private text: never reaches filters, counters or the cleaner
        q = getattr(event, "callback_query", None)
        if q is not None and (q.data or "")[:5] in ("nj:~w", "nj:~r", "nj:~c"):
            try:
                await on_callback(q)
            except Exception:
                try:
                    await q.answer()
                except Exception:
                    pass
            return None
        return await handler(event, data)
