"""WAKHAN — «کتابخانهٔ واخان» (owner, approved 2026-12-13 17:15): songs that artists put in Wakhan themselves.
wakhan_music/, wakhan_control.py, native_chat.py, wakhan_community_v70.py are NOT changed.

  POST /api/app/library/upload   multipart: audio (≤ 50 MB), cover (≤ 8 MB, optional), title, artist, genre, rights=1
                                 → {ok, id, state:'processing'}   the song is checked and prepared on the server, then waits for the team
  GET  /api/app/library/mine     → {ok, tracks:[…], counts:{songs, plays, pending}}
  POST /api/app/library/remove {id}               → the artist takes a song of their own away
  GET  /api/app/library/new      → {ok, items}   newest approved songs (for «تازه از خواننده‌های افغان»)
  GET  /api/app/library/a/<id>.m4a?l=<lease>      → the song for playing (range requests, fast start)
  GET  /api/app/library/dl/<id>.m4a?l=<lease>     → the song for keeping; the lease is only given to Royal and Royal is checked again here
  GET  /api/app/library/c/<id>.jpg                → cover
  team (CONTROL, through the control object's own handler: sign-in, role, permission, audit):
  GET  /api/ctlx/library?state=pending|approved|rejected   reports.read   → {ok, items, counts}
  POST /api/ctlx/library/decide {id, ok, reason}            users.moderate → approve / reject (reason needed to reject)

How it fits the music tab: the music routes keep their own code; at start-up they get a thin wrapper:
  chart / recommendations / search  → SoundCloud songs are left out (owner 2026-12-13); search also lists approved Wakhan songs first
  resolve / listen / audio-start    → ids «wl.…» are answered here; ids «sc.…» (SoundCloud) answer track_unavailable
Files: <app>/data/wklib/{a,c,tmp}. Audio: AAC 160k .m4a with the index at the front (+faststart), so playing starts at once.
Leases are signed with a secret kept in this module's own table (no .env key).
"""
import asyncio, base64, hashlib, hmac, json, os, re, secrets, shutil, time
from pathlib import Path

from wakhan_me import MeError

ROOT = Path(__file__).resolve().parent / 'data' / 'wklib'
MAX_AUDIO = 50 * 1024 * 1024
MAX_COVER = 8 * 1024 * 1024
MIN_SEC, MAX_SEC = 30, 15 * 60
PLAY_SEC, DL_SEC = 6 * 3600, 15 * 60
GENRES = ('pop', 'folk', 'classic', 'rap', 'ghazal', 'happy')
PENDING_MAX, DAY_MAX = 3, 10
RIGHTS_TEXT = 'این آهنگ مال خودم است، یا از همهٔ صاحبانش (شاعر، آهنگساز و نوازنده) اجازهٔ پخش دارم.'
ID_RE = re.compile(r'wl\.[a-f0-9]{12}')
MUSIC = '/api/app/music'


def clean(v, n):
    return ' '.join(str(v or '').split())[:n]


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def unb64(s):
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


class Library:
    def __init__(self, shop):
        self.shop, self.db, self.n = shop, shop.db, getattr(shop, 'n', {}) or {}
        self.app, self.ctl, self.hooked, self.wrapped = None, None, False, []
        self.secret = b''
        self.queue = None
        self.work = None

    # ------------------------------------------------------------ set-up
    def init(self):
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS wkl_tracks(id TEXT PRIMARY KEY, uid INTEGER NOT NULL, title TEXT NOT NULL, artist TEXT NOT NULL,
                genre TEXT NOT NULL DEFAULT '', dur INTEGER NOT NULL DEFAULT 0, bytes INTEGER NOT NULL DEFAULT 0, cover INTEGER NOT NULL DEFAULT 0,
                state TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '', rights TEXT NOT NULL, created INTEGER NOT NULL, reviewed INTEGER NOT NULL DEFAULT 0,
                reviewer INTEGER NOT NULL DEFAULT 0, plays INTEGER NOT NULL DEFAULT 0)''')
            self.db.execute('CREATE INDEX IF NOT EXISTS wkl_tracks_state ON wkl_tracks(state, reviewed)')
            self.db.execute('CREATE INDEX IF NOT EXISTS wkl_tracks_uid ON wkl_tracks(uid, created)')
            self.db.execute('CREATE TABLE IF NOT EXISTS wkl_plays(id TEXT NOT NULL, uid INTEGER NOT NULL, day INTEGER NOT NULL, PRIMARY KEY(id, uid, day))')
            self.db.execute('CREATE TABLE IF NOT EXISTS wkl_meta(k TEXT PRIMARY KEY, v TEXT NOT NULL)')
            r = self.db.execute("SELECT v FROM wkl_meta WHERE k='secret'").fetchone()
            if not r:
                self.db.execute("INSERT INTO wkl_meta(k, v) VALUES('secret', ?)", (secrets.token_hex(32),))
                r = self.db.execute("SELECT v FROM wkl_meta WHERE k='secret'").fetchone()
        self.secret = bytes.fromhex(r[0])
        for d in ('a', 'c', 'tmp'):
            (ROOT / d).mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ helpers
    def tier(self, uid):
        try:
            t = self.n.get('WKT_TIERS')
            return str(t.tier(int(uid))['tier']) if t else 'free'
        except Exception:
            return 'free'

    def royal(self, uid):
        return self.tier(uid) == 'royal'

    def lease(self, kind, uid, tid, sec):
        body = b64(json.dumps({'k': kind, 'u': int(uid), 'i': tid, 'e': int(time.time()) + sec}, separators=(',', ':')).encode())
        return body + '.' + b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest()[:24])

    def check(self, token, kind, tid):
        try:
            body, sig = str(token or '').split('.', 1)
            if len(body) > 400 or not hmac.compare_digest(sig, b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest()[:24])):
                return 0
            d = json.loads(unb64(body))
            if d.get('k') != kind or d.get('i') != tid or int(d.get('e', 0)) < time.time():
                return 0
            return int(d.get('u') or 0)
        except Exception:
            return 0

    def account_ok(self, uid):
        try:
            r = self.db.execute('SELECT done, blocked FROM wka_accounts WHERE uid=?', (int(uid),)).fetchone()
        except Exception:
            return True          # no such table here: the sign-in wrapper already checked the person
        return bool(r and r[0] and not r[1])

    @staticmethod
    def base(req):
        host = req.headers.get('X-Forwarded-Host') or req.host or 'music.kabulcafe.uk'
        scheme = 'http' if host.startswith(('127.0.0.1', 'localhost')) else 'https'
        return '%s://%s' % (scheme, host)

    def row(self, r):
        keys = ('id', 'uid', 'title', 'artist', 'genre', 'dur', 'bytes', 'cover', 'state', 'reason', 'created', 'reviewed', 'plays')
        return dict(zip(keys, r))

    COLS = 'id, uid, title, artist, genre, dur, bytes, cover, state, reason, created, reviewed, plays'

    def get(self, tid):
        r = self.db.execute('SELECT %s FROM wkl_tracks WHERE id=?' % self.COLS, (tid,)).fetchone()
        return self.row(r) if r else None

    def cover_url(self, t, base):
        return '%s/api/app/library/c/%s.jpg?v=%s' % (base, t['id'], t['reviewed'] or t['created']) if t['cover'] else ''

    def item(self, t, uid, base, full=False):
        out = {'id': t['id'], 'provider': 'wakhan', 'title': t['title'], 'artist': t['artist'], 'genre': t['genre'], 'duration': t['dur'],
               'cover': self.cover_url(t, base), 'plays': t['plays'], 'artist_id': t['uid'], 'avatar': '/ava/%d' % t['uid'],
               'downloadable': True, 'persistent': True, 'attribution': '', 'created': t['created']}
        if full:
            out['stream'] = '%s/api/app/library/a/%s.m4a?l=%s' % (base, t['id'], self.lease('p', uid, t['id'], PLAY_SEC))
            out['download'] = ('%s/api/app/library/dl/%s.m4a?l=%s' % (base, t['id'], self.lease('d', uid, t['id'], DL_SEC))) if self.royal(uid) else None
            out['royal'] = out['download'] is not None
        return out

    def approved(self, tid):
        t = self.get(tid) if ID_RE.fullmatch(str(tid or '')) else None
        return t if t and t['state'] == 'approved' and (ROOT / 'a' / (tid + '.m4a')).is_file() else None

    # ------------------------------------------------------------ preparing a song (ffmpeg, one at a time)
    async def run(self, *cmd, timeout=600):
        p = await asyncio.create_subprocess_exec('nice', '-n', '10', *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        try:
            out, _ = await asyncio.wait_for(p.communicate(), timeout)
        except asyncio.TimeoutError:
            p.kill()
            await p.wait()
            return -1, b''
        return p.returncode, out

    async def probe(self, path):
        code, out = await self.run('ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type', '-of', 'json', str(path), timeout=60)
        if code != 0:
            return None
        try:
            d = json.loads(out or b'{}')
            if not any(s.get('codec_type') == 'audio' for s in d.get('streams', [])):
                return None
            return float(d.get('format', {}).get('duration') or 0)
        except Exception:
            return None

    async def prepare(self, tid):
        src, cov = ROOT / 'tmp' / (tid + '.src'), ROOT / 'tmp' / (tid + '.cov')
        out, part = ROOT / 'a' / (tid + '.m4a'), ROOT / 'tmp' / (tid + '.m4a')
        state, reason, dur, size, has_cover = 'failed', 'bad_audio', 0, 0, 0
        try:
            sec = await self.probe(src)
            if sec is None:
                reason = 'bad_audio'
            elif sec < MIN_SEC:
                reason = 'too_short'
            elif sec > MAX_SEC:
                reason = 'too_long'
            else:
                code, _ = await self.run('ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', str(src), '-map', '0:a:0', '-vn', '-sn', '-dn',
                                         '-map_metadata', '-1', '-ac', '2', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k',
                                         '-movflags', '+faststart', '-f', 'mp4', str(part))
                if code == 0 and part.is_file() and part.stat().st_size > 10000:
                    os.replace(part, out)
                    dur, size = int(round(sec)), out.stat().st_size
                    if cov.is_file():
                        code, _ = await self.run('ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', str(cov), '-frames:v', '1',
                                                 '-vf', "crop='min(iw,ih)':'min(iw,ih)',scale=600:600", '-q:v', '3', str(ROOT / 'c' / (tid + '.jpg')), timeout=60)
                        has_cover = 1 if code == 0 and (ROOT / 'c' / (tid + '.jpg')).is_file() else 0
                    state, reason = 'pending', ''
        except Exception as e:
            print('wakhan library: prepare %s failed (%s)' % (tid, type(e).__name__), flush=True)
        finally:
            for f in (src, cov, part):
                try:
                    f.unlink()
                except FileNotFoundError:
                    pass
        with self.db:
            self.db.execute('UPDATE wkl_tracks SET state=?, reason=?, dur=?, bytes=?, cover=? WHERE id=? AND state=?',
                            (state, reason, dur, size, has_cover, tid, 'processing'))

    async def worker(self):
        while True:
            tid = await self.queue.get()
            try:
                await self.prepare(tid)
            except asyncio.CancelledError:
                raise
            except Exception:
                pass

    def start_worker(self):
        if self.queue is None:
            self.queue = asyncio.Queue()
            self.work = asyncio.ensure_future(self.worker())
            for (tid,) in self.db.execute("SELECT id FROM wkl_tracks WHERE state='processing' ORDER BY created").fetchall():
                if (ROOT / 'tmp' / (tid + '.src')).is_file():
                    self.queue.put_nowait(tid)
                else:
                    with self.db:
                        self.db.execute("UPDATE wkl_tracks SET state='failed', reason='lost' WHERE id=?", (tid,))

    # ------------------------------------------------------------ artist API
    async def api_upload(self, req, uid):
        self.start_worker()
        if not self.account_ok(uid):
            raise MeError('forbidden', 403)
        now = int(time.time())
        busy = self.db.execute("SELECT count(*) FROM wkl_tracks WHERE uid=? AND state IN ('processing','pending')", (uid,)).fetchone()[0]
        if busy >= PENDING_MAX:
            raise MeError('too_many_pending', 429)
        today = self.db.execute('SELECT count(*) FROM wkl_tracks WHERE uid=? AND created>?', (uid, now - 86400)).fetchone()[0]
        if today >= DAY_MAX:
            raise MeError('slow', 429)
        if not (req.content_type or '').startswith('multipart/'):
            raise MeError('bad_input')
        tid = 'wl.' + secrets.token_hex(6)
        src, cov = ROOT / 'tmp' / (tid + '.src'), ROOT / 'tmp' / (tid + '.cov')
        f = {}
        got_audio = False
        try:
            reader = await req.multipart()
            while True:
                part = await reader.next()
                if part is None:
                    break
                name = part.name or ''
                if name in ('audio', 'cover'):
                    target, cap = (src, MAX_AUDIO) if name == 'audio' else (cov, MAX_COVER)
                    size = 0
                    with open(target, 'wb') as fh:
                        while True:
                            chunk = await part.read_chunk(256 * 1024)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > cap:
                                raise MeError('too_big', 413)
                            fh.write(chunk)
                    if name == 'audio':
                        got_audio = size > 0
                elif name in ('title', 'artist', 'genre', 'rights'):
                    f[name] = (await part.read(decode=True))[:2000].decode('utf-8', 'replace')
                else:
                    await part.release()
            title, artist, genre = clean(f.get('title'), 80), clean(f.get('artist'), 60), clean(f.get('genre'), 12)
            if not got_audio or len(title) < 1 or len(artist) < 1:
                raise MeError('bad_input')
            if f.get('rights') != '1':
                raise MeError('rights_needed')
            if genre not in GENRES:
                genre = ''
            with self.db:
                self.db.execute('INSERT INTO wkl_tracks(id, uid, title, artist, genre, state, rights, created) VALUES(?,?,?,?,?,?,?,?)',
                                (tid, uid, title, artist, genre, 'processing', RIGHTS_TEXT, now))
        except BaseException:
            for x in (src, cov):
                try:
                    x.unlink()
                except FileNotFoundError:
                    pass
            raise
        if not cov.is_file() or cov.stat().st_size == 0:
            try:
                cov.unlink()
            except FileNotFoundError:
                pass
        self.queue.put_nowait(tid)
        return {'ok': True, 'id': tid, 'state': 'processing'}

    async def api_mine(self, req, uid):
        self.start_worker()
        base = self.base(req)
        rows = [self.row(r) for r in self.db.execute('SELECT %s FROM wkl_tracks WHERE uid=? AND state!=? ORDER BY created DESC LIMIT 50' % self.COLS, (uid, 'removed'))]
        tracks = [dict(self.item(t, uid, base), state=t['state'], reason=t['reason']) for t in rows]
        counts = {'songs': sum(1 for t in rows if t['state'] == 'approved'), 'plays': sum(t['plays'] for t in rows if t['state'] == 'approved'),
                  'pending': sum(1 for t in rows if t['state'] in ('processing', 'pending'))}
        return {'ok': True, 'tracks': tracks, 'counts': counts, 'genres': list(GENRES), 'rights': RIGHTS_TEXT,
                'limits': {'audio_mb': MAX_AUDIO // 1048576, 'cover_mb': MAX_COVER // 1048576, 'min_sec': MIN_SEC, 'max_sec': MAX_SEC}}

    async def api_remove(self, req, uid):
        b = await req.json()
        tid = str((b or {}).get('id') or '')
        t = self.get(tid) if ID_RE.fullmatch(tid) else None
        if not t or t['uid'] != uid or t['state'] == 'removed':
            raise MeError('not_found', 404)
        with self.db:
            self.db.execute("UPDATE wkl_tracks SET state='removed' WHERE id=?", (tid,))
        for p in (ROOT / 'a' / (tid + '.m4a'), ROOT / 'c' / (tid + '.jpg')):
            try:
                p.unlink()
            except FileNotFoundError:
                pass
        return {'ok': True}

    async def api_new(self, req, uid):
        base = self.base(req)
        rows = [self.row(r) for r in self.db.execute("SELECT %s FROM wkl_tracks WHERE state='approved' ORDER BY reviewed DESC LIMIT 20" % self.COLS)]
        return {'ok': True, 'items': [self.item(t, uid, base) for t in rows]}

    # ------------------------------------------------------------ files
    async def file_audio(self, req):
        from aiohttp import web
        tid = req.match_info.get('id', '')
        kind = 'd' if req.path.startswith('/api/app/library/dl/') else 'p'
        t = self.approved(tid)
        if not t:
            raise web.HTTPNotFound()
        uid = self.check(req.query.get('l', ''), kind, tid)
        if not uid or not self.account_ok(uid) or (kind == 'd' and not self.royal(uid)):
            raise web.HTTPForbidden()
        h = {'Cache-Control': 'private, max-age=3600' if kind == 'p' else 'private, no-store', 'X-Content-Type-Options': 'nosniff',
             'Content-Type': 'audio/mp4', 'Accept-Ranges': 'bytes'}
        if kind == 'd':
            h['Content-Disposition'] = 'attachment; filename="%s.m4a"' % tid
        return web.FileResponse(ROOT / 'a' / (tid + '.m4a'), headers=h)

    async def file_cover(self, req):
        from aiohttp import web
        tid = req.match_info.get('id', '')
        t = self.get(tid) if ID_RE.fullmatch(tid) else None
        p = ROOT / 'c' / (tid + '.jpg')
        if not t or t['state'] in ('removed', 'rejected') or not p.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(p, headers={'Cache-Control': 'public, max-age=86400', 'X-Content-Type-Options': 'nosniff'})

    # ------------------------------------------------------------ team review (CONTROL)
    async def ctl_list(self, req, uid, b):
        state = str(req.query.get('state') or (b or {}).get('state') or 'pending')
        if state not in ('pending', 'approved', 'rejected'):
            state = 'pending'
        base = self.base(req)
        order = 'created ASC' if state == 'pending' else 'reviewed DESC'
        rows = [self.row(r) for r in self.db.execute('SELECT %s FROM wkl_tracks WHERE state=? ORDER BY %s LIMIT 100' % (self.COLS, order), (state,))]
        items = []
        for t in rows:
            it = dict(self.item(t, uid, base), state=t['state'], reason=t['reason'], rights=True, reviewed=t['reviewed'])
            it['preview'] = '%s/api/ctlx/library/preview/%s.m4a?l=%s' % (base, t['id'], self.lease('r', uid, t['id'], 3600))
            items.append(it)
        counts = {s: n for s, n in self.db.execute("SELECT state, count(*) FROM wkl_tracks WHERE state IN ('pending','approved','rejected','processing') GROUP BY state")}
        return {'ok': True, 'state': state, 'items': items, 'counts': counts}

    async def ctl_decide(self, req, uid, b):
        b = b or {}
        tid = str(b.get('id') or '')
        t = self.get(tid) if ID_RE.fullmatch(tid) else None
        if not t or t['state'] not in ('pending', 'approved', 'rejected'):
            raise _Err('not_found', 404)
        ok = bool(b.get('ok'))
        reason = clean(b.get('reason'), 200)
        if not ok and len(reason) < 2:
            raise _Err('reason_needed')
        now = int(time.time())
        with self.db:
            self.db.execute('UPDATE wkl_tracks SET state=?, reason=?, reviewed=?, reviewer=? WHERE id=?',
                            ('approved' if ok else 'rejected', '' if ok else reason, now, uid, tid))
            try:
                self.ctl.audit(uid, 'library_ok' if ok else 'library_no', t['uid'])
            except Exception:
                pass
        return {'ok': True, 'id': tid, 'state': 'approved' if ok else 'rejected'}

    async def ctl_preview(self, req):
        from aiohttp import web
        tid = req.match_info.get('id', '')
        t = self.get(tid) if ID_RE.fullmatch(tid) else None
        p = ROOT / 'a' / (tid + '.m4a')
        if not t or not p.is_file() or not self.check(req.query.get('l', ''), 'r', tid):
            raise web.HTTPNotFound()
        return web.FileResponse(p, headers={'Cache-Control': 'private, no-store', 'Content-Type': 'audio/mp4', 'X-Content-Type-Options': 'nosniff'})

    # ------------------------------------------------------------ music tab wrapper
    async def music_resolve(self, req, uid):
        tid = str(req.query.get('id', ''))
        t = self.approved(tid)
        if not t:
            return {'ok': False, 'err': 'track_unavailable'}
        return {'ok': True, 'item': self.item(t, uid, self.base(req), full=True)}

    async def music_listen(self, req, uid):
        b = await req.json()
        tid = str((b or {}).get('id') or '')
        t = self.approved(tid)
        if not t:
            return {'ok': False, 'err': 'track_unavailable'}
        day = int(time.time() // 86400)
        with self.db:
            cur = self.db.execute('INSERT OR IGNORE INTO wkl_plays(id, uid, day) VALUES(?,?,?)', (tid, uid, day))
            if cur.rowcount:
                self.db.execute('UPDATE wkl_tracks SET plays=plays+1 WHERE id=?', (tid,))
            self.db.execute('DELETE FROM wkl_plays WHERE day<?', (day - 2,))
        return {'ok': True, 'recorded': bool(cur.rowcount)}

    def search_rows(self, q, base, uid):
        q = clean(q, 80)
        if not q:
            return []
        like = '%' + q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
        rows = self.db.execute("SELECT %s FROM wkl_tracks WHERE state='approved' AND (title LIKE ? ESCAPE '\\' OR artist LIKE ? ESCAPE '\\') ORDER BY plays DESC LIMIT 8" % self.COLS, (like, like))
        return [self.item(self.row(r), uid, base) for r in rows]

    @staticmethod
    def no_sc(items):
        return [x for x in (items or []) if not (isinstance(x, dict) and (x.get('provider') == 'soundcloud' or str(x.get('id', '')).startswith('sc.')))]

    def J(self, value, status=200):
        from aiohttp import web
        r = web.json_response(value, status=status)
        r.headers['Cache-Control'] = 'no-store'
        return r

    def wrap_music(self, app):
        rs = {}
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                p = info.get('path')
                if p and p.startswith(MUSIC + '/'):
                    rs[(r.method, p)] = r
        except Exception:
            return False
        if ('GET', MUSIC + '/chart') not in rs:
            return False
        auth = self.n.get('auth')
        me_handler = self.shop.me.handler
        x = self

        def body_of(resp):
            try:
                if getattr(resp, 'status', 0) != 200 or 'json' not in (resp.content_type or ''):
                    return None
                return json.loads(resp.body)
            except Exception:
                return None

        def filtering(old, add_search):
            async def inner(req):
                resp = await old(req)
                d = body_of(resp)
                if not isinstance(d, dict) or not isinstance(d.get('items'), list):
                    return resp
                d['items'] = x.no_sc(d['items'])
                if add_search:
                    try:
                        uid = int(req['u']['id'])
                    except Exception:
                        uid = 0
                    if uid:
                        mine = x.search_rows(req.query.get('q', ''), x.base(req), uid)
                        if mine:
                            ids = {m['id'] for m in mine}
                            d['items'] = mine + [i for i in d['items'] if i.get('id') not in ids]
                out = x.J(d, resp.status)
                return out
            inner._wk_lib = True
            return inner

        def by_id(old, ours, query_id=True):
            async def inner(req):
                ident = ''
                if query_id:
                    ident = str(req.query.get('id', ''))
                else:
                    try:
                        b = await req.json()
                        ident = str((b or {}).get('id') or '')
                    except Exception:
                        ident = ''
                if ident.startswith('wl.') and ours is not None:
                    return await ours(req)
                if ident.startswith('sc.'):
                    return x.J({'ok': False, 'err': 'track_unavailable'}, 404)
                return await old(req)
            inner._wk_lib = True
            return inner

        plan = [(('GET', MUSIC + '/chart'), lambda o: filtering(o, False)),
                (('GET', MUSIC + '/recommendations'), lambda o: filtering(o, False)),
                (('GET', MUSIC + '/search'), lambda o: filtering(o, True)),
                (('GET', MUSIC + '/resolve'), lambda o: by_id(o, me_handler(x.music_resolve))),
                (('POST', MUSIC + '/listen'), lambda o: by_id(o, me_handler(x.music_listen), False)),
                (('GET', MUSIC + '/audio-start'), lambda o: by_id(o, None)),
                (('POST', MUSIC + '/audio-start'), lambda o: by_id(o, None))]
        for key, make in plan:
            r = rs.get(key)
            if r is None or getattr(r.handler, '_wk_lib', False):
                continue
            try:
                r._handler = make(r.handler)
                self.wrapped.append(key[1].rsplit('/', 1)[-1])
            except Exception as e:
                print('wakhan library: %s not wrapped (%s)' % (key[1], e), flush=True)
        return True

    def find_ctl(self, app):
        try:
            from wakhan_ctlx import CtlX
        except Exception:
            return None
        for r in app.router.routes():
            info = r.resource.get_info() if r.resource is not None else {}
            if info.get('path') == '/api/ctl/me' and r.method == 'GET':
                return CtlX._ctl_from(r.handler)
        return None

    def hook(self, app):
        if self.hooked:
            return True
        ok = self.wrap_music(app)
        self.ctl = self.ctl or self.find_ctl(app)
        if not ok:
            return False
        self.hooked = True
        print('wakhan library: ready · wrapped %s · team review %s · ffmpeg %s' % (
            ','.join(self.wrapped) or 'none', 'on' if self.ctl else 'waiting', 'yes' if shutil.which('ffmpeg') else 'MISSING'), flush=True)
        return True

    def lazy(self, fn, perm):
        box = [None]
        x = self

        async def run(req):
            if box[0] is None:
                x.ctl = x.ctl or x.find_ctl(x.app or req.app)
                if x.ctl is None:
                    return x.J({'ok': False, 'err': 'not_ready'}, 503)
                box[0] = x.ctl.handler(fn, perm)
            try:
                return await box[0](req)
            except _Err as e:
                return x.J({'ok': False, 'err': e.code}, e.status)
        return run

    def routes(self, app, h=None):
        self.app = app
        h = h or self.shop.me.handler
        if not self.hook(app):
            async def later(_app):
                self.hook(_app)
            try:
                app.on_startup.append(later)
            except Exception:
                pass

        async def started(_app):
            self.start_worker()

        async def stopped(_app):
            if self.work is not None:
                self.work.cancel()
        try:
            app.on_startup.append(started)
            app.on_cleanup.append(stopped)
        except Exception:
            pass
        r = app.router
        r.add_post('/api/app/library/upload', h(self.api_upload))
        r.add_get('/api/app/library/mine', h(self.api_mine))
        r.add_post('/api/app/library/remove', h(self.api_remove))
        r.add_get('/api/app/library/new', h(self.api_new))
        r.add_get('/api/app/library/a/{id}.m4a', self.file_audio)
        r.add_get('/api/app/library/dl/{id}.m4a', self.file_audio)
        r.add_get('/api/app/library/c/{id}.jpg', self.file_cover)
        r.add_get('/api/ctlx/library', self.lazy(self.ctl_list, 'reports.read'))
        r.add_post('/api/ctlx/library/decide', self.lazy(self.ctl_decide, 'users.moderate'))
        r.add_get('/api/ctlx/library/preview/{id}.m4a', self.ctl_preview)


class _Err(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status
