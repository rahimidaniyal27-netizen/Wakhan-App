"""Owner's rule (29 Dec 2026): buttons carry no emoji; premium emoji stay in message text only.
Usage: patch_btnicons.py STAGE_DIR  -> last line BTN_OK patched | BTN_OK already | BTN_SKIP <why> (nothing written)
Only wpanel.py is touched: the three lines of B() that put a pack icon on a button."""
import os, sys

p = os.path.join(sys.argv[1], "wpanel.py")
MARK = "# dragon1: buttons carry no emoji (owner's rule); pack icons stay in message text only"
OLD = ('    i = ICONS().get(icon) if icon else None\n'
       '    if i:\n'
       '        d["icon_custom_emoji_id"] = str(i)\n')
if not os.path.isfile(p):
    print("BTN_SKIP no wpanel.py"); raise SystemExit
s = open(p, encoding="utf-8").read()
if MARK in s:
    print("BTN_OK already"); raise SystemExit
if s.count(OLD) != 1:
    print("BTN_SKIP the button code is not the expected version (found %d times)" % s.count(OLD)); raise SystemExit
open(p, "w", encoding="utf-8").write(s.replace(OLD, "    " + MARK + "\n"))
print("BTN_OK patched")
