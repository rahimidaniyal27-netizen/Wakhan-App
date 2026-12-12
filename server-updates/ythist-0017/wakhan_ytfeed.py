"""WAKHAN — the YouTube tab of «خانه», official way only (cinema part 8, 2026-12-12).
wakhan_archive.py and wakhan_salon.py themselves are not changed.

  GET  /api/app/salon/now            YouTube videos public salons are playing right now (closed salons only for their
                                     own people, friends-only salons only for friends, banned viewers never).
  GET  /api/app/cinema/yt/foryou     «برای تو»: a different mix for every person and on every pull-down. Videos come from
                                     chosen channels (their newest uploads, read with the official YouTube Data API) and
                                     from what people watched in Wakhan in the last 30 days (ythist). Each person's habits
                                     (channels and kinds watched in the last 30 days) push matching videos up; what they
                                     already watched is left out; each card says why it is there.
  GET  /api/app/cinema/yt/search     the search the app already uses now asks the official API instead of reading YouTube's
                                     web pages (yt-dlp); answers are shared and kept 6 hours, and a daily guard keeps the
                                     search quota (100 a day) from running out.
  GET|POST /api/app/cinema/yt/channels/admin   staff: the channel list (add by @handle or id, kind, on/off).
  GET  /api/app/cinema/yt/history    my YouTube history (last 30 days, newest first)              (cinema part 9)
  POST /api/app/cinema/yt/history/remove   {vid} one video, or {all: true}
  POST /api/app/cinema/yt/history/pause    {on}: while paused nothing new is kept and «برای تو» does not use it
The key is read from wkm_settings ('youtube_api_key') and never sent anywhere but to Google. Video data older than
30 days is dropped. Tables: wkyt_channels, wkyt_videos, wkyt_search, wkyt_quota.
"""
import asyncio, calendar, hashlib, json, random, re, time
from urllib.parse import quote

from wakhan_me import MeError

API = 'https://www.googleapis.com/youtube/v3/'
CATS = ('music', 'film', 'series', 'doc', 'kids')
KEEP = 30 * 86400
SEARCH_TTL = 6 * 3600
SEARCH_DAY = 95                 # of the 100 search calls a day
UNITS_DAY = 9000                # of the 10,000 other units a day
PAGE, PAGES = 10, 6
clock = time.time


def iso_dur(s):
    m = re.fullmatch(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', str(s or ''))
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def iso_ts(s):
    try:
        return int(calendar.timegm(time.strptime(str(s)[:19], '%Y-%m-%dT%H:%M:%S')))
    except Exception:
        return 0


class YouTubeFeed:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.archive, self.hooked, self.task, self.fetch = None, False, None, None

    def init(self):
        self.db.executescript('''
CREATE TABLE IF NOT EXISTS wkyt_channels(id TEXT PRIMARY KEY, cat TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '', on_ INTEGER NOT NULL DEFAULT 1, added INTEGER NOT NULL DEFAULT 0, fetched INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS wkyt_videos(vid TEXT PRIMARY KEY, ch_id TEXT NOT NULL DEFAULT '', ch TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '', cat TEXT NOT NULL DEFAULT '', pub INTEGER NOT NULL DEFAULT 0, dur INTEGER NOT NULL DEFAULT 0, views INTEGER NOT NULL DEFAULT 0, live INTEGER NOT NULL DEFAULT 0, fetched INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS wkyt_search(q TEXT PRIMARY KEY, data TEXT NOT NULL, ts INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS wkyt_quota(day TEXT NOT NULL, kind TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, kind));
CREATE TABLE IF NOT EXISTS wkyt_pause(uid INTEGER PRIMARY KEY, since INTEGER NOT NULL);''')
        self.db.commit()

    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    @property
    def salon(self):
        sc = getattr(self.shop, 'salcard', None)
        return getattr(sc, 'salon', None) if sc else None

    # ------------------------------------------------------------ the official API, with a daily guard
    def key(self):
        r = self.q("SELECT v FROM wkm_settings WHERE k='youtube_api_key'")
        return str(r[0][0]).strip() if r and r[0][0] else ''

    def day(self):
        return time.strftime('%Y-%m-%d', time.gmtime(clock() - 8 * 3600))      # quota days start at midnight Pacific

    def spent(self, kind):
        r = self.q('SELECT n FROM wkyt_quota WHERE day=? AND kind=?', self.day(), kind)
        return int(r[0][0]) if r else 0

    def spend(self, kind, n=1):
        try:
            self.db.execute('INSERT INTO wkyt_quota(day,kind,n) VALUES(?,?,?) ON CONFLICT(day,kind) DO UPDATE SET n=n+?', (self.day(), kind, n, n))
            self.db.execute('DELETE FROM wkyt_quota WHERE day<?', (time.strftime('%Y-%m-%d', time.gmtime(clock() - 10 * 86400)),))
            self.db.commit()
        except Exception:
            pass

    async def call(self, method, params, kind='units'):
        k = self.key()
        if not k:
            raise MeError('yt_no_key', 503)
        if kind == 'search' and self.spent('search') >= SEARCH_DAY or self.spent('units') >= UNITS_DAY:
            raise MeError('yt_limit', 503)
        self.spend(kind)
        url = API + method + '?' + '&'.join('%s=%s' % (a, quote(str(b), safe='')) for a, b in params.items()) + '&key=' + quote(k, safe='')
        if self.fetch:
            return await self.fetch(url)
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get(url, timeout=aiohttp.ClientTimeout(total=12)) as r:
                if r.status != 200:
                    raise MeError('yt_unavailable', 502)
                return await r.json()

    async def details(self, ids, cat='', ch_id=''):
        """one call per 50 videos: title, channel, length, views, live — stored for 30 days"""
        now, out = int(clock()), []
        for i in range(0, len(ids), 50):
            j = await self.call('videos', {'part': 'snippet,contentDetails,statistics', 'id': ','.join(ids[i:i + 50]), 'maxResults': 50})
            for it in j.get('items') or []:
                sn, cd, st = it.get('snippet') or {}, it.get('contentDetails') or {}, it.get('statistics') or {}
                vid = str(it.get('id') or '')
                if not re.fullmatch(r'[\w-]{11}', vid):
                    continue
                row = (vid, str(sn.get('channelId') or ch_id)[:40], str(sn.get('channelTitle') or '')[:60], str(sn.get('title') or '')[:150], cat,
                       iso_ts(sn.get('publishedAt')), iso_dur(cd.get('duration')), int(st.get('viewCount') or 0),
                       1 if sn.get('liveBroadcastContent') == 'live' else 0, now)
                out.append(row)
        if out:
            self.db.executemany('INSERT INTO wkyt_videos(vid,ch_id,ch,title,cat,pub,dur,views,live,fetched) VALUES(?,?,?,?,?,?,?,?,?,?) '
                                'ON CONFLICT(vid) DO UPDATE SET ch_id=excluded.ch_id,ch=excluded.ch,title=excluded.title,cat=CASE WHEN excluded.cat!=\'\' THEN excluded.cat ELSE wkyt_videos.cat END,'
                                'pub=excluded.pub,dur=excluded.dur,views=excluded.views,live=excluded.live,fetched=excluded.fetched', out)
            self.db.commit()
        return out

    async def refresh(self):
        """every hour: newest uploads of the chosen channels (1 unit each), details of videos people watched, drop old data"""
        now = int(clock())
        done = 0
        for cid, cat in self.q('SELECT id,cat FROM wkyt_channels WHERE on_=1 AND fetched<? ORDER BY fetched LIMIT 40', now - 3600):
            try:
                j = await self.call('playlistItems', {'part': 'contentDetails', 'playlistId': 'UU' + cid[2:], 'maxResults': 15})
                ids = [str((x.get('contentDetails') or {}).get('videoId') or '') for x in j.get('items') or []]
                ids = [i for i in ids if re.fullmatch(r'[\w-]{11}', i)]
                if ids:
                    await self.details(ids, cat, cid)
                self.db.execute('UPDATE wkyt_channels SET fetched=? WHERE id=?', (now, cid)); self.db.commit()
                done += 1
            except MeError as e:
                if getattr(e, 'code', '') in ('yt_limit', 'yt_no_key'):
                    break
            except Exception:
                pass
        seen = [r[0] for r in self.q('SELECT DISTINCT h.vid FROM ythist h LEFT JOIN wkyt_videos v ON v.vid=h.vid WHERE h.ts>? AND v.vid IS NULL LIMIT 100', now - KEEP)]
        seen = [v for v in seen if re.fullmatch(r'[\w-]{11}', str(v or ''))]
        if seen:
            try:
                await self.details(seen)
            except Exception:
                pass
        self.purge()
        try:
            self.db.execute('DELETE FROM wkyt_videos WHERE fetched<?', (now - KEEP,))
            self.db.execute('DELETE FROM wkyt_search WHERE ts<?', (now - SEARCH_TTL,))
            self.db.commit()
        except Exception:
            pass
        return done

    async def loop(self):
        await asyncio.sleep(20)
        while True:
            try:
                await self.refresh()
            except Exception:
                pass
            await asyncio.sleep(3600)

    # ------------------------------------------------------------ «برای تو»
    def purge(self, uid=None):
        """what was watched while history was paused is not kept"""
        try:
            if uid is None:
                self.db.execute('DELETE FROM ythist WHERE EXISTS(SELECT 1 FROM wkyt_pause p WHERE p.uid=ythist.uid AND ythist.ts>=p.since)')
            else:
                self.db.execute('DELETE FROM ythist WHERE uid=? AND ts>=(SELECT since FROM wkyt_pause WHERE uid=?)', (int(uid), int(uid)))
            self.db.commit()
        except Exception:
            pass

    def paused(self, uid):
        return bool(self.q('SELECT 1 FROM wkyt_pause WHERE uid=?', int(uid)))

    def habits(self, uid):
        self.purge(uid)
        now = int(clock())
        rows = self.q('SELECT vid,title,ch,ts FROM ythist WHERE uid=? AND ts>? ORDER BY ts DESC LIMIT 400', int(uid), now - KEEP)
        chs, last, cats, mine = {}, {}, {}, set()
        chcat = {t: c for (t, c) in self.q("SELECT title,cat FROM wkyt_channels WHERE title!=''")}
        for vid, title, ch, ts in rows:
            mine.add(vid)
            if ch:
                chs[ch] = chs.get(ch, 0) + 1
                last.setdefault(ch, title)
                c = chcat.get(ch)
                if c:
                    cats[c] = cats.get(c, 0) + 1
        return chs, last, cats, mine

    def foryou(self, uid, cat, seed):
        now = int(clock())
        chs, last, cats, mine = self.habits(uid)
        total_cat = sum(cats.values()) or 1
        others = {}
        for vid, u in self.q('SELECT h.vid,h.uid FROM ythist h WHERE h.ts>? AND h.uid!=? AND NOT EXISTS(SELECT 1 FROM wkyt_pause p WHERE p.uid=h.uid AND h.ts>=p.since)', now - KEEP, int(uid)):
            others.setdefault(vid, set()).add(int(u))
        s = self.salon
        where, args = ('', ()) if cat not in CATS else (' AND cat=?', (cat,))
        rows = self.q('SELECT vid,ch,title,cat,pub,dur,views,live FROM wkyt_videos WHERE fetched>?' + where + ' ORDER BY pub DESC LIMIT 600', now - KEEP, *args)
        rnd = random.Random(int(seed) * 31 + int(uid))
        scored = []
        for vid, ch, title, vcat, pub, dur, views, live in rows:
            if vid in mine or not title:
                continue
            if cat not in CATS and not vcat and vid not in others:
                continue
            sc, why = 0.0, None
            a = chs.get(ch, 0)
            if a:
                sc += 3.0 * min(a, 5) / 5
                why = {'kind': 'n', 'n': last.get(ch, '')[:60]}
            if vcat and cats:
                sc += 2.0 * cats.get(vcat, 0) / total_cat
            who = others.get(vid) or set()
            if who:
                fr = False
                if s is not None:
                    try:
                        fr = any(s.friend(int(uid), w) for w in list(who)[:20])
                    except Exception:
                        fr = False
                sc += (2.0 if fr else 0) + min(len(who), 4) * 0.4
                if why is None:
                    why = {'kind': 'salon'}
            age = now - int(pub or 0)
            sc += 2.0 if age < 3 * 86400 else 1.0 if age < 14 * 86400 else 0
            sc += rnd.random() * 1.6                                  # every pull-down mixes a little differently
            scored.append((sc, {'id': vid, 'title': title, 'ch': ch, 'thumb': 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % vid,
                                'dur': int(dur or 0), 'views': int(views or 0), 'ts': int(pub or 0), 'live': bool(live), 'why': why}))
        scored.sort(key=lambda x: -x[0])
        return [x[1] for x in scored[:PAGE * PAGES]]

    async def api_foryou(self, req, uid):
        cat = str(req.query.get('cat') or 'all')
        try:
            page = max(0, min(PAGES - 1, int(req.query.get('page') or 0)))
            seed = int(req.query.get('seed') or 0) % 2000000000
        except (TypeError, ValueError):
            raise MeError('bad_input')
        items = self.foryou(uid, cat, seed)
        part = items[page * PAGE:(page + 1) * PAGE]
        return {'ok': True, 'items': part, 'more': len(items) > (page + 1) * PAGE}

    # ------------------------------------------------------------ my YouTube history (cinema part 9)
    async def api_history(self, req, uid):
        self.purge(uid)
        seen, items = set(), []
        for vid, title, ch, ts in self.q('SELECT vid,title,ch,ts FROM ythist WHERE uid=? AND ts>? ORDER BY ts DESC LIMIT 400', int(uid), int(clock()) - KEEP):
            vid = str(vid or '')
            if vid in seen or not re.fullmatch(r'[\w-]{11}', vid):
                continue
            seen.add(vid)
            items.append({'vid': vid, 'title': str(title or '')[:150], 'ch': str(ch or '')[:60], 'ts': int(ts or 0)})
            if len(items) >= 200:
                break
        return {'ok': True, 'paused': self.paused(uid), 'items': items}

    async def api_history_remove(self, req, uid):
        b = await self.shop.me.body(req)
        if b.get('all') is True:
            self.db.execute('DELETE FROM ythist WHERE uid=?', (int(uid),))
        else:
            vid = str(b.get('vid') or '')
            if not re.fullmatch(r'[\w-]{11}', vid):
                raise MeError('bad_input')
            self.db.execute('DELETE FROM ythist WHERE uid=? AND vid=?', (int(uid), vid))
        self.db.commit()
        return {'ok': True}

    async def api_history_pause(self, req, uid):
        b = await self.shop.me.body(req)
        if b.get('on') is True:
            self.db.execute('INSERT OR IGNORE INTO wkyt_pause(uid,since) VALUES(?,?)', (int(uid), int(clock())))
        else:
            self.db.execute('DELETE FROM wkyt_pause WHERE uid=?', (int(uid),))
        self.db.commit()
        return {'ok': True, 'paused': self.paused(uid)}

    # ------------------------------------------------------------ «الان در سالون‌ها»
    async def api_now(self, req, uid):
        s = self.salon
        if s is None:
            return {'ok': True, 'items': []}
        out = []
        door = getattr(self.shop, 'saldoor', None)
        for key, c in list((s.n.get('CIN') or {}).items()):
            try:
                if not str(key).startswith('r:') or not isinstance(c, dict) or not c.get('playing'):
                    continue
                vid = str(c.get('vid') or '')
                if c.get('provider', 'youtube') != 'youtube' or not re.fullmatch(r'[\w-]{11}', vid):
                    continue
                code = str(key)[2:]
                if not s.room_ok(code):
                    continue
                info = s.hall.info(code, uid)
                if not info or not info.get('configured'):
                    continue
                owner = int(info['owner_id'])
                if s.hall.banned(owner, int(uid), 'ban'):
                    continue
                lock = door.lock_of(code, uid, info) if door else None
                if lock == 'invite' or lock == 'friends':
                    continue                                          # private salons do not show what they watch
                r = s.row(code, uid, info)
                if not r:
                    continue
                r = dict(r)
                if lock:
                    r['lock'] = lock
                r['video'] = {'id': vid, 'title': str(c.get('title') or '')[:150], 'ch': str(c.get('ch') or '')[:60],
                              'thumb': 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % vid}
                out.append(r)
            except Exception:
                continue
        out.sort(key=lambda r: -int(r.get('live') or 0))
        return {'ok': True, 'items': out[:20]}

    # ------------------------------------------------------------ search, official
    async def search(self, uid, q):
        q = re.sub(r'\s+', ' ', str(q or '')).strip()[:80]
        if not q:
            return []
        k = hashlib.sha256(q.lower().encode()).hexdigest()[:32]
        hit = self.q('SELECT data,ts FROM wkyt_search WHERE q=?', k)
        if hit and clock() - hit[0][1] < SEARCH_TTL:
            return json.loads(hit[0][0])
        try:
            self.shop.me.slow(uid, 'yt_find', 20, 60)
        except AttributeError:
            pass
        j = await self.call('search', {'part': 'id', 'type': 'video', 'maxResults': 20, 'q': q, 'safeSearch': 'moderate'}, kind='search')
        ids = [str((x.get('id') or {}).get('videoId') or '') for x in j.get('items') or []]
        ids = [i for i in ids if re.fullmatch(r'[\w-]{11}', i)]
        rows = {r[0]: r for r in await self.details(ids)} if ids else {}
        out = [{'id': v, 'title': rows[v][3], 'ch': rows[v][2], 'thumb': 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % v,
                'dur': rows[v][6], 'views': rows[v][7], 'ts': rows[v][5], 'live': bool(rows[v][8])} for v in ids if v in rows]
        try:
            self.db.execute('INSERT OR REPLACE INTO wkyt_search(q,data,ts) VALUES(?,?,?)', (k, json.dumps(out, ensure_ascii=False), int(clock())))
            self.db.commit()
        except Exception:
            pass
        return out

    async def api_search(self, req, uid):
        if int(req.query.get('page') or 0) > 0:
            return {'ok': True, 'items': [], 'more': False}
        try:
            return {'ok': True, 'items': await self.search(uid, req.query.get('q')), 'more': False}
        except MeError as e:
            if getattr(e, 'code', '') in ('yt_limit', 'yt_no_key', 'yt_unavailable'):
                return {'ok': True, 'items': [], 'more': False, 'limit': True}
            raise

    # ------------------------------------------------------------ staff: the channel list
    async def api_channels(self, req, uid):
        self.shop.staff(uid)
        if req.method == 'POST':
            b = await self.shop.me.body(req)
            if b.get('add'):
                ref = str(b['add']).strip()[:80]
                cat = str(b.get('cat') or '')
                if cat not in CATS:
                    raise MeError('bad_input')
                p = {'part': 'snippet', 'maxResults': 1}
                if re.fullmatch(r'UC[\w-]{22}', ref):
                    p['id'] = ref
                else:
                    p['forHandle'] = ref if ref.startswith('@') else '@' + ref
                j = await self.call('channels', p)
                it = (j.get('items') or [None])[0]
                if not it:
                    raise MeError('not_found', 404)
                cid, title = str(it.get('id')), str((it.get('snippet') or {}).get('title') or '')[:60]
                self.db.execute('INSERT INTO wkyt_channels(id,cat,title,on_,added,fetched) VALUES(?,?,?,1,?,0) ON CONFLICT(id) DO UPDATE SET cat=excluded.cat,title=excluded.title,on_=1',
                                (cid, cat, title, int(clock())))
                self.db.commit()
                self.shop.audit(uid, 'yt_channel_add', {'id': cid, 'cat': cat})
            elif b.get('id'):
                cid = str(b['id'])[:40]
                if 'on' in b:
                    self.db.execute('UPDATE wkyt_channels SET on_=? WHERE id=?', (1 if b.get('on') else 0, cid))
                if b.get('cat') in CATS:
                    self.db.execute('UPDATE wkyt_channels SET cat=? WHERE id=?', (b['cat'], cid))
                    self.db.execute('UPDATE wkyt_videos SET cat=? WHERE ch_id=?', (b['cat'], cid))
                self.db.commit()
                self.shop.audit(uid, 'yt_channel_set', {'id': cid, 'on': b.get('on'), 'cat': b.get('cat')})
        rows = self.q('SELECT c.id,c.cat,c.title,c.on_,c.fetched,(SELECT COUNT(*) FROM wkyt_videos v WHERE v.ch_id=c.id) FROM wkyt_channels c ORDER BY c.cat,c.title')
        return {'ok': True, 'key': bool(self.key()), 'search_today': self.spent('search'), 'units_today': self.spent('units'),
                'items': [{'id': r[0], 'cat': r[1], 'title': r[2], 'on': bool(r[3]), 'fetched': r[4], 'videos': r[5]} for r in rows]}

    # ------------------------------------------------------------ wiring
    @staticmethod
    def _cell_of(fn, name, depth=0):
        if fn is None or depth > 4:
            return None
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            f = getattr(v, '__func__', None)
            if f is not None and getattr(f, '__name__', '') == name and callable(getattr(getattr(v, '__self__', None), 'card', None)):
                return cell
            if callable(v) and not isinstance(v, type):
                got = YouTubeFeed._cell_of(v, name, depth + 1)
                if got is not None:
                    return got
        return YouTubeFeed._cell_of(getattr(fn, '__wrapped__', None), name, depth + 1)

    def hook(self, app):
        if self.hooked:
            return True
        cell = None
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                if info.get('path') == '/api/app/cinema/yt/search' and r.method == 'GET':
                    cell = self._cell_of(r.handler, 'api_yt_search')
                    if cell is not None:
                        break
        except Exception:
            cell = None
        if cell is None:
            return False
        orig = cell.cell_contents
        if not getattr(orig, '_wk_ytfeed', False):
            self.archive = orig.__self__
            me = self

            async def wrapped(req, uid, *a, **k):
                return await me.api_search(req, uid)
            wrapped._wk_ytfeed = True
            cell.cell_contents = wrapped
        self.hooked = True
        print('wakhan youtube: search, «for you», «now in salons» and my history use the official YouTube API (key set: %s)' % ('yes' if self.key() else 'no'), flush=True)
        return True

    def routes(self, app, h):
        app.router.add_get('/api/app/salon/now', h(self.api_now))
        app.router.add_get('/api/app/cinema/yt/foryou', h(self.api_foryou))
        app.router.add_get('/api/app/cinema/yt/channels/admin', h(self.api_channels))
        app.router.add_post('/api/app/cinema/yt/channels/admin', h(self.api_channels))
        app.router.add_get('/api/app/cinema/yt/history', h(self.api_history))
        app.router.add_post('/api/app/cinema/yt/history/remove', h(self.api_history_remove))
        app.router.add_post('/api/app/cinema/yt/history/pause', h(self.api_history_pause))

        async def start(_app):
            if not self.hook(_app):
                print('wakhan youtube: archive search not found, the old search stays', flush=True)
            if self.task is None:
                self.task = asyncio.ensure_future(self.loop())

        async def stop(_app):
            if self.task:
                self.task.cancel()
        try:
            app.on_startup.append(start)
            app.on_cleanup.append(stop)
        except Exception:
            pass
