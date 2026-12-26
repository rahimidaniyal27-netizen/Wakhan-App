"""the screens of the ludo table, for looking at"""
import sys
from ldev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9
        for w, h, tag in ((390, 745, ''), (320, 568, '-s')):
            a = await Page.new(b, d, 0, w, h); await a.shot('l-home' + tag); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lt'); r = d.room(); await a.shot('l-lob0' + tag)
            d.add(r, 1, 2); d.add(r, 2, 3); d.add(r, 8); d.add(r, 9); await a.shot('l-lob1' + tag)      # two sit, two watch: I choose
            await a.tap('.yd.y1'); d.add(r, 3, 0); await a.shot('l-lob2' + tag)      # I am blue and the host: start
            await a.tap('#bset'); await a.shot('l-set' + tag); await a.shut()
            await a.tap('[data-a=start]'); await a.p.wait_for_selector('.rdy'); await a.shot('l-ready' + tag, .2); m = d.link.m[r['g']['mid']]; m.update(status='active', turn=2, home=[1, 0, 2, 0]); await a.p.wait_for_timeout(1500); await a.shot('l-play' + tag)
            w2 = await Page.new(b, d, 9, w, h, start={'c': r['code']}); await w2.shot('l-watch' + tag); m.update(turn=1); await a.shot('l-mine' + tag, 1.2)
            m.update(status='finished', turn=None, home=[2, 3, 4, 1], rank=[2, 1, 0, 3], win=[2], why='normal'); await a.p.wait_for_selector('.rs', timeout=8000); await a.shot('l-over' + tag); await w2.shot('l-overw' + tag)
            print(tag or 'big', a.er, w2.er, await a.p.evaluate('document.documentElement.scrollWidth-innerWidth'), await a.p.evaluate('window._boards'))
            for u in (a, w2): await u.ctx.close()
            for c in list(d.st.rooms): d.st.rooms.pop(c)
            d.st.where.clear()
        await d.stop(); await b.close()
asyncio.run(main())
