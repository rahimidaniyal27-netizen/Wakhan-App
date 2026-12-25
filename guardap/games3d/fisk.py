"""card table for the 4-player card game, straight from above, same room and same makers as the approved mafia table: emerald cloth, wine-red carpet"""
import sys, time; _a = sys.argv; sys.argv = _a[:1]
import rnd
from rnd import *
sys.argv = _a
rnd.TW, rnd.TH = 132 * P, 150 * P
def nothing(m, s=.44):
    for k, w in ((.62, .006), (.57, .003)): a = np.linspace(0, 2 * math.pi, 160, endpoint=False); ribbon("ring", [(k * math.cos(x), k * math.sin(x)) for x in a], w, m)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; x, y = .86 * math.cos(a), .98 * math.sin(a); s = .05; ribbon("d", [(x, y + s * 1.4), (x + s, y), (x, y - s * 1.4), (x - s, y)], .006, m)
rnd.emblem = nothing; _r = rnd.ribbon; rnd.ribbon = lambda n, *a, **k: None if n == "d" else _r(n, *a, **k)
_l = rnd.leather; rnd.leather = lambda n, c, *a, **k: cloth(n, (.004, .070, .040), .5, 260) if n == "lea" else _l(n, (.003, .022, .015), *a, **k)
_c = rnd.cloth
def cl(n, c, *a, **k): return _c(n, {"rug": (.060, .0065, .010), "edge": (.024, .003, .005)}.get(n, c), *a, **k)
rnd.cloth = cl
t = time.time(); clear(); f, sm = float(sys.argv[1]), int(sys.argv[2]); rnd.base(False)
shot(D + "rnd/fisk.png", round(430 * f), round(860 * f), sm, span=430 * P, world=(.030, .027, .028)); print(round(time.time() - t, 1))
