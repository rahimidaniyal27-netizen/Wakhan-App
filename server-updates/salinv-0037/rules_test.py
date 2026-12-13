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
            st = 410 if getattr(e, 'status', 0) == 410 else 403
            return web.json_response({'ok': False, 'err': str(e.args[0])}, status=st)
        return web.json_response(out)
    return w

class Me: pass
class Hall:
    def allowed(self, code, uid, what): return None if code == 'ABC' else 'hall_closed'
    def info(self, code, uid): return {'name': 'Room ' + code, 'photo': None, 'owner_id': 1} if code in ('ABC', 'DEF') else None
class Salon:
    def __init__(self, me): self.me, self.inserted, self.hall, self.live_ = me, [], Hall(), {'ABC': [1, 5], 'DEF': []}
    def target(self, x): return int(x)
    def code_of(self, v): return str(v or '').upper()
    def room_ok(self, c): return c in ('ABC', 'DEF')
    def present(self, c): return list(self.live_.get(c, []))
    def person(self, u, viewer=0): return {'name': 'P%d' % u, 'avatar': '/ava/%d' % u}
    def friend(self, a, b): return True
    def is_owner(self, c, u): return int(u) == 1
    def visible(self, c, v, info=None): return True
    def live(self, c): return (len(self.live_.get(c, [])), 'film', 'Kabul Nights')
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
    shop.db.execute('CREATE TABLE wks_members(code TEXT NOT NULL, uid INTEGER NOT NULL, via TEXT NOT NULL DEFAULT \'admit\', ts INTEGER NOT NULL, PRIMARY KEY(code, uid))')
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
        salon.live_['ABC'].append(2)                                   # now inside → no banner
        out['rx_inside'] = len((await (await cl.get('/api/app/salon/invites/rx', headers=H(2))).json())['items'])
        salon.live_['ABC'].remove(2)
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
        # ---- v3: invite links
        j = await (await cl.get('/api/app/salon/link?code=abc', headers=H(1))).json(); t1 = j['token']
        out['link_first'] = [j['life'], j['max'], j['uses'], j['joined'], j['url'].endswith('/join/' + t1), j['state']]
        j2 = await (await cl.get('/api/app/salon/link?code=abc', headers=H(1))).json(); out['link_same'] = j2['token'] == t1
        j = await (await cl.post('/api/app/salon/link', json={'code': 'abc', 'life': '1h', 'max': 1}, headers=H(1))).json(); t2 = j['token']
        out['link_new'] = [t2 != t1, j['life'], j['max'], j['expires'] > time.time() + 3500]
        r = await cl.post('/api/app/salon/link/use', json={'token': t1}, headers=H(5)); out['use_old'] = [r.status, (await r.json()).get('err')]
        r = await cl.post('/api/app/salon/link/use', json={'token': t2}, headers=H(5)); j = await r.json(); out['use_ok'] = [j.get('code'), j.get('granted')]
        out['member'] = list(shop.db.execute('SELECT via FROM wks_members WHERE code=? AND uid=5', ('ABC',)).fetchone() or [])
        r = await cl.post('/api/app/salon/link/use', json={'token': t2}, headers=H(5)); out['use_again'] = r.status
        r = await cl.post('/api/app/salon/link/use', json={'token': t2}, headers=H(6)); out['use_full'] = [r.status, (await r.json()).get('err')]
        j = await (await cl.get('/api/app/salon/link?code=abc', headers=H(1))).json(); out['counts'] = [j['uses'], j['joined'], j['state']]
        r = await cl.post('/api/app/salon/link', json={'code': 'abc', 'life': '2h', 'max': 1}, headers=H(1)); out['bad_life'] = r.status
        r = await cl.post('/api/app/salon/link', json={'code': 'abc', 'life': '1d', 'max': 7}, headers=H(1)); out['bad_max'] = r.status
        j = await (await cl.post('/api/app/salon/link', json={'code': 'abc', 'life': 'never', 'max': 0}, headers=H(4))).json(); t4 = j['token']
        r = await cl.post('/api/app/salon/link/use', json={'token': t4}, headers=H(8)); j = await r.json(); out['not_owner_link'] = [j.get('granted'), shop.db.execute('SELECT 1 FROM wks_members WHERE uid=8').fetchone()]
        shop.db.execute('UPDATE wkp_salon_links SET expires=? WHERE token=?', (int(time.time()) - 5, t4)); shop.db.commit()
        r = await cl.post('/api/app/salon/link/use', json={'token': t4}, headers=H(9)); out['use_expired'] = [r.status, (await r.json()).get('err')]
        r = await cl.post('/api/app/salon/link/use', json={'token': 'nope'}, headers=H(9)); out['use_gone'] = (await r.json()).get('err')
        r = await cl.get('/join/' + t2); txt = await r.text(); out['page_full'] = [r.status, 'بلیط‌های این دعوت تمام شده است' in txt, 'Room ABC' in txt]
        j = await (await cl.post('/api/app/salon/link', json={'code': 'abc', 'life': '7d', 'max': 0}, headers=H(1))).json(); t5 = j['token']
        r = await cl.get('/join/' + t5); txt = await r.text(); out['page_ok'] = [r.status, ('wakhan://room/ABC?i=' + t5) in txt, '/download/Wakhan.apk' in txt, 'P1</b> تو را به این اتاق دعوت کرد' in txt, 'در حال پخش: Kabul Nights' in txt, 'P5' in txt]
        j = await (await cl.get('/api/app/salon/link?code=abc', headers=H(1))).json(); out['room_info'] = [j['room']['now'], [p['id'] for p in j['room']['people']], [p['id'] for p in j['joiners']]]
        r = await cl.get('/api/app/salon/link?code=zzz', headers=H(1)); out['link_bad_room'] = r.status
        out['inserted'] = salon.inserted
    exp = {'hooked': True, 'set_none': 'none', 'list': [[2, False, False], [3, True, False]], 'invite_closed': [403, 'privacy'], 'invite_open': 200,
           'invite_bad': 403, 'kick_untouched': 3, 'log': [['ABC', 1, 2, 0], ['DEF', 1, 2, 0]], 'rx': [['ABC', 2, 1, 'P1']], 'rx_other': 0, 'rx_inside': 0,
           'dismiss_other': 200, 'rx_still': 1, 'rx_dismissed': 0, 'rx_old': 0, 'rx_bad': 403, 'invite_reopened': 200, 'list2': [False, False],
           'inserted': [['ABC', 2], ['DEF', 2], ['ABC', 3]],
           'link_first': ['never', 0, 0, 0, True, 'ok'], 'link_same': True, 'link_new': [True, '1h', 1, True], 'use_old': [410, 'link_gone'], 'use_ok': ['ABC', True],
           'member': ['link'], 'use_again': 200, 'use_full': [410, 'link_full'], 'counts': [1, 1, 'full'], 'bad_life': 403, 'bad_max': 403,
           'not_owner_link': [False, None], 'use_expired': [410, 'link_expired'], 'use_gone': 'link_gone', 'page_full': [200, True, True], 'page_ok': [200, True, True, True, True, True], 'room_info': ['Kabul Nights', [1, 5], [5]],
           'link_bad_room': 403}
    out['inserted'] = [list(x) for x in out['inserted']]
    for k, v in exp.items():
        if out.get(k) != v:
            bad.append('%s=%r (want %r)' % (k, out.get(k), v))
    print(json.dumps(out, ensure_ascii=False))
    print(('RULES_OK %d' % len(exp)) if not bad else 'RULES_FAIL ' + '; '.join(bad))

asyncio.run(main())
