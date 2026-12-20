"""Afghan Dari command words for ban / mute / kick / unban / unmute. Usage: patch_cmds.py APP_DIR"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
NEW = {"صیک": "ban", "برو ایلای": "ban", "برو ایلا": "ban", "دفع": "ban",
       "چپ باش": "mute", "چپ شو": "mute", "غالمغال نکو": "mute", "غالمغال نکن": "mute", "غال مغال نکو": "mute", "دهن بسته": "mute",
       "بیرون شو": "kick", "گپ بزن": "unmute", "بیا پس": "unban"}
ANCHOR = 'GC_RE = re.compile(r"^[/!]?(%s)(?:@\\w+)?(?:\\s+([\\s\\S]*))?$" % "|".join(sorted(map(re.escape, GC), key=len, reverse=True)), re.I)\n'
s = open(P, encoding="utf-8").read()
if "WK_CMDS_V1" in s:
    print("CMDS_OK already"); raise SystemExit
if s.count(ANCHOR) != 1:
    print("CMDS_FAIL anchor %d" % s.count(ANCHOR)); raise SystemExit(1)
add = ("GC.update(%r)  # WK_CMDS_V1: Afghan Dari words\nGC_STRICT |= set(%r)\n" % (NEW, sorted(NEW)))
s = s.replace(ANCHOR, add + ANCHOR)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("CMDS_OK")
