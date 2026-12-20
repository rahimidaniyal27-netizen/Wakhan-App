"""«تنظیم لقب / حذف لقب» (wktags.py). Usage: patch_tags.py APP_DIR -> TAGS_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
A = '        if m.text and await _wtb_call(_wtb.admin(m, g), False):\n            return\n'
B = ('        if m.text and await _wtb_call(__import__("wktags").command(m, g, globals()), False):  # WK_TAGS_V1\n            return\n' + A)
s = open(P, encoding="utf-8").read()
if "WK_TAGS_V1" in s:
    print("TAGS_OK already"); raise SystemExit
if s.count(A) != 1:
    print("TAGS_FAIL anchor %d" % s.count(A)); raise SystemExit(1)
s = s.replace(A, B)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("TAGS_OK")
