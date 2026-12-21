"""wtrans — «ترجمه»: reply + «ترجمه» (auto: Dari -> English, anything else -> Dari) or «ترجمه پشتو».
The answer replies to the same message with six flag buttons that switch the language in place (only for the requester).
AI (Gemini, Afghan Dari wording) first, Google Translate when the AI budget is used up. Installed by wpanel (rev 6)."""
import asyncio
import hashlib
import html
import re
import time
from collections import OrderedDict
from urllib.parse import quote

P = None
APP = {}
CACHE = OrderedDict()      # (sha, lang) -> text
SRC = OrderedDict()        # bot message id -> source text (free-text translations without a reply)
RATE = {}
AI_DAY = {"day": "", "n": 0}
AI_MAX = 150               # AI translations a day; the rest goes to Google
MAXLEN = 2000

LANGS = [("fa", "🇦🇫", "دری"), ("ps", "🇦🇫", "پشتو"), ("en", "🇬🇧", "انگلیسی"), ("de", "🇩🇪", "آلمانی"), ("tr", "🇹🇷", "ترکی"), ("ar", "🇸🇦", "عربی")]
EXTRA = {"ru": "روسی", "fr": "فرانسوی", "ur": "اردو", "hi": "هندی", "zh": "چینی", "es": "اسپانیایی", "it": "ایتالیایی", "uz": "ازبکی", "tg": "تاجیکی"}
FA = dict((k, n) for k, _, n in LANGS)
FA.update(EXTRA)
WORD = {"دری": "fa", "فارسی": "fa", "پارسی": "fa", "پشتو": "ps", "انگلیسی": "en", "انگلیسی‌": "en", "اینگلیسی": "en", "english": "en", "en": "en",
        "آلمانی": "de", "المانی": "de", "ترکی": "tr", "عربی": "ar", "روسی": "ru", "فرانسوی": "fr", "اردو": "ur", "هندی": "hi", "چینی": "zh",
        "اسپانیایی": "es", "ایتالیایی": "it", "ازبکی": "uz", "تاجیکی": "tg"}
AI_NAME = {"fa": "Afghan Dari (Kabuli Dari as written in Afghanistan, not Iranian Persian; e.g. «گروپ» not «گروه», «موبایل», «تشکر»)",
           "ps": "Pashto (Afghan)", "en": "English", "de": "German", "tr": "Turkish", "ar": "Arabic", "ru": "Russian", "fr": "French", "ur": "Urdu",
           "hi": "Hindi", "zh": "Chinese (simplified)", "es": "Spanish", "it": "Italian", "uz": "Uzbek", "tg": "Tajik (Cyrillic)"}
G_CODE = {"fa": "fa", "ps": "ps", "zh": "zh-CN"}

TR_RX = re.compile(r"^[/!]?(ترجمه|ترجمه کن|translate|tr)(?:@\w+)?(?:\s+([\s\S]{1,2000}))?$", re.I)
PS_CH = re.compile("[ټډړږښګڼېۍځڅ]")
AR_SCRIPT = re.compile("[\u0600-\u06FF]")
LATIN = re.compile("[A-Za-z]")


def _h(x):
    return html.escape(str(x), quote=False)


def detect(text):
    t = text or ""
    ar = len(AR_SCRIPT.findall(t))
    la = len(LATIN.findall(t))
    if ar >= la and ar:
        return "ps" if len(PS_CH.findall(t)) >= 2 else "fa"
    return "en" if la else "?"


def auto_target(text):
    return "en" if detect(text) in ("fa", "ps") else "fa"


async def _ai(text, lang):
    d = time.strftime("%Y%m%d")
    if AI_DAY["day"] != d:
        AI_DAY.update(day=d, n=0)
    if AI_DAY["n"] >= AI_MAX:
        return None
    try:
        import wai
        if not wai.ready():
            return None
        AI_DAY["n"] += 1
        prompt = ("Translate the text between <t> tags into %s. Keep names, @usernames, links, numbers and emoji as they are. "
                  "Answer with the translation only, no notes, no quotes.\n<t>%s</t>" % (AI_NAME.get(lang, lang), text))
        out, blocked = await asyncio.wait_for(wai._call([{"text": prompt}], as_json=False, timeout=25, temp=0.2), 30)
        if out:
            out = re.sub(r"^\s*<t>|</t>\s*$", "", out).strip()
        return out or None
    except Exception as e:
        P._log("tr ai: %s" % type(e).__name__)
        return None


async def _google(text, lang):
    import aiohttp
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=%s&dt=t&q=%s" % (G_CODE.get(lang, lang), quote(text))
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
            async with s.get(url, headers={"User-Agent": "Mozilla/5.0"}) as r:
                d = await r.json(content_type=None)
        out = "".join(seg[0] for seg in d[0] if seg and seg[0])
        if lang == "fa":   # Afghan wording for the most common words
            for a, b in (("گروه", "گروپ"), ("ممنون", "تشکر"), ("موبایل", "موبایل")):
                out = out.replace(a, b)
        return out.strip() or None
    except Exception as e:
        P._log("tr google: %s" % type(e).__name__)
        return None


async def translate(text, lang):
    key = (hashlib.sha1(text.encode()).hexdigest(), lang)
    if key in CACHE:
        CACHE.move_to_end(key)
        return CACHE[key]
    out = await _ai(text, lang) or await _google(text, lang)
    if out:
        CACHE[key] = out
        while len(CACHE) > 2000:
            CACHE.popitem(last=False)
    return out


def kb(cur, src_mid, uid):
    btns = [P.B(("● " if k == cur else "") + "%s %s" % (fl, fa), "wp:T:%s:%d:%d" % (k, src_mid, uid), "success" if k == cur else None) for k, fl, fa in LANGS]
    return P.KB([btns[:3], btns[3:]])


def body(src_lang, lang, out):
    s = FA.get(src_lang, "") if src_lang in FA else ""
    route = ("%s به %s" % (s, FA.get(lang, lang))) if s else "به %s" % FA.get(lang, lang)
    return "%s <b>ترجمه</b> <i>%s</i>\n\n%s" % (P.E("lang", "🌐"), route, _h(out))


def _source(m):
    t = (getattr(m, "text", None) or getattr(m, "caption", None) or "").strip()
    return t[:MAXLEN]


async def handle_text(m, tx):
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    mt = TR_RX.match(tx)
    if not mt:
        return False
    arg = (mt.group(2) or "").strip()
    lang = None
    if arg:
        first = arg.split()[0]
        if first in WORD:
            lang, arg = WORD[first], arg[len(first):].strip()
    r = m.reply_to_message
    src = arg or (_source(r) if r is not None else "")
    if not src:
        if r is None and not arg and lang is None:
            await APP["_del"](bot, cid, m.message_id)
            await P.toast(bot, cid, uid, "%s روی پیامی ریپلای کن و «ترجمه» بزن، یا بنویس: «ترجمه متن»" % P.E("lang", "🌐"))
            return True
        await APP["_del"](bot, cid, m.message_id)
        await P.toast(bot, cid, uid, "%s این پیام متنی برای ترجمه ندارد." % P.E("lang", "🌐"))
        return True
    if arg and r is None and lang is None and len(arg.split()) > 40:
        return False
    now = time.time()
    if now - RATE.get((cid, uid), 0) < 5:
        await APP["_del"](bot, cid, m.message_id)
        return True
    RATE[(cid, uid)] = now
    if len(RATE) > 5000:
        RATE.clear()
    lang = lang or auto_target(src)
    await APP["_del"](bot, cid, m.message_id)
    out = await translate(src, lang)
    if not out:
        await P.toast(bot, cid, uid, "%s ترجمه همین حالا ممکن نشد؛ کمی بعد دوباره بزن." % P.E("alert", "⚠️"))
        return True
    src_mid = r.message_id if (r is not None and not arg) else 0
    params = dict(chat_id=cid, text=body(detect(src), lang, out), parse_mode="HTML", reply_markup=kb(lang, src_mid, uid),
                  link_preview_options={"is_disabled": True})
    if r is not None:
        params["reply_parameters"] = {"message_id": r.message_id, "allow_sending_without_reply": True}
    ok, res = await P.api(bot, "sendMessage", **params)
    if not ok and P._emoji_err(res):
        params["text"] = P._plain_text(params["text"])
        ok, res = await P.api(bot, "sendMessage", **params)
    if ok and isinstance(res, dict) and res.get("message_id") and not src_mid:
        SRC[res["message_id"]] = src
        while len(SRC) > 3000:
            SRC.popitem(last=False)
    APP["logit"](cid, uid, "translate", lang)
    return True


async def on_public_cb(q):
    parts = (q.data or "").split(":")
    try:
        lang, src_mid, owner = parts[2], int(parts[3]), int(parts[4])
    except Exception:
        return await q.answer()
    if q.from_user.id != owner:
        return await q.answer("هر کس می‌تواند خودش «ترجمه» بزند؛ این دکمه‌ها مال کسی است که ترجمه خواسته.", show_alert=True)
    msg = q.message
    if msg is None:
        return await q.answer()
    src = ""
    rt = getattr(msg, "reply_to_message", None)
    if src_mid and rt is not None and rt.message_id == src_mid:
        src = _source(rt)
    if not src:
        src = SRC.get(msg.message_id, "")
    if not src:
        return await q.answer("متن اصلی دیگر در دسترس نیست؛ دوباره «ترجمه» بزن.", show_alert=True)
    await q.answer()
    out = await translate(src, lang)
    if not out:
        return
    text = body(detect(src), lang, out)
    ok, res = await P.api(q.bot, "editMessageText", chat_id=msg.chat.id, message_id=msg.message_id, text=text, parse_mode="HTML",
                          reply_markup=kb(lang, src_mid, owner), link_preview_options={"is_disabled": True})
    if not ok and P._emoji_err(res):
        await P.api(q.bot, "editMessageText", chat_id=msg.chat.id, message_id=msg.message_id, text=P._plain_text(text), parse_mode="HTML",
                    reply_markup=P._plain_kb(kb(lang, src_mid, owner)), link_preview_options={"is_disabled": True})


def install(app, panel):
    global P
    P = panel
    APP.update(app)
