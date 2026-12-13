"""WAKHAN — «نظم سالون» salon order (approved 2026-12-13 01:45, in-salon part 18).  wakhan_salon.py / wakhan_community_v70.py are not changed.

GET  /api/app/salon/order?code=          -> {ok, manage, role, rules:{on, words, auto, slow, links, newbie}, timeouts:{uid: until}, stats:{hidden, muted}, log:[...]}
POST /api/app/salon/order                {code, on?, words?, auto?, slow?, links?, newbie?}   owner or admins
POST /api/app/salon/order/timeout        {code, uid, secs}   secs 0 = open the chat again, -1 = until the salon empties (max 12 h)
POST /api/app/salon/order/gain           {code, uid, gain}   owner or admins: one person's voice for everyone, 50–150 % (100 = normal);
                                          every listener's app reads «gains» from GET and applies it on its own phone
The room chat is checked inside the hall's permission check WM_HALL51.allowed(code, uid, 'chat') (where the salon's «close chat» is enforced too):
  timeout       -> err 'order_muted'
  banned word   -> err 'order_word' (message not sent; auto mute when set)
  slow chat     -> err 'slow'
  link          -> err 'order_link' when links are for the team only
  newcomer      -> err 'order_new' in the first 2 minutes
The owner, admins and the playback helper are never limited by the rules (a timeout still applies to admins only when the owner set it).
Order log: this module's actions, plus roles / remove / ban / unban / off-seat seen on their own endpoints.
"""
import asyncio, contextvars, json, re, time, datetime

from aiohttp import web

CUR = contextvars.ContextVar('wk_order_text', default=None)
DEF = {'on': True, 'words': [], 'auto': 0, 'slow': 0, 'links': 'all', 'newbie': 0}
AUTO_OK, SLOW_OK = (0, 300, 600, 3600), (0, 3, 5, 10, 30)
END_MAX = 12 * 3600
LINK = re.compile(r'(https?://|www\.|t\.me/|\b[a-z0-9-]{2,}\.(com|net|org|ir|af|me|io|ly|gg|xyz|info|link|app|site|online|tk|ru)\b)', re.I)
ZW = re.compile('[​-‏‪-‮⁦-⁩ً-ٰٟـ]')
MAP = str.maketrans({'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'ة': 'ه', 'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ۀ': 'ه'})


def norm(s):
    s = ZW.sub('', str(s or '')).translate(MAP).lower()
    return re.sub(r'\s+', ' ', s).strip()


def squash(s):
    return re.sub(r'[\s\.\-_*•·]+', '', s)


def hit_word(text, words):
    t = norm(text)
    if not t:
        return None
    ts = squash(t)
    for w in words or []:
        w0 = norm(w)
        if w0 and (w0 in t or (len(squash(w0)) >= 3 and squash(w0) in ts)):
            return w0
    return None


def today(t=None):
    return datetime.date.fromtimestamp(int(t or time.time())).isoformat()


def clean_rules(old, b):
    r = dict(DEF)
    r.update(old or {})
    if 'on' in b:
        r['on'] = bool(b['on'])
    if 'words' in b and isinstance(b['words'], list):
        seen = []
        for w in b['words']:
            w = norm(w)[:40]
            if w and w not in seen:
                seen.append(w)
        r['words'] = seen[:200]
    if 'auto' in b:
        try:
            r['auto'] = int(b['auto']) if int(b['auto']) in AUTO_OK else r['auto']
        except Exception:
            pass
    if 'slow' in b:
        try:
            r['slow'] = int(b['slow']) if int(b['slow']) in SLOW_OK else r['slow']
        except Exception:
            pass
    if 'links' in b:
        r['links'] = 'team' if b['links'] == 'team' else 'all'
    if 'newbie' in b:
        try:
            r['newbie'] = 120 if int(b['newbie']) else 0
        except Exception:
            r['newbie'] = 0
    return r


class SalonOrder:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.last = {}          # (code, uid) -> ts of the last message (slow chat)
        self.seen = {}          # (code, uid) -> first seen in the salon (newcomers)
        self.cache = {}
        self.done = {}
        self.task = None

    def init(self):
        with self.db:
            self.db.executescript('''
            CREATE TABLE IF NOT EXISTS so_rules(code TEXT PRIMARY KEY, rules TEXT NOT NULL, ts INTEGER);
            CREATE TABLE IF NOT EXISTS so_to(code TEXT, uid INTEGER, until INTEGER, kind TEXT, actor INTEGER, ts INTEGER, PRIMARY KEY(code, uid));
            CREATE TABLE IF NOT EXISTS so_log(id INTEGER PRIMARY KEY, code TEXT, ts INTEGER, kind TEXT, actor INTEGER, target INTEGER, n INTEGER, secs INTEGER);
            CREATE INDEX IF NOT EXISTS so_log_c ON so_log(code, ts);
            CREATE TABLE IF NOT EXISTS so_gain(code TEXT, uid INTEGER, gain INTEGER, actor INTEGER, ts INTEGER, PRIMARY KEY(code, uid));
            CREATE TABLE IF NOT EXISTS so_stat(code TEXT, day TEXT, hidden INTEGER DEFAULT 0, muted INTEGER DEFAULT 0, PRIMARY KEY(code, day));''')

    # ---------- helpers
    def q(self, sql, *a):
        try:
            return self.db.execute(sql, a).fetchall()
        except Exception:
            return []

    def salon(self):
        return getattr(getattr(self.shop, 'salcard', None), 'salon', None)

    def owner_of(self, code):
        r = self.q('SELECT owner FROM rooms WHERE code=?', code)
        try:
            return int(r[0][0]) if r and r[0][0] is not None else 0
        except Exception:
            return 0

    def role(self, code, uid):
        uid = int(uid or 0)
        if not uid:
            return 'none'
        if uid == self.owner_of(code):
            return 'owner'
        for t in ('wks_roles', 'wkc_members'):
            r = self.q('SELECT role FROM "%s" WHERE code=? AND uid=?' % t, code, uid)
            if r and str(r[0][0]) == 'admin':
                return 'admin'
        return 'member'

    def helper(self, code, uid):
        s = self.salon()
        try:
            hosts = s.q('SELECT uid FROM room_hosts WHERE room=?', code) if s is not None else []
        except Exception:
            hosts = []
        if not hosts:
            hosts = self.q('SELECT uid FROM room_hosts WHERE room=?', code)
        return any(int(h[0]) == int(uid) for h in hosts or [])

    def rules(self, code):
        c = self.cache.get(code)
        if c and time.time() - c[0] < 15:
            return c[1]
        r = self.q('SELECT rules FROM so_rules WHERE code=?', code)
        try:
            out = clean_rules(json.loads(r[0][0]), {}) if r else dict(DEF)
        except Exception:
            out = dict(DEF)
        self.cache[code] = (time.time(), out)
        return out

    def person(self, uid, viewer=0):
        s = self.salon()
        try:
            if s is not None and hasattr(s, 'person'):
                p = s.person(int(uid), int(viewer or 0))
                if isinstance(p, dict):
                    return {'id': int(uid), 'name': p.get('name') or '', 'avatar': p.get('avatar') or p.get('photo') or ''}
        except Exception:
            pass
        return {'id': int(uid), 'name': ''}

    def log(self, code, kind, actor=0, target=0, n=0, secs=0):
        now = int(time.time())
        with self.db:
            if kind == 'hide':      # one line per day, counted up
                r = self.q("SELECT id FROM so_log WHERE code=? AND kind='hide' AND ts>=?", code, now - 86400)
                if r:
                    self.db.execute('UPDATE so_log SET n=n+?, ts=? WHERE id=?', (int(n or 1), now, r[0][0]))
                    return
            self.db.execute('INSERT INTO so_log(code, ts, kind, actor, target, n, secs) VALUES(?,?,?,?,?,?,?)', (code, now, kind, int(actor or 0), int(target or 0), int(n or 0), int(secs or 0)))
            self.db.execute('DELETE FROM so_log WHERE code=? AND id NOT IN (SELECT id FROM so_log WHERE code=? ORDER BY ts DESC LIMIT 200)', (code, code))

    def stat(self, code, col):
        with self.db:
            self.db.execute('INSERT INTO so_stat(code, day, %s) VALUES(?,?,1) ON CONFLICT(code, day) DO UPDATE SET %s=%s+1' % (col, col, col), (code, today()))

    def timeout_until(self, code, uid):
        r = self.q('SELECT until FROM so_to WHERE code=? AND uid=?', code, int(uid))
        u = int(r[0][0]) if r else 0
        return u if u > time.time() else 0

    def set_timeout(self, code, uid, secs, actor, kind):
        now = int(time.time())
        with self.db:
            if secs == 0:
                self.db.execute('DELETE FROM so_to WHERE code=? AND uid=?', (code, int(uid)))
                return 0
            until = now + (END_MAX if secs < 0 else int(secs))
            self.db.execute('INSERT OR REPLACE INTO so_to(code, uid, until, kind, actor, ts) VALUES(?,?,?,?,?,?)', (code, int(uid), until, 'end' if secs < 0 else kind, int(actor or 0), now))
        self.stat(code, 'muted')
        return until

    # ---------- the chat check (called inside the salon's chat gate)
    def check(self, code, uid):
        """None = allowed, otherwise an error code. text is the message being sent (None when only the state is asked)."""
        text = CUR.get()
        code, uid = str(code), int(uid or 0)
        if not uid:
            return None
        r0 = self.role(code, uid)
        if r0 == 'owner':
            return None
        u = self.timeout_until(code, uid)
        if u:
            return 'order_muted'
        if text is None:
            return None
        R = self.rules(code)
        team = r0 == 'admin' or self.helper(code, uid)
        if not R.get('on', True) or team:
            return None
        now = time.time()
        if R.get('newbie'):
            first = self.seen.get((code, uid))
            if first is None:
                self.seen[(code, uid)] = first = now
            if now - first < R['newbie']:
                return 'order_new'
        w = hit_word(text, R.get('words'))
        if w:
            self.stat(code, 'hidden')
            self.log(code, 'hide', 0, uid, 1)
            if R.get('auto'):
                self.set_timeout(code, uid, int(R['auto']), 0, 'auto')
                self.log(code, 'auto', 0, uid, 0, int(R['auto']))
            return 'order_word'
        if R.get('links') == 'team' and LINK.search(str(text)):
            return 'order_link'
        if R.get('slow'):
            last = self.last.get((code, uid), 0)
            if now - last < R['slow']:
                return 'slow'
        self.last[(code, uid)] = now
        if len(self.last) > 20000:
            self.last.clear()
        return None

    def hook(self):
        """wrap the hall's own permission check (WM_HALL51.allowed(code, uid, what)), the same place the salon closes a chat"""
        if self.done.get('gate'):
            return                      # wrapped once; never wrap a second time
        s = self.salon()
        n = getattr(s, 'n', None) or {}
        hall = n.get('WM_HALL51') if hasattr(n, 'get') else None
        if hall is None or not callable(getattr(hall, 'allowed', None)):
            return
        old = hall.allowed
        if getattr(old, 'wko', False):
            self.done['gate'] = 'hall51.allowed'
            return
        me = self

        def allowed(code, uid, what, *a, **k):
            r = old(code, uid, what, *a, **k)
            if r is None and what == 'chat':
                try:
                    e = me.check(code, uid)
                    if e:
                        return e
                except Exception:
                    pass
            return r
        allowed.wko = True
        if getattr(old, 'wks', False):
            allowed.wks = True          # the salon's own wrapper is already inside; keep its mark so it does not wrap again
        hall.allowed = allowed
        self.done['gate'] = 'hall51.allowed'

    # ---------- middleware: the text being sent, and the order log for actions on other endpoints
    def middleware(self):
        me = self
        WATCH = {'/api/app/salon/x/role', '/api/app/salon/assistant', '/api/app/salon/kick', '/api/v51/hall'}

        @web.middleware
        async def order_mw(request, handler):
            p = request.path
            if request.method != 'POST' or (p != '/api/v70/hall' and p not in WATCH):
                return await handler(request)
            try:
                body = await request.json()
            except Exception:
                body = None
            if p == '/api/v70/hall':
                tok = CUR.set(str(body.get('text')) if isinstance(body, dict) and body.get('text') is not None else None)
                try:
                    return await handler(request)
                finally:
                    CUR.reset(tok)
            resp = await handler(request)
            try:
                if isinstance(body, dict) and getattr(resp, 'status', 500) == 200:
                    me.after(p, body, request, resp)
            except Exception:
                pass
            return resp
        return order_mw

    def after(self, p, b, request, resp):
        try:
            j = json.loads(resp.text) if getattr(resp, 'text', None) else {}
        except Exception:
            j = {}
        if isinstance(j, dict) and j.get('ok') is False:
            return
        u = request.get('u') if hasattr(request, 'get') else None
        actor = int((u or {}).get('id') or 0) if isinstance(u, dict) else 0
        code = str(b.get('code') or b.get('room') or '')
        target = int(b.get('uid') or 0)
        if not code:
            return
        kind = None
        if p.endswith('/x/role'):
            kind = {'admin': 'admin', 'unadmin': 'unadmin', 'remove': 'kick', 'block': 'ban'}.get(str(b.get('action')))
        elif p.endswith('/assistant'):
            kind = 'asst' if target else None
        elif p.endswith('/kick'):
            kind = 'kick'
        elif p == '/api/v51/hall':
            kind = {'ban': 'ban', 'unban': 'unban', 'unseat': 'unseat'}.get(str(b.get('action')))
        if kind and (target or kind == 'rules'):
            self.log(code, kind, actor, target)

    # ---------- the minute tick: newcomers, «until the salon empties»
    def present(self, code):
        s = self.salon()
        n = getattr(s, 'n', None) or {}
        c = (n.get('CIN') or {}).get('r:' + code) or {}
        v = (n.get('CV') or {}).get('r:' + code) or {}
        out = set()
        for x in c.get('seats') or []:
            try:
                if x:
                    out.add(int(x['id']))
            except Exception:
                pass
        for k in (v.get('m') or {}):
            try:
                out.add(int(k))
            except Exception:
                pass
        return out

    def tick(self):
        now = time.time()
        s = self.salon()
        n = getattr(s, 'n', None) or {}
        codes = set()
        for t in ('CIN', 'CV'):
            for k in list((n.get(t) or {}).keys()):
                if str(k).startswith('r:'):
                    codes.add(str(k)[2:])
        here = {}
        for c in list(codes)[:600]:
            here[c] = self.present(c)
            for u in here[c]:
                self.seen.setdefault((c, u), now)
        for key in list(self.seen):
            if key[1] not in here.get(key[0], set()):
                self.seen.pop(key, None)
        with self.db:
            self.db.execute('DELETE FROM so_to WHERE until<?', (int(now),))
            for code, uid in self.q("SELECT code, uid FROM so_to WHERE kind='end'"):
                if not here.get(code):
                    self.db.execute('DELETE FROM so_to WHERE code=? AND uid=?', (code, uid))

    async def loop(self):
        while True:
            try:
                await asyncio.sleep(20)
                self.hook()
                self.tick()
            except asyncio.CancelledError:
                return
            except Exception as e:
                print('wakhan salon order: tick failed (%s)' % type(e).__name__, flush=True)

    async def start(self, app):
        self.hook()
        if self.task is None:
            self.task = asyncio.ensure_future(self.loop())
        print('wakhan salon order: rules, timeouts, voice gains and log (gate %s)' % (self.done.get('gate') or 'not found'), flush=True)

    async def stop(self, app):
        if self.task:
            self.task.cancel()

    # ---------- the API
    async def body(self, req):
        try:
            b = await req.json()
            return b if isinstance(b, dict) else {}
        except Exception:
            return {}

    def visible(self, code, uid):
        s = self.salon()
        try:
            if s is not None:
                info = s.hall.info(code, uid)
                return bool(info) and s.visible(code, uid, info)
        except Exception:
            return False
        return bool(self.q('SELECT 1 FROM rooms WHERE code=?', code))

    def gains(self, code):
        return {str(a): int(b) for a, b in self.q('SELECT uid, gain FROM so_gain WHERE code=? AND gain!=100', code)}

    def view(self, code, uid):
        r0 = self.role(code, uid)
        manage = r0 in ('owner', 'admin')
        out = {'ok': True, 'manage': manage, 'role': r0, 'rules': self.rules(code), 'gains': self.gains(code)}
        if not manage:
            out['rules'] = {k: v for k, v in out['rules'].items() if k != 'words'}
            u = self.timeout_until(code, uid)
            out['timeouts'] = {str(uid): u} if u else {}
            return out
        now = int(time.time())
        out['timeouts'] = {str(a): b for a, b in self.q('SELECT uid, until FROM so_to WHERE code=? AND until>?', code, now)}
        st = self.q('SELECT hidden, muted FROM so_stat WHERE code=? AND day=?', code, today())
        out['stats'] = {'hidden': int(st[0][0]) if st else 0, 'muted': int(st[0][1]) if st else 0}
        out['log'] = [{'ts': ts, 'kind': k, 'actor': self.person(a, uid) if a else None, 'target': self.person(t, uid) if t else None, 'n': n, 'secs': s}
                      for ts, k, a, t, n, s in self.q('SELECT ts, kind, actor, target, n, secs FROM so_log WHERE code=? ORDER BY ts DESC LIMIT 40', code)]
        return out

    async def api_get(self, req, uid):
        if self.task is None:
            await self.start(None)
        code = str(req.query.get('code') or '').strip()[:40]
        if not code or not self.visible(code, uid):
            return {'ok': False, 'err': 'not_found'}
        return self.view(code, uid)

    async def api_set(self, req, uid):
        b = await self.body(req)
        code = str(b.get('code') or '').strip()[:40]
        if not code:
            return {'ok': False, 'err': 'code'}
        if self.role(code, uid) not in ('owner', 'admin'):
            return {'ok': False, 'err': 'forbidden'}
        r = clean_rules(self.rules(code), b)
        with self.db:
            self.db.execute('INSERT INTO so_rules(code, rules, ts) VALUES(?,?,?) ON CONFLICT(code) DO UPDATE SET rules=excluded.rules, ts=excluded.ts', (code, json.dumps(r, ensure_ascii=False), int(time.time())))
        self.cache.pop(code, None)
        self.log(code, 'rules', uid)
        v = self.view(code, uid)
        return {'ok': True, 'rules': v['rules'], 'log': v.get('log', [])}

    async def api_timeout(self, req, uid):
        b = await self.body(req)
        code = str(b.get('code') or '').strip()[:40]
        try:
            t, secs = int(b.get('uid') or 0), int(b.get('secs') or 0)
        except Exception:
            return {'ok': False, 'err': 'bad_input'}
        if not code or not t or secs not in (0, -1, 300, 600, 3600):
            return {'ok': False, 'err': 'bad_input'}
        me, him = self.role(code, uid), self.role(code, t)
        if me not in ('owner', 'admin') or t == int(uid) or him == 'owner' or (me == 'admin' and him == 'admin'):
            return {'ok': False, 'err': 'forbidden'}
        until = self.set_timeout(code, t, secs, uid, 'hand')
        self.log(code, 'timeout' if secs else 'untimeout', uid, t, 0, secs)
        return {'ok': True, 'uid': t, 'until': until}

    async def api_gain(self, req, uid):
        b = await self.body(req)
        code = str(b.get('code') or '').strip()[:40]
        try:
            t, g = int(b.get('uid') or 0), int(b.get('gain') or 0)
        except Exception:
            return {'ok': False, 'err': 'bad_input'}
        if not code or not t or g < 50 or g > 150:
            return {'ok': False, 'err': 'bad_input'}
        me, him = self.role(code, uid), self.role(code, t)
        if me not in ('owner', 'admin') or him == 'owner' or (me == 'admin' and him == 'admin' and t != int(uid)):
            return {'ok': False, 'err': 'forbidden'}
        with self.db:
            if g == 100:
                self.db.execute('DELETE FROM so_gain WHERE code=? AND uid=?', (code, t))
            else:
                self.db.execute('INSERT OR REPLACE INTO so_gain(code, uid, gain, actor, ts) VALUES(?,?,?,?,?)', (code, t, g, int(uid), int(time.time())))
        self.log(code, 'gain', uid, t, g)
        return {'ok': True, 'uid': t, 'gain': g}

    def routes(self, app, h):
        app.router.add_get('/api/app/salon/order', h(self.api_get))
        app.router.add_post('/api/app/salon/order', h(self.api_set))
        app.router.add_post('/api/app/salon/order/timeout', h(self.api_timeout))
        app.router.add_post('/api/app/salon/order/gain', h(self.api_gain))
        try:
            app.middlewares.append(self.middleware())
            self.done['mw'] = 1
        except Exception:
            pass
        self.hook()
        try:
            app.on_startup.append(self.start)
            app.on_cleanup.append(self.stop)
        except Exception:
            try:
                asyncio.get_running_loop()
                self.task = asyncio.ensure_future(self.loop())
            except Exception:
                pass
