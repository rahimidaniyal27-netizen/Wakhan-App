"""ID card v3: no copy buttons, caption without the quote box. Usage: patch_idcard3.py APP_DIR -> IDC3_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
E = [
    ('        kb = _KM(inline_keyboard=rows)\n', '        kb = None  # WK_IDCARD_V3: no buttons under the card\n'),
    ('        cap = "%s <b>%s</b>\\n<blockquote>%s</blockquote>" % (_ce("card", "🪪"), _h.escape(full), "\\n".join(_q))\n',
     '        cap = "%s <b>%s</b>\\n\\n%s" % (_ce("card", "🪪"), _h.escape(full), "\\n".join(_q))\n'),
]
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V3" in s:
    print("IDC3_OK already"); raise SystemExit
if "WK_IDCARD_V2" not in s:
    print("IDC3_FAIL card v2 is not installed"); raise SystemExit(1)
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("IDC3_FAIL before-text found %d times: %r" % (n, a[:50])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC3_OK")
