"""WK_PANEL_V1: in-group help + settings panels, admin rights, five-state locks (wpanel.py).
Adds one hook to bot.py right after the najwa hook. Usage: patch_panel.py APP_DIR -> PANEL_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_PANEL_V1" in s:
    print("PANEL_OK already"); raise SystemExit
HOOK = ("    try:  # WK_PANEL_V1: in-group help, settings panels, admin rights, five-state locks\n"
        "        import wpanel as _wpn\n        _wpn.install(dp, globals())\n    except Exception as _e:\n        log.warning(\"panel: %s\", _e)\n")
A = '        log.warning("najwa: %s", _e)\n'
B = "    dp = Dispatcher()\n"
if s.count(A) == 1:
    s = s.replace(A, A + HOOK)
elif s.count(B) == 1:
    s = s.replace(B, B + HOOK)
else:
    print("PANEL_FAIL hook place not found"); raise SystemExit(1)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("PANEL_OK")
