"""Signalling stand-in (long polling) + test page. mfvoice.js can be served deliberately broken."""
import asyncio, json, pathlib, re
from aiohttp import web

HERE = pathlib.Path(__file__).resolve().parent
MODULE = HERE.parent / 'mfvoice.js'

# name -> (original text, broken text): switching one protection off
BREAKS = {
    'sendgate': ('micWanted && !!micTrack && talk.has(myKey)', 'micWanted && !!micTrack'),
    'recvgate': ('p.el.muted = !hear;', 'p.el.muted = false;'),
    'mute':     ('talk.has(p.key) && !muted.has(p.key)', 'talk.has(p.key)'),
    'private':  ("if (room !== 'mafia' && room !== 'ocean')", 'if (true)'),
    'next':     ('next = set(links.next);', 'next = set([]);'),
    'retry':    ('function retry(p) {', 'function retry(p) { return;'),
    'hello':    ('if (!iStart(p.key)) return;', 'return;'),
    'race':     ('if (p.sending !== t) {', 'if (p.tx.sender.track !== t) {'),
    'newsid':   ('offerNew(p); return; }\n    if (d.rev', '}\n    if (d.rev'),
    'restart':  ('function restartIce(p) {', 'function restartIce(p) { return;'),
    'suspend':  ('!closed && !suspended && micWanted', '!closed && micWanted'),
    'lost':     ("micTrack.onended = () => lost('track ended');", ''),
    'close':    ('      dropMic();\n      for (const el of elements)', '      for (const el of elements)'),
}

class State:
    def __init__(self): self.reset()
    def reset(self):
        self.q, self.ev, self.seq, self.delay, self.rules, self.log = {}, {}, 0, 0.0, [], []
    def event(self, who): return self.ev.setdefault(who, asyncio.Event())

S = State()

def module_source(breaks):
    src = MODULE.read_text()
    for b in filter(None, breaks.split(',')):
        old, new = BREAKS[b]
        assert src.count(old) == 1, 'mutation marker not unique: ' + b
        src = src.replace(old, new)
    return src

async def page(r): return web.FileResponse(HERE / 'page.html')
async def module(r):
    return web.Response(text=module_source(r.query.get('brk', '')), content_type='application/javascript',
                        headers={'Cache-Control': 'no-store'})

def deliver(to, msg):
    S.seq += 1
    S.q.setdefault(to, []).append(dict(msg, id=S.seq))
    del S.q[to][:-200]
    S.event(to).set()

async def sig(r):
    m = await r.json()
    frm, to, typ, data = str(m['from']), str(m['to']), m['type'], m['data']
    assert typ in ('offer', 'answer', 'ice', 'bye') and len(json.dumps(data)) < 65536
    entry = {'from': frm, 'to': to, 'type': typ, 'rev': data.get('rev'), 'want': data.get('want'), 'dropped': False}
    S.log.append(entry)
    for rule in S.rules:
        if rule['n'] <= 0 or rule['type'] != typ: continue
        if rule.get('from') not in (None, frm) or rule.get('to') not in (None, to): continue
        rule['n'] -= 1
        entry['dropped'] = True
        if rule.get('strip'):     # deliver the description, but without any ICE candidate
            data = dict(data, sdp=re.sub(r'a=candidate:[^\r\n]*\r\n', '', data['sdp']))
            break
        return web.json_response({'ok': True})
    asyncio.get_running_loop().call_later(S.delay, deliver, to, {'from': int(frm), 'type': typ, 'data': data})
    return web.json_response({'ok': True})

async def poll(r):
    who, since = r.query['me'], int(r.query.get('s', 0))
    for _ in range(2):
        new = [m for m in S.q.get(who, []) if m['id'] > since]
        if new: break
        ev = S.event(who); ev.clear()
        try: await asyncio.wait_for(ev.wait(), 20)
        except asyncio.TimeoutError: break
    return web.json_response({'sig': new, 's': new[-1]['id'] if new else since})

async def ctl(r):
    m = await r.json()
    if m.get('reset'): S.reset()
    if 'flush' in m: S.q.pop(m['flush'], None)      # a server that does not replay old signals after a reload
    if 'delay' in m: S.delay = m['delay']
    if 'rules' in m: S.rules = m['rules']
    return web.json_response({'log': S.log, 'rules': S.rules})

async def start(port):
    app = web.Application()
    app.add_routes([web.get('/', page), web.get('/mfvoice.js', module), web.post('/sig', sig),
                    web.get('/poll', poll), web.post('/ctl', ctl)])
    runner = web.AppRunner(app, access_log=None, shutdown_timeout=0.5)
    await runner.setup()
    await web.TCPSite(runner, '127.0.0.1', port).start()
    return runner
