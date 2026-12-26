"""the ludo table with the app's REAL match service behind it, over the real routes: sitting, starting, the match that appears, colours, a roll, leaving, a game after it, old
lobbies that are in the way, closing a table.  usage: test_table.py [dir of wludo.py] [dir with wkludo/]"""
import asyncio, json, os, sys, tempfile, time, types
NEW = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/agents/r32/new'; APP = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/agents/r31/app31'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [NEW, HERE, APP]
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import wludo, wludot
N = 0
def ok(x, m=''):
    global N; N += 1
    if not x: raise AssertionError(m)
async def main():
    d = tempfile.mkdtemp()
    async def who(q): a = q.headers.get('X-Init-Data', ''); return {'id': int(a), 'first_name': 'n' + a} if a.isdigit() else None
    def boom(): raise RuntimeError('no bot here')
    async def member(c, u): return True
    W = {'__file__': d + '/web.py', 'B': types.SimpleNamespace(db=boom, BOT=None, ME={'username': 'x'}), '_mini_user': who, '_mini_pic': lambda u: '', 'v_member': member, 'ice_servers': lambda u: [], 'J': wludo.J}
    app = web.Application(); G = wludo.install(app, W, d + '/l.db'); ok(wludot.LINK is G); c = TestClient(TestServer(app)); await c.start_server(); K = wludot.K
    st = wludot.ST; n = [0]
    async def call(u, path, body=None): x = await c.request('POST' if body is not None else 'GET', path, json=body, headers={'X-Init-Data': str(u)}); return await x.json()
    async def T(u, name, body=None): return await call(u, '/wk/api/s/ld/' + name, body)
    async def do(u, code, **a): return await T(u, 'act', {'code': code, 'a': a})
    async def L(u, path, **b): n[0] += 1; return await call(u, '/wk/api/s/lg' + path, dict(b, instance='%032x' % u, action_id='%032x' % (1000 + n[0])) if b or path.endswith(('action', 'create')) else None)
    async def see(u, mid): return await call(u, '/wk/api/s/lg/%s?instance=%032x' % (mid, u))
    async def table(us, seats, watch=()):
        a = await T(us[0], 'new', {}); ok(a['ok'], a); code = a['v']['code']
        for u in list(us[1:]) + list(watch): ok((await T(u, 'join', {'code': code}))['ok'])
        for u, s in zip(us, seats): ok((await do(u, code, do='seat', t=s))['ok'], (u, s))
        return code
    # --- two sit down, one watches; the host starts
    code = await table([1, 2], [1, 2], [3]); ok((await do(2, code, do='start'))['err'] == 'host'); x = await do(3, code, do='seat', t=1); ok(x['err'] == 'target', x)
    r = st.rooms[code]; a = await do(1, code, do='start'); ok(a['ok'] and a['v']['phase'] == 'play' and a['v']['g']['stage'] == 'ready' and a['v']['g']['sat'] == [1, 2], a); mid = a['v']['my']['mid']; ok(len(mid) == 32)
    v2 = (await T(2, 'state?code=%s&v=0' % code))['v']; v3 = (await T(3, 'state?code=%s&v=0' % code))['v']; ok(v2['my'] == {'mid': mid} and v3['my'] is None and mid not in json.dumps(v3), 'only who plays gets the number of the match')
    look = G.table_look(mid); ok(look['status'] == 'starting' and look['turn'] is None and look['left'] == [], look); l = G.load(mid); ok(l['table'] and [m['uid'] for m in l['members']] == [1, 2] and [m['color'] for m in l['members']] == [1, 2] and l['options']['turn_seconds'] == 30 and not l['public'])
    ok((await L(3, '/%s/action' % mid, action={'type': 'resume'}))['err'] == 'not_member', 'a watcher cannot get into the match'); ok((await see(3, mid)).get('err') == 'not_member')
    # --- each phone takes its place over ("resume"), then the match begins by itself
    for u in (1, 2): x = await L(u, '/%s/action' % mid, action={'type': 'resume'}); ok(x['ok'] and x['status'] in ('starting', 'active'), x)
    t0 = time.time()
    while time.time() - t0 < 9:
        s1 = await see(1, mid); await see(2, mid)
        if s1.get('status') == 'active' and r['g']['stage'] == 'go': break
        await asyncio.sleep(.25)
    ok(s1['status'] == 'active' and r['g']['stage'] == 'go', (s1.get('status'), r['g'])); s = s1['state']; ok(s['colors'] == [1, 2] and s1['seat'] == 0, s['colors']); ok(4 <= time.time() - t0 + .6 and r['until'] is None)
    ok(r['g']['turn'] == s['colors'][s['turn']] and r['g']['home'] == [0, 0, 0, 0] and r['g']['live'] == [1, 2], r['g']); who_ = (1, 2)[s['turn']]; sv = await see(who_, mid)
    x = await L(who_, '/%s/action' % mid, expected_version=sv['version'], action={'type': 'roll'}); ok(x['ok'] and x['state']['roll_id'] == 1 and (x['state']['die'] or x['state']['last_move']['die']) in range(1, 7), x.get('err')); ok((await L(3, '/%s/action' % mid, expected_version=x['version'], action={'type': 'roll'}))['err'] == 'not_member')
    ok('start' not in [q['do'] for q in (await T(1, 'state?code=%s&v=0' % code))['v']['mine']['can']] and (await do(1, code, do='seat', t=0))['err'] == 'phase')
    # --- one leaves the table: gives up in the match, the other one wins; then the next game at the same table
    x = await do(2, code, do='leave'); ok(x['ok'], x); l = G.load(mid); ok(l['status'] == 'finished' and l['state']['result']['reason'] == 'opponent_left', l['status'])
    for op in ('rematch', 'next'): x = await L(1, '/%s/%s' % (mid, op), vote='yes'); ok(x.get('err') == 'match_missing', (op, x))      # the app's own "once more" is closed for a match of a table
    v = (await T(1, 'state?code=%s&v=0' % code))['v']; ok(v['phase'] == 'over' and v['g']['win'] == [1] and v['g']['rank'][0] == 1 and v['g']['out'] == [2] and v['my'] is None and v['g']['why'] == 'opponent_left', v['g'])
    ok((await T(2, 'state?code=%s&v=0' % code))['err'] == 'not_in_room'); x = await do(1, code, do='again'); ok(x['ok'] and x['v']['phase'] == 'lobby' and [p and p['uid'] for p in x['v']['seats']] == [None, 1, None, None], x['v']['seats'])
    ok((await T(2, 'join', {'code': code}))['ok'] and (await do(2, code, do='seat', t=3))['ok'] and (await do(3, code, do='seat', t=0))['ok']); a = await do(1, code, do='opts', opts={'turn': 15}); ok(a['ok']); ok((await do(1, code, do='opts', opts={'turn': 20}))['err'] == 'bad')
    a = await do(1, code, do='start'); ok(a['ok'] and a['v']['g']['sat'] == [0, 1, 3], a); m2 = a['v']['my']['mid']; ok(m2 != mid); l = G.load(m2); ok([(m['uid'], m['color']) for m in l['members']] == [(3, 0), (1, 1), (2, 3)] and l['options']['turn_seconds'] == 15)
    for u in (1, 2, 3): ok((await L(u, '/%s/action' % m2, action={'type': 'resume'}))['ok'])
    t0 = time.time()
    while time.time() - t0 < 9 and r['g']['stage'] != 'go':
        for u in (1, 2, 3): await see(u, m2)
        await asyncio.sleep(.25)
    s = (await see(1, m2))['state']; ok(s['colors'] == [0, 1, 3], s['colors'])
    # --- three play, one leaves: the two others play on; the table shows who is out
    ok((await do(3, code, do='leave'))['ok']); await see(1, m2); st.step(r); ok(r['phase'] == 'play' and r['g']['out'] == [0] and r['g']['live'] == [1, 3], r['g']); v = (await T(2, 'state?code=%s&v=0' % code))['v']; ok(v['seats'][0]['left'] and v['my'] == {'mid': m2})
    # --- the table is closed from outside (the server's own safety): the match ends too
    K.abort(r, st.clock()); l = G.load(m2); ok(l['status'] == 'finished' and r['phase'] == 'over' and r['g']['why'] == 'cut', (l['status'], r['g'])); ok(G.active_for(1) is None and G.active_for(2) is None)
    for u in (1, 2): await do(u, code, do='leave')
    ok(code not in st.rooms)
    # --- somebody still has a lobby of the old kind open: sitting down at a table and starting takes them out of it
    o = await L(4, '/create', game='ludo', public=False); ok(o['ok'] and o['status'] == 'waiting', o); code = await table([4, 5], [2, 0]); a = await do(4, code, do='start'); ok(a['ok'], a); ok(G.load(o['id'])['status'] == 'cancelled' and G.active_for(4)['id'] == a['v']['my']['mid'])
    # --- nobody ever opens the board: the service gives the match up after its own 45 s; the table follows (here: the clock is pushed)
    base = G.clock; G.clock = lambda: base() + 60; await G.tick(); st.step(st.rooms[code]); ok(st.rooms[code]['phase'] == 'over', st.rooms[code]['g']); G.clock = base
    # --- one person alone cannot start; a busy service says so
    code2 = await table([6], [1]); ok((await do(6, code2, do='start'))['err'] == 'few'); ok((await T(7, 'join', {'code': code2}))['ok'] and (await do(7, code2, do='seat', t=2))['ok'])
    await G.lock.acquire(); x = await do(6, code2, do='start'); G.lock.release(); ok(x['err'] == 'busy' and st.rooms[code2]['phase'] == 'lobby', x); ok((await do(6, code2, do='start'))['ok'])
    # --- the bot restarts in the middle of a game: the table and the match are both back, and the phones go on where they were
    code3 = await table([8, 9], [0, 2], [10]); a = await do(8, code3, do='start'); ok(a['ok'], a); m3 = a['v']['my']['mid']; r3 = st.rooms[code3]
    for u in (8, 9): ok((await L(u, '/%s/action' % m3, action={'type': 'resume'}))['ok'])
    t0 = time.time()
    while time.time() - t0 < 9 and r3['g']['stage'] != 'go':
        for u in (8, 9): await see(u, m3)
        await asyncio.sleep(.25)
    ok(r3['g']['stage'] == 'go'); await c.close(); await asyncio.sleep(.3)
    app = web.Application(); G = wludo.install(app, W, d + '/l.db'); st = wludot.ST; c = TestClient(TestServer(app)); await c.start_server(); r3 = st.rooms.get(code3)
    ok(wludot.LINK is G and r3 is not None and r3['phase'] == 'play' and r3['g']['mid'] == m3 and r3['g']['sat'] == [0, 2], r3 and r3['g']); ok(G.load(m3)['status'] == 'active', 'the match is there after the restart')
    v = (await T(8, 'state?code=%s&v=0' % code3))['v']; ok(v['phase'] == 'play' and v['my'] == {'mid': m3} and (await T(10, 'state?code=%s&v=0' % code3))['v']['my'] is None, v['my'])
    for u in (8, 9): x = await L(u, '/%s/action' % m3, action={'type': 'resume'}); ok(x['ok'] and x['status'] == 'active' and x['state']['colors'] == [0, 2], x.get('err'))
    ok((await do(9, code3, do='leave'))['ok']); v = (await T(8, 'state?code=%s&v=0' % code3))['v']; ok(v['phase'] == 'over' and v['g']['win'] == [0], v['g'])
    await c.close(); print('ok', N, 'checks')
asyncio.run(main())
