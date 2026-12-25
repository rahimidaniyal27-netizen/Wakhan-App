"""the mafia at night: own team bright, everybody else faint; a citizen in the same night sees no difference between them"""
import asyncio
from dev import *
from PIL import Image
CNT = '() => { const q = s => document.querySelectorAll(s).length; return {team: q(".seat.maf"), faint: q(".seat.slp"), seats: q(".seat")} }'
LIT = '''() => { const o = {}; for (const e of document.querySelectorAll(".seat")) { const c = getComputedStyle(e.querySelector(".pt")); if (e.querySelector(".nm")) o[e.dataset.s] = c.opacity + "|" + c.filter } return o }'''
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, h=844); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room()
        d.do(a.uid, do='opts', opts={'size': 12}); await a.p.wait_for_timeout(200); await a.seat(0)
        for i in range(1, 12): d.add(r, i, i)
        await a.p.wait_for_timeout(300); await a.tap('[data-a=start]'); await a.p.wait_for_timeout(300); g = r['g']
        def me(role): d.give(0, role); g['met'] = [s for s in range(12) if M.side(g, s) == 'm']; M._bump(r); d.st.after(r)
        me('capone'); await d.to('talk'); await d.to('vote'); await d.to('night'); g['picks'] = {}; M._bump(r); d.st.after(r); await a.p.wait_for_timeout(700)
        maf = [s for s in range(12) if M.side(g, s) == 'm']; print('mafia seats', maf, await a.p.evaluate(CNT)); await a.shot('nacht-1')
        foe = next(s for s in (8, 9, 7, 10) if s not in maf); await a.seat(foe); await a.p.wait_for_timeout(500); print('pick', g['picks'], foe); await a.shot('nacht-2')
        me('citizen'); await a.p.wait_for_timeout(600); lit = await a.p.evaluate(LIT); print('citizen:', await a.p.evaluate(CNT), 'different looks among the others:', len({v for k, v in lit.items() if k != '0'})); await a.shot('nacht-3')
        print('errors', [e for e in a.er if '404' not in e]); await b.close(); await d.stop()
    s = Image.new('RGB', (1190, 844), (70, 70, 70))
    for i in range(3): s.paste(Image.open(OUT + 'nacht-%d.png' % (i + 1)).convert('RGB').resize((390, 844)), (i * 400, 0))
    s.save('/tmp/nacht.png')
asyncio.run(main())
