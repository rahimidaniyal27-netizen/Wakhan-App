# throw-away aiohttp app with stand-ins shaped like the real music routes, sign-in, tiers and CONTROL; no real data.
# Runs from a temporary folder: songs it makes go to <that folder>/data/wklib and are deleted at the end.
import asyncio, json, os, shutil, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
from aiohttp import web, FormData
from aiohttp.test_utils import TestClient, TestServer
from wakhan_me import MeError
import wakhan_library as L

CHECKS = []


def ok(name, cond, extra=''):
    CHECKS.append(name)
    if not cond:
        raise AssertionError('%s %s' % (name, extra))


def auth(fn):
    async def w(req):
        u = req.headers.get('X-U')
        if not u:
            return web.json_response({'ok': False, 'err': 'auth'}, status=401)
        req['u'] = {'id': int(u)}
        return await fn(req)
    return w


class Me:
    def __init__(self, n):
        self.n = n

    def J(self, v, s=200):
        return web.json_response(v, status=s)

    def handler(self, fn):
        async def run(req):
            try:
                return self.J(await fn(req, int(req['u']['id'])))
            except MeError as e:
                return self.J({'ok': False, 'err': e.code if hasattr(e, 'code') else str(e.args[0])}, getattr(e, 'status', 400) or 400)
        return self.n['auth'](run)


class Tiers:
    t = {}

    def tier(self, uid):
        return {'tier': self.t.get(uid, 'free')}


class Ctl:
    def __init__(self):
        self.audits = []

    def guard(self, *a): return None
    def person(self, *a): return {}
    def target(self, x): return int(x)
    def audit(self, *a): self.audits.append(a)

    def handler(self, fn, perm):
        async def run(req):
            u = int(req.headers.get('X-U', '0'))
            if u != 1:
                return web.json_response({'ok': False, 'err': 'forbidden'}, status=403)
            b = {}
            if req.method == 'POST':
                b = await req.json()
            return web.json_response(await fn(req, u, b))
        return run

    async def api_me(self, req):
        return web.json_response({'ok': True})


def music_routes(app):
    items = [{'id': 'au.1', 'provider': 'audius', 'title': 'A'}, {'id': 'sc.x', 'provider': 'soundcloud', 'title': 'S'},
             {'id': 'yt.y', 'provider': 'youtube', 'title': 'Y'}]

    def add(method, path, fn):
        async def route(req):
            r = web.json_response(await fn(req))
            r.headers['Cache-Control'] = 'no-store'
            return r
        app.router.add_route(method, '/api/app/music' + path, auth(route))

    async def chart(req): return {'ok': True, 'items': list(items), 'updated': 1}
    async def search(req): return {'ok': True, 'items': list(items)}
    async def resolve(req): return {'ok': True, 'item': {'id': req.query.get('id'), 'provider': 'audius', 'old': True}}
    async def listen(req): return {'ok': True, 'old': True}
    async def start(req): return {'ok': True, 'old': True}
    add('GET', '/chart', chart); add('GET', '/recommendations', chart); add('GET', '/search', search)
    add('GET', '/resolve', resolve); add('POST', '/listen', listen); add('GET', '/audio-start', start)


def make_media(d):
    song, short, cover = d / 'song.wav', d / 'short.wav', d / 'cover.png'
    run = lambda *a: subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', *a], check=True)
    run('-f', 'lavfi', '-i', 'sine=frequency=440:duration=40', str(song))
    run('-f', 'lavfi', '-i', 'sine=frequency=440:duration=5', str(short))
    run('-f', 'lavfi', '-i', 'color=c=purple:s=900x700', '-frames:v', '1', str(cover))
    return song, short, cover


async def main():
    work = Path(tempfile.mkdtemp(prefix='wklib-test-'))
    L.ROOT = work / 'wklib'
    song, short, cover = make_media(work)
    n = {'auth': auth, 'WKT_TIERS': Tiers()}
    me = Me(n)

    class Shop: pass
    shop = Shop(); shop.db = sqlite3.connect(':memory:'); shop.n = n; shop.me = me
    app = web.Application()
    ctl = Ctl()
    app.router.add_get('/api/ctl/me', ctl.api_me)
    music_routes(app)
    lib = L.Library(shop); lib.init(); lib.routes(app, me.handler)
    cl = TestClient(TestServer(app)); await cl.start_server()
    U = lambda u: {'X-U': str(u)}
    try:
        async def j(method, path, u=5, **kw):
            r = await cl.request(method, path, headers=U(u), **kw)
            return r.status, await r.json()

        def form(rights='1', audio=song, title='شب‌های کابل', with_cover=True):
            f = FormData()
            f.add_field('title', title); f.add_field('artist', 'ارشاد'); f.add_field('genre', 'pop'); f.add_field('rights', rights)
            f.add_field('audio', open(audio, 'rb'), filename='a.wav', content_type='audio/wav')
            if with_cover:
                f.add_field('cover', open(cover, 'rb'), filename='c.png', content_type='image/png')
            return f

        s, d = await j('GET', '/api/app/music/chart')
        ok('chart_no_soundcloud', s == 200 and [i['id'] for i in d['items']] == ['au.1', 'yt.y'], d)
        s, d = await j('GET', '/api/app/music/recommendations')
        ok('recs_no_soundcloud', all(i['provider'] != 'soundcloud' for i in d['items']))
        r = await cl.get('/api/app/music/chart')
        ok('chart_needs_signin', r.status == 401)
        s, d = await j('POST', '/api/app/library/upload', data=form(rights='0'))
        ok('rights_needed', d.get('err') == 'rights_needed', d)
        ok('rights_no_leftover', not any((L.ROOT / 'tmp').iterdir()))
        s, d = await j('POST', '/api/app/library/upload', data=form())
        ok('upload_ok', d.get('ok') and d['state'] == 'processing', d)
        tid = d['id']
        s, d = await j('POST', '/api/app/library/upload', u=6, data=form(audio=short, title='کوتاه', with_cover=False))
        short_id = d['id']
        for _ in range(120):
            s, d = await j('GET', '/api/app/library/mine')
            if d['tracks'] and d['tracks'][0]['state'] != 'processing':
                break
            await asyncio.sleep(0.25)
        t = d['tracks'][0]
        ok('prepared_pending', t['state'] == 'pending' and t['duration'] == 40 and t['cover'], t)
        ok('mine_counts', d['counts'] == {'songs': 0, 'plays': 0, 'pending': 1}, d['counts'])
        m4a = L.ROOT / 'a' / (tid + '.m4a')
        head = m4a.read_bytes()[:4096]
        ok('faststart', head.find(b'moov') != -1 and (head.find(b'mdat') == -1 or head.find(b'moov') < head.find(b'mdat')))
        ok('tmp_cleaned', not any(p.name.startswith(tid) for p in (L.ROOT / 'tmp').iterdir()))
        for _ in range(80):
            s, d6 = await j('GET', '/api/app/library/mine', u=6)
            if d6['tracks'][0]['state'] != 'processing':
                break
            await asyncio.sleep(0.25)
        ok('too_short_refused', d6['tracks'][0]['state'] == 'failed' and d6['tracks'][0]['reason'] == 'too_short', d6['tracks'][0])
        s, d = await j('GET', '/api/app/music/resolve?id=' + tid)
        ok('pending_not_playable', d.get('ok') is False)
        s, d = await j('GET', '/api/app/music/search?q=کابل')
        ok('pending_not_in_search', all(i['id'] != tid for i in d['items']))
        s, d = await j('GET', '/api/ctlx/library', u=5)
        ok('team_only', s == 403)
        s, d = await j('GET', '/api/ctlx/library', u=1)
        ok('team_list', [i['id'] for i in d['items']] == [tid] and d['counts'].get('pending') == 1, d)
        r = await cl.get('/' + d['items'][0]['preview'].split('/', 3)[3])
        ok('team_preview', r.status == 200)
        s, d = await j('POST', '/api/ctlx/library/decide', u=1, json={'id': tid, 'ok': False, 'reason': ''})
        ok('reject_needs_reason', d.get('err') == 'reason_needed', d)
        s, d = await j('POST', '/api/ctlx/library/decide', u=1, json={'id': tid, 'ok': True})
        ok('approve', d.get('state') == 'approved' and ctl.audits and ctl.audits[-1][1] == 'library_ok', d)
        s, d = await j('GET', '/api/app/library/new')
        ok('new_row', [i['id'] for i in d['items']] == [tid] and 'stream' not in d['items'][0])
        s, d = await j('GET', '/api/app/music/search?q=کابل')
        ok('search_first', d['items'][0]['id'] == tid and all(i['provider'] != 'soundcloud' for i in d['items']), d)
        s, d = await j('GET', '/api/app/music/resolve?id=' + tid)
        it = d['item']
        ok('resolve_free', it['provider'] == 'wakhan' and it['stream'] and it['download'] is None and it['attribution'] == '', it)
        path = '/' + it['stream'].split('/', 3)[3]
        r = await cl.get(path, headers={'Range': 'bytes=0-99'})
        ok('stream_range', r.status == 206 and len(await r.read()) == 100)
        r = await cl.get(path.split('?')[0] + '?l=x.y')
        ok('stream_bad_lease', r.status == 403)
        r = await cl.get(path.replace('/a/', '/dl/'))
        ok('play_lease_not_download', r.status == 403)
        Tiers.t[7] = 'royal'
        s, d = await j('GET', '/api/app/music/resolve?id=' + tid, u=7)
        dl = '/' + d['item']['download'].split('/', 3)[3]
        r = await cl.get(dl)
        ok('royal_download', r.status == 200 and 'attachment' in r.headers.get('Content-Disposition', '') and len(await r.read()) == m4a.stat().st_size)
        Tiers.t[7] = 'premium'
        r = await cl.get(dl)
        ok('royal_checked_again', r.status == 403)
        s, d = await j('POST', '/api/app/music/listen', json={'id': tid, 'seconds': 30})
        s, d2 = await j('POST', '/api/app/music/listen', json={'id': tid, 'seconds': 30})
        s, d3 = await j('POST', '/api/app/music/listen', u=9, json={'id': tid, 'seconds': 30})
        ok('plays_once_a_day', d['recorded'] and not d2['recorded'] and d3['recorded'] and lib.get(tid)['plays'] == 2)
        s, d = await j('POST', '/api/app/music/listen', json={'id': 'au.1'})
        ok('listen_passes_on', d.get('old') is True)
        s, d = await j('GET', '/api/app/music/resolve?id=sc.abc')
        ok('soundcloud_resolve_off', s == 404 and d['err'] == 'track_unavailable')
        s, d = await j('GET', '/api/app/music/audio-start?id=sc.abc')
        ok('soundcloud_audio_off', s == 404)
        s, d = await j('GET', '/api/app/music/resolve?id=au.1')
        ok('resolve_passes_on', d['item'].get('old') is True)
        r = await cl.get('/api/app/library/c/%s.jpg' % tid)
        ok('cover', r.status == 200 and (await r.read())[:2] == b'\xff\xd8')
        s, d = await j('POST', '/api/app/library/remove', u=6, json={'id': tid})
        ok('remove_not_mine', s == 404)
        s, d = await j('POST', '/api/app/library/remove', json={'id': tid})
        ok('remove_mine', d.get('ok') and not m4a.exists())
        s, d = await j('GET', '/api/app/music/resolve?id=' + tid)
        ok('removed_gone', d.get('ok') is False)
        for i in range(3):
            await j('POST', '/api/app/library/upload', u=8, data=form(audio=short, title='x%d' % i, with_cover=False))
            await asyncio.sleep(0)
        busy = lib.db.execute("SELECT count(*) FROM wkl_tracks WHERE uid=8 AND state IN ('processing','pending')").fetchone()[0]
        if busy >= 3:
            s, d = await j('POST', '/api/app/library/upload', u=8, data=form(audio=short, with_cover=False))
            ok('pending_limit', d.get('err') == 'too_many_pending', d)
        print('RULES_OK %d checks · wrapped %s' % (len(CHECKS), ','.join(lib.wrapped)))
    except AssertionError as e:
        print('RULES_FAIL after %d: %s' % (len(CHECKS), str(e)[:300]))
    finally:
        await cl.close()
        shutil.rmtree(work, ignore_errors=True)


asyncio.run(main())
