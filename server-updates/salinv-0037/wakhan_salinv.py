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

v4 (salinv-0037, 2026-12-13, «بلیط زنده» approved 15:16): the link answer also carries the room (live count, now playing, up to 3 people
  inside) and the last people who came with my links (joiners); /join/<token> is the live-ticket page: inviter, cover, live, people inside
  (names and faces only when the room is open to everyone), time left, tickets left, «ورود به اتاق», Android download.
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
BRAND = '<svg id="wk-brand-logo-v1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="26" height="26" role="img" aria-label="واخان موزیک"><defs><clipPath id="wk-brand-clip-v1"><rect width="128" height="128" rx="30"/></clipPath><linearGradient id="wk-brand-shadow-v1" x1=".2" y1=".2" x2="1" y2="1"><stop stop-color="#000d54" stop-opacity=".65"/><stop offset="1" stop-color="#000d54" stop-opacity="0"/></linearGradient></defs><g clip-path="url(#wk-brand-clip-v1)"><rect width="128" height="128" fill="#0047ff"/><path d="M45.4 34.3 128 128H78L49.4 95.1 26.8 41.1ZM82.3 34.3 128 90V128H100L77.1 95.1Z" fill="url(#wk-brand-shadow-v1)"/><path d="M26.8 41.1 45.4 34.3C38.8 44.2 38.0 59.9 46.3 73.4L64 43.9 80.8 73.4C88.1 59.7 90.0 44.2 82.3 34.3L100.5 41.1C101 62.0 91.4 82.9 77.1 95.1L63.7 65.3 49.4 95.1C34.6 82.2 25.9 61.8 26.8 41.1Z" fill="#fff"/></g></svg>'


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
        print('wakhan salon invites v4: «nobody» is kept, invites logged for the banner, invite links with time and entry limits, live ticket', flush=True)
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


    def person(self, u, viewer=0):
        s = self._salon()
        try:
            p = dict(s.person(int(u), viewer)) if s is not None else {}
        except Exception:
            p = {}
        return {'id': int(u), 'name': str(p.get('name') or '')[:40], 'avatar': p.get('avatar') or ''}

    def room_now(self, code, viewer=0):
        """{name, photo, live, status, now, people:[3], open} — what the ticket shows about the room right now"""
        s = self._salon()
        out = {'name': '', 'photo': '', 'live': 0, 'status': '', 'now': '', 'people': [], 'open': False}
        if s is None:
            return out
        try:
            info = s.hall.info(code, viewer) or {}
            out['name'], out['photo'] = str(info.get('name') or '')[:60], str(info.get('photo') or '')
        except Exception:
            pass
        here = []
        try:
            c = (s.cin('r:' + code) if hasattr(s, 'cin') else None) or {}
        except Exception:
            c = {}
        try:
            n, st, now = s.live(code)
            out['live'], out['status'], out['now'] = int(n or 0), str(st or ''), str(now or '')[:60]
        except Exception:
            pass
        try:
            here = [int(u) for u in s.present(code)]
        except Exception:
            here = []
        out['live'] = max(out['live'], len(here))
        try:
            out['open'] = s.hall.allowed(code, 0, 'enter') is None
        except Exception:
            out['open'] = False
        out['people'] = [self.person(u, viewer) for u in here[:3]]
        return out

    def joiners(self, uid, code, n=5):
        rows = self.db.execute('SELECT j.uid FROM wkp_salon_link_joins j JOIN wkp_salon_links l ON l.token=j.token WHERE l.uid=? AND l.code=? GROUP BY j.uid ORDER BY MAX(j.ts) DESC LIMIT ?',
                               (int(uid), code, int(n))).fetchall()
        return [self.person(r[0], uid) for r in rows]

    def link_out(self, uid, code, r):
        tok, created, expires, mx, uses, life = r
        joined = self.db.execute('SELECT COUNT(DISTINCT j.uid) FROM wkp_salon_link_joins j JOIN wkp_salon_links l ON l.token=j.token WHERE l.uid=? AND l.code=?',
                                 (int(uid), code)).fetchone()[0]
        now = int(time.time())
        state = 'ok' if not (expires and expires <= now) and not (mx and uses >= mx) else ('full' if mx and uses >= mx else 'expired')
        room = self.room_now(code, uid)
        room.pop('open', None)
        return {'ok': True, 'token': tok, 'url': BASE + '/join/' + tok, 'code': code, 'life': life, 'expires': int(expires), 'max': int(mx), 'uses': int(uses),
                'joined': int(joined), 'state': state, 'joiners': self.joiners(uid, code), 'room': room}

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

    def left_text(self, expires):
        if not expires:
            return ''
        sec = int(expires) - int(time.time())
        if sec <= 0:
            return ''
        if sec < 3600:
            return 'تا %d دقیقه دیگر' % max(1, sec // 60)
        if sec < 86400:
            return 'تا %d ساعت دیگر' % (sec // 3600)
        return 'تا %d روز دیگر' % (sec // 86400)

    async def page(self, req):
        from aiohttp import web
        tok, r, err = self.check_token(req.match_info.get('token'))
        code, room, maker, expires, mx, uses = '', {'name': '', 'photo': '', 'live': 0, 'now': '', 'people': [], 'open': False}, None, 0, 0, 0
        if r:
            code, mk, expires, mx, uses = r[0], r[1], r[2], r[3], r[4]
            room = self.room_now(code, 0)
            maker = self.person(mk, 0)
            if not err and mx and uses >= mx:
                err = 'link_full'
        e = html.escape
        name = room['name'] or 'WAKHAN'
        photo = room['photo']
        msg = {'link_gone': ('این بلیط دیگر کار نمی‌کند', 'This invite does not work any more'), 'link_expired': ('وقت این بلیط تمام شده است', 'This invite has expired'),
               'link_full': ('بلیط‌های این دعوت تمام شده است', 'This invite has been used up')}.get(err)
        deep = 'wakhan://room/%s?i=%s' % (code, tok)
        ic = lambda d: '<svg viewBox="0 0 24 24">%s</svg>' % d
        I_PPL = ic('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.5 3.4-5.4 6.5-5.4s5.7 1.9 6.5 5.4"/>')
        I_CLK = ic('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>')
        I_TIX = ic('<path d="M4 8a2 2 0 0 0 2-2h12a2 2 0 0 0 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 0-2 2H6a2 2 0 0 0-2-2v-2a2 2 0 0 0 0-4z"/>')
        I_IN = ic('<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4M10 17l5-5-5-5M15 12H3"/>')
        I_DL = ic('<path d="M12 3v12M7 10l5 5 5-5"/><path d="M5 21h14"/>')
        av = lambda p, cls: '<span class="%s"><b>%s</b>%s</span>' % (cls, e((p.get('name') or 'W')[:1]), ('<img src="%s" alt="" onerror="this.remove()">' % e(p['avatar'])) if p.get('avatar') else '')
        live = int(room.get('live') or 0)
        chips = '<span class="chip lv"><i></i>زنده</span>' + ('<span class="chip gl">%s%d نفر داخل</span>' % (I_PPL, live) if live else '')
        now = ('<span class="now"><span class="eq"><i></i><i></i><i></i></span>در حال پخش: %s</span>' % e(room['now'])) if room.get('now') else ''
        ppl = ''
        P = room.get('people') or []
        if room.get('open') and P:
            names = '، '.join(e(p['name']) for p in P[:2] if p.get('name'))
            more = live - len(P)
            ppl = '<div class="ppl"><span class="st">%s%s</span><small>%s</small></div>' % (''.join(av(p, 'pa') for p in P), ('<span class="more">+%d</span>' % more) if more > 0 else '',
                                                                                        (names + (' و دیگران داخل هستند' if more > 0 or len(P) > 2 else ' داخل هستند')) if names else '')
        elif live:
            ppl = '<div class="ppl"><small>%d نفر همین حالا داخل هستند</small></div>' % live
        meta = []
        lt = self.left_text(expires)
        if lt:
            meta.append('<span class="t">%s%s</span>' % (I_CLK, lt))
        if mx:
            meta.append('<span class="s">%s%d بلیط مانده</span>' % (I_TIX, max(0, mx - uses)))
        inv = ('<div class="inv">%s<span><b>%s</b> تو را به این اتاق دعوت کرد</span></div>' % (av(maker, 'ma'), e(maker['name']))) if maker and maker.get('name') else ''
        if msg:
            body = '<p class="er">%s<br><small>%s</small></p><a class="dl" href="/download/Wakhan.apk">%sدانلود واخان برای Android</a>' % (e(msg[0]), e(msg[1]), I_DL)
        else:
            body = ('<a class="cta" href="%s">%sورود به اتاق</a><a class="dl" href="/download/Wakhan.apk">%sواخان را نداری؟ دانلود برای Android</a>'
                    '<p class="ft">با زدن «ورود به اتاق»، برنامهٔ واخان باز می‌شود</p>') % (e(deep), I_IN, I_DL)
        bg = ("background-image:url('%s')" % e(photo)) if photo else ''
        css = (
            "@font-face{font-family:Vazirmatn;src:url(/vazirmatn.woff2) format('woff2');font-weight:100 900;font-display:swap}"
            "*{box-sizing:border-box;margin:0;padding:0}html,body{min-height:100%}body{font-family:Vazirmatn,Tahoma,system-ui,sans-serif;color:#fff;background:#0b0820;-webkit-font-smoothing:antialiased;overflow-x:hidden}"
            "a{color:inherit;text-decoration:none}svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;flex:none}"
            ".bgw{position:fixed;inset:0;overflow:hidden}.bg{position:absolute;inset:-10%;background:#2a2052 center/cover;filter:blur(26px) saturate(1.3);opacity:.55}"
            ".bg2{position:fixed;inset:0;background:linear-gradient(180deg,rgba(11,8,32,.35),rgba(11,8,32,.85) 55%,#0b0820)}"
            ".in{position:relative;max-width:420px;margin:0 auto;padding:44px 22px 30px}"
            ".br{display:flex;align-items:center;justify-content:center;gap:8px;font-size:13px;font-weight:900;letter-spacing:2px}"
            ".inv{margin:22px auto 16px;display:flex;align-items:center;gap:10px;width:max-content;max-width:100%;padding:6px 6px 6px 14px;border-radius:24px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);font-size:13px;color:rgba(255,255,255,.8)}"
            ".inv b{color:#FFE7A3}.ma,.pa{position:relative;display:grid;place-items:center;border-radius:50%;overflow:hidden;flex:none;background:linear-gradient(145deg,#b39cff,#e0569a)}"
            ".ma img,.pa img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.ma b,.pa b{font-weight:900;color:#fff}"
            ".ma{width:36px;height:36px;box-shadow:0 0 0 2px #E8C46A}.ma b{font-size:14px}"
            ".tkw{perspective:900px;margin-top:6px}.tk{transform:rotateX(5deg);filter:drop-shadow(0 26px 34px rgba(0,0,0,.55)) drop-shadow(0 0 1px rgba(255,255,255,.35))}"
            ".cv{position:relative;height:190px;border-radius:26px 26px 0 0;overflow:hidden;background:#2a2052 center/cover}"
            ".cv:before{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(14,9,36,.05),rgba(14,9,36,.35) 45%,rgba(18,12,46,.97))}"
            ".cv .sh{position:absolute;inset:-40% -60%;background:linear-gradient(105deg,transparent 42%,rgba(255,255,255,.22) 50%,transparent 58%);animation:sh 6s cubic-bezier(.45,0,.2,1) infinite}"
            "@keyframes sh{0%,55%{transform:translateX(-40%)}85%,100%{transform:translateX(40%)}}"
            ".tg{position:absolute;top:12px;right:12px;display:flex;gap:6px;z-index:2}.chip{height:26px;padding:0 10px;border-radius:13px;display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:800;white-space:nowrap}"
            ".chip.lv{background:#e0335f;box-shadow:0 0 16px rgba(224,51,95,.6)}.chip.lv i{width:7px;height:7px;border-radius:50%;background:#fff}.chip.gl{background:rgba(12,8,30,.55);border:1px solid rgba(255,255,255,.22)}.chip svg{width:13px;height:13px}"
            ".nm{position:absolute;right:16px;left:16px;bottom:12px;z-index:2}.nm b{display:block;font-size:22px;font-weight:900;text-shadow:0 2px 10px rgba(0,0,0,.5)}"
            ".now{display:flex;align-items:center;gap:6px;margin-top:3px;font-size:12px;color:rgba(255,255,255,.82)}.eq{display:inline-flex;align-items:flex-end;gap:2px;height:12px}.eq i{width:3px;border-radius:2px;background:#5ee6d2;height:40%;animation:eq 1s ease-in-out infinite alternate;transform-origin:bottom}"
            ".eq i:nth-child(2){height:100%;animation-delay:-.4s}.eq i:nth-child(3){height:70%;animation-delay:-.7s}@keyframes eq{from{transform:scaleY(.4)}to{transform:scaleY(1)}}"
            ".pf{position:relative;height:22px;background:#1c1446}.pf:before,.pf:after{content:'';position:absolute;top:50%;width:26px;height:26px;margin-top:-13px;border-radius:50%;background:#0f0b26}.pf:before{left:-13px}.pf:after{right:-13px}"
            ".pf i{position:absolute;left:20px;right:20px;top:50%;border-top:2px dashed rgba(255,255,255,.18)}"
            ".bd{background:linear-gradient(180deg,#1c1446,#160f38);padding:10px 16px 16px;border-radius:0 0 26px 26px}"
            ".ppl{display:flex;align-items:center;gap:8px}.st{display:flex}.pa{width:28px;height:28px;border:2px solid #1c1446}.pa b{font-size:11px}.st>*+*{margin-right:-9px}"
            ".more{width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font-size:10.5px;font-weight:900;background:linear-gradient(145deg,#b39cff,#7a5cf0);border:2px solid #1c1446}.ppl small{font-size:12px;color:rgba(255,255,255,.7)}"
            ".meta{display:flex;gap:8px;margin-top:12px}.meta span{flex:1;height:44px;border-radius:14px;display:flex;align-items:center;justify-content:center;gap:6px;font-size:12px;font-weight:800;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12)}"
            ".meta svg{width:15px;height:15px}.meta .t{color:#ffd27a}.meta .s{color:#ff9fb3}"
            ".cta{margin-top:22px;height:60px;border-radius:22px;display:flex;align-items:center;justify-content:center;gap:10px;font-size:17px;font-weight:900;background:linear-gradient(120deg,#8a6cff,#c25bd8 55%,#ff6b8b);box-shadow:0 18px 34px -14px #c25bd8,inset 0 1px 0 rgba(255,255,255,.35)}"
            ".cta svg{width:21px;height:21px}.cta:active,.dl:active{transform:scale(.98)}"
            ".dl{margin-top:12px;height:50px;border-radius:18px;display:flex;align-items:center;justify-content:center;gap:8px;font-size:13.5px;font-weight:800;color:#d9cfff;background:rgba(255,255,255,.05);border:1px solid rgba(207,195,255,.3)}"
            ".ft{margin-top:16px;text-align:center;font-size:11px;color:rgba(255,255,255,.45)}.er{margin-top:20px;padding:16px;border-radius:18px;text-align:center;font-weight:800;color:#ffc2cf;background:rgba(255,107,139,.1);border:1px solid rgba(255,107,139,.4)}.er small{color:rgba(255,255,255,.6);font-weight:600}"
            "@media (prefers-reduced-motion:reduce){.cv .sh,.eq i{animation:none}.tk{transform:none}}")
        doc = ('<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0b0820">'
               '<title>%s · WAKHAN</title><meta property="og:title" content="%s"><meta property="og:description" content="%s">%s<style>%s</style></head>'
               '<body data-wk-join="1"><div class="bgw"><div class="bg" style="%s"></div></div><div class="bg2"></div><div class="in">'
               '<div class="br">%sWAKHAN</div>%s<div class="tkw"><div class="tk"><div class="cv" style="%s"><i class="sh"></i><div class="tg">%s</div><div class="nm"><b>%s</b>%s</div></div>'
               '<div class="pf"><i></i></div><div class="bd">%s%s</div></div></div>%s</div>%s</body></html>') % (
            e(name), e(name), e(('%s تو را دعوت کرد · ' % maker['name']) if maker and maker.get('name') else '') + 'دعوت به اتاق در واخان',
            ('<meta property="og:image" content="%s">' % e(BASE + photo if photo.startswith('/') else photo)) if photo else '', css,
            bg, BRAND, inv, bg, chips if not msg else '', e(name), now if not msg else '', ppl if not msg else '', ('<div class="meta">%s</div>' % ''.join(meta)) if meta and not msg else '',
            body, '' if msg else '<script>setTimeout(function(){location.href=%s},500)</script>' % json.dumps(deep))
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
