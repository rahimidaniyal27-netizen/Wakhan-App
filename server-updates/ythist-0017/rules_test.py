"""Rules test for wakhan_ytfeed on a throw-away database, a fake salon, a fake archive and a fake YouTube API (no real data,
no network)."""
import asyncio, json, re, sqlite3, time
from urllib.parse import urlparse, parse_qs
from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
from wakhan_me import MeError
import wakhan_ytfeed as YF

NOW = [int(time.time())]
YF.clock = lambda: NOW[0]
now = NOW[0]
db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wkm_settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE ythist(uid integer, vid text, title text, ch text, ts integer);''')
db.execute("INSERT INTO wkm_settings VALUES('youtube_api_key','TESTKEY_abcdefghijklmnop')")
V = lambda i: ('V%010d' % i)
# user 5 likes channel «Kabul Music» (3 plays); user 8 (friend of 5) and 9 watched V0000000100 and V0000000101
for i, ch in ((1, 'Kabul Music'), (2, 'Kabul Music'), (3, 'Kabul Music'), (4, 'Pamir Films')):
    db.execute('INSERT INTO ythist VALUES(5,?,?,?,?)', (V(i), 'watched %d' % i, ch, now - i * 3600))
db.execute('INSERT INTO ythist VALUES(8,?,?,?,?)', (V(100), 'friend pick', 'Other Ch', now - 7200))
db.execute('INSERT INTO ythist VALUES(9,?,?,?,?)', (V(100), 'friend pick', 'Other Ch', now - 7200))
db.execute('INSERT INTO ythist VALUES(9,?,?,?,?)', (V(101), 'old one', 'Other Ch', now - 40 * 86400))
db.commit()
CALLS = []
CH = {'@kabulmusic': ('UCkabulmusic00000000000a', 'Kabul Music'), '@pamirfilms': ('UCpamirfilms00000000000b', 'Pamir Films')}
UPLOADS = {'UUkabulmusic00000000000a': [V(i) for i in (1, 10, 11, 12, 13)], 'UUpamirfilms00000000000b': [V(i) for i in (20, 21, 22)]}
def chname(v):
    n = int(v[1:])
    return ('UCkabulmusic00000000000a', 'Kabul Music') if n < 20 or n in (1, 2, 3) else ('UCpamirfilms00000000000b', 'Pamir Films') if n < 100 else ('UCother', 'Other Ch')
async def fetch(url):
    u = urlparse(url); q = {k: v[0] for k, v in parse_qs(u.query).items()}; m = u.path.rsplit('/', 1)[-1]
    CALLS.append((m, q))
    assert q.get('key') == 'TESTKEY_abcdefghijklmnop'
    if m == 'channels':
        h = CH.get(q.get('forHandle', '').lower())
        return {'items': [{'id': h[0], 'snippet': {'title': h[1]}}]} if h else {'items': []}
    if m == 'playlistItems':
        return {'items': [{'contentDetails': {'videoId': v}} for v in UPLOADS.get(q['playlistId'], [])]}
    if m == 'videos':
        out = []
        for v in q['id'].split(','):
            cid, cn = chname(v)
            out.append({'id': v, 'snippet': {'channelId': cid, 'channelTitle': cn, 'title': 'title ' + v, 'publishedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now - 86400)),
                                             'liveBroadcastContent': 'none'}, 'contentDetails': {'duration': 'PT1H2M3S'}, 'statistics': {'viewCount': '1234'}})
        return {'items': out}
    if m == 'search':
        return {'items': [{'id': {'videoId': V(200 + i)}} for i in range(3)]}
    raise AssertionError(m)

HALLS = {'OPEN1': (1, 'all'), 'CLOS2': (2, 'closed'), 'FRND3': (3, 'friends'), 'APPR5': (4, 'all'), 'BAN66': (6, 'all'), 'SCLD7': (7, 'all')}
class Hall:
    def info(self, code, viewer=None):
        h = HALLS.get(code); return {'owner_id': h[0], 'enter': h[1], 'configured': True, 'name': 'n' + code} if h else None
    def banned(self, owner, uid, kind): return owner == 6
class Salon:
    hall = Hall()
    n = {'CIN': {'r:OPEN1': {'playing': True, 'vid': V(300), 'title': 'open vid', 'ch': 'c', 'provider': 'youtube'},
                 'r:CLOS2': {'playing': True, 'vid': V(301), 'title': 'closed vid', 'provider': 'youtube'},
                 'r:FRND3': {'playing': True, 'vid': V(302), 'title': 'friends vid', 'provider': 'youtube'},
                 'r:APPR5': {'playing': True, 'vid': V(303), 'title': 'approval vid', 'provider': 'youtube'},
                 'r:BAN66': {'playing': True, 'vid': V(304), 'title': 'banned vid', 'provider': 'youtube'},
                 'r:SCLD7': {'playing': True, 'vid': 'sc:12345', 'title': 'music', 'provider': 'soundcloud'},
                 'r:IDLE9': {'playing': False, 'vid': V(305)}}}
    def friend(self, a, b): return {int(a), int(b)} == {5, 8}
    def room_ok(self, code): return code in HALLS
    def row(self, code, uid, info=None): return {'code': code, 'name': 'n' + code, 'live': {'OPEN1': 3, 'APPR5': 7}.get(code, 1)}
class Door:
    def lock_of(self, code, uid, info):
        return {'CLOS2': 'invite', 'FRND3': 'friends', 'APPR5': 'approval'}.get(code)
class Me:
    def __init__(self): self.slowed = []
    def slow(self, uid, k, n, t): self.slowed.append(k)
    async def body(self, req): return await req.json()
class Shop:
    def staff(self, uid):
        if int(uid) != 1: raise MeError('not_staff', 403)
    def audit(self, *a): self.audits.append(a)

class Archive:
    def card(self, tid): return None
    async def api_yt_search(self, req, uid): return {'ok': True, 'items': [{'id': 'yt-dlp'}], 'old': True}

def h(fn):
    async def handler(req):
        try:
            r = await fn(req, int(req.headers.get('X-Uid', '5')))
        except MeError as e:
            return web.json_response({'ok': False, 'e': e.code}, status=getattr(e, 'status', 400))
        return r if isinstance(r, web.StreamResponse) else web.json_response(r)
    return handler

fails, n = [], 0
def ok(c, w):
    global n
    n += 1
    if not c: fails.append(w)

async def main():
    sh = Shop(); sh.db = db; sh.me = Me(); sh.audits = []
    sh.salcard = type('SC', (), {'salon': Salon()})(); sh.saldoor = Door()
    F = YF.YouTubeFeed(sh); F.init(); F.fetch = fetch
    F.loop = lambda: asyncio.sleep(0)              # no background loop in the test
    app = web.Application()
    F.routes(app, h)
    arch = Archive()
    app.router.add_get('/api/app/cinema/yt/search', h(arch.api_yt_search))
    cl = TestClient(TestServer(app)); await cl.start_server()
    G = lambda p, uid=5: cl.get(p, headers={'X-Uid': str(uid)})
    ok(F.hooked, 'search hooked at startup')
    j = await (await G('/api/app/cinema/yt/search?q=Kabul')).json()
    ok(not j.get('old') and [x['id'] for x in j['items']] == [V(200), V(201), V(202)], 'search goes the official way (%s)' % j)
    ok(j['items'][0]['dur'] == 3723 and j['items'][0]['views'] == 1234 and j['items'][0]['title'] == 'title ' + V(200), 'details come with it')
    s1 = F.spent('search')
    j = await (await G('/api/app/cinema/yt/search?q=kabul')).json()
    ok(F.spent('search') == s1 and len(j['items']) == 3, 'same search is shared and kept')
    db.execute("UPDATE wkyt_quota SET n=95 WHERE kind='search'"); db.commit()
    j = await (await G('/api/app/cinema/yt/search?q=new thing')).json()
    ok(j.get('limit') and j['items'] == [], 'daily guard keeps the last 5 searches')
    # channels: staff only
    r = await cl.post('/api/app/cinema/yt/channels/admin', json={'add': '@kabulmusic', 'cat': 'music'}, headers={'X-Uid': '5'})
    ok(r.status == 403, 'channels: staff only')
    for hd, c in (('@kabulmusic', 'music'), ('pamirfilms', 'doc')):
        j = await (await cl.post('/api/app/cinema/yt/channels/admin', json={'add': hd, 'cat': c}, headers={'X-Uid': '1'})).json()
    ok(len(j['items']) == 2 and j['key'] is True and 'TESTKEY' not in json.dumps(j), 'channels added by handle; key never shown')
    db.execute("INSERT INTO wkyt_videos(vid,ch,title,cat,pub,fetched) VALUES('Vold0000001','x','old','music',0,?)", (now - 31 * 86400,)); db.commit()
    done = await F.refresh()
    ok(done == 2, 'refresh reads both channels (%s)' % done)
    ok(db.execute("SELECT COUNT(*) FROM wkyt_videos WHERE cat='music'").fetchone()[0] == 5 and db.execute("SELECT COUNT(*) FROM wkyt_videos WHERE cat='doc'").fetchone()[0] == 3, 'uploads stored with their kind')
    ok(db.execute("SELECT COUNT(*) FROM wkyt_videos WHERE vid='Vold0000001'").fetchone()[0] == 0, 'data older than 30 days dropped')
    ok(db.execute("SELECT COUNT(*) FROM wkyt_videos WHERE vid=?", (V(100),)).fetchone()[0] == 1 and db.execute("SELECT COUNT(*) FROM wkyt_videos WHERE vid=?", (V(101),)).fetchone()[0] == 0,
       'videos watched in Wakhan (last 30 days only) get their details')
    # for you
    j = await (await G('/api/app/cinema/yt/foryou?cat=all&seed=1&page=0')).json()
    ids = [x['id'] for x in j['items']]
    ok(V(1) not in ids, 'already watched is left out')
    ok(ids[0] in (V(10), V(11), V(12), V(13), V(100)), 'liked channel / friend first (%s)' % ids[:3])
    ok(all(x['why'] for x in j['items'] if x['ch'] == 'Kabul Music') and any((x['why'] or {}).get('kind') == 'n' for x in j['items']), 'cards say why')
    ok(any(x['id'] == V(100) and (x['why'] or {}).get('kind') == 'salon' for x in j['items']), 'friend watched -> «watched in salons»')
    a = [x['id'] for x in (await (await G('/api/app/cinema/yt/foryou?cat=all&seed=7&page=0')).json())['items']]
    b = [x['id'] for x in (await (await G('/api/app/cinema/yt/foryou?cat=all&seed=99&page=0')).json())['items']]
    c = [x['id'] for x in (await (await G('/api/app/cinema/yt/foryou?cat=all&seed=7&page=0')).json())['items']]
    ok(a == c and (a != b or a != ids), 'same seed same mix, new seed new mix')
    j9 = [x['id'] for x in (await (await G('/api/app/cinema/yt/foryou?cat=all&seed=1&page=0', 9)).json())['items']]
    ok(j9 != ids, 'a different person gets a different list')
    jd = (await (await G('/api/app/cinema/yt/foryou?cat=doc&seed=1&page=0')).json())['items']
    ok(jd and all(x['ch'] == 'Pamir Films' for x in jd), 'kind filter')
    # now in salons
    j = await (await G('/api/app/salon/now')).json()
    codes = [x['code'] for x in j['items']]
    ok(codes == ['APPR5', 'OPEN1'], 'now: public + approval only, most people first (%s)' % codes)
    ok(j['items'][0].get('lock') == 'approval' and j['items'][1]['video']['id'] == V(300) and j['items'][1]['video']['thumb'].startswith('https://i.ytimg.com/'), 'now: lock + video')
    # my YouTube history (part 9)
    P = lambda path, body, uid=5: cl.post(path, json=body, headers={'X-Uid': str(uid)})
    j = await (await G('/api/app/cinema/yt/history')).json()
    ok(j['ok'] and not j['paused'] and [x['vid'] for x in j['items']] == [V(1), V(2), V(3), V(4)], 'history: mine, newest first (%s)' % [x['vid'] for x in j['items']])
    j = await (await G('/api/app/cinema/yt/history', 9)).json()
    ok([x['vid'] for x in j['items']] == [V(100)], 'history: only the last 30 days, only my own')
    await P('/api/app/cinema/yt/history/remove', {'vid': V(2)})
    j = await (await G('/api/app/cinema/yt/history')).json()
    ok(V(2) not in [x['vid'] for x in j['items']], 'remove one')
    r = await P('/api/app/cinema/yt/history/remove', {'vid': 'bad'})
    ok(r.status == 400, 'remove: bad input refused')
    j = await (await P('/api/app/cinema/yt/history/pause', {'on': True})).json()
    ok(j['paused'], 'pause on')
    NOW[0] += 60
    db.execute('INSERT INTO ythist VALUES(5,?,?,?,?)', (V(13), 'while paused', 'Kabul Music', NOW[0])); db.commit()
    j = await (await G('/api/app/cinema/yt/history')).json()
    ok(j['paused'] and V(13) not in [x['vid'] for x in j['items']] and not db.execute('SELECT 1 FROM ythist WHERE uid=5 AND vid=?', (V(13),)).fetchone(), 'paused: nothing new is kept')
    db.execute('INSERT INTO ythist VALUES(9,?,?,?,?)', (V(12), 'x', 'Kabul Music', NOW[0] - 10)); db.execute('INSERT INTO wkyt_pause VALUES(9, ?)', (NOW[0] - 100,)); db.commit()
    F.purge()
    ok(not db.execute('SELECT 1 FROM ythist WHERE uid=9 AND vid=?', (V(12),)).fetchone(), 'hourly purge for paused people')
    j = await (await P('/api/app/cinema/yt/history/pause', {'on': False})).json()
    ok(j['paused'] is False, 'pause off')
    await P('/api/app/cinema/yt/history/remove', {'all': True})
    ok(not db.execute('SELECT 1 FROM ythist WHERE uid=5').fetchone() and db.execute('SELECT COUNT(*) FROM ythist WHERE uid!=5').fetchone()[0] > 0, 'clear all: only mine')
    db.execute("DELETE FROM wkm_settings"); db.commit()
    j = await (await G('/api/app/cinema/yt/search?q=brand new')).json()
    ok(j['ok'] and j.get('limit'), 'no key: empty, not broken')
    await cl.close()
    print('wakhan youtube: rules', flush=True)

asyncio.run(main())
print(('RULES_OK ' if not fails else 'RULES_FAIL ') + json.dumps({'n': n, 'fails': fails}, ensure_ascii=False))
