"""WK_ABM_V2: the old «ضد خیانت» check in bot.py (abm_check: 5 kicks a minute -> demote + unban) is replaced by wbetray.py
(soft warning, 15-minute window, mutes, admin changes, title/photo, bot removal, undo buttons, daily backup).
Only the call site changes; the old function stays in the file. Usage: patch_abm2.py APP_DIR -> ABM2_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_ABM_V2" in s:
    print("ABM2_OK already"); raise SystemExit
A = ("    await _wtb_call(_wtb.on_member(u))\n"
     "    try:\n"
     "        await abm_check(u)\n"
     "    except Exception as e:\n"
     "        log.warning(\"abm: %s\", e)\n")
B = ("    await _wtb_call(_wtb.on_member(u))\n"
     "    try:\n"
     "        pass  # WK_ABM_V2: «ضد خیانت» now lives in wbetray.py (installed by wpanel); abm_check() below is no longer called\n"
     "    except Exception as e:\n"
     "        log.warning(\"abm: %s\", e)\n")
if s.count(A) != 1:
    print("ABM2_FAIL call site found %d times" % s.count(A)); raise SystemExit(1)
s = s.replace(A, B)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("ABM2_OK")
