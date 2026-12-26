"""felt for both tables, logos, sounds"""
import numpy as np, subprocess, wave, os, shutil
from PIL import Image, ImageFilter
F = '/home/claude/fisk/web/a/'; UI = '/home/claude/agents/r30/app30/wkgames/ui/'; rng = np.random.default_rng(7)
def felt(c1, c2, out):
    W, H = 860, 1720; y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W * .5) / W, (y - H * .40) / H * .92); t = np.clip(r / .62, 0, 1) ** 1.35
    a = np.array(c1, np.float32)[None, None] * (1 - t[..., None]) + np.array(c2, np.float32)[None, None] * t[..., None]
    n = rng.normal(0, 1, (H, W)).astype(np.float32); soft = np.asarray(Image.fromarray(np.uint8(np.clip(n * 40 + 128, 0, 255))).filter(ImageFilter.GaussianBlur(1.1)), np.float32) - 128
    big = np.asarray(Image.fromarray(np.uint8(np.clip(rng.normal(0, 1, (H // 40, W // 40)) * 60 + 128, 0, 255))).resize((W, H), Image.BICUBIC), np.float32) - 128
    a *= (1 + soft[..., None] * .0125 + big[..., None] * .0011); Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(out, quality=84, method=6)
R = 44100
def out(name, y, d):
    y = y * .8 / np.abs(y).max(); w = wave.open('/tmp/x.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((y * 32767).astype('<i2').tobytes()); w.close(); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/x.wav', '-b:a', '96k', d + 's/%s.mp3' % name], check=True)
def tone(f, n, d, h=((1, 1), (2, .25), (3, .08))): t = np.arange(int(R * n)) / R; return sum(a * np.sin(2 * np.pi * f * m * t) for m, a in h) * np.exp(-t / d) * np.minimum(1, t / .004)
def mix(parts, n):
    y = np.zeros(int(R * n))
    for at, k in parts: i = int(at * R); y[i:i + len(k)] += k[:len(y) - i]
    return y
for kind, c1, c2 in (('quiz', (22, 104, 68), (5, 30, 20)), ('word', (112, 40, 96), (32, 10, 28))):
    d = 'web/%s/a/' % kind; os.makedirs(d + 's', exist_ok=True); felt(c1, c2, d + 'table.webp'); shutil.copy(F + 'r.woff2', d); shutil.copy(F + 'b.woff2', d)
    for s in ('msg', 'win', 'lose', 'tick'): shutil.copy(F + 's/%s.mp3' % s, d + 's/')
    Image.open(UI + 'logo_%s.webp' % kind).save(d + 'logo.webp', quality=88)
    out('ok', mix([(0, tone(659, .16, .07)), (.09, tone(988, .34, .13))], .46), d); out('no', mix([(0, tone(233, .22, .09, ((1, 1), (2, .4)))), (.12, tone(175, .3, .12, ((1, 1), (2, .4))))], .44), d); out('pop', mix([(0, tone(520, .09, .03, ((1, 1), (2.4, .3))))], .1), d)
    print(kind, sorted(os.listdir(d + 's')), os.path.getsize(d + 'table.webp') // 1024, 'kB')
