"""wreply — automatic replies: «پاسخ کلمه = جواب» (| = several, one at random; {نام} {گروپ}), «پاسخ هرجا …» matches anywhere,
reply to a sticker/photo/gif/voice/video/audio/file/video note with «پاسخ کلمه» to answer with that media; «حذف پاسخ کلمه»;
«پاسخ‌ها» = private list with delete buttons and an on/off switch. Needs the «تنظیمات» right. 100 per group, 10 s per keyword.
Setting s["replies"] (default on). Installed by wpanel."""
import json
import random
import re
import time

P = None
APP = {}
ADD_RX = re.compile(r"^[/!]?(?:پاسخ|افزودن پاسخ|تنظیم پاسخ)\s+(?:(هرجا|هر جا)\s+)?(.{1,40}?)\s*$")
DEL_RX = re.compile(r"^[/!]?(?:حذف پاسخ|پاک کردن پاسخ|پاکسازی پاسخ)\s+(.{1,40})$")
LIST_RX = re.compile(r"^[/!]?(پاسخ‌ها|پاسخها|پاسخ ها|لیست پاسخ|لیست پاسخ‌ها|لیست پاسخها|پاسخ خودکار|پاسخ‌های خودکار)(?:@\w+)?$")
MEDIA = [("sticker", "sendSticker", "sticker", "استیکر"), ("animation", "sendAnimation", "animation", "گیف"), ("photo", "sendPhoto", "photo", "عکس"),
         ("video", "sendVideo", "video", "فیلم"), ("voice", "sendVoice", "voice", "ویس"), ("audio", "sendAudio", "audio", "آهنگ"),
         ("video_note", "sendVideoNote", "video_note", "ویدیو مسیج"), ("document", "sendDocument", "document", "فایل")]
KIND_FA = {k: fa for k, _, _, fa in MEDIA}
MAX = 100
PAGE = 8
_CACHE = {}        # cid -> (ts, [rows])
_RATE = {}
PUNCT = "؟?!.,،؛;:…~ـ"


def _db():
    return APP["db"]()


def _tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_reply(id integer primary key autoincrement, chat_id integer, key text, mode text default 'exact',
            kind text default 'text', body text default '[]', file_id text default '', caption text default '', by integer default 0, ts integer);
        create unique index if not exists wk_reply_key on wk_reply(chat_id, key);
        """)


def norm_key(t):
    t = P._norm(t).lower().strip(PUNCT + " ")
    return re.sub(r"\s+", " ", t)


def rows(cid):
    v = _CACHE.get(cid)
    if v and time.time() - v[0] < 600:
        return v[1]
    with _db() as c:
        c.row_factory = __import__("sqlite3").Row
        rs = [dict(r) for r in c.execute("select * from wk_reply where chat_id=? order by id desc", (cid,)).fetchall()]
    _CACHE[cid] = (time.time(), rs)
    return rs


def _drop(cid):
    _CACHE.pop(cid, None)


def _is_command(key):
    if P._bot_cmd(key):
        return True
    for rx in (P.HELP_RX, P.SET_RX, P.LOCK_RX, P.LOCKS_RX, P.LIST_RX, P.CLEAR_RX, P.DELN_RX, P.RIGHT_RX, P.CONF_RX, P.NIGHT_RX, LIST_RX, ADD_RX, DEL_RX):
        if rx.match(key):
            return True
    try:
        import wreport, wnewbie, wtrans, wremind, wtag
        for rx in (wreport.REP_RX, wnewbie.OK_RX, wtrans.TR_RX, wremind.REM_RX, wtag.TAG_RX):
            if rx.match(key):
                return True
    except Exception:
        pass
    return False


def _media_of(r):
    for attr, method, field, fa in MEDIA:
        v = getattr(r, attr, None)
        if v:
            fid = v[-1].file_id if isinstance(v, list) else v.file_id
            return attr, fid
    return None, None


async def handle_text(m):
    """admin commands; True = consumed. Works on the raw text (answers may be long and keep their lines)"""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    raw = m.text or ""
    if len(raw) > 1200:
        return False
    head, eq, rest = raw.partition("=")
    head = P._norm(head)
    if not head:
        return False
    mt_list = LIST_RX.match(head) if not eq else None
    mt_del = DEL_RX.match(head) if not eq else None
    mt_add = None if (mt_list or mt_del) else ADD_RX.match(head)
    if not (mt_list or mt_del or mt_add):
        return False
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    if mt_add and not eq:
        r = m.reply_to_message
        kind, fid = _media_of(r) if r is not None else (None, None)
        if not kind:
            return False          # «پاسخ بده» etc. in a normal chat: not a command
    await APP["_del"](bot, cid, m.message_id)
    if "settings" not in rights:
        await P.toast(bot, cid, u.id, "%s پاسخ خودکار حق «تنظیمات» می‌خواهد؛ مالک یا ارشد می‌تواند بدهد." % P.E("no", "⛔"))
        return True
    if mt_list:
        txt, kb = page(cid, 0)
        await P.show(bot, cid, u.id, txt, kb, page="rp", home="s")
        return True
    if mt_del:
        key = norm_key(mt_del.group(1))
        with _db() as c:
            n = c.execute("delete from wk_reply where chat_id=? and key=?", (cid, key)).rowcount
        _drop(cid)
        await P.toast(bot, cid, u.id, ("%s پاسخ %s پاک شد." if n else "%s پاسخی به نام %s نبود.") % (P.E("trash" if n else "no", "🗑"), P._c(key)))
        if n:
            APP["logit"](cid, u.id, "reply:del", key)
        return True
    key = norm_key(mt_add.group(2))
    mode = "any" if mt_add.group(1) else "exact"
    if not key or len(key) < 2:
        await P.toast(bot, cid, u.id, "%s کلمه دست‌کم 2 حرف باشد." % P.E("no", "⛔"))
        return True
    if _is_command(key):
        await P.toast(bot, cid, u.id, "%s %s دستور ربات است؛ کلمهٔ دیگری بگذار." % (P.E("no", "⛔"), P._c(key)))
        return True
    existing = {r["key"] for r in rows(cid)}
    if key not in existing and len(existing) >= MAX:
        await P.toast(bot, cid, u.id, "%s سقف %d پاسخ پر است؛ اول یکی را با %s پاک کن." % (P.E("no", "⛔"), MAX, P._c("پاسخ‌ها")))
        return True
    if eq:
        answers = [a.strip()[:1000] for a in rest.strip().split("|") if a.strip()][:10]
        if not answers:
            await P.toast(bot, cid, u.id, "%s بعد از = جواب را بنویس." % P.E("no", "⛔"))
            return True
        kind, fid, body, what = "text", "", json.dumps(answers, ensure_ascii=False), ("%d جواب، تصادفی" % len(answers) if len(answers) > 1 else "")
    else:
        r = m.reply_to_message
        kind, fid = _media_of(r)
        body, what = "[]", "با %s" % KIND_FA[kind]
    cap = ((m.reply_to_message.caption or "") if kind != "text" and m.reply_to_message is not None else "")[:900]
    with _db() as c:
        c.execute("insert or replace into wk_reply(chat_id, key, mode, kind, body, file_id, caption, by, ts) values(?,?,?,?,?,?,?,?,?)",
                  (cid, key, mode, kind, body, fid, cap, u.id, int(time.time())))
    _drop(cid)
    APP["logit"](cid, u.id, "reply:add", key)
    await P.toast(bot, cid, u.id, "%s پاسخ %s %sثبت شد.%s" % (P.E("ok", "✅"), P._c(key), (what + " ") if what else "",
                                                              "\n<i>هر جای پیام بیاید جواب می‌گیرد.</i>" if mode == "any" else ""))
    return True


def _fill(t, m):
    name = (m.from_user.first_name or "") if m.from_user else ""
    title = getattr(m.chat, "title", "") or ""
    return t.replace("{نام}", name).replace("{name}", name).replace("{گروپ}", title).replace("{group}", title)


def match(cid, tx):
    t = norm_key(tx)
    if not t:
        return None
    padded = " %s " % re.sub(r"[%s]" % re.escape(PUNCT), " ", t)
    for r in rows(cid):
        if r["mode"] == "exact" and t == r["key"]:
            return r
    for r in rows(cid):
        if r["mode"] == "any" and " %s " % r["key"] in re.sub(r"\s+", " ", padded):
            return r
    return None


async def trigger(m, tx):
    """answer a keyword; never consumes the message"""
    cid = m.chat.id
    g = APP["group"](cid)
    if not g["s"].get("replies", 1) or not rows(cid):
        return False
    r = match(cid, tx)
    if not r:
        return False
    k = (cid, r["key"])
    if time.time() - _RATE.get(k, 0) < 10:
        return False
    _RATE[k] = time.time()
    if len(_RATE) > 5000:
        _RATE.clear()
    rp = {"message_id": m.message_id, "allow_sending_without_reply": True}
    if r["kind"] == "text":
        answers = json.loads(r["body"] or "[]")
        if not answers:
            return False
        ok, res = await P.api(m.bot, "sendMessage", chat_id=cid, text=_fill(random.choice(answers), m)[:4000], reply_parameters=rp,
                              link_preview_options={"is_disabled": True})
    else:
        method, field = next((mt, f) for a, mt, f, _ in MEDIA if a == r["kind"])
        params = {field: r["file_id"], "reply_parameters": rp}
        if r.get("caption") and r["kind"] not in ("sticker", "video_note"):
            params["caption"] = _fill(r["caption"], m)
        ok, res = await P.api(m.bot, method, chat_id=cid, **params)
    if not ok:
        P._log("reply %s: %s" % (r["key"], res))
    return ok


def page(cid, pg):
    rs = rows(cid)
    s = APP["group"](cid)["s"]
    on = bool(s.get("replies", 1))
    E, B = P.E, P.B
    pages = max(1, (len(rs) + PAGE - 1) // PAGE)
    pg = max(0, min(pg, pages - 1))
    lines = ["%s\n%s <b>پاسخ‌های خودکار</b> · %d از %d" % (P._crumb("تنظیمات", "پاسخ خودکار"), E("chat", "💬"), len(rs), MAX), ""]
    if not rs:
        lines.append("هنوز پاسخی نیست.")
    for r in rs[pg * PAGE:(pg + 1) * PAGE]:
        if r["kind"] == "text":
            n = len(json.loads(r["body"] or "[]"))
            what = "%d جواب، تصادفی" % n if n > 1 else "متن"
        else:
            what = KIND_FA.get(r["kind"], r["kind"])
        if r["mode"] == "any":
            what += " · هر جای پیام"
        lines.append("%s — <i>%s</i>" % (P._c(r["key"]), what))
    lines += ["", "<i>تازه: «پاسخ کلمه = جواب» · ریپلای روی استیکر یا عکس: «پاسخ کلمه»</i>"]
    kb, row = [], []
    for r in rs[pg * PAGE:(pg + 1) * PAGE]:
        row.append(B(r["key"][:24], "wp:A:d:%d:%d" % (r["id"], pg), None, "trash"))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    if pages > 1:
        nav = []
        if pg > 0:
            nav.append(B("قبلی", "wp:A:p:%d" % (pg - 1)))
        nav.append(B("%d / %d" % (pg + 1, pages), "wp:0", None))
        if pg < pages - 1:
            nav.append(B("بعدی", "wp:A:p:%d" % (pg + 1)))
        kb.append(nav)
    kb.append([B("پاسخ‌ها: %s" % ("روشن" if on else "خاموش"), "wp:A:t:%d" % pg, "success" if on else "danger", "chat")])
    kb += P._nav(home="s", back="wp:s")
    return "\n".join(lines), P.KB(kb)


async def on_callback(q, cid, uid, parts, rights):
    bot = q.bot
    act = parts[2] if len(parts) > 2 else "p"
    if act != "p" and "settings" not in rights:
        return await q.answer("حق تنظیمات نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
    pg = 0
    if act == "d":
        rid, pg = int(parts[3]), int(parts[4])
        with _db() as c:
            row = c.execute("select key from wk_reply where id=? and chat_id=?", (rid, cid)).fetchone()
            c.execute("delete from wk_reply where id=? and chat_id=?", (rid, cid))
        _drop(cid)
        if row:
            APP["logit"](cid, uid, "reply:del", row[0])
        await q.answer("پاک شد" if row else "قبلاً پاک شده")
    elif act == "t":
        pg = int(parts[3]) if len(parts) > 3 else 0
        g = APP["group"](cid)
        on = bool(g["s"].get("replies", 1))
        P._apply(cid, uid, "پاسخ خودکار %s" % ("خاموش" if on else "روشن"), lambda s: s.__setitem__("replies", 0 if on else 1))
        await q.answer("خاموش شد" if on else "روشن شد")
    else:
        pg = int(parts[3]) if len(parts) > 3 else 0
        await q.answer()
    txt, kb = page(cid, pg)
    await P.show(bot, cid, uid, txt, kb, page="rp")


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
