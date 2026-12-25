"""voice through the real server: four real pages, everybody hears the speaker and nobody else"""
import asyncio, sys, time
from dev import *
LISTEN = """async ms => { const c = window._pc || (window._pc = new AudioContext()); await c.resume(); const m = window._pm || (window._pm = new Map()), out = {}; const end = Date.now() + ms; while (Date.now() < end) { for (const el of document.querySelectorAll('audio')) { const s = el.srcObject, u = el.dataset.uid; if (!s || !u) continue; let a = m.get(s); if (!a) { a = c.createAnalyser(); a.fftSize = 1024; c.createMediaStreamSource(s).connect(a); m.set(s, a); } const t = new Float32Array(1024); a.getFloatTimeDomainData(t); let e = 0; for (const x of t) e += x * x; const v = Math.sqrt(e / 1024); if (v > .005) out[u] = Math.max(out[u] || 0, el.muted || el.paused ? 0 : v); } await new Promise(z => setTimeout(z, 40)); } return out; }"""
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = a.p.wait_for_timeout
        P = [a] + [await Page.new(b, d, i, start={'c': r['code']}) for i in (1, 2, 3)]; w = await Page.new(b, d, 4, start={'c': r['code']}); await W(500)
        for i, x in enumerate(P): await x.seat([1, 3, 5, 7][i]); await W(120)
        await W(300); print('seats', [q and q['uid'] for q in r['seats']][:8]); 
        # waiting room: two microphones
        t = time.time(); await P[1].tap('[data-a=mic]'); await w.tap('[data-a=mic]'); await W(3500); h = [await x.p.evaluate(LISTEN, 1800) for x in P + [w]]; print('lobby hears', h, 'state', await P[1].text('.bt.mi'))
        assert '103' in h[0] and h[0]['103'] > .004 and '112' in h[2], h
        await a.tap('[data-a=start]'); await W(400); g = r['g']; await d.to('talk'); s = g['turn']['seat']; k = [1, 3, 5, 7].index(s); sp = P[k]; print('speaker', k, 'turn', g['turn']['kind'])
        on = 'on' in (await sp.p.locator('.bt.mi').get_attribute('class')).split()
        if not on: await sp.tap('[data-a=mic]')
        t = time.time(); await W(2600); h = [await x.p.evaluate(LISTEN, 1600) for x in P + [w]]; print('auto on' if on else 'tapped', 'hears', h); u = str(sp.uid); assert all(q.get(u, 0) > .005 for x, q in zip(P + [w], h) if x is not sp), h; assert all(set(z for z, v in q.items() if v > .005) <= {u} for q in h), h
        lv = await a.p.evaluate('document.querySelectorAll(".spk").length'); print('bars moving', lv)
        await sp.tap('[data-a=done]'); await W(500); s2 = g['turn'] and g['turn']['seat']; print('next', s2); q = P[[1, 3, 5, 7].index(s2)]
        if 'on' not in (await q.p.locator('.bt.mi').get_attribute('class')).split(): await q.tap('[data-a=mic]')
        await W(2200); h = [await x.p.evaluate(LISTEN, 1600) for x in P + [w]]; print('hears', h); u = str(q.uid); assert all(z.get(u, 0) > .005 for x, z in zip(P + [w], h) if x is not q), h; assert all(set(z for z, v in m.items() if v > .005) <= {u} for m in h), h
        # night: nobody but the mafia may hear anything
        await d.to('vote'); await d.to('night'); await W(1200); h = [await x.p.evaluate(LISTEN, 1600) for x in P + [w]]; print('night', h); assert all(not [v for v in m.values() if v > .005] for m in h), h
        print('errors', [[e for e in x.er if '404' not in e] for x in P + [w]]); await b.close(); await d.stop()
asyncio.run(main())
