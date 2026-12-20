"""ID card caption v5: right-to-left mark at the START and END of every line (Telegram iOS picks a line's
alignment from its edge runs), and no zero-width joiner in labels. Needs V4. -> IDC5_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V5" in s:
    print("IDC5_OK already"); raise SystemExit
PAIRS = [
    ('_q = ["%s%s <b>%s</b>" % (_rl, _ce("contact", "👤"), _h.escape(full))]',
     '_q = ["%s%s <b>%s</b>%s" % (_rl, _ce("contact", "👤"), _h.escape(full), _rl)]  # WK_IDCARD_V5'),
    ('_q.append("%s%s یوزرنیم: @%s" % (_rl, _ce("mention", "🔗"), tu.username))',
     '_q.append("%s%s یوزرنیم: @%s%s" % (_rl, _ce("mention", "🔗"), tu.username, _rl))'),
    ('_q.append("%s%s آیدی: <code>%d</code>" % (_rl, _ce("id", "🆔"), tu.id))',
     '_q.append("%s%s آیدی: <code>%d</code>%s" % (_rl, _ce("id", "🆔"), tu.id, _rl))'),
    ('_q.append("%s%s عضویت: %s" % (_rl, _ce("calendar", "📅"), since))',
     '_q.append("%s%s عضویت: %s%s" % (_rl, _ce("calendar", "📅"), since, _rl))'),
    ('_q.append("%s%s پیام‌ها: %s" % (_rl, _ce("chat", "💬"), "{:,}".format(data["msgs"])))',
     '_q.append("%s%s تعداد پیام: %s%s" % (_rl, _ce("chat", "💬"), "{:,}".format(data["msgs"]), _rl))'),
]
for a, b in PAIRS:
    if s.count(a) != 1:
        print("IDC5_FAIL before-text found %d times: %s" % (s.count(a), a[:40])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC5_OK")
