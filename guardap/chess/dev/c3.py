"""small phone, English, tablet; the rules; somebody without a connection"""
from cdev import *
from c1 import tap
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, 320, 568, name='Mohammad Ershad Rahimi Zada Khan'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = d.room(); await a.shot('z-lob0'); await a.tap('#p2 .hb2'); await a.shot('z-lob1'); await a.tap('#bset'); await a.tap('#sheet [data-a=guide]'); await a.shot('z-guide'); await a.p.evaluate("document.querySelector('.gd').scrollTop=9999"); await a.shot('z-guide2'); await a.shut()
        o = await Page.new(b, d, 4, 390, 745, start={'c': r['code']}, lang='en'); await o.tap('#p1 .hb2'); await o.shot('z-en1'); w = await Page.new(b, d, 6, 820, 1100, start={'c': r['code']}); await a.p.wait_for_timeout(400); await a.tap('[data-a=start]'); await a.p.wait_for_timeout(400); await tap(a, 'g1'); g = r['g']; g['cap'] = [list('qrrbbnnppppppp'), list('QRRBBNNPPPPPPP')]; M._bump(r); d.st.after(r); await o.shot('z-en2'); await w.shot('z-tab')
        d.bots.discard(o.uid); await o.ctx.close(); d.skew += 14; await a.p.wait_for_timeout(1500); await a.shot('z-lost'); await a.tap('#p1 .hb2'); await a.shot('z-player'); print(a.er, w.er, [p.get('on') for p in r['seats']]); await d.stop(); await b.close()
asyncio.run(main())
