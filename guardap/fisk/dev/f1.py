"""home, waiting room, choosing the trump, playing a whole game by taps, round end, over"""
import asyncio, time
from fdev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, h=844); S = a.p.wait_for_timeout; await a.shot('f-home'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); await a.shot('f-lobby1'); r = d.room()
        w = await Page.new(b, d, 6, h=844, start={'c': r['code']}); d.add(r, 1, 1); d.add(r, 2, 2); await a.seat(0); await a.shot('f-lobby2'); d.do(d.uid(3) if 0 else a.uid, do='opts', opts={'goal': 3}); await a.tap('[data-a=start]'); await S(300); g = r['g']
        g['caller'] = 0; r['phase'] = 'pick'; M._turn(r, 0, 25, d.st.clock(), d.st.rng); d.st.after(r); await a.shot('f-pick'); await w.shot('f-pick-w'); await a.tap('.pks button >> nth=0'); done = 0; shots = 0; seen = set(); t0 = time.time()
        while r['phase'] != 'over' and time.time() - t0 < 230:
            g = r['g']; ph = r['phase']
            if ph in ('pick', 'play') and g['turn'] in (1, 2): u = d.uid(g['turn']); c = next(c for c in M.can(r, u) if c['do'] in ('pick', 'play')); d.do(u, do=c['do'], t=M.robot_card(g, g['turn']) if ph == 'play' else c['t'][0]); await S(120); continue
            if ph == 'pick' and g['turn'] == 0 and await a.p.locator('.pks button').count(): await a.p.locator('.pks button').nth(1).click(); await S(150); continue
            if ph == 'play' and g['turn'] == 0:
                await S(330); n = len(g['hands'][0]); k = (n, len(g['trick']))
                if n in (13, 9, 8, 5, 2) and n not in seen: seen.add(n); await a.shot('f-play%d' % n, .1); await w.shot('f-play%d-w' % n, .1) if n == 8 else None
                before = g['hands'][0][:]; bad = a.p.locator('#hand .c.no')
                if await bad.count() and shots < 3: shots += 1; await bad.first.click(force=True, position={'x': 12, 'y': 40}); await S(80); assert g['hands'][0] == before; print('refused:', await a.text('#toast'))
                l = M.legal(g, 0); await a.p.locator('#hand .c[data-c="%s"]' % M.robot_card(g, 0)).click(position={'x': 12, 'y': 40}); await S(140)
                if len(g['hands'][0]) == n: print('tap did nothing', n, l)
                done += 1; continue
            if ph in ('end',) and 'end' not in seen: seen.add('end'); await a.shot('f-end'); await w.shot('f-end-w')
            d.skew += .5 if ph != 'end' else 3; await S(110)
        await a.shot('f-over'); await w.shot('f-over-w'); print('cards tapped', done, 'phase', r['phase'], r['g']['score'], 'errors', a.er, w.er, 'sounds', await a.p.evaluate('mfPlayed.length')); await b.close(); await d.stop()
asyncio.run(main())
