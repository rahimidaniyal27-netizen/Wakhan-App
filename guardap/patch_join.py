"""WK_JOIN_V1: (1) Telegram is asked for chat_join_request updates; (2) bot.py's in-group captcha is skipped for people the
bot already checked in «ورود با تأیید» (wjoin.py). Usage: patch_join.py APP_DIR -> JOIN_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "WK_JOIN_V1" in s:
    print("JOIN_OK already"); raise SystemExit
A1 = 'allowed_updates=["message", "edited_message", "callback_query", "my_chat_member", "chat_member", '
B1 = 'allowed_updates=["message", "edited_message", "callback_query", "my_chat_member", "chat_member", "chat_join_request", '
A2 = ('            if s["captcha"] and bot_ok(m.chat.id):\n'
      '                await captcha(bot, g, u)\n')
B2 = ('            if s["captcha"] and bot_ok(m.chat.id) and not globals().get("_wjoin_passed", lambda c, i: False)(m.chat.id, u.id):  # WK_JOIN_V1\n'
      '                await captcha(bot, g, u)\n')
if "chat_join_request" in s:
    print("JOIN_FAIL chat_join_request already in allowed_updates in an unexpected place"); raise SystemExit(1)
for a, what in ((A1, "allowed_updates"), (A2, "captcha call")):
    if s.count(a) != 1:
        print("JOIN_FAIL %s found %d times" % (what, s.count(a))); raise SystemExit(1)
s = s.replace(A1, B1).replace(A2, B2)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("JOIN_OK")
