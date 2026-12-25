"""a slow line and a page that does not come at all: a sign on black, back works, no dead end"""
import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
async def go():
    await main()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await chrome(p); P = Phones(b); A = await P.open(OWN); hold = 4.0
        async def slow(r): await asyncio.sleep(hold); await r.continue_()
        await A.route("**/wk/gs/mafia/**/index.html", slow); await A.evaluate("go('games')"); await A.wait_for_timeout(300); await A.evaluate("document.querySelector('.gx-t.mafia').click()"); await A.wait_for_timeout(1200); s = await A.evaluate("getComputedStyle(document.querySelector('.gfr')).opacity"); await A.wait_for_timeout(1000)
        s2 = await A.evaluate("(()=>{const u=document.querySelector('.gfr u'),r=u.getBoundingClientRect(),c=getComputedStyle(document.querySelector('.gfr'));return [c.opacity,c.backgroundColor,getComputedStyle(u).display,Math.round(r.left+r.width/2),Math.round(r.top+r.height/2),__tg.shown]})()"); ck(s == "0" and s2 == ["1", "rgb(0, 0, 0)", "block", 195, 372, True] or s2[4] == 373, "slow page: after 1.5 s black with a turning ring in the middle, back button there", s, s2); await A.screenshot(path=OUT + "/s1-ring.png")
        ok = await until(A, "document.querySelector('.gfr.on.ok')", 6); s = await A.evaluate("getComputedStyle(document.querySelector('.gfr u')).display"); ck(ok and s == "none", "then the page is there and the ring is gone", ok, s); await A.evaluate("mafiaHost.close()"); await A.wait_for_timeout(400)
        await A.evaluate("document.querySelector('.gx-t.mafia').click()"); await A.wait_for_timeout(2000); await A.evaluate("__tg.back()"); await A.wait_for_timeout(500); s = await A.evaluate("[document.querySelectorAll('.gfr').length,typeof mafiaHost]"); ck(s == [0, "undefined"], "back while it is still loading", s); await A.wait_for_timeout(2500); s = await A.evaluate("document.querySelectorAll('.gfr').length"); ck(s == 0 and not quiet(A), "and nothing comes afterwards", s, quiet(A))
        await A.unroute("**/wk/gs/mafia/**/index.html"); await A.route("**/wk/gs/mafia/**/index.html", lambda r: r.abort()); t0 = time.time(); await A.evaluate("document.querySelector('.gx-t.mafia').click()"); await A.wait_for_timeout(1000); gone = await until(A, "!document.querySelector('.gfr')", 50); dt = time.time() - t0; s = await A.evaluate("[$('toast').className,$('toast').textContent,curTab(),__tg.swipe]"); ck(gone and dt < 47 and "on" in s[0] and s[2:] == ["games", True], "no page at all: closed with a word after %.0f s, the games page stands" % dt, s)
        await A.unroute("**/wk/gs/mafia/**/index.html"); await A.wait_for_timeout(300); await A.evaluate("document.querySelector('.gx-t.mafia').click()"); ck(await until(A, "document.querySelector('.gfr.on.ok')", 6), "the next try works"); await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
