"""WAKHAN voice-room reactions, server side (srv-rx 0001).

POST /api/app/salon/react        {code, e, c, to?}   -> {ok, id, seat}
GET  /api/app/salon/react/since  ?code=..&after=id   -> {ok, last, events:[{id,s,c,to,ts,mine}]}

In memory only (no DB writes). Per room: ring of the last 50 events with a
monotonic id. Rooms with no events for 10 minutes are dropped.
Settings: optional DB row wkm_settings 'rx_duo_codes' (comma list of duo codes). No .env keys.
Loaded from wakhan_shop.py by a 4-line block that calls hook(shop, app, h).
"""
import re
import time
from collections import deque

try:
    from wakhan_me import MeError
except Exception:  # tests / stand-alone
    class MeError(Exception):
        def __init__(self, msg, status=400):
            super().__init__(msg)
            self.msg, self.status = msg, status

CODE_RE = re.compile(r'^(dice:[1-6]|[0-9a-f_]{4,24})$')
PLAIN_RE = re.compile(r'^[0-9a-f_]{4,24}$')
RING = 50
PAGE = 20
GAP_USER = 1.2          # s between two reactions of one user
PER_MIN = 20            # per room member
IDLE_TTL = 600          # s without events -> room dropped
SWEEP_EVERY = 30
MAX_SEAT = 32


class Room:
    __slots__ = ('ring', 'next', 'last', 'hits')

    def __init__(self, now):
        self.ring, self.next, self.last, self.hits = deque(maxlen=RING), 1, now, {}


class Reactions:
    def __init__(self, shop=None, clock=time.monotonic, wall=time.time):
        self.shop, self.clock, self.wall = shop, clock, wall
        self.rooms = {}
        self.gap = {}                   # uid -> monotonic time of last accepted reaction
        self.swept = clock()
        self.duo_cache = (0.0, frozenset())

    # ---------------------------------------------------------- room state
    def salon(self):
        return getattr(getattr(self.shop, 'salcard', None), 'salon', None)

    def state(self, code):
        """(seats list, set of member ids) or None when the room state is not known"""
        s = self.salon()
        if s is None:
            return None
        n = getattr(s, 'n', None) or {}
        c = (n.get('CIN') or {}).get('r:' + code) or {}
        v = (n.get('CV') or {}).get('r:' + code) or {}
        seats, members = [], set()
        for x in (c.get('seats') or [])[:MAX_SEAT]:
            try:
                u = int(x['id']) if x else 0
            except Exception:
                u = 0
            seats.append(u)
            if u:
                members.add(u)
        for k in (v.get('m') or {}):
            try:
                members.add(int(k))
            except Exception:
                pass
        return seats, members

    def duo_codes(self):
        t, val = self.duo_cache
        now = self.clock()
        if now - t < 60 and t:
            return val
        out = frozenset()
        try:
            row = self.shop.db.execute("SELECT v FROM wkm_settings WHERE k='rx_duo_codes'").fetchone()
            if row and row[0]:
                out = frozenset(x for x in (p.strip() for p in str(row[0]).split(',')) if PLAIN_RE.match(x))
        except Exception:
            pass
        self.duo_cache = (now or 1e-9, out)
        return out

    # ---------------------------------------------------------- housekeeping
    def sweep(self, now):
        if now - self.swept < SWEEP_EVERY:
            return
        self.swept = now
        for k in [k for k, r in self.rooms.items() if now - r.last > IDLE_TTL]:
            del self.rooms[k]
        for u in [u for u, t in self.gap.items() if now - t > 60]:
            del self.gap[u]

    @staticmethod
    def clean_code(v):
        return re.sub(r'[^A-Za-z0-9]', '', str(v or ''))[:40]

    # ---------------------------------------------------------- endpoints
    async def api_react(self, req, uid):
        try:
            b = await req.json()
        except Exception:
            raise MeError('bad_input')
        if not isinstance(b, dict):
            raise MeError('bad_input')
        code = self.clean_code(b.get('code')) if isinstance(b.get('code'), str) else ''
        c = b.get('c')
        if not code or not isinstance(c, str) or not CODE_RE.match(c):
            raise MeError('bad_input')
        to = b.get('to')
        if to is not None:
            if isinstance(to, bool) or not isinstance(to, int) or not (0 <= to < MAX_SEAT):
                raise MeError('bad_input')
            if c not in self.duo_codes():
                raise MeError('bad_input')
        st = self.state(code)
        if st is None:
            raise MeError('not_ready', 503)
        seats, members = st
        uid = int(uid)
        if uid not in members:
            raise MeError('not_in_room', 403)
        now = self.clock()
        self.sweep(now)
        if now - self.gap.get(uid, -1e9) < GAP_USER:
            raise MeError('too_many', 429)
        room = self.rooms.get(code)
        hits = room.hits.get(uid) if room else None
        if hits is not None:
            while hits and now - hits[0] > 60:
                hits.popleft()
            if len(hits) >= PER_MIN:
                raise MeError('too_many', 429)
        seat = seats.index(uid) if uid in seats else -1
        if seat < 0:                       # watcher / voice only: nothing to show on a seat
            return {'ok': True, 'queued': False}
        if to is not None and (to >= len(seats) or not seats[to] or to == seat):
            raise MeError('bad_input')
        if room is None:
            room = self.rooms[code] = Room(now)
        self.gap[uid] = now
        room.hits.setdefault(uid, deque()).append(now)
        eid = room.next
        room.next += 1
        room.last = now
        room.ring.append({'id': eid, 's': seat, 'c': c, 'to': to, 'ts': int(self.wall()), 'u': uid})
        return {'ok': True, 'queued': True, 'id': eid, 'seat': seat}

    async def api_since(self, req, uid):
        code = self.clean_code(req.query.get('code'))
        if not code:
            raise MeError('bad_input')
        st = self.state(code)
        if st is None:
            raise MeError('not_ready', 503)
        if int(uid) not in st[1]:
            raise MeError('not_in_room', 403)
        self.sweep(self.clock())
        room = self.rooms.get(code)
        last = room.next - 1 if room else 0
        raw = req.query.get('after')
        if raw is None or raw == '':           # first call: only learn the current id, no history replay
            return {'ok': True, 'last': last, 'events': []}
        try:
            after = int(raw)
        except Exception:
            raise MeError('bad_input')
        if after < 0 or after > last:          # unknown cursor (room expired / server restarted)
            return {'ok': True, 'last': last, 'events': [], 'reset': after > last}
        out = []
        if room:
            for e in room.ring:
                if e['id'] > after:
                    out.append({'id': e['id'], 's': e['s'], 'c': e['c'], 'to': e['to'], 'ts': e['ts'], 'mine': e['u'] == int(uid)})
                    if len(out) >= PAGE:
                        break
        return {'ok': True, 'last': out[-1]['id'] if out else last, 'events': out}

    def routes(self, app, h):
        app.router.add_post('/api/app/salon/react', h(self.api_react))
        app.router.add_get('/api/app/salon/react/since', h(self.api_since))
        print('wakhan reactions: salon react + since (in memory, ring 50)', flush=True)


def hook(shop, app, h):
    """called once by the loader in wakhan_shop.py"""
    if getattr(shop, 'reactions', None) is None:
        shop.reactions = Reactions(shop)
        shop.reactions.routes(app, h)
