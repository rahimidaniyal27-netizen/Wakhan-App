"""WAKHAN Guard — dragon2: no emoji on any button (owner's rule, 29 Dec 2026). Premium emoji stay in message text.
The bot already passes every outgoing inline keyboard through one place (wvisual.py); that place now removes the
pack icon from each button and the decorative emoji at the start of its label.
  wkdragon2.py patch STAGE_DIR      patch STAGE_DIR/wvisual.py     -> BTN2_OK patched | BTN2_OK already | BTN2_FAIL <why>
  wkdragon2.py selftest STAGE_DIR   run the patched function with the bot's own aiogram  -> SELF_OK | SELF_FAIL <why>
  wkdragon2.py strip APP_DIR        write the list of label emoji into wbrand_map.json   -> STRIP_OK n=<count>
"""
import glob, hashlib, json, os, sys

MODE, DIR = sys.argv[1], sys.argv[2]
MARK = "# dragon2: buttons carry no emoji"
SHA16 = "4334c79a8e4150b4"          # the live wvisual.py this patch was written for
OLD = "                    if icon:button=button.model_copy(update={'text':label,'icon_custom_emoji_id':str(icon)})\n"
NEW = ("                    if icon:button=button.model_copy(update={'text':label})\n"
       "                    button=_wk_plain_button(button)   " + MARK + "\n")
TAIL = '''

''' + MARK + ''' (owner's rule): the pack icon is dropped and the decorative emoji at the start of a label is removed.
# A label that is nothing but an emoji keeps it. Message text is not touched.
_WK_STRIP = {"src": None, "list": []}


def _wk_strip():
    try:
        src = mapping()
        if _WK_STRIP["src"] is not src:
            names = set(src.get('button_strip') or []) | set(src.get('emoji') or {})
            _WK_STRIP["list"] = sorted((e for e in names if e), key=len, reverse=True)
            _WK_STRIP["src"] = src
    except Exception:
        pass
    return _WK_STRIP["list"]


def _wk_plain_button(button):
    try:
        from aiogram.types import InlineKeyboardButton
        fields = button.model_dump(exclude_none=True)
        had = fields.pop('icon_custom_emoji_id', None)
        text = fields.get('text') or ''
        new = text
        for emoji in _wk_strip():
            if text.startswith(emoji):
                rest = text[len(emoji):].lstrip(' \\ufe0f\\u200d\\u00a0')
                if rest:
                    new = rest
                break
        if not had and new == text:
            return button
        fields['text'] = new
        return InlineKeyboardButton.model_validate(fields)
    except Exception:
        return button
'''

if MODE == "patch":
    p = os.path.join(DIR, "wvisual.py")
    if not os.path.isfile(p):
        print("BTN2_FAIL no wvisual.py"); raise SystemExit
    raw = open(p, "rb").read()
    s = raw.decode("utf-8")
    if MARK in s:
        print("BTN2_OK already"); raise SystemExit
    if hashlib.sha256(raw).hexdigest()[:16] != SHA16:
        print("BTN2_FAIL wvisual.py is another version (%s)" % hashlib.sha256(raw).hexdigest()[:16]); raise SystemExit
    if s.count(OLD) != 1 or "def mapping(" not in s:
        print("BTN2_FAIL the expected line was found %d times" % s.count(OLD)); raise SystemExit
    open(p, "w", encoding="utf-8").write(s.replace(OLD, NEW).rstrip("\n") + "\n" + TAIL)
    print("BTN2_OK patched")
elif MODE == "selftest":
    sys.path.insert(0, DIR)
    os.chdir(DIR)
    try:
        import wvisual
        from aiogram.types import InlineKeyboardButton, WebAppInfo
        wvisual.mapping = lambda _m={'emoji': {'🛡': '1', '🛡️': '1', '✅': '2'}, 'button_strip': ['🎬', '🏠']}: _m
        f = wvisual._wk_plain_button
        def d(b): return f(b).model_dump(exclude_none=True)
        a = d(InlineKeyboardButton(text='🎬 ویدیو', callback_data='x', icon_custom_emoji_id='123', style='danger'))
        b = d(InlineKeyboardButton(text='🛡️ محافظ', url='https://t.me/x'))
        c = d(InlineKeyboardButton(text='🏠', callback_data='h', icon_custom_emoji_id='5'))
        e = d(InlineKeyboardButton(text='WakhanPanel', web_app=WebAppInfo(url='https://example.org/'), icon_custom_emoji_id='9'))
        g = InlineKeyboardButton(text='بازگشت', callback_data='b')
        ok = (a.get('text') == 'ویدیو' and 'icon_custom_emoji_id' not in a and a.get('callback_data') == 'x' and a.get('style') == 'danger'
              and b.get('text') == 'محافظ' and b.get('url') == 'https://t.me/x'
              and c.get('text') == '🏠' and 'icon_custom_emoji_id' not in c
              and e.get('text') == 'WakhanPanel' and 'icon_custom_emoji_id' not in e and (e.get('web_app') or {}).get('url') == 'https://example.org/'
              and f(g) is g)
        print("SELF_OK" if ok else "SELF_FAIL wrong result %s %s %s %s" % (a, b, c, e))
    except Exception as ex:
        print("SELF_FAIL %s: %s" % (type(ex).__name__, str(ex)[:120]))
elif MODE == "strip":
    path = os.path.join(DIR, "wbrand_map.json")
    cur = json.load(open(path, encoding="utf-8"))
    names = set(cur.get("emoji") or {}) | set(cur.get("button_strip") or [])
    for bk in sorted(glob.glob(os.path.join(DIR, "backup-dragon1-*", "wbrand_map.json")) + glob.glob(os.path.join(DIR, "backup-idcard3-*", "wbrand_map.json"))):
        try:
            names |= set(json.load(open(bk, encoding="utf-8")).get("emoji") or {})
        except Exception:
            pass
    for e in list(names):   # with and without the emoji variation selector
        names.add(e[:-1] if e.endswith("\ufe0f") else e + "\ufe0f")
    cur["button_strip"] = sorted(n for n in names if n)
    tmp = path + ".new"
    json.dump(cur, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    print("STRIP_OK n=%d" % len(cur["button_strip"]))
else:
    sys.exit(__doc__)
