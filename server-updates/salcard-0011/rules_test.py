"""Rules test for wakhan_salcard on a throw-away database and a fake salon (no real data)."""
import asyncio, json, sqlite3, sys, time
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
import wakhan_salcard as SC

now = int(time.time())
db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wm70_cinema_gifts(op,room,sender,recipient,code,ts);
CREATE TABLE wka_room_rounds(id,code,answer,starts,ends);
CREATE TABLE wkg_matches(id,game,status,public,host,created,updated,version,payload);''')
G = [(1, 'AAAA1', 11, 5, 'rose', now - 100), (2, 'AAAA1', 11, 5, 'rose', now - 90), (3, 'AAAA1', 12, 5, 'rose', now - 80),
     (4, 'AAAA1', 13, 5, 'rose', now - 9 * 86400), (5, 'BBBB2', 21, 5, 'rose', now - 50)]
db.executemany('INSERT INTO wm70_cinema_gifts VALUES(?,?,?,?,?,?)', G)
db.execute('INSERT INTO wka_room_rounds VALUES(1,"CCCC3","x",?,?)', (now - 10, now + 60))
db.execute('INSERT INTO wkg_matches VALUES(1,"ludo","playing",1,31,?,?,1,"{}")', (now - 100, now - 20))
db.execute('INSERT INTO wkg_matches VALUES(2,"chess","finished",1,41,?,?,1,"{}")', (now - 100, now - 20))


class Salon:
    def __init__(self):
        self.n = {'CIN': {'r:AAAA1': {'seats': [{'id': 14}, None, {'id': 15}]}, 'r:DDDD4': {'seats': [{'id': 31}]}, 'r:EEEE5': {'seats': [{'id': 41}]}},
                  'CV': {'r:AAAA1': {'m': {'16': {'mute': 0}}}}}

    def person(self, uid, viewer=0):
        return {'id': uid, 'name': 'p%d' % uid, 'avatar': '/ava/%d' % uid}

    def friend(self, a, b):
        return {int(a), int(b)} == {7, 15}

    def row(self, code, status='idle'):
        return {'code': code, 'name': code, 'status': status, 'live': 1}

    async def api_home(self, req, uid):
        return {'ok': True, 'mine': self.row('AAAA1', 'watching'), 'followed': [self.row('CCCC3', 'talking'), self.row('DDDD4')], 'joined': [self.row('AAAA1', 'watching')], 'recent': []}

    async def api_discover(self, req, uid):
        return web.json_response({'ok': True, 'items': [self.row('EEEE5'), self.row('BBBB2', 'music')]})


class Shop:
    pass


def h(fn):
    async def handler(request):
        uid = request.headers.get('X-U')
        if not uid:
            return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        out = await fn(request, int(uid))
        return web.json_response(out) if isinstance(out, dict) else out
    return handler


async def main():
    salon, shop = Salon(), Shop()
    shop.db = db
    app = web.Application()
    app.router.add_get('/api/app/salon/home', h(salon.api_home))
    app.router.add_get('/api/app/salon/discover', h(salon.api_discover))
    cards = SC.SalonCards(shop)
    cards.init()
    hooked = cards.hook(app)
    again = cards.hook(app)
    async with TestClient(TestServer(app)) as c:
        r = await c.get('/api/app/salon/home', headers={'X-U': '7'})
        home = await r.json()
        r = await c.get('/api/app/salon/discover', headers={'X-U': '7'})
        disc = await r.json()
        r = await c.get('/api/app/salon/home')
        anon = r.status
    m = home['mine']
    out = {'hooked': [hooked, again],
           'top_order': [x['id'] for x in m['top']],                   # 11 (2 gifts), 12 (1), then people inside 14
           'old_gift_ignored': 13 not in [x['id'] for x in m['top']],
           'friends': m['friends'],                                     # 15 is 7's friend and is inside
           'same_in_joined': home['joined'][0]['top'] == m['top'],
           'watching_kept': m['status'],
           'guess': [home['followed'][0].get('game'), home['followed'][0]['status']],
           'ludo_host_inside': [home['followed'][1].get('game'), home['followed'][1]['status']],
           'finished_ignored': disc['items'][0].get('game', ''),
           'discover_response_obj': len(disc['items'][1]['top']),
           'no_login': anon}
    print(json.dumps(out))

asyncio.run(main())
