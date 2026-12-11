"""WAKHAN — salon door (cinema part 5, 2026-12-12).  wakhan_salon.py itself is not changed.

There is no «enter with a code» any more: every salon is found in «کشف سالون‌ها» (and followed ones in «سالون‌های من»).
  lists    locked salons are listed too, with 'lock': 'invite' (closed), 'friends' (friends only, viewer is not a friend)
           or 'approval' (the owner approves entries). Followed salons stay in «سالون‌های من» even when locked.
           Banned viewers still never see the salon.
  knock    tapping a locked salon knocks (the salon's own knock); the request goes to the owner AND the salon's admins
           (today: the salon assistant in room_hosts; later the admin role) — whoever answers first closes it for all.
Routes: GET /api/app/salon/requests (pending knocks of the salons I manage) · POST /api/app/salon/requests/answer
No new table; writes only what the owner's own admit / reject writes (wks_knocks, wks_members).
"""
import re, time

from wakhan_me import MeError

ORDER = {'watching': 0, 'music': 1, 'talking': 2, 'gaming': 2, 'idle': 3}


class SalonDoor:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db

    def init(self):
        pass

    @property
    def salon(self):
        sc = getattr(self.shop, 'salcard', None)
        return getattr(sc, 'salon', None) if sc else None

    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    # ------------------------------------------------------------ who may come in without knocking
    def lock_of(self, code, uid, info):
        s = self.salon
        try:
            owner = int(info['owner_id'])
            if owner == int(uid) or s.member(code, uid) or s.admitted(code, uid):
                return None
            if info.get('enter') == 'closed':
                return 'invite'
            if info.get('enter') == 'friends' and not s.friend(owner, uid):
                return 'friends'
            if s.setting(code).get('approval'):
                return 'approval'
        except Exception:
            return None
        return None

    def extra_row(self, code, uid):
        s = self.salon
        try:
            if not s.room_ok(code):
                return None
            info = s.hall.info(code, uid)
            if not info or not info.get('configured'):
                return None
            if s.hall.banned(int(info['owner_id']), int(uid), 'ban'):
                return None
            lock = self.lock_of(code, uid, info)
            if not lock:
                return None
            r = s.row(code, uid, info)
            if r:
                r['lock'] = lock
            return r
        except Exception:
            return None

    def extend(self, req, data, uid):
        s = self.salon
        if s is None or not isinstance(data, dict):
            return data
        path = getattr(getattr(req, 'rel_url', None), 'path', '') or getattr(req, 'path', '')
        lists = [data.get(k) for k in ('followed', 'joined', 'recent', 'items') if isinstance(data.get(k), list)]
        seen = {str(x.get('code')) for l in lists for x in l if isinstance(x, dict)}
        if isinstance(data.get('mine'), dict):
            seen.add(str(data['mine'].get('code')))
        if path.endswith('/salon/discover') and isinstance(data.get('items'), list):
            f = str(req.query.get('f') or 'all')
            q = re.sub(r'\s+', ' ', str(req.query.get('q') or '')).strip()[:40]
            try:
                directory = s.hall.directory(uid, q)
            except Exception:
                directory = []
            for h in directory:
                code = str(h.get('code') or '')
                if not code or code in seen:
                    continue
                seen.add(code)
                r = self.extra_row(code, uid)
                if not r:
                    continue
                st = r.get('status')
                if f == 'watch' and st != 'watching' or f == 'music' and st != 'music' or f == 'talk' and st != 'talking':
                    continue
                r['friend'] = bool(s.friend(r['owner'], uid))
                if f == 'friends' and not r['friend']:
                    continue
                data['items'].append(r)
            data['items'].sort(key=lambda r: (ORDER.get(r.get('status'), 3), -int(r.get('live') or 0)))
            del data['items'][60:]
        elif path.endswith('/salon/home') and isinstance(data.get('followed'), list):
            if s.has('wka_room_favorites'):
                for code, ts in self.q('SELECT code,ts FROM wka_room_favorites WHERE uid=? ORDER BY ts DESC LIMIT 120', int(uid)):
                    if code in seen or len(data['followed']) >= 50:
                        continue
                    seen.add(code)
                    r = self.extra_row(code, uid)
                    if r:
                        data['followed'].append(r)
        for l in lists:                                      # rows that were already there: approval / friends locks
            for r in l:
                if isinstance(r, dict) and 'lock' not in r:
                    try:
                        info = s.hall.info(r['code'], uid)
                        lk = self.lock_of(r['code'], uid, info) if info else None
                        if lk:
                            r['lock'] = lk
                    except Exception:
                        pass
        return data

    # ------------------------------------------------------------ the requests: owner + admins
    def managed(self, uid):
        s = self.salon
        out = []
        try:
            m = s.mine_code(uid)
            if m:
                out.append(m)
        except Exception:
            pass
        for (code,) in self.q('SELECT code FROM room_hosts WHERE uid=?', int(uid)):
            if code not in out:
                out.append(code)
        return out

    def may_answer(self, code, uid):
        return code in self.managed(uid)

    async def api_requests(self, req, uid):
        s = self.salon
        if s is None:
            return {'ok': True, 'manages': False, 'items': [], 'n': 0}
        codes = self.managed(uid)
        ttl = getattr(s, 'KNOCK_TTL', 600)
        now = time.time()
        items = []
        for code in codes:
            owner = s.owner_of(code)
            name = ''
            try:
                info = s.hall.info(code, uid)
                name = (info or {}).get('name') or ''
            except Exception:
                pass
            follows = {r[0] for r in self.q('SELECT uid FROM wka_room_favorites WHERE code=?', code)} if s.has('wka_room_favorites') else set()
            for t, ts in self.q("SELECT uid,ts FROM wks_knocks WHERE code=? AND status='pending' ORDER BY ts DESC LIMIT 50", code):
                if now - ts > ttl:
                    continue
                try:
                    p = s.person(int(t), uid) or {}
                except Exception:
                    p = {}
                items.append({'code': code, 'salon': name, 'uid': int(t), 'name': str(p.get('name') or p.get('username') or '')[:40],
                              'photo': p.get('avatar') or '/ava/%d' % int(t), 'ts': int(ts),
                              'friend': bool(owner and s.friend(int(owner), int(t))), 'follows': int(t) in follows})
        items.sort(key=lambda x: -x['ts'])
        return {'ok': True, 'manages': bool(codes), 'items': items, 'n': len(items)}

    def admit(self, code, t):
        s = self.salon
        now = int(time.time())
        with self.db:                                    # checked and written in one step, like the owner's own admit
            k = self.q('SELECT status,ts FROM wks_knocks WHERE code=? AND uid=?', code, t)
            if not k or k[0][0] != 'pending' or now - k[0][1] > getattr(s, 'KNOCK_TTL', 600):
                return 'expired'
            st = s.setting(code)
            if len([p for p in s.present(code) if p != t]) >= st['limit']:
                return 'full'
            self.db.execute("UPDATE wks_knocks SET status='admitted',ts=? WHERE code=? AND uid=?", (now, code, t))
            self.db.execute('INSERT OR IGNORE INTO wks_members VALUES(?,?,?,?)', (code, t, 'admit', now))
        return 'ok'

    def reject(self, code, t):
        with self.db:
            self.db.execute("UPDATE wks_knocks SET status='rejected',ts=? WHERE code=? AND uid=? AND status='pending'", (int(time.time()), code, t))
        return 'ok'

    async def api_answer(self, req, uid):
        s = self.salon
        if s is None:
            raise MeError('not_ready', 503)
        b = await self.shop.me.body(req)
        code = s.code_of(b.get('code'))
        if not self.may_answer(code, uid):
            raise MeError('not_allowed', 403)
        yes = b.get('ok') is True
        if b.get('all') is True:
            ttl, now = getattr(s, 'KNOCK_TTL', 600), time.time()
            targets = [int(r[0]) for r in self.q("SELECT uid,ts FROM wks_knocks WHERE code=? AND status='pending' ORDER BY ts", code) if now - r[1] <= ttl]
        else:
            try:
                targets = [int(b.get('uid'))]
            except (TypeError, ValueError):
                raise MeError('bad_input')
        res = {}
        for t in targets[:50]:
            res[str(t)] = self.admit(code, t) if yes else self.reject(code, t)
        c = None
        try:
            c = s.state(code)
            if c:
                s.n['cbump'](c)
        except Exception:
            pass
        return {'ok': True, 'done': res}

    def routes(self, app, h):
        app.router.add_get('/api/app/salon/requests', h(self.api_requests))
        app.router.add_post('/api/app/salon/requests/answer', h(self.api_answer))
        print('wakhan salon door: locked salons are listed, requests go to the owner and admins', flush=True)
