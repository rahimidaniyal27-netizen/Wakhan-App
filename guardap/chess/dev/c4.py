"""the review's cases on the page: a chat message that fails while a move is on its way; a draw offer to the robot; three buttons at an offer"""
from cdev import *
from c1 import tap
from c2 import GRID
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, 320, 568); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = d.room(); await a.tap('#p2 .hb2'); await a.tap('[data-a=start]'); await a.p.wait_for_timeout(400); g = r['g']
        async def slow(q):
            x = q.request.post_data_json['a']['do']
            if x == 'say': await q.abort()
            else: await asyncio.sleep(1.2); await q.continue_()
        await a.p.route('**/ch/act', slow); await tap(a, 'e2'); await tap(a, 'e4'); await a.p.evaluate("document.querySelector('#bchat').click()"); await a.p.fill('#ci', 'x'); await a.p.keyboard.press('Enter'); await a.p.wait_for_timeout(300); s = await a.p.evaluate(GRID); print('piece stays while the chat fails:', s[36] == 'P' and s[52] == '.' and len(g['mvs']) == 0); await a.p.wait_for_timeout(1500); await a.p.unroute('**/ch/act'); await a.shut(); print('arrived', len(g['mvs']) >= 1)
        g['mvs'] += ['x'] * 12; g['eval'] = 40; M._bump(r); d.st.after(r); await a.p.wait_for_timeout(300); await a.tap('[data-a=draw]'); await a.p.wait_for_timeout(400); print('robot says:', await a.text('#toast'))
        for i in range(40):
            if g['t'] == 0: break
            await a.p.wait_for_timeout(200)
        r['seats'][1] = dict(r['seats'][0], uid=107, name='سحر', on=True); d.bots.add(107); g['offer'] = 1; M._bump(r); d.st.after(r); await a.shot('z-offer'); print(await a.p.locator('#row').inner_text(), a.er and [x for x in a.er if 'ERR_FAILED' not in x]); await d.stop(); await b.close()
asyncio.run(main())
