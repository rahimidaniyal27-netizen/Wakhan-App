"""wmini — Wakhan Guard mini app, settings part (approved design 24.12.2026): /wk/s serves mini.html; the page talks to
/wk/api/s/... . Every option is a switch or a short choice, saved at once through the same rules as the in-group panel
(wpanel._apply: undo snapshot + log). Labels come from the server, so Pashto / English groups get them through wi18n.
Installed from web.py (patch_mini.py: `wmini.install(app, globals())`). Payments and games stay in the old page (/wk/)."""
MINI_REV = 1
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
    with B.db() as c:
        if uid == B.OWNER:
            rows = c.execute("select chat_id from groups order by paid_until desc limit 300").fetchall()
        else:
            rows = c.execute("select g.chat_id from groups g join admins a on a.chat_id=g.chat_id where a.user_id=?", (uid,)).fetchall()
    for r in rows[:60]:
        cid = r["chat_id"]
        if uid != B.OWNER and not await B.is_admin(B.BOT, cid, uid):
            continue
        g = B.group(cid)
        s = g["s"]
        sub = sub_of(g)
        mp = await P.admin_map(B.BOT, cid)
        manual = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and not getattr(a, "can_be_edited", False))
        safe = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and getattr(a, "can_be_edited", False))
        health = "ok"
        if not sub.get("active"):
            health = "renew"
        elif not B.bot_ok(cid) or manual:
            health = "rights"
        gs.append({"id": cid, "title": g["title"] or str(cid), "sub": sub, "porn": bool(B.porn_on(g)), "manual": manual, "safe": safe, "health": health,
                   "role": "bowner" if uid == B.OWNER else B.role(cid, uid), "lang": g["lang"]})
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
    return J({"uid": uid, "name": u.get("first_name", ""), "is_owner": uid == B.OWNER, "groups": gs, "today": tot, "bot": B.ME["username"],
              "old": (W.get("WEBAPP_URL") or getattr(B, "WEBAPP_URL", "") or "")})


# ---------------- api: group ----------------
async def _group(req, u):
    try:
        cid = int(req.match_info["cid"])
    except Exception:
        raise web.HTTPBadRequest()
    uid = u["id"]
    if uid != B.OWNER and not await B.is_admin(B.BOT, cid, uid):
        raise web.HTTPForbidden()
    return B.group(cid), cid


async def _admins(cid):
    mp = await P.admin_map(B.BOT, cid, fresh=True)
    s = P.APP["group"](cid)["s"]
    sen = set(s.get("seniors") or [])
    out = []
    for a in mp.values():
        if a.user.is_bot:
            continue
        out.append({"id": a.user.id, "name": ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()[:30] or str(a.user.id),
                    "owner": a.status == "creator", "safe": bool(getattr(a, "can_be_edited", False)), "senior": a.user.id in sen,
                    "title": getattr(a, "custom_title", None) or ""})
    out.sort(key=lambda x: (not x["owner"], not x["senior"], not x["safe"], x["name"]))
    return out


async def api_group(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    s = g["s"]
    uid = u["id"]
    lang = _lang(cid)
    rights, role = await P.rights_of(B.BOT, cid, uid)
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
                d["text"] = (s.get("log_title") or "") if s.get("log_chat") else await _t("وصل نیست؛ در گروپ بنویس «کانال لاگ»", lang)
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
              "sections": sections, "days": days, "today": {"removed": sum(v for k, v in today.items() if k in ("porn", "lockp", "word", "drug", "flood")),
                                                           "tabchi": today.get("tabchi", 0), "abm": today.get("abm", 0)},
              "safe": sum(1 for a in adm if a["safe"]), "manual": sum(1 for a in adm if not a["safe"] and not a["owner"]),
              "bot_ok": B.bot_ok(cid), "ui": await _ui_strings(lang)})


UI = {"home": "خانه", "protect": "محافظت", "sub": "اشتراک", "games": "بازی", "my_groups": "گروپ‌های من", "shortcuts": "میان‌بُر", "ok": "سالم",
      "rights": "نیاز به دسترسی", "renew": "تمدید", "saved": "ذخیره شد", "fail": "ذخیره نشد", "no_edit": "فقط مالک و ارشد تغییر می‌دهند؛ تو فقط می‌بینی.",
      "removed": "پاک‌شده امروز", "tabchi": "تبچی", "abm": "هشدار خیانت", "safe": "ادمین امن", "calm": "همه چیز آرام است",
      "today": "امروز {r} پیام پاک، {t} تبچی گرفته، {a} هشدار خیانت", "stats": "آمار 7 روز", "msgs": "پیام", "joins": "ورود", "del": "پاک‌شده",
      "safe_l": "امن", "manual_l": "دستی", "owner_l": "مالک", "senior_l": "ارشد", "manual_hint": "ادمین دستی را ربات نمی‌تواند هنگام خیانت عزل کند؛ از تلگرام ادمینی‌اش را بردار تا «ادمین امن کن» بیاید.",
      "promote_hint": "ادمین تازه: در گروپ روی پیامش ریپلای کن و بنویس «ترفیع»", "link": "لینک درخواستی", "copy": "کپی", "copied": "کپی شد",
      "sub_until": "فعال تا", "sub_off": "اشتراک تمام شده", "days": "روز", "buy": "خرید و تمدید", "sub_hint": "خرید در صفحهٔ پرداخت واخان انجام می‌شود",
      "open_games": "باز کردن بازی‌ها", "back": "بازگشت", "loading": "در حال بارگذاری…", "retry": "دوباره", "auth": "این صفحه فقط از داخل تلگرام باز می‌شود",
      "none": "هنوز گروپی زیر چتر تو نیست. ربات را به گروپت اضافه و ادمین کن.", "save_text": "ذخیره", "porn_on": "ضد پورن روشن", "porn_off": "ضد پورن خاموش",
      "all_calm": "آرام", "week": "7 روز گذشته", "locks": "قفل‌ها", "locks_hint": "22 قفل · 5 حالت", "admins": "ادمین‌ها", "attention": "امروز کار داشتیم"}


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
    rights, role = await P.rights_of(B.BOT, cid, uid)
    boss = role in ("developer", "owner", "assistant")
    if not boss and "settings" not in rights:
        raise web.HTTPForbidden()
    s = g["s"]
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
    if spec is None or spec[1] in ("A", "S"):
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
        note = await wjoin.set_mode(B.BOT, cid, uid, m)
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
        if k == "porn_level" or k == "newbie_h" or k == "report":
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
    P._apply(cid, uid, "%s = %s" % (label, val if not isinstance(val, list) else len(val)), lambda s_: s_.__setitem__(k, val))
    return J({"ok": True, "v": ", ".join(val) if isinstance(val, list) else val})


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
    app.router.add_get("/wk/api/s/g/{cid}", api_group)
    app.router.add_post("/wk/api/s/g/{cid}/set", api_set)
    B.log.info("mini app rev %d at /wk/s", MINI_REV)
