import asyncio, functools, inspect, sqlite3
from contextlib import asynccontextmanager
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import wakhan_reactions as R


class Salon:
    n = {'CIN': {'r:A': {'seats': [{'id': 5}, None, {'id': 6}, {'id': 7}]}},
         'CV': {'r:A': {'m': {'9': {}}}}}


class Shop:
    def __init__(self):
        self.salcard = type('C', (), {'salon': Salon})()
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE wkm_settings(k TEXT PRIMARY KEY, v TEXT NOT NULL)')
        self.db.execute("INSERT INTO wkm_settings VALUES('rx_duo_codes','aa_bb_cc')")


class Clock:
    t = 1000.0
    def __call__(self): return self.t


def h(fn):
    async def handler(req):
        u = req.headers.get('X-Uid')
        if not u:
            return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        try:
            return web.json_response(await fn(req, int(u)))
        except R.MeError as e:
            return web.json_response({'ok': False, 'err': str(e)}, status=getattr(e, 'status', 400))
    return handler


@asynccontextmanager
async def make():
    clk = Clock(); clk.t = 1000.0
    m = R.Reactions(Shop(), clock=clk, wall=lambda: 1700000000)
    app = web.Application(); m.routes(app, h)
    async with TestClient(TestServer(app)) as cl:
        yield cl, m, clk


def with_env(fn):
    """run an async test with a fresh client/module/clock as its first argument (no pytest-asyncio needed)"""
    sig = inspect.signature(fn)
    rest = list(sig.parameters.values())[1:]

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        async def go():
            async with make() as env:
                await fn(env, *a, **kw)
        asyncio.run(go())
    wrapper.__signature__ = sig.replace(parameters=rest)
    return wrapper


def post(cl, uid, body):
    return cl.post('/api/app/salon/react', json=body, headers={'X-Uid': str(uid)} if uid else {})


def since(cl, uid, q):
    return cl.get('/api/app/salon/react/since?' + q, headers={'X-Uid': str(uid)} if uid else {})


@with_env
async def test_auth_required(env):
    cl, m, clk = env
    assert (await post(cl, 0, {'code': 'A', 'c': '1f602'})).status == 401
    assert (await since(cl, 0, 'code=A')).status == 401


@with_env
async def test_not_in_room(env):
    cl, m, clk = env
    r = await post(cl, 42, {'code': 'A', 'c': '1f602'})
    assert r.status == 403 and (await r.json())['err'] == 'not_in_room'
    assert (await since(cl, 42, 'code=A')).status == 403
    assert (await post(cl, 5, {'code': 'ZZ', 'c': '1f602'})).status == 403


@pytest.mark.parametrize('c', ['', 'xyz', '1F602', 'dice:7', 'dice:0', '1f6', 'a' * 25, '../etc', 5, None])
@with_env
async def test_bad_code(env, c):
    cl, m, clk = env
    assert (await post(cl, 5, {'code': 'A', 'c': c})).status == 400
    assert not m.rooms


@with_env
async def test_dice_ok_and_bad_body(env):
    cl, m, clk = env
    assert (await post(cl, 5, {'code': 'A', 'c': 'dice:6'})).status == 200
    r = await cl.post('/api/app/salon/react', data='nope', headers={'X-Uid': '5'})
    assert r.status == 400


@with_env
async def test_rate_limit_gap_and_minute(env):
    cl, m, clk = env
    assert (await post(cl, 5, {'code': 'A', 'c': '1f602'})).status == 200
    clk.t += 0.5
    assert (await post(cl, 5, {'code': 'A', 'c': '1f602'})).status == 429
    assert (await post(cl, 6, {'code': 'A', 'c': '1f602'})).status == 200      # other user unaffected
    for i in range(19):                                                         # 1 + 19 = 20 in the minute
        clk.t += 1.3
        assert (await post(cl, 5, {'code': 'A', 'c': '1f602'})).status == 200
    clk.t += 1.3
    r = await post(cl, 5, {'code': 'A', 'c': '1f602'})
    assert r.status == 429
    clk.t += 60
    assert (await post(cl, 5, {'code': 'A', 'c': '1f602'})).status == 200


@with_env
async def test_ordering_and_since(env):
    cl, m, clk = env
    j = await (await since(cl, 6, 'code=A')).json()
    assert j == {'ok': True, 'last': 0, 'events': []}
    ids = []
    for uid, c in [(5, '1f602'), (6, '1f525'), (7, 'dice:3'), (5, '2764_fe0f')]:
        clk.t += 2
        j = await (await post(cl, uid, {'code': 'A', 'c': c})).json()
        assert j['queued']; ids.append(j['id'])
    assert ids == [1, 2, 3, 4]
    j = await (await since(cl, 6, 'code=A&after=0')).json()
    assert [e['id'] for e in j['events']] == [1, 2, 3, 4] and j['last'] == 4
    assert [e['s'] for e in j['events']] == [0, 2, 3, 0]
    assert [e['mine'] for e in j['events']] == [False, True, False, False]
    assert all('u' not in e for e in j['events'])
    j = await (await since(cl, 6, 'code=A&after=3')).json()
    assert [e['id'] for e in j['events']] == [4]
    j = await (await since(cl, 6, 'code=A&after=4')).json()
    assert j['events'] == [] and j['last'] == 4
    assert (await since(cl, 6, 'code=A&after=x')).status == 400


@with_env
async def test_ring_50_and_page_20(env):
    cl, m, clk = env
    for i in range(60):
        clk.t += 70 if i % 15 == 0 else 3        # keep under the per-minute limit
        clk.t += 0
        r = await post(cl, 5 if i % 2 else 6, {'code': 'A', 'c': '1f602'})
        assert r.status == 200, i
    room = m.rooms['A']
    assert len(room.ring) == 50 and room.ring[0]['id'] == 11
    j = await (await since(cl, 7, 'code=A&after=0')).json()
    assert len(j['events']) == 20 and j['events'][0]['id'] == 11 and j['last'] == 30
    j = await (await since(cl, 7, 'code=A&after=30')).json()
    assert len(j['events']) == 20 and j['last'] == 50
    j = await (await since(cl, 7, 'code=A&after=999')).json()
    assert j['reset'] is True and j['last'] == 60


@with_env
async def test_duo(env):
    cl, m, clk = env
    assert (await post(cl, 5, {'code': 'A', 'c': '1f602', 'to': 2})).status == 400      # not a duo code
    clk.t += 2
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': 'x'})).status == 400
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': True})).status == 400
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': 99})).status == 400
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': 1})).status == 400   # empty seat
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': 0})).status == 400   # self
    assert (await post(cl, 5, {'code': 'A', 'c': 'aa_bb_cc', 'to': 2})).status == 200
    j = await (await since(cl, 6, 'code=A&after=0')).json()
    assert j['events'][0]['to'] == 2 and j['events'][0]['c'] == 'aa_bb_cc'


@with_env
async def test_watcher_not_queued_and_expiry(env):
    cl, m, clk = env
    j = await (await post(cl, 9, {'code': 'A', 'c': '1f602'})).json()
    assert j == {'ok': True, 'queued': False} and not m.rooms
    await post(cl, 5, {'code': 'A', 'c': '1f602'})
    assert 'A' in m.rooms
    clk.t += 601
    await since(cl, 6, 'code=A')
    assert 'A' not in m.rooms and not m.gap


def test_hook_registers_once():
    app = web.Application(); shop = Shop()
    R.hook(shop, app, h); n = len(app.router.routes())
    R.hook(shop, app, h)
    assert len(app.router.routes()) == n and n >= 2
