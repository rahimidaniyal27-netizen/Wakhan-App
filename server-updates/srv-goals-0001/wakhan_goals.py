"""WAKHAN daily goals + the free currency «لعل» (lal), server side (srv-goals 0001).

GET  /api/app/goals            -> today's 3 goals, the week's 7 sockets, balance, jobran_left, claimable, server time
POST /api/app/goals/claim      -> claims everything claimable today (idempotent)
POST /api/app/goals/jobran     {day:'YYYY-MM-DD'} -> fills one missed day of the current week (1 per week, no lal for that day)
POST /api/app/goals/ping       {code} -> room-time heartbeat (the app sends it every ~4 s while a voice room is on screen)
GET  /api/app/lal/balance      -> {bal, week_earned, week_cap}

Cap policy: lal_week_cap (160 = 7x20 + the day-7 20) is only an abuse safety net. A goal claimed when the cap is already
reached is marked claimed and pays 0 (ledger row capped:<reason>), so it can never be claimed twice.

Lal is earned ONLY here (3 daily goals, all-three bonus, day-7 bonus). It is never sold, given, moved or turned
into coins. This module never reads or writes a coin table: every write goes to lal_* / goals_* (tests prove it).

Goals (all measured on the server, in the person's own day):
  voice  seconds in a voice room, from the ping heartbeat: gap between two pings of one person+room, capped at 5 s,
         only while the server's own salon state says the person is seated / a member of that room.
  chat   distinct texts (length >= 2, emoji-only counts) in wm70_room_messages (sender, kind='text') + wm70_dm (sender), today, read-only.
  game   finished match today in wkg_matches (host or listed in payload), read-only.

Settings: DB table wkm_settings only (read-only here, except the random hash salt row lal_salt created on first run and never shown), keys lal_week_cap (160), lal_tz_default (Asia/Kabul),
lal_min_age_h (24), lal_voice_sec (300), lal_chat_n (3), lal_goal_reward (5), lal_all_bonus (5), lal_d7_bonus (20), lal_ip_day_max (3), goals_game_min_players (2), goals_game_min_sec (60),
goals_game_status (comma list of finished statuses), goals_game_keys (comma list of payload player keys).
No .env keys. Loaded from wakhan_shop.py by a small block that calls hook(shop, app, h).
"""
import hashlib
import ipaddress
import json
import re
import secrets
import sqlite3
import time
from collections import deque
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

try:
    from wakhan_me import MeError
except Exception:  # tests / stand-alone
    class MeError(Exception):
        def __init__(self, msg, status=400):
            super().__init__(msg)
            self.msg, self.status = msg, status

DEFAULTS = {'lal_week_cap': 160, 'lal_tz_default': 'Asia/Kabul', 'lal_min_age_h': 24, 'lal_voice_sec': 300,
            'lal_chat_n': 3, 'lal_goal_reward': 5, 'lal_all_bonus': 5, 'lal_d7_bonus': 20, 'lal_ip_day_max': 3,
            'goals_game_min_players': 2, 'goals_game_min_sec': 60}
LIMITS = {'lal_week_cap': (0, 1000), 'lal_min_age_h': (0, 720), 'lal_voice_sec': (30, 3600), 'lal_chat_n': (1, 50),
          'lal_goal_reward': (0, 50), 'lal_all_bonus': (0, 50), 'lal_d7_bonus': (0, 200), 'lal_ip_day_max': (1, 50),
          'goals_game_min_players': (1, 8), 'goals_game_min_sec': (0, 3600)}
DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
TZ_RE = re.compile(r'^[A-Za-z_]+(/[A-Za-z0-9_+-]+){0,2}$')
DEV_RE = re.compile(r'^[A-Za-z0-9._-]{16,64}$')
CODE_CLEAN = re.compile(r'[^A-Za-z0-9]')
FINISHED = ('finished', 'ended', 'done', 'over', 'complete', 'completed')
PLAYER_KEYS = ('players', 'seats', 'users', 'uids', 'members', 'participants')
LIST_RE = re.compile(r'^[a-z0-9_]{1,24}$')
ID_KEYS = ('uid', 'id', 'user', 'user_id')
GOALS = (('voice', 1, 'goal_voice'), ('chat', 2, 'goal_chat'), ('game', 4, 'goal_game'))
MASK_ALL, MASK_BONUS = 7, 8
PING_CAP = 5.0          # s counted per heartbeat gap
PING_STALE = 30.0       # a longer silence starts a fresh run (counts 0); also the window in which a ping from ANOTHER room is ignored
PING_MIN_GAP = 1.0
VOICE_MAX = 3600
FLUSH_AT = 15.0
PROGRESS_TTL = 20.0     # GET reuses progress for 20 s; a claim always reads fresh
TZ_CHANGE_DAYS = 30
DEVICE_CHANGE_DAYS = 7
OPEN_GAP_H = 20         # a new day may not be opened within 20 h of the previous one after the timezone changed
BODY_MAX = 4096
BOT_KEYS = ('bot', 'is_bot', 'isbot', 'ai', 'is_ai', 'computer')
KABUL = timezone(timedelta(hours=4, minutes=30))
MAX_SEAT = 32


def secs(v):
    try:
        t = float(v)
    except Exception:
        try:
            t = datetime.fromisoformat(str(v)).replace(tzinfo=timezone.utc).timestamp()
        except Exception:
            return 0.0
    return t / 1000.0 if t > 1e11 else t


class Goals:
    def __init__(self, shop=None, wall=time.time):
        self.shop, self.wall = shop, wall
        self.db = getattr(shop, 'db', None)
        self.cfg_at, self.cfg_v = 0.0, dict(DEFAULTS)
        self.hits = {}          # (uid, kind) -> deque of times
        self.ping_last = {}     # uid -> (code, last ping time)
        self.pending = {}       # (uid, day, week) -> seconds not yet written
        self.swept = wall()
        self.salt = None
        self.units = {}         # table.column -> 1 (seconds) or 1000 (milliseconds), detected once
        self.pcache = {}        # (uid, day) -> (time, progress)

    # ---------------------------------------------------------------- db
    def init(self):
        with self.db:
            for sql in (
                'CREATE TABLE IF NOT EXISTS lal_balance(uid INTEGER PRIMARY KEY, bal INTEGER NOT NULL DEFAULT 0 CHECK(bal>=0), '
                "tz TEXT NOT NULL DEFAULT '', tz_ts INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL DEFAULT 0, dev TEXT NOT NULL DEFAULT '', "
                "last_claim INTEGER NOT NULL DEFAULT 0, last_open INTEGER NOT NULL DEFAULT 0, open_tz TEXT NOT NULL DEFAULT '')",
                'CREATE TABLE IF NOT EXISTS lal_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL, delta INTEGER NOT NULL, '
                "bal INTEGER NOT NULL, reason TEXT NOT NULL, day TEXT NOT NULL, week TEXT NOT NULL, dev TEXT NOT NULL DEFAULT '', ts INTEGER NOT NULL)",
                'CREATE INDEX IF NOT EXISTS lal_ledger_uw ON lal_ledger(uid, week)',
                "CREATE TRIGGER IF NOT EXISTS lal_ledger_noupd BEFORE UPDATE ON lal_ledger BEGIN SELECT RAISE(ABORT, 'append-only'); END",
                "CREATE TRIGGER IF NOT EXISTS lal_ledger_nodel BEFORE DELETE ON lal_ledger BEGIN SELECT RAISE(ABORT, 'append-only'); END",
                'CREATE TABLE IF NOT EXISTS goals_day(uid INTEGER NOT NULL, day TEXT NOT NULL, week TEXT NOT NULL, voice_sec INTEGER NOT NULL DEFAULT 0, '
                "mask INTEGER NOT NULL DEFAULT 0, dev TEXT NOT NULL DEFAULT '', ip TEXT NOT NULL DEFAULT '', ts INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(uid, day))",
                'CREATE INDEX IF NOT EXISTS goals_day_ip ON goals_day(ip, day)',
                "CREATE UNIQUE INDEX IF NOT EXISTS goals_day_dev ON goals_day(dev, day) WHERE dev<>''",
                'CREATE TABLE IF NOT EXISTS goals_week(uid INTEGER NOT NULL, week TEXT NOT NULL, rescued TEXT NOT NULL DEFAULT \'\', '
                'd7 INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(uid, week))',
            ):
                self.db.execute(sql)
            self.db.execute("INSERT OR IGNORE INTO wkm_settings(k, v) VALUES('lal_salt', ?)", (secrets.token_hex(32),))
        self.salt = self.db.execute("SELECT v FROM wkm_settings WHERE k='lal_salt'").fetchone()[0]    # never printed or returned
        try:                                                    # python's own default is 5 s; only raise it if something lowered it
            if int(self.db.execute('PRAGMA busy_timeout').fetchone()[0]) < 1000:
                self.db.execute('PRAGMA busy_timeout=5000')
        except Exception:
            pass

    def q(self, sql, args=()):
        try:
            return self.db.execute(sql, args).fetchall()
        except Exception:
            return []

    # ---------------------------------------------------------------- settings (wkm_settings, read-only)
    def cfg(self, k):
        now = self.wall()
        if now - self.cfg_at > 60 or self.cfg_at == 0:
            v = dict(DEFAULTS)
            v['game_status'], v['game_keys'] = FINISHED, PLAYER_KEYS
            for key, raw in self.q("SELECT k, v FROM wkm_settings WHERE k LIKE 'lal\\_%' ESCAPE '\\' OR k LIKE 'goals\\_game\\_%' ESCAPE '\\'"):
                if key in ('goals_game_status', 'goals_game_keys'):
                    items = tuple(x for x in (p.strip().lower() for p in str(raw).split(',')) if LIST_RE.match(x))[:20]
                    if items:
                        v['game_status' if key.endswith('status') else 'game_keys'] = items
                    continue
                if key not in DEFAULTS:
                    continue
                if key == 'lal_tz_default':
                    if self.zone(str(raw)) is not None:
                        v[key] = str(raw)
                    continue
                try:
                    lo, hi = LIMITS[key]
                    v[key] = max(lo, min(hi, int(float(raw))))
                except Exception:
                    pass
            self.cfg_v, self.cfg_at = v, now or 1e-9
        return self.cfg_v[k]

    def reload(self):
        self.cfg_at = 0.0

    # ---------------------------------------------------------------- time
    @staticmethod
    def zone(name):
        if not name or not TZ_RE.match(name):
            return None
        try:
            return ZoneInfo(name) if ZoneInfo else None
        except Exception:
            return KABUL if name == 'Asia/Kabul' else None

    def tzinfo(self, name):
        z = self.zone(name) if name else None
        if z is None:
            d = self.cfg('lal_tz_default')
            z = self.zone(d) or KABUL
        return z

    @staticmethod
    def local_day(ts, z):
        return datetime.fromtimestamp(ts, z).date()

    @staticmethod
    def bounds(d, z):
        """[start, end) of a local calendar day as epoch seconds (wall-clock midnight to midnight, DST safe)"""
        n = d + timedelta(days=1)
        return datetime(d.year, d.month, d.day, tzinfo=z).timestamp(), datetime(n.year, n.month, n.day, tzinfo=z).timestamp()

    @staticmethod
    def week_start(d):
        return d - timedelta(days=(d.weekday() - 5) % 7)       # Saturday = day 1, Friday = day 7

    def user_tz(self, uid, wanted, now):
        """the person's stored timezone; a new one is accepted once per 30 days (stops day-boundary tricks)"""
        row = self.db.execute('SELECT tz, tz_ts FROM lal_balance WHERE uid=?', (uid,)).fetchone()
        ok = wanted if (wanted and self.zone(wanted) is not None) else ''
        if row is None:
            with self.db:
                self.db.execute('INSERT OR IGNORE INTO lal_balance(uid, bal, tz, tz_ts, ts) VALUES(?,0,?,?,?)', (uid, ok, int(now) if ok else 0, int(now)))
            return self.tzinfo(ok), ok
        cur, ts = row
        if ok and ok != cur and (not cur or now - ts >= TZ_CHANGE_DAYS * 86400):
            with self.db:
                self.db.execute('UPDATE lal_balance SET tz=?, tz_ts=? WHERE uid=?', (ok, int(now), uid))
            cur = ok
        return self.tzinfo(cur), cur

    # ---------------------------------------------------------------- limits / checks
    def limit(self, uid, kind, n, per, gap=0.0):
        now = self.wall()
        if now - self.swept > 60:
            self.swept = now
            for k in [k for k, v in self.hits.items() if not v or now - v[-1] > 120]:
                del self.hits[k]
            for k in [k for k, t in self.ping_last.items() if now - t[1] > 120]:
                del self.ping_last[k]
            for k in [k for k, t in self.pcache.items() if now - t[0] > 120]:
                del self.pcache[k]
        d = self.hits.setdefault((uid, kind), deque())
        while d and now - d[0] > per:
            d.popleft()
        if len(d) >= n or (gap and d and now - d[-1] < gap):
            raise MeError('too_many', 429)
        d.append(now)

    def age_ok(self, uid, now):
        rows = self.q('SELECT created FROM wka_accounts WHERE uid=?', (uid,))
        t = secs(rows[0][0]) if rows else 0.0
        if t <= 0 or now - t < self.cfg('lal_min_age_h') * 3600:
            raise MeError('account_young', 403)

    def hv(self, v):
        if not self.salt:
            raise MeError('not_ready', 503)
        return hashlib.sha256((self.salt + '|' + v).encode()).hexdigest()[:32]

    def device(self, req):
        v = req.headers.get('X-Device', '')
        if not DEV_RE.match(v):
            raise MeError('device_required', 400)
        return self.hv('d|' + v)

    def ip(self, req):
        """peer address; behind nginx (peer 127.0.0.1) the hop nginx itself appended = the LAST X-Forwarded-For entry"""
        peer = req.remote or ''
        if peer in ('127.0.0.1', '::1'):
            hop = req.headers.get('X-Forwarded-For', '').split(',')[-1].strip()
            try:
                peer = str(ipaddress.ip_address(hop))
            except Exception:
                pass
        return self.hv('i|' + (peer or 'unknown'))

    @staticmethod
    async def body(req):
        if req.content_length and req.content_length > BODY_MAX:
            raise MeError('bad_input')
        try:
            raw = await req.content.read(BODY_MAX + 1)          # never reads more than 4 KB + 1 byte
            if len(raw) > BODY_MAX:
                raise ValueError
            b = json.loads(raw.decode('utf-8'))
        except Exception:
            raise MeError('bad_input')
        if not isinstance(b, dict):
            raise MeError('bad_input')
        return b

    # ---------------------------------------------------------------- room state (same source as the reactions module)
    def members(self, code):
        s = getattr(getattr(self.shop, 'salcard', None), 'salon', None)
        if s is None:
            return None
        n = getattr(s, 'n', None) or {}
        c = (n.get('CIN') or {}).get('r:' + code) or {}
        v = (n.get('CV') or {}).get('r:' + code) or {}
        out = set()
        for x in (c.get('seats') or [])[:MAX_SEAT]:
            try:
                u = int(x['id']) if x else 0
            except Exception:
                u = 0
            if u:
                out.add(u)
        for k in (v.get('m') or {}):
            try:
                out.add(int(k))
            except Exception:
                pass
        return out

    # ---------------------------------------------------------------- progress
    def unit(self, table, col):
        """1 when the column holds seconds, 1000 for milliseconds; looked at once (newest row), cached when the table has rows"""
        k = table + '.' + col
        if k not in self.units:
            r = self.q('SELECT MAX(%s) FROM %s' % (col, table))
            if not r or r[0][0] is None:
                return 1
            self.units[k] = 1000 if secs(r[0][0]) != float(r[0][0] or 0) else 1
        return self.units[k]

    def flush(self, uid=None):
        for key in [k for k in self.pending if uid is None or k[0] == uid]:
            u, day, week = key
            add = int(self.pending[key])
            if add <= 0:
                continue
            self.pending[key] -= add
            with self.db:
                self.db.execute('INSERT INTO goals_day(uid, day, week, voice_sec, ts) VALUES(?,?,?,?,?) ON CONFLICT(uid, day) DO UPDATE SET '
                                'voice_sec=MIN(?, voice_sec+excluded.voice_sec), ts=excluded.ts',
                                (u, day, week, min(add, VOICE_MAX), int(self.wall()), VOICE_MAX))
            if self.pending[key] <= 0:
                del self.pending[key]

    def voice_secs(self, uid, day):
        r = self.db.execute('SELECT voice_sec FROM goals_day WHERE uid=? AND day=?', (uid, day.isoformat())).fetchone()
        return int(r[0]) if r else 0

    def chat_count(self, uid, day, z):
        a, b = self.bounds(day, z)
        f1, f2, f3 = self.unit('wm70_room_messages', 'ts'), self.unit('wm70_dm', 'ts'), self.unit('wka_accounts', 'created')
        w = ' AND length(trim(%s))>=2 AND %s>=? AND %s<?'
        seen = {r[0] for r in self.q("SELECT text FROM wm70_room_messages WHERE sender=? AND kind='text'" + w % ('text', 'ts', 'ts'), (uid, a * f1, b * f1))}
        # private chats: not to yourself, and the other person's account must be old enough (no fresh throw-away accounts)
        old = self.wall() - self.cfg('lal_min_age_h') * 3600
        seen |= {r[0] for r in self.q('SELECT d.text FROM wm70_dm d JOIN wka_accounts t ON t.uid=d.recipient WHERE d.sender=? AND d.recipient<>d.sender'
                                      + (w % ('d.text', 'd.ts', 'd.ts')) + ' AND t.created<=?', (uid, a * f2, b * f2, old * f3))}
        return len(seen)

    @staticmethod
    def payload_ids(payload, keys=PLAYER_KEYS):
        """ids of the human players listed in a match payload (anything flagged bot / ai is left out)"""
        found = set()

        def num(x):
            if isinstance(x, bool):
                return None
            if isinstance(x, int):
                return x
            if isinstance(x, str) and x.isdigit():
                return int(x)
            return None

        def is_bot(o):
            return any(o.get(k) for k in BOT_KEYS)

        def walk(o, depth, listed):
            if depth > 6:
                return
            if isinstance(o, dict):
                bot = listed and is_bot(o)
                if listed and not bot:
                    for k in ID_KEYS:
                        n = num(o.get(k))
                        if n is not None:
                            found.add(n)
                for k, v in o.items():
                    if k in keys:
                        walk(v, depth + 1, True)
                    elif isinstance(v, (dict, list)):
                        walk(v, depth + 1, listed)
                if listed and not bot:
                    for k, v in o.items():
                        if num(k) is not None and k not in ID_KEYS and isinstance(v, (dict, list)) and not (isinstance(v, dict) and is_bot(v)):
                            found.add(num(k))
            elif isinstance(o, list):
                for x in o[:64]:
                    n = num(x) if listed else None
                    if n is not None:
                        found.add(n)
                    else:
                        walk(x, depth + 1, listed)
        walk(payload, 0, False)
        return found

    def game_count(self, uid, day, z):
        a, b = self.bounds(day, z)
        f = self.unit('wkg_matches', 'updated')
        rows = self.q('SELECT status, host, payload, created, updated FROM wkg_matches WHERE updated>=? AND updated<? ORDER BY updated DESC LIMIT 2000', (a * f, b * f))
        n, st_ok, keys = 0, self.cfg('game_status'), self.cfg('game_keys')
        need, dur = self.cfg('goals_game_min_players'), self.cfg('goals_game_min_sec')
        for status, host, payload, created, updated in rows:
            if str(status or '').lower() not in st_ok:
                continue
            if dur and secs(updated) - secs(created) < dur:       # created -> updated (no separate "started" column exists)
                continue
            try:
                players = {int(host)} if host else set()
            except Exception:
                players = set()
            if payload and str(uid) in str(payload) or uid in players:
                try:
                    players |= self.payload_ids(json.loads(payload), keys) if payload else set()
                except Exception:
                    pass
            if uid in players and len(players) >= need:
                n += 1
        return n

    def progress(self, uid, day, z, fresh=False):
        now = self.wall()
        k = (uid, day.isoformat())
        hit = self.pcache.get(k)
        if hit and not fresh and now - hit[0] < PROGRESS_TTL:
            return hit[1]
        self.flush(uid)
        v = {'voice': self.voice_secs(uid, day), 'chat': self.chat_count(uid, day, z), 'game': self.game_count(uid, day, z)}
        self.pcache[k] = (now, v)
        return v

    # ---------------------------------------------------------------- state
    def targets(self):
        return {'voice': self.cfg('lal_voice_sec'), 'chat': self.cfg('lal_chat_n'), 'game': 1}

    def week_info(self, uid, wk, today):
        days = {}
        for d, m in self.db.execute('SELECT day, mask FROM goals_day WHERE uid=? AND week=?', (uid, wk.isoformat())):
            days[d] = int(m)
        r = self.db.execute('SELECT rescued, d7 FROM goals_week WHERE uid=? AND week=?', (uid, wk.isoformat())).fetchone()
        rescued, d7 = (r[0], int(r[1])) if r else ('', 0)
        sockets = []
        for i in range(7):
            d = wk + timedelta(days=i)
            k = d.isoformat()
            if d > today:
                st = 'future'
            elif days.get(k, 0) & MASK_ALL:
                st = 'collected'
            elif rescued == k:
                st = 'rescued'
            elif d == today:
                st = 'today'
            else:
                st = 'missed'
            sockets.append({'i': i + 1, 'day': k, 'state': st, 'today': d == today})
        return days, rescued, d7, sockets

    def week_earned(self, uid, wk):
        r = self.db.execute('SELECT COALESCE(SUM(delta),0) FROM lal_ledger WHERE uid=? AND week=? AND delta>0', (uid, wk.isoformat())).fetchone()
        return int(r[0])

    def plan(self, uid, today, wk, mask, prog, d7, rescued, days):
        """what a claim would do right now: [(kind, bit, reason, wanted, granted)] with the weekly cap applied"""
        t = self.targets()
        rew, room = self.cfg('lal_goal_reward'), max(0, self.cfg('lal_week_cap') - self.week_earned(uid, wk))
        items, nm = [], mask
        for key, bit, reason in GOALS:
            if prog[key] >= t[key] and not mask & bit:
                items.append(['goal', bit, reason, rew]); nm |= bit
        if nm & MASK_ALL == MASK_ALL and not mask & MASK_BONUS:
            items.append(['goal', MASK_BONUS, 'goal_all', self.cfg('lal_all_bonus')]); nm |= MASK_BONUS
        if today == wk + timedelta(days=6) and not d7 and nm & MASK_ALL:
            if all((days.get((wk + timedelta(days=i)).isoformat(), 0) & MASK_ALL) or rescued == (wk + timedelta(days=i)).isoformat() for i in range(6)):
                items.append(['d7', 0, 'week7', self.cfg('lal_d7_bonus')])
        for it in items:
            g = min(it[3], room)
            room -= g
            it.append(g)
        return items, nm

    def view(self, uid, now, tzname):
        z, tz = self.user_tz(uid, tzname, now)
        today = self.local_day(now, z)
        wk = self.week_start(today)
        prog = self.progress(uid, today, z)
        days, rescued, d7, sockets = self.week_info(uid, wk, today)
        mask = days.get(today.isoformat(), 0)
        items, _ = self.plan(uid, today, wk, mask, prog, d7, rescued, days)
        t, rew = self.targets(), self.cfg('lal_goal_reward')
        goals = [{'id': key, 'target': t[key], 'progress': min(prog[key], t[key]), 'done': prog[key] >= t[key],
                  'claimed': bool(mask & bit), 'reward': rew} for key, bit, _ in GOALS]
        bal = self.balance(uid)
        eligible_d7 = any(i[0] == 'd7' for i in items)
        return {'ok': True, 'now': int(now), 'iso': datetime.fromtimestamp(now, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'day': today.isoformat(), 'week': wk.isoformat(), 'tz': (tz or self.cfg('lal_tz_default')), 'goals': goals,
                'bonus': {'reward': self.cfg('lal_all_bonus'), 'ready': all(g['done'] for g in goals), 'claimed': bool(mask & MASK_BONUS)},
                'd7': {'reward': self.cfg('lal_d7_bonus'), 'ready': eligible_d7, 'paid': bool(d7)},
                'sockets': sockets, 'bal': bal, 'jobran_left': 0 if rescued else 1, 'claimable': sum(i[4] for i in items),
                'week_earned': self.week_earned(uid, wk), 'week_cap': self.cfg('lal_week_cap')}

    def balance(self, uid):
        r = self.db.execute('SELECT bal FROM lal_balance WHERE uid=?', (uid,)).fetchone()
        return int(r[0]) if r else 0

    # ---------------------------------------------------------------- endpoints
    async def api_goals(self, req, uid):
        uid = int(uid)
        self.limit(uid, 'get', 40, 60)
        return self.view(uid, self.wall(), req.headers.get('X-Tz') or req.query.get('tz') or '')

    async def api_balance(self, req, uid):
        uid = int(uid)
        self.limit(uid, 'get', 40, 60)
        now = self.wall()
        z, _ = self.user_tz(uid, '', now)
        wk = self.week_start(self.local_day(now, z))
        return {'ok': True, 'bal': self.balance(uid), 'week_earned': self.week_earned(uid, wk), 'week_cap': self.cfg('lal_week_cap')}

    async def api_ping(self, req, uid):
        uid = int(uid)
        b = await self.body(req)
        code = CODE_CLEAN.sub('', b.get('code') if isinstance(b.get('code'), str) else '')[:40]
        if not code:
            raise MeError('bad_input')
        mem = self.members(code)
        if mem is None:
            raise MeError('not_ready', 503)
        if uid not in mem:
            raise MeError('not_in_room', 403)
        self.limit(uid, 'ping', 60, 60, gap=PING_MIN_GAP)
        now = self.wall()
        last = self.ping_last.get(uid)                          # one run per person, whatever the room: two rooms never add up
        add = 0.0
        if last is not None and last[0] != code and now - last[1] < PING_STALE:
            return {'ok': True, 'added': 0}                     # a ping from another room right after one in this room: ignored
        self.ping_last[uid] = (code, now)
        if last is not None and 0 < now - last[1] <= PING_STALE:
            add = min(now - last[1], PING_CAP)
        if add > 0:
            z, _ = self.user_tz(uid, '', now)
            d = self.local_day(now, z)
            key = (uid, d.isoformat(), self.week_start(d).isoformat())
            self.pending[key] = self.pending.get(key, 0.0) + add
            if self.pending[key] >= FLUSH_AT:
                self.flush(uid)
        return {'ok': True, 'added': round(add, 2)}

    async def api_claim(self, req, uid):
        uid = int(uid)
        b = await self.body(req) if (req.content_length or 0) > 0 else {}
        dev, ipk = self.device(req), self.ip(req)
        self.limit(uid, 'claim', 6, 60, gap=2.0)
        now = self.wall()
        self.age_ok(uid, now)
        z, tzname = self.user_tz(uid, req.headers.get('X-Tz') or b.get('tz') or '', now)
        eff = tzname or self.cfg('lal_tz_default')
        today = self.local_day(now, z)
        wk = self.week_start(today)
        prog = self.progress(uid, today, z, fresh=True)
        granted, capped = 0, False
        try:
            with self.db:
                self.db.execute('INSERT OR IGNORE INTO lal_balance(uid, bal, ts) VALUES(?,0,?)', (uid, int(now)))
                bdev, last_claim, last_open, open_tz = self.db.execute('SELECT dev, last_claim, last_open, open_tz FROM lal_balance WHERE uid=?', (uid,)).fetchone()
                if bdev and bdev != dev and now - last_claim < DEVICE_CHANGE_DAYS * 86400:     # the account's phone; changes after 7 days without a claim
                    raise MeError('device_mismatch', 409)
                row = self.db.execute('SELECT mask, dev, ip FROM goals_day WHERE uid=? AND day=?', (uid, today.isoformat())).fetchone()
                mask, cur_dev, cur_ip = (int(row[0]), row[1], row[2]) if row else (0, '', '')
                if cur_dev and cur_dev != dev:
                    raise MeError('device_mismatch', 409)
                if self.db.execute('SELECT 1 FROM goals_day WHERE dev=? AND day=? AND uid<>?', (dev, today.isoformat(), uid)).fetchone():
                    raise MeError('device_used', 409)
                days, rescued, d7, _ = self.week_info(uid, wk, today)
                items, nm = self.plan(uid, today, wk, mask, prog, d7, rescued, days)
                if items:
                    use_ip = cur_ip or ipk
                    if not cur_ip and self.db.execute('SELECT COUNT(DISTINCT uid) FROM goals_day WHERE ip=? AND day=? AND mask>0 AND uid<>?',
                                                      (ipk, today.isoformat(), uid)).fetchone()[0] >= self.cfg('lal_ip_day_max'):
                        raise MeError('ip_limit', 429)
                    if mask == 0 and open_tz and open_tz != eff and now - last_open < OPEN_GAP_H * 3600:
                        raise MeError('claim_too_soon', 429)       # timezone changed: no second "today" within 20 h of the last one
                    self.db.execute('INSERT INTO goals_day(uid, day, week, mask, dev, ip, ts) VALUES(?,?,?,?,?,?,?) ON CONFLICT(uid, day) DO UPDATE SET '
                                    'mask=excluded.mask, dev=excluded.dev, ip=excluded.ip, ts=excluded.ts', (uid, today.isoformat(), wk.isoformat(), nm, dev, use_ip, int(now)))
                    self.db.execute('UPDATE lal_balance SET dev=?, last_claim=?, last_open=?, open_tz=? WHERE uid=?',
                                    (dev, int(now), int(now) if mask == 0 else last_open, eff if mask == 0 else open_tz, uid))
                    bal = self.balance(uid)
                    for kind, bit, reason, want, give in items:
                        if kind == 'd7':
                            self.db.execute('INSERT INTO goals_week(uid, week, d7, ts) VALUES(?,?,1,?) ON CONFLICT(uid, week) DO UPDATE SET d7=1, ts=excluded.ts',
                                            (uid, wk.isoformat(), int(now)))
                        if give < want:
                            capped = True
                        if give > 0:
                            bal += give
                            granted += give
                            self.db.execute('UPDATE lal_balance SET bal=?, ts=? WHERE uid=?', (bal, int(now), uid))
                        self.db.execute('INSERT INTO lal_ledger(uid, delta, bal, reason, day, week, dev, ts) VALUES(?,?,?,?,?,?,?,?)',
                                        (uid, give, bal, reason if give else 'capped:' + reason, today.isoformat(), wk.isoformat(), dev, int(now)))
        except sqlite3.IntegrityError as e:
            if 'goals_day.dev' in str(e):                      # the unique (dev, day) index, nothing else
                raise MeError('device_used', 409)
            raise
        self.pcache.pop((uid, today.isoformat()), None)
        out = self.view(uid, now, '')
        out.update({'granted': granted, 'capped': capped})
        return out

    async def api_jobran(self, req, uid):
        uid = int(uid)
        b = await self.body(req)
        day = b.get('day')
        if not isinstance(day, str) or not DAY_RE.match(day):
            raise MeError('bad_input')
        try:
            d = date.fromisoformat(day)
        except Exception:
            raise MeError('bad_input')
        self.device(req)
        self.limit(uid, 'jobran', 6, 60, gap=2.0)
        now = self.wall()
        self.age_ok(uid, now)
        z, _ = self.user_tz(uid, req.headers.get('X-Tz') or b.get('tz') or '', now)
        today = self.local_day(now, z)
        wk = self.week_start(today)
        if not (wk <= d < today):
            raise MeError('day_invalid', 400)
        with self.db:
            days, rescued, _d7, _s = self.week_info(uid, wk, today)
            if rescued:
                raise MeError('jobran_used', 409)
            if days.get(d.isoformat(), 0) & MASK_ALL:
                raise MeError('day_collected', 409)
            self.db.execute('INSERT OR IGNORE INTO lal_balance(uid, bal, ts) VALUES(?,0,?)', (uid, int(now)))
            cur = self.db.execute("INSERT INTO goals_week(uid, week, rescued, ts) VALUES(?,?,?,?) ON CONFLICT(uid, week) DO UPDATE SET rescued=excluded.rescued, ts=excluded.ts "
                                  "WHERE goals_week.rescued=''", (uid, wk.isoformat(), d.isoformat(), int(now)))
            if cur.rowcount != 1:                              # lost a race: someone already used this week's jobran
                raise MeError('jobran_used', 409)
            self.db.execute('INSERT INTO lal_ledger(uid, delta, bal, reason, day, week, dev, ts) VALUES(?,?,?,?,?,?,?,?)',
                            (uid, 0, self.balance(uid), 'jobran', d.isoformat(), wk.isoformat(), '', int(now)))
        return self.view(uid, now, '')

    def routes(self, app, h):
        app.router.add_get('/api/app/goals', h(self.api_goals))
        app.router.add_post('/api/app/goals/claim', h(self.api_claim))
        app.router.add_post('/api/app/goals/jobran', h(self.api_jobran))
        app.router.add_post('/api/app/goals/ping', h(self.api_ping))
        app.router.add_get('/api/app/lal/balance', h(self.api_balance))
        print('wakhan goals: daily goals + lal (own tables, no coins)', flush=True)


def hook(shop, app, h):
    """called once by the loader in wakhan_shop.py"""
    if getattr(shop, 'goals', None) is None:
        g = Goals(shop)
        g.init()
        shop.goals = g
        g.routes(app, h)
