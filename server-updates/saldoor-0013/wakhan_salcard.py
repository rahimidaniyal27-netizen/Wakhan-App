"""WAKHAN — the salon ticket (cinema parts 2+3, 2026-12-11; part 4 adds cover + bio through wakhan_salcover).  wakhan_salon.py itself is not changed.
The two salon lists get a thin wrapper at start-up and each salon in them gets three more fields:
  top      up to 3 people: who sent the most gifts in this salon in the last 7 days, then people inside now
           [{id, name, photo}]
  friends  names of the viewer's friends who are inside now (at most 2)
  game     the game running in the salon now: 'guess' (the salon's guessing round) or the id of a Wakhan game
           (ludo, chess, fiskot, ono, patpal, bazaar) whose host is inside; a quiet or talking salon then shows
           status 'gaming'.
Routes: GET /api/app/salon/home and GET /api/app/salon/discover (answers keep every field they had).
No new table, nothing written.
"""
import json, time

LISTS = ('/api/app/salon/home', '/api/app/salon/discover')
GAMES = {'ludo', 'chess', 'fiskot', 'ono', 'patpal', 'bazaar'}
DONE = {'finished', 'ended', 'done', 'over', 'cancelled', 'canceled', 'closed', 'abandoned', 'expired', 'aborted'}


class SalonCards:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.hooked, self.salon, self.app = False, None, None

    def init(self):
        pass

    # ------------------------------------------------------------ helpers
    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    def present(self, code):
        n = getattr(self.salon, 'n', None) or {}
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

    def person(self, uid, viewer):
        try:
            p = self.salon.person(uid, viewer) or {}
        except Exception:
            p = {}
        return {'id': int(uid), 'name': str(p.get('name') or p.get('username') or '')[:40], 'photo': p.get('avatar') or '/ava/%d' % int(uid)}

    def friend(self, a, b):
        try:
            return bool(self.salon.friend(int(a), int(b)))
        except Exception:
            return False

    def top(self, code, viewer, inside):
        week = int(time.time()) - 7 * 86400
        ids = [int(r[0]) for r in self.q('SELECT sender, COUNT(*) c FROM wm70_cinema_gifts WHERE room=? AND ts>=? GROUP BY sender ORDER BY c DESC, MAX(ts) DESC LIMIT 3', code, week) if r[0]]
        for u in inside:
            if len(ids) >= 3:
                break
            if u not in ids:
                ids.append(u)
        return [self.person(u, viewer) for u in ids[:3]]

    def matches(self):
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

    def guessing(self, code):
        now = int(time.time())
        return bool(self.q('SELECT 1 FROM wka_room_rounds WHERE code=? AND starts<=? AND ends>? LIMIT 1', code, now, now))

    def enrich(self, data, viewer, req=None):
        door = getattr(self.shop, 'saldoor', None)          # locked salons in the lists (cinema part 5, its own module)
        if door is not None and req is not None:
            try:
                door.extend(req, data, int(viewer))
            except Exception:
                pass
        rows = []
        if isinstance(data, dict):
            if isinstance(data.get('mine'), dict):
                rows.append(data['mine'])
            for k in ('followed', 'joined', 'recent', 'items'):
                rows += [x for x in (data.get(k) or []) if isinstance(x, dict)]
        if not rows:
            return data
        games, seen = self.matches(), {}
        for s in rows:
            code = str(s.get('code') or '')
            if not code:
                continue
            if code not in seen:
                inside = self.present(code)
                game = 'guess' if self.guessing(code) else next((games[u] for u in inside if u in games), '')
                seen[code] = {'top': self.top(code, viewer, inside),
                              'friends': [self.person(u, viewer)['name'] for u in inside if u != int(viewer) and self.friend(viewer, u)][:2],
                              'game': game}
            add = seen[code]
            s['top'], s['friends'] = add['top'], [n for n in add['friends'] if n]
            if add['game']:
                s['game'] = add['game']
                if s.get('status') in ('idle', 'talking', None, ''):
                    s['status'] = 'gaming'
        cov = getattr(self.shop, 'salcover', None)          # ticket cover + bio (cinema part 4, its own module)
        if cov is not None:
            try:
                cov.enrich(rows, int(viewer))
            except Exception:
                pass
        return data

    # ------------------------------------------------------------ hook the two lists
    # Each route was made as h(salon.api_home): h finds the signed-in person and calls api_home(req, uid).
    # The bound method sits in a closure cell of that handler; it is swapped for a wrapper that calls it and adds the fields.
    @staticmethod
    def _cell_of(fn, names, depth=0):
        if fn is None or depth > 4:
            return None
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            f = getattr(v, '__func__', None)
            if f is not None and getattr(f, '__name__', '') in names and callable(getattr(getattr(v, '__self__', None), 'person', None)):
                return cell
            if callable(v) and not isinstance(v, type):
                got = SalonCards._cell_of(v, names, depth + 1)
                if got is not None:
                    return got
        w = getattr(fn, '__wrapped__', None)
        return SalonCards._cell_of(w, names, depth + 1) if w is not None else None

    def hook(self, app):
        if self.hooked:
            return True
        rs = {}
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                if info.get('path') in LISTS and r.method == 'GET':
                    rs[info['path']] = r
        except Exception:
            pass
        if len(rs) != 2:
            return False
        cells = [self._cell_of(rs[LISTS[0]].handler, ('api_home',)), self._cell_of(rs[LISTS[1]].handler, ('api_discover',))]
        if None in cells:
            return False
        me = self
        self.salon = cells[0].cell_contents.__self__
        for cell in cells:
            orig = cell.cell_contents
            if getattr(orig, '_wk_salcard', False):
                continue

            async def wrapped(req, uid, *a, _orig=orig, **k):
                out = await _orig(req, uid, *a, **k)
                try:
                    if isinstance(out, dict):
                        if out.get('ok'):
                            me.enrich(out, int(uid), req)
                    elif getattr(out, 'status', 0) == 200 and 'json' in str(getattr(out, 'content_type', '')):
                        data = json.loads(out.text)
                        if isinstance(data, dict) and data.get('ok'):
                            from aiohttp import web
                            return web.json_response(me.enrich(data, int(uid), req), status=200)
                except Exception:
                    pass
                return out
            wrapped._wk_salcard = True
            cell.cell_contents = wrapped
        self.hooked = True
        print('wakhan salon cards: top members, friends inside and games are added to the salon lists', flush=True)
        return True

    def routes(self, app, h):
        self.app = app
        if not self.hook(app):
            async def later(_app):
                self.hook(_app)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
