"""WK_GAMES_V1: lets the guard receive quiz answers (poll_answer). Usage: patch_games.py APP_DIR -> GAMES_OK / already / FAIL"""
import os, re, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
m = re.search(r"allowed_updates=\[([^\]]*)\]", s)
if not m:
    print("GAMES_FAIL allowed_updates not found"); raise SystemExit(1)
if '"poll_answer"' in m.group(1):
    print("GAMES_OK already"); raise SystemExit
s = s[:m.end(1)] + ', "poll_answer"' + s[m.end(1):]
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("GAMES_OK")
