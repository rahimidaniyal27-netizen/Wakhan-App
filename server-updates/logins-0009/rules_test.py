# throw-away database shaped like wka_accounts (no real data): unlink rules
import asyncio, json, sqlite3
from wakhan_me import MeError
import wakhan_logins as L
db = sqlite3.connect(':memory:')
db.execute("CREATE TABLE wka_accounts (uid integer primary key, kind text not null, created integer not null, email text unique, google text unique, name text not null default '', facebook text, username text, birth text, done integer not null default 0, blocked integer not null default 0, terms integer, uname_ts integer, apple text)")
db.execute("INSERT INTO wka_accounts(uid,kind,created,email,google) VALUES(1,'email',0,'test.one@example.com','g:1')")
db.execute("INSERT INTO wka_accounts(uid,kind,created,email) VALUES(2,'email',0,'two@example.com')")
db.commit()
class S: pass
s = S(); s.db = db
lg = L.Logins(s); lg.init()
class Rq:
    def __init__(self, m, b=None): self.method, self.b = m, b
    def clone(self, **k): return self
    async def json(self): return self.b
def call(uid, b=None):
    lg.last.clear()
    try:
        return asyncio.run(lg.api(Rq('POST' if b is not None else 'GET', b), uid))
    except MeError as e:
        return 'err:' + str(e.args[0])
out = {}
v = call(1); out['view'] = [v['email'], v['google'], v['apple'], v['count']]
out['unlink_google'] = call(1, {'unlink': 'google'})['count']
out['last_email'] = call(1, {'unlink': 'email'})
out['not_linked'] = call(2, {'unlink': 'apple'})
out['bad'] = call(2, {'unlink': 'password'})
out['still_email'] = db.execute('SELECT email FROM wka_accounts WHERE uid=1').fetchone()[0] is not None
out['google_gone'] = db.execute('SELECT google FROM wka_accounts WHERE uid=1').fetchone()[0] is None
print(json.dumps(out, ensure_ascii=False))
