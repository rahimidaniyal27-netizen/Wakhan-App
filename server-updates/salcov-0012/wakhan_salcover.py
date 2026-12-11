"""WAKHAN — salon ticket covers and bio (cinema part 4, 2026-12-11).  wakhan_salon.py itself is not changed.

  covers   a catalog of special ticket covers in groups (Premium and Royal); each cover can be switched off from the
           server at any time — salons that used it fall back to their normal look at once, no app update needed.
  photo    Royal only: the owner's own photo, cut on the phone to 1200x520 (the ticket shape). It is re-encoded here
           (no EXIF / location), checked, and while it waits for review only its owner sees it.
  bio      one short line under the salon name (60 characters).
Tables (new): wksc_catalog, wksc_cover, wksc_bio.  Files: <WEB>/wk2/covers/<id>.jpg + t_<id>.jpg, data/salcover/<key>.jpg
Routes: GET /api/app/salon/covers · POST /api/app/salon/cover · POST /api/app/salon/bio · GET /api/app/salcover/{name}
        GET|POST /api/app/salon/covers/admin (staff only: catalog on/off, approve / reject a photo)
The two salon lists (home, discover) get 'cover' and 'bio' through the salon-card module (wakhan_salcard.py).
"""
import base64, hashlib, io, json, re, time, unicodedata
from pathlib import Path

from wakhan_me import MeError

TIERS_SET = ('premium', 'royal')
TIERS_PHOTO = ('royal',)
ID = re.compile(r'^[a-z0-9_]{2,24}$')
KEY = re.compile(r'^[a-f0-9]{32}$')
FILE = re.compile(r'^(t_)?([a-z0-9_]{2,24})\.jpg$|^p_([a-f0-9]{32})\.jpg$')
W, H = 1200, 520
GROUPS = [('lux', 'لوکس شب', 'Night luxury'), ('af', 'افغانستان', 'Afghanistan'), ('won', 'عجایب دنیا', 'Wonders'),
          ('love', 'عاشقانه', 'Romance'), ('art', 'هنر و قصر', 'Art & palaces'), ('ani', 'حیوانات', 'Animals')]


def clean_bio(v):
    s = ''.join(c for c in str(v or '') if c in '\u200c\u200d' or not unicodedata.category(c).startswith('C'))   # keeps the Dari half-space
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:60]


class SalonCovers:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.n = getattr(shop, 'n', {}) or {}
        base = Path(__file__).resolve().parent
        web = self.n.get('WEB')
        self.cat_dir = Path(web) / 'wk2' / 'covers' if web else base / 'data' / 'covers'
        self.photo_dir = base / 'data' / 'salcover'
        self.nude = None                       # an automatic checker if one is installed; otherwise photos wait for review

    def init(self):
        self.db.executescript('''
CREATE TABLE IF NOT EXISTS wksc_catalog(id TEXT PRIMARY KEY,grp TEXT NOT NULL,fa TEXT NOT NULL,en TEXT NOT NULL,credit TEXT NOT NULL DEFAULT '',source TEXT NOT NULL DEFAULT '',tier TEXT NOT NULL DEFAULT 'premium',on_ INTEGER NOT NULL DEFAULT 1,sort INTEGER NOT NULL DEFAULT 0,ts INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS wksc_cover(code TEXT PRIMARY KEY,kind TEXT NOT NULL,ref TEXT NOT NULL,fx REAL NOT NULL DEFAULT .5,fy REAL NOT NULL DEFAULT .5,state TEXT NOT NULL DEFAULT 'ok',ts INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS wksc_bio(code TEXT PRIMARY KEY,bio TEXT NOT NULL,ts INTEGER NOT NULL);''')
        self.db.commit()
        try:
            self.photo_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        try:
            from nudenet import NudeDetector          # optional; only used when it is already installed
            self.nude = NudeDetector()
        except Exception:
            self.nude = None
        seed = Path(__file__).resolve().parent / 'salcover_catalog.json'
        if seed.is_file():
            self.seed(json.loads(seed.read_text('utf-8')))

    def seed(self, items):
        """adds catalog rows that are not there yet; never switches a cover back on"""
        now = int(time.time())
        with self.db:
            for i, x in enumerate(items):
                if not ID.match(str(x.get('id', ''))) or x.get('grp') not in [g[0] for g in GROUPS]:
                    continue
                self.db.execute('INSERT INTO wksc_catalog(id,grp,fa,en,credit,source,tier,on_,sort,ts) VALUES(?,?,?,?,?,?,?,1,?,?) ON CONFLICT(id) DO NOTHING',
                                (x['id'], x['grp'], str(x.get('fa', ''))[:30], str(x.get('en', ''))[:30], str(x.get('credit', ''))[:80],
                                 str(x.get('source', ''))[:200], 'premium', int(x.get('sort', i)), now))

    # ------------------------------------------------------------ helpers
    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    @property
    def salon(self):
        sc = getattr(self.shop, 'salcard', None)
        return getattr(sc, 'salon', None) if sc else None

    def tier(self, uid):
        try:
            return str(self.shop.tier(int(uid)) or 'free').lower()
        except Exception:
            return 'free'

    def own_code(self, b, uid):
        s = self.salon
        if s is None:
            raise MeError('not_ready', 503)
        code = s.code_of(b.get('code'))
        s.need_owner(code, uid)
        return code

    def url(self, kind, ref, thumb=False):
        if kind == 'set':
            return '/api/app/salcover/%s%s.jpg' % ('t_' if thumb else '', ref)
        return '/api/app/salcover/p_%s.jpg' % ref

    def catalog(self, only_on=True):
        rows = self.q('SELECT id,grp,fa,en,credit,on_ FROM wksc_catalog %s ORDER BY sort,id' % ('WHERE on_=1' if only_on else ''))
        return [{'id': r[0], 'grp': r[1], 'fa': r[2], 'en': r[3], 'credit': r[4], 'on': bool(r[5]), 'u': self.url('set', r[0]), 't': self.url('set', r[0], True)} for r in rows]

    def cover_of(self, code, viewer=None, owner=None, owner_tier=None):
        """what the ticket shows: None, or {u, fx, fy, kind, id?, state?}"""
        r = self.q('SELECT kind,ref,fx,fy,state FROM wksc_cover WHERE code=?', code)
        if not r:
            return None
        kind, ref, fx, fy, state = r[0]
        if kind == 'set':
            if not self.q('SELECT 1 FROM wksc_catalog WHERE id=? AND on_=1', ref):
                return None                              # switched off: back to the normal ticket
            if owner_tier is not None and owner_tier not in TIERS_SET:
                return None                              # the subscription ended
            return {'kind': 'set', 'id': ref, 'u': self.url('set', ref), 'fx': fx, 'fy': fy}
        if owner_tier is not None and owner_tier not in TIERS_PHOTO:
            return None
        if state == 'rejected':
            return None
        if state != 'ok' and (viewer is None or owner is None or int(viewer) != int(owner)):
            return None                                  # waiting for review: only the owner sees it
        return {'kind': 'photo', 'u': self.url('photo', ref), 'fx': fx, 'fy': fy, 'state': state}

    def bio_of(self, code):
        r = self.q('SELECT bio FROM wksc_bio WHERE code=?', code)
        return r[0][0] if r else ''

    def enrich(self, rows, viewer):
        tiers = {}
        for s in rows:
            code = str(s.get('code') or '')
            if not code:
                continue
            own = s.get('owner')
            try:
                own = int(own) if own is not None else None
            except Exception:
                own = None
            t = None
            if own is not None:
                if own not in tiers:
                    tiers[own] = self.tier(own)
                t = tiers[own]
            c = self.cover_of(code, viewer, own, t)
            if c:
                s['cover'] = {k: c[k] for k in ('u', 'fx', 'fy')}
            b = self.bio_of(code)
            if b:
                s['bio'] = b
        return rows

    # ------------------------------------------------------------ photos
    def photo_bytes(self, value):
        if not isinstance(value, str) or not value.startswith('data:image/jpeg;base64,'):
            raise MeError('photo_invalid')
        raw = value.split(',', 1)[1]
        if len(raw) > 1100000:
            raise MeError('photo_big')
        try:
            data = base64.b64decode(raw, validate=True)
        except Exception:
            raise MeError('photo_invalid')
        if data[:3] != b'\xff\xd8\xff':
            raise MeError('photo_invalid')
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(data))
            im.load()
            if im.width < 600 or not 2.1 <= im.width / max(1, im.height) <= 2.5:
                raise MeError('photo_shape')
            im = im.convert('RGB')
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            out = io.BytesIO()
            im.save(out, 'JPEG', quality=82, optimize=True, progressive=True)   # a new file: no EXIF, no location
            return out.getvalue(), True
        except MeError:
            raise
        except ImportError:
            raise MeError('photo_unavailable', 503)       # never keep a phone photo as it came (EXIF / location)
        except Exception:
            raise MeError('photo_invalid')

    def check(self, path):
        """'ok' when an installed checker finds nothing unsafe, else 'review' (only the owner sees it until approved)"""
        if self.nude is None:
            return 'review'
        try:
            found = self.nude.detect(str(path)) or []
            bad = [d for d in found if str(d.get('class', '')).endswith('EXPOSED') and float(d.get('score', 0)) >= .45
                   and not str(d.get('class', '')).startswith(('FACE', 'FEET', 'ARMPITS', 'BELLY', 'MALE_BREAST'))]
            return 'rejected' if bad else 'ok'
        except Exception:
            return 'review'

    # ------------------------------------------------------------ API
    async def api_covers(self, req, uid):
        s = self.salon
        code = None
        if s is not None:
            try:
                code = s.mine_code(uid)
            except Exception:
                code = None
        t = self.tier(uid)
        mine = self.cover_of(code, uid, uid, None) if code else None
        if mine and mine.get('kind') == 'photo':
            r = self.q('SELECT state FROM wksc_cover WHERE code=?', code)
            mine['state'] = r[0][0] if r else 'ok'
        return {'ok': True, 'tier': t, 'can_set': t in TIERS_SET, 'can_photo': t in TIERS_PHOTO,
                'groups': [{'id': g, 'fa': fa, 'en': en} for g, fa, en in GROUPS], 'items': self.catalog(),
                'mine': mine, 'bio': self.bio_of(code) if code else '', 'code': code}

    async def api_cover(self, req, uid):
        b = await self.shop.me.body(req)
        code = self.own_code(b, uid)
        t = self.tier(uid)
        now = int(time.time())
        old = self.q('SELECT kind,ref FROM wksc_cover WHERE code=?', code)
        if b.get('clear'):
            with self.db:
                self.db.execute('DELETE FROM wksc_cover WHERE code=?', (code,))
            self.drop(old)
            return {'ok': True, 'cover': None}
        try:
            fx = min(1.0, max(0.0, float(b.get('fx', .5))))
            fy = min(1.0, max(0.0, float(b.get('fy', .5))))
        except (TypeError, ValueError):
            raise MeError('bad_input')
        if b.get('set'):
            if t not in TIERS_SET:
                raise MeError('premium_required', 403)
            cid = str(b['set'])
            if not ID.match(cid) or not self.q('SELECT 1 FROM wksc_catalog WHERE id=? AND on_=1', cid):
                raise MeError('not_found', 404)
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO wksc_cover(code,kind,ref,fx,fy,state,ts) VALUES(?,'set',?,?,?,'ok',?)", (code, cid, fx, fy, now))
            self.drop(old)
            return {'ok': True, 'cover': self.cover_of(code, uid, uid)}
        if b.get('photo'):
            if t not in TIERS_PHOTO:
                raise MeError('royal_required', 403)
            self.shop.me.slow(uid, 'salon_cover', 6, 3600)
            data, _ = self.photo_bytes(b['photo'])
            key = hashlib.sha256(data + code.encode()).hexdigest()[:32]
            p = self.photo_dir / ('p_%s.jpg' % key)
            p.write_bytes(data)
            state = self.check(p)
            if state == 'rejected':
                p.unlink(missing_ok=True)
                raise MeError('photo_unsafe', 422)
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO wksc_cover(code,kind,ref,fx,fy,state,ts) VALUES(?,'photo',?,?,?,?,?)", (code, key, fx, fy, state, now))
            if old and old[0][1] != key:
                self.drop(old)
            return {'ok': True, 'cover': self.cover_of(code, uid, uid)}
        raise MeError('bad_input')

    def drop(self, old):
        try:
            if old and old[0][0] == 'photo' and KEY.match(old[0][1]):
                (self.photo_dir / ('p_%s.jpg' % old[0][1])).unlink(missing_ok=True)
        except Exception:
            pass

    async def api_bio(self, req, uid):
        b = await self.shop.me.body(req)
        code = self.own_code(b, uid)
        bio = clean_bio(b.get('bio'))
        with self.db:
            if bio:
                self.db.execute('INSERT OR REPLACE INTO wksc_bio(code,bio,ts) VALUES(?,?,?)', (code, bio, int(time.time())))
            else:
                self.db.execute('DELETE FROM wksc_bio WHERE code=?', (code,))
        return {'ok': True, 'bio': bio}

    async def api_admin(self, req, uid):
        try:
            self.shop.staff(uid)                         # raises for anyone who is not staff
        except MeError:
            raise
        except Exception:
            raise MeError('forbidden', 403)
        if req.method == 'GET':
            wait = [{'code': r[0], 'u': self.url('photo', r[1]), 'ts': r[2]} for r in self.q("SELECT code,ref,ts FROM wksc_cover WHERE kind='photo' AND state='review' ORDER BY ts LIMIT 100")]
            return {'ok': True, 'catalog': self.catalog(False), 'review': wait, 'checker': self.nude is not None}
        b = await self.shop.me.body(req)
        a = b.get('a')
        with self.db:
            if a in ('on', 'off') and ID.match(str(b.get('id', ''))):
                self.db.execute('UPDATE wksc_catalog SET on_=? WHERE id=?', (1 if a == 'on' else 0, b['id']))
            elif a in ('approve', 'reject') and re.fullmatch(r'[A-Z0-9]{4,8}', str(b.get('code', ''))):
                self.db.execute("UPDATE wksc_cover SET state=? WHERE code=? AND kind='photo'", ('ok' if a == 'approve' else 'rejected', b['code']))
            else:
                raise MeError('bad_input')
        try:
            self.shop.audit(uid, 'salcover_' + a, {k: b.get(k) for k in ('id', 'code')})
        except Exception:
            pass
        return {'ok': True}

    async def file(self, req):
        from aiohttp import web
        name = req.match_info.get('name', '')
        m = FILE.match(name)
        if not m:
            raise web.HTTPNotFound()
        if m.group(3):
            p = self.photo_dir / name
        else:
            if not self.q('SELECT 1 FROM wksc_catalog WHERE id=? AND on_=1', m.group(2)):
                raise web.HTTPNotFound()
            p = self.cat_dir / name
        if not p.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(p, headers={'Content-Type': 'image/jpeg', 'Cache-Control': 'public, max-age=86400',
                                            'X-Content-Type-Options': 'nosniff'})

    def routes(self, app, h):
        r = app.router
        r.add_get('/api/app/salon/covers', h(self.api_covers))
        r.add_post('/api/app/salon/cover', h(self.api_cover))
        r.add_post('/api/app/salon/bio', h(self.api_bio))
        r.add_route('GET', '/api/app/salon/covers/admin', h(self.api_admin))
        r.add_route('POST', '/api/app/salon/covers/admin', h(self.api_admin))
        r.add_get('/api/app/salcover/{name}', self.file)
        print('wakhan salon covers: catalog %d, automatic photo check %s' % (len(self.catalog(False)), 'on' if self.nude else 'off (photos wait for review)'), flush=True)
