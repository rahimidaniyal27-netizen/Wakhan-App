"""the microphone is really given back to the phone when it is not needed, and a stuck answer does not stop the page"""
import asyncio
from dev import *
SPY = """(() => { window._tr = []; const g = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); navigator.mediaDevices.getUserMedia = async c => { const s = await g(c); _tr.push(...s.getAudioTracks()); return s; }; })()"""
LIVE = '() => _tr.filter(t => t.readyState === "live").length'
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); W = a.p.wait_for_timeout; ok = []
        def t(n, x, i=''): ok.append((n, bool(x))); print('OK ' if x else 'BAD', n, i)
        await a.p.evaluate(SPY); live = lambda: a.p.evaluate(LIVE)
        await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); g = None
        for i in range(1, 6): d.add(r, i, i)
        await a.seat(0); await W(300); await a.tap('[data-a=mic]'); await W(900); t('waiting room: on', await live() == 1 and next(q for q in r['seats'] if q and q['uid'] == a.uid)['mic'], await live())
        await a.tap('[data-a=mic]'); await W(600); t('waiting room: off = given back', await live() == 0, await live())
        await a.tap('[data-a=start]'); await W(400); g = r['g']; await d.to('talk'); g['turn']['seat'] = 0; g['queue'] = [1, 2, 3]; M._bump(r); d.st.after(r); await W(400)
        t('my turn starts closed', await live() == 0); await a.tap('[data-a=mic]'); await W(900); t('my turn: on', await live() == 1 and 'on' in (await a.p.locator('.bt.mi').get_attribute('class')).split())
        g['turn']['seat'] = 1; g['queue'] = [2, 3]; M._bump(r); d.st.after(r); await W(500); t('others speak: kept ready, but silent', await live() == 1 and not await a.p.evaluate('_tr.some(t => t.enabled)'))
        await d.to('vote'); await d.to('night'); await W(500); t('night: silent', not await a.p.evaluate('_tr.some(t => t.enabled)'))
        await d.to('talk'); await W(300); g['turn']['seat'] = 2; g['live'].remove(0); M._bump(r); d.st.after(r); await W(2200); t('out of the game: given back', await live() == 0, await live())
        g['win'] = 'c'; M._over(r, d.st.clock()); d.st.after(r); await W(500); await a.tap('[data-a=mic]'); await W(800); t('after the game: on', await live() == 1)
        d.do(a.uid, do='again'); d.st.after(r); await W(600); t('new round: closed and given back', r['phase'] == 'lobby' and await live() == 0, (r['phase'], await live()))
        # the answer of one long question never comes
        await a.p.evaluate("""() => { const o = parent.mafiaHost || mafiaHost, q = o.request; let n = 0; o.request = (u, x) => u.includes('state?') && !n++ ? new Promise(() => {}) : q(u, x); }""")
        n = await a.p.evaluate('document.querySelectorAll(".seat:not(.empty)").length'); d.add(r, 7, 7); await W(500); d.add(r, 8, 8); await W(30000); m = await a.p.evaluate('document.querySelectorAll(".seat:not(.empty)").length'); t('a stuck answer is given up', m == sum(q is not None for q in r['seats']), (n, m))
        t('no page errors', not [e for e in a.er if '404' not in e], a.er[-1:]); print('%d checks, bad: %s' % (len(ok), [n for n, x in ok if not x])); await b.close(); await d.stop()
asyncio.run(main())
