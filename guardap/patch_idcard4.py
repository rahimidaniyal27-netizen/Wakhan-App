"""ID card caption v4: every line right-to-left and identical in shape: icon + label + value.
Usage: patch_idcard4.py APP_DIR -> IDC4_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
OLD = '''        _q = []
        if getattr(tu, "username", None):
            _q.append("%s @%s" % (_ce("mention", "🔗"), tu.username))
        _q.append("%s <code>%d</code>" % (_ce("id", "🆔"), tu.id))
        if since:
            _q.append("%s عضو از %s" % (_ce("calendar", "📅"), since))
        _q.append("%s %s پیام" % (_ce("chat", "💬"), "{:,}".format(data["msgs"])))
        cap = "%s <b>%s</b>\\n\\n%s" % (_ce("card", "🪪"), _h.escape(full), "\\n".join(_q))
'''
NEW = '''        # WK_IDCARD_V4: each line starts with a right-to-left mark, so every line is aligned the same way
        _rl = "\\u200f"
        _q = ["%s%s <b>%s</b>" % (_rl, _ce("contact", "👤"), _h.escape(full))]
        if getattr(tu, "username", None):
            _q.append("%s%s یوزرنیم: @%s" % (_rl, _ce("mention", "🔗"), tu.username))
        _q.append("%s%s آیدی: <code>%d</code>" % (_rl, _ce("id", "🆔"), tu.id))
        if since:
            _q.append("%s%s عضویت: %s" % (_rl, _ce("calendar", "📅"), since))
        _q.append("%s%s پیام‌ها: %s" % (_rl, _ce("chat", "💬"), "{:,}".format(data["msgs"])))
        cap = "\\n".join(_q)
'''
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V4" in s:
    print("IDC4_OK already"); raise SystemExit
if s.count(OLD) != 1:
    print("IDC4_FAIL before-text found %d times" % s.count(OLD)); raise SystemExit(1)
s = s.replace(OLD, NEW)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC4_OK")
