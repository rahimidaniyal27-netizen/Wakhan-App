"""WAKHAN — video profile background (owner, 2026-12-11).

Premium and Royal only.  The person picks 10 seconds of a video on the phone; the phone sends that piece (recorded
small, or the original file with the chosen start) in 512 KB parts.  The server makes one H.264 file (no sound,
30 fps, at most 960 px on the long side) and a poster, then checks one frame per second for nudity with NudeNet,
which runs in its own venv (/opt/wakhan-nudenet) so nothing in the app's own packages changes.  Only a clean video
is shown; anything unsure, any error and a missing checker all mean «refused» (fail closed).

  GET  /api/app/store/bgv                              my video background {v, p, on} or null, and whether my plan allows it
  POST /api/app/store/bgv/start  {size, mime}          -> {id}
  POST /api/app/store/bgv/part   {id, i, data}         data = base64, parts in order, at most 512 KB each
  POST /api/app/store/bgv/done   {id, start, dur, dim} start processing (start = second in the sent file, dim 0–0.7 darkens)
  GET  /api/app/store/bgv/status ?id=                  -> {state: working|ready|refused|failed, step}
  POST /api/app/store/bgv/use    {on}                  show / hide the video (the file is kept)
  GET  /api/app/bgv/<uid>_<ts>.mp4|jpg                 the files (public, ranges; a <video> cannot log in)
Table shop_bgv(uid, name, on, ts).  Files in /var/lib/wakhan-bgv.
"""
import asyncio, base64, json, os, re, shutil, time, uuid
from pathlib import Path

from wakhan_me import MeError

DIR = Path('/var/lib/wakhan-bgv')
CHECK = Path('/opt/wakhan-nudenet')
PART = 512 * 1024
MAX = 40 * 1024 * 1024
LEN = 10.0
PER_DAY = 12
NEED = 2                                                    # premium and up (TIER_RANK)
NAME = re.compile(r'^\d{1,12}_\d{9,12}\.(mp4|jpg)$')


class Bgv:
    def __init__(self, shop):
        self.shop, self.db = shop, shop.db
        self.jobs, self.day = {}, {}
        self.lock = asyncio.Semaphore(1)                    # one video at a time: two cores, the app comes first

    def init(self):
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS shop_bgv(uid INTEGER PRIMARY KEY, name TEXT NOT NULL, on_ INTEGER NOT NULL DEFAULT 1, ts INTEGER NOT NULL)')
        (DIR / 'tmp').mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ helpers
    def can(self, uid):
        from wakhan_shop import TIER_RANK
        return TIER_RANK.get(self.shop.tier(uid), 0) >= NEED

    def of(self, uid, plan_check=True):
        """{v, p} of a video background that is switched on (and still allowed by the plan), else None"""
        r = self.db.execute('SELECT name, on_ FROM shop_bgv WHERE uid=?', (int(uid),)).fetchone()
        if not r or not r[1] or (plan_check and not self.can(uid)):
            return None
        if not (DIR / (r[0] + '.mp4')).is_file():
            return None
        return {'v': '/api/app/bgv/%s.mp4' % r[0], 'p': '/api/app/bgv/%s.jpg' % r[0]}

    @staticmethod
    async def body(req, limit=900_000):
        try:
            b = await req.clone(client_max_size=limit).json()
        except Exception:
            raise MeError('bad_input')
        if not isinstance(b, dict):
            raise MeError('bad_input')
        return b

    def job(self, uid, jid):
        j = self.jobs.get(str(jid or ''))
        if not j or j['uid'] != uid:
            raise MeError('not_found', 404)
        return j

    def sweep(self):
        now = time.time()
        for k, j in list(self.jobs.items()):
            if now - j['ts'] > 1800:
                shutil.rmtree(j['dir'], ignore_errors=True)
                self.jobs.pop(k, None)

    # ------------------------------------------------------------ api
    async def api_get(self, req, uid):
        r = self.db.execute('SELECT name, on_ FROM shop_bgv WHERE uid=?', (uid,)).fetchone()
        mine = {'v': '/api/app/bgv/%s.mp4' % r[0], 'p': '/api/app/bgv/%s.jpg' % r[0], 'on': bool(r[1])} if r and (DIR / (r[0] + '.mp4')).is_file() else None
        return {'ok': True, 'bg': mine, 'can': self.can(uid), 'len': LEN}

    async def api_start(self, req, uid):
        b = await self.body(req, 4096)
        if not self.can(uid):
            raise MeError('tier_needed', 403)
        size = b.get('size')
        if type(size) is not int or not 1000 <= size <= MAX:
            raise MeError('too_big' if type(size) is int and size > MAX else 'bad_input')
        d = time.strftime('%Y%m%d')
        n = self.day.get((uid, d), 0)
        if n >= PER_DAY:
            raise MeError('too_many', 429)
        self.sweep()
        for k, j in list(self.jobs.items()):                # one upload per person at a time
            if j['uid'] == uid and j['state'] in ('upload', 'working'):
                if j['state'] == 'working':
                    raise MeError('busy', 409)
                shutil.rmtree(j['dir'], ignore_errors=True)
                self.jobs.pop(k, None)
        jid = uuid.uuid4().hex[:16]
        jd = DIR / 'tmp' / jid
        jd.mkdir(parents=True, exist_ok=True)
        self.jobs[jid] = {'uid': uid, 'dir': jd, 'size': size, 'got': 0, 'i': 0, 'state': 'upload', 'step': 'upload', 'ts': time.time()}
        self.day[(uid, d)] = n + 1
        return {'ok': True, 'id': jid, 'part': PART}

    async def api_part(self, req, uid):
        b = await self.body(req)
        j = self.job(uid, b.get('id'))
        if j['state'] != 'upload':
            raise MeError('bad_input')
        i = b.get('i')
        if type(i) is not int or i != j['i']:
            raise MeError('bad_order', 409)
        try:
            raw = base64.b64decode(str(b.get('data') or ''), validate=True)
        except Exception:
            raise MeError('bad_input')
        if not raw or len(raw) > PART or j['got'] + len(raw) > j['size']:
            raise MeError('bad_input')
        with open(j['dir'] / 'in', 'ab') as f:
            f.write(raw)
        j['got'] += len(raw)
        j['i'] += 1
        j['ts'] = time.time()
        return {'ok': True, 'got': j['got']}

    async def api_done(self, req, uid):
        b = await self.body(req, 4096)
        j = self.job(uid, b.get('id'))
        if j['state'] != 'upload' or j['got'] != j['size']:
            raise MeError('bad_input')
        if not self.can(uid):
            raise MeError('tier_needed', 403)
        try:
            start = max(0.0, min(3600.0, float(b.get('start') or 0)))
            dur = max(2.0, min(LEN, float(b.get('dur') or LEN)))
            dim = max(0.0, min(0.7, float(b.get('dim') or 0)))
        except Exception:
            raise MeError('bad_input')
        j.update(state='working', step='prepare', ts=time.time())
        asyncio.get_event_loop().create_task(self.work(j, start, dur, dim))
        return {'ok': True}

    async def api_status(self, req, uid):
        j = self.job(uid, req.query.get('id'))
        out = {'ok': True, 'state': j['state'], 'step': j['step']}
        if j['state'] == 'ready':
            out['bg'] = self.of(uid, False)
        return out

    async def api_use(self, req, uid):
        b = await self.body(req, 4096)
        on = b.get('on')
        if type(on) is not bool:
            raise MeError('bad_input')
        if on and not self.can(uid):
            raise MeError('tier_needed', 403)
        with self.db:
            n = self.db.execute('UPDATE shop_bgv SET on_=?, ts=? WHERE uid=?', (1 if on else 0, int(time.time()), uid)).rowcount
        if on and not n:
            raise MeError('not_found', 404)
        return {'ok': True, 'on': on}

    async def file(self, req):
        from aiohttp import web
        name = req.match_info.get('name', '')
        p = DIR / name
        if not NAME.match(name) or not p.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(p, headers={'Content-Type': 'video/mp4' if name.endswith('.mp4') else 'image/jpeg',
                                            'Cache-Control': 'public, max-age=2592000, immutable', 'X-Content-Type-Options': 'nosniff'})

    # ------------------------------------------------------------ the work
    @staticmethod
    async def run(args, timeout):
        p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            out, err = await asyncio.wait_for(p.communicate(), timeout)
        except asyncio.TimeoutError:
            p.kill()
            await p.wait()
            raise RuntimeError('timeout')
        if p.returncode != 0:
            raise RuntimeError((err or b'')[-300:].decode('utf-8', 'replace'))
        return out.decode('utf-8', 'replace')

    async def work(self, j, start, dur, dim=0.0):
        d, uid = j['dir'], j['uid']
        try:
            async with self.lock:
                j['step'] = 'prepare'
                info = json.loads(await self.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                                  'stream=width,height:format=duration', '-of', 'json', str(d / 'in')], 30))
                if not info.get('streams'):
                    raise ValueError('no video')
                total = float((info.get('format') or {}).get('duration') or 0)
                if total and start >= total:
                    start = max(0.0, total - dur)
                vf = "scale='if(gte(iw,ih),min(960,iw),-2)':'if(gte(iw,ih),-2,min(960,ih))',fps=30,format=yuv420p"
                if dim > 0.01:
                    vf += ",lutyuv=y='val*%.2f'" % (1 - dim)
                await self.run(['nice', '-n', '10', 'ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', '%.2f' % start, '-i', str(d / 'in'),
                                '-t', '%.2f' % dur, '-map', '0:v:0', '-an', '-sn', '-dn', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast',
                                '-crf', '27', '-profile:v', 'high', '-movflags', '+faststart', '-threads', '2', str(d / 'out.mp4')], 180)
                await self.run(['nice', '-n', '10', 'ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', '0.4', '-i', str(d / 'out.mp4'),
                                '-frames:v', '1', '-vf', 'scale=640:-2', '-q:v', '4', str(d / 'poster.jpg')], 60)
                j['step'] = 'check'
                (d / 'f').mkdir(exist_ok=True)
                await self.run(['nice', '-n', '10', 'ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(d / 'out.mp4'),
                                '-vf', 'fps=1.5,scale=640:-2', '-q:v', '3', str(d / 'f' / 'f%02d.jpg')], 90)
                shutil.copy(d / 'poster.jpg', d / 'f' / 'poster.jpg')
                py = CHECK / 'venv' / 'bin' / 'python'
                if not py.is_file():
                    raise ValueError('checker missing')
                res = json.loads((await self.run(['nice', '-n', '10', str(py), str(CHECK / 'check.py'), str(d / 'f')], 150)).strip().splitlines()[-1])
                if not res.get('ok') or not res.get('n'):
                    raise ValueError('checker failed')
                if res.get('bad'):
                    j.update(state='refused', step='refused')
                    return
                name = '%d_%d' % (uid, int(time.time()))
                shutil.move(str(d / 'out.mp4'), str(DIR / (name + '.mp4')))
                shutil.move(str(d / 'poster.jpg'), str(DIR / (name + '.jpg')))
                old = self.db.execute('SELECT name FROM shop_bgv WHERE uid=?', (uid,)).fetchone()
                with self.db:
                    self.db.execute('INSERT INTO shop_bgv(uid, name, on_, ts) VALUES(?,?,1,?) ON CONFLICT(uid) DO UPDATE SET name=excluded.name, on_=1, ts=excluded.ts',
                                    (uid, name, int(time.time())))
                if old and old[0] != name:
                    for ext in ('.mp4', '.jpg'):
                        try:
                            (DIR / (old[0] + ext)).unlink()
                        except Exception:
                            pass
                j.update(state='ready', step='ready')
        except Exception as e:
            j.update(state='failed', step='failed', why=str(e)[:200])
        finally:
            j['ts'] = time.time()
            for x in ('in', 'out.mp4', 'poster.jpg'):
                try:
                    (d / x).unlink()
                except Exception:
                    pass
            shutil.rmtree(d / 'f', ignore_errors=True)

    def routes(self, app, h):
        r = app.router
        r.add_get('/api/app/store/bgv', h(self.api_get))
        r.add_post('/api/app/store/bgv/start', h(self.api_start))
        r.add_post('/api/app/store/bgv/part', h(self.api_part))
        r.add_post('/api/app/store/bgv/done', h(self.api_done))
        r.add_get('/api/app/store/bgv/status', h(self.api_status))
        r.add_post('/api/app/store/bgv/use', h(self.api_use))
        r.add_get('/api/app/bgv/{name}', self.file)
