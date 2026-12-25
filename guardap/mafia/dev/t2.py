"""16 people; the viewer gets every role once: night choices by real taps, compared with what the server has"""
import asyncio, sys
from dev import *
from PIL import Image
N = 16
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); u = a.uid
        d.do(u, do='opts', opts={'size': 16}); await a.p.wait_for_timeout(200); await a.seat(0)
        for i in range(1, 16): d.add(r, i, i)
        for i in (16, 17, 18): d.add(r, i)
        await a.p.wait_for_timeout(300); assert r['seats'][0]['uid'] == u; await a.tap('[data-a=start]'); await a.p.wait_for_timeout(300); assert r['phase'] == 'deal'; g = r['g']; out = []
        def me(role): d.give(0, role); g['met'] = [s for s in range(16) if M.side(g, s) == 'm']; M._bump(r); d.st.after(r)
        me('magician'); await d.to('night'); await a.shot('n0-magician', .8); out.append('n0-magician')
        await d.to('talk'); await a.shot('d1-talk'); out.append('d1-talk')
        # nobody votes: next night
        for k, role in enumerate(('capone', 'magician', 'bomber', 'mafia', 'zodiac', 'doctor', 'detective', 'pro', 'gunner', 'guard', 'ocean', 'citizen')):
            await d.to('vote'); await d.to('night'); g['calm'] = 0; g['fell'] = True; g['night'] = 2 if role == 'zodiac' else g['night']; g['picks'] = {}; g['checks'] = [{'n': 1, 't': 4, 'r': 'mafia'}, {'n': 1, 't': 9, 'r': 'clean'}]; me(role); await a.p.wait_for_timeout(350); p_ = g['picks']; tab = a.p.locator('.tabs button')
            foe = [s for s in range(1, 16) if M.side(g, s) != 'm'][:5]
            if role in ('capone', 'zodiac', 'detective', 'pro'): await a.seat(foe[2]); await a.p.wait_for_timeout(250); assert p_.get({'capone': 'shot', 'zodiac': 'zod', 'detective': 'check', 'pro': 'pro'}[role]) == foe[2], (role, p_)
            elif role == 'magician': await a.seat(foe[1]); await a.p.wait_for_timeout(250); assert p_['block'] == foe[1], p_; await a.tap('[data-a=unpick]'); await a.p.wait_for_timeout(250); assert 'block' not in p_ or p_['block'] is None, p_; await a.seat(foe[3]); await a.p.wait_for_timeout(200)
            elif role == 'bomber': await a.seat(foe[1]); await a.p.wait_for_timeout(200); await a.shot('n-bomber0'); out.append('n-bomber0'); await a.tap('.kp button:nth-child(3)'); await a.p.wait_for_timeout(250); assert tuple(p_['bomb']) == (foe[1], 3), p_
            elif role == 'doctor': await a.seat(3); await a.seat(8); await a.p.wait_for_timeout(300); assert len(p_['save']) in (1, 2) and 8 in p_['save'], p_
            elif role == 'gunner': await a.seat(5); await a.seat(12); await a.seat(12); await a.p.wait_for_timeout(300); assert [tuple(x) for x in p_['guns']] == [(5, False), (12, True)], p_
            elif role == 'ocean': c = next(s for s in range(1, 16) if g['role'][s] == 'citizen'); await a.seat(c); await a.p.wait_for_timeout(250); assert p_['ocean'] == c, p_
            await a.shot('n-' + role); out.append('n-' + role); print(role, g['night'], p_, '|', await a.text('#bar .t b'), '|', await a.text('#bar .t small')); g['picks'] = {}
            for x in ('bomb', 'guns', 'bombs'): pass
        print('errors', [e for e in a.er if '404' not in e]); await b.close(); await d.stop()
    ims = [Image.open(OUT + n + '.png').convert('RGB').resize((390, 745)) for n in out]; w = 5; s = Image.new('RGB', (w * 396, -(-len(ims) // w) * 751), (70, 70, 70))
    for i, im in enumerate(ims): s.paste(im, (i % w * 396, i // w * 751))
    s.save('/tmp/nights.png'); print(s.size)
asyncio.run(main())
