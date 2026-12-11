"""WAKHAN — «آمار و فعالیت» (owner, 2026-12-11).  Only the person sees their own numbers.  Every number comes from
data the server already keeps; nothing is estimated:
  active days ......... wme_days(uid, day 'YYYY-MM-DD')            → streak, best streak, month calendar
  XP .................. wme_xp_log(uid, src, delta, day, ts)       → XP per day, where XP came from
  salon messages ...... wm70_room_messages(room, sender, kind, ts)
  songs played ........ plays(uid, title, ts)
  gifts ............... wm70_cinema_gifts(sender, recipient, ts) + wme_gifts
  time in salons ...... NEW: wkst_time(uid, day, code, sec) — the app adds a minute while you are in a salon
                         (the old table keeps only the last visit, so time is counted from this version on)
  GET  /api/app/me/stats       ?range=7|30|all &today=YYYY-MM-DD &tz=<minutes, like JS getTimezoneOffset>
  POST /api/app/me/stats/beat  {code, day}       once a minute while the app shows a salon
"""
import re, time
from datetime import date, datetime, timedelta, timezone

from wakhan_me import MeError

DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')
BUCKET = (('salon', r'salon|room|stay|presence|voice|listen|seat|cinema|film|watch'), ('mission', r'mission|quest|task|daily_goal'),
          ('chat', r'msg|message|chat|comment|reply'), ('gift', r'gift'), ('social', r'friend|invite|follow|social|share'),
          ('login', r'login|visit|day|streak|open'), ('ach', r'ach|badge|level|rank'))


def bucket(src):
    s = str(src or '').lower()
    for k, rx in BUCKET:
        if re.search(rx, s):
            return k
    return 'other'


def secs(ts):
    try:
        t = float(ts or 0)
    except Exception:
        return 0.0
    return t / 1000.0 if t > 1e11 else t


class Stats:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.last = {}

    def init(self):
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS wkst_time(uid INTEGER NOT NULL, day TEXT NOT NULL, code TEXT NOT NULL, sec INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(uid, day, code))')

    def q(self, sql, args=()):
        try:
            return self.db.execute(sql, args).fetchall()
        except Exception:
            return []

    # ------------------------------------------------------------ a minute in a salon
    async def api_beat(self, req, uid):
        try:
            b = await req.clone(client_max_size=2048).json()
        except Exception:
            raise MeError('bad_input')
        code, day = str((b or {}).get('code') or '')[:40], str((b or {}).get('day') or '')
        if not code or not DAY.match(day):
            raise MeError('bad_input')
        now = time.time()
        try:                                                # the phone's day must be within a day of the server's
            d = date.fromisoformat(day)
            if abs((d - datetime.now(timezone.utc).date()).days) > 1:
                raise ValueError
        except Exception:
            raise MeError('bad_input')
        last = self.last.get(uid, 0)
        if now - last < 45:                                 # at most one minute per minute, whatever the phone sends
            return {'ok': True, 'added': 0}
        add = 60
        self.last[uid] = now
        with self.db:
            self.db.execute('INSERT INTO wkst_time(uid, day, code, sec) VALUES(?,?,?,?) ON CONFLICT(uid, day, code) DO UPDATE SET sec=sec+excluded.sec',
                            (uid, day, code, add))
        return {'ok': True, 'added': add}

    # ------------------------------------------------------------ the page
    async def api_stats(self, req, uid):
        qq = req.query
        rng = qq.get('range', '7')
        rng = rng if rng in ('7', '30', 'all') else '7'
        try:
            tz = max(-840, min(840, int(qq.get('tz') or 0)))
        except Exception:
            tz = 0
        local = lambda t: datetime.fromtimestamp(secs(t) - tz * 60, timezone.utc).date()
        today = qq.get('today', '')
        try:
            today = date.fromisoformat(today) if DAY.match(today) else local(time.time())
        except Exception:
            today = local(time.time())
        if abs((today - datetime.now(timezone.utc).date()).days) > 1:
            today = local(time.time())

        # active days and streaks
        days = sorted({date.fromisoformat(r[0]) for r in self.q('SELECT day FROM wme_days WHERE uid=?', (uid,)) if DAY.match(str(r[0]))})
        dset = set(days)
        cur, d = 0, today if today in dset else today - timedelta(days=1)
        while d in dset:
            cur += 1
            d -= timedelta(days=1)
        best, run, best_end, prev = 0, 0, None, None
        for x in days:
            run = run + 1 if prev and (x - prev).days == 1 else 1
            if run > best:
                best, best_end = run, x
            prev = x

        # the period and the one before it (for the + / − next to each number)
        if rng == 'all':
            start = date(2024, 1, 1)                        # everything; the chart starts at the first active day
            pstart = pend = None
        else:
            n = int(rng)
            start = today - timedelta(days=n - 1)
            pend, pstart = start - timedelta(days=1), start - timedelta(days=n)
        first = min(start, pstart) if pstart else start
        t0 = datetime(first.year, first.month, first.day, tzinfo=timezone.utc).timestamp() + tz * 60 - 86400

        xp_rows = self.q('SELECT src, delta, day FROM wme_xp_log WHERE uid=? AND day>=?', (uid, first.isoformat()))
        tm_rows = self.q('SELECT day, code, sec FROM wkst_time WHERE uid=? AND day>=?', (uid, first.isoformat()))
        msg_rows = self.q("SELECT room, ts FROM wm70_room_messages WHERE sender=? AND kind='text' AND ts>=?", (uid, t0))   # ms or s: both pass, the day check below decides
        play_rows = self.q('SELECT title, ts FROM plays WHERE uid=?', (uid,))
        gout = self.q('SELECT ts FROM wm70_cinema_gifts WHERE sender=?', (uid,)) + self.q('SELECT ts FROM wme_gifts WHERE sender=?', (uid,))
        gin = self.q('SELECT ts FROM wm70_cinema_gifts WHERE recipient=?', (uid,)) + self.q('SELECT ts FROM wme_gifts WHERE recipient=?', (uid,))

        def within(d, a, b):
            return d is not None and a <= d <= b

        def totals(a, b):
            out = {'sec': 0, 'msgs': 0, 'plays': 0, 'gout': 0, 'gin': 0, 'xp': 0}
            for dy, code, s in tm_rows:
                if within(date.fromisoformat(dy), a, b):
                    out['sec'] += int(s or 0)
            for _, delta, dy in xp_rows:
                if DAY.match(str(dy)) and within(date.fromisoformat(dy), a, b):
                    out['xp'] += int(delta or 0)
            out['msgs'] = sum(1 for _, t in msg_rows if within(local(t), a, b))
            out['plays'] = sum(1 for _, t in play_rows if within(local(t), a, b))
            out['gout'] = sum(1 for (t,) in gout if within(local(t), a, b))
            out['gin'] = sum(1 for (t,) in gin if within(local(t), a, b))
            return out

        cur_t = totals(start, today)
        prev_t = totals(pstart, pend) if pstart else None

        # the chart: days for 7 / 30, months for «all»
        chart = []
        if rng == 'all':
            f0 = days[0] if days else today
            m = date(f0.year, f0.month, 1)
            last_m = date(today.year, today.month, 1)
            months = []
            while m <= last_m:
                months.append(m)
                m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
            months = months[-12:]
            for m in months:
                nx = date(m.year + (m.month == 12), m.month % 12 + 1, 1) - timedelta(days=1)
                t = totals(m, nx)
                chart.append({'d': m.isoformat()[:7], 'sec': t['sec'], 'xp': t['xp']})
        else:
            per = {}
            for dy, code, s in tm_rows:
                per.setdefault(dy, [0, 0])[0] += int(s or 0)
            for _, delta, dy in xp_rows:
                per.setdefault(str(dy), [0, 0])[1] += int(delta or 0)
            d = start
            while d <= today:
                v = per.get(d.isoformat(), [0, 0])
                chart.append({'d': d.isoformat(), 'sec': v[0], 'xp': v[1]})
                d += timedelta(days=1)

        # where the XP of this period came from
        src = {}
        for s, delta, dy in xp_rows:
            if DAY.match(str(dy)) and start <= date.fromisoformat(dy) <= today and int(delta or 0) > 0:
                k = bucket(s)
                src[k] = src.get(k, 0) + int(delta)

        # records (whole history)
        rec = {}
        allt = self.q('SELECT day, SUM(sec) FROM wkst_time WHERE uid=? GROUP BY day ORDER BY 2 DESC LIMIT 1', (uid,))
        if allt and allt[0][1]:
            rec['day'] = {'d': allt[0][0], 'sec': int(allt[0][1]), 'by': 'time'}
        else:
            bx = self.q('SELECT day, SUM(delta) FROM wme_xp_log WHERE uid=? GROUP BY day ORDER BY 2 DESC LIMIT 1', (uid,))
            if bx and bx[0][1]:
                rec['day'] = {'d': bx[0][0], 'xp': int(bx[0][1]), 'by': 'xp'}
        fav = self.q('SELECT code, SUM(sec) FROM wkst_time WHERE uid=? GROUP BY code ORDER BY 2 DESC LIMIT 1', (uid,))
        by = 'time'
        if not fav or not fav[0][1]:
            fav = self.q("SELECT room, COUNT(*) FROM wm70_room_messages WHERE sender=? AND kind='text' GROUP BY room ORDER BY 2 DESC LIMIT 1", (uid,))
            by = 'msgs'
        if fav and fav[0][1]:
            nm = self.q('SELECT name FROM wkc_rooms WHERE code=?', (fav[0][0],))
            rec['salon'] = {'code': fav[0][0], 'name': (nm[0][0] if nm and nm[0][0] else ''), 'n': int(fav[0][1]), 'by': by}
        song = self.q('SELECT title, COUNT(*) FROM plays WHERE uid=? AND title IS NOT NULL AND title<>"" GROUP BY title ORDER BY 2 DESC LIMIT 1', (uid,))
        if song and song[0][1] >= 2:
            rec['song'] = {'title': str(song[0][0])[:80], 'n': int(song[0][1])}
        if best:
            rec['streak'] = {'n': best, 'end': best_end.isoformat()}

        cal_from = date(today.year, today.month, 1) - timedelta(days=62)
        return {'ok': True, 'range': rng, 'today': today.isoformat(), 'since': (days[0] if rng == 'all' and days else start).isoformat(),
                'streak': {'cur': cur, 'best': best, 'total': len(days)},
                'active': [x.isoformat() for x in days if x >= cal_from],
                'now': cur_t, 'prev': prev_t, 'chart': chart, 'src': src, 'rec': rec,
                'time_since': (self.q('SELECT MIN(day) FROM wkst_time') or [[None]])[0][0]}

    def routes(self, app, h):
        r = app.router
        r.add_get('/api/app/me/stats', h(self.api_stats))
        r.add_post('/api/app/me/stats/beat', h(self.api_beat))
