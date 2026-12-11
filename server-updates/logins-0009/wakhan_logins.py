"""WAKHAN — «روش‌های ورود»: see every sign-in method of my account and take one off (owner, 2026-12-11).
Linking (and changing the e-mail) keeps using the existing, verified flows: /api/app/email/send + /verify with the
session key (a 6-digit code to the NEW address; attach() then replaces the address and refuses one that belongs to
another account), and the Google / Apple link steps.  Nothing here can sign anyone in.
  GET  /api/app/me/logins                  → {ok, email:'er•••@x', google, apple, facebook, count}
  POST /api/app/me/logins {unlink: method} → same; refuses the last method ('last'), unknown or not-linked methods
"""
import time

from wakhan_me import MeError

METHODS = ('email', 'google', 'apple', 'facebook')


def mask(email):
    email = str(email or '')
    if '@' not in email:
        return ''
    n, d = email.split('@', 1)
    return n[:2] + '•••@' + d


class Logins:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.last = {}

    def init(self):
        pass

    def cols(self):
        return [r[1] for r in self.db.execute('PRAGMA table_info(wka_accounts)')]

    def row(self, uid):
        have = [m for m in METHODS if m in self.cols()]
        r = self.db.execute('SELECT %s FROM wka_accounts WHERE uid=?' % ','.join(have), (int(uid),)).fetchone()
        v = dict(zip(have, r)) if r else {}
        return {m: (str(v.get(m) or '').strip() or None) for m in METHODS}

    def view(self, uid):
        v = self.row(uid)
        return {'ok': True, 'email': mask(v['email']) if v['email'] else '', 'google': bool(v['google']), 'apple': bool(v['apple']),
                'facebook': bool(v['facebook']), 'count': sum(1 for m in METHODS if v[m])}

    async def api(self, req, uid):
        if req.method == 'POST':
            try:
                b = await req.clone(client_max_size=1024).json()
            except Exception:
                raise MeError('bad_input')
            if not isinstance(b, dict) or set(b) != {'unlink'} or b['unlink'] not in METHODS:
                raise MeError('bad_input')
            now = time.time()
            if now - self.last.get(int(uid), 0) < 3:
                raise MeError('rate', 429)
            self.last[int(uid)] = now
            m = b['unlink']
            if m not in self.cols():
                raise MeError('bad_input')
            with self.db:                                   # checked and written in one step: never the last method
                v = self.row(uid)
                if not v[m]:
                    raise MeError('not_linked')
                if sum(1 for k in METHODS if v[k]) < 2:
                    raise MeError('last')
                self.db.execute('UPDATE wka_accounts SET %s=NULL WHERE uid=?' % m, (int(uid),))
        return self.view(uid)

    def routes(self, app, h):
        r = app.router
        r.add_get('/api/app/me/logins', h(self.api))
        r.add_post('/api/app/me/logins', h(self.api))
