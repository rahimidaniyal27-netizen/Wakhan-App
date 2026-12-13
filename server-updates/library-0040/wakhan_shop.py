"""WAKHAN «فروشگاه واخان» + «آیتم‌های من» on the server.

Items live in shop_items (owner-managed).  Gifts come from the app's real gift catalogue; the 32 profile-frame slots
exist but stay switched off until their final art is set — nothing made up is shown.  Every frame is a circle (the
client draws the ring around the round photo; art files are round, transparent centre).

  GET  /api/app/store               ?cat=gifts|frames|badges|effects|bgs|avatars|vip|all &tab= &q= &page=
  GET  /api/app/store/item          ?id=
  POST /api/app/store/fav           {id, on}
  POST /api/app/store/quote         {items:[{id, qty}]}                      server prices, total, balance
  POST /api/app/store/buy           {items, total, client_key, pin?}          one atomic coin move + ownership
  GET  /api/app/store/mine                                                    owned items (+ items your plan / level unlocks)
  POST /api/app/store/use           {id, on}                                  one frame / badge / effect active at a time
  POST /api/app/store/send          {id, to}                                  send a gift you own (no second charge)
  team:  GET /api/app/store/admin   ·   POST /api/app/store/admin {action: upsert|toggle|grant|revoke, ...}

Salon entrances (owner, 2026-12-11): four video entrances that a subscription unlocks — VIP: car + unicorn,
Premium: + phoenix, Royal: + lion.  They are not sold for coins (coin buying is closed).  Nothing new in the
database except shop_ent (the entrance a user chose; no row = the best one their plan gives).
  GET  /api/app/store/mine  also lists the entrances your plan gives (cat 'entrance', id 'e:<id>')
  POST /api/app/store/use   {id: 'e:<id>', on}
  GET  /api/app/store?cat=entrance                                           all four, locked or not
  GET  /api/app/store/ent   ?u=1,2,3                                         who of these enters a salon with what
  GET  /api/app/ent/<id>.mp4                                                 the video (public, range requests)

Closet decorations (owner, 2026-12-11): chat bubble, name card and mic wave, four of each, given by the plan
(VIP: aurora + neon, Premium: + ember, Royal: + gold).  Drawn by the app (no files); the server only says who wears
what.  Table shop_deco (uid, kind, item); no row = the best one the plan gives, 'none' = switched off.
  GET  /api/app/store/mine  also lists them (cat bubbles / nameplates / mics, id 'd:<id>')
  POST /api/app/store/use   {id: 'd:<id>', on}
  GET  /api/app/store/deco  ?u=1,2,3   entrance, bubble, name card, mic wave, title (badge) and level of these people

Video profile background (owner, 2026-12-11): Premium and Royal, 10 s, checked for nudity before it is shown —
see wakhan_bgv.py.  /api/app/store/deco and the profile card also carry it ('bgv': {v, p}).

«آمار و فعالیت» (owner, 2026-12-11): the person's own numbers — see wakhan_stats.py (GET /api/app/me/stats).
"""
import json, re, time

from wakhan_me import MeError
from wakhan_bk import NAMES
from wakhan_me_more import CLOSET, CLOSET_MAP

CATS = ('gifts', 'badges', 'effects', 'bgs', 'avatars')        # no frames for now (owner, 2026-11)
SLOT = {'frames': 'frame', 'badges': 'badge', 'effects': 'effect', 'bgs': 'background', 'avatars': 'avatar'}
RARITY = ('common', 'rare', 'epic', 'legend', 'vip', 'premium', 'royal', 'event')
TIER_RANK = {'free': 0, 'vip': 1, 'premium': 2, 'royal': 3}
PAGE = 9
CLOSET_CAT = {'crown': 'avatars', 'frame': 'frames', 'effect': 'effects', 'background': 'bgs', 'title': 'badges'}
# id, plan, name fa, name en, colour tone, length (s)
ENTRANCES = (('ent_car', 'vip', 'رانندهٔ شب', 'Night Driver', 'teal', 8.0),
             ('ent_unicorn', 'vip', 'تک‌شاخ شفق', 'Aurora Unicorn', 'pearl', 8.2),
             ('ent_phoenix', 'premium', 'ققنوس شعله', 'Flame Phoenix', 'crimson', 6.0),
             ('ent_lion', 'royal', 'پادشاه سالن', 'King of the Salon', 'gold', 6.0))
ENT = {e[0]: e for e in ENTRANCES}
ENT_V = 1                                                   # bump when a video file changes (cache key)
ENT_BEST = ('ent_lion', 'ent_phoenix', 'ent_car', 'ent_unicorn')    # the default when the user never chose
# closet decorations: kind -> store category; items: id, plan, name fa, name en, tone
DECO_CAT = {'bub': 'bubbles', 'npl': 'nameplates', 'mic': 'mics'}
DECO = {
    'bub': (('bub_aurora', 'vip', 'شفق صدفی', 'Pearl aurora', 'pearl'), ('bub_neon', 'vip', 'نئون شب', 'Neon night', 'teal'),
            ('bub_ember', 'premium', 'شعلهٔ ققنوس', 'Phoenix flame', 'crimson'), ('bub_gold', 'royal', 'طلای سلطنتی', 'Royal gold', 'gold')),
    'npl': (('npl_aurora', 'vip', 'شفق', 'Aurora', 'pearl'), ('npl_neon', 'vip', 'جادهٔ نئون', 'Neon road', 'teal'),
            ('npl_ember', 'premium', 'زغال ققنوس', 'Phoenix embers', 'crimson'), ('npl_gold', 'royal', 'تاج طلا', 'Golden crown', 'gold')),
    'mic': (('mic_aurora', 'vip', 'نور شفق', 'Aurora light', 'pearl'), ('mic_neon', 'vip', 'برق نئون', 'Neon lightning', 'teal'),
            ('mic_ember', 'premium', 'نفس آتش', 'Fire breath', 'crimson'), ('mic_gold', 'royal', 'فوارهٔ طلا', 'Golden fountain', 'gold')),
}
DECO_ITEM = {i[0]: (k,) + i for k, v in DECO.items() for i in v}        # id -> (kind, id, plan, fa, en, tone)
# names for wardrobe items the app adds (badges are the existing titles, drawn as jewels; live backgrounds)
W_NAMES = {'title_loyal': ('وفادار', 'Loyal'), 'title_social': ('اجتماعی', 'Social'), 'title_giver': ('بخشنده', 'Giver'),
           'title_legend': ('افسانه', 'Legend'), 'bgl_aurora': ('شب شفق', 'Aurora night'), 'bgl_neon': ('شهر نئون', 'Neon city'),
           'bgl_fire': ('آسمان آتش', 'Sky of fire'), 'bgl_gold': ('تالار طلا', 'Golden hall')}


class Shop:
    def __init__(self, me):
        self.me, self.n, self.db = me, me.n, me.db
        self.bgv = None
        self.stats = None
        self.quiet = None
        self.readr = None
        self.salinv = None
        self.logins = None
        self.export = None
        self.salcard = None
        self.salcover = None
        self.saldoor = None
        self.archshelf = None
        self.ytfeed = None
        self.seatcap = None
        self.homewhere = None
        self.salonlevel = None
        self.salonorder = None
        self.ctlx = None
        self.library = None

    def init(self):
        # names for the new wardrobe words (badge «legend», live backgrounds) where the app builds names from parts
        for mod in ('wakhan_bk', 'wakhan_level'):
            try:
                N = __import__(mod).NAMES
                for k, fa, en in (('legend', 'افسانه', 'legend'), ('neon', 'شهر نئون', 'neon city'), ('fire', 'آسمان آتش', 'sky of fire'),
                                  ('loyal', 'وفادار', 'loyal'), ('social', 'اجتماعی', 'social'), ('giver', 'بخشنده', 'giver')):
                    N.get('fa', {}).setdefault(k, fa)
                    N.get('en', {}).setdefault(k, en)
            except Exception:
                pass
        with self.db:
            self.db.executescript('''
            CREATE TABLE IF NOT EXISTS shop_items(id TEXT PRIMARY KEY, cat TEXT NOT NULL, name_fa TEXT NOT NULL, name_en TEXT NOT NULL DEFAULT '',
              desc_fa TEXT NOT NULL DEFAULT '', price INTEGER NOT NULL DEFAULT 0, rarity TEXT NOT NULL DEFAULT 'common', color TEXT NOT NULL DEFAULT '',
              icon TEXT NOT NULL DEFAULT '', code TEXT NOT NULL DEFAULT '', art TEXT NOT NULL DEFAULT '', tier TEXT NOT NULL DEFAULT 'free',
              repeatable INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, tags TEXT NOT NULL DEFAULT '[]', how TEXT NOT NULL DEFAULT '',
              sort INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS shop_owned(uid INTEGER NOT NULL, item TEXT NOT NULL, qty INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 0,
              src TEXT NOT NULL DEFAULT 'buy', ts INTEGER NOT NULL, PRIMARY KEY(uid, item));
            CREATE TABLE IF NOT EXISTS shop_hist(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, item TEXT NOT NULL, qty INTEGER NOT NULL DEFAULT 1,
              kind TEXT NOT NULL, op INTEGER NOT NULL DEFAULT 0, actor INTEGER NOT NULL DEFAULT 0, peer INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS shop_hist_uid ON shop_hist(uid, id);
            CREATE TABLE IF NOT EXISTS shop_fav(uid INTEGER NOT NULL, item TEXT NOT NULL, PRIMARY KEY(uid, item));
            CREATE TABLE IF NOT EXISTS shop_ent(uid INTEGER PRIMARY KEY, item TEXT NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS shop_deco(uid INTEGER NOT NULL, kind TEXT NOT NULL, item TEXT NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(uid, kind));
            ''')
            self.seed()
        try:                                                # video profile background (its own module; the shop works without it)
            from wakhan_bgv import Bgv
            b = Bgv(self)
            b.init()
            self.bgv = b
        except Exception:
            self.bgv = None

    def seed(self):
        """real gifts from the catalogue (kept in step) + 32 frame slots, switched off until their art exists"""
        now = int(time.time())
        try:
            cat = self.me.catalog()
        except Exception:
            cat = {}
        for i, (code, g) in enumerate(cat.items()):
            nm = g.get('name') or {}
            self.db.execute('''INSERT INTO shop_items(id, cat, name_fa, name_en, price, rarity, code, repeatable, active, sort, ts) VALUES(?,?,?,?,?,?,?,1,1,?,?)
                ON CONFLICT(id) DO UPDATE SET price=excluded.price, name_fa=excluded.name_fa, name_en=excluded.name_en''',
                            ('gift_' + code, 'gifts', nm.get('fa') or code, nm.get('en') or code, max(1, int(g.get('units', 100)) // 100),
                             self.me.rarity(int(g.get('units', 100))).replace('legendary', 'legend'), code, i, now))

    # ------------------------------------------------------------ helpers
    def tier(self, uid):
        t = self.n.get('WKT_TIERS')
        return t.tier(uid)['tier'] if t else 'free'

    def row(self, r, uid, lang='fa', owned=None, favs=None, mytier=None):
        (iid, cat, nfa, nen, dfa, price, rarity, color, icon, code, art, tier, rep, active, tags, how, sort, ts) = r
        tags = json.loads(tags or '[]')
        o = owned.get(iid) if owned is not None else self.db.execute('SELECT qty, active FROM shop_owned WHERE uid=? AND item=?', (uid, iid)).fetchone()
        mt = mytier or self.tier(uid)
        locked = TIER_RANK.get(tier, 0) > TIER_RANK.get(mt, 0)
        return {'id': iid, 'cat': cat, 'name': (nen if lang == 'en' and nen else nfa), 'desc': dfa, 'price': price, 'rarity': rarity, 'color': color,
                'icon': icon, 'code': code, 'art': art, 'tier': tier, 'repeatable': bool(rep), 'tags': tags,
                'new': 'new' in tags or ts > time.time() - 14 * 86400 and cat != 'gifts', 'popular': 'pop' in tags, 'how': how,
                'owned': bool(o), 'qty': o[0] if o else 0, 'active': bool(o and o[1]), 'locked': locked,
                'need': tier.capitalize() if locked else '', 'fav': iid in (favs or set())}

    COLS = 'id, cat, name_fa, name_en, desc_fa, price, rarity, color, icon, code, art, tier, repeatable, active, tags, how, sort, ts'

    def owned_map(self, uid):
        return {i: (q, a) for i, q, a in self.db.execute('SELECT item, qty, active FROM shop_owned WHERE uid=?', (uid,))}

    def favs(self, uid):
        return {r[0] for r in self.db.execute('SELECT item FROM shop_fav WHERE uid=?', (uid,))}

    def get(self, iid):
        return self.db.execute('SELECT %s FROM shop_items WHERE id=?' % self.COLS, (str(iid),)).fetchone()

    # ------------------------------------------------------------ salon entrances (plan items)
    @staticmethod
    def ent_video(eid):
        return '/api/app/ent/%s.mp4?v=%d' % (eid, ENT_V)

    @staticmethod
    def ent_owned(tier):
        rank = TIER_RANK.get(tier, 0)
        return [e[0] for e in ENTRANCES if TIER_RANK[e[1]] <= rank]

    def ent_active(self, uid, tier=None):
        """the entrance others see; a plan that ended quietly takes it away"""
        own = self.ent_owned(tier or self.tier(uid))
        if not own:
            return None
        r = self.db.execute('SELECT item FROM shop_ent WHERE uid=?', (int(uid),)).fetchone()
        if r:
            if r[0] == 'ent_none':
                return None
            if r[0] in own:
                return r[0]
        return next(e for e in ENT_BEST if e in own)

    def ent_item(self, eid, lang, tier, active):
        e = ENT[eid]
        locked = TIER_RANK[e[1]] > TIER_RANK.get(tier, 0)
        return {'id': 'e:' + eid, 'cat': 'entrance', 'name': e[3] if lang == 'en' else e[2], 'desc': '', 'price': 0, 'rarity': e[1],
                'color': e[4], 'icon': '', 'code': eid, 'art': '', 'video': self.ent_video(eid), 'len': e[5], 'tier': e[1],
                'repeatable': False, 'tags': [], 'new': True, 'popular': False, 'how': '', 'owned': not locked, 'qty': 0 if locked else 1,
                'active': active == eid, 'locked': locked, 'need': e[1].capitalize() if locked else '', 'fav': False,
                'via': 'tier:' + e[1], 'history': []}

    # ------------------------------------------------------------ bubbles, name cards, mic waves (plan items)
    @staticmethod
    def deco_owned(kind, tier):
        rank = TIER_RANK.get(tier, 0)
        return [i[0] for i in DECO[kind] if TIER_RANK[i[1]] <= rank]

    def deco_active(self, uid, kind, tier=None):
        own = self.deco_owned(kind, tier or self.tier(uid))
        if not own:
            return None
        r = self.db.execute('SELECT item FROM shop_deco WHERE uid=? AND kind=?', (int(uid), kind)).fetchone()
        if r:
            if r[0] == 'none':
                return None
            if r[0] in own:
                return r[0]
        return own[-1]                                      # the best one the plan gives

    def deco_item(self, iid, lang, tier, active):
        kind, iid, plan, fa, en, tone = DECO_ITEM[iid]
        locked = TIER_RANK[plan] > TIER_RANK.get(tier, 0)
        return {'id': 'd:' + iid, 'cat': DECO_CAT[kind], 'name': en if lang == 'en' else fa, 'desc': '', 'price': 0, 'rarity': plan,
                'color': tone, 'icon': '', 'code': iid, 'art': '', 'tier': plan, 'repeatable': False, 'tags': [], 'new': True,
                'popular': False, 'how': '', 'owned': not locked, 'qty': 0 if locked else 1, 'active': active == iid, 'locked': locked,
                'need': plan.capitalize() if locked else '', 'fav': False, 'via': 'tier:' + plan, 'history': []}

    def title_of(self, uid):
        try:
            t = self.me.more.closet(uid)['active'].get('title')
            return t if t and t not in ('title_none',) else None
        except Exception:
            return None

    async def api_deco(self, req, uid):
        """GET ?u=1,2,3 — what these people wear: entrance, bubble, name card, mic wave, title (badge), level"""
        raw = (req.query.get('u') or '')[:600]
        ids = []
        for x in raw.split(','):
            if x.strip().isdigit() and len(ids) < 50:
                ids.append(int(x.strip()))
        try:
            from wakhan_me_more import level_of
        except Exception:
            level_of = None
        out = {}
        for u in dict.fromkeys(ids):
            try:
                t = self.tier(u)
                d = {}
                e = self.ent_active(u, t)
                if e:
                    d['ent'] = {'id': e, 'v': self.ent_video(e), 'len': ENT[e][5], 'tier': ENT[e][1]}
                for k in DECO:
                    a = self.deco_active(u, k, t)
                    if a:
                        d[k] = a
                ti = self.title_of(u)
                if ti:
                    d['ttl'] = ti
                try:
                    d['lvl'] = int(level_of(self.me.xp(u))) if level_of else 0
                except Exception:
                    d['lvl'] = 0
                try:
                    v = self.bgv.of(u) if self.bgv else None
                    if v:
                        d['bgv'] = v
                except Exception:
                    pass
                out[str(u)] = d
            except Exception:
                continue
        return {'ok': True, 'deco': out}

    async def ent_file(self, req):
        """the entrance videos themselves: public, no login (a <video> cannot send one), ranges for iOS"""
        from pathlib import Path
        from aiohttp import web
        name = req.match_info.get('name', '')
        if not name.endswith('.mp4') or name[:-4] not in ENT:
            raise web.HTTPNotFound()
        p = Path(self.n.get('WEB') or '') / 'wk2' / 'ent' / name
        if not self.n.get('WEB') or not p.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(p, headers={'Content-Type': 'video/mp4', 'Cache-Control': 'public, max-age=2592000, immutable',
                                            'X-Content-Type-Options': 'nosniff'})

    async def api_ent(self, req, uid):
        """GET ?u=1,2,3 — for the salon: which of these people enter with which entrance (and their level)"""
        raw = (req.query.get('u') or '')[:600]
        ids = []
        for x in raw.split(','):
            if x.strip().isdigit() and len(ids) < 50:
                ids.append(int(x.strip()))
        try:
            from wakhan_me_more import level_of
        except Exception:
            level_of = None
        out = {}
        for u in dict.fromkeys(ids):
            try:
                eid = self.ent_active(u)
            except Exception:
                eid = None
            if not eid:
                continue
            lvl = 0
            try:
                lvl = int(level_of(self.me.xp(u))) if level_of else 0
            except Exception:
                pass
            e = ENT[eid]
            out[str(u)] = {'id': eid, 'v': self.ent_video(eid), 'len': e[5], 'tier': e[1], 'lvl': lvl}
        return {'ok': True, 'ents': out}

    # ------------------------------------------------------------ browse
    async def api_list(self, req, uid):
        q = req.query
        cat, tab, text = q.get('cat', 'all'), q.get('tab', 'all'), (q.get('q') or '').strip()[:40]
        page = max(0, min(200, int(q.get('page') or 0)))
        lang = (q.get('lang') or 'fa')[:2]
        if cat in DECO_CAT.values():
            k = next(k for k, c in DECO_CAT.items() if c == cat)
            mt = self.tier(uid)
            act = self.deco_active(uid, k, mt)
            items = [self.deco_item(i[0], lang, mt, act) for i in DECO[k]]
            return {'ok': True, 'items': items, 'page': 0, 'pages': 1, 'total': len(items)}
        if cat == 'entrance':
            mt = self.tier(uid)
            act = self.ent_active(uid, mt)
            items = [self.ent_item(e[0], lang, mt, act) for e in ENTRANCES]
            return {'ok': True, 'items': items, 'page': 0, 'pages': 1, 'total': len(items)}
        where, args = ['active=1'], []
        if cat in CATS:
            where.append('cat=?'); args.append(cat)
        elif cat == 'vip':
            where.append("tier!='free'")
        elif cat != 'all':                              # a category that is gone (e.g. frames) shows nothing
            where.append('0')
        if text:
            where.append('(name_fa LIKE ? OR name_en LIKE ?)'); args += ['%' + text + '%'] * 2
        if tab == 'vip':
            where.append("(tier!='free' OR rarity IN ('vip','premium','royal'))")
        elif tab in ('special', 'event', 'rare'):
            where.append("(tags LIKE ? OR rarity=?)"); args += ['%"' + tab + '"%', {'special': 'epic', 'event': 'event', 'rare': 'rare'}[tab]]
        elif tab == 'new':
            where.append("(tags LIKE '%\"new\"%' OR ts>?)"); args.append(int(time.time()) - 14 * 86400)
        order = 'sort, price'
        if tab == 'pop':
            order = "(SELECT count(*) FROM shop_hist h WHERE h.item=shop_items.id AND h.kind='buy') DESC, sort"
        sql = 'SELECT %s FROM shop_items WHERE %s ORDER BY %s' % (self.COLS, ' AND '.join(where), order)
        total = self.db.execute('SELECT count(*) FROM shop_items WHERE ' + ' AND '.join(where), args).fetchone()[0]
        rows = self.db.execute(sql + ' LIMIT ? OFFSET ?', args + [PAGE, page * PAGE]).fetchall()
        om, fv, mt = self.owned_map(uid), self.favs(uid), self.tier(uid)
        return {'ok': True, 'items': [self.row(r, uid, lang, om, fv, mt) for r in rows], 'page': page, 'pages': max(1, -(-total // PAGE)), 'total': total}

    async def api_item(self, req, uid):
        r = self.get(req.query.get('id'))
        if not r or (not r[13] and not self.db.execute('SELECT 1 FROM shop_owned WHERE uid=? AND item=?', (uid, r[0])).fetchone()):
            raise MeError('not_found', 404)
        return {'ok': True, 'item': self.row(r, uid, (req.query.get('lang') or 'fa')[:2], favs=self.favs(uid))}

    async def api_fav(self, req, uid):
        b = await self.me.body(req)
        iid = str(b.get('id') or '')
        if not self.get(iid) or type(b.get('on')) is not bool:
            raise MeError('bad_input')
        with self.db:
            if b['on']:
                self.db.execute('INSERT OR IGNORE INTO shop_fav VALUES(?,?)', (uid, iid))
            else:
                self.db.execute('DELETE FROM shop_fav WHERE uid=? AND item=?', (uid, iid))
        return {'ok': True}

    # ------------------------------------------------------------ cart / buy (prices only from here)
    def priced(self, uid, items):
        if not isinstance(items, list) or not 1 <= len(items) <= 30:
            raise MeError('bad_input')
        out, seen, total = [], set(), 0
        mt = self.tier(uid)
        for c in items:
            if not isinstance(c, dict):
                raise MeError('bad_input')
            iid, qty = str(c.get('id') or ''), c.get('qty', 1)
            if iid in seen or type(qty) is not int or not 1 <= qty <= 99:
                raise MeError('bad_input')
            seen.add(iid)
            r = self.get(iid)
            if not r or not r[13] or r[5] <= 0:
                raise MeError('not_for_sale', 409)
            it = self.row(r, uid, mytier=mt)
            if it['locked']:
                raise MeError('tier_needed', 403)
            if not it['repeatable']:
                if it['owned']:
                    raise MeError('already_owned', 409)
                qty = 1
            it['qty'] = qty
            total += it['price'] * qty
            out.append(it)
        return out, total

    async def api_quote(self, req, uid):
        b = await self.me.body(req)
        items, total = self.priced(uid, b.get('items'))
        return {'ok': True, 'items': items, 'total': total, 'balance': self.me.bk.coins(uid)}

    async def api_buy(self, req, uid):
        b = await self.me.body(req)
        bk = self.me.bk
        key = bk.key(b)
        self.me.slow(uid, 'shop_buy', 10, 60)
        old = self.db.execute("SELECT id FROM wm_coin_ops WHERE uid=? AND request_key=?", (uid, 'shop:' + key)).fetchone()
        if old:                                             # the same tap again: show the first result, charge nothing
            rows = self.db.execute('SELECT item, qty FROM shop_hist WHERE uid=? AND op=?', (uid, old[0])).fetchall()
            units = self.db.execute('SELECT units FROM wm_coin_ops WHERE id=?', (old[0],)).fetchone()[0]
            return {'ok': True, 'duplicate': True, 'balance': bk.coins(uid),
                    'receipt': {'items': [{'id': i, 'qty': q} for i, q in rows], 'total': units // 100, 'code': bk.code(old[0]), 'ts': int(time.time()), 'method': 'coins'}}
        items, total = self.priced(uid, b.get('items'))
        if b.get('total') is not None and b.get('total') != total:
            raise MeError('price_changed', 409)
        bk.pin_ok(uid, b.get('pin'))
        now = int(time.time())
        try:
            with self.db:
                op, created = bk.w.move('shop', uid, 0, total * 100, 'shop:' + key, {'items': [[i['id'], i['qty']] for i in items]})
                for i in items:
                    self.db.execute('''INSERT INTO shop_owned(uid, item, qty, src, ts) VALUES(?,?,?,?,?)
                        ON CONFLICT(uid, item) DO UPDATE SET qty=qty+excluded.qty''', (uid, i['id'], i['qty'], 'buy', now))
                    self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, op, ts) VALUES(?,?,?,?,?,?)', (uid, i['id'], i['qty'], 'buy', op, now))
        except ValueError as e:
            raise MeError(str(e) if str(e) in ('insufficient_coins', 'intent_mismatch') else 'bad_input')
        return {'ok': True, 'balance': bk.coins(uid),
                'receipt': {'items': [{'id': i['id'], 'name': i['name'], 'qty': i['qty']} for i in items], 'total': total, 'code': bk.code(op), 'ts': now, 'method': 'coins'}}

    # ------------------------------------------------------------ my items
    def mine(self, uid, lang='fa'):
        om, mt = self.owned_map(uid), self.tier(uid)
        items = []
        for r in self.db.execute('SELECT %s FROM shop_items WHERE id IN (SELECT item FROM shop_owned WHERE uid=?) ORDER BY cat, sort' % self.COLS, (uid,)):
            it = self.row(r, uid, lang, om, None, mt)
            h = self.db.execute('SELECT kind, actor, peer, ts FROM shop_hist WHERE uid=? AND item=? ORDER BY id DESC LIMIT 10', (uid, it['id'])).fetchall()
            it['history'] = [{'src': k, 'actor': a, 'ts': t} for k, a, p, t in h]
            it['ts'] = h[-1][3] if h else 0
            items.append(it)
        # what your plan / level / achievements unlock (wardrobe) — usable, not bought
        c = self.me.more.closet(uid)
        for i in c['items']:
            if not i['owned'] or i['id'].endswith('_none') or i['id'] == 'title_rank':
                continue
            cat = CLOSET_CAT.get(i['kind'])
            if not cat:
                continue
            nm = NAMES['fa']
            items.append({'id': 'w:' + i['id'], 'cat': cat, 'name': nm.get(i['kind'], i['kind']) + ' ' + nm.get(i['id'].split('_', 1)[1], i['id'].split('_', 1)[1]),
                          'rarity': i['rule'].split(':')[1] if i['rule'].startswith('tier:') else 'rare', 'color': '', 'art': '', 'code': '', 'icon': '',
                          'owned': True, 'qty': 1, 'active': c['active'].get(i['kind']) == i['id'], 'repeatable': False, 'via': i['rule'], 'history': []})
        try:                                                # salon entrances your plan gives
            act = self.ent_active(uid, mt)
            items += [self.ent_item(e, lang, mt, act) for e in self.ent_owned(mt)]
        except Exception:
            pass
        try:                                                # bubbles, name cards, mic waves your plan gives
            for k in DECO:
                act = self.deco_active(uid, k, mt)
                items += [self.deco_item(i, lang, mt, act) for i in self.deco_owned(k, mt)]
        except Exception:
            pass
        for it in items:                                    # jewel badges and live backgrounds have their own names
            w = W_NAMES.get(str(it.get('id', ''))[2:]) if str(it.get('id', '')).startswith('w:') else None
            if w:
                it['name'] = w[1] if lang == 'en' else w[0]
        return items

    async def api_mine(self, req, uid):
        return {'ok': True, 'items': self.mine(uid, (req.query.get('lang') or 'fa')[:2])}

    async def api_use(self, req, uid):
        b = await self.me.body(req)
        iid, on = str(b.get('id') or ''), b.get('on')
        if type(on) is not bool:
            raise MeError('bad_input')
        if iid.startswith('d:'):                            # bubble / name card / mic wave from the plan
            d = DECO_ITEM.get(iid[2:])
            if not d:
                raise MeError('bad_item')
            if iid[2:] not in self.deco_owned(d[0], self.tier(uid)):
                raise MeError('tier_needed', 403)
            now = int(time.time())
            with self.db:
                self.db.execute('INSERT INTO shop_deco(uid, kind, item, ts) VALUES(?,?,?,?) ON CONFLICT(uid, kind) DO UPDATE SET item=excluded.item, ts=excluded.ts',
                                (uid, d[0], iid[2:] if on else 'none', now))
                self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, ts) VALUES(?,?,0,?,?)', (uid, iid, 'use' if on else 'unuse', now))
            return {'ok': True, 'items': self.mine(uid)}
        if iid.startswith('e:'):                            # salon entrance from the plan
            eid = iid[2:]
            if eid not in ENT:
                raise MeError('bad_item')
            if eid not in self.ent_owned(self.tier(uid)):
                raise MeError('tier_needed', 403)
            now = int(time.time())
            with self.db:
                self.db.execute('INSERT INTO shop_ent(uid, item, ts) VALUES(?,?,?) ON CONFLICT(uid) DO UPDATE SET item=excluded.item, ts=excluded.ts',
                                (uid, eid if on else 'ent_none', now))
                self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, ts) VALUES(?,?,0,?,?)', (uid, iid, 'use' if on else 'unuse', now))
            return {'ok': True, 'items': self.mine(uid)}
        if iid.startswith('w:'):                            # wardrobe item from plan / level
            item = iid[2:]
            more = self.me.more
            if on:
                more.wear(uid, item)
            else:
                kind = (CLOSET_MAP.get(item) or [None, None])[1]
                if not kind:
                    raise MeError('bad_item')
                free = next(i for i, k, r in CLOSET if k == kind and r == 'free')
                more.wear(uid, free)
            self.clear_slot(uid, (CLOSET_MAP.get(item) or [0, ''])[1], keep_closet=True)
        else:
            r = self.get(iid)
            o = self.db.execute('SELECT qty FROM shop_owned WHERE uid=? AND item=?', (uid, iid)).fetchone()
            if not r or not o:
                raise MeError('not_owned', 403)
            if r[1] not in SLOT:
                raise MeError('bad_item')
            with self.db:
                if on:                                      # one per kind: switch the others off
                    self.db.execute('UPDATE shop_owned SET active=0 WHERE uid=? AND item IN (SELECT id FROM shop_items WHERE cat=?)', (uid, r[1]))
                self.db.execute('UPDATE shop_owned SET active=? WHERE uid=? AND item=?', (1 if on else 0, uid, iid))
                self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, ts) VALUES(?,?,0,?,?)', (uid, iid, 'use' if on else 'unuse', int(time.time())))
            if on:                                          # a bought frame wins over the plan frame
                kind = SLOT[r[1]]
                try:
                    free = next(i for i, k, rr in CLOSET if k == kind and rr == 'free')
                    self.me.more.wear(uid, free)
                except (StopIteration, Exception):
                    pass
        return {'ok': True, 'items': self.mine(uid)}

    def clear_slot(self, uid, kind, keep_closet=False):
        cat = next((c for c, k in SLOT.items() if k == kind), None)
        if cat:
            with self.db:
                self.db.execute('UPDATE shop_owned SET active=0 WHERE uid=? AND item IN (SELECT id FROM shop_items WHERE cat=?)', (uid, cat))

    def active(self, uid):
        """what others see on the round profile photo"""
        out = {}
        for iid, cat, art, color, rarity, icon in self.db.execute('''SELECT i.id, i.cat, i.art, i.color, i.rarity, i.icon FROM shop_owned o
                JOIN shop_items i ON i.id=o.item WHERE o.uid=? AND o.active=1''', (int(uid),)):
            if cat in SLOT:
                out[SLOT[cat]] = {'id': iid, 'art': art, 'color': color, 'rarity': rarity, 'icon': icon}
        out.pop('frame', None)                          # no profile frames for now (owner, 2026-11)
        try:                                            # name card, bubble, mic wave and badge for the profile
            t = self.tier(uid)
            for k in DECO:
                a = self.deco_active(uid, k, t)
                if a:
                    out[k] = {'id': a}
            ti = self.title_of(uid)
            if ti:
                out['ttl'] = {'id': ti}
            v = self.bgv.of(uid) if self.bgv else None
            if v:
                out['bgv'] = v
        except Exception:
            pass
        if False:
            try:
                f = self.me.more.closet(uid)['active'].get('frame')
                if f and not f.endswith('_none'):
                    out['frame'] = {'id': 'w:' + f, 'art': '', 'color': {'frame_silver': 'ice', 'frame_vip': 'violet', 'frame_premium': 'violet', 'frame_royal': 'gold'}.get(f, 'violet'),
                                    'rarity': f.split('_', 1)[1], 'icon': ''}
            except Exception:
                pass
        return out

    async def api_send(self, req, uid):
        """send a gift you already bought: no second charge; the friend sees it in «هدیه‌های دریافتی»"""
        b = await self.me.body(req)
        self.me.slow(uid, 'shop_send', 20, 60)
        iid, to = str(b.get('id') or ''), b.get('to')
        if type(to) is not int or to == uid:
            raise MeError('bad_input')
        r = self.get(iid)
        if not r or r[1] != 'gifts':
            raise MeError('bad_item')
        if not self.db.execute('SELECT 1 FROM wka_accounts WHERE uid=?', (to,)).fetchone():
            raise MeError('recipient_not_found', 404)
        try:
            if self.me.com.blocked(uid, to) or self.me.com.blocked(to, uid):
                raise MeError('recipient_not_found', 404)
        except MeError:
            raise
        except Exception:
            pass
        now = int(time.time())
        with self.db:
            cur = self.db.execute('UPDATE shop_owned SET qty=qty-1 WHERE uid=? AND item=? AND qty>0', (uid, iid))
            if cur.rowcount != 1:
                raise MeError('not_owned', 403)
            self.db.execute('DELETE FROM shop_owned WHERE uid=? AND item=? AND qty<=0', (uid, iid))
            h = self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, peer, ts) VALUES(?,?,1,?,?,?)', (uid, iid, 'send', to, now)).lastrowid
            self.db.execute('INSERT INTO wme_gifts(op, sender, recipient, gift, note, ts) VALUES(?,?,?,?,?,?)', (-h, uid, to, r[9], 'inventory', now))
        try:
            push = getattr(self.me.app, 'push', None)
            if push:
                import asyncio
                asyncio.get_running_loop().create_task(push.send(to, 'gift', uid))
        except Exception:
            pass
        return {'ok': True, 'items': self.mine(uid)}

    # ------------------------------------------------------------ team
    def staff(self, uid):
        if int(uid) == int(self.n.get('OWNER') or 0):
            return
        roles = self.me.bk.kv('shop_roles', ['senior_admin'])
        r = None
        try:
            r = self.db.execute('SELECT role FROM wctl_roles WHERE uid=?', (int(uid),)).fetchone()
        except Exception:
            pass
        if not r or r[0] not in roles:
            raise MeError('not_allowed', 403)

    def audit(self, actor, action, detail):
        self.db.execute('INSERT INTO bk_audit(actor, action, detail, ts) VALUES(?,?,?,?)', (actor, 'shop_' + action, json.dumps(detail, ensure_ascii=False), int(time.time())))

    def team_give(self, uid, to, iid, a='grant'):
        """team grant / revoke of a store item (no coins from anyone); caller holds the transaction"""
        r = self.get(iid)
        if type(to) is not int or not r or not self.db.execute('SELECT 1 FROM wka_accounts WHERE uid=?', (to,)).fetchone():
            raise MeError('bad_input')
        now = int(time.time())
        if a == 'grant':
            self.db.execute('''INSERT INTO shop_owned(uid, item, qty, src, ts) VALUES(?,?,1,'grant',?)
                ON CONFLICT(uid, item) DO UPDATE SET qty=CASE WHEN ? THEN qty+1 ELSE qty END''', (to, iid, now, r[12]))
        else:
            self.db.execute('DELETE FROM shop_owned WHERE uid=? AND item=?', (to, iid))
        self.db.execute('INSERT INTO shop_hist(uid, item, qty, kind, actor, ts) VALUES(?,?,1,?,?,?)', (to, iid, a, uid, now))

    async def api_admin(self, req, uid):
        self.staff(uid)
        if req.method == 'GET':
            rows = self.db.execute('SELECT %s FROM shop_items ORDER BY cat, sort' % self.COLS).fetchall()
            sales = dict(self.db.execute("SELECT item, sum(qty) FROM shop_hist WHERE kind='buy' GROUP BY item").fetchall())
            revenue = self.db.execute("SELECT coalesce(sum(units),0) FROM wm_coin_ops WHERE kind='shop'").fetchone()[0] // 100
            items = []
            for r in rows:
                it = self.row(r, 0)
                it['active_sale'] = bool(r[13]); it['sold'] = sales.get(r[0], 0)
                it['owners'] = self.db.execute('SELECT count(*) FROM shop_owned WHERE item=?', (r[0],)).fetchone()[0]
                items.append(it)
            return {'ok': True, 'items': items, 'revenue': revenue}
        b = await self.me.body(req)
        a = b.get('action')
        now = int(time.time())
        with self.db:
            if a == 'upsert':
                iid = str(b.get('id') or '')
                if not re.fullmatch(r'[a-z0-9_]{3,40}', iid) or b.get('cat') not in CATS or not str(b.get('name_fa') or '').strip():
                    raise MeError('bad_input')
                price = b.get('price', 0)
                if type(price) is not int or not 0 <= price <= 10_000_000 or b.get('rarity', 'common') not in RARITY or b.get('tier', 'free') not in TIER_RANK:
                    raise MeError('bad_input')
                if b['cat'] in ('frames', 'badges', 'effects', 'bgs', 'avatars') and b.get('repeatable'):
                    raise MeError('bad_input')          # wearable items are owned once
                art = str(b.get('art') or '')
                if art and not re.fullmatch(r'/s/wk2/store/[a-z0-9_/-]+\.webp', art):
                    raise MeError('bad_art')
                tags = [t for t in (b.get('tags') or []) if t in ('new', 'pop', 'special', 'event', 'rare')]
                self.db.execute('''INSERT INTO shop_items(id, cat, name_fa, name_en, desc_fa, price, rarity, color, icon, code, art, tier, repeatable, active, tags, how, sort, ts)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET cat=excluded.cat, name_fa=excluded.name_fa, name_en=excluded.name_en,
                    desc_fa=excluded.desc_fa, price=excluded.price, rarity=excluded.rarity, color=excluded.color, icon=excluded.icon, art=excluded.art,
                    tier=excluded.tier, repeatable=excluded.repeatable, active=excluded.active, tags=excluded.tags, how=excluded.how, sort=excluded.sort''',
                    (iid, b['cat'], str(b['name_fa'])[:40], str(b.get('name_en') or '')[:40], str(b.get('desc_fa') or '')[:160], price, b.get('rarity', 'common'),
                     str(b.get('color') or '')[:12], str(b.get('icon') or '')[:12], str(b.get('code') or '')[:40], art, b.get('tier', 'free'),
                     1 if b.get('repeatable') else 0, 1 if b.get('active', True) else 0, json.dumps(tags), str(b.get('how') or '')[:120], int(b.get('sort') or 0), now))
            elif a == 'toggle':
                if not self.get(b.get('id')) or type(b.get('on')) is not bool:
                    raise MeError('bad_input')
                self.db.execute('UPDATE shop_items SET active=? WHERE id=?', (1 if b['on'] else 0, b['id']))
            elif a in ('grant', 'revoke'):
                self.team_give(uid, b.get('uid'), str(b.get('id') or ''), a)
            else:
                raise MeError('bad_input')
            self.audit(uid, a, {k: v for k, v in b.items() if k != 'action'})
        return {'ok': True}

    def routes(self, app):
        r = app.router
        h = self.me.handler
        r.add_get('/api/app/store', h(self.api_list))
        r.add_get('/api/app/store/item', h(self.api_item))
        r.add_post('/api/app/store/fav', h(self.api_fav))
        r.add_post('/api/app/store/quote', h(self.api_quote))
        r.add_post('/api/app/store/buy', h(self.api_buy))
        r.add_get('/api/app/store/mine', h(self.api_mine))
        r.add_get('/api/app/store/ent', h(self.api_ent))
        r.add_get('/api/app/store/deco', h(self.api_deco))
        r.add_get('/api/app/ent/{name}', self.ent_file)
        r.add_post('/api/app/store/use', h(self.api_use))
        r.add_post('/api/app/store/send', h(self.api_send))
        if self.bgv is None:
            try:
                from wakhan_bgv import Bgv
                b = Bgv(self)
                b.init()
                self.bgv = b
            except Exception:
                self.bgv = None
        if self.bgv:
            self.bgv.routes(app, h)
        if self.stats is None:
            try:
                from wakhan_stats import Stats
                st = Stats(self)
                st.init()
                self.stats = st
            except Exception:
                self.stats = None
        if self.stats:
            self.stats.routes(app, h)
        if self.quiet is None:                              # quiet hours + pause for phone notifications (its own module)
            try:
                from wakhan_quiet import Quiet
                q = Quiet(self)
                q.init()
                self.quiet = q
            except Exception:
                self.quiet = None
        if self.quiet:
            self.quiet.routes(app, h)
        if self.readr is None:                              # «خوانده شد» switch for private chats (its own module)
            try:
                from wakhan_readr import ReadReceipts
                rr = ReadReceipts(self)
                rr.init()
                self.readr = rr
            except Exception:
                self.readr = None
        if self.readr:
            self.readr.routes(app, h)
        if self.salinv is None:                             # «who can invite me to a salon» (its own module)
            try:
                from wakhan_salinv import SalonInvites
                si = SalonInvites(self)
                si.init()
                self.salinv = si
            except Exception:
                self.salinv = None
        if self.salinv:
            self.salinv.routes(app, h)
        if self.logins is None:                             # «روش‌های ورود»: list and take off sign-in methods (its own module)
            try:
                from wakhan_logins import Logins
                lg = Logins(self)
                lg.init()
                self.logins = lg
            except Exception:
                self.logins = None
        if self.logins:
            self.logins.routes(app, h)
        if self.export is None:                             # «a copy of my data» (its own module)
            try:
                from wakhan_export import Export
                ex = Export(self)
                ex.init()
                self.export = ex
            except Exception:
                self.export = None
        if self.export:
            self.export.routes(app, h)
        if self.salcard is None:                            # the salon ticket: top members, friends inside, running game (its own module)
            try:
                from wakhan_salcard import SalonCards
                sc = SalonCards(self)
                sc.init()
                self.salcard = sc
            except Exception:
                self.salcard = None
        if self.salcard:
            self.salcard.routes(app, h)
        if self.salcover is None:                           # salon ticket covers (Premium / Royal) and bio (its own module)
            try:
                from wakhan_salcover import SalonCovers
                cv = SalonCovers(self)
                cv.init()
                self.salcover = cv
            except Exception as e:
                print('wakhan salon covers: not loaded (%s)' % type(e).__name__, flush=True)
                self.salcover = None
        if self.salcover:
            self.salcover.routes(app, h)
        if self.saldoor is None:                            # salon door: locked salons listed, requests to owner + admins (its own module)
            try:
                from wakhan_saldoor import SalonDoor
                dr = SalonDoor(self)
                dr.init()
                self.saldoor = dr
            except Exception as e:
                print('wakhan salon door: not loaded (%s)' % type(e).__name__, flush=True)
                self.saldoor = None
        if self.saldoor:
            self.saldoor.routes(app, h)
        if self.archshelf is None:                          # archive home: «new» and «top» shelves (cinema part 6, its own module)
            try:
                from wakhan_archshelf import ArchiveShelves
                ar = ArchiveShelves(self)
                ar.init()
                self.archshelf = ar
            except Exception as e:
                print('wakhan archive shelves: not loaded (%s)' % type(e).__name__, flush=True)
                self.archshelf = None
        if self.archshelf:
            self.archshelf.routes(app, h)
        if self.ytfeed is None:                             # YouTube tab: official API, «for you», «now in salons» (cinema part 8, its own module)
            try:
                from wakhan_ytfeed import YouTubeFeed
                yf = YouTubeFeed(self)
                yf.init()
                self.ytfeed = yf
            except Exception as e:
                print('wakhan youtube: not loaded (%s)' % type(e).__name__, flush=True)
                self.ytfeed = None
        if self.ytfeed:
            self.ytfeed.routes(app, h)
        if self.seatcap is None:                            # salon seats 4/8/10/16, presence = seats + 25 watchers (cinema part 11, its own module)
            try:
                from wakhan_seatcap import SeatCap
                sp = SeatCap(self)
                sp.init()
                self.seatcap = sp
            except Exception as e:
                print('wakhan seat cap: not loaded (%s)' % type(e).__name__, flush=True)
                self.seatcap = None
        if self.seatcap:
            self.seatcap.routes(app, h)
        if self.homewhere is None:                          # app home: where my friends are (its own module)
            try:
                from wakhan_homewhere import HomeWhere
                hw = HomeWhere(self)
                hw.init()
                self.homewhere = hw
            except Exception as e:
                print('wakhan home where: not loaded (%s)' % e, flush=True)
                self.homewhere = None
        if self.homewhere:
            self.homewhere.routes(app, h)
        if self.salonlevel is None:                         # salon level 1-15 (in-salon part 8, its own module)
            try:
                from wakhan_salonlevel import SalonLevel
                sl = SalonLevel(self)
                sl.init()
                self.salonlevel = sl
            except Exception as e:
                print('wakhan salon level: not loaded (%s)' % e, flush=True)
                self.salonlevel = None
        if self.salonlevel:
            self.salonlevel.routes(app, h)
        if self.salonorder is None:                         # «نظم سالون»: rules, timeouts, order log (in-salon part 18, its own module)
            try:
                from wakhan_salonorder import SalonOrder
                so = SalonOrder(self)
                so.init()
                self.salonorder = so
            except Exception as e:
                print('wakhan salon order: not loaded (%s)' % e, flush=True)
                self.salonorder = None
        if self.salonorder:
            self.salonorder.routes(app, h)
        if self.ctlx is None:                               # WAKHAN CONTROL part 2: strikes, mute, team notes, counts (its own module)
            try:
                from wakhan_ctlx import CtlX
                cx = CtlX(self)
                cx.init()
                self.ctlx = cx
            except Exception as e:
                print('wakhan ctlx: not loaded (%s)' % e, flush=True)
                self.ctlx = None
        if self.ctlx:
            self.ctlx.routes(app, h)
        if self.library is None:                            # «کتابخانهٔ واخان»: artists' own songs, team review, Royal downloads (its own module)
            try:
                from wakhan_library import Library
                lb = Library(self)
                lb.init()
                self.library = lb
            except Exception as e:
                print('wakhan library: not loaded (%s)' % e, flush=True)
                self.library = None
        if self.library:
            self.library.routes(app, h)
        r.add_route('GET', '/api/app/store/admin', h(self.api_admin))
        r.add_route('POST', '/api/app/store/admin', h(self.api_admin))
