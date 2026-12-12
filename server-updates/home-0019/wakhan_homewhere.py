"""WAKHAN — where are my friends (app home, 2026-12-12).  wakhan_salon.py is not changed.

GET /api/app/home/where  ->  {ok, friends: {"<uid>": {kind:'salon', code, name} | {kind:'game', game}}}
  Only the viewer's accepted friends, only salons the viewer may see (same rule as the salon lists), and only
  a game a friend is hosting right now (ludo, chess, fiskot, ono, patpal, bazaar). Nothing is written.
"""
import time

GAMES = {'ludo', 'chess', 'fiskot', 'ono', 'patpal', 'bazaar'}
DONE = {'finished', 'ended', 'done', 'over', 'cancelled', 'canceled', 'closed', 'abandoned', 'expired', 'aborted'}
MAX_ROOMS = 400


class HomeWhere:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db

    def init(self):
        pass

    def salon(self):
        return getattr(getattr(self.shop, 'salcard', None), 'salon', None)

    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    @staticmethod
    def present(salon, code):
        n = getattr(salon, 'n', None) or {}
        c = (n.get('CIN') or {}).get('r:' + code) or {}
        v = (n.get('CV') or {}).get('r:' + code) or {}
        out = []
        for x in c.get('seats') or []:
            try:
                if x and int(x['id']) not in out:
                    out.append(int(x['id']))
            except Exception:
                pass
        for k in (v.get('m') or {}):
            try:
                if int(k) not in out:
                    out.append(int(k))
            except Exception:
                pass
        return out

    def hosts(self):
        """running Wakhan games: {host uid: game id}"""
        now, out = time.time(), {}
        for game, status, host, updated in self.q('SELECT game, status, host, updated FROM wkg_matches'):
            try:
                g, st, t = str(game or '').lower(), str(status or '').lower(), float(updated or 0)
                if t > 1e12:
                    t /= 1000
                if g in GAMES and st not in DONE and now - t < 900 and host:
                    out[int(host)] = g
            except Exception:
                pass
        return out

    def where(self, viewer):
        s, out, cache = self.salon(), {}, {}
        if s is None:
            return out

        def friend(u):
            if u not in cache:
                try:
                    cache[u] = bool(s.friend(int(viewer), int(u)))
                except Exception:
                    cache[u] = False
            return cache[u]
        n = getattr(s, 'n', None) or {}
        codes = []
        for table in ('CIN', 'CV'):
            for k in list((n.get(table) or {}).keys()):
                k = str(k)
                if k.startswith('r:') and k[2:] not in codes:
                    codes.append(k[2:])
        for code in codes[:MAX_ROOMS]:
            inside = [u for u in self.present(s, code) if u != int(viewer) and str(u) not in out and friend(u)]
            if not inside:
                continue
            try:
                info = s.hall.info(code, viewer)
                if not info or not s.visible(code, viewer, info):
                    continue
                name = str(info.get('name') or '')[:60]
            except Exception:
                continue
            for u in inside:
                out[str(u)] = {'kind': 'salon', 'code': code, 'name': name}
        for host, game in self.hosts().items():
            if host != int(viewer) and str(host) not in out and friend(host):
                out[str(host)] = {'kind': 'game', 'game': game}
        return out

    async def api(self, req, uid):
        return {'ok': True, 'friends': self.where(int(uid))}

    def routes(self, app, h):
        app.router.add_get('/api/app/home/where', h(self.api))
        print('wakhan home where: friends in salons and games for the app home', flush=True)
