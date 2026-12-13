"""WAKHAN — salon level (approved 2026-12-12, owner messages 14:30–14:51; built 2026-12-13).  wakhan_salon.py is not changed.

GET /api/app/salon/level?code=  ->  {ok, level, title, xp, at, next, need, pct, max, reward, eta,
                                     week:{today, week, visitors, gift, gift_cap}, today:[{src, xp}], path:[{n, title, reward, big}]}
Max level 15, a level never drops. XP (written only by this module, in its own tables sl_*):
  presence  1 per person-minute while 3+ people are inside (cap 120 minutes per person per day)
  visitor   10 for each person who enters this salon for the first time (cap 50 visitors a day)
  gift      weekly: first 10,000 coins = 1 XP per 2 coins, 10k–30k = 1 per 5, above 30k = 0; max 9,000 a week;
            the owner's own gifts do not count. Coins come from the gift catalogue when the server has one, otherwise 10 per gift.
Founder salons (owner uid in sl_kv 'founders') are kept at the top level (owner request 2026-12-13 00:03).
"""
import asyncio, datetime, json, time

TH = [0, 0, 2000, 6000, 13000, 25000, 45000, 75000, 120000, 185000, 275000, 400000, 560000, 770000, 1050000, 1400000]
MAX = 15
TITLES = {'fa': ['', 'تازه‌باز', 'گرم', 'آشنا', 'پرشور', 'محفل', 'دورهمی', 'پاتوق', 'سینمای کوچک', 'شب‌نشینی', 'تالار', 'بزم', 'کاروان‌سرا', 'قصر', 'افسانه‌ساز', 'افسانه'],
          'en': ['', 'Newly open', 'Warm', 'Familiar', 'Lively', 'Gathering', 'Get-together', 'Hangout', 'Little cinema', 'Night club', 'Hall', 'Feast', 'Caravanserai', 'Palace', 'Legend maker', 'Legend']}
REWARDS = {'fa': ['', 'عکس پس‌زمینه، 2 مدیر، پیام خوش‌آمد', '6 پس‌زمینهٔ واخان', 'پیوند کوتاه، 4 مدیر', '3 ایموجی سالون، رنگ حلقهٔ عکس', 'برچسب سالون برای اعضا، عکس متحرک',
                  'آمار ساده، یادآوری هفتگی', '5 ایموجی، بنر ورود رنگ سالون', 'ویدیوی پس‌زمینه', '6 مدیر، 3 برنامهٔ پیش رو، آمار کامل', 'هدیهٔ مخصوص سالون، نام و قاب طلایی',
                  '8 ایموجی، برچسب طلایی', 'افکت ورود سالون، تم جشن‌ها', 'پیشنهاد هفتگی در سینما', 'نشان «میزبان افسانه‌ای»', 'Lv.15 درخشان، قاب افسانه‌ای'],
           'en': ['', 'Photo background, 2 admins, welcome note', '6 Wakhan backgrounds', 'Short link, 4 admins', '3 salon emotes, photo ring colour', 'Salon tag for members, animated photo',
                  'Simple stats, weekly reminder', '5 emotes, salon-colour entrance banner', 'Video background', '6 admins, 3 upcoming events, full stats', 'Salon gift, gold name & frame',
                  '8 emotes, gold tag', 'Salon entrance effect, festival themes', 'Weekly spotlight in cinema', '«Legendary host» badge', 'Glowing Lv.15, legendary frame']}
BIG = {5, 8, 10, 15}
PRES_CAP, VIS_CAP, GIFT_CAP = 120, 50, 9000
TICK = 60


def level_of(xp):
    lv = 1
    for n in range(2, MAX + 1):
        if xp >= TH[n]:
            lv = n
    return lv


def gift_xp(coins):
    c = max(0, int(coins))
    x = min(c, 10000) // 2 + max(0, min(c, 30000) - 10000) // 5
    return min(GIFT_CAP, x)


def today(t=None):
    return datetime.date.fromtimestamp(t or time.time()).isoformat()


def week_of(t=None):
    d = datetime.date.fromtimestamp(t or time.time())
    y, w, _ = d.isocalendar()
    return '%d-W%02d' % (y, w)


class SalonLevel:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.task = None
        self.price = None

    def init(self):
        with self.db:
            self.db.executescript('''
            CREATE TABLE IF NOT EXISTS sl_xp(code TEXT PRIMARY KEY, xp INTEGER NOT NULL DEFAULT 0, ts INTEGER);
            CREATE TABLE IF NOT EXISTS sl_log(id INTEGER PRIMARY KEY, code TEXT, src TEXT, delta INTEGER, day TEXT, ts INTEGER);
            CREATE INDEX IF NOT EXISTS sl_log_cd ON sl_log(code, day);
            CREATE TABLE IF NOT EXISTS sl_pres(code TEXT, uid INTEGER, day TEXT, mins INTEGER, PRIMARY KEY(code, uid, day));
            CREATE TABLE IF NOT EXISTS sl_seen(code TEXT, uid INTEGER, ts INTEGER, PRIMARY KEY(code, uid));
            CREATE TABLE IF NOT EXISTS sl_gw(code TEXT, week TEXT, applied INTEGER, PRIMARY KEY(code, week));
            CREATE TABLE IF NOT EXISTS sl_kv(k TEXT PRIMARY KEY, v TEXT);''')
        self.price = self.find_prices()

    # ---------- helpers
    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    def kv(self, k, default=None):
        r = self.q('SELECT v FROM sl_kv WHERE k=?', k)
        try:
            return json.loads(r[0][0]) if r else default
        except Exception:
            return default

    def salon(self):
        return getattr(getattr(self.shop, 'salcard', None), 'salon', None)

    def find_prices(self):
        """gift code -> coins, from a gift catalogue table when the server has one"""
        out = {}
        for (t,) in self.q("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%gift%'"):
            cols = [r[1] for r in self.q('PRAGMA table_info("%s")' % t)]
            pc = next((c for c in ('price', 'coins', 'cost') if c in cols), None)
            if 'code' in cols and pc and t != 'wm70_cinema_gifts':
                for code, p in self.q('SELECT code, "%s" FROM "%s"' % (pc, t)):
                    try:
                        if code and int(p) > 0:
                            out[str(code)] = int(p)
                    except Exception:
                        pass
                if out:
                    return out
        return out

    def owner_of(self, code):
        r = self.q('SELECT owner FROM rooms WHERE code=?', code)
        try:
            return int(r[0][0]) if r and r[0][0] is not None else 0
        except Exception:
            return 0

    def xp(self, code):
        r = self.q('SELECT xp FROM sl_xp WHERE code=?', code)
        return int(r[0][0]) if r else 0

    def add(self, code, src, delta, now=None):
        if delta <= 0:
            return
        now = int(now or time.time())
        self.db.execute('INSERT INTO sl_log(code, src, delta, day, ts) VALUES(?,?,?,?,?)', (code, src, int(delta), today(now), now))
        self.db.execute('INSERT INTO sl_xp(code, xp, ts) VALUES(?,?,?) ON CONFLICT(code) DO UPDATE SET xp=xp+excluded.xp, ts=excluded.ts', (code, int(delta), now))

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

    def codes(self, salon):
        n = getattr(salon, 'n', None) or {}
        out = []
        for table in ('CIN', 'CV'):
            for k in list((n.get(table) or {}).keys()):
                k = str(k)
                if k.startswith('r:') and k[2:] not in out:
                    out.append(k[2:])
        return out

    # ---------- the minute tick
    def tick(self, now=None):
        now = int(now or time.time())
        day, wk = today(now), week_of(now)
        s = self.salon()
        with self.db:
            if s is not None:
                for code in self.codes(s)[:400]:
                    ppl = self.present(s, code)
                    owner = self.owner_of(code)
                    # first visits (the owner is not a visitor)
                    vis_today = self.q("SELECT COALESCE(SUM(delta),0) FROM sl_log WHERE code=? AND day=? AND src='visitor'", code, day)[0][0] // 10
                    for u in ppl:
                        if u == owner or vis_today >= VIS_CAP:
                            continue
                        if not self.q('SELECT 1 FROM sl_seen WHERE code=? AND uid=?', code, u):
                            self.db.execute('INSERT OR IGNORE INTO sl_seen(code, uid, ts) VALUES(?,?,?)', (code, u, now))
                            self.add(code, 'visitor', 10, now)
                            vis_today += 1
                    if len(ppl) >= 3:
                        got = 0
                        for u in ppl:
                            r = self.q('SELECT mins FROM sl_pres WHERE code=? AND uid=? AND day=?', code, u, day)
                            m = int(r[0][0]) if r else 0
                            if m >= PRES_CAP:
                                continue
                            self.db.execute('INSERT INTO sl_pres(code, uid, day, mins) VALUES(?,?,?,1) ON CONFLICT(code, uid, day) DO UPDATE SET mins=mins+1', (code, u, day))
                            got += 1
                        self.add(code, 'presence', got, now)
            # weekly gift XP, applied as the week goes on
            monday = datetime.date.fromtimestamp(now) - datetime.timedelta(days=datetime.date.fromtimestamp(now).weekday())
            start = int(time.mktime(monday.timetuple()))
            per = {}
            for room, sender, code_g in self.q('SELECT room, sender, code FROM wm70_cinema_gifts WHERE ts>=?', start):
                if not room:
                    continue
                room = str(room)
                try:
                    if int(sender or 0) == self.owner_of(room):
                        continue
                except Exception:
                    pass
                per[room] = per.get(room, 0) + (self.price.get(str(code_g), 10) if self.price else 10)
            for room, coins in per.items():
                want = gift_xp(coins)
                r = self.q('SELECT applied FROM sl_gw WHERE code=? AND week=?', room, wk)
                have = int(r[0][0]) if r else 0
                if want > have:
                    self.db.execute('INSERT INTO sl_gw(code, week, applied) VALUES(?,?,?) ON CONFLICT(code, week) DO UPDATE SET applied=excluded.applied', (room, wk, want))
                    self.add(room, 'gift', want - have, now)
            # founder salons stay at the top level
            for f in self.kv('founders', []) or []:
                for (code,) in self.q('SELECT code FROM rooms WHERE owner=?', int(f)):
                    have = self.xp(code)
                    if have < TH[MAX]:
                        self.add(code, 'founder', TH[MAX] - have, now)

    async def loop(self):
        while True:
            try:
                await asyncio.sleep(TICK)
                self.tick()
            except asyncio.CancelledError:
                return
            except Exception as e:
                print('wakhan salon level: tick failed (%s)' % type(e).__name__, flush=True)

    async def start(self, app):
        if self.task is None:
            self.task = asyncio.ensure_future(self.loop())

    async def stop(self, app):
        if self.task:
            self.task.cancel()

    # ---------- the API
    def card(self, code, lang='fa'):
        L = 'en' if lang == 'en' or lang == 'de' else 'fa'
        xp = self.xp(code)
        lv = level_of(xp)
        mx = lv >= MAX
        lo, hi = TH[lv], TH[min(MAX, lv + 1)]
        pct = 100 if mx else round((xp - lo) * 100 / max(1, hi - lo))
        day, wk = today(), week_of()
        week0 = (datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
        t_rows = self.q('SELECT src, SUM(delta) FROM sl_log WHERE code=? AND day=? GROUP BY src', code, day)
        today_xp = sum(int(r[1] or 0) for r in t_rows if r[0] != 'founder')
        week_xp = int(self.q("SELECT COALESCE(SUM(delta),0) FROM sl_log WHERE code=? AND day>=? AND src!='founder'", code, week0)[0][0] or 0)
        vis = int(self.q("SELECT COUNT(*) FROM sl_seen WHERE code=? AND ts>=?", code, int(time.mktime(datetime.date.fromisoformat(week0).timetuple())))[0][0] or 0)
        g = self.q('SELECT applied FROM sl_gw WHERE code=? AND week=?', code, wk)
        eta = None
        if not mx and week_xp > 0:
            days = max(1, (datetime.date.today() - datetime.date.fromisoformat(week0)).days + 1)
            eta = max(1, round((hi - xp) / (week_xp / days)))
        return {'ok': True, 'level': lv, 'title': TITLES[L][lv], 'xp': xp, 'at': lo, 'next': None if mx else hi,
                'need': 0 if mx else hi - xp, 'pct': pct, 'max': mx, 'reward': None if mx else REWARDS[L][lv + 1], 'eta': eta,
                'week': {'today': today_xp, 'week': week_xp, 'visitors': vis, 'gift': int(g[0][0]) if g else 0, 'gift_cap': GIFT_CAP},
                'today': [{'src': r[0], 'xp': int(r[1] or 0)} for r in t_rows if r[0] != 'founder'],
                'path': [{'n': n, 'title': TITLES[L][n], 'reward': REWARDS[L][n], 'big': n in BIG} for n in range(1, MAX + 1)]}

    async def api(self, req, uid):
        if self.task is None:
            await self.start(None)
        code = str(req.query.get('code') or '').strip()[:40]
        if not code:
            return {'ok': False, 'err': 'code'}
        s = self.salon()
        try:
            if s is not None:
                info = s.hall.info(code, uid)
                if not info or not s.visible(code, uid, info):
                    return {'ok': False, 'err': 'not_found'}
        except Exception:
            return {'ok': False, 'err': 'not_found'}
        lang = str(req.query.get('lang') or req.headers.get('X-Lang') or 'fa')[:2]
        return self.card(code, lang)

    def routes(self, app, h):
        app.router.add_get('/api/app/salon/level', h(self.api))
        try:
            app.on_startup.append(self.start)
            app.on_cleanup.append(self.stop)
        except Exception:
            try:
                asyncio.get_running_loop()
                self.task = asyncio.ensure_future(self.loop())
            except Exception:
                pass
        print('wakhan salon level: levels 1-15 from presence, visitors and gifts', flush=True)
