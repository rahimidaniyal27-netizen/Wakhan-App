"""Rules test for wakhan_salcover (+ the salon-card hook) on a throw-away database, a fake salon and a temp folder (no real data)."""
import asyncio, base64, io, json, sqlite3, sys, tempfile, time
from pathlib import Path
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
from wakhan_me import MeError
import wakhan_salcard as SC
import wakhan_salcover as CV

db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wm70_cinema_gifts(op,room,sender,recipient,code,ts);
CREATE TABLE wka_room_rounds(id,code,answer,starts,ends);
CREATE TABLE wkg_matches(id,game,status,public,host,created,updated,version,payload);''')
TIER = {1: 'free', 2: 'premium', 3: 'royal', 4: 'free'}
OWN = {'AAAA1': 2, 'BBBB2': 3, 'CCCC3': 1}


class Salon:
    n = {'CIN': {}, 'CV': {}}
    def person(self, uid, viewer=0): return {'id': uid, 'name': 'p%d' % uid}
    def friend(self, a, b): return False
    def code_of(self, v): return str(v or '').upper()
    def need_owner(self, code, uid):
        if OWN.get(code) != int(uid): raise MeError('not_owner', 403)
    def mine_code(self, uid): return next((c for c, o in OWN.items() if o == int(uid)), None)
    def row(self, code): return {'code': code, 'name': code, 'status': 'idle', 'live': 0, 'owner': OWN[code]}
    async def api_home(self, req, uid): return {'ok': True, 'mine': None, 'followed': [self.row(c) for c in OWN], 'joined': [], 'recent': []}
    async def api_discover(self, req, uid): return web.json_response({'ok': True, 'items': [self.row('BBBB2')]})


class Me:
    async def body(self, req): return await req.json()
    def slow(self, *a): pass


class Shop:
    def __init__(self): self.db, self.me, self.n = db, Me(), {}
    def tier(self, uid): return TIER.get(int(uid), 'free')
    def staff(self, uid):
        if int(uid) != 9: raise MeError('not_allowed', 403)
    def audit(self, *a): pass


def h(fn):
    async def handler(request):
        uid = request.headers.get('X-U')
        if not uid: return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        try: out = await fn(request, int(uid))
        except MeError as e:
            st = getattr(e, 'status', None) or (e.args[1] if len(e.args) > 1 and isinstance(e.args[1], int) else 400)
            return web.json_response({'ok': False, 'err': getattr(e, 'code', None) or (e.args[0] if e.args else 'x')}, status=st)
        return web.json_response(out) if isinstance(out, dict) else out
    return handler


def jpeg(w, h, exif=False):
    try:
        from PIL import Image
    except ImportError:
        return 'data:image/jpeg;base64,' + base64.b64encode(b'\xff\xd8\xff' + b'0' * 64).decode()
    im = Image.new('RGB', (w, h), (120, 60, 200)); b = io.BytesIO()
    kw = {}
    if exif:
        ex = Image.Exif(); ex[0x010F] = 'PhoneMaker'; ex[0x0110] = 'GPS-CAM'; kw['exif'] = ex.tobytes()
    im.save(b, 'JPEG', **kw); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


async def main():
    tmp = Path(tempfile.mkdtemp())
    salon, shop = Salon(), Shop()
    app = web.Application()
    app.router.add_get('/api/app/salon/home', h(salon.api_home))
    app.router.add_get('/api/app/salon/discover', h(salon.api_discover))
    shop.salcard = SC.SalonCards(shop); shop.salcard.init()
    cv = CV.SalonCovers(shop); cv.cat_dir = tmp / 'cat'; cv.photo_dir = tmp / 'ph'; cv.cat_dir.mkdir(); cv.init()
    cv.seed([{'id': 'lion', 'grp': 'ani', 'fa': 'شیر', 'en': 'Lion'}, {'id': 'petra', 'grp': 'won', 'fa': 'پترا', 'en': 'Petra'}, {'id': 'Bad!', 'grp': 'ani'}])
    (cv.cat_dir / 'lion.jpg').write_bytes(b'\xff\xd8\xffX'); (cv.cat_dir / 't_lion.jpg').write_bytes(b'\xff\xd8\xffX')
    shop.salcover = cv
    hooked = shop.salcard.hook(app)
    cv.routes(app, h)
    R = {}
    async with TestClient(TestServer(app)) as c:
        async def post(path, uid, body):
            r = await c.post(path, json=body, headers={'X-U': str(uid)}); return r.status, await r.json()
        async def get(path, uid=None):
            r = await c.get(path, headers={'X-U': str(uid)} if uid else {}); return r.status, (await r.json() if 'json' in r.content_type else None)
        st, cov = await get('/api/app/salon/covers', 2)
        R['catalog'] = [x['id'] for x in cov['items']]
        R['tiers'] = [cov['can_set'], cov['can_photo']]
        R['free_set'] = (await post('/api/app/salon/cover', 1, {'code': 'CCCC3', 'set': 'lion'}))[1].get('err')
        R['not_owner'] = (await post('/api/app/salon/cover', 2, {'code': 'BBBB2', 'set': 'lion'}))[0]
        R['premium_set'] = (await post('/api/app/salon/cover', 2, {'code': 'AAAA1', 'set': 'lion', 'fx': .3, 'fy': .6}))[1]['cover']['u']
        R['premium_photo'] = (await post('/api/app/salon/cover', 2, {'code': 'AAAA1', 'photo': jpeg(1200, 520)}))[1].get('err')
        R['bad_shape'] = (await post('/api/app/salon/cover', 3, {'code': 'BBBB2', 'photo': jpeg(800, 800)}))[1].get('err')
        st, ph = await post('/api/app/salon/cover', 3, {'code': 'BBBB2', 'photo': jpeg(1200, 520, exif=True), 'fx': .5, 'fy': .4})
        R['royal_photo'] = [st, (ph.get('cover') or {}).get('state', ph.get('err'))]
        saved = list(cv.photo_dir.glob('p_*.jpg'))
        R['exif_gone'] = len(saved) == 1 and b'PhoneMaker' not in saved[0].read_bytes() and b'Exif' not in saved[0].read_bytes()[:200]
        R['bio'] = (await post('/api/app/salon/bio', 2, {'code': 'AAAA1', 'bio': '  شب‌های فلم‏\u0007   و شعر ' + 'x' * 80}))[1]['bio']
        R['zwnj_kept'] = '\u200c' in R['bio']
        st, home = await get('/api/app/salon/home', 4)
        rows = {x['code']: x for x in home['followed']}
        R['list_cover'] = rows['AAAA1'].get('cover', {}).get('u')
        R['list_bio_len'] = len(rows['AAAA1'].get('bio', ''))
        R['review_hidden_for_others'] = 'cover' not in rows['BBBB2']
        st, home3 = await get('/api/app/salon/home', 3)
        R['review_seen_by_owner'] = 'cover' in {x['code']: x for x in home3['followed']}['BBBB2']
        R['admin_not_staff'] = (await get('/api/app/salon/covers/admin', 4))[0]
        await post('/api/app/salon/covers/admin', 9, {'a': 'approve', 'code': 'BBBB2'})
        st, disc = await get('/api/app/salon/discover', 4)
        R['approved_visible'] = 'cover' in disc['items'][0]
        R['file_ok'] = (await c.get('/api/app/salcover/t_lion.jpg')).status
        await post('/api/app/salon/covers/admin', 9, {'a': 'off', 'id': 'lion'})
        st, home = await get('/api/app/salon/home', 4)
        R['off_falls_back'] = 'cover' not in {x['code']: x for x in home['followed']}['AAAA1']
        R['off_file'] = (await c.get('/api/app/salcover/lion.jpg')).status
        R['off_cannot_set'] = (await post('/api/app/salon/cover', 2, {'code': 'AAAA1', 'set': 'lion'}))[0]
        await post('/api/app/salon/covers/admin', 9, {'a': 'on', 'id': 'lion'})
        TIER[2] = 'free'
        st, home = await get('/api/app/salon/home', 4)
        R['tier_ended_hidden'] = 'cover' not in {x['code']: x for x in home['followed']}['AAAA1']
        TIER[2] = 'premium'
        R['clear'] = (await post('/api/app/salon/cover', 3, {'code': 'BBBB2', 'clear': True}))[1]['cover'] is None and not list(cv.photo_dir.glob('p_*.jpg'))
        R['path_trick'] = (await c.get('/api/app/salcover/..%2Fx.jpg')).status
        R['no_login'] = (await get('/api/app/salon/covers'))[0]
    R['hooked'] = hooked
    try:
        import PIL  # noqa
        pil = True
    except ImportError:
        pil = False
    E = {'tiers': [True, False], 'free_set': 'premium_required', 'not_owner': 403, 'premium_set': '/api/app/salcover/lion.jpg',
         'premium_photo': 'royal_required', 'zwnj_kept': True, 'list_cover': '/api/app/salcover/lion.jpg', 'list_bio_len': 60,
         'admin_not_staff': 403, 'file_ok': 200, 'off_falls_back': True, 'off_file': 404, 'off_cannot_set': 404,
         'tier_ended_hidden': True, 'path_trick': 404, 'no_login': 401, 'hooked': True}
    if pil:
        E.update({'bad_shape': 'photo_shape', 'royal_photo': [200, 'review'], 'exif_gone': True, 'review_hidden_for_others': True,
                  'review_seen_by_owner': True, 'approved_visible': True, 'clear': True})
    bad = {k: [R.get(k), v] for k, v in E.items() if R.get(k) != v}
    print(('RULES_OK ' if not bad else 'RULES_FAIL %s ' % json.dumps(bad, ensure_ascii=False)) + json.dumps({'pil': pil, 'catalog': len(R['catalog'])}))

asyncio.run(main())
