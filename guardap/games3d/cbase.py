"""the room for cine.py: long table, floor, panelled wall; picture 430 x 900 stage pixels, middle of the table at (215, 440)"""
import sys; _b = sys.argv; sys.argv = _b[:1]
from cine import *
from top import coffin as _c, panel, ribbon
from props import cyl
sys.argv = _b
HL = 1.60; YW_ = 3.05


def straight(w, l, r=.10, N=400):
    c = np.linspace(0, math.pi / 2, 24); q = [(w - r + r * math.cos(a), l - r + r * math.sin(a)) for a in c]; p = q + [(-x, y) for x, y in reversed(q)] + [(-x, -y) for x, y in q] + [(x, -y) for x, y in reversed(q)]; p = np.array(p)
    seg = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1); s = np.concatenate([[0], np.cumsum(seg)]); T = np.linspace(0, s[-1], N, endpoint=False); c = np.vstack([p, p[:1]]); return np.stack([np.interp(T, s, c[:, 0]), np.interp(T, s, c[:, 1])], 1)


def eye(m, sx=.215, sy=1.60):
    """the eye that never sleeps; laid long, so that it looks right from this camera"""
    R = lambda name, pts, w, **k: ribbon(name, [(x * sx, y * sx * sy) for x, y in pts], w, m, **k); t = np.linspace(-1, 1, 90); up_ = [(x, .50 * (1 - abs(x) ** 2.1) ** 1.12) for x in t]; lo = [(x, -y) for x, y in reversed(up_)]; R("eye", up_ + lo[1:-1], .0075)
    for r, w in ((.385, .007), (.345, .003), (.15, .007)): a = np.linspace(0, 2 * math.pi, 120, endpoint=False); R("ir", [(r * math.cos(x), r * math.sin(x)) for x in a], w)
    for i in range(24): a = 2 * math.pi * i / 24; R("ray", [(r * math.cos(a), r * math.sin(a)) for r in (.18, .325 if i % 2 else .295)], .003, closed=False)
    for i in range(-5, 6):
        a = math.radians(90 + i * 12); x0 = 1.26 * math.cos(a); y0 = .22 + .62 * math.sin(a); l_ = .16 if i % 2 else .30
        for s_ in (1, -1): R("ray", [(x0, s_ * y0), (x0 + l_ * math.cos(a), s_ * (y0 + l_ * math.sin(a)))], .0038, closed=False)


def candles(x, y, night=False):
    br = mat("cbr", (.80, .50, .18), .26, .95); wx = mat("cwx", (.86, .76, .58), .45, sss=.5, emit=(1, .52, .20, .5)); fl = mat("cfl", (1, .7, .3), .5, emit=(1, .56, .18, 34)); e = []
    e.append(lathe_("dish", [(.001, 0), (.070, 0), (.078, .006), (.080, .014), (.074, .010), (.001, .008)], br))
    for a, h in ((90, .155), (212, .105), (330, .075)):
        r = math.radians(a); px, py = .036 * math.cos(r), .036 * math.sin(r); c = lathe_("wax", [(.001, .008), (.0185, .008), (.0182, h * .6), (.0175, h), (.012, h - .004), (.001, h - .005)], wx, 40); f = lathe_("flame", [(.0005, h - .002), (.0055, h + .008), (.0062, h + .016), (.0035, h + .032), (.0004, h + .046)], fl, 16)
        for o in (c, f): o.location = (px, py, 0)
        e += [c, f]; f.visible_shadow = False; c.visible_shadow = False; p = light("POINT", (x + px, y + py, .776 + h + .03), (0, 0, 0), .85 if not night else .5, (1, .60, .26), .012); p.visible_camera = False
    for o in e: o.location = (o.location[0] + x, o.location[1] + y, .776)


def glass(x, y, fill=.45):
    g = mat("gl", (.95, .95, .95), .04, trans=1., ior=1.06, spec=1.); w = mat("whi", (.90, .36, .05), .05, trans=.35, ior=1.33, emit=(1, .38, .05, .55))
    a = lathe_("glass", [(.001, 0), (.034, 0), (.037, .004), (.039, .088), (.0365, .088), (.0345, .012), (.001, .012)], g, 40); b = lathe_("whisky", [(.001, .0125), (.0340, .0125), (.0350, .0125 + .07 * fill), (.001, .0125 + .07 * fill)], w, 40)
    for o in (a, b): o.location = (x, y, .776)


def room(night=False):
    top = wood("top", (.016, .006, .004), (.062, .022, .012), 1.6, .24, .7, (7, .8, 1)); wd = wood("wd", (.016, .006, .005), (.040, .014, .010), 4); brass = mat("brass", (.86, .56, .22), .34, .7); lea = leather("lea", (.052, .0050, .0085))
    o = straight(HW_, HL); loft("rim", o, [(.03, .69), (0, .705), (-.010, .728), (-.010, .752), (0, .768), (.014, .775), (.070, .775), (.073, .771)], top)
    a = inset(o, .066); loft("line", a, [(0, .7755), (0, .7785), (.010, .7785), (.010, .7755)], brass, cap=False); panel("lea", inset(o, .074), .7752, lea); b = inset(o, .096); loft("line2", b, [(0, .7755), (0, .7772), (.004, .7772), (.004, .7755)], brass, cap=False); eye(brass); loft("skirt", inset(o, .05), [(0, .70), (.02, .02)], wd)
    candles(0, .88, night); candles(0, -.88, night)
    for x, y, f in ((-.17, .52, .5), (.16, -.42, .35), (.18, 1.18, .55), (-.18, -1.22, .4)): glass(x, y, f)
    # floor
    fa = wood("fa", (.024, .012, .008), (.075, .038, .022), 2.2, .40, .2, (1, 7, 1)); fb = wood("fb", (.032, .017, .010), (.095, .050, .030), 2.6, .38, .2, (7, 1, 1)); W_ = .124; vs, fs, ms = [], [], []; n_ = 5
    for i in range(-46, 47):
        for j in range(-46, 47):
            t_ = (i - j) % (2 * n_); r_ = (i * W_, j * W_, n_ * W_, W_) if t_ == 0 else (i * W_, j * W_, W_, n_ * W_) if t_ == 2 * n_ - 1 else None
            if not r_: continue
            x, y, w, h_ = r_; n = len(vs); g = .0016; vs += [(x + g, y + g, 0), (x + w - g, y + g, 0), (x + w - g, y + h_ - g, 0), (x + g, y + h_ - g, 0)]; fs.append((n, n + 1, n + 2, n + 3)); ms.append(0 if t_ else 1)
    me = bpy.data.meshes.new("parquet"); me.from_pydata(vs, [], fs); me.materials.append(fa); me.materials.append(fb)
    for p, k in zip(me.polygons, ms): p.material_index = k
    ob = bpy.data.objects.new("parquet", me); bpy.context.scene.collection.objects.link(ob); ob.rotation_euler = (0, 0, math.radians(45)); mesh("under", [(-6, -7, -.004), (6, -7, -.004), (6, 7, -.004), (-6, 7, -.004)], [(0, 1, 2, 3)], mat=mat("blk0", (.004, .003, .003), .8), smooth=False)
    rug = cloth("rug", (.010, .062, .066), .5, 260); edge = cloth("rugedge", (.006, .026, .030), .5, 260); gold = mat("goldthread", (.42, .26, .10), .6, .3); q = straight(1.02, 2.45, .05); loft("rug0", q, [(0, .001), (0, .010), (.02, .013)], edge, cap=False); panel("rug00", inset(q, .018), .0128, edge); panel("rug1", inset(q, .10), .0140, rug); loft("rug2", inset(q, .085), [(0, .0134), (0, .0150), (.010, .0150), (.010, .0134)], gold, cap=False)
    # behind the far end: a heavy red curtain down to the floor, a brass line on the floor in front of it
    n = 900; x = np.linspace(-1.9, 1.9, n); r = np.random.RandomState(3); f1 = .075 * np.sin(x * 27 + .9 * np.sin(x * 3.1)) + .020 * np.sin(x * 61 + 1.3); v, f = [], []
    for z_, a_ in ((.012, 1.15), (.35, 1.0), (.8, .95), (1.4, .9), (2.4, .8)): v += [(a, YW_ + b * a_, z_) for a, b in zip(x, f1)]
    for k in range(4):
        for i in range(n - 1): f.append((k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i))
    velvet = mat("velvet", (.110, .005, .010), .55, sheen=.15, spec=.25); mesh("curtain", v, f, mat=velvet); rbox("bar", (3.8, .03, .012), (0, YW_ - .20, .006), brass, .004, 2)
    if not night:
        for x in (-.85, 0, .85): lamp("SPOT", (x, YW_ - .8, 2.5), (x, YW_, .30), 60, (1, .60, .40), .06, 42, 1.)
    if night:
        lamp("SPOT", (-2.6, 3.0, 6.0), (.05, 0, .7), 5200, (.42, .58, 1), .04, 46, .35); lamp("AREA", (0, 0, 3.6), (0, 0, 0), 60, (.22, .34, 1), 2.6)
        blk = mat("bars", (0, 0, 0), 1); e = bpy.data.objects.new("win", None); bpy.context.scene.collection.objects.link(e); d = np.array([2.65, -3.0, -5.3]); d /= np.linalg.norm(d)
        for i in range(-3, 4): rbox("bar", (.07, 3.4, .02), (i * .46, 0, 0), blk, .002, 1, parent=e)
        for j in (-2, -1, 0, 1, 2): rbox("bar", (3.6, .07, .02), (0, j * .62, 0), blk, .002, 1, parent=e)
        e.location = np.array([-2.6, 3.0, 6.0]) + d * 3.3; aim(e, e.location, (.05, 0, .7)); e.rotation_euler.rotate_axis("Z", math.radians(24))
        for o_ in e.children: o_.visible_camera = False
    else:
        for y in (-1.15, 0, 1.15): lamp("SPOT", (0, y, 3.0), (0, y, .77), 170, (1, .80, .56), .10, 48, .9)
        lamp("AREA", (0, -3.4, 3.4), (0, -.6, .4), 130, (1, .84, .68), 2.2)
        for s in (-1, 1): lamp("SPOT", (s * .95, -.2, 3.2), (s * .75, .1, .0), 210, (1, .76, .54), .25, 66, 1.)


if __name__ == "__main__":
    t = time.time(); night = sys.argv[1] == "night"; f, sm = float(sys.argv[2]), int(sys.argv[3]); clear(); room(night); cam(0, -10 / (K * math.sin(math.radians(E))), .775, 430, 900)
    render(O + "room_%s.png" % sys.argv[1], round(430 * f), round(900 * f), sm, world=(.018, .014, .016) if not night else (.006, .009, .022), exposure=0.); print("room", round(time.time() - t, 1))
