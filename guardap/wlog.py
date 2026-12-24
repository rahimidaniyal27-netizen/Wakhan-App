"""wlog — log channel: every action of the bot and the admins goes to the group's private channel, one tidy message
per group every 10 s. Source = the bot's own `logs` table (read by id, nothing in bot.py changes) + joins/leaves.
Setup in one tap: settings → «کانال لاگ» → private chat → Telegram's chat picker (request_chat; Telegram adds Wakhan as admin).
Settings: s["log_chat"], s["log_title"], s["log_by"], s["log_cats"] {mod, prot, lock, set, join}. Installed by wpanel."""
import asyncio
import html
import random
import re
import time

P = None
APP = {}
CATS = [("mod", "مدیریت", "crown"), ("prot", "محافظت", "shield"), ("lock", "قفل‌ها", "lock"), ("set", "تنظیمات", "settings"), ("join", "ورود و خروج", "welcome")]
DEF = {"mod": 1, "prot": 1, "lock": 1, "set": 1, "join": 0}
START_RX = re.compile(r"^/start(?:@\w+)?\s+log_(-?\d+)$")
CMD_RX = re.compile(r"^[/!]?(کانال لاگ|لاگ|تنظیم لاگ|کانال گزارش)(?:@\w+)?$")
REQ = {}            # request_id -> (uid, cid, ts)
BUF = {}            # cid -> [lines]
_S = {"last": None, "task": None}
_ERR = {}           # cid -> ts of the last failure (pause 1 h)
_NAMES = {}
LOCK_FA = {"link": "لینک", "bot": "ربات", "forward": "فوروارد", "photo": "عکس", "video": "ویدیو", "gif": "گیف", "sticker": "استیکر", "voice": "ویس",
           "file": "فایل", "music": "آهنگ", "contact": "مخاطب", "location": "مکان", "poll": "نظرسنجی", "mention": "منشن", "hashtag": "هشتگ",
           "inline": "اینلاین", "keyboard": "دکمه", "english": "انگلیسی", "emoji": "ایموجی", "edit": "ویرایش", "spam": "اسپم", "game": "بازی",
           "pack": "پک استیکر", "videonote": "ویدیو مسیج", "text": "متن", "story": "استوری", "tg": "تلگرام"}
CMD_FA = {"ban": ("ban", "بن"), "unban": ("ok", "رفع بن"), "mute": ("mute", "سکوت"), "unmute": ("unmute", "رفع سکوت"), "warn": ("warn", "اخطار"),
          "unwarn": ("ok", "حذف اخطار"), "kick": ("kick", "اخراج"), "del": ("trash", "پیام پاک شد"), "purge": ("trash", "پاکسازی"),
          "promote": ("crown", "مدیر شد"), "demote": ("crown", "از مدیری برداشته شد"), "vban": ("ban", "با رای اعضا بن شد"),
          "special": ("star", "ویژه شد"), "unspecial": ("star", "از ویژه برداشته شد"), "pin": ("pin", "پین شد"), "unpin": ("pin", "پین برداشته شد"),
          "lockall": ("lock", "گروپ قفل شد"), "unlockall": ("unlock", "گروپ باز شد"), "lock": ("lock", "قفل روشن شد"), "unlock": ("unlock", "قفل باز شد"),
          "title": ("crown", "لقب گرفت"), "clear": ("trash", "پاکسازی لیست"), "backup": ("ok", "پشتیبان گروپ گرفته شد"),
          "restore": ("crown", "بازگردانی گروپ")}


def _h(x):
    return html.escape(str(x), quote=False)


def cats(s):
    c = dict(DEF)
    c.update(s.get("log_cats") or {})
    return c


def _name(cid, uid):
    if not uid:
        return ""
    k = (cid, uid)
    v = _NAMES.get(k)
    if v and time.time() - v[0] < 3600:
        return v[1]
    n = ""
    try:
        with APP["db"]() as c:
            r = c.execute("select name, username from wk_seen where chat_id=? and user_id=?", (cid, uid)).fetchone()
            if not r:
                r = c.execute("select name, username from wk_seen where user_id=? order by ts desc limit 1", (uid,)).fetchone()
        if r:
            n = (r[0] or "").strip() or ("@" + r[1] if r[1] else "")
    except Exception:
        pass
    n = re.sub(r"[<>&]", "", n)[:28] or str(uid)
    _NAMES[k] = (time.time(), n)
    if len(_NAMES) > 20000:
        _NAMES.clear()
    return n


def _who(cid, uid):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(_name(cid, uid))) if uid else ""


def _by(cid, detail):
    d = (detail or "").strip()
    if re.fullmatch(r"\d{1,15}", d) and d != "0":
        return " · توسط %s" % _who(cid, int(d))
    return ""


def line(cid, uid, kind, detail):
    """(category, html line) or None"""
    E = P.E
    k = kind or ""
    who = _who(cid, uid)
    det = (detail or "")[:80]
    if k.startswith("cmd:"):
        c = k[4:]
        if c == "set":
            return "set", "%s <b>تنظیم</b> %s%s" % (E("settings", "⚙️"), _h(det), (" · توسط %s" % who) if who else "")
        ic, fa = CMD_FA.get(c, ("crown", c))
        fb = {"ban": "🚫", "mute": "🔇", "unmute": "🔊", "warn": "⚠️", "kick": "👢", "trash": "🗑", "ok": "✅", "crown": "👑", "star": "⭐", "pin": "📌",
              "lock": "🔒", "unlock": "🔓"}.get(ic, "•")
        return "mod", "%s <b>%s</b>%s%s" % (E(ic, fb), fa, (" — " + who) if who else "", _by(cid, det))
    if k.startswith("report:"):
        a = k[7:]
        fa = {"del": "پیام گزارش‌شده پاک شد", "mute": "سکوت 1 ساعت (گزارش اعضا)", "ban": "بن (گزارش اعضا)", "warn": "اخطار (گزارش اعضا)",
              "ignore": "گزارش نادیده گرفته شد", "false": "گزارش بیجا", "undo": "کار گزارش برگردانده شد"}.get(a)
        if not fa:
            return None
        tgt = _who(cid, int(det)) if det.isdigit() else ""
        return "mod", "%s <b>%s</b>%s · توسط %s" % (E("report", "🚩"), fa, (" — " + tgt) if tgt else "", who)
    if k == "report":
        tgt = det.split(":")[0]
        return "mod", "%s <b>گزارش تازه</b>%s · از %s" % (E("report", "🚩"), (" — " + _who(cid, int(tgt))) if tgt.isdigit() else "", who)
    if k == "newbie:ok":
        return "mod", "%s <b>از دورهٔ تازه‌وارد آزاد شد</b>%s · توسط %s" % (E("ok", "✅"), (" — " + _who(cid, int(det))) if det.isdigit() else "", who)
    if k.startswith("porn") and k != "porn:pfp":
        try:
            import wreview
            if time.time() - wreview.RECENT.get((cid, uid), 0) < 120:
                return None      # the review card already shows it
        except Exception:
            pass
    if k.startswith("hv:") or k.startswith("hvreview:"):
        try:
            import wkhyper
            if k.startswith("hv:") and time.time() - wkhyper.RECENT.get((cid, uid), 0) < 120 and not (det or "").startswith("manual"):
                return None      # the hyper card already shows it
            cat = k.split(":")[1] if ":" in k else ""
            fa = wkhyper.FA.get(cat, cat)
            ic = wkhyper.ICON.get(cat, ("shield", "🛡"))
            if k.startswith("hvreview:"):
                what = {"ok": "درست بود", "no": "اشتباه بود", "clean": "سالم بود"}.get(k.split(":")[1], k)
                tgt = det.split(":")[-1] if det else ""
                return "prot", "%s <b>بازبینی هایپر ویژن (%s): %s</b> — %s · توسط %s" % (P.E("stats", "👁"), _h(wkhyper.FA.get(det.split(":")[0], "")), what, _who(cid, int(tgt)) if tgt.isdigit() else "", who)
            act = (det or "").split(":")[0]
            act_fa = {"delete": "پاک شد", "warn": "پاک شد + اخطار", "mute": "پاک شد + سکوت", "ban": "پاک شد + بن", "manual": "با دست پاک شد"}.get(act, "پاک شد")
            return "prot", "%s <b>هایپر ویژن — %s: %s</b> — %s" % (P.E(*ic), fa, act_fa, who)
        except Exception:
            return "prot", "%s <b>هایپر ویژن</b> — %s" % (P.E("shield", "🛡"), who)
    if k.startswith("review:"):
        return "prot", "%s <b>بازبینی پورن: %s</b> — %s · توسط %s" % (E("antiporn", "🔞"), "درست بود" if k.endswith("ok") else "اشتباه بود",
                                                                      _who(cid, int(det)) if det.isdigit() else "", who)
    if k.startswith("porn"):
        sub = {"pfp": "عکس پروفایل", "text": "متن", "photo": "عکس", "video": "ویدیو", "sticker": "استیکر", "gif": "گیف", "link": "لینک کانال پورن"}.get(k.split(":")[1] if ":" in k else "", "")
        return "prot", "%s <b>پورن پاک شد</b> — %s%s" % (E("antiporn", "🔞"), who, (" · " + sub) if sub else "")
    if k.startswith("tabchi"):
        act = "بن شد" if "ban" in k or "ban" in det else "سکوت شد" if "mute" in k or "mute" in det else "گرفته شد"
        return "prot", "%s <b>تبچی %s</b> — %s" % (E("spam", "🤖"), act, who)
    if k == "flood":
        return "prot", "%s <b>ضد فلود</b> — %s" % (E("flood", "🌊"), who)
    if k.startswith("word"):
        return "prot", "%s <b>کلمهٔ ممنوع پاک شد</b> — %s" % (E("text", "🤬"), who)
    if k.startswith("drug"):
        return "prot", "%s <b>تبلیغ مواد پاک شد</b> — %s" % (E("no", "💊"), who)
    if k == "gban":
        return "prot", "%s <b>لیست سیاه: بن شد</b> — %s" % (E("ban", "⛔"), who)
    if k == "raid":
        return "prot", "%s <b>ضد حمله: %s نفر بیرون شدند</b>" % (E("shield", "🛡"), _h(det))
    if k == "abm":
        return "prot", "%s <b>ضد خیانت: ادمین %s گرفته شد</b>%s" % (E("shield", "🛡"), who, " · عزل شد" if "demoted" in det else "")
    if k == "shield":
        return "prot", "%s <b>سپر مشترک: عضو تازه در گروپ دیگری گرفته شده</b> (%s) — %s" % (E("shield", "🛡"), _h(det), who)
    if k.startswith("join:"):
        a = k[5:]
        fa = {"ok": "درخواست ورود تأیید شد", "no": "درخواست ورود رد شد", "ban": "درخواست ورود رد و بن شد", "gban": "درخواست ورود: لیست سیاه، رد شد"}.get(a)
        if not fa:
            return None
        return "join", "%s <b>%s</b> — %s%s" % (E("captcha", "🧩"), fa, who, _by(cid, det) if det != "captcha" else " · با کپچا")
    if k.startswith("abm:"):
        a = k[4:]
        fa = {"soft": "ضد خیانت: هشدار به مالک", "promote": "ادمینِ تازه ساخت", "demote": "ادمینی را برداشت", "info": "نام یا عکس گروپ را عوض کرد",
              "bot": "واخان را از ادمینی برداشت", "undo": "ضد خیانت: برگردانده شد"}.get(a)
        if not fa:
            return None
        tgt = _who(cid, int(det)) if det.isdigit() else ""
        return "prot", "%s <b>%s</b>%s%s" % (E("shield", "🛡"), fa, (" — " + tgt) if tgt else "", (" · توسط %s" % who) if who else "")
    if k.startswith("lock:") or k.startswith("edit:"):
        x = k.split(":", 1)[1]
        return "lock", "%s <b>قفل %s</b> — %s" % (E("lock", "🔒"), LOCK_FA.get(x, x), who)
    if k.startswith("newbie:"):
        x = {"link": "لینک", "forward": "فوروارد", "media": "رسانه"}.get(k[7:], k[7:])
        return "lock", "%s <b>تازه‌وارد: %s پاک شد</b> — %s" % (E("welcome", "👋"), x, who)
    if k == "panel":
        return "set", "%s <b>%s</b>%s" % (E("settings", "⚙️"), _h(det), (" · توسط %s" % who) if who else "")
    if k.startswith("reply:"):
        return "set", "%s <b>پاسخ خودکار %s:</b> «%s» · توسط %s" % (E("chat", "💬"), "ساخته شد" if k.endswith("add") else "پاک شد", _h(det[:30]), who)
    return None


def member(cid, user, joined):
    try:
        g = APP["group"](cid)
        s = g["s"]
        if not s.get("log_chat") or not cats(s).get("join") or user is None or user.is_bot:
            return
        n = re.sub(r"[<>&]", "", user.first_name or "")[:28] or str(user.id)
        BUF.setdefault(cid, []).append("%s <b>%s</b> — <a href=\"tg://user?id=%d\">%s</a>" % (
            P.E("welcome" if joined else "exit", "➕" if joined else "➖"), "عضو شد" if joined else "بیرون شد", user.id, _h(n)))
    except Exception:
        pass


def _clock(cid):
    import datetime
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
        return datetime.datetime.now(tz).strftime("%H:%M")
    except Exception:
        return datetime.datetime.utcfromtimestamp(time.time() + 16200).strftime("%H:%M")


def collect():
    """read new rows of the logs table into BUF"""
    with APP["db"]() as c:
        if _S["last"] is None:
            _S["last"] = c.execute("select coalesce(max(rowid), 0) from logs").fetchone()[0]
            return
        rows = c.execute("select rowid, chat_id, user_id, kind, detail from logs where rowid>? order by rowid limit 2000", (_S["last"],)).fetchall()
    conf = {}
    for rid, cid, uid, kind, detail in rows:
        _S["last"] = max(_S["last"], rid)
        if not cid or cid > 0:
            continue
        if cid not in conf:
            try:
                s = APP["group"](cid)["s"]
                conf[cid] = cats(s) if s.get("log_chat") else None
            except Exception:
                conf[cid] = None
        if not conf[cid]:
            continue
        try:
            r = line(cid, uid, kind, detail)
        except Exception:
            r = None
        if r and conf[cid].get(r[0]):
            BUF.setdefault(cid, []).append(r[1])


async def flush(bot):
    for cid in list(BUF):
        lines = BUF.pop(cid, [])
        if not lines:
            continue
        g = APP["group"](cid)
        s = g["s"]
        ch = s.get("log_chat")
        if not ch or time.time() - _ERR.get(cid, 0) < 3600:
            continue
        title = re.sub(r"[<>&]", "", g.get("title") or s.get("title") or "")[:40]
        if not title:
            try:
                title = re.sub(r"[<>&]", "", (await bot.get_chat(cid)).title or "")[:40]
                g["title"] = title
            except Exception:
                title = str(cid)
        more = len(lines) - 30
        body = lines[:30] + (["<i>+ %d مورد دیگر</i>" % more] if more > 0 else [])
        text = "%s <b>%s</b> · %s\n\n%s" % (P.E("guard", "🛡"), _h(title), _clock(cid), "\n".join(body))
        import wi18n
        ok, res = await P.api(bot, "sendMessage", _lang=wi18n.lang_of(cid), chat_id=ch, text=text[:4090], parse_mode="HTML", disable_notification=True,
                              link_preview_options={"is_disabled": True})
        if not ok and P._emoji_err(res):
            ok, res = await P.api(bot, "sendMessage", chat_id=ch, text=P._plain_text(text)[:4090], parse_mode="HTML", disable_notification=True,
                                  link_preview_options={"is_disabled": True})
        if not ok:
            _ERR[cid] = time.time()
            P._log("log channel %s: %s" % (cid, res))
            by = s.get("log_by")
            if by and time.time() - float(s.get("log_err_note") or 0) > 86400:
                s["log_err_note"] = int(time.time())
                APP["save"](g)
                await P.api(bot, "sendMessage", chat_id=by, parse_mode="HTML",
                            text="%s <b>کانال لاگ «%s» کار نمی‌کند</b>\nواخان نمی‌تواند در کانال پیام بفرستد؛ شاید از ادمینی برداشته شده.\n"
                                 "در گروپ بنویس %s و دوباره کانال را انتخاب کن." % (P.E("alert", "⚠️"), _h(s.get("log_title") or ""), P._c("کانال لاگ")))


async def loop():
    while True:
        await asyncio.sleep(10)
        try:
            collect()
            bot = APP.get("BOT")
            if bot is not None:
                await flush(bot)
        except Exception as e:
            P._log("log loop: %s" % e)


# ---------- setup ----------
def page(cid, uid):
    s = APP["group"](cid)["s"]
    E, B = P.E, P.B
    ch = s.get("log_chat")
    me = (APP.get("ME") or {}).get("username") or ""
    link = "https://t.me/%s?start=log_%d" % (me, cid)
    lines = ["%s\n%s <b>کانال لاگ</b> · %s" % (P._crumb("تنظیمات", "کانال لاگ"), E("log", "📒"), _h(s.get("log_title") or "وصل") if ch else "وصل نیست"), ""]
    rows = []
    if not ch:
        lines.append("هر کاری که ربات و مدیران می‌کنند، در کانال خصوصی تو ثبت می‌شود.")
        lines.append("<i>دکمه را بزن؛ در پیوی ربات کانالت را از فهرست انتخاب کن.</i>")
        rows.append([B("انتخاب کانال", url=link, icon="channel")])
    else:
        if time.time() - _ERR.get(cid, 0) < 3600:
            lines.append("%s <b>واخان الان نمی‌تواند در کانال پیام بفرستد</b>؛ دوباره انتخابش کن." % E("alert", "⚠️"))
        lines.append("هر 10 ثانیه یک پیام جمع‌وجور به کانال می‌رود. چه چیزهایی ثبت شود:")
        c = cats(s)
        row = []
        for k, fa, ic in CATS:
            row.append(B("%s: %s" % (fa, "روشن" if c[k] else "خاموش"), "wp:L:c:%s" % k, "success" if c[k] else "danger", ic))
            if len(row) == 2:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        rows.append([B("عوض کردن کانال", url=link, icon="channel"), B("قطع کانال", "wp:L:off", None, "trash")])
    rows += P._nav(home="s", back="wp:s")
    return "\n".join(lines), P.KB(rows)


async def handle_text(m, tx):
    if not CMD_RX.match(tx):
        return False
    bot, cid, u = m.bot, m.chat.id, m.from_user
    rights, role = await P.rights_of(bot, cid, u.id)
    if role is None:
        return False
    await APP["_del"](bot, cid, m.message_id)
    if "settings" not in rights:
        await P.toast(bot, cid, u.id, "%s کانال لاگ حق «تنظیمات» می‌خواهد." % P.E("no", "⛔"))
        return True
    txt, kb = page(cid, u.id)
    await P.show(bot, cid, u.id, txt, kb, page="log", home="s")
    return True


async def on_callback(q, cid, uid, parts, rights):
    if "settings" not in rights:
        return await q.answer("حق تنظیمات نداری؛ مالک یا ارشد می‌تواند بدهد.", show_alert=True)
    act = parts[2] if len(parts) > 2 else "p"
    if act == "c" and len(parts) > 3 and parts[3] in DEF:
        k = parts[3]
        s = APP["group"](cid)["s"]
        c = cats(s)
        c[k] = 0 if c[k] else 1
        P._apply(cid, uid, "کانال لاگ: %s %s" % (dict((a, b) for a, b, _ in CATS)[k], "روشن" if c[k] else "خاموش"),
                 lambda s: s.__setitem__("log_cats", c))
        await q.answer("روشن شد" if c[k] else "خاموش شد")
    elif act == "off":
        P._apply(cid, uid, "کانال لاگ قطع شد", lambda s: [s.pop(x, None) for x in ("log_chat", "log_title", "log_by", "log_err_note")])
        BUF.pop(cid, None)
        await q.answer("قطع شد")
    else:
        await q.answer()
    txt, kb = page(cid, uid)
    await P.show(q.bot, cid, uid, txt, kb, page="log")


RIGHTS = {"is_anonymous": False, "can_manage_chat": False, "can_delete_messages": False, "can_manage_video_chats": False, "can_restrict_members": False,
          "can_promote_members": False, "can_change_info": False, "can_invite_users": False, "can_post_stories": False, "can_edit_stories": False,
          "can_delete_stories": False, "can_post_messages": True}


async def handle_private(m):
    """«/start log_<cid>» and the picked channel (chat_shared). True = consumed"""
    bot, u = m.bot, m.from_user
    if u is None:
        return False
    shared = getattr(m, "chat_shared", None)
    if shared is not None:
        r = REQ.pop(shared.request_id, None)
        if not r or r[0] != u.id:
            return False
        return await _picked(bot, u, r[1], shared.chat_id, getattr(shared, "title", None)) or True
    mt = START_RX.match((m.text or "").strip())
    if not mt:
        return False
    cid = int(mt.group(1))
    rights, role = await P.rights_of(bot, cid, u.id)
    if "settings" not in rights:
        await P.api(bot, "sendMessage", chat_id=u.id, text="%s برای کانال لاگ این گروپ حق «تنظیمات» لازم است." % P.E("no", "⛔"), parse_mode="HTML")
        return True
    try:
        gtitle = re.sub(r"[<>&]", "", (await bot.get_chat(cid)).title or "")[:40]
    except Exception:
        gtitle = str(cid)
    rid = random.randint(1000, 2 ** 31 - 1)
    REQ[rid] = (u.id, cid, time.time())
    for k in [k for k, v in REQ.items() if time.time() - v[2] > 3600]:
        REQ.pop(k, None)
    kb = {"keyboard": [[{"text": "📢 انتخاب کانال", "request_chat": {"request_id": rid, "chat_is_channel": True, "request_title": True,
                                                                     "user_administrator_rights": RIGHTS, "bot_administrator_rights": RIGHTS}}]],
          "resize_keyboard": True, "one_time_keyboard": True, "input_field_placeholder": "کانال لاگ را انتخاب کن"}
    await P.api(bot, "sendMessage", chat_id=u.id, parse_mode="HTML", reply_markup=kb,
                text="%s <b>کانال لاگ برای %s</b>\nدکمهٔ پایین را بزن و کانالت را انتخاب کن.\n<i>تلگرام خودش واخان را در آن کانال ادمین می‌کند.</i>" % (
                    P.E("channel", "📢"), _h(gtitle)))
    return True


async def _picked(bot, u, cid, ch, title):
    rights, role = await P.rights_of(bot, cid, u.id)
    rm = {"remove_keyboard": True}
    if "settings" not in rights:
        return await P.api(bot, "sendMessage", chat_id=u.id, text="⛔ حق «تنظیمات» این گروپ را دیگر نداری.", reply_markup=rm)
    try:
        me = await bot.get_chat_member(ch, APP["ME"]["id"])
        can = me.status == "administrator" and getattr(me, "can_post_messages", True) is not False
    except Exception:
        can = False
    if not can:
        return await P.api(bot, "sendMessage", chat_id=u.id, reply_markup=rm, parse_mode="HTML",
                           text="%s واخان در آن کانال ادمین نیست یا حق فرستادن پیام ندارد. اول ادمینش کن و دوباره دکمه را بزن." % P.E("alert", "⚠️"))
    title = re.sub(r"[<>&]", "", title or "")[:40] or str(ch)
    try:
        gtitle = re.sub(r"[<>&]", "", (await bot.get_chat(cid)).title or "")[:40]
    except Exception:
        gtitle = str(cid)
    P._apply(cid, u.id, "کانال لاگ وصل شد: %s" % title, lambda s: s.update(log_chat=ch, log_title=title, log_by=u.id, log_err_note=0))
    _ERR.pop(cid, None)
    await P.api(bot, "sendMessage", chat_id=ch, parse_mode="HTML", disable_notification=True,
                text="%s <b>کانال لاگ واخان برای «%s» وصل شد</b>\nاز این به بعد کارهای ربات و مدیران اینجا ثبت می‌شود." % (P.E("ok", "✅"), _h(gtitle)))
    await P.api(bot, "sendMessage", chat_id=u.id, reply_markup=rm, parse_mode="HTML",
                text="%s کانال <b>%s</b> برای گروپ <b>%s</b> وصل شد.\n<i>در تنظیمات ← کانال لاگ می‌توانی دسته‌ها را روشن و خاموش کنی.</i>" % (
                    P.E("ok", "✅"), _h(title), _h(gtitle)))
    return True


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    if _S["task"] is None:
        try:
            _S["task"] = asyncio.get_running_loop().create_task(loop())
        except Exception:
            pass
