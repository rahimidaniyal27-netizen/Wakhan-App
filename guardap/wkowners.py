"""WAKHAN Guard — more than one owner of a group (owner, 30.12.2026).

  «تنظیم مالک»   reply / id / @username   that person is an owner of THIS group in the bot (every setting, every command of an owner)
  «تنظیم مالک+»  the same, and he may name owners and seniors himself
  «حذف مالک»     takes it back            «لیست مالکان»  who they are

Who may: the bot's maker and his assistants in every group; the creator of the group and the main owner registered by the staff; an owner+ (ordinary
owners only: he neither makes nor removes another owner+, and never touches the main owner). «تنظیم مالک» without a person, or for the main owner
himself, stays what it was: the title command of wupgrade.
Such an owner counts as "owner" wherever the bot asks: wowners.is_owner, app['role'], app['can_edit'], wupgrade.authority, wpanel.role_of. He has to be
in the group; leaving it ends his say (the entry stays and counts again when he is back). Nothing is given in Telegram itself."""
import asyncio, re, time

REV = 1
APP = {}
P = None
MAX = 10
RX = re.compile(r"^[/!]?(تنظیم مالک ?\+|تنظیم مالک|حذف مالک ?\+?|لیست مالکان|لیست مالک ?ها|لیست مالک)(?:@\w+)?(?:\s+(.*))?$")


def _db():
    import wowners
    return (wowners.APP or APP)["db"]()


def tables():
    with _db() as c:
        c.execute("create table if not exists wk_owners(chat_id integer, user_id integer, plus integer default 0, name text default '', actor integer, ts integer, primary key(chat_id, user_id))")


_C = {}                                   # chat -> {user: plus}; the roles are asked for with every message


def owners(cid):
    v = _C.get(cid)
    if v is None:
        try:
            with _db() as c:
                v = {int(r[0]): int(r[1] or 0) for r in c.execute("select user_id, plus from wk_owners where chat_id=?", (cid,)).fetchall()}
        except Exception:
            return {}
        if len(_C) > 3000:
            _C.clear()
        _C[cid] = v
    return v


def is_co(cid, uid):
    return uid in owners(cid)


def is_plus(cid, uid):
    return bool(owners(cid).get(uid))


# ---------------- the places where the bot asks "is this an owner?" ----------------
def _hook_app():
    """app['role'] / app['can_edit'] of the real bot (wowners keeps the dict); done once, as soon as that dict is there"""
    import wowners
    app = wowners.APP
    if not app or app.get("_wk_co_owners") or "role" not in app:
        return
    app["_wk_co_owners"] = True
    old_role, old_edit = app["role"], app["can_edit"]
    app["role"] = lambda cid, uid: "owner" if is_co(cid, uid) else old_role(cid, uid)
    app["can_edit"] = lambda cid, uid: True if is_co(cid, uid) else old_edit(cid, uid)


def hook():
    import wowners, wupgrade
    if not getattr(wowners.is_owner, "_wk_co", False):
        old = wowners.is_owner

        def is_owner(cid, uid):
            return old(cid, uid) or is_co(cid, uid)
        is_owner._wk_co = True
        wowners.is_owner = is_owner
    if not getattr(wupgrade.authority, "_wk_co", False):
        old_a = wupgrade.authority

        async def authority(bot, cid, uid):
            r = await old_a(bot, cid, uid)
            if r in (None, "admin", "senior") and is_co(cid, uid):
                return "owner" if wowners.present(await wowners.member(bot, cid, uid)) else r
            return r
        authority._wk_co = True
        wupgrade.authority = authority
    if not getattr(P.role_of, "_wk_co", False):
        old_r = P.role_of

        async def role_of(bot, cid, uid):
            r = await old_r(bot, cid, uid)
            if r in (None, "admin", "senior") and is_co(cid, uid):
                return "owner" if wowners.present(await wowners.member(bot, cid, uid)) else r
            return r
        role_of._wk_co = True
        P.role_of = role_of
    _hook_app()


# ---------------- the commands ----------------
async def _rank(bot, cid, uid):
    """3 = maker, assistant, creator of the group, main owner · 2 = owner+ · 0 = nobody for these commands"""
    import wowners, wstaff
    if uid == (wowners.APP or APP).get("OWNER") or wstaff.is_staff(uid):
        return 3
    cm = await wowners.member(bot, cid, uid)
    if not wowners.present(cm):
        return 0
    row = wowners.current(cid)
    if cm.status == "creator" or (row and row["user_id"] == uid):
        return 3
    return 2 if is_plus(cid, uid) else 0


def _name(u):
    return re.sub(r"[<>&]", "", ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip())[:40] or str(u.id)


def _link(uid, name):
    return '<a href="tg://user?id=%d">\u2068%s\u2069</a>' % (uid, name)


async def _say(m, text, keep=30):
    try:
        r = await m.reply(text, parse_mode="HTML", disable_notification=True)
    except Exception:
        return
    if keep:
        async def bye():
            await asyncio.sleep(keep)
            for mid in (r.message_id, m.message_id):
                try:
                    await m.bot.delete_message(m.chat.id, mid)
                except Exception:
                    pass
        t = asyncio.get_running_loop().create_task(bye())
        _T.add(t); t.add_done_callback(_T.discard)


_T = set()


async def on_text(m):
    """True = it was one of these commands and it is done"""
    tx = (m.text or "").strip().replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    if len(tx) > 80 or "مالک" not in tx:
        return False
    mt = RX.fullmatch(re.sub(r"\s+", " ", tx))
    if not mt or m.from_user is None:
        return False
    import wowners
    app = wowners.APP or APP
    _hook_app()
    bot, cid, me = m.bot, m.chat.id, m.from_user.id
    cmd, arg = mt.group(1), (mt.group(2) or "").strip()
    if cmd.startswith("لیست"):
        if not (await _rank(bot, cid, me) or is_co(cid, me) or await P.role_of(bot, cid, me)):
            return False
        with _db() as c:
            rows = [tuple(r) for r in c.execute("select user_id, plus, name from wk_owners where chat_id=? order by plus desc, ts", (cid,)).fetchall()]
        return await _say(m, "👑 <b>مالکان این گروپ در واخان</b>\n" + ("\n".join("%s %s" % ("مالک+" if p else "مالک", _link(u, n or str(u))) for u, p, n in rows) if rows else "هنوز کسی تعیین نشده است."), 60) or True
    plus = cmd.startswith("تنظیم") and cmd.endswith("+")
    remove = cmd.startswith("حذف")
    target = None
    if m.reply_to_message is not None or arg:
        try:
            target, _rest = await app["target_of"](m, arg)
        except Exception:
            target = None
    if target is None:
        if not remove and not arg and m.reply_to_message is None:
            return False                                   # the old title command
        return await _say(m, "روی پیام شخص ریپلای کن یا آیدی عددی‌اش را بعد از دستور بنویس.") or True
    rank = await _rank(bot, cid, me)
    cm = await wowners.member(bot, cid, target.id)
    row = wowners.current(cid)
    main = bool(cm and cm.status == "creator") or bool(row and row["user_id"] == target.id)
    if main and not remove:
        return False                                       # the title of the main owner: wupgrade's command
    if not rank:
        return await _say(m, "این دستور برای مالک اصلی گروپ، مالک+ و تیم واخان است.") or True
    if not app["active"](app["group"](cid)) and rank < 3:
        return await _say(m, "اشتراک این گروپ فعال نیست.") or True
    if main:
        return await _say(m, "مالک اصلی گروپ برداشته نمی‌شود.") or True
    now = owners(cid)
    if remove:
        if target.id not in now:
            return await _say(m, "این شخص مالک نیست.") or True
        if rank < 3 and (now[target.id] or target.id == me):
            return await _say(m, "مالک+ را فقط مالک اصلی گروپ یا تیم واخان برمی‌دارد.") or True
        with _db() as c:
            c.execute("delete from wk_owners where chat_id=? and user_id=?", (cid, target.id))
        _C.pop(cid, None)
        app["logit"](cid, target.id, "cmd:owner-", str(me))
        return await _say(m, "✅ %s دیگر مالک این گروپ نیست." % _link(target.id, _name(target)), 0) or True
    if getattr(target, "is_bot", False) or target.id == app["ME"]["id"]:
        return await _say(m, "ربات مالک نمی‌شود.") or True
    if not wowners.present(cm):
        return await _say(m, "این شخص باید عضو همین گروپ باشد.") or True
    if plus and rank < 3:
        return await _say(m, "مالک+ را فقط مالک اصلی گروپ یا تیم واخان تعیین می‌کند.") or True
    if rank < 3 and now.get(target.id):
        return await _say(m, "این شخص مالک+ است؛ فقط مالک اصلی گروپ یا تیم واخان تغییرش می‌دهد.") or True
    if target.id not in now and len(now) >= MAX:
        return await _say(m, "این گروپ %d مالک دارد؛ اول یکی را بردار." % MAX) or True
    with _db() as c:
        c.execute("insert into wk_owners(chat_id, user_id, plus, name, actor, ts) values(?,?,?,?,?,?) on conflict(chat_id, user_id) do update set plus=excluded.plus, name=excluded.name, actor=excluded.actor, ts=excluded.ts",
                  (cid, target.id, 1 if plus else 0, _name(target), me, int(time.time())))
    _C.pop(cid, None)
    app["logit"](cid, target.id, "cmd:owner+" if plus else "cmd:owner", str(me))
    return await _say(m, "👑 %s %s این گروپ شد.%s" % (_link(target.id, _name(target)), "<b>مالک+</b>" if plus else "<b>مالک</b>", "\nاو می‌تواند مالک و ارشد تعیین کند." if plus else ""), 0) or True


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    hook()
    old = panel.handle_text
    if not getattr(old, "_wk_owners", False):
        async def handle_text(m):
            try:
                if await on_text(m):
                    return True
            except Exception as e:  # noqa: BLE001
                P._log("owners: %s %s" % (type(e).__name__, str(e)[:80]))
            return await old(m)
        handle_text._wk_owners = True
        for k in ("_wk_teach",):
            if getattr(old, k, False):
                setattr(handle_text, k, True)
        panel.handle_text = handle_text
    try:
        app["log"].info("owners rev %d ready", REV)
    except Exception:
        pass
