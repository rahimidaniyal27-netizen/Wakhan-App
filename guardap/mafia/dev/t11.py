import asyncio
from dev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); W = a.p.wait_for_timeout
        await a.p.evaluate('for (let i = 0; i < 4; i++) document.querySelector("[data-a=make]").click()'); await a.p.wait_for_selector('.hint'); await W(300); print('one table after four taps', len(d.st.rooms) == 1); r = d.room(); w = await Page.new(b, d, 1, start={'c': r['code']}); d.bots.discard(w.uid); await W(300)
        M._lift(r, w.uid); M._bump(r); d.st.after(r); print('sleeping spectator is out', w.uid not in M.people(r)); await W(1500); print('comes in again by itself', w.uid in M.people(r), not await w.p.locator('#home').is_visible())
        d.st.do(r, a.uid, {'do': 'kick', 'u': w.uid}); await W(900); print('thrown out stays out', w.uid not in M.people(r), await w.p.locator('#home').is_visible(), await w.text('#toast')); print(a.er[:1], w.er[-1:]); await b.close(); await d.stop()
asyncio.run(main())
