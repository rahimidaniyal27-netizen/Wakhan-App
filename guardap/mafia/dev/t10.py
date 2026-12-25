import asyncio
from dev import *
from t4 import sheet
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); o = []
        for i in (1, 2, 4): d.add(r, i)
        await a.p.wait_for_timeout(500); await a.p.evaluate("""() => { const A = Element.prototype.animate; Element.prototype.animate = function (k, o) { const n = A.call(this, k, {...o, duration: 4000}); return n; }; }"""); await a.seat(7); await a.p.wait_for_timeout(900)
        for i in range(3): await a.shot('f%d' % i, .25); o.append('f%d' % i)
        d.do(d.uid(2), do='seat', t=3); await a.p.wait_for_timeout(1000); await a.shot('f3', 0); o.append('f3'); print(a.er[:1]); await b.close(); await d.stop(); sheet(o, '/tmp/two.png', 4)
asyncio.run(main())
