"""bomb, midday nap, morning, last three, end, story; three languages; small phones"""
import asyncio, sys
from dev import *
from PIL import Image
def sheet(names, f, w=6):
    ims = [Image.open(OUT + n + '.png').convert('RGB') for n in names]; ims = [i.resize((390, round(i.height * 390 / i.width))) for i in ims]; H = max(i.height for i in ims) + 6; s = Image.new('RGB', (w * 396, -(-len(ims) // w) * H), (70, 70, 70))
    for i, im in enumerate(ims): s.paste(im, (i % w * 396, i // w * H))
    s.save(f); print(s.size, names)
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); u = a.uid; U = d.uid; W = a.p.wait_for_timeout; out = []
        async def sh(n, w=.35, pg=None): await (pg or a).shot(n, w); out.append(n)
        d.do(u, do='opts', opts={'size': 12, 'intro': False, 'reveal': False}); await W(200); await a.seat(7)
        for i in range(1, 13): d.add(r, i, [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, None][i - 1])
        en = await Page.new(b, d, 16, lang='en', start={'c': r['code']}); ps = await Page.new(b, d, 17, w=320, h=568, lang='ps', start={'c': r['code']}); await sh('x-lobby-en', .5, en); await sh('x-lobby-ps', .3, ps)
        await a.tap('[data-a=start]'); await W(300); g = r['g']
        def me(role): d.give(7, role); g['met'] = [s for s in range(16) if g['role'][s] and M.side(g, s) == 'm']; M._bump(r); d.st.after(r)
        me('guard'); await d.to('vote'); await d.to('night'); bm = g['role'].index('bomber'); t = next(s for s in g['live'] if g['role'][s] == 'citizen'); d.do(r['seats'][bm]['uid'], do='night', k='bomb', t=t, code=2)
        await d.to('morning'); await sh('x-morning'); await d.to('bomb'); assert g['bomb']['step'] == 'guard'; await sh('x-bomb-guard'); await sh('x-bomb-en', .1, en); await a.tap('[data-a=shield]'); await W(300); assert g['bomb']['step'] == 'code' and g['bomb']['who'] == 7, g['bomb']; await sh('x-bomb-code'); await sh('x-bomb-ps', .1, ps); await a.tap('.kp button:nth-child(2)'); await W(300); assert g['bomb']['ok'], g['bomb']; await sh('x-bomb-end')
        await d.to('vote'); c = []
        while r['phase'] == 'vote':
            k = g['vote']['cand']
            if len(c) < 2 and k != 7:
                for s in [x for x in g['live'] if x != k][:7]: d.do(r['seats'][s]['uid'], do='vote', t=k, on=True)
                c.append(k)
            if k == 7:
                for s in [x for x in g['live'] if x != 7][:4]: d.do(r['seats'][s]['uid'], do='vote', t=7, on=True)
                await sh('x-vote-me')
            await d.jump(4.1)
        await d.to('vote2'); assert g['nap'], g['def']; await a.seat(g['def'][1]); await W(250); assert g['pick'].get('7') == g['def'][1]; await sh('x-nap'); await d.to('out'); await sh('x-out0')
        # next night: two people die
        await d.to('night'); cp = M.decider(g); z = g['role'].index('zodiac'); v = [s for s in g['live'] if M.side(g, s) == 'c' and s != 7]; d.do(r['seats'][cp]['uid'], do='night', k='shot', t=v[0]); g['picks']['zod'] = v[1]; await d.to('morning'); await sh('x-morning2'); print(g['died'])
        # only three are left
        keep = [7, cp, next(s for s in g['live'] if M.side(g, s) == 'c' and s != 7)]; g['live'] = sorted(keep); g['bomb'] = None; M._bump(r); d.st.after(r); await d.to('chaos'); await a.seat(keep[2]); await W(250); assert g['hold'].get('7') == keep[2], g['hold']; d.do(r['seats'][cp]['uid'], do='shake', t=7); await sh('x-chaos'); await sh('x-chaos-en', .1, en)
        d.do(r['seats'][keep[2]]['uid'], do='shake', t=7); await W(400); await d.to('over'); await sh('x-over', .6); await sh('x-over-en', .1, en); await sh('x-over-ps', .1, ps); await a.tap('[data-a=story]'); await sh('x-story'); await a.shut()
        await en.tap('[data-a=chat]'); await en.p.fill('#ci', 'Good game!'); await en.tap('#cs'); await W(300); assert r['say']['all'][-1]['x'] == 'Good game!'; await sh('x-chat-en', .3, en); await sh('x-line', .1)
        await a.tap('[data-a=again]'); await W(400); assert r['phase'] == 'lobby'; await sh('x-again'); await a.tap('[data-a=stand]'); await W(500); assert r['seats'][7] is None; await sh('x-stood'); await a.tap('#bview') if await a.p.locator('#bview').is_visible() else None
        await ps.tap('[data-a=guide]'); await sh('x-guide-ps', .3, ps); print('errors', *[[e for e in x.er if '404' not in e] for x in (a, en, ps)]); await b.close(); await d.stop()
    sheet(out, '/tmp/t4.png')
if __name__ == '__main__': asyncio.run(main())
