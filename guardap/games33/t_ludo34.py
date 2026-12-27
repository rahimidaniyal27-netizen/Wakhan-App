"""ludo after the taps, the pair rule and the new waiting page: real red page, real server, real touch taps"""
import sys, os, asyncio
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
tb = lambda pg: next((f for f in pg.frames if re.search(r"/wk/gs/ludo/[^/]+/index\.html", f.url)), None)
bd = lambda pg: next((f for f in pg.frames if "/wk/gs/ludo/" in f.url and "/games-ui/" in f.url), None)
LIVE = "document.querySelector('.gfr.dn')&&document.querySelector('iframe.wk-games-frame')&&!document.querySelector('iframe.wk-games-frame').hidden"
W = """()=>{const r=e=>{const b=e.getBoundingClientRect();return [Math.round(b.x*10)/10,Math.round(b.y*10)/10,Math.round(b.width*10)/10,Math.round(b.height*10)/10]};
 const q=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
 const cut=all('.lh,#ctl .bt span,.yd small bdi,.rcode,#bar .t small span,#bar .t b').filter(e=>!e.closest('.yd small')&&e.scrollWidth>e.clientWidth+1).map(e=>e.textContent);
 const out=all('.lh,.bd,.yd,.yd small,.rcode,#row .bt,#top .aud,#bar .ib').filter(e=>{const b=e.getBoundingClientRect();return b.x<-.5||b.right>innerWidth+.5||b.y<-.5||b.bottom>innerHeight+.5}).map(e=>e.className);
 const over=(a,b)=>a&&b&&a.getBoundingClientRect().bottom>b.getBoundingClientRect().top+.5;
 return {line:q('.lh')&&q('.lh').innerText,bd:r(q('.bd')),row:all('#row .bt').map(e=>[e.dataset.a,e.innerText.trim(),r(e)]),
  seats:all('.yd').map(e=>[Number(e.dataset.s),e.dataset.a,e.querySelector('bdi').textContent,!!e.querySelector('.cl')&&getComputedStyle(e.querySelector('.cl')).display!=='none',e.classList.contains('empty')]).sort(),
  strip:!!q('.aud'),cut,out,overlap:[over(q('#bar'),q('.lh'))&&q('.lh').innerText?'bar/line':'',over(q('.lh'),q('.bd'))?'line/board':'',over(q('.bd'),q('.rcode'))?'board/code':'',over(q('.rcode'),q('#top .aud'))?'code/strip':'',over(q('.rcode'),q('#row'))?'code/row':''].filter(Boolean)}}"""
async def go():
    await main(); import wludo, wludot
    import wkludo.ludo as LU
    G = wludo.G; st = wludot.ST
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await chrome(p); P = Phones(b)
        def plain(v): return (v or "").replace("\u2068", "").replace("\u2069", "")
        async def tile(A):
            await A.evaluate("go('games')"); await A.wait_for_timeout(300); await A.evaluate("document.querySelector('.gx-t.ludo').click()"); await until(A, "document.querySelector('.gfr.on.ok')", 10)
        async def look(pg): await pg.wait_for_timeout(700); return await tb(pg).evaluate(W)
        def clean(v, who): ck(not v["cut"] and not v["out"] and not v["overlap"], who + ": nothing cut, outside or overlapping", v["cut"], v["out"], v["overlap"])
        async def shot(pg, n): await pg.screenshot(path=OUT + "/" + n + ".png")
        # ======== the waiting page
        for wide, tall_, suf in ((390, 745, ""), (320, 568, "-320")):
            base = 100 if suf else 0
            ids = [OWN + 0 if not suf else 5100, 5001 + base, 5002 + base, 5003 + base]
            A = await P.open(ids[0], w=wide, h=tall_); await tile(A); f = tb(A)
            await f.evaluate("document.querySelector('[data-a=make]').click()"); await until(f, "document.querySelector('.lt.lobby')", 8)
            code = (await A.evaluate("mafiaHost.request('/wk/api/s/ld/rooms').then(r=>r.mine)"))["code"]
            v = await look(A); ck(plain(v["line"]) == "منتظر بازیکنان · 0 از 4" and [s[2] for s in v["seats"]] == ["بنشین"] * 4, suf + " new table: waiting 0 of 4, four «بنشین»", v["line"], v["seats"]); clean(v, "new table" + suf)
            await f.evaluate("document.querySelector('.yd.y1').click()"); await until(f, "document.querySelector('.yd.y1.me')", 5)
            v1 = await look(A); ck(plain(v1["line"]) == "منتظر بازیکنان · 1 از 4" and [(s[1], s[2]) for s in v1["seats"] if s[4]] == [("invite", "دعوت")] * 3 and not v1["strip"], suf + " alone and seated: 1 of 4, three «دعوت», no watcher strip", v1["line"], v1["seats"], v1["strip"])
            ck([r[0] for r in v1["row"]] == ["invite", "guide"], suf + " alone: invite + rules", v1["row"]); ck([s[3] for s in v1["seats"] if not s[4]] == [True], "the seated colour has its dot", v1["seats"]); clean(v1, "alone" + suf); await shot(A, "w1-alone" + suf)
            await f.evaluate("document.querySelector('.yd.ask').click()"); await A.wait_for_timeout(300); ck((await A.evaluate("__tg.links.length")) == 1, suf + " «دعوت» on an empty colour is the share", await A.evaluate("__tg.links"))
            B = await P.open(ids[1], "/wk/?tgWebAppStartParam=ludo_" + code, w=wide, h=tall_); await until(B, "document.querySelector('.gfr.on.ok')", 10); g = tb(B); await until(g, "document.querySelector('.lt.lobby')", 8)
            v = await look(B); ck([s[2] for s in v["seats"] if s[4]] == ["بنشین"] * 3 and v["strip"] and plain(v["line"]) == "منتظر بازیکنان · 1 از 4", suf + " a guest not seated: «بنشین», the watcher strip shows", v); clean(v, "watching guest" + suf); await shot(B, "w1-guest-watching" + suf)
            await g.evaluate("document.querySelector('.yd.y3').click()"); await until(g, "document.querySelector('.yd.y3.me')", 5)
            h2, g2 = await look(A), await look(B)
            ck(plain(h2["line"]) == "آماده‌ای؟ شروع کن" and [r[0] for r in h2["row"]] == ["start", "guide"], suf + " two, host: «آماده‌ای؟ شروع کن», start", h2["line"], h2["row"])
            ck(plain(g2["line"]) == "منتظر شروعِ میزبان" and [r[0] for r in g2["row"]] == ["invite", "guide"], suf + " two, guest: «منتظر شروعِ میزبان», invite", g2["line"], g2["row"])
            ck(v1["row"][0][2] == h2["row"][0][2] == g2["row"][0][2] and v1["row"][1][2] == h2["row"][1][2] and v1["bd"] == h2["bd"] == g2["bd"], suf + " the buttons and the board never move or change size", v1["row"], h2["row"], g2["row"], v1["bd"], h2["bd"], g2["bd"])
            clean(h2, "two host" + suf); clean(g2, "two guest" + suf); await shot(A, "w2-two-host" + suf); await shot(B, "w3-two-guest" + suf)
            C = await P.open(ids[2], "/wk/?tgWebAppStartParam=ludo_" + code, w=wide, h=tall_); await until(C, "document.querySelector('.gfr.on.ok')", 10); c = tb(C); await until(c, "document.querySelector('.lt.lobby')", 8); await c.evaluate("document.querySelector('.yd.y2').click()"); await until(c, "document.querySelector('.yd.y2.me')", 5)
            v, w = await look(A), await look(C); ck(plain(v["line"]) == "آماده‌ای؟ شروع کن" and plain(w["line"]) == "منتظر شروعِ میزبان" and sum(s[4] for s in v["seats"]) == 1, suf + " three: host and guest", v["line"], w["line"]); clean(v, "three host" + suf); clean(w, "three guest" + suf); await shot(A, "w3b-three-host" + suf)
            D = await P.open(ids[3], "/wk/?tgWebAppStartParam=ludo_" + code, w=wide, h=tall_); await until(D, "document.querySelector('.gfr.on.ok')", 10); d = tb(D); await until(d, "document.querySelector('.lt.lobby')", 8)
            v = await look(D); clean(v, "fourth watching" + suf)
            await d.evaluate("document.querySelector('.yd.y0').click()"); await until(d, "document.querySelector('.yd.y0.me')", 5)
            v, w = await look(A), await look(D); ck(sum(s[4] for s in v["seats"]) == 0 and not v["strip"] and v["row"][0][2] == h2["row"][0][2] and v["bd"] == h2["bd"], suf + " four: all seated, no strip, same places", v); clean(v, "four host" + suf); clean(w, "four guest" + suf); await shot(A, "w3c-four-host" + suf); await shot(D, "w3d-four-guest" + suf)
            # ---- other languages fit
            bad = await f.evaluate("""async()=>{const M=await import(new URL('tr.js',location.href).href),bad=[];const lh=document.querySelector('.lh'),b=[...document.querySelectorAll('#row .bt span')],keep=[lh.textContent,...b.map(e=>e.textContent)];
              for(const l of ['ps','en','fa']){M.setLang(l);for(const k of ['l_waitp','l_ready','l_hostw']){lh.textContent=M.t(k,{n:2});if(lh.scrollWidth>lh.clientWidth+1)bad.push(l+' '+k+' '+lh.scrollWidth+'/'+lh.clientWidth)}
              for(const k of ['b_invite','b_start','p_open']){b[0].textContent=M.t(k);if(b[0].scrollWidth>b[0].clientWidth+1)bad.push(l+' '+k)}b[1].textContent=M.t('b_rules');if(b[1].scrollWidth>b[1].clientWidth+1||b[1].parentElement.scrollWidth>b[1].parentElement.clientWidth+1)bad.push(l+' rules')}
              lh.textContent=keep[0];b.forEach((e,i)=>e.textContent=keep[i+1]);return bad}""")
            ck(not bad, suf + " Pashto and English fit too", bad)
            # ---- back asks first when seated
            await A.evaluate("__tg.back()"); await A.wait_for_timeout(500); ok = await f.evaluate("!document.querySelector('#sheet').hidden&&!!document.querySelector('#sheet [data-a=leave]')"); ck(ok, suf + " back asks first when seated"); await shot(A, "w6-back-asks" + suf); await f.evaluate("document.querySelector('#sheet [data-a=shut].bt').click()"); ck(st.rooms[code]["seats"][1] is not None, "and «می‌مانم» keeps the seat")
            if not suf:
                # ---- absence: 10 minutes
                await D.context.close(); await C.context.close(); r = st.rooms[code]
                def gone(uid, secs):
                    q = next((q for q in r["seats"] + r["watch"] if q and q["uid"] == uid), None)
                    if q: q["seen"] = st.clock() - secs
                await A.wait_for_timeout(1500); wludot.tick(r, st.clock(), st.rng); gone(ids[3], 500); gone(ids[2], 601); wludot.tick(r, st.clock(), st.rng)      # no await in between: a closed phone's last question is still open in the rig
                ck(r["seats"][0] and r["seats"][0]["uid"] == ids[3] and r["seats"][2] is None, "500 s away keeps the seat, 601 s loses it", [q and q["uid"] for q in r["seats"]])
                # ---- reload while waiting, host and guest
                for pg, seat, uid in ((A, 1, ids[0]), (B, 3, ids[1])):
                    await pg.reload(); await pg.wait_for_function("typeof ME!=='undefined'&&!!ME", timeout=20000); await pg.wait_for_timeout(400); await tile(pg); ok = await until(tb(pg), "document.querySelector('.lt.lobby .yd.y%d.me')" % seat, 8); ck(ok and r["host"] == ids[0], "a reload brings table and seat back", r["host"])
                await shot(B, "w6-reload-guest")
                # ---- the host away for 500 s keeps the role
                await A.context.close(); await B.wait_for_timeout(1500); gone(ids[0], 500); wludot.tick(r, st.clock(), st.rng); ck(r["host"] == ids[0] and r["seats"][1], "the host away for 500 s keeps seat and role", r["host"])
                # an absent seat and a refused start: nobody's seat is taken
                import copy; q = copy.deepcopy(r)
                for x in q["seats"]:
                    if x and x["uid"] != ids[1]: x["seen"] = st.clock() - 500
                out = wludot._start(q, st.clock()); ck(out == "few" and [x and x["uid"] for x in q["seats"]] == [x and x["uid"] for x in r["seats"]] and q["seats"][1], "a refused start takes no seat", out, [x and x["uid"] for x in q["seats"]])
                await B.context.close()
            else:
                for x in (A, B, C, D): await x.context.close()
        for pg in P.all: ck(not quiet(pg), "no errors (%s)" % pg.uid, quiet(pg)[:3])
        st.rooms.clear(); st.where.clear(); P.all.clear()
        # ======== the start without a jump, then the board
        for wide, tall_ in ((320, 568), (390, 745)):
            u1, u2 = (5201, 5202) if wide == 320 else (5301, 5302)
            A = await P.open(u1, w=wide, h=tall_); await tile(A); f = tb(A); await f.evaluate("document.querySelector('[data-a=make]').click()"); await until(f, "document.querySelector('.lt.lobby')", 8); code = (await A.evaluate("mafiaHost.request('/wk/api/s/ld/rooms').then(r=>r.mine)"))["code"]
            await f.evaluate("document.querySelector('.yd.y1').click()"); await until(f, "document.querySelector('.yd.y1.me')", 5)
            B = await P.open(u2, "/wk/?tgWebAppStartParam=ludo_" + code, w=wide, h=tall_); await until(B, "document.querySelector('.gfr.on.ok')", 10); g = tb(B); await until(g, "document.querySelector('.lt.lobby')", 8); await g.evaluate("document.querySelector('.yd.y3').click()"); await until(f, "document.querySelector('[data-a=start]')", 5)
            before = await look(A); await f.evaluate("document.querySelector('[data-a=start]').click()"); await until(f, "document.querySelector('.rdy')", 4); during = await look(A); await shot(A, "w4-start-countdown" + ("-320" if wide == 320 else ""))
            ck(await until(A, LIVE, 14), "the board comes"); await A.wait_for_timeout(1500); game = await bd(A).evaluate("(()=>{const b=document.querySelector('.lv-bdw').getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()")
            diff = max(abs(x - y) for v in (before["bd"], during["bd"]) for x, y in zip(v, game))
            ck(diff <= 1, "%dx%d: the board is at the same place and size while waiting, counting and playing (off by %.1f px)" % (wide, tall_, diff), before["bd"], during["bd"], game)
            await shot(A, "w5-first-turn" + ("-320" if wide == 320 else "")); await B.wait_for_timeout(100)
            if wide == 320: await A.context.close(); await B.context.close(); st.rooms.clear(); st.where.clear()
        # ======== taps and the pair rule, on the running match of the 390 phones
        r = st.rooms[code]; mid = r["g"]["mid"]; l = G.load(mid); s = l["state"]; me = s["players"].index(u1); other = 1 - me; mc, oc = s["colors"][me], s["colors"][other]; F = bd(A)
        async def setpos(mine, theirs=(-1,) * 4, die=3, hits=None, turn=None, phase="move"):
            l = G.load(mid); s = l["state"]; s["tokens"] = [[-1] * 4, [-1] * 4]; s["tokens"][me], s["tokens"][other] = list(mine), list(theirs); s["hits"] = [[0] * 4, [0] * 4]; s["hits"][me] = list(hits or [0] * 4); s["gate"] = [True, True]
            s.update(turn=me if turn is None else turn, phase=phase, die=die, last_move=None, sixes=0); now = G.clock(); s["deadline"] = now + 600; s["phase_at"] = now; s["idle_at"] = now + 600; l["version"] += 1
            with G.atomic(): G.persist(l)
            G.seq += 1; await G.broadcast(); await A.wait_for_timeout(1300)
        def toks(): return G.load(mid)["state"]["tokens"][me]
        async def pin(t, seat=None):      # the middle of the pawn's head and body as laid out (not the bobbing drawing)
            return await F.evaluate("([k])=>{const e=document.querySelector('[data-token=\"'+k+'\"]'),st=document.querySelector('.lv-stage').getBoundingClientRect(),z=st.width/390,m=new DOMMatrix(e.style.transform),sc=new DOMMatrix(e.querySelector('.lv-sq').style.transform).a;return [st.x+(m.e+11)*z,st.y+(m.f+26.7-12.2*sc)*z,z,getComputedStyle(e).zIndex,e.classList.contains('mv')]}", ["%d-%d" % (me if seat is None else seat, t)])
        async def tap(x, y): await A.touchscreen.tap(x, y); await A.wait_for_timeout(900)
        async def marks(): return await F.evaluate("document.querySelectorAll('.lv-safe').length")
        async def nope(x, y, sel):
            before = toks(); await A.touchscreen.tap(x, y); await A.wait_for_timeout(60); n = await F.evaluate("(s)=>document.querySelector(s).getAnimations().filter(a=>!(a instanceof CSSAnimation)).length", sel); await A.wait_for_timeout(600); return toks() == before and n > 0
        # stack of two, only the lower one may move (the upper one is wounded the other way round)
        await setpos([52, 52, -1, -1], die=6, hits=[5, 0, 0, 0]); ck(LU.legal(G.load(mid)["state"], me)[:1] == [0] and 1 not in LU.legal(G.load(mid)["state"], me), "only the lower of two may move", LU.legal(G.load(mid)["state"], me))
        a, c = await pin(0), await pin(1); ck(abs(abs(c[0] - a[0]) - 12 * a[2]) < .6 and int(a[3]) > int(c[3]), "two on a square are 12 px apart, the one that may move on top", a, c)
        await shot(A, "p2-stack-of-two-tap"); await tap(c[0], c[1]); ck(toks()[:2] == [55, 52], "a tap on the upper one moves the lower one that may", toks())
        await setpos([8, 8, -1, -1], die=4, hits=[5, 0, 0, 0]); a = await pin(0); await tap(a[0] - 5, a[1]); ck(toks()[:2] == [10, 8], "the lower one can be chosen", toks())
        opp = ((mc * 13 + 8) - oc * 13) % 52
        await setpos([8, 30, -1, -1], [opp, -1, -1, -1], die=3); a = await pin(0); await tap(a[0], a[1]); ck(toks()[:2] == [11, 30], "an opponent's pawn on my star does not block the tap", toks())
        for t, want in ((0, [21, 21]), (1, [20, 22])):
            await setpos([20, 21, -1, -1], die=1); a = await pin(t); await tap(a[0], a[1]); ck(toks()[:2] == want, "neighbours: the tapped one moves (%d)" % t, toks())
        for mine, n, gap in (([20, 20, 20, -1], 3, 7), ([20, 20, 20, 20], 4, None)):
            await setpos(mine, die=2); xs = [(await pin(t)) for t in range(n)]; d = [round((xs[i + 1][0] - xs[i][0]) / xs[0][2], 1) for i in range(n - 1)]; ck(d == ([7, 7] if n == 3 else [5, 6, 5]), "%d on a square are spread" % n, d); await shot(A, "p3-stack-%d" % n)
        # no move possible
        await setpos([54, 20, -1, -1], die=4); a = await pin(0); b_ = await pin(2)
        ck(await nope(a[0], a[1], '[data-token="%d-0"] .lv-hop' % me), "a tap on a pawn that may not move: the small «no»")
        await setpos([20, -1, -1, -1], die=3); box = await F.evaluate("(()=>{const b=document.querySelector('.lv-bdw').getBoundingClientRect();return [b.x,b.y,b.width]})()")
        ck(await nope(box[0] + box[2] / 2, box[1] + box[2] / 2, ".lv-pd.act .lv-dx"), "a tap on the empty board: the dice shakes")
        # ---- the new rule, seen
        await setpos([3, 6, 40, -1], die=3); ck(await marks() == 0, "no mark before"); a = await pin(0); await tap(a[0], a[1]); await A.wait_for_timeout(900)
        ck(toks()[:2] == [6, 6] and await marks() == 1, "a pawn moves onto an own pawn and the stack gets the safe star", toks(), await marks()); await setpos([6, 6, 40, -1], die=2); await shot(A, "p1-pair-safe"); ck(await marks() == 1, "one mark")
        ck(await bd(B).evaluate("document.querySelectorAll('.lv-safe').length") == 1, "the opponent sees it too")
        await A.screenshot(path=OUT + "/p1-pair-safe-crop.png", clip={"x": 0, "y": 140, "width": 390, "height": 380})
        a = await pin(0); await tap(a[0], a[1]); await A.wait_for_timeout(900); ck(sorted(toks()[:2]) == [6, 8] and await marks() == 0, "one leaves: the mark is gone", toks(), await marks())
        await setpos([8, 8, 6, 6], die=2); ck(await marks() == 2, "two pairs, two marks", await marks())
        await setpos([6, 6, -1, -1], die=2, hits=[3, 3, 0, 0]); ck(await marks() == 0, "two badly wounded pawns get no mark (a star would not protect them)", await marks())
        theirs = ((mc * 13 + 10) - oc * 13) % 52
        await setpos([10, 10, -1, -1], [theirs, theirs, -1, -1], die=2); ck(await marks() == 2, "two colours on one square: a mark each", await marks()); await shot(A, "p4-two-pairs-one-square")
        # ---- the rule sheets
        await A.evaluate("__tg.back()"); await A.wait_for_timeout(900); await f.evaluate("document.querySelector('[data-a=board]')&&1"); await shot(A, "w7-back-to-game")
        for pg in (A, B): ck(not quiet(pg), "no errors (%s)" % pg.uid, quiet(pg)[:3])
        C = await P.open(5400, w=320, h=568); await tile(C); c = tb(C); await c.evaluate("document.querySelector('[data-a=guide]').click()"); await C.wait_for_timeout(500); ck(await c.evaluate("document.querySelectorAll('#sheet li').length") == 10, "ten rule lines at the table"); await shot(C, "r1-rules-320"); ck(not quiet(C), "no errors", quiet(C)[:3]); await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
