"""red page rev 28 with the stub of the mafia page and the real server: tile, frame, host interface, back, closing, links, running card, one game at a time, groups"""
import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
ACTIVE0 = B.active
OPEN = "[...document.querySelectorAll('.gfr')].length"
STATE = "[__tg.shown,__tg.swipe,document.querySelectorAll('.gfr').length,typeof mafiaHost,document.documentElement.classList.contains('inr'),curTab(),!!MAF]"
async def tile(pg, k="mafia"): await pg.evaluate("go('games')"); await pg.wait_for_timeout(250); await pg.evaluate("document.querySelector('.gx-t.%s').click()" % k)
async def play(P):
    A = await P.open(OWN); gv = await A.evaluate("ME.gv"); ck(re.fullmatch("m[0-9a-f]{9}", gv.get("mafia", "")) and gv.get("ludo") and gv.get("ui"), "the page knows the versions of all three folders", gv)
    base = await A.evaluate("[__tg.n,__tg.ears()]")
    # ---- opening
    await A.evaluate("go('games')"); await A.wait_for_timeout(500); t = await A.evaluate("document.querySelector('.gx-t.mafia').innerText"); ck("4 تا 16 نفر" in t, "the tile says 4 to 16 people", t)
    await A.evaluate("$('s-games').style.paddingBottom='700px',scrollTo(0,30)"); y0 = await A.evaluate("scrollY"); ck(y0 == 30, "(the games page is scrolled a little)", y0); t0 = time.time(); await A.evaluate("document.querySelector('.gx-t.mafia').click();document.querySelector('.gx-t.mafia').click();document.querySelector('.gx-t.ludo').click()"); one = await A.evaluate(OPEN + "+' '+!!LUDO")
    ck(one == "1 false", "three quick taps on two tiles open one frame", one)
    ck(await until(A, "document.querySelector('.gfr.on.ok')", 5), "the frame comes when the page says ready()"); dt = time.time() - t0; ck(dt < 1.5, "sooner than 1.5 s", dt); await A.wait_for_timeout(450)
    s = await A.evaluate("(()=>{const b=document.querySelector('.gfr'),f=b.querySelector('iframe'),r=b.getBoundingClientRect(),c=getComputedStyle(b);return [f.getAttribute('src'),f.allow,c.position,Number(c.zIndex),c.backgroundColor,c.opacity,[r.left,r.top,r.width,r.height],document.elementFromPoint(195,300)===f,document.elementFromPoint(195,740)===f]})()")
    ck(s[0] == "/wk/gs/mafia/%s/index.html" % gv["mafia"] and s[1] == "microphone; autoplay" and s[2] == "fixed" and s[3] > 910 and s[4] == "rgb(0, 0, 0)" and s[5] == "1" and s[6] == [0, 0, 390, 745] and s[7] and s[8], "frame: address, permissions, fixed, on top of everything, black, whole screen", s)
    s = await A.evaluate(STATE); ck(s == [True, False, 1, "object", True, "games", True], "Telegram's back button is there, swipe to close is off", s)
    s = await A.evaluate("[scrollY,document.documentElement.scrollHeight<=innerHeight,(scrollTo(0,99),scrollY)]"); ck(s == [0, True, 0], "the page behind cannot scroll", s); await A.screenshot(path=OUT + "/h1-frame.png")
    # ---- what the page gets
    s = await inside(A, "(()=>{const H=parent.mafiaHost;return {v:H.v,full:H.full,me:H.me,lang:H.lang,bot:H.bot,start:H.start,f:['request','ready','close','back','share','haptic'].map(k=>typeof H[k]).join(),safe:[H.safe.top,H.safe.bottom],keys:Object.keys(H).sort().join()}})()")
    ck(s and s["v"] == 1 and s["full"] is True and s["me"]["uid"] == OWN and s["me"]["name"] and re.fullmatch(r"/wk/mp/\d+/[0-9a-f]+", s["me"]["pic"]) and s["lang"] == "fa" and s["bot"] == "WakhanGuardBot" and s["start"] == {} and s["f"] == ",".join(["function"] * 6) and s["safe"] == [0, 0]
       and s["keys"] == "back,bot,close,full,haptic,lang,me,ready,request,safe,share,start,v", "the whole host interface is there", s)
    await inside(A, "(S.make(),1)"); code = await inside(A, "S.v&&S.v.code"); ck(bool(re.fullmatch("[A-HJ-KM-NP-Z2-9]{6}", code or "")), "the page makes a room through request()", code)
    await inside(A, "(S.share(),H.haptic('success'),H.haptic('heavy'),H.haptic('select'),1)"); s = await A.evaluate("[__tg.links.pop(),__tg.hap.slice(-3)]"); q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(s[0]).query))
    ck(s[0].startswith("https://t.me/share/url?") and q["url"] == "https://t.me/WakhanGuardBot?startapp=mafia_" + code and q["text"] == "بیا مافیا بازی کنیم" and s[1] == ["n:success", "heavy", "sel"], "share() and haptic()", s)
    s = await inside(A, "(async()=>{const o=[];for(const [p,b] of [['/wk/api/s/mf/act',{code:'ZZZZZZ',a:{do:'leave'}}],['/wk/api/s/mf/rooms',undefined]]){try{const r=await H.request(p,b);o.push(r.ok+':'+(r.err||''))}catch(e){o.push(e.message)}}return o})()"); ck(s == ["false:no_room", "true:"], "request(): sending and asking", s)
    # ---- Telegram's back button
    await inside(A, "(S.layer(),1)"); r = await A.evaluate("__tg.back()"); s = [await inside(A, "document.querySelectorAll('.lay').length===0"), await A.evaluate(OPEN)]; ck(r == 1 and s == [True, 1], "back first asks the page", r, s)
    # ---- closing: nothing stays
    # Telegram's own safe edges: above only in full screen (otherwise Telegram's bar is there), below always
    s = [await A.evaluate("(()=>{const r=document.documentElement.style;r.setProperty('--tg-safe-area-inset-top','47px');r.setProperty('--tg-content-safe-area-inset-top','46px');r.setProperty('--tg-safe-area-inset-bottom','34px');Telegram.WebApp.isFullscreen=%s;const o=[mafiaHost.safe.top,mafiaHost.safe.bottom];for(const k of ['top','bottom'])r.removeProperty('--tg-safe-area-inset-'+k);r.removeProperty('--tg-content-safe-area-inset-top');delete Telegram.WebApp.isFullscreen;return o})()" % x) for x in ("false", "true")]; ck(s == [[0, 34], [93, 34]], "safe edges of Telegram", s)
    ck(await inside(A, "S.mic()") == "live", "the microphone runs in the frame"); await A.evaluate("window.__tr=document.querySelector('.gfr iframe').contentWindow.S.st.getAudioTracks()[0];window.__S=document.querySelector('.gfr iframe').contentWindow.S")
    await A.wait_for_timeout(1300); n0 = len([r for r in A.reqs if "/mf/state" in r[2]]); s = await A.evaluate("[__tg.n,__tg.ears()]"); ck(s[0] == base[0] + 4 and s[1] == base[1] + 1, "listeners while it is open: two of the window, two of the visible part, one of Telegram", base, s)
    A.gone.clear(); await A.evaluate("__tg.back()"); await A.wait_for_timeout(60); mid = await A.evaluate("[getComputedStyle(document.querySelector('.gfr')||document.body).opacity,document.documentElement.classList.contains('inr'),scrollY]"); await A.wait_for_timeout(400)
    await A.evaluate("$('s-games').style.paddingBottom='',scrollTo(0,0)"); ck(0 < float(mid[0]) < 1 and mid[1] is False and mid[2] == y0, "it fades, and the games page stands behind it at its old place", mid, y0)
    s = await A.evaluate(STATE); ck(s == [False, True, 0, "undefined", False, "games", False], "after closing: no frame, no mafiaHost, no back button, swipe on again", s)
    s = await A.evaluate("[__tg.n,__tg.ears(),__tg.nb]"); ck(s == base + [0], "all its listeners are gone", base, s); s = await A.evaluate("__tr.readyState"); ck(s == "ended", "the microphone has stopped", s)
    ck(any("/mf/state" in x for x in A.gone), "the waiting question to the server was broken off", A.gone); await A.wait_for_timeout(2500); n1 = len([r for r in A.reqs if "/mf/state" in r[2]]); ck(n1 == n0, "nothing asks for the room any more", n0, n1)
    # ---- the card
    s = await A.evaluate("[...document.querySelectorAll('.gx-run')].map(e=>e.className+'|'+e.innerText.replace(/\\n+/g,' | '))"); ck(len(s) == 1 and "maf" in s[0] and "بازی مافیا منتظر است" in s[0] and "برگرد به بازی" in s[0], "the waiting room is a card on top", s); await A.screenshot(path=OUT + "/h2-card.png")
    await A.evaluate("document.querySelector('.gx-run.maf').click()"); ck(await inside(A, "H.start.c===%s&&S.v&&S.v.code===%s" % (json.dumps(code), json.dumps(code))), "the card leads back into that room", await inside(A, "H.start")); await A.wait_for_timeout(300)
    # ---- links: a room, and the button of a group
    F = [await P.open(4001 + i, "/wk/?tgWebAppStartParam=mafia_" + code) for i in range(4)]
    ok = [bool(await inside(p, "S.v&&S.v.code===%s&&H.start.c===%s" % (json.dumps(code), json.dumps(code)))) for p in F]; tabs = [await p.evaluate("curTab()") for p in F]; ck(ok == [True] * 4 and tabs == ["games"] * 4, "the link mafia_<CODE> opens the games page and that room for four others", ok, tabs)
    async def sit(p, n):      # the engine may already have given a place (older rule) or not (audience first)
        return await inside(p, "(async()=>{if(S.v.me===%d)return 'ok';const r=await S.sit(%d);return r.ok?'ok':r.err})()" % (n, n))
    for i, p in enumerate(F): await sit(p, 5 + i)
    r = await inside(A, "S.act({do:'start'}).then(r=>r.ok?'ok':r.err)"); ck(r == "ok", "the game starts", r); await A.wait_for_timeout(600)
    R = [await inside(p, "S.v&&S.v.phase!=='lobby'&&S.v.mine.role") for p in F]; ck(all(R) and len(set(R)) >= 3, "everybody sees the own card, news travel through request()", R)
    await A.evaluate("__tg.back()"); await A.wait_for_timeout(900); s = await A.evaluate("(document.querySelector('.gx-run.maf')||{}).innerText||''"); ck("بازی مافیا جریان دارد" in s, "the running game is a card on top", s); await A.screenshot(path=OUT + "/h3-running.png")
    A2 = await P.open(OWN, "/wk/?p=games"); await A2.wait_for_timeout(700); s = await A2.evaluate("(document.querySelector('.gx-run.maf')||{}).innerText||''"); ck("جریان دارد" in s, "after opening the app again it is offered too", s)
    await A2.evaluate("document.querySelector('.gx-run.maf').click()"); await inside(A2, "S.v&&S.v.code"); await inside(A2, "(S.leave(),1)"); await A2.wait_for_timeout(900); s = await A2.evaluate("[%s,document.querySelectorAll('.gx-run').length]" % OPEN); ck(s == [0, 0], "whoever leaves the game and closes sees no card any more", s)
    for p in F: await inside(p, "(S.leave(),1)")
    await F[0].wait_for_timeout(900); s = [await p.evaluate("[%s,document.querySelectorAll('.gx-run').length]" % OPEN) for p in F]; ck(s == [[0, 0]] * 4, "the others too", s)
    # a finished game is no running game
    await A.evaluate("MRES=null"); await A.route("**/wk/api/s/mf/rooms", lambda r: r.fulfill(json={"ok": True, "rooms": [], "mine": {"code": "ABCDEF", "n": 5, "phase": "over", "started": True}})); await A.evaluate("go('games')"); await A.wait_for_timeout(500); s = await A.evaluate("document.querySelectorAll('.gx-run').length"); ck(s == 0, "a finished game gives no card", s); await A.unroute("**/wk/api/s/mf/rooms")
    C = str(abs(CID)); G1 = await P.open(4001, "/wk/?tgWebAppStartParam=mafiag_m" + C); s = await inside(G1, "S.v&&[H.start.g,typeof H.start.g,S.v.chat]"); ck(s == [CID, "number", CID], "the button of a group opens the game for that group", s)
    G2 = await P.open(4002, "/wk/?tgWebAppStartParam=mafiag_m" + C); s = [await inside(G2, "S.v&&S.v.code"), await inside(G1, "S.v.code")]; ck(s[0] and s[0] == s[1], "the second one of the group lands in the same room", s)
    for bad in ("mafia_abcdef", "mafia_ABCDE", "mafia_ABCDEO1", "mafiag_100123456"):
        async with aiohttp.ClientSession() as cs:
            async with cs.get(U + "/wk/?tgWebAppStartParam=" + bad) as r: t = await r.text()
        ck("Wakhan Panel" not in t, "no link of ours: " + bad)
    for p in (G1, G2): await inside(p, "(S.leave(),1)")
    # ---- one game at a time: a ludo that waits in the background makes room
    D = await P.open(4003); await tile(D, "ludo"); await until(D, "document.body.classList.contains('wk-games-open')&&LUDO.api"); await D.wait_for_timeout(1500); await D.evaluate("LUDO.api.rpc('create',{game:'ludo',public:false}).then(r=>r.id)"); await D.wait_for_timeout(500); await D.evaluate("__tg.back()"); await D.wait_for_timeout(700)
    s = await D.evaluate("[!!LUDO,document.querySelectorAll('.wk-games-frame').length]"); await D.evaluate("document.querySelector('.gx-t.mafia').click()"); await until(D, "document.querySelector('.gfr.on.ok')"); s2 = await D.evaluate("[!!LUDO,document.querySelectorAll('.wk-games-frame').length,document.querySelectorAll('iframe').length]"); ck(s == [True, 1] and s2 == [False, 0, 1], "a ludo in the background goes before the mafia comes", s, s2)
    await D.evaluate("mafiaHost.close()"); await D.wait_for_timeout(900); s = await D.evaluate("[...document.querySelectorAll('.gx-run')].map(e=>e.className)"); ck(s == ["gx-run lud"], "its room is still offered", s)
    await D.evaluate("document.querySelector('.gx-run.lud').click()"); ck(await until(D, "document.body.classList.contains('wk-games-open')&&LUDO.api&&LUDO.api.snapshot"), "and the ludo goes on"); await D.wait_for_timeout(600); await D.evaluate("__tg.back()"); await D.wait_for_timeout(500)
    # both cards
    await D.evaluate("document.querySelector('.gx-t.mafia').click()"); await inside(D, "S.done&&(S.make(),1)"); await inside(D, "S.v&&S.v.code"); await D.evaluate("mafiaHost.close()"); await D.wait_for_timeout(900); s = await D.evaluate("[...document.querySelectorAll('.gx-run')].map(e=>e.className)"); ck(s == ["gx-run maf", "gx-run lud"], "both games waiting: two cards", s); await D.wait_for_timeout(300); await D.screenshot(path=OUT + "/h4-both.png")
    # ---- a page that never says ready()
    Q = await P.open(4004, silent=True); await tile(Q); t0 = time.time(); await until(Q, "document.querySelector('.gfr.on')", 4); dt = time.time() - t0; await Q.wait_for_timeout(300); s = await Q.evaluate("[document.querySelector('.gfr').className,getComputedStyle(document.querySelector('.gfr u')).display]"); ck(1.2 < dt < 2.2 and s == ["gfr on", "block"], "without ready() it comes after 1.5 s, with a sign that it is loading", dt, s); await Q.screenshot(path=OUT + "/h5-loading.png")
    await Q.evaluate("__tg.back()"); await Q.wait_for_timeout(400); s = await Q.evaluate(STATE); ck(s[:4] == [False, True, 0, "undefined"], "back works before ready() too", s)
    await tile(Q); await Q.wait_for_timeout(9000); s = await Q.evaluate(OPEN); await Q.wait_for_timeout(4200); s2 = await Q.evaluate("[%s,$('toast').className,$('toast').textContent]" % OPEN); ck(s == 1 and s2[0] == 0 and "on" in s2[1], "a page that stays silent for 12 s after loading is closed with a word", s, s2)
    # a file that is not there
    X = await P.open(4005); await X.evaluate("ME.gv.mafia='mxxxxxxxxx'"); X.errs.clear(); 
    async with aiohttp.ClientSession() as cs:      # asked at the bot itself: the stand-in proxy of the rig drops these headers
        async def head(v):
            async with cs.get("http://127.0.0.1:%d/wk/gs/mafia/%s/index.html" % (RIG_WEB, v)) as z: return [z.status, z.headers.get("Cache-Control"), z.headers.get("Content-Type")]
        r, r2 = await head("mxxxxxxxxx"), await head(gv["mafia"])
    ck(r[:2] == [200, "no-store"] and "immutable" in r2[1] and r2[2] == "text/html; charset=utf-8", "files: kept for a month only under the right version", r, r2)
    s = await X.evaluate("Promise.all(['a/table.webp','stub.js','VERSION','nothing.html','../ludo/VERSION','..%2f..%2f..%2fbot.py','%2e%2e/%2e%2e/%2e%2e/.env','..%2f..%2fmini.html','%2e%2e%2f%2e%2e%2fdata%2fpricing.json','..%2fludo%2fhost.js'].map(f=>fetch('/wk/gs/mafia/x/'+f).then(r=>r.status)))"); ck(s == [200, 200] + [404] * 8, "only files of the folder are given out", s); X.errs.clear()
    # ---- the page behind stays usable
    await X.evaluate("ME.gv.mafia=%s" % json.dumps(gv["mafia"])); await tile(X); await until(X, "document.querySelector('.gfr.on.ok')"); await X.keyboard.press("Escape"); await X.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))"); s = await X.evaluate("__tg.shown"); ck(s is True, "the Escape key does not take the back button away", s); await inside(X, "(H.close(),H.close(),1)"); await X.wait_for_timeout(400)
    await X.evaluate("go('home')"); s = await X.evaluate("[curTab(),getComputedStyle(document.querySelector('.dock')).display]"); ck(s == ["home", "block"], "after it the other pages work", s)
    for i, p in enumerate(P.all): ck(not quiet(p), "no errors on phone %d" % i, quiet(p))
async def looks(P):
    """three languages, two phones; the server's own running game"""
    L = await P.open(4006); await tile(L); await inside(L, "S.done&&(S.make(),1)"); await inside(L, "S.v&&S.v.code"); await L.evaluate("mafiaHost.close()"); await L.wait_for_timeout(500)
    for l, w1, w2 in (("ps", "د مافیا لوبه په تمه ده", "4 تر 16 کسان"), ("en", "Mafia is waiting", "4–16 players"), ("fa", "بازی مافیا منتظر است", "4 تا 16 نفر")):
        await L.evaluate("setLang('%s')" % l); await until(L, "LANG==='%s'" % l); await L.evaluate("go('games')"); await L.wait_for_timeout(700)
        for w, h in ((390, 745), (320, 568)):
            await L.set_viewport_size({"width": w, "height": h}); await L.wait_for_timeout(350); s = await L.evaluate("[document.querySelector('.gx-run.maf').innerText,document.querySelector('.gx-t.mafia').innerText,document.documentElement.scrollWidth<=innerWidth,[...document.querySelectorAll('.gx-run.maf b,.gx-run.maf p,.gx-run.maf .go')].every(e=>{const r=e.getBoundingClientRect(),c=e.closest('.gx-run').getBoundingClientRect();return r.left>=c.left&&r.right<=c.right&&r.bottom<=c.bottom}),document.querySelector('.gx-run.maf b').getClientRects().length===1&&document.querySelector('.gx-run.maf b').offsetHeight<30]")
            ck(w1 in s[0] and w2 in s[1] and s[2] and s[3] and s[4], "%s %dx%d: card and tile in this language, one line, nothing sticks out" % (l, w, h), s); await L.screenshot(path=OUT + "/l-%s-%d.png" % (l, w))
        await L.set_viewport_size({"width": 390, "height": 745}); await L.evaluate("document.querySelector('.gx-run.maf').click()"); s = await inside(L, "S.v&&H.lang"); ck(s == l, "the page gets the language " + l, s); await L.evaluate("mafiaHost.close()"); await L.wait_for_timeout(400)
    ck(not quiet(L), "no errors in three languages", quiet(L))
async def group():
    import wgames, wpanel, wmini
    wgames.P = wpanel; wgames.APP.update(vars(B)); OUTM = []; NS = types.SimpleNamespace
    async def api(bot, m, **k): OUTM.append((m, k)); return True, {"message_id": 70 + len(OUTM)}
    async def dele(*a): OUTM.append(("_del", a))
    old, wpanel.api = wpanel.api, api; wgames.APP["_del"] = wpanel.APP["_del"] = dele; wgames.APP["ME"] = B.ME
    def msg(cid, tx): return NS(bot=B.BOT, chat=NS(id=cid, type="supergroup"), from_user=NS(id=5, first_name="ارشاد <b>", last_name=None, is_bot=False), message_id=9, text=tx, reply_to_message=None, sender_chat=None, photo=None, sticker=None, entities=None)
    async def say(tx, cid=CID, n0=0): n = len(OUTM); r = await wpanel.handle_text(msg(cid, tx)); return r, [(a, k) for a, k in OUTM[n:]]
    r, o = await say("مافیا"); k = [x for x in o if x[0] == "sendMessage"]; ck(r is True and len(k) == 1 and [x[0] for x in o] == ["_del", "sendMessage"], "the word «مافیا» in a group: the word goes, one card comes", r, o)
    t, b = k[0][1]["text"], k[0][1]["reply_markup"]["inline_keyboard"]; ck(t == '🕵️ <b>مافیا</b>\n\n<a href="tg://user?id=5">ارشاد b</a> شما را به بازی مافیا دعوت می‌کند.\n4 تا 16 نفر · با صدا و چت', "text of the card", repr(t))
    ck(len(b) == 1 and b[0][0]["text"] == "ورود به بازی" and b[0][0]["url"] == "https://t.me/WakhanGuardBot?startapp=mafiag_m%d" % abs(CID), "its button leads into the group's mafia", b); mid = wgames.MCARD[CID]
    r, o = await say("بازی مافیا"); ck(r is True and [x[0] for x in o] == ["_del"], "again within 30 s: the word goes, no second card", r, o)
    wgames.RATE.clear(); r, o = await say("  بازی\u200c مافیا "); ck(r is True and [x[0] for x in o] == ["_del", "deleteMessage", "sendMessage"] and o[1][1]["message_id"] == mid, "«بازی مافیا» later: the older card is taken away", r, o)
    for w in ("/mafia", "Mafia", "/mafia@WakhanGuardBot", "!مافیا"): wgames.RATE.clear(); r, o = await say(w); ck(r is True and "sendMessage" in [x[0] for x in o], "also: " + w, r, o)
    for w in ("مافیا کیست", "بیا مافیا بازی کنیم", "بازی مافیا؟", "مافیاها"): wgames.RATE.clear(); r, o = await say(w); ck(not r and not o, "only talk: " + w, r, o)
    wgames.RATE.clear(); r, o = await say("لدو"); ck(r is True and "ludog_m" in str(o), "the ludo's word works beside it", r, o)
    rows = wgames.menu_page(CID, 5)[1]["inline_keyboard"]; ck([x["text"] for x in rows[0]] == ["مافیا · 4 تا 16 نفر"] and "mafiag_m" in rows[0][0]["url"] and [x["text"] for x in rows[1]] == ["لدو · 2 تا 4 نفر"], "the games menu begins with the mafia, then the ludo", rows[:3])
    r, o = await say("بازی"); ck(r is True and "mafiag_m" in str(o), "«بازی» opens that menu", r, str(o)[:200])
    # the premium emoji: only when the pack has it, plain otherwise
    ic, wpanel.APP["icon_ids"] = wpanel.APP.get("icon_ids"), lambda: {"mafia": "5368324170671202286"}; wgames.RATE.clear(); r, o = await say("مافیا"); k = next(x for x in o if x[0] == "sendMessage")[1]; ck(k["text"].startswith('<tg-emoji emoji-id="5368324170671202286">🕵️</tg-emoji> <b>مافیا</b>') and k["reply_markup"]["inline_keyboard"][0][0]["icon_custom_emoji_id"] == "5368324170671202286", "with the emoji of our pack", k); wpanel.APP["icon_ids"] = ic
    # not here: games switched off, group without protection, mafia not installed
    g = B.group(CID); g["s"]["games"] = 0; B.save(g); wgames.RATE.clear(); r, o = await say("مافیا"); ck(not r and not o, "games switched off in this group: nothing", r, o); g = B.group(CID); g["s"]["games"] = 1; B.save(g)
    act = wpanel.APP["active"]; wpanel.APP["active"] = wgames.APP["active"] = ACTIVE0; X = -1009990001; g = B.group(X); g["paid_until"] = int(time.time()) - 99999; g["trial"] = 1; B.save(g); wgames.RATE.clear(); r, o = await say("مافیا", X); ck(not ACTIVE0(B.group(X)) and not r and not o, "a group that is not guarded: nothing", ACTIVE0(B.group(X)), r, o)
    g = B.group(CID); r, o = await say("مافیا"); ck(ACTIVE0(g) and r is True and o, "a guarded one beside it: the card", ACTIVE0(g), r); wpanel.APP["active"] = wgames.APP["active"] = act
    v = wmini.GAMES_V.pop("mafia"); wgames.RATE.clear(); r, o = await say("مافیا"); m = str(wgames.menu_page(CID, 5)[1]); ck(not r and not o and "mafiag" not in m and "ludog" in m, "without the new mafia: no word, no button, the ludo stays", r, o); wmini.GAMES_V["mafia"] = v
    # the texts of the bot's own menu
    import wmenu; s = open(wmenu.__file__, encoding="utf-8").read(); ck("4 تا 16 نفر، نقش مخفی" in s and "4 تر 16 کسان، پټ رول" in s and "4–16 players, secret roles" in s and not re.search("<b>(مافیا|Mafia)</b> 4( تا | تر |–)15", s), "the bot's menu says 16 in all three languages")
    wpanel.api = old
async def both():
    await main(); W = os.environ.get("PART", "group play looks")      # parts to run (mut.py runs only the one that has to notice)
    if "group" in W: await group()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await chrome(p)
        if "play" in W: await play(Phones(b))
        if "looks" in W: await looks(Phones(b))
        await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(both())
