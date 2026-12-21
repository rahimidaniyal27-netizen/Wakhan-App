"""wreport — «گزارش» to the group's own admins: a member replies «گزارش [دلیل]» / «@ادمین»; every admin with a moderation right
gets one card (private chat, or a private in-group message when the bot can't write to them) with buttons for exactly the rights
they hold. Same message reported again → the card counts reporters instead of a new card. One admin acts → every card shows
«رسیدگی شد». Undo for mute/ban, «گزارش بیجا» blocks the reporters for 24 h, open cards expire after 24 h.
Setting s["report"]: 1 private chats (default) · 2 only inside the group · 0 off. Installed by wpanel."""
import asyncio
import html
import json
import re
import time

P = None
APP = {}
REP_RX = re.compile(r"^[/!]?(گزارش|ریپورت|report|@admin|@admins|@ادمین|@ادمین‌ها|@مدیر|@مدیران)(?:@\w+)?(?:\s+(.{1,80}))?$", re.I)
MOD = ("ban", "mute", "purge", "warn")
_RATE = {}
_S = {"task": None}
EXPIRE = 86400
MUTE_SECS = 3600


def _h(x):
    return html.escape(str(x), quote=False)


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_report(id integer primary key autoincrement, chat_id integer, msg_id integer, target_id integer,
            target_name text, body text, reason text, reporters text, status text default 'open', action text default '', actor_id integer default 0,
            actor_name text default '', ts integer, done_ts integer default 0, cards text default '[]');
        create index if not exists wk_report_open on wk_report(chat_id, msg_id, status);
        create table if not exists wk_report_block(chat_id integer, user_id integer, until integer, primary key(chat_id, user_id));
        """)


def _tz(cid):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
    except Exception:
        return None


def _clock(cid, ts):
    import datetime
    tz = _tz(cid)
    d = datetime.datetime.fromtimestamp(ts, tz) if tz else datetime.datetime.utcfromtimestamp(ts + 16200)
    return d.strftime("%H:%M")


def _name(u):
    n = ((getattr(u, "first_name", "") or "") + (" " + u.last_name if getattr(u, "last_name", None) else "")).strip()
    return re.sub(r"[<>&]", "", n)[:28] or "کاربر"


def _link(cid, mid, username=None):
    if username:
        return "https://t.me/%s/%d" % (username, mid)
    s = str(cid)
    return "https://t.me/c/%s/%d" % (s[4:] if s.startswith("-100") else s.lstrip("-"), mid)


def _body(r):
    t = (r.text or r.caption or "").strip()
    kind = ""
    for attr, fa in (("photo", "عکس"), ("video", "ویدیو"), ("animation", "گیف"), ("sticker", "استیکر"), ("voice", "ویس"), ("video_note", "ویدیو مسیج"),
                     ("audio", "آهنگ"), ("document", "فایل"), ("contact", "مخاطب"), ("location", "مکان"), ("poll", "نظرسنجی")):
        if getattr(r, attr, None):
            kind = fa
            break
    t = re.sub(r"\s+", " ", t)[:160]
    if kind and t:
        return "[%s] %s" % (kind, t)
    return "[%s]" % kind if kind else t or "[پیام]"


def _row(rid):
    with _db() as c:
        r = c.execute("select * from wk_report where id=?", (rid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["reporters"] = json.loads(d.get("reporters") or "[]")
    d["cards"] = json.loads(d.get("cards") or "[]")
    return d


def _store(d):
    with _db() as c:
        c.execute("update wk_report set reporters=?, status=?, action=?, actor_id=?, actor_name=?, done_ts=?, cards=?, reason=? where id=?",
                  (json.dumps(d["reporters"], ensure_ascii=False), d["status"], d["action"], d["actor_id"], d["actor_name"], d["done_ts"],
                   json.dumps(d["cards"]), d["reason"], d["id"]))


ACT_FA = {"del": "پیام پاک شد", "mute": "سکوت 1 ساعت + پیام پاک شد", "ban": "بن + پیام پاک شد", "warn": "اخطار + پیام پاک شد",
          "ignore": "نادیده گرفته شد", "false": "گزارش بیجا — گزارش‌دهنده‌ها 24 ساعت نمی‌توانند گزارش بدهند"}


def card_text(d, title):
    E = P.E
    reps = d["reporters"]
    who = "<b>%s</b>" % _h(reps[0][1]) if reps else "—"
    if len(reps) > 1:
        who += " و %d نفر دیگر" % (len(reps) - 1)
    head = "گزارش تازه" if d["status"] == "open" else "گزارش"
    lines = ["%s <b>%s</b> · %s" % (E("report", "🚩"), head, _h(title)),
             "",
             "%s متهم: <a href=\"tg://user?id=%d\">%s</a> <code>%d</code>" % (E("id", "🪪"), d["target_id"], _h(d["target_name"]), d["target_id"]),
             "%s «%s»" % (E("text", "💬"), _h(d["body"]))]
    if d.get("reason"):
        lines.append("%s دلیل: <b>%s</b>" % (E("note", "📝"), _h(d["reason"])))
    lines.append("%s گزارش‌دهنده‌ها: %s" % (E("group", "👥"), who))
    if d["status"] == "open":
        lines.append("%s %s" % (E("time", "⏳"), _clock(d["chat_id"], d["ts"])))
    else:
        st = {"done": ACT_FA.get(d["action"], d["action"]), "undone": "کار برگردانده شد", "expired": "منقضی شد؛ کسی رسیدگی نکرد"}.get(d["status"], d["status"])
        mark = "✅" if d["status"] in ("done", "undone") else "⌛"
        lines.append("")
        lines.append("%s <b>%s:</b> %s" % (mark, "رسیدگی شد" if d["status"] == "done" else "وضعیت", st))
        if d["actor_name"]:
            lines.append("%s توسط <b>%s</b> · %s" % (E("crown", "👑"), _h(d["actor_name"]), _clock(d["chat_id"], d["done_ts"] or time.time())))
    return "\n".join(lines)


def card_kb(d, rights, url):
    B = P.B
    if d["status"] == "open":
        rows = [[B("دیدن پیام", url=url, icon="eye")]]
        r2 = []
        if "purge" in rights:
            r2.append(B("حذف پیام", "wp:P:del:%d" % d["id"], "success", "trash"))
        if "mute" in rights:
            r2.append(B("سکوت 1 ساعت", "wp:P:mute:%d" % d["id"], "success", "mute"))
        r3 = []
        if "ban" in rights:
            r3.append(B("بن", "wp:P:ban:%d" % d["id"], "danger", "ban"))
        if "warn" in rights:
            r3.append(B("اخطار", "wp:P:warn:%d" % d["id"], "primary", "warn"))
        rows += [r2, r3, [B("نادیده", "wp:P:ignore:%d" % d["id"], None, "ok"), B("گزارش بیجا", "wp:P:false:%d" % d["id"], None, "no")]]
        return P.KB(rows)
    if d["status"] == "done" and d["action"] in ("mute", "ban") and (d["action"] in rights) and time.time() - (d["done_ts"] or 0) < EXPIRE:
        return P.KB([[B("برگرداندن کار", "wp:P:undo:%d" % d["id"], None, "undo")]])
    return {"inline_keyboard": []}


async def _title_user(bot, cid):
    try:
        ch = await bot.get_chat(cid)
        return re.sub(r"[<>&]", "", ch.title or "")[:40], getattr(ch, "username", None)
    except Exception:
        g = APP["group"](cid)
        return re.sub(r"[<>&]", "", g.get("title") or str(cid))[:40], None


async def _recipients(bot, cid):
    out = []
    try:
        adm = await P.admin_map(bot, cid)
    except Exception:
        adm = {}
    for uid, cm in (adm or {}).items():
        u = getattr(cm, "user", None)
        if u is None or u.is_bot or uid == APP["ME"]["id"]:
            continue
        rights, role = await P.rights_of(bot, cid, uid)
        if role and any(r in rights for r in MOD):
            out.append((uid, rights))
    return out


async def _send_card(bot, d, uid, rights, title, url, mode):
    text, kb = card_text(d, title), card_kb(d, rights, url)
    if mode == 1:
        ok, res = await P.api(bot, "sendMessage", chat_id=uid, text=text, parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
        if not ok and P._emoji_err(res):
            ok, res = await P.api(bot, "sendMessage", chat_id=uid, text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb),
                                  link_preview_options={"is_disabled": True})
        if ok and isinstance(res, dict) and res.get("message_id"):
            return ["pm", uid, res["message_id"]]
    ok, res = await P.api(bot, "sendMessage", chat_id=d["chat_id"], text=text, parse_mode="HTML", reply_markup=kb, disable_notification=False,
                          link_preview_options={"is_disabled": True}, ephemeral_message_parameters={"receiver_user_id": uid})
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, "sendMessage", chat_id=d["chat_id"], text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb),
                              link_preview_options={"is_disabled": True}, ephemeral_message_parameters={"receiver_user_id": uid})
    if ok and isinstance(res, dict) and res.get("ephemeral_message_id"):
        return ["eph", uid, res["ephemeral_message_id"]]
    P._log("report card %s→%s: %s" % (d["chat_id"], uid, res))
    return None


async def refresh(bot, d):
    """re-draw every admin's card from the stored state"""
    title, uname = await _title_user(bot, d["chat_id"])
    url = _link(d["chat_id"], d["msg_id"], uname)
    for card in d["cards"]:
        kind, uid, mid = card
        rights, _role = await P.rights_of(bot, d["chat_id"], uid)
        text, kb = card_text(d, title), card_kb(d, rights, url)
        if kind == "pm":
            ok, res = await P.api(bot, "editMessageText", chat_id=uid, message_id=mid, text=text, parse_mode="HTML", reply_markup=kb,
                                  link_preview_options={"is_disabled": True})
            if not ok and P._emoji_err(res):
                await P.api(bot, "editMessageText", chat_id=uid, message_id=mid, text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb),
                            link_preview_options={"is_disabled": True})
        else:
            ok, res = await P.api(bot, "editEphemeralMessageText", chat_id=d["chat_id"], receiver_user_id=uid, ephemeral_message_id=mid, text=text,
                                  parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
            if not ok and P._emoji_err(res):
                await P.api(bot, "editEphemeralMessageText", chat_id=d["chat_id"], receiver_user_id=uid, ephemeral_message_id=mid,
                            text=P._plain_text(text), parse_mode="HTML", reply_markup=P._plain_kb(kb), link_preview_options={"is_disabled": True})


def _blocked(cid, uid):
    with _db() as c:
        r = c.execute("select until from wk_report_block where chat_id=? and user_id=?", (cid, uid)).fetchone()
    return r[0] if r and r[0] > time.time() else 0


async def handle_text(m, tx):
    """«گزارش [دلیل]» / «@ادمین» as a reply. True = consumed"""
    mt = REP_RX.match(tx)
    if not mt:
        return False
    bot, cid, u = m.bot, m.chat.id, m.from_user
    extra = (mt.group(2) or "").strip()
    if extra and (m.reply_to_message is None or len(extra.split()) > 4 or re.match(r"^(ها|های|هایی|ات|ش|م|ت|ی|کن|بده|دادم|دادی)\b", extra)):
        return False   # «گزارش‌ها …», «گزارش کار امروز …»: ordinary chat, not a report
    g = APP["group"](cid)
    mode = int(g["s"].get("report", 1) if g["s"].get("report") is not None else 1)
    r = m.reply_to_message
    await APP["_del"](bot, cid, m.message_id)
    if mode == 0:
        await P.toast(bot, cid, u.id, "%s گزارش در این گروپ خاموش است." % P.E("no", "⛔"))
        return True
    role = await P.role_of(bot, cid, u.id)
    if role:
        await P.toast(bot, cid, u.id, "%s تو خودت مدیر هستی؛ با ریپلای %s یا %s یا %s کار را تمام کن." % (P.E("crown", "👑"), P._c("سکوت"), P._c("بن"), P._c("حذف")))
        return True
    if r is None or getattr(r, "forum_topic_created", None):
        await P.toast(bot, cid, u.id, "%s روی <b>همان پیام بد</b> ریپلای بزن و بنویس %s — مثلاً %s" % (P.E("report", "🚩"), P._c("گزارش"), P._c("گزارش تبلیغ")))
        return True
    tu = r.from_user
    if tu is None or tu.is_bot or getattr(r, "sender_chat", None) is not None:
        await P.toast(bot, cid, u.id, "%s فقط پیام اعضا گزارش می‌شود." % P.E("no", "⛔"))
        return True
    if tu.id == u.id:
        await P.toast(bot, cid, u.id, "%s پیام خودت را نمی‌شود گزارش کرد 🙂" % P.E("no", "⛔"))
        return True
    if await P.role_of(bot, cid, tu.id):
        await P.toast(bot, cid, u.id, "%s مدیران گروپ گزارش نمی‌شوند." % P.E("no", "⛔"))
        return True
    until = _blocked(cid, u.id)
    if until:
        await P.toast(bot, cid, u.id, "%s به‌خاطر گزارش بیجا تا %s نمی‌توانی گزارش بدهی." % (P.E("time", "⏳"), _clock(cid, until)))
        return True
    k = (cid, u.id)
    if time.time() - _RATE.get(k, 0) < 60:
        await P.toast(bot, cid, u.id, "%s کمی صبر کن؛ هر دقیقه یک گزارش." % P.E("time", "⏳"))
        return True
    _RATE[k] = time.time()
    if len(_RATE) > 5000:
        for old in list(_RATE)[:1000]:
            _RATE.pop(old, None)
    reason = re.sub(r"[<>&]", "", (mt.group(2) or "").strip())[:60]
    with _db() as c:
        row = c.execute("select id from wk_report where chat_id=? and msg_id=? and status='open' order by id desc limit 1", (cid, r.message_id)).fetchone()
    if row:
        d = _row(row[0])
        if any(x[0] == u.id for x in d["reporters"]):
            await P.toast(bot, cid, u.id, "%s این پیام را قبلاً گزارش داده‌ای؛ مدیران در جریان هستند." % P.E("ok", "✅"))
            return True
        d["reporters"].append([u.id, _name(u)])
        if reason and not d["reason"]:
            d["reason"] = reason
        _store(d)
        await refresh(bot, d)
        await P.toast(bot, cid, u.id, "%s گزارشت به مدیران رسید. ممنون!" % P.E("ok", "✅"))
        APP["logit"](cid, u.id, "report:add", str(tu.id))
        return True
    with _db() as c:
        cur = c.execute("insert into wk_report(chat_id, msg_id, target_id, target_name, body, reason, reporters, ts) values(?,?,?,?,?,?,?,?)",
                        (cid, r.message_id, tu.id, _name(tu), _body(r), reason, json.dumps([[u.id, _name(u)]], ensure_ascii=False), int(time.time())))
        rid = cur.lastrowid
    d = _row(rid)
    title, uname = await _title_user(bot, cid)
    url = _link(cid, r.message_id, uname)
    cards = []
    for uid, rights in await _recipients(bot, cid):
        card = await _send_card(bot, d, uid, rights, title, url, mode)
        if card:
            cards.append(card)
    d["cards"] = cards
    _store(d)
    APP["logit"](cid, u.id, "report", "%d:%d" % (tu.id, len(cards)))
    if cards:
        await P.toast(bot, cid, u.id, "%s گزارشت به مدیران رسید. ممنون!" % P.E("ok", "✅"))
    else:
        await P.toast(bot, cid, u.id, "%s گزارشت ثبت شد؛ ولی الان هیچ مدیری در دسترس نبود." % P.E("alert", "⚠️"))
    return True


NEED = {"del": "purge", "mute": "mute", "ban": "ban", "warn": "warn", "ignore": None, "false": None, "undo": None}


async def on_callback(q):
    bot, u = q.bot, q.from_user
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    rid = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
    d = _row(rid)
    if not d or act not in NEED:
        return await q.answer("این گزارش پیدا نشد.", show_alert=True)
    cid = d["chat_id"]
    rights, role = await P.rights_of(bot, cid, u.id)
    if not role:
        return await q.answer("فقط مدیران این گروپ.", show_alert=True)
    if act == "undo":
        if d["status"] != "done" or d["action"] not in ("mute", "ban"):
            return await q.answer("کاری برای برگرداندن نیست.")
        if d["action"] not in rights:
            return await q.answer("حق %s نداری." % P.R_FA[d["action"]], show_alert=True)
        try:
            if d["action"] == "mute":
                await APP["unrestrict"](bot, cid, d["target_id"])
            else:
                await bot.unban_chat_member(cid, d["target_id"], only_if_banned=True)
        except Exception as e:
            return await q.answer("نشد: %s" % str(e)[:80], show_alert=True)
        d.update(status="undone", actor_id=u.id, actor_name=_name(u), done_ts=int(time.time()))
        _store(d)
        APP["logit"](cid, u.id, "report:undo", str(d["target_id"]))
        await q.answer("برگردانده شد")
        return await refresh(bot, d)
    if d["status"] != "open":
        await q.answer("قبلاً رسیدگی شده.")
        return await refresh(bot, d)
    need = NEED[act]
    if need and need not in rights:
        return await q.answer("حق %s نداری؛ مالک یا ارشد می‌تواند بدهد." % P.R_FA[need], show_alert=True)
    g = APP["group"](cid)
    tu_name = d["target_name"]
    try:
        if act in ("mute", "ban", "warn", "del"):
            if act == "mute":
                from aiogram.types import ChatPermissions
                await bot.restrict_chat_member(cid, d["target_id"], ChatPermissions(can_send_messages=False), until_date=int(time.time()) + MUTE_SECS)
                await APP["notice"](bot, cid, "%s <b>%s</b> به‌خاطر گزارش اعضا 1 ساعت سکوت شد." % (P.E("mute", "🔇"), _h(tu_name)), 30)
            elif act == "ban":
                await bot.ban_chat_member(cid, d["target_id"])
                await APP["notice"](bot, cid, "%s <b>%s</b> به‌خاطر گزارش اعضا بن شد." % (P.E("ban", "🚫"), _h(tu_name)), 30)
            elif act == "warn":
                from aiogram.types import User
                txt = await APP["_wmw"].warn(bot, g, User(id=d["target_id"], is_bot=False, first_name=tu_name), u.id)
                if txt:
                    await APP["notice"](bot, cid, txt, 30)
            await APP["_del"](bot, cid, d["msg_id"])
    except Exception as e:
        P._log("report act %s: %s" % (act, e))
        return await q.answer("نشد؛ شاید ربات حق کافی ندارد.", show_alert=True)
    if act == "false":
        until = int(time.time()) + 86400
        with _db() as c:
            for uid, _n in d["reporters"]:
                c.execute("insert or replace into wk_report_block values(?,?,?)", (cid, uid, until))
    d.update(status="done", action=act, actor_id=u.id, actor_name=_name(u), done_ts=int(time.time()))
    _store(d)
    APP["logit"](cid, u.id, "report:" + act, str(d["target_id"]))
    await q.answer({"del": "پاک شد", "mute": "سکوت شد", "ban": "بن شد", "warn": "اخطار داده شد", "ignore": "بسته شد", "false": "بسته شد"}[act])
    await refresh(bot, d)


async def expiry_loop():
    while True:
        await asyncio.sleep(600)
        try:
            bot = APP.get("BOT")
            with _db() as c:
                ids = [r[0] for r in c.execute("select id from wk_report where status='open' and ts<?", (int(time.time()) - EXPIRE,)).fetchall()]
                c.execute("delete from wk_report where ts<?", (int(time.time()) - 30 * 86400,))
                c.execute("delete from wk_report_block where until<?", (int(time.time()),))
            for rid in ids:
                d = _row(rid)
                d["status"] = "expired"
                _store(d)
                if bot:
                    await refresh(bot, d)
        except Exception as e:
            P._log("report expiry: %s" % e)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(expiry_loop())
        except Exception:
            pass
