import asyncio, copy, json, os, random, sys, tempfile, time
import wfisk as F
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
K = F.K; N = 0
def ok(x, m=''):
    global N; N += 1
    if not x: raise AssertionError(m)
def room(n, rng, now=1000., **o):
    r = F.new_room('ABC234', 1, 'u1', now); [F.join(r, i, 'u%d' % i, now) for i in range(2, n + 1)]
    for i in range(1, n + 1): ok(F.act(r, i, {'do': 'seat', 't': i - 1}, now, rng) is None)
    if o: ok(F.act(r, 1, {'do': 'opts', 'opts': o}, now, rng) is None)
    return r
def check(r):
    g = r['g']
    if not g: return
    cards = [c for h in g['hands'] for c in h] + [c for _, c in g['trick']] + g['gone']; ok(sorted(cards) == sorted(F.DECK), 'cards'); ok(sum(g['tricks']) == len(g['gone']) // 4 + (r['phase'] == 'take'))
    for uid in K.people(r) + [999]:
        v = F.view(r, uid, 0)
        if v is None: ok(uid == 999); continue
        me = v['me']; txt = json.dumps({k: x for k, x in v.items() if k != 'mine'}); seen = {c for _, c in g['trick']} | {c for _, c in g['prev'] or []}
        for s, h in enumerate(g['hands']):
            for c in h: ok('"%s"' % c not in txt or c in seen, 'leak in public')
        if r['phase'] == 'pick' and me == g['caller']: ok(sorted(v['mine']['hand']) == sorted(g['hands'][me][:5]))
        elif me is None or r['phase'] in ('pick', 'end', 'over'): ok(v['mine']['hand'] == [])
        else: ok(sorted(v['mine']['hand']) == sorted(g['hands'][me]))
        if r['phase'] == 'pick': ok(v['trump'] is None and max(v['n']) == 5)
        play = [c for c in v['mine']['can'] if c['do'] == 'play']; ok(bool(play) == (r['phase'] == 'play' and me is not None and g['turn'] == me and not r['seats'][me].get('auto')))
def game(seed, n):
    rng = random.Random(seed); now = 1000.; r = room(n, rng, now, goal=rng.choice(F.GOALS), secs=rng.choice(F.SECS)); ok(F.act(r, 1, {'do': 'start'}, now, rng) is None); steps = rounds = 0; asleep = set(); last = None
    while r['phase'] != 'over':
        steps += 1; ok(steps < 60000, 'stuck'); check(r); g = r['g']
        if rng.random() < .02: r = json.loads(json.dumps(r)); g = r['g']                       # saved and loaded
        if rng.random() < .004: by = rng.uniform(1, 500); now += by; F.shift(r, by, now)
        for u in range(1, n + 1):
            if rng.random() < .003: asleep ^= {u}
        F.touch(r, [u for u in range(1, n + 1) if u not in asleep], now); s = g['turn']
        if s is not None and s < n and s + 1 not in asleep and rng.random() < .8:
            if r['seats'][s]['uid'] and not r['seats'][s]['gone']:
                c = next((c for c in F.can(r, s + 1) if c['do'] in ('pick', 'play', 'back')), None)
                if c:
                    bad = [x for x in F.DECK if x not in c.get('t', [])] if c['do'] == 'play' else ['x', None, 3, ['s'], {}]
                    b = copy.deepcopy(r); v = r['ver']; ok(F.act(r, s + 1, {'do': c['do'], 't': rng.choice(bad)}, now, rng) in ('target', 'no') or c['do'] == 'back', 'illegal card')
                    if c['do'] != 'back' and r['phase'] == b['phase'] and r['g']['turn'] == s: ok(r['g']['hands'] == b['g']['hands']); ok(F.act(r, s + 1, {'do': c['do'], 't': rng.choice(c['t'])}, now, rng) is None)
        if rng.random() < .002 and n > 1:
            u = rng.randrange(2, n + 1)
            if K.person(r, u): F.act(r, u, {'do': 'leave'}, now, rng)
            else: F.join(r, u, 'u%d' % u, now)
        now += rng.choice((.3, .3, .7, 1.5, 4)); F.tick(r, now, rng)
    ok(max(r['g']['score']) >= r['opts']['goal'] or r['g']['win'] == 'draw'); ok(r['g']['win'] == (0 if r['g']['score'][0] > r['g']['score'][1] else 1)); check(r)
    for u in K.people(r): F.view(r, u, now)
    ok(F.act(r, r['host'], {'do': 'again'}, now, rng) is None); ok(r['phase'] == 'lobby' and all(p is None or not p['gone'] for p in r['seats'])); return steps
def cases():
    rng = random.Random(1); r = F.new_room('ABC234', 1, 'u1', 1000.); F.join(r, 2, 'u2', 1000.); ok(F.act(r, 2, {'do': 'seat', 't': 0}, 1000., rng) is None)
    F.touch(r, [1], 1100.); ok(F.act(r, 1, {'do': 'start'}, 1100., rng) == 'few'); ok(r['phase'] == 'lobby' and r['g'] is None and sum(p is not None for p in r['seats']) == 1)
    F.touch(r, [2], 1101.); ok(F.act(r, 1, {'do': 'start'}, 1101., rng) is None); F.join(r, 3, 'u3', 1101.); free = lambda u: next((c['t'] for c in F.can(r, u) if c['do'] == 'seat'), [])
    ok(free(3) == [1, 2, 3]); ok(F.act(r, 3, {'do': 'seat', 't': 1}, 1101., rng) is None); ok(F.act(r, 3, {'do': 'leave'}, 1101., rng) is None); F.join(r, 4, 'u4', 1101.); ok(F.act(r, 4, {'do': 'seat', 't': 1}, 1101., rng) is None); F.join(r, 3, 'u3', 1101.)
    ok(free(3) == [3], 'who saw the cards of one team gets no hand of the other'); ok(F.act(r, 3, {'do': 'seat', 't': 2}, 1101., rng) == 'target')
    for ph in ('pick', 'play', 'take', 'end'):      # saved and restored in every phase
        q = r; now = 1102.
        while q['phase'] != ph: now += .5; F.touch(q, [1, 2, 3, 4], now); F.tick(q, now, rng); ok(now < 9000)
        c = json.loads(json.dumps(q)); F.shift(c, 700, now + 700); F.tick(c, now + 700, rng); ok(c['phase'] == ph and abs(c['until'] - q['until'] - 700) < 1e-6); r = q; check(c)
def strength(k=1500):
    """robots of team 0 against people who play any legal card"""
    rng = random.Random(5); w = 0
    for i in range(k):
        r = {'opts': {'goal': 3, 'secs': 20}, 'seats': [F._robot() for _ in range(4)], 'log': [], 'ver': 1, 'pv': {}, 'phase': 'x', 'g': {'live': [], 'round': 0, 'score': [0, 0], 'caller': i % 4, 'win': None}}; F._deal(r, 0, rng); g = r['g']
        F._pick(r, F.robot_pick(g['hands'][g['caller']][:5]), 0, rng)
        while r['phase'] in ('play', 'take'):
            if r['phase'] == 'take': F._taken(r, 0, rng); continue
            s = g['turn']; F._play(r, F.robot_card(g, s) if s % 2 == 0 else rng.choice(F.legal(g, s)), 0, rng)
        w += g['res']['team'] == 0
    return w / k
async def http():
    d = tempfile.mkdtemp(); path = d + '/f.json'
    async def who(q): a = q.headers.get('X-Init-Data', ''); return {'id': int(a), 'first_name': 'n' + a} if a.isdigit() else None
    J = lambda o, status=200: web.Response(text=json.dumps(o), content_type='application/json', status=status)
    async def member(c, u): return u != 66
    async def up():
        app = web.Application(); st = F.install(app, {'_mini_user': who, '_mini_pic': lambda u: '/p/%d' % u, '_mini_cov': lambda c: c == -5, 'v_member': member, 'ice_servers': lambda u: [], 'J': J}, path); c = TestClient(TestServer(app)); await c.start_server(); return st, c
    st, c = await up()
    async def call(u, name, body=None, **q): x = await c.request('POST' if body is not None else 'GET', '/wk/api/s/fk/' + name, json=body, params={k: str(v) for k, v in q.items()}, headers={'X-Init-Data': str(u)}); return x.status, await x.json()
    ok((await call('', 'rooms'))[0] == 401); s, a = await call(1, 'new', {'chat': -5}); ok(a['ok'], a); code = a['v']['code']
    ok((await call(66, 'join', {'code': code}))[1]['err'] == 'not_member'); ok((await call(1, 'new', {'chat': -6}))[1]['err'] == 'not_member'); ok((await call(9, 'join', {'code': 'zzz'}))[1]['err'] == 'no_room')
    for u in (2, 3): ok((await call(u, 'join', {'code': code.lower()}))[1]['ok'])
    ok((await call(1, 'act', {'code': code, 'a': {'do': 'start'}}))[1]['err'] == 'few')
    for u in (1, 2): ok((await call(u, 'act', {'code': code, 'a': {'do': 'seat', 't': u}}))[1]['ok'])
    ok((await call(3, 'act', {'code': code, 'a': {'do': 'seat', 't': 1}}))[1]['err'] == 'target'); ok((await call(2, 'act', {'code': code, 'a': {'do': 'start'}}))[1]['err'] == 'host')
    v = (await call(3, 'state', code=code, v=0))[1]['v']; w = asyncio.create_task(call(3, 'state', code=code, v=v['ver'])); await asyncio.sleep(.1); ok(not w.done()); ok((await call(1, 'act', {'code': code, 'a': {'do': 'start'}}))[1]['ok']); x = (await asyncio.wait_for(w, 3))[1]['v']; ok(x['phase'] == 'pick' and [p.get('bot', False) for p in x['seats']] == [True, False, False, True], x)
    ok((await call(1, 'act', {'code': code, 'a': {'do': 'say', 'text': 'سلام <b>'}}))[1]['ok']); ok((await call(3, 'state', code=code, v=0))[1]['v']['say'][0]['x'] == 'سلام b')
    ok((await call(3, 'act', {'code': code, 'a': {'do': 'seat', 't': 0}}))[1]['ok'], 'a late friend takes a robot'); ok((await call(3, 'new', {}))[1]['err'] == 'in_room')
    r = st.rooms[code]; r['opts']['secs'] = 15; base, t = st.clock, [0.]; st.clock = lambda: base() + t[0]; K.STALL = 1e9; n = 0; half = False
    for i in range(4000):
        for u in (1, 2, 3):
            vv = (await call(u, 'act', {'code': code, 'a': {'do': 'nix'}}))[1].get('v'); K.RATE_N = 1e9
            if not vv: continue
            q = next((q for q in vv['mine']['can'] if q['do'] in ('pick', 'play')), None)
            if q: ok((await call(u, 'act', {'code': code, 'a': {'do': q['do'], 't': random.choice(q['t'])}}))[1]['ok']); n += 1
        t[0] += .8
        if r['phase'] == 'over': break
        if not half and r['g']['round'] == 2 and len(r['g']['gone']) > 8:      # restart in the middle of a round
            half = True; h = copy.deepcopy(r['g']['hands']); await c.close(); st, c = await up(); r = st.rooms[code]; ok(sum(map(len, r['g']['hands'])) <= sum(map(len, h)) and r['phase'] in ('play', 'take')); base2, t0 = st.clock, t[0]; st.clock = lambda: base2() + t[0] - t0
    ok(r['phase'] == 'over' and half, r['phase']); ok((await call(1, 'rooms', chat=-5))[1]['mine']['phase'] == 'over'); x = (await call(1, 'act', {'code': code, 'a': {'do': 'again'}}))[1]; ok(x['ok'], x)
    for junk in ({}, {'code': code}, {'code': code, 'a': 7}, {'code': code, 'a': {'do': []}}, {'code': [], 'a': {}}, {'code': code, 'a': {'do': 'seat', 't': True}}, {'code': code, 'a': {'do': 'opts', 'opts': {'goal': 4}}}, {'code': code, 'a': {'do': 'kick', 'u': 1}}): z = await call(1, 'act', junk); ok(z[0] == 200 and not z[1]['ok'] and z[1]['err'] != 'server', (junk, z))
    for u in (1, 2, 3): await call(u, 'act', {'code': code, 'a': {'do': 'leave'}})
    ok(not st.rooms); await c.close(); return n
if __name__ == '__main__':
    t = time.time(); k = int(sys.argv[1]) if len(sys.argv) > 1 else 60; print('games', k, 'steps', sum(game(i, 1 + i % 4) for i in range(k))); cases(); s = strength(); print('robots win %.0f %% of the rounds against random cards' % (100 * s)); ok(s > .62); print('http cards', asyncio.run(http())); print('ok', N, 'checks', round(time.time() - t), 's')
