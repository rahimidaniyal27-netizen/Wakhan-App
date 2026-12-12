"""Rules test for wakhan_seatcap on a throw-away database, a fake salon and a tiny local web app (no real data, no network)."""
import asyncio, json, sqlite3, types
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient

db = sqlite3.connect(':memory:')
db.executescript('CREATE TABLE wka_room_layout(code TEXT PRIMARY KEY, seats INTEGER, background TEXT);')
db.executemany('INSERT INTO wka_room_layout(code,seats) VALUES(?,?)', [('A', 2), ('B', 8), ('C', 12), ('D', 10), ('E', 5)])
db.commit()


class Salon:
    def seats(self, code):
        r = db.execute('SELECT seats FROM wka_room_layout WHERE code=?', (code,)).fetchone()
        return r[0] if r else 10
    def setting(self, code): return {'decor': 'pamir', 'limit': 8, 'approval': False}


class Shop:
    def __init__(self): self.db, self.salcard = db, types.SimpleNamespace(salon=Salon())


import wakhan_seatcap as SC
seen = []
async def body(req):
    try:
        return json.loads(await req.text() or 'null')
    except Exception:
        return 'not json'
async def profile(req):
    seen.append(('profile', await body(req))); return web.json_response({'ok': True})
async def layout(req):
    seen.append(('layout', await body(req))); return web.json_response({'ok': True})
async def other(req):
    seen.append(('other', await body(req))); return web.json_response({'ok': True})

app = web.Application()
app.router.add_post('/api/app/salon/profile', profile)
app.router.add_route('*', '/api/app/rooms/{code}/layout', layout)
app.router.add_post('/api/app/salon/other', other)
shop = Shop(); m = SC.SeatCap(shop); m.init(); m.routes(app, None)
ok, bad = 0, []
def t(name, cond):
    global ok
    if cond: ok += 1
    else: bad.append(name)

lay = dict(db.execute('SELECT code, seats FROM wka_room_layout'))
t('2 -> 4', lay['A'] == 4); t('8 stays', lay['B'] == 8); t('12 -> 16', lay['C'] == 16); t('10 stays', lay['D'] == 10); t('5 -> 8', lay['E'] == 8)
t('moved 3', m.moved == 3)
s = shop.salcard.salon
t('presence = seats + 25 (8)', s.setting('B')['limit'] == 33)
t('presence = seats + 25 (16)', s.setting('C')['limit'] == 41)
t('presence = seats + 25 (no row)', s.setting('Z')['limit'] == 35)
t('other settings kept', s.setting('B')['decor'] == 'pamir')

async def run():
    async with TestClient(TestServer(app)) as c:
        async def post(path, body):
            seen.clear(); r = await c.post(path, data=json.dumps(body), headers={'Content-Type': 'application/json'}); return r.status, seen[:]
        for n in (4, 8, 10, 16):
            st, sn = await post('/api/app/salon/profile', {'code': 'B', 'set': {'seats': n}}); t('profile %d passes, body intact' % n, st == 200 and sn and sn[0][1]['set']['seats'] == n)
            st, sn = await post('/api/app/rooms/B/layout', {'seat_count': n}); t('layout %d passes' % n, st == 200 and sn and sn[0][1]['seat_count'] == n)
        for n in (2, 6, 12, 15, '8', 8.5, None):
            st, sn = await post('/api/app/salon/profile', {'code': 'B', 'set': {'seats': n}}); t('profile %r refused' % (n,), st == 400 and not sn)
            st, sn = await post('/api/app/rooms/B/layout', {'seat_count': n}); t('layout %r refused' % (n,), st == 400 and not sn)
        st, sn = await post('/api/app/salon/profile', {'code': 'B', 'set': {'name': 'x', 'limit': 3}}); t('other profile saves pass', st == 200 and sn)
        st, sn = await post('/api/app/rooms/B/layout', {'background': 'x'}); t('layout without a count passes', st == 200 and sn)
        st, sn = await post('/api/app/salon/other', {'set': {'seats': 6}}); t('other routes untouched', st == 200 and sn)
        r = await c.get('/api/app/rooms/B/layout'); t('GET untouched', r.status == 200)
        r = await c.post('/api/app/salon/profile', data='not json'); t('a body that is not JSON reaches the salon', r.status == 200)
    m.hook(); m.hook(); t('presence hooked once only', s.setting('B')['limit'] == 33)
    t('hooked guard + presence', sorted(m.done) == ['guard', 'presence'])

asyncio.run(run())
print('RULES_OK %d' % ok if not bad else 'RULES_FAIL %d ok, failed: %s' % (ok, '; '.join(bad)))
