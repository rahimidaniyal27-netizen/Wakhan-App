"""wowner — the bot owner's private card: when Wakhan becomes an admin somewhere, the owner gets a private message with
one-tap «افزودن هلپر» / «افزودن زمزمه»; «هلپر» in the private chat lists every group with its helper / ZemZema status.
Only the bot owner and global assistants (whelper_invite.allowed). Installed by wpanel (rev 12)."""
import asyncio
import html
import re
import time

P = None
APP = {}
_H = {"ts": 0, "id": 0, "name": ""}
_SEEN = {}
LIST_RX = re.compile(r"^[/!]?(هلپر|هیلپر|گروپ‌ها|گروپ ها|گروپها|helper)$", re.I)
PAGE = 8


def _h(x):
    return html.escape(str(x), quote=False)


def allowed(uid):
    try:
        import whelper_invite as HI
        return HI.allowed(uid)
    except Exception:
        return uid == APP.get("OWNER")


async def helper_user():
    if time.time() - _H["ts"] < 600 and _H["id"]:
        return _H["id"], _H["name"]
    try:
        import wprofile_guard as PG
        client = await asyncio.wait_for(PG.connect(), 12)
        me = await asyncio.wait_for(client.get_me(), 8) if client else None
        if me:
            _H.update(ts=time.time(), id=me.id, name=("@" + me.username) if me.username else (me.first_name or "هلپر"))
    except Exception:
        pass
    return _H["id"], _H["name"]


def _present(cm):
    return cm is not None and (cm.status in ("creator", "administrator", "member") or (cm.status == "restricted" and getattr(cm, "is_member", False)))


async def status(bot, cid):
    """{'title','members','bot_admin','missing','helper','zz'}  helper/zz: 'admin' | 'member' | 'no' | '?'"""
    out = {"title": "", "members": 0, "bot_admin": False, "missing": [], "helper": "?", "zz": "?", "type": ""}
    try:
        ch = await bot.get_chat(cid)
        out["title"], out["type"] = re.sub(r"[<>&]", "", ch.title or str(cid))[:40], ch.type
    except Exception:
        out["title"] = str(cid)
    try:
        out["members"] = await bot.get_chat_member_count(cid)
    except Exception:
        pass
    try:
        me = await bot.get_chat_member(cid, APP["ME"]["id"])
        out["bot_admin"] = me.status == "administrator"
        for k, fa in (("can_invite_users", "دعوت"), ("can_promote_members", "افزودن ادمین"), ("can_delete_messages", "حذف پیام"), ("can_restrict_members", "بن و سکوت")):
            if out["bot_admin"] and not getattr(me, k, False):
                out["missing"].append(fa)
    except Exception:
        pass
    hid, _ = await helper_user()
    if hid:
        try:
            cm = await bot.get_chat_member(cid, hid)
            out["helper"] = "admin" if cm.status == "administrator" else "member" if _present(cm) else "no"
        except Exception:
            out["helper"] = "no"
    try:
        import wnajwa
        z = wnajwa.APP.get("zz")
        if z:
            ok, res = await wnajwa.zz_api("getChatMember", chat_id=cid, user_id=z["id"])
            st = res.get("status") if ok and isinstance(res, dict) else ""
            out["zz"] = "admin" if st == "administrator" else "member" if st in ("member", "restricted") else "no"
        else:
            out["zz"] = "-"
    except Exception:
        pass
    return out


ST = {"admin": "✅ ادمین", "member": "🟡 عضو (ادمین نیست)", "no": "❌ نیست", "?": "❔ معلوم نشد", "-": "— نصب نیست"}


def card_text(cid, st, head=""):
    lines = []
    if head:
        lines += [head, ""]
    lines.append("🛡 <b>%s</b>" % _h(st["title"]))
    lines.append("👥 %s عضو · <code>%d</code>" % ("{:,}".format(st["members"]) if st["members"] else "—", cid))
    lines.append("")
    lines.append("🤖 واخان: %s" % ("✅ ادمین" if st["bot_admin"] else "❌ ادمین نیست"))
    if st["missing"]:
        lines.append("⚠️ حق‌های کم: %s" % "، ".join(st["missing"]))
    lines.append("🧑‍💼 هلپر: %s" % ST.get(st["helper"], "❔"))
    lines.append("🤫 زمزمه: %s" % ST.get(st["zz"], "❔"))
    if st["type"] and st["type"] != "supergroup":
        lines.append("\n<i>این گروپ سوپرگروپ نیست؛ هلپر و زمزمه فقط در سوپرگروپ ادمین می‌شوند.</i>")
    return "\n".join(lines)


def card_kb(cid, st):
    row = []
    if st["helper"] != "admin":
        row.append(P.B("افزودن هلپر", "wp:O:h:%d" % cid, "success", "user_add"))
    if st["zz"] in ("no", "member", "?"):
        row.append(P.B("افزودن زمزمه", "wp:O:z:%d" % cid, "success" if not row else "primary", "chat"))
    rows = [row] if row else []
    rows.append([P.B("بررسی دوباره", "wp:O:r:%d" % cid, None, "refresh"), P.B("همهٔ گروپ‌ها", "wp:O:l:0", None, "group")])
    return P.KB(rows)


async def send_card(bot, to, cid, head=""):
    st = await status(bot, cid)
    ok, res = await P.api(bot, "sendMessage", chat_id=to, text=card_text(cid, st, head), parse_mode="HTML", reply_markup=card_kb(cid, st),
                          link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        await P.api(bot, "sendMessage", chat_id=to, text=card_text(cid, st, head), parse_mode="HTML", reply_markup=P._plain_kb(card_kb(cid, st)))
    elif not ok:
        P._log("owner card: %s" % res)


async def on_promoted(bot, upd):
    """Wakhan became an admin in a group: tell the owner (once per group a day)"""
    try:
        cid = upd.chat.id
        if time.time() - _SEEN.get(cid, 0) < 86400:
            return
        _SEEN[cid] = time.time()
        await asyncio.sleep(6)
        owner = APP.get("OWNER")
        if not owner:
            return
        by = upd.from_user
        who = (" توسط <a href=\"tg://user?id=%d\">%s</a>" % (by.id, _h((by.first_name or "")[:30]))) if by and not by.is_bot else ""
        st = await status(bot, cid)
        if st["helper"] == "admin" and st["zz"] in ("admin", "-"):
            return
        await send_card(bot, owner, cid, "🎉 <b>واخان در یک گروپ تازه ادمین شد</b>%s" % who)
    except Exception as e:
        P._log("owner promoted: %s" % e)


class _Proxy:
    """looks like the group message add_helper / add_zz expect, but answers in the owner's private chat"""
    def __init__(self, bot, chat, user, text, to):
        self.bot, self.chat, self.from_user, self.text, self.to = bot, chat, user, text, to
        self.sender_chat = None
        self.message_id = 0
        self.reply_to_message = None

    async def reply(self, text, **kw):
        t = "«%s»\n%s" % (_h(getattr(self.chat, "title", "") or ""), text)
        try:
            return await self.bot.send_message(self.to, t, parse_mode=kw.get("parse_mode", "HTML"), disable_web_page_preview=True)
        except Exception:
            return await self.bot.send_message(self.to, re.sub(r"<[^>]+>", "", t))

    def model_copy(self, update=None):
        p = _Proxy(self.bot, self.chat, self.from_user, self.text, self.to)
        for k, v in (update or {}).items():
            setattr(p, k, v)
        return p


_HS = {}


async def _helper_mark(bot, cid, hid):
    hit = _HS.get(cid)
    if hit and time.time() - hit[0] < 300:
        return hit[1]
    h = "❔"
    if hid:
        try:
            cm = await bot.get_chat_member(cid, hid)
            h = "✅" if cm.status == "administrator" else "🟡" if _present(cm) else "❌"
        except Exception:
            h = "❌"
    _HS[cid] = (time.time(), h)
    return h


async def page_list(bot, page):
    """short text + one button per group; groups that still need the helper come first"""
    with APP["db"]() as c:
        rows = c.execute("select chat_id, title, paid_until from groups").fetchall()
    rows = [r for r in rows if r[0] < 0]
    hid, hname = await helper_user()
    items = []
    for cid, title, paid in rows:
        h = await _helper_mark(bot, cid, hid)
        active = (paid or 0) > time.time()
        items.append((h == "✅", not active, -(paid or 0), cid, re.sub(r"[<>&]", "", title or str(cid))[:28], h))
    items.sort()
    total, ok_n = len(items), sum(1 for i in items if i[0])
    page = max(0, min(page, (total - 1) // PAGE if total else 0))
    lines = ["🛡 <b>گروپ‌های واخان</b> · %d گروپ" % total,
             "🧑‍💼 هلپر: %s" % _h(hname or "وصل نیست"),
             "✅ %d با هلپر · ❌ %d بدون هلپر" % (ok_n, total - ok_n),
             "", "<i>روی هر گروپ بزن تا هلپر و زمزمه را اضافه کنی.</i>"]
    kb = []
    for done, inactive, _p, cid, t, h in items[page * PAGE:(page + 1) * PAGE]:
        kb.append([P.B("%s %s%s" % (h, t, " · تمام‌شده" if inactive else ""), "wp:O:c:%d" % cid, None if done else "success")])
    nav = []
    if page > 0:
        nav.append(P.B("قبلی", "wp:O:l:%d" % (page - 1), None))
    if (page + 1) * PAGE < total:
        nav.append(P.B("بعدی", "wp:O:l:%d" % (page + 1), "primary"))
    if nav:
        kb.append(nav)
    return "\n".join(lines), P.KB(kb)


async def on_callback(q):
    bot, u = q.bot, q.from_user
    if not allowed(u.id):
        return await q.answer("این بخش فقط برای سازندهٔ ربات است.", show_alert=True)
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    arg = int(parts[3]) if len(parts) > 3 and re.fullmatch(r"-?\d+", parts[3]) else 0
    msg = q.message
    to = msg.chat.id if msg is not None else u.id
    if act == "l":
        await q.answer()
        text, kb = await page_list(bot, arg)
        if msg is not None:
            ok, res = await P.api(bot, "editMessageText", chat_id=to, message_id=msg.message_id, text=text, parse_mode="HTML", reply_markup=kb)
            if ok:
                return
        return await P.api(bot, "sendMessage", chat_id=to, text=text, parse_mode="HTML", reply_markup=kb)
    cid = arg
    if act in ("r", "c"):
        _HS.pop(cid, None)
        await q.answer("بررسی می‌شود…")
        st = await status(bot, cid)
        if msg is not None:
            ok, res = await P.api(bot, "editMessageText", chat_id=to, message_id=msg.message_id, text=card_text(cid, st), parse_mode="HTML",
                                  reply_markup=card_kb(cid, st), link_preview_options={"is_disabled": True})
            if ok or "not modified" in str(res):
                return
        return await send_card(bot, to, cid)
    if act in ("h", "z"):
        await q.answer("شروع شد؛ نتیجه همین‌جا می‌آید…")
        try:
            chat = await bot.get_chat(cid)
        except Exception:
            return await bot.send_message(to, "این گروپ پیدا نشد؛ شاید واخان را بیرون کرده‌اند.")
        px = _Proxy(bot, chat, u, "افزودن هلپر" if act == "h" else "افزودن نجوا", to)
        try:
            if act == "h":
                import whelper_invite as HI
                await HI.add_helper(px)
            else:
                import wnajwa
                await wnajwa.add_zz(px)
        except Exception as e:
            P._log("owner %s: %s" % (act, e))
            await bot.send_message(to, "خطا: %s" % type(e).__name__)
        await asyncio.sleep(1)
        _HS.pop(cid, None)
        return await send_card(bot, to, cid)
    return await q.answer()


async def handle_private(m):
    if not m.from_user or not allowed(m.from_user.id) or not LIST_RX.match((m.text or "").strip()):
        return False
    text, kb = await page_list(m.bot, 0)
    await P.api(m.bot, "sendMessage", chat_id=m.chat.id, text=text, parse_mode="HTML", reply_markup=kb)
    return True


def install(app, panel):
    global P
    P = panel
    APP.update(app)
