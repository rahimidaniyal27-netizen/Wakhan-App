import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
OUT = os.environ.get("OUT") or "/home/claude/agents/r28/out"; os.makedirs(OUT, exist_ok=True)
U = "http://127.0.0.1:%d" % RIG_PUB
def ck(ok, name, *x): print("OK  " if ok else "FAIL", name, *[str(v)[:200] for v in (x if not ok else ())], flush=True)
def url(uid, path="/wk/"): return U + path + "#" + urllib.parse.urlencode({"tgWebAppData": signed(uid), "tgWebAppVersion": "8.0", "tgWebAppPlatform": "ios"})
TGS = """window.__tg={back:null,shown:false,swipe:true,links:[]};window.Telegram={WebApp:{initData:new URLSearchParams(location.hash.slice(1)).get('tgWebAppData')||'',initDataUnsafe:{user:{id:%d},start_param:new URLSearchParams(location.search).get('tgWebAppStartParam')||undefined,auth_date:%d},version:'8.0',platform:'ios',ready(){},expand(){},close(){},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},onEvent(){},offEvent(){},isVersionAtLeast(){return true},BackButton:{onClick(f){__tg.back=f},offClick(f){if(__tg.back===f)__tg.back=null},show(){__tg.shown=true},hide(){__tg.shown=false}},HapticFeedback:{impactOccurred(){},notificationOccurred(){},selectionChanged(){}},disableVerticalSwipes(){__tg.swipe=false},enableVerticalSwipes(){__tg.swipe=true},openTelegramLink(u){__tg.links.push(u)},openLink(u){__tg.links.push(u)},MainButton:{hide(){},show(){},onClick(){},offClick(){},setText(){}},themeParams:{},viewportHeight:innerHeight,viewportStableHeight:innerHeight}};"""
async def br():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        async def phone(uid, path="/wk/", w=390, h=745):
            cx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, has_touch=True, is_mobile=True); await cx.add_init_script(TGS % (uid, int(time.time())))
            await cx.route("https://telegram.org/**", lambda r: r.fulfill(body="", content_type="text/javascript"))
            pg = await cx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200])); pg.on("response", lambda r: pg.errs.append((r.status, r.url[-90:])) if r.status >= 400 else None); await pg.goto(url(uid, path)); return pg
        fr = lambda pg: next((f for f in pg.frames if "/games-ui/index.html" in f.url), None)
        async def inframe(pg, js, t=20000):
            end = time.time() + t / 1000
            while time.time() < end:
                f = fr(pg)
                if f:
                    try:
                        v = await f.evaluate(js)
                        if v: return v
                    except Exception: pass
                await asyncio.sleep(.15)
            return None
        A = await phone(OWN); await A.wait_for_function("window.ME&&ME.gv", timeout=20000) if False else await A.wait_for_timeout(2500)
        gv = await A.evaluate("ME.gv"); ck(len(gv.get("ludo", "")) > 5 and len(gv.get("ui", "")) > 5, "the page knows both game folders", gv)
        await A.evaluate("go('games')"); await A.wait_for_timeout(1200)
        t = await A.evaluate("[...document.querySelectorAll('#s-games .gx-t')].map(e=>[e.innerText.replace(/\\n+/g,' | '),e.querySelector('img').naturalWidth])"); ck(len(t) == 6 and all(x[1] > 100 for x in t), "six tiles with their pictures", t); await A.screenshot(path=OUT + "/1-games.png")
        # the other games: the old page starts the one that was tapped, back leads here
        D = await phone(4003); await D.wait_for_timeout(2200); await D.evaluate("go('games')"); await D.wait_for_timeout(500); await D.evaluate("openGame('voice')"); await D.wait_for_timeout(3500); s = await D.evaluate("[location.search,document.body.innerText.slice(0,160)]"); ck("g=voice" in s[0] and "مافیا" not in s[1] and len(s[1]) > 20, "the voice room still opens in the old page", s); await D.screenshot(path=OUT + "/8-chess.png")
        await D.evaluate("render()"); await D.wait_for_timeout(300); s = await D.evaluate("[location.search,document.body.innerText.length>20]"); ck("g=voice" in s[0] and s[1], "the page drawing itself again leaves the game alone", s)
        await D.locator("#app button", has_text="برگشت").last.click(); await D.wait_for_timeout(2500); s = await D.evaluate("[location.search,typeof curTab==='function'&&curTab()]"); ck(s == ["?p=games", "games"], "back from it is the red page", s)
        # every old button for the games now leads here, and the voice room of a group is still reachable
        E = await phone(4003, "/wk/?p=arena"); await E.wait_for_timeout(2300); s = await E.evaluate("[typeof curTab==='function'&&curTab(),document.querySelectorAll('.gx-t').length]"); ck(s == ["games", 6], "the old games button opens the red games page", s)
        await E.evaluate("[...document.querySelectorAll('#s-games .row')].pop().click()"); await E.wait_for_timeout(3000); s = await E.evaluate("[location.search,document.body.innerText.slice(0,200)]"); ck("g=voice" in s[0] and "صوتی" in s[1], "the group's voice room opens", s); await E.screenshot(path=OUT + "/10-voice.png")
        # languages and small phone
        for l in ("ps", "en", "fa"):
            await D.evaluate("setLang('%s')" % l); await D.wait_for_timeout(1500); await D.evaluate("go('games')"); await D.wait_for_timeout(700); await D.screenshot(path=OUT + "/9-%s.png" % l)
            await D.set_viewport_size({"width": 320, "height": 568}); await D.wait_for_timeout(400); await D.screenshot(path=OUT + "/9-%s-320.png" % l); await D.set_viewport_size({"width": 390, "height": 745})
        for n, pg in (("A", A), ("D", D), ("E", E)): ck(not [e for e in pg.errs if "favicon" not in str(e) and "/wk/up/" not in str(e) and "/wk/motion/" not in str(e)], "no errors on phone " + n, pg.errs)
        await b.close()
async def group():
    import wgames, wpanel, wmini
    wgames.P = wpanel; wgames.APP.update(vars(B)); OUTM = []; NS = types.SimpleNamespace
    async def api(bot, m, **k): OUTM.append((m, k)); return True, {"message_id": 70 + len(OUTM)}
    async def dele(*a): OUTM.append(("_del", a))
    old, wpanel.api = wpanel.api, api; wgames.APP["_del"] = dele; wgames.APP["ME"] = B.ME
    m = NS(bot=B.BOT, chat=NS(id=CID), from_user=NS(id=5, first_name="ارشاد", last_name=None), message_id=9)
    r = [await wgames.handle_text(m, x) for x in ("لدو", "لودو بازی کنیم", "لدو")]; kb = next((k["reply_markup"] for n, k in OUTM if n == "sendMessage"), None); sent = [n for n, k in OUTM]
    ck(r == [True, False, True] and sent.count("sendMessage") == 1 and sent.count("_del") == 2, "the word «لدو» in a group: one card, the second within 30 s is only deleted", r, sent)
    js = json.dumps(kb if isinstance(kb, dict) else getattr(kb, "__dict__", str(kb)), ensure_ascii=False, default=str); ck("startapp=ludog_m1001234567" in js, "its button leads into the group's ludo", js)
    ck("ludog_m1001234567" in json.dumps(wgames.menu_page(CID, 5)[1], ensure_ascii=False, default=str), "and it stands in the games menu"); wpanel.api = old
async def both(): await main(); await group(); await br()
asyncio.run(both())
