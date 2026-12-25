import asyncio, sys
from dev import *
from t4 import sheet
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = a.p.wait_for_timeout; out = []
        d.do(a.uid, do='opts', opts={'size': 16})
        for i, s in ((1, 2), (2, 1), (4, 9), (5, 4), (7, 15), (8, 12)): d.add(r, i, s)
        for i in (9, 11, 13, 14, 15, 16, 17): d.add(r, i)
        s = await Page.new(b, d, 18, w=320, h=568, start={'c': r['code']}); q = await Page.new(b, d, 19, w=430, h=932, start={'c': r['code']}); t = await Page.new(b, d, 12, w=820, h=1100, scale=1, start={'c': r['code']}); await W(500)
        for n, x in (('z-390', a), ('z-320', s), ('z-430', q), ('z-ipad', t)): await x.shot(n, .3); out.append(n)
        d.do(a.uid, do='opts', opts={'size': 6}); await a.shot('z-6', .5); out.append('z-6'); await a.tap('[data-a=guide]') if await a.p.locator('[data-a=guide]').count() else await a.tap('[data-a=aud]'); await a.shot('z-aud', .3); out.append('z-aud'); print(a.er, s.er, q.er, t.er); await b.close(); await d.stop(); sheet(out, '/tmp/two.png', 6)
asyncio.run(main())
