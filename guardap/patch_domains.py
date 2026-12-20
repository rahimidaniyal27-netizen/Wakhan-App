"""Put the porn-site link check into bot.py (new and edited group messages). Usage: patch_domains.py APP_DIR"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
s = open(P, encoding="utf-8").read()
if "import wkdomains" in s:
    print("DOM_OK already"); raise SystemExit
CHECK = """    # porn sites (about a million domains, local list): a link to one is never a normal message
    if taught!="allow" and porn_on(g):
        try:
            import wkdomains
            pd=wkdomains.hit(m)
        except Exception:
            pd=None
        if pd and await _we.enforce_media({bot},m,g,('','link:'+pd,'link'),['porn-site:'+pd],keys=[('link',pd)]):
            return
"""
PAIRS = [
    ("    # Pack names and associated emoji are hints, never visual evidence.\n    # text filter (porn words + custom words)\n",
     CHECK.format(bot="bot") + "    # Pack names and associated emoji are hints, never visual evidence.\n    # text filter (porn words + custom words)\n"),
    ("    if not hit and (w or local_abuse):\n        await delete_abuse(m.bot,m,g,'edited-filter',require_ai=not bool(w))",
     CHECK.format(bot="m.bot") + "    if not hit and (w or local_abuse):\n        await delete_abuse(m.bot,m,g,'edited-filter',require_ai=not bool(w))"),
]
for a, b in PAIRS:
    n = s.count(a)
    if n != 1:
        print(f"DOM_FAIL before-text found {n} times: {a[:50]!r}"); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, P, "exec")
open(P + ".new", "w", encoding="utf-8").write(s); os.replace(P + ".new", P)
print("DOM_OK")
