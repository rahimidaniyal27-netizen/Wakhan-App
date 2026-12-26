from ldev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9
        a = await Page.new(b, d, 0, 320, 568, name='محمد ارشاد رحیمی احمدزی وردک'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lt.lobby'); r = d.room(); await a.tap('.yd.y1')
        for i, (s, n) in enumerate(((0, 'Zarghona Ahmadzai Wardak Long'), (2, '𝐒𝐚𝐦𝐢𝐫 𝐍𝐨𝐨𝐫𝐳𝐚𝐢 𝐊𝐡𝐚𝐧'), (3, 'عبدالرحمن نورستانی'))): u = d.uid(i + 1); d.bots.add(u); M.join(r, u, n, d.st.clock()); d.st.where[u] = r['code']; d.do(u, do='seat', t=s)
        d.st.after(r); await a.p.wait_for_timeout(900); await a.shot('n-lob')
        bad = await a.p.evaluate("[...document.querySelectorAll('.yd')].map(y=>{const b=y.getBoundingClientRect(),s=y.querySelector('small').getBoundingClientRect();return [Math.round(s.left-b.left),Math.round(b.right-s.right),Math.round(s.width)]})"); print('name plates inside their yards (left gap, right gap, width):', bad, 'sideways', await a.p.evaluate('document.documentElement.scrollWidth-innerWidth'))
        await a.tap('[data-a=start]'); await a.p.wait_for_selector('.rdy'); m = d.link.m[r['g']['mid']]; m.update(status='active', turn=3, home=[4, 1, 0, 2]); await a.p.wait_for_timeout(1400); await a.shot('n-play'); m.update(status='finished', turn=None, rank=[0, 3, 1, 2], win=[0], why='normal'); await a.p.wait_for_selector('#res .rs', timeout=8000); await a.shot('n-over', .6)
        print(await a.p.evaluate("[...document.querySelectorAll('.rr')].map(r=>[Math.round(r.getBoundingClientRect().width),r.scrollWidth>r.clientWidth])"), a.er); await d.stop(); await b.close()
asyncio.run(main())
