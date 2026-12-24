"""Wire the anti-tabchi edited-message path into bot.guard_edit. Usage: patch_tabchi2.py BOT_PY -> TB2_OK / TB2_OK already / TB2_FAIL"""
import sys
p = sys.argv[1]
src = open(p, encoding="utf-8").read()
if "WK_TABCHI_V2" in src:
    print("TB2_OK already"); raise SystemExit
before = ('async def guard_edit(m: Message):\n    g = group(m.chat.id)\n'
          '    if not active(g) or not m.from_user or await is_admin(m.bot, m.chat.id, m.from_user.id):\n        return\n    _we.observe(m)\n')
after = before + '    if await _wtb_call(_wtb.on_edited(m, g), False):  # WK_TABCHI_V2: a harmless text edited into an ad\n        return\n'
n = src.count(before)
if n != 1 or "WK_TABCHI_V1" not in src or "async def _wtb_call(" not in src:
    print("TB2_FAIL anchor found %d times (tabchi v1 present: %s)" % (n, "WK_TABCHI_V1" in src)); raise SystemExit(1)
out = src.replace(before, after)
compile(out, p, "exec")
open(p + ".new", "w", encoding="utf-8").write(out)
import os
os.replace(p + ".new", p)
print("TB2_OK")
