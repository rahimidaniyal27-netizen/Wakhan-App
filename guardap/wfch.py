"""wfch — forced-channel notice, new design: replaces bot.py's fch_notice (same call site, same checks before it).
The note goes only to the member (ephemeral), names the channel with its member count; the deleted text is kept and
posted back for them once they join — noticed automatically from the channel's chat_member update or with «عضو شدم».
Also fixes the wording «گپ زدن» → «چت کردن» in bot.py's texts. Installed by wpanel."""
import html
import re
import time

P = None
APP = {}
LAST = {}        # (cid, uid) -> (ts, message_id, text) of the member's latest group message (set by the panel middleware)
PEND = {}        # uid -> {cid: {"ts", "eid", "texts": [..]}}
_CH = {}         # channel -> (ts, title, count, url)
_RATE = {}
HOLD = 600       # a kept message is posted back only within 10 minutes

FA = {"fch_msg": "📢 {n} جان، برای چت کردن اول در کانال ما عضو شو 👇",
      "fch_ok": "✅ ممنون! حالا چت کرده می‌توانی",
      "fch_no": "❌ هنوز عضو کانال نیستی",
      "unmute": "🔊 {n} آزاد شد، دوباره چت کرده می‌تانه",
      "lockall": "🔐 گروپ قفل شد؛ فقط ادمین‌ها چت می‌کنن",
      "unlockall": "🔓 گروپ باز شد؛ همه چت کرده می‌تانن"}


def _h(x):
    return html.escape(str(x), quote=False)


def remember(m):
    """panel middleware: keep the member's latest text for a possible restore"""
    u = m.from_user
    t = m.text or ""
    if not t or len(t) > 1500:
        LAST.pop((m.chat.id, u.id), None)
        return
    LAST[(m.chat.id, u.id)] = (time.time(), m.message_id, t)
    if len(LAST) > 20000:
        cut = time.time() - 120
        for k in [k for k, v in LAST.items() if v[0] < cut]:
            LAST.pop(k, None)


async def channel(bot, ch):
    v = _CH.get(ch)
    if v and time.time() - v[0] < 3600:
        return v[1:]
    title, count, url = ch, 0, None
    try:
        c = await bot.get_chat(ch)
        title = re.sub(r"[<>&]", "", c.title or ch)[:40]
        url = "https://t.me/" + c.username if getattr(c, "username", None) else (c.invite_link or None)
        if not url:
            url = await bot.export_chat_invite_link(ch)
    except Exception:
        if isinstance(ch, str) and ch.startswith("@"):
            url = "https://t.me/" + ch[1:]
    try:
        count = await bot.get_chat_member_count(ch)
    except Exception:
        pass
    _CH[ch] = (time.time(), title, count, url)
    return title, count, url


async def notice(bot, g, user):
    """replaces bot.py fch_notice(bot, g, user): called right after the member's message was deleted"""
    cid, uid = g["id"], user.id
    sweep()
    last = LAST.pop((cid, uid), None)
    p = PEND.setdefault(uid, {}).setdefault(cid, {"ts": 0, "eid": 0, "texts": []})
    if last and time.time() - last[0] < 30 and last[2] not in p["texts"]:
        p["texts"] = (p["texts"] + [last[2]])[-3:]
    p["ts"] = time.time()
    k = (cid, uid)
    if time.time() - _RATE.get(k, 0) < 45:
        return
    _RATE[k] = time.time()
    chans = list(g["s"].get("fch") or [])
    E, B = P.E, P.B
    name = re.sub(r"[<>&]", "", user.first_name or "")[:28] or "دوست"
    try:
        ch = await bot.get_chat(cid)
        gtitle = re.sub(r"[<>&]", "", ch.title or "")[:40]
    except Exception:
        gtitle = re.sub(r"[<>&]", "", g.get("title") or "")[:40]
    lines = ["%s <b>%s جان، یک قدم مانده!</b>" % (E("channel", "📢"), _h(name)),
             "برای چت کردن در <b>%s</b> اول عضو %s شو:" % (_h(gtitle), "این کانال" if len(chans) == 1 else "این کانال‌ها"), ""]
    rows = []
    for c in chans:
        title, count, url = await channel(bot, c)
        lines.append("%s <b>%s</b>%s" % (E("star", "⭐"), _h(title), (" · %s عضو" % "{:,}".format(count)) if count else ""))
        if url:
            rows.append([B("عضویت در %s" % title[:28], url=url, icon="channel")])
    lines += ["", "%s وقتی عضو شدی، خودم می‌فهمم%s." % (E("ok", "✅"), " و پیامت را برمی‌گردانم" if p["texts"] else "")]
    rows.append([B("عضو شدم", "wp:F:%d" % cid, "success", "ok")])
    text, kb = "\n".join(lines), P.KB(rows)
    ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True},
                          ephemeral_message_parameters={"receiver_user_id": uid})
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb),
                              link_preview_options={"is_disabled": True}, ephemeral_message_parameters={"receiver_user_id": uid})
    if ok and isinstance(res, dict):
        p["eid"] = res.get("ephemeral_message_id") or 0
        return
    P._log("fch ephemeral: %s" % res)
    try:      # very old clients / API errors: the old public note
        await APP["_fch_notice_old"](bot, g, user)
    except Exception:
        pass


async def _release(bot, cid, uid, user=None, quiet=False):
    """the member is in every channel now: close the note and post the kept text back"""
    p = (PEND.get(uid) or {}).pop(cid, None)
    if not PEND.get(uid):
        PEND.pop(uid, None)
    if not p:
        return False
    if p.get("eid"):
        await P.api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=uid, ephemeral_message_id=p["eid"])
    texts = p["texts"] if time.time() - p["ts"] < HOLD else []
    if texts:
        name = "کاربر"
        if user is not None:
            name = re.sub(r"[<>&]", "", user.first_name or "")[:28] or name
        body = "\n".join(_h(t) for t in texts)[:3500]
        await P.api(bot, "sendMessage", chat_id=cid, text="%s <a href=\"tg://user?id=%d\">%s</a>:\n%s" % (P.E("chat", "💬"), uid, _h(name), body),
                    parse_mode="HTML", link_preview_options={"is_disabled": True})
    if not quiet:
        await P.toast(bot, cid, uid, FA["fch_ok"] + ("\n<i>پیامت به گروپ برگشت.</i>" if texts else ""))
    APP["logit"](cid, uid, "fch:joined", str(len(texts)))
    return True


async def _check(bot, cid, uid):
    g = APP["group"](cid)
    chans = list(g["s"].get("fch") or [])
    for c in chans:
        APP["FCH"].pop((c, uid), None)
    return await APP["fch_ok"](bot, chans, uid)


async def on_callback(q):
    bot, u = q.bot, q.from_user
    parts = (q.data or "").split(":")
    try:
        cid = int(parts[2])
    except Exception:
        return await q.answer()
    if await _check(bot, cid, u.id):
        await q.answer(FA["fch_ok"])
        if not await _release(bot, cid, u.id, u, quiet=True):
            m = q.message
            if m is not None and getattr(m, "ephemeral_message_id", None):
                await P.api(bot, "deleteEphemeralMessage", chat_id=cid, receiver_user_id=u.id, ephemeral_message_id=m.ephemeral_message_id)
    else:
        await q.answer(FA["fch_no"], show_alert=True)


async def on_channel_join(bot, cmu):
    """chat_member update in a channel the bot administers: a pending member joined"""
    try:
        new = cmu.new_chat_member
        uid = new.user.id
        if uid not in PEND or new.status not in ("member", "administrator", "creator", "restricted"):
            return
        uname = ("@" + cmu.chat.username).lower() if getattr(cmu.chat, "username", None) else ""
        for cid in list((PEND.get(uid) or {}).keys()):
            chans = [str(c).lower() for c in (APP["group"](cid)["s"].get("fch") or [])]
            if str(cmu.chat.id) in chans or (uname and uname in chans):
                if await _check(bot, cid, uid):
                    await _release(bot, cid, uid, new.user)
    except Exception as e:
        P._log("fch join: %s" % e)


def sweep():
    cut = time.time() - HOLD
    for uid in list(PEND):
        for cid in [c for c, p in PEND[uid].items() if p["ts"] < cut]:
            PEND[uid].pop(cid, None)
        if not PEND[uid]:
            PEND.pop(uid, None)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    gl = app if "fch_notice" in app else {}
    if gl:
        if not gl.get("_fch_notice_old"):
            gl["_fch_notice_old"] = gl["fch_notice"]
            APP["_fch_notice_old"] = gl["fch_notice"]
        gl["fch_notice"] = notice
    GT = app.get("GT") or {}
    for k, v in FA.items():
        if k in GT and isinstance(GT[k], dict):
            GT[k]["fa"] = v
    if "fadd_msg" in GT:
        GT["fadd_msg"]["fa"] = GT["fadd_msg"]["fa"].replace("برای گپ زدن", "برای چت کردن")
