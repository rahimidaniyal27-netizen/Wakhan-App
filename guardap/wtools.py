"""WAKHAN Guard — cleaning, limits and tools for the admins (30.12.2026).
  «حذف 10 دقیقه» · «حذف 2 ساعت» · «حذف پیام‌هایش» (reply) · «بن پاک» (reply) · «بن پاک روشن / خاموش» · «پاکسازی خودکار 03:00» (up to 5 times a day) ·
  «پاکسازی خودکار رسانه 03:00» · «پاکسازی دیلیت اکانت» · «پاکسازی ربات‌ها» · «قفل گروپ 2 ساعت» · «لیمیت 10 در 30 دقیقه» · «آمار 10 نفر» ·
  «آمار خودکار 23:00» · «لینک جدید» · «ادمین ناشناس روشن» · «اد اجباری 3 برای 1 روز» · five new locks (متن، پیام طولانی، دستور، ویدیو مسیج، استیکر متحرک)
Which messages can be deleted: a bot is not told what was written before it came, so it keeps the numbers (never the words) of the messages of the last
47 hours; a whisper and the pinned message are never deleted."""
import asyncio, json, re, secrets, time
from collections import deque
import wkx as X

P = None
APP = {}
KEEP = 47 * 3600
BUF, KIND, BOTS, PINS = [], {}, {}, set()
LIM, LIMSAID, GROUP1, JOBS = {}, {}, {}, {}
_S = {"prune": 0}
NEWLK = [("command", "دستور", "text", 1), ("text", "متن", "text", 1), ("long", "پیام طولانی", "note", 1), ("vnote", "ویدیو مسیج", "video", 2), ("asticker", "استیکر متحرک", "sticker", 2)]
WORDS = {"دستور": "command", "دستورات": "command", "دستورها": "command", "اسلش": "command", "متن": "text", "نوشته": "text", "پیام طولانی": "long", "متن طولانی": "long", "متن بلند": "long",
         "ویدیو مسیج": "vnote", "ویدیومسیج": "vnote", "ویدیو گرد": "vnote", "فیلم گرد": "vnote", "استیکر متحرک": "asticker"}
LONG = 400
KFA = [("text", "متن"), ("photo", "عکس"), ("video", "فیلم"), ("voice", "ویس"), ("gif", "گیف"), ("sticker", "استیکر"), ("music", "آهنگ"), ("file", "فایل"), ("other", "دیگر")]
MEDIA = ("photo", "video", "voice", "gif", "sticker", "music", "file")
UNIT = {"دقیقه": 60, "دقه": 60, "ساعت": 3600, "روز": 86400}
DUR = r"(\d{1,4}) (دقیقه|دقه|ساعت|روز)"


def tables():
    with APP["db"]() as c:
        c.execute("create table if not exists wk_msgidx(chat_id integer, mid integer, user_id integer, ts integer, kind text, keep integer default 0, primary key(chat_id, mid)) without rowid")
        c.execute("create index if not exists wk_msgidx_ts on wk_msgidx(ts)")
        c.execute("create table if not exists wk_stat_kind(chat_id integer, day text, kind text, n integer default 0, primary key(chat_id, day, kind))")
        c.execute("create table if not exists wk_timer(chat_id integer, what text, due integer, data text, primary key(chat_id, what))")
        c.execute("create table if not exists wk_botseen(chat_id integer, user_id integer, name text, primary key(chat_id, user_id))")


# ---------------- what is seen ----------------
def kind_of(m):
    for a, k in (("photo", "photo"), ("animation", "gif"), ("video", "video"), ("video_note", "video"), ("voice", "voice"), ("audio", "music"), ("sticker", "sticker"), ("document", "file"), ("text", "text")):
        if getattr(m, a, None):
            return k
    for a in ("new_chat_members", "left_chat_member", "pinned_message", "new_chat_title", "new_chat_photo", "video_chat_started", "video_chat_ended", "video_chat_participants_invited"):
        if getattr(m, a, None):
            return "svc"
    return "other"


def seen(m):
    if getattr(m, "edit_date", None):
        return
    cid, k = m.chat.id, kind_of(m)
    via = getattr(m, "via_bot", None)
    BUF.append((cid, m.message_id, getattr(m.from_user, "id", 0) or 0, int(m.date.timestamp()), k, 1 if via is not None and via.id in P._whisper_bots() else 0))
    pm = getattr(m, "pinned_message", None)
    if pm is not None:
        PINS.add((cid, pm.message_id))                   # whatever was pinned once is never cleaned away
    for u in getattr(m, "new_chat_members", None) or []:
        if u.is_bot:
            BOTS[(cid, u.id)] = X.name(u)
    if k != "svc" and m.from_user is not None:
        q = (cid, X.now(cid).strftime("%Y-%m-%d"), k)
        KIND[q] = KIND.get(q, 0) + 1
    if len(BUF) > 4000:
        flush()


def flush():
    b, k, s, pn = list(BUF), list(KIND.items()), list(BOTS.items()), list(PINS)
    BUF.clear(), KIND.clear(), BOTS.clear(), PINS.clear()
    if not (b or k or s or pn):
        return
    with APP["db"]() as c:
        c.executemany("insert or ignore into wk_msgidx(chat_id, mid, user_id, ts, kind, keep) values(?,?,?,?,?,?)", b)
        c.executemany("insert into wk_stat_kind(chat_id, day, kind, n) values(?,?,?,?) on conflict(chat_id, day, kind) do update set n=n+excluded.n", [(*q, n) for q, n in k])
        c.executemany("insert or replace into wk_botseen(chat_id, user_id, name) values(?,?,?)", [(*q, n) for q, n in s])
        c.executemany("update wk_msgidx set keep=1 where chat_id=? and mid=?", pn)


# ---------------- deleting ----------------
def find(cid, since=0, uid=None, kinds=None):
    flush()
    q, a = "select mid from wk_msgidx where chat_id=? and keep=0 and ts>=?", [cid, max(int(since), int(time.time()) - KEEP)]
    if uid is not None:
        q += " and user_id=?"; a.append(uid)
    if kinds:
        q += " and kind in (%s)" % ",".join("?" * len(kinds)); a += list(kinds)
    with APP["db"]() as c:
        return [r[0] for r in c.execute(q + " order by mid desc", a).fetchall()]


async def wipe(bot, cid, mids):
    """-> how many are gone. The pinned message stays; numbers that are gone are forgotten"""
    ok, ch = await X.call(bot, "getChat", chat_id=cid)
    if not ok or not isinstance(ch, dict):               # not known what is pinned: nothing is deleted
        P._log("wipe %s: chat not read" % cid)
        return 0
    pin = (ch.get("pinned_message") or {}).get("message_id")
    mids, n = [x for x in mids if x != pin], 0
    for i in range(0, len(mids), 100):
        part = mids[i:i + 100]
        ok, res = await X.call(bot, "deleteMessages", chat_id=cid, message_ids=part)
        if ok:
            n += len(part)
        elif len(part) > 1 and "right" not in str(res).lower() and "admin" not in str(res).lower():
            for x in part:                                # one of them can not be deleted: one by one
                n += 1 if (await X.call(bot, "deleteMessage", chat_id=cid, message_id=x))[0] else 0
                await asyncio.sleep(.04)
        else:
            P._log("wipe %s: %s" % (cid, str(res)[:80]))
            return n
        with APP["db"]() as c:
            c.executemany("delete from wk_msgidx where chat_id=? and mid=?", [(cid, x) for x in part])
        await asyncio.sleep(.35)
    return n


def job(cid, uid, kind, ids, **k):
    t = time.time()
    for x in [x for x, v in JOBS.items() if t - v["ts"] > 900]:
        JOBS.pop(x, None)
    i = secrets.token_hex(4)
    JOBS[i] = dict(cid=cid, uid=uid, kind=kind, ids=ids, ts=t, **k)
    return i


async def ask(bot, cid, uid, text, jid, yes):
    await P.show(bot, cid, uid, text, P.KB([[P.B("نه", "wp:x"), P.B(yes, "wp:Y:xk:" + jid, "danger")]]), page="x", home="h")


async def on_callback(q, op, parts):
    bot, cid, uid = q.bot, q.message.chat.id, q.from_user.id
    if op in ("xp", "xg"):
        if "purge" not in (await P.rights_of(bot, cid, uid))[0]:
            return await q.answer("حق پاکسازی نداری.", show_alert=True)
        mask, hrs = [int(x) if x.isdigit() else 0 for x in (parts + ["", ""])[3:5]]
        mask &= ALLK; hrs = max(1, min(hrs, 47))
        await q.answer()
        return await (P.show(bot, cid, uid, *purge_page(cid, mask, hrs), page="x") if op == "xp" else purge_ask(bot, cid, uid, mask, hrs))
    if op == "xd":
        if "ban" not in (await P.rights_of(bot, cid, uid))[0]:
            return await q.answer("حق بن نداری.", show_alert=True)
        if wait(cid, "people", 60):
            return await q.answer("یک دقیقه بعد دوباره.")
        await q.answer()
        return X.bg(clean_people(q, parts[-1] == "1"), "clean people")
    if op == "xo":
        if not P.can_grant((await P.rights_of(bot, cid, uid))[1]):
            return await q.answer("فقط مالک و ارشد.", show_alert=True)
        await q.answer()
        return await P.show(bot, cid, uid, *auto_page(cid), page="x")
    if op == "xa":                                       # take one time out of «پاکسازی خودکار»
        rights, role = await P.rights_of(bot, cid, uid)
        if not P.can_grant(role):
            return await q.answer("فقط مالک و ارشد.")
        hm = ":".join(parts[3:5])
        P._apply(cid, uid, "پاکسازی خودکار %s حذف" % hm, lambda s: s.update(ac=[a for a in s.get("ac") or [] if a[0] != hm]))
        await q.answer("برداشته شد")
        return await P.show(bot, cid, uid, *auto_page(cid), page="x")
    j = JOBS.pop(parts[3] if len(parts) > 3 else "", None)
    if op != "xk" or not j or j["cid"] != cid or time.time() - j["ts"] > 900:
        return await q.answer("کهنه شده؛ دستور را دوباره بنویس.")
    if j["uid"] != uid:
        JOBS[parts[3]] = j
        return await q.answer("این برای شما نیست.")
    rights, role = await P.rights_of(bot, cid, uid)
    if role is None or j["need"] not in rights:
        return await q.answer("این حق را نداری.")
    await q.answer("شروع شد")
    await P.show(bot, cid, uid, "در حال انجام… %d مورد" % len(j["ids"]), P.KB([[P.B("بستن", "wp:x")]]), page="x")

    async def go():
        n = await (wipe(bot, cid, j["ids"]) if j["kind"] == "msgs" else kick(bot, cid, j["ids"]))
        APP["logit"](cid, uid, "cmd:purge" if j["kind"] == "msgs" else "cmd:clean", str(n))
        if j["kind"] == "msgs":
            import wtrust
            await wtrust.purged(bot, cid, q.from_user, n)
        await P.show(bot, cid, uid, "%s <b>%d از %d %s</b>" % (P.E("trash", "🧹"), n, len(j["ids"]), "پیام پاک شد" if j["kind"] == "msgs" else "حساب بیرون شد"), P.KB([[P.B("بستن", "wp:x")]]), page="x")
    X.bg(go(), "clean")


async def kick(bot, cid, ids):
    n = 0
    for u in ids:
        if await X.protected(bot, cid, u):
            continue
        ok, _ = await X.call(bot, "banChatMember", chat_id=cid, user_id=u)
        if ok:
            n += 1
            await X.call(bot, "unbanChatMember", chat_id=cid, user_id=u, only_if_banned=True)
        await asyncio.sleep(.12)
    return n


async def people(bot, cid, bots):
    """the deleted accounts, or the bots, of a group -> (ids, whole list seen?)"""
    out, full = set(), False
    try:
        import wprofile_guard
        client = await asyncio.wait_for(wprofile_guard.connect(), 12)
        if client:
            for u in await asyncio.wait_for(client.get_participants(cid, limit=10000), 90):
                if getattr(u, "bot", False) if bots else getattr(u, "deleted", False):
                    out.add(u.id)
            full = True
    except Exception as e:  # noqa: BLE001
        P._log("clean list: %s" % type(e).__name__)
    if not full:
        flush()
        with APP["db"]() as c:
            if bots:
                cand = [r[0] for r in c.execute("select user_id from wk_botseen where chat_id=?", (cid,)).fetchall()]
            else:
                cand = [r[0] for r in c.execute("select user_id from wk_seen where chat_id=? order by ts limit 1500", (cid,)).fetchall()]
        for u in cand:
            ok, r = await X.call(bot, "getChatMember", chat_id=cid, user_id=u)
            if ok and r.get("status") in ("member", "restricted") and (bots or not (r.get("user") or {}).get("first_name")):
                out.add(u)
            await asyncio.sleep(.05)
    return [u for u in out if not await X.protected(bot, cid, u)], full


async def clean_people(m, bots):
    bot, cid, uid = m.bot, (m.chat if hasattr(m, "chat") else m.message.chat).id, m.from_user.id      # a message, or a button of the panel
    if hasattr(m, "message_id"):
        await APP["_del"](bot, cid, m.message_id)
    what = "ربات" if bots else "اکانت حذف‌شده"
    await P.show(bot, cid, uid, "در حال گشتن… ممکن است یک دقیقه طول بکشد.", P.KB([[P.B("بستن", "wp:x")]]), page="x", home="h")
    ids, full = await people(bot, cid, bots)
    tail = "" if full else "\n<i>هلپر در این گروپ نیست؛ فقط کسانی را می‌شناسم که خودم دیده‌ام.</i>"
    if not ids:
        return await P.show(bot, cid, uid, "%s %s پیدا نشد.%s" % (P.E("ok", "✅"), what, tail), P.KB([[P.B("بستن", "wp:x")]]), page="x")
    await ask(bot, cid, uid, "%s <b>%d %s در گروپ است.</b>\nبیرون شوند؟%s%s" % (P.E("trash", "🧹"), len(ids), what, "\n<i>ربات‌های ادمین و ربات‌های واخان نمی‌روند.</i>" if bots else "", tail), job(cid, uid, "people", ids, need="ban"), "بیرون کن")


# ---------------- the panel «پاکسازی» ----------------
PK = [("photo", "عکس"), ("video", "فیلم"), ("gif", "گیف"), ("sticker", "استیکر"), ("voice", "ویس"), ("music", "آهنگ"), ("file", "فایل"), ("text", "متن"), ("svc", "ورود و خروج")]
ALLK = (1 << len(PK)) - 1
SPAN = [(1, "1 ساعت"), (6, "6 ساعت"), (24, "1 روز"), (47, "همه")]
PWORD = {"عکس": 1, "عکس ها": 1, "فیلم": 2, "ویدیو": 2, "فیلم ها": 2, "گیف": 4, "گیف ها": 4, "استیکر": 8, "استیکرها": 8, "استیکر ها": 8, "ویس": 16, "ویس ها": 16, "آهنگ": 32, "اهنگ": 32, "موزیک": 32, "فایل": 64, "متن": 128, "پیام ها": ALLK,
         "رسانه": 127, "ورود و خروج": 256, "همه": ALLK}


def picked(mask):
    return [k for i, (k, _) in enumerate(PK) if mask >> i & 1]


def names(mask):
    return "همهٔ پیام‌ها" if mask == ALLK else "، ".join(fa for i, (_, fa) in enumerate(PK) if mask >> i & 1)


def chosen(cid, mask, hrs):
    return find(cid, time.time() - hrs * 3600, None, picked(mask) + (["other"] if mask == ALLK else [])) if mask else []


def purge_page(cid, mask=0, hrs=47):
    flush()
    with APP["db"]() as c:
        n = {r[0]: r[1] for r in c.execute("select kind, count(*) from wk_msgidx where chat_id=? and keep=0 and ts>=? group by kind", (cid, max(int(time.time() - hrs * 3600), int(time.time()) - KEEP))).fetchall()}
    tot = sum(v for k, v in n.items() if mask == ALLK or k in picked(mask))
    t = "%s <b>پاکسازی</b>\n\nچه چیزی پاک شود؟ انتخاب کن، بعد «پاک کن» را بزن.\n\nزمان: <b>%s</b>\nانتخاب: <b>%s</b>\n\n<i>با دستور هم می‌شود: «پاکسازی عکس»، «پاکسازی گیف 2 ساعت»، «حذف 100».\nنجوا و پیام سنجاق‌شده می‌ماند. پیام‌های قدیمی‌تر از 47 ساعت: «پاکسازی قدیمی»</i>" % (
        P.E("trash", "🧹"), next((fa for h, fa in SPAN if h == hrs), "%d ساعت" % hrs) + (" (47 ساعت آخر)" if hrs == 47 else " آخر"), (names(mask) + " — %d پیام" % tot) if mask else "هنوز هیچ")
    cb = lambda m, h: "wp:Y:xp:%d:%d" % (m, h)
    bs = [P.B("%s%s %d" % ("✓ " if mask >> i & 1 else "", fa, n.get(k, 0)), cb(mask ^ (1 << i), hrs), "success" if mask >> i & 1 else None) for i, (k, fa) in enumerate(PK)]
    rows = [bs[i:i + 3] for i in range(0, len(bs), 3)]
    rows.append([P.B(("✓ " if h == hrs else "") + fa, cb(mask, h), "success" if h == hrs else None) for h, fa in SPAN])
    rows.append([P.B("هیچ‌کدام" if mask == ALLK else "انتخاب همه", cb(0 if mask == ALLK else ALLK, hrs))] + ([P.B("پاک کن: %d پیام" % tot, "wp:Y:xg:%d:%d" % (mask, hrs), "danger")] if tot else []))
    rows.append([P.B("دیلیت اکانت‌ها", "wp:Y:xd:0"), P.B("ربات‌ها", "wp:Y:xd:1"), P.B("خودکار", "wp:Y:xo")])
    rows.append([P.B("بستن", "wp:x", "danger")])
    return t, P.KB(rows)


async def purge_ask(bot, cid, uid, mask, hrs):
    ids = chosen(cid, mask, hrs)
    if not ids:
        return await P.show(bot, cid, uid, *purge_page(cid, mask, hrs), page="x")
    await ask(bot, cid, uid, "%s <b>%d پیام پاک شود؟</b>\n%s، %s" % (P.E("trash", "🧹"), len(ids), names(mask), "47 ساعت آخر" if hrs == 47 else span(hrs * 3600) + " آخر"), job(cid, uid, "msgs", ids, need="purge"), "پاک کن")


# ---------------- automatic cleaning ----------------
def auto_page(cid):
    ac = APP["group"](cid)["s"].get("ac") or []
    t = "%s <b>پاکسازی خودکار</b>\n\n%s\n\nافزودن: <b>«پاکسازی خودکار 03:00»</b> یا فقط رسانه: <b>«پاکسازی خودکار رسانه 03:00»</b>\nخاموش: <b>«پاکسازی خودکار خاموش»</b>\n<i>تا 5 وقت در روز؛ پیام‌های 47 ساعت آخر. نجوا و پیام سنجاق‌شده می‌ماند.</i>" % (
        P.E("trash", "🧹"), "\n".join("• هر روز ساعت <b>%s</b> — %s" % (a[0], "فقط رسانه" if a[1] == "media" else "همهٔ پیام‌ها") for a in ac) or "خاموش است.")
    return t, P.KB([[P.B("حذف %s" % a[0], "wp:Y:xa:" + a[0], "danger")] for a in ac] + [[P.B("بستن", "wp:x")]])


def hhmm(t):
    mt = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?", t)
    return "%02d:%02d" % (int(mt.group(1)) % 24, int(mt.group(2) or 0)) if mt and int(mt.group(1)) <= 24 and int(mt.group(2) or 0) < 60 else None


def due_now(cid, t, wide=6):
    """is it this time now (up to `wide` minutes later)? -> the day it belongs to"""
    import datetime
    d = X.now(cid)
    late = (d.hour * 60 + d.minute - int(t[:2]) * 60 - int(t[3:])) % 1440
    return (d - datetime.timedelta(minutes=late)).strftime("%Y%m%d") if late < wide else None


# ---------------- numbers ----------------
def top(cid, day, n):
    import wstats
    wstats.flush(); flush()
    with APP["db"]() as c:
        us = [tuple(r) for r in c.execute("select user_id, name, n from wk_stat_user where chat_id=? and day=? order by n desc limit ?", (cid, day, n)).fetchall()]
        ks = {r[0]: r[1] for r in c.execute("select kind, n from wk_stat_kind where chat_id=? and day=?", (cid, day)).fetchall()}
        tot, ppl = c.execute("select coalesce(sum(n),0), count(*) from wk_stat_user where chat_id=? and day=?", (cid, day)).fetchone()
        jl = c.execute("select coalesce(sum(joins),0) from daily where chat_id=? and day=?", (cid, day)).fetchone()[0]
    return us, ks, tot, ppl, jl


def day_text(cid, d, n, title):
    us, ks, tot, ppl, jl = top(cid, d.strftime("%Y-%m-%d"), n)
    if not tot:
        return ""
    t = "%s <b>%s</b>\n\nپیام: <b>%d</b> از <b>%d</b> نفر%s\n" % (P.E("stats", "📊"), title, tot, ppl, " · عضو تازه: <b>%d</b>" % jl if jl else "")
    t += " · ".join("%s %d" % (fa, ks[k]) for k, fa in KFA if ks.get(k)) + "\n\n%s <b>فعال‌ترین‌ها</b>\n" % P.E("crown", "🏆")
    return t + "\n".join("%d. \u2068%s\u2069 — <b>%d</b>" % (i + 1, nm, k) for i, (_, nm, k) in enumerate(us))


# ---------------- timers: open the group, end the forced add ----------------
def timer(cid, what, due, data=None):
    with APP["db"]() as c:
        if due:
            c.execute("insert or replace into wk_timer(chat_id, what, due, data) values(?,?,?,?)", (cid, what, int(due), json.dumps(data or {})))
        else:
            return c.execute("delete from wk_timer where chat_id=? and what=?", (cid, what)).rowcount


def timer_get(cid, what):
    with APP["db"]() as c:
        r = c.execute("select due, data from wk_timer where chat_id=? and what=?", (cid, what)).fetchone()
    return (r[0], json.loads(r[1] or "{}")) if r else None


OPEN = {k: True for k in ("can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos", "can_send_videos", "can_send_video_notes", "can_send_voice_notes", "can_send_polls", "can_send_other_messages", "can_add_web_page_previews", "can_invite_users")}


async def close_for(bot, cid, secs):
    """-> None when it worked, else the reason"""
    ok, ch = await X.call(bot, "getChat", chat_id=cid)
    if not ok:
        return "گروپ خوانده نشد"
    pm, old = ch.get("permissions") or {}, timer_get(cid, "lock")
    save = old[1] if old else pm if pm.get("can_send_messages") else OPEN
    ok, res = await X.call(bot, "setChatPermissions", chat_id=cid, permissions={**{k: False for k in OPEN}, "can_invite_users": bool(pm.get("can_invite_users", True))}, use_independent_chat_permissions=True)
    if not ok:
        return "ربات حق محدود کردن اعضا را ندارد"
    timer(cid, "lock", time.time() + secs, save)
    return None


def clock(cid, secs):
    import datetime
    d = X.now(cid) + datetime.timedelta(seconds=secs)
    return d.strftime("%H:%M") + ("" if d.date() == X.now(cid).date() else " فردا" if secs < 86400 * 1.5 and (d.date() - X.now(cid).date()).days == 1 else " (%d %s)" % _sol(d))


def _sol(d):
    import wfun
    y, m, dd = X.g2s(d.year, d.month, d.day)
    return dd, wfun.AF[m - 1]


async def tick(bot):
    now = int(time.time())
    flush()
    if now - _S["prune"] > 1800:
        _S["prune"] = now
        with APP["db"]() as c:
            c.execute("delete from wk_msgidx where ts<?", (now - KEEP,))
            c.execute("delete from wk_stat_kind where day<?", (time.strftime("%Y-%m-%d", time.gmtime(now - 70 * 86400)),))
    with APP["db"]() as c:
        due = [tuple(r) for r in c.execute("select chat_id, what, data, due from wk_timer where due<=?", (now,)).fetchall()]
    for cid, what, data, t in due:
        g = APP["group"](cid); data = json.loads(data or "{}")
        if what == "lock":
            # the night mode only deletes messages, it never touches the permissions: so the group is opened at any hour
            ok, res = await X.call(bot, "setChatPermissions", chat_id=cid, permissions={**OPEN, **{k: v for k, v in data.items() if k.startswith("can_")}}, use_independent_chat_permissions=True)
            if ok:
                await X.send(bot, cid, "%s <b>وقت قفل تمام شد؛ گروپ باز است.</b>" % P.E("unlock", "🔓"), gone=60)
            elif "not found" not in str(res).lower() and "kicked" not in str(res).lower():
                with APP["db"]() as c:                   # never given up in silence: tried again, slower and slower
                    c.execute("update wk_timer set due=? where chat_id=? and what='lock'", (now + 60, cid))
                if X.once(cid, "lockfail:%s" % time.strftime("%Y%m%d%H")):
                    await X.send(bot, cid, "%s وقت قفل تمام شد ولی ربات حق باز کردن گروپ را ندارد. حق «محدود کردن اعضا» را به واخان بده، یا گروپ را دستی باز کن." % P.E("warn", "⚠️"))
                continue
        elif what == "fadd" and int(g["s"].get("fadd") or 0) == int(data.get("n") or -1):
            g["s"]["fadd"] = 0
            APP["save"](g)
            await X.send(bot, cid, "%s اد اجباری تمام شد؛ همه می‌توانند چت کنند." % P.E("ok", "✅"), gone=60)
        timer(cid, what, 0)
    for cid in X.groups():
        g = APP["group"](cid); s = g["s"]
        if not (s.get("ac") or s.get("as_t")) or not APP["active"](g):
            continue
        for t, kd in s.get("ac") or []:
            day = due_now(cid, t)
            if day and X.once(cid, "ac:%s:%s" % (t, day)):
                X.bg(auto_run(bot, cid, kd), "auto clean")
        if s.get("as_t"):
            day = due_now(cid, s["as_t"])
            if day and X.once(cid, "as:" + day):
                import datetime
                d = X.now(cid)
                d = d - datetime.timedelta(hours=6) if d.hour < 5 else d          # after midnight it is about the day before
                txt = day_text(cid, d, 5, "آمار امروز گروپ" if X.now(cid).hour >= 5 else "آمار دیروز گروپ")
                if txt:
                    await X.send(bot, cid, txt)


async def auto_run(bot, cid, kd):
    n = await wipe(bot, cid, find(cid, 0, None, MEDIA if kd == "media" else None))
    APP["logit"](cid, 0, "cmd:purge", "auto %d" % n)
    if n:
        await X.send(bot, cid, "%s <b>پاکسازی خودکار</b>: %d پیام پاک شد." % (P.E("trash", "🧹"), n), gone=60)


# ---------------- before every message: the limit, the unnamed admins ----------------
async def pre(m, g):
    s, cid = g["s"], m.chat.id
    sc = getattr(m, "sender_chat", None)
    if sc is not None:
        return await anon(m, g) if sc.id == cid and s.get("anon_ok") and m.text and APP["active"](g) else False
    u, lm = m.from_user, s.get("lim")
    if not lm or u is None or u.is_bot or getattr(m, "edit_date", None) or kind_of(m) == "svc" or not APP["active"](g):
        return False
    via = getattr(m, "via_bot", None)
    if via is not None and via.id in P._whisper_bots():
        return False
    if await X.protected(m.bot, cid, u.id):
        return False
    try:
        import wexceptions as E
        if E.special(cid, u.id):
            return False
    except Exception:
        pass
    n, mins = lm; t = time.time(); k = (cid, u.id)
    if len(LIM) > 20000:
        LIM.clear()
    q = LIM.setdefault(k, deque())
    while q and t - q[0] > mins * 60:
        q.popleft()
    mg = getattr(m, "media_group_id", None)
    if mg and GROUP1.get(k, (0, 0))[0] == mg:            # an album counts once
        if not GROUP1[k][1]:
            return False
    elif len(q) < n:
        q.append(t)
        if mg:
            GROUP1[k] = (mg, False)
        return False
    elif mg:
        GROUP1[k] = (mg, True)
    await APP["_del"](m.bot, cid, m.message_id)
    if t - LIMSAID.get(k, 0) > mins * 60 or LIMSAID.get(k, 0) < q[0]:
        LIMSAID[k] = t
        await P.toast(m.bot, cid, u.id, "%s <b>به سقف پیام رسیدی</b> (%d پیام در %s).\nپیام بعدی: ساعت <b>%s</b>" % (P.E("time", "⏳"), n, span(mins * 60), clock(cid, max(60, q[0] + mins * 60 - t))))
    return True


def span(secs):
    return "%d روز" % (secs // 86400) if secs % 86400 == 0 else "%d ساعت" % (secs // 3600) if secs % 3600 == 0 else "%d دقیقه" % (secs // 60)


async def anon(m, g):
    """an admin who writes as the group. Telegram itself guarantees that only an admin can; what he may do: member work and locks, never ranks or settings"""
    bot, cid, tx = m.bot, m.chat.id, P._norm(m.text)
    if len(tx) > 60:
        return False
    mt = P.LOCK_RX.match(tx)
    if mt and (P.LOCK_WORDS.get(mt.group(2)) or P.LOCK_WORDS.get(" ".join(mt.group(2).split(" ")[:-1]))):
        ws = mt.group(2).split(" "); st = P.ST_WORD.get(ws[-1]) if len(ws) > 1 else None
        k = P.LOCK_WORDS.get(" ".join(ws[:-1])) if st else P.LOCK_WORDS.get(mt.group(2))
        if not k:
            return False
        new = (st or "delete") if mt.group(1) == "قفل" else "free"
        P._apply(cid, X.ANON, "قفل %s ← %s" % (P.LK_FA[k], P.ST_FA[new]), lambda s: P.set_lock(s, k, new))
        return await X.note(m, "%s قفل <b>%s</b>: %s" % (P.E("lock", "🔒"), P.LK_FA[k], P.ST_FA[new]))
    mt = P.DELN_RX.match(tx)
    if mt:
        n = max(1, min(int(mt.group(2)), 300)); ids = [x for x in find(cid) if x < m.message_id][:n]
        await wipe(bot, cid, ids + [m.message_id])
        return True
    mu = re.fullmatch(r"(?:سکوت|خفه) " + DUR, tx)
    cmd = "mute" if mu else P._bot_cmd(tx)
    if cmd not in ("ban", "unban", "kick", "mute", "unmute", "warn", "del", "pin", "unpin") or (not mu and " " in tx and P._bot_cmd(tx.rsplit(" ", 1)[0]) == cmd):
        return False                                     # only the bare command, never a sentence that begins with one
    r = m.reply_to_message
    if r is None:
        return await X.note(m, "روی پیام شخص ریپلای کن.")
    if cmd == "del":
        via, ok_ = getattr(r, "via_bot", None), await X.call(bot, "getChat", chat_id=cid)
        pin = ((ok_[1] or {}).get("pinned_message") or {}).get("message_id") if ok_[0] and isinstance(ok_[1], dict) else r.message_id
        if (via is not None and via.id in P._whisper_bots()) or r.message_id == pin:
            return await X.note(m, "نجوا و پیام سنجاق‌شده پاک نمی‌شود.")
        await X.call(bot, "deleteMessages", chat_id=cid, message_ids=[r.message_id, m.message_id])
        return True
    if cmd in ("pin", "unpin"):
        ok, _ = await X.call(bot, "pinChatMessage" if cmd == "pin" else "unpinChatMessage", chat_id=cid, message_id=r.message_id, **({"disable_notification": True} if cmd == "pin" else {}))
        return await X.note(m, "✅ انجام شد." if ok else "ربات حق سنجاق ندارد.", 8)
    t = await X.user_of(m)
    if t is None or await X.protected(bot, cid, t.id):
        return await X.note(m, "با ادمین‌ها، ربات و پیام کانال کار نمی‌کند.")
    if mu and not 60 <= int(mu.group(1)) * UNIT[mu.group(2)] <= 366 * 86400:
        return await X.note(m, "از 1 دقیقه تا 366 روز.")
    nm = X.link(t.id, X.name(t))
    if cmd == "warn":
        txt = await APP["punish"](bot, g, t, "warn")
        APP["logit"](cid, t.id, "cmd:warn", str(X.ANON))
        return await X.note(m, txt or "⚠️ اخطار ثبت شد.")
    if cmd == "unmute":
        await APP["unrestrict"](bot, cid, t.id)
        ok, fa = True, "دوباره می‌تواند چت کند"
    elif cmd == "mute":
        secs = int(mu.group(1)) * UNIT[mu.group(2)] if mu else 0
        ok, _ = await X.call(bot, "restrictChatMember", chat_id=cid, user_id=t.id, permissions={k: False for k in OPEN}, until_date=int(time.time() + secs) if secs else None)
        P._record(cid, t.id, "mute", int(time.time() + secs) if secs else 0, X.ANON) if ok else None
        fa = "ساکت شد" + (" برای %s" % span(secs) if secs else "")
    elif cmd == "unban":
        ok, _ = await X.call(bot, "unbanChatMember", chat_id=cid, user_id=t.id, only_if_banned=True); fa = "از بن بیرون شد"
        P._forget(cid, t.id, "ban") if ok else None
    else:
        ok, _ = await X.call(bot, "banChatMember", chat_id=cid, user_id=t.id)
        fa = "بن شد" if cmd == "ban" else "بیرون شد"
        if ok and cmd == "ban":
            P._record(cid, t.id, "ban", 0, X.ANON)
        elif ok:
            await X.call(bot, "unbanChatMember", chat_id=cid, user_id=t.id, only_if_banned=True)
    if ok:
        APP["logit"](cid, t.id, "cmd:" + cmd, str(X.ANON))
        if cmd in ("ban", "kick", "mute"):
            import wtrust
            await wtrust.anon_did(bot, m, cmd, t)
    return await X.note(m, "%s %s %s." % (P.E("ok", "✅"), nm, fa) if ok else "ربات این حق را ندارد.")


# ---------------- the commands ----------------
async def on_text(m, tx, g):
    bot, cid, u, r = m.bot, m.chat.id, m.from_user, m.reply_to_message
    if len(tx) > 60 or not APP["active"](g):
        return False
    tx = tx.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))

    async def right(x):
        return await X.may(m, x)
    mt = re.fullmatch(r"(?:حذف|پاک کن) " + DUR, tx)
    if mt:
        secs, ok = int(mt.group(1)) * UNIT[mt.group(2)], await right("purge")
        if ok:
            ids = find(cid, time.time() - secs)
            await APP["_del"](bot, cid, m.message_id)
            if not ids:
                await P.toast(bot, cid, u.id, "در این مدت پیامی نبود.")
            elif len(ids) <= 50:
                n = await wipe(bot, cid, ids)
                APP["logit"](cid, u.id, "cmd:purge", str(n))
                import wtrust
                await wtrust.purged(bot, cid, u, n)
                await P.toast(bot, cid, u.id, "%s %d پیام پاک شد" % (P.E("trash", "🗑"), n))
            else:
                await ask(bot, cid, u.id, "%s <b>%d پیام %s آخر پاک شود؟</b>%s\n<i>نجوا و پیام سنجاق‌شده می‌ماند.</i>" % (P.E("trash", "🧹"), len(ids), span(secs), "\n<i>ربات فقط تا 47 ساعت پیش را می‌تواند.</i>" if secs > KEEP else ""), job(cid, u.id, "msgs", ids, need="purge"), "پاک کن")
        return ok is not None
    if r is not None and (tx in ("حذف همه", "حذف همش", "حذف همه اش") or re.fullmatch(r"(?:حذف|پاک کن|پاکسازی) (?:همه )?(?:ی )?پیام ?ها(?:ی ?ش|یش|ش|ی او|ی این|ی کاربر)?", tx)):
        ok = await right("purge")
        if ok:
            t = await X.user_of(m)
            if t is None:
                return await X.note(m, "روی پیام خود شخص ریپلای کن.")
            ids = find(cid, 0, t.id)
            await APP["_del"](bot, cid, m.message_id)
            await ask(bot, cid, u.id, "%s <b>%d پیام %s پاک شود؟</b>\n<i>پیام‌های 47 ساعت آخر.</i>" % (P.E("trash", "🧹"), len(ids), X.name(t)), job(cid, u.id, "msgs", ids, need="purge"), "پاک کن") if ids else await P.toast(bot, cid, u.id, "پیامی از او در 47 ساعت آخر نیست.")
        return ok is not None
    if tx in ("بن پاک", "بن و پاک", "بن با پاکسازی") and r is not None:
        ok = await right("ban")
        if ok and (ok := await right("purge")):
            t = await X.user_of(m)
            if t is None or await X.protected(bot, cid, t.id):
                return await X.note(m, "با ادمین‌ها، ربات و پیام کانال کار نمی‌کند.")
            done, res = await X.call(bot, "banChatMember", chat_id=cid, user_id=t.id)
            if not done:
                return await X.note(m, "ربات حق بن کردن ندارد.")
            P._record(cid, t.id, "ban", 0, u.id)
            n = await wipe(bot, cid, find(cid, 0, t.id))
            APP["logit"](cid, t.id, "cmd:ban", str(u.id))
            try:
                import wbetray
                await wbetray.note_cmd(m, "ban")
            except Exception:
                pass
            await X.note(m, "%s %s بن شد و %d پیامش پاک شد." % (P.E("ban", "🚫"), X.link(t.id, X.name(t)), n))
        return ok is not None
    if tx in ("بن پاک روشن", "بن پاک خاموش"):
        ok = await right("owner")
        if ok:
            P._apply(cid, u.id, tx, lambda s: s.update(ban_wipe=1 if tx.endswith("روشن") else 0))
            await X.note(m, "✅ از این به بعد هر کس بن شود، پیام‌های 47 ساعت آخرش هم پاک می‌شود." if tx.endswith("روشن") else "✅ خاموش شد.")
        return ok is not None
    mt = re.fullmatch(r"(?:تنظیم )?پاکسازی خودکار(?: (رسانه))?(?: (?:ساعت )?(\S+))?", tx)
    if mt:
        ok = await right("owner")
        if ok:
            a = mt.group(2)
            t = hhmm(a or "")
            if a in ("خاموش", "حذف"):
                P._apply(cid, u.id, "پاکسازی خودکار خاموش", lambda s: s.update(ac=[]))
                return await X.note(m, "✅ پاکسازی خودکار خاموش شد.")
            if a and not t:
                return await X.note(m, "این‌طور بنویس: <b>پاکسازی خودکار 03:00</b>")
            if t:
                ac = [x for x in g["s"].get("ac") or [] if x[0] != t]
                if len(ac) >= 5:
                    return await X.note(m, "تا 5 وقت در روز می‌شود؛ اول یکی را بردار.")
                P._apply(cid, u.id, "پاکسازی خودکار %s" % t, lambda s: s.update(ac=sorted(ac + [[t, "media" if mt.group(1) else "all"]])))
            await APP["_del"](bot, cid, m.message_id)
            await P.show(bot, cid, u.id, *auto_page(cid), page="x", home="h")
        return ok is not None
    if tx == "حذف پاکسازی خودکار":
        ok = await right("owner")
        if ok:
            P._apply(cid, u.id, "پاکسازی خودکار خاموش", lambda s: s.update(ac=[]))
            await X.note(m, "✅ پاکسازی خودکار خاموش شد.")
        return ok is not None
    if tx == "پاکسازی قدیمی":                              # the cleaner of before (with the helper it reaches 30 days back)
        if not _S.get("old_purge"):
            m.__dict__["text"] = "پاکسازی"
        return False
    mt = re.fullmatch(r"(?:پاکسازی|پاک سازی)(?: (.+?))??(?: " + DUR + ")?", tx)
    if mt and (not mt.group(1) or mt.group(1) in PWORD):
        ok = await right("purge")
        if ok:
            hrs = max(1, min(47, -(-int(mt.group(2)) * UNIT[mt.group(3)] // 3600))) if mt.group(2) else 47
            await APP["_del"](bot, cid, m.message_id)
            if mt.group(1):
                if not chosen(cid, PWORD[mt.group(1)], hrs):
                    await P.toast(bot, cid, u.id, "چیزی برای پاک کردن نبود.")
                else:
                    await purge_ask(bot, cid, u.id, PWORD[mt.group(1)], hrs)
            else:
                await P.show(bot, cid, u.id, *purge_page(cid, 0, hrs), page="x", home="h")
        return ok is not None
    bots = re.fullmatch(r"پاکسازی (?:لیست )?ربات ?ها", tx)
    if bots or re.fullmatch(r"پاکسازی (?:دیلیت ?اکانت ?(?:ها)?|اکانت ?های? حذف ?شده|حساب ?های? حذف ?شده)", tx):
        ok = await right("ban")
        if ok:
            if wait(cid, "people", 60):
                return await X.note(m, "همین حالا یکی در جریان است؛ یک دقیقه بعد.")
            X.bg(clean_people(m, bool(bots)), "clean people")
        return ok is not None
    mt = re.fullmatch(r"(?:قفل|بستن) (?:گروپ|گروه) (?:برای )?" + DUR, tx)
    if mt:
        ok = await right("settings")
        if ok:
            secs = int(mt.group(1)) * UNIT[mt.group(2)]
            if not 60 <= secs <= 30 * 86400:
                return await X.note(m, "از 1 دقیقه تا 30 روز.")
            bad = await close_for(bot, cid, secs)
            APP["logit"](cid, u.id, "cmd:lockall", span(secs))
            await APP["_del"](bot, cid, m.message_id)
            await X.send(bot, cid, bad + "." if bad else "%s <b>گروپ برای %s قفل شد.</b>\nساعت <b>%s</b> خودش باز می‌شود." % (P.E("lock", "🔒"), span(secs), clock(cid, secs)), gone=30 if bad else min(secs, 3600))
        return ok is not None
    if r is not None and P._bot_cmd(tx) == "pin":
        PINS.add((cid, r.message_id))
    if (P._bot_cmd(tx) in ("lockall", "unlockall") or re.fullmatch(r"(?:باز|بازکردن|باز کردن|رفع قفل|قفل|بستن|تعطیل) (?:گروپ|گروه)", tx)) and timer_get(cid, "lock"):
        if "settings" in (await P.rights_of(bot, cid, u.id))[0]:
            timer(cid, "lock", 0)                        # the bot's own command does the rest; the clock no longer opens or closes anything
        return False
    mt = re.fullmatch(r"(?:تنظیم )?لیمیت(?: پیام)?(?: (?:(\d{1,3})(?: پیام)?(?: در)? " + DUR + "|(خاموش)))?", tx)
    if mt:
        ok = await right("settings")
        if ok:
            if mt.group(4):
                P._apply(cid, u.id, "لیمیت خاموش", lambda s: s.update(lim=None))
                return await X.note(m, "✅ لیمیت پیام خاموش شد.")
            if mt.group(1):
                n, mins = int(mt.group(1)), int(mt.group(2)) * UNIT[mt.group(3)] // 60
                if not (1 <= n <= 200 and 1 <= mins <= 1440):
                    return await X.note(m, "از 1 تا 200 پیام، در 1 دقیقه تا 24 ساعت.")
                P._apply(cid, u.id, "لیمیت %d در %d دقیقه" % (n, mins), lambda s: s.update(lim=[n, mins]))
                return await X.note(m, "✅ هر عضو <b>%d پیام در %s</b>.\n<i>ادمین‌ها و اعضای ویژه آزادند. خاموش: «لیمیت خاموش»</i>" % (n, span(mins * 60)))
            lm = g["s"].get("lim")
            await X.note(m, ("لیمیت: <b>%d پیام در %s</b>" % (lm[0], span(lm[1] * 60)) if lm else "لیمیت خاموش است.") + "\nنمونه: <b>لیمیت 10 در 30 دقیقه</b>")
        return ok is not None
    mt = re.fullmatch(r"آمار (?:(\d{1,2}) نفر|امروز)", tx)
    if mt:
        if not await P.role_of(bot, cid, u.id) and wait(cid, "top", 60):
            return await X.note(m, "هر دقیقه یک بار.", 8)
        t = day_text(cid, X.now(cid), max(1, min(int(mt.group(1) or 10), 30)), "آمار امروز")
        await X.send(bot, cid, t or "امروز هنوز پیامی شمرده نشده.", reply=m.message_id, gone=180)
        return True
    mt = re.fullmatch(r"(?:تنظیم )?آمار خودکار(?: (?:ساعت )?(\S+))?", tx) or re.fullmatch(r"حذف (آمار) خودکار", tx)
    if mt:
        ok = await right("settings")
        if ok:
            a = mt.group(1)
            if a in ("خاموش", "آمار", "حذف"):
                P._apply(cid, u.id, "آمار خودکار خاموش", lambda s: s.update(as_t=""))
                return await X.note(m, "✅ آمار خودکار خاموش شد.")
            t = hhmm("23:00" if a == "روشن" else a or "")
            if not t:
                return await X.note(m, ("هر شب ساعت <b>%s</b> می‌آید." % g["s"]["as_t"] if g["s"].get("as_t") else "خاموش است.") + "\nنمونه: <b>آمار خودکار 23:00</b>")
            P._apply(cid, u.id, "آمار خودکار %s" % t, lambda s: s.update(as_t=t))
            await X.note(m, "✅ هر روز ساعت <b>%s</b> آمار روز و 5 نفر فعال می‌آید." % t)
        return ok is not None
    if tx in ("لینک جدید", "لینک نو", "تعویض لینک", "لینک جدید گروپ"):
        ok = await right("owner")
        if ok:
            await APP["_del"](bot, cid, m.message_id)
            await P.show(bot, cid, u.id, *(await new_link(bot, cid, g)), page="x", home="h")
        return ok is not None
    if tx in ("عزل ناشناس", "عزل ادمین ناشناس", "حذف ادمین ناشناس"):
        tx = "ادمین ناشناس خاموش"
    mt = re.fullmatch(r"ادمین (?:های )?ناشناس(?: (روشن|خاموش))?", tx)
    if mt:
        ok = await right("owner")
        if ok:
            want = {"روشن": 1, "خاموش": 0}.get(mt.group(1), 0 if g["s"].get("anon_ok") else 1)        # the bare command switches over
            P._apply(cid, u.id, "ادمین ناشناس %s" % ("روشن" if want else "خاموش"), lambda s: s.update(anon_ok=want))
            on = g["s"].get("anon_ok")
            await X.note(m, "ادمین ناشناس: <b>%s</b>\n<i>روشن که باشد، ادمینی که «ناشناس» است هم می‌تواند بن، سکوت، اخطار، اخراج، حذف، سنجاق و قفل بزند. مقام و تنظیمات نه. دوباره بنویسی، برعکس می‌شود.</i>" % ("روشن" if on else "خاموش"), 40)
        return ok is not None
    mt = re.fullmatch(r"(?:اد|ادد|افزودن) اجباری (\d{1,3}) (?:برای )?" + DUR, tx)
    if mt:
        ok = await right("settings")
        if ok:
            n, secs = int(mt.group(1)), int(mt.group(2)) * UNIT[mt.group(3)]
            if not (1 <= n <= 100 and 600 <= secs <= 60 * 86400):
                return await X.note(m, "از 1 تا 100 نفر، برای 10 دقیقه تا 60 روز.")
            P._apply(cid, u.id, "اد اجباری %d برای %s" % (n, span(secs)), lambda s: s.update(fadd=n))
            timer(cid, "fadd", time.time() + secs, {"n": n})
            await X.note(m, "✅ هر عضو باید <b>%d نفر</b> اضافه کند تا بتواند چت کند.\nبعد از <b>%s</b> خودش خاموش می‌شود." % (n, span(secs)))
        return ok is not None
    return False


_W = {}


def wait(cid, what, secs):
    t = time.time()
    if t - _W.get((cid, what), 0) < secs:
        return True
    _W[(cid, what)] = t
    return False


async def new_link(bot, cid, g):
    x = P.KB([[P.B("بستن", "wp:x")]]); s = g["s"]
    if s.get("join_mode") and s.get("join_link"):
        ok, res = await X.call(bot, "createChatInviteLink", chat_id=cid, name="واخان · ورود با تأیید", creates_join_request=True)
        if ok:
            await X.call(bot, "revokeChatInviteLink", chat_id=cid, invite_link=s["join_link"])
            s["join_link"] = res["invite_link"]
            APP["save"](g)
        url = res.get("invite_link") if ok else None
    else:
        ok, res = await X.call(bot, "exportChatInviteLink", chat_id=cid)
        url = res if ok else None
        if ok:
            ch = False
            for k, v in list(s.items()):                 # wherever the old address was kept
                if isinstance(v, str) and k != "join_link" and re.fullmatch(r"https://t\.me/(\+|joinchat/)\S+", v):
                    s[k] = url; ch = True
            APP["save"](g) if ch else None
    if not ok:
        return "لینک ساخته نشد؛ ربات حق «دعوت کاربران» می‌خواهد.", x
    return "%s <b>لینک تازهٔ گروپ</b>\n\n<code>%s</code>\n\nلینک قبلیِ ربات باطل شد.\n<i>لینکی که خود مالک یا ادمین دیگر ساخته، فقط از تنظیمات تلگرام باطل می‌شود.</i>" % (P.E("link", "🔗"), X.h(url)), x


# ---------------- the locks ----------------
def lock_hit(m, L):
    via = getattr(m, "via_bot", None)
    if via is not None and via.id in P._whisper_bots():
        return None
    t = getattr(m, "text", None) or ""
    if L.get("vnote") and getattr(m, "video_note", None):
        return "vnote"
    st = getattr(m, "sticker", None)
    if L.get("asticker") and st is not None and (st.is_animated or st.is_video):
        return "asticker"
    if L.get("command") and t.startswith("/") and len(t) > 1:
        return "command"
    if L.get("long") and len(t or getattr(m, "caption", None) or "") > LONG:
        return "long"
    return "text" if L.get("text") and t else None


def hook():
    have = {x[0] for x in P.LK}
    for x in NEWLK:
        if x[0] not in have:
            P.LK.append(x)
            P.LK_FA[x[0]], P.LK_ICON[x[0]], P.LK_PAGE[x[0]] = x[1], x[2], x[3]
    P.LOCK_WORDS.update(WORDS)
    if not getattr(P.extra_hit, "_wk_x", False):
        old = P.extra_hit

        def extra_hit(m, L):
            return old(m, L) or lock_hit(m, L)
        extra_hit._wk_x = True
        P.extra_hit = extra_hit
    if not getattr(P._apply, "_wk_x", False):
        old_a = P._apply

        def _apply(cid, uid, label, fn):
            if label != "همه قفل":
                return old_a(cid, uid, label, fn)

            def but_text(s):                             # «قفل همه»: plain text stays free, as before
                was = P.lock_state(s, "text")
                fn(s)
                P.set_lock(s, "text", was)
            return old_a(cid, uid, label, but_text)
        _apply._wk_x = True
        P._apply = _apply
    if not getattr(P._record, "_wk_x", False):
        old_r = P._record

        def _record(cid, uid, kind, until, actor=0):
            old_r(cid, uid, kind, until, actor)
            if kind == "ban" and APP["group"](cid)["s"].get("ban_wipe") and APP.get("BOT") is not None:
                async def later():                       # a kick is a ban taken back at once: only who is still banned a moment later is meant
                    await asyncio.sleep(5)
                    ok, cm = await X.call(APP["BOT"], "getChatMember", chat_id=cid, user_id=uid)
                    if ok and cm.get("status") == "kicked":
                        await wipe(APP["BOT"], cid, find(cid, 0, uid))
                try:
                    X.bg(later(), "ban wipe")
                except RuntimeError:
                    pass
        _record._wk_x = True
        P._record = _record


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    hook()
    try:                                                 # the cleaner of before answers to «پاکسازی قدیمی» now, wherever it stands in the row
        import wpurge
        if wpurge.COMMAND.match("پاکسازی"):
            wpurge.COMMAND = re.compile(r"^[/!]?(?:پاکسازی|پاک سازی) قدیمی(?:@([A-Za-z0-9_]+))?$")
            _S["old_purge"] = True
    except Exception as e:  # noqa: BLE001
        P._log("old purge: %s" % type(e).__name__)
    X.TEXT.append(on_text)
    X.SEEN.append(seen)
    X.PRE.append(pre)
    X.TICK.append(tick)
    X.CB["x"] = on_callback
