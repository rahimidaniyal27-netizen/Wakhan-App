"""wshield — Wakhan Guard, three small protections (panel rev 22):

 • «برگرداندن بن» / «برگرداندن سکوت»: undo the LAST ban / mute of this group (whoever did it, bot command or by hand)
 • link-channel check: a t.me link to a public channel or group is looked up; if its title, description or photo is
   pornographic, the message goes and the group's porn punishment applies (even when links are allowed)
 • «سپر مشترک»: someone caught for porn or tabchi in one guarded group → when he joins another guarded group, the owner
   is warned privately with «بن» / «نادیده»; nothing automatic (bans stay per group, as the owner decided)
"""
SHIELD_REV = 1
import asyncio
import html
import re
import time

APP = {}
P = None
_S = {"task": None, "last_log": 0}
_LINKCACHE = {}      # username -> (ts, verdict)
LINK_TTL = 6 * 3600
SHIELD_DAYS = 30
UNDO_RX = re.compile(r"^[/!]?(برگرداندن بن|برگردان بن|لغو بن|حذف آخرین بن|آخرین بن|برگرداندن سکوت|برگردان سکوت|لغو سکوت|حذف آخرین سکوت|آخرین سکوت|undoban|undomute)(?:@\w+)?$", re.I)
TME_RX = re.compile(r"(?:https?://)?(?:t(?:elegram)?\.me|telegram\.dog)/(?!joinchat/|\+|c/|s/|addstickers/|addemoji/|proxy|socks|share|iv\b)([A-Za-z][A-Za-z0-9_]{3,31})", re.I)
BAD_WORDS = ("sex", "porn", "xxx", "18+", "+18", "nude", "onlyfans", "hot girls", "سکس", "سکسی", "پورن", "پورنو", "فیلم سوپر", "سوپر", "کص", "کون", "کیر", "جنده",
             "داف", "لختی", "برهنه", "همجنس", "شهوت", "حشری", "عاشقانه +18", "ممه", "دختر داغ", "خانم‌های داغ", "سکسکده", "پورنوگرافی")


def _h(x):
    return html.escape(str(x), quote=False)


def _log(msg):
    try:
        APP["log"].warning("shield: %s", msg)
    except Exception:
        pass


def _tables():
    with P._db() as c:
        c.executescript("""
        create table if not exists wk_shield(user_id integer, chat_id integer, kind text, ts integer, primary key(user_id, chat_id, kind));
        create index if not exists wk_shield_u on wk_shield(user_id, ts);
        """)


def _name(u):
    n = re.sub(r"[<>&]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:24]
    return n or str(u.id)


def _who(u):
    return '<a href="tg://user?id=%d">%s</a>' % (u.id, _h(_name(u)))


# ---------------- 1. undo the last ban / mute ----------------
def _last_action(cid, kind):
    """-> (user_id, ts, actor) of the newest ban / mute in this group within 24 h, from the bot's log and from admin actions seen"""
    since = int(time.time()) - 86400
    best = None
    with P._db() as c:
        kinds = ("cmd:ban", "gban", "vban", "tabchi:ban", "lockp:ban") if kind == "ban" else ("cmd:mute", "lockp:mute", "tabchi:mute", "flood", "warnmax")
        try:
            r = c.execute("select user_id, ts, detail from logs where chat_id=? and ts>=? and kind in (%s) order by ts desc limit 1" % ",".join("?" * len(kinds)),
                          (cid, since, *kinds)).fetchone()
            if r and r["user_id"]:
                best = (int(r["user_id"]), int(r["ts"]), r["detail"] or "")
        except Exception as e:
            _log("logs: %s" % e)
        try:
            ks = ("ban",) if kind == "ban" else ("mute",)
            r = c.execute("select victim, ts, actor from wk_abm_ev where chat_id=? and ts>=? and kind in (%s) order by ts desc limit 1" % ",".join("?" * len(ks)),
                          (cid, since, *ks)).fetchone()
            if r and (best is None or int(r["ts"]) > best[1]):
                best = (int(r["victim"]), int(r["ts"]), str(r["actor"]))
        except Exception:
            pass
        try:
            r = c.execute("select user_id, ts, actor from wk_restrict where chat_id=? and kind=? and ts>=? order by ts desc limit 1", (cid, kind, since)).fetchone()
            if r and (best is None or int(r["ts"]) > best[1]):
                best = (int(r["user_id"]), int(r["ts"]), str(r["actor"] or ""))
        except Exception:
            pass
    return best


async def handle_text(m, tx):
    mt = UNDO_RX.match(tx)
    if not mt:
        return False
    bot, cid, u = m.bot, m.chat.id, m.from_user
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    kind = "mute" if "سکوت" in mt.group(1) or mt.group(1).lower() == "undomute" else "ban"
    await APP["_del"](bot, cid, m.message_id)
    if kind not in rights:
        await P.toast(bot, cid, u.id, "%s حق <b>%s</b> نداری." % (P.E("no", "⛔"), P.R_FA[kind]))
        return True
    last = _last_action(cid, kind)
    if last is None:
        await P.toast(bot, cid, u.id, "%s در 24 ساعت گذشته %s در این گروپ ثبت نشده." % (P.E("info", "ℹ️"), "بنی" if kind == "ban" else "سکوتی"))
        return True
    uid, ts, actor = last
    cm = await P._member(bot, cid, uid, fresh=True)
    name = _name(cm.user) if cm is not None else str(uid)
    try:
        if kind == "ban":
            await bot.unban_chat_member(cid, uid, only_if_banned=True)
        else:
            await APP["unrestrict"](bot, cid, uid)
        P._forget(cid, uid, kind)
    except Exception as e:
        await P.toast(bot, cid, u.id, "%s نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(e)[:80])))
        return True
    APP["logit"](cid, uid, "cmd:unban" if kind == "ban" else "cmd:unmute", str(u.id))
    ago = int(time.time() - ts)
    when = "%d دقیقه پیش" % max(1, ago // 60) if ago < 3600 else "%d ساعت پیش" % (ago // 3600)
    await APP["notice"](bot, cid, "%s آخرین %s برگردانده شد: <a href=\"tg://user?id=%d\">%s</a> (%s)%s" % (
        P.E("ok", "✅"), "بن" if kind == "ban" else "سکوت", uid, _h(name), when,
        "\n<i>کسی که بن شده بود باید خودش دوباره با لینک وارد شود.</i>" if kind == "ban" else ""), 60)
    return True


def matches(tx):
    return bool(UNDO_RX.match(tx))


# ---------------- 2. links to porn channels ----------------
def _links(m):
    text = (m.text or m.caption or "")
    found = set()
    for mt in TME_RX.finditer(text):
        found.add(mt.group(1).lower())
    for e in (m.entities or []) + (m.caption_entities or []):
        if e.type == "text_link" and e.url:
            mt = TME_RX.search(e.url)
            if mt:
                found.add(mt.group(1).lower())
    found.discard((APP.get("ME") or {}).get("username", "").lower())
    return list(found)[:4]


def _bad_text(t):
    t = (t or "").lower().replace("‌", "")
    return any(w in t for w in BAD_WORDS)


async def _verdict(bot, g, name):
    """'porn' | 'ok' | 'unknown' (private / user / not found) — cached"""
    v = _LINKCACHE.get(name)
    if v and time.time() - v[0] < LINK_TTL:
        return v[1]
    verdict = "unknown"
    try:
        ok, ch = await P.api(bot, "getChat", chat_id="@" + name)
        if ok and isinstance(ch, dict) and ch.get("type") in ("channel", "supergroup", "group"):
            verdict = "ok"
            if _bad_text(ch.get("title", "")) or _bad_text(ch.get("description", "")):
                verdict = "porn"
            elif ch.get("photo") and ch["photo"].get("big_file_id"):
                try:
                    bad, hits = await APP["nsfw"].check(bot, ch["photo"]["big_file_id"], ch["photo"].get("big_file_unique_id", ""), "photo", int(g["s"].get("porn_level", 3)))
                    if bad:
                        verdict = "porn"
                except Exception as e:
                    _log("nsfw %s: %s" % (name, e))
    except Exception as e:
        _log("getChat %s: %s" % (name, e))
    _LINKCACHE[name] = (time.time(), verdict)
    if len(_LINKCACHE) > 5000:
        _LINKCACHE.clear()
    return verdict


async def check_links(m):
    """True when the message was removed"""
    if m.chat.type not in ("group", "supergroup") or m.from_user is None or m.from_user.is_bot or getattr(m, "sender_chat", None) is not None:
        return False
    names = _links(m)
    if not names:
        return False
    cid, bot = m.chat.id, m.bot
    g = APP["group"](cid)
    s = g["s"]
    if not APP["active"](g) or not int(s.get("link_check", 1)):
        return False
    try:
        if not APP["porn_on"](g):
            return False
    except Exception:
        return False
    role = await P.role_of(bot, cid, m.from_user.id)
    if role is not None:
        return False
    for name in names:
        if await _verdict(bot, g, name) == "porn":
            await APP["_del"](bot, cid, m.message_id)
            APP["logit"](cid, m.from_user.id, "porn:link", name)
            act = s.get("porn_action", "delete")
            txt = ""
            if act in ("warn", "mute", "ban"):
                try:
                    txt = await APP["punish"](bot, g, m.from_user, act)
                except Exception as e:
                    _log("punish: %s" % e)
            await APP["notice"](bot, cid, "%s لینک کانال پورن پاک شد — %s%s" % (P.E("antiporn", "🔞"), _who(m.from_user), ("\n" + txt) if txt else ""), 30)
            _shield_add(m.from_user.id, cid, "porn")
            return True
    return False


# ---------------- 3. shared shield ----------------
def _shield_add(uid, cid, kind):
    try:
        with P._db() as c:
            c.execute("insert into wk_shield(user_id, chat_id, kind, ts) values(?,?,?,?) on conflict(user_id, chat_id, kind) do update set ts=excluded.ts",
                      (uid, cid, kind, int(time.time())))
    except Exception as e:
        _log("shield add: %s" % e)


def _shield_hits(uid, not_chat):
    since = int(time.time()) - SHIELD_DAYS * 86400
    with P._db() as c:
        rows = c.execute("select chat_id, kind, ts from wk_shield where user_id=? and chat_id<>? and ts>=? order by ts desc", (uid, not_chat, since)).fetchall()
    return [dict(r) for r in rows]


def harvest():
    """porn / tabchi hits from the bot's own log → shield list (runs every minute)"""
    with P._db() as c:
        if not _S.get("primed"):                        # start from now; old history is not re-read
            r = c.execute("select max(id) as m from logs").fetchone()
            _S["last_log"] = int(r["m"] or 0) if r else 0
            _S["primed"] = True
            return 0
        rows = c.execute("select id, chat_id, user_id, kind from logs where id>? and (kind like 'porn%' or kind like 'tabchi%') order by id", (_S["last_log"],)).fetchall()
        n = 0
        for r in rows:
            _S["last_log"] = max(_S["last_log"], int(r["id"]))
            if not r["user_id"] or r["kind"] in ("porn:pfp",) and False:
                continue
            kind = "porn" if str(r["kind"]).startswith("porn") else "tabchi"
            c.execute("insert into wk_shield(user_id, chat_id, kind, ts) values(?,?,?,?) on conflict(user_id, chat_id, kind) do update set ts=excluded.ts",
                      (int(r["user_id"]), int(r["chat_id"]), kind, int(time.time())))
            n += 1
        c.execute("delete from wk_shield where ts<?", (int(time.time()) - 90 * 86400,))
        return n


async def on_join(bot, cid, user):
    """a new member: warn the owner when other guarded groups caught him"""
    try:
        if user is None or getattr(user, "is_bot", False):
            return
        g = APP["group"](cid)
        if not APP["active"](g) or not int(g["s"].get("shield", 1)):
            return
        hits = _shield_hits(user.id, cid)
        if not hits:
            return
        kinds = {h["kind"] for h in hits}
        what = " و ".join({"porn": "پورن", "tabchi": "تبچی"}[k] for k in sorted(kinds))
        groups = len({h["chat_id"] for h in hits})
        txt = "%s %s تازه وارد شد. در <b>%d گروپ دیگر</b> زیر واخان به خاطر <b>%s</b> گرفته شده (%d روز اخیر).\nچه کنم؟" % (
            P.E("shield", "🛡"), _who(user), groups, what, SHIELD_DAYS)
        kb = P.KB([[P.B("⛔ بن", "wp:H:b:%d:%d" % (cid, user.id), "danger", "ban"), P.B("🔇 سکوت 24 ساعت", "wp:H:m:%d:%d" % (cid, user.id), "primary", "mute")],
                   [P.B("✅ نادیده", "wp:H:x:%d:%d" % (cid, user.id), "success", "ok")]])
        import wbetray
        await wbetray.alert(bot, cid, txt, kb, mention_group=False, title="سپر مشترک")
        APP["logit"](cid, user.id, "shield", what)
    except Exception as e:
        _log("join: %s" % e)


async def on_callback(q):
    bot, uid = q.bot, q.from_user.id
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    cid = int(parts[3]) if len(parts) > 3 else 0
    target = int(parts[4]) if len(parts) > 4 else 0
    rights, role = await P.rights_of(bot, cid, uid)
    if role is None or (act != "x" and (("ban" if act == "b" else "mute") not in rights)):
        return await q.answer("حقش را نداری.", show_alert=True)
    base = _h(P._plain_text(q.message.html_text if hasattr(q.message, "html_text") else (q.message.text or "")))
    note = ""
    if act == "b":
        try:
            await bot.ban_chat_member(cid, target)
            P._record(cid, target, "ban", 0, uid)
            APP["logit"](cid, target, "cmd:ban", str(uid))
            note = "%s بن شد." % P.E("ban", "⛔")
        except Exception as e:
            note = "%s نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(e)[:80]))
    elif act == "m":
        try:
            await APP["restrict"](bot, cid, target, 86400)
            P._record(cid, target, "mute", int(time.time()) + 86400, uid)
            APP["logit"](cid, target, "cmd:mute", str(uid))
            note = "%s 24 ساعت سکوت شد." % P.E("mute", "🔇")
        except Exception as e:
            note = "%s نشد: <code>%s</code>" % (P.E("no", "❌"), _h(str(e)[:80]))
    else:
        note = "%s نادیده گرفته شد." % P.E("ok", "✅")
    await P.api(bot, "editMessageText", chat_id=q.message.chat.id, message_id=q.message.message_id, text=base + "\n\n" + note, parse_mode="HTML")
    return await q.answer()


async def loop():
    while True:
        await asyncio.sleep(60)
        try:
            harvest()
        except Exception as e:
            _log("harvest: %s" % e)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
    try:
        harvest()
    except Exception as e:
        _log("harvest0: %s" % e)
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(loop())
        except Exception:
            pass
