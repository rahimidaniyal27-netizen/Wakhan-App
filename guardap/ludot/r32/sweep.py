"""run a game's own screen tour on the smallest phone with very long names; at every picture, list things that are cut off sideways
usage: python3 sweep.py DEVDIR DEVMODULE SCRIPT [args of the script...]      env W H (320 568), TAG"""
import sys, os, runpy, importlib, asyncio
devdir, mod, script = sys.argv[1:4]; sys.path.insert(0, devdir); os.chdir(devdir); D = importlib.import_module(mod)
W, H, TAG = int(os.environ.get('W', 320)), int(os.environ.get('H', 568)), os.environ.get('TAG', mod)
LONG = ['Zarghona Ahmadzai Wardak Long', 'عبدالرحمن نورستانی احمدزی وردک', 'Samir Noorzai Khan Mohammadzai', 'محمد ارشاد رحیمی احمدزی', 'Alexander Maximilian von Hohenzollern', 'سیدجمال‌الدین حسینی افغانی', 'WWWWWWWWWWWWWWWWWWWWWWWW', 'فاطمه‌زهرا میرزایی یوسفزی']
for i in range(len(D.NAMES)): D.NAMES[i] = LONG[i % len(LONG)]            # in place: the scripts hold the same list
OUT = '/home/claude/agents/r32/sweep/out/'; BAD = {}
PROBE = r"""(() => { const VW = innerWidth, out = [];
 const clipOf = e => { let l = 0, r = VW; for (let a = e.parentElement; a; a = a.parentElement) { const s = getComputedStyle(a); if (s.overflowX !== 'visible') { if (s.textOverflow === 'ellipsis') return null; if (s.overflowX === 'auto' || s.overflowX === 'scroll') { if (a.scrollWidth > a.clientWidth + 1) return null; } const q = a.getBoundingClientRect(); l = Math.max(l, q.left); r = Math.min(r, q.right); } } return [l, r]; };
 for (const e of document.querySelectorAll('body *')) { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < .05 || s.pointerEvents === 'none' && !e.textContent.trim()) continue;
  const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || /^(IMG|BUTTON|INPUT|SVG|svg|CANVAS)$/.test(e.tagName); if (!own) continue;
  const q = e.getBoundingClientRect(); if (q.width < 2 || q.height < 2) continue; let hid = false; for (let a = e; a; a = a.parentElement) { const z = getComputedStyle(a); if (z.display === 'none' || z.visibility === 'hidden' || +z.opacity < .05) { hid = true; break; } } if (hid) continue;
  const c = clipOf(e); if (!c) continue; const cutL = c[0] - q.left, cutR = q.right - c[1]; if (cutL > 2 || cutR > 2) { const nm = x => x.tagName.toLowerCase() + (x.id ? '#' + x.id : '') + '.' + String(x.className && x.className.baseVal !== undefined ? x.className.baseVal : x.className).replace(/\s+/g, '.').slice(0, 18); let path = nm(e); for (let a = e.parentElement, i = 0; a && i < 4 && a !== document.body; a = a.parentElement, i++) path = nm(a) + '>' + path; out.push(path + ' ' + Math.round(q.left) + '..' + Math.round(q.right) + ' "' + (e.innerText || '').trim().slice(0, 22) + '"'); } }
 return out.slice(0, 8); })()"""
_new, _shot = D.Page.new.__func__, D.Page.shot
async def new(c, b, dev, i, w=390, h=745, *a, **k):
    k.pop('w', None); k.pop('h', None); return await _new(c, b, dev, i, W, H, *a, **k)
async def shot(s, name, wait=.5):
    await s.p.wait_for_timeout(int(wait * 1000)); bad = await s.p.evaluate(PROBE); await s.p.screenshot(path=OUT + TAG + '-' + name + '.png')
    if bad: BAD[name] = bad
    print(('CUT  ' if bad else 'ok   ') + name, bad if bad else '')
D.Page.new = classmethod(new); D.Page.shot = shot
sys.argv = [script] + sys.argv[4:]
try: runpy.run_path(script, run_name='__main__')
except BaseException as e: print('STOPPED', type(e).__name__, str(e)[:1800])
print('SUMMARY', TAG, 'pictures with something cut:', len(BAD), sorted(BAD))
