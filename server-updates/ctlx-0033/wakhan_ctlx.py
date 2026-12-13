"""WAKHAN CONTROL part 2 + 3 (2026-12-13; v2 ctlx-0026: the private chat route /api/app/chat/{part} is found too;
v3 ctlx-0027: part 3 «گزارش‌ها» — grouped report queue, claim, review with the room chat of that moment, decisions, outcomes;
v4 ctlx-0028: part 5 «اهدای سکه» — GET/POST /api/ctlx/coins, POST /api/ctlx/coins/decide: a team grant above 10,000 waits for
the owner or someone ranked above; small grants and the owner's grants go straight to the control object's own api_coins;
v5 ctlx-0029: part 8 «آمار» — GET /api/ctlx/stats?range=1|7|30|90: daily active, new members, salons opened, gifts sent, each vs the
period before, the daily line this period vs the one before, retention d1/d7/d30, stickiness (DAU/MAU), top salons by listening minutes;
v6 ctlx-0030: part 10 «تنظیمات» — GET/POST /api/ctlx/settings (second-approver threshold, longest team mute, report notify default;
owner + second PIN to change), POST /api/ctlx/team/signout (owner + PIN: every team member signed out on every device);
v7 ctlx-0031: part 11 «کلیدهای اضطراری» — GET/POST /api/ctlx/kill, public GET /api/app/status: gifts, room creation, sign-up, private
messages, coin purchase, film/music start, maintenance and shield mode (young accounts muted, links blocked, slow room chat,
sign-up closed). The team is never switched off. A timed switch comes back on by itself.;
v8 ctlx-0032: part 12 «سالون‌های زنده» — GET /api/ctlx/live, GET /api/ctlx/live/room, POST /api/ctlx/live/act (silence, remove,
team notice, slow chat, unseen listening) and POST /api/ctlx/live/close (second PIN). Salon rules live in wctlx_rooms / wctlx_room_people
and are applied through the hall's own allowed() check (enter / mic / chat) and the room-chat send; wakhan_salon.py is NOT changed;
v9 ctlx-0033: part 13 «فیلتر کلمات» — GET/POST /api/ctlx/filter, POST /api/ctlx/filter/test: blocked and allowed words (star = every
ending), 4 levels, mask / hold / do not send, other spellings (spaced letters, Latin look-alikes, digits, repeated letters), whole
word only; applied to room chat and private messages (the team is not filtered); held room messages can be sent or dropped; the
report review shows the room chat with bad words masked.): strikes, mute, team notes, list counts and account extras.
wakhan_control.py, native_chat.py and wakhan_community_v70.py are NOT changed.

  GET  /api/ctlx/counts                 users.read      → {ok, all, online, limited, blocked, reported, staff}
  GET  /api/ctlx/user?uid=              users.read      → {ok, strikes:{n, items}, muted_until, notes:[…], gifts:{sent, recv}, online}
  POST /api/ctlx/strike {uid, reason}   users.moderate  → strike ladder (60 days): 1 warning · 2 → limited 3 days · 3 → blocked
  POST /api/ctlx/mute {uid, hours, reason}  users.moderate → hours 1..720 mutes text chat (rooms + private), 0 lifts it
  POST /api/ctlx/note {uid, text}       users.read      → a note only the team sees
  GET  /api/ctlx/reports?tab=open|team|done   reports.read → {ok, stats:{open, done_today, avg_sec}, counts:{open, team}, items}
        one item per person + kind + room: {key, ids, target, reason, hall, where, n, ts, reporters, notes, claimed, status, handled}
  GET  /api/ctlx/report?ids=1,2         reports.read    → the item + person + strikes + room chat around the report (claims it 30 min)
  POST /api/ctlx/report {ids, decision, hours, reason, notify}  users.moderate
        decision ok | del | warn | mute | block   (del/warn remove the person's own room messages of those minutes)
  POST /api/ctlx/report/claim {ids, release}  users.moderate
  GET/POST /api/app/me/report_outcomes  (any signed-in person) → «your report was reviewed» notes for reporters
How it is kept: the control object is found through its own /api/ctl/me route; every route here runs through that
object's own handler (sign-in, team role, permission, slow-down, second PIN when the owner asked for it) and uses its
target / guard / reason / audit. Its person() gets two read-only fields: online and last_ts (from wka_sessions).
Mute: the two text-chat routes (POST /api/app/chat/send, POST /api/v70/hall with text) answer 403 «muted» while it lasts.
"""
import json, re, time

STRIKE_SEC = 60 * 86400
LIMIT_ON_2 = 3          # days
ONLINE_SEC = 300
CHAT_ROUTES = (('POST', '/api/app/chat/send'), ('POST', '/api/v70/hall'))
CLAIM_SEC = 30 * 60
SECOND_OVER = 10000      # a team grant above this waits for a second person (the owner or someone ranked above)
CTX_BEFORE, CTX_AFTER = 600, 90
REASONS = {'nudity': 'porn', 'sexual': 'porn', 'insult': 'abuse', 'harassment': 'abuse', 'hate': 'abuse', 'fraud': 'scam', 'ads': 'spam'}


class CtlXError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def clean(v, n):
    return ' '.join(str(v or '').split())[:n]


class CtlX:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.ctl, self.app, self.mutes, self.guarded, self.hooked = None, None, {}, [], False
        self.sw, self.sw_hooked, self._created, self._last = {}, [], {}, {}
        self.ghosts, self.live_since, self._rooms_c, self._roomlast, self.rooms_hooked = {}, {}, {}, {}, False
        self._fw, self.filter_hooked = None, False

    def init(self):
        with self.db:
            self.db.executescript('''
            CREATE TABLE IF NOT EXISTS wctlx_strikes(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, actor INTEGER NOT NULL, reason TEXT NOT NULL, ts INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS wctlx_strikes_uid ON wctlx_strikes(uid, ts);
            CREATE TABLE IF NOT EXISTS wctlx_mutes(uid INTEGER PRIMARY KEY, actor INTEGER NOT NULL, reason TEXT NOT NULL, until INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_notes(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, actor INTEGER NOT NULL, text TEXT NOT NULL, ts INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS wctlx_notes_uid ON wctlx_notes(uid, id);
            CREATE TABLE IF NOT EXISTS wctlx_claims(report_id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_decisions(report_id INTEGER PRIMARY KEY, decision TEXT NOT NULL, hours INTEGER NOT NULL DEFAULT 0, actor INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_switches(key TEXT PRIMARY KEY, off INTEGER NOT NULL, until INTEGER NOT NULL, msg TEXT NOT NULL, reason TEXT NOT NULL, actor INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_coin_pending(id INTEGER PRIMARY KEY AUTOINCREMENT, actor INTEGER NOT NULL, target INTEGER NOT NULL, coins INTEGER NOT NULL, reason TEXT NOT NULL, key TEXT NOT NULL UNIQUE, ts INTEGER NOT NULL, state TEXT NOT NULL, by INTEGER, done_ts INTEGER);
            CREATE TABLE IF NOT EXISTS wctlx_outcomes(id INTEGER PRIMARY KEY AUTOINCREMENT, reporter INTEGER NOT NULL, report_id INTEGER NOT NULL, kind TEXT NOT NULL, ts INTEGER NOT NULL, seen INTEGER NOT NULL DEFAULT 0, UNIQUE(reporter, report_id));
            CREATE TABLE IF NOT EXISTS wctlx_rooms(code TEXT PRIMARY KEY, closed_until INTEGER NOT NULL DEFAULT 0, close_reason TEXT NOT NULL DEFAULT '', slow INTEGER NOT NULL DEFAULT 0, notice TEXT NOT NULL DEFAULT '', notice_ts INTEGER NOT NULL DEFAULT 0, actor INTEGER NOT NULL, ts INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS wctlx_room_people(code TEXT NOT NULL, uid INTEGER NOT NULL, kind TEXT NOT NULL, until INTEGER NOT NULL, reason TEXT NOT NULL, actor INTEGER NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(code, uid, kind));
            CREATE TABLE IF NOT EXISTS wctlx_words(word TEXT NOT NULL, kind TEXT NOT NULL, cat TEXT NOT NULL DEFAULT '', actor INTEGER NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(word, kind));
            CREATE TABLE IF NOT EXISTS wctlx_filter_log(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, place TEXT NOT NULL, room TEXT NOT NULL DEFAULT '', words TEXT NOT NULL, action TEXT NOT NULL, ts INTEGER NOT NULL, mistake INTEGER NOT NULL DEFAULT 0);
            CREATE INDEX IF NOT EXISTS wctlx_filter_log_ts ON wctlx_filter_log(ts);
            CREATE TABLE IF NOT EXISTS wctlx_held(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, room TEXT NOT NULL, text TEXT NOT NULL, ts INTEGER NOT NULL, state TEXT NOT NULL);
            ''')
        now = int(time.time())
        self.mutes = {int(u): int(t) for u, t in self.db.execute('SELECT uid, until FROM wctlx_mutes WHERE until>?', (now,))}
        self.sw_load()

    # ------------------------------------------------------------ helpers
    def has(self, t):
        return bool(self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())

    def one(self, sql, a=()):
        try:
            r = self.db.execute(sql, a).fetchone()
            return int(r[0] or 0) if r else 0
        except Exception:
            return 0

    def muted(self, uid):
        try:
            t = self.mutes.get(int(uid), 0)
        except Exception:
            return 0
        sh = self.shield() if self.sw else None
        if sh and not t:
            try:
                c = self.young(int(uid))
                if c and c > time.time() - self.SHIELD_AGE and not (self.ctl and self.ctl.role(int(uid))):
                    return int(sh['until'] or time.time() + 3600)
            except Exception:
                pass
        if t and t <= time.time():
            self.mutes.pop(int(uid), None)
            return 0
        return t

    def seen(self, uid):
        return self.one('SELECT max(seen) FROM wka_sessions WHERE uid=?', (int(uid),)) if self.has('wka_sessions') else 0

    def strikes(self, uid):
        return self.db.execute('SELECT id, actor, reason, ts FROM wctlx_strikes WHERE uid=? AND ts>? ORDER BY id DESC',
                               (int(uid), int(time.time()) - STRIKE_SEC)).fetchall()

    # ------------------------------------------------------------ find the control object and hook it
    @staticmethod
    def _ctl_from(fn, depth=0):
        if fn is None or depth > 4:
            return None
        s = getattr(fn, '__self__', None)
        if s is not None and all(callable(getattr(s, k, None)) for k in ('guard', 'person', 'handler', 'audit', 'target')):
            return s
        for cell in (getattr(fn, '__closure__', None) or ()):
            try:
                v = cell.cell_contents
            except ValueError:
                continue
            if all(callable(getattr(v, k, None)) for k in ('guard', 'person', 'handler', 'audit', 'target')):
                return v
            if callable(v):
                got = CtlX._ctl_from(v, depth + 1)
                if got is not None:
                    return got
        w = getattr(fn, '__wrapped__', None)
        return CtlX._ctl_from(w, depth + 1) if w is not None else None

    def routes_by(self, app):
        out = {}
        try:
            for r in app.router.routes():
                info = r.resource.get_info() if r.resource is not None else {}
                p = info.get('path')
                if p:
                    out[(r.method, p)] = r
            for method, path in CHAT_ROUTES:            # a route written with a {part} (like /api/app/chat/{part}) also counts
                if (method, path) in out:
                    continue
                for r in app.router.routes():
                    info = r.resource.get_info() if r.resource is not None else {}
                    pat = info.get('pattern')
                    if r.method == method and pat is not None and pat.fullmatch(path):
                        out[(method, path)] = r
                        break
        except Exception:
            pass
        return out

    def hook(self, app):
        if self.hooked:
            return True
        rs = self.routes_by(app)
        me_r = rs.get(('GET', '/api/ctl/me'))
        if me_r is None:
            return False
        ctl = self._ctl_from(me_r.handler)
        if ctl is None:
            return False
        self.ctl, x = ctl, self
        self.db = getattr(ctl, 'db', None) or self.db           # one connection: our rows and its audit in one transaction
        if not getattr(ctl.person, '_wk_ctlx', False):
            old_person = ctl.person

            def person(uid, viewer=None):
                out = old_person(uid, viewer)
                try:
                    s = x.seen(uid)
                    out['last_ts'] = s or None
                    out['online'] = bool(s and s > time.time() - ONLINE_SEC)
                    b, l = out.get('blocked'), out.get('limited')
                    out['until'] = int((b.get('until') if b else (l or {}).get('until')) or 0)   # blocked: 0 = for good
                    out['muted_until'] = x.muted(uid) or 0
                except Exception:
                    pass
                return out
            person._wk_ctlx = True
            ctl.person = person
        auth = ctl.n['auth']
        for key in CHAT_ROUTES:
            r = rs.get(key)
            if r is None or getattr(r.handler, '_wk_ctlx', False):
                continue
            old = r.handler
            path = key[1]

            def make(old, path):
                async def inner(req):
                    try:
                        uid = int(req['u']['id'])
                    except Exception:
                        uid = 0
                    t = x.muted(uid) if uid else 0
                    if t and req.path.rstrip('/') == path:
                        text = True
                        if path == '/api/v70/hall':
                            try:
                                b = await req.json()
                                text = isinstance(b, dict) and bool(str(b.get('text') or '').strip())
                            except Exception:
                                text = False
                        if text:
                            return ctl.app.J({'ok': False, 'err': 'muted', 'until': t}, 403)
                    return await old(req)
                g = auth(inner)
                g._wk_ctlx = True
                return g
            try:
                r._handler = make(old, path)
                self.guarded.append(path)
            except Exception as e:
                print('wakhan ctlx: chat guard not set on %s (%s)' % (path, e), flush=True)
        self.hook_switches(ctl, rs, auth)
        com = ctl.n.get('WM_COMMUNITY70')
        fn = getattr(com, 'send_dm', None) if com is not None else None
        if fn and not getattr(fn, '_wk_ctlx', False):
            import sys
            Err = getattr(sys.modules.get(type(com).__module__), 'CommunityError', CtlXError)

            def send_dm(uid, body, *a, **k):
                if x.muted(uid):
                    raise Err('muted', 403)
                return fn(uid, body, *a, **k)
            send_dm._wk_ctlx = True
            for attr in ('wctl', 'wme'):
                if getattr(fn, attr, False):
                    setattr(send_dm, attr, getattr(fn, attr))
            com.send_dm = send_dm
        try:
            self.hook_rooms(ctl)
        except Exception as e:
            print('wakhan ctlx: salon tools not set (%s)' % e, flush=True)
        try:
            self.hook_filter(ctl)
        except Exception as e:
            print('wakhan ctlx: word filter not set (%s)' % e, flush=True)
        self.hooked = True
        print('wakhan ctlx v9: control hooked · switches %d · salons %s · filter %s · settings ·' % (len(self.sw_hooked), 'yes' if self.rooms_hooked else 'no', 'yes' if self.filter_hooked else 'no') + ' stats · coins · reports · strikes, mute, notes · chat guard on %s' % (' + '.join(self.guarded) or 'none'), flush=True)
        return True

    # ------------------------------------------------------------ the API (runs inside the control object's own handler)
    async def api_counts(self, req, uid, b):
        now = int(time.time())
        out = {'ok': True}
        out['all'] = self.one('SELECT count(*) FROM wka_accounts') if self.has('wka_accounts') else self.one('SELECT count(*) FROM users')
        out['online'] = self.one('SELECT count(DISTINCT uid) FROM wka_sessions WHERE seen>?', (now - ONLINE_SEC,)) if self.has('wka_sessions') else None
        out['limited'] = self.one('SELECT count(*) FROM wctl_limits WHERE until>?', (now,))
        out['blocked'] = self.one('SELECT count(*) FROM wctl_blocks WHERE until=0 OR until>?', (now,))
        out['staff'] = self.one('SELECT count(*) FROM wctl_roles WHERE until=0 OR until>?', (now,))
        if self.has('wka_reports'):
            out['reported'] = self.one('SELECT count(DISTINCT target) FROM wka_reports WHERE done=0 AND target>0')
        elif self.has('soc_reports'):
            out['reported'] = self.one("SELECT count(DISTINCT target) FROM soc_reports WHERE status='open'")
        else:
            out['reported'] = 0
        out['muted'] = sum(1 for u in list(self.mutes) if self.muted(u))
        return out

    def _who(self, uid):
        try:
            s = self.ctl.short(uid)
            return s.get('name') or s.get('username') or '', s.get('avatar')
        except Exception:
            return '', None

    async def api_user(self, req, uid, b):
        t = self.ctl.target(req.query.get('uid'))
        st = self.strikes(t)
        notes = []
        for nid, actor, text, ts in self.db.execute('SELECT id, actor, text, ts FROM wctlx_notes WHERE uid=? ORDER BY id DESC LIMIT 20', (t,)):
            n, a = self._who(actor)
            notes.append({'id': nid, 'by': actor, 'by_name': n, 'by_avatar': a, 'text': text, 'ts': ts})
        sent = self.one('SELECT count(*) FROM wme_gifts WHERE sender=?', (t,)) if self.has('wme_gifts') else 0
        recv = self.one('SELECT count(*) FROM wme_gifts WHERE recipient=?', (t,)) if self.has('wme_gifts') else 0
        if self.has('wm70_cinema_gifts'):
            sent += self.one('SELECT count(*) FROM wm70_cinema_gifts WHERE sender=?', (t,))
            recv += self.one('SELECT count(*) FROM wm70_cinema_gifts WHERE recipient=?', (t,))
        s = self.seen(t)
        return {'ok': True, 'uid': t, 'strikes': {'n': len(st), 'max': 3, 'items': [{'id': i, 'by': a, 'reason': r, 'ts': ts} for i, a, r, ts in st[:10]]},
                'muted_until': self.muted(t) or 0, 'notes': notes, 'gifts': {'sent': sent, 'recv': recv},
                'online': bool(s and s > time.time() - ONLINE_SEC), 'last_ts': s or None}

    async def api_strike(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        self.ctl.guard(uid, t)
        reason = self.ctl.reason(b)
        with self.db:
            n, applied = self._strike(uid, t, reason)
        return {'ok': True, 'n': n, 'applied': applied, 'user': self.ctl.person(t, uid)}

    def _block(self, uid, t, reason, auto=None):
        now = int(time.time())
        self.db.execute('INSERT OR REPLACE INTO wctl_blocks(uid, actor, reason, ts, until) VALUES(?,?,?,?,?)', (t, uid, reason, now, 0))
        if self.has('wka_accounts'):
            self.db.execute('UPDATE wka_accounts SET blocked=1 WHERE uid=?', (t,))
        try:
            self.db.execute('DELETE FROM wka_sessions WHERE uid=?', (t,))
        except Exception:
            pass
        if auto:
            self.ctl.audit(uid, 'block', t, reason=reason, days=0, auto=auto)
        else:
            self.ctl.audit(uid, 'block', t, reason=reason, days=0)

    def _strike(self, uid, t, reason):
        """inside a transaction: one strike, then the ladder"""
        now = int(time.time())
        applied = None
        if True:
            self.db.execute('INSERT INTO wctlx_strikes(uid, actor, reason, ts) VALUES(?,?,?,?)', (t, uid, reason, now))
            n = len(self.strikes(t))
            self.ctl.audit(uid, 'strike', t, reason=reason, n=n)
            if n == 2:
                cur = self.db.execute('SELECT until FROM wctl_limits WHERE uid=?', (t,)).fetchone()
                until = max(now + LIMIT_ON_2 * 86400, cur[0] if cur else 0)
                self.db.execute('INSERT OR REPLACE INTO wctl_limits(uid, actor, reason, until, ts) VALUES(?,?,?,?,?)', (t, uid, reason, until, now))
                self.ctl.audit(uid, 'limit', t, reason=reason, days=LIMIT_ON_2, auto='strike')
                applied = 'limit'
            elif n >= 3:
                self.db.execute('INSERT OR REPLACE INTO wctl_blocks(uid, actor, reason, ts, until) VALUES(?,?,?,?,?)', (t, uid, reason, now, 0))
                if self.has('wka_accounts'):
                    self.db.execute('UPDATE wka_accounts SET blocked=1 WHERE uid=?', (t,))
                try:
                    self.db.execute('DELETE FROM wka_sessions WHERE uid=?', (t,))
                except Exception:
                    pass
                self.ctl.audit(uid, 'block', t, reason=reason, days=0, auto='strike')
                applied = 'block'
        return n, applied

    async def api_mute(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        self.ctl.guard(uid, t)
        hours = int(b.get('hours') or 0)
        now = int(time.time())
        if hours < 0 or hours > 720 or (uid != self.ctl.owner() and hours > self.xset('mute_max_h')):
            raise CtlXError('bad_amount')
        with self.db:
            if hours:
                reason = self.ctl.reason(b)
                until = self._mute(uid, t, hours, reason)
            else:
                reason = self.ctl.reason(b, need=False)
                self.db.execute('DELETE FROM wctlx_mutes WHERE uid=?', (t,))
                self.ctl.audit(uid, 'unmute', t, reason=reason)
        if hours:
            self.mutes[t] = until
        else:
            self.mutes.pop(t, None)
        return {'ok': True, 'muted_until': self.muted(t) or 0}

    def _mute(self, uid, t, hours, reason):
        now = int(time.time())
        until = now + int(hours) * 3600
        self.db.execute('INSERT OR REPLACE INTO wctlx_mutes(uid, actor, reason, until, ts) VALUES(?,?,?,?,?)', (t, uid, reason, until, now))
        self.ctl.audit(uid, 'mute', t, reason=reason, hours=int(hours))
        self.mutes[t] = until
        return until

    async def api_note(self, req, uid, b):
        t = self.ctl.target(b.get('uid'))
        text = clean(b.get('text'), 300)
        if len(text) < 2:
            raise CtlXError('reason_needed')
        with self.db:
            self.db.execute('INSERT INTO wctlx_notes(uid, actor, text, ts) VALUES(?,?,?,?)', (t, uid, text, int(time.time())))
            self.ctl.audit(uid, 'note_add', t)
        return {'ok': True}

    # ------------------------------------------------------------ part 3: reports (the server's own wka_reports)
    def native(self):
        if not self.has('wka_reports'):
            raise CtlXError('not_ready', 503)

    @staticmethod
    def cat(r):
        r = str(r or 'other').lower()
        r = REASONS.get(r, r)
        return r if r in ('abuse', 'porn', 'spam', 'scam', 'fake', 'voice', 'other') else 'other'

    def room_name(self, code):
        try:
            s = getattr(getattr(self.shop, 'salcard', None), 'salon', None)
            info = s.hall.info(code, 0) if s is not None else None
            return str((info or {}).get('name') or '')[:60]
        except Exception:
            return ''

    def _short(self, uid):
        try:
            return self.ctl.short(uid)
        except Exception:
            return {'uid': int(uid), 'name': '', 'avatar': None, 'username': None}

    def _claims(self):
        now = int(time.time())
        return {int(r): (int(u), int(ts)) for r, u, ts in self.db.execute('SELECT report_id, uid, ts FROM wctlx_claims WHERE ts>?', (now - CLAIM_SEC,))}

    def _group(self, rows, claims, viewer):
        groups, order = {}, []
        for i, rep, tgt, hall, rs, note, ts in rows:
            k = '%d|%s|%s' % (tgt, self.cat(rs), hall or '')
            g = groups.get(k)
            if g is None:
                g = groups[k] = {'key': k, 'ids': [], 'target': self._short(tgt), 'reason': self.cat(rs), 'hall': hall or '', 'n': 0, 'ts': ts,
                                 'reporters': [], 'notes': [], 'claimed': None, 'status': 'open', '_rep': set()}
                if hall:
                    g['where'] = {'kind': 'room', 'code': hall, 'name': self.room_name(hall)}
                else:
                    g['where'] = {'kind': 'profile'}
                order.append(k)
            g['ids'].append(i)
            g['ts'] = min(g['ts'], ts)
            if rep not in g['_rep']:
                g['_rep'].add(rep)
                g['n'] += 1
                if len(g['reporters']) < 3:
                    g['reporters'].append(self._short(rep))
            if note and len(g['notes']) < 2:
                g['notes'].append({'text': clean(note, 200), 'by_name': self._short(rep).get('name') or '', 'ts': ts})
            c = claims.get(i)
            if c and c[0] != viewer and g['claimed'] is None:
                s = self._short(c[0])
                g['claimed'] = {'uid': c[0], 'name': s.get('name') or s.get('username') or '', 'avatar': s.get('avatar')}
        out = []
        for k in order:
            g = groups[k]
            g.pop('_rep', None)
            out.append(g)
        out.sort(key=lambda g: g['ts'])
        return out

    async def api_reports(self, req, uid, b):
        self.native()
        tab = str(req.query.get('tab') or 'open')
        now = int(time.time())
        lt = time.localtime(now)
        midnight = int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1)))
        claims = self._claims()
        rows = self.db.execute('SELECT id, reporter, target, hall, reason, note, ts FROM wka_reports WHERE done=0 AND target>0 ORDER BY id LIMIT 500').fetchall()
        open_g = self._group(rows, claims, uid)
        team = [g for g in open_g if g['claimed']]
        if tab == 'done':
            rows = self.db.execute('SELECT id, reporter, target, hall, reason, note, ts FROM wka_reports WHERE done=1 AND target>0 ORDER BY id DESC LIMIT 120').fetchall()
            items = self._group(rows, {}, uid)
            for g in items:
                d = self.db.execute('SELECT decision, hours, actor, ts FROM wctlx_decisions WHERE report_id=?', (g['ids'][0],)).fetchone()
                rv = self.db.execute('SELECT reviewer, ts FROM wka_report_reviews WHERE report_id=?', (g['ids'][0],)).fetchone() if self.has('wka_report_reviews') else None
                who = (d and d[2]) or (rv and rv[0])
                g['status'] = 'rejected' if d and d[0] == 'ok' else 'done'
                g['handled'] = {'decision': d[0] if d else None, 'hours': d[1] if d else 0, 'by_name': (self._short(who).get('name') or '') if who else '', 'ts': (d and d[3]) or (rv and rv[1]) or None}
            items.sort(key=lambda g: -(g['handled']['ts'] or g['ts']))
        else:
            items = team if tab == 'team' else open_g
        st = {'open': len(open_g)}
        if self.has('wka_report_reviews'):
            st['done_today'] = self.one('SELECT count(*) FROM wka_report_reviews WHERE ts>=?', (midnight,))
            st['avg_sec'] = self.one('SELECT CAST(avg(v.ts - r.ts) AS INTEGER) FROM wka_report_reviews v JOIN wka_reports r ON r.id=v.report_id WHERE v.ts>? AND v.ts>=r.ts', (now - 7 * 86400,))
        return {'ok': True, 'tab': tab, 'stats': st, 'counts': {'open': len(open_g), 'team': len(team)}, 'items': items}

    def _ids(self, v):
        try:
            ids = sorted({int(x) for x in (v if isinstance(v, list) else str(v or '').split(',')) if str(x).strip()})
        except Exception:
            raise CtlXError('bad_input')
        if not ids or len(ids) > 200:
            raise CtlXError('bad_input')
        rows = self.db.execute('SELECT id, reporter, target, hall, reason, note, ts, done FROM wka_reports WHERE id IN (%s)' % ','.join('?' * len(ids)), ids).fetchall()
        if len(rows) != len(ids) or len({(r[2], r[3] or '') for r in rows}) != 1 or rows[0][2] <= 0:
            raise CtlXError('bad_input')
        return ids, rows

    def _context(self, t, hall, ts):
        if not hall or not self.has('wm70_room_messages'):
            return None
        rows = self.db.execute("SELECT id, sender, text, ts FROM wm70_room_messages WHERE room=? AND ts BETWEEN ? AND ? AND kind='text' ORDER BY id DESC LIMIT 14",
                               (hall, int(ts) - CTX_BEFORE, int(ts) + CTX_AFTER)).fetchall()[::-1]
        names = {}
        msgs = []
        for mid, snd, text, mts in rows:
            if snd not in names:
                names[snd] = self._short(snd)
            p = names[snd]
            msgs.append({'id': mid, 'uid': snd, 'name': p.get('name') or p.get('username') or '', 'avatar': p.get('avatar'),
                         'text': clean(text, 300), 'ts': mts, 'hot': snd == t})
            try:
                hits = self.f_scan(msgs[-1]['text'])
                if hits:
                    msgs[-1]['shown'] = self.f_mask(msgs[-1]['text'], hits)
            except Exception:
                pass
        return {'code': hall, 'msgs': msgs, 'from': msgs[0]['ts'] if msgs else None, 'to': msgs[-1]['ts'] if msgs else None}

    async def api_report(self, req, uid, b):
        self.native()
        ids, rows = self._ids(req.query.get('ids'))
        t, hall = rows[0][2], rows[0][3] or ''
        now = int(time.time())
        if 'users.moderate' in self.ctl.perms(uid) and all(r[7] == 0 for r in rows):
            claims = self._claims()
            if not any(claims.get(i) and claims[i][0] != uid for i in ids):
                with self.db:
                    for i in ids:
                        self.db.execute('INSERT OR REPLACE INTO wctlx_claims(report_id, uid, ts) VALUES(?,?,?)', (i, uid, now))
        g = self._group([r[:7] for r in rows], {}, uid)[0]
        ctx = self._context(t, hall, g['ts'] if len(ids) == 1 else max(r[6] for r in rows))
        return {'ok': True, 'item': g, 'user': self.ctl.person(t, uid), 'strikes': {'n': len(self.strikes(t))}, 'muted_until': self.muted(t) or 0,
                'reporters': g['reporters'], 'notes': g['notes'], 'where': g.get('where'), 'context': ctx, 'can_kick': False,
                'can_delete': bool(ctx and any(m['hot'] for m in ctx['msgs']))}

    async def api_claim(self, req, uid, b):
        self.native()
        ids, rows = self._ids(b.get('ids'))
        with self.db:
            for i in ids:
                if b.get('release'):
                    self.db.execute('DELETE FROM wctlx_claims WHERE report_id=? AND uid=?', (i, uid))
                else:
                    self.db.execute('INSERT OR REPLACE INTO wctlx_claims(report_id, uid, ts) VALUES(?,?,?)', (i, uid, int(time.time())))
        return {'ok': True}

    def _delete_msgs(self, uid, t, hall, ts):
        """the reported person's own text messages in that room, in the minutes around the report"""
        if not hall or not self.has('wm70_room_messages'):
            return 0
        cur = self.db.execute("DELETE FROM wm70_room_messages WHERE room=? AND sender=? AND kind='text' AND ts BETWEEN ? AND ?",
                              (hall, t, int(ts) - CTX_BEFORE, int(ts) + CTX_AFTER))
        n = cur.rowcount or 0
        if n:
            self.ctl.audit(uid, 'msg_delete', t, room=hall, n=n)
        return n

    async def api_decide(self, req, uid, b):
        self.native()
        ids, rows = self._ids(b.get('ids'))
        if any(r[7] for r in rows):
            raise CtlXError('already', 409)
        t, hall = rows[0][2], rows[0][3] or ''
        dec = str(b.get('decision') or '')
        if dec not in ('ok', 'del', 'warn', 'mute', 'block'):
            raise CtlXError('bad_input')
        claims = self._claims()
        if any(claims.get(i) and claims[i][0] != uid for i in ids):
            raise CtlXError('claimed', 409)
        reason = self.ctl.reason(b, need=dec != 'ok')
        hours = int(b.get('hours') or 0)
        if dec == 'mute' and (not 1 <= hours <= 720 or (uid != self.ctl.owner() and hours > self.xset('mute_max_h'))):
            raise CtlXError('bad_amount')
        if dec != 'ok':
            self.ctl.guard(uid, t)
        if dec == 'block' and 'users.moderate' not in self.ctl.pin_for() and callable(getattr(self.ctl, 'has_pin', None)) and self.ctl.has_pin():
            self.ctl.check_pin(uid, str(b.get('pin') or ''))         # blocking always asks for the second PIN once it is set
        now = int(time.time())
        rts = max(r[6] for r in rows)
        out = {'ok': True, 'decision': dec}
        with self.db:
            if dec in ('del', 'warn'):
                out['deleted'] = self._delete_msgs(uid, t, hall, rts)
            if dec == 'warn':
                out['n'], out['applied'] = self._strike(uid, t, reason)
            elif dec == 'mute':
                self._mute(uid, t, hours, reason)
            elif dec == 'block':
                self._block(uid, t, reason)
            for i in ids:
                cur = self.db.execute('UPDATE wka_reports SET done=1 WHERE id=? AND done=0', (i,))
                if cur.rowcount != 1:
                    raise CtlXError('already', 409)
                if self.has('wka_report_reviews'):
                    self.db.execute('INSERT OR IGNORE INTO wka_report_reviews(report_id, reviewer, ts) VALUES(?,?,?)', (i, uid, now))
                self.db.execute('INSERT OR REPLACE INTO wctlx_decisions(report_id, decision, hours, actor, ts) VALUES(?,?,?,?,?)', (i, dec, hours if dec == 'mute' else 0, uid, now))
                self.db.execute('DELETE FROM wctlx_claims WHERE report_id=?', (i,))
            self.ctl.audit(uid, 'report_rejected' if dec == 'ok' else 'report_done', t, reports=ids, decision=dec, reason=reason)
            if b.get('notify', True):
                for r in rows:
                    self.db.execute('INSERT OR IGNORE INTO wctlx_outcomes(reporter, report_id, kind, ts) VALUES(?,?,?,?)', (r[1], r[0], 'reviewed' if dec == 'ok' else 'action', now))
        return out

    async def api_outcomes(self, req, uid, b=None):
        if req.method == 'POST':
            try:
                body = await req.json()
            except Exception:
                body = {}
            ids = [int(x) for x in (body.get('ids') or []) if str(x).isdigit()][:50] if isinstance(body, dict) else []
            if ids:
                with self.db:
                    self.db.execute('UPDATE wctlx_outcomes SET seen=1 WHERE reporter=? AND id IN (%s)' % ','.join('?' * len(ids)), [int(uid)] + ids)
            return {'ok': True}
        rows = self.db.execute('SELECT id, kind, ts FROM wctlx_outcomes WHERE reporter=? AND seen=0 ORDER BY id DESC LIMIT 10', (int(uid),)).fetchall()
        return {'ok': True, 'items': [{'id': i, 'kind': k, 'ts': ts} for i, k, ts in rows]}

    # ------------------------------------------------------------ part 5: coins with a second person for big team grants
    def _rank(self, uid):
        return {'helper': 1, 'admin': 2, 'senior_admin': 3, 'owner': 9}.get(self.ctl.role(uid) or '', 0)

    def _given(self, uid, since):
        total = 0
        for (d,) in self.db.execute("SELECT detail FROM wctl_audit WHERE actor=? AND action='coins' AND ts>=?", (int(uid), since)):
            try:
                total += int(json.loads(d).get('amount', 0))
            except Exception:
                pass
        return total

    def _caps(self):
        caps = {'coins_day': 5000, 'big_coins': 10000}
        try:
            caps.update(self.ctl.setting('caps', {}) or {})
        except Exception:
            pass
        return caps

    async def api_coins_info(self, req, uid, b):
        now = int(time.time())
        own = uid == self.ctl.owner()
        caps = self._caps()
        mine = self._rank(uid)
        pend = []
        for pid, actor, t, coins, reason, ts in self.db.execute("SELECT id, actor, target, coins, reason, ts FROM wctlx_coin_pending WHERE state='open' ORDER BY id"):
            if actor != uid and (own or mine > self._rank(actor)):
                pend.append({'id': pid, 'actor': self._short(actor), 'target': self._short(t), 'coins': coins, 'reason': reason, 'ts': ts})
        sql = "SELECT actor, target, detail, ts FROM wctl_audit WHERE action='coins'" + ('' if own else ' AND actor=?') + ' ORDER BY id DESC LIMIT 10'
        recent = []
        for actor, t, d, ts in self.db.execute(sql, () if own else (uid,)):
            try:
                d = json.loads(d)
            except Exception:
                d = {}
            recent.append({'target': self._short(t) if t else None, 'coins': int(d.get('amount', 0)), 'reason': d.get('reason') or '',
                           'actor_name': self._short(actor).get('name') or '', 'ts': ts})
        return {'ok': True, 'owner': own, 'cap_one': 1000000 if own else min(1000000, int(caps.get('coins_day', 5000))), 'big': int(caps.get('big_coins', 10000)),
                'second_over': None if own else self.xset('second_over'), 'today': self._given(uid, now - 86400), 'day_cap': None if own else int(caps.get('coins_day', 5000)),
                'pending': pend, 'recent': recent}

    async def api_coins_give(self, req, uid, b):
        own = uid == self.ctl.owner()
        try:
            coins = int(b.get('coins'))
        except (TypeError, ValueError):
            raise CtlXError('bad_amount')
        if own or coins <= self.xset('second_over'):
            return await self.ctl.api_coins(req, uid, b)            # the control object's own grant (checks, caps, wallet, audit)
        t = self.ctl.target(b.get('user'))
        if not 1 <= coins <= 1000000:
            raise CtlXError('bad_amount')
        reason = self.ctl.reason(b)
        key = self.ctl.key(b)
        big = int(self._caps().get('big_coins', 10000))
        if coins >= big and int(b.get('confirm') or 0) != coins:
            raise CtlXError('confirm_big', 428)
        self.ctl.caps_ok(uid, 'coins', coins)
        now = int(time.time())
        with self.db:
            cur = self.db.execute('INSERT OR IGNORE INTO wctlx_coin_pending(actor, target, coins, reason, key, ts, state) VALUES(?,?,?,?,?,?,?)',
                                  (uid, t, coins, reason, key, now, 'open'))
            if cur.rowcount == 1:
                self.ctl.audit(uid, 'coins_request', t, amount=0, coins=coins, reason=reason, id=cur.lastrowid)
        return {'ok': True, 'pending': True}

    async def api_coins_decide(self, req, uid, b):
        pid = int(b.get('id') or 0)
        row = self.db.execute("SELECT actor, target, coins, reason, key, state FROM wctlx_coin_pending WHERE id=?", (pid,)).fetchone()
        if not row or row[5] != 'open':
            raise CtlXError('already', 409)
        actor, t, coins, reason, key, _ = row
        if actor == uid or not (uid == self.ctl.owner() or self._rank(uid) > self._rank(actor)):
            raise CtlXError('not_allowed', 403)                     # nobody approves their own grant; only someone above them
        now = int(time.time())
        if not b.get('approve'):
            with self.db:
                self.db.execute("UPDATE wctlx_coin_pending SET state='rejected', by=?, done_ts=? WHERE id=? AND state='open'", (uid, now, pid))
                self.ctl.audit(uid, 'coins_rejected', t, amount=0, coins=coins, by=actor, id=pid)
            return {'ok': True, 'state': 'rejected'}
        self.ctl.caps_ok(actor, 'coins', coins)
        w = self.ctl.n['WM_WALLET']
        with self.db:
            cur = self.db.execute("UPDATE wctlx_coin_pending SET state='approved', by=?, done_ts=? WHERE id=? AND state='open'", (uid, now, pid))
            if cur.rowcount != 1:
                raise CtlXError('already', 409)
            oid, created = w.move('admin_grant', 0, t, coins * 100, 'ctl:' + key, {'kind': 'ADMIN_GRANT', 'actor': actor, 'approved_by': uid, 'reason': reason})
            if created:
                self.ctl.audit(actor, 'coins', t, amount=coins, reason=reason, op=oid, approved_by=uid)
        return {'ok': True, 'state': 'approved', 'balance': int(w.balance(t)) // 100}

    # ------------------------------------------------------------ part 8: statistics (real numbers only, compared with the period before)
    @staticmethod
    def _day(ts):
        try:
            from wakhan_me import today as wtoday
            return wtoday(int(ts))
        except Exception:
            import datetime
            return datetime.date.fromtimestamp(int(ts)).isoformat()

    def _dau(self, days):
        if not days or not self.has('wme_days'):
            return {}
        rows = self.db.execute('SELECT day, count(DISTINCT uid) FROM wme_days WHERE day IN (%s) GROUP BY day' % ','.join('?' * len(days)), days).fetchall()
        return {d: n for d, n in rows}

    def _span(self, a, b):
        """numbers for [a, b)"""
        o = {}
        days = [self._day(t) for t in range(a + 43200, b, 86400)] or [self._day(a)]
        dau = self._dau(days)
        o['days'] = days
        o['trend'] = [dau.get(d, 0) for d in days]
        o['active'] = (self.one('SELECT count(DISTINCT uid) FROM wme_days WHERE day IN (%s)' % ','.join('?' * len(days)), days) if self.has('wme_days') else 0)
        o['dau'] = round(sum(o['trend']) / max(1, len(o['trend'])))
        o['new_users'] = self.one('SELECT count(*) FROM wka_accounts WHERE created>=? AND created<?', (a, b)) if self.has('wka_accounts') else 0
        o['salons'] = self.one('SELECT count(DISTINCT code) FROM wks_chatfrom WHERE since>=? AND since<?', (a, b)) if self.has('wks_chatfrom') else None
        g = 0
        for t in ('wme_gifts', 'wm70_cinema_gifts'):
            if self.has(t):
                g += self.one('SELECT count(*) FROM %s WHERE ts>=? AND ts<?' % t, (a, b))
        o['gifts'] = g
        return o

    def _retention(self, now):
        if not (self.has('wka_accounts') and self.has('wme_days')):
            return None
        out = {}
        for n in (1, 7, 30):
            rows = self.db.execute('SELECT uid, created FROM wka_accounts WHERE created>=? AND created<? ORDER BY created DESC LIMIT 3000', (now - (n + 60) * 86400, now - n * 86400)).fetchall()
            if not rows:
                out['d%d' % n] = None
                continue
            back = 0
            for uid, cr in rows:
                if self.db.execute('SELECT 1 FROM wme_days WHERE uid=? AND day=?', (uid, self._day(int(cr) + n * 86400))).fetchone():
                    back += 1
            out['d%d' % n] = round(back * 100 / len(rows))
            out['n%d' % n] = len(rows)
        return out

    async def api_stats(self, req, uid, b):
        span = {'1': 1, 'today': 1, '7': 7, '7d': 7, '30': 30, '30d': 30, '90': 90, '90d': 90}.get(str(req.query.get('range') or '7'), 7)
        now = int(time.time())
        lt = time.localtime(now)
        end = int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))) + 86400     # end of today
        a = end - span * 86400
        cur, prev = self._span(a, end), self._span(a - span * 86400, a)
        if span == 1:                                 # «today»: the line shows the last 7 days and the 7 before
            c7, p7 = self._span(end - 7 * 86400, end), self._span(end - 14 * 86400, end - 7 * 86400)
            chart = {'days': c7['days'], 'cur': c7['trend'], 'prev': p7['trend']}
        else:
            chart = {'days': cur['days'], 'cur': cur['trend'], 'prev': prev['trend']}
        m30 = self._span(end - 30 * 86400, end)
        stick = round(m30['dau'] * 100 / m30['active']) if m30['active'] else None
        top = []
        if self.has('wks_chatfrom'):
            END_ = 'CASE WHEN left_at>since THEN left_at ELSE min(?, since+21600) END'      # still inside: counted until now, at most 6 hours
            rows = self.db.execute('SELECT code, sum(max(0, min(%s, ?) - max(since, ?))) s FROM wks_chatfrom WHERE since<? AND %s>? GROUP BY code ORDER BY s DESC LIMIT 5'
                                   % (END_, END_), (now, end, a, end, now, a)).fetchall()
            for code, s in rows:
                if s and s > 0:
                    top.append({'code': code, 'name': self.room_name(code) or code, 'minutes': int(s) // 60})
        return {'ok': True, 'range': span, 'cur': {k: cur[k] for k in ('dau', 'active', 'new_users', 'salons', 'gifts')},
                'prev': {k: prev[k] for k in ('dau', 'active', 'new_users', 'salons', 'gifts')},
                'spark': {'dau': cur['trend'][-7:] if span > 1 else chart['cur']}, 'chart': chart, 'retention': self._retention(now),
                'stickiness': stick, 'mau': m30['active'], 'top_salons': top}

    # ------------------------------------------------------------ part 10: panel settings that live here (owner only to change)
    XSET = {'second_over': (SECOND_OVER, 1000, 1000000), 'mute_max_h': (168, 1, 720), 'report_notify': (1, 0, 1)}

    def xset(self, k):
        d, lo, hi = self.XSET[k]
        try:
            v = int(self.ctl.setting('x_' + k, d))
        except Exception:
            v = d
        return max(lo, min(hi, v))

    async def api_settings(self, req, uid, b):
        if req.method == 'POST':
            if uid != self.ctl.owner():
                raise CtlXError('forbidden', 403)
            changed = {}
            with self.db:
                for k, (d, lo, hi) in self.XSET.items():
                    if k in b:
                        v = max(lo, min(hi, int(b[k])))
                        self.ctl.put('x_' + k, v)
                        changed[k] = v
                if changed:
                    self.ctl.audit(uid, 'xsettings', None, **changed)
        r = self.db.execute("SELECT max(ts) FROM wctl_audit WHERE action='pin_set'").fetchone()
        return {'ok': True, 'second_over': self.xset('second_over'), 'mute_max_h': self.xset('mute_max_h'), 'report_notify': bool(self.xset('report_notify')),
                'pin_changed': r[0] if r and r[0] else None, 'owner': uid == self.ctl.owner()}

    async def api_team_signout(self, req, uid, b):
        """«بیرون کردن همهٔ تیم»: every team member (not the owner) is signed out on every device"""
        if uid != self.ctl.owner():
            raise CtlXError('forbidden', 403)
        now = int(time.time())
        staff = [int(r[0]) for r in self.db.execute('SELECT uid FROM wctl_roles WHERE until=0 OR until>?', (now,))]
        for t in ('wka_app_staff', 'wm_frame_staff'):
            if self.has(t):
                staff += [int(r[0]) for r in self.db.execute('SELECT uid FROM %s' % t)]
        staff = sorted({s for s in staff if s != uid})
        n = 0
        with self.db:
            if staff and self.has('wka_sessions'):
                n = self.db.execute('DELETE FROM wka_sessions WHERE uid IN (%s)' % ','.join('?' * len(staff)), staff).rowcount or 0
            self.ctl.audit(uid, 'team_signout', None, people=len(staff), sessions=n)
        return {'ok': True, 'people': len(staff), 'sessions': n}

    # ------------------------------------------------------------ part 11: emergency switches, shield mode, maintenance
    SW_KEYS = ('gifts', 'create', 'signup', 'dm', 'buy', 'play', 'repair', 'shield')
    SW_ROUTES = (('gifts', 'POST', '/api/app/gift/send'), ('gifts', 'POST', '/api/app/store/send'), ('gifts', 'POST', '/api/v70/gifts'),
                 ('create', 'POST', '/api/app/salon/create'), ('create', 'POST', '/api/room/new'),
                 ('dm', 'POST', '/api/app/chat/send'),
                 ('buy', 'POST', '/api/app/bk/buy'), ('buy', 'POST', '/api/order'), ('buy', 'POST', '/api/personal/order'), ('buy', 'POST', '/api/app/payments/receipt'),
                 ('play', 'POST', '/api/app/salon/play'), ('play', '*', '/api/app/cinema/play'), ('play', '*', '/api/media/play'), ('play', '*', '/api/app/music/audio-start'),
                 ('chat', 'POST', '/api/v70/hall'))
    SHIELD_AGE = 7 * 86400
    SHIELD_SLOW = 8

    def sw_load(self):
        now = int(time.time())
        self.sw = {}
        for k, off, until, msg, reason, actor, ts in self.db.execute('SELECT key, off, until, msg, reason, actor, ts FROM wctlx_switches'):
            if off and (not until or until > now):
                self.sw[k] = {'until': until, 'msg': msg, 'reason': reason, 'actor': actor, 'ts': ts}

    def sw_off(self, key):
        """the switch entry when this part is off now (a timed switch comes back on by itself)"""
        s = self.sw.get(key)
        if s and s['until'] and s['until'] <= time.time():
            self.sw.pop(key, None)
            return None
        return s

    def sw_block(self, key):
        """what stops this route for a normal user now: its own switch, or maintenance"""
        if key != 'chat':
            s = self.sw_off(key)
            if s:
                return key, s
        r = self.sw_off('repair')
        return ('repair', r) if r else (None, None)

    def shield(self):
        return self.sw_off('shield')

    def young(self, uid):
        c = self._created.get(uid)
        if c is None:
            c = self.one('SELECT created FROM wka_accounts WHERE uid=?', (int(uid),)) if self.has('wka_accounts') else 0
            self._created[uid] = c
        return c

    def hook_switches(self, ctl, rs, auth):
        x = self
        for key, method, path in self.SW_ROUTES:
            routes = [r for (m, p), r in rs.items() if p == path and (method == '*' or m == method)]
            if not routes:
                for (m, p), r in list(rs.items()):
                    pat = None
                    try:
                        pat = r.resource.get_info().get('pattern')
                    except Exception:
                        pass
                    if pat is not None and pat.fullmatch(path) and (method == '*' or m == method):
                        routes.append(r)
            for r in routes:
                if getattr(r.handler, '_wk_sw', None) == key:
                    continue
                old = r.handler

                def make(old, key, path):
                    async def h(req):
                        if req.path.rstrip('/') != path:
                            return await old(req)
                        k, s = x.sw_block(key)
                        sh = x.shield() if key in ('chat', 'dm') else None
                        if not s and not sh:
                            return await old(req)
                        if key == 'create' and path == '/api/room/new' and not s:
                            return await old(req)
                        if key == 'create' and path == '/api/room/new':
                            try:
                                b = await req.json()
                                if not (isinstance(b, dict) and b.get('a') == 'create'):
                                    return await old(req)
                            except Exception:
                                return await old(req)

                        async def inner(r2):
                            try:
                                uid = int(r2['u']['id'])
                            except Exception:
                                uid = 0
                            if uid and ctl.role(uid):
                                return await old(r2)                  # the team is never switched off
                            if s:
                                return ctl.app.J({'ok': False, 'err': 'switched_off', 'key': k, 'msg': s['msg'], 'until': s['until']}, 403)
                            text = ''
                            try:
                                b = await r2.json()
                                text = str((b or {}).get('text') or '') if isinstance(b, dict) else ''
                            except Exception:
                                pass
                            if text and re.search(r'https?://|www\.|\.(com|net|org|ir|af|me|io|ly)\b|t\.me/', text, re.I):
                                return ctl.app.J({'ok': False, 'err': 'links_off', 'msg': ''}, 403)
                            if key == 'chat' and text:
                                last = x._last.get(uid, 0)
                                if time.time() - last < x.SHIELD_SLOW:
                                    return ctl.app.J({'ok': False, 'err': 'slow_shield', 'wait': int(x.SHIELD_SLOW - (time.time() - last)) + 1}, 429)
                                x._last[uid] = time.time()
                            return await old(r2)
                        return await auth(inner)(req)
                    h._wk_sw = key
                    return h
                try:
                    r._handler = make(old, key, path)
                    self.sw_hooked.append(key + ':' + path)
                except Exception as e:
                    print('wakhan ctlx: switch not set on %s (%s)' % (path, e), flush=True)
        ns = ctl.n
        old_ci = ns.get('check_init')
        if old_ci and not getattr(old_ci, '_wk_sw', False):
            def check_init(raw):
                u = old_ci(raw)
                try:
                    s = x.sw_off('signup') or x.shield()
                    if u and s:
                        uid = int(u.get('id') if isinstance(u, dict) else u['id'])
                        c = x.young(uid)
                        if c and c >= int(s['ts']) and not ctl.role(uid):
                            return None                               # accounts made while sign-up is closed wait until it opens
                except Exception:
                    pass
                return u
            check_init._wk_sw = True
            for a in ('wctl', 'wme'):
                if getattr(old_ci, a, False):
                    setattr(check_init, a, getattr(old_ci, a))
            ns['check_init'] = check_init

    async def api_kill(self, req, uid, b):
        now = int(time.time())
        if req.method == 'POST':
            if uid != self.ctl.owner():
                raise CtlXError('forbidden', 403)
            key = str(b.get('key') or '')
            if key not in self.SW_KEYS:
                raise CtlXError('bad_input')
            on = bool(b.get('on'))
            mins = int(b.get('minutes') or 0)
            if mins < 0 or mins > 60 * 24 * 30:
                raise CtlXError('bad_amount')
            reason = self.ctl.reason(b, need=not on)
            msg = clean(b.get('msg'), 160)
            with self.db:
                if on:
                    self.db.execute('UPDATE wctlx_switches SET off=0, until=0 WHERE key=?', (key,))
                else:
                    self.db.execute('INSERT OR REPLACE INTO wctlx_switches(key, off, until, msg, reason, actor, ts) VALUES(?,?,?,?,?,?,?)',
                                    (key, 1, now + mins * 60 if mins else 0, msg, reason, uid, now))
                self.ctl.audit(uid, 'switch', None, key=key, on=on, minutes=mins, reason=reason)
            self.sw_load()
        out = {}
        for k in self.SW_KEYS:
            s = self.sw_off(k)
            out[k] = {'on': not s} if not s else {'on': False, 'until': s['until'], 'msg': s['msg'], 'reason': s['reason'], 'ts': s['ts'],
                                                    'by_name': self._short(s['actor']).get('name') or ''}
        return {'ok': True, 'switches': out, 'owner': uid == self.ctl.owner(), 'hooked': len(self.sw_hooked)}

    async def api_status(self, req):
        """public: what the app should tell a normal user (maintenance message, parts that are off)"""
        from aiohttp import web
        r = self.sw_off('repair')
        off = {k: {'msg': s['msg'], 'until': s['until']} for k in self.SW_KEYS if k not in ('repair', 'shield') for s in [self.sw_off(k)] if s}
        return web.json_response({'ok': True, 'repair': {'on': bool(r), 'msg': (r or {}).get('msg') or '', 'until': (r or {}).get('until') or 0}, 'off': off,
                                  'shield': bool(self.shield())}, headers={'Cache-Control': 'no-store'})

    # ------------------------------------------------------------ live salons (part 12): list, look inside, silence, remove, notice, slow, close
    ROOM_KINDS = ('kick', 'silence')
    GHOST_SEC = 3 * 3600

    def _salon(self):
        return getattr(getattr(self.shop, 'salcard', None), 'salon', None)

    def _hall(self):
        s = self._salon()
        try:
            return (self.ctl.n.get('WM_HALL51') if self.ctl else None) or (s.hall if s is not None else None)
        except Exception:
            return None

    def staff(self, uid):
        try:
            return bool(uid and self.ctl and self.ctl.role(int(uid)))
        except Exception:
            return False

    def room_rule(self, code):
        """{closed_until, close_reason, slow, notice, notice_ts} for a salon, cached a few seconds"""
        now = time.time()
        c = self._rooms_c.get(code)
        if c and now - c[0] < 5:
            return c[1]
        r = self.db.execute('SELECT closed_until, close_reason, slow, notice, notice_ts FROM wctlx_rooms WHERE code=?', (code,)).fetchone()
        v = {'closed_until': 0, 'close_reason': '', 'slow': 0, 'notice': '', 'notice_ts': 0}
        if r:
            v = {'closed_until': int(r[0] or 0), 'close_reason': r[1] or '', 'slow': int(r[2] or 0), 'notice': r[3] or '', 'notice_ts': int(r[4] or 0)}
        self._rooms_c[code] = (now, v)
        return v

    def room_closed(self, code):
        v = self.room_rule(code)
        return v['closed_until'] if v['closed_until'] > time.time() else 0

    def person_rule(self, code, uid, kind):
        r = self.db.execute('SELECT until FROM wctlx_room_people WHERE code=? AND uid=? AND kind=?', (code, int(uid), kind)).fetchone()
        return int(r[0]) if r and int(r[0]) > time.time() else 0

    def ghost_of(self, uid):
        g = self.ghosts.get(int(uid))
        if g and g[1] > time.time():
            return g[0]
        self.ghosts.pop(int(uid), None)
        return None

    def hook_rooms(self, ctl):
        hall, s, x = self._hall(), self._salon(), self
        if hall is None or s is None:
            print('wakhan ctlx: salon tools not set (salon not found)', flush=True)
            return
        if not getattr(hall.allowed, '_wk_ctlx', False):
            old = hall.allowed

            def allowed(code, uid, what):
                try:
                    code_u = str(code or '').upper()
                    if uid and code_u and not x.staff(uid):
                        if what == 'enter':
                            if x.room_closed(code_u):
                                return 'closed_by_team'
                            if x.person_rule(code_u, uid, 'kick'):
                                return 'team_kicked'
                        elif what in ('chat', 'mic') and x.person_rule(code_u, uid, 'silence'):
                            return 'team_silenced'
                except Exception:
                    pass
                return old(code, uid, what)
            allowed._wk_ctlx = True
            for attr in ('wks',):
                if getattr(old, attr, False):
                    setattr(allowed, attr, True)
            hall.allowed = allowed
        if not getattr(s.present, '_wk_ctlx', False):
            old_p = s.present

            def present(code):
                out = old_p(code)
                try:
                    if x.ghosts:
                        out = [u for u in out if x.ghost_of(u) != code]
                except Exception:
                    pass
                return out
            present._wk_ctlx = True
            s.present = present
        if not getattr(s.visible, '_wk_ctlx', False):
            old_v = s.visible

            def visible(code, viewer, info=None):
                try:
                    if x.room_closed(str(code or '').upper()) and not x.staff(viewer):
                        return False
                except Exception:
                    pass
                return old_v(code, viewer, info)
            visible._wk_ctlx = True
            s.visible = visible
        if not getattr(hall.info, '_wk_ctlx', False):
            old_i = hall.info

            def info(code, viewer=None):
                out = old_i(code, viewer)
                try:
                    if out and code:
                        v = x.room_rule(str(code).upper())
                        if v['notice'] and not (viewer is not None and int(viewer) == int(out.get('owner_id') or -1)):
                            out['notice'] = v['notice']
                            out['team_notice'] = v['notice']
                except Exception:
                    pass
                return out
            info._wk_ctlx = True
            hall.info = info
        com = ctl.n.get('WM_COMMUNITY70')
        fn = getattr(com, 'send_room', None) if com is not None else None
        if fn and not getattr(fn, '_wk_ctlx', False):
            import sys
            Err = getattr(sys.modules.get(type(com).__module__), 'CommunityError', CtlXError)

            async def send_room(uid, body, *a, **k):
                try:
                    code = str((body or {}).get('room') or '').upper()
                    secs = x.room_rule(code)['slow'] if code else 0
                    if secs and not x.staff(uid):
                        now = time.time()
                        last = x._roomlast.get((code, int(uid)), 0)
                        if now - last < secs:
                            raise Err('slow_room', 429)
                        x._roomlast[(code, int(uid))] = now
                        if len(x._roomlast) > 20000:
                            x._roomlast.clear()
                except Err:
                    raise
                except Exception:
                    pass
                return await fn(uid, body, *a, **k)
            send_room._wk_ctlx = True
            com.send_room = send_room
        self.rooms_hooked = True
        try:
            import asyncio
            asyncio.get_event_loop().create_task(self._live_loop())
        except Exception:
            pass

    async def _live_loop(self):
        import asyncio
        while True:
            try:
                self.live_codes()
            except Exception:
                pass
            await asyncio.sleep(60)

    def live_codes(self):
        """[(code, people)] of salons with someone inside right now; remembers since when each one is live"""
        n = self.ctl.n
        s = self._salon()
        cin = n.get('CIN') or {}
        out = []
        now = int(time.time())
        for key in list(cin.keys()):
            if not isinstance(key, str) or not key.startswith('r:'):
                continue
            code = key[2:]
            try:
                people, _st, _now = s.live(code)
                people = max(people, len(s.present(code)))
            except Exception:
                people = 0
            if people > 0:
                out.append((code, people))
                self.live_since.setdefault(code, now)
        on = {c for c, _ in out}
        for c in list(self.live_since):
            if c not in on:
                self.live_since.pop(c, None)
        return out

    def _seat_people(self, code):
        c = (self.ctl.n.get('CIN') or {}).get('r:' + code) or {}
        return [int(p['id']) for p in (c.get('seats') or []) if p]

    def _room_reports(self, code):
        rows = self.db.execute('SELECT id, reporter, target, hall, reason, note, ts FROM wka_reports WHERE done=0 AND target>0 AND hall=? ORDER BY id LIMIT 200', (code,)).fetchall()
        return rows

    def room_card(self, code, people, viewer):
        s, hall = self._salon(), self._hall()
        info = hall.info(code, viewer)
        if not info:
            return None
        try:
            _n, status, now = s.live(code)
        except Exception:
            status, now = 'idle', ''
        nrep = self.db.execute('SELECT count(DISTINCT reporter) FROM wka_reports WHERE done=0 AND target>0 AND hall=?', (code,)).fetchone()[0]
        own = int(info.get('owner_id') or 0)
        return {'code': code, 'name': str(info.get('name') or '')[:60], 'photo': info.get('photo'), 'owner': self._short(own) if own else None,
                'live': int(people), 'status': status, 'now': now, 'reports': int(nrep or 0), 'since': self.live_since.get(code) or 0,
                'seats': [self._short(u) for u in self._seat_people(code)[:3]], 'closed': self.room_closed(code) or 0}

    async def api_live(self, req, uid, b):
        self.native()
        items = []
        for code, people in self.live_codes():
            try:
                c = self.room_card(code, people, uid)
            except Exception:
                c = None
            if c:
                items.append(c)
        now = time.time()
        for code, until in self.db.execute('SELECT code, closed_until FROM wctlx_rooms WHERE closed_until>?', (int(now),)).fetchall():
            if not any(i['code'] == code for i in items):
                c = self.room_card(code, 0, uid)
                if c:
                    items.append(c)
        items.sort(key=lambda i: (-i['reports'], -i['live']))
        return {'ok': True, 'items': items[:200], 'ghost': self.ghost_of(uid)}

    def room_view(self, code, uid):
        s, n = self._salon(), self.ctl.n
        if not s.room_ok(code):
            raise CtlXError('not_found', 404)
        people = 0
        try:
            people = max(s.live(code)[0], len(s.present(code)))
        except Exception:
            pass
        card = self.room_card(code, people, uid)
        if not card:
            raise CtlXError('not_found', 404)
        try:
            card['cap'] = int(s.seats(code))
        except Exception:
            card['cap'] = 0
        own = (card.get('owner') or {}).get('uid') or 0
        voice = ((n.get('CV') or {}).get('r:' + code) or {}).get('m') or {}
        rows = self._room_reports(code)
        per = {}
        for _i, rep, tgt, _h, _r, _n, _t in rows:
            per.setdefault(int(tgt), set()).add(int(rep))
        seats = []
        for u in self._seat_people(code):
            p = dict(self._short(u))
            m = voice.get(u) or voice.get(str(u)) or {}
            p.update({'uid': u, 'owner': u == own, 'talking': isinstance(m, dict) and not int(m.get('mute', 1)), 'reports': len(per.get(u, ())),
                      'silenced': bool(self.person_rule(code, u, 'silence')), 'staff': self.staff(u)})
            seats.append(p)
        groups = self._group(rows, self._claims(), uid)
        groups.sort(key=lambda g: -g['n'])
        v = self.room_rule(code)
        closed = self.room_closed(code)
        return {'ok': True, 'room': card, 'seats': seats, 'reports': [{'key': g['key'], 'reason': g['reason'], 'target': g['target'], 'n': g['n'], 'ts': g['ts']} for g in groups[:3]],
                'slow': v['slow'], 'notice': {'text': v['notice'], 'ts': v['notice_ts']} if v['notice'] else None,
                'closed': {'until': closed, 'reason': v['close_reason']} if closed else None, 'ghost': self.ghost_of(uid) == code}

    async def api_live_room(self, req, uid, b):
        self.native()
        code = re.sub(r'[^A-Z0-9]', '', str(req.query.get('code') or '').upper())[:8]
        if not code:
            raise CtlXError('bad_input')
        return self.room_view(code, uid)

    def _put_room(self, code, uid, **kv):
        now = int(time.time())
        self.db.execute('INSERT INTO wctlx_rooms(code, closed_until, close_reason, slow, notice, notice_ts, actor, ts) VALUES(?,0,"",0,"",0,?,?) ON CONFLICT(code) DO NOTHING', (code, uid, now))
        for k, v in kv.items():
            self.db.execute('UPDATE wctlx_rooms SET %s=?, actor=?, ts=? WHERE code=?' % k, (v, uid, now, code))
        self._rooms_c.pop(code, None)

    def _remove(self, code, t):
        """take someone out of a salon now (the salon's own steps for «kick»)"""
        n, hall = self.ctl.n, self._hall()
        try:
            c = n['cin']('r:' + code)
            c.setdefault('ban', set()).add(int(t))
            try:
                self.db.execute('DELETE FROM room_hosts WHERE code=? AND uid=?', (code, int(t)))
            except Exception:
                pass
            hall.kick(code, int(t))
            (c.get('seen') or {}).pop(int(t), None)
            n['cbump'](c)
        except Exception as e:
            print('wakhan ctlx: remove from salon failed (%s)' % e, flush=True)

    def _mic_off(self, code, t):
        n = self.ctl.n
        try:
            v = (n.get('CV') or {}).get('r:' + code)
            m = v and (v.get('m') or {}).get(int(t))
            if isinstance(m, dict) and not int(m.get('mute', 1)):
                m['mute'] = 1
                if 'cvbump' in n:
                    n['cvbump'](v)
        except Exception:
            pass

    async def api_live_act(self, req, uid, b):
        self.native()
        code = re.sub(r'[^A-Z0-9]', '', str(b.get('code') or '').upper())[:8]
        act = str(b.get('act') or '')
        s = self._salon()
        if not code or not s.room_ok(code):
            raise CtlXError('not_found', 404)
        now = int(time.time())
        if act == 'ghost':
            if b.get('on'):
                self.ghosts[int(uid)] = (code, now + self.GHOST_SEC)
            else:
                self.ghosts.pop(int(uid), None)
            out = self.room_view(code, uid)
            out['ghost'] = bool(b.get('on'))
            return out
        if act in ('silence', 'unsilence', 'kick'):
            t = self.ctl.target(b.get('uid'))
            self.ctl.guard(uid, t)
            if act == 'unsilence':
                with self.db:
                    self.db.execute('DELETE FROM wctlx_room_people WHERE code=? AND uid=? AND kind=?', (code, t, 'silence'))
                    self.ctl.audit(uid, 'room_unsilence', t, room=code)
                return self.room_view(code, uid)
            mins = int(b.get('minutes') or 60)
            if mins < 1 or mins > 7 * 1440:
                raise CtlXError('bad_amount')
            reason = self.ctl.reason(b, need=True)
            if act == 'kick':
                info = self._hall().info(code, uid) or {}
                if int(info.get('owner_id') or 0) == t:
                    raise CtlXError('room_owner')
            with self.db:
                self.db.execute('INSERT OR REPLACE INTO wctlx_room_people(code, uid, kind, until, reason, actor, ts) VALUES(?,?,?,?,?,?,?)',
                                (code, t, act, now + mins * 60, reason, uid, now))
                self.ctl.audit(uid, 'room_' + act, t, room=code, minutes=mins, reason=reason)
            if act == 'kick':
                self._remove(code, t)
            else:
                self._mic_off(code, t)
            return self.room_view(code, uid)
        if act == 'notice':
            text = clean(b.get('text'), 160)
            with self.db:
                self._put_room(code, uid, notice=text, notice_ts=now if text else 0)
                self.ctl.audit(uid, 'room_notice', None, room=code, text=text)
            return self.room_view(code, uid)
        if act == 'slow':
            secs = int(b.get('secs') or 0)
            if secs not in (0, 5, 10, 30, 60):
                raise CtlXError('bad_amount')
            with self.db:
                self._put_room(code, uid, slow=secs)
                self.ctl.audit(uid, 'room_slow', None, room=code, secs=secs)
            return self.room_view(code, uid)
        if act in ('close', 'open'):
            raise CtlXError('pin_needed', 403)
        raise CtlXError('bad_input')

    async def api_live_close(self, req, uid, b):
        """close or open a salon: second PIN (asked by the handler), reason for closing"""
        self.native()
        code = re.sub(r'[^A-Z0-9]', '', str(b.get('code') or '').upper())[:8]
        s = self._salon()
        if not code or not s.room_ok(code):
            raise CtlXError('not_found', 404)
        now = int(time.time())
        if str(b.get('act') or '') == 'open':
            with self.db:
                self._put_room(code, uid, closed_until=0, close_reason='')
                self.ctl.audit(uid, 'room_open', None, room=code)
            return self.room_view(code, uid)
        mins = int(b.get('minutes') or 60)
        if mins < 10 or mins > 30 * 1440:
            raise CtlXError('bad_amount')
        reason = self.ctl.reason(b, need=True)
        with self.db:
            self._put_room(code, uid, closed_until=now + mins * 60, close_reason=reason)
            self.ctl.audit(uid, 'room_close', None, room=code, minutes=mins, reason=reason)
        n = self.ctl.n
        out_n = 0
        try:
            c = n['cin']('r:' + code)
            people = set(self._seat_people(code)) | {int(u) for u in (c.get('seen') or {})}
            for t in people:
                if not self.staff(t):
                    self._remove(code, t)
                    out_n += 1
            if c.get('playing'):
                c['playing'] = False
                n['cbump'](c)
        except Exception as e:
            print('wakhan ctlx: close salon partly failed (%s)' % e, flush=True)
        out = self.room_view(code, uid)
        out['removed'] = out_n
        return out

    # ------------------------------------------------------------ word filter (part 13)
    F_LEVELS = (('sexual',), ('sexual', 'insult'), ('sexual', 'insult', 'scam'), ('sexual', 'insult', 'scam', 'link'))
    F_ACTIONS = ('mask', 'hold', 'block')
    F_CATS = ('insult', 'sexual', 'scam', '')
    F_SEED = (('احمق*', 'insult'), ('کثافت*', 'insult'), ('حرامزاده*', 'insult'), ('بیشرف*', 'insult'), ('بی شرف', 'insult'), ('بیناموس*', 'insult'),
              ('پدرسگ*', 'insult'), ('مادرجنده*', 'insult'), ('کسکش*', 'insult'), ('bastard*', 'insult'), ('bitch*', 'insult'), ('asshole*', 'insult'),
              ('idiot*', 'insult'), ('jerk', 'insult'),
              ('جنده*', 'sexual'), ('کیر*', 'sexual'), ('کس', 'sexual'), ('کون', 'sexual'), ('سکسی*', 'sexual'), ('پورن*', 'sexual'), ('fuck*', 'sexual'),
              ('porn*', 'sexual'), ('nude*', 'sexual'), ('dick*', 'sexual'), ('pussy*', 'sexual'), ('sex', 'sexual'),
              ('سکه رایگان', 'scam'), ('سکهٔ رایگان', 'scam'), ('شارژ ارزان*', 'scam'), ('خرید فالوور*', 'scam'), ('فالوور رایگان', 'scam'),
              ('free coins', 'scam'), ('t.me/*', 'scam'), ('wa.me/*', 'scam'), ('bit.ly/*', 'scam'))
    F_SEED_OK = ('کسب*', 'کسی', 'کسانی', 'کسالت', 'کونج')
    LEET = str.maketrans({'0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '@': 'a', '$': 's',
                          'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'х': 'x', 'у': 'y', 'к': 'k', 'м': 'm', 'т': 't', 'н': 'h', 'в': 'b'})
    FA = str.maketrans({'ي': 'ی', 'ى': 'ی', 'ئ': 'ی', 'ك': 'ک', 'ة': 'ه', 'ۀ': 'ه', 'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ؤ': 'و',
                        '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9',
                        '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4', '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9'})
    LINK = re.compile(r'(https?://|www\.|\b[\w-]+\.(com|net|org|me|ir|af|ly|io|co|app|xyz|site|link|info)\b)', re.I)

    def f_settings(self):
        d = {'level': 2, 'action': 'mask', 'smart': True, 'whole': True}
        try:
            v = self.ctl.setting('x_filter', None) if self.ctl else None
            if isinstance(v, dict):
                d.update({k: v[k] for k in d if k in v})
        except Exception:
            pass
        return d

    def f_norm(self, s, smart):
        import unicodedata
        s = unicodedata.normalize('NFKC', str(s or '')).lower().translate(self.FA)
        s = re.sub('[‌‍‎‏ـً-ٰٟ]', '', s)
        if smart:
            if re.search('[a-z0-9@$Ѐ-ӿ]', s):
                s = s.translate(self.LEET)
            s = re.sub(r'(.)\1+', r'\1', s)
        return s

    def f_words(self):
        now = time.time()
        if self._fw and now - self._fw[0] < 10:
            return self._fw[1]
        rows = self.db.execute('SELECT word, kind, cat FROM wctlx_words ORDER BY ts DESC, word').fetchall()
        self._fw = (now, rows)
        return rows

    def f_compile(self, smart):
        out, ok = [], []
        for w, kind, cat in self.f_words():
            wild = w.endswith('*')
            n = self.f_norm(w.rstrip('*').strip(), smart)
            if not n:
                continue
            item = (tuple(n.split()), wild, cat or '', w)
            (ok if kind == 'allow' else out).append(item)
        return out, ok

    def f_tokens(self, text):
        """[(start, end, token)] — runs of single letters split by spaces/dots are joined («f u c k»)"""
        raw = [(m.start(), m.end(), m.group()) for m in re.finditer(r'\S+', text)]
        out, i = [], 0
        while i < len(raw):
            j = i
            while j < len(raw) and len(re.sub(r'[\W_]', '', raw[j][2])) == 1 and len(raw[j][2]) <= 2:
                j += 1
            if j - i >= 3:
                out.append((raw[i][0], raw[j - 1][1], ''.join(re.sub(r'[\W_]', '', t[2]) for t in raw[i:j])))
                i = j
            else:
                out.append(raw[i])
                i += 1
        return out

    def f_scan(self, text, st=None):
        """[(start, end, word, cat)] of hits in a text, with the current level, allowed words and smart options"""
        st = st or self.f_settings()
        smart, whole = st['smart'], st['whole']
        cats = set(self.F_LEVELS[max(0, min(3, int(st['level'])))])
        words, ok = self.f_compile(smart)
        words = [w for w in words if not w[2] or w[2] in cats]
        toks = self.f_tokens(text) if smart else [(m.start(), m.end(), m.group()) for m in re.finditer(r'\S+', text)]
        norm = [self.f_norm(t[2], smart) for t in toks]
        core = [re.sub(r'^[\W_]+|[\W_]+$', '', n) or n for n in norm]

        def allowed(i):
            for p, wild, _c, _w in ok:
                if len(p) == 1 and (core[i] == p[0] or (wild and core[i].startswith(p[0]))):
                    return True
            return False
        hits, used = [], set()
        for p, wild, cat, w in sorted(words, key=lambda x: -len(x[0])):
            k = len(p)
            for i in range(len(toks) - k + 1):
                if any(j in used for j in range(i, i + k)):
                    continue
                if k > 1:
                    seg = core[i:i + k]
                    hit = all(seg[j] == p[j] for j in range(k - 1)) and (seg[-1] == p[-1] or (wild and seg[-1].startswith(p[-1])))
                elif re.search(r'[^\w]', p[0]):
                    hit = p[0] in norm[i]
                else:
                    c = core[i]
                    hit = (c == p[0] or (wild and c.startswith(p[0]))) if whole else (p[0] in c)
                    if hit and allowed(i):
                        hit = False
                if hit:
                    used.update(range(i, i + k))
                    hits.append((toks[i][0], toks[i + k - 1][1], w, cat))
        if 'link' in cats:
            for i, t in enumerate(toks):
                if i not in used and self.LINK.search(t[2]):
                    used.add(i)
                    hits.append((t[0], t[1], 'link', 'scam'))
        hits.sort()
        return hits

    @staticmethod
    def f_mask(text, hits):
        out, last = [], 0
        for a, b, _w, _c in hits:
            seg = text[a:b]
            letters = [ch for ch in seg if not ch.isspace()]
            m = (letters[0] + '■' * max(1, len(letters) - 2) + letters[-1]) if len(letters) >= 3 else '■' * max(1, len(letters))
            out.append(text[last:a] + m)
            last = b
        out.append(text[last:])
        return ''.join(out)

    def f_apply(self, uid, text, where, room=''):
        """None = untouched; ('mask', new_text) / ('hold', None) / ('block', None)"""
        if not isinstance(text, str) or not text.strip() or self.staff(uid):
            return None
        st = self.f_settings()
        hits = self.f_scan(text, st)
        if not hits:
            return None
        act = st['action'] if where == 'room' else ('mask' if st['action'] == 'mask' else 'block')
        now = int(time.time())
        try:
            with self.db:
                self.db.execute('INSERT INTO wctlx_filter_log(uid, place, room, words, action, ts) VALUES(?,?,?,?,?,?)',
                                (int(uid), where, room, '|' + '|'.join(sorted({self.f_norm(h[2].rstrip('*'), True) for h in hits})) + '|', act, now))
                if act == 'hold':
                    self.db.execute('INSERT INTO wctlx_held(uid, room, text, ts, state) VALUES(?,?,?,?,?)', (int(uid), room, text[:1000], now, 'held'))
        except Exception:
            pass
        if act == 'mask':
            return ('mask', self.f_mask(text, hits))
        return (act, None)

    def hook_filter(self, ctl):
        x = self
        com = ctl.n.get('WM_COMMUNITY70')
        if com is None:
            return
        import sys
        Err = getattr(sys.modules.get(type(com).__module__), 'CommunityError', CtlXError)
        fn = getattr(com, 'send_room', None)
        if fn and not getattr(fn, '_wk_filter', False):
            async def send_room(uid, body, *a, **k):
                r = None
                try:
                    if isinstance(body, dict):
                        r = x.f_apply(uid, body.get('text'), 'room', str(body.get('room') or '').upper())
                except Exception:
                    r = None
                if r:
                    if r[0] == 'mask':
                        body = dict(body, text=r[1])
                    elif r[0] == 'hold':
                        raise Err('held_review', 403)
                    else:
                        raise Err('filtered', 403)
                return await fn(uid, body, *a, **k)
            send_room._wk_filter = True
            send_room._wk_ctlx = getattr(fn, '_wk_ctlx', False)
            send_room._orig = fn
            com.send_room = send_room
        dm = getattr(com, 'send_dm', None)
        if dm and not getattr(dm, '_wk_filter', False):
            def send_dm(uid, body, *a, **k):
                r = None
                try:
                    if isinstance(body, dict):
                        r = x.f_apply(uid, body.get('text'), 'dm')
                except Exception:
                    r = None
                if r:
                    if r[0] == 'mask':
                        body = dict(body, text=r[1])
                    else:
                        raise Err('filtered', 403)
                return dm(uid, body, *a, **k)
            send_dm._wk_filter = True
            for attr in ('wctl', 'wme', '_wk_ctlx'):
                if getattr(dm, attr, False):
                    setattr(send_dm, attr, getattr(dm, attr))
            com.send_dm = send_dm
        self.filter_hooked = True
        self.f_seed()

    def f_seed(self):
        """the starter list, once (the owner can remove any of them)"""
        try:
            if self.db.execute("SELECT 1 FROM wctlx_words WHERE word='__seeded__'").fetchone():
                return
            now = int(time.time())
            with self.db:
                for w, c in self.F_SEED:
                    self.db.execute('INSERT OR IGNORE INTO wctlx_words(word, kind, cat, actor, ts) VALUES(?,?,?,?,?)', (w, 'block', c, 0, now))
                for w in self.F_SEED_OK:
                    self.db.execute('INSERT OR IGNORE INTO wctlx_words(word, kind, cat, actor, ts) VALUES(?,?,?,?,?)', (w, 'allow', '', 0, now))
                self.db.execute('INSERT OR IGNORE INTO wctlx_words(word, kind, cat, actor, ts) VALUES(?,?,?,?,?)', ('__seeded__', 'seed', '', 0, now))
            self._fw = None
        except Exception as e:
            print('wakhan ctlx: filter starter list not added (%s)' % e, flush=True)

    def f_view(self, uid):
        now = int(time.time())
        week = now - 7 * 86400
        caught = self.db.execute('SELECT count(*) FROM wctlx_filter_log WHERE ts>?', (week,)).fetchone()[0]
        wrong = self.db.execute('SELECT count(*) FROM wctlx_filter_log WHERE ts>? AND mistake=1', (week,)).fetchone()[0]
        wrong += self.db.execute("SELECT count(*) FROM wctlx_held WHERE ts>? AND state='sent'", (week,)).fetchone()[0]
        held = [{'id': i, 'user': self._short(u), 'room': r, 'room_name': self.room_name(r) if r else '', 'text': clean(tx, 300), 'ts': ts}
                for i, u, r, tx, ts in self.db.execute("SELECT id, uid, room, text, ts FROM wctlx_held WHERE state='held' AND ts>? ORDER BY id DESC LIMIT 50", (week,))]
        words = [{'w': w, 'kind': k, 'cat': c or ''} for w, k, c in self.f_words() if k in ('block', 'allow')]
        return {'ok': True, 'settings': self.f_settings(), 'words': words, 'stats': {'week': caught, 'mistakes': wrong}, 'held': held,
                'owner': uid == self.ctl.owner()}

    async def api_filter(self, req, uid, b):
        self.native()
        if req.method == 'GET':
            return self.f_view(uid)
        op = str(b.get('op') or '')
        now = int(time.time())
        if op == 'settings':
            st = self.f_settings()
            if 'level' in b:
                lv = int(b.get('level'))
                if lv not in (0, 1, 2, 3):
                    raise CtlXError('bad_input')
                st['level'] = lv
            if 'action' in b:
                if b.get('action') not in self.F_ACTIONS:
                    raise CtlXError('bad_input')
                st['action'] = b.get('action')
            for k in ('smart', 'whole'):
                if k in b:
                    st[k] = bool(b.get(k))
            with self.db:
                self.ctl.put('x_filter', st)
                self.ctl.audit(uid, 'filter_settings', None, level=st['level'], mode=st['action'], smart=st['smart'], whole=st['whole'])
        elif op in ('add', 'remove'):
            w = ' '.join(str(b.get('word') or '').split())[:60]
            kind = 'allow' if b.get('kind') == 'allow' else 'block'
            cat = str(b.get('cat') or '')
            if cat not in self.F_CATS:
                raise CtlXError('bad_input')
            if len(w.rstrip('*').strip()) < 2 or w.count('*') > 1 or ('*' in w and not w.endswith('*')):
                raise CtlXError('bad_word')
            with self.db:
                if op == 'add':
                    if self.db.execute('SELECT count(*) FROM wctlx_words').fetchone()[0] > 3000:
                        raise CtlXError('too_many')
                    self.db.execute('INSERT OR REPLACE INTO wctlx_words(word, kind, cat, actor, ts) VALUES(?,?,?,?,?)', (w, kind, cat if kind == 'block' else '', uid, now))
                    if kind == 'allow':
                        n = self.f_norm(w.rstrip('*'), True)
                        self.db.execute("UPDATE wctlx_filter_log SET mistake=1 WHERE ts>? AND words LIKE ?", (now - 7 * 86400, '%|' + n + ('%' if w.endswith('*') else '|') + '%'))
                else:
                    self.db.execute('DELETE FROM wctlx_words WHERE word=? AND kind=?', (w, kind))
                self.ctl.audit(uid, 'filter_' + op, None, word=w, kind=kind, cat=cat)
            self._fw = None
        elif op in ('send', 'drop'):
            hid = int(b.get('id') or 0)
            r = self.db.execute("SELECT uid, room, text FROM wctlx_held WHERE id=? AND state='held'", (hid,)).fetchone()
            if not r:
                raise CtlXError('already')
            if op == 'send':
                com = self.ctl.n.get('WM_COMMUNITY70')
                fn = getattr(getattr(com, 'send_room', None), '_orig', None)
                if fn is None:
                    raise CtlXError('not_ready', 503)
                try:
                    await fn(int(r[0]), {'room': r[1], 'text': r[2], 'client_key': 'held-%d' % hid})
                except Exception as e:
                    raise CtlXError(getattr(e, 'code', None) or 'send_failed', 409)
            with self.db:
                self.db.execute('UPDATE wctlx_held SET state=? WHERE id=?', ('sent' if op == 'send' else 'dropped', hid))
                self.ctl.audit(uid, 'filter_held_' + op, int(r[0]), room=r[1])
        else:
            raise CtlXError('bad_input')
        return self.f_view(uid)

    async def api_filter_test(self, req, uid, b):
        text = str(b.get('text') or '')[:500]
        st = self.f_settings()
        hits = self.f_scan(text, st)
        return {'ok': True, 'hits': [{'a': a, 'b': e, 'word': w, 'cat': c} for a, e, w, c in hits], 'action': st['action'] if hits else None,
                'out': self.f_mask(text, hits) if hits else text}

    # ------------------------------------------------------------ routes
    def lazy(self, fn, perm, pin=None):
        box = [None]
        x = self

        async def run(req):
            if box[0] is None:
                if not x.hook(x.app or req.app):
                    from aiohttp import web
                    return web.json_response({'ok': False, 'err': 'not_ready'}, status=503)
                box[0] = x.ctl.handler(fn, perm, pin) if pin else x.ctl.handler(fn, perm)
            try:
                return await box[0](req)
            except CtlXError as e:
                return x.ctl.app.J({'ok': False, 'err': e.code}, e.status)
        return run

    def routes(self, app, h=None):
        self.app = app
        if not self.hook(app):
            async def later(_app):
                self.hook(_app)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
        r = app.router
        r.add_get('/api/ctlx/counts', self.lazy(self.api_counts, 'users.read'))
        r.add_get('/api/ctlx/user', self.lazy(self.api_user, 'users.read'))
        r.add_post('/api/ctlx/strike', self.lazy(self.api_strike, 'users.moderate'))
        r.add_post('/api/ctlx/mute', self.lazy(self.api_mute, 'users.moderate'))
        r.add_post('/api/ctlx/note', self.lazy(self.api_note, 'users.read'))
        r.add_get('/api/ctlx/reports', self.lazy(self.api_reports, 'reports.read'))
        r.add_get('/api/ctlx/report', self.lazy(self.api_report, 'reports.read'))
        r.add_post('/api/ctlx/report', self.lazy(self.api_decide, 'users.moderate'))
        r.add_post('/api/ctlx/report/claim', self.lazy(self.api_claim, 'users.moderate'))
        r.add_get('/api/ctlx/coins', self.lazy(self.api_coins_info, 'coins.grant'))
        r.add_post('/api/ctlx/coins', self.lazy(self.api_coins_give, 'coins.grant'))
        r.add_post('/api/ctlx/coins/decide', self.lazy(self.api_coins_decide, 'coins.grant'))
        r.add_get('/api/ctlx/stats', self.lazy(self.api_stats, 'stats.read'))
        r.add_get('/api/ctlx/settings', self.lazy(self.api_settings, 'users.read'))
        r.add_post('/api/ctlx/settings', self.lazy(self.api_settings, 'settings.manage'))
        r.add_post('/api/ctlx/team/signout', self.lazy(self.api_team_signout, 'settings.manage'))
        r.add_get('/api/ctlx/kill', self.lazy(self.api_kill, 'users.read'))
        r.add_post('/api/ctlx/kill', self.lazy(self.api_kill, 'settings.manage'))
        r.add_get('/api/ctlx/live', self.lazy(self.api_live, 'users.read'))
        r.add_get('/api/ctlx/live/room', self.lazy(self.api_live_room, 'users.read'))
        r.add_post('/api/ctlx/live/act', self.lazy(self.api_live_act, 'users.moderate'))
        r.add_post('/api/ctlx/live/close', self.lazy(self.api_live_close, 'users.moderate', pin='settings.manage'))
        r.add_get('/api/ctlx/filter', self.lazy(self.api_filter, 'users.read'))
        r.add_post('/api/ctlx/filter', self.lazy(self.api_filter, 'settings.manage', pin='filter.manage'))
        r.add_post('/api/ctlx/filter/test', self.lazy(self.api_filter_test, 'users.read', pin='filter.test'))
        r.add_get('/api/app/status', self.api_status)
        if h is not None:
            r.add_get('/api/app/me/report_outcomes', h(self.api_outcomes))
            r.add_post('/api/app/me/report_outcomes', h(self.api_outcomes))
