# throw-away aiohttp app with a stand-in salon shaped like the real one (routes built the same way); no real data
import asyncio, json, sqlite3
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
class Salon:
    def __init__(self, me): self.me, self.inserted = me, []
    def target(self, x): return int(x)
    async def api_invite(self, req, uid):
        if req.method == 'GET':
            return {'ok': True, 'code': 'abc', 'friends': [{'id': 2, 'name': 'a'}, {'id': 3, 'name': 'b'}]}
        b = await req.json()
        t = self.target(b.get('uid'))
        self.inserted.append(t)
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
    si = SI.SalonInvites(shop); si.init(); si.routes(app, handler)     # before the salon routes: the start-up hook must catch them
    salon = Salon(me); salon.routes(app)
    out = {}
    async with TestClient(TestServer(app)) as cl:
        out['hooked'] = si.hooked
        r = await cl.post('/api/app/me/salon_invites', json={'v': 'none'}, headers={'X-U': '3'}); out['set_none'] = (await r.json())['v']
        r = await cl.get('/api/app/salon/invite?code=abc', headers={'X-U': '1'}); out['list'] = [f['id'] for f in (await r.json())['friends']]
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 3}, headers={'X-U': '1'}); out['invite_closed'] = [r.status, (await r.json()).get('err')]
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 2}, headers={'X-U': '1'}); out['invite_open'] = r.status
        r = await cl.post('/api/app/salon/kick', json={'code': 'abc', 'uid': 3}, headers={'X-U': '1'}); out['kick_untouched'] = (await r.json()).get('t')
        r = await cl.post('/api/app/me/salon_invites', json={'v': 'friends'}, headers={'X-U': '3'})
        r = await cl.post('/api/app/salon/invite', json={'code': 'abc', 'uid': 3}, headers={'X-U': '1'}); out['invite_reopened'] = r.status
        r = await cl.post('/api/app/me/salon_invites', json={'v': 'x'}, headers={'X-U': '3'}); out['bad'] = r.status
        out['inserted'] = salon.inserted
    print(json.dumps(out))

asyncio.run(main())
