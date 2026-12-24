"""wjoin — Wakhan Guard «ورود با تأیید»: the group's invite link becomes a join REQUEST. Nobody enters the group before the
bot has looked at them: blacklist and profile photo first; then either a small emoji captcha in the bot's private chat
(mode 1, automatic) or a card with «تأیید» / «رد» for the owner (mode 2, manual). Approved people skip the in-group
captcha. Unanswered requests are declined after JOIN_TTL. Installed from wpanel (rev 21); bot.py asks Telegram for
chat_join_request updates and skips its captcha for people approved here (patch_join.py)."""
JOIN_REV = 1
import asyncio
import html
import random
import re
import time

APP = {}
P = None
_PASS = {}           # (cid, uid) -> ts  approved here → no in-group captcha
_S = {"task": None}
JOIN_TTL = 1800
EMO = ["🍎", "🚗", "🐱", "⚽", "🌙", "🎈", "🍉", "🐟", "🌸", "⭐", "🍇", "🚀"]
MODE_FA = {0: "خاموش", 1: "کپچا (خودکار)", 2: "دستی (مالک تأیید می‌کند)"}
CMD_RX = re.compile(r"^[/!]?(ورود با تأیید|ورود با تایید|تأیید ورود|تایید ورود|joinapprove|approval)(?:@\w+)?(?:\s+(روشن|خودکار|کپچا|دستی|خاموش|on|auto|manual|off))?$", re.I)
WORD_MODE = {"روشن": 1, "خودکار": 1, "کپچا": 1, "on": 1, "auto": 1, "دستی": 2, "manual": 2, "خاموش": 0, "off": 0}


def _h(x):
    return html.escape(str(x), quote=False)


def _log(msg):
    try:
        APP["log"].warning("join: %s", msg)
    except Exception:
        pass


def _tables():
    with P._db() as c:
        c.executescript("""
        create table if not exists wk_join(chat_id integer, user_id integer, user_chat integer, ans text, tries integer default 0, ts integer,
            state text default 'open', msg_id integer default 0, primary key(chat_id, user_id));
        """)


def _name(u):
    n = re.sub(r"[<>&]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:24]
    return n or ("@" + u.username if getattr(u, "username", None) else str(u.id))


def _who(u):
    return '<a href="tg://user?id=%d">%s</a>' % (u.id, _h(_name(u)))


def passed(cid, uid):
    """bot.py asks this before its own captcha"""
    t = _PASS.get((cid, uid), 0)
    return time.time() - t < 3600


def mode(s):
    try:
        return int(s.get("join_mode", 0))
    except Exception:
        return 0


# ---------------- turning it on / off ----------------
async def set_mode(bot, cid, uid, m):
    """-> text for the admin"""
    g = APP["group"](cid)
    s = g["s"]
    if m == 0:
        P._apply(cid, uid, "ورود با تأیید خاموش", lambda s_: s_.update(join_mode=0))
        return "%s ورود با تأیید <b>خاموش</b> شد. لینک درخواستی اگر پخش شده هنوز کار می‌کند؛ درخواست‌هایش را خودت در تلگرام تأیید کن یا لینک را در تنظیمات گروپ باطل کن." % P.E("ok", "✅")
    me = await P._me(bot, cid, fresh=True)
    if me is None or me.status != "administrator" or not getattr(me, "can_invite_users", False):
        return "%s ربات حق <b>«دعوت کاربران»</b> ندارد؛ بدون آن نمی‌تواند درخواست‌ها را تأیید کند. در لیست ادمین‌ها برای واخان روشنش کن." % P.E("warn", "⚠️")
    link = s.get("join_link") or ""
    if not link:
        ok, res = await P.api(bot, "createChatInviteLink", chat_id=cid, name="واخان · ورود با تأیید", creates_join_request=True)
        if not ok or not isinstance(res, dict) or not res.get("invite_link"):
            return "%s لینک درخواستی ساخته نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(res)[:80]))
        link = res["invite_link"]
    P._apply(cid, uid, "ورود با تأیید: %s" % MODE_FA[m], lambda s_: s_.update(join_mode=m, join_link=link))
    how = ("هر کس با این لینک درخواست بدهد، در پیوی ربات یک کپچای کوچک می‌گیرد؛ درست جواب داد، خودکار وارد می‌شود." if m == 1
           else "هر درخواست با دکمهٔ «تأیید» و «رد» به پیوی مالک می‌آید.")
    return ("%s ورود با تأیید <b>%s</b> شد.\n\n%s\n\n%s <b>لینک درخواستی گروپ:</b>\n<code>%s</code>\nاین لینک را به جای لینک قبلی پخش کن. "
            "لینک اصلی گروپ را هم در «تنظیمات گروپ ← لینک‌های دعوت» روی <b>«تأیید اعضای جدید»</b> بگذار تا از هر لینکی که بیایند، اول از ربات رد شوند."
            % (P.E("ok", "✅"), MODE_FA[m], how, P.E("link", "🔗"), _h(link)))


async def page(bot, cid, uid, note=""):
    s = APP["group"](cid)["s"]
    m = mode(s)
    txt = "%s <b>ورود با تأیید</b>\n\nحالا: <b>%s</b>\n\n<b>کپچا:</b> درخواست‌دهنده در پیوی ربات یک کپچای ساده می‌گیرد و خودکار وارد می‌شود." \
          "\n<b>دستی:</b> هر درخواست با دکمه به پیوی مالک می‌آید.\nدر هر دو حالت لیست سیاه و عکس پروفایل قبل از ورود بررسی می‌شود." % (P.E("captcha", "🧩"), MODE_FA[m])
    if s.get("join_link") and m:
        txt += "\n\n%s لینک درخواستی: <code>%s</code>" % (P.E("link", "🔗"), _h(s["join_link"]))
    if note:
        txt += "\n\n" + note
    rows = [[P.B(("● " if m == v else "") + fa, "wp:J:m:%d" % v, "success" if m == v else None) for v, fa in ((1, "کپچا"), (2, "دستی"), (0, "خاموش"))],
            [P.B("بازگشت", "wp:s:p", "primary", "back"), P.B("بستن", "wp:K:x", "danger", "close")]]
    return txt, P.KB(rows)


async def handle_text(m, tx):
    mt = CMD_RX.match(tx)
    if not mt:
        return False
    bot, cid, u = m.bot, m.chat.id, m.from_user
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    await APP["_del"](bot, cid, m.message_id)
    if "settings" not in rights:
        await P.toast(bot, cid, u.id, "%s این تنظیم برای مالک و ارشد است." % P.E("no", "⛔"))
        return True
    w = (mt.group(2) or "").lower()
    if w in WORD_MODE:
        note = await set_mode(bot, cid, u.id, WORD_MODE[w])
        txt, kb = await page(bot, cid, u.id, note)
    else:
        txt, kb = await page(bot, cid, u.id)
    await P.show(bot, cid, u.id, txt, kb, page="J", home="s")
    return True


def matches(tx):
    return bool(CMD_RX.match(tx))


# ---------------- the request itself ----------------
async def on_request(r):
    """aiogram ChatJoinRequest"""
    bot, cid, u = r.bot, r.chat.id, r.from_user
    if r.chat.type not in ("group", "supergroup") or u is None:
        return
    g = APP["group"](cid)
    s = g["s"]
    m = mode(s)
    if not APP["active"](g) or not m:
        return
    if getattr(u, "is_bot", False):
        return await _decline(bot, cid, u.id)
    try:
        if s.get("gban", 1) and APP["gbanned"](u.id):
            await _decline(bot, cid, u.id)
            APP["logit"](cid, u.id, "join:gban", "")
            return
    except Exception as e:
        _log("gban: %s" % e)
    try:
        if APP["porn_on"](g) and await APP["pfp_check"](bot, g, u):
            await _decline(bot, cid, u.id)
            return
    except Exception as e:
        _log("pfp: %s" % e)
    uc = getattr(r, "user_chat_id", None) or u.id
    if m == 2:
        return await _manual(bot, cid, u, r)
    opts = random.sample(EMO, 4)
    ans = random.choice(opts)
    kb = P.KB([[P.B(e, "wp:J:c:%d:%d:%s" % (cid, u.id, e), "primary") for e in opts]])
    txt = "%s سلام %s!\nبرای ورود به <b>%s</b> روی <b>%s</b> بزن." % (P.E("captcha", "🧩"), _who(u), _h(g.get("title") or s.get("title") or "گروپ"), ans)
    import wi18n
    lg = wi18n.lang_of(cid)
    ok, res = await P.api(bot, "sendMessage", _lang=lg, chat_id=uc, text=txt, parse_mode="HTML", reply_markup=kb)
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, "sendMessage", _lang=lg, chat_id=uc, text=P._plain_text(txt), parse_mode="HTML", reply_markup=P._plain_kb(kb))
    if not ok:
        _log("dm %s: %s" % (u.id, res))
        return await _manual(bot, cid, u, r, note="(پیوی‌اش بسته بود؛ کپچا نرفت)")
    mid = res.get("message_id", 0) if isinstance(res, dict) else 0
    with P._db() as c:
        c.execute("insert into wk_join(chat_id,user_id,user_chat,ans,tries,ts,state,msg_id) values(?,?,?,?,0,?,'open',?) on conflict(chat_id,user_id) do update set "
                  "user_chat=excluded.user_chat, ans=excluded.ans, tries=0, ts=excluded.ts, state='open', msg_id=excluded.msg_id",
                  (cid, u.id, uc, ans, int(time.time()), mid))


async def _manual(bot, cid, u, r, note=""):
    bio = getattr(r, "bio", None) or ""
    txt = "%s <b>درخواست ورود</b> · %s\n\n%s\n%s · <code>%d</code>%s%s" % (
        P.E("captcha", "🧩"), _h(APP["group"](cid).get("title") or str(cid)), _who(u), ("@" + u.username) if getattr(u, "username", None) else "بی‌یوزرنیم", u.id,
        ("\n<i>%s</i>" % _h(bio[:120])) if bio else "", ("\n" + note) if note else "")
    kb = P.KB([[P.B("✅ تأیید", "wp:J:a:%d:%d" % (cid, u.id), "success", "ok"), P.B("⛔ رد", "wp:J:d:%d:%d" % (cid, u.id), "danger", "no")],
               [P.B("⛔ رد و بن", "wp:J:b:%d:%d" % (cid, u.id), "danger", "ban")]])
    with P._db() as c:
        c.execute("insert into wk_join(chat_id,user_id,user_chat,ans,tries,ts,state,msg_id) values(?,?,?,?,0,?,'manual',0) on conflict(chat_id,user_id) do update set "
                  "ts=excluded.ts, state='manual'", (cid, u.id, getattr(r, "user_chat_id", None) or u.id, "", int(time.time())))
    import wbetray
    sent = await wbetray.alert(bot, cid, txt, kb, mention_group=False, title="ورود با تأیید", icon=("captcha", "🧩"))
    if not sent:
        ch = APP["group"](cid)["s"].get("log_chat")
        if ch:
            await P.api(bot, "sendMessage", chat_id=ch, text=txt, parse_mode="HTML", reply_markup=kb)


async def _approve(bot, cid, uid):
    ok, res = await P.api(bot, "approveChatJoinRequest", chat_id=cid, user_id=uid)
    if ok or "already" in str(res).lower():
        _PASS[(cid, uid)] = time.time()
        if len(_PASS) > 5000:
            _PASS.clear()
    return ok, res


async def _decline(bot, cid, uid):
    return await P.api(bot, "declineChatJoinRequest", chat_id=cid, user_id=uid)


def _row(cid, uid):
    with P._db() as c:
        return c.execute("select * from wk_join where chat_id=? and user_id=?", (cid, uid)).fetchone()


def _set(cid, uid, **kw):
    with P._db() as c:
        c.execute("update wk_join set %s where chat_id=? and user_id=?" % ", ".join("%s=?" % k for k in kw), (*kw.values(), cid, uid))


async def on_callback(q):
    bot, uid = q.bot, q.from_user.id
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    if act in ("m", "p"):                                # settings page (in the group)
        cid = q.message.chat.id
        rights, role = await P.rights_of(bot, cid, uid)
        if "settings" not in rights:
            return await q.answer("این تنظیم برای مالک و ارشد است.", show_alert=True)
        note = await set_mode(bot, cid, uid, int(parts[3])) if act == "m" else ""
        txt, kb = await page(bot, cid, uid, note)
        await P.show(bot, cid, uid, txt, kb, page="J")
        return await q.answer()
    cid = int(parts[3]) if len(parts) > 3 else 0
    target = int(parts[4]) if len(parts) > 4 else 0
    import wi18n
    lg = wi18n.lang_of(cid)
    if act == "c":                                       # the captcha, in the requester's private chat
        if uid != target:
            return await q.answer("این کپچا برای تو نیست.", show_alert=True)
        row = _row(cid, target)
        if row is None or row["state"] != "open":
            return await q.answer("این درخواست دیگر باز نیست.", show_alert=True)
        if time.time() - int(row["ts"]) > JOIN_TTL:
            _set(cid, target, state="expired")
            await _decline(bot, cid, target)
            return await q.answer("دیر شد؛ دوباره درخواست بده.", show_alert=True)
        if parts[5] != row["ans"]:
            tries = int(row["tries"]) + 1
            if tries >= 2:
                _set(cid, target, state="failed")
                await _decline(bot, cid, target)
                await _edit(q, "%s دو بار اشتباه زدی؛ درخواستت رد شد. می‌توانی دوباره با لینک درخواست بدهی." % P.E("no", "⛔"), lang=lg)
                return await q.answer()
            _set(cid, target, tries=tries)
            return await q.answer("اشتباه بود؛ یک بار دیگر.", show_alert=True)
        ok, res = await _approve(bot, cid, target)
        if ok:
            _set(cid, target, state="approved")
            await _edit(q, "%s درست بود؛ وارد <b>%s</b> شدی. خوش آمدی!" % (P.E("ok", "✅"), _h(APP["group"](cid).get("title") or "گروپ")), lang=lg)
            APP["logit"](cid, target, "join:ok", "captcha")
            return await q.answer("خوش آمدی")
        await _edit(q, "%s تأیید نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(res)[:80])), lang=lg)
        return await q.answer()
    # owner's buttons
    role = await P.role_of(bot, cid, uid)
    if role not in ("owner", "developer", "senior"):
        return await q.answer("فقط مالک و ارشد.", show_alert=True)
    row = _row(cid, target)
    if row is not None and row["state"] in ("approved", "declined", "banned"):
        return await q.answer("قبلاً انجام شده.", show_alert=True)
    base = _h(P._plain_text(q.message.html_text if hasattr(q.message, "html_text") else (q.message.text or "")))
    if act == "a":
        ok, res = await _approve(bot, cid, target)
        if ok:
            _set(cid, target, state="approved")
            APP["logit"](cid, target, "join:ok", str(uid))
        await _edit(q, base + "\n\n" + ("%s تأیید شد." % P.E("ok", "✅") if ok else "%s نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(res)[:80]))), lang=lg)
        return await q.answer("تأیید شد" if ok else None)
    if act in ("d", "b"):
        ok, res = await _decline(bot, cid, target)
        if act == "b":
            try:
                await bot.ban_chat_member(cid, target)
            except Exception as e:
                _log("ban: %s" % e)
        _set(cid, target, state="banned" if act == "b" else "declined")
        APP["logit"](cid, target, "join:" + ("ban" if act == "b" else "no"), str(uid))
        await _edit(q, base + "\n\n" + ("%s رد شد%s." % (P.E("no", "⛔"), " و بن شد" if act == "b" else "")), lang=lg)
        return await q.answer("رد شد")
    return await q.answer()


async def _edit(q, text, lang=None):
    ok, res = await P.api(q.bot, "editMessageText", _lang=lang, chat_id=q.message.chat.id, message_id=q.message.message_id, text=text, parse_mode="HTML")
    if not ok and P._emoji_err(res):
        await P.api(q.bot, "editMessageText", _lang=lang, chat_id=q.message.chat.id, message_id=q.message.message_id, text=P._plain_text(text), parse_mode="HTML")


async def sweep(bot):
    """unanswered captchas are declined after JOIN_TTL; -> how many"""
    with P._db() as c:
        rows = c.execute("select chat_id, user_id, user_chat, msg_id from wk_join where state='open' and ts<?", (int(time.time()) - JOIN_TTL,)).fetchall()
    for r in rows:
        _set(r["chat_id"], r["user_id"], state="expired")
        await _decline(bot, r["chat_id"], r["user_id"])
        if r["msg_id"]:
            await P.api(bot, "editMessageText", chat_id=r["user_chat"], message_id=r["msg_id"], parse_mode="HTML",
                        text="%s وقت کپچا تمام شد؛ درخواستت رد شد. می‌توانی دوباره با لینک درخواست بدهی." % P.E("time", "⏳"))
        await asyncio.sleep(0.2)
    with P._db() as c:
        c.execute("delete from wk_join where ts<?", (int(time.time()) - 7 * 86400,))
    return len(rows)


async def loop():
    while True:
        await asyncio.sleep(300)
        try:
            await sweep(APP.get("BOT"))
        except Exception as e:
            _log("loop: %s" % e)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
    app["_wjoin_passed"] = passed                       # read by bot.py's join flow (patch_join.py)
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(loop())
        except Exception:
            pass
