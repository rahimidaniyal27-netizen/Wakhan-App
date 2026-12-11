"""Rules test for wakhan_saldoor (+ the salon-card hook) on a throw-away database and a fake salon (no real data)."""
import asyncio, json, sqlite3, time
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
from wakhan_me import MeError
import wakhan_salcard as SC
import wakhan_saldoor as SD

now = int(time.time())
db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wm70_cinema_gifts(op,room,sender,recipient,code,ts);
CREATE TABLE wka_room_rounds(id,code,answer,starts,ends);
CREATE TABLE wkg_matches(id,game,status,public,host,created,updated,version,payload);
CREATE TABLE wks_knocks(code TEXT NOT NULL,uid INTEGER NOT NULL,status TEXT NOT NULL,ts INTEGER NOT NULL,PRIMARY KEY(code,uid));
CREATE TABLE wks_members(code TEXT NOT NULL,uid INTEGER NOT NULL,via TEXT NOT NULL DEFAULT 'admit',ts INTEGER NOT NULL,PRIMARY KEY(code,uid));
CREATE TABLE room_hosts(code TEXT, uid INTEGER);
CREATE TABLE wka_room_favorites(uid INTEGER, code TEXT, ts INTEGER);''')
HALLS = {'OPEN1': (1, 'all', False, 'watching'), 'CLOS2': (2, 'closed', False, 'music'), 'FRND3': (3, 'friends', False, 'watching'),
         'FRND4': (4, 'friends', False, 'idle'), 'APPR5': (5, 'all', True, 'talking'), 'BAN66': (6, 'closed', False, 'idle')}
FRIENDS = {(4, 7), (2, 8)}
PRESENT = {'CLOS2': [21, 22]}
LIMIT = {'CLOS2': 3}
db.execute('INSERT INTO room_hosts VALUES("CLOS2",9)')
db.execute('INSERT INTO wka_room_favorites VALUES(7,"CLOS2",?)', (now,))
db.execute('INSERT INTO wka_room_favorites VALUES(8,"CLOS2",?)', (now,))
for u, t in ((7, now - 30), (8, now - 20), (10, now - 3600), (11, now - 10)):
    db.execute('INSERT INTO wks_knocks VALUES("CLOS2",?,"pending",?)', (u, t))
db.commit()


class Hall:
    def directory(self, viewer, q=''):
        return [{'code': c} for c, v in HALLS.items() if not (c == 'BAN66' and viewer == 7) and (not q or q.lower() in c.lower())]
    def info(self, code, viewer=None):
        h = HALLS.get(code)
        return {'owner_id': h[0], 'enter': h[1], 'configured': True, 'name': 'n' + code} if h else None
    def banned(self, owner, uid, kind): return owner == 6 and uid == 7


class Salon:
    KNOCK_TTL = 600
    n = {'CIN': {}, 'CV': {}, 'cbump': lambda c: None}
    hall = Hall()
    def has(self, t): return True
    def friend(self, a, b): return (int(a), int(b)) in FRIENDS or (int(b), int(a)) in FRIENDS
    def member(self, code, uid): return bool(db.execute('SELECT 1 FROM wks_members WHERE code=? AND uid=?', (code, uid)).fetchone())
    def admitted(self, code, uid): return False
    def setting(self, code): return {'approval': HALLS[code][2], 'limit': LIMIT.get(code, 8)}
    def room_ok(self, code): return code in HALLS
    def owner_of(self, code): return HALLS[code][0]
    def present(self, code): return PRESENT.get(code, [])
    def state(self, code): return None
    def code_of(self, v): return str(v or '').upper()
    def mine_code(self, uid): return next((c for c, h in HALLS.items() if h[0] == int(uid)), None)
    def person(self, uid, viewer=0): return {'id': uid, 'name': 'p%d' % uid}
    def visible(self, code, uid):
        o, e = HALLS[code][0], HALLS[code][1]
        return o == uid or self.member(code, uid) or (e == 'all') or (e == 'friends' and self.friend(o, uid))
    def row(self, code, uid, info=None): return {'code': code, 'name': code, 'status': HALLS[code][3], 'live': 1, 'owner': HALLS[code][0]}
    async def api_home(self, req, uid):
        return {'ok': True, 'mine': None, 'followed': [], 'joined': [], 'recent': []}
    async def api_discover(self, req, uid):
        f = req.query.get('f') or 'all'
        out = [self.row(c, uid) for c in HALLS if self.visible(c, uid) and c != 'BAN66']
        if f == 'watch':
            out = [r for r in out if r['status'] == 'watching']
        return web.json_response({'ok': True, 'items': out})


class Me:
    async def body(self, req): return await req.json()
    def slow(self, *a): pass


class Shop:
    def __init__(self): self.db, self.me, self.n = db, Me(), {}


def h(fn):
    async def handler(request):
        uid = request.headers.get('X-U')
        if not uid: return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        try: out = await fn(request, int(uid))
        except MeError as e:
            st = getattr(e, 'status', None) or (e.args[1] if len(e.args) > 1 and isinstance(e.args[1], int) else 400)
            return web.json_response({'ok': False, 'err': getattr(e, 'code', None) or (e.args[0] if e.args else 'x')}, status=st)
        return web.json_response(out) if isinstance(out, dict) else out
    return handler


async def main():
    salon, shop = Salon(), Shop()
    app = web.Application()
    app.router.add_get('/api/app/salon/home', h(salon.api_home))
    app.router.add_get('/api/app/salon/discover', h(salon.api_discover))
    shop.salcard = SC.SalonCards(shop); shop.salcard.init()
    shop.saldoor = SD.SalonDoor(shop); shop.saldoor.init()
    hooked = shop.salcard.hook(app)
    shop.saldoor.routes(app, h)
    R = {'hooked': hooked}
    async with TestClient(TestServer(app)) as c:
        async def get(p, u=None):
            r = await c.get(p, headers={'X-U': str(u)} if u else {}); return r.status, await r.json()
        async def post(p, u, b):
            r = await c.post(p, json=b, headers={'X-U': str(u)}); return r.status, await r.json()
        st, d = await get('/api/app/salon/discover?f=all&q=', 7)
        L = {x['code']: x.get('lock') for x in d['items']}
        R['discover'] = L
        R['ban_hidden'] = 'BAN66' not in L
        st, d = await get('/api/app/salon/discover?f=watch&q=', 7)
        R['watch'] = sorted(x['code'] for x in d['items'])
        st, d = await get('/api/app/salon/home', 7)
        R['home_followed'] = [(x['code'], x.get('lock')) for x in d['followed']]
        R['req_owner'] = (await get('/api/app/salon/requests', 2))[1]['n']
        st, rq = await get('/api/app/salon/requests', 9)
        R['req_admin'] = [rq['n'], sorted(x['uid'] for x in rq['items'])]
        R['req_tags'] = {str(x['uid']): [x['friend'], x['follows']] for x in rq['items']}
        st, rq = await get('/api/app/salon/requests', 7)
        R['req_nobody'] = [rq['manages'], rq['n']]
        R['answer_not_allowed'] = (await post('/api/app/salon/requests/answer', 7, {'code': 'CLOS2', 'uid': 8, 'ok': True}))[0]
        R['admin_admits'] = (await post('/api/app/salon/requests/answer', 9, {'code': 'CLOS2', 'uid': 7, 'ok': True}))[1]['done']
        R['now_member'] = salon.member('CLOS2', 7)
        R['expired'] = (await post('/api/app/salon/requests/answer', 2, {'code': 'CLOS2', 'uid': 10, 'ok': True}))[1]['done']
        PRESENT['CLOS2'] = [21, 22, 7]
        R['full'] = (await post('/api/app/salon/requests/answer', 2, {'code': 'CLOS2', 'uid': 11, 'ok': True}))[1]['done']
        R['reject_all'] = (await post('/api/app/salon/requests/answer', 2, {'code': 'CLOS2', 'all': True, 'ok': False}))[1]['done']
        R['left_after'] = (await get('/api/app/salon/requests', 2))[1]['n']
        st, d = await get('/api/app/salon/discover?f=all&q=', 7)
        R['member_unlocked'] = {x['code']: x.get('lock') for x in d['items']}.get('CLOS2', 'missing')
        R['no_login'] = (await c.get('/api/app/salon/requests')).status
    E = {'hooked': True, 'discover': {'OPEN1': None, 'CLOS2': 'invite', 'FRND3': 'friends', 'FRND4': None, 'APPR5': 'approval'},
         'ban_hidden': True, 'watch': ['FRND3', 'OPEN1'], 'home_followed': [['CLOS2', 'invite']], 'req_owner': 3,
         'req_admin': [3, [7, 8, 11]], 'req_tags': {'7': [False, True], '8': [True, True], '11': [False, False]}, 'req_nobody': [False, 0],
         'answer_not_allowed': 403, 'admin_admits': {'7': 'ok'}, 'now_member': True, 'expired': {'10': 'expired'}, 'full': {'11': 'full'},
         'reject_all': {'8': 'ok', '11': 'ok'}, 'left_after': 0, 'member_unlocked': None, 'no_login': 401}
    R = json.loads(json.dumps(R))
    bad = {k: [R.get(k), v] for k, v in E.items() if R.get(k) != v}
    print(('RULES_OK ' if not bad else 'RULES_FAIL %s ' % json.dumps(bad)) + json.dumps({'n': len(E)}))

asyncio.run(main())
