#@@ people
def _seen_person(uid, name="", username="", how="app"):
    """everybody who started the bot or opened the app, for the staff page «کاربران ربات»; written at most once a minute per person"""
    now = time.time()
    if now - _SEENP.get(uid, 0) < 60:
        return
    if len(_SEENP) > 5000:
        _SEENP.clear()
    _SEENP[uid] = now
    try:
        with B.db() as c:
            c.execute("insert into wk_people(user_id, name, username, first, last, how) values(?,?,?,?,?,?) on conflict(user_id) do update set "
                      "name=case when excluded.name!='' then excluded.name else name end, username=case when excluded.name!='' then excluded.username else username end, "
                      "last=excluded.last, how=case when how='start' or excluded.how='start' then 'start' else 'app' end",
                      (int(uid), re.sub(r"[<>&]", "", name or "")[:60], (username or "")[:40], int(now), int(now), how))
    except Exception as e:
        _log("people: %s" % type(e).__name__)


_SEENP = {}


def _tables():
    with B.db() as c:
        c.execute("create table if not exists wk_people(user_id integer primary key, name text default '', username text default '', first integer, last integer, how text default 'app')")
#@@ start
async def _start_seen(bot, chat_id):
    """/start in the private chat: the person is noted with name (asked from Telegram once, in the background)"""
    try:
        if chat_id > 0:
            ch = await asyncio.wait_for(bot.get_chat(chat_id), 8)
            _seen_person(chat_id, ((ch.first_name or "") + " " + (ch.last_name or "")).strip(), ch.username or "", "start")
    except Exception:
        _SEENP.pop(chat_id, None)
        _seen_person(chat_id, "", "", "start")


async def _menu_for_chat(bot, chat_id):
#@@ admins
async def api_staff_people(req):
    """staff only: who started the bot or opened the app, newest first, 40 at a time; the page asks again every 5 seconds"""
    u = await _user(req)
    if not await _is_staff(u["id"]):
        raise web.HTTPForbidden()
    q = (req.query.get("q") or "").strip().lstrip("@")[:40].lower()
    try:
        off = max(0, min(100000, int(req.query.get("off") or 0)))
    except Exception:
        off = 0
    import datetime
    now = int(time.time())
    with B.db() as c:
        tot = c.execute("select count(*), sum(last>=?), sum(first>=?) from wk_people", (now - 86400, now - 86400)).fetchone()
        sel = "select user_id, name, username, first, last, how from wk_people "
        if q and q.isdigit():
            cur = c.execute(sel + "where user_id=?", (int(q),))
        elif q:
            like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            cur = c.execute(sel + "where name like ? escape '\\' or username like ? escape '\\' order by last desc limit 41 offset ?", (like, like, off))
        else:
            cur = c.execute(sel + "order by last desc limit 41 offset ?", (off,))
        rows = [tuple(r) for r in cur]
    out = []
    for i, nm, un, first, last, how in rows[:40]:
        d = datetime.datetime.utcfromtimestamp(int(last) + 16200)      # Kabul time: the staff page belongs to no group
        dd = (datetime.datetime.utcfromtimestamp(now + 16200).date() - d.date()).days
        when = ("امروز" if dd == 0 else "دیروز" if dd == 1 else "%d/%02d/%02d" % _g2j(d.year, d.month, d.day)) + " " + d.strftime("%H:%M")
        out.append({"uid": int(i), "name": nm or (("@" + un) if un else str(i)), "username": un or "", "pic": _pic_v(int(i), 300), "when": when,
                    "new": int(first) >= now - 86400, "start": how == "start"})
    return J({"total": int(tot[0] or 0), "day": int(tot[1] or 0), "new": int(tot[2] or 0), "rows": out, "more": len(rows) > 40, "off": off})


TG_RIGHTS = (("can_delete_messages", "پاک کردن پیام"), ("can_restrict_members", "بن و سکوت"), ("can_pin_messages", "سنجاق پیام"), ("can_invite_users", "دعوت با لینک"),
             ("can_manage_video_chats", "مدیریت ویس‌چت"), ("can_change_info", "تغییر نام و عکس گروپ"), ("can_promote_members", "ادمین کردن دیگران"))
TG_OWNER_ONLY = ("can_change_info", "can_promote_members")      # a senior admin may not hand these out


def _pic_v(uid, fresh=0):
    """address of a person's picture that changes when the picture does; fresh = seconds after which Telegram is asked again (in the background)"""
    u = _user_pic(uid)
    v = _UPIC.get(uid)
    if not u:
        if fresh and v and v[0] - time.time() < 600 - fresh:
            _spawn(("up", uid), _pic_fetch(uid))
        return ""
    if v and v[1]:
        import zlib
        u += "?v=%x" % (zlib.crc32(v[1][:4096]) ^ len(v[1]))
        if fresh and v[0] - time.time() < 21600 - fresh:
            _spawn(("up", uid), _pic_fetch(uid))
    return u


async def api_admins(req):
    """the admins of one group as they are NOW: the page asks every 5 seconds. One call to Telegram for the list; pictures are looked at again every 30 seconds."""
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    lang = _pref_lang(uid) or _lang(cid)
    bot = _bot()
    mp = await _fresh_admins(cid)
    rights, role = await P.rights_of(bot, cid, uid)
    me = mp.get((P.APP.get("ME") or {}).get("id")) if mp else None
    sen = set(g["s"].get("seniors") or [])
    today0 = int((time.time() + B.KABUL) // 86400 * 86400 - B.KABUL)
    did = {}
    try:
        with B.db() as c:
            for r in c.execute("select actor, kind, count(distinct victim) from wk_abm_ev where chat_id=? and ts>=? group by actor, kind", (cid, today0)):
                did.setdefault(int(r[0]), {})[r[1]] = int(r[2])
    except Exception:
        pass
    out = []
    for a in (mp or {}).values():
        if a.user.is_bot:
            continue
        owner = getattr(a.status, "value", a.status) == "creator"
        try:
            br, _r = await P.rights_of(bot, cid, a.user.id)
        except Exception:
            br = set()
        out.append({"id": a.user.id, "name": ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()[:40] or str(a.user.id), "username": a.user.username or "",
                    "pic": _pic_v(a.user.id, 30), "owner": owner, "senior": a.user.id in sen, "safe": bool(getattr(a, "can_be_edited", False)),
                    "title": getattr(a, "custom_title", None) or "", "rights": sorted(br), "tg": {k: bool(owner or getattr(a, k, False)) for k, _fa in TG_RIGHTS},
                    "did": did.get(a.user.id, {})})
    out.sort(key=lambda x: (not x["owner"], not x["senior"], not x["safe"], x["name"]))
    boss = role in ("owner", "developer", "assistant")
    return J({"admins": out, "can_grant": bool(P.can_grant(role)), "is_owner": boss, "me": uid,
              "bot": {k: bool(me is not None and getattr(me, k, False)) for k, _fa in TG_RIGHTS},
              "tgr": [[k, await _t(fa, lang)] + ([1] if k in TG_OWNER_ONLY else []) for k, fa in TG_RIGHTS]})


# ---------------- api: admins (rights / senior / demote) ----------------
#@@ tg
    if act == "tg":
        # one of Telegram's own rights of an admin the bot appointed. The bot can only hand out what it has itself.
        r = str(d.get("right", ""))
        if r not in dict(TG_RIGHTS):
            return J({"ok": False, "error": "bad_value"}, 400)
        if r in TG_OWNER_ONLY and role not in ("owner", "developer", "assistant"):
            return J({"ok": False, "error": "owner_only"}, 403)
        on = d.get("value") in (1, True, "1", "true")
        cm = (await _fresh_admins(cid) or {}).get(target)
        if cm is None or getattr(cm.status, "value", cm.status) != "administrator" or not getattr(cm, "can_be_edited", False):
            return J({"ok": False, "error": "not_bot_promoted"}, 400)
        me = await P._me(bot, cid, fresh=True)
        if me is None or not getattr(me, "can_promote_members", False):
            return J({"ok": False, "error": "bot_no_promote"}, 400)
        if on and not getattr(me, r, False):
            return J({"ok": False, "error": "bot_lacks"}, 400)
        import wrank
        new = {k: bool(getattr(cm, k, False)) and bool(getattr(me, k, False)) for k in wrank.ALL_RIGHTS}
        new[r] = bool(on)
        new["can_manage_chat"] = True                    # stays an admin even with every switch off
        ok, res = await P.api(bot, "promoteChatMember", chat_id=cid, user_id=target, **new)
        if not ok:
            _log("tg right: %s" % str(res)[:80])
            return J({"ok": False, "error": "tg_refused"}, 400)
        title = getattr(cm, "custom_title", None)
        if title:
            await P.api(bot, "setChatAdministratorCustomTitle", chat_id=cid, user_id=target, custom_title=title)
        P._ADMS.pop(cid, None)
        P._MEM.pop((cid, target), None)
        P.APP["logit"](cid, target, "panel", "حق تلگرام %s: %s (%d)" % (dict(TG_RIGHTS)[r], "داد" if on else "گرفت", uid))
        return J({"ok": True, "v": 1 if on else 0})
    if act == "senior":
