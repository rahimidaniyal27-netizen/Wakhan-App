"""WAKHAN Guard: a button «راهنمای دستورها» in the start message of the private chat.  python3 patch_help.py DIR -> HELPBTN_OK | HELPBTN_ALREADY | HELPBTN_SKIP (line not found: nothing written)"""
import os, sys
p = os.path.join(sys.argv[1], "wprivate_menu.py")
s = open(p, encoding="utf-8").read()
A = "[btn('👥 گروپ‌های من','m:my','primary'),"
B = "[btn('راهنمای دستورها','wp:Y:hs:0','primary')],"
if "wp:Y:hs:0" in s:
    print("HELPBTN_ALREADY"); sys.exit(0)
if s.count(A) != 1:
    print("HELPBTN_SKIP %d" % s.count(A)); sys.exit(0)
s = s.replace(A, B + "\n                  " + A)
try:
    compile(s, "wprivate_menu.py", "exec")
except SyntaxError:
    print("HELPBTN_SKIP syntax"); sys.exit(0)
open(p, "w", encoding="utf-8").write(s)
print("HELPBTN_OK")
