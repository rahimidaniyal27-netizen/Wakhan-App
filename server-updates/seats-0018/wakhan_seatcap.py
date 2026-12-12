"""WAKHAN — salon seats and presence (cinema part 11, 2026-12-12). wakhan_salon.py and wakhan_room_tools.py are not changed.

  - A salon has 4, 8, 10 or 16 seats. A request that tries to save any other count — the salon profile
    (POST /api/app/salon/profile, set.seats) or the room layout (POST /api/app/rooms/<code>/layout, seat_count) —
    is answered 400 bad_input before it reaches the salon.
  - Presence is automatic: the salon's seats plus 25 watchers (people in the salon who are not on a seat).
    A manual limit saved by an old app is simply not used; nobody present is ever removed.
  - Once, at start: a salon saved with another count moves to the next allowed count up (2 -> 4, 12 -> 16).
    Counts only grow, so nobody loses a seat.
"""
import functools

from aiohttp import web

ALLOWED = (4, 8, 10, 16)
WATCH = 25


def allowed_up(n):
    try:
        n = int(n)
    except Exception:
        return 10
    return next((a for a in ALLOWED if a >= n), ALLOWED[-1])


def bad_count(path, body):
    """the seat count a request tries to save, if it is not an allowed one"""
    if not isinstance(body, dict):
        return False
    if path.endswith('/layout'):
        if 'seat_count' not in body:
            return False
        n = body.get('seat_count')
    else:
        s = body.get('set')
        if not isinstance(s, dict) or 'seats' not in s:
            return False
        n = s.get('seats')
    return type(n) is not int or n not in ALLOWED


@web.middleware
async def guard(request, handler):
    p = request.path
    if request.method == 'POST' and (p == '/api/app/salon/profile' or (p.startswith('/api/app/rooms/') and p.endswith('/layout'))):
        try:
            body = await request.json()            # aiohttp keeps the body, the salon reads it again
        except Exception:
            body = None
        if bad_count(p, body):
            return web.json_response({'ok': False, 'err': 'bad_input'}, status=400)
    return await handler(request)


class SeatCap:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.moved, self.done = 0, {}

    @property
    def salon(self):
        sc = getattr(self.shop, 'salcard', None)
        return getattr(sc, 'salon', None) if sc else None

    def init(self):
        self.migrate()

    def migrate(self):
        try:
            rows = self.db.execute('SELECT code, seats FROM wka_room_layout').fetchall()
        except Exception:
            return
        with self.db:
            for code, n in rows:
                if n not in ALLOWED:
                    self.db.execute('UPDATE wka_room_layout SET seats=? WHERE code=?', (allowed_up(n), code))
                    self.moved += 1

    def hook(self):
        s = self.salon
        if s is None or 'presence' in self.done or not hasattr(type(s), 'setting'):
            return
        cls = type(s)
        orig = cls.setting

        @functools.wraps(orig)
        def setting(this, code, *a, **k):
            r = orig(this, code, *a, **k)
            try:
                if isinstance(r, dict):
                    r['limit'] = int(this.seats(code)) + WATCH
            except Exception:
                pass
            return r
        cls.setting = setting
        self.done['presence'] = 1

    def log(self):
        print('wakhan seat cap: seats %s, presence = seats + %d watchers, moved %d, hooked %s' % (
            '/'.join(map(str, ALLOWED)), WATCH, self.moved, ','.join(sorted(self.done)) or 'none'), flush=True)

    def routes(self, app, h):
        try:
            app.middlewares.append(guard)
            self.done['guard'] = 1
        except Exception:
            pass
        self.hook()

        async def later(app_):
            self.hook()
            self.log()
        try:
            app.on_startup.append(later)
        except Exception:
            self.log()
