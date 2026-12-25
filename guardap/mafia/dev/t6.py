"""what goes wrong in real life: no network, restart, hidden app, wrong codes, thrown out, strange names, quick double taps, keyboard"""
import asyncio, sys
from dev import *
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); W = a.p.wait_for_timeout; ok = []
        def t(n, x, info=''): ok.append((n, bool(x))); print('OK ' if x else 'BAD', n, info)
        home = lambda pg: pg.p.locator('#home').is_visible()
        await a.p.fill('#hc', 'ab'); await a.tap('[data-a=join]'); await W(200); t('short code', 'on' in (await a.p.locator('#toast').get_attribute('class') or ''), await a.text('#toast'))
        await a.p.fill('#hc', 'zzzzzz'); await a.tap('[data-a=join]'); await W(400); t('unknown code', await home(a) and 'نیست' in await a.text('#toast'), await a.text('#toast'))
        await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); c = r['code']; 
        # by code, by link, twice, and back again after a reload
        e = await Page.new(b, d, 1, name='<b onclick=alert(1)>x</b> "quote" *{n}* & very very long name indeed'); await e.p.fill('#hc', c.lower()); await e.tap('[data-a=join]'); await W(500); t('code in small letters', not await home(e)); await e.seat(4); await W(400); t('html in names is text', await a.p.evaluate('!document.querySelector("#seats b[onclick]") && document.querySelector(\'.seat[data-s="4"] .nm span\').textContent.length > 3'), await a.text('.seat[data-s="4"] .nm span'))
        await e.p.reload(); await e.p.wait_for_function('window._ready'); await W(500); t('reload brings me back to my place', r['seats'][4] and r['seats'][4]['uid'] == e.uid and not await home(e) and await e.p.locator('.seat.me').count() == 1)
        # two people tap the same place at the same moment
        f = await Page.new(b, d, 2, start={'c': c}); await asyncio.gather(f.seat(6), a.seat(6)); await W(500); w = r['seats'][6]['uid']; t('one place, two people', w in (a.uid, f.uid) and sum(q is not None for q in r['seats']) == 2, 'toast: %s | %s' % (await a.text('#toast'), await f.text('#toast')))
        for x in (a, f):
            if await x.p.locator('#sheet').is_visible(): await x.shut()
        if r['seats'][6]['uid'] != a.uid: await a.seat(7)
        else: await f.seat(7)
        await W(300)
        # the host's sheets: size smaller than the taken places, kick
        await a.tap('#bset'); await a.tap('[data-v="size=6"]'); await W(400); t('smaller table sends people to the audience', r['opts']['size'] == 6 and sum(q is not None for q in r['seats']) == 1 and len(r['watch']) == 2, [r['opts']['size'], len(r['watch'])]); await a.shut(); t('the page draws 6 places', await a.p.locator('.seat').count() == 6)
        await e.seat(1); await f.seat(2); await a.seat(0); await W(400); await a.seat(1); await W(250) if (await a.p.locator('.pu').count()) else None; await a.p.locator('[data-a=kick]').click(); await W(500); t('thrown out: home and a word', await home(e), await e.text('#toast')); await e.p.fill('#hc', c); await e.tap('[data-a=join]'); await W(400); t('cannot come back at once', await home(e), await e.text('#toast'))
        for i, s in ((5, 3), (6, 4), (7, 5)): d.add(r, i, s)
        # no network for 6 seconds, then again
        await f.ctx.set_offline(True); await W(3500); t('no network: a line at the top', await f.p.locator('#net').is_visible(), await f.text('#net')); await a.tap('[data-a=start]'); await W(400); t('started', r['phase'] == 'deal'); await f.ctx.set_offline(False); await W(5200); t('back in the game by itself', not await f.p.locator('#net').is_visible() and await f.p.evaluate('!document.querySelector("#card").hidden || document.querySelector(".bt.rc") !== null'), r['phase'])
        # hidden and shown again
        await f.p.evaluate('Object.defineProperty(document, "hidden", {configurable: true, get: () => true}); document.dispatchEvent(new Event("visibilitychange"))'); await W(600); await f.p.evaluate('Object.defineProperty(document, "hidden", {configurable: true, get: () => false}); document.dispatchEvent(new Event("visibilitychange"))'); await d.to('talk'); await W(400); t('shown again: up to date', await f.p.evaluate('document.querySelector("#bar .t b").textContent.length > 4'), await f.text('#bar .t b')); g = r['g']
        # double tap on a vote is off again, five quick taps end as the server says
        await d.to('vote'); 
        while g['vote']['cand'] == 0: await d.jump(5.1)
        x = a.p.locator('[data-a=vote]'); 
        for _ in range(5): await x.click()
        await W(400); t('five quick taps = voted', 0 in g['vote']['hands'] and 'sel' in await x.get_attribute('class'), g['vote']['hands'])
        # keyboard: only 330 px are left
        await d.to('talk'); s = g['turn']['seat']; print('speaker', s); u = {0: a, 2: f}.get(s)
        g['turn']['seat'] = 0; M._bump(r); d.st.after(r); await W(300); await a.tap('[data-a=chat]'); await a.p.set_viewport_size(dict(width=390, height=400)); await W(400); bx = await a.p.locator('#ci').bounding_box(); t('field above the keyboard', bx and bx['y'] + bx['height'] <= 400 and bx['y'] > 250, bx); await a.shot('y-keyboard'); await a.p.set_viewport_size(dict(width=390, height=745)); await a.shut()
        # a second game while alive: the page asks
        h2 = await ask_new(a); t('second table while alive', h2.get('err') == 'in_room', h2)
        await a.p.evaluate('window._back()'); await W(200); await a.tap('.ask [data-a=leave]'); await W(500); t('left: home, dead in the game', await home(a) and 0 not in g['live']); await a.p.evaluate('window._back()'); t('back on the first page closes the frame', await a.p.evaluate('window._closed === 1'))
        # group: the first one opens a table, the second one lands at it, strangers are refused
        k = await Page.new(b, d, 8, start={'g': '-100'}); await W(400); t('group: a table is made at once', not await home(k)); l = await Page.new(b, d, 9, start={'g': '-100'}); await W(400); q = [z for z in d.st.rooms.values() if z['chat'] == -100]; t('group: the second one is at the same table', len(q) == 1 and len(q[0]['watch']) == 2, len(q)); m = await Page.new(b, d, 10, start={'g': '-55'}); await W(400); t('not a member', await home(m), await m.text('#toast'))
        # the bot goes away and comes back with the same rooms
        path = d.st.path; await d.run.cleanup(); await W(1500); d2 = Dev(); d2.bots = d.bots; d.task.cancel()
        import shutil; o = M.Store; await d2.start(d.port); d2.st.path = path; await d2.st.open(); await W(5500); t('restart of the bot: still at the table', not await home(k) and len(d2.st.rooms) >= 1 and not await k.p.locator('#net').is_visible(), len(d2.st.rooms))
        er = [[z for z in x.er if '404' not in z and 'ERR_' not in z and 'Failed to load' not in z] for x in (a, e, f, k, l, m)]; t('no page errors', not any(er), er); print('%d checks, bad: %s' % (len(ok), [n for n, x in ok if not x])); await b.close(); await d2.stop()
async def ask_new(a): return await a.p.evaluate('window.mafiaHost.request("/wk/api/s/mf/new", {})')
asyncio.run(main())
