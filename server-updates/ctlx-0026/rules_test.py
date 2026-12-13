# throw-away aiohttp app with a stand-in control object shaped like wakhan_control.Control (same handler flow); no real data
import asyncio, json, sqlite3, time, sys
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import wakhan_ctlx as CX

OWNER = 1
RANK = {'helper': 1, 'admin': 2, 'senior_admin': 3, 'owner': 9}

class CtlError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code); self.code, self.status = code, status

class App:
    @staticmethod
    def J(d, status=200): return web.json_response(d, status=status)

def auth(fn):
    async def w(req):
        u = req.headers.get('X-U')
        if not u: return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        req['u'] = {'id': int(u)}
        return await fn(req)
    return w

class Com:
    def __init__(self): self.sent = []
    def send_dm(self, uid, body): self.sent.append(uid); return {'ok': True}

class Control:
    def __init__(self, db, pin_for):
        self.db, self.app, self.n, self._pf = db, App(), {'auth': auth, 'WM_COMMUNITY70': Com()}, pin_for
        self.roles = {2: 'senior_admin', 3: 'admin', 4: 'helper'}
    def owner(self): return OWNER
    def role(self, uid): return 'owner' if uid == OWNER else self.roles.get(uid)
    def perms(self, uid):
        r = self.role(uid)
        return ['users.read', 'users.moderate'] if r in ('owner', 'senior_admin', 'admin') else (['users.read'] if r else [])
    def need(self, uid, p):
        if p not in self.perms(uid): raise CtlError('forbidden', 403)
    def pin_for(self): return self._pf
    def check_pin(self, uid, pin):
        if pin != '1234': raise CtlError('pin_wrong', 403)
    def slow(self, uid): pass
    def audit(self, actor, action, target=None, **d):
        self.db.execute('INSERT INTO wctl_audit(actor, action, target, detail, ts) VALUES(?,?,?,?,?)', (actor, action, target, json.dumps(d), int(time.time())))
    def find(self, q):
        q = str(q or '').lstrip('@')
        return int(q) if q.isdigit() and int(q) < 100 else None
    def target(self, v):
        t = self.find(v)
        if not t: raise CtlError('user_not_found', 404)
        return t
    def guard(self, uid, t):
        if t == OWNER or t == uid or RANK.get(self.role(t) or '', 0) >= RANK[self.role(uid)]: raise CtlError('not_allowed', 403)
    def reason(self, b, need=True):
        r = ' '.join(str(b.get('reason') or '').split())[:200]
        if need and len(r) < 3: raise CtlError('reason_needed')
        return r
    def short(self, uid): return {'uid': uid, 'name': 'P%d' % uid, 'avatar': None, 'username': 'u%d' % uid}
    def person(self, uid, viewer=None):
        b = self.db.execute('SELECT until FROM wctl_blocks WHERE uid=?', (uid,)).fetchone()
        l = self.db.execute('SELECT until FROM wctl_limits WHERE uid=?', (uid,)).fetchone()
        return dict(self.short(uid), state='blocked' if b else ('limited' if l else 'active'), blocked={'until': b[0]} if b else None, limited={'until': l[0]} if l else None)
    def handler(self, fn, perm=None, pin=None):
        async def run(req):
            try:
                uid = int(req['u']['id'])
                if not self.role(uid): raise CtlError('forbidden', 403)
                b = await req.json() if req.method == 'POST' else {}
                if perm: self.need(uid, perm)
                p = pin if pin is not None else perm
                if req.method == 'POST' and p in self.pin_for(): self.check_pin(uid, str(b.get('pin') or ''))
                return self.app.J(await fn(req, uid, b))
            except CtlError as e:
                return self.app.J({'ok': False, 'err': e.code}, e.status)
            except Exception as e:
                code = getattr(e, 'code', None)
                if code: return self.app.J({'ok': False, 'err': code}, getattr(e, 'status', 400))
                raise
        return self.n['auth'](run)
    async def api_me(self, req, uid, b): return {'ok': True, 'role': self.role(uid)}
    def routes(self, app):
        app.router.add_get('/api/ctl/me', self.handler(self.api_me))

async def main():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.isolation_level = ''
    db.executescript('''CREATE TABLE wctl_audit(id INTEGER PRIMARY KEY AUTOINCREMENT, actor INTEGER, action TEXT, target INTEGER, detail TEXT, ts INTEGER);
      CREATE TABLE wctl_blocks(uid INTEGER PRIMARY KEY, actor INTEGER NOT NULL, reason TEXT NOT NULL, ts INTEGER NOT NULL, until INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE wctl_limits(uid INTEGER PRIMARY KEY, actor INTEGER NOT NULL, reason TEXT NOT NULL, until INTEGER NOT NULL, ts INTEGER NOT NULL);
      CREATE TABLE wctl_roles(uid INTEGER PRIMARY KEY, role TEXT, actor INTEGER, ts INTEGER, extra TEXT DEFAULT '[]', until INTEGER DEFAULT 0);
      CREATE TABLE wka_accounts(uid INTEGER PRIMARY KEY, blocked INTEGER DEFAULT 0);
      CREATE TABLE wka_sessions(sid TEXT PRIMARY KEY, uid INTEGER, ts INTEGER, seen INTEGER);
      CREATE TABLE wka_reports(id INTEGER PRIMARY KEY, reporter INTEGER, target INTEGER, reason TEXT, ts INTEGER, done INTEGER DEFAULT 0);
      CREATE TABLE wme_gifts(op INTEGER PRIMARY KEY, sender INTEGER, recipient INTEGER, gift TEXT, ts INTEGER);''')
    now = int(time.time())
    for u in range(1, 11): db.execute('INSERT INTO wka_accounts(uid) VALUES(?)', (u,))
    db.execute("INSERT INTO wka_sessions VALUES('a',5,?,?)", (now, now - 30)); db.execute("INSERT INTO wka_sessions VALUES('b',6,?,?)", (now, now - 4000))
    db.execute("INSERT INTO wka_reports(reporter,target,reason,ts) VALUES(5,6,'spam',?)", (now,)); db.execute("INSERT INTO wme_gifts VALUES(1,5,6,'rose',?)", (now,))
    db.commit()
    ctl = Control(db, ['coins.grant'])
    class Shop: pass
    shop = Shop(); shop.db = db
    app = web.Application()
    cx = CX.CtlX(shop); cx.init(); cx.routes(app)            # registered before the control routes, like the real start-up
    ctl.routes(app)
    async def chat_send(req): return web.json_response({'ok': True, 'sent': True})
    async def hall(req):
        b = await req.json(); return web.json_response({'ok': True, 'text': b.get('text')})
    app.router.add_post('/api/app/chat/{part}', auth(chat_send)); app.router.add_post('/api/v70/hall', auth(hall))
    out, bad = {}, []
    async with TestClient(TestServer(app)) as cl:
        H = lambda u: {'X-U': str(u)}
        async def g(p, u): r = await cl.get(p, headers=H(u)); return r.status, await r.json()
        async def p(path, u, b): r = await cl.post(path, json=b, headers=H(u)); return r.status, await r.json()
        out['hooked'] = cx.hooked; out['guarded'] = cx.guarded
        s, j = await g('/api/ctlx/counts', 3); out['counts'] = j
        s, j = await g('/api/ctlx/counts', 7); out['counts_normal'] = (s, j.get('err'))
        s, j = await p('/api/ctlx/strike', 4, {'uid': 6, 'reason': 'spam spam'}); out['strike_helper'] = j.get('err')
        s, j = await p('/api/ctlx/strike', 3, {'uid': 1, 'reason': 'xxx'}); out['strike_owner'] = j.get('err')
        s, j = await p('/api/ctlx/strike', 3, {'uid': 2, 'reason': 'xxx'}); out['strike_higher'] = j.get('err')
        s, j = await p('/api/ctlx/strike', 3, {'uid': 6, 'reason': 'x'}); out['strike_noreason'] = j.get('err')
        r1 = (await p('/api/ctlx/strike', 3, {'uid': 6, 'reason': 'insult one'}))[1]
        r2 = (await p('/api/ctlx/strike', 3, {'uid': 6, 'reason': 'insult two'}))[1]
        lim = db.execute('SELECT until FROM wctl_limits WHERE uid=6').fetchone()
        r3 = (await p('/api/ctlx/strike', 3, {'uid': 6, 'reason': 'insult three'}))[1]
        blk = db.execute('SELECT until FROM wctl_blocks WHERE uid=6').fetchone(); acc = db.execute('SELECT blocked FROM wka_accounts WHERE uid=6').fetchone()[0]
        ses = db.execute('SELECT count(*) FROM wka_sessions WHERE uid=6').fetchone()[0]
        out['ladder'] = [(r1['n'], r1['applied']), (r2['n'], r2['applied']), (r3['n'], r3['applied']), bool(lim and lim[0] > now + 2 * 86400), blk, acc, ses]
        s, j = await p('/api/ctlx/mute', 3, {'uid': 5, 'hours': 24, 'reason': 'loud talk'}); out['mute'] = j.get('ok')
        s1, j1 = await p('/api/app/chat/send', 5, {'text': 'hi'}); s2, j2 = await p('/api/v70/hall', 5, {'room': 'A', 'text': 'hi'})
        s3, j3 = await p('/api/v70/hall', 5, {'room': 'A', 'action': 'seen'}); s4, j4 = await p('/api/app/chat/send', 7, {'text': 'hi'})
        s5, j5 = await p('/api/app/chat/send', 0, {'text': 'hi'}) if False else (0, {})
        r = await cl.post('/api/app/chat/send', json={'text': 'hi'}); s6 = r.status
        try: ctl.n['WM_COMMUNITY70'].send_dm(5, {}); dm = 'passed'
        except Exception as e: dm = getattr(e, 'code', str(e))
        out['muted_chat'] = [(s1, j1.get('err')), (s2, j2.get('err')), (s3, j3.get('ok')), (s4, j4.get('ok')), s6, dm]
        s8, j8 = await p('/api/app/chat/history', 5, {'x': 1}); out['muted_other_part'] = (s8, j8.get('ok'))
        s, j = await p('/api/ctlx/mute', 3, {'uid': 5, 'hours': 0}); s7, j7 = await p('/api/app/chat/send', 5, {'text': 'hi'})
        out['unmute'] = (j.get('ok'), s7, j7.get('ok'))
        s, j = await p('/api/ctlx/note', 4, {'uid': 6, 'text': 'watch this one'}); out['note_helper'] = j.get('ok')
        s, j = await g('/api/ctlx/user?uid=6', 3); out['user'] = {'strikes': j['strikes']['n'], 'notes': [n['text'] for n in j['notes']], 'gifts': j['gifts'], 'muted': j['muted_until']}
        s, j = await g('/api/ctlx/user?uid=5', 3); out['user5'] = (j['online'], j['gifts'])
        out['person'] = {k: ctl.person(5, 3).get(k) for k in ('online', 'muted_until')}
        out['person6'] = (ctl.person(6, 3).get('online'), ctl.person(6, 3).get('until'))
        ctl._pf = ['users.moderate']
        s, j = await p('/api/ctlx/mute', 3, {'uid': 5, 'hours': 1, 'reason': 'loud talk'}); s2_, j2_ = await p('/api/ctlx/mute', 3, {'uid': 5, 'hours': 1, 'reason': 'loud talk', 'pin': '1234'})
        out['pin'] = (j.get('err'), j2_.get('ok'))
        s, j = await p('/api/ctlx/mute', 3, {'uid': 5, 'hours': 9999, 'reason': 'loud talk', 'pin': '1234'}); out['mute_big'] = j.get('err')
        out['audit'] = [r[0] for r in db.execute('SELECT action FROM wctl_audit ORDER BY id')]
    c = out['counts']
    if not out['hooked'] or out['guarded'] != ['/api/app/chat/send', '/api/v70/hall']: bad.append('hook')
    if (c.get('all'), c.get('online'), c.get('reported'), c.get('blocked'), c.get('limited')) != (10, 1, 1, 0, 0): bad.append('counts')
    if out['counts_normal'] != (403, 'forbidden'): bad.append('counts_normal')
    if out['strike_helper'] != 'forbidden': bad.append('strike_helper')
    if out['strike_owner'] != 'not_allowed' or out['strike_higher'] != 'not_allowed': bad.append('guard')
    if out['strike_noreason'] != 'reason_needed': bad.append('reason')
    if out['ladder'][:3] != [(1, None), (2, 'limit'), (3, 'block')] or not out['ladder'][3] or out['ladder'][4] != (0,) or out['ladder'][5] != 1 or out['ladder'][6] != 0: bad.append('ladder')
    if out['muted_chat'] != [(403, 'muted'), (403, 'muted'), (200, True), (200, True), 401, 'muted']: bad.append('mute')
    if out['unmute'] != (True, 200, True): bad.append('unmute')
    if out['muted_other_part'] != (200, True): bad.append('other_part')
    if out['note_helper'] is not True or out['user']['notes'] != ['watch this one'] or out['user']['strikes'] != 3 or out['user']['gifts'] != {'sent': 0, 'recv': 1}: bad.append('user')
    if out['user5'] != (True, {'sent': 1, 'recv': 0}): bad.append('user5')
    if out['person'] != {'online': True, 'muted_until': 0} or out['person6'][0] is not False or out['person6'][1] != 0: bad.append('person')
    if out['pin'] != ('pin_wrong', True): bad.append('pin')
    if out['mute_big'] != 'bad_amount': bad.append('mute_big')
    if out['audit'] != ['strike', 'strike', 'limit', 'strike', 'block', 'mute', 'unmute', 'note_add', 'mute']: bad.append('audit')
    print(json.dumps(out, ensure_ascii=False))
    print('RULES_OK %d' % 15 if not bad else 'RULES_FAIL ' + ','.join(bad))

asyncio.run(main())
