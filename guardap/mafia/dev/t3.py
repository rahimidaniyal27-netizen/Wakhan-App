"""16 people through a whole day; every tap is compared with what the server has"""
import asyncio, sys
from dev import *
from PIL import Image
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); u = a.uid; U = d.uid; W = a.p.wait_for_timeout; out = []
        async def sh(n, w=.35): await a.shot(n, w); out.append(n)
        d.do(u, do='opts', opts={'size': 16, 'intro': False, 'reveal': True}); await W(200); await a.seat(0)
        for i in range(1, 16): d.add(r, i, i)
        for i in (16, 17, 18): d.add(r, i)
        w = await Page.new(b, d, 19, start={'c': r['code']}); await W(300); await a.tap('[data-a=start]'); await W(300); g = r['g']
        def me(role): d.give(0, role); g['met'] = [s for s in range(16) if M.side(g, s) == 'm']; M._bump(r); d.st.after(r)
        me('gunner'); await d.to('talk'); g['queue'] = [1, 2, 0, 3]; M._bump(r); d.st.after(r); s0 = g['turn']['seat']
        # somebody else speaks: like, dislike, challenge
        await a.tap('[data-a=sign][data-v="1"]'); await W(200); assert g['signs'].get('0') == 1; await a.tap('[data-a=sign][data-v="-1"]'); await W(200); assert g['signs'].get('0') == -1; await a.tap('[data-a=sign][data-v="1"]'); await a.tap('[data-a=hand]'); await W(250); assert 0 in g['hands'] and g['signs'].get('0') == 1
        for s in (3, 6, 9): 
            if s != s0: d.do(U(s), do='sign', v=1 if s != 6 else -1)
        d.do(U(s0), do='say', text='کامران از اول ساکت است. من به او شک دارم.'); await sh('d-talk'); await w.shot('w-talk', .2); out.append('w-talk')
        # my own turn with a gun and two people who want a challenge
        for _ in range(3): await d.jump(r['g']['turn']['until'] - d.st.clock() + .1); await W(120)
        assert g['turn']['seat'] == 0, g['turn']; g['guns'] = [{'s': 0, 'real': True, 'ghost': False, 'dud': False}]; d.do(U(5), do='hand', on=True); d.do(U(11), do='hand', on=True); await sh('d-mine'); await a.tap('[data-a=mic]'); await W(900); print('mic', await a.text('.bt.mi')); await sh('d-mine-mic')
        await a.tap('[data-a=chat]'); await a.p.fill('#ci', 'سلام، من شهروند هستم'); await a.p.keyboard.press('Enter'); await W(300); assert r['say']['all'][-1]['x'] == 'سلام، من شهروند هستم'; await sh('d-chat'); await a.tap('.ct button:nth-child(2)'); await sh('d-events'); await a.shut(); await a.seat(5); await W(250); assert g['given'] == 5, g['given']
        await a.tap('[data-a=aim]'); await sh('d-aim0'); await a.seat(12); await sh('d-aim'); tgt = 12; await a.tap('[data-a=fire]'); await W(350); assert g['shot'], g['shot']; await sh('d-shot1', .1); await d.jump(2.2); await sh('d-shot2', .3)
        await d.jump(4.2); await W(300); print('after shot', g['turn'], 12 in g['live']); await d.jump(1); 
        # a player's card and my note
        await a.seat(6); await sh('d-player'); await a.tap('.nr'); await W(250); await sh('d-note'); await a.tap('[data-a=card]'); await sh('d-card', .9); await a.shut()
        await d.to('vote'); c0 = g['vote']['cand']
        while g['vote']['cand'] == 0: await d.jump(4.1)
        c = g['vote']['cand']; await a.tap('[data-a=vote]'); await W(250); assert 0 in g['vote']['hands']; await a.tap('[data-a=vote]'); await W(250); assert 0 not in g['vote']['hands']; await a.tap('[data-a=vote]')
        for s in [x for x in g['live'] if x not in (0, c)][:7]: d.do(U(s), do='vote', t=c, on=True)
        await sh('d-vote'); print('errors', a.er[:3], w.er[:3])
        while r['phase'] == 'vote' and g['vote']['cand'] != 0: await d.jump(4.1); await W(60)
        if r['phase'] == 'vote':
            for s in [x for x in g['live'] if x != 0][:4]: d.do(U(s), do='vote', t=0, on=True)
            await sh('d-voteme')
        await d.to('defence'); await sh('d-defence'); await d.to('vote2'); await a.tap('[data-a=vote2]'); await W(250); assert g['pick'].get('0') == g['def'][0], g['pick']
        for s in [x for x in g['live'] if x not in (0, *g['def'])][:8]: d.do(U(s), do='vote2', t=g['def'][0])
        await sh('d-final'); await d.to('out'); await sh('d-out'); await d.to('last', 'night'); await sh('d-last'); print(r['phase'], g['out'])
        print('sounds', await a.p.evaluate('window.mfPlayed'))
        await a.p.evaluate('window._back()'); await sh('d-leave'); await a.shut(); print('errors', [e for e in a.er if '404' not in e], [e for e in w.er if '404' not in e]); await b.close(); await d.stop()
    ims = [Image.open(OUT + n + '.png').convert('RGB').resize((390, 745)) for n in out]; w = 6; s = Image.new('RGB', (w * 396, -(-len(ims) // w) * 751), (70, 70, 70))
    for i, im in enumerate(ims): s.paste(im, (i % w * 396, i // w * 751))
    s.save('/tmp/days.png'); print(s.size, out)
asyncio.run(main())
