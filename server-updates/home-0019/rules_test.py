"""Rules test for wakhan_homewhere on a throw-away database and a fake salon (no real data, no network)."""
import asyncio, json, sqlite3, time, types
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient

db = sqlite3.connect(':memory:')
db.executescript('CREATE TABLE wkg_matches(id TEXT, game TEXT, status TEXT, host INTEGER, updated REAL);')
now = time.time()
db.executemany('INSERT INTO wkg_matches VALUES(?,?,?,?,?)', [
    ('m1', 'ludo', 'playing', 5, now), ('m2', 'chess', 'finished', 6, now), ('m3', 'ono', 'waiting', 7, now - 5000),
    ('m4', 'fiskot', 'waiting', 8, now * 1000), ('m5', 'ludo', 'playing', 2, now)])
db.commit()
FRIENDS = {(1, 2), (1, 3), (1, 5), (1, 6), (1, 7), (1, 8), (1, 9)}


class Hall:
    def info(self, code, viewer):
        return {'A': {'name': 'Open salon', 'configured': True}, 'B': {'name': 'Secret salon', 'configured': True},
                'C': {'name': 'Friends salon', 'configured': True}}.get(code)


class Salon:
    hall = Hall()
    n = {'CIN': {'r:A': {'seats': [{'id': 2}, None, {'id': 1}]}, 'r:B': {'seats': [{'id': 3}]}},
         'CV': {'r:A': {'m': {'4': {}}}, 'r:C': {'m': {'9': {'mute': 1}}}}}
    def friend(self, a, b): return (min(a, b), max(a, b)) in FRIENDS
    def visible(self, code, viewer, info=None): return code != 'B'


class Shop:
    def __init__(self, salon): self.db, self.salcard = db, types.SimpleNamespace(salon=salon)


import wakhan_homewhere as HW


def h(fn):
    async def handler(req):
        return web.json_response(await fn(req, int(req.headers.get('X-Uid', '0'))))
    return handler


ok, bad = 0, []
def t(name, cond):
    global ok
    if cond: ok += 1
    else: bad.append(name)

m = HW.HomeWhere(Shop(Salon())); m.init()
w = m.where(1)
t('friend in open salon', w.get('2') == {'kind': 'salon', 'code': 'A', 'name': 'Open salon'})
t('not a friend: hidden', '4' not in w)
t('salon the viewer may not see: hidden', '3' not in w)
t('friend watcher (voice list) counted', w.get('9', {}).get('code') == 'C')
t('friend hosting a running game', w.get('5') == {'kind': 'game', 'game': 'ludo'})
t('finished game ignored', '6' not in w)
t('old game ignored', '7' not in w)
t('ms timestamp handled', w.get('8') == {'kind': 'game', 'game': 'fiskot'})
t('salon wins over game', w['2']['kind'] == 'salon')
t('viewer not listed', '1' not in w)
t('no salon object -> empty', HW.HomeWhere(Shop(None)).where(1) == {})

app = web.Application(); m.routes(app, h)
async def run():
    async with TestClient(TestServer(app)) as c:
        r = await c.get('/api/app/home/where', headers={'X-Uid': '1'}); d = await r.json()
        t('route answers ok', r.status == 200 and d.get('ok') is True and d['friends'].get('2', {}).get('code') == 'A')
        r = await c.get('/api/app/home/where', headers={'X-Uid': '4'}); d = await r.json()
        t('a person with no friends sees nothing', d['friends'] == {})
asyncio.run(run())
print('RULES_OK %d' % ok if not bad else 'RULES_FAIL %s' % ','.join(bad))
