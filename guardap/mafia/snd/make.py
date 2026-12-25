"""all sounds of the mafia game, made here from nothing (no samples, no foreign rights): short, dark wood and brass, one room"""
import numpy as np, subprocess, os
R = 44100; O = '/home/claude/mafia/web3/a/s/'; rng = np.random.RandomState(7)
t = lambda d: np.arange(int(R * d)) / R
def lp(x, f):      # gentle low pass in the frequency domain; f may be a number
    X = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / R); return np.fft.irfft(X / np.sqrt(1 + (w / f) ** 4), len(x))
def hp(x, f): X = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / R); return np.fft.irfft(X * (w ** 2 / (w ** 2 + f ** 2)), len(x))
def env(d, a=.003, k=5.): x = t(d); return np.minimum(1, x / a) * np.exp(-k * x)
def bell(f, d, k=4., br=1.): x = t(d); return sum(a * np.sin(2 * np.pi * f * r * x + p) * np.exp(-k * q * x) for r, a, q, p in ((1, 1, 1, 0), (2.0, .42 * br, 1.7, .3), (3.01, .22 * br, 2.6, 1), (4.2, .10 * br, 4, 2), (.5, .25, .8, 0))) * np.minimum(1, x / .004)
def wood(f, d=.16, k=38): x = t(d); return (np.sin(2 * np.pi * f * x) + .5 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-60 * x)) * np.exp(-k * x) + .25 * lp(rng.randn(len(x)), 2600) * np.exp(-160 * x)
def room(x, d=.9, wet=.22, dark=2600):      # the same club room around everything
    ir = lp(rng.randn(int(R * d)), dark) * np.exp(-np.arange(int(R * d)) / R * 6.5 / d); ir /= np.sqrt((ir ** 2).sum()); n = len(x) + len(ir); y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n); o = np.zeros(n); o[:len(x)] += x; return o + wet * y
def mix(d, *l):
    o = np.zeros(int(R * d))
    for at, x in l: i = int(R * at); n = min(len(x), len(o) - i); o[i:i + n] += x[:n]
    return o
def noise(d, k, f): x = t(d); return lp(rng.randn(len(x)), f) * np.exp(-k * x)
def thump(f0, f1, d, k): x = t(d); return np.sin(2 * np.pi * (f1 * x + (f0 - f1) / 18 * (1 - np.exp(-18 * x)))) * np.exp(-k * x)
S = {
 'turn': room(mix(.9, (0, bell(659.3, .8, 5) * .7), (.13, bell(987.8, .77, 4.5) * .8)), .8, .18, 4200),
 'tick': wood(980, .07, 70), 'vote': room(mix(.3, (0, wood(210, .22, 26) * 1.2), (0, thump(130, 70, .2, 24)), (.004, noise(.05, 90, 3000) * .7)), .6, .25),
 'click': room(mix(.2, (0, hp(noise(.03, 220, 9000), 900) * 1.2), (.055, hp(noise(.05, 120, 7000), 500)), (.055, wood(1400, .05, 90) * .5)), .4, .15, 5000),
 'shot': room(np.tanh(2.6 * mix(.9, (0, hp(noise(.5, 26, 9000), 60) * 2.6), (0, thump(170, 48, .6, 9) * 1.5), (.02, noise(.8, 7, 900) * 1.3))), 1.3, .42, 1800),
 'boom': room(np.tanh(2.4 * mix(1.7, (0, thump(95, 30, 1.6, 3.2) * 1.8), (0, noise(1.6, 3.4, 420) * 5), (0, hp(noise(.3, 20, 8000), 100) * 1.6), (.2, noise(1.3, 4, 1600) * .9))), 1.5, .4, 900),
 'bomb': mix(1.0, (0, wood(1650, .05, 85) * .9), (.5, wood(1240, .05, 85) * .7)),
 'safe': room(mix(1.0, *[(i * .075, bell(f, .8, 6) * .55) for i, f in enumerate((523.3, 659.3, 784, 1046.5))]), .8, .2, 5000),
 'night': room(mix(2.6, (0, sum(a * np.sin(2 * np.pi * 98 * r * t(2.6)) * np.exp(-k * t(2.6)) for r, a, k in ((1, 1, 1.3), (1.52, .55, 1.9), (2.17, .5, 2.4), (2.93, .3, 3.2), (4.1, .15, 5))) * np.minimum(1, t(2.6) / .012)), (.1, lp(rng.randn(int(R * 2.4)), 420) * np.sin(np.pi * np.clip(t(2.4) / 2.4, 0, 1)) ** 2 * .35)), 1.6, .35, 1500),
 'morning': room(mix(2.0, *[(i * .11, bell(f, 1.6, 2.6, .5) * .42) for i, f in enumerate((392, 493.9, 587.3, 784))]), 1.1, .25, 4200),
 'dead': room(mix(1.6, (0, thump(92, 40, 1.0, 5) * 1.5), (.02, bell(110, 1.5, 2.4, .8) * .55), (.02, bell(116.5, 1.5, 2.6, .8) * .5), (0, noise(.2, 24, 1200) * .8)), 1.2, .35, 1300),
 'win': room(mix(2.4, *[(i * .12, bell(f, 1.9, 2.2, .7) * .42) for i, f in enumerate((392, 523.3, 659.3, 784, 1046.5))], (.62, bell(261.6, 1.7, 1.8, .4) * .6)), 1.3, .3, 4600),
 'lose': room(mix(2.1, *[(i * .2, bell(f, 1.6, 2.4, .5) * .5) for i, f in enumerate((392, 370, 311.1, 233.1))]), 1.3, .3, 2200),
 'sit': room(mix(.3, (0, thump(120, 62, .2, 20)), (0, noise(.14, 26, 1500) * .7), (.09, noise(.1, 34, 900) * .4)), .4, .15, 1800),
 'card': mix(.34, (0, lp(rng.randn(int(R * .24)), 5200) * np.sin(np.pi * t(.24) / .24) ** 2 * .55), (.2, wood(700, .07, 70) * .35)),
 'msg': mix(.16, (0, np.sin(2 * np.pi * (620 + 900 * t(.12)) * t(.12)) * env(.12, .004, 34))),
}
L = dict(tick=.35, msg=.35, sit=.5, card=.45, vote=.6, bomb=.5, click=.6, turn=.6, safe=.6, morning=.55, night=.7, win=.7, lose=.65, dead=.8, shot=.95, boom=.95)
for n, x in S.items():
    x = hp(x, 30); x = x / np.abs(x).max() * L[n]; e = np.abs(x) > .0015; x = x[:len(x) - np.argmax(e[::-1])]; k = min(len(x), 900); x[-k:] *= np.linspace(1, 0, k); f = '/tmp/%s.raw' % n; (x * 32767).astype('<i2').tofile(f)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(R), '-ac', '1', '-i', f, '-ar', '32000', '-b:a', '56k', O + n + '.mp3'], check=True); print(n, '%.2f s' % (len(x) / R), os.path.getsize(O + n + '.mp3'))
print(sum(os.path.getsize(O + f) for f in os.listdir(O)) // 1024, 'kB')
