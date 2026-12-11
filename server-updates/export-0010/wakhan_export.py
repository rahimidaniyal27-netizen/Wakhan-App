"""WAKHAN — «یک نسخه از داده‌هایم» (owner, 2026-12-11).  Only the person's own rows; no keys, session ids, push
tokens, PINs, payment proofs, file paths or staff/audit tables.
  POST /api/app/me/export                 → {ok, url, bytes}   (a one-time link, 10 minutes, then gone)
  GET  /api/app/me/export/file?t=<token>  → wakhan-data-YYYY-MM-DD.json (no session needed; the token is the key)
"""
import json, re, secrets, time
from datetime import datetime

from wakhan_me import MeError

BASE = 'https://music.kabulcafe.uk'
SECRET = re.compile(r'(^|_)(sid|token|proof|salt|digest|pin|nonce|path|file|key|payload|invoice|secret|hash|client_key|request_key|photo_url)($|_)', re.I)
LIMIT = 5000
# section → [(table, where-column(s), note)]
PLAN = {
    'profile': [('wm70_profiles', 'uid'), ('wme_profile', 'uid'), ('wme_ids', 'uid'), ('wka_public_ids', 'uid')],
    'settings': [('wme_privacy', 'uid'), ('wka_notification_preferences', 'uid'), ('wka_presence_preferences', 'uid'), ('wkq_quiet', 'uid'),
                 ('wkr_receipts', 'uid'), ('wkp_salon_inv', 'uid'), ('wkchat_settings', 'uid'), ('wkt_theme', 'uid')],
    'friends': [('wm70_friends', ('a', 'b')), ('wme_follows', ('follower', 'target')), ('wm70_blocks', 'actor'), ('soc_restrict', 'uid'),
                ('soc_mute', 'uid'), ('soc_fav', 'uid')],
    'gifts': [('wme_gifts', ('sender', 'recipient')), ('wm70_cinema_gifts', ('sender', 'recipient')), ('wme_showcase', 'uid')],
    'progress': [('wme_xp', 'uid'), ('wme_xp_log', 'uid'), ('wme_days', 'uid'), ('wme_achievements', 'uid'), ('wme_missions_done', 'uid'),
                 ('msn_checkin', 'uid'), ('lvl_claims', 'uid'), ('wkst_time', 'uid')],
    'closet': [('shop_owned', 'uid'), ('shop_deco', 'uid'), ('shop_ent', 'uid'), ('shop_bgv', 'uid'), ('wme_closet', 'uid'), ('wme_bg', 'uid')],
    'membership': [('wkt_subs', 'uid'), ('wm_coin_accounts', 'uid'), ('wks_history', 'uid')],
    'music': [('favs', 'uid'), ('phist', 'uid'), ('plays', 'uid'), ('searches', 'uid'), ('ythist', 'uid'), ('wkm_uploads', 'uid')],
    'salons': [('wks_members', 'uid'), ('wks_roles', 'uid'), ('rooms', 'owner'), ('wkc_rooms', 'owner'), ('wm51_halls', 'uid')],
    'devices': [('wka_sessions', 'uid')],
    'messages_sent': [('wkchat_messages', 'sender'), ('wm70_dm', 'sender')],
}


class Export:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.links, self.last = {}, {}

    def init(self):
        pass

    def tables(self):
        return {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def rows(self, table, where, uid):
        cols = [r[1] for r in self.db.execute('PRAGMA table_info("%s")' % table)]
        keep = [c for c in cols if not SECRET.search(c)]
        whs = where if isinstance(where, tuple) else (where,)
        whs = [w for w in whs if w in cols]
        if not keep or not whs:
            return None
        sql = 'SELECT %s FROM "%s" WHERE %s LIMIT %d' % (','.join('"%s"' % c for c in keep), table, ' OR '.join('"%s"=?' % w for w in whs), LIMIT + 1)
        got = self.db.execute(sql, tuple(int(uid) for _ in whs)).fetchall()
        out = [dict(zip(keep, r)) for r in got[:LIMIT]]
        for d in out:                                    # JSON text columns stay readable
            for k, v in list(d.items()):
                if isinstance(v, (bytes, bytearray)):
                    d[k] = None
                elif isinstance(v, str) and v[:1] in '{[':
                    try:
                        d[k] = json.loads(v)
                    except Exception:
                        pass
        return {'rows': out, 'more': len(got) > LIMIT}

    def account(self, uid):
        cols = [r[1] for r in self.db.execute('PRAGMA table_info(wka_accounts)')]
        r = self.db.execute('SELECT * FROM wka_accounts WHERE uid=?', (int(uid),)).fetchone()
        if not r:
            return {}
        v = dict(zip(cols, r))
        out = {k: v.get(k) for k in ('uid', 'created', 'email', 'name', 'username', 'birth') if k in v}
        for k in ('google', 'apple', 'facebook'):
            if k in v:
                out[k + '_linked'] = bool(v.get(k))
        return out

    def build(self, uid):
        have = self.tables()
        data = {'app': 'WAKHAN', 'exported_at': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), 'uid': int(uid),
                'note': 'Your own data only. Keys, session ids, PINs and payment proofs are never included.',
                'account': self.account(uid) if 'wka_accounts' in have else {}}
        for sec, items in PLAN.items():
            part = {}
            for table, where in items:
                if table not in have:
                    continue
                try:
                    got = self.rows(table, where, uid)
                except Exception:
                    got = None
                if got and got['rows']:
                    part[table] = got
            data[sec] = part
        return json.dumps(data, ensure_ascii=False, indent=1, default=str).encode()

    async def api(self, req, uid):
        now = time.time()
        if now - self.last.get(int(uid), 0) < 60:
            raise MeError('wait', 429)
        self.last[int(uid)] = now
        for t, v in list(self.links.items()):
            if v[2] < now:
                self.links.pop(t, None)
        body = self.build(uid)
        if len(body) > 25 * 1024 * 1024:
            raise MeError('too_big')
        tok = secrets.token_urlsafe(24)
        self.links[tok] = (int(uid), body, now + 600)
        return {'ok': True, 'url': BASE + '/api/app/me/export/file?t=' + tok, 'bytes': len(body)}

    async def file(self, req):
        from aiohttp import web
        tok = req.query.get('t', '')
        v = self.links.pop(tok, None) if re.fullmatch(r'[A-Za-z0-9_-]{32}', tok or '') else None
        if not v or v[2] < time.time():
            return web.Response(status=404, text='This link has expired. Make a new one in Wakhan › Settings › My account.')
        name = 'wakhan-data-%s.json' % datetime.utcnow().strftime('%Y-%m-%d')
        return web.Response(body=v[1], content_type='application/json', charset='utf-8',
                            headers={'Content-Disposition': 'attachment; filename="%s"' % name, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})

    def routes(self, app, h):
        r = app.router
        r.add_post('/api/app/me/export', h(self.api))
        r.add_get('/api/app/me/export/file', self.file)
