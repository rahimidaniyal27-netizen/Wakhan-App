"""real-life cases: silence at the seats, taking a robot's place, falling asleep and coming back, leaving and returning, chat, closed table, links, stuck answers, sizes, languages, monkeys"""
import asyncio, random, sys
from fdev import *
OK = []
def t(n, x, i=''): OK.append((n, bool(x))); print('OK ' if x else 'BAD', n, i)
def er(*p): return [e for a in p for e in a.er if '404' not in e]
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, h=844); S = lambda ms: asyncio.sleep(ms / 1000); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = d.room(); code = r['code']
        for i in (0, 1, 2): await a.seat(i); await S(200)
        t('moving between places', r['seats'][2] and r['seats'][2]['uid'] == a.uid and sum(q is not None for q in r['seats']) == 1); t('the seats are silent', await a.p.evaluate('mfPlayed.length') == 0)
        w = await Page.new(b, d, 6, h=844, start={'c': code}); await w.seat(3); await S(300); t('sits down by a link', r['seats'][3]['uid'] == w.uid); await a.tap('#bset'); await a.p.locator('[data-v="goal=5"]').click(); await a.p.locator('[data-v="secs=15"]').click(); await S(300); await a.shot('g-set'); t('settings', (r['opts']['goal'], r['opts']['secs']) == (5, 15)); await a.shut()
        await a.tap('[data-a=invite]'); t('invitation', code in str(await a.p.evaluate('_share')) and 'fisk_' + code in str(await a.p.evaluate('_share'))); await a.tap('[data-a=start]'); await S(400); g = r['g']; t('started with 2 robots', sum(bool(q.get('bot')) for q in r['seats']) == 2)
        x = await Page.new(b, d, 4, h=844, start={'c': code}); await x.tap('[data-a=take]'); await S(400); t('a late friend takes a robot\'s hand', r['seats'][0]['uid'] == x.uid and not r['seats'][0]['gone']); y = await Page.new(b, d, 5, h=844, start={'c': code}); await y.p.locator('.seat.rob .ht').click(); await S(300); t('... also by a tap on the robot', r['seats'][1]['uid'] == y.uid)
        for q in (a, w): await q.tap('#bchat')
        await a.p.fill('#ci', 'سلام به همه'); await a.p.keyboard.press('Enter'); await S(500); t('chat', 'سلام به همه' in await w.text('#cl')); await w.shut(); await a.shut(); await a.p.wait_for_timeout(200); await w.shot('g-bubble', .1); t('bubble at the table', await w.p.locator('#say .sp').count() == 1)
        r['phase'] = 'play'; g.update(trump='h', caller=2); M._turn(r, 2, 15, d.st.clock(), d.st.rng); d.st.after(r)      # a sleeps through two turns
        for _ in range(400):
            if r['seats'][2].get('auto') or r['phase'] == 'over': break
            for s, q in ((0, x), (1, y), (3, w)):
                if g['turn'] == s and r['phase'] == 'play': d.do(q.uid, do='play', t=M.robot_card(g, s))
            d.skew += 1; await S(25)
        await a.shot('g-auto'); t('asleep: a robot plays', r['seats'][2].get('auto') and await a.p.locator('[data-a=wake]').count() == 1); await a.tap('[data-a=wake]'); await S(500); t('back again', not r['seats'][2].get('auto') and await a.p.locator('#hand .c').count() >= 1)
        await y.p.evaluate('_back()'); await S(150); await y.shot('g-leave'); await y.tap('[data-a=leave]'); await S(400); t('left: a robot goes on', r['seats'][1]['gone'] and await y.p.locator('#home .hb').is_visible()); await y.p.fill('#hc', code); await y.tap('.hj button'); await S(500); t('and may come back to the own hand', not r['seats'][1]['gone'] and r['seats'][1]['uid'] == y.uid and await y.p.locator('.seat.me').count() == 1)
        z = await Page.new(b, d, 0, h=844); await S(300); t('opened again: the running game is there', await z.p.locator('.seat.me').count() == 1); o = M.new_room('ZZZ234', 9999, 'other', d.st.clock()); d.st.rooms['ZZZ234'] = o; d.st.where[9999] = 'ZZZ234'; d.st.after(o); z2 = await Page.new(b, d, 5, start={'c': 'ZZZ234'}); await S(300); t('elsewhere in a game: asks', await z2.p.locator('[data-a=resume]').count() == 1); await z2.tap('[data-a=resume]'); await S(400); t('... and goes back to it', await z2.p.locator('.seat.me').count() == 1)
        d.st.drop(o); d.st.drop(r); await S(1200); t('a closed table: everybody lands at home', await w.p.locator('#home .hb').is_visible()); t('no page errors', not er(a, w, x, y, z, z2), er(a, w, x, y, z, z2)[:3]); await a.ctx.close()
        for q in (w, x, y, z, z2): await q.ctx.close()
        for n, (wi, he, la) in enumerate(((320, 480, 'fa'), (320, 568, 'ps'), (375, 560, 'en'), (430, 932, 'fa'), (768, 1024, 'en'), (360, 640, 'fa'))):      # sizes and languages with the fullest hand
            i = 7 + n; a = await Page.new(b, d, i, w=wi, h=he, lang=la, name='عبدالرحمن محمدزاده طولانی' if n % 2 else None); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = next(q for q in d.st.rooms.values() if K_person(q, a.uid)); await a.seat(0); await S(150); await a.shot('h%d-lobby' % n); await a.tap('[data-a=start]'); await S(200); g = r['g']; r['phase'] = 'play'; g.update(trump='d', caller=1); M._turn(r, 1, 15, d.st.clock(), d.st.rng)
            for s in (1, 2, 3): c = M.robot_card(g, s); g['turn'] == s and M._play(r, c, d.st.clock(), d.st.rng)
            r['until'] += 100; d.st.after(r); await S(700); await a.shot('h%d-play' % n)
            bad = await a.p.evaluate("""() => { const W = innerWidth, H = innerHeight, o = [], R = q => [...document.querySelectorAll(q)].map(e => e.getBoundingClientRect()); for (const r of R('#hand .c')) if (r.left < 0 || r.right > W || r.bottom > H || r.top < 0) o.push('card out'); const l = [...document.querySelectorAll('#hand .c')].map(e => [+e.style.zIndex, e.getBoundingClientRect()]).sort((a, b) => a[0] - b[0]); for (let i = 1; i < l.length; i++) if (l[i][1].top - l[i - 1][1].top < 30 && l[i][1].left - l[i - 1][1].left < 35) o.push('narrow ' + (l[i][1].left - l[i - 1][1].left)); const h = R('#hint')[0], me = R('.seat.me .nm')[0], top = R('.seat.T .pt')[0], sc = R('#sc')[0]; if (me.bottom > h.top + 3) o.push('name on note ' + (me.bottom - h.top)); if (top.top < sc.bottom - 1) o.push('partner under score ' + (sc.bottom - top.top)); if (Math.min(...R('#hand .c').map(r => r.top)) < h.bottom - 6) o.push('hand on note'); for (const r of R('.seat .pt')) if (r.left < 0 || r.right > W) o.push('seat out'); return o; }""")
            t('fits %dx%d %s' % (wi, he, la), not bad and len(g['hands'][0]) == 13, bad); t('  no errors', not er(a), er(a)[:2]); await a.ctx.close(); d.st.drop(r)
        ps = [await Page.new(b, d, 14 + i, h=700) for i in range(3)]; rnd = random.Random(3); M.THINK = (.05, .1)      # monkeys
        await ps[0].tap('[data-a=make]'); await ps[0].p.wait_for_selector('.lb'); code = next(iter(d.st.rooms))
        for q in ps[1:]: await q.p.fill('#hc', code); await q.tap('.hj button')
        n = 0
        for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 420):
            q = rnd.choice(ps); l = q.p.locator('button:visible, #hand .c:visible'); k = await l.count(); d.skew += rnd.choice((0, 0, .5, 2))
            if k:
                try: await l.nth(rnd.randrange(k)).click(timeout=300, force=True, position={'x': 8, 'y': 14}); n += 1
                except Exception: pass
            if rnd.random() < .05: await q.p.reload()
        await S(500); t('monkeys', not er(*ps) and not d.err, (n, er(*ps)[:3])); await b.close(); await d.stop(); print(len(OK), 'checks, bad:', [n for n, x in OK if not x])
K_person = M.K.person
asyncio.run(main())
