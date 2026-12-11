"""Rules test for wakhan_archshelf on a throw-away database and a fake archive (no real data)."""
import asyncio, json, sqlite3, time
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
import wakhan_archshelf as AS

P = AS.PERIOD
T0 = (int(time.time()) // P) * P + 3600          # one hour into a period
NOW = [T0]
AS.clock = lambda: NOW[0]
db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wks_titles(id TEXT PRIMARY KEY,kind TEXT NOT NULL,title TEXT NOT NULL,poster TEXT NOT NULL DEFAULT '',backdrop TEXT NOT NULL DEFAULT '',
 year INTEGER NOT NULL DEFAULT 0,descr TEXT NOT NULL DEFAULT '',genres TEXT NOT NULL DEFAULT '',cat TEXT NOT NULL DEFAULT '',score REAL NOT NULL DEFAULT 0,ts INTEGER NOT NULL,
 cover TEXT NOT NULL DEFAULT '', cover_ts INTEGER NOT NULL DEFAULT 0);
CREATE TABLE wks_progress(uid INTEGER NOT NULL,tid TEXT NOT NULL,ep TEXT NOT NULL DEFAULT '',pos INTEGER NOT NULL,dur INTEGER NOT NULL,ts INTEGER NOT NULL,PRIMARY KEY(uid,tid,ep));''')
def add(i, kind, score, ts, cover='c'):
    db.execute("INSERT INTO wks_titles(id,kind,title,poster,backdrop,score,ts,cover) VALUES(?,?,?,?,?,?,?,?)", ('T%02d' % i, kind, 't%d' % i, 'p', 'b', score, ts, cover))
for i in range(40):                               # old titles; score 40..1
    add(i, 'series' if i % 4 == 0 else 'film', 40 - i, T0 - 60 * 86400, '' if i == 1 else 'c')
db.commit()


class Archive:
    def card(self, tid):
        r = db.execute('SELECT id,kind,title,poster,backdrop,cover FROM wks_titles WHERE id=?', (tid,)).fetchone()
        return {'id': r[0], 'kind': r[1], 'title': r[2], 'poster': r[3], 'backdrop': r[4], 'cover': bool(r[5])} if r else None

    async def api_home(self, req, uid):
        page = int(req.query.get('page') or 0)
        out = {'ok': True, 'items': [self.card('T30')], 'more': True}
        if page == 0:
            out['featured'] = [self.card('T39')]
        return out


def h(fn):
    async def handler(req):
        r = await fn(req, 5)
        return r if isinstance(r, web.StreamResponse) else web.json_response(r)
    return handler


class Shop:
    pass


fails, n = [], 0
def ok(cond, what):
    global n
    n += 1
    if not cond:
        fails.append(what)

ids = lambda L: [c['id'] for c in L]

async def main():
    sh = Shop(); sh.db = db
    arch = Archive(); app = web.Application()
    S = AS.ArchiveShelves(sh); S.init()
    S.routes(app, h)
    ok(S.hooked is False, 'not hooked before the archive route exists')
    app.router.add_route('GET', '/api/app/cinema/home', h(arch.api_home))
    cl = TestClient(TestServer(app)); await cl.start_server()
    ok(S.hooked, 'hooked at startup')
    get = lambda q: cl.get('/api/app/cinema/home?' + q)
    j = await (await get('cat=all&page=0')).json()
    t1 = ids(j['top'])
    ok(j['ok'] and j['items'] and j['top_kind'] == 'top10', 'original answer kept + top10')
    ok(t1 == ['T00', 'T02', 'T03', 'T04', 'T05', 'T06', 'T07', 'T08', 'T09', 'T10'], 'first list: by score, real posters only (%s)' % t1)
    ok(ids(j['featured']) == t1[:5], 'featured = the first five, in order')
    ok(j['top_next'] == (T0 // P + 1) * P, 'top_next = next period')
    ok(not set(ids(j['fresh'])) & set(t1), 'fresh has none of the ten')
    j1 = await (await get('cat=all&page=1')).json()
    ok('top' not in j1 and ids(j1['featured'] if 'featured' in j1 else []) == [], 'page 1 unchanged')
    # same period: the list stays, even if scores change
    db.execute('UPDATE wks_titles SET score=99 WHERE id="T20"'); db.commit(); S.memo.clear(); NOW[0] = T0 + 2 * 86400
    j = await (await get('cat=all&page=0')).json()
    ok(ids(j['top']) == t1, 'kept for the whole 5 days')
    # next period: new arrivals come in (max 4), watched titles first, last ten go down
    NOW[0] = T0 + P
    for k in range(6):
        add(50 + k, 'film', 10 + k, T0 + P - 3600)
    for t in ('T25', 'T26'):
        for u in (1, 2, 3 if t == 'T26' else 2):
            db.execute('INSERT OR IGNORE INTO wks_progress VALUES(?,?,"",10,100,?)', (u, t, T0 + P - 7200))
    db.execute('INSERT INTO wks_progress VALUES(7,"T27","",10,100,?)', (T0 + P - 7200,))
    db.execute('INSERT INTO wks_progress VALUES(1,"T00","",10,100,?)', (T0 + P - 7200,)); db.execute('INSERT INTO wks_progress VALUES(2,"T00","",10,100,?)', (T0 + P - 7200,))
    db.commit(); S.memo.clear()
    j = await (await get('cat=all&page=0')).json()
    t2 = ids(j['top'])
    ok(t2[:2] == ['T26', 'T25'], 'most watched first (%s)' % t2)
    ok(t2[2:6] == ['T55', 'T54', 'T53', 'T52'], 'then up to 4 new arrivals, best first (%s)' % t2)
    ok(not set(t2) & set(t1), 'last ten do not come back (T00 was watched but was in the last list)')
    ok('T27' not in t2[:2], 'one viewer is not «most watched»')
    ok(t2[6:] == ['T20', 'T11', 'T12', 'T13'], 'then by score (%s)' % t2[6:])
    ok(ids(j['featured']) == t2[:5], 'featured follows the new list')
    # third period: the first list may come back, the second may not
    NOW[0] = T0 + 2 * P; S.memo.clear()
    j = await (await get('cat=all&page=0')).json(); t3 = ids(j['top'])
    ok(not set(t3) & set(t2) and 'T00' in t3, 'only the list just before is held back (%s)' % t3)
    # each chip has its own list
    j = await (await get('cat=series&page=0')).json()
    ok(j['top'] and all(c['kind'] == 'series' for c in j['top']), 'series chip: series only')
    ok(db.execute('SELECT COUNT(DISTINCT cat) FROM wkas_top').fetchone()[0] == 2, 'stored per chip')
    # a broken store never breaks the home
    S.db = None; S.memo.clear()
    j = await (await get('cat=film&page=0')).json()
    ok(j.get('ok') and j['items'], 'home works even if the shelves fail')
    await cl.close()
    app2 = web.Application(); app2.router.add_route('GET', '/api/app/cinema/home', h(arch.api_home))
    s2 = AS.ArchiveShelves(sh); s2.routes(app2, h); ok(s2.hooked and s2.archive is not None, 'hooked at once')
    s3 = AS.ArchiveShelves(sh); s3.routes(app2, h); ok(s3.hooked, 'not wrapped twice')

asyncio.run(main())
print(('RULES_OK ' if not fails else 'RULES_FAIL ') + json.dumps({'n': n, 'fails': fails}, ensure_ascii=False))
