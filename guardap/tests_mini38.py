"""mini app rev 38: the help row on the first page, the help on the first page itself with every command, back button.  python3 tests_mini38.py [shots]"""
import ast, asyncio, os, re, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tests_mini37 import *
import whelp
tree = ast.parse(open(HERE + "/wmini.py", encoding="utf-8").read())
TOP = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "HELP_TOPICS")
whelp.P = types.SimpleNamespace(_norm=lambda t: re.sub(r"\s+", " ", t.replace("\u200c", " ")))
topics = []
for k, t, ic, foot, items in TOP:
    its = []
    for i in items:
        d = {"x": [], "s": [], "r": "", "reply": 0, **i}; d["q"] = " ".join([d.get("c", ""), d["d"]] + d["x"]).lower(); its.append(d)
    topics.append({"key": k, "title": t, "icon": ic, "foot": foot, "items": its})
whelp.more_topics(topics)
allc = {c for t in topics for i in t["items"] for c in [i.get("c", "")] + i["x"]}
async def main2(shots):
    bad = [c for *_, rows in whelp.CMDS for c, _, _ in rows if c not in allc]
    async with async_playwright() as p:
        b = await launch(p)
        for w, hh in ((390, 844), (320, 568)):
            M = Mock(); ST = {"lang": "fa"}
            def ans(p_, q_, r_): return {"top": ["سکوت", "بن", "قفل لینک"], "topics": topics} if p_ == "/wk/api/s/help" else answers37(p_, q_, r_, ST)
            pg = await M.open(b, w, hh, plat="ios", lang="fa", extra=ans); ev = pg.evaluate
            async def ok(n, js):
                if not await ev(js): bad.append("%d %s: %s" % (w, n, js))
            async def shot(n):
                if shots: await pg.screenshot(path="/tmp/m38_%s_%d.png" % (n, w))
            async def fit(n):
                for o in await ev(OUT34): bad.append("%d %s %s" % (w, n, o))
            await pg.wait_for_timeout(500); await ok("row in sight", "$('hrow')&&$('hrow').getBoundingClientRect().bottom<innerHeight-60"); await shot("home"); await fit("home")
            await ev("document.querySelector('#hrow .rw').click()"); await pg.wait_for_timeout(600); await ok("opens here", "curTab()==='home'&&SUB==='help'&&document.querySelectorAll('.tp').length===%d" % len(topics)); await shot("help"); await fit("help")
            await pg.wait_for_timeout(5600); await ok("a refresh leaves it open", "SUB==='help'&&!!$('help-card')")
            for t in topics:
                await ev("openTopic('%s')" % t["key"]); await pg.wait_for_timeout(120); await fit("topic " + t["key"]); await ok("commands " + t["key"], "$('s-home').innerText.length>40")
                if t["key"] in "cf": await shot("topic_" + t["key"])
                await ev("__tg.back()"); await pg.wait_for_timeout(120); await ok("back to the help", "SUB==='help'&&!HTOPIC")
            await ev("__tg.back()"); await pg.wait_for_timeout(200); await ok("back to the groups", "curTab()==='home'&&!SUB&&!!$('gls')&&__tg.nb()===0")
            await ev("openGroup(-1001,true);go('more')"); await pg.wait_for_timeout(400); await ok("in a group", "[...document.querySelectorAll('#s-more .rw b')].some(b=>b.textContent===T('hr_t'))"); await ev("openHelpHome()"); await pg.wait_for_timeout(200); await ok("there too", "curTab()==='more'&&!!$('help-card')")
            bad += ["page error " + str(e) for e in pg.errs]; await pg.context.close()
        await b.close()
    print("\n".join(bad[:40])); print("RESULT mini38: %s (%d faults, %d commands)" % ("OK" if not bad else "FAIL", len(bad), len(allc))); return not bad
if __name__ == "__main__": sys.exit(0 if asyncio.run(main2(len(sys.argv) > 1)) else 1)
