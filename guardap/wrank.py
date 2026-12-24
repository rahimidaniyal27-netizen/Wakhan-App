"""wrank — Wakhan Guard: admins appointed THROUGH the bot.

Telegram rule: an admin (a bot too) can only change or remove the admins it promoted itself. So an admin the
owner made by hand can never be demoted by the bot — when such an admin betrays the group, the bot can only
shout. «ترفیع» makes the bot the one who promotes (with a safe subset of rights: never «add admins», never
«change group info»), so «ضد خیانت» can demote the traitor within a second. Also: «تنزل», «ادمین‌ها» (list with
the safety of every admin), a one-tap offer when the owner removes a hand-made admin, and a tip when the owner
promotes someone by hand. Installed from wpanel (rev 19)."""
RANK_REV = 1
import asyncio
import html
import re
import time

APP = {}
P = None                 # wpanel
_TIP = {}                # (cid, uid, kind) -> ts
_PEND = {}               # cid -> {uid: (user, ts)}  hand-made admins the owner just removed: offered for re-promotion by the bot
PEND_TTL = 900

# safe rights per level; the bot gives each one only when it holds it itself
LEVELS = {
    "light": ("سبک", ("can_manage_chat", "can_delete_messages", "can_pin_messages", "can_invite_users")),
    "normal": ("عادی", ("can_manage_chat", "can_delete_messages", "can_pin_messages", "can_invite_users", "can_restrict_members",
                        "can_manage_video_chats", "can_manage_topics")),
}
ALL_RIGHTS = ("is_anonymous", "can_manage_chat", "can_delete_messages", "can_manage_video_chats", "can_restrict_members", "can_promote_members",
              "can_change_info", "can_invite_users", "can_pin_messages", "can_manage_topics", "can_post_stories", "can_edit_stories",
              "can_delete_stories")
RIGHT_FA = (("can_restrict_members", "بن و سکوت"), ("can_delete_messages", "حذف پیام"), ("can_pin_messages", "سنجاق"), ("can_invite_users", "دعوت"),
            ("can_manage_video_chats", "ویس‌چت"), ("can_manage_topics", "تاپیک‌ها"), ("can_change_info", "تغییر اطلاعات گروپ"),
            ("can_promote_members", "افزودن ادمین"), ("is_anonymous", "ناشناس"))
LEVEL_WORDS = {"سبک": "light", "محدود": "light", "پاک‌کار": "light", "پاککار": "light", "پاک کار": "light", "light": "light",
               "عادی": "normal", "کامل": "normal", "normal": "normal", "full": "normal"}
PROMO_RX = re.compile(r"^[/!]?(ترفیع|ارتقا|ارتقاء|ادمین کن|مدیر کن|promote)(?:@\w+)?(?:\s+([\s\S]{0,80}))?$", re.I)
DEMO_RX = re.compile(r"^[/!]?(تنزل|عزل|حذف ادمین|ادمین نکن|demote)(?:@\w+)?(?:\s+(@\w+|\d{4,15}))?$", re.I)
LIST_RX = re.compile(r"^[/!]?(ادمین‌ها|ادمینها|ادمین ها|لیست ادمین|لیست ادمین‌ها|لیست ادمینها|لیست ادمین ها|مدیران|لیست مدیران|admins|adminlist)(?:@\w+)?$", re.I)
ANON_ADMIN = 1087968824
MAX_TITLE = 16


def _h(x):
    return html.escape(str(x), quote=False)


def _log(msg):
    try:
        APP["log"].warning("rank: %s", msg)
    except Exception:
        pass


def _tables():
    with P._db() as c:
        c.executescript("""
        create table if not exists wk_promoted(chat_id integer, user_id integer, actor integer, level text, title text, ts integer,
            primary key(chat_id, user_id));
        """)


def _name(u):
    if u is None:
        return "?"
    n = re.sub(r"[<>&]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:24]
    return n or ("@" + u.username if getattr(u, "username", None) else str(u.id))


def _who(u):
    return '<a href="tg://user?id=%d">%s</a>' % (u.id, _h(_name(u)))


def _tip_ok(cid, uid, kind, gap=86400):
    k = (cid, uid, kind)
    if time.time() - _TIP.get(k, 0) < gap:
        return False
    _TIP[k] = time.time()
    if len(_TIP) > 20000:
        _TIP.clear()
    return True


def _bot_word(tx):
    """promote / demote when bot.py's own command table knows this word (so every old synonym lands here)"""
    try:
        mt = APP["GC_RE"].match(tx)
        if mt:
            c = APP["GC_SL"].get(APP["_sl"](mt.group(1)))
            if c in ("promote", "demote"):
                return c, (mt.group(2) or "").strip()
    except Exception:
        pass
    return None, ""


def matches(tx):
    if PROMO_RX.match(tx) or DEMO_RX.match(tx) or LIST_RX.match(tx):
        return True
    return _bot_word(tx)[0] is not None


# ---------------- helpers around Telegram ----------------
def _editable(cm):
    return cm is not None and cm.status == "administrator" and bool(getattr(cm, "can_be_edited", False))


async def _bot_ok(bot, cid):
    """(ok, reason) — the bot must be an admin with «add admins»"""
    me = await P._me(bot, cid, fresh=True)
    if me is None or me.status != "administrator":
        return None, "%s واخان در این گروپ ادمین نیست." % P.E("no", "⛔")
    if not getattr(me, "can_promote_members", False):
        return None, "%s ربات حق <b>«افزودن ادمین»</b> ندارد. در لیست ادمین‌های گروپ، این حق را برای واخان روشن کن؛ بعد دوباره بنویس." % P.E("warn", "⚠️")
    return me, ""


def _rights_for(me, level):
    want = LEVELS[level][1]
    d = {k: False for k in ALL_RIGHTS}
    for k in want:
        d[k] = bool(getattr(me, k, False)) if k != "can_manage_chat" else True
    return d


def _err_text(res, demote=False):
    r = str(res)
    rl = r.lower()
    if "fresh_change_admins" in rl:
        return "%s واخان تازه ادمین شده؛ تلگرام تا چند ساعت اجازهٔ تغییر ادمین‌ها را نمی‌دهد. بعداً دوباره امتحان کن." % P.E("time", "⏳")
    if "admins_too_much" in rl:
        return "%s سقف 50 ادمین تلگرام پر است." % P.E("no", "⛔")
    if "not_participant" in rl or "participant_id_invalid" in rl or "user not found" in rl:
        return "%s این شخص عضو گروپ نیست؛ اول باید عضو شود." % P.E("no", "⛔")
    if "user_creator" in rl or "chat owner" in rl or "creator" in rl:
        return "%s مالک گروپ را نمی‌شود عزل یا تغییر داد." % P.E("no", "⛔")
    if "not enough rights" in rl or "chat_admin_required" in rl or "right_forbidden" in rl or "chat_admin_invite_required" in rl:
        if demote:
            return _manual_text()
        return "%s تلگرام اجازه نداد؛ حق‌های خود واخان را در لیست ادمین‌ها بررسی کن." % P.E("no", "⛔")
    return "%s تلگرام قبول نکرد: <code>%s</code>" % (P.E("no", "❌"), _h(r[:120]))


def _manual_text():
    return ("%s این ادمین را <b>مالک دستی</b> ادمین کرده، نه ربات؛ تلگرام اجازه نمی‌دهد ربات عزلش کند.\n"
            "راه: مالک از تنظیمات تلگرام ادمینی‌اش را بردارد؛ همان لحظه ربات پیشنهاد می‌دهد که <b>زیر چتر خودش</b> دوباره ادمینش کند." % P.E("warn", "⚠️"))


async def _promote(bot, cid, target, actor, level, title=""):
    """-> (ok, text)"""
    me, why = await _bot_ok(bot, cid)
    if me is None:
        return False, why
    rights = _rights_for(me, level)
    ok, res = await P.api(bot, "promoteChatMember", chat_id=cid, user_id=target.id, **rights)
    if not ok:
        return False, _err_text(res)
    note = ""
    if title:
        ok2, res2 = await P.api(bot, "setChatAdministratorCustomTitle", chat_id=cid, user_id=target.id, custom_title=title)
        if not ok2:
            rl = str(res2).lower()
            note = "\n<i>لقب ثبت نشد: %s</i>" % ("ایموجی در لقب مجاز نیست" if "emoji" in rl else "حداکثر %d حرف" % MAX_TITLE if "rank" in rl else _h(str(res2)[:60]))
            title = ""
    try:
        with P._db() as c:
            c.execute("insert into wk_promoted(chat_id,user_id,actor,level,title,ts) values(?,?,?,?,?,?) on conflict(chat_id,user_id) do update set "
                      "actor=excluded.actor, level=excluded.level, title=excluded.title, ts=excluded.ts", (cid, target.id, actor, level, title, int(time.time())))
    except Exception as e:
        _log("db: %s" % e)
    await _refresh(bot, cid, target.id)
    try:
        APP["logit"](cid, target.id, "cmd:promote", str(actor))
    except Exception:
        pass
    given = [fa for k, fa in RIGHT_FA if rights.get(k)]
    txt = "%s %s <b>ادمین شد</b> (سطح %s)%s\n%s\n%s زیر چتر ربات است: هر وقت خیانت کند، در ثانیه عزل می‌شود." % (
        P.E("crown", "👑"), _who(target), LEVELS[level][0], (" · لقب: <b>%s</b>" % _h(title)) if title else "", "حق‌ها: " + " · ".join(given),
        P.E("shield", "🛡"))
    return True, txt + note


async def _demote(bot, cid, target_id, actor, target_user=None):
    """-> (ok, text)"""
    me, why = await _bot_ok(bot, cid)
    if me is None:
        return False, why
    cm = (await P.admin_map(bot, cid, fresh=True)).get(target_id)
    if cm is None:
        return False, "%s این شخص ادمین نیست." % P.E("no", "⛔")
    if cm.status == "creator":
        return False, "%s مالک گروپ را نمی‌شود عزل کرد." % P.E("no", "⛔")
    if not _editable(cm):
        return False, _manual_text()
    ok, res = await P.api(bot, "promoteChatMember", chat_id=cid, user_id=target_id, **{k: False for k in ALL_RIGHTS})
    if not ok:
        return False, _err_text(res, demote=True)
    try:
        with P._db() as c:
            c.execute("delete from wk_promoted where chat_id=? and user_id=?", (cid, target_id))
    except Exception as e:
        _log("db: %s" % e)
    g = APP["group"](cid)
    sen = g["s"].get("seniors") or []
    if target_id in sen:
        g["s"]["seniors"] = [i for i in sen if i != target_id]
        APP["save"](g)
    await _refresh(bot, cid, target_id)
    try:
        APP["logit"](cid, target_id, "cmd:demote", str(actor))
    except Exception:
        pass
    u = target_user or cm.user
    return True, "%s %s <b>از ادمینی برداشته شد</b>." % (P.E("crown", "👑"), _who(u))


async def _refresh(bot, cid, uid):
    P._MEM.pop((cid, uid), None)
    P._ME.pop(cid, None)
    try:
        await P.admin_map(bot, cid, fresh=True)
    except Exception:
        pass


def _promoted_row(cid, uid):
    try:
        with P._db() as c:
            return c.execute("select * from wk_promoted where chat_id=? and user_id=?", (cid, uid)).fetchone()
    except Exception:
        return None


# ---------------- target of a command ----------------
async def _target(m, arg):
    """user object (or a stub with .id) from the reply / text_mention / numeric id; (None, hint) otherwise"""
    r = m.reply_to_message
    if r is not None and r.from_user is not None and getattr(r, "sender_chat", None) is None:
        return r.from_user, ""
    for e in (m.entities or []):
        if e.type == "text_mention" and e.user is not None:
            return e.user, ""
    mt = re.match(r"^(\d{4,15})(?:\s|$)", arg or "")
    if mt:
        cm = await P._member(m.bot, m.chat.id, int(mt.group(1)), fresh=True)
        if cm is not None and cm.status not in ("left", "kicked"):
            return cm.user, ""
        return None, "%s کسی با این آیدی در گروپ نیست." % P.E("no", "⛔")
    if re.match(r"^@\w+", arg or ""):
        return None, "%s با یوزرنیم نمی‌شود؛ روی پیام شخص <b>ریپلای</b> کن." % P.E("no", "⛔")
    return None, ""


def _parse_promote(arg):
    """-> (id_or_None, level, title)"""
    a = (arg or "").strip()
    uid = None
    mt = re.match(r"^(\d{4,15})(?:\s+|$)", a)
    if mt:
        uid = int(mt.group(1))
        a = a[mt.end():].strip()
    else:
        mt = re.match(r"^@\w+(?:\s+|$)", a)
        if mt:
            a = a[mt.end():].strip()
    level = "normal"
    words = a.split()
    if words and words[0] in LEVEL_WORDS:
        level = LEVEL_WORDS[words[0]]
        words = words[1:]
    elif len(words) >= 2 and " ".join(words[:2]) in LEVEL_WORDS:
        level = LEVEL_WORDS[" ".join(words[:2])]
        words = words[2:]
    title = re.sub(r"\s+", " ", " ".join(words)).strip()
    return uid, level, title


def _title_ok(title):
    if not title:
        return True, ""
    if len(title) > MAX_TITLE:
        return False, "%s لقب حداکثر %d حرف است." % (P.E("no", "⛔"), MAX_TITLE)
    if re.search(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]", title):
        return False, "%s تلگرام در لقب ایموجی قبول نمی‌کند." % P.E("no", "⛔")
    return True, ""


# ---------------- text commands ----------------
async def handle_text(m, tx):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    kind, rest = None, ""
    mt = LIST_RX.match(tx)
    if mt:
        kind = "list"
    else:
        mt = PROMO_RX.match(tx)
        if mt:
            kind, rest = "promote", (mt.group(2) or "").strip()
        else:
            mt = DEMO_RX.match(tx)
            if mt:
                kind, rest = "demote", (mt.group(2) or "").strip()
            else:
                kind, rest = _bot_word(tx)
    if kind is None:
        return False
    if kind == "list":
        role = await P.role_of(bot, cid, u.id)
        await APP["_del"](bot, cid, m.message_id)
        txt, kb = await page_list(bot, cid, u.id, role)
        await P.show(bot, cid, u.id, txt, kb, page="K:l", home="K:l")
        return True
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False                                  # a member saying «ترفیع» to a friend is normal chat
    await APP["_del"](bot, cid, m.message_id)
    if not P.can_grant(role):
        await P.toast(bot, cid, u.id, "%s ترفیع و تنزل فقط برای <b>مالک و ارشد</b> گروپ است." % P.E("no", "⛔"))
        return True
    if kind == "promote":
        uid, level, title = _parse_promote(rest)
        tgt, hint = await _target(m, rest)
        if tgt is None and not hint and len(rest.split()) > 2:
            return False                              # «ترفیع گرفتم امروز…» without a reply is normal chat
        if tgt is None:
            await P.toast(bot, cid, u.id, hint or "%s روی پیام شخص ریپلای کن و بنویس %s · سطح سبک: %s · با لقب: %s" % (
                P.E("crown", "👑"), P._c("ترفیع"), P._c("ترفیع سبک"), P._c("ترفیع مدیر فرهنگی")))
            return True
        if tgt.is_bot:
            await P.toast(bot, cid, u.id, "%s ربات‌ها را از تنظیمات تلگرام ادمین کن." % P.E("no", "⛔"))
            return True
        if tgt.id == u.id and role not in ("developer",):
            await P.toast(bot, cid, u.id, "%s خودت را نمی‌شود." % P.E("no", "⛔"))
            return True
        okt, why = _title_ok(title)
        if not okt:
            await P.toast(bot, cid, u.id, why)
            return True
        cm = (await P.admin_map(bot, cid, fresh=True)).get(tgt.id)
        if cm is not None and cm.status == "creator":
            await P.toast(bot, cid, u.id, "%s مالک گروپ است." % P.E("no", "⛔"))
            return True
        if cm is not None and cm.status == "administrator" and not _editable(cm):
            await P.toast(bot, cid, u.id, "%s %s همین حالا ادمین <b>دستی</b> است.\n%s" % (P.E("warn", "⚠️"), _who(tgt), _manual_text()))
            return True
        okp, txt = await _promote(bot, cid, tgt, u.id, level, title)
        if okp:
            await _announce(bot, cid, txt + "\n<i>توسط %s</i>" % _who(u))
        else:
            await P.toast(bot, cid, u.id, txt)
        return True
    # demote
    tgt, hint = await _target(m, rest)
    if tgt is None:
        await P.toast(bot, cid, u.id, hint or "%s روی پیام ادمین ریپلای کن و بنویس %s" % (P.E("crown", "👑"), P._c("تنزل")))
        return True
    if tgt.id == u.id:
        await P.toast(bot, cid, u.id, "%s خودت را از تنظیمات تلگرام بردار." % P.E("no", "⛔"))
        return True
    troles = await P.role_of(bot, cid, tgt.id)
    if troles == "senior" and role not in ("owner", "developer"):
        await P.toast(bot, cid, u.id, "%s ارشد را فقط مالک تنزل می‌دهد." % P.E("no", "⛔"))
        return True
    okd, txt = await _demote(bot, cid, tgt.id, u.id, tgt)
    if okd:
        await _announce(bot, cid, txt + "\n<i>توسط %s</i>" % _who(u))
    else:
        await P.toast(bot, cid, u.id, txt)
    return True


async def _announce(bot, cid, txt):
    """a short public note (gone after a minute); the log channel keeps the record"""
    try:
        await APP["notice"](bot, cid, txt, 60)
    except Exception as e:
        _log("notice: %s" % e)


# ---------------- panels ----------------
def _chip(cm):
    if cm.status == "creator":
        return "👑", "مالک"
    if getattr(cm.user, "is_bot", False):
        return "🤖", "ربات"
    if _editable(cm):
        return "🛡", "امن"
    return "⚠️", "دستی"


async def page_list(bot, cid, uid, role):
    mp = await P.admin_map(bot, cid, fresh=True)
    adm = sorted(mp.values(), key=lambda a: (a.status != "creator", getattr(a.user, "is_bot", False), not _editable(a), _name(a.user)))
    lines, rows, manual = [], [], 0
    for a in adm:
        ic, fa = _chip(a)
        if ic == "⚠️":
            manual += 1
        t = getattr(a, "custom_title", None)
        lines.append("%s %s — %s%s" % (ic, _who(a.user), fa, (" · <i>%s</i>" % _h(t)) if t else ""))
        if P.can_grant(role) and a.status == "administrator" and not getattr(a.user, "is_bot", False):
            rows.append([P.B(("🛡 " if _editable(a) else "⚠️ ") + _name(a.user), "wp:K:u:%d" % a.user.id, "success" if _editable(a) else "danger")])
    txt = "%s <b>ادمین‌های گروپ</b> (%d)\n\n%s" % (P.E("crown", "👑"), len(adm), "\n".join(lines))
    if P.can_grant(role):
        txt += "\n\n%s <b>امن</b> = ربات ادمینش کرده؛ در لحظهٔ خیانت عزل می‌شود.\n%s <b>دستی</b> = مالک از تلگرام ادمینش کرده؛ ربات نمی‌تواند عزلش کند." % (
            P.E("shield", "🛡"), P.E("warn", "⚠️"))
        if manual:
            txt += "\n<i>برای امن کردن %d ادمین دستی: از تنظیمات تلگرام ادمینی‌اش را بردار؛ ربات همان لحظه پیشنهاد می‌دهد زیر چتر خودش ادمینش کند.</i>" % manual
        txt += "\n\nادمین تازه: روی پیامش ریپلای کن و بنویس %s" % P._c("ترفیع")
    if P.can_grant(role) and _pending(cid):
        rows.append([P.B("🛡 ادمین امن کردن %d نفر" % len(_pending(cid)), "wp:K:o", "success", "shield")])
    rows.append([P.B("بستن", "wp:K:x", "danger", "close")])
    return txt, P.KB(rows[:25])


async def page_user(bot, cid, uid, target, role, note=""):
    cm = (await P.admin_map(bot, cid)).get(target)
    if cm is None or cm.status != "administrator":
        return await page_list(bot, cid, uid, role)
    ic, fa = _chip(cm)
    have = [f for k, f in RIGHT_FA if getattr(cm, k, False)]
    row = _promoted_row(cid, target)
    by = ""
    if row:
        by = "\nاز راه ربات ادمین شده · %s" % time.strftime("%Y/%m/%d", time.gmtime(int(row["ts"]) + int(APP.get("KABUL", 0) or 0)))
    txt = "%s <b>%s</b>\n%s %s%s\nحق‌های تلگرام: %s%s" % (P.E("crown", "👑"), _who(cm.user), ic, fa,
                                                            (" · لقب: <i>%s</i>" % _h(cm.custom_title)) if getattr(cm, "custom_title", None) else "",
                                                            " · ".join(have) or "—", by)
    if not _editable(cm):
        txt += "\n\n" + _manual_text()
    rows = []
    if _editable(cm):
        rows.append([P.B("تنزل", "wp:K:d:%d" % target, "danger", "user_remove"), P.B("حق‌های ربات", "wp:s:ad:%d" % target, "primary", "key")])
    rows.append([P.B("بازگشت", "wp:K:l", "primary", "back"), P.B("بستن", "wp:K:x", "danger", "close")])
    if note:
        txt += "\n\n" + note
    return txt, P.KB(rows)


async def on_callback(q):
    bot, cid, uid = q.bot, q.message.chat.id, q.from_user.id
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    role = await P.role_of(bot, cid, uid)
    if act == "x":
        await P.close(bot, cid, uid)
        return await q.answer()
    if act == "l":
        txt, kb = await page_list(bot, cid, uid, role)
        await P.show(bot, cid, uid, txt, kb, page="K:l")
        return await q.answer()
    if not P.can_grant(role):
        return await q.answer("فقط مالک و ارشد.", show_alert=True)
    target = int(parts[3]) if len(parts) > 3 and parts[3].lstrip("-").isdigit() else 0
    if act == "u" and target:
        txt, kb = await page_user(bot, cid, uid, target, role)
        await P.show(bot, cid, uid, txt, kb, page="K:u")
        return await q.answer()
    if act == "d" and target:
        cm = (await P.admin_map(bot, cid)).get(target)
        name = _name(cm.user) if cm else str(target)
        txt = "%s <b>%s</b> از ادمینی برداشته شود؟" % (P.E("warn", "⚠️"), _h(name))
        kb = P.KB([[P.B("بله، تنزل", "wp:K:dd:%d" % target, "danger", "user_remove"), P.B("نه", "wp:K:u:%d" % target, "primary", "back")]])
        await P.show(bot, cid, uid, txt, kb, page="K:d")
        return await q.answer()
    if act == "dd" and target:
        troles = await P.role_of(bot, cid, target)
        if troles == "senior" and role not in ("owner", "developer"):
            return await q.answer("ارشد را فقط مالک تنزل می‌دهد.", show_alert=True)
        okd, txt = await _demote(bot, cid, target, uid)
        if okd:
            await _announce(bot, cid, txt + "\n<i>توسط %s</i>" % _who(q.from_user))
            t2, kb = await page_list(bot, cid, uid, role)
            await P.show(bot, cid, uid, txt + "\n\n" + t2, kb, page="K:l")
            return await q.answer("انجام شد")
        await P.show(bot, cid, uid, txt, P.KB([[P.B("بازگشت", "wp:K:l", "primary", "back"), P.B("بستن", "wp:K:x", "danger", "close")]]), page="K:u")
        return await q.answer()
    if act == "ad" and target:                           # one-tap adoption after a hand-made admin was removed
        okp, txt = await _adopt(bot, cid, uid, target, q.from_user)
        t2, kb = await page_offer(bot, cid, uid, note=txt)
        await P.show(bot, cid, uid, t2, kb, page="K:a")
        return await q.answer("انجام شد" if okp else None)
    if act == "adall":
        done, notes = 0, []
        for t_id in list(_pending(cid)):
            okp, txt = await _adopt(bot, cid, uid, t_id, q.from_user)
            done += bool(okp)
            notes.append(txt if okp else txt)
        t2, kb = await page_offer(bot, cid, uid, note="\n".join(notes)[:3000])
        await P.show(bot, cid, uid, t2, kb, page="K:a")
        return await q.answer("%d نفر ادمین امن شدند" % done if done else None)
    if act == "o":
        t2, kb = await page_offer(bot, cid, uid)
        await P.show(bot, cid, uid, t2, kb, page="K:a")
        return await q.answer()
    return await q.answer()


async def _adopt(bot, cid, uid, target, by_user):
    """promote one pending person (normal level); -> (ok, line)"""
    d = _PEND.get(cid) or {}
    d.pop(target, None)
    cm = await P._member(bot, cid, target, fresh=True)
    if cm is None or cm.status in ("left", "kicked"):
        return False, "%s این شخص دیگر در گروپ نیست." % P.E("no", "⛔")
    if cm.status == "administrator":
        return False, "%s %s همین حالا ادمین است." % (P.E("ok", "✅"), _who(cm.user))
    okp, txt = await _promote(bot, cid, cm.user, uid, "normal")
    if okp:
        await _announce(bot, cid, txt + "\n<i>توسط %s</i>" % _who(by_user))
        return True, "%s %s ادمین امن شد." % (P.E("shield", "🛡"), _who(cm.user))
    return False, txt


def _pending(cid):
    d = _PEND.get(cid) or {}
    now = time.time()
    d = {k: v for k, v in d.items() if now - v[1] < PEND_TTL}
    if d:
        _PEND[cid] = d
    else:
        _PEND.pop(cid, None)
    return d


async def page_offer(bot, cid, uid, note=""):
    d = _pending(cid)
    if not d:
        txt = (note + "\n\n" if note else "") + "%s پیشنهادی نمانده است." % P.E("ok", "✅")
        return txt, P.KB([[P.B("ادمین‌ها", "wp:K:l", "primary", "crown"), P.B("بستن", "wp:K:x", "danger", "close")]])
    names = " · ".join(_who(v[0]) for v in d.values())
    txt = "%s %s دیگر ادمین %s.\n\nمی‌خواهی <b>زیر چتر ربات</b> دوباره ادمین%s کنم (سطح عادی)؟ آن وقت هر وقت خیانت %s، ربات در ثانیه عزل%s می‌کند." % (
        P.E("crown", "👑"), names, "نیست" if len(d) == 1 else "نیستند", "ش" if len(d) == 1 else "شان", "کند" if len(d) == 1 else "کنند", "ش" if len(d) == 1 else "شان")
    if note:
        txt = note + "\n\n" + txt
    if len(d) == 1:
        rows = [[P.B("🛡 ادمین امن کن", "wp:K:ad:%d" % next(iter(d)), "success", "shield")]]
    else:
        rows = [[P.B("🛡 " + _name(v[0]), "wp:K:ad:%d" % k, "success") for k, v in list(d.items())[i:i + 2]] for i in range(0, min(len(d), 10), 2)]
    if len(d) > 1:
        rows.append([P.B("🛡 همه را ادمین امن کن", "wp:K:adall", "success", "shield")])
    rows.append([P.B("نه", "wp:K:x", "danger", "close")])
    return txt, P.KB(rows)


# ---------------- member updates: adoption offer + hand-made-admin tip ----------------
async def on_member(bot, cmu):
    if cmu.chat.type not in ("group", "supergroup"):
        return
    cid = cmu.chat.id
    old, new, actor = cmu.old_chat_member, cmu.new_chat_member, cmu.from_user
    if actor is None or actor.id == APP["ME"]["id"] or getattr(new.user, "is_bot", False):
        return
    was, now = old.status == "administrator", new.status == "administrator"
    if was == now:
        return
    g = APP["group"](cid)
    if not APP["active"](g):
        return
    arole = await P.role_of(bot, cid, actor.id)
    if arole not in ("owner", "developer"):
        return                                          # an admin changing admins by hand is «ضد خیانت»'s business
    _refresh_later(bot, cid, new.user.id)
    if was and not now:
        try:
            with P._db() as c:
                c.execute("delete from wk_promoted where chat_id=? and user_id=?", (cid, new.user.id))
        except Exception:
            pass
        if new.status in ("left", "kicked"):
            return                                      # removed from the group, not just from admins
        _pending(cid)
        _PEND.setdefault(cid, {})[new.user.id] = (new.user, time.time())
        txt, kb = await page_offer(bot, cid, actor.id)
        await P.show(bot, cid, actor.id, txt, kb, page="K:a", home="K:l")
        return
    if now:
        d = _PEND.get(cid)
        if d:
            d.pop(new.user.id, None)
    if now and not was and _tip_ok(cid, new.user.id, "manual"):
        await P.toast(bot, cid, actor.id, "%s %s را <b>دستی</b> ادمین کردی؛ ربات نمی‌تواند هنگام خیانت عزلش کند.\nبرای ادمین امن: از تنظیمات تلگرام "
                      "ادمینی‌اش را بردار؛ ربات همان لحظه پیشنهاد «ادمین امن» می‌دهد." % (P.E("warn", "⚠️"), _who(new.user)))


def _refresh_later(bot, cid, uid):
    async def go():
        await asyncio.sleep(1)
        await _refresh(bot, cid, uid)
    try:
        asyncio.get_running_loop().create_task(go())
    except Exception:
        pass


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
