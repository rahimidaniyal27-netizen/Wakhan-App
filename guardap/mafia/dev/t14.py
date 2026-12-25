"""the seats are silent: sitting down, moving, standing up, others coming and going - not one sound"""
import asyncio
from film import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, h=844); pg = a.p; S = asyncio.sleep
        host = d.uid(7); d.bots.add(host); r = M.new_room('KABUL7', host, NAMES[7], d.st.clock(), 0); d.st.rooms['KABUL7'] = r; d.st.where[host] = 'KABUL7'; d.st.after(r)
        for i in (1, 3, 6, 9): d.add(r, i)
        await pg.evaluate('window._snd = []; window.mfPlayed = {push(n) { _snd.push(n); }}'); await pg.fill('#hc', 'KABUL7'); await a.tap('[data-a=join]'); await S(1.6)
        for i, s in ((1, 1), (3, 2), (6, 5)): d.do(d.uid(i), do='seat', t=s); d.st.after(r); await S(.5)
        for s in (7, 8, 3): await a.seat(s); await S(.8)
        me = next((s for s, x in enumerate(r['seats']) if x and x['uid'] == d.uid(0)), None)
        d.do(d.uid(3), do='seat', t=9); d.do(d.uid(1), do='stand'); d.st.after(r); await S(.6)
        silent = await pg.evaluate('_snd.slice()'); d.do(d.uid(6), do='say', text='سلام'); d.st.after(r); await S(.8)
        print('my seat', me, '| at the seats:', silent, '| control, a text arrives:', await pg.evaluate('_snd'), '| errors', a.er[:2]); await b.close(); await d.stop()
asyncio.run(main())
