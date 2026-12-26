from ldev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9
        a = await Page.new(b, d, 0, 390, 745); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lt'); r = d.room(); d.add(r, 1, 2); await a.tap('.yd.y1'); await a.p.wait_for_timeout(300)
        print('can', [c['do'] for c in M.can(r, a.uid)], r['host'], a.uid, [p and p['uid'] for p in r['seats']])
        await a.tap('[data-a=start]'); await a.p.wait_for_timeout(1500); print('phase', r['phase'], r['g'], a.er, await a.text('#toast'))
        print(await a.p.evaluate("document.querySelector('#mid').innerHTML.slice(0,300)"))
        await d.stop(); await b.close()
asyncio.run(main())
