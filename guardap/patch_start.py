"""WAKHAN Guard: the start message has ONE button into the app (the staff part is inside it, under «بیشتر»), and every button of the bot opens the new app
at its own address /wk/s — /wk/ was the address of the old page, which a phone may still have in its memory.  python3 patch_start.py DIR  -> START_OK | START_ALREADY | START_FAIL"""
import os, py_compile, sys
D = sys.argv[1]
MARK = "# start1:"
A = ("bot.py", '    url = WEBAPP_URL + (("?p=" + page) if page else "")\n',
     '    new_ = (page or "") in ("", "staff", "groups", "arena", "games", "plan", "me", "pc", "home")      ' + MARK + ' the new app has its own address\n'
     '    url = (WEBAPP_URL.rstrip("/") + "/s" if new_ else WEBAPP_URL) + (("?p=" + page) if page else "")\n')
B = ("wprivate_menu.py", "            if wstaff.is_staff(user.id):rows.insert(1,[app_btn('🛡️ مدیریت واخان','staff','primary')])\n",
     "            pass  " + MARK + " one button opens the app; the staff part is inside it\n")
C = ("bot.py", 'MenuButtonWebApp(text="WakhanPanel", web_app=WebAppInfo(url=WEBAPP_URL))', 'MenuButtonWebApp(text="WakhanPanel", web_app=WebAppInfo(url=WEBAPP_URL.rstrip("/") + "/s"))')
src = {f: open(os.path.join(D, f), encoding="utf-8").read() for f in ("bot.py", "wprivate_menu.py")}
if all(MARK in s for s in src.values()):
    print("START_ALREADY"); sys.exit(0)
for f, a, b in (A, B, C):
    if src[f].count(a) != 1:
        print("START_FAIL %s: line found %d times" % (f, src[f].count(a))); sys.exit(1)
    src[f] = src[f].replace(a, b)
for f, s in src.items():
    compile(s, f, "exec")
for f, s in src.items():
    open(os.path.join(D, f), "w", encoding="utf-8").write(s)
print("START_OK patched")
