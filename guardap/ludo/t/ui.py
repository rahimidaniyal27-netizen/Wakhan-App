"""four phones play the ported ludo with real taps: own page -> room -> board -> cut line -> end -> again"""
import asyncio, os, subprocess, sys, time, json, re
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); OUT = H + '/out/'; os.makedirs(OUT, exist_ok=True); PORT = 8792; U = 'http://127.0.0.1:%d' % PORT
SET = "async([id,code])=>{await fetch('/t/set',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,code})})}"
bad = []; n = 0
def ok(name, v, info=''):
    global n; n += 1; print(('ok   ' if v else 'FAIL ') + name, info if not v else ''); v or bad.append(name)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']); P = {}
        async def phone(u, q='', w=390, h=844):
            c = await b.new_context(viewport=dict(width=w, height=h), device_scale_factor=2, has_touch=True, is_mobile=True, permissions=['microphone']); pg = await c.new_page(); pg.errs = []
            pg.on('pageerror', lambda e: pg.errs.append('ERR ' + str(e)[:200])); pg.on('console', lambda m: pg.errs.append(m.type + ' ' + m.text[:200]) if m.type == 'error' else None)
            pg.on('response', lambda r: pg.errs.append('%d %s' % (r.status, r.url[-80:])) if r.status >= 400 else None)
            await pg.goto(U + '/?u=%d%s' % (u, q)); P[u] = pg; await pg.wait_for_function('window.frames.length>0'); return pg
        fr = lambda u: P[u].frames[1]
        for u in (2, 3, 1): await phone(u); await asyncio.sleep(.7)
        await phone(5)                                                              # somebody from another group
        await fr(1).wait_for_selector('[data-friend]'); await asyncio.sleep(.6); await P[1].screenshot(path=OUT + '1-page.png'); ok('friend from my private chats is offered', await fr(1).locator('[data-friend="2"]').count() == 1); ok('nobody unknown is offered', await fr(1).locator('[data-friend]').count() == 1, await fr(1).locator('[data-friend]').count())
        await fr(1).tap('[data-create]'); await fr(1).wait_for_selector('.f22'); await asyncio.sleep(.6); await P[1].screenshot(path=OUT + '2-create.png')
        t = await fr(1).inner_text('body'); ok('no word about coins while creating', 'سکه' not in t and 'ژتون' not in t, t[:200]); await fr(1).tap('[data-turn="60"]'); await asyncio.sleep(.5)
        await fr(2).wait_for_selector('[data-join]', timeout=6000); ok('people of my group see the open room', True); await P[2].screenshot(path=OUT + '3-open-rooms.png')
        await asyncio.sleep(.5); ok('strangers do not see it', await fr(5).locator('[data-join]').count() == 0)
        await fr(2).tap('[data-join]'); await fr(2).wait_for_selector('.f46'); await asyncio.sleep(.4)
        await fr(1).tap('[data-data-link]') if await fr(1).locator('[data-data-link]').count() else None
        tok = await P[1].evaluate("async()=>{const m=api.snapshot.id;const r=await api.rpc('link',{match:m});return r.url}"); ok('link opens the bot', tok.startswith('https://t.me/WakhanGuardBot?startapp=ludo_') and len(tok.split('=')[1]) <= 64, tok)
        await P[3].evaluate("t=>api.joinLink(t)", tok.split('ludo_')[1]); await fr(3).wait_for_selector('.f46'); await asyncio.sleep(.8); await P[1].screenshot(path=OUT + '4-room.png'); await P[3].screenshot(path=OUT + '5-guest.png')
        t = await fr(3).inner_text('body') + await fr(1).inner_text('body'); ok('no word about coins in the room', 'سکه' not in t, t[:300]); ok('says چت, not گپ', 'گپ' not in t)
        await fr(2).fill('[data-chat-input]', 'سلام به همه'); await fr(2).press('[data-chat-input]', 'Enter'); await asyncio.sleep(2.6); ok('chat arrives', 'سلام به همه' in await fr(1).inner_text('body'))
        await fr(1).tap('[data-start]'); await fr(1).wait_for_selector('.lv-tk', state='attached', timeout=20000); await asyncio.sleep(1.5); await P[1].screenshot(path=OUT + '6-board.png')
        mid = await P[1].evaluate('api.snapshot.id'); await P[1].evaluate(SET, [mid, "import random;g.rng=random.Random(5);s['seed']=None;s['tokens']=[[10,24,-1,-1],[3,17,-1,-1],[30,8,-1,-1]]"])
        rolls = moves = 0; t0 = time.time()
        while time.time() - t0 < 75 and moves < (4 if len(sys.argv) > 1 else 22):
            for u in (1, 2, 3):
                s = await P[u].evaluate("(()=>{const v=api.snapshot;return v&&v.state?[v.state.turn===v.seat,v.state.phase]:null})()")
                if s and s[0]:
                    if s[1] == 'roll':
                        for d in await fr(u).locator('.lv-dx').all(): await d.dispatch_event('click')
                        rolls += 1
                    else:
                        m = fr(u).locator('.lv-tk.mv')
                        if await m.count(): await m.first.dispatch_event('click'); moves += 1
            await asyncio.sleep(.35)
        ok('rolled and moved by tapping', moves >= (3 if len(sys.argv) > 1 else 15), (rolls, moves)); await P[1].screenshot(path=OUT + '7-played.png')
        same = False
        for _ in range(40):                                                         # moves go on by themselves: look until one moment shows the same version on all three
            v = [json.loads(await P[u].evaluate("JSON.stringify([api.snapshot.version,api.snapshot.state.tokens])")) for u in (1, 2, 3)]
            if len({x[0] for x in v}) == 1: same = len({json.dumps(x[1]) for x in v}) == 1; break
            await asyncio.sleep(.1)
        ok('all three phones show the same', same, v)
        # the line breaks for one player and comes back
        await P[2].context.set_offline(True); await asyncio.sleep(5); await P[2].context.set_offline(False); await asyncio.sleep(3)
        a, c = await P[1].evaluate("JSON.stringify(api.snapshot.state.tokens)"), await P[2].evaluate("JSON.stringify(api.snapshot.state.tokens)"); ok('after 5 s without network the phone is up to date', a == c, (a, c)); ok('nobody was thrown out', await P[1].evaluate('api.snapshot.members.every(m=>!m.left)'))
        # the end: first and second place are decided
        await P[1].evaluate(SET, [mid, "s['turn']=0;s['phase']='move';s['die']=1;s['sixes']=0;s['tokens']=[[56,56,56,55],[10,-1,-1,-1],[20,-1,-1,-1]];s['gate']=[True]*3;s['hits']=[[0]*4]*3;s['deadline']=g.clock()+50;s['finished']=[];s['kills']=[3,1,0]"]); await asyncio.sleep(1.2)
        await fr(1).locator('.lv-tk.mv').first.dispatch_event('click'); await asyncio.sleep(2.5)
        await P[1].evaluate(SET, [mid, "s['turn']=1;s['phase']='move';s['die']=1;s['tokens'][1]=[56,56,56,55];s['hits']=[[0]*4]*3;s['deadline']=g.clock()+50"]); await asyncio.sleep(1.2); await fr(2).locator('.lv-tk.mv').first.dispatch_event('click')
        await fr(1).wait_for_selector('[data-winner]', timeout=9000); await asyncio.sleep(1.2); await P[1].screenshot(path=OUT + '8-result.png'); t = await fr(1).inner_text('body'); ok('result: winner, no coins', 'تو بردی' in t and 'سکه' not in t, t[:300])
        await fr(1).tap('[data-rematch-propose]'); await fr(2).wait_for_selector('[data-rematch-accept]', timeout=6000); await fr(2).tap('[data-rematch-accept]'); await fr(3).wait_for_selector('[data-rematch-decline]'); await fr(3).tap('[data-rematch-decline]'); await fr(1).wait_for_selector('.f46[data-view="room"], .f22', timeout=5000); await asyncio.sleep(.8); await P[1].screenshot(path=OUT + '9-again.png'); ok('again with those who want', await P[1].evaluate('api.snapshot.count') == 2)
        # leaving: sheet, then back to the red page
        await fr(2).tap('[data-leave]'); await fr(2).wait_for_selector('[data-leave-confirm]:not([disabled])'); await P[2].screenshot(path=OUT + '10-leave.png'); t = await fr(2).inner_text('body'); ok('leave sheet without coins', 'سکه' not in t); await fr(2).tap('[data-leave-confirm]'); await asyncio.sleep(1)
        for u in (1, 2, 3, 5): ok('phone %d without errors' % u, not [e for e in P[u].errs if e.startswith('ERR') or re.match(r'\d+ ', e) and 'favicon' not in e and '/action' not in e], P[u].errs[:6])
        for l in ('en', 'ps'):
            pg = await phone(4, '&l=' + l); await fr(4).wait_for_selector('[data-create]'); await asyncio.sleep(.5); await pg.screenshot(path=OUT + 'l-%s-1.png' % l); await fr(4).tap('[data-create]'); await fr(4).wait_for_selector('.f22'); await asyncio.sleep(.8); await pg.screenshot(path=OUT + 'l-%s-2.png' % l); t = await fr(4).inner_text('body'); 
            left = sorted({x.strip() for x in t.split('\n') if re.search('[\u0600-\u06ff]', x)}) if l == 'en' else []; print(l, 'still Dari:', left); ok('language ' + l, not left or left == ['لیلا'], left); await P[4].evaluate("api.rpc('action',{match:api.snapshot.id,version:api.snapshot.version,action:{type:'leave'}})"); await pg.close()
        for w, hh in ((320, 568), (430, 932)):
            pg = await phone(4, '', w, hh); await fr(4).wait_for_selector('[data-create]'); await asyncio.sleep(.4); o = await fr(4).evaluate('document.documentElement.scrollWidth-innerWidth'); ok('%d wide: nothing sticks out' % w, o <= 0, o); await pg.close()
        await b.close()
srv = subprocess.Popen([sys.executable, H + '/dev.py', str(PORT)], stdout=open(H + '/ui.log', 'w'), stderr=subprocess.STDOUT); time.sleep(1.8)
try: asyncio.run(main())
finally: srv.terminate(); srv.wait()
print(open(H + '/ui.log').read()[-1500:]); print('checks', n, 'bad', bad)
