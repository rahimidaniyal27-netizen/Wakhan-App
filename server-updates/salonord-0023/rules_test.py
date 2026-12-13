"""Rules test for wakhan_salonorder on a throw-away database and a fake salon (no real data, no network)."""
import asyncio, json, sqlite3, time, types
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
import wakhan_salonorder as SO

db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE rooms(code TEXT, owner INTEGER, ts INTEGER);
CREATE TABLE wks_roles(code TEXT, uid INTEGER, role TEXT, ts INTEGER);
CREATE TABLE room_hosts(room TEXT, uid INTEGER);''')
db.executemany('INSERT INTO rooms VALUES(?,?,?)', [('A', 1, 0), ('B', 2, 0)])
db.execute("INSERT INTO wks_roles VALUES('A', 3, 'admin', 0)")
db.execute("INSERT INTO room_hosts VALUES('A', 4)")
db.commit()


class Hall:
    def info(self, code, viewer): return {'name': code} if code in ('A', 'B') else None


class Hall51:
    closed = set()
    def __init__(self):
        def allowed(code, uid, what):
            if what == 'chat' and (code, uid) in Hall51.closed:
                return 'salon_chat_off'
            return None
        allowed.wks = True
        self.allowed = allowed


H51 = Hall51()


class Salon:
    hall = Hall()
    n = {'CIN': {'r:A': {'seats': [{'id': 1}, {'id': 5}]}}, 'CV': {'r:A': {'m': {'6': {}, '7': {}}}}, 'WM_HALL51': H51}
    closed = Hall51.closed
    def visible(self, code, viewer, info=None): return True
    def person(self, uid, viewer): return {'id': uid, 'name': 'P%d' % uid}
    def q(self, sql, *a): return db.execute(sql, a).fetchall()
    def gate(self, code, uid, what='chat'): return H51.allowed(code, uid, what)


class Shop:
    def __init__(self): self.db, self.salcard = db, types.SimpleNamespace(salon=Salon())


ok, bad = 0, []
def check(name, cond):
    global ok
    if cond: ok += 1
    else: bad.append(name)

shop = Shop(); m = SO.SalonOrder(shop); m.init(); m.hook()
S = shop.salcard.salon
check('hall check wrapped once, salon mark kept', m.done.get('gate') == 'hall51.allowed' and H51.allowed.wko and H51.allowed.wks and (m.hook() or True) and H51.allowed.wko)
def send(code, uid, text):
    tok = SO.CUR.set(text)
    try: return S.gate(code, uid, 'chat')
    finally: SO.CUR.reset(tok)
check('plain message passes', send('A', 5, 'سلام') is None)
check('old close-chat still wins', (S.closed.add(('A', 6)) or send('A', 6, 'x')) == 'salon_chat_off')
db.execute("INSERT INTO so_rules VALUES('A', ?, 0)", (json.dumps({'words': ['تبلیغ', 'spam'], 'auto': 600, 'slow': 5, 'links': 'team', 'newbie': 0}),)); db.commit(); m.cache.clear()
check('banned word hidden', send('A', 7, 'این یک تبليغ است') == 'order_word')
check('auto mute after a banned word', m.timeout_until('A', 7) > time.time() + 500 and send('A', 7, 'hi') == 'order_muted')
check('muted shows even without text (state)', S.gate('A', 7, 'chat') == 'order_muted')
check('spaced word caught', send('A', 5, 's p a m now') == 'order_word')
m.set_timeout('A', 5, 0, 1, 'hand')
check('owner never limited', send('A', 1, 'spam https://x.com') is None)
check('admin not limited by rules', send('A', 3, 'spam www.x.com') is None)
check('helper not limited by rules', send('A', 4, 'spam') is None)
check('link blocked for others', send('A', 8, 'see t.me/abc') == 'order_link')
check('first message ok', send('A', 9, 'one') is None)
check('slow chat', send('A', 9, 'two') == 'slow')
m.last[('A', 9)] -= 6
check('slow chat passes after the wait', send('A', 9, 'three') is None)
db.execute("UPDATE so_rules SET rules=? WHERE code='A'", (json.dumps({'newbie': 120}),)); db.commit(); m.cache.clear()
m.tick()
check('people present are seen', ('A', 5) in m.seen)
check('newcomer waits', send('A', 5, 'hi') == 'order_new')
m.seen[('A', 5)] -= 130
check('newcomer can write after 2 minutes', send('A', 5, 'hi') is None)
db.execute("UPDATE so_rules SET rules=? WHERE code='A'", (json.dumps({'on': False, 'words': ['spam']}),)); db.commit(); m.cache.clear()
check('guard off: words not checked', send('A', 8, 'spam') is None)
m.set_timeout('A', 8, 300, 1, 'hand')
check('guard off: timeout still applies', send('A', 8, 'hi') == 'order_muted')
check('rules clean', SO.clean_rules({}, {'auto': 7, 'slow': 3, 'links': 'x', 'newbie': 5, 'words': [' Spam ', 'spam', 'تبليغ']}) == {**SO.DEF, 'slow': 3, 'newbie': 120, 'words': ['spam', 'تبلیغ']})
m.set_timeout('A', 6, -1, 1, 'hand'); Salon.n['CIN'].pop('r:A'); Salon.n['CV'].pop('r:A'); m.tick()
check('«until the salon empties» clears when empty', m.timeout_until('A', 6) == 0 and m.timeout_until('A', 8) > 0)
Salon.n['CIN']['r:A'] = {'seats': [{'id': 1}]}


def handler(fn):
    async def run(req):
        req['u'] = {'id': int(req.headers.get('X-U', 0))}
        return web.json_response(await fn(req, req['u']['id']))
    return run


async def api():
    app = web.Application()
    m.routes(app, handler)
    async def hall(req):
        b = await req.json()
        e = S.gate(b.get('room'), int(req.headers.get('X-U', 0)), 'chat')
        return web.json_response({'ok': False, 'err': e} if e else {'ok': True})
    async def kick(req):
        req['u'] = {'id': int(req.headers.get('X-U', 0))}
        await req.json()
        return web.json_response({'ok': True})
    app.router.add_post('/api/v70/hall', hall)
    app.router.add_post('/api/app/salon/kick', kick)
    c = TestClient(TestServer(app)); await c.start_server()
    try:
        r = await (await c.get('/api/app/salon/order?code=A', headers={'X-U': '9'})).json()
        check('member sees no words, no log', r['ok'] and r['manage'] is False and 'words' not in r['rules'] and 'log' not in r)
        r = await (await c.post('/api/app/salon/order', json={'code': 'A', 'on': True, 'words': ['spam'], 'slow': 0}, headers={'X-U': '9'})).json()
        check('member cannot change rules', r.get('err') == 'forbidden')
        r = await (await c.post('/api/app/salon/order', json={'code': 'A', 'on': True, 'words': ['spam'], 'slow': 0, 'auto': 0}, headers={'X-U': '3'})).json()
        check('admin changes rules', r['ok'] and r['rules']['words'] == ['spam'])
        r = await (await c.post('/api/v70/hall', json={'room': 'A', 'text': 'buy SPAM'}, headers={'X-U': '9'})).json()
        check('middleware passes the text to the gate', r.get('err') == 'order_word')
        r = await (await c.post('/api/v70/hall', json={'room': 'A', 'text': 'hello'}, headers={'X-U': '9'})).json()
        check('clean text sent', r.get('ok') is True)
        r = await (await c.post('/api/app/salon/order/timeout', json={'code': 'A', 'uid': 3, 'secs': 600}, headers={'X-U': '3'})).json()
        check('admin cannot mute self/admin', r.get('err') == 'forbidden')
        r = await (await c.post('/api/app/salon/order/timeout', json={'code': 'A', 'uid': 1, 'secs': 600}, headers={'X-U': '3'})).json()
        check('nobody mutes the owner', r.get('err') == 'forbidden')
        r = await (await c.post('/api/app/salon/order/timeout', json={'code': 'A', 'uid': 9, 'secs': 600}, headers={'X-U': '3'})).json()
        check('admin mutes a member', r['ok'] and r['until'] > time.time() + 500)
        r = await (await c.post('/api/v70/hall', json={'room': 'A', 'text': 'hello'}, headers={'X-U': '9'})).json()
        check('muted member cannot send', r.get('err') == 'order_muted')
        r = await (await c.post('/api/app/salon/order/timeout', json={'code': 'A', 'uid': 9, 'secs': 7}, headers={'X-U': '1'})).json()
        check('odd duration refused', r.get('err') == 'bad_input')
        await c.post('/api/app/salon/kick', json={'code': 'A', 'uid': 7}, headers={'X-U': '1'})
        r = await (await c.get('/api/app/salon/order?code=A', headers={'X-U': '1'})).json()
        kinds = [g['kind'] for g in r['log']]
        r = await (await c.get('/api/app/salon/order?code=A', headers={'X-U': '1'})).json()
        check('owner sees log with names', r['manage'] and 'kick' in kinds and 'timeout' in kinds and 'rules' in kinds and r['log'][0]['actor']['name'] == 'P1')
        check('timeouts listed for managers', '9' in r['timeouts'])
        r = await (await c.post('/api/app/salon/order/gain', json={'code': 'A', 'uid': 9, 'gain': 80}, headers={'X-U': '3'})).json()
        check('admin sets a voice gain', r.get('ok') and r['gain'] == 80)
        r = await (await c.post('/api/app/salon/order/gain', json={'code': 'A', 'uid': 1, 'gain': 80}, headers={'X-U': '3'})).json()
        check('nobody changes the owner voice', r.get('err') == 'forbidden')
        r = await (await c.post('/api/app/salon/order/gain', json={'code': 'A', 'uid': 9, 'gain': 200}, headers={'X-U': '1'})).json()
        check('gain range 50-150', r.get('err') == 'bad_input')
        r = await (await c.post('/api/app/salon/order/gain', json={'code': 'A', 'uid': 9, 'gain': 80}, headers={'X-U': '9'})).json()
        check('member cannot set gains', r.get('err') == 'forbidden')
        r = await (await c.get('/api/app/salon/order?code=A', headers={'X-U': '7'})).json()
        check('every listener reads gains', r.get('gains') == {'9': 80})
        r = await (await c.get('/api/app/salon/order?code=A', headers={'X-U': '1'})).json()
        check('stats counted', r['stats']['hidden'] >= 1 and r['stats']['muted'] >= 1)
    finally:
        await c.close()

asyncio.run(api())
print('RULES_OK %d' % ok if not bad else 'RULES_FAIL %d ok, failed: %s' % (ok, ', '.join(bad)))
