"""how much of the processor many games cost: N matches of four on a database of a realistic size; every phone holds one poll and sends its heartbeat like the page does"""
import asyncio, os, sys, time, json, random, subprocess, resource
import aiohttp
H = os.path.dirname(os.path.abspath(__file__)); PORT = 8794; U = 'http://127.0.0.1:%d/wk/api/s/lg' % PORT; M = int(sys.argv[1]) if len(sys.argv) > 1 else 15; N = M * 4
if os.environ.get('SRV'):
    sys.path.insert(0, H); import dev, sqlite3
    dev.PEOPLE.update({u: 'P%d' % u for u in range(1000, 1000 + N)})
    with dev.db() as c:
        c.executemany("insert or ignore into groups values(?,?)", [(-1002000000 - g, 'G%d' % g) for g in range(40)]); c.execute('create unique index if not exists xpk on xp(chat_id,user_id)'); random.seed(1)
        c.executemany("insert or ignore into xp values(?,?,1,1,'x')", [(-1002000000 - random.randrange(40), random.randrange(10 ** 6, 10 ** 7)) for _ in range(120000)]); c.executemany("insert or ignore into xp values(?,?,1,1,'x')", [(-1002000000 - (u % 5), u) for u in range(1000, 1000 + N)])
        c.executemany("insert into pchats values(?,?,?,?,0)", [('%012x' % i, -1002000000, 5000 + i, 1) for i in range(1500)]); c.executemany("insert into pcmem values(?,?,?,1,0)", [('%012x' % i, 5000 + i + k, 'n') for i in range(1500) for k in range(2)])
    from aiohttp import web
    async def cpu(r): x = resource.getrusage(resource.RUSAGE_SELF); return web.json_response([x.ru_utime + x.ru_stime, x.ru_maxrss])
    a = dev.make(); a.router.add_get('/t/cpu', cpu)
    if os.environ.get('PROF'):
        import cProfile, pstats; pr = cProfile.Profile(); pr.enable()
    web.run_app(a, host='127.0.0.1', port=PORT, print=None)
    if os.environ.get('PROF'): pr.disable(); sys.stdout = sys.__stdout__; pstats.Stats(pr, stream=open(H + '/prof.txt', 'w')).sort_stats('cumulative').print_stats(60)
    sys.exit()
async def main():
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=0)) as s:
        lat = []
        async def rq(u, p, b=None):
            t = time.perf_counter()
            async with s.request('POST' if b is not None else 'GET', U + p, json=b, headers={'X-Init-Data': str(u)}) as r: v = await r.json()
            if 'sock?' not in p: lat.append(time.perf_counter() - t)
            return v
        stop = time.time() + 40; moves = [0]
        async def person(u, mid, inst):
            tk = await rq(u, '/socket', {'instance': inst}); k = await rq(u, '/sock', {'ticket': tk['ticket']}); sid = k['sid']; cur = {'v': None}
            async def pull():
                a = 0
                while time.time() < stop:
                    r = await rq(u, '/sock?sid=%s&a=%d' % (sid, a))
                    for q, m in r.get('m') or []:
                        a = q
                        if m.get('type') == 'snapshot': cur['v'] = m['data']
                    if not r.get('ok') or r.get('closed'): return
            async def beat():
                await rq(u, '/sock', {'sid': sid, 'send': [{'type': 'watch', 'match': mid}]})
                while time.time() < stop: await rq(u, '/sock', {'sid': sid, 'send': [{'type': 'heartbeat'}]}); await asyncio.sleep(2)
            async def play():
                while time.time() < stop:
                    v = cur['v']; await asyncio.sleep(random.uniform(.5, 1.2))
                    if not v or not v.get('state') or v['state'].get('turn') != v.get('seat') or v['status'] != 'active': continue
                    st = v['state']; act = {'type': 'roll'} if st['phase'] == 'roll' else {'type': 'move', 'token': (st.get('moves') or st.get('legal') or [0])[0]}
                    r = await rq(u, '/%s/action' % mid, dict(instance=inst, action_id='%032x' % random.getrandbits(128), expected_version=v['version'], action=act)); moves[0] += bool(r.get('ok'))
            await asyncio.gather(pull(), beat(), play())
        P = []
        for g in range(M):
            four = [1000 + g * 4 + i for i in range(4)]; I = ['%032x' % random.getrandbits(128) for _ in four]
            r = await rq(four[0], '/create', dict(instance=I[0], action_id='%032x' % random.getrandbits(128), game='ludo', public=True)); mid = r['id']; t = await rq(four[0], '/%s/link' % mid, dict(instance=I[0], action_id='%032x' % random.getrandbits(128)))
            for u, i in list(zip(four, I))[1:]: r = await rq(u, '/join_link', dict(instance=i, action_id='%032x' % random.getrandbits(128), token=t['token']))
            v = await rq(four[0], '/' + mid + '?instance=' + I[0]); r = await rq(four[0], '/%s/action' % mid, dict(instance=I[0], action_id='%032x' % random.getrandbits(128), expected_version=v['version'], action={'type': 'start'})); r.get('ok') or print('start', r); P += [(u, mid, i) for u, i in zip(four, I)]
        lat.clear(); c0 = await (await s.get('http://127.0.0.1:%d/t/cpu' % PORT)).json(); t0 = time.time(); R = await asyncio.gather(*(person(*p) for p in P), return_exceptions=True); bad = [r for r in R if isinstance(r, Exception)]
        c1 = await (await s.get('http://127.0.0.1:%d/t/cpu' % PORT)).json(); lat.sort(); print('%d games, %d people: %.1f %% of one core, memory %d MB, moves %d, answers: middle %.0f ms, 95%% %.0f ms, slowest %.0f ms, errors %d' % (M, N, (c1[0] - c0[0]) / (time.time() - t0) * 100, c1[1] // 1024, moves[0], lat[len(lat) // 2] * 1000, lat[int(len(lat) * .95)] * 1000, lat[-1] * 1000, len(bad)), bad[:2])
if not os.environ.get('SRV'):
    srv = subprocess.Popen([sys.executable, os.path.abspath(__file__), str(M)], env=dict(os.environ, SRV='1'), stdout=open(H + '/load.log', 'w'), stderr=subprocess.STDOUT); time.sleep(5)
    try: asyncio.run(main())
    finally: srv.send_signal(2); srv.wait()
    print(open(H + '/load.log').read()[-600:])
