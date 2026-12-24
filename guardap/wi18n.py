"""wi18n — Wakhan Guard in three languages (panel rev 23). The panel modules are written in Dari; for a group whose language
is Pashto or English every outgoing text and button is translated at the boundary (wpanel.api, toasts, notices,
callback answers). Names, links, numbers, emoji, HTML tags, <code> and «command words» are protected as ⟦n⟧ tokens, so the
TEMPLATE of a message is what gets translated — once — and kept in wk_i18n. Translator: the AI used by «ترجمه» (wtrans),
Google as fallback. Anything that fails stays Dari rather than breaking."""
I18N_REV = 1
import asyncio
import hashlib
import json
import re
import time

APP = {}
P = None
_MEM = {}            # (h, lang) -> out
_PENDING = {}        # (h, lang) -> Task   (translation under way: this time the Dari goes out)
_FAIL = {}           # (h, lang) -> ts     (do not retry for an hour)
LANGS = ("ps", "en")
NAME = {"ps": "Pashto (as spoken in Afghanistan)", "en": "English"}
# protected spans, longest / most specific first
PROT = re.compile(r"(<tg-emoji[^>]*>.*?</tg-emoji>|<code>.*?</code>|<a\s[^>]*>.*?</a>|<[^>]+>|«[^»]{1,60}»|https?://\S+|t\.me/\S+|@\w+|#\w+|"
                  r"\d[\d:/.,٪%]*|[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F\u200d●•▼▲↩️⛔✅❌🛡]+)", re.S)
TOK = re.compile(r"⟦(\d+)⟧")
FA_LETTERS = re.compile(r"[\u0600-\u06FF]")
PS_LETTERS = re.compile(r"[ښځڅډړټږۍېګڼ]")          # already Pashto: not sent for translation


def _log(msg):
    try:
        APP["log"].warning("i18n: %s", msg)
    except Exception:
        pass


def _tables():
    with P._db() as c:
        c.executescript("create table if not exists wk_i18n(h text, lang text, src text, out text, ts integer, primary key(h, lang));")


def lang_of(cid):
    try:
        if cid is None or int(cid) >= 0:
            return "fa"
        lg = (APP["group"](int(cid)).get("lang") or "fa").lower()
        return lg if lg in LANGS else "fa"
    except Exception:
        return "fa"


def _template(text):
    """-> (template with ⟦n⟧ tokens, list of protected spans)"""
    spans = []

    def rep(m):
        spans.append(m.group(0))
        return "⟦%d⟧" % (len(spans) - 1)
    return PROT.sub(rep, text), spans


def _fill(tpl, spans):
    def rep(m):
        i = int(m.group(1))
        return spans[i] if i < len(spans) else ""
    out = TOK.sub(rep, tpl)
    out = re.sub(r"\[\[(\d+)\]\]", lambda m: spans[int(m.group(1))] if int(m.group(1)) < len(spans) else "", out)   # a translator that rewrote the brackets
    return out


def _h(tpl):
    return hashlib.sha1(tpl.strip().encode()).hexdigest()


def _get(h, lang):
    v = _MEM.get((h, lang))
    if v is not None:
        return v
    try:
        with P._db() as c:
            r = c.execute("select out from wk_i18n where h=? and lang=?", (h, lang)).fetchone()
        if r:
            _MEM[(h, lang)] = r["out"]
            if len(_MEM) > 20000:
                _MEM.clear()
            return r["out"]
    except Exception as e:
        _log("get: %s" % e)
    return None


def _put(h, lang, src, out):
    _MEM[(h, lang)] = out
    try:
        with P._db() as c:
            c.execute("insert or replace into wk_i18n(h, lang, src, out, ts) values(?,?,?,?,?)", (h, lang, src[:4000], out[:4000], int(time.time())))
    except Exception as e:
        _log("put: %s" % e)


def _ok(tpl, out):
    """the translation must keep every token exactly once and not be empty / unchanged Dari"""
    if not out or not out.strip():
        return False
    want = sorted(TOK.findall(tpl))
    got = sorted(TOK.findall(out))
    if want != got:
        return False
    if FA_LETTERS.search(tpl) and out.strip() == tpl.strip():
        return False
    return True


async def _translate_now(tpl, lang):
    import wtrans
    prose = tpl
    prompt_extra = " Keep every ⟦n⟧ token exactly where it belongs and keep the line breaks. The text is a Telegram bot's interface (buttons, panels); keep it short and natural."
    out = None
    try:
        import wai
        if wai.ready() and wtrans.AI_DAY.get("n", 0) < wtrans.AI_MAX:
            wtrans.AI_DAY["n"] = wtrans.AI_DAY.get("n", 0) + 1
            prompt = ("Translate the text between <t> tags from Dari into %s.%s Answer with the translation only.\n<t>%s</t>" % (NAME[lang], prompt_extra, prose))
            out, _b = await asyncio.wait_for(wai._call([{"text": prompt}], as_json=False, timeout=25, temp=0.1), 30)
            if out:
                out = re.sub(r"^\s*<t>|</t>\s*$", "", out).strip()
    except Exception as e:
        _log("ai: %s" % type(e).__name__)
        out = None
    if not _ok(tpl, out or ""):
        try:
            out = await wtrans._google(prose, lang)
        except Exception:
            out = None
    if not _ok(tpl, out or ""):
        return None
    return out


async def _bg(h, tpl, lang):
    try:
        out = await _translate_now(tpl, lang)
        if out:
            _put(h, lang, tpl, out)
        else:
            _FAIL[(h, lang)] = time.time()
    finally:
        _PENDING.pop((h, lang), None)


async def tr(text, lang, wait=True):
    """translated text (same HTML, same tokens) or the Dari text itself when nothing is ready yet"""
    if not text or lang not in LANGS or not FA_LETTERS.search(text) or (lang == "ps" and PS_LETTERS.search(text)):
        return text
    tpl, spans = _template(text)
    if not FA_LETTERS.search(tpl):
        return text
    h = _h(tpl)
    out = _get(h, lang)
    if out is None:
        if time.time() - _FAIL.get((h, lang), 0) < 3600:
            return text
        t = _PENDING.get((h, lang))
        if t is None:
            t = asyncio.get_running_loop().create_task(_bg(h, tpl, lang))
            _PENDING[(h, lang)] = t
        if wait:
            try:
                await asyncio.wait_for(asyncio.shield(t), 12)
            except Exception:
                pass
            out = _get(h, lang)
        if out is None:
            return text
    return _fill(out, spans)


async def tr_kb(kb, lang):
    if not kb or lang not in LANGS or not isinstance(kb, dict):
        return kb
    rows = kb.get("inline_keyboard")
    if not rows:
        return kb
    new = []
    for row in rows:
        nr = []
        for b in row:
            nb = dict(b)
            nb["text"] = await tr(b.get("text", ""), lang)
            nr.append(nb)
        new.append(nr)
    out = dict(kb)
    out["inline_keyboard"] = new
    return out


async def localize(method, params, lang):
    """translate the text parts of one Bot API call"""
    if lang not in LANGS:
        return params
    p = dict(params)
    for k in ("text", "caption"):
        if p.get(k):
            p[k] = await tr(p[k], lang)
    if p.get("reply_markup"):
        p["reply_markup"] = await tr_kb(p["reply_markup"], lang)
    return p


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _tables()
