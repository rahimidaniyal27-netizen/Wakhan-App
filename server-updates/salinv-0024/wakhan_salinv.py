"""WAKHAN — «چه کسی مرا به سالون دعوت کند» (owner, 2026-12-11).  wakhan_salon.py itself is not changed.
  table wkp_salon_inv(uid PRIMARY KEY, v 'friends'|'none')
  GET  /api/app/me/salon_invites          → {ok, v}
  POST /api/app/me/salon_invites {v}      → {ok, v}
How it is kept: the two salon invite routes get a thin wrapper at start-up.
  GET  /api/app/salon/invite  → people who chose «none» are left out of the friends list you can invite
  POST /api/app/salon/invite  → while this request runs, the salon's own target() check refuses a person who chose «none»
                                (403 «privacy»); nothing is written and no message is sent.
Only friends could invite before; that stays exactly as it was.

v2 (salinv-0024, 2026-12-13, room part 19 «دعوت و پیوند»):
  GET  /api/app/salon/invite  → people who chose «none» stay IN the list with closed:true (the page shows «بسته»); still
                                nobody can invite them (POST refuses, as before)
  every invite that went through is logged: wkp_salon_invlog(id, code, src, dst, ts, seen)
  GET  /api/app/salon/invites/rx        → my invites of the last 3 hours whose room is live and that I am not inside:
                                          [{id, code, name, photo, present, from:{id,name,avatar}, ts}] (newest per room)
  POST /api/app/salon/invites/rx {id}   → I dismissed it (the inviter is not told)
"""
import contextvars, json, time

from wakhan_me import MeError

INVITING = contextvars.ContextVar('wk_salon_inviting', default=False)
PAIR = contextvars.ContextVar('wk_salon_invpair', default=None)   # [inviter, invitee] seen by friend() while inviting
RX_SEC = 3 * 3600
PATH = '/api/app/salon/invite'


class SalonInvites:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.none, self.hooked, self.salon, self.app = set(), False, None, None

    def init(self):
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_inv(uid INTEGER PRIMARY KEY, v TEXT NOT NULL DEFAULT 'friends')")
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_invlog(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, src INTEGER NOT NULL, dst INTEGER NOT NULL, ts INTEGER NOT NULL, seen INTEGER NOT NULL DEFAULT 0)")
            self.db.execute("CREATE INDEX IF NOT EXISTS wkp_salon_invlog_dst ON wkp_salon_invlog(dst, ts)")
        self.none = {int(r[0]) for r in self.db.execute("SELECT uid FROM wkp_salon_inv WHERE v='none'")}

    def closed(self, uid):
        try:
            return int(uid) in self.none
        except Exception:
            return False

    # ------------------------------------------------------------ find the salon object and its two routes
    @staticmethod
    def _salon_from(fn, depth=0):
        if fn is None or depth > 3:
            return None
        s = getattr(fn, '__self__', None)
        if s is not None and callable(getattr(s, 'target', None)) and callable(getattr(s, 'api_invite', None)):
            return s
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            if callable(v):
                got = SalonInvites._salon_from(v, depth + 1)
                if got is not None:
                    return got
        w = getattr(fn, '__wrapped__', None)
        return SalonInvites._salon_from(w, depth + 1) if w is not None else None

    def routes_of(self, app):
        out = {}
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                if info.get('path') == PATH and r.method in ('GET', 'POST'):
                    out[r.method] = r
        except Exception:
            pass
        return out

    def hook(self, app):
        if self.hooked:
            return True
        rs = self.routes_of(app)
        if 'GET' not in rs or 'POST' not in rs:
            return False
        salon = self._salon_from(rs['POST'].handler)
        if salon is None:
            n = getattr(self.shop, 'n', None) or {}
            for v in list(n.values()) if isinstance(n, dict) else []:
                if callable(getattr(v, 'target', None)) and callable(getattr(v, 'api_invite', None)):
                    salon = v
                    break
        if salon is None:
            return False
        me = self
        if not getattr(salon.target, '_wk_salinv', False):
            old_target = salon.target

            def target(x, *a, **k):
                t = old_target(x, *a, **k)
                if INVITING.get() and me.closed(t):
                    raise MeError('privacy', 403)
                return t
            target._wk_salinv = True
            salon.target = target
        if not getattr(getattr(salon, 'friend', None), '_wk_salinv', False) and callable(getattr(salon, 'friend', None)):
            old_friend = salon.friend

            def friend(a, b, *x, **k):
                ok = old_friend(a, b, *x, **k)
                if INVITING.get() and PAIR.get() is not None:
                    try:
                        PAIR.get()[:] = [int(a), int(b)]
                    except Exception:
                        pass
                return ok
            friend._wk_salinv = True
            salon.friend = friend
        post, get = rs['POST'], rs['GET']
        old_post, old_get = post.handler, get.handler

        async def post_h(request):
            code = ''
            try:
                b = await request.json()
                code = me.code(b.get('code')) if isinstance(b, dict) else ''
            except Exception:
                pass
            pair = []
            tok, ptok = INVITING.set(True), PAIR.set(pair)
            try:
                resp = await old_post(request)
            finally:
                INVITING.reset(tok)
                PAIR.reset(ptok)
            try:
                if getattr(resp, 'status', 0) == 200 and code and len(pair) == 2 and json.loads(resp.text).get('ok'):
                    me.log(code, pair[0], pair[1])
            except Exception:
                pass
            return resp

        async def get_h(request):
            resp = await old_get(request)
            try:
                if not me.none or getattr(resp, 'status', 200) != 200:
                    return resp
                data = json.loads(resp.text)
                fr = data.get('friends') if isinstance(data, dict) else None
                if isinstance(fr, list):
                    for f in fr:
                        if isinstance(f, dict) and me.closed(f.get('id')):
                            f['closed'], f['invited'] = True, False
                    from aiohttp import web
                    return web.json_response(data, status=resp.status)
            except Exception:
                pass
            return resp
        post._handler, get._handler = post_h, get_h
        self.salon, self.hooked = salon, True
        print('wakhan salon invites v2: «nobody» is kept, invites logged for the banner', flush=True)
        return True

    # ------------------------------------------------------------ invite log (for the «X دعوتت کرد» banner)
    def code(self, v):
        try:
            if self.salon is not None and callable(getattr(self.salon, 'code_of', None)):
                return str(self.salon.code_of(v) or '')
        except Exception:
            return ''
        return str(v or '').strip().upper()[:16]

    def log(self, code, src, dst):
        with self.db:
            self.db.execute('INSERT INTO wkp_salon_invlog(code, src, dst, ts) VALUES(?,?,?,?)', (code, int(src), int(dst), int(time.time())))
            self.db.execute('DELETE FROM wkp_salon_invlog WHERE ts < ?', (int(time.time()) - 7 * 86400,))

    def room(self, code, uid):
        s = self.salon
        info = None
        try:
            info = s.hall.info(code, uid) if s.room_ok(code) else None
        except Exception:
            info = None
        if not info:
            return None
        try:
            present = [int(x) for x in s.present(code)]
        except Exception:
            present = []
        return {'name': info.get('name') or '', 'photo': info.get('photo') or None, 'present': present}

    def person(self, pid, uid):
        try:
            p = self.salon.person(int(pid), int(uid)) or {}
        except Exception:
            p = {}
        return {'id': int(pid), 'name': p.get('name') or '', 'avatar': p.get('avatar') or '/ava/%d' % int(pid)}

    async def api_rx(self, req, uid):
        uid = int(uid)
        if req.method == 'POST':
            try:
                b = await req.json()
                i = int(b.get('id'))
            except Exception:
                raise MeError('bad_input')
            with self.db:
                self.db.execute('UPDATE wkp_salon_invlog SET seen=1 WHERE id=? AND dst=?', (i, uid))
            return {'ok': True}
        if self.salon is None:
            return {'ok': True, 'items': []}
        rows = self.db.execute('SELECT id, code, src, ts, seen FROM wkp_salon_invlog WHERE dst=? AND ts>=? ORDER BY ts DESC LIMIT 20',
                               (uid, int(time.time()) - RX_SEC)).fetchall()
        out, done = [], set()
        for i, code, src, ts, seen in rows:
            if code in done:
                continue
            done.add(code)
            if seen:
                continue
            r = self.room(code, uid)
            if not r or not r['present'] or uid in r['present']:
                continue
            out.append({'id': int(i), 'code': code, 'name': r['name'], 'photo': r['photo'], 'present': len(r['present']),
                        'from': self.person(src, uid), 'ts': int(ts)})
            if len(out) >= 3:
                break
        return {'ok': True, 'items': out}

    # ------------------------------------------------------------ API
    async def api(self, req, uid):
        if not self.hooked and self.app is not None:
            self.hook(self.app)
        if req.method == 'POST':
            try:
                b = await req.clone(client_max_size=1024).json()
            except Exception:
                raise MeError('bad_input')
            if not isinstance(b, dict) or set(b) != {'v'} or b['v'] not in ('friends', 'none'):
                raise MeError('bad_input')
            with self.db:
                self.db.execute('INSERT INTO wkp_salon_inv(uid, v) VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET v=excluded.v', (int(uid), b['v']))
            if b['v'] == 'none':
                self.none.add(int(uid))
            else:
                self.none.discard(int(uid))
        return {'ok': True, 'v': 'none' if self.closed(uid) else 'friends', 'held': self.hooked}

    def routes(self, app, h):
        self.app = app
        if not self.hook(app):
            async def later(_app):
                self.hook(_app)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
        r = app.router
        r.add_get('/api/app/me/salon_invites', h(self.api))
        r.add_post('/api/app/me/salon_invites', h(self.api))
        r.add_get('/api/app/salon/invites/rx', h(self.api_rx))
        r.add_post('/api/app/salon/invites/rx', h(self.api_rx))
