"""WAKHAN — «ساعت سکوت» و «توقف موقت» for phone notifications (owner, 2026-12-11).
Only phone pushes are held back; every message, friend request and gift still arrives in the app as before.
  table wkq_quiet(uid, on_, a, b, tz, pause)   a/b = minutes after midnight in the person's own time zone, pause = unix time
  GET  /api/app/me/quiet                       → {ok, quiet:{on, from, to, tz, pause_until}}
  POST /api/app/me/quiet {on?, from?, to?, tz?, pause?}   pause = seconds from now (0 = resume, at most 48 h)
The push sender (WM_APP.push.send) is wrapped once: a silent person gets no phone push.
"""
import re, time
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

from wakhan_me import MeError

HM = re.compile(r'^([01]?\d|2[0-3]):([0-5]\d)$')
TZ = re.compile(r'^[A-Za-z][A-Za-z0-9_+\-]*(/[A-Za-z0-9_+\-]+){0,2}$')


def zone(name):
    if not name or not ZoneInfo or not TZ.match(name) or len(name) > 64:
        return None
    try:
        return ZoneInfo(name)
    except Exception:
        return None


class Quiet:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.hooked, self.ns = False, None

    def init(self):
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS wkq_quiet(uid INTEGER PRIMARY KEY, on_ INTEGER NOT NULL DEFAULT 0, '
                            'a INTEGER NOT NULL DEFAULT 1380, b INTEGER NOT NULL DEFAULT 480, tz TEXT NOT NULL DEFAULT \'\', '
                            'pause INTEGER NOT NULL DEFAULT 0)')

    def row(self, uid):
        r = self.db.execute('SELECT on_, a, b, tz, pause FROM wkq_quiet WHERE uid=?', (int(uid),)).fetchone()
        return r or (0, 1380, 480, '', 0)

    def view(self, uid):
        on, a, b, tz, pause = self.row(uid)
        now = int(time.time())
        return {'on': bool(on), 'from': '%02d:%02d' % divmod(a, 60), 'to': '%02d:%02d' % divmod(b, 60), 'tz': tz,
                'pause_until': pause if pause > now else 0}

    def silent(self, uid, now=None):
        try:
            on, a, b, tz, pause = self.row(uid)
        except Exception:
            return False
        now = time.time() if now is None else now
        if pause > now:
            return True
        if not on or a == b:
            return False
        z = zone(tz)
        t = datetime.fromtimestamp(now, z) if z else datetime.utcfromtimestamp(now)
        m = t.hour * 60 + t.minute
        return a <= m < b if a < b else (m >= a or m < b)

    # ------------------------------------------------------------ the push sender
    def find_push(self, ns):
        for get in (lambda: ns['WM_APP'].push, lambda: self.shop.n['WM_APP'].push, lambda: self.shop.me.app.push):
            try:
                p = get()
                if p is not None:
                    return p
            except Exception:
                pass
        return None

    def hook(self, ns):
        if self.hooked:
            return True
        push = self.find_push(ns)
        if not push or not callable(getattr(push, 'send', None)):
            return False
        if getattr(push.send, '_wk_quiet', False):
            self.hooked = True
            return True
        old = push.send
        quiet = self

        async def send(uid, *a, **k):
            try:
                if quiet.silent(uid):
                    return None
            except Exception:
                pass
            return await old(uid, *a, **k)
        send._wk_quiet = True
        push.send = send
        self.hooked = True
        print('wakhan quiet: phone pushes follow quiet hours', flush=True)
        return True

    # ------------------------------------------------------------ API
    async def api_quiet(self, req, uid):
        if not self.hooked:
            self.hook(self.ns)
        if req.method == 'POST':
            try:
                b = await req.clone(client_max_size=2048).json()
            except Exception:
                raise MeError('bad_input')
            if not isinstance(b, dict) or set(b) - {'on', 'from', 'to', 'tz', 'pause'}:
                raise MeError('bad_input')
            on, a, bb, tz, pause = self.row(uid)
            if 'on' in b:
                if type(b['on']) is not bool:
                    raise MeError('bad_input')
                on = int(b['on'])
            for key in ('from', 'to'):
                if key in b:
                    m = HM.match(str(b[key] or ''))
                    if not m:
                        raise MeError('bad_input')
                    v = int(m.group(1)) * 60 + int(m.group(2))
                    if key == 'from':
                        a = v
                    else:
                        bb = v
            if 'tz' in b:
                tz = str(b['tz'] or '') if zone(str(b['tz'] or '')) else tz
            if 'pause' in b:
                p = b['pause']
                if type(p) is not int or p < 0 or p > 172800:
                    raise MeError('bad_input')
                pause = int(time.time()) + p if p else 0
            with self.db:
                self.db.execute('INSERT INTO wkq_quiet(uid, on_, a, b, tz, pause) VALUES(?,?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET '
                                'on_=excluded.on_, a=excluded.a, b=excluded.b, tz=excluded.tz, pause=excluded.pause',
                                (int(uid), on, a, bb, tz, pause))
        return {'ok': True, 'quiet': self.view(uid), 'held': self.hooked}

    def routes(self, app, h):
        n = getattr(self.shop, 'n', None)
        if not (isinstance(n, dict) and 'WM_APP' in n):
            try:
                n = app.get('wakhan_namespace')
            except Exception:
                n = None
        self.ns = n
        if not self.hook(n):
            async def later(_app):                          # the push sender may be made after the shop: try again at start
                self.hook(self.ns)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
        r = app.router
        r.add_get('/api/app/me/quiet', h(self.api_quiet))
        r.add_post('/api/app/me/quiet', h(self.api_quiet))
