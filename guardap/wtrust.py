"""WAKHAN Guard — «ضد خیانت»: what each act of an admin leads to, and safe admins in one go (30.12.2026).
  Rules of a group (only its owners change them): off / warn / remove for: mass ban, mass mute, mass deleting through the bot, naming an admin, removing
  another admin, changing the name or picture, taking rights from the bot. The limits and the messages stay those of wbetray; only an admin the bot itself
  appointed can be removed by it, whoever was made by hand is reported.
  «امن کردن ادمین‌ها» («امن»): the owner switches it on for an hour and takes the admins made by hand out in Telegram; the bot appoints each of them again at once
  with the same rights and title (never the right to add admins) — from then on it can remove them."""
import contextvars, re, time, types
import wkx as X

P = None
APP = {}
RULES = [("ab_kick", "بن و اخراج دسته‌جمعی", "remove"), ("ab_mute", "سکوت دسته‌جمعی", "remove"), ("ab_purge", "پاک کردن دسته‌جمعی با ربات", "warn"), ("ab_promote", "ادمین کردن کسی", "warn"),
         ("ab_demote", "برداشتن ادمین دیگر", "warn"), ("ab_info", "تغییر نام یا عکس گروپ", "warn"), ("ab_bot", "گرفتن حق‌های ربات", "warn")]
DEF = {k: d for k, _, d in RULES}
FA = {"off": "بی‌خیال", "warn": "هشدار", "remove": "عزل"}
OWNERS = ("owner", "developer", "assistant")
ARM = 3600
PURGE_N, PURGE_T = 300, 600
_CTX = contextvars.ContextVar("wtrust", default=None)
_PUR = {}


def rule(g, k):
    v = g["s"].get(k)
    return v if v in FA else DEF[k]


def armed(g):
    return max(0, int((g["s"].get("safe_until") or 0) - time.time()))


async def manual(bot, cid, fresh=True):
    import wrank
    return [a for a in (await P.admin_map(bot, cid, fresh=fresh)).values() if a.status == "administrator" and not a.user.is_bot and not wrank._editable(a)]


# ---------------- the rules, around the functions of wbetray ----------------
async def _around(co, k, cid, actor, g):
    """runs an old function; its message to the owner is held back (off), or the admin is removed first and that is added to it (remove)"""
    r = rule(g, k)
    tk = _CTX.set({"k": k, "r": r if int(g["s"].get("abm", 1)) or r == "off" else "warn", "cid": cid, "actor": actor})
    try:
        return await co
    finally:
        _CTX.reset(tk)


def hook():
    import wbetray as B, wrank
    if getattr(B, "_wk_trust", False):
        return
    B._wk_trust = True
    o_alert, o_eval, o_hard, o_change, o_mine, o_msg, o_rank = B.alert, B._evaluate, B._hard, B._admin_change, B.on_my_member, B.on_message, wrank.on_member

    async def alert(bot, cid, text, kb=None, **kw):
        c = _CTX.get()
        if c and c["cid"] == cid:
            if c["r"] == "off":
                return None
            if c["k"] in ("ab_kick", "ab_mute"):
                text = text.replace("«ضد خیانت» خاموش است؛ عزل نشد.", "قانون تو برای این کار «هشدار» است؛ عزل نشد.") if int(APP["group"](cid)["s"].get("abm", 1)) else text
            elif c["r"] == "remove" and c["actor"] is not None and time.time() >= B._ALLOW.get((cid, c["actor"].id), 0):
                line, row = await out(bot, cid, c["actor"], c["k"][3:])
                text += "\n\n" + line
                if row:
                    kb = {"inline_keyboard": (kb or {}).get("inline_keyboard", []) + [[row]]}
        return await o_alert(bot, cid, text, kb, **kw)

    async def evaluate(bot, cid, actor, kind, g):
        k = "ab_mute" if kind == "mute" else "ab_kick"
        if rule(g, k) != "off":
            await _around(o_eval(bot, cid, actor, kind, g), k, cid, actor, g)

    async def hard(bot, cid, actor, fam, n, s):
        k = "ab_mute" if fam == "mute" else "ab_kick"
        return await o_hard(bot, cid, actor, fam, n, s if rule({"s": s}, k) == "remove" else {**s, "abm": 0})

    async def change(bot, cid, actor, target, kind, new_cm):
        return await _around(o_change(bot, cid, actor, target, kind, new_cm), "ab_" + kind, cid, actor, APP["group"](cid))

    async def mine(bot, mcm):
        return await _around(o_mine(bot, mcm), "ab_bot", mcm.chat.id, mcm.from_user, APP["group"](mcm.chat.id))

    async def message(m):
        return await _around(o_msg(m), "ab_info", m.chat.id, m.from_user, APP["group"](m.chat.id))

    o_member = B.on_member

    async def member(bot, cmu):
        """an act of «the group itself» goes on the account of the one unnamed admin there is"""
        if cmu.from_user is not None and cmu.from_user.id == X.ANON and cmu.chat.type in ("group", "supergroup"):
            u = await unmask(bot, cmu.chat.id)
            if u is not None:
                cmu.__dict__["from_user"] = u
        return await o_member(bot, cmu)
    B.on_member = member

    async def rank(bot, cmu):
        try:
            if await adopt(bot, cmu):
                return
        except Exception as e:  # noqa: BLE001
            P._log("trust adopt: %s %s" % (type(e).__name__, str(e)[:80]))
        return await o_rank(bot, cmu)
    B.alert, B._evaluate, B._hard, B._admin_change, B.on_my_member, B.on_message, wrank.on_member = alert, evaluate, hard, change, mine, message, rank
    o_n, o_cb = P._purge_n, P.on_callback

    async def purge_n(m, n):
        r = await o_n(m, n)
        await purged(m.bot, m.chat.id, m.from_user, n)
        return r

    async def on_cb(q):
        if re.search(r":(abm\w*|ab_\w+|lock_info)(:|$)", q.data or "") and q.message is not None and await P.role_of(q.bot, q.message.chat.id, q.from_user.id) not in OWNERS:
            return await q.answer("ضد خیانت را فقط مالک گروپ عوض می‌کند.", show_alert=True)
        return await o_cb(q)
    P._purge_n, P.on_callback = purge_n, on_cb
    o_apply = P._apply

    def _apply(cid, uid, label, fn):
        """whatever way a setting is changed (a preset, the undo, a page): the rules about treacherous admins move only for an owner"""
        if is_owner(cid, uid):
            return o_apply(cid, uid, label, fn)

        def guarded(s):
            was = {k: s[k] for k in s if OWN_KEY(k)}
            fn(s)
            for k in [k for k in s if OWN_KEY(k)]:
                s.pop(k)
            s.update(was)
        return o_apply(cid, uid, label, guarded)
    _apply.__dict__.update(getattr(o_apply, "__dict__", {}))
    P._apply = _apply


def OWN_KEY(k):
    return k.startswith("abm") or k.startswith("ab_") or k in ("lock_info", "safe_until")


def is_owner(cid, uid):
    """from what is known already, nothing is asked"""
    if uid == APP.get("OWNER") or (cm_ := ((P._ADMS.get(cid) or (0, {}))[1] or {}).get(uid)) is not None and cm_.status == "creator":
        return True
    try:
        import wkowners, wowners, wstaff
        return bool(wstaff.is_staff(uid) or wkowners.is_co(cid, uid) or wowners.is_owner(cid, uid))
    except Exception:
        return False


async def out(bot, cid, actor, kind):
    """takes the admin out when the bot can -> (line for the owner, button or None)"""
    import wbetray as B, wrank
    ok, why = await wrank._demote(bot, cid, actor.id, APP["ME"]["id"], actor)
    if ok:
        case = B._case(cid, actor.id, kind, "hard", 1, extra="demoted")
        B._logit(cid, actor.id, "abm", "%s:1:demoted" % kind)
        return "%s ربات <b>همان لحظه عزلش کرد</b>." % P.E("shield", "🛡"), P.B("ادمینی‌اش را برگردان", "wp:X:rp:%d" % case, "primary")
    return "%s ربات نتوانست عزلش کند: %s\nاگر خیانت است، همین حالا از تنظیمات تلگرام عزلش کن." % (P.E("no", "⛔"), re.sub(r"\n[\s\S]*", "", why)), None


async def purged(bot, cid, actor, n):
    """messages an admin deleted through the bot; what he deletes in Telegram by hand no bot is told"""
    import wbetray as B
    g = APP["group"](cid)
    if rule(g, "ab_purge") == "off" or n < 1 or actor is None or await P.role_of(bot, cid, actor.id) in OWNERS or time.time() < B._ALLOW.get((cid, actor.id), 0):
        return
    t, k = time.time(), (cid, actor.id)
    if len(_PUR) > 2000:
        _PUR.clear()
    L = [x for x in _PUR.get(k, []) if t - x[0] < PURGE_T] + [(t, n)]
    _PUR[k] = L
    tot = sum(x[1] for x in L)
    if tot < PURGE_N or t - B._SENT.get((cid, actor.id, "purge", "x"), 0) < PURGE_T:
        return
    B._SENT[(cid, actor.id, "purge", "x")] = t
    case = B._case(cid, actor.id, "purge", "soft", tot)
    rows = [[P.B("عزلش کن", "wp:X:dm:%d" % case, "danger"), P.B("کارش درست است", "wp:X:ok:%d" % case, "success")]]
    if rule(g, "ab_purge") == "remove" and int(g["s"].get("abm", 1)):
        rows = [[P.B("کارش درست بود", "wp:X:ok:%d" % case, "success")]]
    B._logit(cid, actor.id, "abm:soft", "purge:%d" % tot)
    await _around(B.alert(bot, cid, "%s %s در چند دقیقه <b>%d پیام</b> گروپ را با ربات پاک کرد." % (P.E("warn", "⚠️"), X.link(actor.id, X.name(actor)), tot), P.KB(rows)), "ab_purge", cid, actor, g)


# ---------------- safe admins ----------------
async def adopt(bot, cmu):
    """an owner took an admin made by hand out while «امن کردن» is on: the bot appoints him again. True = done"""
    if cmu.chat.type not in ("group", "supergroup"):
        return False
    import wrank
    cid, old, new, actor = cmu.chat.id, cmu.old_chat_member, cmu.new_chat_member, cmu.from_user
    g = APP["group"](cid)
    if not armed(g) or not APP["active"](g) or actor is None or actor.id == APP["ME"]["id"] or old.status != "administrator" or new.status not in ("member", "restricted") or new.user.is_bot \
            or getattr(old, "can_be_edited", False) or actor.id == new.user.id or await P.role_of(bot, cid, actor.id) not in OWNERS:
        return False
    me, _why = await wrank._bot_ok(bot, cid)
    if me is None:
        return False
    rights = {k: bool(getattr(old, k, False)) and bool(getattr(me, k, False)) for k in wrank.ALL_RIGHTS}
    rights.update(can_manage_chat=True, can_promote_members=False)
    ok, res = await X.call(bot, "promoteChatMember", chat_id=cid, user_id=new.user.id, **rights)
    if not ok:
        P._log("trust promote: %s" % str(res)[:80])
        return False                                     # the old way: a button that asks
    title = getattr(old, "custom_title", None)
    if title:
        await X.call(bot, "setChatAdministratorCustomTitle", chat_id=cid, user_id=new.user.id, custom_title=title)
    with APP["db"]() as c:
        c.execute("insert into wk_promoted(chat_id,user_id,actor,level,title,ts) values(?,?,?,?,?,?) on conflict(chat_id,user_id) do update set actor=excluded.actor, level=excluded.level, title=excluded.title, ts=excluded.ts",
                  (cid, new.user.id, actor.id, "normal", title or "", int(time.time())))
    APP["logit"](cid, new.user.id, "cmd:promote", str(actor.id))
    (wrank._PEND.get(cid) or {}).pop(new.user.id, None)
    await wrank._refresh(bot, cid, new.user.id)
    left = [a for a in await manual(bot, cid) if a.user.id != new.user.id]
    if not left:
        g["s"]["safe_until"] = 0
        APP["save"](g)
    await P.toast(bot, cid, actor.id, "%s %s <b>ادمین امن شد</b>، با همان حق‌ها.\n%s" % (P.E("shield", "🛡"), X.link(new.user.id, X.name(new.user)), "مانده: %d نفر" % len(left) if left else "همهٔ ادمین‌ها امن هستند. تمام شد."))
    return True


async def arm(bot, cid, uid, on):
    """-> error or None"""
    g = APP["group"](cid)
    if on:
        import wrank
        me, why = await wrank._bot_ok(bot, cid)
        if me is None:
            return why
    P._apply(cid, uid, "امن کردن ادمین‌ها %s" % ("روشن" if on else "خاموش"), lambda s: s.update(safe_until=int(time.time()) + ARM if on else 0))
    return None


async def page_safe(bot, cid, note=""):
    g, ms = APP["group"](cid), await manual(bot, cid)
    x = [P.B("بستن", "wp:x", "danger")]
    if not ms:
        return "%s <b>همهٔ ادمین‌ها امن هستند.</b>" % P.E("ok", "✅"), P.KB([x])
    t = "%s <b>امن کردن ادمین‌ها</b>\n\n%d ادمین دستی داری:\n%s\n\n" % (P.E("shield", "🛡"), len(ms), "\n".join("• " + X.link(a.user.id, X.name(a.user)) for a in ms[:40]))
    if armed(g):
        t += "<b>روشن است</b> (%d دقیقهٔ دیگر).\nحالا در تلگرام: مدیران گروپ ← نام او ← عزل. ربات همان لحظه با همان حق‌ها دوباره ادمینش می‌کند." % (armed(g) // 60 + 1)
        rows = [[P.B("بررسی دوباره", "wp:Y:zs:2", "success"), P.B("خاموش", "wp:Y:zs:0", "danger")]]
    else:
        t += "1. دکمهٔ «شروع» را بزن.\n2. در تلگرام هر کدام را از ادمینی بردار.\n3. ربات همان لحظه با همان حق‌ها و لقب دوباره ادمینش می‌کند.\n\n<i>فقط حق «افزودن ادمین» داده نمی‌شود. یک ساعت روشن می‌ماند.</i>"
        rows = [[P.B("شروع", "wp:Y:zs:1", "success")]]
    return t + ("\n\n" + note if note else ""), P.KB(rows + [x])


def page_rules(cid, boss):
    g = APP["group"](cid)
    t = "%s <b>قانون ضد خیانت</b>%s\n\n%s\n\n<i>حد: %s نفر در 3 دقیقه؛ پاک کردن: %d پیام در 10 دقیقه. عزل فقط برای ادمین امن کار می‌کند.</i>%s" % (
        P.E("shield", "🛡"), "" if int(g["s"].get("abm", 1)) else " (خاموش است: «ضد خیانت روشن»)", "\n".join("• %s: <b>%s</b>" % (fa, FA[rule(g, k)]) for k, fa, _ in RULES), g["s"].get("abm_hard", 6), PURGE_N,
        "\n\nروی هر کدام بزن تا عوض شود: بی‌خیال ← هشدار ← عزل" if boss else "\n\n<i>فقط مالک عوضش می‌کند.</i>")
    st = {"off": None, "warn": "primary", "remove": "danger"}
    return t, P.KB(([[P.B("%s: %s" % (fa, FA[rule(g, k)]), "wp:Y:zr:" + k, st[rule(g, k)])] for k, fa, _ in RULES] if boss else []) + [[P.B("بستن", "wp:x")]])


async def on_callback(q, op, parts):
    bot, cid, uid, a = q.bot, q.message.chat.id, q.from_user.id, parts[3] if len(parts) > 3 else ""
    if op == "zh":
        if not P.can_grant(await P.role_of(bot, cid, uid)):
            return await q.answer("فقط مالک و ارشد.", show_alert=True)
        if not a.isdigit() or int(a) not in [x.user.id for x in await hidden(bot, cid, True)]:
            await q.answer("دیگر ناشناس نیست.")
            return await P.show(bot, cid, uid, *(await page_hidden(bot, cid)), page="z")
        ok, txt = await unhide(bot, cid, uid, int(a))
        await q.answer("عزل شد" if ok else "نشد")
        return await P.show(bot, cid, uid, *(await page_hidden(bot, cid, txt)), page="z")
    if await P.role_of(bot, cid, uid) not in OWNERS:
        return await q.answer("فقط مالک گروپ.", show_alert=True)
    if op == "zr" and a in DEF:
        nx = {"off": "warn", "warn": "remove", "remove": "off"}[rule(APP["group"](cid), a)]
        P._apply(cid, uid, "قانون خیانت، %s: %s" % (dict((k, fa) for k, fa, _ in RULES)[a], FA[nx]), lambda s: s.__setitem__(a, nx))
        await q.answer(FA[nx])
        return await P.show(bot, cid, uid, *page_rules(cid, True), page="z")
    if op == "zs":
        bad = await arm(bot, cid, uid, a == "1") if a in "01" and a else None
        await q.answer()
        return await P.show(bot, cid, uid, *(await page_safe(bot, cid, bad or "")), page="z")
    return await q.answer()


async def on_text(m, tx, g):
    if len(tx) > 30 or not APP["active"](g):
        return False
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    if tx in ("ضد خیانت خاموش", "ضد خیانت روشن"):
        role = await P.role_of(bot, cid, uid)
        return await X.note(m, "ضد خیانت را فقط مالک گروپ عوض می‌کند.") if role in ("senior", "admin") else False
    mt = re.fullmatch(r"(عزل |حذف )?(?:ادمین (?:های )?)?ناشناس(?: (\d{4,15}))?", tx)
    if mt and (mt.group(1) or tx.startswith("ادمین")):
        role = await P.role_of(bot, cid, uid)
        if role is None:
            return False
        if not P.can_grant(role):
            return await X.note(m, "این دستور برای مالک و ارشد گروپ است.")
        r = m.reply_to_message
        named = r is not None and getattr(r, "sender_chat", None) is None or bool(mt.group(2))
        t = await X.user_of(m, mt.group(2) or "") if named else None
        if named and (t is None or t.is_bot):
            return await X.note(m, "این شخص در گروپ پیدا نشد.")
        if t is None and mt.group(1):                    # nobody named: the only one there is, or a list to choose from
            hs = [a for a in await hidden(bot, cid, True) if a.status != "creator"]
            t = hs[0].user if len(hs) == 1 else None
        if t is None:
            await APP["_del"](bot, cid, m.message_id)
            await P.show(bot, cid, uid, *(await page_hidden(bot, cid)), page="z", home="h")
            return True
        ok, txt = await (unhide(bot, cid, uid, t.id, t) if mt.group(1) else hide(bot, cid, uid, t))
        return await X.note(m, txt, 40)
    if tx in ("قانون خیانت", "قانون ضد خیانت", "قوانین خیانت", "تنظیم ضد خیانت"):
        role = await P.role_of(bot, cid, uid)
        if role is None:
            return False
        await APP["_del"](bot, cid, m.message_id)
        await P.show(bot, cid, uid, *page_rules(cid, role in OWNERS), page="z", home="h")
        return True
    if tx in ("امن کردن ادمین ها", "امن کردن ادمین", "ادمین امن", "ادمین های امن"):
        role = await P.role_of(bot, cid, uid)
        if role is None:
            return False
        if role not in OWNERS:
            return await X.note(m, "این دستور برای مالک گروپ است.")
        await APP["_del"](bot, cid, m.message_id)
        await P.show(bot, cid, uid, *(await page_safe(bot, cid)), page="z", home="h")
        return True
    return False


# ---------------- unnamed admins ----------------
async def hidden(bot, cid, fresh=False):
    """the admins who write as the group: Telegram tells an admin bot who has that switch on"""
    return [a for a in (await P.admin_map(bot, cid, fresh=fresh)).values() if getattr(a, "is_anonymous", False) and not a.user.is_bot]


async def unmask(bot, cid):
    """who an unnamed act must have come from: known only while there is exactly one such admin and it is not the owner"""
    hs = await hidden(bot, cid)
    return hs[0].user if len(hs) == 1 and hs[0].status != "creator" else None


async def hide(bot, cid, boss, target):
    """makes this person an admin who writes as the group -> (done, text)"""
    import wrank
    me, why = await wrank._bot_ok(bot, cid)
    if me is None:
        return False, why
    cm = (await P.admin_map(bot, cid, fresh=True)).get(target.id)
    if cm is not None and cm.status == "creator":
        return False, "مالک گروپ خودش از تنظیمات تلگرام «ناشناس ماندن» را روشن می‌کند."
    if cm is not None and not wrank._editable(cm):
        return False, "این ادمین دستی است؛ ربات نمی‌تواند عوضش کند. اول «امن» را بزن."
    was = None
    if cm is not None:
        rights = {k: bool(getattr(cm, k, False)) and bool(getattr(me, k, False)) for k in wrank.ALL_RIGHTS}
        was = getattr(cm, "custom_title", None)
    else:
        rights = wrank._rights_for(me, "normal")
    rights.update(is_anonymous=True, can_manage_chat=True)
    ok, res = await X.call(bot, "promoteChatMember", chat_id=cid, user_id=target.id, **rights)
    if not ok:
        P._log("hide: %s" % str(res)[:80])
        return False, "تلگرام قبول نکرد. در لیست ادمین‌های گروپ، برای واخان حق «ناشناس ماندن» را هم روشن کن و دوباره بزن." if not getattr(me, "is_anonymous", False) else wrank._err_text(res)
    if was:
        await X.call(bot, "setChatAdministratorCustomTitle", chat_id=cid, user_id=target.id, custom_title=was)
    with APP["db"]() as c:
        c.execute("insert into wk_promoted(chat_id,user_id,actor,level,title,ts) values(?,?,?,?,?,?) on conflict(chat_id,user_id) do update set actor=excluded.actor, ts=excluded.ts", (cid, target.id, boss, "normal", was or "", int(time.time())))
    await wrank._refresh(bot, cid, target.id)
    now = (await P.admin_map(bot, cid)).get(target.id)
    if now is None or not getattr(now, "is_anonymous", False):
        return False, "ادمین شد، ولی تلگرام ناشناسش نکرد. برای واخان حق «ناشناس ماندن» را روشن کن و دوباره بزن."
    g = APP["group"](cid)
    g["s"]["anon_ok"] = 1                                # he can give the bot orders as the group, too
    APP["save"](g)
    APP["logit"](cid, target.id, "cmd:promote", str(boss))
    return True, "%s %s <b>ادمین ناشناس شد</b>.\nپیام‌هایش با نام گروپ می‌آید و با همان نام می‌تواند بن، سکوت، اخطار، حذف و قفل بزند.\nبرکناری: <b>عزل ناشناس</b>" % (P.E("shield", "🛡"), X.link(target.id, X.name(target)))


async def unhide(bot, cid, boss, target_id, user=None):
    """«عزل ناشناس»: out of the admins altogether -> (done, text)"""
    import wrank
    role = await P.role_of(bot, cid, boss)
    if target_id in (APP["group"](cid)["s"].get("seniors") or []) and role not in OWNERS:
        return False, "ارشد را فقط مالک عزل می‌کند."
    ok, txt = await wrank._demote(bot, cid, target_id, boss, user)
    if ok and not [a for a in await hidden(bot, cid) if a.user.id != target_id]:
        g = APP["group"](cid)
        g["s"]["anon_ok"] = 0                            # nobody is left who needs it
        APP["save"](g)
    return ok, txt


async def page_hidden(bot, cid, note=""):
    import wrank
    hs = await hidden(bot, cid, True)
    t = "%s <b>ادمین‌های ناشناس</b>\n\n%s\n\nتازه: روی پیام شخص ریپلای کن و بنویس <b>ادمین ناشناس</b>" % (P.E("crown", "👑"), "\n".join("• %s — %s" % (X.link(a.user.id, X.name(a.user)), "مالک" if a.status == "creator" else "امن" if wrank._editable(a) else "دستی؛ فقط مالک از تلگرام عزلش می‌کند") for a in hs) or "هیچ ادمینی ناشناس نیست.")
    if note:
        t = note + "\n\n" + t
    rows = [[P.B("عزل %s" % re.sub(r"&\w+;", "", X.name(a.user, 20)), "wp:Y:zh:%d" % a.user.id, "danger")] for a in hs if a.status != "creator" and wrank._editable(a)][:20]
    return t, P.KB(rows + [[P.B("بستن", "wp:x")]])


async def anon_did(bot, m, kind, user):
    """what an unnamed admin did through the bot is counted too: on his own name when it can only have been him"""
    import wbetray as B
    a = await unmask(bot, m.chat.id) or types.SimpleNamespace(id=X.ANON, first_name="ادمین ناشناس", last_name="", username=None, is_bot=False)
    B._record(m.chat.id, a, kind, user)
    await B._evaluate(bot, m.chat.id, a, kind, APP["group"](m.chat.id))


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    hook()
    X.TEXT.append(on_text)
    X.CB["z"] = on_callback
