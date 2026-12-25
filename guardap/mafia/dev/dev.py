"""test stand: the real game server in this process, bots for the other people, real Chrome pages for some of them"""
import asyncio, json, os, sys, tempfile, random, logging, urllib.parse
sys.path.insert(0, '/home/claude/mafia/dev')
from aiohttp import web
from playwright.async_api import async_playwright
import wmafia as M
M.STALL = 1e9
WEB = os.environ.get('MF_WEB', '/home/claude/mafia/web3'); OUT = '/home/claude/mafia/out4/'; os.makedirs(OUT, exist_ok=True)
NAMES = "ارشاد|سحر|کامران|لیلا|نوید|مریم|فرهاد|زهرا|جاوید|شیرین|حامد|نازنین|بهرام|رویا|𝐒𝐚𝐦𝐢𝐫|یاسر|Zarghona Ahmadzai|میلاد|ژاله|توریالی".split('|')
HOST = """(() => { const q = %s; window.mfPlayed = []; window.mafiaHost = {v: 1, me: {uid: q.uid, name: q.name, pic: ""}, lang: q.lang, bot: "WakhanGuardBot", start: q.start, full: true, safe: {top: 0, bottom: 0}, _log: [],
 request: async (path, body) => { const r = await fetch(path, {method: body ? "POST" : "GET", headers: {"X-Init-Data": q.uid + "|" + encodeURIComponent(q.name), "Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined}); if (r.status === 401) throw new Error("auth"); if (r.status >= 500) throw new Error("server"); return r.json(); },
 ready() { window._ready = 1; }, close() { window._closed = 1; }, back(f) { window._back = f; }, share(t, u) { window._share = [t, u]; }, haptic(k) { (window._hap = window._hap || []).push(k); }}; })();"""
class Dev:
    def __init__(s): s.skew, s.err, s.bots = 0, [], set()
    async def start(s, port=0):
        async def who(req):
            a = req.headers.get('X-Init-Data', '').split('|'); return {'id': int(a[0]), 'first_name': urllib.parse.unquote(a[1])} if a[0].isdigit() else None
        async def member(c, u): return c == -100 and u != 666
        def J(o, status=200): return web.Response(text=json.dumps(o, ensure_ascii=False), content_type='application/json', status=status)
        async def pic(req):
            f = WEB + '/demo/u%d.webp' % ((int(req.match_info['uid']) - 100) // 3); return web.FileResponse(f) if os.path.isfile(f) else web.Response(status=204)
        app = web.Application(client_max_size=2 ** 20); s.dir = tempfile.mkdtemp()
        s.st = M.install(app, {'__file__': s.dir + '/web.py', '_mini_user': who, '_mini_pic': lambda u: '' if (u - 100) // 3 in (3, 10) else '/wk/mp/%d/x' % u, 'v_member': member, 'ice_servers': lambda u: [], 'J': J})
        base = s.st.clock; s.st.clock = lambda: base() + s.skew
        @web.middleware
        async def slow(req, h): return await h(req)
        app.router.add_get('/wk/mp/{uid}/{x}', pic); app.router.add_static('/m/', WEB); s.run = web.AppRunner(app, access_log=None); await s.run.setup(); site = web.TCPSite(s.run, '127.0.0.1', port); await site.start(); s.port = site._server.sockets[0].getsockname()[1]
        s.task = asyncio.create_task(s.alive()); return s
    async def alive(s):
        while True:
            now = s.st.clock()
            for r in list(s.st.rooms.values()): M.touch(r, s.bots, now)
            await asyncio.sleep(.3)
    async def stop(s): s.task.cancel(); await s.run.cleanup()
    def uid(s, i): return 100 + 3 * i
    def room(s): return next(iter(s.st.rooms.values()))
    def add(s, r, i, seat=None):      # a bot comes in and sits down
        u = s.uid(i); s.bots.add(u); e = M.join(r, u, NAMES[i], s.st.clock()); s.st.where[u] = r['code']; assert e is None, e
        if seat is not None: s.do(u, do='seat', t=seat)
        s.st.after(r)
    def do(s, u, **a): return s.st.do(s.room(), u, a)
    async def jump(s, dt):
        r = s.room(); 
        while dt > 0: s.skew += min(4, dt); dt -= 4; M.touch(r, s.bots, s.st.clock()); s.st.step(r); await asyncio.sleep(.03)
    async def to(s, *phases, limit=600):      # runs on to the start of one of these phases
        r = s.room(); n = 0
        while True:
            if r['phase'] in phases: await asyncio.sleep(.15); return r['phase']
            left = (r['until'] or 0) - s.st.clock(); t = r['g'] and r['g']['turn']; left = min(left, t['until'] - s.st.clock()) if t and r['g']['turn'] else left; await s.jump(max(.2, left + .05)); n += 1; assert n < limit, r['phase']
    def give(s, seat, role):      # this seat gets that role (swaps with whoever has it)
        g = s.room()['g']; o = g['role'].index(role); g['role'][o], g['role'][seat] = g['role'][seat], g['role'][o]
class Page:
    """one real phone"""
    @classmethod
    async def new(c, b, dev, i, w=390, h=745, lang='fa', start=None, scale=2, name=None):
        s = c(); s.dev, s.i, s.uid = dev, i, dev.uid(i); dev.bots.add(s.uid); s.ctx = await b.new_context(viewport=dict(width=w, height=h), device_scale_factor=scale, has_touch=True, permissions=['microphone']); s.p = await s.ctx.new_page(); s.er = []
        s.p.on('pageerror', lambda e: s.er.append(str(e)[:400])); s.p.on('console', lambda m: s.er.append('console ' + m.text[:300]) if m.type == 'error' and 'roles/' not in (m.location or {}).get('url', '') else None)
        await s.p.add_init_script(HOST % json.dumps(dict(uid=s.uid, name=name or NAMES[i], lang=lang, start=start or {}))); await s.p.goto('http://127.0.0.1:%d/m/index.html' % dev.port); 
        try: await s.p.wait_for_function('window._ready', timeout=12000)
        except Exception: print('NOT READY', s.er)
        return s
    async def shot(s, name, wait=.5): await s.p.wait_for_timeout(int(wait * 1000)); await s.p.screenshot(path=OUT + name + '.png')
    async def tap(s, q): await s.p.locator(q).first.click()
    async def seat(s, n): await s.p.locator('.seat[data-s="%d"] .ht' % n).click()
    async def shut(s): await s.p.mouse.click(30, 90); await s.p.wait_for_timeout(120)
    async def text(s, q): return (await s.p.locator(q).first.inner_text()).strip()
async def chrome(p, *a): return await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required', *a])
