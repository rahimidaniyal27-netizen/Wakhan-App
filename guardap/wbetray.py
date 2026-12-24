"""wbetray — Wakhan Guard «ضد خیانت» (full): watches what admins do to the group and tells the OWNER at once, privately.

 • mass kick / ban / mute by an admin → first a warning to the owner with «عزل» / «کارش درست است»; past the hard limit the bot
   demotes the admin itself (only possible for admins the bot appointed — see wrank) and offers «رفع بن» for the victims
 • an admin promoting or demoting other admins → owner alert with one-tap undo
 • group title / photo changed by an admin → owner alert with «برگرداندن» (automatic when «قفل اطلاعات» is on)
 • the bot itself demoted or removed → owner alert at once (protection is off until he fixes it)
 • «پشتیبان گروپ» / «بازگردانی»: a daily snapshot of title, description, photo, permissions, admins and the pinned message,
   restored item by item or all at once
Telegram shows no event for deleted messages, so a mass delete cannot be seen by any bot. Installed from wpanel (rev 19)."""
BETRAY_REV = 1
import asyncio
import html
import json
import os
import re
import time
from collections import deque

APP = {}
P = None
_EV = {}             # (cid, actor) -> deque[(ts, kind, victim_id, victim_name)]
_ALLOW = {}          # (cid, actor) -> until   («کارش درست است»)
_SENT = {}           # (cid, actor, tier, kind) -> ts   one alert per burst
_S = {"task": None}
DEF = {"abm_soft": 3, "abm_hard": 6, "abm_hard15": 15, "abm_mute_soft": 6, "abm_mute_hard": 12}
WIN_SOFT, WIN_HARD, WIN_15 = 60, 180, 900
ALLOW_MIN = 30
ANON_ADMIN = 1087968824
KIND_FA = {"ban": "بن کرد", "kick": "بیرون کرد", "mute": "سکوت داد", "demote": "از ادمینی برداشت", "promote": "ادمین کرد"}
RIGHT_FA = (("can_restrict_members", "بن و سکوت"), ("can_delete_messages", "حذف پیام"), ("can_pin_messages", "سنجاق"), ("can_invite_users", "دعوت"),
            ("can_manage_video_chats", "ویس‌چت"), ("can_change_info", "تغییر اطلاعات"), ("can_promote_members", "افزودن ادمین"))
PERM_KEYS = ("can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos", "can_send_videos", "can_send_video_notes",
             "can_send_voice_notes", "can_send_polls", "can_send_other_messages", "can_add_web_page_previews", "can_change_info",
             "can_invite_users", "can_pin_messages", "can_manage_topics")
SAFE = ("can_manage_chat", "can_delete_messages", "can_pin_messages", "can_invite_users", "can_restrict_members", "can_manage_video_chats")
BK_RX = re.compile(r"^[/!]?(پشتیبان گروپ|پشتیبان گروه|بکاپ گروپ|بکاپ|پشتیبان|backup)(?:@\w+)?$", re.I)
RS_RX = re.compile(r"^[/!]?(بازگردانی|بازگردانی گروپ|بازگردانی همه|ریستور|restore)(?:@\w+)?(?:\s+(همه|all))?$", re.I)


def _h(x):
    return html.escape(str(x), quote=False)


def _log(msg):
    try:
        APP["log"].warning("betray: %s", msg)
    except Exception:
        pass


def _dir():
    d = APP.get("_dir") or os.path.dirname(os.path.abspath(APP.get("__file__", "bot.py")))
    return d


def _tables():
    with P._db() as c:
        c.executescript("""
        create table if not exists wk_abm_ev(id integer primary key, chat_id integer, actor integer, victim integer, kind text, ts integer);
        create index if not exists wk_abm_ev_i on wk_abm_ev(chat_id, actor, ts);
        create table if not exists wk_abm_case(id integer primary key, chat_id integer, actor integer, kind text, tier text, n integer,
            ts integer, victim integer default 0, state text default '', extra text default '');
        create table if not exists wk_gbackup(id integer primary key, chat_id integer, ts integer, data text, photo text);
        create index if not exists wk_gbackup_i on wk_gbackup(chat_id, ts);
        """)


def _name(u):
    if u is None:
        return "?"
    n = re.sub(r"[<>&]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:24]
    return n or ("@" + u.username if getattr(u, "username", None) else str(u.id))


def _who(u):
    if u is None:
        return "?"
    return '<a href="tg://user?id=%d">%s</a>' % (u.id, _h(_name(u)))


def _who_id(uid, name=""):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name or str(uid)))


def _gtitle(cid):
    g = APP["group"](cid)
    return re.sub(r"[<>&]", "", g.get("title") or g["s"].get("title") or str(cid))[:40]


def _n(s, k):
    try:
        if k == "abm_hard" and "abm_hard" not in s and "abm_n" in s:
            return max(3, int(s["abm_n"]))             # the old «ضد خیانت» limit, kept for groups that set it
        return int(s.get(k, DEF[k]))
    except Exception:
        return DEF[k]


# ---------------- reaching the owner ----------------
async def _creator(bot, cid):
    mp = await P.admin_map(bot, cid)
    for uid, cm in mp.items():
        if cm.status == "creator":
            return cm.user
    return None


async def alert(bot, cid, text, kb=None, mention_group=True, title="ضد خیانت", icon=("shield", "🛡")):
    """private message to the group owner; when that is impossible (he never opened the bot) a group message that mentions him"""
    head = "%s <b>%s</b> · %s\n\n" % (P.E(*icon), title, _h(_gtitle(cid)))
    owner = await _creator(bot, cid)
    dev = APP.get("OWNER")
    import wi18n
    lg = wi18n.lang_of(cid)
    if dev and (owner is None or dev != owner.id):      # the bot's maker gets a copy, as the old «ضد خیانت» did
        await _dm(bot, dev, head + text, kb, "fa")
    if owner is not None and await _dm(bot, owner.id, head + text, kb, lg):
        return "dm"
    if not mention_group:
        return None
    call = ("%s مالک گروپ! " % _who(owner)) if owner is not None else ""
    ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=call + head + text, parse_mode="HTML", reply_markup=kb,
                          link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=P._plain_text(call + head + text), parse_mode="HTML",
                              reply_markup=P._plain_kb(kb) if kb else None, link_preview_options={"is_disabled": True})
    return "group" if ok else None


async def _dm(bot, uid, text, kb, lang=None):
    ok, res = await P.api(bot, "sendMessage", _lang=lang, chat_id=uid, text=text, parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, "sendMessage", _lang=lang, chat_id=uid, text=P._plain_text(text), parse_mode="HTML",
                              reply_markup=P._plain_kb(kb) if kb else None, link_preview_options={"is_disabled": True})
    return bool(ok)


def _logit(cid, uid, kind, detail=""):
    try:
        APP["logit"](cid, uid, kind, str(detail)[:120])
    except Exception:
        pass


# ---------------- cases (for the buttons) ----------------
def _case(cid, actor, kind, tier, n, victim=0, extra=""):
    with P._db() as c:
        cur = c.execute("insert into wk_abm_case(chat_id, actor, kind, tier, n, ts, victim, extra) values(?,?,?,?,?,?,?,?)",
                        (cid, actor, kind, tier, n, int(time.time()), victim, extra))
        return cur.lastrowid


def _case_get(cid_):
    with P._db() as c:
        return c.execute("select * from wk_abm_case where id=?", (cid_,)).fetchone()


def _case_state(cid_, act, note=""):
    """remember that this button was used (each button of a case works once)"""
    with P._db() as c:
        row = c.execute("select state from wk_abm_case where id=?", (cid_,)).fetchone()
        st = json.loads(row["state"]) if row and row["state"] else {}
        st[act] = note or "✓"
        c.execute("update wk_abm_case set state=? where id=?", (json.dumps(st, ensure_ascii=False), cid_))


def _case_done(case, act):
    try:
        return act in (json.loads(case["state"]) if case["state"] else {})
    except Exception:
        return False


def _events(cid, actor, since, kinds):
    with P._db() as c:
        q = "select victim, kind, ts from wk_abm_ev where chat_id=? and actor=? and ts>=? and kind in (%s) order by ts" % ",".join("?" * len(kinds))
        return c.execute(q, (cid, actor, since, *kinds)).fetchall()


# ---------------- member updates ----------------
def _kind(old, new, actor_id):
    o, n = old.status, new.status
    uid = new.user.id
    was_admin, now_admin = o == "administrator", n == "administrator"
    if was_admin and not now_admin and n in ("member", "restricted"):
        return "demote"
    if now_admin and not was_admin:
        return "promote"
    if n == "kicked" and o != "kicked":
        return "ban"
    if n == "left" and o in ("member", "restricted", "administrator") and actor_id != uid:
        return "kick"
    if n == "restricted" and getattr(new, "is_member", True) and not getattr(new, "can_send_messages", True):
        if o != "restricted" or getattr(old, "can_send_messages", True):
            return "mute"
    return None


async def on_member(bot, cmu):
    if cmu.chat.type not in ("group", "supergroup"):
        return
    cid = cmu.chat.id
    actor, old, new = cmu.from_user, cmu.old_chat_member, cmu.new_chat_member
    if actor is None or actor.id == APP["ME"]["id"]:
        return
    g = APP["group"](cid)
    if not APP["active"](g):
        return
    kind = _kind(old, new, actor.id)
    if kind is None or new.user.id == actor.id:
        return
    arole = await P.role_of(bot, cid, actor.id)
    if arole in ("owner", "developer", "assistant"):
        if kind in ("promote", "demote") and new.user.id != APP["ME"]["id"]:
            pass                                        # wrank handles the owner's own admin changes
        return
    if arole is None and actor.id != ANON_ADMIN:
        return                                          # a member cannot do these; stale cache at worst
    victim = new.user
    _record(cid, actor, kind, victim)
    if kind in ("promote", "demote"):
        await _admin_change(bot, cid, actor, victim, kind, new)
        return
    await _evaluate(bot, cid, actor, kind, g)


def _record(cid, actor, kind, victim):
    now = int(time.time())
    try:
        with P._db() as c:
            c.execute("insert into wk_abm_ev(chat_id, actor, victim, kind, ts) values(?,?,?,?,?)", (cid, actor.id, victim.id, kind, now))
            c.execute("delete from wk_abm_ev where ts<?", (now - 86400,))
    except Exception as e:
        _log("ev: %s" % e)
    dq = _EV.setdefault((cid, actor.id), deque(maxlen=200))
    dq.append((now, kind, victim.id, _name(victim)))


async def note_cmd(m, cmd):
    """a «بن» / «اخراج» / «سکوت» typed by an admin: the bot does the action, so the member update names the bot — count it here"""
    try:
        kind = {"ban": "ban", "kick": "kick", "mute": "mute"}.get(cmd)
        r = m.reply_to_message
        if kind is None or r is None or r.from_user is None or r.from_user.is_bot or m.from_user is None:
            return
        cid, bot = m.chat.id, m.bot
        g = APP["group"](cid)
        if not APP["active"](g):
            return
        arole = await P.role_of(bot, cid, m.from_user.id)
        if arole in (None, "owner", "developer", "assistant"):
            return
        _record(cid, m.from_user, kind, r.from_user)
        await _evaluate(bot, cid, m.from_user, kind, g)
    except Exception as e:
        _log("note_cmd: %s" % e)


async def _evaluate(bot, cid, actor, kind, g):
    now = int(time.time())
    dq = _EV.get((cid, actor.id)) or ()
    if time.time() < _ALLOW.get((cid, actor.id), 0):
        return
    s = g["s"]
    fam = "mute" if kind == "mute" else "kick"
    kinds = ("mute",) if fam == "mute" else ("ban", "kick")
    soft = _n(s, "abm_mute_soft" if fam == "mute" else "abm_soft")
    hard = _n(s, "abm_mute_hard" if fam == "mute" else "abm_hard")
    n60 = sum(1 for t, k, _, _ in dq if k in kinds and now - t <= WIN_SOFT)
    n180 = sum(1 for t, k, _, _ in dq if k in kinds and now - t <= WIN_HARD)
    n900 = sum(1 for t, k, _, _ in dq if k in kinds and now - t <= WIN_15)
    if n180 >= hard or n900 >= _n(s, "abm_hard15"):
        if time.time() - _SENT.get((cid, actor.id, "hard", fam), 0) < WIN_HARD:
            return
        _SENT[(cid, actor.id, "hard", fam)] = time.time()
        await _hard(bot, cid, actor, fam, max(n180, n900), s)
        return
    if n60 >= soft:
        if time.time() - _SENT.get((cid, actor.id, "soft", fam), 0) < WIN_HARD:
            return
        _SENT[(cid, actor.id, "soft", fam)] = time.time()
        await _soft(bot, cid, actor, fam, n60)


def _victims_text(cid, actor, since, kinds, limit=8):
    dq = _EV.get((cid, actor)) or ()
    names = [nm for t, k, v, nm in dq if k in kinds and t >= since]
    out = " · ".join(_h(x) for x in names[-limit:])
    if len(names) > limit:
        out += " و %d نفر دیگر" % (len(names) - limit)
    return out


async def _soft(bot, cid, actor, fam, n):
    kinds = ("mute",) if fam == "mute" else ("ban", "kick")
    since = int(time.time()) - WIN_SOFT
    cm = (await P.admin_map(bot, cid)).get(actor.id)
    editable = cm is not None and getattr(cm, "can_be_edited", False)
    case = _case(cid, actor.id, fam, "soft", n)
    verb = "سکوت داد" if fam == "mute" else "بیرون کرد"
    txt = "%s %s در 1 دقیقه <b>%d نفر</b> را %s:\n%s\n\nکارش درست است یا خیانت؟" % (P.E("warn", "⚠️"), _who(actor), n, verb, _victims_text(cid, actor.id, since, kinds))
    rows = []
    if editable:
        rows.append([P.B("⛔ عزلش کن", "wp:X:dm:%d" % case, "danger", "user_remove"), P.B("✅ کارش درست است", "wp:X:ok:%d" % case, "success", "ok")])
    else:
        txt += "\n\n%s این ادمین را خودت دستی ادمین کرده‌ای؛ ربات نمی‌تواند عزلش کند. اگر خیانت است، همین حالا از تنظیمات تلگرام عزلش کن." % P.E("no", "⛔")
        rows.append([P.B("✅ کارش درست است", "wp:X:ok:%d" % case, "success", "ok")])
    rows.append([P.B("↩️ برگرداندن %s" % ("سکوت‌ها" if fam == "mute" else "بن‌ها"), "wp:X:un:%d" % case, "primary", "undo")])
    await alert(bot, cid, txt, P.KB(rows))
    _logit(cid, actor.id, "abm:soft", "%s:%d" % (fam, n))


async def _hard(bot, cid, actor, fam, n, s):
    kinds = ("mute",) if fam == "mute" else ("ban", "kick")
    since = int(time.time()) - WIN_15
    cm = (await P.admin_map(bot, cid, fresh=True)).get(actor.id)
    editable = cm is not None and getattr(cm, "can_be_edited", False)
    verb = "سکوت داد" if fam == "mute" else "بیرون کرد"
    demoted = False
    if editable and int(s.get("abm", 1)):
        import wrank
        okd, _t = await wrank._demote(bot, cid, actor.id, APP["ME"]["id"], actor)
        demoted = bool(okd)
    case = _case(cid, actor.id, fam, "hard", n, extra="demoted" if demoted else "")
    txt = "%s %s در چند دقیقه <b>%d نفر</b> را %s:\n%s\n\n" % (P.E("alert", "🚨"), _who(actor), n, verb, _victims_text(cid, actor.id, since, kinds))
    rows = []
    if demoted:
        txt += "%s ربات <b>همان لحظه عزلش کرد</b>." % P.E("shield", "🛡")
        rows.append([P.B("↩️ ادمینی‌اش را برگردان", "wp:X:rp:%d" % case, "primary", "undo")])
    elif editable:
        txt += "«ضد خیانت» خاموش است؛ عزل نشد."
        rows.append([P.B("⛔ عزلش کن", "wp:X:dm:%d" % case, "danger", "user_remove")])
    else:
        txt += "%s این ادمین را خودت دستی ادمین کرده‌ای؛ ربات نمی‌تواند عزلش کند. <b>همین حالا</b> از تنظیمات تلگرام عزلش کن." % P.E("no", "⛔")
    rows.append([P.B("↩️ برگرداندن %s (%d نفر)" % ("سکوت‌ها" if fam == "mute" else "بن‌ها", n), "wp:X:un:%d" % case, "primary", "undo")])
    rows.append([P.B("✅ کارش درست بود", "wp:X:ok:%d" % case, "success", "ok")])
    await alert(bot, cid, txt, P.KB(rows))
    pub = "%s <b>ضد خیانت</b>: %s در چند دقیقه %d نفر را %s%s" % (P.E("shield", "🛡"), _who(actor), n, verb, "؛ ربات عزلش کرد." if demoted else ". مالک خبر شد.")
    ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=pub, parse_mode="HTML", disable_notification=True)
    if not ok and P._emoji_err(res):
        await P.api(bot, "sendMessage", chat_id=cid, text=P._plain_text(pub), parse_mode="HTML", disable_notification=True)
    _logit(cid, actor.id, "abm", "%s:%d%s" % (fam, n, ":demoted" if demoted else ""))


async def _admin_change(bot, cid, actor, target, kind, new_cm):
    editable = getattr(new_cm, "can_be_edited", False) if kind == "promote" else False
    if kind == "promote":
        case = _case(cid, actor.id, "promote", "info", 1, victim=target.id)
        txt = "%s %s، %s را <b>ادمین کرد</b> — بدون تو." % (P.E("crown", "👑"), _who(actor), _who(target))
        rows = []
        if editable:
            rows.append([P.B("⛔ عزل ادمین تازه", "wp:X:dv:%d" % case, "danger", "user_remove")])
        else:
            txt += "\n%s ادمین تازه <b>دستی</b> است؛ ربات نمی‌تواند عزلش کند. اگر نباید ادمین باشد، از تنظیمات تلگرام عزلش کن." % P.E("no", "⛔")
        rows.append([P.B("✅ باشد", "wp:X:ok:%d" % case, "success", "ok")])
    else:
        case = _case(cid, actor.id, "demote", "info", 1, victim=target.id)
        txt = "%s %s، %s را <b>از ادمینی برداشت</b>." % (P.E("crown", "👑"), _who(actor), _who(target))
        rows = [[P.B("↩️ ادمینی‌اش را برگردان", "wp:X:rv:%d" % case, "primary", "undo"), P.B("✅ باشد", "wp:X:ok:%d" % case, "success", "ok")]]
    await alert(bot, cid, txt, P.KB(rows))
    _logit(cid, actor.id, "abm:" + kind, str(target.id))


# ---------------- the bot itself ----------------
async def on_my_member(bot, mcm):
    if mcm.chat.type not in ("group", "supergroup"):
        return
    cid = mcm.chat.id
    old, new, actor = mcm.old_chat_member, mcm.new_chat_member, mcm.from_user
    if old.status != "administrator":
        return
    g = APP["group"](cid)
    if not APP["active"](g):
        return
    who = _who(actor) if actor is not None else "یک ادمین"
    if new.status in ("left", "kicked"):
        txt = "%s %s واخان را <b>از گروپ بیرون کرد</b>. محافظت گروپ خاموش شد؛ ربات را دوباره اضافه و ادمین کن." % (P.E("alert", "🚨"), who)
    elif new.status != "administrator":
        txt = "%s %s واخان را <b>از ادمینی برداشت</b>. محافظت گروپ خاموش شد؛ از لیست ادمین‌ها دوباره ادمینش کن." % (P.E("alert", "🚨"), who)
    else:
        lost = [fa for k, fa in RIGHT_FA if getattr(old, k, False) and not getattr(new, k, False)]
        if not lost:
            return
        txt = "%s %s این حق‌ها را از واخان گرفت: <b>%s</b>. بدون آن‌ها بخشی از محافظت کار نمی‌کند." % (P.E("warn", "⚠️"), who, " · ".join(lost))
    if actor is not None:
        arole = await P.role_of(bot, cid, actor.id)
        if arole in ("owner", "developer"):
            return                                      # the owner knows what he did
    await alert(bot, cid, txt, None, mention_group=new.status == "administrator")
    _logit(cid, actor.id if actor else 0, "abm:bot", new.status)


# ---------------- service messages: title / photo ----------------
async def on_message(m):
    """title / photo changes and pins (service messages). Returns nothing; never consumes."""
    if m.chat.type not in ("group", "supergroup") or m.from_user is None:
        return
    cid, bot, u = m.chat.id, m.bot, m.from_user
    what = None
    if m.new_chat_title:
        what = "title"
    elif m.new_chat_photo:
        what = "photo"
    elif getattr(m, "delete_chat_photo", False):
        what = "photo"
    if what is None:
        return
    g = APP["group"](cid)
    if not APP["active"](g):
        return
    role = await P.role_of(bot, cid, u.id)
    bk = _last_backup(cid)
    if u.id == APP["ME"]["id"]:
        return
    if role in ("owner", "developer"):
        if bk is not None:                              # the backup follows the owner's own changes
            try:
                data = json.loads(bk["data"])
                if what == "title":
                    data["title"] = m.new_chat_title
                    with P._db() as c:
                        c.execute("update wk_gbackup set data=? where id=?", (json.dumps(data, ensure_ascii=False), bk["id"]))
                else:
                    asyncio.get_running_loop().create_task(snapshot(bot, cid, quiet=True))
            except Exception as e:
                _log("follow owner: %s" % e)
        return
    old_title = None
    try:
        old_title = json.loads(bk["data"]).get("title") if bk is not None else None
    except Exception:
        pass
    case = _case(cid, u.id, "info:" + what, "info", 1, extra=m.new_chat_title or "")
    if what == "title":
        txt = "%s %s <b>نام گروپ</b> را عوض کرد: «%s»%s" % (P.E("edit", "✏️"), _who(u), _h(m.new_chat_title or ""), (" (قبلاً «%s»)" % _h(old_title)) if old_title else "")
    else:
        txt = "%s %s <b>عکس گروپ</b> را %s." % (P.E("photo", "🖼"), _who(u), "برداشت" if getattr(m, "delete_chat_photo", False) else "عوض کرد")
    rows = []
    auto = int(g["s"].get("lock_info", 0)) and bk is not None
    if auto:
        okr, note = await _restore_item(bot, cid, bk, what)
        txt += "\n%s" % (("%s ربات همان لحظه برگرداند." % P.E("shield", "🛡")) if okr else ("برگرداندن خودکار نشد: %s" % note))
    elif bk is not None:
        rows.append([P.B("↩️ برگرداندن", "wp:X:ri:%d" % case, "primary", "undo")])
    else:
        txt += "\n<i>پشتیبانی از گروپ نیست؛ برای برگرداندن خودکار، یک بار در گروپ بنویس «پشتیبان گروپ».</i>"
    rows.append([P.B("✅ باشد", "wp:X:ok:%d" % case, "success", "ok")])
    await alert(bot, cid, txt, P.KB(rows))
    _logit(cid, u.id, "abm:info", what)


# ---------------- backup / restore ----------------
def _last_backup(cid):
    try:
        with P._db() as c:
            return c.execute("select * from wk_gbackup where chat_id=? order by ts desc limit 1", (cid,)).fetchone()
    except Exception:
        return None


def _perms_dict(perms):
    return {k: bool(getattr(perms, k, False)) for k in PERM_KEYS} if perms is not None else {}


async def snapshot(bot, cid, quiet=False):
    """-> (data dict, photo path or '') ; stored"""
    chat = await bot.get_chat(cid)
    mp = await P.admin_map(bot, cid, fresh=True)
    admins = []
    for uid, cm in mp.items():
        if getattr(cm.user, "is_bot", False):
            continue
        admins.append({"id": uid, "name": _name(cm.user), "status": cm.status, "title": getattr(cm, "custom_title", None) or "",
                       "editable": bool(getattr(cm, "can_be_edited", False)),
                       "rights": {k: bool(getattr(cm, k, False)) for k in ("can_delete_messages", "can_restrict_members", "can_pin_messages",
                                                                             "can_invite_users", "can_manage_video_chats", "can_change_info",
                                                                             "can_promote_members", "can_manage_topics")}})
    pinned = getattr(chat, "pinned_message", None)
    data = {"title": chat.title or "", "description": getattr(chat, "description", "") or "", "perms": _perms_dict(getattr(chat, "permissions", None)),
            "admins": admins, "pinned": getattr(pinned, "message_id", 0) if pinned else 0,
            "pinned_text": ((getattr(pinned, "text", None) or getattr(pinned, "caption", None) or "")[:60]) if pinned else "",
            "slow": getattr(chat, "slow_mode_delay", 0) or 0, "photo_uid": "", "ts": int(time.time())}
    photo = ""
    ph = getattr(chat, "photo", None)
    if ph is not None:
        data["photo_uid"] = getattr(ph, "big_file_unique_id", "") or ""
        try:
            d = os.path.join(_dir(), "data", "gbk")
            os.makedirs(d, exist_ok=True)
            photo = os.path.join(d, "%d.jpg" % cid)
            f = await bot.get_file(ph.big_file_id)
            try:
                await bot.download_file(f.file_path, photo)
            except Exception:
                import shutil
                if f.file_path and os.path.isabs(f.file_path) and os.path.isfile(f.file_path):
                    shutil.copy(f.file_path, photo)            # local Bot API server: the file is already on this machine
                else:
                    raise
        except Exception as e:
            _log("photo backup %s: %s" % (cid, e))
            photo = ""
    with P._db() as c:
        c.execute("insert into wk_gbackup(chat_id, ts, data, photo) values(?,?,?,?)", (cid, int(time.time()), json.dumps(data, ensure_ascii=False), photo))
        old = c.execute("select id from wk_gbackup where chat_id=? order by ts desc limit -1 offset 3", (cid,)).fetchall()
        for r in old:
            c.execute("delete from wk_gbackup where id=?", (r["id"],))
    return data, photo


async def _diff(bot, cid, bk):
    data = json.loads(bk["data"])
    chat = await bot.get_chat(cid)
    mp = await P.admin_map(bot, cid, fresh=True)
    out = []
    if (chat.title or "") != data.get("title", ""):
        out.append(("title", "نام: «%s» ← «%s»" % (_h(chat.title or ""), _h(data.get("title", "")))))
    if (getattr(chat, "description", "") or "") != data.get("description", ""):
        out.append(("desc", "توضیح گروپ عوض شده"))
    ph = getattr(chat, "photo", None)
    cur_uid = getattr(ph, "big_file_unique_id", "") if ph is not None else ""
    if cur_uid != data.get("photo_uid", "") and (bk["photo"] or not data.get("photo_uid")):
        out.append(("photo", "عکس گروپ عوض شده"))
    if _perms_dict(getattr(chat, "permissions", None)) != data.get("perms", {}) and data.get("perms"):
        out.append(("perms", "اجازه‌های اعضا عوض شده"))
    now_ids = {uid for uid, cm in mp.items() if not getattr(cm.user, "is_bot", False) and cm.status == "administrator"}
    bk_ids = {a["id"] for a in data.get("admins", []) if a["status"] == "administrator"}
    missing = [a for a in data.get("admins", []) if a["status"] == "administrator" and a["id"] not in now_ids]
    extra = [mp[u] for u in now_ids - bk_ids]
    if missing or extra:
        parts = []
        if missing:
            parts.append("%d ادمین کم شده (%s)" % (len(missing), " · ".join(_h(a["name"]) for a in missing[:6])))
        if extra:
            parts.append("%d ادمین اضافه شده (%s)" % (len(extra), " · ".join(_h(_name(cm.user)) for cm in extra[:6])))
        out.append(("admins", "؛ ".join(parts)))
    pinned = getattr(chat, "pinned_message", None)
    if data.get("pinned") and (getattr(pinned, "message_id", 0) if pinned else 0) != data["pinned"]:
        out.append(("pin", "پیام سنجاق‌شده عوض شده"))
    return out, data, missing, extra


async def _restore_item(bot, cid, bk, what):
    """-> (ok, note)"""
    data = json.loads(bk["data"])
    try:
        if what == "title":
            ok, res = await P.api(bot, "setChatTitle", chat_id=cid, title=data.get("title") or " ")
        elif what == "desc":
            ok, res = await P.api(bot, "setChatDescription", chat_id=cid, description=data.get("description", ""))
        elif what == "photo":
            if not bk["photo"] or not os.path.isfile(bk["photo"]):
                if data.get("photo_uid"):
                    return False, "فایل عکس پشتیبان نیست"
                ok, res = await P.api(bot, "deleteChatPhoto", chat_id=cid)
            else:
                from aiogram.types import FSInputFile
                await bot.set_chat_photo(cid, FSInputFile(bk["photo"]))
                ok, res = True, True
        elif what == "perms":
            from aiogram.types import ChatPermissions
            await bot.set_chat_permissions(cid, ChatPermissions(**{k: v for k, v in data.get("perms", {}).items()}), use_independent_chat_permissions=True)
            ok, res = True, True
        elif what == "pin":
            ok, res = await P.api(bot, "pinChatMessage", chat_id=cid, message_id=data.get("pinned"), disable_notification=True)
        elif what == "admins":
            return await _restore_admins(bot, cid, data)
        else:
            return False, "?"
        if ok or "not modified" in str(res).lower():
            return True, ""
        return False, _h(str(res)[:80])
    except Exception as e:
        return False, _h(str(e)[:80])


async def _restore_admins(bot, cid, data):
    import wrank
    mp = await P.admin_map(bot, cid, fresh=True)
    me, why = await wrank._bot_ok(bot, cid)
    if me is None:
        return False, P._plain_text(why)
    now_ids = {uid for uid, cm in mp.items() if cm.status == "administrator"}
    back, gone, stuck = 0, 0, []
    for a in data.get("admins", []):
        if a["status"] != "administrator" or a["id"] in now_ids:
            continue
        level = "normal" if a["rights"].get("can_restrict_members") else "light"
        rights = wrank._rights_for(me, level)
        ok, res = await P.api(bot, "promoteChatMember", chat_id=cid, user_id=a["id"], **rights)
        if ok:
            back += 1
            if a.get("title"):
                await P.api(bot, "setChatAdministratorCustomTitle", chat_id=cid, user_id=a["id"], custom_title=a["title"][:16])
            try:
                with P._db() as c:
                    c.execute("insert into wk_promoted(chat_id,user_id,actor,level,title,ts) values(?,?,?,?,?,?) on conflict(chat_id,user_id) do update set "
                              "actor=excluded.actor, level=excluded.level, title=excluded.title, ts=excluded.ts", (cid, a["id"], APP["ME"]["id"], level, a.get("title", ""), int(time.time())))
            except Exception:
                pass
        else:
            stuck.append(a["name"])
    bk_ids = {a["id"] for a in data.get("admins", []) if a["status"] == "administrator"}
    manual = []
    for uid in now_ids - bk_ids:
        cm = mp[uid]
        if getattr(cm.user, "is_bot", False):
            continue
        if getattr(cm, "can_be_edited", False):
            ok, res = await P.api(bot, "promoteChatMember", chat_id=cid, user_id=uid, **{k: False for k in wrank.ALL_RIGHTS})
            gone += bool(ok)
        else:
            manual.append(_name(cm.user))
    await wrank._refresh(bot, cid, 0)
    note = "%d ادمین برگشت · %d ادمین اضافی عزل شد" % (back, gone)
    if stuck:
        note += " · برنگشت: %s" % _h(" · ".join(stuck[:5]))
    if manual:
        note += " · دستی (خودت عزل کن): %s" % _h(" · ".join(manual[:5]))
    return True, note


async def page_restore(bot, cid, uid, note=""):
    bk = _last_backup(cid)
    if bk is None:
        txt = "%s پشتیبانی از این گروپ نیست. بنویس %s تا همین حالا گرفته شود؛ از آن به بعد هر روز خودکار تازه می‌شود." % (P.E("warn", "⚠️"), P._c("پشتیبان گروپ"))
        return txt, P.KB([[P.B("پشتیبان بگیر", "wp:X:bk", "success", "save"), P.B("بستن", "wp:X:x", "danger", "close")]])
    err = ""
    try:
        diff, data, missing, extra = await _diff(bot, cid, bk)
    except Exception as e:
        _log("diff: %s" % e)
        diff, data, err = [], json.loads(bk["data"]), _h(str(e)[:60])
    when = time.strftime("%Y/%m/%d %H:%M", time.gmtime(int(bk["ts"]) + int(APP.get("KABUL", 16200) or 0)))
    txt = "%s <b>بازگردانی گروپ</b>\nپشتیبان: %s (وقت کابل) · %d ادمین · %s" % (P.E("undo", "↩️"), when, len([a for a in data.get("admins", []) if a["status"] == "administrator"]),
                                                                               "با عکس" if bk["photo"] else "بی عکس")
    rows = []
    if err:
        txt += "\n\n%s مقایسه با وضع فعلی نشد: <code>%s</code>" % (P.E("no", "❌"), err)
    elif not diff:
        txt += "\n\n%s همه چیز با پشتیبان یکی است؛ چیزی برای برگرداندن نیست." % P.E("ok", "✅")
    else:
        txt += "\n\n<b>فرق‌ها:</b>\n" + "\n".join("• " + d for _, d in diff)
        FA = {"title": "نام", "desc": "توضیح", "photo": "عکس", "perms": "اجازه‌ها", "admins": "ادمین‌ها", "pin": "سنجاق"}
        keys = [k for k, _ in diff]
        rows += [[P.B("↩️ " + FA[k], "wp:X:r:%s" % k, "primary") for k in keys[i:i + 2]] for i in range(0, len(keys), 2)]
        if len(keys) > 1:
            rows.append([P.B("↩️ برگرداندن همه", "wp:X:r:all", "danger", "undo")])
    if note:
        txt += "\n\n" + note
    rows.append([P.B("پشتیبان تازه بگیر", "wp:X:bk", "success", "save"), P.B("بستن", "wp:X:x", "danger", "close")])
    return txt, P.KB(rows)


# ---------------- text commands ----------------
def matches(tx):
    return bool(BK_RX.match(tx) or RS_RX.match(tx))


async def handle_text(m, tx):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    if BK_RX.match(tx):
        await APP["_del"](bot, cid, m.message_id)
        if not P.can_grant(role):
            await P.toast(bot, cid, u.id, "%s پشتیبان‌گیری فقط برای مالک و ارشد است." % P.E("no", "⛔"))
            return True
        try:
            data, photo = await snapshot(bot, cid)
        except Exception as e:
            _log("snapshot: %s" % e)
            await P.toast(bot, cid, u.id, "%s پشتیبان گرفته نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(e)[:80])))
            return True
        await P.toast(bot, cid, u.id, "%s پشتیبان گرفته شد: نام، توضیح، %sاجازه‌ها، %d ادمین%s. هر روز خودکار تازه می‌شود؛ برگرداندن با %s." % (
            P.E("ok", "✅"), "عکس، " if photo else "", len([a for a in data["admins"] if a["status"] == "administrator"]),
            "، پیام سنجاق‌شده" if data.get("pinned") else "", P._c("بازگردانی")))
        _logit(cid, u.id, "cmd:backup", "")
        return True
    mt = RS_RX.match(tx)
    if mt:
        await APP["_del"](bot, cid, m.message_id)
        if role not in ("owner", "developer"):
            await P.toast(bot, cid, u.id, "%s بازگردانی فقط برای <b>مالک گروپ</b> است." % P.E("no", "⛔"))
            return True
        if mt.group(2):
            bk = _last_backup(cid)
            if bk is None:
                txt, kb = await page_restore(bot, cid, u.id)
            else:
                note = await _restore_all(bot, cid, bk)
                txt, kb = await page_restore(bot, cid, u.id, note)
        else:
            txt, kb = await page_restore(bot, cid, u.id)
        await P.show(bot, cid, u.id, txt, kb, page="X:r", home="X:r")
        return True
    return False


async def _restore_all(bot, cid, bk):
    try:
        diff, data, missing, extra = await _diff(bot, cid, bk)
    except Exception as e:
        return "%s مقایسه نشد: %s" % (P.E("no", "❌"), _h(str(e)[:60]))
    FA = {"title": "نام", "desc": "توضیح", "photo": "عکس", "perms": "اجازه‌ها", "admins": "ادمین‌ها", "pin": "سنجاق"}
    lines = []
    for k, _ in diff:
        ok, note = await _restore_item(bot, cid, bk, k)
        lines.append("%s %s%s" % ("✅" if ok else "❌", FA[k], (": " + note) if note else ""))
    _logit(cid, 0, "cmd:restore", ",".join(k for k, _ in diff))
    return "\n".join(lines) if lines else "%s چیزی برای برگرداندن نبود." % P.E("ok", "✅")


# ---------------- callbacks ----------------
async def _edit(q, text, kb=None, lang=None):
    ok, res = await P.api(q.bot, "editMessageText", _lang=lang, chat_id=q.message.chat.id, message_id=q.message.message_id, text=text, parse_mode="HTML",
                          reply_markup=kb, link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        await P.api(q.bot, "editMessageText", _lang=lang, chat_id=q.message.chat.id, message_id=q.message.message_id, text=P._plain_text(text), parse_mode="HTML",
                    reply_markup=P._plain_kb(kb) if kb else None, link_preview_options={"is_disabled": True})


async def on_callback(q):
    bot, uid = q.bot, q.from_user.id
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    in_group = q.message.chat.type in ("group", "supergroup")
    if act == "x":
        await P.close(bot, q.message.chat.id, uid)
        return await q.answer()
    if act in ("r", "bk") and in_group:
        cid = q.message.chat.id
        role = await P.role_of(bot, cid, uid)
        if act == "bk":
            if not P.can_grant(role):
                return await q.answer("فقط مالک و ارشد.", show_alert=True)
            try:
                await snapshot(bot, cid)
                note = "%s پشتیبان تازه گرفته شد." % P.E("ok", "✅")
            except Exception as e:
                note = "%s پشتیبان گرفته نشد: %s" % (P.E("no", "❌"), _h(str(e)[:60]))
            txt, kb = await page_restore(bot, cid, uid, note)
            await P.show(bot, cid, uid, txt, kb, page="X:r")
            return await q.answer()
        if role not in ("owner", "developer"):
            return await q.answer("فقط مالک گروپ.", show_alert=True)
        what = parts[3] if len(parts) > 3 else ""
        bk = _last_backup(cid)
        if bk is None:
            return await q.answer("پشتیبانی نیست.", show_alert=True)
        if what == "all":
            note = await _restore_all(bot, cid, bk)
        else:
            ok, n = await _restore_item(bot, cid, bk, what)
            note = "%s %s" % ("✅ برگشت" if ok else "❌ نشد", n)
            _logit(cid, uid, "cmd:restore", what)
        txt, kb = await page_restore(bot, cid, uid, note)
        await P.show(bot, cid, uid, txt, kb, page="X:r")
        return await q.answer()
    # case buttons (owner's private chat, or the group fallback)
    case = _case_get(int(parts[3])) if len(parts) > 3 and parts[3].isdigit() else None
    if case is None:
        return await q.answer("این مورد کهنه است.", show_alert=True)
    cid, actor = case["chat_id"], case["actor"]
    import wi18n
    lg = wi18n.lang_of(cid)
    role = await P.role_of(bot, cid, uid)
    if role not in ("owner", "developer"):
        return await q.answer("فقط مالک گروپ.", show_alert=True)
    if _case_done(case, act):
        return await q.answer("این دکمه قبلاً زده شده.", show_alert=True)
    import wrank
    base = P._plain_text(q.message.html_text if hasattr(q.message, "html_text") else (q.message.text or ""))
    base = _h(base)
    if act == "ok":
        _ALLOW[(cid, actor)] = time.time() + ALLOW_MIN * 60
        _case_state(case["id"], "ok")
        await _edit(q, base + "\n\n%s قبول شد؛ تا %d دقیقه کارهای این ادمین شمرده نمی‌شود." % (P.E("ok", "✅"), ALLOW_MIN), lang=lg)
        return await q.answer("باشد")
    if act == "dm":
        okd, txt = await wrank._demote(bot, cid, actor, uid)
        if okd:
            _case_state(case["id"], "dm")
        await _edit(q, base + "\n\n" + txt, lang=lg)
        return await q.answer("انجام شد" if okd else None)
    if act == "rp":
        cm = await P._member(bot, cid, actor, fresh=True)
        if cm is None or cm.status in ("left", "kicked"):
            return await q.answer("دیگر در گروپ نیست.", show_alert=True)
        okp, txt = await wrank._promote(bot, cid, cm.user, uid, "normal")
        if okp:
            _case_state(case["id"], "rp")
            _ALLOW[(cid, actor)] = time.time() + ALLOW_MIN * 60
        await _edit(q, base + "\n\n" + txt, lang=lg)
        return await q.answer("انجام شد" if okp else None)
    if act == "un":
        kinds = ("mute",) if case["kind"] == "mute" else ("ban", "kick")
        rows = _events(cid, actor, int(case["ts"]) - WIN_15, kinds)
        done, seen = 0, set()
        for r in rows:
            v = r["victim"]
            if v in seen:
                continue
            seen.add(v)
            try:
                if r["kind"] == "mute":
                    await APP["unrestrict"](bot, cid, v)
                else:
                    await bot.unban_chat_member(cid, v, only_if_banned=True)
                done += 1
            except Exception as e:
                _log("undo %s: %s" % (v, e))
        _case_state(case["id"], "un", str(done))
        what = "رفع سکوت" if case["kind"] == "mute" else "رفع بن"
        note = "%s %s %d نفر انجام شد." % (P.E("ok", "✅"), what, done)
        if case["kind"] != "mute":
            note += "\n<i>کسی که بیرون شده خودش باید دوباره با لینک وارد شود؛ ربات نمی‌تواند کسی را اضافه کند.</i>"
        await _edit(q, base + "\n\n" + note, lang=lg)
        _logit(cid, uid, "abm:undo", "%s:%d" % (case["kind"], done))
        return await q.answer("انجام شد")
    if act == "dv":                                      # demote the admin that a traitor appointed
        okd, txt = await wrank._demote(bot, cid, case["victim"], uid)
        if okd:
            _case_state(case["id"], "dv")
        await _edit(q, base + "\n\n" + txt, lang=lg)
        return await q.answer("انجام شد" if okd else None)
    if act == "rv":                                      # re-promote the admin a traitor demoted
        cm = await P._member(bot, cid, case["victim"], fresh=True)
        if cm is None or cm.status in ("left", "kicked"):
            return await q.answer("دیگر در گروپ نیست.", show_alert=True)
        row = wrank._promoted_row(cid, case["victim"])
        okp, txt = await wrank._promote(bot, cid, cm.user, uid, (row["level"] if row else "normal"), (row["title"] if row else "") or "")
        if okp:
            _case_state(case["id"], "rv")
        await _edit(q, base + "\n\n" + txt, lang=lg)
        return await q.answer("انجام شد" if okp else None)
    if act == "ri":                                      # revert title / photo from the backup
        bk = _last_backup(cid)
        if bk is None:
            return await q.answer("پشتیبانی نیست.", show_alert=True)
        what = case["kind"].split(":")[1] if ":" in case["kind"] else "title"
        ok, note = await _restore_item(bot, cid, bk, what)
        if ok:
            _case_state(case["id"], "ri")
        await _edit(q, base + "\n\n" + ("%s برگردانده شد." % P.E("ok", "✅") if ok else "%s نشد: %s" % (P.E("no", "❌"), note)), lang=lg)
        return await q.answer("انجام شد" if ok else None)
    return await q.answer()


# ---------------- daily backup loop ----------------
async def loop():
    await asyncio.sleep(120)
    while True:
        try:
            with P._db() as c:
                rows = c.execute("select chat_id from groups").fetchall()
            bot = APP.get("BOT")
            for r in rows:
                cid = r["chat_id"]
                try:
                    g = APP["group"](cid)
                    if not APP["active"](g):
                        continue
                    bk = _last_backup(cid)
                    if bk is not None and time.time() - int(bk["ts"]) < 86400:
                        continue
                    me = await P._me(bot, cid)
                    if me is None or me.status != "administrator":
                        continue
                    await snapshot(bot, cid, quiet=True)
                    await asyncio.sleep(2)
                except Exception as e:
                    _log("daily backup %s: %s" % (cid, e))
        except Exception as e:
            _log("backup loop: %s" % e)
        await asyncio.sleep(3600)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(loop())
        except Exception:
            pass
