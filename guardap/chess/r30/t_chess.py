"""the real page of the game (a copy of what its builder has now) in the frame of the red page, with the real server: does it come, does its text field sit on the keyboard, do back and closing work"""
import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
fr = lambda pg: next((f for f in pg.frames if "/wk/gs/fisk/" in f.url), None)
fr = lambda pg: next((f for f in pg.frames if "/wk/gs/chess/" in f.url), None)
FIELD = """()=>{const B=document.querySelector('.gfr').getBoundingClientRect(),d=document.querySelector('.gfr iframe').contentDocument,e=d.activeElement,r=e.getBoundingClientRect(),v=visualViewport,end=Math.min(v.offsetTop+v.height,window.__tgvh||1e9);return {tag:e.tagName,gap:Math.round(end-(B.top+r.bottom)),frame:Math.round(B.bottom-end),top:Math.round(B.top-v.offsetTop),scroll:scrollY,wide:d.documentElement.scrollWidth-innerWidth}}"""
async def post(cs, uid, path, body):
    async with cs.post(U + "/wk/api/s/ch/" + path, json=body, headers={"X-Init-Data": signed(uid)}) as r: return await r.json()
async def go():
    await main()
    from playwright.async_api import async_playwright
    async with async_playwright() as p, aiohttp.ClientSession() as cs:
        b = await chrome(p); P = Phones(b)
        for w, h, kb in ((390, 745, 336), (320, 568, 253)):
            A = await P.open(OWN, w=w, h=h, inset=34); await A.evaluate("go('games')"); await A.wait_for_timeout(300); t0 = time.time(); await A.evaluate("document.querySelector('.gx-t.chess').click()"); ok = await until(A, "document.querySelector('.gfr.on.ok')", 10); ck(ok, "%d: the real page comes and says ready() (%.2f s)" % (w, time.time() - t0)); await A.wait_for_timeout(700); await A.screenshot(path=OUT + "/h1-%d.png" % w)
            f = fr(A); await f.evaluate("document.querySelector('[data-a=make]').click()"); await A.wait_for_timeout(1500); m = await A.evaluate("mafiaHost.request('/wk/api/s/ch/rooms').then(r=>r.mine)"); ck(bool(m and m["code"]), "%d: a room" % w, m); await A.screenshot(path=OUT + "/h2-%d.png" % w)
            for i in range(2): r = await post(cs, 5001 + i, "join", {"code": m["code"]}); r = await post(cs, 5001 + i, "act", {"code": m["code"], "a": {"do": "seat", "t": i}})
            await A.wait_for_timeout(900); await f.evaluate("document.querySelector('#bchat').click()"); await A.wait_for_timeout(500)
            for mode in ("resize", "overlay", "pan", "tg"):
                async def key(on):
                    if mode == "resize": await A.set_viewport_size({"width": w, "height": h - kb if on else h})
                    elif mode == "tg": await A.evaluate("k=>{window.__tgvh=k?innerHeight-k:0;__tg.emit('viewportChanged',{isStateStable:true})}", kb if on else 0)
                    else: await A.evaluate("([k,p])=>__kb(k,p)", [kb if on else 0, (kb // 2 if mode == "pan" else 0) if on else 0])
                await f.focus("#ci"); await key(1); await A.wait_for_timeout(900); g = await A.evaluate(FIELD); ck(g["tag"] == "INPUT" and 0 <= g["gap"] <= 24 and abs(g["frame"]) <= 1 and abs(g["top"]) <= 1 and g["scroll"] == 0 and g["wide"] <= 0, "%d %s: the chat field of the real page sits on the keyboard" % (w, mode), g)
                if mode == "resize": await A.screenshot(path=OUT + "/h3-%d.png" % w)
                await f.evaluate("document.activeElement.blur()"); await key(0); await A.wait_for_timeout(500)
            await A.evaluate("__tg.back()"); await A.wait_for_timeout(500); s = [await f.evaluate("document.querySelector('#sheet').hidden"), await A.evaluate("document.querySelectorAll('.gfr').length")]; ck(s == [True, 1], "%d: back closes the sheet first" % w, s)
            r = await A.evaluate("mafiaHost.request('/wk/api/s/ch/act',{code:%s,a:{do:'start'}}).then(r=>r.ok||r.err)" % json.dumps(m["code"])); await A.wait_for_timeout(1500); ck(r is True, "%d: started" % w, r); await A.screenshot(path=OUT + "/h4-%d.png" % w)
            await A.evaluate("mafiaHost.close()"); await A.wait_for_timeout(900); s = await A.evaluate("[document.querySelectorAll('.gfr').length,typeof mafiaHost,(document.querySelector('.gx-run.maf')||{}).innerText||'']"); ck(s[0] == 0 and s[1] == "undefined" and "جریان دارد" in s[2], "%d: closed, and offered as running" % w, s); await A.screenshot(path=OUT + "/h5-%d.png" % w)
            await A.evaluate("document.querySelector('.gx-run.maf').click()"); ok = await until(A, "document.querySelector('.gfr.on.ok')", 10); await A.wait_for_timeout(900); ck(ok and await fr(A).evaluate("document.querySelector('#home').hidden"), "%d: the card leads back to the table" % w); await A.screenshot(path=OUT + "/h6-%d.png" % w)
            for u in (OWN, 5001, 5002, 5003, 5004): await post(cs, u, "act", {"code": m["code"], "a": {"do": "leave"}})
            await A.wait_for_timeout(800); ck(not quiet(A), "%d: no errors" % w, quiet(A)[:4]); await A.context.close()
        L = await P.open(5001, "/wk/?tgWebAppStartParam=chessg_m%d" % abs(CID)); ok = await until(L, "document.querySelector('.gfr.on.ok')", 10); await L.wait_for_timeout(900); await L.screenshot(path=OUT + "/h7-group.png"); ck(ok and not quiet(L), "from the button of a group", quiet(L)[:4]); await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
