"""wstats — «آمار»: a weekly / monthly picture card (messages per day, busiest hours, most active members, protection),
«آمار من» privately, and automatic reports (Friday night / first day of the solar month). Installed by wpanel (rev 11)."""
import asyncio
import io
import re
import time
from datetime import datetime, timedelta, timezone

P = None
APP = {}
HOURS = {}      # (cid, day, hour) -> n
USERS = {}      # (cid, uid, day) -> [n, name]
EVENTS = {}     # (cid, day, kind) -> n
RATE = {}
_S = {"flush": None, "auto": None}
AF_M = ["حمل", "ثور", "جوزا", "سرطان", "اسد", "سنبله", "میزان", "عقرب", "قوس", "جدی", "دلو", "حوت"]
WD = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
STATS_RX = re.compile(r"^[/!]?(آمار|امار|آمار گروپ|آمار گروه|آمار هفته|stats)(?:@\w+)?$", re.I)
MONTH_RX = re.compile(r"^[/!]?(آمار ماهانه|امار ماهانه|آمار ماه)$")
ME_RX = re.compile(r"^[/!]?(آمار من|امار من)$")


def _db():
    return APP["db"]()


def tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_stat_hour(chat_id integer, day text, hour integer, n integer default 0, primary key(chat_id, day, hour));
        create table if not exists wk_stat_user(chat_id integer, user_id integer, day text, n integer default 0, name text, primary key(chat_id, user_id, day));
        create index if not exists wk_stat_user_day on wk_stat_user(chat_id, day);
        create table if not exists wk_stat_ev(chat_id integer, day text, kind text, n integer default 0, primary key(chat_id, day, kind));
        create table if not exists wk_stat_sent(chat_id integer, key text, primary key(chat_id, key));
        """)


def tz(cid):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
    except Exception:
        return timezone(timedelta(hours=4, minutes=30))


def now_local(cid):
    return datetime.now(tz(cid))


def _name(u):
    return re.sub(r"[<>&]", "", ((u.first_name or "") + " " + (u.last_name or "")).strip())[:24] or "User"


# ---------------- counting ----------------
def observe(m):
    try:
        cid = m.chat.id
        d = now_local(cid)
        day = d.strftime("%Y-%m-%d")
        if getattr(m, "left_chat_member", None) is not None:
            k = (cid, day, "left")
            EVENTS[k] = EVENTS.get(k, 0) + 1
            return
        u = m.from_user
        if not u or u.is_bot or getattr(m, "new_chat_members", None):
            return
        k = (cid, day, d.hour)
        HOURS[k] = HOURS.get(k, 0) + 1
        k = (cid, u.id, day)
        v = USERS.get(k) or [0, ""]
        v[0] += 1
        v[1] = _name(u)
        USERS[k] = v
    except Exception:
        pass


def flush():
    h, us, ev = list(HOURS.items()), list(USERS.items()), list(EVENTS.items())
    HOURS.clear(), USERS.clear(), EVENTS.clear()
    if not (h or us or ev):
        return
    with _db() as c:
        for (cid, day, hour), n in h:
            c.execute("insert into wk_stat_hour values(?,?,?,?) on conflict(chat_id,day,hour) do update set n=n+excluded.n", (cid, day, hour, n))
        for (cid, uid, day), (n, name) in us:
            c.execute("insert into wk_stat_user values(?,?,?,?,?) on conflict(chat_id,user_id,day) do update set n=n+excluded.n, name=excluded.name",
                      (cid, uid, day, n, name))
        for (cid, day, kind), n in ev:
            c.execute("insert into wk_stat_ev values(?,?,?,?) on conflict(chat_id,day,kind) do update set n=n+excluded.n", (cid, day, kind, n))


async def flusher():
    while True:
        await asyncio.sleep(60)
        try:
            flush()
        except Exception as e:
            P._log("stats flush: %s" % e)


# ---------------- data ----------------
def solar(d):
    try:
        y, mth, dd = APP["g2j"](d.year, d.month, d.day)
        return y, mth, dd
    except Exception:
        return 0, 0, 0


def fa_date(d):
    y, m, dd = solar(d)
    return "%s %d %s" % (WD[d.weekday()], dd, AF_M[m - 1]) if m else d.strftime("%Y-%m-%d")


async def collect(bot, cid, period="week"):
    flush()
    n = 7 if period == "week" else 30
    end = now_local(cid)
    days = [(end - timedelta(days=n - 1 - i)) for i in range(n)]
    keys = [d.strftime("%Y-%m-%d") for d in days]
    prev = [(end - timedelta(days=2 * n - 1 - i)).strftime("%Y-%m-%d") for i in range(n)]
    t0 = int(datetime.combine(days[0].date(), datetime.min.time(), tzinfo=tz(cid)).timestamp())
    with _db() as c:
        daily = {r[0]: (r[1], r[2]) for r in c.execute("select day, msgs, joins from daily where chat_id=? and day>=?", (cid, min(prev)))}
        hours = [0] * 24
        for hr, s in c.execute("select hour, sum(n) from wk_stat_hour where chat_id=? and day>=? group by hour", (cid, keys[0])):
            hours[int(hr)] = int(s or 0)
        users = c.execute("select user_id, max(name), sum(n) as s from wk_stat_user where chat_id=? and day>=? group by user_id order by s desc limit 5",
                          (cid, keys[0])).fetchall()
        left = c.execute("select coalesce(sum(n),0) from wk_stat_ev where chat_id=? and day>=? and kind='left'", (cid, keys[0])).fetchone()[0]
        prot = {}
        for kind, det, cnt in c.execute("select kind, '', count(*) from logs where chat_id=? and ts>=? group by kind", (cid, t0)):
            k = kind or ""
            cat = ("لینک" if k in ("lock:link", "lock:tg") else "فلود" if k == "flood" else "فحش" if k == "word" or k.startswith("word:")
                   else "پورن" if k.startswith("porn") else "قفل‌ها" if k.startswith("lock:") or k.startswith("edit:") else None)
            if cat:
                prot[cat] = prot.get(cat, 0) + cnt
        tab = c.execute("select count(*) from logs where chat_id=? and ts>=? and kind='tabchi' and (detail like 'mute%' or detail like 'ban%')", (cid, t0)).fetchone()[0]
        if tab:
            prot["تبچی"] = tab
    per_day = [daily.get(k, (0, 0))[0] for k in keys]
    joins = sum(daily.get(k, (0, 0))[1] for k in keys)
    prev_sum = sum(daily.get(k, (0, 0))[0] for k in prev)
    total = sum(per_day)
    try:
        members = await bot.get_chat_member_count(cid)
    except Exception:
        members = 0
    g = APP["group"](cid)
    return {"period": period, "title": re.sub(r"[<>&]", "", g["title"] or "")[:28], "days": days, "per_day": per_day, "total": total,
            "change": (None if not prev_sum else round((total - prev_sum) * 100 / prev_sum)), "joins": joins, "left": int(left or 0),
            "deleted": sum(prot.values()), "prot": sorted(prot.items(), key=lambda kv: -kv[1]), "hours": hours, "users": [tuple(u) for u in users],
            "members": members, "city": APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul"}


# ---------------- picture ----------------
CW, CH = 1080, 1440
RED1, RED2, CARD, LINE, TXT, MUT, GLD = (226, 72, 72), (150, 36, 46), (24, 27, 34), (44, 50, 62), (238, 240, 244), (150, 158, 172), (255, 200, 110)


def render(data):
    from PIL import Image, ImageDraw
    import wkidcard as K
    have = set(x.split("-")[-1][:-4] for x in __import__("os").listdir(K.FONTS) if x.endswith(".ttf"))
    F = lambda w, s: K.font(w if w in have else ("Bold" if w in ("Black", "Bold") else "Regular"), s)
    im = Image.new("RGB", (CW, CH), CARD)
    d = ImageDraw.Draw(im)

    def tw(t, f):
        return d.textlength(K.shape(t), font=f, **K._kw(t))

    def rtl(xr, y, t, f, c=TXT):
        w = tw(t, f)
        d.text((xr - w, y), K.shape(t), font=f, fill=c, **K._kw(t))
        return w

    def ctr(xc, y, t, f, c=TXT):
        w = tw(t, f)
        d.text((xc - w / 2, y), K.shape(t), font=f, fill=c, **K._kw(t))
    for i in range(170):
        t = i / 170
        d.line((0, i, CW, i), fill=tuple(int(RED2[k] * (1 - t) + CARD[k] * t) for k in range(3)))
    wk = data["period"] == "week"
    rtl(CW - 60, 40, ("آمار هفتهٔ %s" if wk else "آمار ماه %s") % data["title"], F("Bold", 46))
    city = {"Asia/Kabul": "کابل", "Asia/Tehran": "تهران", "Europe/Berlin": "برلین", "Europe/London": "لندن", "Asia/Dubai": "دبی",
            "Europe/Istanbul": "استانبول", "Asia/Dushanbe": "دوشنبه", "America/Toronto": "تورنتو"}.get(data["city"], "")
    rtl(CW - 60, 106, "%s تا %s%s" % (fa_date(data["days"][0]), fa_date(data["days"][-1]), (" · وقت " + city) if city else ""), F("Regular", 26), (235, 200, 200))
    d.text((60, 56), "WAKHAN GUARD", font=F("Bold", 24), fill=(255, 220, 220))
    ch = data["change"]
    kp = [("پیام‌ها", "{:,}".format(data["total"]), ("%+d%% نسبت به %s قبل" % (ch, "هفتهٔ" if wk else "ماه")) if ch is not None else "اولین دوره",
           (120, 220, 150) if (ch or 0) >= 0 else (240, 130, 130)),
          ("عضو تازه", str(data["joins"]), "%d نفر رفتند" % data["left"], MUT),
          ("پاک‌شده", "{:,}".format(data["deleted"]), "، ".join(k for k, _ in data["prot"][:3]) or "گروپ آرام بود", MUT),
          ("اعضا", "{:,}".format(data["members"]) if data["members"] else "—", "%+d این %s" % (data["joins"] - data["left"], "هفته" if wk else "ماه"),
           (120, 220, 150) if data["joins"] >= data["left"] else (240, 130, 130))]
    x, y, bw = CW - 40, 196, (CW - 80 - 3 * 20) / 4
    for t, v, s, sc in kp:
        d.rounded_rectangle((x - bw, y, x, y + 150), 22, fill=(32, 36, 46))
        rtl(x - 24, y + 18, t, F("Regular", 24), MUT)
        rtl(x - 24, y + 50, v, F("Bold", 52))
        sf = F("Regular", 19)
        while tw(s, sf) > bw - 40 and len(s) > 4:
            s = s[:-2] + "…" if not s.endswith("…") else s[:-3] + "…"
        rtl(x - 24, y + 114, s, sf, sc)
        x -= bw + 20
    # messages per day
    y = 386
    rtl(CW - 60, y, "پیام در هر روز", F("Bold", 30))
    y += 60
    vals, days = data["per_day"], data["days"]
    mx = max(vals) or 1
    chh, n = 230, len(vals)
    cw = (CW - 140) / n
    gap = 14 if n <= 7 else 4
    for i, (dd, v) in enumerate(zip(days, vals)):
        h = max(4, int(chh * v / mx)) if v else 4
        x1 = CW - 70 - i * cw - gap
        x0 = x1 - cw + 2 * gap
        col = RED1 if v == mx and v else (90, 70, 82)
        d.rounded_rectangle((x0, y + chh - h, x1, y + chh), 6 if n > 7 else 8, fill=col)
        if n <= 7:
            ctr((x0 + x1) / 2, y + chh - h - 32, "{:,}".format(v), F("Bold", 22), TXT if v == mx else MUT)
            ctr((x0 + x1) / 2, y + chh + 12, WD[dd.weekday()], F("Regular", 20), MUT)
        elif i % 5 == 0 or i == n - 1:
            ctr((x0 + x1) / 2, y + chh + 12, str(solar(dd)[2] or dd.day), F("Regular", 18), MUT)
    d.line((70, y + chh, CW - 70, y + chh), fill=LINE, width=2)
    if not wk:
        ctr(CW / 2, y - 30, "بیشترین: {:,} پیام".format(mx), F("Regular", 20), MUT)
    # busiest hours
    y = 756
    rtl(CW - 60, y, "شلوغ‌ترین ساعت‌ها", F("Bold", 30))
    hv = data["hours"]
    hm = max(hv) or 1
    if max(hv):
        pk = max(range(24), key=lambda h: hv[h] + hv[(h + 1) % 24])
        rtl(CW - 380, y + 6, "اوج: %d تا %d" % (pk, (pk + 2) % 24), F("Regular", 24), GLD)
    else:
        rtl(CW - 380, y + 6, "از امروز شمرده می‌شود", F("Regular", 22), MUT)
    y += 58
    cw2 = (CW - 140) / 24
    for h, v in enumerate(hv):
        t = v / hm
        c = tuple(int((44, 50, 62)[k] * (1 - t) + RED1[k] * t) for k in range(3))
        x1 = CW - 70 - h * cw2
        d.rounded_rectangle((x1 - cw2 + 4, y, x1, y + 54), 8, fill=c)
    for h in (0, 6, 12, 18, 23):
        x1 = CW - 70 - h * cw2
        ctr(x1 - cw2 / 2 + 2, y + 62, str(h), F("Regular", 18), MUT)
    # most active
    y = 916
    rtl(CW - 60, y, "فعال‌ترین‌ها", F("Bold", 30))
    y += 60
    users = data["users"]
    if not users:
        rtl(CW - 60, y, "از امروز شمرده می‌شود؛ هفتهٔ بعد کامل است.", F("Regular", 24), MUT)
    top = users[0][2] if users else 1
    medal = [(255, 200, 80), (200, 205, 215), (205, 130, 70)]
    for i, (uid, name, v) in enumerate(users):
        cx, cy = CW - 84, y + 20
        if i < 3:
            d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=medal[i])
            ctr(cx, cy - 15, str(i + 1), F("Bold", 24), (40, 30, 20))
        else:
            ctr(cx, cy - 15, str(i + 1), F("Bold", 24), MUT)
        nm = name or str(uid)
        nf = F("Bold", 28)
        while tw(nm, nf) > 230 and len(nm) > 3:
            nm = nm[:-2] + "…"
        rtl(CW - 124, y, nm, nf)
        rtl(170, y + 2, "{:,} پیام".format(v), F("Regular", 22), MUT)
        bx0, bx1 = 200, CW - 380
        d.rounded_rectangle((bx0, y + 14, bx1, y + 26), 6, fill=(44, 50, 62))
        d.rounded_rectangle((bx1 - max(12, int((bx1 - bx0) * v / top)), y + 14, bx1, y + 26), 6, fill=RED1 if i == 0 else (190, 110, 120))
        y += 56
    # protection
    y = 1256
    rtl(CW - 60, y, "محافظت این %s" % ("هفته" if wk else "ماه"), F("Bold", 30))
    y += 58
    x = CW - 60
    if not data["prot"]:
        rtl(x, y + 8, "چیزی برای پاک کردن نبود؛ گروپ آرام بود", F("Regular", 24), MUT)
    for t, v in data["prot"][:6]:
        s = "%s  %s" % (t, "{:,}".format(v))
        w = tw(s, F("Bold", 24)) + 40
        if x - w < 40:
            break
        d.rounded_rectangle((x - w, y, x, y + 52), 26, fill=(52, 40, 48))
        rtl(x - 20, y + 10, s, F("Bold", 24), (255, 190, 190))
        x -= w + 14
    d.text((60, CH - 48), "Wakhan Guard · @%s" % APP["ME"]["username"], font=F("Regular", 20), fill=(90, 96, 110))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=False)
    return buf.getvalue()


def caption(data):
    return "📊 <b>%s %s</b> · %s پیام · %d عضو تازه" % ("آمار هفتهٔ" if data["period"] == "week" else "آمار ماه", data["title"],
                                                       "{:,}".format(data["total"]), data["joins"])


def kb(period):
    return P.KB([[P.B(("● " if period == "week" else "") + "هفته", "wp:S:w", "success" if period == "week" else None, "calendar"),
                  P.B(("● " if period == "month" else "") + "ماه", "wp:S:m", "success" if period == "month" else None, "calendar"),
                  P.B("آمار من", "wp:S:me", None, "user_add")]])


async def send_card(bot, chat_id, cid, period, reply=0):
    from aiogram.types import BufferedInputFile, InlineKeyboardMarkup
    data = await collect(bot, cid, period)
    png = await asyncio.to_thread(render, data)
    kw = {}
    if reply:
        from aiogram.types import ReplyParameters
        kw["reply_parameters"] = ReplyParameters(message_id=reply, allow_sending_without_reply=True)
    try:
        return await bot.send_photo(chat_id, BufferedInputFile(png, "stats.png"), caption=caption(data), parse_mode="HTML",
                                    reply_markup=InlineKeyboardMarkup.model_validate(P._plain_kb(kb(period))) if chat_id == cid else None,
                                    disable_notification=True, **kw)
    except Exception as e:
        P._log("stats send: %s" % e)


async def me_text(bot, cid, u):
    flush()
    d = now_local(cid)
    day0 = (d - timedelta(days=6)).strftime("%Y-%m-%d")
    with _db() as c:
        mine = c.execute("select coalesce(sum(n),0) from wk_stat_user where chat_id=? and user_id=? and day>=?", (cid, u.id, day0)).fetchone()[0]
        rank = c.execute("select count(*) from (select user_id, sum(n) s from wk_stat_user where chat_id=? and day>=? group by user_id) where s>?",
                         (cid, day0, mine)).fetchone()[0] + 1
        try:
            import wgames
            pts = c.execute("select coalesce(points,0) from wk_game_score where chat_id=? and user_id=? and week=?", (cid, u.id, wgames._week(cid))).fetchone()
            st = wgames.streak_of(cid, u.id)
        except Exception:
            pts, st = None, 0
    lines = ["📊 <b>آمار تو در این هفته</b>", "", "💬 پیام‌ها: <b>%s</b>" % "{:,}".format(mine), "🏅 رتبه در گروپ: <b>%d</b>" % rank if mine else "🏅 هنوز پیامی شمرده نشده"]
    if pts:
        lines.append("🎮 امتیاز بازی: <b>%d</b>%s" % (pts[0], (" · 🔥 %d روز" % st) if st > 1 else ""))
    return "\n".join(lines)


async def on_callback(q):
    bot, msg = q.bot, q.message
    if msg is None:
        return await q.answer()
    cid = msg.chat.id
    act = (q.data or "").split(":")[2]
    if act == "me":
        await q.answer()
        return await P.toast(bot, cid, q.from_user.id, await me_text(bot, cid, q.from_user))
    period = "week" if act == "w" else "month"
    if time.time() - RATE.get((cid, "cb"), 0) < 5:
        return await q.answer("کمی صبر کن…")
    RATE[(cid, "cb")] = time.time()
    await q.answer("آماده می‌شود…")
    from aiogram.types import BufferedInputFile, InputMediaPhoto, InlineKeyboardMarkup
    data = await collect(bot, cid, period)
    png = await asyncio.to_thread(render, data)
    try:
        await bot.edit_message_media(chat_id=cid, message_id=msg.message_id,
                                     media=InputMediaPhoto(media=BufferedInputFile(png, "stats.png"), caption=caption(data), parse_mode="HTML"),
                                     reply_markup=InlineKeyboardMarkup.model_validate(P._plain_kb(kb(period))))
    except Exception as e:
        if "not modified" not in str(e):
            P._log("stats edit: %s" % e)


async def handle_text(m, tx):
    bot, cid, u = m.bot, m.chat.id, m.from_user
    if ME_RX.match(tx):
        await APP["_del"](bot, cid, m.message_id)
        await P.toast(bot, cid, u.id, await me_text(bot, cid, u))
        return True
    period = "month" if MONTH_RX.match(tx) else "week" if STATS_RX.match(tx) else None
    if not period:
        return False
    await APP["_del"](bot, cid, m.message_id)
    if time.time() - RATE.get((cid, period), 0) < 60:
        await P.toast(bot, cid, u.id, "📊 کارت آمار همین حالا فرستاده شد؛ کمی بالاتر را ببین.")
        return True
    RATE[(cid, period)] = time.time()
    await send_card(bot, cid, cid, period)
    return True


# ---------------- automatic reports ----------------
async def auto_loop():
    while True:
        await asyncio.sleep(60)
        try:
            bot = APP.get("BOT")
            if not bot:
                continue
            with _db() as c:
                rows = c.execute("select chat_id from groups").fetchall()
            for (cid,) in rows:
                g = APP["group"](cid)
                mode = int(g["s"].get("stats_auto") or 0)
                if not mode or not APP["active"](g):
                    continue
                d = now_local(cid)
                y, mth, dd = solar(d)
                jobs = []
                if d.weekday() == 4 and d.hour == 20 and d.minute < 10:
                    jobs.append(("week", "w" + d.strftime("%Y%m%d")))
                if dd == 1 and d.hour == 10 and d.minute < 10:
                    jobs.append(("month", "m%d%02d" % (y, mth)))
                for period, key in jobs:
                    with _db() as c:
                        if c.execute("select 1 from wk_stat_sent where chat_id=? and key=?", (cid, key)).fetchone():
                            continue
                        c.execute("insert into wk_stat_sent values(?,?)", (cid, key))
                    target = cid
                    if mode == 2:
                        a = APP["ADM"].get(cid)
                        target = a[3] if a and len(a) > 3 and a[3] else 0
                        if not target:
                            continue
                    await send_card(bot, target, cid, period)
                    await asyncio.sleep(1)
        except Exception as e:
            P._log("stats auto: %s" % e)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    try:
        loop = asyncio.get_running_loop()
        if _S["flush"] is None:
            _S["flush"] = loop.create_task(flusher())
        if _S["auto"] is None:
            _S["auto"] = loop.create_task(auto_loop())
    except Exception:
        pass
