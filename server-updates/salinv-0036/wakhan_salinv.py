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

v3 (salinv-0036, 2026-12-13, part 19 link options «اعتبار پیوند» / «تعداد ورود», approved 2026-12-12 17:06):
  wkp_salon_links(token, code, uid, created, expires, max_uses, uses, revoked) · wkp_salon_link_joins(token, uid, ts)
  GET  /api/app/salon/link?code=                  → {ok, token, url, expires, life, max, uses, joined}   (my current link; made on first use: never / unlimited)
  POST /api/app/salon/link {code, life, max}      → a new link (the old one stops working); life 30m|1h|1d|7d|never, max 1|5|10|50|0 (0 = unlimited)
  POST /api/app/salon/link/use {token}            → {ok, code, granted}   counts one join per person; a link made by the room's owner lets that
                                                    person in even when the room is closed / friends only / needs approval (made a room member)
  GET  /join/<token>                              → small public page: room name + photo, «باز کردن در واخان» (wakhan://room/CODE?i=TOKEN), download
"""
import contextvars, html, json, re, secrets, time

from wakhan_me import MeError

INVITING = contextvars.ContextVar('wk_salon_inviting', default=False)
PAIR = contextvars.ContextVar('wk_salon_invpair', default=None)   # [inviter, invitee] seen by friend() while inviting
RX_SEC = 3 * 3600
PATH = '/api/app/salon/invite'
LIFE = {'30m': 1800, '1h': 3600, '1d': 86400, '7d': 7 * 86400, 'never': 0}
MAXES = (0, 1, 5, 10, 50)
BASE = 'https://music.kabulcafe.uk'


class SalonInvites:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.none, self.hooked, self.salon, self.app = set(), False, None, None

    def init(self):
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_inv(uid INTEGER PRIMARY KEY, v TEXT NOT NULL DEFAULT 'friends')")
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_invlog(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, src INTEGER NOT NULL, dst INTEGER NOT NULL, ts INTEGER NOT NULL, seen INTEGER NOT NULL DEFAULT 0)")
            self.db.execute("CREATE INDEX IF NOT EXISTS wkp_salon_invlog_dst ON wkp_salon_invlog(dst, ts)")
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_links(token TEXT PRIMARY KEY, code TEXT NOT NULL, uid INTEGER NOT NULL, created INTEGER NOT NULL, expires INTEGER NOT NULL DEFAULT 0, max_uses INTEGER NOT NULL DEFAULT 0, uses INTEGER NOT NULL DEFAULT 0, revoked INTEGER NOT NULL DEFAULT 0, life TEXT NOT NULL DEFAULT 'never')")
            self.db.execute("CREATE INDEX IF NOT EXISTS wkp_salon_links_owner ON wkp_salon_links(uid, code, revoked)")
            self.db.execute("CREATE TABLE IF NOT EXISTS wkp_salon_link_joins(token TEXT NOT NULL, uid INTEGER NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(token, uid))")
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
        print('wakhan salon invites v3: «nobody» is kept, invites logged for the banner, invite links with time and entry limits', flush=True)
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


    # ------------------------------------------------------------ invite links with a time limit and an entry limit (v3)
    def _salon(self):
        if self.salon is None and self.app is not None:
            self.hook(self.app)
        return self.salon

    def can_see(self, code, uid):
        s = self._salon()
        try:
            info = s.hall.info(code, uid) if s is not None and s.room_ok(code) else None
            return bool(info) and (not hasattr(s, 'visible') or s.visible(code, uid, info))
        except Exception:
            return False

    def link_row(self, uid, code):
        now = int(time.time())
        r = self.db.execute('SELECT token, created, expires, max_uses, uses, life FROM wkp_salon_links WHERE uid=? AND code=? AND revoked=0 ORDER BY created DESC LIMIT 1', (int(uid), code)).fetchone()
        return r

    def new_link(self, uid, code, life='never', mx=0):
        now = int(time.time())
        tok = secrets.token_urlsafe(9).replace('-', 'x').replace('_', 'y')[:12]
        with self.db:
            self.db.execute('UPDATE wkp_salon_links SET revoked=1 WHERE uid=? AND code=? AND revoked=0', (int(uid), code))
            self.db.execute('INSERT INTO wkp_salon_links(token, code, uid, created, expires, max_uses, uses, revoked, life) VALUES(?,?,?,?,?,?,0,0,?)',
                            (tok, code, int(uid), now, now + LIFE[life] if LIFE[life] else 0, int(mx), life))
        return self.link_row(uid, code)

    def link_out(self, uid, code, r):
        tok, created, expires, mx, uses, life = r
        joined = self.db.execute('SELECT COUNT(DISTINCT j.uid) FROM wkp_salon_link_joins j JOIN wkp_salon_links l ON l.token=j.token WHERE l.uid=? AND l.code=?',
                                 (int(uid), code)).fetchone()[0]
        now = int(time.time())
        state = 'ok' if not (expires and expires <= now) and not (mx and uses >= mx) else ('full' if mx and uses >= mx else 'expired')
        return {'ok': True, 'token': tok, 'url': BASE + '/join/' + tok, 'code': code, 'life': life, 'expires': int(expires), 'max': int(mx), 'uses': int(uses),
                'joined': int(joined), 'state': state}

    async def api_link(self, req, uid):
        uid = int(uid)
        if req.method == 'POST':
            try:
                b = await req.json()
            except Exception:
                raise MeError('bad_input')
            code = self.code((b or {}).get('code'))
            life = str((b or {}).get('life') or 'never')
            try:
                mx = int((b or {}).get('max') or 0)
            except Exception:
                raise MeError('bad_input')
            if not code or life not in LIFE or mx not in MAXES:
                raise MeError('bad_input')
            if not self.can_see(code, uid):
                raise MeError('not_found', 404)
            r = self.new_link(uid, code, life, mx)
            return self.link_out(uid, code, r)
        code = self.code(req.query.get('code'))
        if not code or not self.can_see(code, uid):
            raise MeError('not_found', 404)
        r = self.link_row(uid, code)
        if r is None:
            r = self.new_link(uid, code)
        return self.link_out(uid, code, r)

    def check_token(self, tok):
        tok = re.sub(r'[^A-Za-z0-9]', '', str(tok or ''))[:16]
        r = self.db.execute('SELECT code, uid, expires, max_uses, uses, revoked FROM wkp_salon_links WHERE token=?', (tok,)).fetchone() if tok else None
        if not r:
            return tok, None, 'link_gone'
        code, owner, expires, mx, uses, revoked = r
        now = int(time.time())
        if revoked:
            return tok, r, 'link_gone'
        if expires and expires <= now:
            return tok, r, 'link_expired'
        return tok, r, None

    async def api_use(self, req, uid):
        uid = int(uid)
        try:
            b = await req.json()
        except Exception:
            raise MeError('bad_input')
        tok, r, err = self.check_token((b or {}).get('token'))
        if err:
            raise MeError(err, 410)
        code, maker, expires, mx, uses, revoked = r
        s = self._salon()
        now = int(time.time())
        with self.db:
            seen = self.db.execute('SELECT 1 FROM wkp_salon_link_joins WHERE token=? AND uid=?', (tok, uid)).fetchone()
            if not seen and uid != int(maker):
                if mx and uses >= mx:
                    raise MeError('link_full', 410)
                self.db.execute('INSERT OR IGNORE INTO wkp_salon_link_joins(token, uid, ts) VALUES(?,?,?)', (tok, uid, now))
                self.db.execute('UPDATE wkp_salon_links SET uses=uses+1 WHERE token=?', (tok,))
        granted = False
        try:
            if s is not None and uid != int(maker) and s.is_owner(code, int(maker)):
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO wks_members(code, uid, via, ts) VALUES(?,?,?,?)", (code, uid, 'link', now))
                granted = True
        except Exception:
            granted = False
        return {'ok': True, 'code': code, 'granted': granted}

    async def page(self, req):
        from aiohttp import web
        tok, r, err = self.check_token(req.match_info.get('token'))
        name, photo, code = '', '', ''
        if r:
            code = r[0]
            try:
                info = self._salon().hall.info(code, 0) if self._salon() is not None else None
                name, photo = str((info or {}).get('name') or ''), str((info or {}).get('photo') or '')
            except Exception:
                pass
            if not err and r[3] and r[4] >= r[3]:
                err = 'link_full'
        e = html.escape
        msg = {'link_gone': ('این پیوند دیگر کار نمی‌کند', 'This link does not work any more'), 'link_expired': ('وقت این پیوند تمام شده است', 'This link has expired'),
               'link_full': ('ظرفیت این پیوند پر شده است', 'This link has been used up')}.get(err)
        deep = 'wakhan://room/%s?i=%s' % (code, tok)
        body = ('<p class="er">%s<br><small>%s</small></p>' % (e(msg[0]), e(msg[1]))) if msg else (
            '<a class="go" href="%s">باز کردن در واخان</a><a class="dl" href="/download/Wakhan.apk">واخان را ندارید؟ دانلود کنید</a>' % e(deep))
        doc = ('<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>%s · WAKHAN</title><meta property="og:title" content="%s"><meta property="og:description" content="دعوت به اتاق در واخان">%s'
               '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;font-family:Vazirmatn,system-ui,sans-serif;color:#fff;'
               'background:radial-gradient(120%% 60%% at 50%% 0,rgba(138,108,255,.35),transparent 60%%),linear-gradient(180deg,#1d1544,#0f0b28)}'
               '.c{width:min(340px,88vw);text-align:center;padding:26px 20px;border-radius:28px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14)}'
               '.ph{width:96px;height:96px;margin:0 auto 12px;border-radius:30px;background:#2a2052 center/cover;box-shadow:0 0 0 3px rgba(255,255,255,.2)}'
               'small{color:rgba(255,255,255,.65)}h1{font-size:20px;margin:6px 0 4px}.go,.dl{display:block;margin-top:14px;padding:13px;border-radius:18px;text-decoration:none;font-weight:800}'
               '.go{background:linear-gradient(135deg,#b39cff,#7a5cf0);color:#fff}.dl{color:#cfc3ff;border:1px solid rgba(207,195,255,.35)}.er{margin-top:14px;color:#ffb3c0;font-weight:800}</style></head>'
               '<body data-wk-join="1"><div class="c"><div class="ph" style="background-image:url(\'%s\')"></div><small>دعوت به اتاق</small><h1>%s</h1>%s</div>%s</body></html>') % (
            e(name or 'WAKHAN'), e(name or 'WAKHAN'), ('<meta property="og:image" content="%s">' % e(BASE + photo if photo.startswith('/') else photo)) if photo else '',
            e(photo), e(name or 'WAKHAN'), body, '' if msg else '<script>setTimeout(function(){location.href=%s},400)</script>' % json.dumps(deep))
        return web.Response(text=doc, content_type='text/html', headers={'Cache-Control': 'no-store'})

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
        r.add_get('/api/app/salon/link', h(self.api_link))
        r.add_post('/api/app/salon/link', h(self.api_link))
        r.add_post('/api/app/salon/link/use', h(self.api_use))
        try:
            r.add_get('/join/{token}', self.page)
        except Exception as e:
            print('wakhan salon invites: /join page not added (%s)' % e, flush=True)
