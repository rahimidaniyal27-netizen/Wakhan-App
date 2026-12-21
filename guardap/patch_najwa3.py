"""Whisper v3 (inline). Turns the V2 hook into V3 and lets the bot receive inline queries.
Usage: patch_najwa3.py APP_DIR -> NAJWA3_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_NAJWA_V3" in s:
    print("NAJWA3_OK already"); raise SystemExit
V2 = "    try:  # WK_NAJWA_V2: whispers written and read inside the group (first, before every other filter)\n"
V3 = "    try:  # WK_NAJWA_V3: inline whispers with the people list (first, before every other filter)\n"
A = "    dp = Dispatcher()\n    dp.include_router(_mig_router)\n"
HOOK = V3 + "        import wnajwa as _wnj\n        _wnj.install(dp, globals())\n    except Exception as _e:\n        log.warning(\"najwa: %s\", _e)\n"
if s.count(V2) == 1:
    s = s.replace(V2, V3)
elif s.count(A) == 1:
    s = s.replace(A, A + HOOK)
else:
    print("NAJWA3_FAIL hook place not found"); raise SystemExit(1)
U_OLD = '"pre_checkout_query"])'
if s.count(U_OLD) != 1:
    print("NAJWA3_FAIL allowed_updates found %d times" % s.count(U_OLD)); raise SystemExit(1)
s = s.replace(U_OLD, '"pre_checkout_query", "inline_query"])')
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("NAJWA3_OK")
