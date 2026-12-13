"""Rules test for wakhan_salonlevel on a throw-away database and a fake salon (no real data, no network)."""
import asyncio, json, sqlite3, time, types
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
import wakhan_salonlevel as SL

db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE rooms(code TEXT, owner INTEGER, ts INTEGER);
CREATE TABLE wm70_cinema_gifts(op, room, sender, recipient, code, ts);
CREATE TABLE wm70_gift_catalog(code TEXT, price INTEGER);''')
db.executemany('INSERT INTO rooms VALUES(?,?,?)', [('A', 1, 0), ('B', 2, 0), ('F', 99, 0), ('S', 3, 0)])
db.executemany('INSERT INTO wm70_gift_catalog VALUES(?,?)', [('rose', 100), ('car', 5000)])
db.commit()


class Hall:
    def info(self, code, viewer): return {'name': code} if code in ('A', 'B', 'F', 'S') else None


class Salon:
    hall = Hall()
    n = {'CIN': {'r:A': {'seats': [{'id': 1}, {'id': 5}, None]}, 'r:B': {'seats': [{'id': 2}]}},
         'CV': {'r:A': {'m': {'6': {}, '7': {}}}, 'r:B': {'m': {'8': {}}}}}
    def visible(self, code, viewer, info=None): return code != 'S'


class Shop:
    def __init__(self): self.db, self.salcard = db, types.SimpleNamespace(salon=Salon())


ok, bad = 0, []
def check(name, cond):
    global ok
    if cond: ok += 1
    else: bad.append(name)

m = SL.SalonLevel(Shop()); m.init()
check('levels', SL.level_of(0) == 1 and SL.level_of(1999) == 1 and SL.level_of(2000) == 2 and SL.level_of(120000) == 8 and SL.level_of(1400000) == 15 and SL.level_of(9e9) == 15)
check('gift tiers', SL.gift_xp(10000) == 5000 and SL.gift_xp(30000) == 9000 and SL.gift_xp(20000) == 7000 and SL.gift_xp(100000) == 9000 and SL.gift_xp(50) == 25)
check('catalogue found', m.price.get('rose') == 100)
now = int(time.time())
m.tick(now)
xa = m.xp('A')
check('presence + visitors (A has 4 people: owner 1 + 5,6,7)', xa == 4 + 30)
check('B has 2 people: no presence, 1 visitor', m.xp('B') == 10)
m.tick(now + 60)
check('visitors only once', m.xp('A') == xa + 4)
for i in range(130):
    m.db.execute("UPDATE sl_pres SET mins=120 WHERE code='A'")
before = m.xp('A'); m.tick(now + 120)
check('presence cap 120 minutes', m.xp('A') == before)
# gifts: owner's own gift does not count
db.executemany('INSERT INTO wm70_cinema_gifts VALUES(?,?,?,?,?,?)', [(1, 'A', 5, 1, 'car', now), (2, 'A', 1, 5, 'car', now), (3, 'A', 6, 1, 'rose', now)])
before = m.xp('A'); m.tick(now + 180)
check('gift xp from catalogue, owner excluded (5100 coins -> 2550)', m.xp('A') - before == 2550)
before = m.xp('A'); m.tick(now + 240)
check('gift xp applied once', m.xp('A') == before)
# founder salons
m.db.execute("INSERT INTO sl_kv(k, v) VALUES('founders', ?)", (json.dumps([99]),)); m.db.commit()
m.tick(now + 300)
check('founder salon at Lv.15', SL.level_of(m.xp('F')) == 15 and m.xp('F') == SL.TH[15])
check('card max', m.card('F')['max'] is True and m.card('F')['level'] == 15 and m.card('F')['reward'] is None)
c = m.card('A')
check('card shape', c['level'] == 2 and c['title'] == 'گرم' and 0 <= c['pct'] <= 100 and len(c['path']) == 15 and c['week']['gift'] == 2550 and c['need'] == SL.TH[3] - c['xp'])
check('english titles', m.card('A', 'en')['title'] == 'Warm')

def h(fn):
    async def handler(req):
        return web.json_response(await fn(req, int(req.headers.get('X-Uid', '0'))))
    return handler

async def http():
    app = web.Application(); m.routes(app, h)
    async with TestClient(TestServer(app)) as cl:
        r = await (await cl.get('/api/app/salon/level?code=A', headers={'X-Uid': '5'})).json()
        check('api ok', r.get('ok') and r.get('level') == 2)
        r = await (await cl.get('/api/app/salon/level?code=S', headers={'X-Uid': '5'})).json()
        check('hidden salon not shown', r.get('ok') is False)
        r = await (await cl.get('/api/app/salon/level', headers={'X-Uid': '5'})).json()
        check('code required', r.get('ok') is False)
    m.task and m.task.cancel()
asyncio.run(http())
print('RULES_OK %d' % ok if not bad else 'RULES_FAIL %s' % ','.join(bad))
