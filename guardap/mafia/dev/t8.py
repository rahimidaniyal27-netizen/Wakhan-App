import asyncio, sys
from dev import *
from t4 import sheet
async def main(roles, out='/tmp/two.png', w=390, h=745):
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, w=w, h=h); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = a.p.wait_for_timeout; o = []
        d.do(a.uid, do='opts', opts={'size': 16, 'intro': False}); await W(200); await a.seat(0)
        for i in range(1, 16): d.add(r, i, i)
        await W(200); await a.tap('[data-a=start]'); await W(300); g = r['g']; await a.shut(); await d.to('talk')
        for k in roles:
            d.give(0, k); g['met'] = [s for s in range(16) if M.side(g, s) == 'm']; g['checks'] = [{'n': 1, 't': 4, 'r': 'mafia'}, {'n': 2, 't': 9, 'r': 'clean'}] if k == 'detective' else []; M._bump(r); d.st.after(r); await W(300); await a.tap('[data-a=card]'); await a.shot('c-' + k, .9); o.append('c-' + k); await a.shut()
        print(a.er[:2]); await b.close(); await d.stop(); sheet(o, out, 6)
if __name__ == '__main__': asyncio.run(main(sys.argv[1:]))
