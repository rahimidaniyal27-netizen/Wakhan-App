"""both games: whole tables with random people (answers, tries, leaving, sleeping, saving, restarts), fixed cases, then the real routes"""
import asyncio, json, random, sys, tempfile, time
import wparty, wquiz, wword, wparty_data as D
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
N = 0
def ok(x, m=''):
    global N; N += 1
    if not x: raise AssertionError(m)
def room(G, cnt, rng, now=1000., **o):
    r = G.new_room('ABC234', 1, 'u1', now); [G.join(r, i, 'u%d' % i, now) for i in range(2, 11)]
    for i in range(1, cnt + 1): ok(G.act(r, i, {"do": "seat", "t": i - 1}, now, rng) is None)
    if o: ok(G.act(r, 1, {'do': 'opts', 'opts': o}, now, rng) is None)
    return r
def secret(G, r, v):
    """nothing that is not due yet may be in what goes out"""
    s = json.dumps(v, ensure_ascii=False); g = r['g']
    if not g or r['phase'] == 'over': return
    if G.kind == 'word': ok(any(w == g['word'] for w, _ in (v.get('my') or {}).get('rows', [])) or (g['show'] not in s and g['word'] not in s), 'the word leaks'); ok('full' not in v['g'] and 'word' not in v['g']); ok(all(set(c) <= set('gyx') and len(c) == 5 for rows in v['g']['grid'] for c in rows))
    elif g['stage'] == 'ask': ok('right' not in v['g'] and 'pick' not in v['g'] and '"a"' not in s, 'the answer leaks')
def check(G, r, now):
    for u in G.K.people(r):
        v = G.view(r, u, now); secret(G, r, v); c = {c['do'] for c in v['mine']['can']}
        if v['me'] is None: ok(not c & {'ans', 'guess'})
        if r['phase'] == 'over': ok(not c & {'ans', 'guess', 'start'} and v['g']['win'] is not None)
WHY = {}
def game(G, seed):
    rng = random.Random(seed); now = 1000.; n = rng.randint(1, G.N); quiz = G.kind == 'quiz'; o = {'n': rng.choice((5, 10, 15)), 'secs': rng.choice((10, 15, 20)), 'cat': rng.choice(('all',) + D.CATS)} if quiz else {'lang': rng.choice(('fa', 'en')), 'mins': rng.choice((2, 3, 5))}
    r = room(G, n, rng, now, **o); ok(G.act(r, 1, {'do': 'start'}, now, rng) is None); asleep = set(); steps = 0; smart = rng.random()
    while r['phase'] != 'over':
        steps += 1; ok(steps < 9000, 'stuck'); g = r['g']
        if steps % 5 == 0: check(G, r, now)
        if rng.random() < .03: r = json.loads(json.dumps(r)); g = r['g']
        if rng.random() < .005: by = rng.uniform(1, 400); left = r['until'] - now; now += by; G.shift(r, by, now); ok(abs(r['until'] - now - left) < 1e-6)
        for u in range(1, n + 1):
            if rng.random() < (.08 if u in asleep else .01): asleep ^= {u}
        G.touch(r, [u for u in range(1, 11) if u not in asleep], now)
        for u in rng.sample(range(1, 11), 10):
            if r['phase'] == 'over' or u in asleep or G.K.person(r, u) is None: continue
            s = G.K.seat_of(r, u); c = {c['do']: c for c in G.can(r, u)}
            if quiz and 'ans' in c and rng.random() < .5:
                q = g['qs'][g['i']]; b = json.dumps(g['pick']); ok(G.act(r, u, {'do': 'ans', 't': rng.choice([4, -1, None, '1', 1.0])}, now, rng) == 'target' and json.dumps(r['g']['pick']) == b); ok(G.act(r, u, {'do': 'ans', 't': 0, 'q': g['i'] - 1}, now, rng) == 'target')
                t = q['a'] if rng.random() < smart else rng.randrange(4); i = g['i']; sc = g['score'][s]; ok(G.act(r, u, {'do': 'ans', 't': t, 'q': i}, now, rng) is None)
                if r['phase'] == 'play' and r['g']['i'] == i: ok(G.act(r, u, {'do': 'ans', 't': 1 - t % 2}, now, rng) == 'no', 'two answers')
            elif not quiz and 'guess' in c and rng.random() < .25:
                for w in ('', 'ab', None, 7, 'abcdef', 'ab1de', 'اب cd', ['a'] * 5, 'x' * 40): ok(G.act(r, u, {'do': 'guess', 'w': w}, now, rng) == 'target', w)
                abc = wparty.ABC[g['lang']]; w = g['word'] if rng.random() < smart * .3 else ''.join(rng.choice(abc) for _ in range(5)); k = len(g['rows'][s]); ok(G.act(r, u, {'do': 'guess', 'w': w, 'n': k + 1}, now, rng) == 'target'); ok(G.act(r, u, {'do': 'guess', 'w': w.lower(), 'n': k}, now, rng) is None)
                if r['phase'] == 'play': ok(len(r['g']['rows'][s]) == k + 1 and r['g']['rows'][s][-1][1] == wparty.colours(w, g['word']))
            elif s is None and rng.random() < .05: ok(G.act(r, u, {'do': rng.choice(['ans', 'guess', 'seat', 'start']), 't': 0, 'w': 'abcde'}, now, rng) in ('no', 'phase', 'host', 'bad'))
            elif rng.random() < .004: G.act(r, u, {'do': 'leave'}, now, rng)
            elif rng.random() < .03: G.act(r, u, {'do': 'say', 'text': 'hi'}, now, rng)
        now += rng.choice((.2, .5, 1, 2.5)); G.tick(r, now, rng)
    g = r['g']; check(G, r, now); WHY[G.kind + ' ' + g['why']] = WHY.get(G.kind + ' ' + g['why'], 0) + 1; v = G.public(r)
    if quiz: ok(all(0 <= g['score'][s] <= 200 * len(g['qs']) and g['ok'][s] <= g['i'] + 1 for s in range(G.N))); ok(all(g['score'][s] == max(g['score']) for s in g['win'])); ok(g['why'] != 'done' or g['i'] == len(g['qs']) - 1)
    else: ok(v['g']['word'] == g['show'] and (g['win'] == [] or g['rows'][g['win'][0]][-1][0] == g['word'])); ok(all(len(x) <= 6 for x in g['rows']) and all((f is None) or f['ok'] == (g['rows'][s][-1][0] == g['word'] if g['rows'][s] else False) for s, f in enumerate(g['fin'])))
    h = next((u for u in range(1, 11) if G.K.person(r, u) and any(c['do'] == 'again' for c in G.can(r, u))), None)
    if h: G.touch(r, [h], now); ok(G.act(r, h, {'do': 'again'}, now, rng) is None and r['phase'] == 'lobby' and r['g'] is None and all(p is None or not p['gone'] for p in r['seats']))
    return steps
def cases():
    rng = random.Random(2); Q, W = wquiz.G, wword.G; D_ = lambda G, r, u, now, **a: G.act(r, u, a, now, rng)
    r = room(Q, 3, rng, 0., n=5, secs=10); ok(D_(Q, r, 2, 0., do='start') == 'host' and D_(Q, r, 1, 0., do='opts', opts={'n': 7}) == 'bad' and D_(Q, r, 1, 0., do='opts', opts={'cat': 'x'}) == 'bad' and D_(Q, r, 1, 0., do='opts', opts={'lang': 'en'}) == 'bad'); D_(Q, r, 1, 0., do='start'); g = r['g']; ok(g['stage'] == 'ready' and D_(Q, r, 1, 1., do='ans', t=0) == 'no')
    Q.touch(r, [1, 2, 3], 3.); Q.tick(r, 3., rng); ok(g['stage'] == 'ask' and g['i'] == 0 and r['until'] == 13.); a = g['qs'][0]['a']; ok(D_(Q, r, 1, 3., do='ans', t=a) is None and D_(Q, r, 2, 8., do='ans', t=a) is None and g['stage'] == 'ask'); v = Q.view(r, 3, 8.); ok(v['g']['done'] == [True, True] + [False] * 6 and v['my'] == {'pick': None} and Q.view(r, 1, 8.)['my'] == {'pick': a})
    ok(D_(Q, r, 3, 12.9, do='ans', t=(a + 1) % 4) is None and g['stage'] == 'show' and g['gain'][:3] == [200, 150, 0] and g['score'][:3] == [200, 150, 0] and r['until'] == 16.9, (g['gain'], r['until'])); v = Q.view(r, 5, 13.); ok(v['g']['right'] == a and v['g']['pick'][:3] == [a, a, (a + 1) % 4])
    Q.touch(r, [1, 2, 3], 16.9); Q.tick(r, 16.9, rng); ok(g['i'] == 1 and g['stage'] == 'ask'); Q.touch(r, [1], 20.); [(Q.touch(r, [1], t), Q.tick(r, float(t), rng)) for t in range(21, 27)]; ok(g['stage'] == 'ask', 'the others still have a connection for some seconds'); ok(D_(Q, r, 1, 26., do='ans', t=0) is None)
    for t in range(27, 80):
        Q.touch(r, [1], t); Q.tick(r, float(t), rng)
        if r['phase'] == 'play' and g['stage'] == 'ask' and g['pick'][0] is None: t0 = t; ok(D_(Q, r, 1, float(t), do='ans', t=g['qs'][g['i']]['a']) is None); ok(g['stage'] == 'show', 'who sleeps does not hold up the others (%d)' % t)
    ok(r['phase'] == 'over' and g['win'] == [0] and g['why'] == 'done', (r['phase'], g['i'])); ok(D_(Q, r, 2, 80., do='again') is None and [p and p['uid'] for p in r['seats']][:3] == [1, 2, 3])
    r = room(Q, 2, rng, 0., n=5); D_(Q, r, 1, 0., do='start'); [(Q.touch(r, [1, 2], t), Q.tick(r, float(t), rng)) for t in range(0, 200)]; ok(r['phase'] == 'over' and r['g']['win'] == [] and r['g']['score'] == [0] * 8, 'nobody answers: no winner')
    r = room(Q, 2, rng, 0.); D_(Q, r, 1, 0., do='start'); ok(D_(Q, r, 1, 1., do='leave') is None and r['phase'] == 'play' and r['seats'][0]['gone'] and r['host'] == 2); ok(D_(Q, r, 2, 1., do='leave') is None and r['phase'] == 'over' and r['g']['why'] == 'left')
    used = set()
    r = room(Q, 1, rng, 0., n=10)
    for k in range(2):
        D_(Q, r, 1, 0., do='start'); qs = {q['t'][0] for q in r['g']['qs']}; ok(len(qs) == 10 and not qs & used, 'no question twice'); used |= qs; ok(all(sorted(x[0] for x in q['o']) == sorted(y[0] for y in next(z for z in D.QUIZ if z[1][0] == q['t'][0])[2]) and q['o'][q['a']] == list(next(z for z in D.QUIZ if z[1][0] == q['t'][0])[2][0]) for q in r['g']['qs'])); r['phase'] = 'over'; D_(Q, r, 1, 0., do='again')
    r = room(W, 3, rng, 0., lang='en', mins=2); D_(W, r, 1, 0., do='start'); g = r['g']; ok(g['word'] in D.WORDS['en'] and D_(W, r, 1, 1., do='guess', w=g['word']) == 'no'); W.touch(r, [1, 2, 3], 3.); W.tick(r, 3., rng); ok(g['stage'] == 'go' and r['until'] == 123.)
    wrong = next(w for w in D.WORDS['en'] if w != g['word']); ok(D_(W, r, 2, 5., do='guess', w=wrong) is None and D_(W, r, 1, 9., do='guess', w=' ' + g['word'].lower() + ' ') is None and g['fin'][0] == {'ok': True, 'n': 1, 'sec': 6.0} and g['rank'] == [0] and r['phase'] == 'play'); ok(D_(W, r, 1, 9., do='guess', w=wrong) == 'no')
    v = W.view(r, 3, 9.); ok(v['g']['grid'][0] == ['ggggg'] and v['g']['grid'][1] == [wparty.colours(wrong, g['word'])] and v['my'] == {'rows': []} and W.view(r, 2, 9.)['my']['rows'] == [[wrong, wparty.colours(wrong, g['word'])]])
    for k in range(5): ok(D_(W, r, 2, 10., do='guess', w=wrong) is None)
    ok(g['fin'][1] == {'ok': False, 'n': 6, 'sec': 7.0} and r['phase'] == 'play'); ok(D_(W, r, 3, 11., do='leave') is None and r['phase'] == 'over' and g['win'] == [0] and g['fin'][2]['left']); v = W.view(r, 2, 11.); ok(v['g']['word'] == g['show'] and v['g']['full'][1] == [wrong] * 6)
    r = room(W, 2, rng, 0., mins=2); D_(W, r, 1, 0., do='start'); [(W.touch(r, [1, 2], t), W.tick(r, float(t), rng)) for t in range(0, 124)]; ok(r['phase'] == 'over' and r['g']['why'] == 'time' and r['g']['win'] == [] and wparty.norm(r['g']['show'], 'fa') == r['g']['word'])
    ok(all(wparty.norm(w, l) for l in ('fa', 'en') for w in D.WORDS[l]), 'every word of the lists can be typed')
    # who is away keeps the tries: the others wait 90 s, not longer; if nobody is here, nobody waits and the clock decides
    r = room(W, 2, rng, 0., lang='en', mins=5); D_(W, r, 1, 0., do='start'); g = r['g']; W.touch(r, [1, 2], 3.); W.tick(r, 3., rng); wrong = next(w for w in D.WORDS['en'] if w != g['word']); ok(g['stage'] == 'go' and D_(W, r, 1, 5., do='guess', w=g['word']) is None and r['phase'] == 'play')
    for t in range(6, 60): W.touch(r, [1], float(t)); W.tick(r, float(t), rng)
    ok(r['phase'] == 'play' and not r['seats'][1]['on'] and r['seats'][0]['on'], 'the game waits for who is away'); ok(D_(W, r, 2, 60., do='guess', w=wrong) is None and len(g['rows'][1]) == 1 and r['phase'] == 'play', 'back in time: the tries are still there')
    for t in range(61, 151): W.touch(r, [1], float(t)); W.tick(r, float(t), rng)
    ok(r['phase'] == 'play', '90 s are not over'); W.touch(r, [1], 151.); W.tick(r, 151., rng); ok(r['phase'] == 'over' and g['why'] == 'done' and g['win'] == [0] and g['fin'][1] is None, 'after 90 s the others do not wait any longer')
    r = room(W, 1, rng, 0., lang='en', mins=2); D_(W, r, 1, 0., do='start'); g = r['g']; W.touch(r, [1], 3.); W.tick(r, 3., rng)
    for t in range(4, 122): W.tick(r, float(t), rng)
    ok(r['phase'] == 'play' and not r['seats'][0]['on'], 'alone and away: only the clock ends it'); ok(D_(W, r, 1, 122., do='guess', w=g['word']) is None and r['phase'] == 'over' and g['win'] == [0])
    r = room(W, 2, rng, 0., lang='en', mins=2); D_(W, r, 1, 0., do='start'); g = r['g']; W.touch(r, [1, 2], 3.); W.tick(r, 3., rng)
    for t in range(4, 130): W.tick(r, float(t), rng)
    ok(r['phase'] == 'over' and g['why'] == 'time' and g['win'] == [], 'nobody here at all: the time ends it')
    # who has found the word cannot write it into the chat while the others look for it; nobody else is checked (no free test of a guess)
    r = room(W, 3, rng, 0., lang='en', mins=5); D_(W, r, 1, 0., do='start'); g = r['g']; W.touch(r, [1, 2, 3], 3.); W.tick(r, 3., rng); w = g['word']; ok(D_(W, r, 2, 4., do='say', text=w) is None and D_(W, r, 4, 4., do='say', text=w) is None); ok(D_(W, r, 1, 5., do='guess', w=w) is None); n = len(r['say']['all'])
    for x in (w, w.lower(), ' '.join(w), 'it is ' + '.'.join(w.lower()) + '!', '-'.join(w), w[:2] + '\n' + w[2:], w[0] + '1' + w[1:]): ok(D_(W, r, 1, 6., do='say', text=x) == 'secret', x)
    ok(len(r['say']['all']) == n and D_(W, r, 1, 7., do='say', text='gg') is None and D_(W, r, 1, 7., do='say', text=[w]) == 'bad' and D_(W, r, 3, 7., do='say', text=w) is None); wrong = next(x for x in D.WORDS['en'] if x != w)
    for k in range(6): D_(W, r, 2, 8., do='guess', w=wrong)
    ok(g['fin'][1]['ok'] is False and D_(W, r, 2, 9., do='say', text=w) is None, 'who failed does not know it'); ok(D_(W, r, 3, 10., do='guess', w=w) is None and r['phase'] == 'over' and D_(W, r, 1, 40., do='say', text=w) is None, 'after the end everybody may')
    r = room(W, 2, rng, 0., lang='fa', mins=5); D_(W, r, 1, 0., do='start'); g = r['g']; W.touch(r, [1, 2], 3.); W.tick(r, 3., rng); w = g['word']; ok(D_(W, r, 1, 5., do='guess', w=g['show']) is None and g['fin'][0]['ok'])
    for x in (g['show'], w, ' '.join(w), '\u200c'.join(w), '\u0640'.join(w), '\u064e'.join(w) + '!', w.replace('ی', 'ي').replace('ک', 'ك'), 'کلمه ' + w + ' است'): ok(D_(W, r, 1, 6., do='say', text=x) == 'secret', x)
    ok(D_(W, r, 1, 7., do='say', text='خوب') is None)
    r = room(Q, 2, rng, 0.); D_(Q, r, 1, 0., do='start'); Q.touch(r, [1, 2], 3.); Q.tick(r, 3., rng); ok(D_(Q, r, 1, 4., do='ans', t=0) is None and D_(Q, r, 1, 5., do='say', text=r['g']['qs'][0]['o'][0][0]) is None, 'the quiz has no such rule')
async def http(mod, route):
    path = tempfile.mkdtemp() + '/c.json'; G = mod.G; quiz = G.kind == 'quiz'
    async def who(q): a = q.headers.get('X-Init-Data', ''); return {'id': int(a), 'first_name': 'n' + a} if a.isdigit() else None
    J = lambda o, status=200: web.Response(text=json.dumps(o), content_type='application/json', status=status)
    async def member(c, u): return u != 66
    async def up():
        app = web.Application(); st = mod.install(app, {'_mini_user': who, '_mini_pic': lambda u: '/p/%d' % u, '_mini_cov': lambda c: c == -5, 'v_member': member, 'ice_servers': lambda u: [], 'J': J}, path); c = TestClient(TestServer(app)); await c.start_server(); return st, c
    st, c = await up()
    async def call(u, name, body=None, **q): x = await c.request('POST' if body is not None else 'GET', '/wk/api/s/%s/%s' % (route, name), json=body, params={k: str(v) for k, v in q.items()}, headers={'X-Init-Data': str(u)}); return x.status, await x.json()
    async def do(u, **a): return (await call(u, 'act', {'code': code, 'a': a}))[1]
    ok((await call('', 'rooms'))[0] == 401); s, a = await call(1, 'new', {'chat': -5}); ok(a['ok'], a); code = a['v']['code']; ok((await call(66, 'join', {'code': code}))[1]['err'] == 'not_member')
    for u in (2, 3): ok((await call(u, 'join', {'code': code.lower()}))[1]['ok'])
    ok((await do(1, do='start'))['err'] == 'few'); ok((await do(1, do='seat', t=0))['ok'] and (await do(2, do='seat', t=1))['ok'] and (await do(3, do='seat', t=1))['err'] == 'target'); ok((await do(1, do='opts', opts={'secs': 10} if quiz else {'lang': 'en'}))['ok'])
    v = (await call(3, 'state', code=code, v=0))[1]['v']; w = asyncio.create_task(call(3, 'state', code=code, v=v['ver'])); await asyncio.sleep(.1); ok(not w.done()); ok((await do(1, do='start'))['ok']); x = (await asyncio.wait_for(w, 3))[1]['v']; ok(x['phase'] == 'play' and x['g']['stage'] == 'ready' and x['seats'][0]['pic'] == '/p/1', x)
    ok((await call(3, 'rooms', chat=-5))[1]['rooms'][0]['started']); ok((await call(1, 'new', {}))[1]['err'] == 'in_room'); t0 = time.time(); r = st.rooms[code]
    while r['g']['stage'] == 'ready' and time.time() - t0 < 6: await asyncio.sleep(.1)
    ok(r['g']['stage'] in ('ask', 'go'), 'it starts by itself'); left = r['until'] - st.clock(); await c.close(); await asyncio.sleep(1.2); st, c = await up(); r = st.rooms[code]; ok(abs(r['until'] - st.clock() - left) < .6, 'a restart costs nobody time')
    for junk in ({}, {'code': code}, {'code': code, 'a': 7}, {'code': code, 'a': {'do': []}}, {'code': [], 'a': {}}, {'code': code, 'a': {'do': 'ans', 't': {}}}, {'code': code, 'a': {'do': 'guess', 'w': {}}}, {'code': code, 'a': {'do': 'opts', 'opts': {'mins': 4}}}, {'code': code, 'a': {'do': 'kick', 'u': 1}}): z = await call(1, 'act', junk); ok(z[0] == 200 and not z[1]['ok'] and z[1]['err'] != 'server', (junk, z))
    if quiz: x = await do(1, do='ans', t=r['g']['qs'][0]['a'], q=0); ok(x['ok'] and x['v']['my'] == {'pick': r['g']['qs'][0]['a']} and 'right' not in x['v']['g']); x = await do(2, do='ans', t=0); ok(x['ok'] and x['v']['g']['stage'] == 'show' and x['v']['g']['right'] == r['g']['qs'][0]['a'])
    else: x = await do(2, do='guess', w=r['g']['word'], n=0); ok(x['ok'] and x['v']['g']['rank'] == [1] and 'word' not in x['v']['g']); x = await do(1, do='guess', w=r['g']['word']); ok(x['ok'] and x['v']['phase'] == 'over' and x['v']['g']['word'] == r['g']['show'] and x['v']['g']['win'] == [1])
    for u in (1, 2, 3): await do(u, do='leave')
    ok(code not in st.rooms, 'the room goes with the last one'); await c.close()
if __name__ == '__main__':
    t = time.time(); k = int(sys.argv[1]) if len(sys.argv) > 1 else 150; print('steps', sum(game(G, i) for i in range(k) for G in (wquiz.G, wword.G)), WHY); cases(); asyncio.run(http(wquiz, 'qz')); asyncio.run(http(wword, 'wd')); print('ok', N, 'checks', round(time.time() - t), 's')
