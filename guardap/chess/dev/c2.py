"""real pages against the real server: whole games by taps and by pulling, every position on the glass compared with the server"""
import sys, re, random, time
from cdev import *
from c1 import tap
GRID = """()=>{const a=Array(64).fill('.');for(const e of document.querySelectorAll('.pc:not(.gone)')){const f=+e.style.getPropertyValue('--f'),r=+e.style.getPropertyValue('--r'),m=e.querySelector('img').src.match(/([wb])([a-z])\\.webp/),i=r*8+f;if(a[i]!=='.')return 'two on '+i;a[i]=m[1]==='w'?m[2].toUpperCase():m[2]}return a.join('')}"""
BAD = []
def ck(x, m, *d): print('ok  ' if x else 'FAIL', m, *([] if x else d)); (None if x else BAD.append(m))
async def at(pg, q, fl):
    f, r = 'abcdefgh'.index(q[0]), 8 - int(q[1]); f, r = (7 - f, 7 - r) if fl else (f, r); return await pg.p.evaluate("(([f,r])=>{const b=document.querySelector('#bd').getBoundingClientRect();return [b.left+(f+.5)*b.width/8,b.top+(r+.5)*b.height/8]})([%d,%d])" % (f, r))
async def pull(pg, a, z, fl):
    x, y = await at(pg, a, fl), await at(pg, z, fl); m = pg.p.mouse; await m.move(*x); await m.down(); await m.move(x[0] + 4, x[1] + 12, steps=3); await m.move(*y, steps=5); await m.up(); await pg.p.wait_for_timeout(60)
async def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9; a = await Page.new(b, d, 0, 390, 745); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = d.room(); await a.tap('#p2 .hb2'); o = await Page.new(b, d, 4, 320, 568, start={'c': r['code']}); w = await Page.new(b, d, 6, 430, 932, start={'c': r['code']}, lang='en'); await o.tap('#p1 .hb2'); await a.p.wait_for_timeout(400); await a.tap('[data-a=start]'); await a.p.wait_for_timeout(500)
        seen = set(); n = 0; same = True; t0 = time.time(); opening = ['e2e4', 'a7a6', 'e4e5', 'd7d5', 'e5d6', 'g8f6', 'g1f3', 'g7g6', 'f1e2', 'f8g7', 'e1g1', 'e8g8']      # en passant and both castlings
        def best(g):      # towards promotions and captures
            l = g['can']; pr = [m for m in l if len(m) == 5]; pw = [m for m in l if g['b'][M.SQ.index(M.AT[m[:2]])].lower() == 'p']; return rng.choice(pr) if pr else rng.choice(pw) if pw and rng.random() < .55 else rng.choice(l)
        while r['phase'] == 'play' and n < 190 and time.time() - t0 < 200:
            g = r['g']; s = g['t']; pg = (a, o)[s]; m = opening[n] if n < len(opening) else best(g); assert m in g['can'], m; piece = g['b'][M.SQ.index(M.AT[m[:2]])]; await (pull(pg, m[:2], m[2:4], s == 1) if rng.random() < .4 else tap(pg, m[:2], s == 1))
            if len(g['mvs']) == n and not await pg.p.locator('.pm').count(): await tap(pg, m[2:4], s == 1)
            if len(m) == 5: seen.add('promo'); await pg.p.locator('.pm [data-v=%s]' % m[4]).click()
            for i in range(40):
                if len(g['mvs']) > n: break
                await a.p.wait_for_timeout(25)
            if len(g['mvs']) == n: ck(False, 'move %d %s %s' % (n, m, piece), await pg.p.evaluate("document.querySelector('#toast').textContent")); break
            n += 1; ok = False
            for i in range(60):
                x = [await q.p.evaluate(GRID) for q in (a, o, w)]
                if x == [g['b'], g['b'][::-1], g['b']]: ok = True; break
                await a.p.wait_for_timeout(25)
            if not ok: same = False; ck(False, 'same picture after move %d %s' % (n, m), x, g['b']); break
        ck(same, 'all three phones show the server\'s board after each of %d moves (%.0f s), %s' % (n, time.time() - t0, seen)); ck(n >= 60 or r['phase'] == 'over', 'long enough', n)
        if r['phase'] == 'play': await o.p.locator('[data-a=resign]').click(); await o.tap('[data-a=resign2]')
        await a.p.wait_for_timeout(1500); print('over:', r['g']['why'], r['g']['win'], '|', await a.text('.pl'), '|', await o.text('.pl'), '|', await w.text('.pl')); await a.tap('[data-a=hide]'); await a.p.wait_for_timeout(200); ck(await a.p.locator('.pl').count() == 0, 'the result can be put away')
        await o.tap('[data-a=again]'); await a.p.wait_for_timeout(500); ck([q['uid'] for q in r['seats']] == [o.uid, a.uid], 'the colours change'); ck(await a.p.evaluate(GRID) == M.START[::-1], 'black at the lower end for me now')
        # alone against the robot, my connection breaks for a moment
        await o.tap('#bback'); await a.p.wait_for_timeout(400); ck(await a.p.locator('[data-a=start]').inner_text() == 'شروع با ربات', 'start with the robot'); await a.tap('[data-a=start]'); await a.p.wait_for_function("document.querySelectorAll('#sq .lm').length===2", timeout=9000); ck(True, 'the robot has moved'); g = r['g']; await a.p.wait_for_timeout(300)
        await tap(a, 'e7', True); await a.p.route('**/ch/act', lambda q: q.abort()); await tap(a, 'e5', True); await a.p.wait_for_timeout(600); ck(await a.p.evaluate(GRID) == g['b'][::-1] and len(g['mvs']) == 1, 'a move that did not arrive goes back'); await a.p.unroute('**/ch/act'); await tap(a, 'e7', True); await tap(a, 'e5', True); await a.p.wait_for_timeout(400); ck(len(g['mvs']) >= 2, 'then it works')
        await tap(a, 'd7', True) if g['t'] == 0 else None; await a.p.wait_for_timeout(200); await a.tap('#bchat'); await a.p.fill('#ci', 'سلام'); await a.p.keyboard.press('Enter'); await a.p.wait_for_timeout(400); ck(await a.p.locator('#cl .ms').count() == 1, 'chat'); await a.shut(); await a.tap('#bback'); await a.p.wait_for_timeout(200); ck('ربات' in await a.text('.ask'), 'leaving asks first'); await a.tap('[data-a=leave]'); await a.p.wait_for_timeout(300); ck(await a.p.evaluate("!document.querySelector('#home').hidden"), 'home')
        e = [x for x in a.er + o.er + w.er if 'ERR_FAILED' not in x]; ck(not e, 'no errors', e[:4]); ck([await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') for x in (a, o, w)] == [0, 0, 0], 'nothing sideways'); ck(set(await a.p.evaluate('mfPlayed')) >= {'move', 'take'}, 'sounds', await a.p.evaluate('mfPlayed.slice(0,20)'))
        await d.stop(); await b.close(); print('BAD', BAD)
if __name__ == "__main__": asyncio.run(main())
