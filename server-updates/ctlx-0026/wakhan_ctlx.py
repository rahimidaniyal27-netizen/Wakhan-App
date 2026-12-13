"""WAKHAN CONTROL part 2 (2026-12-13; v2 ctlx-0026: the private chat route /api/app/chat/{part} is found too): strikes, mute, team notes, list counts and account extras.
wakhan_control.py, native_chat.py and wakhan_community_v70.py are NOT changed.

  GET  /api/ctlx/counts                 users.read      → {ok, all, online, limited, blocked, reported, staff}
  GET  /api/ctlx/user?uid=              users.read      → {ok, strikes:{n, items}, muted_until, notes:[…], gifts:{sent, recv}, online}
  POST /api/ctlx/strike {uid, reason}   users.moderate  → strike ladder (60 days): 1 warning · 2 → limited 3 days · 3 → blocked
  POST /api/ctlx/mute {uid, hours, reason}  users.moderate → hours 1..720 mutes text chat (rooms + private), 0 lifts it
  POST /api/ctlx/note {uid, text}       users.read      → a note only the team sees
How it is kept: the control object is found through its own /api/ctl/me route; every route here runs through that
object's own handler (sign-in, team role, permission, slow-down, second PIN when the owner asked for it) and uses its
target / guard / reason / audit. Its person() gets two read-only fields: online and last_ts (from wka_sessions).
Mute: the two text-chat routes (POST /api/app/chat/send, POST /api/v70/hall with text) answer 403 «muted» while it lasts.
"""
import json, time

STRIKE_SEC = 60 * 86400
LIMIT_ON_2 = 3          # days
ONLINE_SEC = 300
CHAT_ROUTES = (('POST', '/api/app/chat/send'), ('POST', '/api/v70/hall'))


class CtlXError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def clean(v, n):
    return ' '.join(str(v or '').split())[:n]


class CtlX:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.ctl, self.app, self.mutes, self.guarded, self.hooked = None, None, {}, [], False

    def init(self):
        with self.db:
            self.db.executescript('''
            CREATE TABLE IF NOT EXISTS wctlx_strikes(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, actor INTEGER NOT NULL, reason TEXT NOT NULL, ts INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS wctlx_strikes_uid ON wctlx_strikes(uid, ts);
            CREATE TABLE IF NOT EXISTS wctlx_mutes(uid INTEGER PRIMARY KEY, actor INTEGER NOT NULL, reason TEXT NOT NULL, until INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_notes(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, actor INTEGER NOT NULL, text TEXT NOT NULL, ts INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS wctlx_notes_uid ON wctlx_notes(uid, id);
            ''')
        now = int(time.time())
        self.mutes = {int(u): int(t) for u, t in self.db.execute('SELECT uid, until FROM wctlx_mutes WHERE until>?', (now,))}

    # ------------------------------------------------------------ helpers
    def has(self, t):
        return bool(self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())

    def one(self, sql, a=()):
        try:
            r = self.db.execute(sql, a).fetchone()
            return int(r[0] or 0) if r else 0
        except Exception:
            return 0

    def muted(self, uid):
        try:
            t = self.mutes.get(int(uid), 0)
        except Exception:
            return 0
        if t and t <= time.time():
            self.mutes.pop(int(uid), None)
            return 0
        return t

    def seen(self, uid):
        return self.one('SELECT max(seen) FROM wka_sessions WHERE uid=?', (int(uid),)) if self.has('wka_sessions') else 0

    def strikes(self, uid):
        return self.db.execute('SELECT id, actor, reason, ts FROM wctlx_strikes WHERE uid=? AND ts>? ORDER BY id DESC',
                               (int(uid), int(time.time()) - STRIKE_SEC)).fetchall()

    # ------------------------------------------------------------ find the control object and hook it
    @staticmethod
    def _ctl_from(fn, depth=0):
        if fn is None or depth > 4:
            return None
        s = getattr(fn, '__self__', None)
        if s is not None and all(callable(getattr(s, k, None)) for k in ('guard', 'person', 'handler', 'audit', 'target')):
            return s
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            if all(callable(getattr(v, k, None)) for k in ('guard', 'person', 'handler', 'audit', 'target')):
                return v
            if callable(v):
                got = CtlX._ctl_from(v, depth + 1)
                if got is not None:
                    return got
        w = getattr(fn, '__wrapped__', None)
        return CtlX._ctl_from(w, depth + 1) if w is not None else None

    def routes_by(self, app):
        out = {}
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                p = info.get('path')
                if p:
                    out[(r.method, p)] = r
            for method, path in CHAT_ROUTES:            # a route written with a {part} (like /api/app/chat/{part}) also counts
                if (method, path) in out:
                    continue
                for r in app.router.routes():
                    info = r.resource.get_info() if r.resource is not None else {}
                    pat = info.get('pattern')
                    if r.method == method and pat is not None and pat.fullmatch(path):
                        out[(method, path)] = r
                        break
        except Exception:
            pass
        return out

    def hook(self, app):
        if self.hooked:
            return True
        rs = self.routes_by(app)
        me_r = rs.get(('GET', '/api/ctl/me'))
        if me_r is None:
            return False
        ctl = self._ctl_from(me_r.handler)
        if ctl is None:
            return False
        self.ctl, x = ctl, self
        self.db = getattr(ctl, 'db', None) or self.db           # one connection: our rows and its audit in one transaction
        if not getattr(ctl.person, '_wk_ctlx', False):
            old_person = ctl.person

            def person(uid, viewer=None):
                out = old_person(uid, viewer)
                try:
                    s = x.seen(uid)
                    out['last_ts'] = s or None
                    out['online'] = bool(s and s > time.time() - ONLINE_SEC)
                    b, l = out.get('blocked'), out.get('limited')
                    out['until'] = int((b.get('until') if b else (l or {}).get('until')) or 0)   # blocked: 0 = for good
                    out['muted_until'] = x.muted(uid) or 0
                except Exception:
                    pass
                return out
            person._wk_ctlx = True
            ctl.person = person
        auth = ctl.n['auth']
        for key in CHAT_ROUTES:
            r = rs.get(key)
            if r is None or getattr(r.handler, '_wk_ctlx', False):
                continue
            old = r.handler
            path = key[1]

            def make(old, path):
                async def inner(req):
                    try:
                        uid = int(req['u']['id'])
                    except Exception:
                        uid = 0
                    t = x.muted(uid) if uid else 0
                    if t and req.path.rstrip('/') == path:
                        text = True
                        if path == '/api/v70/hall':
                            try:
                                b = await req.json()
                                text = isinstance(b, dict) and bool(str(b.get('text') or '').strip())
                            except Exception:
                                text = False
                        if text:
                            return ctl.app.J({'ok': False, 'err': 'muted', 'until': t}, 403)
                    return await old(req)
                g = auth(inner)
                g._wk_ctlx = True
                return g
            try:
                r._handler = make(old, path)
                self.guarded.append(path)
            except Exception as e:
                print('wakhan ctlx: chat guard not set on %s (%s)' % (path, e), flush=True)
        com = ctl.n.get('WM_COMMUNITY70')
        fn = getattr(com, 'send_dm', None) if com is not None else None
        if fn and not getattr(fn, '_wk_ctlx', False):
            import sys
            Err = getattr(sys.modules.get(type(com).__module__), 'CommunityError', CtlXError)

            def send_dm(uid, body, *a, **k):
                if x.muted(uid):
                    raise Err('muted', 403)
                return fn(uid, body, *a, **k)
            send_dm._wk_ctlx = True
            for attr in ('wctl', 'wme'):
                if getattr(fn, attr, False):
                    setattr(send_dm, attr, getattr(fn, attr))
            com.send_dm = send_dm
        self.hooked = True
        print('wakhan ctlx v2: control hooked · strikes, mute, notes · chat guard on %s' % (' + '.join(self.guarded) or 'none'), flush=True)
        return True

    # ------------------------------------------------------------ the API (runs inside the control object's own handler)
    async def api_counts(self, req, uid, b):
        now = int(time.time())
        out = {'ok': True}
        out['all'] = self.one('SELECT count(*) FROM wka_accounts') if self.has('wka_accounts') else self.one('SELECT count(*) FROM users')
        out['online'] = self.one('SELECT count(DISTINCT uid) FROM wka_sessions WHERE seen>?', (now - ONLINE_SEC,)) if self.has('wka_sessions') else None
        out['limited'] = self.one('SELECT count(*) FROM wctl_limits WHERE until>?', (now,))
        out['blocked'] = self.one('SELECT count(*) FROM wctl_blocks WHERE until=0 OR until>?', (now,))
        out['staff'] = self.one('SELECT count(*) FROM wctl_roles WHERE until=0 OR until>?', (now,))
        if self.has('wka_reports'):
            out['reported'] = self.one('SELECT count(DISTINCT target) FROM wka_reports WHERE done=0 AND target>0')
        elif self.has('soc_reports'):
            out['reported'] = self.one("SELECT count(DISTINCT target) FROM soc_reports WHERE status='open'")
        else:
            out['reported'] = 0
        out['muted'] = sum(1 for u in list(self.mutes) if self.muted(u))
        return out

    def _who(self, uid):
        try:
            s = self.ctl.short(uid)
            return s.get('name') or s.get('username') or '', s.get('avatar')
        except Exception:
            return '', None

    async def api_user(self, req, uid, b):
        t = self.ctl.target(req.query.get('uid'))
        st = self.strikes(t)
        notes = []
        for nid, actor, text, ts in self.db.execute('SELECT id, actor, text, ts FROM wctlx_notes WHERE uid=? ORDER BY id DESC LIMIT 20', (t,)):
            n, a = self._who(actor)
            notes.append({'id': nid, 'by': actor, 'by_name': n, 'by_avatar': a, 'text': text, 'ts': ts})
        sent = self.one('SELECT count(*) FROM wme_gifts WHERE sender=?', (t,)) if self.has('wme_gifts') else 0
        recv = self.one('SELECT count(*) FROM wme_gifts WHERE recipient=?', (t,)) if self.has('wme_gifts') else 0
        if self.has('wm70_cinema_gifts'):
            sent += self.one('SELECT count(*) FROM wm70_cinema_gifts WHERE sender=?', (t,))
            recv += self.one('SELECT count(*) FROM wm70_cinema_gifts WHERE recipient=?', (t,))
        s = self.seen(t)
        return {'ok': True, 'uid': t, 'strikes': {'n': len(st), 'max': 3, 'items': [{'id': i, 'by': a, 'reason': r, 'ts': ts} for i, a, r, ts in st[:10]]},
                'muted_until': self.muted(t) or 0, 'notes': notes, 'gifts': {'sent': sent, 'recv': recv},
                'online': bool(s and s > time.time() - ONLINE_SEC), 'last_ts': s or None}

    async def api_strike(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        self.ctl.guard(uid, t)
        reason = self.ctl.reason(b)
        now = int(time.time())
        applied = None
        with self.db:
            self.db.execute('INSERT INTO wctlx_strikes(uid, actor, reason, ts) VALUES(?,?,?,?)', (t, uid, reason, now))
            n = len(self.strikes(t))
            self.ctl.audit(uid, 'strike', t, reason=reason, n=n)
            if n == 2:
                cur = self.db.execute('SELECT until FROM wctl_limits WHERE uid=?', (t,)).fetchone()
                until = max(now + LIMIT_ON_2 * 86400, cur[0] if cur else 0)
                self.db.execute('INSERT OR REPLACE INTO wctl_limits(uid, actor, reason, until, ts) VALUES(?,?,?,?,?)', (t, uid, reason, until, now))
                self.ctl.audit(uid, 'limit', t, reason=reason, days=LIMIT_ON_2, auto='strike')
                applied = 'limit'
            elif n >= 3:
                self.db.execute('INSERT OR REPLACE INTO wctl_blocks(uid, actor, reason, ts, until) VALUES(?,?,?,?,?)', (t, uid, reason, now, 0))
                if self.has('wka_accounts'):
                    self.db.execute('UPDATE wka_accounts SET blocked=1 WHERE uid=?', (t,))
                try:
                    self.db.execute('DELETE FROM wka_sessions WHERE uid=?', (t,))
                except Exception:
                    pass
                self.ctl.audit(uid, 'block', t, reason=reason, days=0, auto='strike')
                applied = 'block'
        return {'ok': True, 'n': n, 'applied': applied, 'user': self.ctl.person(t, uid)}

    async def api_mute(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        self.ctl.guard(uid, t)
        hours = int(b.get('hours') or 0)
        now = int(time.time())
        if hours < 0 or hours > 720:
            raise CtlXError('bad_amount')
        with self.db:
            if hours:
                reason = self.ctl.reason(b)
                until = now + hours * 3600
                self.db.execute('INSERT OR REPLACE INTO wctlx_mutes(uid, actor, reason, until, ts) VALUES(?,?,?,?,?)', (t, uid, reason, until, now))
                self.ctl.audit(uid, 'mute', t, reason=reason, hours=hours)
            else:
                reason = self.ctl.reason(b, need=False)
                self.db.execute('DELETE FROM wctlx_mutes WHERE uid=?', (t,))
                self.ctl.audit(uid, 'unmute', t, reason=reason)
        if hours:
            self.mutes[t] = until
        else:
            self.mutes.pop(t, None)
        return {'ok': True, 'muted_until': self.muted(t) or 0}

    async def api_note(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        text = clean(b.get('text'), 300)
        if len(text) < 2:
            raise CtlXError('reason_needed')
        with self.db:
            self.db.execute('INSERT INTO wctlx_notes(uid, actor, text, ts) VALUES(?,?,?,?)', (t, uid, text, int(time.time())))
            self.ctl.audit(uid, 'note_add', t)
        return {'ok': True}

    # ------------------------------------------------------------ routes
    def lazy(self, fn, perm):
        box = [None]
        x = self

        async def run(req):
            if box[0] is None:
                if not x.hook(x.app or req.app):
                    from aiohttp import web
                    return web.json_response({'ok': False, 'err': 'not_ready'}, status=503)
                box[0] = x.ctl.handler(fn, perm)
            try:
                return await box[0](req)
            except CtlXError as e:
                return x.ctl.app.J({'ok': False, 'err': e.code}, e.status)
        return run

    def routes(self, app, h=None):
        self.app = app
        if not self.hook(app):
            async def later(_app):
                self.hook(_app)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
        r = app.router
        r.add_get('/api/ctlx/counts', self.lazy(self.api_counts, 'users.read'))
        r.add_get('/api/ctlx/user', self.lazy(self.api_user, 'users.read'))
        r.add_post('/api/ctlx/strike', self.lazy(self.api_strike, 'users.moderate'))
        r.add_post('/api/ctlx/mute', self.lazy(self.api_mute, 'users.moderate'))
        r.add_post('/api/ctlx/note', self.lazy(self.api_note, 'users.read'))
