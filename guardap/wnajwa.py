"""WAKHAN Guard — نجوا v3 (WK_NAJWA_V3): the classic inline whisper, made easy.

  1. Reply to someone and type «نجوا»: only you see a small «نوشتن نجوا» button (private message).
  2. The button puts @WakhanGuardBot into your typing field. Type the text: cards appear with the
     people you can whisper to, each with name and profile photo — the person you replied to first,
     then the people who whispered to you and the people you whispered to before.
  3. Tap a card: the whisper is posted as your own message (name via @bot) and tags them.
  4. Only the receiver can read it (Telegram's small window, up to 190 characters).
     After it is read, a «جواب» button lets them answer the same way.
Next time you only type @ and pick the bot: your people are already in the list.
"""
import asyncio, hashlib, html, json, os, re, time
from datetime import datetime, timedelta, timezone

import aiohttp

RL = "\u200f"
NAJWA_REV = 27   # rev 27: one-time / one-hour whispers, reactions; whispers stay the sender's own message ("name via @bot")
MAX_LEN = 190
PHOTO = {}      # user -> (time, has_photo)
APP = {}
_S = {"http": None, "inline": None}


def _h(s):
    return html.escape(str(s or ""), quote=False)


def _plain(u):
    n = ((u.first_name or "") + (" " + u.last_name if getattr(u, "last_name", None) else "")).strip()
    return re.sub(r"[<>&\u200e\u200f]", "", n)[:30] or "User"


def _tag(uid, name):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name)) if uid else _h(name)


def _who(uid, name, username):
    """how the receiver is named inside a whisper: @username works everywhere (clickable, notifies);
    Telegram drops id links in messages sent through a bot, so they are only the fallback"""
    if username:
        return "@" + username
    return _tag(uid, name)


ZZ_ICON = {"🔒": "sealed", "🔓": "opened", "🗑": "trash", "↩️": "reply", "✍️": "sent", "📥": "inbox", "🔔": "request",
           "📊": "stats", "❓": "help", "🤫": "zemzema", "✅": "check", "⏳": "timer", "🔥": "once", "👀": "nosy", "❤️": "heart", "⭐": "star"}
_ZI = {"t": 0, "d": {}}


def zz_icons():
    """custom emoji ids of the «زمزی» pack (data/zz_icons.json, written by the upload script); {} when absent"""
    if time.time() - _ZI["t"] > 60:
        _ZI["t"] = time.time()
        try:
            _ZI["d"] = json.load(open(os.path.join(APP.get("_dir", "."), "data", "zz_icons.json")))
        except Exception:
            _ZI["d"] = {}
    return _ZI["d"]


def zz_icon(btn):
    """ZemZema buttons: the leading emoji becomes a «زمزی» icon when the pack is installed"""
    ids = zz_icons(); t = btn.get("text", "")
    if ids and " " in t:
        head, rest = t.split(" ", 1)
        k = ZZ_ICON.get(head)
        if k and ids.get(k):
            btn = dict(btn, text=rest, icon_custom_emoji_id=str(ids[k]))
    return btn


def zz_emoji(key, fallback):
    i = zz_icons().get(key)
    return '<tg-emoji emoji-id="%s">%s</tg-emoji>' % (i, fallback) if i else fallback


ZZT_OFF = {}    # sender id -> time Telegram refused «زمزی» emoji in their whisper (no Premium); retried after a day


def _zzt_ok(uid):
    t = ZZT_OFF.get(uid)
    return not (t and time.time() - t < 86400)


def _zzt(key, fallback, uid=0):
    """a «زمزی» emoji inside whisper text (ZemZema only; Telegram shows the plain emoji where it does not allow it)"""
    return zz_emoji(key, fallback) if APP.get("is_zz") and _zzt_ok(uid) else fallback


def _btn(text, data, style):
    # whisper buttons live on inline messages (sent by the user via the bot): Telegram drops custom emoji icons there,
    # so they keep their plain emoji
    if APP.get("is_zz"):
        return {"text": text, "callback_data": data, "style": style}
    try:
        return APP["btn"](text, data, style).model_dump(exclude_none=True)
    except Exception:
        return {"text": text, "callback_data": data, "style": style}


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS najwa(id TEXT PRIMARY KEY, cid INTEGER, from_id INTEGER, from_name TEXT,"
                  " to_id INTEGER, to_name TEXT, text TEXT, ts INTEGER, post_mid INTEGER DEFAULT 0, parent TEXT DEFAULT '',"
                  " seen_ts INTEGER DEFAULT 0)")
        cols = [r[1] for r in c.execute("pragma table_info(najwa)")]
        if "to_user" not in cols:
            c.execute("alter table najwa add column to_user TEXT DEFAULT ''")
        if "sent" not in cols:
            c.execute("alter table najwa add column sent INTEGER DEFAULT 0")
        if "from_user" not in cols:
            c.execute("alter table najwa add column from_user TEXT DEFAULT ''")
        for col, typ in (("mode", "TEXT DEFAULT ''"), ("expire", "INTEGER DEFAULT 0"), ("react", "TEXT DEFAULT ''"),
                         ("imid", "TEXT DEFAULT ''"), ("by_bot", "INTEGER DEFAULT 0")):
            if col not in cols:
                c.execute("alter table najwa add column %s %s" % (col, typ))
        c.execute("CREATE TABLE IF NOT EXISTS najwa_nosy(wid TEXT, uid INTEGER, name TEXT, ts INTEGER, PRIMARY KEY(wid, uid))")
        c.execute("DELETE FROM najwa_nosy WHERE ts < ?", (int(time.time()) - 90 * 86400,))
        c.execute("CREATE TABLE IF NOT EXISTS najwa_people(uid INTEGER, pid INTEGER, name TEXT, username TEXT, ts INTEGER,"
                  " PRIMARY KEY(uid, pid))")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_pend(uid INTEGER PRIMARY KEY, data TEXT, ts INTEGER)")
        c.execute("CREATE TABLE IF NOT EXISTS najwa_zzoffer(cid INTEGER PRIMARY KEY, ts INTEGER)")
        c.execute("DELETE FROM najwa WHERE ts < ? OR (sent=0 AND ts < ?)", (int(time.time()) - 90 * 86400, int(time.time()) - 2 * 86400))


def _log(t):
    try:
        (APP.get("log") or __import__("logging").getLogger("wakhan")).warning("najwa-info: %s", str(t)[:200])
    except Exception:
        pass


def _pend_set(uid, p):
    """«نجوا» on someone's message: kept in the database so both bots (guard and ZemZema) see it"""
    with _db() as c:
        c.execute("insert or replace into najwa_pend(uid,data,ts) values(?,?,?)", (uid, json.dumps(p), int(time.time())))


def _pend_get(uid):
    with _db() as c:
        r = c.execute("select data, ts from najwa_pend where uid=?", (uid,)).fetchone()
    if not r or time.time() - r["ts"] > 900:
        return None
    try:
        return json.loads(r["data"])
    except Exception:
        return None


def _pend_pop(uid):
    p = _pend_get(uid)
    with _db() as c:
        c.execute("delete from najwa_pend where uid=? or ts<?", (uid, int(time.time()) - 900))
    return p


async def zz_api(method, **params):
    """calls of the whisper bot (@ZemZemaBot) — always on Telegram's own server"""
    z = APP.get("zz")
    if not z:
        return False, "no zz"
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    try:
        async with _S["http"].post("https://api.telegram.org/bot%s/%s" % (z["token"], method),
                                   json={k: v for k, v in params.items() if v is not None}) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else d.get("description", "")


def _get(wid):
    with _db() as c:
        r = c.execute("select * from najwa where id=?", (wid,)).fetchone()
    return dict(r) if r else None


async def api(bot, method, **params):
    if _S["http"] is None or _S["http"].closed:
        _S["http"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
    url = bot.session.api.api_url(token=bot.token, method=method)
    try:
        async with _S["http"].post(url, json={k: v for k, v in params.items() if v is not None}) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, str(e)
    return bool(d.get("ok")), d.get("result") if d.get("ok") else d.get("description", "")


async def _inline_on(bot):
    if _S["inline"] is None or time.time() - _S["inline"][0] > 600:
        try:
            me = await bot.get_me()
            _S["inline"] = (time.time(), bool(me.supports_inline_queries))
        except Exception:
            return True
    return _S["inline"][1]


def _local_time(g):
    tz = None
    try:
        name = (g.get("s") or {}).get("city_tz")
        if name:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(name)
    except Exception:
        tz = None
    return datetime.now(tz or timezone(timedelta(hours=4, minutes=30))).strftime("%H:%M")


# ---------------- 1. «نجوا» on someone's message ----------------
def _target(m):
    r, u = m.reply_to_message, m.from_user
    for e in (m.entities or []):
        if e.type == "text_mention" and e.user and not e.user.is_bot:
            return e.user.id, _plain(e.user), e.user.username or "", r.message_id if r else 0
        if e.type == "mention":
            t = (m.text or "")[e.offset:e.offset + e.length]
            return 0, t, t[1:], r.message_id if r else 0
    arg = ((m.text or "").split(maxsplit=1)[1:] or [""])[0].strip()
    if re.fullmatch(r"\d{4,15}", arg):
        return int(arg), arg, "", r.message_id if r else 0
    if r and r.from_user and not r.from_user.is_bot and r.from_user.id != u.id:
        return r.from_user.id, _plain(r.from_user), r.from_user.username or "", r.message_id
    if r and r.from_user and r.from_user.is_bot:   # «نجوا» on a whisper: answer its sender
        with _db() as c:
            w = c.execute("select from_id, from_name, to_id from najwa where cid=? and post_mid=?", (m.chat.id, r.message_id)).fetchone()
        if w and w["to_id"] == u.id:
            return w["from_id"], w["from_name"], "", r.message_id
    return None


async def start(m, g, old):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    hit = _target(m)
    if not hit or not await _inline_on(bot):
        return await old(m, g)
    to_id, to_name, to_user, reply_mid = hit
    if to_id == u.id or to_id == APP.get("ME", {}).get("id") or (to_user and to_user.lower() == (u.username or "").lower()):
        return await old(m, g)
    if to_id and to_name == str(to_id):
        try:
            mem = (await bot.get_chat_member(cid, to_id)).user
            to_name, to_user = _plain(mem), mem.username or ""
        except Exception:
            pass
    try:
        await APP["_del"](bot, cid, m.message_id)
    except Exception:
        pass
    pend = {"to": to_id, "to_name": re.sub(r"[<>&]", "", to_name)[:32], "to_user": to_user, "cid": cid,
            "reply": reply_mid, "ts": time.time(), "eid": 0, "by": ""}
    _pend_set(u.id, pend)
    text = "%s🔒 نجوا برای <b>%s</b> جان\n%sدکمه را بزن و متن نجوا را بنویس" % (RL, _h(to_name), RL)
    textz = "%s%s نجوا برای <b>%s</b> جان\n%sدکمه را بزن و متن نجوا را بنویس" % (RL, zz_emoji("sealed", "🔒"), _h(to_name), RL)
    kb = {"inline_keyboard": [[{"text": "✍️ نوشتن نجوا", "switch_inline_query_current_chat": "", "style": "success"}]]}
    kbz = {"inline_keyboard": [[zz_icon(kb["inline_keyboard"][0][0])]]}
    if APP.get("zz"):   # @ZemZemaBot is in this group: its button puts the short name into the typing field
        ok, res = await zz_api("sendMessage", chat_id=cid, text=textz, parse_mode="HTML", reply_markup=kbz,
                               ephemeral_message_parameters={"receiver_user_id": u.id})
        if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
            pend.update(eid=res["ephemeral_message_id"], by="zz")
            _pend_set(u.id, pend)
            return
        if ok and isinstance(res, dict) and res.get("message_id"):
            await zz_api("deleteMessage", chat_id=cid, message_id=res["message_id"])
        _log("zz helper %s: %s" % (cid, res if not ok else "no ephemeral id"))
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                        ephemeral_message_parameters={"receiver_user_id": u.id})
    if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
        pend.update(eid=res["ephemeral_message_id"], by="me")
        _pend_set(u.id, pend)
        return
    if ok and isinstance(res, dict) and res.get("message_id"):   # not private: remove at once
        await api(bot, "deleteMessage", chat_id=cid, message_id=res["message_id"])
    # app or server without private messages: a short public helper that the cleaner removes after a minute
    from aiogram.types import InlineKeyboardMarkup as KM
    try:
        await bot.send_message(cid, text, parse_mode="HTML", reply_markup=KM.model_validate(kb))
    except Exception:
        _pend_pop(u.id)
        return await old(m, g)


# ---------------- 2. typing: cards with name and photo ----------------
def _people(uid):
    with _db() as c:
        mine = [dict(r, why="mine") for r in c.execute(
            "select pid, name, username, ts from najwa_people where uid=? order by ts desc limit 8", (uid,))]
        back = [dict(r, why="back") for r in c.execute(
            "select from_id as pid, from_name as name, max(from_user) as username, max(ts) as ts from najwa"
            " where to_id=? and sent=1 and ts>? group by from_id order by ts desc limit 4", (uid, int(time.time()) - 7 * 86400))]
    out, seen = [], set()
    for p in back[:2] + mine + back[2:]:
        if p["pid"] and p["pid"] not in seen and p["pid"] != uid:
            seen.add(p["pid"])
            out.append({"to": p["pid"], "to_name": p["name"], "to_user": p.get("username") or "", "reply": 0, "cid": 0, "why": p["why"]})
    return out


COLORS = [((255, 132, 94), (212, 82, 70)), ((254, 187, 91), (246, 129, 54)), ((182, 148, 249), (108, 97, 223)),
          ((154, 209, 100), (70, 186, 67)), ((91, 203, 227), (53, 154, 212)), ((92, 175, 250), (64, 138, 207)),
          ((255, 138, 172), (217, 85, 116))]


def _letter_avatar(uid, name):
    """a Telegram-style picture (colour + first letter) for people without a profile photo"""
    import io, os, unicodedata
    from PIL import Image, ImageDraw, ImageFont
    S = 160
    top, bottom = COLORS[uid % len(COLORS)]
    im = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(im)
    for y in range(S):
        t = y / (S - 1)
        d.line((0, y, S, y), fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    ch = next((c for c in unicodedata.normalize("NFKC", name or "") if c.isalnum()), "?").upper()
    font = None
    for f in (os.path.join(APP.get("_dir", "."), "wkid_fonts", "Vazirmatn-Bold.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(f, 82)
            break
        except Exception:
            pass
    d.text((S / 2, S / 2), ch, font=font or ImageFont.load_default(), fill=(255, 255, 255), anchor="mm")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue()


async def _has_photo(bot, uid, name=""):
    """True when /wk/up/<uid>.jpg will answer: the real profile photo or a letter picture"""
    if not uid:
        return False
    if APP.get("updir"):
        return await _zz_photo(bot, uid, name)
    c = PHOTO.get(uid)
    if c and time.time() - c[0] < 21600:
        return c[1]
    try:
        has = (await bot.get_user_profile_photos(uid, limit=1)).total_count > 0
    except Exception:
        has = False
    if not has:
        try:
            import sys
            web = sys.modules.get("web")
            if web is not None and hasattr(web, "UPHOTO"):
                web.UPHOTO[uid] = (time.time(), _letter_avatar(uid, name))
                has = True
        except Exception:
            has = False
    if len(PHOTO) > 5000:
        PHOTO.clear()
    PHOTO[uid] = (time.time(), has)
    return has


async def _zz_photo(bot, uid, name):
    """ZemZema: write the picture to data/zz_up/<uid>.jpg (the guard's web page serves it)"""
    f = os.path.join(APP["updir"], "%d.jpg" % uid)
    try:
        if time.time() - os.path.getmtime(f) < 21600:
            return True
    except OSError:
        pass
    data = b""
    try:
        import io
        ph = await bot.get_user_profile_photos(uid, limit=1)
        if ph.photos:
            sz = ph.photos[0]
            buf = io.BytesIO()
            await bot.download(sz[min(1, len(sz) - 1)].file_id, destination=buf)
            data = buf.getvalue()
    except Exception:
        data = b""
    try:
        if not data:
            data = _letter_avatar(uid, name)
        with open(f + ".tmp", "wb") as fh:
            fh.write(data)
        os.replace(f + ".tmp", f)
        return True
    except Exception:
        return False


def _up_url(base, uid):
    """signed picture link: Telegram can fetch it without login (web.py WK_UP_SIGNED)"""
    import hmac
    if "upkey" not in _S:
        try:
            _S["upkey"] = open(os.path.join(APP.get("_dir", "."), "data", "up.key"), "rb").read().strip()
        except Exception:
            _S["upkey"] = b""
    if not _S["upkey"]:
        return base + "up/%d.jpg" % uid
    url = base + "zp/%d.jpg" % uid
    if _S["upkey"]:
        url += "?s=" + hmac.new(_S["upkey"], str(uid).encode(), hashlib.sha256).hexdigest()[:20]
    return url


async def on_inline(q):
    from aiogram.types import (InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardMarkup as KM,
                               InlineQueryResultsButton)
    bot, u = q.bot, q.from_user
    text = (q.query or "").strip()
    cands = []
    mt = re.search(r"(?:^|\s)@([A-Za-z]\w{3,31})\s*$", text) or re.search(r"(?:^|\s)(\d{5,15})\s*$", text)
    if mt:
        text = text[:mt.start()].strip()
        v = mt.group(1)
        cands.append({"to": int(v), "to_name": v, "to_user": "", "why": ""} if v.isdigit()
                     else {"to": 0, "to_name": "@" + v, "to_user": v, "why": ""})
    p = _pend_get(u.id)
    if p:
        cands.append(dict(p, why="reply"))
    cands += _people(u.id)
    uniq, seen = [], set()
    for c in cands:
        key = c["to"] or (c["to_user"] or "").lower()
        if key and key not in seen and c["to"] != u.id:
            seen.add(key)
            uniq.append(c)
    uniq = uniq[:8]
    if not text or len(text) > MAX_LEN or not uniq:
        if not text:
            msg = "✍️ متن نجوا را بنویس"
        elif len(text) > MAX_LEN:
            msg = "⚠️ %d از %d حرف — کوتاه‌ترش کن" % (len(text), MAX_LEN)
        else:
            msg = "✍️ روی پیامش «نجوا» بزن یا آخر متن @یوزرنیم بنویس"
        return await q.answer([], cache_time=0, is_personal=True,
                              button=InlineQueryResultsButton(text=msg, start_parameter="najwa_help"))
    base = (APP.get("WEBAPP_URL") or "https://sub.kabulcafe.uk/wk/").rstrip("/") + "/"
    photos = await asyncio.gather(*[_has_photo(bot, c["to"], c["to_name"]) for c in uniq])
    me_name = _plain(u)
    why_text = {"reply": "همان کسی که رویش «نجوا» زدی", "back": "برایت نجوا داده بود", "mine": "نجوای قبلی تو"}
    res = []
    variants = []
    for i, (c, has) in enumerate(zip(uniq, photos)):
        variants.append((c, has, ""))
        if i == 0:     # the first person also gets the one-time and the one-hour whisper
            variants += [(c, has, "once"), (c, has, "hour")]
    for c, has, mode in variants:
        seed = "%d|%s|%s|%s" % (u.id, c["to"], c["to_user"], text) + ("|" + mode if mode else "")
        wid = hashlib.sha1(seed.encode()).hexdigest()[:12]
        with _db() as db:
            db.execute("insert or ignore into najwa(id,cid,from_id,from_name,to_id,to_name,text,ts,to_user,sent,from_user,mode,expire,by_bot)"
                       " values(?,?,?,?,?,?,?,?,?,0,?,?,?,?)",
                       (wid, c.get("cid") or 0, u.id, me_name, c["to"], c["to_name"], text, int(time.time()), c["to_user"] or "",
                        u.username or "", mode, int(time.time()) + 3600 if mode == "hour" else 0, (APP.get("ME") or {}).get("id") or 0))
        w0 = {"id": wid, "to_id": c["to"], "to_name": c["to_name"], "to_user": c["to_user"], "from_id": u.id, "mode": mode, "seen_ts": 0}
        why = why_text.get(c.get("why"), "")
        title = {"": "🔒 نجوا برای %s", "once": "🔥 یک‌بار خواندنی برای %s", "hour": "⏳ نجوای 1 ساعته برای %s"}[mode] % c["to_name"]
        desc = {"": "%s%d از %d حرف" % ((why + " • ") if why else "", len(text), MAX_LEN),
                "once": "بعد از خواندن می‌سوزد • %d حرف" % len(text), "hour": "یک ساعت بعد خودش پاک می‌شود • %d حرف" % len(text)}[mode]
        res.append(InlineQueryResultArticle(
            id=wid, title=title, description=desc,
            thumbnail_url=_up_url(base, c["to"]) if has else None,
            input_message_content=InputTextMessageContent(message_text=render(w0), parse_mode="HTML"),
            reply_markup=KM.model_validate(kb_whisper(wid, read=False))))
    try:
        await q.answer(res, cache_time=0, is_personal=True)
    except Exception as e:
        if "tg-emoji" not in str([r.input_message_content.message_text for r in res]):
            raise
        ZZT_OFF[u.id] = time.time()   # Telegram refused the «زمزی» emoji for this sender: plain emoji for them
        _log("zz text emoji refused: %s" % e)
        for r in res:
            r.input_message_content.message_text = re.sub(r'<tg-emoji emoji-id="\d+">(.*?)</tg-emoji>', r"\1", r.input_message_content.message_text)
        await q.answer(res, cache_time=0, is_personal=True)


# ---------------- 3. the whisper lands in the group ----------------
def _remember(uid, pid, name, username):
    if not pid:
        return
    with _db() as c:
        c.execute("insert or replace into najwa_people(uid,pid,name,username,ts) values(?,?,?,?,?)",
                  (uid, pid, name, username or "", int(time.time())))
        c.execute("delete from najwa_people where uid=? and pid not in"
                  " (select pid from najwa_people where uid=? order by ts desc limit 20)", (uid, uid))


async def on_sent(m):
    """a whisper sent via the bot: put it under the right message and remember the person"""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    try:
        data = next(b.callback_data for row in m.reply_markup.inline_keyboard for b in row
                    if (b.callback_data or "").startswith("nj:~w"))
    except Exception:
        _log("sent: no read button in message %s (markup=%s)" % (m.message_id, bool(m.reply_markup)))
        return
    wid = data[5:]
    w = _get(wid)
    if not w or w["from_id"] != u.id:
        _log("sent: whisper %s not found for %s" % (wid, u.id))
        return
    p = _pend_pop(u.id)
    if not p:
        _log("sent: no pending helper for %s" % u.id)
    post_mid = m.message_id   # stays the sender's own message ("name via @bot"); it tags the receiver
    with _db() as c:
        c.execute("update najwa set sent=1, cid=?, post_mid=?, ts=? where id=?", (cid, post_mid, int(time.time()), wid))
    _remember(u.id, w["to_id"], w["to_name"], w["to_user"])
    await _drop_helper(bot, u.id, p)


async def _drop_helper(bot, uid, p):
    if not p or not p.get("eid"):
        return
    kw = dict(chat_id=p["cid"], receiver_user_id=uid, ephemeral_message_id=p["eid"])
    ok, res = None, ""
    if p.get("by") == "zz" and APP.get("zz") and not APP.get("is_zz"):
        ok, res = await zz_api("deleteEphemeralMessage", **kw)
    elif p.get("by") == ("zz" if APP.get("is_zz") else "me"):
        ok, res = await api(bot, "deleteEphemeralMessage", **kw)
    _log("helper delete by=%s ok=%s %s" % (p.get("by"), ok, "" if ok else res))


ADD_ZZ = re.compile(r"^[/!]?افزودن[\s_\u200c]+(?:نجوا|زمزمه)(?:@\w+)?$")


async def add_zz(m):
    """«افزودن نجوا»: the helper account invites @ZemZemaBot, the guard makes it an admin (delete messages only).
    Same authorization as «افزودن هلپر»: the bot owner and global assistants."""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    async def say(t):
        try:
            await m.reply(zz_emoji("zemzema", "🤫") + " " + _h(t), parse_mode="HTML")
        except Exception:
            try:
                await m.reply("🤫 " + t)
            except Exception:
                pass
    try:
        import whelper_invite as HI
        allowed = HI.allowed(u.id) if u and not u.is_bot else False
    except Exception:
        allowed = bool(u and u.id == APP.get("OWNER"))
    if not allowed:
        return await say("این دستور فقط برای سازنده و دستیارانش است.")
    z = APP.get("zz")
    if not z:
        return await say("ربات زمزمه روی سرور نصب نیست.")
    if m.chat.type != "supergroup":
        return await say("برای افزودن زمزمه، گروپ باید سوپرگروپ باشد.")
    try:
        own = await bot.get_chat_member(cid, APP["ME"]["id"])
    except Exception:
        own = None
    if not own or own.status != "administrator" or not getattr(own, "can_invite_users", False) or not getattr(own, "can_promote_members", False):
        return await say("به واخان صلاحیت دعوت اعضا و افزودن ادمین بدهین.")

    async def zz_status():
        ok, res = await zz_api("getChatMember", chat_id=cid, user_id=z["id"])
        return res.get("status") if ok and isinstance(res, dict) else ""

    async def promote():
        try:
            await bot.promote_chat_member(cid, z["id"], can_delete_messages=True)
            try:
                await bot.set_chat_administrator_custom_title(cid, z["id"], "نجوا")
            except Exception:
                pass
            return True
        except Exception as e:
            _log("zz promote %s: %s" % (cid, e))
            return False

    st = await zz_status()
    if st == "administrator":
        return await say("زمزمه از قبل در این گروپ ادمین است ✅")
    if st in ("member", "restricted"):
        return await say("زمزمه ادمین شد ✅" if await promote() else "زمزمه عضو است ولی ادمین‌کردنش نشد؛ صلاحیت‌های واخان را بررسی کنین.")
    if st == "kicked":
        try:
            await bot.unban_chat_member(cid, z["id"], only_if_banned=True)
        except Exception:
            pass
    # the helper account brings the bot in (bots cannot add bots)
    try:
        import wprofile_guard as PG
        client = await asyncio.wait_for(PG.connect(), 15)
        helper = await asyncio.wait_for(client.get_me(), 8) if client else None
    except Exception:
        client, helper = None, None
    if not client or not helper:
        return await say("اکانت کمکی وصل نیست؛ زمزمه را دستی اضافه کنین.")
    def present(x):
        return x is not None and (x.status in ("creator", "administrator", "member") or (x.status == "restricted" and getattr(x, "is_member", False)))
    try:
        hm = await bot.get_chat_member(cid, helper.id)
    except Exception:
        hm = None
    if not present(hm):
        try:
            import whelper_invite as HI
            await HI.add_helper(m.model_copy(update={"text": "افزودن هلپر"}))
        except Exception as e:
            _log("zz add: helper join %s" % e)
        try:
            hm = await bot.get_chat_member(cid, helper.id)
        except Exception:
            hm = None
        if not present(hm):
            return await say("اکانت کمکی وارد گروپ نشد؛ اول «افزودن هلپر» را بزنین.")
    try:
        from telethon import functions, types
        from telethon.errors import UserAlreadyParticipantError
        try:
            ch = await client.get_input_entity(types.PeerChannel(int(str(cid)[4:])))
        except Exception:
            await client.get_dialogs(limit=200)
            ch = await client.get_input_entity(types.PeerChannel(int(str(cid)[4:])))
        ok, me = await zz_api("getMe")
        target = await client.get_input_entity((me or {}).get("username") or "ZemZemaBot")
        try:
            await asyncio.wait_for(client(functions.channels.InviteToChannelRequest(channel=ch, users=[target])), 20)
        except UserAlreadyParticipantError:
            pass
    except Exception as e:
        secs = getattr(e, "seconds", None)
        _log("zz invite %s: %s" % (cid, type(e).__name__))
        return await say(("تلگرام محدودیت داده؛ %d ثانیه بعد دوباره بزنین." % secs) if secs else "دعوت زمزمه نشد (%s)؛ دستی اضافه‌اش کنین." % type(e).__name__)
    for _ in range(4):
        if await zz_status() in ("member", "administrator"):
            break
        await asyncio.sleep(1)
    else:
        return await say("عضویت زمزمه تأیید نشد؛ دستی اضافه‌اش کنین.")
    if await promote():
        with _db() as c:
            c.execute("insert or replace into najwa_zzoffer(cid, ts) values(?,?)", (cid, int(time.time())))
        return await say("زمزمه اضافه و ادمین شد ✅ حالا «نجوا» با @ZemZemaBot کار می‌کند.")
    return await say("زمزمه اضافه شد ولی ادمین‌کردنش نشد؛ صلاحیت «افزودن ادمین» واخان را بررسی کنین.")


async def offer_zz(bot, cid, admin_id, delay=0):
    """the guard was just made admin: offer that admin a one-tap «add ZemZema» (only they see it)"""
    if delay:
        await asyncio.sleep(delay)   # after the guard's own welcome
    z = APP.get("zz")
    if not z or not admin_id:
        return
    with _db() as c:
        r = c.execute("select ts from najwa_zzoffer where cid=?", (cid,)).fetchone()
    if r and time.time() - r["ts"] < 30 * 86400:
        return
    ok, res = await zz_api("getChatMember", chat_id=cid, user_id=z["id"])
    if ok and isinstance(res, dict) and res.get("status") in ("administrator", "creator"):
        return
    ok, me = await zz_api("getMe")
    uname = (me or {}).get("username") if ok else ""
    if not uname:
        return
    text = ("%s%s <b>زمزمه</b> را هم به این گروپ اضافه کن\n\n"
            "%sبا زمزمه اعضا همین‌جا نجوای مخفی می‌فرستند؛ فقط گیرنده متن را می‌بیند.\n"
            "%sیک لمس کافی است؛ هیچ دسترسی خاصی لازم ندارد." % (RL, zz_emoji("zemzema", "🤫"), RL, RL))
    kb = {"inline_keyboard": [[{"text": "➕ افزودن زمزمه", "url": "https://t.me/%s?startgroup=zz&admin=delete_messages" % uname,
                                "style": "success"}]]}
    ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                        ephemeral_message_parameters={"receiver_user_id": admin_id})
    if not ok and "tg-emoji" in text:
        text = re.sub(r'<tg-emoji emoji-id="\d+">(.*?)</tg-emoji>', r"\1", text)
        ok, res = await api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb,
                            ephemeral_message_parameters={"receiver_user_id": admin_id})
    _log("zz offer %s to %s: %s" % (cid, admin_id, "ok" if ok else res))
    if ok:
        with _db() as c:
            c.execute("insert or replace into najwa_zzoffer(cid, ts) values(?,?)", (cid, int(time.time())))


async def on_chosen(r):
    """ZemZema: the person picked a card (inline feedback) — works in every group, even without the bot inside"""
    u, wid = r.from_user, r.result_id
    w = _get(wid)
    if not w or w["from_id"] != u.id:
        return
    with _db() as c:
        c.execute("update najwa set sent=1 where id=? and sent=0", (wid,))
        if r.inline_message_id:
            c.execute("update najwa set imid=? where id=?", (r.inline_message_id, wid))
        if w.get("mode") == "hour":
            c.execute("update najwa set expire=? where id=?", (int(time.time()) + 3600, wid))
    _remember(u.id, w["to_id"], w["to_name"], w["to_user"])
    p = _pend_get(u.id)
    if p and p.get("by") == "zz":   # our own helper: remove it; the guard's helper is left for the guard to remove
        await _drop_helper(r.bot, u.id, _pend_pop(u.id))


# ---------------- 4. reading ----------------
def _is_receiver(w, u):
    if w["to_id"]:
        return u.id == w["to_id"]
    return bool(u.username) and (w["to_user"] or w["to_name"].lstrip("@")).lower() == u.username.lower()


def _sw(text, style):
    return {"text": text, "switch_inline_query_current_chat": "", "style": style}


REACTS = ["❤️", "😂", "😮", "😢", "👍"]


def kb_whisper(wid, read, mode="", burned=False):
    """before it is read: only «خواندن نجوا»; after: reactions (receiver only) + delete · answer · read; burned: only answer"""
    if burned:
        return {"inline_keyboard": [[_sw("جواب", "primary")]]}
    if not read:
        return {"inline_keyboard": [[_btn("خواندن نجوا", "nj:~w" + wid, "success")]]}
    return {"inline_keyboard": [[_btn(e, "nj:~r%d%s" % (i, wid), "primary") for i, e in enumerate(REACTS)],
                                [_btn("حذف", "nj:~x" + wid, "danger"), _sw("جواب", "primary"), _btn("خواندن", "nj:~w" + wid, "success")]]}


def _nosy(wid):
    with _db() as c:
        return [r["name"] for r in c.execute("select name from najwa_nosy where wid=? order by ts", (wid,))]


def render(w):
    """the whisper message as everyone sees it (every line ends with Dari words: iOS aligns it right)"""
    mode, fid = w.get("mode") or "", w.get("from_id", 0)
    icon = {"once": ("once", "🔥"), "hour": ("timer", "⏳")}.get(mode) or (("opened", "🔓") if w.get("seen_ts") else ("sealed", "🔒"))
    lines = ["%s%s نجوا برای %s جان" % (RL, _zzt(icon[0], icon[1], fid), _who(w["to_id"], w["to_name"], w.get("to_user")))]
    if w.get("expired"):
        lines.append("%s⏳ وقت این نجوا تمام شد و پاک شد" % RL)
    elif mode == "once" and w.get("seen_ts"):
        lines.append("%s🔥 خوانده شد و سوخت — دیگر کسی نمی‌تواند بخواند" % RL)
    elif w.get("seen_ts"):
        line = "%s%s خوانده شد" % (RL, _zzt("check", "✓", fid))
        if w.get("react"):
            nm = w["to_name"] if w.get("to_name") and not str(w["to_name"]).startswith("@") else "گیرنده"
            line += " · واکنش %s: %s" % (_h(nm), w["react"])
        lines.append(line)
    elif mode == "once":
        lines.append("%s🔥 یک‌بار خواندنی — بعد از خواندن می‌سوزد" % RL)
    elif mode == "hour":
        lines.append("%s⏳ یک ساعت بعد خودش پاک می‌شود" % RL)
    return "\n".join(lines)


async def _redraw(q, w):
    from aiogram.types import InlineKeyboardMarkup as KM
    burned = bool(w.get("expired")) or ((w.get("mode") == "once") and bool(w.get("seen_ts")))
    kb = KM.model_validate(kb_whisper(w["id"], bool(w.get("seen_ts")), w.get("mode") or "", burned))
    for attempt in (0, 1):
        try:
            if q.inline_message_id:
                await q.bot.edit_message_text(render(w), inline_message_id=q.inline_message_id, parse_mode="HTML", reply_markup=kb)
            elif q.message:
                await q.bot.edit_message_text(render(w), chat_id=q.message.chat.id, message_id=q.message.message_id,
                                              parse_mode="HTML", reply_markup=kb)
            return
        except Exception as e:
            if attempt or "tg-emoji" not in render(w):
                return
            ZZT_OFF[w.get("from_id", 0)] = time.time()
            _log("zz text emoji refused on edit: %s" % e)


def _nosy_tail(wid, room):
    """the nosy list, only for the sender and the receiver, as much as fits in the window"""
    nosy = _nosy(wid)
    if not nosy:
        return ""
    names = "، ".join(nosy[:3]) + (" و %d نفر دیگر" % (len(nosy) - 3) if len(nosy) > 3 else "")
    for t in ("\n🕵️ فضول‌ها: " + names, "\n🕵️ %d نفر فضولی کردند" % len(nosy)):
        if len(t) <= room:
            return t
    return ""


def _ago(ts):
    """how long ago, in plain words (the popup cannot show each viewer's own clock)"""
    d = max(0, int(time.time()) - int(ts))
    if d < 60:
        return "همین حالا"
    if d < 3600:
        return "%d دقیقه پیش" % (d // 60)
    if d < 86400:
        return "%d ساعت پیش" % (d // 3600)
    return "%d روز پیش" % (d // 86400)


def _alert(head, text, tail=""):
    """Telegram's window holds 200 characters"""
    room = 200 - len(head) - len(tail)
    body = text if len(text) <= room else text[:max(0, room - 1)] + "…"
    return head + body + tail


async def on_callback(q):
    bot, u = q.bot, q.from_user
    act, wid = q.data[4], q.data[5:]
    ridx = None
    if act == "r":
        ridx, wid = int(q.data[5]), q.data[6:]
    w = _get(wid)
    if w and w.get("sent") == -2:
        return await q.answer("🔥 این نجوا خوانده شد و سوخت", show_alert=True)
    if w and w.get("sent") == -3:
        return await q.answer("⏳ وقت این نجوا تمام شد", show_alert=True)
    if not w or w.get("text") is None or w.get("sent") == -1:
        return await q.answer("⌛ این نجوا دیگر نیست", show_alert=True)
    is_from, is_to = u.id == w["from_id"], _is_receiver(w, u)
    if w.get("mode") == "hour" and w.get("expire") and time.time() > w["expire"]:
        await _expire(bot, w, q)
        return await q.answer("⏳ وقت این نجوا تمام شد", show_alert=True)
    if act == "r":   # reaction: only the receiver, after reading
        if not is_to or not w.get("seen_ts"):
            return await q.answer("💬 فقط گیرندهٔ نجوا می‌تواند واکنش بدهد", show_alert=True)
        e = REACTS[ridx % len(REACTS)]
        w["react"] = "" if w.get("react") == e else e
        with _db() as c:
            c.execute("update najwa set react=? where id=?", (w["react"], wid))
        await q.answer(("واکنش برداشته شد" if not w["react"] else "واکنش تو: " + e))
        return await _redraw(q, w)
    if act == "x":   # delete: only the sender
        if not is_from:
            return await q.answer("🗑 فقط فرستنده می‌تواند این نجوا را پاک کند", show_alert=True)
        with _db() as c:
            c.execute("update najwa set text='', sent=-1 where id=?", (wid,))
            c.execute("delete from najwa_nosy where wid=?", (wid,))
        await q.answer("🗑 نجوا پاک شد")
        ok = False
        if w["cid"] and w["post_mid"]:
            try:
                ok = await bot.delete_message(w["cid"], w["post_mid"])
            except Exception:
                ok = False
        if not ok:
            try:
                txt = "%s🗑 این نجوا را فرستنده پاک کرد" % RL
                if q.inline_message_id:
                    await bot.edit_message_text(txt, inline_message_id=q.inline_message_id, reply_markup=None)
                elif q.message:
                    await bot.edit_message_text(txt, chat_id=q.message.chat.id, message_id=q.message.message_id, reply_markup=None)
            except Exception:
                pass
        return
    # act == "w": read
    if is_to:
        if w.get("mode") == "once":
            await q.answer(_alert("🔥 ", w["text"], "\n\n🔥 همین یک بار — بعد از بستن می‌سوزد"), show_alert=True)
            w["seen_ts"], w["to_id"] = int(time.time()), u.id
            with _db() as c:
                c.execute("update najwa set seen_ts=?, to_id=?, text='', sent=-2 where id=?", (w["seen_ts"], u.id, wid))
                c.execute("delete from najwa_nosy where wid=?", (wid,))
            return await _redraw(q, w)
        tail = _nosy_tail(wid, 200 - 3 - len(w["text"]) - 1)
        await q.answer(_alert("🤫 ", w["text"], ("\n" + tail) if tail else ""), show_alert=True)
        if not w["seen_ts"]:
            w["seen_ts"], w["to_id"], w["to_user"] = int(time.time()), u.id, u.username or w.get("to_user") or ""
            with _db() as c:
                c.execute("update najwa set seen_ts=?, to_id=?, to_user=? where id=?", (w["seen_ts"], u.id, w["to_user"], wid))
            _remember(w["from_id"], u.id, w["to_name"] if w["to_name"] and not w["to_name"].startswith("@") else _plain(u), u.username)
            await _redraw(q, w)
        return
    if is_from and w.get("mode") == "once":
        return await q.answer(_alert("🔥 ", w["text"], "\n\n🔥 هنوز خوانده نشده؛ بعد از خواندن می‌سوزد"), show_alert=True)
    if is_from:   # the sender can read their own whisper again
        state = ("\n\n✅ %s خوانده شد" % _ago(w["seen_ts"])) if w["seen_ts"] else ""
        state += _nosy_tail(wid, max(40, 200 - 3 - len(w["text"]) - len(state)))
        return await q.answer(_alert("🤫 ", w["text"], state), show_alert=True)
    # nosy: tell them off and add them to the list everyone sees
    await q.answer("🙈 فضولی نکو! این نجوا مال %s است\n\n🕵️ فرستنده و گیرنده می‌فهمند که فضولی کردی" % w["to_name"], show_alert=True)
    with _db() as c:
        c.execute("insert or ignore into najwa_nosy(wid,uid,name,ts) values(?,?,?,?)", (wid, u.id, _plain(u), int(time.time())))


# ---------------- one-hour whispers ----------------
async def _expire(bot, w, q=None):
    with _db() as c:
        c.execute("update najwa set text='', sent=-3 where id=?", (w["id"],))
        c.execute("delete from najwa_nosy where wid=?", (w["id"],))
    w["expired"] = True
    if q is not None:
        return await _redraw(q, w)
    from aiogram.types import InlineKeyboardMarkup as KM
    kb = KM.model_validate(kb_whisper(w["id"], True, "hour", True))
    try:
        if w.get("imid"):
            await bot.edit_message_text(render(w), inline_message_id=w["imid"], parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        if "tg-emoji" in render(w):
            ZZT_OFF[w.get("from_id", 0)] = time.time()
            try:
                await bot.edit_message_text(render(w), inline_message_id=w["imid"], parse_mode="HTML", reply_markup=kb)
            except Exception:
                pass
        else:
            _log("expire edit: %s" % e)


async def expiry_loop(bot):
    me = (APP.get("ME") or {}).get("id") or 0
    while True:
        await asyncio.sleep(60)
        try:
            with _db() as c:
                rows = [dict(r) for r in c.execute("select * from najwa where mode='hour' and sent>=0 and expire>0 and expire<? and (by_bot=? or by_bot=0) limit 50",
                                                   (int(time.time()), me))]
            for w in rows:
                await _expire(bot, w)
                await asyncio.sleep(0.3)
        except Exception as e:
            _log("expiry: %s" % e)


# ---------------- wiring ----------------
def install(dp, app):
    from aiogram import Router
    APP.update(app)
    APP["_dir"] = os.path.dirname(os.path.abspath(app.get("__file__", "bot.py")))
    _tables()
    if app.get("BOT") is not None and not _S.get("expiry"):
        try:
            _S["expiry"] = asyncio.get_running_loop().create_task(expiry_loop(app["BOT"]))
        except Exception:
            pass
    try:
        tok = open(os.path.join(APP["_dir"], "zemzema.token")).read().strip()
        if re.fullmatch(r"\d{5,15}:[\w-]{30,}", tok):
            APP["zz"] = {"token": tok, "id": int(tok.split(":")[0])}
    except Exception:
        pass
    old = app["whisper_start"]

    async def whisper_start(m, g):  # WK_NAJWA_V3
        try:
            return await start(m, g, old)
        except Exception:
            return await old(m, g)
    app["whisper_start"] = whisper_start

    r = Router()

    @r.inline_query()
    async def _inline(q):
        try:
            await on_inline(q)
        except Exception as e:
            app["log"].warning("najwa inline: %s", e)
    dp.include_router(r)

    @dp.update.outer_middleware()
    async def _najwa_mw(handler, event, data):
        m = getattr(event, "message", None)
        zid = (APP.get("zz") or {}).get("id")
        mcm = getattr(event, "my_chat_member", None)
        if zid and mcm is not None:
            try:
                if (mcm.new_chat_member.status == "administrator" and mcm.old_chat_member.status != "administrator"
                        and mcm.chat.type in ("group", "supergroup") and mcm.from_user and not mcm.from_user.is_bot):
                    asyncio.create_task(offer_zz(data.get("bot"), mcm.chat.id, mcm.from_user.id, delay=4))
            except Exception as e:
                _log("zz offer: %s" % e)
        if m is not None and m.text and m.chat.type in ("group", "supergroup") and ADD_ZZ.match((m.text or "").strip()):
            try:
                await add_zz(m)
            except Exception as e:
                _log("zz add: %s" % e)
            return None
        if zid:   # our own whisper bot is never treated as a stranger bot (no kick, no captcha, no welcome)
            if m is not None and m.new_chat_members and all(x.id == zid for x in m.new_chat_members):
                return None
            cmu = getattr(event, "chat_member", None)
            if cmu is not None and cmu.new_chat_member and cmu.new_chat_member.user.id == zid:
                return None
        if m is not None and m.via_bot and m.via_bot.id in (app["ME"].get("id"), (APP.get("zz") or {}).get("id", -1)) and m.chat.type in ("group", "supergroup"):
            try:
                await on_sent(m)
            except Exception as e:
                app["log"].warning("najwa sent: %s", e)
            return None
        q = getattr(event, "callback_query", None)
        if q is not None and (q.data or "")[:5] in ("nj:~w", "nj:~x"):
            try:
                await on_callback(q)
            except Exception:
                try:
                    await q.answer()
                except Exception:
                    pass
            return None
        return await handler(event, data)
