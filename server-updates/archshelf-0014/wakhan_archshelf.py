"""WAKHAN — the archive home's «10 best» and «new» (cinema part 6, 2026-12-12).  wakhan_archive.py itself is not changed.

The answer of GET /api/app/cinema/home (first page only) changes like this:
  top       «10 برتر واخان»: a new list every 5 days (kept in wkas_top, one list per kind chip). The ten of the last
            5 days do not come back in the next list (they go down into the archive). A new list takes, in order:
            titles most watched in the last 5 days (2+ different viewers), up to 4 titles that came in since the last
            list, then the archive's own score. 'top_next' says when the next list comes.
  featured  the first 5 of that list (the best of the best, at the very top) — replaces the old pick.
  fresh     the titles that came into the archive last (real posters only; 'isnew' under 14 days), without the ten.
Read only, except the small wkas_top table. Lists are kept in memory for 10 minutes.
"""
import json, time

KINDS = ('film', 'series', 'doc', 'anim')
PERIOD = 5 * 86400
NEW_MAX = 4
clock = time.time
FRESH_DAYS = 14 * 86400
N = 10


class ArchiveShelves:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.archive, self.hooked, self.memo = None, False, {}

    def init(self):
        self.db.execute('CREATE TABLE IF NOT EXISTS wkas_top(cat TEXT NOT NULL, period INTEGER NOT NULL, rank INTEGER NOT NULL, tid TEXT NOT NULL, '
                        'PRIMARY KEY(cat, period, rank))')
        self.db.commit()

    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    def cards(self, ids, skip):
        out = []
        for tid in ids:
            if tid in skip:
                continue
            try:
                c = self.archive.card(tid)
            except Exception:
                c = None
            if c and c.get('poster'):
                out.append(c)
            if len(out) >= N:
                break
        return out

    def ten(self, cat, period):
        """The «10 best» of this 5-day period for this chip; made once, then kept."""
        have = [r[0] for r in self.q('SELECT tid FROM wkas_top WHERE cat=? AND period=? ORDER BY rank', cat, period)]
        if have:
            return have
        start = period * PERIOD
        last = {r[0] for r in self.q('SELECT tid FROM wkas_top WHERE cat=? AND period=(SELECT MAX(period) FROM wkas_top WHERE cat=? AND period<?)', cat, cat, period)}
        where, args = ("", ()) if cat not in KINDS else (" AND t.kind=?", (cat,))
        ok = " AND t.cover!='' AND t.backdrop!=''" + where
        picked = []
        def take(rows, limit=10):
            for (tid,) in rows:
                if len(picked) >= 10 or limit <= 0:
                    return
                if tid not in last and tid not in picked:
                    picked.append(tid); limit -= 1
        take([(r[0],) for r in self.q("SELECT p.tid, COUNT(DISTINCT p.uid) n FROM wks_progress p JOIN wks_titles t ON t.id=p.tid WHERE p.ts>=?" + ok
                                      + " GROUP BY p.tid HAVING n>=2 ORDER BY n DESC, MAX(p.ts) DESC LIMIT 40", start - PERIOD, *args)])
        take(self.q("SELECT t.id FROM wks_titles t WHERE t.ts>=?" + ok + " ORDER BY t.score DESC, t.ts DESC LIMIT 40", start - PERIOD, *args), NEW_MAX)
        take(self.q("SELECT t.id FROM wks_titles t WHERE 1" + ok + " ORDER BY t.score DESC, t.ts DESC LIMIT 60", *args))
        if not picked:
            return []
        try:
            self.db.executemany('INSERT OR IGNORE INTO wkas_top(cat, period, rank, tid) VALUES(?,?,?,?)', [(cat, period, i, t) for i, t in enumerate(picked)])
            self.db.execute('DELETE FROM wkas_top WHERE period<?', (period - 6,))
            self.db.commit()
        except Exception:
            pass
        have = [r[0] for r in self.q('SELECT tid FROM wkas_top WHERE cat=? AND period=? ORDER BY rank', cat, period)]
        return have or picked

    def shelves(self, cat, now):
        cat = cat if cat in KINDS else 'all'
        period = int(now // PERIOD)
        hit = self.memo.get(cat)
        if hit and now - hit[0] < 600 and hit[1] == period:
            ten, fresh_ids = hit[2], hit[3]
        else:
            ten = self.ten(cat, period)
            where, args = ("", ()) if cat not in KINDS else (" AND kind=?", (cat,))
            fresh_ids = [r[0] for r in self.q("SELECT id FROM wks_titles WHERE cover!=''" + where + " ORDER BY ts DESC LIMIT 40", *args)]
            self.memo[cat] = (now, period, ten, fresh_ids)
        top = self.cards(ten, set())
        fresh = self.cards(fresh_ids, set(ten))
        for c in fresh:
            r = self.q("SELECT ts FROM wks_titles WHERE id=?", c['id'])
            if r and now - int(r[0][0] or 0) < FRESH_DAYS:
                c['isnew'] = True
        return top, fresh, (period + 1) * PERIOD

    def enrich(self, out, req):
        try:
            if int(req.query.get('page') or 0) != 0:
                return out
        except Exception:
            return out
        top, fresh, nxt = self.shelves(str(req.query.get('cat') or 'all'), int(clock()))
        if top:
            out['top'], out['top_kind'], out['top_next'] = top, 'top10', nxt
            feat = [c for c in top if c.get('backdrop') or c.get('frame') or c.get('poster')][:5]
            if feat:
                out['featured'] = feat
        out['fresh'] = fresh
        return out

    # ------------------------------------------------------------ hook the archive home
    @staticmethod
    def _cell_of(fn, depth=0):
        if fn is None or depth > 4:
            return None
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            f = getattr(v, '__func__', None)
            if f is not None and getattr(f, '__name__', '') == 'api_home' and callable(getattr(getattr(v, '__self__', None), 'card', None)):
                return cell
            if callable(v) and not isinstance(v, type):
                got = ArchiveShelves._cell_of(v, depth + 1)
                if got is not None:
                    return got
        return ArchiveShelves._cell_of(getattr(fn, '__wrapped__', None), depth + 1)

    def hook(self, app):
        if self.hooked:
            return True
        cell = None
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                if info.get('path') == '/api/app/cinema/home' and r.method == 'GET':
                    cell = self._cell_of(r.handler)
                    if cell is not None:
                        break
        except Exception:
            cell = None
        if cell is None:
            return False
        orig, me = cell.cell_contents, self
        if getattr(orig, '_wk_archshelf', False):
            self.hooked = True
            return True
        self.archive = orig.__self__

        async def wrapped(req, *a, **k):
            out = await orig(req, *a, **k)
            try:
                if isinstance(out, dict) and out.get('ok'):
                    me.enrich(out, req)
                elif getattr(out, 'status', 0) == 200 and 'json' in str(getattr(out, 'content_type', '')):
                    data = json.loads(out.text)
                    if isinstance(data, dict) and data.get('ok'):
                        from aiohttp import web
                        return web.json_response(me.enrich(data, req), status=200)
            except Exception:
                pass
            return out
        wrapped._wk_archshelf = True
        cell.cell_contents = wrapped
        self.hooked = True
        print('wakhan archive shelves: «10 best» every 5 days (first 5 at the top) and «new» are added to the archive home', flush=True)
        return True

    def routes(self, app, h):
        if not self.hook(app):
            async def later(_app):
                if not self.hook(_app):
                    print('wakhan archive shelves: archive home not found, nothing added', flush=True)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
