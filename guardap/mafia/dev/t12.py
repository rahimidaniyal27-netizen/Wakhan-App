"""texts: nothing twice, nothing lost, new game starts clean"""
import asyncio, time
from dev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = a.p.wait_for_timeout; size = []
        a.p.on('response', lambda x: asyncio.create_task(sz(x)))
        async def sz(x):
            if '/state' in x.url or '/act' in x.url:
                try: size.append(len(await x.body()))
                except Exception: pass
        for i, s in ((1, 1), (2, 2), (3, 3), (4, 4), (5, None)): d.add(r, i, s)
        await a.seat(0); await W(300); d.do(d.uid(1), do='say', text='سلام'); d.do(d.uid(5), do='say', text='من تماشا می‌کنم'); d.st.after(r); await W(400); print('dot', 'dot' in await a.p.locator('#bchat').get_attribute('class'), '| bubble', await a.text('.sp'), '| line', await a.text('.ln')); await a.tap('#bchat'); await W(200)
        for k in range(14):
            await a.p.fill('#ci', 'پیام %d' % k); await a.p.keyboard.press('Enter'); d.do(d.uid(2 + k % 3), do='say', text='جواب %d' % k); d.st.after(r); await W(120 if k != 5 else 9000); 
            if k in (5, 11): d.skew += 11
        await W(600); l = await a.p.evaluate('[...document.querySelectorAll(".ms p")].map(e => e.textContent)'); want = [m['x'] for m in r['say']['all']][-len(l):]; print('messages on the page', len(l), 'on the server', len(r['say']['all']), 'same end', l[-10:] == [m['x'] for m in r['say']['all']][-10:], 'twice', len(l) - len(set(l)))
        await a.shut(); await a.tap('[data-a=start]'); await W(500); d.do(d.uid(1), do='say', text='x') if False else None; await a.shut(); await a.tap('#bchat'); await W(200); print('new game: empty', await a.p.locator('.ms').count()); await a.shut(); await d.to('talk'); s = r['g']['turn']['seat']; u = r['seats'][s]['uid']; d.do(u, do='say', text='حالا نوبت من است'); d.st.after(r); await W(400); print('bubble in the game', await a.text('.sp') if u != a.uid else 'me'); print('sizes', sorted(size)[-3:], sum(size) // max(1, len(size)), a.er[:1]); await b.close(); await d.stop()
asyncio.run(main())
