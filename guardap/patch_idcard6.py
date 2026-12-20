"""ID card caption v6: Telegram iOS aligns a line by its LEFTMOST piece; the last line ended with a number,
so it went left. Add a final status line that always ends with Dari words. Needs V5. -> IDC6_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V6" in s:
    print("IDC6_OK already"); raise SystemExit
A = '''        _q.append("%s%s تعداد پیام: %s%s" % (_rl, _ce("chat", "💬"), "{:,}".format(data["msgs"]), _rl))
'''
B = A + '''        # WK_IDCARD_V6: last line must end with Dari words (iOS aligns a line by its leftmost piece)
        if black:
            _q.append("%s%s وضعیت: در لیست سیاه" % (_rl, _ce("ban", "⛔")))
        elif data.get("warns"):
            _q.append("%s%s وضعیت: %d از %d اخطار" % (_rl, _ce("warn", "⚠️"), data["warns"], data.get("warn_max") or 3))
        else:
            _q.append("%s%s وضعیت: پرونده پاک" % (_rl, _ce("shield", "🛡")))
'''
if s.count(A) != 1:
    print("IDC6_FAIL before-text found %d times" % s.count(A)); raise SystemExit(1)
s = s.replace(A, B)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC6_OK")
