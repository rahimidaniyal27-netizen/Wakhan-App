"""monkeys: three real pages tap whatever is there, bots do whatever they may; several games to the end"""
import asyncio, sys, random, time
from dev import *
MONKEY = """() => { const no = ["back", "leave", "chat", "code", "invite", "stand", "opt", "kick", "boss"], l = [...document.querySelectorAll('[data-a],.seat .ht')].filter(e => { if (e.dataset.a && no.includes(e.dataset.a) && Math.random() < .96) return false; const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && e.offsetParent !== null; }); if (!l.length) return ''; const open = !document.querySelector('#sheet').hidden || !document.querySelector('#card').hidden; const p = open ? l.filter(e => e.closest('#sheet,#card')) : l; const b = p.filter(e => e.dataset.a && !['aud', 'card', 'guide', 'note', 'mute'].includes(e.dataset.a)), z = p.filter(e => !e.dataset.a), q = Math.random(), m = q < .6 && b.length ? b : q < .95 && z.length ? z : p, e = m[Math.floor(Math.random() * m.length)]; if (!e) return ''; e.click(); return e.dataset.a || 'seat'; }"""
def bot(st, r, u, rng):
    c = [x for x in M.view(r, u, st.clock())['mine']['can'] if x['do'] not in ('leave', 'opts', 'kick', 'host', 'stand', 'seat', 'mic', 'again')]
    if not c: return
    x = rng.choice(c); d = x['do']; a = {'do': d}
    if d == 'say': a['text'] = rng.choice(['سلام', 'من شهروندم', 'به 5 شک دارم', 'hello *x* {n} <b>', 'نه'])
    elif d == 'night':
        a['k'] = x['k']; t = rng.sample(x['t'], min(len(x['t']), x['n'])); a['t'] = t if x['k'] in ('save', 'guns') else t[0]
        if x['k'] == 'bomb': a['code'] = rng.randint(1, 4)
        if x['k'] == 'guns': n = x['stock']; a['real'] = [i < n and rng.random() < .6 for i in range(len(t))]
    elif d in ('hand', 'vote'): a['on'] = rng.random() < .7
    elif d == 'sign': a['v'] = rng.choice([1, -1, 0])
    elif d == 'code': a['code'] = rng.randint(1, 4)
    if 't' in x and d not in ('night',): a['t'] = rng.choice(x['t'])
    try: st.do(r, u, a)
    except M.Refuse: pass
async def main(secs, seed):
    rng = random.Random(seed); random.seed(seed)
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.hint'); r = d.room(); W = asyncio.sleep; end = time.time() + secs; games = 0; seen = {}; ph = set(); taps = {}
        P = [a, await Page.new(b, d, 1, w=360, h=640, lang='ps', start={'c': r['code']}), await Page.new(b, d, 2, lang='en', start={'c': r['code']}), await Page.new(b, d, 18, start={'c': r['code']})]
        for i in range(3, 14): d.add(r, i)
        while time.time() < end:
            if d.st.rooms.get(r['code']) is not r: r = d.room()
            if r['phase'] in ('lobby', 'over'):
                if r['phase'] == 'over': games += 1; await W(.4); d.st.do(r, r['host'], {'do': 'again'}); await W(.2)
                size = rng.choice([8, 10, 12, 14, 16]); d.st.do(r, r['host'], {'do': 'opts', 'opts': {'size': size, 'intro': rng.choice([None, True, False]), 'reveal': rng.random() < .5, 'talk': 30}})
                people = [q['uid'] for q in r['watch'] if q['uid'] != d.uid(18)]; rng.shuffle(people)
                for u in people:
                    free = [s for s in range(size) if r['seats'][s] is None]
                    if free and rng.random() < .95: d.st.do(r, u, {'do': 'seat', 't': rng.choice(free)})
                await W(.3)
                if sum(q is not None for q in r['seats']) >= 4: d.st.do(r, r['host'], {'do': 'start'})
                await W(.2); continue
            ph.add(r['phase'] + ('' if not r['g'] or not r['g']['shot'] else '+shot'))
            for u in rng.sample(sorted(d.bots), 5):
                if M.person(r, u): bot(d.st, r, u, rng)
            d.st.after(r)
            for x in P:
                if rng.random() < .7: k = await x.p.evaluate(MONKEY); taps[k] = taps.get(k, 0) + 1
                if await x.p.locator('#home').is_visible(): await x.p.evaluate('c => { document.querySelector("#hc").value = c; document.querySelector("[data-a=join]").click(); }', r['code'])
            if rng.random() < .75: await d.jump(rng.choice([4, 10, 20, 35]))
            await W(.05)
        er = [[z for z in x.er if 'Failed to load' not in z] for x in P]; print('games', games, 'phases', sorted(ph), 'taps', dict(sorted(taps.items(), key=lambda x: -x[1]))); print('errors', er); bad = await asyncio.gather(*[x.p.evaluate('document.body.innerText.match(/undefined|NaN|\\[object|\\{[a-z]\\}/g)') for x in P]); print('odd words', bad); await b.close(); await d.stop()
asyncio.run(main(float(sys.argv[1]), int(sys.argv[2])))
