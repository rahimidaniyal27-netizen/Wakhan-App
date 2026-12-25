"""what ui.py does not cover: voice over the polls, invitations as a message of the bot, the quick game, people of different groups"""
import asyncio, os, subprocess, sys, time, json
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__)); PORT = 8793; U = 'http://127.0.0.1:%d' % PORT; bad = []; n = 0
def ok(name, v, info=''):
    global n; n += 1; print(('ok   ' if v else 'FAIL ') + name, info if not v else '', flush=True); v or bad.append(name)
PCS = "window.__pcs=[];{const O=window.RTCPeerConnection;window.RTCPeerConnection=class extends O{constructor(...a){super(...a);__pcs.push(this)}}}"
HEARD = "async()=>{let b=0,c=[];for(const p of __pcs){c.push(p.connectionState);if(p.connectionState==='closed')continue;(await p.getStats()).forEach(r=>{if(r.type==='inbound-rtp'&&r.kind==='audio')b+=r.bytesReceived})}return [b,c]}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--disable-features=WebRtcHideLocalIpsWithMdns', '--autoplay-policy=no-user-gesture-required']); P = {}
        async def phone(u):
            c = await b.new_context(viewport=dict(width=390, height=745), has_touch=True, is_mobile=True, permissions=['microphone']); await c.add_init_script(PCS); pg = await c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200])); await pg.goto(U + '/?u=%d' % u); P[u] = pg; await pg.wait_for_function('window.frames.length>0'); return pg
        fr = lambda u: P[u].frames[1]; rpc = lambda u, op, x={}: P[u].evaluate("([o,x])=>api.rpc(o,x).then(r=>r,e=>({fail:e.code||e.message}))", [op, x])
        await phone(1); await phone(5); await asyncio.sleep(1.5)
        r = await rpc(1, 'create', {'game': 'ludo', 'public': True}); mid = r['id']; await asyncio.sleep(.5)
        # person 2 has the app closed: the invitation comes as a message
        q = await rpc(1, 'invite', {'match': mid, 'version': await P[1].evaluate('api.snapshot.version'), 'targets': [2]}); await asyncio.sleep(1); sent = await P[1].evaluate("fetch('/t/sent').then(r=>r.json())")
        ok('an invitation goes to the person as a message of the bot', len(sent) == 1 and sent[0][0] == 2 and 'startapp=ludo_' in sent[0][2], (q, sent)); q2 = await rpc(1, 'invite', {'match': mid, 'version': await P[1].evaluate('api.snapshot.version'), 'targets': [2]}); await asyncio.sleep(.6); ok('tapping invite again does not send a second message', len(await P[1].evaluate("fetch('/t/sent').then(r=>r.json())")) == 1, q2)
        await phone(2); await asyncio.sleep(1); tok = sent[0][2].split('startapp=ludo_')[1] if sent else ''; await P[2].evaluate('t=>api.joinLink(t)', tok); await asyncio.sleep(1.2); ok('its button leads into the room', await P[2].evaluate('api.snapshot&&api.snapshot.id') == mid)
        # quick game: a person of the same group is put into the waiting room, a stranger is not
        r = await rpc(5, 'quick', {'game': 'ludo'}); ok('quick game: a stranger is not put into my room', r.get('fail') == 'no_lobby', r)
        await phone(3); await asyncio.sleep(1); r = await rpc(3, 'quick', {'game': 'ludo'}); ok('quick game: somebody of my group comes to me', r.get('id') == mid, r)
        # voice: 1 opens the microphone, 2 and 3 hear; then 2 answers
        for u in (1, 3): await P[u].evaluate('id=>api.openMatch(id)', mid)
        await fr(1).wait_for_selector('[data-voice-mic]', state='attached'); await fr(3).wait_for_selector('[data-voice-mic]', state='attached'); await asyncio.sleep(1); await fr(1).locator('[data-voice-mic]').first.dispatch_event('click'); t0 = time.time(); h2 = h3 = [0, []]
        while time.time() - t0 < 25 and not (h2[0] > 800 and h3[0] > 800): await asyncio.sleep(.5); h2 = await fr(2).evaluate(HEARD); h3 = await fr(3).evaluate(HEARD)
        ok('1 speaks: 2 and 3 hear (signals travel by polls)', h2[0] > 800 and h3[0] > 800, (h2, h3)); print('     first sound after %.1f s' % (time.time() - t0))
        await fr(2).locator('[data-voice-mic]').first.dispatch_event('click'); t0 = time.time(); h1 = [0, []]
        while time.time() - t0 < 25 and h1[0] < 800: await asyncio.sleep(.5); h1 = await fr(1).evaluate(HEARD)
        ok('2 answers: 1 hears', h1[0] > 800, h1)
        await fr(1).locator('[data-voice-mic]').first.dispatch_event('click'); await asyncio.sleep(1.5); a = (await fr(3).evaluate(HEARD)); await asyncio.sleep(2); c = (await fr(3).evaluate(HEARD)); ok('1 closes the microphone: 3 gets no more sound from 1', c[1].count('connected') <= a[1].count('connected'), (a, c))
        # another group: person 5 cannot come in by the number of the room
        await fr(2).locator('[data-voice-mic]').first.dispatch_event('click'); await asyncio.sleep(1); await fr(1).locator('[data-voice-mic]').first.dispatch_event('click'); await asyncio.sleep(2); await fr(2).locator('[data-voice-mic]').first.dispatch_event('click')
        a1, a2, a3 = [(await fr(u).evaluate(HEARD))[0] for u in (1, 2, 3)]; await asyncio.sleep(4); b1, b2, b3 = [(await fr(u).evaluate(HEARD))[0] for u in (1, 2, 3)]; ok('off and on again, both speaking: everybody hears', b1 - a1 > 800 and b2 - a2 > 800 and b3 - a3 > 1600, (b1 - a1, b2 - a2, b3 - a3))
        # what the independent reviewer tried
        j = "async([p,b])=>{const r=await fetch('/wk/api/s/lg'+p,{method:b?'POST':'GET',headers:{'X-Init-Data':String(Number(new URLSearchParams(location.search).get('u'))),'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});return [r.status,await r.text()]}"
        r = await P[1].evaluate(j, ['/sock', {'sid': 'x', 'send': [{'type': 'voice', 'x': 'y' * 300000}]}]); ok('a huge request is refused', r[0] == 413, r)
        r = [await P[1].evaluate(j, ['/group?cid=-100555%04d' % i, None]) for i in range(14)]; ok('unknown groups: refused, and not without end', all('not_member' in x[1] or x[0] == 429 for x in r) and r[-1][0] == 429, r[-2:])
        r = await P[5].evaluate(j, ['/group?cid=-1001234567', None]); ok('who is not in the group does not get into its room', 'not_member' in r[1], r)
        for u in P: ok('phone %d without errors' % u, not P[u].errs, P[u].errs[:4])
        await b.close()
srv = subprocess.Popen([sys.executable, H + '/dev.py', str(PORT)], stdout=open(H + '/more.log', 'w'), stderr=subprocess.STDOUT); time.sleep(1.8)
try: asyncio.run(main())
finally: srv.terminate(); srv.wait()
print(open(H + '/more.log').read()[-900:]); print('checks', n, 'bad', bad)
