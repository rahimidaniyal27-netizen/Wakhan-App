"""films the real page with the real server: the browser hands out every painted picture with its time, ffmpeg makes 30 pictures a second of it"""
import asyncio, sys, base64, os, shutil, subprocess, time
from dev import *
F = '/home/claude/mafia/film/'
DOT = """(() => { const s = document.createElement('style'); s.textContent = '.tapdot{position:fixed;z-index:9999;width:46px;height:46px;margin:-23px;border-radius:50%;background:#ffffff66;border:2px solid #fff;pointer-events:none;animation:tapdot .55s ease-out both}@keyframes tapdot{0%{transform:scale(1.25);opacity:0}25%{transform:scale(.85);opacity:1}100%{transform:scale(1.15);opacity:0}}'; const go = () => { document.head.append(s); addEventListener('pointerdown', e => { const d = document.createElement('i'); d.className = 'tapdot'; d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px'; document.body.append(d); setTimeout(() => d.remove(), 600); }, true); }; document.head ? go() : addEventListener('DOMContentLoaded', go); })();"""
class Film:
    def __init__(s, page): s.p, s.fr, s.on, s.cuts = page, [], False, []
    async def start(s):
        shutil.rmtree(F, ignore_errors=True); os.makedirs(F); s.c = await s.p.context.new_cdp_session(s.p); s.c.on('Page.screencastFrame', lambda e: asyncio.create_task(s.got(e))); await s.c.send('Page.startScreencast', dict(format='jpeg', quality=90, maxWidth=780, maxHeight=1688, everyNthFrame=1))
    async def got(s, e):
        try: await s.c.send('Page.screencastFrameAck', dict(sessionId=e['sessionId']))
        except Exception: return
        if s.on: n = F + '%05d.jpg' % len(s.fr); open(n, 'wb').write(base64.b64decode(e['data'])); s.fr.append((n, e['metadata']['timestamp']))
    def roll(s, on=True):      # off = a cut: the time between does not count
        s.on = on
        if on: s.cuts.append(len(s.fr))
    async def end(s, out, snd=()):
        await s.c.send('Page.stopScreencast'); T, at0 = [], []; t = 0.
        for i, (n, at) in enumerate(s.fr):
            nx = s.fr[i + 1][1] if i + 1 < len(s.fr) and (i + 1) not in s.cuts else at + .12; d = max(.001, min(nx - at, 6)); T.append((n, d)); at0.append((at, t, d)); t += d
        open(F + 'l.txt', 'w').write(''.join("file '%s'\nduration %.4f\n" % x for x in T) + "file '%s'\n" % T[-1][0]); A = []
        for n, w in snd:      # when a sound was played -> where that moment is in the film
            k = [f + w - at for at, f, d in at0 if at <= w < at + d + .05]
            if not k: k = [at0[c][1] + .05 for c in s.cuts if c < len(at0) and 0 < at0[c][0] - w < 2.5][:1]      # played just before the cut: belongs to its beginning
            if k: A.append((n, k[-1]))
        c = ['nice', '-n', '5', 'ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', F + 'l.txt'] + sum((['-i', WEB + '/a/s/%s.mp3' % n] for n, _ in A), [])
        if A: c += ['-filter_complex', ''.join('[%d:a]aresample=44100,adelay=%d:all=1[s%d];' % (i + 1, k * 1000, i) for i, (n, k) in enumerate(A)) + ''.join('[s%d]' % i for i in range(len(A))) + 'amix=inputs=%d:normalize=0,alimiter=limit=.9,apad[a]' % len(A), '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '96k', '-t', '%.2f' % t]
        subprocess.run(c + ['-vf', 'fps=30,scale=780:-2:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-movflags', '+faststart', out], check=True); print('film %.1f s, %d pictures (%.1f/s), %d kB, sounds %s' % (t, len(T), len(T) / t, os.path.getsize(out) // 1024, [(n, round(k, 1)) for n, k in A]))
