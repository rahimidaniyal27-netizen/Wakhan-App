"""rules against python-chess (perft.py), whole tables with clocks, leaving, sleeping, saving, draw offers; then the real routes"""
import asyncio, copy, json, random, sys, tempfile, time
import wchess as F
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
K = F.K; N = 0
def ok(x, m=''):
    global N; N += 1
    if not x: raise AssertionError(m)
def room(n, rng, now=1000., **o):
    r = F.new_room('ABC234', 1, 'u1', now); [F.join(r, i, 'u%d' % i, now) for i in range(2, 5)]
    for i in range(1, n + 1): ok(F.act(r, i, {'do': 'seat', 't': i - 1}, now, rng) is None)
    if o: ok(F.act(r, 1, {'do': 'opts', 'opts': o}, now, rng) is None)
    return r
def check(r, now):
    g = r['g']
    for u in K.people(r) + [999]:
        v = F.view(r, u, now)
        if v is None: ok(u == 999); continue
        c = {c['do']: c for c in v['mine']['can']}; ok('move' not in c or (v['turn'] == v['me'] and c['move']['t'])); json.dumps(v)
        if r['phase'] == 'play' and v['me'] is None: ok(set(c) == {'leave', 'say'})
        if r['phase'] == 'over': ok(not {'move', 'draw', 'resign', 'yes'} & set(c) and v['turn'] is None and v['why'])
    if g: ok(min(g['clock']) >= 0 and max(g['clock']) <= r['opts']['mins'] * 60); ok(sum(x != '.' for x in g['b']) + sum(map(len, g['cap'])) == 32, 'pieces')
WHY = {}
def game(seed, n):
    rng = random.Random(seed); now = 1000.; r = room(n, rng, now, mins=rng.choice(F.MINS), lvl=1); ok(F.act(r, 1, {'do': 'start'}, now, rng) is None); asleep = set(); steps = 0; lazy = rng.random() < .25
    while r['phase'] != 'over':
        steps += 1; ok(steps < 40000, 'stuck'); g = r['g']
        if steps % 7 == 0: check(r, now)
        if rng.random() < .02: r = json.loads(json.dumps(r)); g = r['g']
        if rng.random() < .004: by = rng.uniform(1, 500); now += by; q = F.view(r, 1, now)['clock'][:] if K.person(r, 1) else None; F.shift(r, by, now)
        for u in (1, 2, 3):
            if rng.random() < (.05 if u in asleep else .002): asleep ^= {u}
        F.touch(r, [u for u in (1, 2, 3, 4) if u not in asleep], now); s = g['t']; u = r['seats'][s]['uid']
        if u and u not in asleep and rng.random() < (.05 if lazy else .7):
            b = json.dumps(r['g']); bad = rng.choice(['e9e4', 'e2', None, 7, ['e2e4'], 'a1a1', 'e2e4x', '']); e = F.act(r, u, {'do': 'move', 't': bad}, now, rng); ok(e in ('target', 'no', 'phase'), (bad, e))
            if r['phase'] == 'play' and r['g']['t'] == s:
                e = F.act(r, u, {'do': 'move', 't': g['can'][0], 'n': len(g['mvs']) - 1}, now, rng); ok(e == 'target'); o = r['seats'][1 - s]['uid']; ok(not o or F.act(r, o, {'do': 'move', 't': g['can'][0]}, now, rng) == 'no'); ok(F.act(r, 3, {'do': 'move', 't': g['can'][0]}, now, rng) in ('no', 'not_in_room'))
                if r['phase'] == 'play': ok(F.act(r, u, {'do': 'move', 't': rng.choice(g['can'])}, now, rng) is None)
        for u in (1, 2):
            if K.person(r, u) and u not in asleep and r['phase'] == 'play' and rng.random() < .02: x = rng.choice(['draw', 'draw', 'no', 'no', 'yes', 'say']); F.act(r, u, {'do': x, 'text': 'hi'}, now, rng)
        if r['phase'] == 'play' and rng.random() < .0008: F.act(r, rng.choice([1, n]), {'do': rng.choice(['leave', 'resign'])}, now, rng)
        now += rng.choice((.3, .3, .7, 1.5, 4)) * (6 if lazy else 1); F.tick(r, now, rng)
    g = r['g']; check(r, now); WHY[g['why']] = WHY.get(g['why'], 0) + 1; ok(g['win'] in (0, 1, 'draw')); ver = r['ver']
    if g['why'] in ('stale', 'bare', 'three', 'fifty', 'agreed'): ok(g['win'] == 'draw')
    h = [p['uid'] for p in r['seats'] if not p['gone']]; F.touch(r, h, now)
    if h and K.person(r, h[0]): ok(F.act(r, h[0], {'do': 'again'}, now, rng) is None); ok(r['phase'] == 'lobby' and [p and p['uid'] for p in r['seats']].count(h[0]) == 1)
    return steps
def put(r, b, t=0, c=''):
    g = r['g']; g['keys'] = []; F._look(g, F.Pos(b, t, c, None))
def cases():
    rng = random.Random(1); D = lambda r, u, now, **a: F.act(r, u, a, now, rng)
    for i in range(1, 3):                                                # time: a win, or a draw against a bare king
        r = room(2, rng, 0., mins=3); D(r, 1, 0., do='start')
        if i == 2: put(r, '....k...' + '.' * 40 + 'P.......' + '....K...')
        for t in range(0, 184): F.touch(r, [1, 2, 3, 4], t); F.tick(r, float(t), rng); ok((r['phase'] == 'over') == (t >= 183), t)
        ok(r['g']['why'] == 'time' and r['g']['win'] == (1 if i == 1 else 'draw') and r['g']['clock'][0] == 0)
    r = room(2, rng, 0.); D(r, 1, 0., do='start')                        # away: the other one waits 90 s, not longer; both away: nothing happens
    for t in range(0, 91): F.touch(r, [1, 3], t); F.tick(r, float(t), rng); ok(r['phase'] == ('over' if t >= 91 else 'play'), t)
    ok(F.view(r, 1, 90)['seats'][1]['lost'] <= 92); [(F.touch(r, [1], t), F.tick(r, float(t), rng)) for t in (91, 92)]; ok(r['g']['why'] == 'away' and r['g']['win'] == 0)
    r = room(2, rng, 0.); D(r, 1, 0., do='start')
    for t in range(0, 3000, 1): F.touch(r, [3], t); F.tick(r, float(t), rng)
    ok(r['phase'] == 'play' and r['g']['clock'][0] == 600 and r['until'] - 2999 > 580, r['until']); F.touch(r, [1], 3000); F.tick(r, 3000., rng); F.tick(r, 3001., rng); ok(r['phase'] == 'play'); 
    for t in range(3002, 3100): F.touch(r, [1], t); F.tick(r, float(t), rng)
    ok(r['g']['why'] == 'away' and r['g']['win'] == 0)
    r = room(2, rng, 0.); D(r, 1, 0., do='start'); [(F.touch(r, [1, 2, 3], t), F.tick(r, float(t), rng)) for t in range(0, 11)]; ver = r['ver']      # both away: who watches sees a clock that stands
    for t in range(11, 60): F.touch(r, [3], t); F.tick(r, float(t), rng)
    v = F.view(r, 3, 59.); ok(r['ver'] > ver and v['since'] > 1e6 and abs(v['clock'][0] - (600 - 20)) < 3, (v['clock'], v['since'])); F.touch(r, [1], 60); F.tick(r, 60., rng); v2 = F.view(r, 3, 60.); ok(v2['ver'] > v['ver'] and abs(v2['clock'][0] - (60 - v2['since']) - v['clock'][0]) < 1.1, v2)
    r = room(1, rng, 0.); D(r, 1, 0., do='start'); r['g']['mvs'] = ['x'] * 12; r['g']['eval'] = 50; ok(D(r, 1, 1., do='draw') is None and r['phase'] == 'play' and r['g']['offer'] is None and D(r, 1, 1., do='draw') == 'no'); r['g']['asked'] = [-99, -99]; r['g']['eval'] = -300; ok(D(r, 1, 2., do='draw') is None and r['g']['why'] == 'agreed')
    r = room(2, rng, 0.); ok(D(r, 2, 0., do='start') == 'host'); D(r, 1, 0., do='start'); ok(D(r, 1, 1., do='draw') == 'no'); now = 4.      # draw offers
    for m in ('e2e4', 'e7e5', 'g1f3'): ok(D(r, 1 + r['g']['t'], now, do='move', t=m) is None); now += 5
    ok(r['g']['clock'] == [595.0 - 1 + 1 - 0 if 0 else r['g']['clock'][0], r['g']['clock'][1]] and abs(r['g']['clock'][0] - 594) < 1e-6 and abs(r['g']['clock'][1] - 595) < 1e-6, r['g']['clock'])
    ok(D(r, 1, now, do='draw') is None and D(r, 1, now, do='yes') == 'no' and D(r, 1, now, do='draw') == 'no'); ok(D(r, 2, now, do='move', t='b8c6') is None and r['g']['offer'] is None); ok(D(r, 1, now, do='draw') == 'no'); ok(D(r, 2, now, do='draw') is None and D(r, 1, now, do='no') is None and r['g']['offer'] is None)
    for m in ('f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6'.split()): ok(D(r, 1 + r['g']['t'], now, do='move', t=m) is None, m)
    ok(D(r, 1, now, do='draw') is None and D(r, 2, now, do='yes') is None and r['g']['why'] == 'agreed'); ok(D(r, 2, now, do='again') is None and [p['uid'] for p in r['seats']] == [2, 1])
    r = room(1, rng, 0.); ok(D(r, 1, 0., do='start') is None and r['seats'][1]['bot']); ok(D(r, 1, 1., do='leave') is None and r['phase'] == 'over' and r['g']['why'] == 'left' and r['seats'][0]['name'] == 'u1'); ok(F.join(r, 1, 'u1', 2.) is None and K.seat_of(r, 1) == 0); ok(D(r, 1, 2., do='again') is None and r['seats'][1]['uid'] == 1 and r['seats'][0] is None)
    r = room(2, rng, 0.); K.touch(r, [3], 500.); r['host'] = 3; ok(D(r, 3, 500., do='start') in ('few', 'no')); ok(r['phase'] == 'lobby')
    r = room(2, rng, 0.); D(r, 1, 0., do='start'); put(r, '....k...P' + '.' * 51 + 'K...'); ok(sorted(x[-1] for x in r['g']['can'] if len(x) == 5) == list('bnqr')); ok(D(r, 1, 1., do='move', t='a7a8') == 'target'); ok(D(r, 1, 1., do='move', t='a7a8n') is None and r['g']['b'][0] == 'N' and r['g']['why'] == 'bare')
    r = room(2, rng, 0.); D(r, 1, 0., do='start')
    for m in 'f2f3 e7e5 g2g4 d8h4'.split(): D(r, 1 + r['g']['t'], 5., do='move', t=m)
    ok((r['g']['win'], r['g']['why']) == (1, 'mate') and r['g']['check'])
    r = room(1, rng, 0., lvl=3); D(r, 1, 0., do='start'); put(r, 'k' + '.' * 55 + '....K..r'.replace('r', 'R')); r['seats'].reverse(); r['g']['clock'] = [900, 900]; now = 1.      # the strong robot can win with a rook alone
    r['opts']['mins'] = 15
    while r['phase'] == 'play' and now < 900:
        F.touch(r, [1], now)
        if r['g']['t'] == 1: D(r, 1, now, do='move', t=rng.choice(r['g']['can']))
        F.tick(r, now, rng); now += .5
    print('rook ending:', r['g']['why'], r['g']['win'], 'after', r['g']['n'], 'moves')
async def http():
    path = tempfile.mkdtemp() + '/c.json'
    async def who(q): a = q.headers.get('X-Init-Data', ''); return {'id': int(a), 'first_name': 'n' + a} if a.isdigit() else None
    J = lambda o, status=200: web.Response(text=json.dumps(o), content_type='application/json', status=status)
    async def member(c, u): return u != 66
    async def up():
        app = web.Application(); st = F.install(app, {'_mini_user': who, '_mini_pic': lambda u: '/p/%d' % u, '_mini_cov': lambda c: c == -5, 'v_member': member, 'ice_servers': lambda u: [], 'J': J}, path); c = TestClient(TestServer(app)); await c.start_server(); return st, c
    st, c = await up()
    async def call(u, name, body=None, **q): x = await c.request('POST' if body is not None else 'GET', '/wk/api/s/ch/' + name, json=body, params={k: str(v) for k, v in q.items()}, headers={'X-Init-Data': str(u)}); return x.status, await x.json()
    async def do(u, **a): return (await call(u, 'act', {'code': code, 'a': a}))[1]
    ok((await call('', 'rooms'))[0] == 401); s, a = await call(1, 'new', {'chat': -5}); ok(a['ok'], a); code = a['v']['code']; ok((await call(66, 'join', {'code': code}))[1]['err'] == 'not_member')
    for u in (2, 3): ok((await call(u, 'join', {'code': code.lower()}))[1]['ok'])
    ok((await do(1, do='start'))['err'] == 'few'); ok((await do(1, do='seat', t=0))['ok'] and (await do(2, do='seat', t=1))['ok'] and (await do(3, do='seat', t=1))['err'] == 'target')
    v = (await call(3, 'state', code=code, v=0))[1]['v']; w = asyncio.create_task(call(3, 'state', code=code, v=v['ver'])); await asyncio.sleep(.1); ok(not w.done()); ok((await do(1, do='start'))['ok']); x = (await asyncio.wait_for(w, 3))[1]['v']; ok(x['phase'] == 'play' and x['b'] == F.START and x['seats'][0]['pic'] == '/p/1')
    ok((await call(3, 'rooms', chat=-5))[1]['rooms'][0]['started']); ok((await call(1, 'new', {}))[1]['err'] == 'in_room'); x = await do(1, do='move', t='e2e4', n=0); ok(x['ok'] and x['v']['turn'] == 1 and x['v']['last'] == 'e2e4'); ok((await do(1, do='move', t='d2d4'))['err'] == 'no')
    left = st.rooms[code]['until'] - st.clock(); await c.close(); await asyncio.sleep(1.2); st, c = await up(); r = st.rooms[code]; ok(r['g']['b'][36] == 'P' and abs(r['until'] - st.clock() - left) < .6, (r['until'] - st.clock(), left)); ok((await do(2, do='move', t='e7e5'))['ok'])
    for junk in ({}, {'code': code}, {'code': code, 'a': 7}, {'code': code, 'a': {'do': []}}, {'code': [], 'a': {}}, {'code': code, 'a': {'do': 'move', 't': {}}}, {'code': code, 'a': {'do': 'move', 't': 'zz'}}, {'code': code, 'a': {'do': 'opts', 'opts': {'mins': 4}}}, {'code': code, 'a': {'do': 'kick', 'u': 1}}): z = await call(1, 'act', junk); ok(z[0] == 200 and not z[1]['ok'] and z[1]['err'] != 'server', (junk, z))
    ok((await do(2, do='leave'))['ok']); ok(r['g']['win'] == 0); ok((await call(2, 'new', {}))[1]['ok']); ok((await do(3, do='again'))['err'] == 'host'); ok((await do(1, do='again'))['ok'])
    ok((await do(1, do='start'))['ok']); t0 = time.time()      # against the robot, in real time
    while time.time() - t0 < 12 and len(r['g']['mvs']) < 1: await asyncio.sleep(.1)
    ok(r['seats'][0]['bot'] and len(r['g']['mvs']) == 1, 'the robot has white now and plays by itself')
    for u in (1, 3): await do(u, do='leave')
    ok(code not in st.rooms); await c.close()
if __name__ == '__main__':
    t = time.time(); k = int(sys.argv[1]) if len(sys.argv) > 1 else 60; print('games', k, 'steps', sum(game(i, 1 + i % 2) for i in range(k)), WHY); cases(); asyncio.run(http()); print('ok', N, 'checks', round(time.time() - t), 's')
