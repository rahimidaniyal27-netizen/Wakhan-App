# throw-away database (no real data): the export holds only the person's rows and never a secret column
import asyncio, json, sqlite3
from wakhan_me import MeError
import wakhan_export as X
db = sqlite3.connect(':memory:')
for sql in ("CREATE TABLE wka_accounts(uid integer primary key, kind text, created integer, email text, google text, name text, facebook text, username text, birth text, done integer, blocked integer, terms integer, uname_ts integer, apple text)",
            "CREATE TABLE wka_sessions(sid text, uid integer, ts integer, seen integer, agent text)",
            "CREATE TABLE wme_profile(uid integer, bio text, ts integer)",
            "CREATE TABLE wm70_friends(a integer, b integer, requester integer, state text, ts integer)",
            "CREATE TABLE bk_prefs(uid integer, notify integer, pin text, pin_fail integer, pin_lock integer, ts integer)",
            "CREATE TABLE wme_privacy(uid integer, data text, ts integer)"):
    db.execute(sql)
db.execute("INSERT INTO wka_accounts VALUES(1,'email',100,'me@example.com','g:1','Me',NULL,'me',NULL,1,0,1,0,NULL)")
db.execute("INSERT INTO wka_accounts VALUES(2,'email',100,'other@example.com',NULL,'Other',NULL,'other',NULL,1,0,1,0,NULL)")
db.execute("INSERT INTO wka_sessions VALUES('SECRETSID',1,1,2,'Android')"); db.execute("INSERT INTO wka_sessions VALUES('OTHERSID',2,1,2,'iPhone')")
db.execute("INSERT INTO wme_profile VALUES(1,'my bio',1)"); db.execute("INSERT INTO wme_profile VALUES(2,'their bio',1)")
db.execute("INSERT INTO wm70_friends VALUES(1,3,1,'ok',1)"); db.execute("INSERT INTO wm70_friends VALUES(4,1,4,'ok',1)"); db.execute("INSERT INTO wm70_friends VALUES(2,3,2,'ok',1)")
db.execute("INSERT INTO bk_prefs VALUES(1,1,'PINHASH',0,0,1)")
db.execute("INSERT INTO wme_privacy VALUES(1,'{\"friends\":\"none\"}',1)")
class S: pass
s = S(); s.db = db
x = X.Export(s); x.init()
raw = x.build(1).decode(); d = json.loads(raw)
out = {'account': [d['account'].get('username'), d['account'].get('google_linked'), 'google' in d['account']],
       'sessions_no_sid': 'sid' not in d['devices']['wka_sessions']['rows'][0] and 'SECRETSID' not in raw,
       'only_me': 'their bio' not in raw and 'OTHERSID' not in raw and 'other@example.com' not in raw,
       'friends_both_sides': len(d['friends']['wm70_friends']['rows']),
       'pin_never': 'PINHASH' not in raw, 'privacy_json': d['settings']['wme_privacy']['rows'][0]['data'],
       'unknown_tables_skipped': 'music' in d and d['music'] == {}}
class Rq: pass
r = asyncio.run(x.api(Rq(), 1)); tok = r['url'].split('t=')[1]
out['link'] = [r['url'].startswith('https://music.kabulcafe.uk/api/app/me/export/file?t='), len(tok), r['bytes'] > 100]
try:
    asyncio.run(x.api(Rq(), 1)); out['rate'] = 'no'
except MeError as e:
    out['rate'] = str(e.args[0])
out['single_use'] = [tok in x.links, x.links.pop(tok, None) is not None, tok in x.links]
print(json.dumps(out, ensure_ascii=False))
