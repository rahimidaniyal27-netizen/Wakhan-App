"""wmini — Wakhan Guard mini app, settings part (approved design 24.12.2026): /wk/s serves mini.html; the page talks to
/wk/api/s/... . Every option is a switch or a short choice, saved at once through the same rules as the in-group panel
(wpanel._apply: undo snapshot + log). Labels come from the server, so Pashto / English groups get them through wi18n.
Installed from web.py (patch_mini.py: `wmini.install(app, globals())`). Payments and games stay in the old page (/wk/)."""
MINI_REV = 3
import asyncio
import html
import json
import os
import re
import time

from aiohttp import web

W = {}               # web.py globals
B = None             # bot.py module
P = None             # wpanel
HTML = None

# ---- the settings model: section -> items. type: t (switch) · c (choice) · r (range) · x (text) · L (locks) · A (admins) · S (stats)
MODEL = [
    ("quick", "حالت سریع", "zap", [
        ("preset", "c", "پیش‌تنظیم", "همهٔ قفل‌ها و محافظت‌ها را یک‌جا تنظیم می‌کند", None, [("calm", "آرام"), ("normal", "معمولی"), ("open", "باز")]),
    ]),
    ("porn", "ضد پورن", "eyeoff", [
        ("porn", "t", "ضد پورن", "عکس، ویدیو، گیف، استیکر، متن و لینک", 1),
        ("porn_level", "c", "حساسیت", "", 3, [(1, "ملایم"), (2, "معمولی"), (3, "سخت‌گیر")]),
        ("porn_action", "c", "مجازات", "", "delete", [("delete", "پاک"), ("warn", "اخطار"), ("mute", "سکوت"), ("ban", "بن")]),
        ("porn_text", "t", "فیلتر متن پورن", "", 1),
        ("graphic_violence", "t", "ضد خشونت و خون", "", 1),
        ("link_check", "t", "بررسی کانال لینک‌ها", "لینک کانال پورن پاک می‌شود، حتی وقتی لینک آزاد است", 1),
    ]),
    ("admins", "ادمین‌ها و خیانت", "shield", [
        ("abm", "t", "ضد خیانت", "اخراج یا سکوت دسته‌جمعی: اول هشدار به مالک، بعد عزل", 1),
        ("abm_soft", "r", "حد هشدار", "نفر در 1 دقیقه", 3, (2, 10)),
        ("abm_hard", "r", "حد عزل", "نفر در 3 دقیقه", 6, (3, 30)),
        ("lock_info", "t", "قفل نام و عکس گروپ", "ادمینی عوض کند، ربات خودش از پشتیبان برمی‌گرداند", 0),
        ("admins", "A", "ادمین‌های گروپ", "", None),
    ]),
    ("join", "ورود اعضا", "login", [
        ("join_mode", "c", "ورود با تأیید", "لینک گروپ درخواستی می‌شود", 0, [(1, "کپچا"), (2, "دستی"), (0, "خاموش")]),
        ("captcha", "t", "کپچای ورود", "در خود گروپ، بعد از ورود", 1),
        ("raid", "t", "ضد حمله", "ورود دسته‌جمعی → قفل 10 دقیقه", 1),
        ("shield", "t", "سپر مشترک", "گرفته‌شده در گروپ‌های دیگر → خبر به مالک", 1),
        ("tabchi", "t", "ضد تبچی", "", 1),
        ("gban", "t", "لیست سیاه", "", 1),
        ("newbie_h", "c", "دورهٔ تازه‌وارد", "", 24, [(0, "خاموش"), (6, "6 ساعت"), (24, "24 ساعت"), (72, "3 روز")]),
        ("nb_link", "t", "تازه‌وارد: لینک بسته", "", 1),
        ("nb_fwd", "t", "تازه‌وارد: فوروارد بسته", "", 1),
        ("nb_media", "t", "تازه‌وارد: رسانه بسته", "", 1),
        ("welcome", "t", "خوش‌آمد", "", 1),
        ("welcome_text", "x", "متن خوش‌آمد", "{name} و {group} جای نام می‌نشینند", ""),
    ]),
    ("spam", "ضد اسپم و قفل‌ها", "lock", [
        ("flood", "t", "ضد فلود", "", 1),
        ("flood_n", "r", "پیام", "در چند ثانیه", 6, (2, 30)),
        ("flood_t", "r", "ثانیه", "", 8, (3, 60)),
        ("ai", "t", "ضد فحش", "", 1),
        ("drugs", "t", "ضد مواد", "", 1),
        ("locks", "L", "قفل‌ها", "هر قفل 5 حالت: آزاد، پاک، اخطار، سکوت، بن", None),
        ("words", "x", "کلمه‌های ممنوع", "با ویرگول جدا کن", ""),
    ]),
    ("warn", "اخطار و مجازات", "warn", [
        ("warn_max", "r", "سقف اخطار", "", 3, (1, 10)),
        ("warn_action", "c", "در سقف", "", "mute", [("mute", "سکوت"), ("ban", "بن"), ("delete", "فقط پاک")]),
        ("warn_mute_hours", "r", "مدت سکوت", "ساعت", 24, (1, 720)),
    ]),
    ("modes", "حالت‌ها", "night", [
        ("night", "t", "حالت شبانه", "پیام اعضای عادی پاک می‌شود", 0),
        ("night_from", "r", "از ساعت", "وقت شهر گروپ", 23, (0, 23)),
        ("night_to", "r", "تا ساعت", "", 7, (0, 23)),
    ]),
    ("xp", "بازی و امتیاز", "game", [
        ("games", "t", "سرگرمی و بازی‌ها", "", 1),
        ("game_daily", "c", "بازی روز", "هر شب سر همان ساعت یک «حدس کلمه» شروع می‌شود", -1, [(-1, "خاموش"), (20, "20:00"), (21, "21:00"), (22, "22:00")]),
        ("xp", "t", "امتیاز فعالیت", "«رتبه» و «برترین‌ها»", 1),
        ("vban", "t", "رای‌گیری بن", "اعضا با «رای بن» روی پیام کسی رای می‌دهند", 1),
        ("vban_n", "r", "رای لازم برای بن", "", 5, (2, 50)),
        ("stats_auto", "c", "گزارش خودکار آمار", "جمعه‌ها 20:00 و اول هر ماه", 0, [(0, "خاموش"), (1, "در گروپ"), (2, "پیوی مالک")]),
    ]),
    ("replies", "پاسخ خودکار", "chat", [
        ("replies", "t", "پاسخ خودکار", "", 1),
        ("reply_list", "R", "پاسخ‌ها", "کلمه و جواب؛ چند جواب را با | جدا کن (تصادفی)", None),
    ]),
    ("lists", "لیست سکوت و بن", "ban", [
        ("list_mute", "M", "لیست سکوت", "فقط سکوت‌هایی که واخان زده", None),
        ("list_ban", "M", "لیست بن", "", None),
    ]),
    ("report", "گزارش و لاگ", "report", [
        ("report", "c", "گزارش‌های اعضا", "", 1, [(1, "پیوی مدیران"), (2, "در گروپ"), (0, "خاموش")]),
        ("log", "S", "کانال لاگ", "", None),
    ]),
    ("lang", "زبان و شهر", "lang", [
        ("lang", "c", "زبان ربات", "", "fa", [("fa", "دری"), ("ps", "پشتو"), ("en", "English")]),
        ("city_tz", "c", "شهرِ ساعت", "", "Asia/Kabul", None),
    ]),
]
LOCK_STATES = [("free", "آزاد"), ("delete", "پاک"), ("warn", "اخطار"), ("mute", "سکوت"), ("ban", "بن")]


def _bot_ok(cid):
    f = P.APP.get("bot_ok") or getattr(B, "bot_ok", None)
    try:
        return bool(f(cid)) if f else True
    except Exception:
        return True


def _porn_on(g):
    f = P.APP.get("porn_on") or getattr(B, "porn_on", None)
    try:
        return bool(f(g)) if f else bool(g["s"].get("porn", 1))
    except Exception:
        return bool(g["s"].get("porn", 1))


def _bot():
    return P.APP.get("BOT") or getattr(B, "BOT", None)


async def _role(cid, uid):
    try:
        return await P.role_of(_bot(), cid, uid)
    except Exception as e:
        _log("role_of %s/%s: %s" % (cid, uid, e))
        return None


async def _is_staff(uid):
    """developer (bot owner) or one of his assistants: sees every group"""
    if uid == P.APP.get("OWNER"):
        return True
    try:
        import wstaff
        return bool(wstaff.is_staff(uid))
    except Exception:
        return False


def _log(msg):
    try:
        B.log.warning("mini: %s", msg)
    except Exception:
        pass


def J(d, status=200):
    return web.Response(text=json.dumps(d, ensure_ascii=False), status=status, content_type="application/json", charset="utf-8",
                        headers={"Cache-Control": "no-store"})


async def _user(req):
    raw = req.headers.get("X-Init") or req.query.get("init") or ""
    u = W["check_init"](raw)
    if not u:
        raise web.HTTPUnauthorized(text="init")
    return u


def _lang(cid):
    try:
        import wi18n
        return wi18n.lang_of(cid)
    except Exception:
        return "fa"


async def _t(text, lang):
    if lang == "fa" or not text:
        return text
    try:
        import wi18n
        return await wi18n.tr(text, lang)
    except Exception:
        return text


# ---------------- pages ----------------
async def page(req):
    try:
        body = open(HTML, "rb").read()
    except Exception:
        return web.Response(text="not ready", status=503)
    return web.Response(body=body, content_type="text/html", charset="utf-8", headers={"Cache-Control": "no-store, max-age=0"})


# ---------------- api: me ----------------
async def api_me(req):
    u = await _user(req)
    uid = u["id"]
    gs = []
    sub_of = W["sub_of"]
    staff = await _is_staff(uid)
    with B.db() as c:
        if staff:
            rows = c.execute("select chat_id from groups order by paid_until desc limit 300").fetchall()
        else:
            try:
                rows = c.execute("select g.chat_id from groups g join admins a on a.chat_id=g.chat_id where a.user_id=?", (uid,)).fetchall()
            except Exception:
                rows = c.execute("select chat_id from groups order by paid_until desc limit 300").fetchall()
    for r in rows[:120]:
        cid = r["chat_id"]
        role = "developer" if uid == P.APP.get("OWNER") else (await _role(cid, uid))
        if role is None:
            continue           # not an admin there (any more) → the group is not shown
        g = B.group(cid)
        s = g["s"]
        sub = sub_of(g)
        mp = await P.admin_map(_bot(), cid)
        manual = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and not getattr(a, "can_be_edited", False))
        safe = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and getattr(a, "can_be_edited", False))
        health = "ok"
        if not sub.get("active"):
            health = "renew"
        elif not _bot_ok(cid) or manual:
            health = "rights"
        gs.append({"id": cid, "title": g["title"] or str(cid), "sub": sub, "porn": bool(_porn_on(g)), "manual": manual, "safe": safe, "health": health,
                   "role": role, "lang": g["lang"]})
        if len(gs) >= 60:
            break
    gs.sort(key=lambda x: (x["health"] == "renew", x["title"]))
    today0 = int((time.time() + B.KABUL) // 86400 * 86400 - B.KABUL)
    ids = [g["id"] for g in gs]
    tot = {"removed": 0, "tabchi": 0, "abm": 0}
    if ids:
        with B.db() as c:
            q = "select kind, count(*) n from logs where ts>=? and chat_id in (%s) group by kind" % ",".join("?" * len(ids))
            for r in c.execute(q, (today0, *ids)):
                k = r["kind"]
                if k.startswith("porn") or k.startswith("lockp") or k.startswith("word") or k.startswith("drug") or k == "flood":
                    tot["removed"] += r["n"]
                elif k.startswith("tabchi"):
                    tot["tabchi"] += r["n"]
                elif k.startswith("abm"):
                    tot["abm"] += r["n"]
    return J({"uid": uid, "name": u.get("first_name", ""), "is_owner": uid == P.APP.get("OWNER"), "staff": staff, "groups": gs, "today": tot, "bot": (P.APP.get("ME") or {}).get("username", ""),
              "old": (W.get("WEBAPP_URL") or getattr(B, "WEBAPP_URL", "") or "")})


# ---------------- api: group ----------------
async def _group(req, u):
    try:
        cid = int(req.match_info["cid"])
    except Exception:
        raise web.HTTPBadRequest()
    uid = u["id"]
    role = await _role(cid, uid)
    if role is None:
        raise web.HTTPForbidden()
    return B.group(cid), cid


async def _admins(cid):
    mp = await P.admin_map(_bot(), cid, fresh=True)
    s = P.APP["group"](cid)["s"]
    sen = set(s.get("seniors") or [])
    out = []
    for a in mp.values():
        if a.user.is_bot:
            continue
        try:
            rights, _r = await P.rights_of(_bot(), cid, a.user.id)
        except Exception:
            rights = set()
        out.append({"id": a.user.id, "name": ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()[:30] or str(a.user.id),
                    "owner": a.status == "creator", "safe": bool(getattr(a, "can_be_edited", False)), "senior": a.user.id in sen,
                    "title": getattr(a, "custom_title", None) or "", "rights": sorted(rights)})
    out.sort(key=lambda x: (not x["owner"], not x["senior"], not x["safe"], x["name"]))
    return out


async def api_group(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    s = g["s"]
    uid = u["id"]
    lang = _lang(cid)
    rights, role = await P.rights_of(_bot(), cid, uid)
    can = "settings" in rights or role in ("developer", "owner", "assistant")
    sections = []
    for key, title, icon, items in MODEL:
        its = []
        for it in items:
            k, typ, label, hint, default = it[0], it[1], it[2], it[3], it[4]
            d = {"k": k, "t": typ, "label": await _t(label, lang), "hint": await _t(hint, lang)}
            if typ == "t":
                d["v"] = 1 if s.get(k, default) else 0
            elif typ == "c":
                opts = it[5] if len(it) > 5 else None
                if k == "city_tz":
                    opts = list(P.CITIES)
                    d["v"] = s.get("city_tz") or "Asia/Kabul"
                elif k == "lang":
                    d["v"] = g["lang"]
                elif k == "join_mode":
                    d["v"] = int(s.get("join_mode", 0) or 0)
                    if s.get("join_link") and d["v"]:
                        d["link"] = s["join_link"]
                elif k == "preset":
                    d["v"] = P._preset_now(s)
                elif k == "game_daily":
                    d["v"] = -1 if s.get("game_daily") is None else int(s.get("game_daily"))
                elif k == "report":
                    d["v"] = int(1 if s.get("report") is None else s.get("report"))
                elif k == "newbie_h":
                    d["v"] = 24 if s.get("newbie_h") is None else int(s.get("newbie_h"))
                elif k == "stats_auto":
                    d["v"] = int(s.get("stats_auto") or 0)
                else:
                    d["v"] = s.get(k, default)
                d["opts"] = [[a, await _t(b, lang)] for a, b in opts]
            elif typ == "r":
                d["v"] = int(s.get(k, default) or 0)
                d["min"], d["max"] = it[5]
                if k == "abm_hard" and "abm_hard" not in s and "abm_n" in s:
                    d["v"] = int(s["abm_n"])
            elif typ == "x":
                v = s.get(k, default)
                d["v"] = ", ".join(v) if isinstance(v, list) else (v or "")
            elif typ == "L":
                d["locks"] = [{"k": lk, "label": await _t(fa, lang), "v": P.lock_state(s, lk)} for lk, fa, _ic, _pg in P.LK]
                d["states"] = [[a, await _t(b, lang)] for a, b in LOCK_STATES]
            elif typ == "A":
                d["admins"] = await _admins(cid)
            elif typ == "S":
                d["v"] = bool(s.get("log_chat"))
                d["text"] = (s.get("log_title") or "") if s.get("log_chat") else await _t("وصل نیست", lang)
                try:
                    import wlog
                    c_ = wlog.cats(s)
                    d["cats"] = [{"k": ck, "label": await _t(fa, lang), "v": 1 if c_.get(ck) else 0} for ck, fa, _ic in wlog.CATS]
                except Exception:
                    d["cats"] = []
                d["pick"] = "https://t.me/%s?start=log_%d" % ((P.APP.get("ME") or {}).get("username") or "", cid)
            elif typ == "R":
                d["rows"] = _replies(cid)
                d["max"] = _reply_max()
            elif typ == "M":
                d["rows"] = await _listed(cid, "mute" if k == "list_mute" else "ban")
                d["kind"] = "mute" if k == "list_mute" else "ban"
                d["can"] = bool(can) or d["kind"] in rights
            its.append(d)
        sections.append({"key": key, "title": await _t(title, lang), "icon": icon, "items": its})
    # stats: 7 days
    now = int(time.time())
    today0 = int((now + B.KABUL) // 86400 * 86400 - B.KABUL)
    days = []
    with B.db() as c:
        for i in range(6, -1, -1):
            a = today0 - i * 86400
            day = time.strftime("%Y-%m-%d", time.gmtime(a + B.KABUL))
            r = c.execute("select msgs, joins from daily where chat_id=? and day=?", (cid, day)).fetchone()
            n = c.execute("select count(*) from logs where chat_id=? and ts>=? and ts<? and kind not like 'cmd%' and kind<>'panel'", (cid, a, a + 86400)).fetchone()[0]
            days.append({"day": day[5:], "msgs": r["msgs"] if r else 0, "joins": r["joins"] if r else 0, "removed": n})
        today = {}
        for r in c.execute("select kind, count(*) n from logs where chat_id=? and ts>=? group by kind", (cid, today0)):
            k = r["kind"].split(":")[0]
            today[k] = today.get(k, 0) + r["n"]
    adm = await _admins(cid)
    return J({"id": cid, "title": g["title"], "lang": g["lang"], "sub": W["sub_of"](g), "can_edit": bool(can), "role": role or "member",
              "rights": sorted(rights), "can_grant": P.can_grant(role), "is_owner": role in ("developer", "owner", "assistant"),
              "sections": sections, "days": days, "today": {"removed": sum(v for k, v in today.items() if k in ("porn", "lockp", "word", "drug", "flood")),
                                                           "tabchi": today.get("tabchi", 0), "abm": today.get("abm", 0)},
              "safe": sum(1 for a in adm if a["safe"]), "manual": sum(1 for a in adm if not a["safe"] and not a["owner"]),
              "bot_ok": _bot_ok(cid), "ui": await _ui_strings(lang)})


UI = {"home": "خانه", "protect": "محافظت", "sub": "اشتراک", "games": "بازی", "my_groups": "گروپ‌های من", "shortcuts": "میان‌بُر", "ok": "سالم",
      "rights": "نیاز به دسترسی", "renew": "تمدید", "saved": "ذخیره شد", "fail": "ذخیره نشد", "no_edit": "فقط مالک و ارشد تغییر می‌دهند؛ تو فقط می‌بینی.",
      "removed": "پاک‌شده امروز", "tabchi": "تبچی", "abm": "هشدار خیانت", "safe": "ادمین امن", "calm": "همه چیز آرام است",
      "today": "امروز {r} پیام پاک، {t} تبچی گرفته، {a} هشدار خیانت", "stats": "آمار 7 روز", "msgs": "پیام", "joins": "ورود", "del": "پاک‌شده",
      "safe_l": "امن", "manual_l": "دستی", "owner_l": "مالک", "senior_l": "ارشد", "manual_hint": "ادمین دستی را ربات نمی‌تواند هنگام خیانت عزل کند؛ از تلگرام ادمینی‌اش را بردار تا «ادمین امن کن» بیاید.",
      "promote_hint": "ادمین تازه: در گروپ روی پیامش ریپلای کن و بنویس «ترفیع»", "link": "لینک درخواستی", "copy": "کپی", "copied": "کپی شد",
      "sub_until": "فعال تا", "sub_off": "اشتراک تمام شده", "days": "روز", "buy": "خرید و تمدید", "sub_hint": "خرید در صفحهٔ پرداخت واخان انجام می‌شود",
      "open_games": "باز کردن بازی‌ها", "back": "بازگشت", "loading": "در حال بارگذاری…", "retry": "دوباره", "auth": "این صفحه فقط از داخل تلگرام باز می‌شود",
      "none": "هنوز گروپی زیر چتر تو نیست. ربات را به گروپت اضافه و ادمین کن.", "save_text": "ذخیره", "porn_on": "ضد پورن روشن", "porn_off": "ضد پورن خاموش",
      "all_calm": "آرام", "week": "7 روز گذشته", "locks": "قفل‌ها", "locks_hint": "22 قفل · 5 حالت", "admins": "ادمین‌ها", "attention": "امروز کار داشتیم",
      "custom": "تنظیم دلخواه", "rights_hint": "روی هر حق بزن تا باز یا بسته شود", "r_ban": "بن", "r_mute": "سکوت", "r_warn": "اخطار", "r_purge": "پاکسازی",
      "r_settings": "تنظیمات", "r_special": "ویژه", "r_pin": "سنجاق", "r_locks": "قفل‌ها", "r_tag": "تگ", "demote": "عزل از ادمینی", "demote_q": "این ادمین عزل شود؟",
      "e_protected": "حق‌های مالک و سازنده گرفته نمی‌شود", "e_owner_only": "فقط مالک گروپ می‌تواند", "e_not_admin": "این شخص دیگر ادمین نیست", "e_not_bot_promoted": "فقط ادمینی که ربات ترفیع داده عزل می‌شود",
      "empty_list": "خالی", "left_h": "{h} ساعت مانده", "mute_l": "در سکوت", "ban_l": "بن", "free": "آزاد کن", "freed": "آزاد شد",
      "mode_any": "هر جای پیام", "media_reply": "جواب رسانه‌ای", "rp_key": "کلمه (مثلاً: قوانین)", "rp_ans": "جواب — چند جواب را با | جدا کن", "rp_add": "افزودن پاسخ",
      "rp_need": "کلمه و جواب را بنویس", "deleted": "پاک شد", "e_short_key": "کلمه دست‌کم 2 حرف باشد", "e_is_command": "این کلمه دستور ربات است", "e_full": "سقف پاسخ‌ها پر است",
      "log_cats": "چه چیزهایی ثبت شود", "log_change": "عوض کردن کانال", "log_off": "قطع کانال", "log_off_q": "کانال لاگ قطع شود؟", "log_pick": "انتخاب کانال",
      "log_hint": "هر کاری که ربات و مدیران می‌کنند در کانال خصوصی تو ثبت می‌شود؛ دکمه را بزن و در پیوی ربات کانالت را انتخاب کن",
      "help": "راهنما", "help_title": "راهنما", "help_sub": "{n} دستور", "help_search": "دستور را بنویس… مثلاً سکوت",
      "help_top": "پرکاربرد", "help_none": "دستوری پیدا نشد", "help_copied": "کپی شد — در گروپ بفرست", "help_open_locks": "تنظیمات قفل‌ها",
      "help_of": "راهنمای این بخش", "help_hint": "روی هر دستور بزن تا مثال‌ها و حق لازم را ببینی؛ آیکون کپی، دستور را کپی می‌کند", "help_ex": "مثال‌ها", "help_syn": "هم‌معنی",
      "help_reply": "ریپلای", "help_all": "همه", "help_more": "همهٔ {t}", "help_results": "{n} نتیجه", "help_sub_tab": "تب اشتراک", "help_cmds": "{n} دستور", "role_developer": "سازندهٔ ربات", "role_assistant": "دستیار سازنده", "role_owner": "مالک گروپ", "role_senior": "ارشد", "role_admin": "ادمین", "role_member": "عضو"}


async def _ui_strings(lang):
    if lang == "fa":
        return UI
    out = {}
    for k, v in UI.items():
        out[k] = await _t(v, lang)
    return out


async def api_ui(req):
    await _user(req)
    lang = req.query.get("lang", "fa")
    if lang not in ("ps", "en"):
        lang = "fa"
    return J(await _ui_strings(lang))


def _replies(cid):
    try:
        import wreply
        out = []
        for r in wreply.rows(cid)[:100]:
            try:
                answers = json.loads(r.get("body") or "[]")
            except Exception:
                answers = []
            out.append({"id": r["id"], "key": r["key"], "mode": r.get("mode") or "exact", "kind": r.get("kind") or "text",
                        "answers": answers[:10], "caption": (r.get("caption") or "")[:120]})
        return out
    except Exception as e:
        _log("replies: %s" % e)
        return []


def _reply_max():
    try:
        import wreply
        return int(getattr(wreply, "MAX", 50))
    except Exception:
        return 50


async def _listed(cid, kind):
    out = []
    bot = _bot()
    now = time.time()
    for r in P._listed(cid, kind, 40):
        try:
            cm = await P._member(bot, cid, r["user_id"])
        except Exception:
            cm = None
        if kind == "mute" and cm is not None and cm.status != "restricted":
            P._forget(cid, r["user_id"], "mute")
            continue
        if kind == "ban" and cm is not None and cm.status != "kicked":
            P._forget(cid, r["user_id"], "ban")
            continue
        name = P._uname(cm.user) if cm is not None and cm.user else str(r["user_id"])
        left = int(r["until"] - now) if kind == "mute" and r.get("until") else 0
        out.append({"id": r["user_id"], "name": name, "left_h": max(0, left // 3600), "ts": r.get("ts")})
    return out


# ---------------- api: help ----------------
# Curated from wpanel.help_lines: one row per command (c), a one-line explanation (d), variants/examples (x), Afghan synonyms (s),
# the right or role it needs (r), whether it works by reply. Commands stay Dari in every language; d/foot/title are translated.
HELP_TOPICS = [
    ("m", "مدیریت اعضا", "user_remove", "ریپلای روی پیام شخص، یا آیدی عددی / یوزرنیم بعد از دستور", [
        {"c": "سکوت", "d": "عضو را ساکت می‌کند؛ بدون زمان یعنی تا باز شدن", "x": ["سکوت 30 دقیقه", "سکوت 2 ساعت"], "s": ["چپ باش", "خفه", "غالمغال نکو"], "r": "حق سکوت", "reply": 1},
        {"c": "حذف سکوت", "d": "سکوت را برمی‌دارد", "s": ["گپ بزن", "رها", "آزاد"], "r": "حق سکوت", "reply": 1},
        {"c": "اخطار", "d": "یک اخطار می‌دهد؛ 3 اخطار = سکوت 24 ساعت (در تنظیمات عوض می‌شود)", "x": ["حذف اخطار"], "r": "حق اخطار", "reply": 1},
        {"c": "بن", "d": "عضو را بیرون و مسدود می‌کند", "x": ["حذف بن"], "s": ["صیک", "برو ایلای", "بیا پس"], "r": "حق بن", "reply": 1},
        {"c": "اخراج", "d": "بیرون می‌کند ولی مسدود نمی‌کند؛ می‌تواند دوباره بیاید", "s": ["بیرون شو", "سیک"], "r": "حق بن", "reply": 1},
        {"c": "برگرداندن بن", "d": "آخرین بن یا سکوت این گروپ را برمی‌گرداند، هر کس زده باشد", "x": ["برگرداندن سکوت"]},
        {"c": "حذف", "d": "پیام ریپلای‌شده را پاک می‌کند؛ با عدد، آخرین پیام‌ها", "x": ["حذف 100"], "r": "حق پاکسازی", "reply": 1},
        {"c": "تنظیم ویژه", "d": "عضو ویژه از همهٔ قفل‌ها آزاد است، جز پورن", "x": ["حذف ویژه", "لیست ویژه"], "r": "حق ویژه", "reply": 1},
        {"c": "تایید عضو", "d": "عضو تازه را زودتر از دورهٔ تازه‌وارد آزاد می‌کند", "r": "حق ویژه", "reply": 1},
        {"c": "لیست سکوت", "d": "لیست با دکمهٔ آزاد کردن", "x": ["لیست بن", "پاکسازی لیست سکوت", "پاکسازی لیست بن"]},
        {"c": "ایدی", "d": "آیدی عددی و اطلاعات شخص؛ برای همه", "x": ["اطلاعات"], "reply": 1},
    ]),
    ("l", "قفل‌ها", "lock", "هر قفل 5 حالت دارد: آزاد ← پاک ← اخطار ← سکوت ← بن", [
        {"c": "قفل لینک", "d": "لینک‌ها پاک می‌شوند؛ به جای «لینک» نام هر قفل", "x": ["بازکردن لینک"], "r": "حق قفل‌ها"},
        {"c": "قفل لینک اخطار", "d": "قفل با مجازات: اخطار، سکوت یا بن", "x": ["قفل لینک سکوت", "قفل لینک بن"], "r": "حق قفل‌ها"},
        {"c": "قفل همه", "d": "همهٔ قفل‌ها یک‌جا؛ «قفل‌ها» وضعیت را نشان می‌دهد", "x": ["بازکردن همه", "قفل‌ها"], "r": "حق قفل‌ها"},
        {"c": "قفل گروپ", "d": "بستن چت برای همهٔ اعضا", "x": ["بازکردن گروپ"], "r": "حق تنظیمات"},
        {"c": "قفل گروپ 23 تا 7", "d": "حالت شبانه: هر شب خودکار بسته و صبح باز می‌شود", "r": "حق تنظیمات"},
        {"c": "فیلتر کلمه", "d": "کلمهٔ ممنوع؛ پیامش پاک می‌شود", "x": ["حذف فیلتر کلمه", "لیست فیلتر", "فیلتر استیکر"], "r": "حق تنظیمات"},
        {"info": "نام قفل‌ها", "d": "لینک · فوروارد · تگ · ربات · هشتگ · اینلاین · کیبورد شیشه‌ای · انگلیسی · ایموجی · ویرایش · اسپم · بازی\nرسانه: عکس · فیلم · گیف · استیکر · ویس · آهنگ · فایل · مخاطب و مکان · نظرسنجی · ورود و خروج"},
    ]),
    ("p", "محافظت", "shield", "سطح و مجازات ضد پورن و فلود را از «محافظت» همین اپ با کلید عوض کن", [
        {"c": "ضد پورن روشن", "d": "عکس، ویدیو، گیف، استیکر، متن و لینک پورن پاک می‌شود", "x": ["ضد پورن خاموش"], "r": "حق تنظیمات"},
        {"c": "ضد فلود روشن", "d": "هر محافظت را با «روشن / خاموش» می‌زنی", "x": ["ضد تبچی روشن", "ضد حمله روشن", "ضد خیانت روشن", "کپچا روشن", "ضد فحش روشن", "ضد مواد روشن", "لیست سیاه روشن"], "r": "حق تنظیمات"},
        {"c": "امنیت", "d": "وضعیت امنیت گروپ در یک نگاه"},
        {"c": "پشتیبان گروپ", "d": "نام، توضیح، عکس، اجازه‌ها، ادمین‌ها و سنجاق؛ هر روز خودکار", "x": ["بازگردانی"], "r": "مالک"},
        {"c": "ورود با تأیید روشن", "d": "لینک گروپ درخواستی می‌شود؛ کپچا در پیوی ربات یا تأیید مالک", "x": ["ورود با تأیید دستی", "ورود با تأیید خاموش"], "r": "حق تنظیمات"},
        {"c": "کانال اجباری @id", "d": "عضویت در کانال شرط چت کردن می‌شود", "x": ["حذف کانال اجباری", "اد اجباری 3"], "r": "حق تنظیمات"},
        {"c": "گزارش", "d": "پیام بد را به مدیران خبر می‌دهد؛ برای همه", "reply": 1},
        {"c": "رای بن", "d": "رای‌گیری بن روی پیام کسی که اذیت می‌کند", "reply": 1},
    ]),
    ("r", "ادمین‌ها و مقام‌ها", "crown", "حق‌های هر ادمین از «ادمین‌ها» همین اپ با یک ضربه باز یا بسته می‌شود", [
        {"c": "ترفیع", "d": "ادمینِ ربات می‌سازد؛ اگر خیانت کند در ثانیه عزل می‌شود (ادمین دستی را ربات نمی‌تواند عزل کند)", "x": ["ترفیع سبک", "تنزل"], "r": "مالک و ارشد", "reply": 1},
        {"c": "تنظیم ارشد", "d": "ارشد همهٔ حق‌ها را دارد", "x": ["حذف ارشد", "لیست ارشد"], "r": "مالک", "reply": 1},
        {"c": "دسترسی", "d": "حق‌های یک ادمین را نشان می‌دهد", "r": "مالک و ارشد", "reply": 1},
        {"c": "پیکربندی", "d": "همگام‌سازی ادمین‌ها و بررسی حق‌های ربات"},
        {"c": "ادمین‌ها", "d": "امن یا دستی بودن هر ادمین؛ برای همه"},
        {"c": "تنظیم لقب", "d": "لقب نمایشی ادمین", "x": ["تنظیم مالک", "تنظیم وزیر", "تنظیم سلطان", "تنظیم ملکه"], "r": "مالک", "reply": 1},
        {"c": "افزودن هلپر", "d": "هلپر یا ربات نجوا را به گروپ می‌آورد", "x": ["افزودن نجوا"], "r": "سازندهٔ ربات"},
    ]),
    ("w", "خوش‌آمد و متن‌ها", "welcome", "در خوش‌آمد {name} و {group} و در پاسخ خودکار {نام} و {گروپ} جای نام می‌نشینند", [
        {"c": "تنظیم خوش‌آمد متن", "d": "متن خوش‌آمد تازه", "x": ["خوش‌آمد روشن", "خوش‌آمد خاموش", "خوش‌آمد پیش‌فرض", "تست خوش‌آمد"], "r": "حق تنظیمات"},
        {"c": "تنظیم عکس خوش‌آمد", "d": "ریپلای روی عکس", "r": "حق تنظیمات", "reply": 1},
        {"c": "تنظیم قوانین متن", "d": "قوانین را همه با «قوانین» می‌بینند", "x": ["قوانین"], "r": "حق تنظیمات"},
        {"c": "کانال لاگ", "d": "کارهای ربات و مدیران در کانال خصوصی تو", "r": "حق تنظیمات"},
        {"c": "پاسخ کلمه = جواب", "d": "پاسخ خودکار؛ چند جواب با | ؛ ریپلای روی استیکر یا عکس هم می‌شود", "x": ["پاسخ هرجا کلمه = جواب", "حذف پاسخ کلمه", "پاسخ‌ها", "پاسخ خودکار"], "r": "حق تنظیمات"},
        {"c": "پیام روزانه 09:00 متن", "d": "هر روز سر همان ساعت", "x": ["لیست پیام‌ها", "حذف پیام روزانه 1"], "r": "حق تنظیمات"},
        {"c": "تبلیغ", "d": "متن و قیمت تبلیغ گروپ", "x": ["قیمت تبلیغ متن", "حذف قیمت تبلیغ"], "r": "حق تنظیمات"},
    ]),
    ("t", "ابزارها", "time", "بیشتر این‌ها با ریپلای روی پیام شخص کار می‌کنند", [
        {"c": "تگ", "d": "صدا زدن اعضا: فعال امروز، این هفته، همه، ادمین‌ها، تازه‌واردها، ویژه‌ها", "x": ["تگ متن اعلان", "توقف تگ"], "r": "حق تگ"},
        {"c": "یادآوری", "d": "سر وقت روی همان پیام صدایت می‌زند؛ برای همه", "x": ["یادآوری 2 ساعت متن", "یادآوری ساعت 21:30 متن", "یادآوری‌های من"], "reply": 1},
        {"c": "ترجمه", "d": "دری به انگلیسی، بقیه به دری؛ با دکمهٔ پرچم زبان عوض می‌شود", "x": ["ترجمه پشتو", "ترجمه متن"], "reply": 1},
        {"c": "آمار", "d": "کارت تصویری هفته و ماه", "x": ["آمار ماهانه", "آمار من", "دعوت‌ها"]},
        {"c": "لینک گروپ", "d": "لینک دعوت گروپ"},
        {"c": "سنجاق", "d": "پیام را سنجاق می‌کند", "x": ["حذف سنجاق"], "r": "حق سنجاق", "reply": 1},
        {"c": "ساعت", "d": "ساعت گروپ و وضعیت ربات", "x": ["ربات"]},
        {"c": "معاف", "d": "شخص از محدودیت‌های خودکار معاف می‌شود", "x": ["حذف معاف"], "r": "حق تنظیمات", "reply": 1},
        {"c": "انتقال تنظیمات -100...", "d": "تنظیمات این گروپ را به گروپ دیگر می‌برد", "r": "مالک"},
    ]),
    ("f", "بازی، نجوا و سرگرمی", "game", "نجواها هیچ وقت پاک نمی‌شوند", [
        {"c": "بازی", "d": "همهٔ بازی‌ها در یک منو؛ یکی را بزن تا شروع شود"},
        {"c": "تاس", "d": "فقط انیمیشن؛ ریپلای روی پیام خودت می‌آید تا معلوم باشد کی انداخت", "x": ["دارت", "بسکتبال", "فوتبال", "بولینگ", "اسلات"]},
        {"c": "حدس کلمه", "d": "هر کس زودتر بنویسد", "x": ["حدس کلمه سخت"]},
        {"c": "مسابقه", "d": "10 سوال با دسته و سطح", "x": ["این یا آن", "حقیقت یا جرأت"]},
        {"c": "معما", "d": "معما، عشق‌سنج (ریپلای) و خوش‌خنده‌ترین", "x": ["عشق‌سنج", "کی از همه خوش‌خنده‌تره؟"]},
        {"c": "فال حافظ", "d": "فال، برترین‌ها و توقف بازی", "x": ["برترین‌های بازی", "توقف بازی"]},
        {"c": "نجوا", "d": "فقط برای همان شخص باز می‌شود", "zz": "یا در کادر پیام: @ZemZemaBot متن @یوزرنیم", "reply": 1},
        {"c": "پیوی", "d": "درخواست چت خصوصی", "reply": 1},
        {"c": "تگ نکن", "d": "هر کس خودش: در تگ‌ها صدایم نزن / بزن", "x": ["تگ کن"]},
        {"c": "رتبه", "d": "امتیاز فعالیت", "x": ["برترین‌ها", "فعال‌ها"]},
        {"c": "گزارش", "d": "پیام بد را به مدیران خبر بده", "x": ["@ادمین"], "reply": 1},
    ]),
    ("s", "اشتراک", "premium", "با تمام شدن اشتراک فقط محافظت پایه می‌ماند", [
        {"c": "اشتراک", "d": "وضعیت اشتراک و ضد پورن"},
        {"c": "کریدیت 30", "d": "30 روز اضافه می‌کند", "r": "سازندهٔ ربات"},
        {"info": "خرید و تمدید", "d": "از تب «اشتراک» همین اپ"},
    ]),
]
HELP_TOP = ["سکوت", "بن", "اخطار", "قفل لینک", "ترفیع", "خوش‌آمد", "نجوا", "تگ"]
HELP_MAP = {"quick": "l", "porn": "p", "admins": "r", "join": "p", "spam": "l", "warn": "m", "modes": "l", "xp": "f", "replies": "w", "lists": "m",
            "report": "w", "lang": "t"}
_HELP = {}


def _zz_on():
    try:
        import wnajwa
        return bool(wnajwa.APP.get("zz"))
    except Exception:
        return False


def _help_items():
    zz = _zz_on()
    topics = []
    for key, title, icon, foot, items in HELP_TOPICS:
        its = []
        for it in items:
            d = dict(it)
            if d.pop("zz", None) and zz:
                d["d"] = d["d"] + "؛ " + it["zz"]
            d.setdefault("x", []); d.setdefault("s", []); d.setdefault("r", ""); d.setdefault("reply", 0)
            d["q"] = P._norm(" ".join([d.get("c", ""), d.get("info", ""), d["d"]] + d["x"] + d["s"])).lower()
            its.append(d)
        topics.append({"key": key, "title": title, "icon": icon, "foot": foot, "items": its})
    return topics


async def _help(lang):
    now = time.time()
    c = _HELP.get(lang)
    if c and now - c[0] < 600:
        return c[1]
    topics = _help_items()
    if lang != "fa":
        texts = []
        for tp in topics:
            texts += [tp["title"], tp["foot"]] + [it["d"] for it in tp["items"]] + [it["r"] for it in tp["items"]]

        async def one(t):
            try:
                return await _t(t, lang) if t else t
            except Exception:
                return t
        try:
            outs = await asyncio.wait_for(asyncio.gather(*[one(t) for t in texts]), 9)
        except Exception:
            outs = texts
        i = 0
        for tp in topics:
            tp["title"], tp["foot"] = outs[i], outs[i + 1]; i += 2
            for it in tp["items"]:
                it["d"] = outs[i]; i += 1
            for it in tp["items"]:
                it["r"] = outs[i]; i += 1
    data = {"topics": topics, "top": HELP_TOP, "map": HELP_MAP,
            "n": sum(1 + len(it["x"]) for tp in topics for it in tp["items"] if it.get("c"))}
    _HELP[lang] = (now, data)
    return data


async def api_help(req):
    await _user(req)
    lang = req.query.get("lang") or "fa"
    if lang not in ("fa", "ps", "en"):
        lang = "fa"
    return J(await _help(lang))


# ---------------- api: set ----------------
TEXT_KEYS = {"welcome_text": 500, "words": 2000}


async def api_set(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
    except Exception:
        raise web.HTTPBadRequest()
    k, v = str(d.get("key", "")), d.get("value")
    rights, role = await P.rights_of(_bot(), cid, uid)
    boss = role in ("developer", "owner", "assistant")
    if not boss and "settings" not in rights:
        raise web.HTTPForbidden()
    s = g["s"]
    if k == "preset":
        if v not in P.PRESETS:
            return J({"ok": False, "error": "bad_value"}, 400)
        P._apply(cid, uid, "پیش‌تنظیم " + P.PRESETS[v][0], lambda s_: P._apply_preset(s_, v))
        return J({"ok": True, "v": v, "reload": True})
    if k.startswith("log_cats."):
        import wlog
        ck = k[9:]
        if ck not in wlog.DEF:
            return J({"ok": False, "error": "bad_key"}, 400)
        c_ = wlog.cats(s)
        c_[ck] = 1 if v in (1, True, "1", "true") else 0
        P._apply(cid, uid, "کانال لاگ: %s %s" % (dict((a, b) for a, b, _ in wlog.CATS)[ck], "روشن" if c_[ck] else "خاموش"), lambda s_: s_.__setitem__("log_cats", c_))
        return J({"ok": True, "v": c_[ck]})
    if k == "log_off":
        P._apply(cid, uid, "کانال لاگ قطع شد", lambda s_: [s_.pop(x, None) for x in ("log_chat", "log_title", "log_by", "log_err_note")])
        try:
            import wlog
            wlog.BUF.pop(cid, None)
        except Exception:
            pass
        return J({"ok": True, "v": False})
    spec = None
    for _key, _title, _ic, items in MODEL:
        for it in items:
            if it[0] == k:
                spec = it
    if k.startswith("locks."):
        lk, st = k[6:], str(v)
        if not boss and "locks" not in rights:
            raise web.HTTPForbidden()
        if lk not in P.LK_FA or st not in dict(LOCK_STATES):
            return J({"ok": False, "error": "bad_value"}, 400)
        P._apply(cid, uid, "قفل %s: %s" % (P.LK_FA[lk], P.ST_FA[st]), lambda s_: P.set_lock(s_, lk, st))
        return J({"ok": True, "v": st})
    if spec is None or spec[1] in ("A", "S", "R", "M"):
        return J({"ok": False, "error": "bad_key"}, 400)
    typ, label, default = spec[1], spec[2], spec[4]
    if k == "join_mode":
        try:
            m = int(v)
        except Exception:
            return J({"ok": False, "error": "bad_value"}, 400)
        if m not in (0, 1, 2):
            return J({"ok": False, "error": "bad_value"}, 400)
        import wjoin
        note = await wjoin.set_mode(_bot(), cid, uid, m)
        s = B.group(cid)["s"]
        return J({"ok": int(s.get("join_mode", 0) or 0) == m, "v": int(s.get("join_mode", 0) or 0), "link": s.get("join_link", ""), "note": P._plain_text(re.sub(r"<[^>]+>", "", note))[:300]})
    if k == "lang":
        if v not in ("fa", "ps", "en"):
            return J({"ok": False, "error": "bad_value"}, 400)
        P._snapshot(cid, uid, "زبان")
        g["lang"] = v
        B.save(g)
        B.logit(cid, uid, "panel", "زبان: %s" % v)
        return J({"ok": True, "v": v})
    if typ == "t":
        val = 1 if v in (1, True, "1", "true") else 0
    elif typ == "c":
        opts = [a for a, _b in (P.CITIES if k == "city_tz" else spec[5])]
        if k in ("porn_level", "newbie_h", "report", "game_daily", "stats_auto"):
            try:
                v = int(v)
            except Exception:
                return J({"ok": False, "error": "bad_value"}, 400)
        if v not in opts:
            return J({"ok": False, "error": "bad_value"}, 400)
        val = v
    elif typ == "r":
        try:
            val = int(v)
        except Exception:
            return J({"ok": False, "error": "bad_value"}, 400)
        a, b = spec[5]
        val = max(a, min(b, val))
    elif typ == "x":
        txt = re.sub(r"[<>&]", "", str(v or ""))[:TEXT_KEYS.get(k, 500)]
        val = [w.strip().lower()[:40] for w in re.split(r"[,،\n]+", txt) if w.strip()][:200] if k == "words" else txt
    else:
        return J({"ok": False, "error": "bad_key"}, 400)
    if k == "game_daily" and val == -1:
        P._apply(cid, uid, "بازی روز: خاموش", lambda s_: s_.__setitem__("game_daily", None))
        return J({"ok": True, "v": -1})
    P._apply(cid, uid, "%s = %s" % (label, val if not isinstance(val, list) else len(val)), lambda s_: s_.__setitem__(k, val))
    return J({"ok": True, "v": ", ".join(val) if isinstance(val, list) else val})


# ---------------- api: admins (rights / senior / demote) ----------------
async def api_admin(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
        target = int(d.get("uid"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    rights, role = await P.rights_of(bot, cid, uid)
    if not P.can_grant(role):
        raise web.HTTPForbidden()
    trole = await _role(cid, target)
    act = str(d.get("action", "right"))
    if trole in ("owner", "developer", "assistant"):
        return J({"ok": False, "error": "protected"}, 400)
    if trole is None and act != "demote":
        return J({"ok": False, "error": "not_admin"}, 400)
    if trole == "senior" and role not in ("owner", "developer", "assistant"):
        return J({"ok": False, "error": "owner_only"}, 403)
    if act == "right":
        r = str(d.get("right", ""))
        if r not in P.RIGHTS:
            return J({"ok": False, "error": "bad_value"}, 400)
        tr, _ = await P.rights_of(bot, cid, target)
        new = 1 if d.get("value") in (1, True, "1", "true") else 0 if "value" in d else (0 if r in tr else 1)

        def fn(s_):
            s_.setdefault("rights", {}).setdefault(str(target), {})[r] = new
        P._apply(cid, uid, "حق %s برای %d: %s" % (P.R_FA[r], target, "داد" if new else "گرفت"), fn)
        return J({"ok": True, "v": new})
    if act == "senior":
        if role not in ("owner", "developer", "assistant"):
            return J({"ok": False, "error": "owner_only"}, 403)
        on = 1 if d.get("value") in (1, True, "1", "true") else 0

        def fn2(s_):
            sen = [i for i in (s_.get("seniors") or []) if i != target]
            if on:
                sen.append(target)
            s_["seniors"] = sen
        P._apply(cid, uid, "ارشد %d: %s" % (target, "شد" if on else "برداشته شد"), fn2)
        return J({"ok": True, "v": on})
    if act == "demote":
        try:
            import wrank
            res = await wrank._demote(bot, cid, target, uid)
            ok = bool(res) if not isinstance(res, tuple) else bool(res[0])
        except Exception as e:
            _log("demote: %s" % e)
            ok = False
        return J({"ok": ok, "error": None if ok else "not_bot_promoted"})
    return J({"ok": False, "error": "bad_action"}, 400)


# ---------------- api: free a muted / banned member ----------------
async def api_free(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
        tid = int(d.get("uid"))
        kind = str(d.get("kind"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    rights, role = await P.rights_of(bot, cid, uid)
    if kind not in ("mute", "ban") or (kind not in rights and role not in ("developer", "owner", "assistant")):
        raise web.HTTPForbidden()
    try:
        if kind == "mute":
            await P.APP["unrestrict"](bot, cid, tid)
        else:
            await bot.unban_chat_member(cid, tid, only_if_banned=True)
        P._forget(cid, tid, kind)
        P.APP["logit"](cid, tid, "cmd:un" + kind, str(uid))
        return J({"ok": True})
    except Exception as e:
        return J({"ok": False, "error": str(e)[:80]}, 400)


# ---------------- api: auto replies ----------------
async def api_reply(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
    except Exception:
        raise web.HTTPBadRequest()
    rights, role = await P.rights_of(_bot(), cid, uid)
    if "settings" not in rights and role not in ("developer", "owner", "assistant"):
        raise web.HTTPForbidden()
    import wreply
    act = str(d.get("action", "add"))
    if act == "del":
        try:
            rid = int(d.get("id"))
        except Exception:
            raise web.HTTPBadRequest()
        with wreply._db() as c:
            row = c.execute("select key from wk_reply where id=? and chat_id=?", (rid, cid)).fetchone()
            c.execute("delete from wk_reply where id=? and chat_id=?", (rid, cid))
        wreply._drop(cid)
        if row:
            P.APP["logit"](cid, uid, "reply:del", row[0])
        return J({"ok": True, "rows": _replies(cid)})
    key = wreply.norm_key(re.sub(r"[<>&]", "", str(d.get("key") or ""))[:60])
    mode = "any" if d.get("mode") == "any" else "exact"
    answers = [re.sub(r"[<>&]", "", a).strip()[:1000] for a in str(d.get("answers") or "").split("|") if a.strip()][:10]
    if not key or len(key) < 2:
        return J({"ok": False, "error": "short_key"}, 400)
    if wreply._is_command(key):
        return J({"ok": False, "error": "is_command"}, 400)
    if not answers:
        return J({"ok": False, "error": "no_answer"}, 400)
    existing = {r["key"] for r in wreply.rows(cid)}
    if key not in existing and len(existing) >= _reply_max():
        return J({"ok": False, "error": "full"}, 400)
    with wreply._db() as c:
        c.execute("insert or replace into wk_reply(chat_id, key, mode, kind, body, file_id, caption, by, ts) values(?,?,?,?,?,?,?,?,?)",
                  (cid, key, mode, "text", json.dumps(answers, ensure_ascii=False), "", "", uid, int(time.time())))
    wreply._drop(cid)
    P.APP["logit"](cid, uid, "reply:add", key)
    return J({"ok": True, "rows": _replies(cid)})


# ---------------- private chat: a button that opens the app ----------------
OPEN_RX = re.compile(r"^[/!]?(مینی‌اپ|مینی اپ|پنل|پنل وب|تنظیمات|app|panel|settings|start app)(?:@\w+)?$", re.I)


def app_url():
    base = (W.get("WEBAPP_URL") or getattr(B, "WEBAPP_URL", "") or "https://sub.kabulcafe.uk/wk/").rstrip("/")
    return base + "/s"


async def handle_private(m):
    """«پنل» in the bot's private chat → a button that opens the mini app"""
    tx = (m.text or "").strip()
    if not OPEN_RX.match(tx) and not tx.startswith("/start app"):
        return False
    import wpanel as _P
    kb = {"inline_keyboard": [[{"text": "باز کردن پنل واخان", "web_app": {"url": app_url()}, "style": "primary"}]]}
    txt = "%s <b>پنل واخان</b>\nتنظیمات گروپ‌هایت با کلید روشن و خاموش، ادمین‌ها، اشتراک و آمار." % _P.E("settings", "⚙️")
    ok, res = await _P.api(m.bot, "sendMessage", chat_id=m.chat.id, text=txt, parse_mode="HTML", reply_markup=kb)
    if not ok:
        kb["inline_keyboard"][0][0].pop("style", None)
        await _P.api(m.bot, "sendMessage", chat_id=m.chat.id, text=_P._plain_text(txt), parse_mode="HTML", reply_markup=kb)
    return True


async def set_menu(bot):
    """the ☰ button next to the private-chat input opens the new mini app (runs after bot.py's own menu setup)"""
    import wpanel as _P
    await asyncio.sleep(25)
    for cid in (0,):
        ok, res = await _P.api(bot, "setChatMenuButton", menu_button={"type": "web_app", "text": "پنل", "web_app": {"url": app_url()}})
        _P._log("mini menu button: %s" % ("ok" if ok else res))


_S = {"menu": False}


def ensure_menu(bot):
    if _S["menu"] or bot is None:
        return
    _S["menu"] = True
    try:
        asyncio.get_running_loop().create_task(set_menu(bot))
    except Exception:
        _S["menu"] = False


FONTS = {"Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf"}


async def font(req):
    name = req.match_info["name"]
    if name not in FONTS:
        raise web.HTTPNotFound()
    path = os.path.join(os.path.dirname(HTML), "wkid_fonts", name)
    if not os.path.isfile(path):
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": "public, max-age=2592000"})


def _sub_fallback(g):
    """used only if web.py has no sub_of(): active flag + days left from groups.paid_until"""
    try:
        until = int(g["paid_until"] or 0)
    except Exception:
        until = 0
    left = max(0, int((until - time.time()) // 86400))
    try:
        from wpanel import _jdate
        js = _jdate(until) if until else ""
    except Exception:
        js = time.strftime("%Y-%m-%d", time.gmtime(until + 16200)) if until else ""
    return {"active": until > time.time(), "until": js, "days": left}


def install(app, wglobals):
    """called from web.py with its globals; the bot module is wglobals["B"]"""
    global B, P, HTML
    W.update(wglobals)
    B = W["B"]
    if not callable(W.get("sub_of")):
        W["sub_of"] = _sub_fallback
    import wpanel
    P = wpanel
    HTML = os.path.join(os.path.dirname(os.path.abspath(W.get("__file__", "web.py"))), "mini.html")
    app.router.add_get("/wk/s", page)
    app.router.add_get("/wk/s/", page)
    app.router.add_get("/wk/font/{name}", font)
    app.router.add_get("/wk/api/s/me", api_me)
    app.router.add_get("/wk/api/s/ui", api_ui)
    app.router.add_get("/wk/api/s/help", api_help)
    app.router.add_get("/wk/api/s/g/{cid}", api_group)
    app.router.add_post("/wk/api/s/g/{cid}/set", api_set)
    app.router.add_post("/wk/api/s/g/{cid}/admin", api_admin)
    app.router.add_post("/wk/api/s/g/{cid}/free", api_free)
    app.router.add_post("/wk/api/s/g/{cid}/reply", api_reply)
    B.log.info("mini app rev %d at /wk/s", MINI_REV)
