"""wreview — porn removals go to the log channel as a hidden (spoiler) card with «درست بود» / «اشتباه بود».
Wrong → the member's punishment is lifted and the media is marked clean in that group (wakhan_clean_media).
Right → a human label (wakhan_moderation_labels) so the same media is removed at once next time.
Hooks wexceptions._enforce_media; nothing else changes. Installed by wpanel."""
import asyncio
import html
import json
import re
import time

P = None
APP = {}
RECENT = {}          # (cid, uid) -> ts of the last card (wlog skips its own porn line)
ACT_FA = {"mute": "سکوت %d ساعت", "ban": "بن", "kick": "اخراج", "warn": "اخطار", "delete": "فقط پاک شد", "del": "فقط پاک شد"}


def _h(x):
    return html.escape(str(x), quote=False)


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.execute("create table if not exists wk_review(id integer primary key autoincrement, chat_id integer, user_id integer, name text, keys text, "
                  "uniq text, action text, ts integer, status text default 'open', actor text default '', log_chat integer, log_mid integer)")


def _pick(m):
    """(method, field, file_id, spoiler_ok) to show the removed media again"""
    if getattr(m, "photo", None):
        return "sendPhoto", "photo", m.photo[-1].file_id
    for attr, method in (("video", "sendVideo"), ("animation", "sendAnimation")):
        v = getattr(m, attr, None)
        if v:
            return method, attr, v.file_id
    for attr in ("sticker", "video_note", "document"):
        v = getattr(m, attr, None)
        th = getattr(v, "thumbnail", None) if v else None
        if th:
            return "sendPhoto", "photo", th.file_id
    return None


def caption(d, title):
    E = P.E
    hours = int(APP["group"](d["chat_id"])["s"].get("porn_mute_hours", 24) or 24)
    act = ACT_FA.get(d["action"], d["action"] or "—")
    act = act % hours if "%d" in act else act
    lines = ["%s <b>%s</b> · %s" % (E("antiporn", "🔞"), "پورن پاک شد" if d["status"] == "open" else "بازبینی شد", _h(title)),
             "%s <a href=\"tg://user?id=%d\">%s</a> <code>%d</code>" % (E("id", "🪪"), d["user_id"], _h(d["name"]), d["user_id"]),
             "%s کار ربات: <b>%s</b>" % (E("mute", "⚖️"), act)]
    if d["status"] == "ok":
        lines += ["", "✅ <b>درست بود</b> · توسط %s" % _h(d["actor"]), "همین رسانه دوباره بیاید، بدون بررسی فوری پاک می‌شود."]
    elif d["status"] == "no":
        lines += ["", "❌ <b>اشتباه بود</b> · توسط %s" % _h(d["actor"]), "✅ کار ربات برگشت (سکوت یا بن برداشته شد)", "✅ این رسانه در این گروپ دیگر پاک نمی‌شود"]
    return "\n".join(lines)


def kb(d):
    if d["status"] != "open":
        return {"inline_keyboard": []}
    return P.KB([[P.B("درست بود", "wp:V:ok:%d" % d["id"], "success", "ok"), P.B("اشتباه بود", "wp:V:no:%d" % d["id"], "danger", "no")]])


def _row(rid):
    with _db() as c:
        c.row_factory = __import__("sqlite3").Row
        r = c.execute("select * from wk_review where id=?", (rid,)).fetchone()
    return dict(r) if r else None


async def card(bot, m, g, keys):
    try:
        s = g["s"]
        ch = s.get("log_chat")
        import wlog
        if not ch or not wlog.cats(s).get("prot"):
            return
        u = m.from_user
        name = re.sub(r"[<>&]", "", u.first_name or "")[:28] or str(u.id)
        with _db() as c:
            rid = c.execute("insert into wk_review(chat_id, user_id, name, keys, uniq, action, ts, log_chat) values(?,?,?,?,?,?,?,?)",
                            (g["id"], u.id, name, json.dumps(keys), keys[0][1] if keys else "", s.get("porn_action") or "mute", int(time.time()), ch)).lastrowid
        RECENT[(g["id"], u.id)] = time.time()
        d = _row(rid)
        title = re.sub(r"[<>&]", "", getattr(m.chat, "title", "") or "")[:40]
        cap, mk = caption(d, title), kb(d)
        pick = _pick(m)
        ok, res = False, None
        if pick:
            method, field, fid = pick
            ok, res = await P.api(bot, method, chat_id=ch, **{field: fid}, caption=cap, parse_mode="HTML", has_spoiler=True,
                                  reply_markup=mk, disable_notification=True)
            if not ok and P._emoji_err(res):
                ok, res = await P.api(bot, method, chat_id=ch, **{field: fid}, caption=P._plain_text(cap), parse_mode="HTML", has_spoiler=True,
                                      reply_markup=P._plain_kb(mk), disable_notification=True)
        if not ok:
            ok, res = await P.api(bot, "sendMessage", chat_id=ch, text=P._plain_text(cap), parse_mode="HTML", reply_markup=P._plain_kb(mk),
                                  disable_notification=True)
            d["text_only"] = 1
        if ok and isinstance(res, dict) and res.get("message_id"):
            with _db() as c:
                c.execute("update wk_review set log_mid=? where id=?", (res["message_id"] * (-1 if d.get("text_only") else 1), rid))
    except Exception as e:
        P._log("review card: %s" % e)


async def _redraw(bot, d):
    title = ""
    try:
        title = re.sub(r"[<>&]", "", (await bot.get_chat(d["chat_id"])).title or "")[:40]
    except Exception:
        pass
    cap, mk = P._plain_text(caption(d, title)), kb(d)
    mid = d["log_mid"] or 0
    if mid < 0:
        await P.api(bot, "editMessageText", chat_id=d["log_chat"], message_id=-mid, text=cap, parse_mode="HTML", reply_markup=mk)
    elif mid:
        await P.api(bot, "editMessageCaption", chat_id=d["log_chat"], message_id=mid, caption=cap, parse_mode="HTML", reply_markup=mk)


async def on_callback(q):
    bot, u = q.bot, q.from_user
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    d = _row(int(parts[3])) if len(parts) > 3 and parts[3].isdigit() else None
    if not d or act not in ("ok", "no"):
        return await q.answer("پیدا نشد.")
    cid = d["chat_id"]
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None or not ({"ban", "mute", "settings"} & set(rights)):
        return await q.answer("فقط مدیرانی که حق بن، سکوت یا تنظیمات دارند.", show_alert=True)
    if d["status"] != "open":
        await q.answer("قبلاً بازبینی شده.")
        return await _redraw(bot, d)
    keys = [tuple(k) for k in json.loads(d["keys"] or "[]")]
    actor = re.sub(r"[<>&]", "", u.first_name or "")[:28] or str(u.id)
    now = int(time.time())
    with _db() as c:
        if act == "ok":
            for kind, asset in keys:
                c.execute("insert into wakhan_moderation_labels values(?,?,?,?,?) on conflict(scope,k) do update set label=excluded.label,actor=excluded.actor,ts=excluded.ts",
                          (cid, kind + ":" + asset, "sexual", u.id, now))
        else:
            for kind, asset in keys:
                c.execute("insert into wakhan_clean_media values(?,?,?,?,?) on conflict(scope,kind,asset) do update set actor=excluded.actor,ts=excluded.ts",
                          (cid, kind, asset, u.id, now))
                c.execute("delete from wakhan_moderation_labels where scope=? and k=?", (cid, kind + ":" + asset))
            if d["uniq"]:
                try:
                    col = c.execute("pragma table_info(bad_media)").fetchall()[0][1]
                    c.execute("delete from bad_media where %s=?" % col, (d["uniq"],))
                except Exception:
                    pass
        c.execute("update wk_review set status=?, actor=? where id=?", (act, actor, d["id"]))
    if act == "no":
        try:
            if d["action"] == "ban":
                await bot.unban_chat_member(cid, d["user_id"], only_if_banned=True)
            elif d["action"] in ("mute", None, ""):
                await APP["unrestrict"](bot, cid, d["user_id"])
        except Exception as e:
            P._log("review undo: %s" % e)
        try:
            await APP["notice"](bot, cid, "%s پیام <b>%s</b> اشتباهی پاک شده بود؛ %s" % (
                P.E("ok", "✅"), _h(d["name"]), "بنش برداشته شد." if d["action"] == "ban" else "سکوتش برداشته شد." if d["action"] == "mute" else "ببخشید."), 30)
        except Exception:
            pass
    APP["logit"](cid, u.id, "review:" + act, str(d["user_id"]))
    d.update(status=act, actor=actor)
    await q.answer("ثبت شد")
    await _redraw(bot, d)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
    try:
        import wexceptions as E
        if getattr(E._enforce_media, "_wk_review", False):
            return
        orig = E._enforce_media

        async def wrapped(bot, m, g, med, hits, keys=None, sexual_score=None, category="sexual"):
            keys_ = keys or E.media_keys(m)
            res = await orig(bot, m, g, med, hits, keys, sexual_score, category)
            if res is True and category == "sexual" and m.from_user is not None:
                asyncio.get_running_loop().create_task(card(bot, m, APP["group"](g["id"]), [list(k) for k in keys_]))
            return res
        wrapped._wk_review = True
        E._enforce_media = wrapped
    except Exception as e:
        P._log("review hook: %s" % e)
