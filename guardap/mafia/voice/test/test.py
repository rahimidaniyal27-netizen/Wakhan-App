"""Run:  /home/claude/rig/venv/bin/python test.py [all|main|mutations|sixteen]"""
import asyncio, math, os, struct, sys, tempfile, time, wave
import aiohttp
from playwright.async_api import async_playwright
import server

PORT = 8951
BASE = f'http://127.0.0.1:{PORT}'
UIDS = [101, 102, 103, 104, 105]
FREQ = {101: 500, 102: 800, 103: 1100, 104: 1400, 105: 1700}
DELAY = 0.25          # one-way signal delay, like long polling over a mobile network
SLOW = 0.35           # for the speaker change: 2 x 350 ms alone is the whole 700 ms budget
ARGS = ['--no-sandbox', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
        '--autoplay-policy=no-user-gesture-required', '--disable-features=WebRtcHideLocalIpsWithMdns']

class Failed(Exception): pass
def check(cond, msg):
    if not cond: raise Failed(msg)

def tone(path, freq):
    rate = 48000
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(14000 * math.sin(2 * math.pi * freq * i / rate))
                      if (i % 12000) < 9600 else 0) for i in range(rate * 4)))   # bursts, so noise suppression keeps it

async def launch(p, wav):
    return await p.chromium.launch(executable_path='/usr/bin/google-chrome',
                                   args=ARGS + [f'--use-file-for-fake-audio-capture={wav}'])

async def ctl(**kw):
    async with aiohttp.ClientSession() as s:
        async with s.post(BASE + '/ctl', json=kw) as r:
            return await r.json()

def plan_for(talk, nxt, uids, room='day'):
    return {'talk': talk, 'next': nxt, 'all': uids, 'room': room}

class Table:
    def __init__(self, pages, brk=''):
        self.pages, self.brk, self.plan = pages, brk, None     # pages: {uid: page}
    async def open(self, uid):
        pg = self.pages[uid]
        await pg.goto(f'{BASE}/?me={uid}&brk={self.brk}')
        await pg.wait_for_function('window.ready === true')
        await pg.click('#go')                                  # a real tap: unlock() + mic(true)
    async def start(self, delay=DELAY, rules=()):
        await asyncio.gather(*(pg.goto('about:blank') for pg in self.pages.values()))
        await ctl(reset=True)
        await ctl(delay=delay, rules=list(rules))
        await asyncio.gather(*(self.open(u) for u in self.pages))
        await asyncio.gather(*(pg.wait_for_function("T.state && T.state.mic === 'on'") for pg in self.pages.values()))
    async def set(self, plan, only=None):
        self.plan = plan
        await asyncio.gather(*(self.pages[u].evaluate('p => v.plan(p)', plan) for u in (only or self.pages)))
    async def connected(self, speaker, listeners, timeout=20):
        for u in listeners:
            if u == speaker: continue
            try:
                await self.pages[u].wait_for_function(f"T.state.peers['{speaker}'] === 'on'", timeout=timeout * 1000)
            except Exception:
                raise Failed(f'{u} never connected to {speaker}: {await self.pages[u].evaluate("T.state")}')
    async def listen(self, ms=700, who=None):
        who = list(who or self.pages)
        res = await asyncio.gather(*(self.pages[u].evaluate(f'listen({ms})') for u in who))
        return dict(zip(who, res))
    async def only(self, speakers, ms=700, who=None, layers=('wire', 'played')):
        """every listener gets exactly the speakers (except himself), each at his own tone"""
        res = await self.listen(ms, who)
        for u, r in res.items():
            for layer in layers:
                expect = {str(s) for s in speakers if s != u}
                got = set(r[layer])
                if got != expect:
                    print('DIAG listener', u, await self.pages[u].evaluate('diag()'), flush=True)
                    for sp in speakers: print('DIAG speaker', sp, await self.pages[sp].evaluate('diag()'), flush=True)
                check(got == expect, f'listener {u} {layer}: hears {sorted(got)} expected {sorted(expect)}')
                for s, m in r[layer].items():
                    check(abs(m['freq'] - FREQ[int(s)]) < 60, f'listener {u}: {s} at {m["freq"]} Hz, expected {FREQ[int(s)]}')
        return res
    async def heard_within(self, speaker, listeners, timeout_s):
        """seconds until every listener plays the speaker's tone"""
        t0 = time.time() * 1000
        res = await asyncio.gather(*(self.pages[u].evaluate(f'waitHeard({speaker},{FREQ[speaker]},{timeout_s*1000})')
                                     for u in listeners if u != speaker))
        check(all(res), f'{speaker} not heard within {timeout_s}s by {[u for u, r in zip([x for x in listeners if x != speaker], res) if not r]}')
        return (max(res) - t0) / 1000
    async def switch(self, speaker, nxt, limit_ms):
        listeners = [u for u in self.pages if u != speaker]
        plan = plan_for([speaker], [nxt], list(self.pages))
        t0 = time.time() * 1000
        waits = [asyncio.create_task(self.pages[u].evaluate(f'waitHeard({speaker},{FREQ[speaker]},6000)')) for u in listeners]
        await self.set(plan)
        res = await asyncio.gather(*waits)
        if not all(res):
            bad = [u for u, r in zip(listeners, res) if not r]
            info = {u: await self.pages[u].evaluate(f"({{peer: T.state.peers['{speaker}'], err: T.errors, now: listen(800)}})") for u in bad[:3]}
            for u in bad[:3]: info[u]['now'] = await self.pages[u].evaluate('listen(1500)')
            for u in bad[:2]: info[u]['diag'] = await self.pages[u].evaluate('diag()')
            info['speaker'] = await self.pages[speaker].evaluate('diag()')
            raise Failed(f'switch to {speaker}: never heard by {bad}: {info}')
        worst = max(res) - t0
        check(worst < limit_ms, f'switch to {speaker}: worst {worst:.0f} ms (limit {limit_ms})')
        return [round(r - t0) for r in res]

# ---------------------------------------------------------------- scenarios

async def basic(t, layers=('wire', 'played')):
    """only the planned speaker; everybody has the microphone switched on"""
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS)
    await asyncio.sleep(2.5)
    await t.only([101], layers=layers)
    for pg in t.pages.values(): await pg.evaluate('resetLevels()')
    await asyncio.sleep(2)
    out = []
    for u, pg in t.pages.items():
        lv = await pg.evaluate('T.levels')
        loud = {k for k, x in lv.items() if x['max'] > 0.1}
        check(loud == {'101'}, f'{u}: onLevel loud for {loud}')
        out.append((lv['101']['n'] / 2, lv['101']['max']))
    c = await t.pages[101].evaluate('T.constraints.audio')
    check(c == {'echoCancellation': True, 'noiseSuppression': True, 'autoGainControl': True}, f'constraints {c}')
    sdp = await t.pages[102].evaluate("T.pcs.find(p=>p.connectionState==='connected').remoteDescription.sdp")
    br = await t.pages[101].evaluate("Promise.all(T.pcs.filter(p=>p.connectionState==='connected').map(p=>p.getSenders()[0].getParameters().encodings[0].maxBitrate))")
    check('usedtx=1' in sdp and set(br) == {32000}, f'opus settings: usedtx={"usedtx=1" in sdp} maxBitrate={br}')
    return (f'only 101 (500 Hz) on wire and played at 4 listeners; onLevel {min(o[0] for o in out):.1f}-{max(o[0] for o in out):.1f}/s, '
            f'max {min(o[1] for o in out):.2f}-{max(o[1] for o in out):.2f}; maxBitrate 32000, usedtx=1')

async def switching(t):
    """announced next speaker is audible fast"""
    await t.start(delay=SLOW)
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS)
    await asyncio.sleep(3)
    all_ms = []
    for speaker, nxt in ((102, 103), (103, 104), (104, 105), (105, 101)):
        all_ms += await t.switch(speaker, nxt, 700)
        await asyncio.sleep(2.5)
        await t.only([speaker])
    return f'4 changes x 4 listeners: {min(all_ms)}-{max(all_ms)} ms (signal delay {int(SLOW*1000)} ms); old speaker silent afterwards'

async def muting(t):
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS); await asyncio.sleep(1.5)
    await t.pages[103].evaluate('v.mute(101, true)')
    await t.only([], who=[103], layers=('played',))
    await t.only([101], who=[102, 104, 105])
    await t.pages[103].evaluate('v.mute(101, false)')
    await t.only([101], who=[103])
    return 'muted only for 103, others unaffected, unmute works'

async def night(t):
    """the page wrongly passes everybody in `all` at night: nobody outside the mafia may receive sound"""
    await t.start()
    await t.set(plan_for([101, 102], [], UIDS, 'mafia'), only=[101, 102])
    await t.set(plan_for([], [], UIDS, 'none'), only=[103, 104, 105])
    await t.connected(101, [102, 103]); await asyncio.sleep(2.5)
    await t.only([], who=[103, 104, 105], layers=('wire', 'played'))
    await t.only([101, 102], who=[101, 102])
    return 'mafia hear each other; 0 sound on the wire to the 3 others'

async def reload_heals(t, who, replay=True):
    await t.start()
    speaker = 101
    await t.set(plan_for([speaker], [102], UIDS))
    await t.connected(speaker, UIDS); await asyncio.sleep(2)
    await asyncio.gather(*(pg.evaluate('mark()') for pg in t.pages.values()))
    if not replay: await ctl(flush=str(who))
    t0 = time.time()
    await t.open(who)                              # reload: new page, new module, same uid
    await t.set(t.plan, only=[who])
    await t.heard_within(speaker, UIDS if who == speaker else [who], 12)
    s = time.time() - t0
    check(s < 4, f'reload of {who}: healed only after {s:.1f}s (limit 4: the slow ICE-failure path)')
    await asyncio.sleep(1.0)
    await t.only([speaker])
    return f'reload of {who}{"" if replay else " (old signals lost)"}: audio back after {s:.1f}s'

async def reload_all(t):
    return '; '.join([await reload_heals(t, u, replay) for replay in (True, False) for u in (101, 105, 102)])

async def basic_played(t): return await basic(t, ('played',))
async def reload_105(t): return await reload_heals(t, 105, False)

async def lost_signals(t):
    out = []
    for label, rules in (
        ('lost offer',  [{'type': 'offer', 'from': '101', 'to': '104', 'n': 1}]),
        ('lost answer', [{'type': 'answer', 'from': '104', 'to': '101', 'n': 1}]),
        ('2 offers lost', [{'type': 'offer', 'from': '101', 'to': '104', 'n': 2}]),
        ('no ICE candidates at all', [{'type': 'offer', 'from': '101', 'to': '104', 'n': 1, 'strip': True},
                                      {'type': 'answer', 'from': '104', 'to': '101', 'n': 1, 'strip': True},
                                      {'type': 'ice', 'from': '101', 'to': '104', 'n': 1},
                                      {'type': 'ice', 'from': '104', 'to': '101', 'n': 1}]),
    ):
        # Chrome can still connect through a peer-reflexive candidate unless every candidate of the first try is lost
        if label.startswith('no ICE'):
            rules[2]['n'] = rules[3]['n'] = 8
        await t.start(rules=rules)
        t0 = time.time()
        await t.set(plan_for([101], [102], UIDS))
        try: await t.heard_within(101, [104], 25)
        except Failed as e: raise Failed(f'{label}: {e}')
        s = time.time() - t0
        log = (await ctl())['log']
        n = sum(e['dropped'] for e in log)
        check(n >= 1, f'{label}: nothing was dropped, test is empty')
        out.append(f'{label}: heard after {s:.1f}s ({n} signals hit)')
    return '; '.join(out)

async def ice_failure(t):
    """connectionState 'failed' cannot be produced on loopback: it is faked on the initiator"""
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS); await asyncio.sleep(1.5)
    before = sum(1 for e in (await ctl())['log'] if e['type'] == 'offer' and (e['rev'] or 0) > 0)
    await t.pages[101].evaluate("""() => { const pc = T.pcs.find(p => p.connectionState === 'connected');
        Object.defineProperty(pc, 'connectionState', {get: () => 'failed', configurable: true});
        pc.onconnectionstatechange(); delete pc.connectionState; }""")
    await asyncio.sleep(3)
    after = sum(1 for e in (await ctl())['log'] if e['type'] == 'offer' and (e['rev'] or 0) > 0)
    check(before == 0 and after == 1, f'ICE restart offers: {before} -> {after}')
    await t.only([101])
    return 'faked failure -> exactly one ICE-restart offer, sound continues'

async def hidden_and_lost(t):
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS); await asyncio.sleep(1.5)
    await t.pages[101].evaluate('v.suspend()')
    await asyncio.sleep(0.5)
    await t.only([], who=[102, 103])
    await t.pages[101].evaluate('v.resume()')
    await asyncio.sleep(0.8)
    await t.only([101], who=[102, 103])
    # hidden and visible again at once: the two replaceTrack calls must not cross
    await t.pages[101].evaluate('v.suspend(); v.resume()')
    await asyncio.sleep(0.8)
    await t.only([101], who=[102, 103])
    # what iOS does after a phone call: the track ends
    await t.pages[101].evaluate("() => { const k = T.tracks[T.tracks.length-1]; k.stop(); k.dispatchEvent(new Event('ended')); }")
    await asyncio.sleep(0.5)
    st = await t.pages[101].evaluate('T.state.mic')
    check(st == 'lost', f'state after track end: {st}')
    await t.pages[101].mouse.click(300, 300)   # any tap, not on the button
    await t.pages[101].wait_for_function("T.state.mic === 'on'", timeout=5000)
    await asyncio.sleep(1.2)
    await t.only([101], who=[102, 103])
    return "suspend silences, resume restores; ended track -> 'lost' -> next tap anywhere -> 'on' and audible"

async def closing(t):
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS); await asyncio.sleep(1.5)
    pg = t.pages[101]
    await pg.evaluate('v.close()')
    await asyncio.sleep(0.3)
    await pg.evaluate('resetLevels(); T.sent.length = 0; v.plan({talk:[101],next:[],all:[102],room:"day"}); v.unlock(); v.mic(true)')
    await asyncio.sleep(2)
    r = await pg.evaluate("""({pcs: T.pcs.map(p => p.signalingState), tracks: T.tracks.map(k => k.readyState),
        ctxs: T.ctxs.map(c => c.state), audio: document.querySelectorAll('audio').length, sent: T.sent, lv: T.levelCalls, st: T.state, err: T.errors})""")
    check(r['pcs'] and set(r['pcs']) == {'closed'}, f"pcs {r['pcs']}")
    check(r['tracks'] == ['ended'], f"mic tracks {r['tracks']}")
    check(r['ctxs'] == ['closed'], f"audio contexts {r['ctxs']}")
    check(r['audio'] == 0 and not r['sent'] and r['lv'] == 0 and r['st']['peers'] == {} and not r['err'], f'left over: {r}')
    await t.only([], who=[102, 103])
    return f"{len(r['pcs'])} connections closed, mic track ended, context closed, 0 audio elements, 0 signals / level calls after"

async def grace(t):
    await t.start()
    await t.set(plan_for([101], [102], UIDS))
    await t.connected(101, UIDS); await asyncio.sleep(1)
    count = "T.pcs.filter(p => p.signalingState !== 'closed').length"
    a = await t.pages[103].evaluate(count)
    await t.set(plan_for([104], [105], UIDS))
    await asyncio.sleep(6)
    b = await t.pages[103].evaluate(count)
    await asyncio.sleep(9)
    c = await t.pages[103].evaluate(count)
    check((a, b, c) == (2, 4, 2), f'open connections at a listener: {a}, after 6s {b}, after 15s {c}')
    for u, pg in t.pages.items():
        e = await pg.evaluate('T.errors'); check(not e, f'{u} page errors {e}')
    return f'listener connections 2 -> {b} (grace) -> {c} after 15 s; no page errors'

MAIN = [basic, switching, muting, night, reload_all, lost_signals, ice_failure, hidden_and_lost, closing, grace]
# (broken protection(s), scenario that must notice)
MUTATIONS = [
    ('sendgate', basic), ('sendgate,recvgate', basic_played), ('next', switching), ('mute', muting), ('private', night),
    ('hello,newsid', reload_105), ('retry', lost_signals), ('restart', ice_failure),
    ('suspend', hidden_and_lost), ('race', hidden_and_lost), ('lost', hidden_and_lost), ('close', closing),
]

async def five(p, tmp, what):
    browsers = []
    try:
        pages = {}
        for u in UIDS:
            wav = os.path.join(tmp, f'{u}.wav'); tone(wav, FREQ[u])
            b = await launch(p, wav); browsers.append(b)
            pages[u] = await b.new_page()
        ok = True
        only = os.environ.get('ONLY')
        if what in ('all', 'main'):
            for f in MAIN:
                if only and f.__name__ not in only.split(','): continue
                try:
                    print(f'PASS {f.__name__}: {await f(Table(pages))}', flush=True)
                except Exception as e:
                    ok = False; print(f'FAIL {f.__name__}: {e}', flush=True)
        if what in ('all', 'mutations'):
            for brk, f in MUTATIONS:
                if only and brk not in only.split(';'): continue
                name = f.__name__
                try:
                    r = await f(Table(pages, brk))
                    ok = False; print(f'NOT NOTICED  broken={brk} ({name}): {r}', flush=True)
                except Failed as e:
                    print(f'noticed      broken={brk} ({name}): {e}', flush=True)
                except Exception as e:
                    ok = False; print(f'ERROR        broken={brk} ({name}): {e}', flush=True)
        return ok
    finally:
        for b in browsers: await b.close()

def cpu_times():
    v = list(map(int, open('/proc/stat').readline().split()[1:9]))
    return sum(v) - v[3] - v[4], sum(v)

def own_ticks():
    """CPU ticks of this test and the browsers it started (other programs on the machine do not count)"""
    procs = {}
    for d in os.listdir('/proc'):
        if d.isdigit():
            try: f = open(f'/proc/{d}/stat').read().rsplit(')', 1)[1].split()
            except OSError: continue
            procs[int(d)] = (int(f[1]), int(f[11]) + int(f[12]))
    mine = {os.getpid()}
    while True:
        more = {p for p, (pp, _) in procs.items() if pp in mine} - mine
        if not more: return sum(procs[p][1] for p in mine)
        mine |= more

async def cpu(seconds):
    """(whole machine %, share of the 2 cores used by this test %)"""
    b0, t0 = cpu_times(); a = own_ticks(); await asyncio.sleep(seconds); b = own_ticks(); b1, t1 = cpu_times()
    return 100 * (b1 - b0) / (t1 - t0), 100 * (b - a) / (t1 - t0)

async def sixteen(p, tmp):
    uids = [101] + list(range(201, 216))
    FREQ.update({u: 800 for u in uids[1:]})
    tone(os.path.join(tmp, 's.wav'), 500); tone(os.path.join(tmp, 'o.wav'), 800)
    browsers = [await launch(p, os.path.join(tmp, 's.wav'))]
    try:
        browsers += [await launch(p, os.path.join(tmp, 'o.wav')) for _ in range(2)]
        pages = {101: await browsers[0].new_page()}
        for i, u in enumerate(uids[1:]):
            pages[u] = await (await browsers[1 + i % 2].new_context()).new_page()
        t = Table(pages)
        await asyncio.sleep(8)
        idle = await cpu(5)          # browsers open, no pages yet
        await t.start(delay=0.1)
        t0 = time.time()
        await t.set(plan_for([101], [201], uids))
        await t.connected(101, uids, 60)
        up = time.time() - t0
        await asyncio.sleep(8)
        load = await cpu(10)
        bytes_js = """async () => { let n = 0, c = 0; for (const pc of T.pcs.filter(p => p.connectionState === 'connected')) {
            c++; (await pc.getStats()).forEach(s => { if (s.type === 'outbound-rtp') n += s.bytesSent; }); } return [n, c]; }"""
        n0, c = await pages[101].evaluate(bytes_js); await asyncio.sleep(5); n1, _ = await pages[101].evaluate(bytes_js)
        kbit = (n1 - n0) * 8 / 5 / 1000
        check(c == 15, f"speaker has {c} connections: {await pages[101].evaluate('JSON.stringify([T.state.peers, T.pcs.map(p=>p.connectionState)])')} load {os.getloadavg()[0]:.1f}")
        await t.only([101], ms=1500)
        ms = await t.switch(201, 202, 700)
        print(f'PASS sixteen: all 15 connected to the speaker in {up:.1f}s; only the speaker heard at all 15; '
              f'speaker sends {kbit:.0f} kbit/s Opus payload over {c} links ({kbit/c:.0f} each, tone test signal); '
              f'announced change {min(ms)}-{max(ms)} ms; CPU of the 2 cores: this test with 16 clients {load[1]:.0f}%, whole machine {load[0]:.0f}% '
              f'(before the pages were loaded: {idle[0]:.0f}% machine, so something else was running if that is high)')
        return True
    except Exception as e:
        print(f'FAIL sixteen: {e}'); return False
    finally:
        for b in browsers: await b.close()

async def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    runner = await server.start(PORT)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            async with async_playwright() as p:
                ok = True
                if what != 'sixteen': ok = await five(p, tmp, what)
                if what in ('all', 'sixteen'): ok = await sixteen(p, tmp) and ok
        print('ALL GOOD' if ok else 'PROBLEMS')
    finally:
        await runner.cleanup()

asyncio.run(main())
