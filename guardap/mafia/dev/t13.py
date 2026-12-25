import asyncio
from dev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, h=844, scale=3); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = a.p.wait_for_timeout
        d.do(a.uid, do='opts', opts={'size': 16, 'intro': False}); await W(200); await a.seat(4)
        for i in range(1, 16): d.add(r, i, i if i != 4 else 0)
        for i in (16, 17, 18): d.add(r, i)
        await a.p.wait_for_selector('.bt.main:not(.off)'); await W(300); await a.tap('[data-a=start]'); await W(300); await a.shut(); await d.to('talk'); g = r['g']; g['turn']['seat'] = 11; g['queue'] = [12, 4, 5]; M._bump(r); d.st.after(r); await W(200)
        for s, v in ((2, 1), (8, -1), (13, 1), (6, 1)): d.do(r['seats'][s]['uid'], do='sign', v=v)
        d.do(r['seats'][7]['uid'], do='hand', on=True); d.do(r['seats'][11]['uid'], do='say', text='شماره 3 از اول ساکت است.'); d.st.after(r); await a.shot('q3', .5); await b.close(); await d.stop()
asyncio.run(main())
