import asyncio, functools, inspect, json, sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import wakhan_goals as G

CUR = None
DEV = 'dev-aaaaaaaaaaaaaaaa'
DEV2 = 'dev-bbbbbbbbbbbbbbbb'
KAB = timezone(timedelta(hours=4, minutes=30))


def utc(y, mo, d, h=0, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=timezone.utc).timestamp()


SAT = utc(2026, 12, 19, 6, 0)            # Saturday 10:30 in Kabul = day 1 of the week 2026-12-19 .. 2026-12-25


class Salon:
    n = {'CIN': {'r:A': {'seats': [{'id': 5}, None, {'id': 6}]}, 'r:B': {'seats': [{'id': 5}]}}, 'CV': {'r:A': {'m': {'9': {}}}}}


class Shop:
    def __init__(self):
        self.salcard = type('C', (), {'salon': Salon})()
        db = self.db = sqlite3.connect(':memory:')
        db.executescript('''
CREATE TABLE wkm_settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE wka_accounts(uid INTEGER PRIMARY KEY, created INTEGER);
CREATE TABLE wm70_room_messages(id INTEGER PRIMARY KEY, room TEXT, sender INTEGER, text TEXT, kind TEXT, ts INTEGER);
CREATE TABLE wm70_dm(id INTEGER PRIMARY KEY, sender INTEGER, recipient INTEGER, text TEXT, client_key TEXT, ts INTEGER);
CREATE TABLE wkg_matches(id,game,status,public,host,created,updated,version,payload);
CREATE TABLE wm_coin_ops(id INTEGER PRIMARY KEY, uid INTEGER, units INTEGER, request_key TEXT);
CREATE TABLE wm_coins(uid INTEGER PRIMARY KEY, bal INTEGER);
INSERT INTO wm_coins VALUES(5, 777);
INSERT INTO wm_coin_ops VALUES(1, 5, 777, 'seed');''')
        for u in (5, 6, 7, 9):
            db.execute('INSERT INTO wka_accounts VALUES(?,?)', (u, SAT - 30 * 86400))
        db.commit()


class Clock:
    t = SAT
    def __call__(self): return self.t


def h(fn):
    async def handler(req):
        u = req.headers.get('X-Uid')
        if not u:
            return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        try:
            return web.json_response(await fn(req, int(u)))
        except G.MeError as e:
            return web.json_response({'ok': False, 'err': str(e)}, status=getattr(e, 'status', 400))
    return handler


@asynccontextmanager
async def make():
    clk = Clock(); clk.t = SAT
    shop = Shop()
    m = G.Goals(shop, wall=clk)
    m.init()
    app = web.Application(); m.routes(app, h)
    global CUR
    CUR = m
    async with TestClient(TestServer(app)) as cl:
        yield cl, m, clk, shop.db


def with_env(fn):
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


def hd(uid, dev=DEV, tz=None):
    x = {}
    if uid: x['X-Uid'] = str(uid)
    if dev: x['X-Device'] = dev
    if tz: x['X-Tz'] = tz
    return x


async def goals(cl, uid=5, **kw):
    CUR.pcache.clear()                  # the 20 s progress cache would hide rows the test just inserted
    r = await cl.get('/api/app/goals', headers=hd(uid, **kw))
    return r.status, await r.json()


async def claim(cl, clk, uid=5, dev=DEV, tz=None):
    clk.t += 3
    r = await cl.post('/api/app/goals/claim', json={}, headers=hd(uid, dev, tz))
    return r.status, await r.json()


async def jobran(cl, clk, day, uid=5, dev=DEV):
    clk.t += 3
    r = await cl.post('/api/app/goals/jobran', json={'day': day}, headers=hd(uid, dev))
    return r.status, await r.json()


async def ping(cl, clk, dt, uid=5, code='A'):
    clk.t += dt
    r = await cl.post('/api/app/goals/ping', json={'code': code}, headers=hd(uid))
    return r.status, await r.json()


def msgs(db, uid, n, ts, tag=''):
    for i in range(n):
        db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',?,?,'text',?)", (uid, 'hello %s%d' % (tag, i), int(ts * 1000)))
    db.commit()


def game(db, host, ts, status='finished', payload=None, secs_long=600):
    payload = payload if payload is not None else json.dumps({'players': [{'uid': host}, {'uid': 99}]})
    db.execute('INSERT INTO wkg_matches VALUES(?,?,?,?,?,?,?,?,?)', (str(ts), 'ludo', status, 1, host, ts - secs_long, ts, 1, payload))
    db.commit()


def bal(db, uid=5):
    r = db.execute('SELECT bal FROM lal_balance WHERE uid=?', (uid,)).fetchone()
    return r[0] if r else 0


def full_day(db, clk, uid=5):
    """make all three goals true for the clock's current moment"""
    msgs(db, uid, 3, clk.t, tag=str(int(clk.t)))
    game(db, uid, clk.t)
    db.execute('INSERT INTO goals_day(uid, day, week, voice_sec) VALUES(?,?,?,?) ON CONFLICT(uid, day) DO UPDATE SET voice_sec=300',
               (uid, datetime.fromtimestamp(clk.t, KAB).date().isoformat(), '2026-12-19', 300))
    db.commit()


def set_setting(m, db, k, v):
    db.execute('INSERT OR REPLACE INTO wkm_settings VALUES(?,?)', (k, str(v))); db.commit(); m.reload()


# ------------------------------------------------------------------ auth / input
@with_env
async def test_auth_required(env):
    cl, m, clk, db = env
    for meth, url in (('get', '/api/app/goals'), ('get', '/api/app/lal/balance'), ('post', '/api/app/goals/claim'),
                      ('post', '/api/app/goals/jobran'), ('post', '/api/app/goals/ping')):
        assert (await getattr(cl, meth)(url)).status == 401


@with_env
async def test_goals_shape(env):
    cl, m, clk, db = env
    st, j = await goals(cl)
    assert st == 200 and j['ok'] and j['day'] == '2026-12-19' and j['bal'] == 0 and j['jobran_left'] == 1
    assert [g['id'] for g in j['goals']] == ['voice', 'chat', 'game'] and j['claimable'] == 0
    assert [s['state'] for s in j['sockets']] == ['today'] + ['future'] * 6 and j['now'] == int(SAT)
    assert j['tz'] == 'Asia/Kabul'


# ------------------------------------------------------------------ progress per source
@with_env
async def test_voice_progress_and_cap(env):
    cl, m, clk, db = env
    await ping(cl, clk, 0)                       # first ping counts 0
    await ping(cl, clk, 4)                       # +4
    await ping(cl, clk, 10)                      # gap 10 -> capped at 5
    st, r = await ping(cl, clk, 100)             # silence > 30 s -> fresh run, +0
    assert r['added'] == 0
    j = (await goals(cl))[1]
    assert j['goals'][0]['progress'] == 9 and not j['goals'][0]['done']
    for _ in range(75):
        await ping(cl, clk, 4)
    j = (await goals(cl))[1]
    assert j['goals'][0]['done'] and j['goals'][0]['progress'] == 300 and j['claimable'] == 5


@with_env
async def test_voice_needs_room_and_rate(env):
    cl, m, clk, db = env
    assert (await ping(cl, clk, 0, uid=7))[0] == 403          # not in the room
    assert (await ping(cl, clk, 0, code='ZZ'))[0] == 403      # unknown room
    assert (await ping(cl, clk, 0, uid=9))[0] == 200          # listed member (not seated)
    assert (await ping(cl, clk, 0.2, uid=9))[0] == 429        # faster than 1 s
    r = await cl.post('/api/app/goals/ping', json={}, headers=hd(5))
    assert r.status == 400


@with_env
async def test_chat_progress(env):
    cl, m, clk, db = env
    msgs(db, 5, 2, SAT)
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'hello 0','text',?)", (int(SAT * 1000),))   # same text
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'joined','join',?)", (int(SAT * 1000),))     # not a text
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'old one','text',?)", (int((SAT - 86400) * 1000),))
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',6,'other','text',?)", (int(SAT * 1000),))
    db.commit()
    g = (await goals(cl))[1]['goals'][1]
    assert g['progress'] == 2 and not g['done']
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'third one','text',?)", (int(SAT * 1000),))
    db.commit()
    g = (await goals(cl))[1]['goals'][1]
    assert g['progress'] == 3 and g['done']


@with_env
async def test_game_progress(env):
    cl, m, clk, db = env
    game(db, 5, SAT, status='playing')
    game(db, 5, SAT - 86400)                                  # yesterday
    game(db, 5, SAT, status='cancelled')
    game(db, 6, SAT, payload='{"players":[{"uid":6},{"uid":7}]}')
    assert not (await goals(cl))[1]['goals'][2]['done']
    assert (await goals(cl, uid=7))[1]['goals'][2]['done']    # listed in the payload, not the host
    assert not (await goals(cl, uid=9))[1]['goals'][2]['done']
    game(db, 5, SAT)                                          # finished today as host
    assert (await goals(cl))[1]['goals'][2]['done']


# ------------------------------------------------------------------ claim
@with_env
async def test_claim_all_idempotent_and_bonus(env):
    cl, m, clk, db = env
    full_day(db, clk)
    st, j = await claim(cl, clk)
    assert st == 200 and j['granted'] == 20 and j['bal'] == 20 and all(g['claimed'] for g in j['goals'])
    assert j['sockets'][0]['state'] == 'collected'
    st, j = await claim(cl, clk)
    assert st == 200 and j['granted'] == 0 and j['bal'] == 20
    reasons = [r[0] for r in db.execute('SELECT reason FROM lal_ledger ORDER BY id')]
    assert reasons == ['goal_voice', 'goal_chat', 'goal_game', 'goal_all']


@with_env
async def test_claim_partial_then_rest(env):
    cl, m, clk, db = env
    msgs(db, 5, 3, SAT)
    st, j = await claim(cl, clk)
    assert j['granted'] == 5 and j['bal'] == 5
    game(db, 5, clk.t)
    st, j = await claim(cl, clk)
    assert j['granted'] == 5 and j['bal'] == 10
    assert (await claim(cl, clk))[1]['granted'] == 0
    db.execute('UPDATE goals_day SET voice_sec=300'); db.commit()
    st, j = await claim(cl, clk)
    assert j['granted'] == 10 and j['bal'] == 20             # voice 5 + all-three bonus 5


@with_env
async def test_claim_rate_limited(env):
    cl, m, clk, db = env
    await cl.post('/api/app/goals/claim', json={}, headers=hd(5))
    assert (await cl.post('/api/app/goals/claim', json={}, headers=hd(5))).status == 429
    clk.t += 3
    assert (await cl.post('/api/app/goals/claim', json={}, headers=hd(5))).status == 200


# ------------------------------------------------------------------ week: day 7, jobran, cap
async def play_day(cl, clk, db, n, uid=5, dev=DEV, only_chat=True):
    clk.t = SAT + n * 86400
    msgs(db, uid, 3, clk.t, tag='d%d' % n)
    return await claim(cl, clk, uid=uid, dev=dev)


@with_env
async def test_day7_bonus(env):
    cl, m, clk, db = env
    for n in range(6):
        st, j = await play_day(cl, clk, db, n)
        assert j['granted'] == 5
    st, j = await play_day(cl, clk, db, 6)
    assert j['granted'] == 25 and j['d7']['paid'] and j['bal'] == 7 * 5 + 20 and j['week_earned'] == 55
    assert [r[0] for r in db.execute("SELECT reason FROM lal_ledger WHERE reason='week7'")] == ['week7']
    assert (await claim(cl, clk))[1]['granted'] == 0         # not twice


@with_env
async def test_day7_needs_all_days_and_jobran(env):
    cl, m, clk, db = env
    for n in (0, 1, 2, 4, 5):                                  # day 4 (index 3) missed
        await play_day(cl, clk, db, n)
    st, j = await play_day(cl, clk, db, 6)
    assert j['granted'] == 5 and not j['d7']['paid']          # no bonus: Thursday-of-week missing
    # two gaps would need two jobran; this week has one gap -> jobran fills it, day-7 bonus on the next claim
    before = bal(db)
    st, j = await jobran(cl, clk, '2026-12-22')
    assert st == 200 and j['jobran_left'] == 0 and j['sockets'][3]['state'] == 'rescued' and j['bal'] == before   # no lal for the missed day
    assert j['d7']['ready']
    st, j = await claim(cl, clk)
    assert j['granted'] == 20 and j['d7']['paid']
    assert db.execute("SELECT delta FROM lal_ledger WHERE reason='jobran'").fetchone()[0] == 0


@with_env
async def test_jobran_rules(env):
    cl, m, clk, db = env
    await play_day(cl, clk, db, 0)
    clk.t = SAT + 3 * 86400                                   # Tuesday 12-22
    assert (await jobran(cl, clk, '2026-12-19'))[0] == 409 and (await jobran(cl, clk, '2026-12-19'))[1]['err'] == 'day_collected'
    for bad in ('2026-12-22', '2026-12-23', '2026-12-18', 'x', '2026-13-40'):       # today, future, previous week, junk
        st, j = await jobran(cl, clk, bad)
        assert st == 400 and j['err'] in ('day_invalid', 'bad_input'), bad
    assert (await jobran(cl, clk, '2026-12-20'))[0] == 200
    clk.t += 61                                               # past the 6/min rate limit
    st, j = await jobran(cl, clk, '2026-12-21')
    assert st == 409 and j['err'] == 'jobran_used'
    r = await cl.post('/api/app/goals/jobran', json={'day': '2026-12-21'}, headers=hd(5, dev=None))
    assert r.status in (400, 409)
    clk.t = SAT + 7 * 86400 + 3 * 86400                        # next week: one more jobran
    assert (await goals(cl))[1]['jobran_left'] == 1


@with_env
async def test_weekly_cap(env):
    cl, m, clk, db = env
    set_setting(m, db, 'lal_week_cap', 100)
    for n in range(5):
        clk.t = SAT + n * 86400
        full_day(db, clk)
        st, j = await claim(cl, clk)
        assert j['granted'] == 20
    assert j['bal'] == 100 and j['week_earned'] == 100
    clk.t = SAT + 5 * 86400
    full_day(db, clk)
    st, j = await claim(cl, clk)
    assert st == 200 and j['granted'] == 0 and j['capped'] and j['bal'] == 100
    assert j['sockets'][5]['state'] == 'collected'             # the day still counts as collected
    assert j['week_cap'] == 100
    # next week starts clean
    clk.t = SAT + 7 * 86400
    full_day(db, clk)
    assert (await claim(cl, clk))[1]['granted'] == 20


@with_env
async def test_cap_cuts_partially_and_setting(env):
    cl, m, clk, db = env
    set_setting(m, db, 'lal_week_cap', 12)
    full_day(db, clk)
    st, j = await claim(cl, clk)
    assert j['granted'] == 12 and j['capped'] and j['bal'] == 12
    assert [r[0] for r in db.execute('SELECT reason FROM lal_ledger ORDER BY id')] == ['goal_voice', 'goal_chat', 'goal_game', 'capped:goal_all']


# ------------------------------------------------------------------ device and age
@with_env
async def test_device_rules(env):
    cl, m, clk, db = env
    msgs(db, 5, 3, SAT); msgs(db, 6, 3, SAT, tag='b')
    assert (await claim(cl, clk, dev=None))[1]['err'] == 'device_required'
    assert (await claim(cl, clk, dev='short'))[1]['err'] == 'device_required'
    assert (await claim(cl, clk))[1]['granted'] == 5
    st, j = await claim(cl, clk, uid=6)                       # another account on the same phone, same day
    assert st == 409 and j['err'] == 'device_used' and bal(db, 6) == 0
    st, j = await claim(cl, clk, dev=DEV2)                    # same account on another phone the same day
    assert st == 409 and j['err'] == 'device_mismatch'
    assert (await claim(cl, clk, uid=6, dev=DEV2))[1]['granted'] == 5     # the other account on its own phone is fine
    clk.t += 86400                                            # next day the phone is free again
    msgs(db, 6, 3, clk.t, tag='c')
    assert (await claim(cl, clk, uid=6, dev=DEV))[1]['err'] == 'device_mismatch'      # account 6 now belongs to phone 2
    assert (await claim(cl, clk, uid=6, dev=DEV2))[1]['granted'] == 5


@with_env
async def test_account_age(env):
    cl, m, clk, db = env
    msgs(db, 5, 3, SAT)
    db.execute('UPDATE wka_accounts SET created=? WHERE uid=5', (SAT - 23 * 3600,)); db.commit()
    st, j = await claim(cl, clk)
    assert st == 403 and j['err'] == 'account_young' and bal(db) == 0
    assert (await jobran(cl, clk, '2026-12-19'))[1]['err'] in ('account_young',)
    clk.t += 3600 * 2
    msgs(db, 5, 3, clk.t, tag='x')
    assert (await claim(cl, clk))[1]['granted'] == 5
    db.execute('DELETE FROM wka_accounts WHERE uid=7'); db.commit()
    assert (await claim(cl, clk, uid=7, dev=DEV2))[1]['err'] == 'account_young'
    db.execute('UPDATE wka_accounts SET created=? WHERE uid=6', (int((SAT - 30 * 86400) * 1000),)); db.commit()   # created in ms also works
    msgs(db, 6, 3, clk.t, tag='m')
    assert (await claim(cl, clk, uid=6, dev=DEV2))[1]['granted'] == 5


# ------------------------------------------------------------------ timezone day boundary
@with_env
async def test_timezone_day_boundary(env):
    cl, m, clk, db = env
    clk.t = utc(2026, 12, 18, 19, 29)                         # Fri 23:59 in Kabul
    msgs(db, 5, 3, utc(2026, 12, 18, 19, 10), tag='a')        # 23:40 Kabul = still Friday
    j = (await goals(cl))[1]
    assert j['day'] == '2026-12-18' and j['week'] == '2026-12-12' and j['goals'][1]['progress'] == 3
    clk.t = utc(2026, 12, 18, 19, 31)                         # 00:01 Saturday in Kabul: a new day and a new week
    j = (await goals(cl))[1]
    assert j['day'] == '2026-12-19' and j['week'] == '2026-12-19' and j['goals'][1]['progress'] == 0 and j['sockets'][0]['state'] == 'today'
    msgs(db, 5, 3, utc(2026, 12, 18, 19, 31), tag='b')
    assert (await goals(cl))[1]['goals'][1]['progress'] == 3


@with_env
async def test_timezone_choice_is_pinned(env):
    cl, m, clk, db = env
    clk.t = utc(2026, 12, 18, 20, 0)
    st, j = await goals(cl, uid=6, tz='America/New_York')     # first value is stored: still Friday 15:00 there
    assert j['day'] == '2026-12-18' and j['tz'] == 'America/New_York'
    st, j = await goals(cl, uid=6, tz='Asia/Kabul')           # cannot hop to Kabul (next day) within 30 days
    assert j['day'] == '2026-12-18' and j['tz'] == 'America/New_York'
    clk.t += 31 * 86400
    st, j = await goals(cl, uid=6, tz='Asia/Kabul')
    assert j['tz'] == 'Asia/Kabul'
    st, j = await goals(cl, uid=7, tz='../../etc/passwd')      # junk -> default
    assert j['tz'] == 'Asia/Kabul'
    set_setting(m, db, 'lal_tz_default', 'Europe/Berlin')
    st, j = await goals(cl, uid=9)
    assert j['tz'] in ('Europe/Berlin',)


# ------------------------------------------------------------------ coins are never touched, ledger is append-only
@with_env
async def test_no_coin_change_ever(env):
    cl, m, clk, db = env
    writes = []
    db.set_trace_callback(lambda s: writes.append(s.strip().split('\n')[0]) if s.strip().split(None, 1)[0].upper() in ('INSERT', 'UPDATE', 'DELETE', 'REPLACE') else None)
    snap = lambda: (db.execute('SELECT * FROM wm_coins').fetchall(), db.execute('SELECT * FROM wm_coin_ops').fetchall())
    before = snap()
    for n in (0, 2):
        clk.t = SAT + n * 86400
        full_day(db, clk)
        writes.clear()                                          # fixture writes are not the module's
        await ping(cl, clk, 0); await ping(cl, clk, 4)
        await claim(cl, clk)
        await goals(cl); await cl.get('/api/app/lal/balance', headers=hd(5))
    assert writes
    writes.clear()
    assert (await jobran(cl, clk, '2026-12-20'))[0] == 200
    assert snap() == before
    assert writes
    for w in writes:
        low = w.lower()
        if 'wm70_room_messages' in low or 'wkg_matches' in low or 'wm_coin' in low or 'wkm_settings' in low or 'wka_accounts' in low:
            assert False, 'unexpected write: ' + w     # only the test fixtures themselves write those; the module never does
    src = open(G.__file__).read().lower()
    assert 'wm_coin' not in src and 'wm_coins' not in src


def test_module_writes_only_own_tables():
    import re
    src = open(G.__file__).read()
    for m in re.finditer(r'(INSERT(?: OR \w+)? INTO|UPDATE|DELETE FROM)\s+(\w+)', src):
        if m.group(2) not in ('ON', 'SET', 'wkm_settings'):                                  # ON = trigger text, SET = ON CONFLICT DO UPDATE SET
            assert m.group(2).startswith(('lal_', 'goals_')) or (m.group(2) == 'wkm_settings' and 'lal_salt' in src), m.group(0)


@with_env
async def test_ledger_append_only(env):
    cl, m, clk, db = env
    full_day(db, clk)
    await claim(cl, clk)
    for sql in ('UPDATE lal_ledger SET delta=999', 'DELETE FROM lal_ledger'):
        try:
            db.execute(sql); assert False
        except sqlite3.DatabaseError:
            pass
    assert db.execute('SELECT COUNT(*), SUM(delta) FROM lal_ledger').fetchone() == (4, 20)


@with_env
async def test_balance_endpoint(env):
    cl, m, clk, db = env
    full_day(db, clk); await claim(cl, clk)
    r = await cl.get('/api/app/lal/balance', headers=hd(5))
    assert await r.json() == {'ok': True, 'bal': 20, 'week_earned': 20, 'week_cap': 160}


@with_env
async def test_default_cap_160_full_week(env):
    cl, m, clk, db = env
    for n in range(7):
        clk.t = SAT + n * 86400
        full_day(db, clk)
        st, j = await claim(cl, clk)
        assert j['granted'] == (40 if n == 6 else 20)           # day 7: 20 + the 20 week bonus
    assert j['bal'] == 160 and j['week_earned'] == 160 and j['week_cap'] == 160 and not j['capped']
    assert db.execute('SELECT SUM(delta) FROM lal_ledger WHERE uid=5').fetchone()[0] == bal(db) == 160        # ledger always adds up to the balance


@with_env
async def test_chat_counts_dms_too(env):
    cl, m, clk, db = env
    msgs(db, 5, 1, SAT, tag='r')                                # 1 group text
    ins = "INSERT INTO wm70_dm(sender, recipient, text, client_key, ts) VALUES(?,?,?,?,?)"
    db.execute(ins, (5, 6, '\U0001F602\U0001F602', 'k1', int(SAT * 1000)))        # emoji-only counts (seconds ts)
    db.execute(ins, (5, 7, 'hi there', 'k2', int(SAT * 1000)))              # ms ts
    db.execute(ins, (5, 7, 'hi there', 'k3', int(SAT * 1000)))              # exact duplicate: once
    db.execute(ins, (5, 7, 'x', 'k4', int(SAT * 1000)))                            # too short
    db.execute(ins, (5, 7, 'old dm', 'k5', int((SAT - 86400) * 1000)))              # yesterday
    db.execute(ins, (6, 5, 'received', 'k6', int(SAT * 1000)))                     # received, not sent
    db.commit()
    g = (await goals(cl))[1]['goals'][1]
    assert g['progress'] == 3 and g['done']
    db.execute(ins, (5, 6, 'hello 0', 'k7', int(SAT * 1000)))                      # same text as the group message: once
    db.commit()
    assert (await goals(cl))[1]['goals'][1]['progress'] == 3


@with_env
async def test_game_settings_in_db(env):
    cl, m, clk, db = env
    game(db, 5, SAT, status='won')
    assert not (await goals(cl))[1]['goals'][2]['done']
    set_setting(m, db, 'goals_game_status', 'finished, WON')
    assert (await goals(cl))[1]['goals'][2]['done']
    game(db, 6, SAT, payload='{"roster":[{"uid":7}]}')
    assert not (await goals(cl, uid=7))[1]['goals'][2]['done']
    set_setting(m, db, 'goals_game_keys', 'roster,players')
    assert (await goals(cl, uid=7))[1]['goals'][2]['done']
    set_setting(m, db, 'goals_game_status', '!!bad;;')           # junk -> defaults kept
    assert m.cfg('game_status') == G.FINISHED


# ------------------------------------------------------------------ review round
async def one_claim(cl, uid, dev, extra=None):
    h_ = hd(uid, dev); h_.update(extra or {})
    r = await cl.post('/api/app/goals/claim', json={}, headers=h_)
    return r.status, await r.json()


@with_env
async def test_concurrent_claims(env):
    cl, m, clk, db = env
    m.limit = lambda *a, **k: None                              # the race itself, not the rate limit
    msgs(db, 5, 3, SAT); msgs(db, 6, 3, SAT, tag='b')
    rs = await asyncio.gather(*[one_claim(cl, 5, DEV) for _ in range(5)])
    assert sorted(j.get('granted', -1) for _, j in rs) == [0, 0, 0, 0, 5] and bal(db) == 5
    rs = await asyncio.gather(one_claim(cl, 6, DEV), one_claim(cl, 6, DEV2))       # one account, two phones at once
    assert sorted(st for st, _ in rs) == [200, 409] and bal(db, 6) == 5
    for u in (5, 6):
        assert db.execute('SELECT SUM(delta) FROM lal_ledger WHERE uid=?', (u,)).fetchone()[0] == bal(db, u)
    db.execute('INSERT INTO wka_accounts VALUES(20, ?)', (SAT - 30 * 86400,)); db.execute('INSERT INTO wka_accounts VALUES(21, ?)', (SAT - 30 * 86400,))
    msgs(db, 20, 3, SAT, tag='t'); msgs(db, 21, 3, SAT, tag='u')
    rs = await asyncio.gather(one_claim(cl, 20, DEV2 + 'x'), one_claim(cl, 21, DEV2 + 'x'))   # two accounts, one phone at once
    assert sorted(st for st, _ in rs) == [200, 409] and bal(db, 20) + bal(db, 21) == 5


@with_env
async def test_concurrent_jobran(env):
    cl, m, clk, db = env
    m.limit = lambda *a, **k: None
    clk.t = SAT + 4 * 86400

    async def jb(day):
        r = await cl.post('/api/app/goals/jobran', json={'day': day}, headers=hd(5))
        return r.status
    assert sorted(await asyncio.gather(jb('2026-12-19'), jb('2026-12-20'), jb('2026-12-21'))) == [200, 409, 409]
    assert db.execute("SELECT COUNT(*) FROM lal_ledger WHERE reason='jobran'").fetchone()[0] == 1


@with_env
async def test_two_rooms_never_exceed_real_time(env):
    cl, m, clk, db = env
    await ping(cl, clk, 0, code='A')
    for i in range(10):
        await ping(cl, clk, 2, code='B' if i % 2 == 0 else 'A')         # hopping between two rooms every 2 s
    elapsed = clk.t - SAT
    await goals(cl)
    assert m.voice_secs(5, datetime.fromtimestamp(clk.t, KAB).date()) <= elapsed
    j = (await goals(cl))[1]
    assert j['goals'][0]['progress'] <= elapsed
    # the second room's pings were ignored, not added on top
    m2 = m.pending
    assert sum(m2.values()) + m.voice_secs(5, datetime.fromtimestamp(clk.t, KAB).date()) <= elapsed


@with_env
async def test_kabul_exact_midnight(env):
    cl, m, clk, db = env
    clk.t = utc(2026, 12, 18, 19, 29) + 59
    assert (await goals(cl))[1]['day'] == '2026-12-18'
    clk.t = utc(2026, 12, 18, 19, 30)                          # 00:00:00 in Kabul
    j = (await goals(cl))[1]
    assert j['day'] == '2026-12-19' and j['week'] == '2026-12-19'


@with_env
async def test_us_dst_day(env):
    cl, m, clk, db = env
    clk.t = utc(2027, 3, 14, 15, 0)                            # 2027-03-14: clocks jump forward, the day has 23 hours
    st, j = await goals(cl, uid=6, tz='America/New_York')
    assert j['day'] == '2027-03-14' and j['week'] == '2027-03-13'
    z = m.tzinfo('America/New_York')
    a, b = m.bounds(datetime(2027, 3, 14).date(), z)
    assert (a, b) == (utc(2027, 3, 14, 5, 0), utc(2027, 3, 15, 4, 0)) and b - a == 23 * 3600
    msgs(db, 6, 2, utc(2027, 3, 15, 3, 30), tag='in')           # 23:30 EDT on the 14th: counts
    msgs(db, 6, 2, utc(2027, 3, 15, 4, 30), tag='out')          # 00:30 EDT on the 15th: does not
    msgs(db, 6, 1, utc(2027, 3, 14, 4, 59), tag='pre')          # 23:59 EST on the 13th: does not
    assert (await goals(cl, uid=6, tz='America/New_York'))[1]['goals'][1]['progress'] == 2


@with_env
async def test_tz_change_cannot_open_second_day_within_20h(env):
    cl, m, clk, db = env
    clk.t = utc(2026, 12, 19, 12, 0)                           # Kabul 16:30 on the 19th (no tz sent -> default)
    msgs(db, 5, 3, clk.t, tag='a')
    t0 = clk.t
    assert (await claim(cl, clk))[1]['granted'] == 5
    clk.t = t0 + 3600
    msgs(db, 5, 3, clk.t, tag='b')
    st, j = await claim(cl, clk, tz='Pacific/Kiritimati')       # 02:00 on the 20th there: a "new today" one hour later
    assert st == 429 and j['err'] == 'claim_too_soon' and bal(db) == 5
    clk.t = t0 + 21 * 3600                                      # after 20 h the new day is fine
    msgs(db, 5, 3, clk.t, tag='c')
    assert (await claim(cl, clk, tz='Pacific/Kiritimati'))[1]['granted'] == 5
    # and a normal person without a tz change can still claim two days within a few hours (23:50 then 00:10)
    clk.t = utc(2026, 12, 26, 19, 20); msgs(db, 6, 3, clk.t, tag='n1')
    assert (await claim(cl, clk, uid=6))[1]['granted'] == 5
    clk.t += 1200; msgs(db, 6, 3, clk.t, tag='n2')
    assert (await claim(cl, clk, uid=6))[1]['granted'] == 5


@with_env
async def test_chat_to_self_and_young_account(env):
    cl, m, clk, db = env
    ins = "INSERT INTO wm70_dm(sender, recipient, text, client_key, ts) VALUES(?,?,?,?,?)"
    db.execute('INSERT INTO wka_accounts VALUES(30, ?)', (SAT - 3600,))                  # 1 h old
    db.execute(ins, (5, 5, 'note to self', 'a', int(SAT * 1000)))
    db.execute(ins, (5, 30, 'hello new one', 'b', int(SAT * 1000)))
    db.execute(ins, (5, 6, 'real friend 1', 'c', int(SAT * 1000)))
    db.commit()
    assert (await goals(cl))[1]['goals'][1]['progress'] == 1
    db.execute('UPDATE wka_accounts SET created=? WHERE uid=30', (SAT - 25 * 3600,)); db.commit()
    assert (await goals(cl))[1]['goals'][1]['progress'] == 2                              # now old enough


@with_env
async def test_game_needs_two_humans_and_a_minute(env):
    cl, m, clk, db = env
    game(db, 5, SAT, payload='{}')                                                        # nobody else listed
    game(db, 5, SAT + 1, payload=json.dumps({'players': [{'uid': 5}]}))                   # one player
    game(db, 5, SAT + 2, secs_long=59)                                                    # 59 s long
    game(db, 5, SAT + 3, payload=json.dumps({'players': [{'uid': 5}, {'uid': 0, 'is_bot': True}, {'uid': 3, 'bot': 1}, {'id': 4, 'ai': True}]}))
    assert not (await goals(cl))[1]['goals'][2]['done']
    game(db, 5, SAT + 4, secs_long=60)
    assert (await goals(cl))[1]['goals'][2]['done']
    # settings
    db.execute('DELETE FROM wkg_matches'); db.commit()
    game(db, 5, SAT, secs_long=10)
    set_setting(m, db, 'goals_game_min_sec', 5)
    assert (await goals(cl))[1]['goals'][2]['done']
    set_setting(m, db, 'goals_game_min_players', 3)
    assert not (await goals(cl))[1]['goals'][2]['done']


@with_env
async def test_per_ip_daily_limit(env):
    cl, m, clk, db = env
    for u in (20, 21, 22):
        db.execute('INSERT INTO wka_accounts VALUES(?, ?)', (u, SAT - 30 * 86400))
    for i, u in enumerate((5, 6, 7, 9, 20)):
        msgs(db, u, 3, SAT, tag='p%d' % u)
    ip = {'X-Forwarded-For': '203.0.113.7'}
    for i, u in enumerate((5, 6, 7)):
        clk.t += 3
        st, j = await one_claim(cl, u, 'phone-%02d-aaaaaaaaaaaa' % i, ip)
        assert st == 200 and j['granted'] == 5
    clk.t += 3
    st, j = await one_claim(cl, 9, 'phone-09-aaaaaaaaaaaa', ip)
    assert st == 429 and j['err'] == 'ip_limit' and bal(db, 9) == 0
    clk.t += 3
    st, j = await one_claim(cl, 9, 'phone-09-aaaaaaaaaaaa', {'X-Forwarded-For': '1.1.1.1, 203.0.113.7'})   # a made-up first hop does not help: the last hop counts
    assert st == 429
    clk.t += 3
    assert (await one_claim(cl, 20, 'phone-20-aaaaaaaaaaaa', {'X-Forwarded-For': '198.51.100.9'}))[0] == 200   # other address is fine
    clk.t += 3
    assert (await one_claim(cl, 5, 'phone-00-aaaaaaaaaaaa', ip))[0] == 200                                     # same person again: not a new account
    set_setting(m, db, 'lal_ip_day_max', 4)
    clk.t += 3
    assert (await one_claim(cl, 9, 'phone-09-aaaaaaaaaaaa', ip))[1]['granted'] == 5


@with_env
async def test_device_bound_to_account_and_7_day_change(env):
    cl, m, clk, db = env
    msgs(db, 5, 3, SAT)
    assert (await claim(cl, clk, dev=DEV))[1]['granted'] == 5
    clk.t = SAT + 86400; msgs(db, 5, 3, clk.t, tag='d1')
    assert (await claim(cl, clk, dev=DEV2))[1]['err'] == 'device_mismatch'                 # next day, other phone: no
    clk.t = SAT + 6 * 86400; msgs(db, 5, 3, clk.t, tag='d6')
    assert (await claim(cl, clk, dev=DEV2))[1]['err'] == 'device_mismatch'                 # still < 7 days since the last claim
    clk.t = SAT + 7 * 86400 + 10; msgs(db, 5, 3, clk.t, tag='d7')
    assert (await claim(cl, clk, dev=DEV2))[1]['granted'] == 5                              # phone change after 7 days
    clk.t += 86400; msgs(db, 5, 3, clk.t, tag='d8')
    assert (await claim(cl, clk, dev=DEV))[1]['err'] == 'device_mismatch'                  # the old phone is not the account's phone any more


@with_env
async def test_body_limit_and_secrets(env):
    cl, m, clk, db = env
    r = await cl.post('/api/app/goals/jobran', data='{"day":"' + 'x' * 5000 + '"}', headers=dict(hd(5), **{'Content-Type': 'application/json'}))
    assert r.status == 400
    salt = db.execute("SELECT v FROM wkm_settings WHERE k='lal_salt'").fetchone()[0]
    assert len(salt) == 64
    full_day(db, clk); st, j = await claim(cl, clk)
    assert DEV not in json.dumps(j) and salt not in json.dumps(j)
    assert DEV not in ''.join(str(x) for x in db.execute('SELECT dev FROM goals_day').fetchall() + db.execute('SELECT dev FROM lal_ledger').fetchall())
    m2 = G.Goals(m.shop, wall=clk); m2.init()
    assert m2.salt == salt                                        # created once, then kept


@with_env
async def test_seconds_tables_are_detected(env):
    cl, m, clk, db = env
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'alpha one','text',?)", (int(SAT),))
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'beta two','text',?)", (int(SAT) + 5,))
    db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, ts) VALUES('A',5,'old one','text',?)", (int(SAT) - 86400,))
    db.commit()
    assert (await goals(cl))[1]['goals'][1]['progress'] == 2
    assert m.units['wm70_room_messages.ts'] == 1


@with_env
async def test_progress_cache_for_get_not_for_claim(env):
    cl, m, clk, db = env
    r = await cl.get('/api/app/goals', headers=hd(5)); assert (await r.json())['goals'][1]['progress'] == 0
    msgs(db, 5, 3, SAT)
    r = await cl.get('/api/app/goals', headers=hd(5)); assert (await r.json())['goals'][1]['progress'] == 0     # cached up to 20 s
    st, j = await claim(cl, clk)                                                                                 # a claim reads fresh
    assert j['granted'] == 5
    clk.t += 25
    r = await cl.get('/api/app/goals', headers=hd(5)); assert (await r.json())['goals'][1]['done']
