"""a fault in one game stops neither the panel nor the other one; without the folder the mafia tile goes the old way.  ARGS=nofolder|noversion|badmafia|badstart|badludo|badsweep"""
import sys, os, shutil, io, logging
A, F = os.environ["RIG_APP"], sys.argv[1]; assert "/agents/r28/tmp." in A
def add(f, t, top=False): s = open(A + "/" + f, encoding="utf-8").read(); open(A + "/" + f, "w", encoding="utf-8").write(t + s if top else s + t)
if F == "nofolder": shutil.rmtree(A + "/wkgames/mafia")
if F == "noversion": os.remove(A + "/wkgames/mafia/VERSION")
if F == "badmafia": add("wmafia.py", "raise RuntimeError('broken mafia')\n")
if F == "badstart": add("wmafia.py", "\n_i = install\ndef install(app, W, path=None):\n    st = _i(app, W, path)\n    async def boom(app): raise ValueError('cannot start')\n    app.on_startup.append(boom)\n    app.on_shutdown.append(boom)\n    return st\n")
if F == "badludo": add("wludo.py", "raise RuntimeError('broken ludo')\n")
if F == "badsweep": add("wludo.py", "\n_i = install\ndef install(app, W, path=None):\n    G = _i(app, W, path)\n    async def boom(app): raise ValueError('cannot start')\n    app.on_startup.append(boom)\n    return G\n")
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
buf = io.StringIO(); lh = logging.StreamHandler(buf); logging.getLogger().addHandler(lh); logging.getLogger("wakhan").addHandler(lh)
MAFIA, LUDO = F in ("badludo", "badsweep"), F not in ("badludo", "badsweep")
async def go():
    await main(); t = buf.getvalue(); line = [l for l in t.split("\n") if "games: " in l]; ready = [l for l in t.split("\n") if "games ready:" in l]
    want = {"nofolder": 0, "noversion": 0}.get(F, 1); ck(len(set(line)) == want and (not want or ("mafia" if LUDO else "ludo") in line[0]), "the fault is named in the journal, without a traceback", line); ck("Traceback" not in t, "no traceback", t[-300:])
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await chrome(p); P = Phones(b); X = await P.open(OWN); gv = await X.evaluate("ME.gv"); ck(("mafia" in gv) == MAFIA and ("ludo" in gv) == LUDO and "ui" in gv, "the panel lives and offers only what works", gv, ready)
        await X.evaluate("go('games')"); await X.wait_for_timeout(700); s = await X.evaluate("[...document.querySelectorAll('.gx-t img')].map(e=>e.naturalWidth>100)"); ck(s == [True] * 6, "all six tiles with their pictures", s)
        if MAFIA:
            await X.evaluate("document.querySelector('.gx-t.mafia').click()"); ck(await until(X, "document.querySelector('.gfr.on.ok')"), "the mafia opens"); await inside(X, "(S.make(),1)"); ck(bool(await inside(X, "S.v&&S.v.code")), "and has its server"); await X.evaluate("mafiaHost.close()"); await X.wait_for_timeout(600)
            X.errs.clear(); await X.evaluate("document.querySelector('.gx-t.ludo').click()"); await X.wait_for_timeout(2500); s = await X.evaluate("[location.search,document.body.innerText.slice(0,200)]"); ck("old=1" in s[0] and "g=ludo" in s[0], "the ludo tile goes the old way", s)
        else:
            ck(not [r for r in X.reqs if "/mf/" in r[2]], "nobody asks for rooms of the mafia", X.reqs[-3:])
            await X.evaluate("document.querySelector('.gx-t.ludo').click()"); ck(await until(X, "document.body.classList.contains('wk-games-open')&&LUDO.api"), "the ludo opens"); await X.wait_for_timeout(1200); await X.evaluate("__tg.back()"); await X.wait_for_timeout(500)
            await X.evaluate("document.querySelector('.gx-t.mafia').click()"); await X.wait_for_timeout(3000); s = await X.evaluate("[location.search,document.body.innerText.slice(0,200)]"); ck("old=1" in s[0] and "g=mafia" in s[0] and "مافیا" in s[1] and "ساختن اتاق" in s[1], "the mafia tile goes the old way: the old game opens", s); await X.screenshot(path=OUT + "/f-%s-old.png" % F)
            await X.locator("#app button", has_text="برگشت").last.click(); await X.wait_for_timeout(2500); s = await X.evaluate("[location.search,typeof curTab==='function'&&curTab()]"); ck(s == ["?p=games", "games"], "and back to the red page", s)
            for q in ("mafia_ABC234", "mafiag_m%d" % abs(CID)):
                L = await P.open(4001, "/wk/?tgWebAppStartParam=" + q); await L.wait_for_timeout(1500); s = await L.evaluate("[curTab(),document.querySelectorAll('.gfr').length]"); ck(s == ["games", 0], "a link " + q.split("_")[0] + " opens the games page only", s)
        for i, x in enumerate(P.all): ck(not quiet(x), "no errors on phone %d" % i, quiet(x))
        await b.close()
    print("DONE", F, "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
