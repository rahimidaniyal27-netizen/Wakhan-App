"""quiz: look at every screen"""
import sys
from pdev import *
W, HH, TAG = (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]) if len(sys.argv) > 3 else (390, 745, 'q')
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, W, HH); S = a.p.wait_for_timeout; await a.shot(TAG + '-home'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); await a.shot(TAG + '-lob0'); r = d.room()
        await a.tap('.st[data-s="1"]'); [d.add(r, i, s) for i, s in ((1, 0), (2, 2), (4, 5), (5, 6), (6, 3))]; d.add(r, 8); d.add(r, 9); o = await Page.new(b, d, 7, W, HH, start={'c': r['code']}, lang='en'); await o.tap('.st[data-s="4"]'); await a.shot(TAG + '-lob1'); await o.shot(TAG + '-lob1en')
        await a.tap('#bset'); await a.shot(TAG + '-set'); await a.shut(); await a.tap('[data-a=start]'); await S(600); await a.shot(TAG + '-ready'); await S(2900); g = r['g']; await a.shot(TAG + '-ask'); q = g['qs'][0]
        d.do(d.uid(1), do='ans', t=q['a']); d.do(d.uid(2), do='ans', t=(q['a'] + 1) % 4); await a.tap('.an >> nth=%d' % q['a']); await a.shot(TAG + '-sent'); await o.tap('.an >> nth=%d' % ((q['a'] + 2) % 4)); [d.do(d.uid(i), do='ans', t=q['a']) for i in (4, 5)]; d.do(d.uid(6), do='ans', t=(q['a'] + 1) % 4); await a.shot(TAG + '-show'); await o.shot(TAG + '-showen')
        await S(4000); q = g['qs'][1]; d.do(d.uid(0), do='say', text='x') if 0 else None; d.do(d.uid(8), do='say', text='سلام به همه، موفق باشید 👏'); await a.shot(TAG + '-ask2', .3)
        for i in range(1, len(g['qs'])):
            for k in range(60):
                if r['phase'] != 'play' or (g['stage'] == 'ask' and g['i'] == i): break
                await S(100)
            q = g['qs'][i]
            for j, u in enumerate((0, 1, 2, 4, 5, 6, 7)): d.do(d.uid(u), do='ans', t=q['a'] if (i + j) % 3 else (q['a'] + 1) % 4)
        for k in range(80):
            if r['phase'] == 'over': break
            await S(100)
        await a.shot(TAG + '-over', .9); await o.shot(TAG + '-overen'); print('errors', a.er, o.er, 'wide', [await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') for x in (a, o)], 'sounds', await a.p.evaluate('mfPlayed')); await d.stop(); await b.close()
asyncio.run(main())
