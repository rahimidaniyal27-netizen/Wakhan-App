# throw-away aiohttp app with a stand-in salon shaped like the real one (routes built the same way); no real data
import asyncio, json, sqlite3, time
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from wakhan_me import MeError
import wakhan_salinv as SI

def handler(fn):
    async def w(req):
        try:
            out = await fn(req, int(req.headers.get('X-U', '1')))
        except MeError as e:
            return web.json_response({'ok': False, 'err': str(e.args[0])}, status=403)
        return web.json_response(out)
    return w

class Me: pass
class Hall:
    def info(self, code, uid): return {'name': 'Room ' + code, 'photo': None, 'owner_id': 1} if code in ('ABC', 'DEF') else None
class Salon:
    def __init__(self, me): self.me, self.inserted, self.hall, self.live = me, [], Hall(), {'ABC': [1, 5], 'DEF': []}
    def target(self, x): return int(x)
    def code_of(self, v): return str(v or '').upper()
    def room_ok(self, c): return c in ('ABC', 'DEF')
    def present(self, c): return list(self.live.get(c, []))
    def person(self, u, viewer=0): return {'name': 'P%d' % u, 'avatar': '/ava/%d' % u}
    def friend(self, a, b): return True
    async def api_invite(self, req, uid):
        if req.method == 'GET':
            return {'ok': True, 'code': 'ABC', 'friends': [{'id': 2, 'name': 'a', 'invited': False}, {'id': 3, 'name': 'b', 'invited': True}]}
        b = await req.json()
        code = self.code_of(b.get('code'))
        if not self.room_ok(code):
            raise MeError('not_found')
        t = self.target(b.get('uid'))
        if not self.friend(uid, t):
            raise MeError('not_friends')
        self.inserted.append((code, t))
        return {'ok': True}
    async def api_kick(self, req, uid):
        b = await req.json()
        return {'ok': True, 't': self.target(b.get('uid'))}
    def routes(self, app):
        h = self.me.handler
        for verb, path, fn in (('GET', 'invite', self.api_invite), ('POST', 'invite', self.api_invite), ('POST', 'kick', self.api_kick)):
            app.router.add_route(verb, '/api/app/salon/' + path, h(fn))

async def main():
    me = Me(); me.handler = handler
    class Shop: pass
    shop = Shop(); shop.db = sqlite3.connect(':memory:'); shop.n = {}; shop.me = me
    app = web.Application()
    si = SI.SalonInvites(shop); si.init(); si.routes(app, handler)
    salon = Salon(me); salon.routes(app)
    out, bad = {}, []
    async with TestClient(TestServer(app)) as cl:
        H = lambda u: {'X-U': str(u)}
        out['hooked'] = si.hooked
        r = await cl.post('/api/app/me/salon_invites', json={'v': 'none'}, headers=H(3)); out['set_none'] = (await r.json())['v']
        r = await cl.get('/api/app/salon/invite?code=abc', headers=H(1)); fr = (await r.json())['friends']
        out['list'] = [[f['id'], bool(f.get('closed')), f.get('invited')] for f in fr]
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 3}, headers=H(1)); out['invite_closed'] = [r.status, (await r.json()).get('err')]
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 2}, headers=H(1)); out['invite_open'] = r.status
        r = await cl.post('/api/app/salon/invite', json={'code': 'def', 'uid': 2}, headers=H(1))      # DEF is not live
        r = await cl.post('/api/app/salon/invite', json={'code': 'zzz', 'uid': 2}, headers=H(1)); out['invite_bad'] = r.status
        r = await cl.post('/api/app/salon/kick', json={'code': 'abc', 'uid': 3}, headers=H(1)); out['kick_untouched'] = (await r.json()).get('t')
        out['log'] = [list(x) for x in shop.db.execute('SELECT code,src,dst,seen FROM wkp_salon_invlog ORDER BY id').fetchall()]
        r = await cl.get('/api/app/salon/invites/rx', headers=H(2)); j = await r.json(); it = j['items']
        out['rx'] = [[x['code'], x['present'], x['from']['id'], x['from']['name']] for x in it]
        out['rx_other'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(7))).json())['items'])
        salon.live['ABC'].append(2)                                   # now inside → no banner
        out['rx_inside'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(2))).json())['items'])
        salon.live['ABC'].remove(2)
        r = await cl.post('/api/app/salon/invites/rx', json={'id': it[0]['id']}, headers=H(7)); out['dismiss_other'] = r.status
        out['rx_still'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(2))).json())['items'])
        r = await cl.post('/api/app/salon/invites/rx', json={'id': it[0]['id']}, headers=H(2))
        out['rx_dismissed'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(2))).json())['items'])
        shop.db.execute('UPDATE wkp_salon_invlog SET seen=0, ts=?', (int(time.time()) - 4 * 3600,)); shop.db.commit()
        out['rx_old'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(2))).json())['items'])
        r = await cl.post('/api/app/salon/invites/rx', json={'id': 'x'}, headers=H(2)); out['rx_bad'] = r.status
        r = await cl.post('/api/app/me/salon_invites', json={'v': 'friends'}, headers=H(3))
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 3}, headers=H(1)); out['invite_reopened'] = r.status
        r = await cl.get('/api/app/salon/invite?code=abc', headers=H(1)); out['list2'] = [bool(f.get('closed')) for f in (await r.json())['friends']]
        out['inserted'] = salon.inserted
    exp = {'hooked': True, 'set_none': 'none', 'list': [[2, False, False], [3, True, False]], 'invite_closed': [403, 'privacy'], 'invite_open': 200,
           'invite_bad': 403, 'kick_untouched': 3, 'log': [['ABC', 1, 2, 0], ['DEF', 1, 2, 0]], 'rx': [['ABC', 2, 1, 'P1']], 'rx_other': 0, 'rx_inside': 0,
           'dismiss_other': 200, 'rx_still': 1, 'rx_dismissed': 0, 'rx_old': 0, 'rx_bad': 403, 'invite_reopened': 200, 'list2': [False, False],
           'inserted': [['ABC', 2], ['DEF', 2], ['ABC', 3]]}
    out['inserted'] = [list(x) for x in out['inserted']]
    for k, v in exp.items():
        if out.get(k) != v:
            bad.append('%s=%r (want %r)' % (k, out.get(k), v))
    print(json.dumps(out, ensure_ascii=False))
    print(('RULES_OK %d' % len(exp)) if not bad else 'RULES_FAIL ' + '; '.join(bad))

asyncio.run(main())
