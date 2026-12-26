"""look at every screen: home, waiting room (watching, one, two), play from both sides, targets, check, promotion, draw offer, result"""
import sys
from cdev import *
W, HH, TAG = (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]) if len(sys.argv) > 3 else (390, 745, 'c')
def put(d, r, b, t=0, c='', cap=((), ())):
    g = r['g']; g['keys'] = []; M._look(g, M.Pos(b, t, c, None)); g['cap'] = [list(x) for x in cap]; g['last'] = None; M._turn(r, d.st.clock(), d.st.rng); d.st.after(r)
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, W, HH); S = a.p.wait_for_timeout; await a.shot(TAG + '-home'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); await a.shot(TAG + '-lob0'); r = d.room(); await a.tap('#p2 .hb2'); await a.shot(TAG + '-lob1')
        o = await Page.new(b, d, 4, W, HH, start={'c': r['code']}); w = await Page.new(b, d, 6, W, HH, start={'c': r['code']}, lang='ps'); await o.tap('#p1 .hb2'); await a.shot(TAG + '-lob2'); await o.shot(TAG + '-lob2o'); await a.tap('#bset'); await a.shot(TAG + '-set'); await a.shut()
        await a.tap('[data-a=start]'); await S(3300); await a.shot(TAG + '-start'); await tap(a, 'e2'); await a.shot(TAG + '-sel', .25); await tap(a, 'e4'); await S(500); await tap(o, 'e7', True); await tap(o, 'e5', True); await o.shot(TAG + '-black')
        put(d, r, 'r....rk..pp...ppp.nppnq.....p......PP.....P.RN.PPP...PP.RN.Q..K.'.replace('\n', ''), 0, '', ('bb', 'BB')); r['g']['last'] = 'e8g6'; M._bump(r); d.st.after(r); await S(400); await tap(a, 'f3'); await a.shot(TAG + '-mid'); await w.shot(TAG + '-watch')
        put(d, r, '......k.pp...ppp..........................n.....PPP..PPPR..r..K.', 0, '', ('qrbbnppp', 'QRBBNNPP')); r['g']['last'] = 'd8d1'; r['g']['clock'] = [16.4, 185]; M._turn(r, d.st.clock(), d.st.rng); d.st.after(r); await S(300); await tap(a, 'a1'); await a.shot(TAG + '-check')
        put(d, r, 'r...k..rpP...ppp....................................PPPP....K..R', 0, 'Kkq', ('qrbbnnpppppp', 'QRBBNNPPPPP')); r['g']['clock'] = [300, 185]; M._turn(r, d.st.clock(), d.st.rng); d.st.after(r); await S(300); await tap(a, 'b7'); await a.shot(TAG + '-tgt'); await tap(a, 'a8'); await a.shot(TAG + '-promo'); await a.tap('.pm button >> nth=3'); await S(500); print('promoted', r['g']['b'][0]); await a.shot(TAG + '-promo2')
        r['g']['asked'] = [-99, -99]; r['g']['mvs'] = ['x'] * 20; M._bump(r); d.st.after(r); await S(300); await o.tap('[data-a=draw]'); await a.shot(TAG + '-ask'); await o.shot(TAG + '-asked'); await a.tap('[data-a=no]'); await S(300)
        d.do(o.uid, do='say', text='سلام، بازی خوبی است 👏'); d.do(a.uid, do='say', text='تشکر، بازی تو هم خیلی خوب بود و من هم خوش شدم که با هم بازی کردیم، فردا دوباره بازی می‌کنیم؟ منتظرت هستم رفیق'); await a.shot(TAG + '-say'); await a.tap('[data-a=resign]'); await a.shot(TAG + '-rs'); await a.tap('[data-a=resign2]'); await S(1300); await a.shot(TAG + '-lost'); await o.shot(TAG + '-won'); await w.shot(TAG + '-overw'); await a.tap('[data-a=guide]') if 0 else None
        print('errors', a.er, o.er, w.er, 'wide', [await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') for x in (a, o, w)]); await d.stop(); await b.close()
async def tap(pg, q, fl=False):
    f, r = 'abcdefgh'.index(q[0]), 8 - int(q[1]); f, r = (7 - f, 7 - r) if fl else (f, r); x = await pg.p.evaluate("(([f,r])=>{const b=document.querySelector('#bd').getBoundingClientRect();return [b.left+(f+.5)*b.width/8,b.top+(r+.5)*b.height/8]})([%d,%d])" % (f, r)); await pg.p.touchscreen.tap(*x); await pg.p.wait_for_timeout(120)
if __name__ == '__main__': asyncio.run(main())
