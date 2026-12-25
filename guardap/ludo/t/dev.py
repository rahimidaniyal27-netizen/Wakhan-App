"""the port on a stand-in of the guard: invented people and groups, signed in by a header"""
import asyncio, os, sqlite3, sys, time, json, tempfile
from types import SimpleNamespace as NS
from aiohttp import web
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.dont_write_bytecode = True
import wludo
DBF = tempfile.mktemp(suffix='.db', dir=H)
def db(): c = sqlite3.connect(DBF); c.row_factory = sqlite3.Row; return c
PEOPLE = {1: 'ارشاد', 2: 'سحر', 3: 'کامران', 4: 'لیلا', 5: 'ناشناس', 6: 'Bob <b>'}
with db() as c:
    c.executescript('''create table groups(chat_id integer primary key, title text); create table xp(chat_id integer, user_id integer, xp int, msgs int, name text);
create table pchats(id text, cid int, owner int, ts int, closed int default 0); create table pcmem(id text, uid int, name text, ts int, seen int);''')
    c.execute("insert into groups values(-1001234567, 'گروپ دوستان')"); c.execute("insert into groups values(-1009999999, 'گروپ دیگر')")
    for u in (1, 2, 3, 4): c.execute("insert into xp values(-1001234567,?,1,1,?)", (u, PEOPLE[u]))
    c.execute("insert into xp values(-1009999999,5,1,1,'ناشناس')"); c.execute("insert into pchats values('aaaaaaaaaaaa',-1001234567,1,1,0)")
    for u in (1, 2): c.execute("insert into pcmem values('aaaaaaaaaaaa',?,?,1,0)", (u, PEOPLE[u]))
SENT = []
class Bot:
    async def send_message(self, uid, text, **k): SENT.append((uid, text, k['reply_markup'].inline_keyboard[0][0].url if k.get('reply_markup') else ''))
B = NS(db=db, BOT=Bot(), ME={'username': 'WakhanGuardBot'})
async def user(req):
    u = int(req.headers.get('X-Init-Data') or 0)
    if u not in PEOPLE: raise web.HTTPUnauthorized(text='init')
    return {'id': u, 'first_name': PEOPLE[u]}
async def v_member(cid, uid): await asyncio.sleep(0); return (cid == -1001234567 and uid in (1, 2, 3, 4, 6)) or (cid == -1009999999 and uid == 5)
W = {'B': B, '_mini_user': user, '_mini_pic': lambda u: '/wk/mp/%d/x' % u if u < 5 else '', 'v_member': v_member, 'ice_servers': lambda u: [], 'RATE': {}}
async def pic(req): return web.FileResponse('/home/claude/ludo/dev/faces/%s.webp' % req.match_info['u'])
async def _sent(r): return web.json_response(SENT)
async def _v(r): return web.Response(text=wludo.version())
async def _p(r): return web.FileResponse(H + '/parent.html')
@web.middleware
async def seen(req, handler):
    try: r = await handler(req)
    except web.HTTPException as e: print(e.status, req.path_qs, flush=True); raise
    if r.status >= 400: print(r.status, req.method, req.path_qs, str(getattr(r, 'text', ''))[:80], flush=True)
    return r
def make():
    app = web.Application(middlewares=[seen]); app['g'] = wludo.install(app, W, DBF + '.ludo'); app.router.add_get('/wk/mp/{u}/x', pic)
    async def setstate(req):
        b = await req.json(); g = app['g']; l = g.load(b['id']); exec(b['code'], dict(l=l, s=l.get('state'), g=g)); l['version'] += 1; g.persist(l); g.db.commit(); return web.json_response({'ok': True})
    app.router.add_post('/t/set', setstate); app.router.add_get('/t/sent', _sent); app.router.add_get('/t/v', _v); app.router.add_get('/', _p)
    async def done(a):
        for f in (DBF, DBF + '.ludo', DBF + '.ludo-wal', DBF + '.ludo-shm'):
            if os.path.exists(f): os.remove(f)
    app.on_cleanup.append(done); return app
if __name__ == '__main__': web.run_app(make(), host='127.0.0.1', port=int(sys.argv[1]), print=None)
