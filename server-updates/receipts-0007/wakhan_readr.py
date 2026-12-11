"""WAKHAN — «خوانده شد» switch for private chats (owner, 2026-12-11; allowed to sit on top of native_chat.py
without changing that file).  If either person of a private chat turned «خوانده شد» off, the sender sees the grey
«delivered» ticks instead of the blue «read» ticks.  Groups, unread counts and everything else stay as they are.
  table wkr_receipts(uid PRIMARY KEY, off)
  GET  /api/app/me/receipts            → {ok, on}
  POST /api/app/me/receipts {on: bool} → {ok, on}
"""
from wakhan_me import MeError


class ReadReceipts:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.hooked, self.ns, self.off = False, None, set()

    def init(self):
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS wkr_receipts(uid INTEGER PRIMARY KEY, off INTEGER NOT NULL DEFAULT 0)')
        self.off = {int(r[0]) for r in self.db.execute('SELECT uid FROM wkr_receipts WHERE off=1')}

    def is_off(self, uid):
        try:
            return int(uid) in self.off
        except Exception:
            return False

    def chat(self, ns):
        for get in (lambda: ns['WM_CHAT2'], lambda: self.shop.n['WM_CHAT2']):
            try:
                c = get()
                if c is not None:
                    return c
            except Exception:
                pass
        return None

    def hook(self, ns):
        if self.hooked:
            return True
        chat = self.chat(ns)
        if chat is None or not callable(getattr(chat, 'status', None)):
            return False
        if getattr(chat.status, '_wk_receipts', False):
            self.hooked = True
            return True
        old = chat.status
        me = self

        def status(c, row):
            v = old(c, row)
            try:
                if v == 'read' and c.get('kind') == 'dm' and (me.is_off(c.get('uid')) or me.is_off(c.get('id'))):
                    return 'delivered'
            except Exception:
                pass
            return v
        status._wk_receipts = True
        chat.status = status
        self.hooked = True
        print('wakhan receipts: private-chat read ticks follow the «خوانده شد» switch', flush=True)
        return True

    async def api(self, req, uid):
        if not self.hooked:
            self.hook(self.ns)
        if req.method == 'POST':
            try:
                b = await req.clone(client_max_size=1024).json()
            except Exception:
                raise MeError('bad_input')
            if not isinstance(b, dict) or set(b) != {'on'} or type(b['on']) is not bool:
                raise MeError('bad_input')
            with self.db:
                self.db.execute('INSERT INTO wkr_receipts(uid, off) VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET off=excluded.off', (int(uid), 0 if b['on'] else 1))
            if b['on']:
                self.off.discard(int(uid))
            else:
                self.off.add(int(uid))
        return {'ok': True, 'on': not self.is_off(uid), 'held': self.hooked}

    def routes(self, app, h):
        n = getattr(self.shop, 'n', None)
        if not (isinstance(n, dict) and 'WM_CHAT2' in n):
            try:
                n = app.get('wakhan_namespace') or n
            except Exception:
                pass
        self.ns = n
        if not self.hook(n):
            async def later(_app):
                self.hook(self.ns)
            try:
                app.on_startup.append(later)
            except Exception:
                pass
        r = app.router
        r.add_get('/api/app/me/receipts', h(self.api))
        r.add_post('/api/app/me/receipts', h(self.api))
