"""WAKHAN Guard — «پیکربندی» with the names of everybody who runs the group, and «راهنما» with every command and what it does (30.12.2026):
in the group (a private panel), in the private chat with the bot («راهنما» or the button in the start message). The mini app has its own page (wmini)."""
import re, time
import wkx as X

P = None
APP = {}
# section: key of the old detailed page, title, icon, [(command, what it does, who: "" everybody · "a" admins with the right · "o" owner and senior · "m" the main owner)]
CMDS = [
 ("m", "مدیریت اعضا", ("ban", "🚫"), [
  ("سکوت", "ساکت کردن؛ «سکوت 2 ساعت» با زمان", "a"), ("حذف سکوت", "آزاد کردن", "a"), ("اخطار", "یک اخطار؛ «حذف اخطار» برمی‌دارد", "a"), ("بن", "بیرون و مسدود؛ «حذف بن» آزاد می‌کند", "a"),
  ("بن پاک", "بن و پاک شدن پیام‌هایش", "a"), ("اخراج", "بیرون، بدون مسدودی", "a"), ("برگشت", "آخرین بن یا سکوت را برمی‌گرداند", "a"), ("تنظیم ویژه", "آزاد از قفل‌ها، جز پورن", "a"), ("تایید عضو", "عضو تازه زودتر آزاد شود", "a"),
  ("لیست سکوت", "«لیست بن» هم همین‌طور", "a"), ("پاکسازی لیست سکوت", "همه آزاد؛ «پاکسازی لیست بن» هم", "a")]),
 ("c", "پاکسازی", ("trash", "🧹"), [
  ("پاکسازی", "پنل: انتخاب کن چه پاک شود؛ «پاکسازی عکس» هم می‌شود", "a"), ("حذف", "پیام ریپلای‌شده؛ «حذف 100» آخرین‌ها", "a"), ("حذف 10 دقیقه", "پیام‌های همان مدت؛ «حذف 2 ساعت»", "a"), ("حذف همه", "همهٔ پیام‌های یک نفر، با ریپلای", "a"),
  ("پاکسازی خودکار 03:00", "هر روز سر ساعت؛ تا 5 وقت", "o"), ("پاکسازی دیلیت اکانت", "بیرون کردن اکانت‌های حذف‌شده", "a"), ("پاکسازی ربات‌ها", "بیرون کردن ربات‌های غیرادمین", "a"), ("بن پاک روشن", "هر بن، پیام‌ها را هم پاک کند", "o")]),
 ("l", "قفل‌ها", ("lock", "🔒"), [
  ("قفل لینک", "به جای لینک، نام هر قفل؛ «بازکردن لینک»", "a"), ("قفل لینک اخطار", "با مجازات: اخطار، سکوت یا بن", "a"), ("قفل‌ها", "وضعیت همهٔ قفل‌ها", "a"), ("قفل همه", "همه یک‌جا؛ «بازکردن همه»", "a"),
  ("قفل گروپ", "بستن چت؛ «بازکردن گروپ»", "a"), ("قفل گروپ 2 ساعت", "می‌بندد و خودش باز می‌کند", "a"), ("قفل گروپ 23 تا 7", "هر شب خودکار", "a"), ("لیمیت 10 30", "هر عضو 10 پیام در 30 دقیقه؛ «لیمیت خاموش»", "a"), ("فیلتر کلمه", "کلمهٔ ممنوع؛ «لیست فیلتر»", "a")]),
 ("p", "محافظت", ("shield", "🛡"), [
  ("ضد پورن روشن", "عکس، فیلم، گیف، استیکر و لینک پورن", "a"), ("ضد فلود روشن", "همین‌طور: ضد تبچی، ضد حمله، ضد خیانت، کپچا، ضد فحش", "a"), ("پورنه", "یاد دادن به ربات با ریپلای؛ «خشونته»، «مواده»", "a"), ("خرابه", "این رسانه بد است؛ نوعش را می‌پرسد", "a"), ("سالمه", "این رسانه سالم است", "a"),
  ("امنیت", "وضعیت امنیت گروپ", "a"), ("پشتیبان گروپ", "نگه‌داری نام، عکس و ادمین‌ها؛ «بازگردانی»", "m"), ("ورود روشن", "هر ورود از ربات رد شود", "a"), ("کانال اجباری @id", "عضویت در کانال شرط چت", "a"), ("اد اجباری 3", "«اد 3 1 روز» موقت است", "a"), ("لینک جدید", "لینک قبلی ربات باطل می‌شود", "o")]),
 ("r", "مقام‌ها و ادمین‌ها", ("crown", "👑"), [
  ("ترفیع", "ادمین امن می‌سازد؛ «تنزل» برمی‌دارد", "o"), ("تنظیم مالک", "یک مالک دیگر؛ «حذف مالک»", "m"), ("تنظیم مالک+", "مالکی که مالک و ارشد هم تعیین می‌کند", "m"), ("لیست مالکان", "مالک‌های این گروپ", "a"), ("تنظیم ارشد", "همهٔ حق‌ها؛ «حذف ارشد»، «لیست ارشد»", "m"),
  ("پیکربندی", "نام همهٔ مالک‌ها، ارشدها و ادمین‌ها", "o"), ("ادمین‌ها", "امن یا دستی بودن هر ادمین", ""), ("دسترسی", "حق‌های یک ادمین", "o"), ("تنظیم لقب", "لقب نمایشی؛ وزیر، سلطان، ملکه", "m"), ("خیانت", "کدام کار ادمین هشدار یا عزل دارد", "m"), ("امن", "ادمین‌های دستی، ادمین امن شوند", "m"), ("ادمین ناشناس", "ناشناس‌ها هم دستور بدهند؛ «عزل ناشناس» پس می‌گیرد", "o")]),
 ("w", "خوش‌آمد و متن‌ها", ("welcome", "👋"), [
  ("تنظیم خوش‌آمد متن", "«خوش‌آمد روشن / خاموش»", "a"), ("تنظیم عکس خوش‌آمد", "ریپلای روی عکس", "a"), ("تنظیم قوانین متن", "«قوانین» برای همه", "a"), ("پاسخ کلمه = جواب", "پاسخ خودکار؛ «پاسخ‌ها»", "a"), ("پیام روزانه 09:00 متن", "هر روز سر ساعت", "a"), ("کانال لاگ", "گزارش کارها در کانال تو", "a"), ("تبلیغ", "متن و قیمت تبلیغ گروپ", "")]),
 ("t", "ابزارها", ("time", "⏰"), [
  ("تنظیمات", "پنل همهٔ تنظیم‌ها", "a"), ("تگ", "صدا زدن اعضا؛ «توقف تگ»", "a"), ("سنجاق", "«حذف سنجاق»", "a"), ("آمار", "کارت هفته؛ «آمار ماهانه»، «آمار من»", ""), ("آمار 10 نفر", "فعال‌ترین‌های امروز", ""), ("آمار 23", "هر شب آمار و 5 نفر فعال", "a"),
  ("یادآوری 2", "2 ساعت بعد صدایت می‌زند؛ «یادآوری 30» = 30 دقیقه", ""), ("ترجمه", "ریپلای روی متن", ""), ("ایدی", "آیدی و اطلاعات", ""), ("لینک گروپ", "لینک دعوت", ""), ("هوا کابل", "آب و هوای هر شهر", ""), ("اوقات نماز کابل", "وقت نماز هر شهر", ""), ("تنظیم شهر گروپ کابل", "شهر و ساعت گروپ", "a"),
  ("تاریخ", "امروز، شمسی و میلادی", ""), ("ارز", "«ارز 100 دالر»، «قیمت یورو»", ""), ("گزارش", "پیام بد را به مدیران خبر بده", ""), ("رای بن", "رای‌گیری روی پیام کسی", "")]),
 ("f", "سرگرمی", ("game", "🎮"), [
  ("بیو", "بیوی آماده؛ «بیو غمگین»، عاشقانه، خشن، سنگین، خنده‌دار، انگیزشی، شاد", ""), ("جوک", "یا «فکاهی»؛ «جوک کوتاه»، «جوک ملا»", ""), ("شعر", "«شعر حافظ»، سعدی، مولانا", ""), ("داستان", "داستان کوتاه", ""), ("دیالوگ", "گفت‌وگوی کوتاه", ""), ("فال حافظ", "فال", ""),
  ("فونت احمد", "نام با خط‌های زیبا", ""), ("استیکر", "ریپلای روی عکس؛ «عکس کن» برعکس", ""), ("+", "امتیاز به یک نفر، با ریپلای؛ «-» کم می‌کند", ""), ("لیست امتیاز", "«امتیاز من»", ""), ("بگو: متن", "ربات همان را می‌گوید", "a"),
  ("بازی", "منوی همهٔ بازی‌ها", ""), ("تاس", "دارت، بسکتبال، فوتبال، بولینگ، اسلات", ""), ("حدس کلمه", "مسابقه، معما، این یا آن، حقیقت یا جرأت", ""), ("رتبه", "امتیاز فعالیت؛ «برترین‌ها»", ""), ("جوک خاموش", "هر سرگرمی را خاموش کن: بیو، شعر، ارز…", "a")]),
 ("e", "اعضا", ("id", "🪪"), [
  ("تایید اصل", "ریپلای روی معرفی یک عضو؛ ثبت می‌شود", "a"), ("اصل من", "اصلت را روی پیام ریپلای‌شده می‌فرستد", ""), ("اصل", "با ریپلای؛ اصل همان شخص", ""), ("حذف اصل", "«لیست اصل» برای ادمین‌ها", ""), ("تولد 15 حمل", "روز تولدت؛ ربات همان روز تبریک می‌گوید؛ «تولدها»", ""),
  ("نجوا", "پیام پنهان فقط برای همان شخص", ""), ("پیوی", "درخواست چت خصوصی", ""), ("تگ نکن", "در تگ‌ها صدایت نزند", "")]),
 ("s", "اشتراک", ("premium", "💎"), [("اشتراک", "وضعیت اشتراک گروپ", "")]),
]
WHO = {"": "", "a": " <i>(ادمین)</i>", "o": " <i>(مالک و ارشد)</i>", "m": " <i>(مالک)</i>"}
ROOM = 3700


def pages(full):
    """the whole list, cut where a message would get too long (only the visible letters count)"""
    out, cur, n = [], [], 0
    for _, title, ic, rows in CMDS:
        ls = ["<b>%s</b> — %s%s" % (X.h(c), X.h(d), WHO[w] if full else "") for c, d, w in rows if full or w == ""]
        if not ls:
            continue
        body = "%s <b>%s</b>\n<blockquote expandable>%s</blockquote>" % (P.E(*ic), title, "\n".join(ls))
        k = len(re.sub(r"<[^>]+>", "", body)) + 2
        if cur and n + k > ROOM:
            out.append("\n".join(cur)); cur, n = [], 0
        cur.append(body); n += k
    return out + ["\n".join(cur)]


def page(full, i, cb, last):
    ps = pages(full); i = max(0, min(i, len(ps) - 1))
    t = "%s <b>راهنمای دستورها</b>%s\n<i>روی هر بخش بزن تا باز شود. بیشتر دستورها با ریپلای روی پیام شخص کار می‌کند.</i>\n\n%s" % (P.E("help", "❓"), " (%d از %d)" % (i + 1, len(ps)) if len(ps) > 1 else "", ps[i])
    nav = ([P.B("صفحهٔ قبل", cb % (i - 1))] if i else []) + ([P.B("صفحهٔ بعد", cb % (i + 1), "success")] if i < len(ps) - 1 else [])
    return t, P.KB([nav] + last)


# ---------------- in the group ----------------
def hook_help():
    if getattr(P.page_help, "_wk_x", False):
        return
    old, old_l = P.page_help, P.help_lines

    async def page_help(bot, cid, uid, sec=None, q=None):
        if q or (sec and not re.fullmatch(r"z\d", sec)):
            return await old(bot, cid, uid, sec, q)
        role = await P.role_of(bot, cid, uid)
        return page(bool(role), int(sec[1]) if sec else 0, "wp:h:z%d", ([[P.B("تنظیمات", "wp:s", "success")]] if role else []) + [[P.B("بستن", "wp:x", "danger")]])

    def help_lines(sec, zz=""):
        L, foot = old_l(sec, zz)
        for a, b in (("«برگرداندن بن»</b> · <b>«برگرداندن سکوت»", "«برگشت»"), ("«ورود با تأیید روشن»", "«ورود روشن»"), ("«ورود با تأیید دستی»", "«ورود دستی»"), ("«ورود با تأیید خاموش»", "«ورود خاموش»"),
                     ("«یادآوری 2 ساعت متن»", "«یادآوری 2»")):
            L = [x.replace(a, b) for x in L]
        for k, title, ic, rows in CMDS:
            home = {"c": "m", "e": "f"}.get(k, k)
            if home == sec:
                have = " ".join(L)
                L = L + ["%s %s — %s" % (P.E(*ic), P._c(c), X.h(d)) for c, d, w in rows if "«%s»" % X.h(c) not in have]
        return L, foot
    page_help._wk_x = True
    P.page_help, P.help_lines, P.HELP_INDEX = page_help, help_lines, None


# ---------------- everybody who runs the group ----------------
async def _configure(m, g):
    import wowners, wrank, wkowners
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    await APP["_del"](bot, cid, m.message_id)
    mp = await P.admin_map(bot, cid, fresh=True)
    me = await P._me(bot, cid, fresh=True)
    getattr(P, "_MEM", {}).clear()
    ids = set(mp)
    sen = [i for i in (g["s"].get("seniors") or []) if i in ids]
    if len(sen) != len(g["s"].get("seniors") or []):
        g["s"]["seniors"] = sen
        APP["save"](g)
    who = lambda u: X.link(u.id, X.name(u))
    done, S = set(), []
    row = None
    try:
        row = wowners.current(cid)
    except Exception:
        pass
    main = [who(a.user) for a in mp.values() if a.status == "creator"]
    done |= {i for i, a in mp.items() if a.status == "creator"}
    if row and row["user_id"] not in done:
        done.add(row["user_id"]); main.append(X.link(row["user_id"], X.h(str(row["name"] or row["user_id"])[:28])))
    S.append(("crown", "👑", "مالک اصلی", main or ["پیدا نشد (سازنده ناشناس است)"]))
    co = wkowners.owners(cid)
    nm = {}
    if co:
        with APP["db"]() as c:
            nm = {r[0]: r[1] for r in c.execute("select user_id, name from wk_owners where chat_id=?", (cid,)).fetchall()}
    S.append(("crown", "👑", "مالک‌ها", ["%s%s" % (X.link(i, nm.get(i) or str(i)), " (مالک+)" if plus else "") for i, plus in sorted(co.items(), key=lambda x: -x[1]) if i not in done]))
    done |= set(co)
    S.append(("star", "🎖", "ارشدها", [who(mp[i].user) for i in sen if i not in done]))
    done |= set(sen)
    rest = [(i, a) for i, a in mp.items() if i not in done and not a.user.is_bot]
    S.append(("shield", "🛡", "ادمین از طریق ربات (امن)", [who(a.user) for i, a in rest if wrank._editable(a)]))
    S.append(("warn", "⚠️", "ادمین دستی از تلگرام", [who(a.user) for i, a in rest if not wrank._editable(a)]))
    S.append(("bot", "🤖", "ربات‌های ادمین", [who(a.user) for i, a in mp.items() if a.user.is_bot]))
    warn = await P._bot_warnings(bot, cid)
    t = "%s <b>پیکربندی انجام شد</b>\n" % P.E("refresh", "🔄")
    for ic, fb, title, xs in S:
        if xs:
            t += "\n%s <b>%s</b> (%d)\n%s\n" % (P.E(ic, fb), title, len(xs), "\n".join("• " + x for x in xs[:50]) + ("\n…" if len(xs) > 50 else ""))
    if any(x[2].startswith("ادمین دستی") and x[3] for x in S):
        t += "\n<i>ادمین دستی را ربات نمی‌تواند عزل کند. برای امن شدن: از تلگرام بردار، بعد روی پیامش «ترفیع» بزن.</i>\n"
    t += "\n%s ربات: %s" % (P.E("bot", "🤖"), "ادمین با حق‌های کامل ✅" if me is not None and me.status == "administrator" and not warn else (warn or "ادمین نیست ⛔"))
    await P.show(bot, cid, uid, t, P.KB([[P.B("باز کردن تنظیمات", "wp:s", "success")], [P.B("بستن", "wp:x", "danger")]]), page="s", home="s")


# ---------------- in the private chat ----------------
def runs_a_group(uid):
    """does he have something to say in any group (known lists only, nothing is asked)"""
    try:
        import wstaff
        if uid == APP.get("OWNER") or wstaff.is_staff(uid):
            return True
    except Exception:
        pass
    if any(uid in (v[1] or {}) for v in list(P._ADMS.values())):
        return True
    for a in list((APP.get("ADM") or {}).values()):
        try:
            if a[3] == uid or uid in a[1]:
                return True
        except Exception:
            continue
    with APP["db"]() as c:
        for q in ("select 1 from wk_owners where user_id=? limit 1", "select 1 from wakhan_group_owners where user_id=? limit 1"):
            try:
                if c.execute(q, (uid,)).fetchone():
                    return True
            except Exception:
                continue
    return False


async def private(m):
    tx = P._norm(m.text)
    if m.from_user is None or not re.fullmatch(r"/?(?:راهنما|راهنمای دستورها|دستورات|دستورها|help)(?:@\w+)?", tx, re.I):
        return False
    t, k = page(runs_a_group(m.from_user.id), 0, "wp:Y:hp:%d", [])
    return bool(await X.send(m.bot, m.chat.id, t, k))


async def on_callback(q, op, parts):
    if q.message is None or q.message.chat.type != "private":
        return await q.answer()
    t, k = page(runs_a_group(q.from_user.id), int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0, "wp:Y:hp:%d", [])
    await q.answer()
    if op == "hp":
        return await X.edit(q, t, k)
    return await X.send(q.bot, q.message.chat.id, t, k)     # «hs»: from the start message, which stays


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    hook_help()
    P._configure = _configure
    import wowner
    if not getattr(wowner.handle_private, "_wk_h", False):
        old = wowner.handle_private

        async def handle_private(m):
            try:
                if await private(m):
                    return True
            except Exception as e:  # noqa: BLE001
                P._log("help pm: %s" % type(e).__name__)
            return await old(m)
        handle_private.__dict__.update(getattr(old, "__dict__", {}))
        handle_private._wk_h = True
        wowner.handle_private = handle_private
    X.CB["h"] = on_callback


# ---------------- the page of the mini app ----------------
def more_topics(topics):
    """puts the commands the mini app's own list does not have yet into its topics; new topics for cleaning and for the members"""
    who = {"": "", "a": "ادمین", "o": "مالک و ارشد", "m": "مالک"}
    have = {c for t in topics for i in t["items"] for c in [i.get("c", "")] + i["x"]}
    for k, title, ic, rows in CMDS:
        its = []
        for c, d, w in rows:
            if c in have:
                continue
            it = {"c": c, "d": d, "x": [], "s": [], "r": who[w], "reply": 1 if "ریپلای" in d or c in ("بن پاک", "پورنه", "خرابه", "سالمه", "تنظیم مالک", "تنظیم مالک+") else 0}
            it["q"] = P._norm("%s %s" % (c, d)).lower()
            its.append(it)
        if not its:
            continue
        t = next((t for t in topics if t["key"] == k), None)
        if t is not None:
            t["items"] += its
        else:
            topics.insert(min(len(topics), 1 if k == "c" else 7), {"key": k, "title": title, "icon": {"c": "trash", "e": "group"}.get(k, "help"), "foot": "پیام‌های 47 ساعت آخر پاک می‌شود؛ نجوا و پیام سنجاق‌شده می‌ماند" if k == "c" else "اصل و تولد را هر گروپ جدا نگه می‌دارد", "items": its})
