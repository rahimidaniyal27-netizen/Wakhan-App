"""the ludo of rev 32 when a load goes wrong, in the real red page with the real server: the app's host file fails once, the app's page fails once (a dead board), and the table is closed while
the host file is still on its way. Every time: what the player is told, that one tap brings the board, and that nothing is left behind"""
import sys, os, asyncio
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
tb = lambda pg: next((f for f in pg.frames if re.search(r"/wk/gs/ludo/[^/]+/index\.html", f.url)), None)
bd = lambda pg: next((f for f in pg.frames if "/wk/gs/ludo/" in f.url and "/games-ui/" in f.url), None)
SEEN = "(()=>{const g=document.querySelector('.gfr'),f=document.querySelector('iframe.wk-games-frame');return {table:!!g&&!g.classList.contains('dn'),board:!!f&&!f.hidden,frames:document.querySelectorAll('iframe.wk-games-frame').length}})()"
LIVE = "document.querySelector('.gfr.dn')&&document.querySelector('iframe.wk-games-frame')&&!document.querySelector('iframe.wk-games-frame').hidden"
SAID = "document.querySelector('#toast').className==='on'&&/تخته باز نشد/.test(document.querySelector('#toast').textContent)"
async def go():
    await main(); import wludo, wludot
    G = wludo.G; st = wludot.ST
    from playwright.async_api import async_playwright
    async with async_playwright() as p, aiohttp.ClientSession() as cs:
        b = await chrome(p); P = Phones(b)
        async def pair(u1, u2, w2=360, h2=640):
            A = await P.open(u1, w=390, h=745, inset=34); await A.evaluate("go('games')"); await A.wait_for_timeout(300); await A.evaluate("document.querySelector('.gx-t.ludo').click()"); await until(A, "document.querySelector('.gfr.on.ok')", 10); f = tb(A)
            await f.evaluate("document.querySelector('[data-a=make]').click()"); await until(f, "document.querySelector('.lt.lobby')", 8); code = (await A.evaluate("mafiaHost.request('/wk/api/s/ld/rooms').then(r=>r.mine)"))["code"]; await f.evaluate("document.querySelector('.yd.y1').click()"); await until(f, "document.querySelector('.yd.y1.me')", 5)
            B = await P.open(u2, "/wk/?tgWebAppStartParam=ludo_" + code, w=w2, h=h2); await until(B, "document.querySelector('.gfr.on.ok')", 10); g = tb(B); await until(g, "document.querySelector('.lt.lobby')", 8); await g.evaluate("document.querySelector('.yd.y2').click()"); await until(g, "document.querySelector('.yd.y2.me')", 5)
            await until(f, "document.querySelector('[data-a=start]')", 5); return A, f, B, g, code
        # ---- 1: the app's host file does not arrive the first time
        A, f, Bp, g, code = await pair(OWN, 5001); left = {"n": 1}; asked = []
        async def once(route):
            asked.append(route.request.url[len(U):])
            if left["n"] > 0: left["n"] -= 1; return await route.abort()
            await route.continue_()
        await A.route(re.compile(r"/wk/gs/ludo/[^/]+/host\.js"), once); t0 = time.time(); await f.evaluate("document.querySelector('[data-a=start]').click()"); await until(f, "document.querySelector('.rdy')", 4)
        ok = await until(f, SAID, 8); dt = time.time() - t0; sa = await A.evaluate(SEEN); ck(ok and sa["table"] and sa["frames"] == 0, "the host file failed: the table stays and says «تخته باز نشد» (%.1f s after the start)" % dt, sa, asked)
        ck(await until(Bp, LIVE, 14), "the other phone has its board meanwhile"); ck(await f.evaluate("!!document.querySelector('[data-a=board]')"), "«برگرد به بازی» is there"); await f.evaluate("document.querySelector('[data-a=board]').click()")
        ok = await until(A, LIVE, 12); x = ok and await bd(A).evaluate("!!document.querySelector('.lv-bd')"); ck(ok and x, "one tap: the board is there", await A.evaluate(SEEN)); ck(len(asked) == 2 and asked[0].endswith("/host.js") and asked[1].endswith("/host.js?r=1"), "the second try asked under another name", asked)
        ck(not [u for _, _, u in A.reqs + Bp.reqs if "poll.js" in u], "nothing beside the host file is loaded as a module (no poll.js)"); r = st.rooms[code]; l = G.load(r["g"]["mid"]); ck(l["status"] == "active" and all(G.connected(m_, G.clock()) for m_ in l["members"]), "both are in the match", l["status"])
        ck(not quiet(A) and not quiet(Bp), "no errors on both phones", quiet(A)[:3], quiet(Bp)[:3]); await A.evaluate("mafiaHost.close()"); await Bp.evaluate("mafiaHost.close()"); await A.wait_for_timeout(500)
        # ---- 2: the app's page itself does not arrive the first time: a dead board
        C, fc, D, gd, code2 = await pair(5002, 5003, 320, 568); left = {"n": 1}; asked2 = []
        async def once2(route):
            asked2.append(route.request.url[len(U):].split("#")[0])
            if left["n"] > 0: left["n"] -= 1; return await route.abort()
            await route.continue_()
        await C.route(re.compile(r"/wk/gs/ludo/[^/]+/games-ui/index\.html"), once2); t0 = time.time(); await fc.evaluate("document.querySelector('[data-a=start]').click()"); await until(fc, "document.querySelector('.rdy')", 4)
        ck(await until(D, LIVE, 14), "the other phone has its board"); await C.wait_for_timeout(max(0, 9000 - (time.time() - t0) * 1000)); sc = await C.evaluate(SEEN); ck(sc["table"] and sc["frames"] == 1 and not await fc.evaluate(SAID), "9 s: the table is seen, nothing is said yet", sc)
        ok = await until(fc, SAID, 12); dt = time.time() - t0; ck(ok and 13 < dt < 21, "a board that never showed the game: said after 15 s (%.1f s)" % dt); await fc.evaluate("document.querySelector('[data-a=board]').click()")
        ok = await until(C, LIVE, 14); x = ok and await bd(C).evaluate("!!document.querySelector('.lv-bd')"); sc = await C.evaluate(SEEN); ck(ok and x and sc["frames"] == 1, "one tap: a fresh board, and it shows the game", sc, asked2); ck(len(asked2) == 2, "the app's page was asked for a second time", asked2)
        r = st.rooms[code2]; l = G.load(r["g"]["mid"]); ck(l["status"] == "active" and len(l["members"]) == 2, "the match went on meanwhile", l["status"]); await C.screenshot(path=OUT + "/M2-fresh.png")
        # the same board put away and asked for again: no third load of the page
        await C.evaluate("__tg.back()"); await C.wait_for_timeout(700); await fc.evaluate("document.querySelector('[data-a=board]').click()"); ok = await until(C, LIVE, 8); ck(ok and len(asked2) == 2, "put away and back: the same board, not loaded again", asked2)
        ck(not quiet(C) and not quiet(D), "no errors on both phones", quiet(C)[:3], quiet(D)[:3]); await C.evaluate("mafiaHost.close()"); await D.evaluate("mafiaHost.close()"); await C.wait_for_timeout(500)
        # ---- 3: the table is closed while the host file is still on its way: the other games answer at once
        E, fe, F, gf, code3 = await pair(5004, 5005)
        async def slow(route): await asyncio.sleep(7); await route.continue_()
        await E.route(re.compile(r"/wk/gs/ludo/[^/]+/host\.js"), slow); t0 = time.time(); await fe.evaluate("document.querySelector('[data-a=start]').click()"); await until(fe, "document.querySelector('.rdy')", 4); await E.wait_for_timeout(600)
        await E.evaluate("__tg.back()"); ok = await until(fe, "!document.querySelector('#sheet').hidden&&!!document.querySelector('[data-a=leave]')", 3); await fe.evaluate("document.querySelector('[data-a=leave]').click()"); await until(fe, "!document.querySelector('#home').hidden", 4); await E.evaluate("mafiaHost.close()"); await E.wait_for_timeout(300)
        ck(ok and await E.evaluate("document.querySelectorAll('.gfr').length") == 0, "left and closed while the board was still loading (%.1f s after the start)" % (time.time() - t0)); await E.evaluate("document.querySelector('.gx-t.quiz').click()")
        ok = await until(E, "document.querySelector('.gfr.on.ok')", 5); dt = time.time() - t0; q = next((x for x in E.frames if "/wk/gs/quiz/" in x.url), None); ck(ok and q is not None and dt < 6.5, "another game opens at once (%.1f s after the start, the host file needs 7 s)" % dt)
        await E.wait_for_timeout(max(0, 9000 - (time.time() - t0) * 1000)); s = await E.evaluate("[document.querySelectorAll('.gfr').length,document.querySelectorAll('iframe.wk-games-frame').length,typeof mafiaHost]"); ck(s == [1, 0, "object"] and await q.evaluate("!document.querySelector('#home').hidden"), "when the late file arrives nothing of the ludo comes up; the quiz stays", s)
        await E.evaluate("mafiaHost.close()"); await E.wait_for_timeout(400); await E.evaluate("document.querySelector('.gx-t.ludo').click()"); ok = await until(E, "document.querySelector('.gfr.on.ok')", 8); ck(ok and tb(E) is not None, "and the ludo opens again afterwards")
        ck(not quiet(E) and not quiet(F), "no errors on both phones", quiet(E)[:3], quiet(F)[:3]); await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
