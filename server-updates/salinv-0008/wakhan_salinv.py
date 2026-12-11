"""WAKHAN — «چه کسی مرا به سالون دعوت کند» (owner, 2026-12-11).  wakhan_salon.py itself is not changed.
  table wkp_salon_inv(uid PRIMARY KEY, v 'friends'|'none')
  GET  /api/app/me/salon_invites          → {ok, v}
  POST /api/app/me/salon_invites {v}      → {ok, v}
How it is kept: the two salon invite routes get a thin wrapper at start-up.
  GET  /api/app/salon/invite  → people who chose «none» are left out of the friends list you can invite
  POST /api/app/salon/invite  → while this request runs, the salon's own target() check refuses a person who chose «none»
                                (403 «privacy»); nothing is written and no message is sent.
Only friends could invite before; that stays exactly as it was.
"""
import contextvars, json

from wakhan_me import MeError

INVITING = contextvars.ContextVar('wk_salon_inviting', default=False)
PATH = '/api/app/salon/invite'


class SalonInvites:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.none, self.hooked, self.salon, self.app = set(), False, None, None

    def init(self):
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_inv(uid INTEGER PRIMARY KEY, v TEXT NOT NULL DEFAULT 'friends')")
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
        post, get = rs['POST'], rs['GET']
        old_post, old_get = post.handler, get.handler

        async def post_h(request):
            tok = INVITING.set(True)
            try:
                return await old_post(request)
            finally:
                INVITING.reset(tok)

        async def get_h(request):
            resp = await old_get(request)
            try:
                if not me.none or getattr(resp, 'status', 200) != 200:
                    return resp
                data = json.loads(resp.text)
                fr = data.get('friends') if isinstance(data, dict) else None
                if isinstance(fr, list):
                    data['friends'] = [f for f in fr if not (isinstance(f, dict) and me.closed(f.get('id')))]
                    from aiohttp import web
                    return web.json_response(data, status=resp.status)
            except Exception:
                pass
            return resp
        post._handler, get._handler = post_h, get_h
        self.salon, self.hooked = salon, True
        print('wakhan salon invites: «nobody» is kept for salon invitations', flush=True)
        return True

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
