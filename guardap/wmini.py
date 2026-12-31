"""wmini — Wakhan Guard mini app, settings part (approved design 24.12.2026): /wk/s serves mini.html; the page talks to
/wk/api/s/... . Every option is a switch or a short choice, saved at once through the same rules as the in-group panel
(wpanel._apply: undo snapshot + log). Labels come from the server, so Pashto / English groups get them through wi18n.
Installed from web.py (patch_mini.py: `wmini.install(app, globals())`). Payments and games stay in the old page (/wk/)."""
MINI_REV = 43
import asyncio
import contextvars
import html
import importlib
import json
import os
import re
import time

from aiohttp import web

import wmini_tr as TR

W = {}               # web.py globals
B = None             # bot.py module
P = None             # wpanel
HTML = None

# ---- the settings model: section -> items. type: t (switch) · c (choice) · r (range) · x (text) · L (locks) · A (admins) · S (stats)
HV_OPTS = [("delete", "پاک"), ("review", "بررسی"), ("punish", "پاک+مجازات"), ("off", "خاموش")]
AB_OPTS = [("off", "بی‌خیال"), ("warn", "هشدار"), ("remove", "عزل")]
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
    ("hyper", "هایپر ویژن", "eye", [
        ("hyper", "t", "هایپر ویژن", "خون، خشونت، مواد، اسلحه و… در عکس، ویدیو، گیف و استیکر — روی خود سرور. «پاک+مجازات» = همان مجازات ضد پورن", 1),
        ("hv_step", "t", "بن پله‌ای", "خون، خشونت و آزار در 7 روز: بار 1 پاک، بار 2 سکوت 1 روز، بار 3 بن", 1),
        ("hv_gore", "c", "خون و جسد", "", "delete", HV_OPTS),
        ("hv_violence", "c", "خشونت و نزاع", "", "delete", HV_OPTS),
        ("hv_drugs", "c", "مواد مخدر", "چرس، تریاک، هیروئین، شیشه، سرنگ — نه سیگار و چلم", "delete", HV_OPTS),
        ("hv_child", "c", "خشونت علیه کودک", "محتوای جنسی کودک همیشه پاک و بن می‌شود، با هشدار به مالک", "punish", HV_OPTS),
        ("hv_animal", "c", "آزار حیوان", "زدن و شکنجهٔ حیوان، سگ‌جنگی؛ نه قربانی و شکار", "delete", HV_OPTS),
        ("hv_weapon", "c", "اسلحه", "تفنگ، تفنگچه، مرمی. گروپ‌های شکار و نظامی: «بررسی» یا «خاموش»", "delete", HV_OPTS),
        ("hv_hate", "c", "نماد نفرت و تروریستی", "صلیب شکسته، پرچم داعش، KKK", "delete", HV_OPTS),
        ("hv_selfharm", "c", "خودآزاری", "بی‌سروصدا پاک می‌شود", "delete", HV_OPTS),
        ("hv_stats", "V", "کارنامهٔ 7 روز", "", 0),
    ]),
    ("admins", "ادمین‌ها و خیانت", "shield", [
        ("abm", "t", "ضد خیانت", "اخراج یا سکوت دسته‌جمعی: اول هشدار به مالک، بعد عزل", 1),
        ("abm_soft", "r", "حد هشدار", "نفر در 1 دقیقه", 3, (2, 10)),
        ("abm_hard", "r", "حد عزل", "نفر در 3 دقیقه", 6, (3, 30)),
        ("ab_kick", "c", "بن و اخراج دسته‌جمعی", "", "remove", AB_OPTS),
        ("ab_mute", "c", "سکوت دسته‌جمعی", "", "remove", AB_OPTS),
        ("ab_purge", "c", "پاک کردن دسته‌جمعی با ربات", "300 پیام در 10 دقیقه با دستور ربات", "warn", AB_OPTS),
        ("ab_promote", "c", "ادمین کردن کسی", "ادمینی که خودش کسی را ادمین کند", "warn", AB_OPTS),
        ("ab_demote", "c", "برداشتن ادمین دیگر", "", "warn", AB_OPTS),
        ("ab_info", "c", "تغییر نام یا عکس گروپ", "", "warn", AB_OPTS),
        ("ab_bot", "c", "گرفتن حق‌های ربات", "ربات را از ادمینی بردارد یا حقش را بگیرد", "warn", AB_OPTS),
        ("lock_info", "t", "قفل نام و عکس گروپ", "ادمینی عوض کند، ربات خودش از پشتیبان برمی‌گرداند", 0),
        ("admins", "A", "ادمین‌های گروپ", "", None),
        ("backup_tools", "K", "پشتیبان گروپ", "نام، عکس، اجازه‌ها، ادمین‌ها، سنجاق — هر روز خودکار", None),
    ]),
    ("join", "ورود اعضا", "login", [
        ("join_mode", "c", "ورود با تأیید", "لینک گروپ درخواستی می‌شود", 0, [(1, "کپچا"), (2, "دستی"), (0, "خاموش")]),
        ("captcha", "t", "کپچای ورود", "در خود گروپ، بعد از ورود", 1),
        ("raid", "t", "ضد حمله", "ورود دسته‌جمعی → قفل 10 دقیقه", 1),
        ("shield", "t", "سپر مشترک", "گرفته‌شده در گروپ‌های دیگر → خبر به مالک", 1),
        ("tabchi", "t", "ضد تبچی", "", 1),
        ("tabchi_mode", "c", "شیوهٔ ضد تبچی", "", "auto", [("auto", "خودکار"), ("report", "فقط گزارش")]),
        ("tb_lols", "t", "پایگاه جهانی اسپمرها", "ورودی‌ها با پایگاه LolsBot چک می‌شوند؛ اسپمرِ شناخته‌شده همان دمِ در بن می‌شود", 1),
        ("tb_folder", "t", "ورود از پوشهٔ مشترک", "تبچی‌ها با پوشهٔ چت یک‌جا وارد ده‌ها گروپ می‌شوند؛ امتیاز مشکوک می‌گیرند", 1),
        ("tb_nobots", "t", "ربات فقط با ادمین", "رباتی که عضو عادی اضافه کند حذف می‌شود", 1),
        ("tb_selfpromo", "t", "لینک رفرال ربات", "t.me/…bot?start=… پاک + 10 دقیقه سکوت", 1),
        ("tb_emoji", "t", "اسپم ایموجی سفارشی", "10 ایموجی سفارشی و بیشتر در یک پیام پاک می‌شود", 1),
        ("tb_ocr", "t", "تبلیغ روی عکس", "متنِ نوشته‌شده روی عکس خوانده می‌شود؛ تبلیغِ تصویریِ تازه‌وارد مثل تبلیغ متنی امتیاز می‌گیرد", 1),
        ("gban", "t", "لیست سیاه", "", 1),
        ("newbie_h", "c", "دورهٔ تازه‌وارد", "", 24, [(0, "خاموش"), (6, "6 ساعت"), (24, "24 ساعت"), (72, "3 روز")]),
        ("nb_link", "t", "تازه‌وارد: لینک بسته", "", 1),
        ("nb_fwd", "t", "تازه‌وارد: فوروارد بسته", "", 1),
        ("nb_media", "t", "تازه‌وارد: رسانه بسته", "", 1),
        ("welcome", "t", "خوش‌آمد", "", 1),
        ("welcome_text", "x", "متن خوش‌آمد", "{name} و {group} جای نام می‌نشینند", ""),
        ("welcome_tools", "W", "عکس و آزمایش خوش‌آمد", "عکس: در گروپ روی عکس ریپلای کن و بنویس «تنظیم عکس خوش‌آمد»", None),
        ("sched", "D", "پیام زمان‌بندی‌شده", "هر روز سر همان ساعت به وقت شهر گروپ؛ تا 5 پیام", None),
        ("ad", "x", "متن تبلیغ گروپ", "با دستور «تبلیغ» نشان داده می‌شود", ""),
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
        ("lang", "c", "زبان ربات در این گروپ", "", "fa", [("fa", "دری"), ("ps", "پشتو"), ("en", "English")]),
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


SESSION_DAYS = 7          # a signed first-party cookie keeps the app usable when Telegram re-shows a page with initData older than 24 h


def _skey():
    tok = getattr(B, "TOKEN", None) or getattr(B, "BOT_TOKEN", None) or ""
    if not tok:
        return None
    import hashlib
    return hashlib.sha256(("wk-session:" + str(tok)).encode()).digest()


def _session_token(u):
    key = _skey()
    if not key:
        return None
    import base64, hashlib, hmac
    name = base64.urlsafe_b64encode((u.get("first_name") or "")[:24].encode()).decode().rstrip("=")
    body = "%d.%d.%s" % (int(u["id"]), int(time.time()), name)
    return body + "." + hmac.new(key, body.encode(), hashlib.sha256).hexdigest()[:32]


def _session_user(req):
    return _token_user(req.cookies.get("wk_s") or "")


def _token_user(tok):
    key = _skey()
    if not tok or not key or tok.count(".") != 3:
        return None
    try:
        import base64, hashlib, hmac
        uid_s, ts_s, name, sig = tok.split(".")
        body = "%s.%s.%s" % (uid_s, ts_s, name)
        if not hmac.compare_digest(hmac.new(key, body.encode(), hashlib.sha256).hexdigest()[:32], sig):
            return None
        if time.time() - int(ts_s) > SESSION_DAYS * 86400:
            return None
        fn = base64.urlsafe_b64decode(name + "=" * (-len(name) % 4)).decode() if name else ""
        return {"id": int(uid_s), "first_name": fn, "session": True}
    except Exception:
        return None


def _why_401(raw):
    """one safe diagnostic line (no values): how long the login string is, which fields it has, how old it is"""
    try:
        import urllib.parse
        d = dict(urllib.parse.parse_qsl(raw or "", keep_blank_values=True))
        age = int(time.time()) - int(d.get("auth_date", "0") or 0) if d.get("auth_date") else None
        return "len=%d fields=%s age_s=%s" % (len(raw or ""), ",".join(sorted(k for k in d if k != "hash"))[:80] or "-", age)
    except Exception as e:
        return "len=%d parse_err=%s" % (len(raw or ""), type(e).__name__)


_401_LOG = {"n": 0, "t": 0.0}


async def _user(req):
    raw = req.headers.get("X-Init-Data") or req.headers.get("X-Init") or req.query.get("init") or ""   # the public proxy passes only X-Init-Data
    u = _token_user(raw[4:]) if raw.startswith("wks:") else W["check_init"](raw)
    if not u:
        u = _session_user(req)                      # fresh initData missing or older than 24 h: the signed session cookie decides
    if not u:
        now = time.time()
        if now - _401_LOG["t"] > 60 or _401_LOG["n"] < 20:   # a few lines, never a flood
            _401_LOG["n"] += 1; _401_LOG["t"] = now
            try:
                B.log.info("mini 401 %s %s cookie=%s", req.path, _why_401(raw), "yes" if req.cookies.get("wk_s") else "no")
            except Exception:
                pass
        raise web.HTTPUnauthorized(text="init")
    _APP_LANG.set(_pref_lang(u["id"]))
    return u


_APP_LANG = contextvars.ContextVar("wk_app_lang", default=None)      # the language this person chose for the app (one value per request)
_PREF = {}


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
        c.execute("create table if not exists wk_applang(user_id integer primary key, lang text)")


def _pref_lang(uid):
    if uid in _PREF:
        return _PREF[uid]
    try:
        with B.db() as c:
            r = c.execute("select lang from wk_applang where user_id=?", (int(uid),)).fetchone()
    except Exception:
        return None                    # table not there: the group's language decides, as before
    if len(_PREF) > 20000:
        _PREF.clear()
    _PREF[uid] = r["lang"] if r and r["lang"] in ("fa", "ps", "en") else None
    return _PREF[uid]


# ---------------- shop: the groups of THIS person, prices, order, receipt ----------------
# Prices, discount codes, orders, Stars invoices and receipts stay exactly web.py's own functions; this only gives them a new face.
class _Shim:
    """a request for web.py's handlers: same person (already checked by _user), freshly signed login, own query / body"""

    def __init__(self, u, query=None, body=None):
        import hashlib, hmac, urllib.parse
        d = {"auth_date": str(int(time.time())), "user": json.dumps({k: v for k, v in u.items() if k != "session"}, ensure_ascii=False)}
        key = hmac.new(b"WebAppData", str(B.TOKEN).encode(), hashlib.sha256).digest()
        d["hash"] = hmac.new(key, "\n".join("%s=%s" % (k, d[k]) for k in sorted(d)).encode(), hashlib.sha256).hexdigest()
        self.headers = {"X-Init-Data": urllib.parse.urlencode(d)}
        self.query, self._body, self.match_info, self.path = query or {}, body or {}, {}, "/wk/api/order"

    async def json(self):
        return self._body


async def _own_groups(uid):
    """groups where this person really is owner or admin in Telegram (also for the bot's developer), and where the bot still is"""
    ids = [r["chat_id"] for r in _all_groups() if r["chat_id"] < 0]
    if not await _is_staff(uid):
        with B.db() as c:
            known = {r[0] for r in c.execute("select chat_id from admins where user_id=?", (uid,))}
        ids = [i for i in ids if i in known]
    await _cover(ids, 4)
    ids = [i for i in ids if covered(i)][:300]
    await _warm(ids)
    out = []
    for cid in ids:
        cm = ((P._ADMS.get(cid) or (0, {}))[1] or {}).get(uid)
        st = str(getattr(getattr(cm, "status", ""), "value", getattr(cm, "status", ""))) if cm is not None else ""
        if st not in ("creator", "administrator"):
            continue
        g = B.group(cid)
        raw = _RAW_SUB[0](g) if _RAW_SUB[0] else {}
        out.append({"id": cid, "title": g["title"] or str(cid), "photo": _photo_url(cid) or "", "own": st == "creator", "sub": W["sub_of"](g),
                    "until": int(g["paid_until"] or 0), "porn_until": int(raw.get("porn_until") or 0)})
    out.sort(key=lambda x: (not x["own"], x["title"]))
    return out


_RAW_SUB = [None]
SHOP_CUR = ("AFN", "XTR", "IRT", "USDT", "TON")      # XTR = Telegram Stars; dollar and euro are not sold any more (24.12.2026)


def _star_cur(meth):
    """web.py sells Stars under the names USD / EUR: the one that is switched on carries our Stars order"""
    return next((c for c in ("USD", "EUR") if meth.get(c) == "stars"), None)


async def api_shop(req):
    u = await _user(req)
    gs = await _own_groups(u["id"])
    _photos_later([g["id"] for g in gs])
    pr = W["pricing"]()
    meth = W["methods_on"](pr)
    lp = dict(pr, month_irt=pr.get("list_irt", pr["month_irt"]), _list=1)
    mx = int(pr["max_months"])
    q, pa = W["quote"], W["porn_amount"]
    table = {cur: [[q(pr, m, 0, cur)[2], q(pr, m, 1, cur)[2], pa(pr, m, cur), q(lp, m, 0, cur)[2]] for m in range(1, mx + 1)] for cur in SHOP_CUR if cur in meth}
    sc = _star_cur(meth)
    if sc:
        rows = [(q(pr, m, 0, sc)[3], q(pr, m, 1, sc)[3], q(lp, m, 0, sc)[3]) for m in range(1, mx + 1)]
        if all(r[0] and r[1] for r in rows):
            table["XTR"] = [[a, b, b - a, c or a] for a, b, c in rows]
    return J({"groups": gs, "cur": [c for c in SHOP_CUR if c in table], "table": table, "max": mx,
              "help": getattr(B, "OWNER_USER", "") or "", "bot": (P.APP.get("ME") or {}).get("username", "")})


async def api_shop_do(req):
    """order · promo · receipt: handed to web.py's own functions (they check the rights, the price and the code again)"""
    u = await _user(req)
    try:
        d = await req.json()
    except Exception:
        raise web.HTTPBadRequest()
    act = req.match_info["act"]
    if act == "promo":
        return await W["promo_check"](_Shim(u, query={"code": str(d.get("code") or "")[:40]}))
    if act == "order":
        body = {k: d.get(k) for k in ("cid", "months", "porn", "cur", "promo")}
        if body["cur"] not in SHOP_CUR:
            return J({"ok": False, "error": "bad_choice"}, 400)
        if body["cur"] == "XTR":
            body["cur"] = _star_cur(W["methods_on"](W["pricing"]()))
        return await W["order"](_Shim(u, body=body))
    if act == "receipt":
        return await W["receipt"](_Shim(u, body={k: d.get(k) for k in ("oid", "image", "note")}))
    raise web.HTTPNotFound()


async def api_lang(req):
    """the app's own language, per person; the language the bot speaks inside a group stays a setting of that group"""
    u = await _user(req)
    try:
        lang = str((await req.json()).get("lang"))
    except Exception:
        raise web.HTTPBadRequest()
    if lang not in ("fa", "ps", "en"):
        return J({"ok": False, "error": "bad_value"}, 400)
    try:
        _tables()
        with B.db() as c:
            c.execute("insert or replace into wk_applang(user_id, lang) values(?,?)", (int(u["id"]), lang))
    except Exception as e:
        _log("app lang: %s" % e)
        return J({"ok": False, "error": "fail"}, 500)
    _PREF[u["id"]] = lang
    if lang != "fa":
        _spawn(("help", lang), _help(lang))
    return J({"ok": True, "lang": lang, "ui": await _ui_strings(lang)})


def _lang(cid):
    if _APP_LANG.get():
        return _APP_LANG.get()
    try:
        import wi18n
        return wi18n.lang_of(cid)
    except Exception:
        return "fa"


async def _t(text, lang):
    if lang == "fa" or not text:
        return text
    out = TR.label(text, lang)
    if out is not None:
        return out
    try:
        import wi18n
        if not wi18n.FA_LETTERS.search(text) or (lang == "ps" and wi18n.PS_LETTERS.search(text)):
            return text
        tpl, spans = wi18n._template(text)
        got = wi18n._get(wi18n._h(tpl), lang)
        if got is not None:
            return wi18n._fill(got, spans)
        _translate_later(text, lang)                       # never keep the page waiting: Dari now, translated the next time
        return text
    except Exception:
        return text


_TRQ = {}


def _translate_later(text, lang):
    """texts without a fixed wording (help, log lines) are translated in the background, one after another"""
    if len(_TRQ) < 600:
        _TRQ[(text, lang)] = 1

    async def work():
        import wi18n
        while _TRQ:
            k = next(iter(_TRQ))
            try:
                await wi18n.tr(k[0], k[1])
            except Exception:
                pass
            _TRQ.pop(k, None)
    if "tr" not in _REFRESH:
        _spawn("tr", work())


# ---------------- pages ----------------
_PAGE = {}


async def page(req):
    try:
        st = os.stat(HTML)
        key = (st.st_mtime_ns, st.st_size)
        if _PAGE.get("key") != key:
            import gzip
            import hashlib
            body = open(HTML, "rb").read()
            _PAGE.update(key=key, body=body, gz=gzip.compress(body, 9), tag='"%s"' % hashlib.sha256(body).hexdigest()[:20])
    except Exception:
        return web.Response(text="not ready", status=503)
    h = {"Cache-Control": "no-cache, max-age=0", "ETag": _PAGE["tag"], "Vary": "Accept-Encoding"}
    if _PAGE["tag"].strip('"') in (req.headers.get("If-None-Match") or ""):
        return web.Response(status=304, headers=h)
    if "gzip" in (req.headers.get("Accept-Encoding") or "").lower():
        return web.Response(body=_PAGE["gz"], content_type="text/html", charset="utf-8", headers={**h, "Content-Encoding": "gzip"})
    return web.Response(body=_PAGE["body"], content_type="text/html", charset="utf-8", headers=h)


def _wants_old(q):
    """the old page keeps what only it can do: calls and the invite links of rooms / chess / calls / clean-up"""
    if q.get("old"):
        return True
    sp = q.get("tgWebAppStartParam") or ""
    return bool(sp) and not q.get("p") and not re.fullmatch(r"gm?\d+|v_m\d{5,20}|p[0-9a-f]{12}c?|ludo_[A-HJ-KM-NP-Z2-9]{6}|ludo_[A-Za-z0-9_-]{16,60}|ludog_m\d{5,20}|mafia_[A-HJ-KM-NP-Z2-9]{6}|mafiag_m\d{5,20}|fisk_[A-HJ-KM-NP-Z2-9]{6}|fiskg_m\d{5,20}|chess_[A-HJ-KM-NP-Z2-9]{6}|chessg_m\d{5,20}|(?:quiz|word)_[A-HJ-KM-NP-Z2-9]{6}|(?:quiz|word)g_m\d{5,20}", sp)


@web.middleware
async def _front(req, handler):
    """/wk/ (every button, also in old messages, and the cached menu button) shows THIS app. Served in place, no redirect, so
    Telegram's login data in the address stays untouched."""
    if req.method == "GET" and req.path in ("/wk", "/wk/") and os.path.isfile(HTML or "") and not _wants_old(req.query):
        return await page(req)
    if req.path.startswith("/wk/api/s/") and req.match_info.http_exception is None:
        # wmanaged's middleware guards the OLD page's api: it only knows the header X-Init-Data and rebuilds every answer (dropping
        # our session cookie), so it answered 401 to every login of this app. Our handlers check the login and the rights themselves.
        return await req.match_info.handler(req)
    return await handler(req)


# ---------------- Telegram lookups, side by side instead of one after another ----------------
_REFRESH = {}


async def _gather(fs, limit=10):
    sem = asyncio.Semaphore(limit)

    async def one(f):
        async with sem:
            try:
                return await f
            except Exception as e:
                _log("lookup: %s" % type(e).__name__)
                return None
    return await asyncio.gather(*(one(f) for f in fs))


async def _fresh_admins(cid):
    """the admin list from Telegram with ONE call; bot.py's own list follows in the background (it asks Telegram again)"""
    try:
        lst = await _bot().get_chat_administrators(cid)
    except Exception as e:
        _log("admins %s: %s" % (cid, type(e).__name__))
        v = P._ADMS.get(cid)
        return v[1] if v else {}
    mp = {a.user.id: a for a in lst}
    P._ADMS[cid] = (time.time(), mp)
    f = P.APP.get("admins")
    if callable(f):
        if cid in (getattr(B, "ADM", None) or {}):
            _spawn(("a", cid), f(_bot(), cid, fresh=True))
        else:                                              # after a restart bot_ok() needs this list first
            try:
                await f(_bot(), cid, fresh=True)
            except Exception:
                pass
    return mp


def _spawn(key, coro):
    if key in _REFRESH:
        coro.close()
        return
    t = asyncio.get_running_loop().create_task(coro)
    _REFRESH[key] = t

    def end(t_):
        _REFRESH.pop(key, None)
        if not t_.cancelled():
            t_.exception()
    t.add_done_callback(end)


# ---- is the bot still in the group? Groups it left (or was removed from) disappear from every list. Nothing is deleted: settings and
# paid days stay in the database and the group comes back by itself as soon as the bot is added again.
_COV = {}            # cid -> ("in" | "out", ts)
_GONE_TXT = ("chat not found", "bot was kicked", "bot is not a member", "group chat was deleted", "upgraded to a supergroup", "group chat was deactivated",
             "chat was deleted", "chat_id_invalid")


def _cov_tables():
    with B.db() as c:
        c.execute("create table if not exists wk_cover(chat_id integer primary key, state text, ts integer)")
        c.execute("create table if not exists wk_gphoto(chat_id integer primary key, uid text, img blob, ts integer)")
        for r in c.execute("select chat_id, state, ts from wk_cover").fetchall():
            _COV.setdefault(r["chat_id"], (r["state"], r["ts"]))


_LEFT = {"t": 0.0, "m": {}}


def _departed():
    """groups the bot left by itself because the credit ended (wexpiry writes this down in the same second): cid -> when"""
    now = time.time()
    if now - _LEFT["t"] > 5:
        _LEFT["t"] = now
        try:
            with B.db() as c:
                _LEFT["m"] = {r[0]: int(r[1] or 0) for r in c.execute("select e.chat_id, max(e.updated) from wakhan_expiry_events e join groups g on g.chat_id=e.chat_id and g.paid_until=e.expiry "
                                                                      "where e.kind='departure' and e.state='left' group by e.chat_id")}
        except Exception:
            _LEFT["m"] = {}
    return _LEFT["m"]


def covered(cid):
    """False only when Telegram itself said that the bot is not in this group (a timeout or an unknown answer never hides a group)"""
    try:
        import wmanaged
        v = wmanaged.CACHE.get(int(cid))          # kept live by the my_chat_member updates
        if v and v[2] in ("left", "kicked", "administrator", "member", "creator"):
            on = v[2] not in ("left", "kicked")
            if cid not in _COV or (_COV[cid][0] == "in") != on:
                _COV[cid] = ("in" if on else "out", int(time.time()))
            return on
    except Exception:
        pass
    v = _COV.get(cid)
    gone = _departed().get(cid)
    if gone and (not v or v[1] <= gone):      # left after our last look at Telegram; added again later -> the newer look decides
        return False
    return not (v and v[0] == "out")


async def _cover_one(cid):
    state = None
    try:
        cm = await asyncio.wait_for(_bot().get_chat_member(cid, (P.APP.get("ME") or {}).get("id")), 8)
        st = str(getattr(cm.status, "value", cm.status))
        state = "out" if st in ("left", "kicked") or (st == "restricted" and getattr(cm, "is_member", True) is False) else "in"
    except Exception as e:
        t = str(e).lower()
        if type(e).__name__ in ("TelegramForbiddenError", "TelegramMigrateToChat") or any(x in t for x in _GONE_TXT):
            state = "out"
    if state is None:
        return
    now = int(time.time())
    _COV[cid] = (state, now)
    try:
        with B.db() as c:
            c.execute("insert or replace into wk_cover(chat_id, state, ts) values(?,?,?)", (cid, state, now))
    except Exception as e:
        _log("cover: %s" % e)


async def _cover(cids, wait=6):
    """groups never checked, and groups whose credit has ended, are checked now (side by side); older answers are renewed in the background"""
    now = time.time()
    try:
        with B.db() as c:
            ended = {r[0] for r in c.execute("select chat_id from groups where paid_until<=?", (int(now),))}
    except Exception:
        ended = set()
    new = [c for c in cids if c not in _COV or (c in ended and _COV[c][0] == "in" and now - _COV[c][1] > 20)]
    old = [c for c in cids if c not in new and now - _COV[c][1] > 900]
    if new:
        try:
            await asyncio.wait_for(_gather([_cover_one(c) for c in new]), wait)
        except Exception:
            pass
    if old:
        _spawn("cover", _gather([_cover_one(c) for c in old]))


# ---- the groups' own pictures: small copy in our database, shown through a signed address (an <img> cannot send the login header)
_PH = {}             # cid -> (photo id or "", ts of the last look)


def _photo_known(cid):
    if cid not in _PH:
        try:
            with B.db() as c:
                r = c.execute("select uid, ts from wk_gphoto where chat_id=?", (cid,)).fetchone()
            if r:
                _PH[cid] = (r["uid"] or "", r["ts"])
        except Exception:
            pass
    return _PH.get(cid)


async def _photo_one(cid):
    import io
    try:
        ch = await asyncio.wait_for(_bot().get_chat(cid), 8)
        ph = getattr(ch, "photo", None)
        uid = re.sub(r"[^A-Za-z0-9_-]", "", str(ph.small_file_unique_id)) if ph else ""
        old, now = _photo_known(cid), int(time.time())
        if old is not None and old[0] == uid:
            _PH[cid] = (uid, now)
            with B.db() as c:
                c.execute("update wk_gphoto set ts=? where chat_id=?", (now, cid))
            return
        img = None
        if uid:
            buf = io.BytesIO()
            await asyncio.wait_for(_bot().download(ph.small_file_id, destination=buf), 12)
            img = buf.getvalue()
            if not (200 < len(img) < 300000):
                return
        with B.db() as c:
            c.execute("insert or replace into wk_gphoto(chat_id, uid, img, ts) values(?,?,?,?)", (cid, uid, img, now))
        _PH[cid] = (uid, now)
    except Exception as e:
        _log("photo %s: %s" % (cid, type(e).__name__))


def _photo_sig(cid, uid):
    import hashlib, hmac
    key = _skey()
    return hmac.new(key, ("gp:%d:%s" % (int(cid), uid)).encode(), hashlib.sha256).hexdigest()[:24] if key else None


def _photo_url(cid):
    """address of the picture · "" = the group has none · None = not looked up yet"""
    v = _photo_known(cid)
    if v is None:
        return None
    sig = _photo_sig(cid, v[0]) if v[0] else None
    return "/wk/gp/%d/%s/%s" % (cid, v[0], sig) if sig else ""


def _photos_later(cids, age=1800):
    now = time.time()
    need = [c for c in cids if (_photo_known(c) or ("", 0))[1] < now - age]
    if need:
        _spawn("photos", _gather([_photo_one(c) for c in need], 4))


async def group_photo(req):
    import hmac
    try:
        cid, uid = int(req.match_info["cid"]), req.match_info["uid"]
    except Exception:
        raise web.HTTPNotFound()
    sig = _photo_sig(cid, uid)
    if not sig or not hmac.compare_digest(sig, req.match_info["sig"]):
        raise web.HTTPNotFound()
    with B.db() as c:
        r = c.execute("select img from wk_gphoto where chat_id=? and uid=?", (cid, uid)).fetchone()
    if not r or not r["img"]:
        raise web.HTTPNotFound()
    return web.Response(body=bytes(r["img"]), content_type="image/jpeg", headers={"Cache-Control": "private, max-age=2592000, immutable", "X-Content-Type-Options": "nosniff"})


async def _house_job():
    """after a start, then every hour: which groups the bot is really in, and their pictures (gently, a few at a time)"""
    await asyncio.sleep(12)
    while True:
        try:
            if _bot() is not None:
                ids = [r["chat_id"] for r in _all_groups(True) if r["chat_id"] < 0]
                await _gather([_cover_one(c) for c in ids], 4)
                live = [c for c in ids if covered(c)]
                await _gather([_photo_one(c) for c in live if (_photo_known(c) or ("", 0))[1] < time.time() - 3000], 3)
                B.log.info("mini groups: %d in the list, %d without the bot (hidden), %d with a picture", len(live), len(ids) - len(live), sum(1 for c in live if (_photo_known(c) or ("",))[0]))
        except Exception as e:
            _log("house: %s" % e)
        await asyncio.sleep(3600 if _bot() is not None else 10)


async def _warm(cids, old_ok=0):
    """make sure the admin lists are there. old_ok: a list up to that many seconds old is good enough to SHOW; it is renewed in the
    background. Rights are never decided from it (each action asks P.rights_of with its own 5-minute limit)."""
    now, need = time.time(), []
    for cid in cids:
        v = P._ADMS.get(cid)
        age = now - v[0] if v else None
        if age is not None and age < 300:
            continue
        if age is not None and age < old_ok:
            _spawn(("w", cid), _fresh_admins(cid))
        else:
            need.append(cid)
    if need:
        await _gather([_fresh_admins(c) for c in need])


# ---------------- api: me ----------------
async def api_me(req):
    u = await _user(req)
    uid = u["id"]
    _seen_person(uid, ((u.get("first_name") or "") + " " + (u.get("last_name") or "")).strip(), u.get("username") or "", "app")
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
    await _cover([r["chat_id"] for r in rows])
    rows = [r for r in rows if covered(r["chat_id"])]
    await _warm([r["chat_id"] for r in rows[:120]][:60 if staff else 120], 6 * 3600 if staff else 0)
    for r in rows[:120]:
        cid = r["chat_id"]
        role = "developer" if uid == P.APP.get("OWNER") else (await _role(cid, uid))
        if role is None:
            continue           # not an admin there (any more) → the group is not shown
        g = B.group(cid)
        s = g["s"]
        sub = sub_of(g)
        mp = (P._ADMS.get(cid) or (0, None))[1] if staff else None
        if mp is None:
            mp = await P.admin_map(_bot(), cid)
        manual = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and not getattr(a, "can_be_edited", False))
        safe = sum(1 for a in mp.values() if a.status == "administrator" and not a.user.is_bot and getattr(a, "can_be_edited", False))
        health = "ok"
        if not sub.get("active"):
            health = "renew"
        elif not _bot_ok(cid) or manual:
            health = "rights"
        gs.append({"id": cid, "title": g["title"] or str(cid), "sub": sub, "porn": bool(_porn_on(g)), "manual": manual, "safe": safe, "health": health,
                   "role": role, "lang": g["lang"], "photo": _photo_url(cid), "queue": _queue_counts(cid) if len(gs) < 40 else {}, "members": (_MCNT.get(cid) or (0, 0))[1]})
        if len(gs) <= 20 and not (_MCNT.get(cid) or (0, 0))[0] > time.time():
            _spawn(("mc", cid), _member_count(cid))            # the number of members is there at the next look; nobody waits for it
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
    _photos_later([g["id"] for g in gs])
    lang = _pref_lang(uid) or (gs[0]["lang"] if gs and gs[0]["lang"] in ("ps", "en") else "fa")
    tok = _session_token(u) if not u.get("session") else None
    resp = J({"lang": lang, "ui": await _ui_strings(lang), "tok": tok, "uid": uid, "name": u.get("first_name", ""), "pic": _user_pic(uid), "unread": _pc_counts(uid)[1], "is_owner": uid == P.APP.get("OWNER"), "staff": staff, "groups": gs, "today": tot, "bot": (P.APP.get("ME") or {}).get("username", ""), "gv": GAMES_V, "help": getattr(B, "OWNER_USER", "") or "",
              "old": (W.get("WEBAPP_URL") or getattr(B, "WEBAPP_URL", "") or ""), "session": bool(u.get("session"))})
    if tok:                                         # signed in with fresh Telegram data: (re)issue the session cookie
        resp.set_cookie("wk_s", tok, max_age=SESSION_DAYS * 86400, path="/wk/", secure=True, httponly=True, samesite="Lax")
    return resp


# ---------------- api: profile (only this person's own data) ----------------
def _pic_sig(uid):
    import hashlib, hmac
    key = _skey()
    return hmac.new(key, ("mp:%d" % int(uid)).encode(), hashlib.sha256).hexdigest()[:24] if key else None


def _user_pic(uid):
    v = _UPIC.get(uid)
    if v and not v[1] and v[0] > time.time():
        return ""                                  # we already know there is no picture
    sig = _pic_sig(uid)
    return "/wk/mp/%d/%s" % (int(uid), sig) if sig else ""


_UPIC = {}
_UPIC_JOB = {}
_UPIC_GATE = []


async def _pic_fetch(uid):
    """asks Telegram for one picture; four at a time, so the guard keeps its connections. (good until, picture); no picture or an error: asked again after 10 minutes"""
    import io
    if not _UPIC_GATE:
        _UPIC_GATE.append(asyncio.Semaphore(4))
    v, img = _UPIC.get(uid), b""
    async with _UPIC_GATE[0]:
        try:
            ph = await asyncio.wait_for(_bot().get_user_profile_photos(uid, limit=1), 8)      # the page never waits long for a picture
            if ph.photos:
                sizes, buf = ph.photos[0], io.BytesIO()
                await asyncio.wait_for(_bot().download(next((z for z in sizes if (getattr(z, "width", 0) or 0) >= 160), sizes[-1]).file_id, destination=buf), 10)
                img = buf.getvalue()
        except Exception as e:
            _log("picture: %s" % type(e).__name__)
            img = v[1] if v else b""
    if len(_UPIC) > 800:
        _UPIC.clear()
    v = _UPIC[uid] = (time.time() + (21600 if img else 600), img)
    return v


async def user_pic(req):
    """a person's Telegram picture: an <img> cannot send the login, so the address is signed (made only for that person's own page)"""
    import hmac
    try:
        uid = int(req.match_info["uid"])
    except Exception:
        raise web.HTTPNotFound()
    sig = _pic_sig(uid)
    if not sig or not hmac.compare_digest(sig, req.match_info["sig"]):
        raise web.HTTPNotFound()
    v = _UPIC.get(uid)
    if not v or v[0] < time.time():               # many phones ask for the same person at once (a table fills up): Telegram is asked once
        job = _UPIC_JOB.get(uid)
        if not job:
            job = _UPIC_JOB[uid] = asyncio.ensure_future(_pic_fetch(uid))
            job.add_done_callback(lambda _: _UPIC_JOB.pop(uid, None))
        try:                                      # one phone goes away: the others still get it. Telegram hangs: the letter stays for now
            v = await asyncio.wait_for(asyncio.shield(job), 10)
        except asyncio.TimeoutError:
            v = v or (0, b"")
    if not v[1]:
        return web.Response(status=204, headers={"Cache-Control": "no-store"})      # no picture: the letter stays
    return web.Response(body=v[1], content_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})


PC_KEEP = 7 * 86400


def _pc_counts(uid):
    """(open private chats, unread messages in them)"""
    try:
        with B.db() as c:
            n = c.execute("select count(*) from pcmem m join pchats p on p.id=m.id where m.uid=? and p.closed=0", (uid,)).fetchone()[0]
            if not n:
                return 0, 0
            x = c.execute("select count(*) from pcmem m join pchats p on p.id=m.id join pcmsg s on s.id=m.id and s.n>m.seen where m.uid=? and p.closed=0 and s.uid not in (0, ?) and s.ts>=?",
                          (uid, uid, int(time.time()) - PC_KEEP)).fetchone()[0]
        return int(n), int(x)
    except Exception as e:
        _log("chats: %s" % type(e).__name__)
        return 0, 0


def _active_in(uid):
    """groups the bot still guards where this person is admin or wrote / was seen in the last 90 days -> {cid: (joined, seen there)}"""
    now, ids = int(time.time()), {}
    with B.db() as c:
        for q, a in (("select chat_id, 0 from admins where user_id=?", (uid,)),
                     ("select chat_id, joined from wk_seen where user_id=? and ts>=?", (uid, now - 90 * 86400)),
                     ("select distinct chat_id, 0 from wk_stat_user where user_id=? and day>=?", (uid, time.strftime("%Y-%m-%d", time.gmtime(now - 90 * 86400))))):
            try:
                for x in c.execute(q, a).fetchall():
                    old = ids.get(x[0], (0, False))
                    ids[x[0]] = (max(int(x[1] or 0), old[0]), old[1] or "from admins" not in q)
            except Exception:
                pass
        known = {x[0] for x in c.execute("select chat_id from groups")}
    return {k: v for k, v in ids.items() if k < 0 and k in known and covered(k)}


ORDER_ST = {"done": "done", "review": "new", "new": "unpaid", "canceled": "no", "rejected": "no", "refunded": "back"}


def _my_orders(uid):
    """what this person bought; a Stars invoice that was only opened, or a transfer never sent, is not a purchase and disappears"""
    if not _orders_ok():
        return []
    now = int(time.time())
    with B.db() as c:
        rows = c.execute("select cid, days, months, cur, amount, method, status, ts, porn from orders where uid=? order by ts desc limit 60", (uid,)).fetchall()
        names = {x["chat_id"]: x["title"] for x in c.execute("select chat_id, title from groups")}
    out = []
    for x in rows:
        st, ts = ORDER_ST.get(x["status"] or ""), int(x["ts"] or 0)
        if st is None or (st == "unpaid" and ((x["method"] or "").startswith("stars") or ts < now - 3 * 86400)):
            continue
        out.append({"title": names.get(x["cid"]) or str(x["cid"]), "m": int(x["months"] or 0) or max(1, round(int(x["days"] or 30) / 30)), "porn": 1 if x["porn"] else 0,
                    "day": time.strftime("%Y-%m-%d", time.gmtime(ts + 16200)), "v": x["amount"], "cur": x["cur"] or "", "st": st})
    return out[:30]


async def api_profile(req):
    u = await _user(req)
    uid = u["id"]
    await _cover(list(_active_in(uid))[:120], 4)          # is the bot still there? (Telegram is asked only where it is not known)
    mine = _active_in(uid)
    now = int(time.time())
    day0 = time.strftime("%Y-%m-%d", time.gmtime(now - 6 * 86400 + 16200))
    week, seen = {}, None
    with B.db() as c:
        try:
            week = {x[0]: int(x[1] or 0) for x in c.execute("select chat_id, sum(n) from wk_stat_user where user_id=? and day>=? group by chat_id", (uid, day0))}
        except Exception:
            pass
        try:
            seen = c.execute("select name, username from wk_seen where user_id=? order by ts desc limit 1", (uid,)).fetchone()
        except Exception:
            pass
    ids = sorted(mine, key=lambda k: -week.get(k, 0))[:60]
    await _warm(ids, 6 * 3600)
    gs = []
    for cid in ids:
        cm = ((P._ADMS.get(cid) or (0, {}))[1] or {}).get(uid)
        st = str(getattr(getattr(cm, "status", ""), "value", getattr(cm, "status", ""))) if cm is not None else ""
        joined, there = mine[cid]
        if not there and st not in ("creator", "administrator"):
            continue                               # an old admin note only: not this person's group any more
        g = B.group(cid)
        gs.append({"id": cid, "title": g["title"] or str(cid), "photo": _photo_url(cid) or "", "role": "owner" if st == "creator" else "admin" if st == "administrator" else "member",
                   "since": _when(cid, joined, now)[2] if joined else ""})
    _photos_later(ids)
    role = "developer" if _is_dev(uid) else "assistant" if await _is_staff(uid) else next((k for k in ("owner", "admin") if any(g["role"] == k for g in gs)), "member")
    name = ("%s %s" % (u.get("first_name") or "", u.get("last_name") or "")).strip() or ((seen["name"] if seen else "") or str(uid))
    n, unread = _pc_counts(uid)
    return J({"uid": uid, "name": name[:40], "username": (u.get("username") or (seen["username"] if seen else "") or "")[:32], "role": role, "pic": _user_pic(uid),
              "help": getattr(B, "OWNER_USER", "") or "", "chats": {"n": n, "unread": unread}, "groups": gs, "orders": _my_orders(uid)})


async def api_profile_act(req):
    """what this person did in one group: seven days, place among the members, all messages, level"""
    import datetime
    u = await _user(req)
    uid = u["id"]
    try:
        cid = int(req.match_info["cid"])
    except Exception:
        raise web.HTTPBadRequest()
    if cid not in _active_in(uid):
        raise web.HTTPForbidden()
    try:
        import wstats
        wstats.flush()
        d = wstats.now_local(cid).date()
    except Exception:
        d = datetime.datetime.utcfromtimestamp(time.time() + 16200).date()
    span = [d - datetime.timedelta(days=i) for i in range(6, -1, -1)]
    day0 = span[0].strftime("%Y-%m-%d")
    by, rank, xp, total = {}, 0, 0, 0
    with B.db() as c:
        try:
            by = {x[0]: int(x[1] or 0) for x in c.execute("select day, sum(n) from wk_stat_user where chat_id=? and user_id=? and day>=? group by day", (cid, uid, day0))}
            if sum(by.values()):
                rank = c.execute("select count(*) from (select sum(n) s from wk_stat_user where chat_id=? and day>=? group by user_id) where s>?", (cid, day0, sum(by.values()))).fetchone()[0] + 1
        except Exception as e:
            _log("activity: %s" % type(e).__name__)
        try:
            x = c.execute("select xp, msgs from xp where chat_id=? and user_id=?", (cid, uid)).fetchone()
            xp, total = (int(x["xp"] or 0), int(x["msgs"] or 0)) if x else (0, 0)
        except Exception:
            pass
    lang = _pref_lang(uid) or _lang(cid)
    try:
        cur, nxt = B.title_of(lang if lang in ("ps", "en") else "fa", xp)
    except Exception:
        cur, nxt = (0, ""), None
    week = sum(by.values())
    return J({"week": week, "rank": rank, "total": max(total, week), "days": [{"w": (x.weekday() + 2) % 7, "n": by.get(x.strftime("%Y-%m-%d"), 0)} for x in span],
              "level": cur[1], "next": nxt[1] if nxt else "", "left": max(0, nxt[0] - xp) if nxt else 0,
              "pct": 100 if not nxt else max(2, min(99, int((xp - cur[0]) * 100 / max(1, nxt[0] - cur[0]))))})


# ---------------- api: private chats ----------------
# The same rooms and tables as before (bot.py: pchats / pcmem / pcmsg / pcinv, web.py: leave, end, invite, call); new here: answers, deleting,
# «read», pictures over signed addresses, one message once even when the phone sends it twice.
_PCK = {}                      # (room, person, key made by the phone) -> message number
_PCN = {}                      # message number -> that key (so the phone finds its own bubble again)
PC_WAIT = 20
PC_LATE = 45


def _pc_tables():
    with B.db() as c:
        if "re" not in {x[1] for x in c.execute("pragma table_info(pcmsg)")}:
            c.execute("alter table pcmsg add column re integer default 0")


def _pc_in(req, u):
    rid = req.match_info.get("rid") or ""
    if not re.fullmatch(r"[0-9a-f]{12}", rid) or not B.pc_is(rid, u["id"]):
        raise _Gone()
    return rid


class _Gone(Exception):
    pass


def _pc_api(f):
    """a room that ended, or that this person left, answers {"error": "gone"} instead of an error page"""
    async def h(req):
        u = await _user(req)
        try:
            return await f(req, u)
        except _Gone:
            return J({"ok": False, "error": "gone"}, 403)
    return h


def _pm_url(rid, uid, name):
    import hashlib, hmac
    key = _skey()
    return "/wk/pm/%s/%d/%s/%s" % (rid, uid, name, hmac.new(key, ("pm:%s:%d:%s" % (rid, uid, name)).encode(), hashlib.sha256).hexdigest()[:24]) if key else ""


async def pc_image(req):
    """a picture of a private chat: only the address made for this person, and only as long as this person is in the chat"""
    import hmac
    m = req.match_info
    rid, name = m["rid"], m["name"]
    if not re.fullmatch(r"[0-9a-f]{12}", rid) or not re.fullmatch(r"[0-9a-f]{20}\.jpg", name) or not re.fullmatch(r"\d{1,16}", m["uid"]):
        raise web.HTTPNotFound()
    want = _pm_url(rid, int(m["uid"]), name)
    f = os.path.join(W["PC_DIR"], rid, name)
    if not want or not hmac.compare_digest(want.rsplit("/", 1)[1], m["sig"]) or not B.pc_is(rid, int(m["uid"])) or not os.path.exists(f):
        raise web.HTTPNotFound()
    return web.FileResponse(f, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


def _pc_msg(rid, uid, x, quoted=None):
    """a stored line -> what the page shows"""
    t, d = x["text"] or "", {"n": x["n"], "uid": x["uid"], "name": x["name"] or "", "ts": x["ts"]}
    if x["uid"] and t.startswith("\x01img:"):
        d.update(text="", img=_pm_url(rid, uid, t[5:]))
    else:
        d["text"] = t
    if x["uid"] == uid and x["n"] in _PCN:
        d["k"] = _PCN[x["n"]]
    if x["re"]:
        q = (quoted or {}).get(x["re"])
        d["re"] = {"n": x["re"], "gone": 1} if q is None else {"n": x["re"], "uid": q["uid"], "name": q["name"] or "", "img": 1 if (q["text"] or "").startswith("\x01img:") else 0,
                                                              "text": "" if (q["text"] or "").startswith("\x01img:") else (q["text"] or "")[:90]}
    return d


def _pc_msgs(c, rid, uid, where, args, limit):
    rows = c.execute("select n, uid, name, text, ts, re from pcmsg where id=? and ts>=? and %s order by n desc limit ?" % where, (rid, int(time.time()) - PC_KEEP, *args, limit)).fetchall()[::-1]
    want = sorted({x["re"] for x in rows if x["re"]})
    quoted = {q["n"]: q for q in c.execute("select n, uid, name, text from pcmsg where id=? and ts>=? and n in (%s)" % ",".join("?" * len(want)), (rid, int(time.time()) - PC_KEEP, *want))} if want else {}
    return [_pc_msg(rid, uid, x, quoted) for x in rows]


def _pc_call(rid):
    n = 0
    try:
        n = len(W["v_room"]("p:" + rid)["peers"]) if W["VROOMS"].get("p:" + rid) else 0      # somebody whose old page is still open
    except Exception:
        pass
    try:
        import wvoice
        return n + (wvoice.V.count("p:" + rid) if wvoice.V else 0)
    except Exception:
        return n


def _pc_look(c, rid, uid):
    """who is here, what is still there -> (room, state without the messages)"""
    room = B.pc_room(rid)
    if not room or not any(x["uid"] == uid for x in room["mem"]):
        raise _Gone()
    alive = [x[0] for x in c.execute("select n from pcmsg where id=? and ts>=? order by n desc limit 400", (rid, int(time.time()) - PC_KEEP))][::-1]
    top = (c.execute("select seq from sqlite_sequence where name='pcmsg'").fetchone() or [0])[0]
    call = _pc_call(rid)
    sig = "%s|%d|%d|%d|%d" % (",".join("%d:%d" % (x["uid"], x["seen"]) for x in room["mem"]), room["owner"], call, len(alive), sum(alive))
    return room, {"id": rid, "me": uid, "owner": room["owner"], "max": B.PC_MAX, "call": call, "sig": sig, "alive": alive, "top": top, "now": int(time.time()),
                  "mem": [{"uid": x["uid"], "name": x["name"] or str(x["uid"]), "seen": x["seen"], "pic": _user_pic(x["uid"])} for x in room["mem"]]}


def _pc_clean(rid):
    """messages older than 7 days leave for good, with their pictures"""
    old = int(time.time()) - PC_KEEP
    with B.db() as c:
        rows = c.execute("select text from pcmsg where id=? and ts<? and uid<>0 and text like ?", (rid, old, "\x01img:%")).fetchall()
        n = c.execute("delete from pcmsg where id=? and ts<?", (rid, old)).rowcount
    for x in rows:
        _pc_unlink(rid, x[0])
    return n


def _pc_unlink(rid, text):
    name = (text or "")[5:]
    if re.fullmatch(r"[0-9a-f]{20}\.jpg", name):
        try:
            os.remove(os.path.join(W["PC_DIR"], rid, name))
        except OSError:
            pass


@_pc_api
async def api_pc_list(req, u):
    uid, out, since = u["id"], [], int(time.time()) - PC_KEEP
    with B.db() as c:
        rows = c.execute("select p.id, p.cid, p.ts, m.seen from pcmem m join pchats p on p.id=m.id where m.uid=? and p.closed=0", (uid,)).fetchall()
        for x in rows:
            mem = [{"uid": y["uid"], "name": y["name"] or str(y["uid"]), "pic": _user_pic(y["uid"])} for y in c.execute("select uid, name from pcmem where id=? order by ts, uid", (x["id"],))]
            last = c.execute("select n, uid, name, text, ts from pcmsg where id=? and ts>=? order by n desc limit 1", (x["id"], since)).fetchone()
            unread = c.execute("select count(*) from pcmsg where id=? and n>? and ts>=? and uid not in (0, ?)", (x["id"], x["seen"], since, uid)).fetchone()[0]
            img = bool(last and last["uid"] and (last["text"] or "").startswith("\x01img:"))
            out.append({"id": x["id"], "mem": mem, "unread": unread, "call": _pc_call(x["id"]), "ts": last["ts"] if last else x["ts"],
                        "last": {"uid": last["uid"], "name": last["name"] or "", "text": "" if img else (last["text"] or "")[:120], "img": 1 if img else 0} if last else None})
    out.sort(key=lambda z: -z["ts"])
    return J({"rooms": out})


@_pc_api
async def api_pc_get(req, u):
    uid, rid, q = u["id"], _pc_in(req, u), req.query

    def num(k):
        try:
            return min(max(0, int(q.get(k) or 0)), 2 ** 62)
        except ValueError:
            return 0
    after, before, seen = num("after"), num("before"), num("seen")
    if before:
        with B.db() as c:
            old = _pc_msgs(c, rid, uid, "n<?", (before,), 80)
        return J({"old": old, "more": len(old) == 80})
    B.PCSEEN[(rid, uid)] = time.time()                   # the chat is open on the screen: no «new message» note from the bot
    if not after:
        _pc_clean(rid)
    with B.db() as c:
        mine = c.execute("select seen from pcmem where id=? and uid=?", (rid, uid)).fetchone()
        was = int(mine["seen"] or 0) if mine else 0
        if seen > was:                                   # the phone tells what was really on the screen
            top = c.execute("select max(n) from pcmsg where id=?", (rid,)).fetchone()[0] or 0
            if min(seen, top) > was:
                c.execute("update pcmem set seen=? where id=? and uid=? and seen<?", (min(seen, top), rid, uid, min(seen, top)))
                was = -1
    if was == -1:
        B.pc_bump(rid)                                   # the others see their two ticks at once
        was = seen
    if q.get("wait") and after:
        with B.db() as c:
            _r, st = _pc_look(c, rid, uid)
            fresh = c.execute("select 1 from pcmsg where id=? and n>? limit 1", (rid, after)).fetchone()
        if not fresh and st["sig"] == q.get("sig", ""):
            ev, end, call = B.PCEV.setdefault(rid, asyncio.Event()), time.time() + PC_WAIT, st["call"]
            while time.time() < end:                     # a call that starts or ends does not ring this bell: looked at every 3 seconds
                try:
                    await asyncio.wait_for(ev.wait(), 3)
                    break
                except asyncio.TimeoutError:
                    if _pc_call(rid) != call:
                        break
    with B.db() as c:
        room, st = _pc_look(c, rid, uid)
        st["msgs"] = _pc_msgs(c, rid, uid, "n>?", (after,), 120)
        if not after:
            g = c.execute("select title from groups where chat_id=?", (room["cid"],)).fetchone()
            st.update(more=len(st["msgs"]) == 120, seen0=was, group=(g["title"] or "") if g and covered(room["cid"]) else "")
        elif len(st["msgs"]) == 120:
            st.update(gap=1, more=True)                  # away for very long: the page starts again from these
    return J(st)


def _pc_put(rid, uid, name, text, key, answer=0):
    """store a message once -> its number"""
    now = int(time.time())
    with B.db() as c:
        if answer and not c.execute("select 1 from pcmsg where id=? and n=? and uid<>0", (rid, answer)).fetchone():
            answer = 0
        n = c.execute("insert into pcmsg(id,uid,name,text,ts,re) values(?,?,?,?,?,?)", (rid, uid, name, text, now, answer)).lastrowid
        c.execute("update pcmem set name=? where id=? and uid=?", (name, rid, uid))
    if key:
        if len(_PCK) > 6000:
            for k in list(_PCK)[:3000]:
                _PCN.pop(_PCK.pop(k), None)
        _PCK[(rid, uid, key)] = n
        _PCN[n] = key
    return n, now


def _pc_wait_for(rid):
    """who has something unread here -> [(person, name of the last sender, looking at the chat right now)]"""
    room, now, out = B.pc_room(rid), time.time(), []
    for x in (room or {}).get("mem", []):
        with B.db() as c:
            m = c.execute("select name from pcmsg where id=? and n>? and uid not in (0, ?) order by n desc limit 1", (rid, x["seen"], x["uid"])).fetchone()
        if m:
            out.append((x["uid"], m["name"] or "", now - (B.PCSEEN.get((rid, x["uid"])) or 0) < 40))
    return out


async def _pc_tell(rid, sender=0, name=""):
    """the bot's note «new message» (at most one in 5 minutes, never to somebody who is looking at the chat)"""
    for uid, nm, looks in _pc_wait_for(rid):
        if uid == sender or looks or time.time() - B.PCNOTE.get((rid, uid), 0) < 300:
            continue
        B.PCNOTE[(rid, uid)] = time.time()
        lg = B.ulang(uid) or "fa"
        try:
            await _bot().send_message(uid, B.gt(lg, "pc_new", n=re.sub(r"[<>&]", "", name or nm)[:30]),
                                      reply_markup=B.KM(inline_keyboard=[[B.btn(B.gt(lg, "pc_go"), style="success", url=B.pc_link(rid))]]))
        except Exception:
            pass                                         # this person never started the bot, or blocked it


async def _pc_late(rid):
    """somebody closed the app a moment before a message came: the server still thought this person was looking"""
    for _ in range(8):
        await asyncio.sleep(PC_LATE)
        await _pc_tell(rid)
        if not any(looks for _u, _n, looks in _pc_wait_for(rid)):
            return


def _pc_key(d):
    k = str(d.get("k") or "")
    return k if re.fullmatch(r"[A-Za-z0-9]{6,24}", k) else ""


def _pc_int(v):
    try:
        return min(max(0, int(v or 0)), 2 ** 62)
    except (TypeError, ValueError, OverflowError):
        return 0


async def _pc_body(req):
    try:
        d = await req.json()
    except Exception:
        d = None
    if not isinstance(d, dict):
        raise web.HTTPBadRequest()
    return d


@_pc_api
async def api_pc_send(req, u):
    uid, rid, d = u["id"], _pc_in(req, u), await _pc_body(req)
    _pc_in(req, u)                       # again: left / ended while the body was on the way
    key, img = _pc_key(d), d.get("image")
    if key and (rid, uid, key) in _PCK:                  # the phone did not get our first answer and asks again
        n = _PCK[(rid, uid, key)]
        with B.db() as c:
            x = c.execute("select text, ts from pcmsg where id=? and n=?", (rid, n)).fetchone()
        return J({"ok": True, "n": n, "ts": x["ts"] if x else int(time.time()), "again": 1, "img": _pm_url(rid, uid, x["text"][5:]) if x and x["text"].startswith("\x01img:") else ""})
    now, sk = time.time(), (rid, uid, "s")
    q = [t for t in (B.PCSEEN.get(sk) or []) if now - t < 10] if isinstance(B.PCSEEN.get(sk), list) else []
    if len(q) >= 12:
        return J({"ok": False, "error": "slow"}, 429)
    name = W["_uname"](u)
    if img:
        import base64
        raw = str(img)
        try:
            data = base64.b64decode(raw.split(",", 1)[1] if raw.startswith("data:") else raw, validate=False)
        except Exception:
            return J({"ok": False, "error": "bad"}, 400)
        if not 500 < len(data) < 4 * 1024 * 1024 or data[:3] != b"\xff\xd8\xff":
            return J({"ok": False, "error": "bad"}, 400)
        if W["pc_full"](rid, uid, len(data)):
            return J({"ok": False, "error": "quota"}, 429)
        f = os.urandom(10).hex() + ".jpg"
        os.makedirs(os.path.join(W["PC_DIR"], rid), exist_ok=True)
        with open(os.path.join(W["PC_DIR"], rid, f), "wb") as fh:
            fh.write(data)
        text = "\x01img:" + f
    else:
        text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(d.get("text") or "")).strip()[:1000]
        if not text:
            return J({"ok": False, "error": "empty"}, 400)
    B.PCSEEN[sk] = q + [now]
    n, ts = _pc_put(rid, uid, name, text, key, _pc_int(d.get("re")))
    B.pc_bump(rid)
    _spawn(("pc", rid, n), _pc_tell(rid, uid, name))
    _spawn(("pclate", rid), _pc_late(rid))
    return J({"ok": True, "n": n, "ts": ts, "img": _pm_url(rid, uid, text[5:]) if img else ""})


@_pc_api
async def api_pc_del(req, u):
    uid, rid, d = u["id"], _pc_in(req, u), await _pc_body(req)
    with B.db() as c:
        x = c.execute("select text from pcmsg where id=? and n=? and uid=?", (rid, _pc_int(d.get("n")), uid)).fetchone()
        if x:
            c.execute("delete from pcmsg where id=? and n=? and uid=?", (rid, _pc_int(d.get("n")), uid))
    if x:
        if (x["text"] or "").startswith("\x01img:"):
            _pc_unlink(rid, x["text"])
        B.pc_bump(rid)
    return J({"ok": True})


@_pc_api
async def api_pc_away(req, u):
    """the chat was closed or the app was minimised: from now on the bot may tell about new messages again"""
    B.PCSEEN.pop((_pc_in(req, u), u["id"]), None)
    return J({"ok": True})


@_pc_api
async def api_pc_do(req, u):
    """leave (or take somebody out), end, invite, the people who can be invited: web.py's own functions with their own checks"""
    rid, act = _pc_in(req, u), req.match_info["act"]
    fn = {"leave": "pc_leave", "end": "pc_end", "invite": "pc_invite", "cands": "pc_cands"}.get(act)
    if not fn or (act == "cands") != (req.method == "GET"):
        raise web.HTTPNotFound()
    if act == "end" and (B.pc_room(rid) or {}).get("owner") != u["id"]:
        return J({"ok": False, "error": "owner"}, 403)     # ending deletes everybody's messages: only the person who made the chat
    s = _Shim(u, dict(req.query), await _pc_body(req) if req.method == "POST" else {})
    s.match_info = {"rid": rid}
    d = json.loads((await W[fn](s)).text)
    if act == "cands":
        for x in d.get("list") or []:
            x["pic"] = _user_pic(x["uid"]) if x["uid"] in _UPIC else ""       # only pictures that are at hand: 40 questions to Telegram for a list would be too much
    return J(d)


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
    mp = await _fresh_admins(cid)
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
    got = await _gather([_admins(cid), _listed(cid, "mute"), _listed(cid, "ban"), P._me(_bot(), cid), _member_count(cid)])
    _qc = _queue_counts(cid)
    adm = got[0] or []
    listed = {"list_mute": got[1] or [], "list_ban": got[2] or []}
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
                elif k in ("hv_gore", "hv_violence") and not int(s.get("graphic_violence", 1) or 0):
                    d["v"] = "off"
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
                d["locks"] = [{"k": lk, "label": await _t(fa, lang), "v": P.lock_state(s, lk), "ic": _ic} for lk, fa, _ic, _pg in P.LK]
                d["states"] = [[a, await _t(b, lang)] for a, b in LOCK_STATES]
            elif typ == "A":
                d["admins"] = adm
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
            elif typ == "W":
                d["photo"] = bool(_welcome_photo_key(s))
            elif typ == "D":
                d["rows"] = [{"i": i, "h": int(x.get("h", 0)), "m": int(x.get("m", 0)), "t": re.sub(r"<[^>]+>", "", str(x.get("t", "")))[:300]} for i, x in enumerate(s.get("sched") or []) if isinstance(x, dict)]
                d["max"] = 5
            elif typ == "K":
                try:
                    import wbetray
                    bk = wbetray._last_backup(cid)
                    d["age_h"] = int((time.time() - int(bk["ts"])) / 3600) if bk else None
                except Exception:
                    d["age_h"] = None
            elif typ == "V":
                try:
                    import wkhyper
                    st = wkhyper.stats(cid, 7)
                    fa = wkhyper.FA
                except Exception:
                    st, fa = {}, {}
                summ = {"cards": 0, "removed": 0, "right": 0, "wrong": 0, "pending": 0}
                rows = []
                for cat, v in st.items():
                    rows.append({"cat": cat, "label": await _t(fa.get(cat, cat), lang), **v})
                    for kk in summ:
                        summ[kk] += int(v.get(kk, 0) or 0)
                d["rows"] = sorted(rows, key=lambda r: -(r["cards"] + r["removed"]))
                d["sum"] = summ
            elif typ == "M":
                d["rows"] = listed.get(k) or []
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
    health = await _health(cid, g, s, role)
    if lang != "fa":
        for it in health["items"]:
            it["label"], it["hint"] = await _t(it["label"], lang), await _t(it["hint"], lang)
    return J({"photo": _photo_url(cid), "app_lang": lang, "id": cid, "title": g["title"], "lang": g["lang"], "sub": W["sub_of"](g), "can_edit": bool(can), "role": role or "member",
              "rights": sorted(rights), "can_grant": P.can_grant(role), "is_owner": role in ("developer", "owner", "assistant"),
              "sections": sections, "days": days, "today": {"removed": sum(v for k, v in today.items() if k in ("porn", "lockp", "word", "drug", "flood")),
                                                           "tabchi": today.get("tabchi", 0), "abm": today.get("abm", 0)},
              "safe": sum(1 for a in adm if a["safe"]), "manual": sum(1 for a in adm if not a["safe"] and not a["owner"]), "queue_n": sum(_qc.values()), "queue": _qc, "members": got[4] or 0,
              "health": health, "welcome_photo": bool(_welcome_photo_key(s)),
              "bot_ok": _bot_ok(cid), "ui": await _ui_strings(lang)})


UI = {"sl_h": "گروپت را به واخان بسپار", "sl_s": "شب و روز بیدار است و خودش مراقب گروپ توست.", "sl_back": "اشتراک این گروپ تمام شده", "sl_back_s": "تنظیم‌هایت سر جایش است. تمدید کن تا دوباره بیدار شود.", "sl_1": "ضد پورن", "sl_1s": "عکس، فیلم و استیکر", "sl_2": "ضد تبچی و حمله", "sl_2s": "تبلیغ و ورود گروهی", "sl_3": "قفل‌ها و ادمین امن", "sl_3s": "کنترول کامل گروپ", "sl_4": "بازی و سرگرمی", "sl_4s": "مافیا، فیسکوت، لودو", "sl_price": "قیمت‌ها", "sl_how": "چطور شروع می‌شود", "sl_h1": "ربات را به گروپ اضافه کن", "sl_h1s": "و ادمینش کن", "sl_h2": "مدت را انتخاب و پرداخت کن", "sl_h2s": "با استارز فوری فعال می‌شود؛ راه‌های دیگر بعد از بررسی رسید", "sl_h3": "تمام؛ نگهبان بیدار است", "sl_h3s": "همه چیز از همین مینی‌اپ تنظیم می‌شود", "sl_ask": "سوال داری؟", "cl_t": "قفل و پاکسازی", "cl_s": "بستن گروپ، پاک کردن پیام‌ها", "cl_open": "گروپ باز است", "cl_open_s": "همه می‌توانند بنویسند", "cl_closed": "گروپ قفل است", "cl_until": "ساعت {t} خودش باز می‌شود", "cl_hand": "تا وقتی که خودت باز کنی", "cl_30": "30 دقیقه", "cl_1h": "1 ساعت", "cl_2h": "2 ساعت", "cl_6h": "6 ساعت", "cl_8h": "8 ساعت", "cl_24": "1 روز", "cl_47": "همه", "cl_me": "تا خودم باز کنم", "cl_do_lock": "قفل کن", "cl_do_open": "باز کن", "cl_no": "حق این کار را نداری", "cl_msgs": "پاک کردن پیام‌ها", "cl_all": "انتخاب همه", "cl_none": "هیچ‌کدام", "cl_pick": "انتخاب کن چه پاک شود", "cl_do_purge": "پاک کن: {n} پیام", "cl_safe": "نجوا و پیام سنجاق‌شده پاک نمی‌شود. تلگرام فقط پیام‌های 47 ساعت آخر را اجازه می‌دهد.", "cl_ppl": "اعضای اضافی", "cl_dead": "اکانت‌های حذف‌شده", "cl_dead_s": "دیگر کسی پشت‌شان نیست", "cl_bots": "ربات‌ها", "cl_bots_s": "ربات‌های ادمین می‌مانند", "cl_find": "پیدا کن", "cl_look": "می‌گردم… شاید یک دقیقه طول بکشد", "cl_run": "در حال پاک کردن {n} پیام…", "cl_run2": "در حال بیرون کردن {n} حساب…", "cl_f_dead": "{n} اکانت حذف‌شده پیدا شد", "cl_f_bots": "{n} ربات پیدا شد", "cl_f_none": "چیزی پیدا نشد", "cl_part": "فقط کسانی که خود ربات دیده است", "cl_kick": "بیرون کن", "cl_done": "{n} پیام پاک شد", "cl_done2": "{n} حساب بیرون شد", "cl_auto": "پاکسازی خودکار", "cl_a_all": "هر روز، همهٔ پیام‌ها", "cl_a_media": "فقط عکس، فیلم، ویس و فایل", "cl_del": "بردار", "cl_add": "ساعت تازه", "cl_add_s": "هر روز سر همان ساعت", "cl_add_h": "هر روز سر این ساعت، پیام‌ها خودش پاک می‌شود.", "cl_time": "ساعت", "cl_q_lock": "گروپ قفل شود؟", "cl_q_purge": "{n} پیام پاک شود؟", "cl_q_purge_s": "این کار برنمی‌گردد.", "cl_q_kick": "{n} حساب بیرون شود؟", "cl_q_kick_s": "ادمین‌ها و ربات‌های واخان نمی‌روند.", "cl_yes": "پاک کن", "cl_nope": "نه", "cl_e_no_right": "حق این کار را نداری", "cl_e_no_bot_right": "ربات حق محدود کردن اعضا را ندارد", "cl_e_busy": "یک کار همین حالا در جریان است", "cl_e_nothing": "چیزی برای پاک کردن نیست", "cl_e_full": "سقف 5 ساعت پر است", "cl_e_old": "کهنه شده؛ دوباره «پیدا کن» را بزن", "cl_e_no_plan": "اشتراک این گروپ فعال نیست", "ck_photo": "عکس", "ck_video": "فیلم", "ck_gif": "گیف", "ck_sticker": "استیکر", "ck_voice": "ویس", "ck_music": "آهنگ", "ck_file": "فایل", "ck_text": "متن", "ck_svc": "ورود و خروج", "dl_t": "پیام‌های پاک‌شده", "dl_s": "چرا پاک شد، و برگرداندن", "dl_h": "چیزهایی که ربات پاک کرده و دلیلش. متن و ویس تا 24 ساعت برمی‌گردد.", "dl_can": "برمی‌گردد", "dl_done": "برگشت", "dl_none": "هنوز چیزی پاک نشده", "dl_one": "پیام پاک‌شده", "dl_why": "دلیل", "dl_voice": "پیام صوتی", "dl_not": "این پیام برنمی‌گردد. ربات فقط متن و ویسی را که با قفل، کلمهٔ ممنوع یا ضد فلود پاک شده، تا 24 ساعت نگه می‌دارد.", "dl_who": "دیدن عضو", "dl_back": "برگردان", "dl_ok": "پیام به گروپ برگشت", "dl_gone": "وقت برگرداندنش گذشته است", "cl_save": "ذخیره",
      "vc_t": "اتاق صوتی", "vc_gcall": "تماس گروپی", "vc_in": "{n} نفر در", "vc_n": "{n} نفر", "vc_wait": "وصل می‌شود…", "vc_now": "حالا حرف می‌زند", "vc_calm": "کسی حرف نمی‌زند", "vc_calm_s": "برای حرف زدن میکروفونت را باز کن", "vc_on": "میکروفونت باز است، همه می‌شنوند", "vc_on1": "میکروفونت باز است، {n} می‌شنود", "vc_off": "میکروفونت بسته است، کسی نمی‌شنود", "vc_asking": "به میکروفون اجازه بده…", "vc_deny": "اجازهٔ میکروفون داده نشد", "vc_lost": "میکروفون قطع شد؛ یک بار صفحه را لمس کن", "vc_touch": "برای شنیدن صدا یک بار صفحه را لمس کن", "vc_deaf": "صدای همه را بسته‌ای", "vc_hushed": "ادمین میکروفونت را بسته است", "vc_net": "اینترنت وصل نیست؛ دوباره کوشش می‌شود", "vc_k_ear": "صدا", "vc_k_add": "دعوت", "vc_k_open": "باز کردن", "vc_k_close": "بستن", "vc_k_small": "کوچک", "vc_k_chat": "چت", "vc_k_out": "خروج", "vc_k_end": "قطع", "vc_ring": "زنگ زده شد، منتظر جواب…", "vc_link": "وصل می‌شود…", "vc_noans": "جواب نداد", "vc_over": "تماس با {n} تمام شد", "vc_with": "تماس با {n}", "vc_talks": "{n} حرف می‌زند", "vc_mute": "برای خودم بی‌صدا کن", "vc_unmute": "صدایش را باز کن", "vc_hush": "میکروفونش را ببند", "vc_free": "اجازهٔ حرف زدن بده", "vc_kick": "از اتاق بیرون کن (10 دقیقه)", "vc_post": "دعوت در گروپ", "vc_share": "فرستادن لینک به دوست", "vc_posted": "دعوت در گروپ فرستاده شد", "vc_rang": "دوباره زنگ زده شد", "vc_none": "هنوز در گروپی نیستی که این ربات را داشته باشد", "vc_empty": "خالی", "vc_return": "برگشت به تماس", "vc_left": "از اتاق صوتی بیرون شدی؛ مافیا صدای خودش را دارد", "vc_game": "اول بازی را ببند", "vc_e_full": "اتاق پر است", "vc_e_member": "تو عضو این گروپ یا چت نیستی", "vc_e_out": "ادمین تو را بیرون کرد؛ 10 دقیقه بعد دوباره بیا", "vc_e_moved": "این اتاق را در گوشی یا پنجرهٔ دیگری باز کردی", "vc_e_taken": "این جایگاه گرفته شد", "vc_e_right": "این شخص هم‌رتبه یا بالاتر از توست", "vc_e_told": "تازه دعوت فرستاده شد؛ 10 دقیقه بعد دوباره", "vc_e_rang": "تازه زنگ زده شد؛ کمی صبر کن", "vc_e_note": "ربات نتوانست در گروپ بنویسد", "vc_e_gone": "اتاق بسته شد", "vc_e_auth": "مینی‌اپ را ببند و دوباره باز کن",
      "a_auto": "شروع", "a_auto_on": "روشن است: {n} دقیقهٔ دیگر", "a_auto_s": "حالا در تلگرام عزلشان کن؛ ربات همان لحظه با همان حق‌ها دوباره ادمین می‌کند", "a_auto_off": "خاموش کن", "hr_t": "راهنمای دستورها", "hr_s": "همهٔ دستورها و کاری که می‌کنند", "t_mem": "اعضا", "t_more": "بیشتر", "h_members": "{n} عضو", "h_sub_d": "اشتراک: {n} روز", "h_awake": "محافظ بیدار است", "h_care": "نیاز به توجه", "h_safe": "گروپ امن است", "h_check": "چند چیز را ببین", "h_off": "محافظت خاموش است", "h_today": "امروز {n} پیام مزاحم گرفته شد", "h_level": "سطح محافظت", "h_wait": "منتظر تصمیم تو", "h_wait_n": "{n} مورد منتظر است", "h_none_wait": "چیزی منتظر تو نیست", "h_parts": "بخش‌ها", "h_locks_n": "{n} قفل بسته", "h_games_n": "{n} بازی", "h_stats_s": "7 و 30 روز", "h_sched": "زمان‌بندی", "h_sched_n": "{n} پیام", "h_days_n": "{n} روز", "h_week": "مزاحم در 7 روز", "p_sub": "یک سطح را بردار، یا هر قفل را جدا تنظیم کن", "p_shields": "سپرها", "p_locks_on": "{n} از {m} بسته", "p_all": "تنظیم‌های دیگر", "p_help": "راهنمای این بخش", "q_sub": "{n} مورد", "q_all": "پذیرفتن هر {n} نفر", "m_find": "جستجوی نام یا آیدی", "m_sub": "{n} نفر · {a} مدیر", "m_all": "همه", "m_adm": "مدیران", "m_warned": "اخطاردار", "m_top": "فعال‌ترین‌های هفته", "m_msgs": "{n} پیام", "m_recent": "تازه‌ترین فعالیت", "m_line": "{n} پیام در 7 روز · اخطار {w} از {m}", "m_more": "بیشتر نشان بده", "m_vip": "ویژه", "m_card": "کارت عضو", "m_m7": "پیام 7 روز", "m_about": "دربارهٔ این عضو", "m_last": "آخرین پیام", "m_m30": "پیام در 30 روز", "m_viol30": "تخلف در 30 روز", "m_acts": "کار با این عضو", "m_next": "تا «{t}»", "m_left": "{n} امتیاز مانده", "m_state": "وضعیت", "s_caught": "چه چیزی گرفته شد", "g_sub": "با اعضای گروپ بازی کن", "g_now": "همین حالا", "mo_sub": "ابزارها و تنظیم‌های دیگر", "mo_sched": "پیام زمان‌دار", "mo_active": "{n} فعال", "mo_replies": "پاسخ خودکار", "mo_replies_n": "{n} پاسخ", "mo_welcome": "خوش‌آمدگویی", "mo_on": "روشن", "mo_off": "خاموش", "mo_manage": "مدیریت", "mo_admins": "ستاد مدیران", "mo_admins_n": "{n} مدیر", "mo_app": "برنامه", "q_k_joins": "عضویت", "q_k_reports": "گزارش", "q_k_vision": "هایپر ویژن", "q_k_cases": "ضد خیانت", "lv_open": "آزادتر", "lv_normal": "پیشنهاد ما", "lv_calm": "سخت‌گیرتر", "p_warns": "{n} اخطار", "p_people": "{n} نفر", "p_empty": "خالی", "j_tabchi": "ضد تبچی", "j_new": "عضو تازه", "j_ad": "تبلیغ گروپ", "t_groups": "گروپ‌ها", "t_chats": "چت‌ها", "t_staff": "ستاد", "t_me": "من", "g_sum": "خلاصه", "g_adm": "ادمین‌ها", "g_quick": "کار فوری", "g_find": "جستجوی گروپ", "hello_n": "سلام {n}", "w_all": "در همهٔ گروپ‌ها", "w_susp": "مشکوک", "w_safe": "امن", "w_n": "{n} مورد منتظر", "q_all_set": "همهٔ تنظیم‌ها", "q_renew": "تمدید اشتراک", "mo_tools": "ابزارهای گروپ", "a_manual_n": "{n} ادمین دستی داری", "a_manual_1": "این ادمین دستی است", "a_manual_s": "ربات نمی‌تواند عزلشان کند", "a_make_safe": "امن کن", "a_count": "{n} ادمین", "a_live": "زنده", "a_all_r": "همهٔ دسترسی‌ها", "a_idle": "امروز کاری نکرده", "a_today": "امروز: {t}", "a_ban_n": "{n} بن", "a_mute_n": "{n} سکوت", "a_rules": "چه کاری ادمین را عزل کند", "a_rules_s": "برای هر کار: بی‌خیال، هشدار یا عزل", "a_rights": "دسترسی‌ها", "a_in_tg": "در تلگرام", "a_in_bot": "در ربات", "a_tg_now": "همان لحظه ثبت می‌شود", "a_bot_lacks": "خود ربات این دسترسی را ندارد", "a_his": "کارهای او", "a_senior_s": "همهٔ دسترسی‌ها، جز مالک", "a_owner_all": "مالک گروپ همهٔ دسترسی‌ها را دارد و عوض نمی‌شود.", "a_safe_t": "ادمین امن", "a_s0": "دکمهٔ شروع را بزن", "a_s0s": "یک ساعت روشن می‌ماند", "a_s1": "در تلگرام از ادمینی بردارش", "a_s1s": "مدیران گروپ ← نام او ← عزل", "a_s2": "ربات همان لحظه دوباره ادمینش می‌کند", "a_s2s": "با همان حق‌ها و لقب، جز «افزودن ادمین»", "a_s3": "تمام", "a_s3s": "از حالا اگر خیانت کند، ربات خودش عزلش می‌کند", "a_manual_list": "ادمین‌های دستی", "a_all_safe": "همهٔ ادمین‌ها امن هستند", "pp_t": "کاربران ربات", "pp_s": "هر کس ربات را استارت یا مینی‌اپ را باز کرده", "pp_total": "همه", "pp_day": "فعال امروز", "pp_new": "تازه امروز", "pp_new1": "تازه", "pp_start": "استارت", "pp_app": "مینی‌اپ", "e_bot_lacks": "خود ربات این دسترسی را ندارد", "e_bot_no_promote": "ربات حق «افزودن ادمین» ندارد", "e_tg_refused": "تلگرام قبول نکرد",
      "d_today": "امروز", "d_yday": "دیروز", "pc_you": "تو", "pc_you2": "خودت", "pc_photo": "عکس", "pc_draft": "پیش‌نویس:", "pc_call_on": "تماس در جریان · {n} نفر", "pc_new": "شروع چت تازه", "pc_new_h": "در گروپ روی پیام شخص ریپلای کن و این را بنویس. وقتی قبول کند، چت اینجا می‌آید", "pc_priv": "فقط اعضای همین چت می‌بینند · پیام‌ها بعد از 7 روز پاک می‌شوند", "pc_sub": "{n} نفر", "pc_join": "پیوستن", "pc_re": "جواب به {n}", "pc_ph": "پیام بنویس…", "pc_newl": "پیام‌های تازه", "pc_s_new": "چت خصوصی ساخته شد", "pc_s_join": "{n} آمد", "pc_s_leave": "{n} رفت", "pc_s_kick": "{n} بیرون شد", "pc_s_callinv": "{n} به تماس دعوت کرد", "pc_reply": "جواب دادن", "pc_del": "پاک کردن برای همه", "pc_del0": "پاک کردن", "pc_mem": "اعضای چت · {n} از {m}", "pc_owner": "سازندهٔ چت", "pc_add": "افزودن عضو", "pc_add_h": "دعوت در گروپ می‌رود و باید قبول کند", "pc_leave": "بیرون شدن", "pc_end": "پایان چت برای همه", "pc_gone": "پیام پاک شده", "pc_over": "این چت دیگر باز نیست", "pc_fail": "نرسید؛ دوباره بفرست", "pc_fail2": "فرستاده نشد؛ دوباره", "pc_off": "در حال وصل شدن…", "pc_kick_q": "{n} از چت بیرون شود؟", "pc_leave_q": "از این چت بیرون می‌شوی؟", "pc_end_q": "چت برای همه بسته و همهٔ پیام‌ها پاک شود؟", "pc_leave_ok": "از چت بیرون شدی", "pc_end_ok": "چت بسته شد", "pc_inv": "دعوت", "pc_inv_ok": "دعوت شد", "pc_inv_sent": "دعوت در گروپ فرستاده شد", "pc_find": "نام یا آیدی عددی…", "pc_full": "چت پر است", "pc_notm": "این شخص دیگر در گروپ نیست", "pc_nobody": "کسی پیدا نشد", "pc_badpic": "این عکس باز نشد", "pc_quota": "برای امروز عکس کافی است؛ فردا دوباره",
      "pf_t": "پروفایل من", "pf_id": "آیدی عددی", "pf_r_developer": "سازندهٔ ربات", "pf_r_assistant": "دستیار ربات", "pf_r_owner": "مالک گروپ", "pf_r_admin": "ادمین", "pf_r_member": "عضو", "pf_chats": "چت‌های خصوصی", "pf_chats_n": "{n} چت فعال", "pf_chats_0": "هنوز چت خصوصی نداری", "pf_act": "فعالیت من", "pf_other": "دیدن گروپ دیگر", "pf_since": "عضویت از", "pf_week": "پیام این هفته", "pf_rank": "رتبه در گروپ", "pf_total": "همهٔ پیام‌ها", "pf_next": "{n} امتیاز تا «{t}»", "pf_top": "بالاترین مقام", "pf_buy": "خریدهای من", "pf_all": "دیدن هر {n} خرید", "pf_o_done": "فعال شد", "pf_o_new": "در انتظار تأیید", "pf_o_unpaid": "رسید نفرستاده‌ای", "pf_o_no": "رد شد", "pf_o_back": "پس داده شد", "pf_help": "راهنمای دستورها", "pf_help_h": "همهٔ دستورهای ربات با مثال", "wd_0": "ش", "wd_1": "ی", "wd_2": "د", "wd_3": "س", "wd_4": "چ", "wd_5": "پ", "wd_6": "ج", "o_unpaid": "بی رسید", "o_no": "رد شد", "o_back": "پس داده شد", "cu_USD": "دالر", "cu_EUR": "یورو",
      "app_name": "واخان محافظ", "hello": "سلام {n} · {g} گروپ", "err": "خطا", "app_lang": "زبان اپ", "sh_folder": "انتخاب گروپ", "pr_this": "تنظیمات این گروپ", "pr_other": "تنظیمات گروپ دیگر", "sh_this": "اشتراک برای این گروپ", "sh_other_g": "اشتراک برای گروپ دیگر", "sh_more": "بزن و از {n} گروپ دیگرت انتخاب کن", "sh_for": "برای {g}", "sh_till_s": "تا {d}", "sh_star_s": "{n} ستاره", "sh_count": "{n} گروپ", "sh_pick": "کدام گروپ؟", "sh_hint": "اول گروپت را انتخاب کن؛ بعد قیمت‌ها اینجا می‌آید",
      "sh_own": "مالک", "sh_adm": "ادمین", "sh_new": "افزودن گروپ تازه", "sh_new_h": "ربات را به گروپت اضافه و ادمین کن", "sh_change": "عوض کردن", "sh_none": "هنوز گروپی نیست که مالک یا ادمینش باشی",
      "sh_cur": "ارز پرداخت", "sh_dur": "مدت اشتراک", "sh_m": "{n} ماه", "sh_other": "مدت دیگر", "sh_off": "{n}% تخفیف", "sh_porn": "ضد پورن", "sh_porn_h": "+ {p} برای {m}", "sh_porn_on": "تا {d} فعال است",
      "sh_code": "کد تخفیف داری؟", "sh_apply": "اعمال", "sh_code_ok": "کد {c}: {n}% تخفیف", "sh_code_bad": "کد درست نیست یا تمام شده", "sh_total": "جمع", "sh_until": "فعال تا {d}", "sh_pay": "پرداخت", "sh_stars": "از راه تلگرام · {n} ستاره",
      "sh_paid": "پرداخت شد؛ اشتراک فعال می‌شود", "sh_order": "سفارش {n}", "sh_amount": "مبلغ", "sh_tap": "روی شماره بزن تا کپی شود", "sh_s1": "مبلغ را بفرست", "sh_s2": "عکس رسید را بگذار", "sh_photo": "انتخاب عکس رسید", "sh_photo_ok": "عکس آماده است · عوض کردن",
      "sh_note": "شماره تراکنش یا یادداشت (اختیاری)", "sh_send": "فرستادن رسید", "sh_need": "عکس رسید یا یادداشت لازم است", "sh_sent": "رسیدت فرستاده شد", "sh_sent_h": "بعد از تأیید، اشتراک گروپت خودکار فعال می‌شود", "sh_support": "پشتیبانی", "sh_off_pay": "پرداخت فعلاً فعال نیست؛ به پشتیبانی پیام بده",
      "cu_AFN": "افغانی", "cu_XTR": "استارز", "cu_IRT": "تومان", "cu_USDT": "USDT", "cu_TON": "TON", "home": "خانه", "protect": "محافظت", "sub": "اشتراک", "games": "بازی", "my_groups": "گروپ‌های من", "shortcuts": "میان‌بُر", "ok": "سالم",
      "rights": "نیاز به دسترسی", "renew": "تمدید", "saved": "ذخیره شد", "fail": "ذخیره نشد", "no_edit": "فقط مالک و ارشد تغییر می‌دهند؛ تو فقط می‌بینی.",
      "removed": "پاک‌شده امروز", "tabchi": "تبچی", "abm": "هشدار خیانت", "safe": "ادمین امن", "calm": "همه چیز آرام است",
      "today": "امروز {r} پیام پاک، {t} تبچی گرفته، {a} هشدار خیانت", "stats": "آمار 7 روز", "msgs": "پیام", "joins": "ورود", "del": "پاک‌شده",
      "safe_l": "امن", "manual_l": "دستی", "owner_l": "مالک", "senior_l": "ارشد", "manual_hint": "ادمین دستی را ربات نمی‌تواند هنگام خیانت عزل کند؛ از تلگرام ادمینی‌اش را بردار تا «ادمین امن کن» بیاید.",
      "promote_hint": "ادمین تازه: در گروپ روی پیامش ریپلای کن و بنویس «ترفیع»", "link": "لینک درخواستی", "copy": "کپی", "copied": "کپی شد",
      "sub_until": "فعال تا", "sub_off": "اشتراک تمام شده", "sub_wait": "در انتظار تأیید واخان", "days": "روز", "buy": "خرید و تمدید", "sub_hint": "خرید در صفحهٔ پرداخت واخان انجام می‌شود",
      "open_games": "باز کردن بازی‌ها", "gm_mafia": "مافیا", "gm_court": "فیسکوت", "gm_ludo": "لدو", "gm_chess": "شطرنج", "gm_quiz": "مسابقه", "gm_word": "کلمه‌یابی", "gm_voice": "اتاق صوتی گروپ", "gp_voice": "تا 8 نفر با صدا، داخل همین برنامه", "gp_mafia": "4 تا 16 نفر", "gm_qrun": "مسابقه جریان دارد", "gm_qwait": "میز مسابقه منتظر است", "gm_wrun": "بازی کلمه‌یابی جریان دارد", "gm_wwait": "میز کلمه‌یابی منتظر است", "gm_crun": "بازی شطرنج جریان دارد", "gm_cwait": "میز شطرنج منتظر است", "gm_frun": "بازی فیسکوت جریان دارد", "gm_fwait": "میز فیسکوت منتظر است", "gm_mrun": "بازی مافیا جریان دارد", "gm_mwait": "بازی مافیا منتظر است", "gp_court": "4 نفر", "gp_ludo": "2 تا 4 نفر", "gp_chess": "2 نفر", "gp_quiz": "1 تا 8 نفر", "gp_word": "1 تا 6 نفر", "gm_run": "بازی‌ات ادامه دارد", "gm_wait": "بازی‌ات منتظر است", "gm_go": "برگرد به بازی", "gm_n": "{n} نفر", "gm_nogroup": "تو در آن گروپ عضو نیستی", "old_more": "چت‌ها و پروفایل", "old_more_h": "چت‌های خصوصی، پروفایل و مدال‌ها", "back": "بازگشت", "loading": "در حال بارگذاری…", "retry": "دوباره", "auth": "این صفحه فقط از داخل تلگرام باز می‌شود",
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
      "help_reply": "ریپلای", "help_all": "همه", "help_more": "همهٔ {t}", "help_results": "{n} نتیجه", "help_sub_tab": "تب اشتراک", "help_cmds": "{n} دستور",
      "timeline": "خط زمان", "timeline_hint": "هر کاری که ربات و مدیران کردند", "queue": "صف بررسی", "queue_hint": "منتظر تصمیم تو", "member": "عضو", "member_hint": "جستجو و کارت عضو",
      "tl_all": "همه", "tl_more": "قدیمی‌تر", "tl_empty": "در این بازه چیزی ثبت نشده", "undo": "برگرداندن", "undone": "برگردانده شد",
      "q_joins": "درخواست ورود", "q_reports": "گزارش اعضا", "q_cases": "ضد خیانت", "q_vision": "هایپر ویژن — مشکوک", "v_del": "پاک کن", "v_ok": "سالم است", "v_conf": "اطمینان", "vs_cards": "کارت بررسی", "vs_removed": "پاک خودکار", "vs_right": "درست بود", "vs_wrong": "اشتباه بود", "vs_pending": "منتظر تصمیم", "vs_empty": "در 7 روز گذشته چیزی نبوده", "q_empty": "صف خالی است — چیزی منتظر تو نیست", "approve": "تأیید", "decline": "رد", "decline_ban": "رد و بن",
      "r_del": "پاک", "r_warn": "اخطار", "rq_mute": "سکوت 1 ساعت", "r_ban": "بن", "r_ignore": "نادیده", "r_false": "گزارش بیجا", "reporters": "{n} نفر گزارش دادند", "open_msg": "دیدن پیام",
      "c_soft": "هشدار", "c_hard": "عزل خودکار", "c_kind_mute": "سکوت دسته‌جمعی", "c_kind_ban": "بن دسته‌جمعی", "c_kind_kick": "اخراج دسته‌جمعی", "c_ok": "کارش درست است", "c_dm": "عزلش کن", "c_un": "برگرداندن بن‌ها", "c_un_mute": "برگرداندن سکوت‌ها",
      "no_user": "بی‌یوزرنیم", "mem_search": "آیدی عددی، @یوزرنیم یا نام", "mem_none": "کسی پیدا نشد", "mem_pick": "کدام؟", "mem_msgs": "پیام 7 / 30 روز", "mem_warns": "اخطار", "mem_xp": "امتیاز",
      "mem_joined": "عضو از", "mem_viol": "30 روز گذشته", "v_porn": "پورن", "v_lock": "قفل", "v_word": "کلمه", "v_flood": "فلود", "v_warn": "اخطار", "v_mute": "سکوت", "v_ban": "بن",
      "st_member": "عضو", "st_restricted": "در سکوت", "st_kicked": "بن", "st_left": "بیرون رفته", "st_administrator": "ادمین", "st_creator": "مالک", "st_unknown": "نامعلوم",
      "shield_hits": "در {n} گروپ دیگر گرفته شده", "gban_on": "در لیست سیاه", "act_mute": "سکوت", "act_unmute": "حذف سکوت", "act_ban": "بن", "act_unban": "حذف بن", "act_kick": "اخراج", "act_warn": "اخطار", "act_unwarn": "حذف اخطار",
      "mute_for": "مدت", "search": "جستجو",
      "stats30": "آمار", "stats_hint": "30 روز · روند و فعال‌ها", "vs_prev": "نسبت به {d} روز قبل", "best_hour": "شلوغ‌ترین ساعت", "best_day": "شلوغ‌ترین روز", "rate": "پاک‌شده در هر 1000 پیام",
      "hours": "ساعت‌های فعالیت", "top": "فعال‌ترین‌ها", "viol": "تخلف‌ها به تفکیک", "v_tabchi": "تبچی", "d7": "7 روز", "d30": "30 روز", "d90": "90 روز", "no_data": "هنوز داده‌ای نیست",
      "backup": "پشتیبان گروپ", "backup_hint": "نام، عکس، اجازه‌ها، ادمین‌ها، سنجاق", "bk_none": "پشتیبانی نیست", "bk_take": "پشتیبان تازه بگیر", "bk_taken": "پشتیبان گرفته شد", "bk_same": "همه چیز با پشتیبان یکی است",
      "bk_diff": "فرق با حالا", "bk_restore": "برگرداندن", "bk_all": "برگرداندن همه", "bk_auto": "هر روز خودکار تازه می‌شود؛ 3 نسخهٔ آخر نگه داشته می‌شود", "bk_with_photo": "با عکس", "bk_no_photo": "بی عکس", "bk_admins": "{n} ادمین",
      "wl_test": "آزمایش خوش‌آمد", "wl_default": "متن پیش‌فرض", "wl_photo_on": "عکس خوش‌آمد تنظیم است", "wl_photo_off": "بی عکس", "wl_photo_del": "حذف عکس", "wl_sent": "در گروپ فرستاده شد",
      "health": "سلامت گروپ", "bk_age": "آخرین پشتیبان {h} ساعت پیش", "open": "باز کردن",
      "staff": "ستاد", "st_title": "ستاد واخان", "st_groups": "گروپ‌ها", "st_active": "فعال", "st_exp7": "رو به پایان", "st_expired": "منقضی", "st_new7": "تازه (7 روز)",
      "st_today": "امروز در همهٔ گروپ‌ها", "st_msgs": "پیام امروز", "st_queue": "در صف بررسی", "st_rev": "درآمد", "st_rev_today": "امروز", "st_rev_7": "7 روز", "st_rev_30": "30 روز", "st_rev_n": "{n} پرداخت",
      "st_tool_groups": "گروپ‌ها", "st_tool_bcast": "پیام همگانی", "st_tool_feed": "فید زنده", "st_tool_user": "کاربر", "st_tool_health": "سلامت ربات",
      "f_all": "همه", "f_live": "فعال", "f_exp7": "رو به پایان", "f_expired": "منقضی", "g_days": "{n} روز", "g_expired": "تمام شده", "g_msgs": "{n} پیام امروز", "g_last": "آخرین کار", "g_open": "تنظیمات", "g_credit": "کریدیت",
      "g_leave": "خروج ربات", "g_leave_q": "ربات از این گروپ خارج شود؟", "credited": "تمدید شد", "dev_only": "فقط سازندهٔ ربات",
      "bc_seg": "به چه کسانی", "bc_owners": "مالک‌ها (پیوی)", "bc_groups": "داخل گروپ‌ها", "bc_active": "فعال‌ها", "bc_all": "همه", "bc_expired": "منقضی‌ها", "bc_exp7": "رو به پایان", "bc_text": "متن پیام (b, i, a مجاز)",
      "bc_count": "{n} مقصد", "bc_send": "بفرست", "bc_sure": "پیام به {n} مقصد فرستاده شود؟", "bc_cancel": "لغو", "bc_running": "در حال ارسال", "bc_done": "تمام شد", "bc_sent": "فرستاده", "bc_failed": "ناموفق", "bc_skipped": "ردشده", "bc_busy": "یک ارسال دیگر در جریان است",
      "u_found_in": "در این گروپ‌ها دیده شده", "u_shield": "گرفته‌شده (سپر)", "u_acts": "تخلف‌های 30 روز", "u_none": "کاربری پیدا نشد",
      "st_tool_orders": "پرداخت‌ها", "st_tool_assist": "دستیارها", "o_new": "در انتظار", "o_done": "انجام‌شده", "o_all": "همه", "o_none": "پرداختی نیست", "o_approve": "تأیید و شارژ", "o_reject": "رد", "o_buyer": "خریدار", "o_age": "{h} ساعت پیش",
      "o_manual": "انتقال دستی", "o_auto": "خودکار", "o_porn": "با پورن", "o_promo": "کد", "o_hint": "پرداخت‌های دستی (افغانی / کارت) را بعد از دیدن رسید تأیید کن؛ استارز خودکار است",
      "a_add": "افزودن دستیار", "a_ref": "آیدی عددی یا @یوزرنیم", "a_remove": "برداشتن", "a_none": "دستیاری نیست", "a_hint": "دستیار همهٔ گروپ‌ها را می‌بیند و داخل‌شان کار می‌کند؛ کریدیت، پرداخت و پیام همگانی فقط با تو", "e_not_found": "پیدا نشد؛ باید قبلاً با ربات چت کرده باشد",
      "sc_time": "ساعت فرستادن", "sc_text": "متن پیام", "sc_add": "افزودن", "sc_full": "سقف 5 پیام پر است", "sc_none": "پیامی تنظیم نشده", "e_bad_time": "ساعت را مثل 09:00 بنویس", "e_no_text": "متن را بنویس", "e_full": "سقف پر است",
      "st_tool_black": "لیست سیاه", "bl_gban": "لیست سیاه", "bl_tabchi": "تبچی‌ها", "bl_add": "افزودن", "bl_reason": "دلیل (اختیاری)", "bl_ban_now": "همین حالا در گروپ‌های فعال هم بن شود", "bl_remove": "برداشتن",
      "bl_none": "خالی", "bl_hint_gban": "هر که اینجا باشد، در همهٔ گروپ‌های واخان هنگام ورود یا پیام بن می‌شود", "bl_hint_tabchi": "گرفته‌شده‌های ضد تبچی؛ برداشتن = آزاد در همه جا", "bl_until": "{d} روز", "bl_by": "توسط",
      "bl_not_effective": "ثبت شد؛ تا 2 دقیقهٔ دیگر در همهٔ گروپ‌ها اثر می‌کند", "bl_banned_n": "در {n} گروپ بن شد", "e_protected": "روی سازنده و دستیارها نمی‌شود",
      "h_uptime": "روشن از", "h_hours": "{h} ساعت", "h_db": "دیتابیس", "h_ai": "کلید AI", "h_yes": "آماده", "h_no": "نیست", "h_acts": "کار 24 ساعت", "h_pending": "ورود منتظر", "h_reports": "گزارش باز", "h_stale": "پشتیبان کهنه", "h_rss": "حافظه", "h_i18n": "ترجمه‌های ذخیره", "health_ok": "همه چیز سر جایش است", "health_bad": "{n} مورد نیاز به توجه", "fix": "درست کن", "m_1h": "1 ساعت", "m_24h": "24 ساعت", "m_7d": "7 روز", "m_0": "دائم", "protected_u": "روی این شخص نمی‌شود کاری کرد", "done": "انجام شد", "sure": "مطمئنی؟", "role_developer": "سازندهٔ ربات", "role_assistant": "دستیار سازنده", "role_owner": "مالک گروپ", "role_senior": "ارشد", "role_admin": "ادمین", "role_member": "عضو"}


async def _ui_strings(lang):
    if lang == "fa":
        return UI
    d = TR.UI.get(lang) or {}
    return {k: d.get(k) or v for k, v in UI.items()}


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
    rows = P._listed(cid, kind, 40)
    for r, cm in zip(rows, await _gather([P._member(bot, cid, r["user_id"]) for r in rows])):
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
        {"c": "برگشت", "d": "آخرین بن یا سکوت این گروپ را برمی‌گرداند، هر کس زده باشد"},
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
        {"c": "هایپر ویژن", "d": "روی همین سرور خون و جسد، خشونت، مواد مخدر، اسلحه، آزار حیوان، خشونت علیه کودک، نماد نفرت و خودآزاری را در عکس، ویدیو، گیف و استیکر می‌شناسد. سیگار، چلم، ویپ و نسوار پاک نمی‌شود. برای هر دسته جدا تعیین می‌کنی: بررسی (کارت به کانال لاگ یا پیوی مالک)، پاک، اخطار، سکوت، بن یا خاموش. موارد مشکوک به «صف بررسی» می‌روند", "x": ["بررسی = ربات پاک نمی‌کند، مدیر تصمیم می‌گیرد"], "r": "حق تنظیمات"},
        {"c": "ضد فلود روشن", "d": "هر محافظت را با «روشن / خاموش» می‌زنی", "x": ["ضد تبچی روشن", "ضد حمله روشن", "ضد خیانت روشن", "کپچا روشن", "ضد فحش روشن", "ضد مواد روشن", "لیست سیاه روشن"], "r": "حق تنظیمات"},
        {"c": "امنیت", "d": "وضعیت امنیت گروپ در یک نگاه"},
        {"c": "پشتیبان گروپ", "d": "نام، توضیح، عکس، اجازه‌ها، ادمین‌ها و سنجاق؛ هر روز خودکار", "x": ["بازگردانی"], "r": "مالک"},
        {"c": "ورود روشن", "d": "لینک گروپ درخواستی می‌شود؛ کپچا در پیوی ربات یا تأیید مالک", "x": ["ورود دستی", "ورود خاموش"], "r": "حق تنظیمات"},
        {"c": "کانال اجباری @id", "d": "عضویت در کانال شرط چت کردن می‌شود", "x": ["حذف کانال اجباری", "اد اجباری 3"], "r": "حق تنظیمات"},
        {"c": "گزارش", "d": "پیام بد را به مدیران خبر می‌دهد؛ برای همه", "reply": 1},
        {"c": "رای بن", "d": "رای‌گیری بن روی پیام کسی که اذیت می‌کند", "reply": 1},
    ]),
    ("r", "ادمین‌ها و مقام‌ها", "crown", "حق‌های هر ادمین از «ادمین‌ها» همین اپ با یک ضربه باز یا بسته می‌شود", [
        {"c": "ترفیع", "d": "ادمینِ ربات می‌سازد؛ اگر خیانت کند در ثانیه عزل می‌شود (ادمین دستی را ربات نمی‌تواند عزل کند)", "x": ["ترفیع سبک", "تنزل"], "r": "مالک و ارشد", "reply": 1},
        {"c": "تنظیم ارشد", "d": "ارشد همهٔ حق‌ها را دارد", "x": ["حذف ارشد", "لیست ارشد"], "r": "مالک", "reply": 1},
        {"c": "دسترسی", "d": "حق‌های یک ادمین را نشان می‌دهد", "r": "مالک و ارشد", "reply": 1},
        {"c": "پیکربندی", "d": "نام همهٔ مالک‌ها، ارشدها و ادمین‌ها (از ربات یا دستی) و بررسی حق‌های ربات", "r": "مالک و ارشد"},
        {"c": "ادمین‌ها", "d": "امن یا دستی بودن هر ادمین؛ برای همه"},
        {"c": "تنظیم لقب", "d": "لقب نمایشی ادمین", "x": ["تنظیم وزیر", "تنظیم سلطان", "تنظیم ملکه"], "r": "مالک", "reply": 1},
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
        {"c": "یادآوری", "d": "سر وقت روی همان پیام صدایت می‌زند؛ برای همه", "x": ["یادآوری 2", "یادآوری 30", "یادآوری ساعت 21:30 متن", "یادآوری‌های من"], "reply": 1},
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
HELP_MAP = {"quick": "l", "porn": "p", "hyper": "p", "admins": "r", "join": "p", "spam": "l", "warn": "m", "modes": "l", "xp": "f", "replies": "w", "lists": "m",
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
    try:
        import whelp                                    # rev 38: the commands added since (one list for the group, the private chat and this page)
        whelp.more_topics(topics)
    except Exception as e:
        _log("help topics: %s" % e)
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
    _HELP[lang] = (now - 585 if lang != "fa" and _TRQ else now, data)      # still being translated: look again in 15 s
    return data


async def api_help(req):
    await _user(req)
    lang = req.query.get("lang") or "fa"
    if lang not in ("fa", "ps", "en"):
        lang = "fa"
    return J(await _help(lang))


# ---------------- time helpers ----------------
def _g2j(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600; gm2 = gm - 1; gd2 = gd - 1
    g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + g_d_m[gm2] + gd2
    if gm2 > 1 and ((gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0):
        g_day_no += 1
    j_day_no = g_day_no - 79
    j_np = j_day_no // 12053; j_day_no %= 12053
    jy = 979 + 33 * j_np + 4 * (j_day_no // 1461); j_day_no %= 1461
    if j_day_no >= 366:
        jy += (j_day_no - 1) // 365; j_day_no = (j_day_no - 1) % 365
    if j_day_no < 186:
        jm, jd = 1 + j_day_no // 31, 1 + j_day_no % 31
    else:
        jm, jd = 7 + (j_day_no - 186) // 30, 1 + (j_day_no - 186) % 30
    return jy, jm, jd


def _tz(cid):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(P.APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul")
    except Exception:
        return None


def _when(cid, ts, now=None):
    """'HH:MM' + day label (امروز / دیروز / jalali date) in the group's city time"""
    import datetime
    tz = _tz(cid)
    d = datetime.datetime.fromtimestamp(ts, tz) if tz else datetime.datetime.utcfromtimestamp(ts + 16200)
    n = datetime.datetime.fromtimestamp(now or time.time(), tz) if tz else datetime.datetime.utcfromtimestamp((now or time.time()) + 16200)
    dd = (n.date() - d.date()).days
    jy, jm, jd = _g2j(d.year, d.month, d.day)
    day = "امروز" if dd == 0 else "دیروز" if dd == 1 else "%d/%02d/%02d" % (jy, jm, jd)
    return d.strftime("%H:%M"), day, "%d-%02d-%02d" % (d.year, d.month, d.day)


# ---------------- api: timeline ----------------
CAT_FA = {"mod": "مدیریت", "prot": "محافظت", "lock": "قفل‌ها", "set": "تنظیمات", "join": "ورود"}
_ICON_TOKEN = re.compile(r"\u27e8ic:([a-z_]+)\u27e9\s*")
UNDO_KINDS = {"cmd:mute": "mute", "cmd:ban": "ban", "gban": "ban", "report:mute": "mute", "report:ban": "ban", "shield:ban": "ban", "shield:mute": "mute"}


def _plainify(html_):
    """our own log html → safe html for the app: tg-emoji dropped, icon token lifted out, links kept"""
    m = _ICON_TOKEN.match(html_)
    ic = m.group(1) if m else ""
    body = _ICON_TOKEN.sub("", html_)
    body = re.sub(r'<tg-emoji emoji-id="\d+">', "", body).replace("</tg-emoji>", "")
    return ic, body


def _log_entries(cid, before, limit=300, uid=0):
    with B.db() as c:
        if uid:
            rows = c.execute("select id, ts, user_id, kind, detail from logs where chat_id=? and ts<? and (user_id=? or detail=?) order by ts desc limit ?",
                             (cid, before, uid, str(uid), limit)).fetchall()
        else:
            rows = c.execute("select id, ts, user_id, kind, detail from logs where chat_id=? and ts<? order by ts desc limit ?", (cid, before, limit)).fetchall()
    return rows


async def api_timeline(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    now = int(time.time())
    try:
        before = int(req.query.get("before") or now + 1)
        uid_f = int(req.query.get("uid") or 0)
    except Exception:
        raise web.HTTPBadRequest()
    cat = req.query.get("cat") or ""
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    import wlog
    oldE = P.E
    P.E = lambda name, fb="": "\u27e8ic:%s\u27e9" % name
    out = []
    try:
        for r in _log_entries(cid, before, 400, uid_f):
            k = r["kind"] or ""
            try:
                res = wlog.line(cid, r["user_id"], k, r["detail"])
            except Exception:
                res = None
            if not res:
                continue
            c_, html_ = res
            if cat and (not _is_removed(k) if cat == "del" else c_ != cat):
                continue
            ic, body = _plainify(html_)
            und = None
            ukind = UNDO_KINDS.get(k) or ("ban" if k.startswith("tabchi") and "ban" in (k + (r["detail"] or "")) else "mute" if k.startswith("tabchi") and "mute" in (k + (r["detail"] or "")) else None)
            if ukind and now - int(r["ts"]) < 86400:
                tgt = r["user_id"] if not k.startswith("report:") else (int(r["detail"]) if (r["detail"] or "").isdigit() else 0)
                if tgt and (ukind in rights or role in ("developer", "owner", "assistant")):
                    und = {"kind": ukind, "uid": tgt}
            hm, day, _iso = _when(cid, int(r["ts"]), now)
            out.append({"id": r["id"], "ts": int(r["ts"]), "t": hm, "day": day, "cat": c_, "ic": ic, "html": body, "uid": r["user_id"], "undo": und,
                        "pic": _pic_v(r["user_id"]) if r["user_id"] and r["user_id"] > 0 else "", "nm": wlog._name(cid, r["user_id"]) if cat == "del" else "",
                        "why": re.sub(r"<[^>]+>", "", body.split(" — ")[0]).strip() if cat == "del" else ""})
            if len(out) >= 40:
                break
    finally:
        P.E = oldE
    # manual admin actions seen by the betrayal watcher (not done through the bot)
    if not cat or cat == "mod":
        try:
            with B.db() as c:
                q = "select id, actor, victim, kind, ts from wk_abm_ev where chat_id=? and ts<? and ts>=? order by ts desc limit 60"
                evs = c.execute(q, (cid, before, (out[-1]["ts"] if out else before - 7 * 86400))).fetchall()
            fa = {"mute": "سکوت دستی", "ban": "بن دستی", "kick": "اخراج دستی", "promote": "ترفیع دستی", "demote": "تنزل دستی"}
            for e in evs:
                if uid_f and uid_f not in (e["actor"], e["victim"]):
                    continue
                hm, day, _iso = _when(cid, int(e["ts"]), now)
                out.append({"id": -e["id"], "ts": int(e["ts"]), "t": hm, "day": day, "cat": "mod", "ic": {"mute": "mute", "ban": "ban", "kick": "kick"}.get(e["kind"], "crown"),
                            "html": "<b>%s</b> — %s · توسط %s" % (fa.get(e["kind"], e["kind"]), wlog._who(cid, e["victim"]), wlog._who(cid, e["actor"])), "uid": e["victim"], "pic": _pic_v(e["victim"]) if e["victim"] else "",
                            "undo": ({"kind": e["kind"], "uid": e["victim"]} if e["kind"] in ("mute", "ban") and now - int(e["ts"]) < 86400 and (e["kind"] in rights or role in ("developer", "owner", "assistant")) else None)})
        except Exception as ex:
            _log("timeline abm: %s" % ex)
    out.sort(key=lambda x: -x["ts"])
    out = out[:40]
    try:
        import wcare
        wcare.attach(cid, out, "purge" in rights or role in ("developer", "owner", "assistant"))
    except Exception as e:
        _log("undo list: %s" % type(e).__name__)
    lang = _lang(cid)
    if lang != "fa":
        for it in out:
            it["html"] = await _t(it["html"], lang)
            if it.get("why"):
                it["why"] = await _t(it["why"], lang)
    return J({"items": out, "next": out[-1]["ts"] if len(out) >= 40 else 0, "cats": [[k, await _t(v, lang)] for k, v in CAT_FA.items()]})


async def api_clean(req):
    """close / open the group and clean it (wcare): GET what there is, POST one action"""
    u = await _user(req)
    g, cid = await _group(req, u)
    import wcare
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if req.method == "GET":
        return J(await wcare.page(_bot(), cid, u["id"], rights, role))
    try:
        d = await req.json()
        assert isinstance(d, dict)
    except Exception:
        raise web.HTTPBadRequest()
    if not (W["sub_of"](g) or {}).get("active") and str(d.get("action")) not in ("open", "auto_del"):
        return J({"ok": False, "error": "no_plan"}, 403)
    from aiogram.types import User
    a, st = await wcare.act(_bot(), cid, User(id=u["id"], is_bot=False, first_name=str(u.get("first_name") or u["id"])), rights, role, d)
    return J(a, st)


async def api_msgback(req):
    """puts a message back that the guard removed by mistake"""
    u = await _user(req)
    g, cid = await _group(req, u)
    import wcare
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if "purge" not in rights and role not in ("developer", "owner", "assistant"):
        raise web.HTTPForbidden()
    try:
        i = int((await req.json()).get("id"))
    except Exception:
        raise web.HTTPBadRequest()
    bad = await wcare.put_back(_bot(), cid, u["id"], i)
    return J({"ok": not bad, "error": bad or ""}, 200 if not bad else 409)


# ---------------- api: review queue ----------------
async def _chat_name(uid):
    ok, res = await P.api(_bot(), "getChat", chat_id=uid)
    if ok and isinstance(res, dict):
        n = ((res.get("first_name") or "") + " " + (res.get("last_name") or "")).strip()
        return {"name": re.sub(r"[<>&]", "", n)[:30] or str(uid), "username": res.get("username") or "", "bio": re.sub(r"[<>&]", "", res.get("bio") or "")[:120]}
    return {"name": str(uid), "username": "", "bio": ""}


def _queue_counts(cid):
    """what waits for a decision, per kind (the home page shows one row for each)"""
    now = int(time.time())
    out = {"joins": 0, "reports": 0, "vision": 0, "cases": 0}
    with B.db() as c:
        for key, q, args in (("joins", "select count(*) from wk_join where chat_id=? and state in ('manual','open') and ts>=?", (cid, now - 2 * 86400)),
                             ("reports", "select count(*) from wk_report where chat_id=? and status='open'", (cid,)),
                             ("vision", "select count(*) from wk_review where chat_id=? and status='gray' and action like 'hv:%' and ts>=?", (cid, now - 7 * 86400)),
                             ("cases", "select state from wk_abm_case where chat_id=? and ts>=?", (cid, now - 86400))):
            try:
                if key == "cases":
                    for r in c.execute(q, args).fetchall():
                        try:
                            st = json.loads(r[0]) if r[0] else {}
                        except Exception:
                            st = {}
                        if "ok" not in st and "dm" not in st:
                            out[key] += 1
                else:
                    out[key] += c.execute(q, args).fetchone()[0]
            except Exception:
                pass
    return out


def _queue_n(cid):
    return sum(_queue_counts(cid).values())


_MCNT = {}


async def _member_count(cid):
    """how many people are in the group: asked from Telegram at most every 10 minutes, and the page never waits longer than 3 seconds for it"""
    v = _MCNT.get(cid)
    if v and v[0] > time.time():
        return v[1]
    try:
        n = int(await asyncio.wait_for(_bot().get_chat_member_count(cid), 3))
    except Exception as e:
        _log("member count: %s" % type(e).__name__)
        n = v[1] if v else 0
    if len(_MCNT) > 500:
        _MCNT.clear()
    _MCNT[cid] = (time.time() + (600 if n else 60), n)
    return n


def _is_vip(cid, uid):
    """«ویژه»: free from the locks. Kept by the bot's own module; unknown = no"""
    try:
        import wexceptions as we
        return bool(we.special(cid, uid))
    except Exception:
        return False


async def _adm_roles(cid):
    """{user id: (owner | senior | admin, name)} without asking Telegram again when the list is younger than 5 minutes"""
    v = P._ADMS.get(cid)
    mp = v[1] if v and time.time() - v[0] < 300 else await _fresh_admins(cid)
    sen = set(P.APP["group"](cid)["s"].get("seniors") or [])
    out = {}
    for a in (mp or {}).values():
        if a.user.is_bot:
            continue
        st = getattr(a.status, "value", a.status)
        out[a.user.id] = ("owner" if st == "creator" else "senior" if a.user.id in sen else "admin", ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()[:40], a.user.username or "")
    return out


def _warn_map(c, cid):
    for q in ("select user_id, n from wakhan_manual_warns where chat_id=? and n>0", "select user_id, n from warns where chat_id=? and n>0"):
        try:
            return {int(r[0]): int(r[1]) for r in c.execute(q, (cid,))}
        except Exception:
            continue
    return {}


async def api_members(req):
    """the members page: the three busiest people of the last 7 days and a list (all = last seen first / admins / warned), 30 at a time.
    Names and counts are the bot's own records; nobody is asked from Telegram one by one."""
    u = await _user(req)
    g, cid = await _group(req, u)
    f = req.query.get("f") or "all"
    q = (req.query.get("q") or "").strip().lstrip("@")[:40].lower()
    try:
        off = max(0, min(5000, int(req.query.get("off") or 0)))
    except Exception:
        off = 0
    now = int(time.time())
    day7 = time.strftime("%Y-%m-%d", time.gmtime(now - 7 * 86400 + 16200))
    got = await _gather([_adm_roles(cid), _member_count(cid)])
    roles, count = got[0] or {}, got[1] or 0
    try:
        import wstats
        wstats.flush()
    except Exception:
        pass
    rows, top, more = [], [], False
    with B.db() as c:
        try:
            top = [(int(r[0]), int(r[1] or 0), r[2] or "") for r in c.execute("select user_id, sum(n) s, max(name) from wk_stat_user where chat_id=? and day>=? group by user_id order by s desc limit 3", (cid, day7)) if r[1]]
        except Exception:
            top = []
        warns = _warn_map(c, cid)

        def seen(ids):
            out = {}
            ids = list(ids)
            for i in range(0, len(ids), 400):
                part = ids[i:i + 400]
                try:
                    for r in c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and user_id in (%s)" % ",".join("?" * len(part)), [cid] + part):
                        out[int(r[0])] = (r[1] or "", r[2] or "", int(r[3] or 0))
                except Exception:
                    break
            return out
        if f in ("admins", "warned"):
            ids = list(roles) if f == "admins" else sorted(warns, key=lambda x: -warns[x])[:300]
            sn = seen(ids)
            for i in ids:
                nm, un, ts = sn.get(i, ("", "", 0))
                if i in roles:
                    nm, un = roles[i][1] or nm, roles[i][2] or un
                rows.append([i, nm, un, ts])
            if q:
                rows = [r for r in rows if q in (r[1] or "").lower() or q in (r[2] or "").lower() or q == str(r[0])]
            if f == "admins":
                rows.sort(key=lambda r: ({"owner": 0, "senior": 1}.get(roles[r[0]][0], 2), r[1]))
            more = len(rows) > off + 30
            rows = rows[off:off + 30]
        else:
            try:
                if q and q.isdigit() and len(q) >= 5:
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and user_id=?", (cid, int(q)))
                elif q:
                    like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"      # a name may hold % or _ : they are looked for as they stand
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and (name like ? escape '\\' or username like ? escape '\\') order by ts desc limit 31 offset ?", (cid, like, like, off))
                else:
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? order by ts desc limit 31 offset ?", (cid, off))
                rows = [[int(r[0]), r[1] or "", r[2] or "", int(r[3] or 0)] for r in cur]
            except Exception as e:
                _log("members: %s" % type(e).__name__)
                rows = []
            more = len(rows) > 30
            rows = rows[:30]
        m7 = {}
        ids = [r[0] for r in rows]
        if ids:
            try:
                for r in c.execute("select user_id, sum(n) from wk_stat_user where chat_id=? and day>=? and user_id in (%s) group by user_id" % ",".join("?" * len(ids)), [cid, day7] + ids):
                    m7[int(r[0])] = int(r[1] or 0)
            except Exception:
                pass
        tn = seen([t[0] for t in top])
    import wlog
    out = [{"uid": i, "name": nm or (("@" + un) if un else "") or wlog._name(cid, i) or str(i), "username": un, "m7": m7.get(i, 0), "warns": warns.get(i, 0),
            "role": roles[i][0] if i in roles else "member", "vip": _is_vip(cid, i), "pic": _pic_v(i)} for i, nm, un, _ts in rows]
    return J({"count": count, "admins": len(roles), "warned": len(warns), "warn_max": int(g["s"].get("warn_max", 3)), "more": more, "off": off, "f": f,
              "top": [{"uid": i, "n": n, "name": (tn.get(i) or ("",))[0] or nm or str(i), "pic": _user_pic(i)} for i, n, nm in top], "rows": out})

async def api_queue(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    now = int(time.time())
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    boss = role in ("developer", "owner", "assistant", "senior")
    joins, reports, cases = [], [], []
    try:
        import wjoin
        with B.db() as c:
            rows = c.execute("select user_id, user_chat, ts, state from wk_join where chat_id=? and state in ('manual','open') and ts>=? order by ts desc limit 30",
                             (cid, now - 2 * 86400)).fetchall()
        for r in rows:
            info = await _chat_name(r["user_chat"] or r["user_id"])
            hm, day, _iso = _when(cid, int(r["ts"]), now)
            joins.append({"pic": _pic_v(r["user_id"]), "uid": r["user_id"], "name": info["name"], "username": info["username"], "bio": info["bio"], "t": hm, "day": day,
                          "mode": "manual" if r["state"] == "manual" else "captcha", "can": boss})
    except Exception as e:
        _log("queue joins: %s" % e)
    try:
        import wreport
        with B.db() as c:
            rows = c.execute("select id, msg_id, target_id, target_name, body, reason, reporters, ts from wk_report where chat_id=? and status='open' order by id desc limit 30", (cid,)).fetchall()
        for r in rows:
            try:
                reps = json.loads(r["reporters"] or "[]")
            except Exception:
                reps = []
            hm, day, _iso = _when(cid, int(r["ts"]), now)
            reports.append({"pic": _pic_v(r["target_id"]) if (r["target_id"] or 0) > 0 else "", "id": r["id"], "uid": r["target_id"], "name": r["target_name"] or str(r["target_id"]), "body": (r["body"] or "")[:200],
                            "reason": r["reason"] or "", "n": len(reps), "t": hm, "day": day, "link": wreport._link(cid, r["msg_id"]),
                            "can": {a: (NEED_R.get(a) in rights or role in ("developer", "owner", "assistant")) if NEED_R.get(a) else bool(role) for a in ("del", "warn", "mute", "ban", "ignore", "false")}})
    except Exception as e:
        _log("queue reports: %s" % e)
    try:
        import wbetray
        with B.db() as c:
            rows = c.execute("select id, actor, kind, tier, n, ts, victim, state from wk_abm_case where chat_id=? and ts>=? order by id desc limit 20", (cid, now - 86400)).fetchall()
        for r in rows:
            try:
                st = json.loads(r["state"]) if r["state"] else {}
            except Exception:
                st = {}
            if "ok" in st or "dm" in st:
                continue
            hm, day, _iso = _when(cid, int(r["ts"]), now)
            import wlog
            cases.append({"pic": _pic_v(r["actor"]) if (r["actor"] or 0) > 0 else "", "id": r["id"], "actor": r["actor"], "actor_name": wlog._name(cid, r["actor"]), "kind": r["kind"], "tier": r["tier"], "n": r["n"], "t": hm, "day": day,
                          "victim": r["victim"], "victim_name": wlog._name(cid, r["victim"]) if r["victim"] else "", "done": list(st.keys()),
                          "can": role in ("developer", "owner")})
    except Exception as e:
        _log("queue cases: %s" % e)
    vision = []
    try:
        import wkhyper
        for it in wkhyper.pending(cid):
            hm, day, _iso = _when(cid, int(it["ts"]), now)
            it.update(pic=_pic_v(it["uid"]) if (it["uid"] or 0) > 0 else "", t=hm, day=day, can=bool(role) and ("purge" in rights or boss))
            vision.append(it)
    except Exception as e:
        _log("queue vision: %s" % e)
    return J({"joins": joins, "reports": reports, "cases": cases, "vision": vision, "n": len(joins) + len(reports) + len(cases) + len(vision)})


NEED_R = {"del": "purge", "warn": "warn", "mute": "mute", "ban": "ban", "ignore": "", "false": ""}


async def api_queue_act(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
        kind, act = str(d.get("kind")), str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    rights, role = await P.rights_of(bot, cid, uid)
    boss = role in ("developer", "owner", "assistant")
    if kind == "join":
        if role not in ("owner", "developer", "senior", "assistant"):
            raise web.HTTPForbidden()
        import wjoin
        try:
            target = int(d.get("uid"))
        except Exception:
            raise web.HTTPBadRequest()
        row = wjoin._row(cid, target)
        if row is None or row["state"] in ("approved", "declined", "banned"):
            return J({"ok": False, "error": "done"}, 400)
        if act == "approve":
            ok, res = await wjoin._approve(bot, cid, target)
            if ok:
                wjoin._set(cid, target, state="approved")
                B.logit(cid, target, "join:ok", str(uid))
            return J({"ok": bool(ok), "error": None if ok else str(res)[:80]})
        if act in ("decline", "ban"):
            ok, res = await wjoin._decline(bot, cid, target)
            if act == "ban":
                try:
                    await bot.ban_chat_member(cid, target)
                except Exception as e:
                    _log("queue ban: %s" % e)
            wjoin._set(cid, target, state="banned" if act == "ban" else "declined")
            B.logit(cid, target, "join:" + ("ban" if act == "ban" else "no"), str(uid))
            return J({"ok": True})
        return J({"ok": False, "error": "bad_action"}, 400)
    if kind == "report":
        import wreport
        try:
            rid = int(d.get("id"))
        except Exception:
            raise web.HTTPBadRequest()
        r = wreport._row(rid)
        if not r or r["chat_id"] != cid:
            return J({"ok": False, "error": "gone"}, 400)
        if act not in NEED_R:
            return J({"ok": False, "error": "bad_action"}, 400)
        if not role:
            raise web.HTTPForbidden()
        need = NEED_R[act]
        if need and need not in rights and not boss:
            raise web.HTTPForbidden()
        if r["status"] != "open":
            return J({"ok": False, "error": "done"}, 400)
        try:
            if act in ("mute", "ban", "warn", "del"):
                if act == "mute":
                    from aiogram.types import ChatPermissions
                    await bot.restrict_chat_member(cid, r["target_id"], ChatPermissions(can_send_messages=False), until_date=int(time.time()) + wreport.MUTE_SECS)
                    await P.APP["notice"](bot, cid, "%s <b>%s</b> به‌خاطر گزارش اعضا 1 ساعت سکوت شد." % (P.E("mute", "🔇"), html.escape(r["target_name"] or "")), 30)
                elif act == "ban":
                    await bot.ban_chat_member(cid, r["target_id"])
                    await P.APP["notice"](bot, cid, "%s <b>%s</b> به‌خاطر گزارش اعضا بن شد." % (P.E("ban", "🚫"), html.escape(r["target_name"] or "")), 30)
                elif act == "warn":
                    from aiogram.types import User
                    txt = await P.APP["_wmw"].warn(bot, g, User(id=r["target_id"], is_bot=False, first_name=r["target_name"] or "عضو"), uid)
                    if txt:
                        await P.APP["notice"](bot, cid, txt, 30)
                await P.APP["_del"](bot, cid, r["msg_id"])
        except Exception as e:
            _log("queue report %s: %s" % (act, e))
            return J({"ok": False, "error": "bot_rights"}, 400)
        if act == "false":
            until = int(time.time()) + 86400
            with wreport._db() as c:
                for rep in (r["reporters"] or []):
                    try:
                        c.execute("insert or replace into wk_report_block values(?,?,?)", (cid, rep[0], until))
                    except Exception:
                        pass
        r.update(status="done", action=act, actor_id=uid, actor_name=u.get("first_name", "")[:24] or str(uid), done_ts=int(time.time()))
        wreport._store(r)
        B.logit(cid, uid, "report:" + act, str(r["target_id"]))
        try:
            await wreport.refresh(bot, r)
        except Exception as e:
            _log("queue report refresh: %s" % e)
        return J({"ok": True})
    if kind == "vision":
        import wkhyper
        try:
            rid = int(d.get("id"))
        except Exception:
            raise web.HTTPBadRequest()
        row = wkhyper._row(rid)
        if not row or row["chat_id"] != cid or not (row.get("action") or "").startswith("hv:"):
            return J({"ok": False, "error": "gone"}, 400)
        if act not in ("del", "ok"):
            return J({"ok": False, "error": "bad_action"}, 400)
        if not role or not ("purge" in rights or boss):
            raise web.HTTPForbidden()
        if row["status"] != "gray":
            return J({"ok": False, "error": "done"}, 400)
        actor = type("U", (), {"id": uid, "first_name": u.get("first_name", "")})()
        okd, note = await wkhyper.decide(bot, rid, act, actor)
        return J({"ok": bool(okd), "note": note})
    if kind == "case":
        import wbetray, wrank
        try:
            cid_ = int(d.get("id"))
        except Exception:
            raise web.HTTPBadRequest()
        case = wbetray._case_get(cid_)
        if case is None or case["chat_id"] != cid:
            return J({"ok": False, "error": "gone"}, 400)
        if role not in ("owner", "developer"):
            raise web.HTTPForbidden()
        if wbetray._case_done(case, act):
            return J({"ok": False, "error": "done"}, 400)
        actor = case["actor"]
        if act == "ok":
            wbetray._ALLOW[(cid, actor)] = time.time() + wbetray.ALLOW_MIN * 60
            wbetray._case_state(case["id"], "ok")
            return J({"ok": True})
        if act == "dm":
            okd, txt = await wrank._demote(bot, cid, actor, uid)
            if okd:
                wbetray._case_state(case["id"], "dm")
            return J({"ok": bool(okd), "note": P._plain_text(re.sub(r"<[^>]+>", "", txt or ""))[:200]})
        if act == "un":
            kinds = ("mute",) if case["kind"] == "mute" else ("ban", "kick")
            rows = wbetray._events(cid, actor, int(case["ts"]) - wbetray.WIN_15, kinds)
            done, seen = 0, set()
            for r in rows:
                v = r["victim"]
                if v in seen:
                    continue
                seen.add(v)
                try:
                    if r["kind"] == "mute":
                        await P.APP["unrestrict"](bot, cid, v)
                    else:
                        await bot.unban_chat_member(cid, v, only_if_banned=True)
                    done += 1
                except Exception as e:
                    _log("queue undo %s: %s" % (v, e))
            wbetray._case_state(case["id"], "un", str(done))
            B.logit(cid, uid, "abm:undo", "%s:%d" % (case["kind"], done))
            return J({"ok": True, "n": done})
        return J({"ok": False, "error": "bad_action"}, 400)
    return J({"ok": False, "error": "bad_kind"}, 400)


# ---------------- api: member card ----------------
async def _call_wmw(fn, **ctx):
    """call a function of the bot's warn module whatever its parameter names are (cid/chat_id, uid/user_id/target, bot, g/group, user, actor)"""
    import inspect
    try:
        params = inspect.signature(fn).parameters
    except Exception:
        params = {}
    alias = {"cid": "cid", "chat_id": "cid", "chat": "cid", "uid": "uid", "user_id": "uid", "target": "uid", "target_id": "uid", "bot": "bot", "g": "g", "group": "g",
             "user": "user", "u": "user", "actor": "actor", "actor_id": "actor", "by": "actor", "admin": "actor", "admin_id": "actor"}
    args = []
    for name, prm in params.items():
        if prm.kind in (prm.VAR_POSITIONAL, prm.VAR_KEYWORD):
            continue
        key = alias.get(name)
        if key is not None and key in ctx:
            args.append(ctx[key])
        elif prm.default is not prm.empty:
            break
        else:
            raise TypeError("cannot fill %s" % name)
    res = fn(*args)
    if asyncio.iscoroutine(res):
        res = await res
    return res


async def _warns(cid, uid):
    """manual warnings count (the bot's «اخطار» module); None when unknown"""
    wmw = P.APP.get("_wmw")
    f = getattr(wmw, "count", None) if wmw else None
    if callable(f):
        try:
            v = await _call_wmw(f, cid=cid, uid=uid, bot=_bot(), g=P.APP["group"](cid))
            if isinstance(v, dict):
                v = v.get("n", 0)
            return int(v or 0)
        except Exception as e:
            _log("warn count: %s" % e)
    with B.db() as c:
        for q in ("select n from wakhan_manual_warns where chat_id=? and user_id=?", "select n from warns where chat_id=? and user_id=?"):
            try:
                r = c.execute(q, (cid, uid)).fetchone()
                return int(r[0]) if r else 0
            except Exception:
                continue
    return None


async def _find_member(cid, q):
    """numeric id, @username or a name part → [(uid, name, username)]"""
    q = (q or "").strip()
    if not q:
        return []
    if re.fullmatch(r"-?\d{5,15}", q):
        return [(int(q), "", "")]
    out = []
    with B.db() as c:
        if q.startswith("@"):
            rows = c.execute("select user_id, name, username from wk_seen where username=? collate nocase order by ts desc limit 5", (q[1:],)).fetchall()
        else:
            like = "%" + q.replace("%", "") + "%"
            rows = c.execute("select user_id, name, username from wk_seen where chat_id=? and (name like ? or username like ?) order by ts desc limit 8", (cid, like, like)).fetchall()
            if not rows:
                rows = c.execute("select user_id, max(name), '' from wk_stat_user where chat_id=? and name like ? group by user_id order by sum(n) desc limit 8", (cid, like)).fetchall()
    for r in rows:
        out.append((r[0], r[1] or "", r[2] or ""))
    return out


async def api_member(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    q = req.query.get("q") or ""
    try:
        uid = int(req.query.get("uid") or 0)
    except Exception:
        uid = 0
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    boss = role in ("developer", "owner", "assistant")
    if not uid:
        found = await _find_member(cid, q)
        if len(found) != 1:
            return J({"matches": [{"uid": a, "name": b or str(a), "username": c_} for a, b, c_ in found[:8]]})
        uid = found[0][0]
    bot = _bot()
    cm = await P._member(bot, cid, uid, fresh=True)
    import wlog
    name = wlog._name(cid, uid)
    username = ""
    if cm is not None and cm.user:
        name = P._uname(cm.user)
        username = cm.user.username or ""
    status = cm.status if cm is not None else "unknown"
    status = getattr(status, "value", status)
    until = int(getattr(cm, "until_date", 0).timestamp()) if cm is not None and getattr(cm, "until_date", None) else 0
    trole = await _role(cid, uid)
    now = int(time.time())
    with B.db() as c:
        day7 = time.strftime("%Y-%m-%d", time.gmtime(now - 7 * 86400 + 16200))
        day30 = time.strftime("%Y-%m-%d", time.gmtime(now - 30 * 86400 + 16200))
        try:
            m7 = c.execute("select coalesce(sum(n),0) from wk_stat_user where chat_id=? and user_id=? and day>=?", (cid, uid, day7)).fetchone()[0]
            m30 = c.execute("select coalesce(sum(n),0) from wk_stat_user where chat_id=? and user_id=? and day>=?", (cid, uid, day30)).fetchone()[0]
        except Exception:
            m7 = m30 = 0
        try:
            seen = c.execute("select ts, joined from wk_seen where chat_id=? and user_id=?", (cid, uid)).fetchone()
        except Exception:
            seen = None
        try:
            xp = c.execute("select xp from xp where chat_id=? and user_id=?", (cid, uid)).fetchone()
            xp = int(xp[0]) if xp else 0
        except Exception:
            xp = None
        try:
            shield = c.execute("select kind, count(*) from wk_shield where user_id=? and chat_id<>? group by kind", (uid, cid)).fetchall()
            shield = {r[0]: r[1] for r in shield}
        except Exception:
            shield = {}
        try:
            viol = c.execute("select kind, count(*) n from logs where chat_id=? and user_id=? and ts>=? group by kind", (cid, uid, now - 30 * 86400)).fetchall()
        except Exception:
            viol = []
    cats_ = {"porn": 0, "lock": 0, "word": 0, "flood": 0, "warn": 0, "mute": 0, "ban": 0}
    for r in viol:
        k = r["kind"] or ""
        if k.startswith("porn"):
            cats_["porn"] += r["n"]
        elif k.startswith("lock") or k.startswith("edit") or k.startswith("newbie:"):
            cats_["lock"] += r["n"]
        elif k.startswith("word") or k.startswith("drug"):
            cats_["word"] += r["n"]
        elif k == "flood":
            cats_["flood"] += r["n"]
        elif k == "cmd:warn":
            cats_["warn"] += r["n"]
        elif k == "cmd:mute":
            cats_["mute"] += r["n"]
        elif k == "cmd:ban":
            cats_["ban"] += r["n"]
    gb = False
    try:
        gb = bool(P.APP["gbanned"](uid))
    except Exception:
        pass
    joined = ""
    if seen and seen["joined"]:
        _hm, _d, iso = _when(cid, int(seen["joined"]), now)
        jy, jm, jd = _g2j(*[int(x) for x in iso.split("-")])
        joined = "%d/%02d/%02d" % (jy, jm, jd)
    can = {"mute": "mute" in rights or boss, "ban": "ban" in rights or boss, "warn": "warn" in rights or boss, "kick": "ban" in rights or boss}
    lang_ = _pref_lang(u["id"]) or _lang(cid)
    last = ""
    if seen and seen["ts"]:
        _hm, _d, _iso = _when(cid, int(seen["ts"]), now)
        last = (_d if lang_ == "fa" else await _t(_d, lang_)) + " " + _hm
    lvl = {}
    if xp is not None:
        try:
            cur_, nxt_ = B.title_of(lang_ if lang_ in ("ps", "en") else "fa", xp)
            lvl = {"title": cur_[1], "next": nxt_[1] if nxt_ else "", "left": max(0, nxt_[0] - xp) if nxt_ else 0,
                   "pct": 100 if not nxt_ else max(2, min(99, int((xp - cur_[0]) * 100 / max(1, nxt_[0] - cur_[0]))))}
        except Exception:
            lvl = {}
    protected = trole in ("owner", "developer", "assistant", "senior") or (trole == "admin" and not P.can_grant(role)) or uid == u["id"]
    return J({"uid": uid, "name": name, "username": username, "status": status, "until": until, "role": trole or "member", "joined": joined,
              "m7": m7, "m30": m30, "xp": xp, "warns": await _warns(cid, uid), "warn_max": int(g["s"].get("warn_max", 3)), "shield": shield, "gban": gb,
              "viol": cats_, "can": {k: (v and not protected) for k, v in can.items()}, "protected": protected, "last": last, "lvl": lvl, "vip": _is_vip(cid, uid), "pic": _user_pic(uid), "is_bot": bool(cm is not None and cm.user and cm.user.is_bot)})


MUTE_PRESETS = {"1h": 3600, "24h": 86400, "7d": 7 * 86400, "0": 0}


async def api_member_act(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
        target = int(d.get("uid"))
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    rights, role = await P.rights_of(bot, cid, uid)
    boss = role in ("developer", "owner", "assistant")
    trole = await _role(cid, target)
    if target == uid or trole in ("owner", "developer", "assistant", "senior") or (trole == "admin" and not P.can_grant(role)):
        return J({"ok": False, "error": "protected"}, 403)
    need = {"mute": "mute", "unmute": "mute", "ban": "ban", "unban": "ban", "kick": "ban", "warn": "warn", "unwarn": "warn"}.get(act)
    if need is None:
        return J({"ok": False, "error": "bad_action"}, 400)
    if need not in rights and not boss:
        raise web.HTTPForbidden()
    try:
        if act == "mute":
            secs = MUTE_PRESETS.get(str(d.get("for", "24h")), 86400)
            from aiogram.types import ChatPermissions
            await bot.restrict_chat_member(cid, target, ChatPermissions(can_send_messages=False), until_date=(int(time.time()) + secs) if secs else None)
            try:
                with B.db() as c:
                    c.execute("insert or replace into wk_restrict(chat_id, user_id, kind, until, ts) values(?,?,?,?,?)", (cid, target, "mute", (int(time.time()) + secs) if secs else 0, int(time.time())))
            except Exception:
                pass
            B.logit(cid, target, "cmd:mute", str(uid))
        elif act == "unmute":
            await P.APP["unrestrict"](bot, cid, target)
            P._forget(cid, target, "mute")
            B.logit(cid, target, "cmd:unmute", str(uid))
        elif act == "ban":
            await bot.ban_chat_member(cid, target)
            try:
                with B.db() as c:
                    c.execute("insert or replace into wk_restrict(chat_id, user_id, kind, until, ts) values(?,?,?,?,?)", (cid, target, "ban", 0, int(time.time())))
            except Exception:
                pass
            B.logit(cid, target, "cmd:ban", str(uid))
        elif act == "unban":
            await bot.unban_chat_member(cid, target, only_if_banned=True)
            P._forget(cid, target, "ban")
            B.logit(cid, target, "cmd:unban", str(uid))
        elif act == "kick":
            await bot.ban_chat_member(cid, target)
            await bot.unban_chat_member(cid, target, only_if_banned=True)
            B.logit(cid, target, "cmd:kick", str(uid))
        elif act == "warn":
            from aiogram.types import User
            wmw = P.APP.get("_wmw")
            if wmw is None:
                return J({"ok": False, "error": "no_warn_module"}, 400)
            cm = await P._member(bot, cid, target)
            tu = cm.user if cm is not None and cm.user else User(id=target, is_bot=False, first_name=str(target))
            txt = await wmw.warn(bot, g, tu, uid)
            if txt:
                try:
                    await P.APP["notice"](bot, cid, txt, 30)
                except Exception:
                    pass
            return J({"ok": True, "note": P._plain_text(re.sub(r"<[^>]+>", "", txt or ""))[:160], "warns": await _warns(cid, target)})
        elif act == "unwarn":
            wmw = P.APP.get("_wmw")
            f = getattr(wmw, "clear", None) or getattr(wmw, "unwarn", None) if wmw else None
            if not callable(f):
                return J({"ok": False, "error": "unsupported"}, 400)
            cm = await P._member(bot, cid, target)
            from aiogram.types import User
            tu = cm.user if cm is not None and cm.user else User(id=target, is_bot=False, first_name=str(target))
            await _call_wmw(f, cid=cid, uid=target, bot=bot, g=g, user=tu, actor=uid)
            B.logit(cid, target, "cmd:unwarn", str(uid))
            return J({"ok": True, "warns": await _warns(cid, target)})
    except Exception as e:
        return J({"ok": False, "error": str(e)[:100]}, 400)
    P._member(bot, cid, target, fresh=False)
    return J({"ok": True})


# ---------------- api: 30-day analytics ----------------
PROT_KINDS = ("porn", "lockp", "lock:", "edit:", "word", "drug", "flood", "tabchi", "gban", "raid", "newbie:", "hv:", "hvreview:")


def _is_removed(k):
    k = k or ""
    return any(k.startswith(x) for x in PROT_KINDS) and k != "porn:pfp"


def _viol_cat(k):
    k = k or ""
    if k.startswith("porn"):
        return "porn"
    if k.startswith("lock") or k.startswith("edit:") or k.startswith("newbie:"):
        return "lock"
    if k.startswith("word") or k.startswith("drug"):
        return "word"
    if k == "flood":
        return "flood"
    if k.startswith("tabchi") or k == "gban" or k == "raid":
        return "tabchi"
    if k == "cmd:warn":
        return "warn"
    if k == "cmd:mute":
        return "mute"
    if k in ("cmd:ban", "cmd:kick"):
        return "ban"
    return None


async def api_stats(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    try:
        days = max(7, min(90, int(req.query.get("days") or 30)))
    except Exception:
        days = 30
    now = int(time.time())
    off = 0
    try:
        import datetime
        tz = _tz(cid)
        off = int(datetime.datetime.now(tz).utcoffset().total_seconds()) if tz else 16200
    except Exception:
        off = 16200
    today0 = (now + off) // 86400 * 86400 - off           # local midnight, as unix ts
    start = today0 - (days - 1) * 86400
    pstart = start - days * 86400
    keys = [time.strftime("%Y-%m-%d", time.gmtime(start + i * 86400 + off)) for i in range(days)]
    pkeys = [time.strftime("%Y-%m-%d", time.gmtime(pstart + i * 86400 + off)) for i in range(days)]
    ser = {k: {"day": k, "msgs": 0, "joins": 0, "left": 0, "removed": 0} for k in keys}
    prev = {"msgs": 0, "joins": 0, "left": 0, "removed": 0}
    hours = [0] * 24
    top, viol = [], {}
    with B.db() as c:
        try:
            for r in c.execute("select day, msgs, joins from daily where chat_id=? and day>=?", (cid, pkeys[0])):
                if r["day"] in ser:
                    ser[r["day"]]["msgs"] = int(r["msgs"] or 0); ser[r["day"]]["joins"] = int(r["joins"] or 0)
                elif r["day"] < keys[0]:
                    prev["msgs"] += int(r["msgs"] or 0); prev["joins"] += int(r["joins"] or 0)
        except Exception as e:
            _log("stats daily: %s" % e)
        try:
            for r in c.execute("select day, n from wk_stat_ev where chat_id=? and day>=? and kind='left'", (cid, pkeys[0])):
                if r["day"] in ser:
                    ser[r["day"]]["left"] = int(r["n"] or 0)
                elif r["day"] < keys[0]:
                    prev["left"] += int(r["n"] or 0)
        except Exception:
            pass
        try:
            for r in c.execute("select hour, sum(n) s from wk_stat_hour where chat_id=? and day>=? group by hour", (cid, keys[0])):
                if 0 <= int(r["hour"]) < 24:
                    hours[int(r["hour"])] = int(r["s"] or 0)
        except Exception:
            pass
        try:
            for r in c.execute("select user_id, max(name) nm, sum(n) s from wk_stat_user where chat_id=? and day>=? group by user_id order by s desc limit 10", (cid, keys[0])):
                top.append({"pic": _pic_v(r["user_id"]) if r["user_id"] > 0 else "", "uid": r["user_id"], "name": re.sub(r"[<>&]", "", r["nm"] or "")[:28] or str(r["user_id"]), "n": int(r["s"] or 0)})
        except Exception:
            pass
        try:
            for r in c.execute("select ts, kind from logs where chat_id=? and ts>=?", (cid, pstart)):
                k = r["kind"]
                ts = int(r["ts"])
                if _is_removed(k):
                    if ts >= start:
                        d = time.strftime("%Y-%m-%d", time.gmtime(ts + off))
                        if d in ser:
                            ser[d]["removed"] += 1
                    else:
                        prev["removed"] += 1
                if ts >= start:
                    cat = _viol_cat(k)
                    if cat:
                        viol[cat] = viol.get(cat, 0) + 1
        except Exception as e:
            _log("stats logs: %s" % e)
    cur = {k: sum(d[k] for d in ser.values()) for k in ("msgs", "joins", "left", "removed")}

    def pct(a, b):
        if not b:
            return None
        return int(round((a - b) * 100.0 / b))
    cmp_ = {k: {"now": cur[k], "prev": prev[k], "pct": pct(cur[k], prev[k])} for k in cur}
    cmp_["net"] = {"now": cur["joins"] - cur["left"], "prev": prev["joins"] - prev["left"], "pct": None}
    rate = round(cur["removed"] * 1000.0 / cur["msgs"], 1) if cur["msgs"] else 0
    best_hour = max(range(24), key=lambda i: hours[i]) if any(hours) else None
    best_day = max(ser.values(), key=lambda d: d["msgs"]) if cur["msgs"] else None
    lang = _lang(cid)
    return J({"days": days, "series": [ser[k] for k in keys], "cmp": cmp_, "hours": hours, "best_hour": best_hour,
              "best_day": (best_day["day"] if best_day else None), "top": top, "viol": viol, "rate": rate,
              "labels": {k: await _t(v, lang) for k, v in {"msgs": "پیام", "joins": "ورود", "left": "خروج", "net": "خالص", "removed": "پاک‌شده"}.items()}})


# ---------------- api: backup / restore ----------------
BK_FA = {"title": "نام", "desc": "توضیح", "photo": "عکس", "perms": "اجازه‌ها", "admins": "ادمین‌ها", "pin": "سنجاق"}


async def api_backup(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    boss = role in ("developer", "owner", "assistant")
    import wbetray
    now = int(time.time())
    with B.db() as c:
        try:
            rows = c.execute("select id, ts, data, photo from wk_gbackup where chat_id=? order by ts desc limit 3", (cid,)).fetchall()
        except Exception:
            rows = []
    out = []
    for r in rows:
        try:
            data = json.loads(r["data"])
        except Exception:
            data = {}
        hm, day, _iso = _when(cid, int(r["ts"]), now)
        out.append({"id": r["id"], "t": hm, "day": day, "title": data.get("title", ""), "admins": len([a for a in data.get("admins", []) if a.get("status") == "administrator"]),
                    "photo": bool(r["photo"]), "pinned": bool(data.get("pinned")), "desc": bool(data.get("description"))})
    diff, err = [], ""
    if rows:
        try:
            d_, _data, _m, _x = await wbetray._diff(_bot(), cid, rows[0])
            diff = [{"k": k, "fa": BK_FA.get(k, k), "text": re.sub(r"<[^>]+>", "", t)} for k, t in d_]
        except Exception as e:
            err = str(e)[:80]
    return J({"backups": out, "diff": diff, "err": err, "can": boss, "auto": True})


async def api_backup_act(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if role not in ("developer", "owner", "assistant"):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    import wbetray
    bot = _bot()
    if act == "snapshot":
        try:
            data, photo = await wbetray.snapshot(bot, cid)
            B.logit(cid, u["id"], "panel", "پشتیبان گروپ گرفته شد")
            return J({"ok": True, "admins": len([a for a in data.get("admins", []) if a.get("status") == "administrator"]), "photo": bool(photo)})
        except Exception as e:
            return J({"ok": False, "error": str(e)[:100]}, 400)
    if act == "restore":
        what = str(d.get("what", ""))
        bk = wbetray._last_backup(cid)
        if bk is None:
            return J({"ok": False, "error": "no_backup"}, 400)
        keys = list(BK_FA) if what == "all" else [what]
        if any(k not in BK_FA for k in keys):
            return J({"ok": False, "error": "bad_value"}, 400)
        if what == "all":
            try:
                d_, _data, _m, _x = await wbetray._diff(bot, cid, bk)
                keys = [k for k, _t_ in d_] or []
            except Exception as e:
                return J({"ok": False, "error": str(e)[:80]}, 400)
        res = {}
        for k in keys:
            ok, note = await wbetray._restore_item(bot, cid, bk, k)
            res[k] = {"ok": bool(ok), "note": re.sub(r"<[^>]+>", "", note or "")[:120]}
        B.logit(cid, u["id"], "panel", "بازگردانی: " + "، ".join(BK_FA[k] for k in keys))
        return J({"ok": all(v["ok"] for v in res.values()) if res else True, "items": res})
    return J({"ok": False, "error": "bad_action"}, 400)


# ---------------- api: scheduled daily messages (s["sched"], same shape as the bot's «پیام روزانه») ----------------
SCHED_MAX = 5


async def api_sched(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if "settings" not in rights and role not in ("developer", "owner", "assistant"):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    s = g["s"]
    lst = [x for x in (s.get("sched") or []) if isinstance(x, dict)]
    if act == "add":
        mt = re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})\s*", str(d.get("time") or ""))
        if not mt:
            return J({"ok": False, "error": "bad_time"}, 400)
        h_, m_ = int(mt.group(1)) % 24, int(mt.group(2)) % 60
        text = re.sub(r"<(?!/?(b|i|u)>)[^>]*>", "", str(d.get("text") or "")).strip()[:1000]
        if not text:
            return J({"ok": False, "error": "no_text"}, 400)
        if len(lst) >= SCHED_MAX:
            return J({"ok": False, "error": "full"}, 400)
        lst.append({"h": h_, "m": m_, "t": text, "last": ""})
        P._apply(cid, u["id"], "پیام روزانه %02d:%02d افزوده شد" % (h_, m_), lambda s_: s_.__setitem__("sched", lst))
    elif act == "del":
        try:
            i = int(d.get("i"))
        except Exception:
            raise web.HTTPBadRequest()
        if not (0 <= i < len(lst)):
            return J({"ok": False, "error": "gone"}, 400)
        x = lst.pop(i)
        P._apply(cid, u["id"], "پیام روزانه %02d:%02d پاک شد" % (int(x.get("h", 0)), int(x.get("m", 0))), lambda s_: s_.__setitem__("sched", lst))
    else:
        return J({"ok": False, "error": "bad_action"}, 400)
    return J({"ok": True, "rows": [{"i": i, "h": int(x.get("h", 0)), "m": int(x.get("m", 0)), "t": re.sub(r"<[^>]+>", "", str(x.get("t", "")))[:300]} for i, x in enumerate(lst)]})


# ---------------- api: welcome tools ----------------
WELCOME_PHOTO_KEYS = ("welcome_photo", "welcome_pic", "w_photo", "welcome_img", "welcome_media")


def _welcome_photo_key(s):
    for k in WELCOME_PHOTO_KEYS:
        v = s.get(k)
        if isinstance(v, str) and len(v) > 10:
            return k
        if isinstance(v, dict) and v.get("file_id"):
            return k
    return ""


async def api_welcome(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    boss = role in ("developer", "owner", "assistant")
    if "settings" not in rights and not boss:
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    s = g["s"]
    if act == "test":
        try:
            cm = await P._member(bot, cid, u["id"])
            from aiogram.types import User
            tu = cm.user if cm is not None and cm.user else User(id=u["id"], is_bot=False, first_name=u.get("first_name") or "عضو")
            await P.APP["welcome"](bot, g, tu, force=True)
            return J({"ok": True})
        except Exception as e:
            return J({"ok": False, "error": str(e)[:100]}, 400)
    if act == "photo_off":
        k = _welcome_photo_key(s)
        if not k:
            return J({"ok": False, "error": "no_photo"}, 400)
        P._apply(cid, u["id"], "عکس خوش‌آمد برداشته شد", lambda s_: s_.pop(k, None))
        return J({"ok": True})
    if act == "default":
        P._apply(cid, u["id"], "متن خوش‌آمد: پیش‌فرض", lambda s_: s_.pop("welcome_text", None))
        return J({"ok": True})
    return J({"ok": False, "error": "bad_action"}, 400)


# ---------------- health checklist ----------------
async def _health(cid, g, s, role):
    bot = _bot()
    items = []

    def add(key, ok, label, hint="", fix=""):
        items.append({"k": key, "ok": bool(ok), "label": label, "hint": hint, "fix": fix})
    me = None
    try:
        me = await P._me(bot, cid)
    except Exception:
        pass
    if me is None or getattr(me, "status", "") != "administrator":
        add("admin", False, "واخان ادمین نیست", "هیچ محافظتی کار نمی‌کند؛ در تلگرام ربات را ادمین کن")
    else:
        miss = []
        for attr, fa in (("can_delete_messages", "حذف پیام"), ("can_restrict_members", "بن و سکوت"), ("can_invite_users", "دعوت با لینک"),
                         ("can_pin_messages", "سنجاق"), ("can_promote_members", "افزودن ادمین")):
            if not getattr(me, attr, False):
                miss.append(fa)
        add("rights", not miss, "حق‌های ربات کامل است" if not miss else "ربات حق «%s» ندارد" % "» و «".join(miss), "" if not miss else "در تلگرام: ادمین‌ها ← واخان ← حق‌ها")
    try:
        mp = await P.admin_map(bot, cid)
        manual = [a for a in mp.values() if a.status == "administrator" and not a.user.is_bot and not getattr(a, "can_be_edited", False)]
    except Exception:
        manual = []
    add("manual", not manual, "همهٔ ادمین‌ها امن‌اند" if not manual else "%d ادمین دستی" % len(manual), "" if not manual else "ربات نمی‌تواند هنگام خیانت عزلشان کند؛ از تلگرام ادمینی‌شان را بردار تا «ادمین امن کن» بیاید", "" if not manual else "admins")
    sub = W["sub_of"](g)
    days_ = int(sub.get("days") or 0)
    add("sub", bool(sub.get("active")) and days_ > 3, "اشتراک فعال · %d روز" % days_ if sub.get("active") else "اشتراک تمام شده", "" if days_ > 3 else "زودتر تمدید کن تا محافظت قطع نشود", "" if days_ > 3 else "sub")
    add("porn", bool(s.get("porn", 1)), "ضد پورن روشن" if s.get("porn", 1) else "ضد پورن خاموش است", "", "" if s.get("porn", 1) else "porn")
    add("abm", bool(s.get("abm", 1)), "ضد خیانت روشن" if s.get("abm", 1) else "ضد خیانت خاموش است", "", "" if s.get("abm", 1) else "admins")
    add("log", bool(s.get("log_chat")), "کانال لاگ وصل است" if s.get("log_chat") else "کانال لاگ وصل نیست", "" if s.get("log_chat") else "کارهای ربات و مدیران جایی ثبت نمی‌شود", "" if s.get("log_chat") else "report")
    try:
        import wbetray
        bk = wbetray._last_backup(cid)
        age = (time.time() - int(bk["ts"])) / 3600 if bk else None
    except Exception:
        age = None
    add("backup", age is not None and age < 48, "پشتیبان گروپ تازه است" if age is not None and age < 48 else ("پشتیبان گروپ نیست" if age is None else "پشتیبان کهنه است"), "" if age is not None and age < 48 else "نام، عکس، ادمین‌ها و سنجاق را نگه می‌دارد", "" if age is not None and age < 48 else "backup")
    jm = int(s.get("join_mode", 0) or 0)
    add("join", bool(jm) or bool(s.get("captcha", 1)), "ورود کنترل می‌شود" if (jm or s.get("captcha", 1)) else "ورود بدون کپچا و بدون تأیید", "", "" if (jm or s.get("captcha", 1)) else "join")
    bad = sum(1 for it in items if not it["ok"])
    return {"items": items, "bad": bad}


# ---------------- staff panel (developer + assistants) ----------------
_STARTED = time.time()
_BCAST = {"task": None, "state": None}


async def _staff_user(req):
    u = await _user(req)
    if not await _is_staff(u["id"]):
        raise web.HTTPForbidden()
    return u


def _is_dev(uid):
    return uid == P.APP.get("OWNER")


def _orders_ok():
    try:
        with B.db() as c:
            c.execute("select oid, uid, cid, plan, days, cur, amount, method, status, ts, porn, months, promo from orders limit 1")
        return True
    except Exception:
        return False


def _revenue():
    """sums of finished orders per currency (the bot's own orders table); None when the table is missing"""
    if not _orders_ok():
        return None
    now = int(time.time())
    out = {"table": "orders"}
    try:
        with B.db() as c:
            for key, since in (("today", now - 86400), ("d7", now - 7 * 86400), ("d30", now - 30 * 86400)):
                rows = c.execute("select cur, coalesce(sum(amount),0), count(*) from orders where status='done' and ts>=? group by cur", (since,)).fetchall()
                out[key] = {"n": sum(int(r[2] or 0) for r in rows), "by": {str(r[0] or "?"): round(float(r[1] or 0), 2) for r in rows}}
            out["pending"] = c.execute("select count(*) from orders where status='review'").fetchone()[0]
    except Exception as e:
        _log("revenue: %s" % e)
        return None
    return out


def _all_groups(gone=False):
    """the groups the bot is in; gone=True: also the ones it left (names in the history)"""
    with B.db() as c:
        try:
            rows = c.execute("select chat_id, title, paid_until, lang from groups order by paid_until desc").fetchall()
        except Exception:
            rows = c.execute("select chat_id, title, paid_until from groups order by paid_until desc").fetchall()
    return rows if gone else [r for r in rows if covered(r["chat_id"])]


def _black_counts():
    out = {"gban": 0, "tabchi": 0}
    with B.db() as c:
        try:
            out["gban"] = c.execute("select count(*) from gban").fetchone()[0]
        except Exception:
            pass
        try:
            out["tabchi"] = c.execute("select count(*) from wk_tb_black where until>?", (int(time.time()),)).fetchone()[0]
        except Exception:
            pass
    return out


async def api_staff_overview(req):
    u = await _staff_user(req)
    now = int(time.time())
    rows = _all_groups()
    await _cover([r["chat_id"] for r in rows], 3)
    rows = [r for r in rows if covered(r["chat_id"])]
    tot = len(rows)
    active = sum(1 for r in rows if (r["paid_until"] or 0) > now)
    exp7 = sum(1 for r in rows if now < (r["paid_until"] or 0) <= now + 7 * 86400)
    expired = tot - active
    today0 = int((now + 16200) // 86400 * 86400 - 16200)
    cnt = {"removed": 0, "tabchi": 0, "abm": 0, "panel": 0}
    with B.db() as c:
        for r in c.execute("select kind, count(*) n from logs where ts>=? group by kind", (today0,)):
            k = r["kind"] or ""
            if _is_removed(k):
                cnt["removed"] += r["n"]
            elif k.startswith("tabchi"):
                cnt["tabchi"] += r["n"]
            elif k.startswith("abm"):
                cnt["abm"] += r["n"]
            elif k == "panel":
                cnt["panel"] += r["n"]
        try:
            new7 = c.execute("select count(*) from groups where rowid in (select rowid from groups) and chat_id in (select distinct chat_id from logs where ts>=?) and chat_id not in (select distinct chat_id from logs where ts<?)", (now - 7 * 86400, now - 7 * 86400)).fetchone()[0]
        except Exception:
            new7 = 0
        msgs_today = 0
        try:
            day = time.strftime("%Y-%m-%d", time.gmtime(now + 16200))
            msgs_today = c.execute("select coalesce(sum(msgs),0) from daily where day=?", (day,)).fetchone()[0]
        except Exception:
            pass
    queue = 0
    for r in rows:
        if (r["paid_until"] or 0) > now:
            try:
                queue += _queue_n(r["chat_id"])
            except Exception:
                pass
    rev = _revenue()
    return J({"groups": {"total": tot, "active": active, "exp7": exp7, "expired": expired, "new7": new7}, "today": cnt, "msgs_today": msgs_today,
              "queue": queue, "revenue": rev, "pending_orders": (rev or {}).get("pending", 0), "assistants": len(_assistants()), "black": _black_counts(),
              "is_dev": _is_dev(u["id"]), "uptime_h": round((now - _STARTED) / 3600, 1)})


async def api_staff_groups(req):
    u = await _staff_user(req)
    now = int(time.time())
    q = (req.query.get("q") or "").strip().lower()
    flt = req.query.get("f") or "all"
    await _cover([r["chat_id"] for r in _all_groups()], 3)
    rows = _all_groups()
    out = []
    day = time.strftime("%Y-%m-%d", time.gmtime(now + 16200))
    with B.db() as c:
        try:
            today_msgs = {r[0]: r[1] for r in c.execute("select chat_id, msgs from daily where day=?", (day,))}
        except Exception:
            today_msgs = {}
        try:
            last_seen = {r[0]: r[1] for r in c.execute("select chat_id, max(ts) from logs group by chat_id")}
        except Exception:
            last_seen = {}
    for r in rows:
        cid = r["chat_id"]
        pu = int(r["paid_until"] or 0)
        days_ = int((pu - now + 86399) // 86400) if pu > now else 0
        status = "active" if pu > now + 7 * 86400 else "exp7" if pu > now else "expired"
        if flt != "all" and flt != status and not (flt == "live" and pu > now):
            continue
        title = r["title"] or str(cid)
        if q and q not in title.lower() and q not in str(cid):
            continue
        try:
            lang = r["lang"]
        except Exception:
            lang = "fa"
        out.append({"id": cid, "photo": _photo_url(cid) or "", "title": title, "days": days_, "status": status, "lang": lang or "fa", "msgs_today": int(today_msgs.get(cid, 0) or 0),
                    "last": _when(cid, int(last_seen[cid]), now)[1] if last_seen.get(cid) else ""})
        if len(out) >= 200:
            break
    return J({"groups": out, "is_dev": _is_dev(u["id"])})


async def api_staff_group_act(req):
    u = await _staff_user(req)
    if not _is_dev(u["id"]):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        cid = int(d.get("cid"))
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    g = B.group(cid)
    now = int(time.time())
    if act == "credit":
        try:
            days_ = int(d.get("days", 30))
        except Exception:
            raise web.HTTPBadRequest()
        if days_ not in (-30, -7, 1, 3, 7, 30, 90, 365):
            return J({"ok": False, "error": "bad_value"}, 400)
        res = await _credit(u["id"], cid, days_, porn=bool(d.get("porn", True)))
        if not res.get("ok"):
            return J(res, 400)
        g = B.group(cid)
        return J({"ok": True, "paid_until": int(g.get("paid_until") or 0), "days": max(0, int((int(g.get("paid_until") or 0) - now + 86399) // 86400)), "note": res.get("note", "")})
    if act == "leave":
        ok, res = await P.api(bot, "leaveChat", chat_id=cid)
        B.logit(cid, u["id"], "panel", "ربات از گروپ خارج شد (ستاد)")
        return J({"ok": bool(ok), "error": None if ok else str(res)[:80]})
    if act == "note":
        txt = re.sub(r"[<>&]", "", str(d.get("text") or ""))[:300]
        P._apply(cid, u["id"], "یادداشت ستاد", lambda s_: s_.__setitem__("staff_note", txt) if txt else s_.pop("staff_note", None))
        return J({"ok": True})
    return J({"ok": False, "error": "bad_action"}, 400)


async def _credit(actor, cid, days_, porn=True, source="miniapp"):
    """credit days through the bot's own staff module (operation log + notifications); falls back to a plain update if it is missing"""
    import uuid
    op = "mini:%s" % uuid.uuid4().hex[:12]
    bot = _bot()
    try:
        import wstaff
        if callable(getattr(wstaff, "credit_change", None)):
            res = wstaff.credit_change(actor, cid, days_, op, porn=porn, mode="days", source=source)
            if asyncio.iscoroutine(res):
                res = await res
            note = ""
            try:
                if callable(getattr(wstaff, "notification", None)):
                    note = P._plain_text(re.sub(r"<[^>]+>", "", str(wstaff.notification(res) or "")))[:200]
            except Exception:
                pass
            try:
                if callable(getattr(wstaff, "notify_operation", None)):
                    r2 = wstaff.notify_operation(op, bot=bot)
                    if asyncio.iscoroutine(r2):
                        await r2
            except Exception as e:
                _log("credit notify: %s" % e)
            B.logit(cid, actor, "panel", "کریدیت %+d روز (ستاد)" % days_)
            ok = True
            if isinstance(res, dict) and res.get("error"):
                ok = False
            return {"ok": ok, "note": note, "op": op, "result": res if isinstance(res, dict) else None}
    except Exception as e:
        _log("credit via wstaff: %s" % e)
        return {"ok": False, "error": str(e)[:120]}
    # fallback: no staff module
    now = int(time.time())
    g = B.group(cid)
    base = max(now, int(g.get("paid_until") or 0))
    new = base + days_ * 86400 if days_ > 0 else max(now - 1, int(g.get("paid_until") or 0) + days_ * 86400)
    g["paid_until"] = new
    if porn and days_ > 0:
        g["porn_until"] = max(now, int(g.get("porn_until") or 0)) + days_ * 86400
    try:
        B.save(g)
    except Exception as e:
        _log("credit save: %s" % e)
    B.logit(cid, actor, "panel", "کریدیت %+d روز (ستاد)" % days_)
    return {"ok": True, "note": "", "op": op}


# --- payments (the bot's orders table) ---
PLAN_FA = {"m1": "1 ماهه", "m1p": "1 ماهه + پورن", "m12": "12 ماهه", "m12p": "12 ماهه + پورن", "m24": "24 ماهه", "m24p": "24 ماهه + پورن", "m3": "3 ماهه", "m3p": "3 ماهه + پورن", "m6": "6 ماهه", "m6p": "6 ماهه + پورن"}
METHOD_FA = {"afn": "افغانی", "card": "کارت", "stars": "استارز", "usdt": "USDT", "irt": "تومان"}


async def api_staff_orders(req):
    u = await _staff_user(req)
    if not _orders_ok():
        return J({"orders": [], "available": False})
    flt = req.query.get("f") or "new"
    now = int(time.time())
    titles = {r["chat_id"]: (r["title"] or str(r["chat_id"])) for r in _all_groups(True)}
    import wlog
    with B.db() as c:
        if flt == "new":
            rows = c.execute("select oid, uid, cid, plan, days, cur, amount, method, status, ts, porn, months, promo from orders where status='review' or (status='new' and method not like 'stars%' and ts>=?) order by status='review' desc, ts desc limit 60", (now - 3 * 86400,)).fetchall()
        elif flt == "done":
            rows = c.execute("select oid, uid, cid, plan, days, cur, amount, method, status, ts, porn, months, promo from orders where status='done' order by ts desc limit 60").fetchall()
        else:
            rows = c.execute("select oid, uid, cid, plan, days, cur, amount, method, status, ts, porn, months, promo from orders order by ts desc limit 60").fetchall()
    out = []
    for r in rows:
        hm, day, _iso = _when(r["cid"] or 0, int(r["ts"] or now), now) if r["cid"] in titles else (time.strftime("%H:%M", time.gmtime(int(r["ts"] or now) + 16200)), time.strftime("%Y-%m-%d", time.gmtime(int(r["ts"] or now) + 16200)), "")
        out.append({"oid": str(r["oid"]), "uid": r["uid"], "buyer": wlog._name(r["cid"] or 0, r["uid"]) if r["uid"] else "", "cid": r["cid"], "group": titles.get(r["cid"], str(r["cid"]))[:28],
                    "plan": PLAN_FA.get(r["plan"] or "", r["plan"] or ""), "days": int(r["days"] or 0), "cur": r["cur"] or "", "amount": r["amount"], "method": METHOD_FA.get((r["method"] or "").lower().split(":")[0], (r["method"] or "").split(":")[0]),
                    "manual": not (r["method"] or "").lower().startswith("stars"), "status": r["status"], "t": hm, "day": day, "porn": bool(r["porn"]), "promo": r["promo"] or "", "age_h": int((now - int(r["ts"] or now)) / 3600)})
    return J({"orders": out, "available": True, "is_dev": _is_dev(u["id"])})


async def api_staff_order_act(req):
    u = await _staff_user(req)
    if not _is_dev(u["id"]):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        oid = str(d.get("oid"))
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    with B.db() as c:
        r = c.execute("select oid, uid, cid, plan, days, cur, amount, method, status, ts, porn from orders where oid=?", (oid,)).fetchone()
    if not r:
        return J({"ok": False, "error": "gone"}, 400)
    if act in ("approve", "reject") and (r["status"] not in ("new", "review") or (r["method"] or "").lower().startswith("stars")):
        return J({"ok": False, "error": "done"}, 400)                 # Stars are booked by Telegram's own payment message only
    if act == "approve":                                              # the same way as the button under the receipt in the bot's chat
        got = B.fulfill(oid)                                          # books the days and closes the order in one step: a second tap finds it closed
        if not got:
            return J({"ok": False, "error": "done"}, 400)
        try:
            import wstaff
            wstaff.mark_approved(int(r["cid"]), u["id"], "payment approved in the mini app")
        except Exception as e:
            _log("mark_approved: %s" % e)
        _spawn(("paid", oid), B.after_paid(_bot(), *got))             # tells the buyer and the group
        B.logit(int(r["cid"]), u["id"], "panel", "پرداخت %s تأیید شد: %d روز" % (oid, int(r["days"] or 0)))
        return J({"ok": True})
    if act == "reject":
        with B.db() as c:
            c.execute("update orders set status='canceled' where oid=? and status in ('new','review')", (oid,))
        B.logit(int(r["cid"]), u["id"], "panel", "پرداخت %s رد شد" % oid)
        try:
            txt = getattr(B, "REJ", {}).get(B.ulang(int(r["uid"])) or "fa")
            if txt:
                await _bot().send_message(int(r["uid"]), txt.format(o=oid, w=getattr(B, "OWNER_USER", "") or "admin"))
        except Exception:
            pass
        return J({"ok": True})
    return J({"ok": False, "error": "bad_action"}, 400)


# --- assistants ---
def _assistants():
    try:
        import wstaff
        f = getattr(wstaff, "assistants", None)
        rows = f() if callable(f) else []
    except Exception as e:
        _log("assistants: %s" % e)
        return []
    out = []
    for a in rows or []:
        if isinstance(a, dict):
            uid = a.get("uid") or a.get("id") or a.get("user_id")
            out.append({"uid": uid, "name": (a.get("name") or "")[:30], "username": a.get("username") or ""})
        elif isinstance(a, (list, tuple)) and a:
            out.append({"uid": a[0], "name": (str(a[2]) if len(a) > 2 and a[2] else "")[:30], "username": str(a[1]) if len(a) > 1 and a[1] else ""})
        else:
            try:
                out.append({"uid": int(a), "name": "", "username": ""})
            except Exception:
                pass
    return out


async def api_staff_assist(req):
    u = await _staff_user(req)
    if req.method == "GET":
        return J({"assistants": _assistants(), "is_dev": _is_dev(u["id"]), "owner": P.APP.get("OWNER")})
    if not _is_dev(u["id"]):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action"))
    except Exception:
        raise web.HTTPBadRequest()
    import wstaff
    if act == "add":
        ref = str(d.get("ref") or "").strip()
        uid, username, name = 0, "", ""
        if re.fullmatch(r"\d{5,15}", ref):
            uid = int(ref)
        else:
            try:
                f = getattr(wstaff, "resolve_person", None)
                pr = await f(ref) if callable(f) else None
                if isinstance(pr, dict):
                    uid = int(pr.get("uid") or pr.get("id") or pr.get("user_id") or 0); username = pr.get("username") or ""; name = pr.get("name") or pr.get("first_name") or ""
                elif isinstance(pr, (list, tuple)) and pr:
                    uid = int(pr[0] or 0); username = str(pr[1]) if len(pr) > 1 and pr[1] else ""; name = str(pr[2]) if len(pr) > 2 and pr[2] else ""
                elif pr:
                    uid = int(pr)
            except Exception as e:
                _log("resolve_person: %s" % e)
        if not uid:
            with B.db() as c:
                r = c.execute("select user_id, name, username from wk_seen where username=? collate nocase order by ts desc limit 1", (ref.lstrip("@"),)).fetchone()
            if r:
                uid, name, username = int(r[0]), r[1] or "", r[2] or ""
        if not uid:
            return J({"ok": False, "error": "not_found"}, 400)
        if not name or not username:
            try:
                ok, res = await P.api(_bot(), "getChat", chat_id=uid)
                if ok and isinstance(res, dict):
                    name = name or ((res.get("first_name") or "") + " " + (res.get("last_name") or "")).strip()
                    username = username or (res.get("username") or "")
            except Exception:
                pass
        x = wstaff.set_assistant(u["id"], uid, username=username, name=name, remove=False)
        if asyncio.iscoroutine(x):
            x = await x
        B.logit(0, u["id"], "panel", "دستیار افزوده شد: %d" % uid)
        return J({"ok": True, "assistants": _assistants()})
    if act == "remove":
        try:
            uid = int(d.get("uid"))
        except Exception:
            raise web.HTTPBadRequest()
        x = wstaff.set_assistant(u["id"], uid, remove=True)
        if asyncio.iscoroutine(x):
            x = await x
        B.logit(0, u["id"], "panel", "دستیار برداشته شد: %d" % uid)
        return J({"ok": True, "assistants": _assistants()})
    return J({"ok": False, "error": "bad_action"}, 400)


# --- global blacklist (the bot's gban table) + tabchi blacklist (wtabchi) ---
def _gban_cache_touch(uid, add):
    """if bot.py keeps the list in memory as well, keep it in step"""
    for name in ("GBAN", "GBANNED", "GBANS", "_GBAN", "GBAN_SET", "gban_cache", "GB"):
        v = getattr(B, name, None)
        try:
            if isinstance(v, set):
                (v.add if add else v.discard)(uid)
            elif isinstance(v, dict) and isinstance(v.get("s"), set):      # bot.py: GBAN = {"t": last_load, "s": {ids}} refreshed every 120 s
                (v["s"].add if add else v["s"].discard)(uid)
                v["t"] = 0
            elif isinstance(v, dict):
                if add:
                    v[uid] = int(time.time())
                else:
                    v.pop(uid, None)
        except Exception:
            pass


def _gbanned(uid):
    try:
        return bool(P.APP["gbanned"](uid))
    except Exception:
        return False


async def api_staff_black(req):
    u = await _staff_user(req)
    kind = req.query.get("k") or "gban"
    q = (req.query.get("q") or "").strip()
    import wlog
    now = int(time.time())
    out = []
    with B.db() as c:
        try:
            if kind == "tabchi":
                rows = c.execute("select user_id, until, reason, ts from wk_tb_black where until>? order by ts desc limit 300", (now,)).fetchall()
                for r in rows:
                    out.append({"uid": r["user_id"], "name": wlog._name(0, r["user_id"]), "reason": (r["reason"] or "")[:120], "day": _when(0, int(r["ts"] or now), now)[1], "until_d": max(0, int((int(r["until"] or now) - now) // 86400))})
            else:
                rows = c.execute("select user_id, reason, ts, by from gban order by ts desc limit 300").fetchall()
                for r in rows:
                    out.append({"uid": r["user_id"], "name": wlog._name(0, r["user_id"]), "reason": (r["reason"] or "")[:120], "day": _when(0, int(r["ts"] or now), now)[1] if r["ts"] else "", "by": wlog._name(0, r["by"]) if r["by"] else ""})
        except Exception as e:
            _log("black list: %s" % e)
            return J({"rows": [], "available": False, "error": str(e)[:80]})
    if q:
        ql = q.lower().lstrip("@")
        out = [r for r in out if ql in str(r["uid"]) or ql in (r["name"] or "").lower()]
    return J({"rows": out[:80], "n": len(rows), "available": True, "is_dev": _is_dev(u["id"])})


async def api_staff_black_act(req):
    u = await _staff_user(req)
    if not _is_dev(u["id"]):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action"))
        kind = str(d.get("kind") or "gban")
        ref = str(d.get("ref") or d.get("uid") or "").strip()
    except Exception:
        raise web.HTTPBadRequest()
    uid = 0
    if re.fullmatch(r"\d{1,15}", ref):
        uid = int(ref)
    elif ref:
        with B.db() as c:
            r = c.execute("select user_id from wk_seen where username=? collate nocase order by ts desc limit 1", (ref.lstrip("@"),)).fetchone() if ref.startswith("@") else \
                c.execute("select user_id from wk_seen where name like ? order by ts desc limit 1", ("%" + ref + "%",)).fetchone()
            uid = int(r[0]) if r else 0
    if not uid:
        return J({"ok": False, "error": "not_found"}, 400)
    if uid == P.APP.get("OWNER") or await _is_staff(uid):
        return J({"ok": False, "error": "protected"}, 400)
    bot = _bot()
    now = int(time.time())
    if kind == "tabchi":
        if act == "remove":
            try:
                import wtabchi
                await wtabchi.free(bot, uid, 0, True)
            except Exception as e:
                with B.db() as c:
                    c.execute("delete from wk_tb_black where user_id=?", (uid,))
                _log("tabchi free: %s" % e)
            B.logit(0, u["id"], "panel", "تبچی آزاد شد: %d (ستاد)" % uid)
            return J({"ok": True})
        if act == "add":
            reason = re.sub(r"[<>&]", "", str(d.get("reason") or "ستاد"))[:200]
            try:
                import wtabchi
                wtabchi._put("wk_tb_black", "insert or replace into wk_tb_black values(?,?,?,?)", (uid, now + 30 * 86400, reason, now))
            except Exception as e:
                return J({"ok": False, "error": str(e)[:80]}, 400)
            B.logit(0, u["id"], "panel", "تبچی لیست سیاه: %d (ستاد)" % uid)
            return J({"ok": True})
        return J({"ok": False, "error": "bad_action"}, 400)
    # gban
    if act == "add":
        reason = re.sub(r"[<>&]", "", str(d.get("reason") or "ستاد"))[:200]
        try:
            with B.db() as c:
                c.execute("insert or replace into gban(user_id, reason, ts, by) values(?,?,?,?)", (uid, reason, now, u["id"]))
        except Exception as e:
            return J({"ok": False, "error": str(e)[:80]}, 400)
        _gban_cache_touch(uid, True)
        eff = _gbanned(uid)
        B.logit(0, u["id"], "panel", "لیست سیاه: %d (ستاد)" % uid)
        banned = 0
        if d.get("ban_now"):
            with B.db() as c:
                cids = [r[0] for r in c.execute("select distinct chat_id from wk_seen where user_id=?", (uid,)).fetchall()][:60]
            for cid in cids:
                try:
                    g = B.group(cid)
                    if int(g.get("paid_until") or 0) <= now:
                        continue
                    await bot.ban_chat_member(cid, uid)
                    B.logit(cid, uid, "gban", str(u["id"]))
                    banned += 1
                except Exception:
                    pass
                await asyncio.sleep(0.05)
        return J({"ok": True, "effective": eff, "banned": banned})
    if act == "remove":
        with B.db() as c:
            c.execute("delete from gban where user_id=?", (uid,))
        _gban_cache_touch(uid, False)
        B.logit(0, u["id"], "panel", "از لیست سیاه برداشته شد: %d (ستاد)" % uid)
        return J({"ok": True, "effective": not _gbanned(uid)})
    return J({"ok": False, "error": "bad_action"}, 400)


async def api_staff_feed(req):
    u = await _staff_user(req)
    now = int(time.time())
    try:
        before = int(req.query.get("before") or now + 1)
    except Exception:
        before = now + 1
    import wlog
    titles = {r["chat_id"]: (r["title"] or str(r["chat_id"])) for r in _all_groups(True)}
    with B.db() as c:
        rows = c.execute("select id, ts, chat_id, user_id, kind, detail from logs where ts<? order by ts desc limit 250", (before,)).fetchall()
    oldE = P.E
    P.E = lambda name, fb="": "\u27e8ic:%s\u27e9" % name
    out = []
    try:
        for r in rows:
            k = r["kind"] or ""
            if k == "panel" or k.startswith("cmd:set"):
                continue
            try:
                res = wlog.line(r["chat_id"], r["user_id"], k, r["detail"])
            except Exception:
                res = None
            if not res:
                continue
            c_, html_ = res
            ic, body = _plainify(html_)
            hm, day, _iso = _when(r["chat_id"], int(r["ts"]), now)
            out.append({"id": r["id"], "ts": int(r["ts"]), "t": hm, "day": day, "cat": c_, "ic": ic, "html": body, "cid": r["chat_id"], "group": titles.get(r["chat_id"], str(r["chat_id"]))[:24]})
            if len(out) >= 50:
                break
    finally:
        P.E = oldE
    return J({"items": out, "next": out[-1]["ts"] if len(out) >= 50 else 0})


async def api_staff_user(req):
    u = await _staff_user(req)
    q = (req.query.get("q") or "").strip()
    uid = 0
    if re.fullmatch(r"\d{5,15}", q):
        uid = int(q)
    else:
        with B.db() as c:
            r = None
            if q.startswith("@"):
                r = c.execute("select user_id from wk_seen where username=? collate nocase order by ts desc limit 1", (q[1:],)).fetchone()
            elif q:
                r = c.execute("select user_id from wk_seen where name like ? order by ts desc limit 1", ("%" + q + "%",)).fetchone()
            uid = int(r[0]) if r else 0
    if not uid:
        return J({"found": False})
    import wlog
    titles = {r["chat_id"]: (r["title"] or str(r["chat_id"])) for r in _all_groups(True)}
    now = int(time.time())
    with B.db() as c:
        seen = c.execute("select chat_id, ts, name, username from wk_seen where user_id=? order by ts desc limit 40", (uid,)).fetchall()
        try:
            shield = c.execute("select chat_id, kind, ts from wk_shield where user_id=? order by ts desc limit 20", (uid,)).fetchall()
        except Exception:
            shield = []
        acts = c.execute("select chat_id, kind, ts from logs where user_id=? and ts>=? order by ts desc limit 30", (uid, now - 30 * 86400)).fetchall()
    name = (seen[0]["name"] if seen else "") or str(uid)
    username = (seen[0]["username"] if seen else "") or ""
    gb = False
    try:
        gb = bool(P.APP["gbanned"](uid))
    except Exception:
        pass
    return J({"found": True, "uid": uid, "name": re.sub(r"[<>&]", "", name)[:30], "username": username, "gban": gb,
              "groups": [{"id": r["chat_id"], "title": titles.get(r["chat_id"], str(r["chat_id"]))[:24], "day": _when(r["chat_id"], int(r["ts"] or now), now)[1]} for r in seen if covered(r["chat_id"]) and r["chat_id"] in titles][:20],
              "shield": [{"group": titles.get(r["chat_id"], str(r["chat_id"]))[:24], "kind": r["kind"], "day": _when(r["chat_id"], int(r["ts"]), now)[1]} for r in shield],
              "acts": [{"group": titles.get(r["chat_id"], str(r["chat_id"]))[:24], "kind": r["kind"], "day": _when(r["chat_id"], int(r["ts"]), now)[1]} for r in acts if _viol_cat(r["kind"])][:20]})


async def api_staff_health(req):
    u = await _staff_user(req)
    now = int(time.time())
    info = {"uptime_h": round((now - _STARTED) / 3600, 1), "groups": len(_all_groups())}
    try:
        import os as _os
        dbp = None
        with B.db() as c:
            r = c.execute("pragma database_list").fetchone()
            dbp = r[2] if r else None
        info["db_mb"] = round(_os.path.getsize(dbp) / 1048576, 1) if dbp and _os.path.isfile(dbp) else None
    except Exception:
        info["db_mb"] = None
    try:
        import wai
        info["ai"] = bool(wai.ready())
    except Exception:
        info["ai"] = None
    with B.db() as c:
        info["actions_24h"] = c.execute("select count(*) from logs where ts>=?", (now - 86400,)).fetchone()[0]
        try:
            info["pending_joins"] = c.execute("select count(*) from wk_join where state in ('manual','open') and ts>=?", (now - 2 * 86400,)).fetchone()[0]
            info["open_reports"] = c.execute("select count(*) from wk_report where status='open'").fetchone()[0]
        except Exception:
            info["pending_joins"] = info["open_reports"] = None
        try:
            act_ids = [r["chat_id"] for r in _all_groups() if (r["paid_until"] or 0) > now]
            stale = 0
            for cid in act_ids:
                r = c.execute("select max(ts) from wk_gbackup where chat_id=?", (cid,)).fetchone()
                if not r or not r[0] or now - int(r[0]) > 48 * 3600:
                    stale += 1
            info["stale_backups"] = stale
        except Exception:
            info["stale_backups"] = None
        try:
            info["i18n_cache"] = c.execute("select count(*) from wk_i18n").fetchone()[0]
        except Exception:
            info["i18n_cache"] = None
    try:
        import resource
        info["rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    except Exception:
        info["rss_mb"] = None
    info["bcast"] = _BCAST["state"]
    return J(info)


# --- broadcast to group owners / groups ---
async def _bcast_run(by, seg, where, text):
    st = _BCAST["state"]
    bot = _bot()
    now = int(time.time())
    rows = _all_groups()
    targets = []
    for r in rows:
        pu = int(r["paid_until"] or 0)
        if seg == "active" and pu <= now:
            continue
        if seg == "expired" and pu > now:
            continue
        if seg == "exp7" and not (now < pu <= now + 7 * 86400):
            continue
        targets.append(r["chat_id"])
    st["total"] = len(targets)
    seen_owner = set()
    for cid in targets:
        if st.get("cancel"):
            break
        try:
            if where == "group":
                ok, res = await P.api(bot, "sendMessage", chat_id=cid, text=text, parse_mode="HTML")
            else:
                mp = await P.admin_map(bot, cid)
                owner = next((uid for uid, cm in mp.items() if cm.status == "creator"), None)
                if not owner or owner in seen_owner:
                    st["skipped"] += 1
                    continue
                seen_owner.add(owner)
                g = B.group(cid)
                ok, res = await P.api(bot, "sendMessage", chat_id=owner, text="%s <b>%s</b>\n\n%s" % (P.E("megaphone", "📣"), html.escape(g.get("title") or str(cid)), text), parse_mode="HTML")
            if ok:
                st["sent"] += 1
            else:
                st["failed"] += 1
        except Exception as e:
            st["failed"] += 1
            _log("bcast %s: %s" % (cid, e))
        st["done"] += 1
        await asyncio.sleep(0.12)
    st["finished"] = int(time.time())
    try:
        B.logit(0, by, "panel", "پیام همگانی %s/%s: %d فرستاده، %d ناموفق" % (seg, where, st["sent"], st["failed"]))
    except Exception:
        pass


async def api_staff_bcast(req):
    u = await _staff_user(req)
    if req.method == "GET":
        return J({"state": _BCAST["state"]})
    if not _is_dev(u["id"]):
        raise web.HTTPForbidden()
    try:
        d = await req.json()
        act = str(d.get("action", "start"))
    except Exception:
        raise web.HTTPBadRequest()
    if act == "cancel":
        if _BCAST["state"]:
            _BCAST["state"]["cancel"] = True
        return J({"ok": True})
    if act == "count":
        seg = str(d.get("seg", "active"))
        now = int(time.time())
        n = 0
        for r in _all_groups():
            pu = int(r["paid_until"] or 0)
            if seg == "all" or (seg == "active" and pu > now) or (seg == "expired" and pu <= now) or (seg == "exp7" and now < pu <= now + 7 * 86400):
                n += 1
        return J({"ok": True, "n": n})
    seg = str(d.get("seg", "active"))
    where = "group" if d.get("where") == "group" else "owner"
    text = re.sub(r"<(?!/?(b|i|u|s|code|a|br)\b)[^>]*>", "", str(d.get("text") or ""))[:3000].strip()
    if seg not in ("all", "active", "expired", "exp7") or not text:
        return J({"ok": False, "error": "bad_value"}, 400)
    t = _BCAST["task"]
    if t is not None and not t.done():
        return J({"ok": False, "error": "busy"}, 409)
    _BCAST["state"] = {"seg": seg, "where": where, "text": text[:80], "total": 0, "done": 0, "sent": 0, "failed": 0, "skipped": 0, "started": int(time.time()), "finished": 0, "cancel": False, "by": u["id"]}
    _BCAST["task"] = asyncio.get_running_loop().create_task(_bcast_run(u["id"], seg, where, text))
    return J({"ok": True})


# ---------------- api: set ----------------
TEXT_KEYS = {"welcome_text": 500, "words": 2000, "ad": 600}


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
    if not boss and (k.startswith("abm") or k.startswith("ab_") or k == "lock_info"):      # rev 39: what is done with a treacherous admin is for the owners alone
        return J({"ok": False, "error": "owner_only"}, 403)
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
    if spec is None or spec[1] in ("A", "S", "R", "M", "W", "K", "D"):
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
    def _put(s_):
        s_[k] = val
        if k in ("hv_gore", "hv_violence") and val != "off" and not int(s_.get("graphic_violence", 1) or 0):
            s_["graphic_violence"] = 1
    P._apply(cid, uid, "%s = %s" % (label, val if not isinstance(val, list) else len(val)), _put)
    return J({"ok": True, "v": ", ".join(val) if isinstance(val, list) else val})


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
        if not last:
            when = "پیش از فهرست"                        # known from the bot of before: nobody wrote down when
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
    return J({"admins": out, "can_grant": bool(P.can_grant(role)), "is_owner": boss, "me": uid, "arm": -(-max(0, int((g["s"].get("safe_until") or 0) - time.time())) // 60) * 60,
              "bot": {k: bool(me is not None and getattr(me, k, False)) for k, _fa in TG_RIGHTS},
              "tgr": [[k, await _t(fa, lang)] + ([1] if k in TG_OWNER_ONLY else []) for k, fa in TG_RIGHTS]})


# ---------------- api: admins (rights / senior / demote) ----------------
async def api_admin(req):
    u = await _user(req)
    g, cid = await _group(req, u)
    uid = u["id"]
    try:
        d = await req.json()
        target = int(d.get("uid") or 0)
    except Exception:
        raise web.HTTPBadRequest()
    bot = _bot()
    rights, role = await P.rights_of(bot, cid, uid)
    if not P.can_grant(role):
        raise web.HTTPForbidden()
    if str(d.get("action")) == "arm":                    # rev 39: «امن کردن ادمین‌ها» for an hour
        if role not in ("owner", "developer", "assistant"):
            return J({"ok": False, "error": "owner_only"}, 403)
        import wtrust
        bad = await wtrust.arm(bot, cid, uid, bool(d.get("value")))
        return J({"ok": False, "error": "bot_no_promote"}, 400) if bad else J({"ok": True, "arm": wtrust.armed(P.APP["group"](cid))})
    if not target:
        raise web.HTTPBadRequest()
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
_MENU_CHAT = {}            # chat_id -> last time the per-chat menu button was pointed at the new app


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
    """bot.py's /start sets a per-chat menu button to the old web app; a per-chat button beats the default one, so after a /start
    the «پنل» button must be pointed at the new mini app again (for that chat), a moment after bot.py's handler ran"""
    import wpanel as _P
    await asyncio.sleep(3)
    ok, res = await _P.api(bot, "setChatMenuButton", chat_id=chat_id, menu_button={"type": "web_app", "text": "پنل", "web_app": {"url": app_url()}})
    if not ok:
        _P._log("mini menu (chat %s): %s" % (chat_id, res))


def menu_for_chat(bot, chat_id):
    now = time.time()
    if bot is None or now - _MENU_CHAT.get(chat_id, 0) < 30:
        return
    _MENU_CHAT[chat_id] = now
    if len(_MENU_CHAT) > 5000:
        for k in list(_MENU_CHAT)[:1000]:
            _MENU_CHAT.pop(k, None)
    try:
        asyncio.get_running_loop().create_task(_menu_for_chat(bot, chat_id))
        _spawn(("st", chat_id), _start_seen(bot, chat_id))
    except Exception:
        pass


def ensure_menu(bot):
    if _S["menu"] or bot is None:
        return
    _S["menu"] = True
    try:
        asyncio.get_running_loop().create_task(set_menu(bot))
    except Exception:
        _S["menu"] = False


FONTS = {"Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf", "wk-r1.woff2", "wk-b1.woff2"}      # woff2: the same letters, about a third of the size


async def font(req):
    name = req.match_info["name"]
    if name not in FONTS:
        raise web.HTTPNotFound()
    path = os.path.join(os.path.dirname(HTML), "wkid_fonts", name)
    if not os.path.isfile(path):
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={"Cache-Control": "public, max-age=2592000", **({"Content-Type": "font/woff2"} if name.endswith("woff2") else {})})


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


GAMES_V = {}      # version of every games folder that is in place; the page only offers what is here


GAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkgames")
ART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkart")      # the pictures of the page itself (rev 34): beside the games, so an update of the games leaves them alone
GAMES_CT = {"html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json", "svg": "image/svg+xml", "webp": "image/webp",
            "png": "image/png", "jpg": "image/jpeg", "m4a": "audio/mp4", "mp3": "audio/mpeg", "woff2": "font/woff2"}


def _game_version(k):
    """what the file VERSION of a games folder says; "" = the folder is not there"""
    try:
        with open(os.path.join(ART_DIR if k == "art" else os.path.join(GAMES_DIR, k), "VERSION")) as f:
            return f.read().strip()[:16]
    except OSError:
        return ""


async def game_file(req):
    """/wk/gs/<folder>/<version>/<file>, for all games: the version is part of the address, so a phone keeps every file until it changes"""
    k = req.match_info["k"]
    root = ART_DIR if k == "art" else os.path.join(GAMES_DIR, k)
    p = os.path.normpath(os.path.join(root, req.match_info["p"]))
    ct = GAMES_CT.get(p.rsplit(".", 1)[-1])
    if not ct or not p.startswith(root + os.sep) or not os.path.isfile(p):
        raise web.HTTPNotFound()
    keep = req.match_info["v"] == GAMES_V.get(k)      # a page from before an update still asks with the old version: it gets the file, but not for a month
    return web.FileResponse(p, headers={"Content-Type": ct + ("; charset=utf-8" if ct.startswith(("text/", "application/")) else ""),
                                        "Cache-Control": "public, max-age=2592000, immutable" if keep else "no-store", "X-Content-Type-Options": "nosniff"})


def _games(app):
    """the games, each one for itself: a fault in one of them stops neither the panel nor the other one"""
    W.update(_mini_user=_user, _mini_pic=_user_pic, _mini_lang=_pref_lang, _mini_cov=covered)
    app.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", game_file)

    def fault(k, e):
        GAMES_V.pop(k, None)                          # the page goes the old way then
        _log("games: %s %s %s" % (k, type(e).__name__, str(e)[:120]))

    def apart(k, job):
        async def run(app):
            try:
                await job(app)
            except Exception as e:
                fault(k, e)
        return run
    jobs = (app.on_startup, app.on_shutdown, app.on_cleanup)      # aiohttp stops the whole web server when one of these fails
    for k in ("ludo", "mafia", "fisk", "chess", "quiz", "word", "voice"):
        n = [len(j) for j in jobs]
        try:
            importlib.import_module("w" + k).install(app, W)
            GAMES_V[k] = _game_version(k)
        except Exception as e:
            fault(k, e)
        for j, a in zip(jobs, n):
            for i in range(a, len(j)):
                j[i] = apart(k, j[i])
    GAMES_V["ui"] = _game_version("ui")
    GAMES_V["art"] = _game_version("art")      # the pictures of the page itself (rev 34)
    for k in [k for k, v in GAMES_V.items() if not v]:
        del GAMES_V[k]
    B.log.info("games ready: %s", " ".join("%s=%s" % x for x in sorted(GAMES_V.items())))


def install(app, wglobals):
    """called from web.py with its globals; the bot module is wglobals["B"]"""
    global B, P, HTML
    W.update(wglobals)
    B = W["B"]
    raw_sub = W.get("sub_of") if callable(W.get("sub_of")) else None
    _RAW_SUB[0] = raw_sub

    def _sub(g):
        """web.py gives {active, approved, until: unix seconds, left}; the page needs a readable date, the days and why it is off"""
        out = _sub_fallback(g)
        if raw_sub is not None:
            b = raw_sub(g) or {}
            out["active"] = bool(b.get("active"))
            out["days"] = int(b["left"]) if b.get("left") is not None else int(b.get("days", out["days"]) or 0)
            out["wait"] = b.get("approved") is False and out["days"] > 0
        return out
    W["sub_of"] = _sub
    import wpanel
    P = wpanel
    HTML = os.path.join(os.path.dirname(os.path.abspath(W.get("__file__", "web.py"))), "mini.html")
    app.middlewares.insert(0, _front)      # outermost: before wmanaged's login gate
    app.router.add_get("/wk/s", page)
    app.router.add_get("/wk/s/", page)
    app.router.add_get("/wk/font/{name}", font)
    app.router.add_get("/wk/gp/{cid}/{uid}/{sig}", group_photo)
    app.router.add_get("/wk/mp/{uid}/{sig}", user_pic)
    app.router.add_get("/wk/pm/{rid}/{uid}/{name}/{sig}", pc_image)
    try:
        _tables(); _cov_tables(); _pc_tables()
    except Exception as e:
        _log("tables: %s" % e)
    try:
        _REFRESH["house"] = asyncio.get_running_loop().create_task(_house_job())
    except RuntimeError:
        pass                                   # no loop yet (preflight)
    app.router.add_get("/wk/api/s/me", api_me)
    _games(app)
    app.router.add_post("/wk/api/s/lang", api_lang)
    app.router.add_get("/wk/api/s/profile", api_profile)
    app.router.add_get("/wk/api/s/profile/{cid}", api_profile_act)
    app.router.add_get("/wk/api/s/pc", api_pc_list)
    app.router.add_get("/wk/api/s/pc/{rid}", api_pc_get)
    app.router.add_post("/wk/api/s/pc/{rid}/send", api_pc_send)
    app.router.add_post("/wk/api/s/pc/{rid}/del", api_pc_del)
    app.router.add_post("/wk/api/s/pc/{rid}/away", api_pc_away)
    app.router.add_get("/wk/api/s/pc/{rid}/{act}", api_pc_do)
    app.router.add_post("/wk/api/s/pc/{rid}/{act}", api_pc_do)
    app.router.add_get("/wk/api/s/shop", api_shop)
    app.router.add_post("/wk/api/s/shop/{act}", api_shop_do)
    app.router.add_get("/wk/api/s/ui", api_ui)
    app.router.add_get("/wk/api/s/help", api_help)
    app.router.add_get("/wk/api/s/g/{cid}", api_group)
    app.router.add_post("/wk/api/s/g/{cid}/set", api_set)
    app.router.add_post("/wk/api/s/g/{cid}/admin", api_admin)
    app.router.add_get("/wk/api/s/g/{cid}/admins", api_admins)
    app.router.add_get("/wk/api/s/staff/people", api_staff_people)
    app.router.add_post("/wk/api/s/g/{cid}/free", api_free)
    app.router.add_post("/wk/api/s/g/{cid}/reply", api_reply)
    app.router.add_get("/wk/api/s/g/{cid}/timeline", api_timeline)
    app.router.add_get("/wk/api/s/g/{cid}/clean", api_clean)
    app.router.add_post("/wk/api/s/g/{cid}/clean", api_clean)
    app.router.add_post("/wk/api/s/g/{cid}/msgback", api_msgback)
    app.router.add_get("/wk/api/s/g/{cid}/queue", api_queue)
    app.router.add_post("/wk/api/s/g/{cid}/queue", api_queue_act)
    app.router.add_get("/wk/api/s/g/{cid}/member", api_member)
    app.router.add_get("/wk/api/s/g/{cid}/members", api_members)
    app.router.add_post("/wk/api/s/g/{cid}/member", api_member_act)
    app.router.add_get("/wk/api/s/g/{cid}/stats", api_stats)
    app.router.add_get("/wk/api/s/g/{cid}/backup", api_backup)
    app.router.add_post("/wk/api/s/g/{cid}/backup", api_backup_act)
    app.router.add_post("/wk/api/s/g/{cid}/welcome", api_welcome)
    app.router.add_post("/wk/api/s/g/{cid}/sched", api_sched)
    app.router.add_get("/wk/api/s/staff/overview", api_staff_overview)
    app.router.add_get("/wk/api/s/staff/groups", api_staff_groups)
    app.router.add_post("/wk/api/s/staff/group", api_staff_group_act)
    app.router.add_get("/wk/api/s/staff/feed", api_staff_feed)
    app.router.add_get("/wk/api/s/staff/user", api_staff_user)
    app.router.add_get("/wk/api/s/staff/health", api_staff_health)
    app.router.add_get("/wk/api/s/staff/bcast", api_staff_bcast)
    app.router.add_get("/wk/api/s/staff/black", api_staff_black)
    app.router.add_post("/wk/api/s/staff/black", api_staff_black_act)
    app.router.add_get("/wk/api/s/staff/orders", api_staff_orders)
    app.router.add_post("/wk/api/s/staff/order", api_staff_order_act)
    app.router.add_get("/wk/api/s/staff/assistants", api_staff_assist)
    app.router.add_post("/wk/api/s/staff/assistants", api_staff_assist)
    app.router.add_post("/wk/api/s/staff/bcast", api_staff_bcast)
    B.log.info("mini app rev %d at /wk/s", MINI_REV)
