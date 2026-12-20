"""Whisper v2 inside the group (ephemeral messages). Usage: patch_najwa.py APP_DIR -> NAJWA_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
A = "    dp = Dispatcher()\n    dp.include_router(_mig_router)\n"
B = A + ("    try:  # WK_NAJWA_V2: whispers written and read inside the group (first, before every other filter)\n"
         "        import wnajwa as _wnj\n        _wnj.install(dp, globals())\n"
         "    except Exception as _e:\n        log.warning(\"najwa: %s\", _e)\n")
s = open(P, encoding="utf-8").read()
if "WK_NAJWA_V2" in s:
    print("NAJWA_OK already"); raise SystemExit
if s.count(A) != 1:
    print("NAJWA_FAIL before-text found %d times" % s.count(A)); raise SystemExit(1)
s = s.replace(A, B)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("NAJWA_OK")
