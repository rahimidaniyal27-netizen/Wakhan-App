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
    def send_dm(self, uid, body): self.sent.append(uid); self.last_dm = body; return {'ok': True}

class CommunityError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code); self.code, self.status = code, status

class Hall:
    def __init__(self, n): self.n = n
    def owner(self, code): return {'ROOMA': 6, 'ROOMB': 7}.get(code)
    def allowed(self, code, uid, what): return None
    def info(self, code, viewer=None):
        o = self.owner(code)
        return None if o is None else {'owner_id': o, 'name': 'Room ' + code, 'photo': None, 'notice': 'own notice', 'configured': True}
    def kick(self, code, uid):
        c = self.n['CIN'].get('r:' + code)
        if c:
            c['seats'] = [None if x and x['id'] == uid else x for x in c['seats']]
        v = self.n['CV'].get('r:' + code)
        if v: v['m'].pop(uid, None)

class Salon:
    def __init__(self, hall, n): self.hall, self.n = hall, n
    def room_ok(self, code): return code in ('ROOMA', 'ROOMB')
    def present(self, code):
        c = self.n['CIN'].get('r:' + code) or {}
        return [u for u in (c.get('seen') or {}) if u not in (c.get('ban') or set())]
    def visible(self, code, viewer, info=None): return True
    def live(self, code):
        c = self.n['CIN'].get('r:' + code) or {}
        ppl = {x['id'] for x in c.get('seats') or [] if x} | set((self.n['CV'].get('r:' + code) or {}).get('m', {}))
        return len(ppl), 'talking', ''
    def seats(self, code): return 8

class RoomCom(Com):
    async def send_room(self, uid, body):
        err = self.hall.allowed(str(body.get('room') or ''), uid, 'chat')
        if err: raise CommunityError(err, 403)
        self.last = body
        return {'ok': True}

class Wallet:
    def __init__(self): self.ops, self.bal = {}, {}
    def move(self, kind, src, dst, units, key, meta):
        if key in self.ops: return self.ops[key], False
        self.ops[key] = len(self.ops) + 1; self.bal[dst] = self.bal.get(dst, 0) + units; return self.ops[key], True
    def balance(self, u): return self.bal.get(u, 0)

class Control:
    def __init__(self, db, pin_for):
        self.db, self.app, self.n, self._pf = db, App(), {'auth': auth, 'WM_COMMUNITY70': Com()}, pin_for
        now = time.time()
        self.n['CIN'] = {'r:ROOMA': {'seats': [{'id': 6}, {'id': 5}, None, {'id': 9}], 'seen': {6: now, 5: now, 9: now, 8: now}, 'ban': set(), 'playing': True},
                         'r:ROOMB': {'seats': [None], 'seen': {}, 'ban': set()}}
        self.n['cin'] = lambda k: self.n['CIN'].setdefault(k, {'seats': [], 'seen': {}, 'ban': set()})
        self.bumps = [0, 0]
        self.n['cbump'] = lambda c: self.bumps.__setitem__(0, self.bumps[0] + 1)
        self.n['CV'] = {'r:ROOMA': {'m': {5: {'mute': 0}, 6: {'mute': 1}}}}
        self.n['cvbump'] = lambda v: self.bumps.__setitem__(1, self.bumps[1] + 1)
        self.n['WM_COMMUNITY70'] = RoomCom()
        self.n['WM_HALL51'] = Hall(self.n)
        self.n['WM_COMMUNITY70'].hall = self.n['WM_HALL51']
        self.n['WM_WALLET'] = Wallet()
        self.n['check_init'] = lambda raw: {'id': int(raw)} if str(raw).isdigit() else None
        self.roles = {2: 'senior_admin', 3: 'admin', 4: 'helper'}
    def owner(self): return OWNER
    def role(self, uid): return 'owner' if uid == OWNER else self.roles.get(uid)
    def perms(self, uid):
        r = self.role(uid)
        p = ['users.read', 'users.moderate', 'reports.read', 'coins.grant', 'stats.read'] if r in ('owner', 'senior_admin', 'admin') else (['users.read', 'reports.read'] if r else [])
        return p + (['settings.manage'] if r == 'owner' else [])
    def need(self, uid, p):
        if p not in self.perms(uid): raise CtlError('forbidden', 403)
    def pin_for(self): return self._pf
    def has_pin(self): return getattr(self, '_haspin', False)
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
    def setting(self, k, d): return getattr(self, '_set', {}).get(k, {'caps': {'coins_day': 50000, 'big_coins': 10000}}.get(k, d))
    def put(self, k, v):
        if not hasattr(self, '_set'): self._set = {}
        self._set[k] = v
    def key(self, b):
        k = str(b.get('client_key') or '')
        if len(k) < 16: raise CtlError('bad_key')
        return k
    def caps_ok(self, actor, kind, amount):
        if actor == OWNER: return
        tot = 0
        for (d,) in self.db.execute("SELECT detail FROM wctl_audit WHERE actor=? AND action='coins'", (actor,)):
            tot += json.loads(d).get('amount', 0)
        if tot + amount > 50000: raise CtlError('cap_reached', 429)
    async def api_coins(self, req, uid, b):
        t = self.target(b.get('user')); coins = int(b.get('coins')); reason = self.reason(b); key = 'ctl:' + self.key(b)
        if coins >= 10000 and int(b.get('confirm') or 0) != coins: raise CtlError('confirm_big', 428)
        self.caps_ok(uid, 'coins', coins)
        with self.db:
            oid, created = self.n['WM_WALLET'].move('admin_grant', 0, t, coins * 100, key, {'actor': uid})
            if created: self.audit(uid, 'coins', t, amount=coins, reason=reason, op=oid)
        return {'ok': True, 'coins': coins, 'direct': True}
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
      CREATE TABLE wme_gifts(op INTEGER PRIMARY KEY, sender INTEGER, recipient INTEGER, gift TEXT, ts INTEGER);
      CREATE TABLE wka_report_reviews(report_id INTEGER PRIMARY KEY, reviewer INTEGER NOT NULL, ts INTEGER NOT NULL);
      CREATE TABLE wme_days(uid INTEGER, day TEXT);
      CREATE TABLE wks_chatfrom(code TEXT, uid INTEGER, since INTEGER, left_at INTEGER);
      CREATE TABLE wka_accounts_x(x);
      CREATE TABLE wm70_room_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL, sender INTEGER NOT NULL, text TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'text', detail TEXT NOT NULL DEFAULT '{}', client_key TEXT NOT NULL, ts INTEGER NOT NULL);''')
    now = int(time.time())
    for u in range(1, 11): db.execute('INSERT INTO wka_accounts(uid) VALUES(?)', (u,))
    db.execute("INSERT INTO wka_sessions VALUES('a',5,?,?)", (now, now - 30)); db.execute("INSERT INTO wka_sessions VALUES('b',6,?,?)", (now, now - 4000))
    db.execute("INSERT INTO wka_reports(reporter,target,reason,ts) VALUES(5,6,'spam',?)", (now,)); db.execute("INSERT INTO wme_gifts VALUES(1,5,6,'rose',?)", (now,))
    db.commit()
    ctl = Control(db, ['coins.grant'])
    class Shop: pass
    shop = Shop(); shop.db = db
    class SalCard: pass
    shop.salcard = SalCard(); shop.salcard.salon = Salon(ctl.n['WM_HALL51'], ctl.n)
    app = web.Application()
    def mh(fn):
        async def w(req):
            u = req.headers.get('X-U')
            if not u: return web.json_response({'ok': False}, status=401)
            return web.json_response(await fn(req, int(u)))
        return w
    cx = CX.CtlX(shop); cx.init(); cx.routes(app, mh)            # registered before the control routes, like the real start-up
    ctl.routes(app)
    async def chat_send(req): return web.json_response({'ok': True, 'sent': True})
    async def hall(req):
        b = await req.json(); return web.json_response({'ok': True, 'text': b.get('text')})
    app.router.add_post('/api/app/chat/{part}', auth(chat_send)); app.router.add_post('/api/v70/hall', auth(hall))
    async def okh(req):
        try: b = await req.json()
        except Exception: b = {}
        return web.json_response({'ok': True, 'b': b})
    for pth in ('/api/app/gift/send', '/api/app/salon/create', '/api/room/new', '/api/app/bk/buy', '/api/app/salon/play'):
        app.router.add_post(pth, auth(okh))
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
        # ---- part 3: reports
        ctl._pf = ["coins.grant"]
        db.execute("UPDATE wka_reports SET done=1"); db.commit()
        R = lambda rep, tgt, hall, rs, ts, note='': db.execute("INSERT INTO wka_reports(reporter,target,hall,reason,note,ts,done) VALUES(?,?,?,?,?,?,0)", (rep, tgt, hall, rs, ts)).lastrowid if False else db.execute("INSERT INTO wka_reports(reporter,target,reason,ts,done) VALUES(?,?,?,?,0)", (rep, tgt, rs, ts)).lastrowid
        db.execute("ALTER TABLE wka_reports ADD COLUMN hall TEXT NOT NULL DEFAULT ''"); db.execute("ALTER TABLE wka_reports ADD COLUMN note TEXT NOT NULL DEFAULT ''")
        def R(rep, tgt, hall, rs, ts, note=''):
            return db.execute("INSERT INTO wka_reports(reporter,target,hall,reason,note,ts,done) VALUES(?,?,?,?,?,?,0)", (rep, tgt, hall, rs, note, ts)).lastrowid
        a1 = R(5, 7, 'ROOM1', 'insult', now - 300, 'bad words'); a2 = R(8, 7, 'ROOM1', 'insult', now - 200); a3 = R(5, 9, '', 'nudity', now - 5000)
        a4 = R(5, 10, 'ROOM2', 'spam', now - 100)
        for snd, txt, dt in ((5, 'hello', -400), (7, 'you are bad', -320), (7, 'stop', -250), (5, 'why', -240), (7, 'old msg', -3000)):
            db.execute("INSERT INTO wm70_room_messages(room,sender,text,client_key,ts) VALUES('ROOM1',?,?,?,?)", (snd, txt, txt + str(dt), now + dt))
        db.commit()
        s, j = await g('/api/ctlx/reports?tab=open', 4)
        out['rep_list'] = [(x['target']['uid'], x['reason'], x['n'], len(x['ids']), (x.get('where') or {}).get('kind')) for x in j['items']]
        out['rep_stats'] = (j['stats']['open'], j['counts'])
        s, j = await g('/api/ctlx/report?ids=%d,%d' % (a1, a2), 3)
        out['rep_one'] = (j['strikes']['n'], [m['text'] for m in j['context']['msgs']], [m['hot'] for m in j['context']['msgs']], j['can_delete'], j['can_kick'])
        s, j = await g('/api/ctlx/reports?tab=team', 2); out['rep_team'] = (len(j['items']), j['items'][0]['claimed']['uid'] if j['items'] else None)
        s, j = await p('/api/ctlx/report', 2, {'ids': [a1, a2], 'decision': 'warn', 'reason': 'insult in room'}); out['rep_claimed'] = j.get('err')
        s, j = await p('/api/ctlx/report', 4, {'ids': [a3], 'decision': 'ok'}); out['rep_helper'] = j.get('err')
        s, j = await p('/api/ctlx/report', 3, {'ids': [a1, a2], 'decision': 'warn', 'reason': 'insult in room'}); out['rep_warn'] = (j.get('ok'), j.get('deleted'), j.get('n'))
        left = [r[0] for r in db.execute("SELECT text FROM wm70_room_messages WHERE room='ROOM1' ORDER BY id")]
        out['rep_left'] = left
        s, j = await p('/api/ctlx/report', 3, {'ids': [a1, a2], 'decision': 'ok'}); out['rep_again'] = j.get('err')
        s, j = await p('/api/ctlx/report', 3, {'ids': [a3, a4], 'decision': 'ok'}); out['rep_mixed'] = j.get('err')
        s, j = await p('/api/ctlx/report', 3, {'ids': [a3], 'decision': 'ok'}); out['rep_ok'] = j.get('ok')
        ctl._haspin = True; ctl._pf = ['coins.grant']
        s, j = await p('/api/ctlx/report', 3, {'ids': [a4], 'decision': 'block', 'reason': 'spam bot'}); s2_, j2_ = await p('/api/ctlx/report', 3, {'ids': [a4], 'decision': 'block', 'reason': 'spam bot', 'pin': '1234'})
        out['rep_block'] = (j.get('err'), j2_.get('ok'), db.execute('SELECT until FROM wctl_blocks WHERE uid=10').fetchone())
        s, j = await g('/api/ctlx/reports?tab=done', 3); out['rep_done'] = sorted((x['target']['uid'], x['status'], x['handled']['decision']) for x in j['items'] if x['target']['uid'] in (7, 9, 10))
        out['rep_done_stats'] = j['stats'].get('done_today')
        s, j = await g('/api/app/me/report_outcomes', 5); oc = j['items']; out['outcomes5'] = sorted(o['kind'] for o in oc)
        await p('/api/app/me/report_outcomes', 5, {'ids': [o['id'] for o in oc]}); s, j = await g('/api/app/me/report_outcomes', 5); out['outcomes5_after'] = len(j['items'])
        s, j = await g('/api/app/me/report_outcomes', 8); out['outcomes8'] = [o['kind'] for o in j['items']]
        # ---- part 5: coins
        ctl._pf = []; ctl._haspin = False
        K = lambda: 'k' + str(time.time_ns())
        s, j = await g('/api/ctlx/coins', 1); out['ci_owner'] = (j['owner'], j['cap_one'], j['second_over'])
        s, j = await g('/api/ctlx/coins', 3); out['ci_admin'] = (j['owner'], j['cap_one'], j['second_over'], j['day_cap'])
        s, j = await p('/api/ctlx/coins', 3, {'user': 5, 'coins': 5000, 'reason': 'contest prize', 'client_key': K()}); out['c_small'] = j.get('direct')
        s, j = await p('/api/ctlx/coins', 3, {'user': 5, 'coins': 15000, 'reason': 'contest prize', 'client_key': K()}); out['c_noconfirm'] = j.get('err')
        s, j = await p('/api/ctlx/coins', 3, {'user': 5, 'coins': 15000, 'reason': 'contest prize', 'client_key': K(), 'confirm': 15000}); out['c_pending'] = j.get('pending')
        s, j = await p('/api/ctlx/coins', 1, {'user': 5, 'coins': 200000, 'reason': 'owner gift', 'client_key': K(), 'confirm': 200000}); out['c_owner'] = j.get('direct')
        s, j = await g('/api/ctlx/coins', 3); out['c_pend_self'] = len(j['pending'])
        s, j = await g('/api/ctlx/coins', 2); pend = j['pending']; out['c_pend_senior'] = [(x['actor']['uid'], x['coins']) for x in pend]
        pid = pend[0]['id'] if pend else 0
        s, j = await p('/api/ctlx/coins/decide', 3, {'id': pid, 'approve': True}); out['c_self_ok'] = j.get('err')
        bal0 = ctl.n['WM_WALLET'].balance(5)
        s, j = await p('/api/ctlx/coins/decide', 2, {'id': pid, 'approve': True}); out['c_approve'] = (j.get('state'), (ctl.n['WM_WALLET'].balance(5) - bal0) // 100)
        s, j = await p('/api/ctlx/coins/decide', 2, {'id': pid, 'approve': True}); out['c_again'] = j.get('err')
        s, j = await p('/api/ctlx/coins', 3, {'user': 5, 'coins': 12000, 'reason': 'contest prize', 'client_key': K(), 'confirm': 12000})
        s, j = await g('/api/ctlx/coins', 1); pid2 = j['pending'][0]['id'] if j['pending'] else 0
        s, j = await p('/api/ctlx/coins/decide', 1, {'id': pid2, 'approve': False}); out['c_reject'] = j.get('state')
        out['c_audit'] = [(r[0], r[1], json.loads(r[2]).get('amount'), json.loads(r[2]).get('approved_by')) for r in db.execute("SELECT actor, action, detail FROM wctl_audit WHERE action LIKE 'coins%' ORDER BY id")]
        s, j = await g('/api/ctlx/coins', 3); out['c_today3'] = j['today']
        s, j = await g('/api/ctlx/coins', 4); out['c_helper'] = j.get('err')
        # ---- part 8: stats
        D = cx._day
        db.execute("ALTER TABLE wka_accounts ADD COLUMN created INTEGER DEFAULT 0")
        lt = time.localtime(now); mid = int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1)))
        for u in range(1, 11): db.execute('UPDATE wka_accounts SET created=? WHERE uid=?', (mid - (20 - u) * 86400 + 3600, u))
        for u in (1, 2, 3, 4): db.execute('INSERT INTO wme_days VALUES(?,?)', (u, D(mid + 3600)))                    # today 4
        for u in (1, 2): db.execute('INSERT INTO wme_days VALUES(?,?)', (u, D(mid - 86400 + 3600)))                 # yesterday 2
        for u in range(1, 11): db.execute('INSERT INTO wme_days VALUES(?,?)', (u, D(mid - (20 - u) * 86400 + 86400 + 3600)))   # everyone came back the day after joining
        db.execute("INSERT INTO wks_chatfrom VALUES('ROOM1', 5, ?, ?)", (now - 3600, now - 600)); db.execute("INSERT INTO wks_chatfrom VALUES('ROOM2', 6, ?, 0)", (now - 1200,))
        db.execute("INSERT INTO wks_chatfrom VALUES('ROOM1', 7, ?, ?)", (now - 40 * 86400, now - 40 * 86400 + 600))
        db.commit()
        s, j = await g('/api/ctlx/stats?range=1', 3); out['st1'] = (j['cur']['dau'], j['prev']['dau'], len(j['chart']['days']), j['cur']['salons'], [(x['code'], x['minutes']) for x in j['top_salons']])
        s, j = await g('/api/ctlx/stats?range=30', 3); out['st30'] = (len(j['chart']['cur']), len(j['chart']['prev']), j['retention']['d1'], j['stickiness'] is not None, j['cur']['new_users'])
        s, j = await g('/api/ctlx/stats?range=90', 3); out['st90'] = (len(j['chart']['days']), j['range'])
        s, j = await g('/api/ctlx/stats?range=7', 4); out['st_helper'] = j.get('err')
        # ---- part 10: settings
        ctl._pf = ['settings.manage']
        s, j = await g('/api/ctlx/settings', 3); out['x_get'] = (j['second_over'], j['mute_max_h'], j['report_notify'], j['owner'])
        s, j = await p('/api/ctlx/settings', 3, {'second_over': 20000}); out['x_admin'] = j.get('err')
        s, j = await p('/api/ctlx/settings', 1, {'second_over': 20000, 'mute_max_h': 72}); out['x_nopin'] = j.get('err')
        s, j = await p('/api/ctlx/settings', 1, {'second_over': 20000, 'mute_max_h': 72, 'report_notify': 0, 'pin': '1234'}); out['x_set'] = (j.get('second_over'), j.get('mute_max_h'), j.get('report_notify'))
        ctl._pf = []
        s, j = await p('/api/ctlx/mute', 3, {'uid': 9, 'hours': 100, 'reason': 'too long mute'}); s2_, j2_ = await p('/api/ctlx/mute', 3, {'uid': 9, 'hours': 72, 'reason': 'ok mute'})
        s3_, j3_ = await p('/api/ctlx/mute', 1, {'uid': 9, 'hours': 200, 'reason': 'owner mute'}); out['x_mute'] = (j.get('err'), j2_.get('ok'), j3_.get('ok'))
        s, j = await p('/api/ctlx/coins', 3, {'user': 5, 'coins': 15000, 'reason': 'contest prize', 'client_key': 'k' + str(time.time_ns()), 'confirm': 15000}); out['x_coins'] = j.get('direct')
        s, j = await g('/api/ctlx/coins', 3); out['x_coins_info'] = j.get('second_over')
        db.execute("INSERT INTO wctl_roles(uid, role, actor, ts, until) VALUES(3, 'admin', 1, 0, 0)")
        for sid, u in (('s1', 1), ('s3', 3), ('s3b', 3), ('s8', 8)): db.execute("INSERT OR REPLACE INTO wka_sessions VALUES(?,?,?,?)", (sid, u, now, now))
        db.commit()
        s, j = await p('/api/ctlx/team/signout', 3, {}); out['x_so_admin'] = j.get('err')
        ctl._pf = ['settings.manage']
        s, j = await p('/api/ctlx/team/signout', 1, {'pin': '1234'}); out['x_so'] = (j.get('people'), j.get('sessions'), sorted(r[0] for r in db.execute('SELECT uid FROM wka_sessions WHERE uid IN (1,3,8)')))
        ctl._pf = []
        # ---- part 11: switches
        ctl._pf = []
        out['k_hooked'] = sorted(set(x.split(':')[0] for x in cx.sw_hooked))
        s, j = await p('/api/ctlx/kill', 3, {'key': 'gifts', 'on': False, 'reason': 'coin bug'}); out['k_admin'] = j.get('err')
        s, j = await p('/api/ctlx/kill', 1, {'key': 'gifts', 'on': False, 'minutes': 0}); out['k_noreason'] = j.get('err')
        s, j = await p('/api/ctlx/kill', 1, {'key': 'gifts', 'on': False, 'minutes': 60, 'reason': 'coin bug', 'msg': 'Gifts are off for a while'}); out['k_off'] = j['switches']['gifts']['on']
        s1, j1 = await p('/api/app/gift/send', 9, {'g': 1}); s2, j2 = await p('/api/app/gift/send', 3, {'g': 1})
        out['k_gift'] = ((s1, j1.get('err'), j1.get('msg')), (s2, j2.get('ok')))
        s, j = await p('/api/ctlx/kill', 1, {'key': 'gifts', 'on': True}); s3, j3 = await p('/api/app/gift/send', 9, {'g': 1}); out['k_gift_on'] = (s3, j3.get('ok'))
        await p('/api/ctlx/kill', 1, {'key': 'create', 'on': False, 'minutes': 15, 'reason': 'salon spam'})
        sa, ja = await p('/api/room/new', 9, {'a': 'mine'}); sb, jb = await p('/api/room/new', 9, {'a': 'create', 'name': 'x'}); sc, jc = await p('/api/app/salon/create', 9, {})
        out['k_create'] = (sa, sb, sc)
        db.execute("UPDATE wctlx_switches SET until=? WHERE key='create'", (now - 5,)); db.commit(); cx.sw_load()
        sd, jd = await p('/api/app/salon/create', 9, {}); out['k_timed'] = sd
        await p('/api/ctlx/kill', 1, {'key': 'repair', 'on': False, 'reason': 'update night', 'msg': 'Back soon'})
        r = await cl.get('/api/app/status'); st = await r.json(); out['k_status'] = (r.status, st['repair']['on'], st['repair']['msg'])
        se, je = await p('/api/v70/hall', 9, {'room': 'A', 'text': 'hi'}); sf, jf = await p('/api/app/chat/history', 9, {}); sg, jg = await p('/api/v70/hall', 3, {'room': 'A', 'text': 'hi'})
        out['k_repair'] = (se, je.get('key'), sf, sg)
        await p('/api/ctlx/kill', 1, {'key': 'repair', 'on': True})
        await p('/api/ctlx/kill', 1, {'key': 'shield', 'on': False, 'minutes': 60, 'reason': 'raid'})
        db.execute('UPDATE wka_accounts SET created=? WHERE uid=10', (now - 86400,)); db.execute('UPDATE wka_accounts SET created=? WHERE uid=8', (now - 60 * 86400,)); db.commit(); cx._created.clear()
        sh1, jh1 = await p('/api/v70/hall', 10, {'room': 'A', 'text': 'hello'}); sh2, jh2 = await p('/api/v70/hall', 8, {'room': 'A', 'text': 'see www.spam.com'})
        sh3, jh3 = await p('/api/v70/hall', 8, {'room': 'A', 'text': 'hello'}); sh4, jh4 = await p('/api/v70/hall', 8, {'room': 'A', 'text': 'again'})
        out['k_shield'] = (jh1.get('err'), jh2.get('err'), sh3, (sh4, jh4.get('err')))
        out['k_signup'] = (ctl.n['check_init']('9') is not None, ctl.n['check_init'](str(10)) is not None)
        db.execute('UPDATE wka_accounts SET created=? WHERE uid=10', (now + 5,)); db.commit(); cx._created.clear()
        out['k_signup2'] = ctl.n['check_init']('10') is None
        await p('/api/ctlx/kill', 1, {'key': 'shield', 'on': True})
        out['k_signup3'] = ctl.n['check_init']('10') is not None
        s, j = await g('/api/ctlx/kill', 3); out['k_get'] = (j['owner'], all(v['on'] for v in j['switches'].values()))
        # ---- part 12: live salons
        hall, sal, com = ctl.n['WM_HALL51'], shop.salcard.salon, ctl.n['WM_COMMUNITY70']
        out['l_hooked'] = cx.rooms_hooked
        R(5, 6, 'ROOMA', 'abuse', now); R(8, 6, 'ROOMA', 'abuse', now); db.commit()
        s, j = await g('/api/ctlx/live', 4); out['l_list'] = [(i['code'], i['live'], i['reports'], i['owner']['uid']) for i in j['items']]
        s, j = await g('/api/ctlx/live/room?code=ROOMA', 4)
        out['l_room'] = [(x['uid'], x['owner'], x['talking'], x['reports']) for x in j['seats']] + [len(j['reports']), j['room']['cap']]
        s, j = await p('/api/ctlx/live/act', 4, {'code': 'ROOMA', 'act': 'silence', 'uid': 5, 'minutes': 60, 'reason': 'loud loud'}); out['l_helper'] = j.get('err')
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'silence', 'uid': 5, 'minutes': 60, 'reason': 'loud loud'})
        out['l_sil'] = ([x['silenced'] for x in j['seats'] if x['uid'] == 5], ctl.n['CV']['r:ROOMA']['m'][5]['mute'], hall.allowed('ROOMA', 5, 'chat'), hall.allowed('ROOMA', 5, 'mic'), hall.allowed('ROOMB', 5, 'chat'), hall.allowed('ROOMA', 8, 'chat'))
        try: await com.send_room(5, {'room': 'ROOMA', 'text': 'x'}); sr = 'sent'
        except Exception as e: sr = getattr(e, 'code', str(e))
        out['l_sil_send'] = sr
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'unsilence', 'uid': 5}); out['l_unsil'] = hall.allowed('ROOMA', 5, 'chat')
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'kick', 'uid': 6, 'minutes': 60, 'reason': 'xxx yyy'}); a1 = j.get('err')
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'kick', 'uid': 2, 'minutes': 60, 'reason': 'xxx yyy'}); a2 = j.get('err')
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'kick', 'uid': 9, 'minutes': 60, 'reason': 'xxx yyy'})
        c = ctl.n['CIN']['r:ROOMA']
        out['l_kick'] = (a1, a2, j.get('ok'), any(x and x['id'] == 9 for x in c['seats']), 9 in c['ban'], 9 in c['seen'], hall.allowed('ROOMA', 9, 'enter'), hall.allowed('ROOMA', 3, 'enter'), hall.allowed('ROOMB', 9, 'enter'))
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'slow', 'secs': 7}); b1 = j.get('err')
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'slow', 'secs': 10}); b2 = j.get('slow')
        res = []
        for u in (8, 8, 3, 3):
            try: await com.send_room(u, {'room': 'ROOMA', 'text': 'x'}); res.append('ok')
            except Exception as e: res.append(getattr(e, 'code', str(e)))
        out['l_slow'] = (b1, b2, res)
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'notice', 'text': 'be kind please'})
        out['l_notice'] = (j['notice']['text'], hall.info('ROOMA', 8)['notice'], hall.info('ROOMA', 6)['notice'])
        c['seen'][3] = time.time()
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'ghost', 'on': True}); out['l_ghost'] = (j.get('ghost'), 3 in sal.present('ROOMA'), 8 in sal.present('ROOMA'))
        s, j = await p('/api/ctlx/live/act', 3, {'code': 'ROOMA', 'act': 'close', 'minutes': 60, 'reason': 'spam room'}); d0 = j.get('err')
        ctl._pf = ['settings.manage']
        s, j = await p('/api/ctlx/live/close', 3, {'code': 'ROOMA', 'minutes': 60, 'reason': 'spam room'}); d1 = j.get('err')
        s, j = await p('/api/ctlx/live/close', 3, {'code': 'ROOMA', 'minutes': 60, 'reason': 'x', 'pin': '1234'}); d2 = j.get('err')
        s, j = await p('/api/ctlx/live/close', 3, {'code': 'ROOMA', 'minutes': 60, 'reason': 'spam room', 'pin': '1234'})
        out['l_close'] = (d0, d1, d2, j.get('removed'), bool(j.get('closed')), c.get('playing'), hall.allowed('ROOMA', 8, 'enter'), hall.allowed('ROOMA', 6, 'enter'), hall.allowed('ROOMA', 3, 'enter'), sal.visible('ROOMA', 8), sal.visible('ROOMA', 3))
        s, j = await g('/api/ctlx/live', 4); out['l_list_closed'] = [(i['code'], bool(i['closed'])) for i in j['items']]
        s, j = await p('/api/ctlx/live/close', 3, {'code': 'ROOMA', 'act': 'open', 'pin': '1234'}); out['l_open'] = (j.get('closed'), hall.allowed('ROOMA', 8, 'enter'))
        out['l_audit'] = [r[0] for r in db.execute("SELECT action FROM wctl_audit WHERE action LIKE 'room_%' ORDER BY id")]
        # ---- part 13: word filter
        s, j = await g('/api/ctlx/filter', 4); out['f_get'] = (len([w for w in j['words'] if w['kind'] == 'block']), len([w for w in j['words'] if w['kind'] == 'allow']), j['settings'])
        s, j = await p('/api/ctlx/filter', 3, {'op': 'add', 'word': 'zzz'}); out['f_admin'] = j.get('err')
        async def T(t): return (await p('/api/ctlx/filter/test', 4, {'text': t}))[1]
        j = await T('سلام، برای سکه رایگان بیایید'); out['f_t1'] = ([h['word'] for h in j['hits']], j['out'])
        res = []
        for t in ('f u c k you', 'FUUUCK off', 'ک ی ر', 'کسی آمد', 'کسب و کار', 'hello friend', 'join t.me/spam now', 'you are an idiot!', 'p0rn site', 'كثافت'):
            res.append(len((await T(t))['hits']))
        out['f_smart'] = res
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'smart': False}); out['f_nosmart'] = [len((await T(t))['hits']) for t in ('f u c k you', 'p0rn site', 'fuck')]
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'smart': True, 'level': 0}); out['f_lvl0'] = [len((await T(t))['hits']) for t in ('you idiot', 'porn', 'سکه رایگان')]
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'level': 3}); out['f_lvl3'] = [len((await T(t))['hits']) for t in ('see www.site.com', 'see example.org', 'hi')]
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'level': 2})
        db.execute("INSERT INTO wm70_room_messages(room, sender, text, kind, client_key, ts) VALUES('ROOMB', 8, 'you idiot', 'text', 'k1', ?)", (now,)); db.commit()
        ctx = cx._context(8, 'ROOMB', now); out['f_ctx'] = (ctx['msgs'][-1]['text'], ctx['msgs'][-1].get('shown'))
        com = ctl.n['WM_COMMUNITY70']
        await com.send_room(8, {'room': 'ROOMB', 'text': 'you idiot'}); m1 = com.last['text']
        await com.send_room(3, {'room': 'ROOMB', 'text': 'you idiot'}); m2 = com.last['text']
        com.send_dm(8, {'text': 'you bitch'}); m3 = com.last_dm['text']
        out['f_mask'] = (m1, m2, m3)
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'action': 'hold'})
        try: await com.send_room(8, {'room': 'ROOMB', 'text': 'free coins here'}); h1 = 'sent'
        except Exception as e: h1 = getattr(e, 'code', str(e))
        try: com.send_dm(8, {'text': 'free coins here'}); h2 = 'sent'
        except Exception as e: h2 = getattr(e, 'code', str(e))
        s, j = await g('/api/ctlx/filter', 4); held = j['held']
        s, j = await p('/api/ctlx/filter', 1, {'op': 'send', 'id': held[0]['id']}); h3 = (j.get('ok'), com.last['text'], j['stats']['mistakes'], len(j['held']))
        s, j = await p('/api/ctlx/filter', 1, {'op': 'send', 'id': held[0]['id']}); h4 = j.get('err')
        out['f_hold'] = (h1, h2, len(held), held[0]['text'], h3, h4)
        await p('/api/ctlx/filter', 1, {'op': 'settings', 'action': 'block'})
        try: await com.send_room(8, {'room': 'ROOMB', 'text': 'you idiot'}); b1 = 'sent'
        except Exception as e: b1 = getattr(e, 'code', str(e))
        out['f_block'] = b1
        s, j = await p('/api/ctlx/filter', 1, {'op': 'add', 'word': 'idi*ot'}); w1 = j.get('err')
        s, j = await p('/api/ctlx/filter', 1, {'op': 'add', 'word': 'x'}); w2 = j.get('err')
        s, j = await p('/api/ctlx/filter', 1, {'op': 'add', 'word': 'idiot*', 'kind': 'allow'}); w3 = (j['stats']['mistakes'], len((await T('you idiot'))['hits']))
        s, j = await p('/api/ctlx/filter', 1, {'op': 'add', 'word': 'badword', 'cat': 'insult'}); w4 = len((await T('a badword here'))['hits'])
        s, j = await p('/api/ctlx/filter', 1, {'op': 'remove', 'word': 'badword', 'kind': 'block'}); w5 = len((await T('a badword here'))['hits'])
        out['f_words'] = (w1, w2, w3, w4, w5, j['stats']['week'])
        out['f_audit'] = [r[0] for r in db.execute("SELECT action FROM wctl_audit WHERE action LIKE 'filter_%' ORDER BY id")]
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
    if sorted(out['rep_list']) != sorted([(7, 'abuse', 2, 2, 'room'), (9, 'porn', 1, 1, 'profile'), (10, 'spam', 1, 1, 'room')]): bad.append('rep_list')
    if out['rep_stats'] != (3, {'open': 3, 'team': 0}): bad.append('rep_stats')
    if out['rep_one'] != (0, ['hello', 'you are bad', 'stop', 'why'], [False, True, True, False], True, False): bad.append('rep_one')
    if out['rep_team'] != (1, 3): bad.append('rep_team')
    if out['rep_claimed'] != 'claimed': bad.append('rep_claimed')
    if out['rep_helper'] != 'forbidden': bad.append('rep_helper')
    if out['rep_warn'] != (True, 2, 1) or out['rep_left'] != ['hello', 'why', 'old msg']: bad.append('rep_warn')
    if out['rep_again'] != 'already' or out['rep_mixed'] != 'bad_input' or out['rep_ok'] is not True: bad.append('rep_rules')
    if out['rep_block'] != ('pin_wrong', True, (0,)): bad.append('rep_block')
    if out['rep_done'] != [(7, 'done', 'warn'), (9, 'rejected', 'ok'), (10, 'done', 'block')] or out['rep_done_stats'] != 4: bad.append('rep_done')
    if out['outcomes5'] != ['action', 'action', 'reviewed'] or out['outcomes5_after'] != 0 or out['outcomes8'] != ['action']: bad.append('outcomes')
    if out['ci_owner'] != (True, 1000000, None) or out['ci_admin'] != (False, 50000, 10000, 50000): bad.append('coins_info')
    if out['c_small'] is not True or out['c_noconfirm'] != 'confirm_big' or out['c_pending'] is not True or out['c_owner'] is not True: bad.append('coins_give')
    if out['c_pend_self'] != 0 or out['c_pend_senior'] != [(3, 15000)] or out['c_self_ok'] != 'not_allowed': bad.append('coins_pending')
    if out['c_approve'] != ('approved', 15000) or out['c_again'] != 'already' or out['c_reject'] != 'rejected': bad.append('coins_decide')
    if out['c_audit'] != [(3, 'coins', 5000, None), (3, 'coins_request', 0, None), (1, 'coins', 200000, None), (3, 'coins', 15000, 2), (3, 'coins_request', 0, None), (1, 'coins_rejected', 0, None)] or out['c_today3'] != 20000 or out['c_helper'] != 'forbidden': bad.append('coins_audit')
    if out['st1'][:4] != (4, 2, 7, 2) or out['st1'][4] != [('ROOM1', 50), ('ROOM2', 20)]: bad.append('stats_today')
    if out['st30'] != (30, 30, 100, True, 10) or out['st90'] != (90, 90) or out['st_helper'] != 'forbidden': bad.append('stats_range')
    if out['x_get'] != (10000, 168, True, False) or out['x_admin'] != 'forbidden' or out['x_nopin'] != 'pin_wrong' or out['x_set'] != (20000, 72, False): bad.append('x_settings')
    if out['x_mute'] != ('bad_amount', True, True) or out['x_coins'] is not True or out['x_coins_info'] != 20000: bad.append('x_rules')
    if out['x_so_admin'] != 'forbidden' or out['x_so'] != (1, 2, [1, 8]): bad.append('x_signout')
    if out['k_hooked'] != ['buy', 'chat', 'create', 'dm', 'gifts', 'play'] or out['k_admin'] != 'forbidden' or out['k_noreason'] != 'reason_needed' or out['k_off'] is not False: bad.append('k_basic')
    if out['k_gift'] != ((403, 'switched_off', 'Gifts are off for a while'), (200, True)) or out['k_gift_on'] != (200, True): bad.append('k_gift')
    if out['k_create'] != (200, 403, 403) or out['k_timed'] != 200: bad.append('k_create')
    if out['k_status'] != (200, True, 'Back soon') or out['k_repair'] != (403, 'repair', 200, 200): bad.append('k_repair')
    if out['k_shield'] != ('muted', 'links_off', 200, (429, 'slow_shield')): bad.append('k_shield')
    if out['k_signup'] != (True, True) or out['k_signup2'] is not True or out['k_signup3'] is not True or out['k_get'] != (False, True): bad.append('k_signup')
    if out['l_hooked'] is not True or out['l_list'] != [('ROOMA', 4, 2, 6)]: bad.append('l_list')
    if out['l_room'] != [(6, True, False, 2), (5, False, True, 0), (9, False, False, 0), 1, 8]: bad.append('l_room')
    if out['l_helper'] != 'forbidden': bad.append('l_helper')
    if out['l_sil'] != ([True], 1, 'team_silenced', 'team_silenced', None, None) or out['l_sil_send'] != 'team_silenced' or out['l_unsil'] is not None: bad.append('l_silence')
    if out['l_kick'] != ('room_owner', 'not_allowed', True, False, True, False, 'team_kicked', None, None): bad.append('l_kick')
    if out['l_slow'] != ('bad_amount', 10, ['ok', 'slow_room', 'ok', 'ok']): bad.append('l_slow')
    if out['l_notice'] != ('be kind please', 'be kind please', 'own notice'): bad.append('l_notice')
    if out['l_ghost'] != (True, False, True): bad.append('l_ghost')
    if out['l_close'] != ('pin_needed', 'pin_wrong', 'reason_needed', 3, True, False, 'closed_by_team', 'closed_by_team', None, False, True): bad.append('l_close')
    if out['l_list_closed'] != [('ROOMA', True)] or out['l_open'] != (None, None): bad.append('l_open')
    if out['l_audit'] != ['room_silence', 'room_unsilence', 'room_kick', 'room_slow', 'room_notice', 'room_close', 'room_open']: bad.append('l_audit')
    if out['f_get'][0] < 30 or out['f_get'][1] != 5 or out['f_get'][2] != {'level': 2, 'action': 'mask', 'smart': True, 'whole': True} or out['f_admin'] != 'forbidden': bad.append('f_get')
    if out['f_t1'] != (['سکه رایگان'], 'سلام، برای س■■■■■■■ن بیایید'): bad.append('f_t1')
    if out['f_smart'] != [1, 1, 1, 0, 0, 0, 1, 1, 1, 1]: bad.append('f_smart')
    if out['f_nosmart'] != [0, 0, 1] or out['f_lvl0'] != [0, 1, 0] or out['f_lvl3'] != [1, 1, 0]: bad.append('f_levels')
    if out['f_ctx'] != ('you idiot', 'you i■■■t'): bad.append('f_ctx')
    if out['f_mask'] != ('you i■■■t', 'you idiot', 'you b■■■h'): bad.append('f_mask')
    if out['f_hold'] != ('held_review', 'filtered', 1, 'free coins here', (True, 'free coins here', 1, 0), 'already'): bad.append('f_hold')
    if out['f_block'] != 'filtered': bad.append('f_block')
    if out['f_words'][:2] != ('bad_word', 'bad_word') or out['f_words'][2][1] != 0 or out['f_words'][2][0] < 3 or out['f_words'][3:5] != (1, 0): bad.append('f_words')
    if out['f_audit'] != ['filter_settings'] * 5 + ['filter_held_send', 'filter_settings', 'filter_add', 'filter_add', 'filter_remove']: bad.append('f_audit')
    print(json.dumps(out, ensure_ascii=False))
    print('RULES_OK %d' % 63 if not bad else 'RULES_FAIL ' + ','.join(bad))

asyncio.run(main())
