"""Mafia, fourth look: our own table straight from above, a round place for everybody.  1 stage pixel = 1/103 m, middle of the table = (0, 0).
base: floor + table · chair: round club chair · face WHO FRAMES: head and shoulders without background (the head may look over the ring)"""
import sys, time; _a = sys.argv; sys.argv = _a[:1]
from top import *
from cbase import straight
from props import cyl
sys.argv = _a
O = D + "rnd/"; P = 1 / 103.; TW, TH = 106 * P, 250 * P
C["tomas"] = dict(C["tomas"], hair="short01", beard=["Full_beard"], hairtint=(1.5, .62, .26), hairbright=1.5)
C["mei"] = dict(C["mei"], hair="bob02", hairbright=.40); C["rosa"] = dict(C["rosa"], hair="long01", hairtint=(1, 1, 1.04), hairbright=3.4, hairsat=0); C["nora"] = dict(C["nora"], hair="long01", hairtint=(1.35, 1.0, .55), hairbright=3.0, hairsat=.75); C["lady"] = dict(C["lady"], hair="long01", hairtint=(.95, .22, .09), hairbright=1.25, hairsat=1.2)
MOOD = dict(don=(0, 0), mei=(.34, .1), zaki=(.08, 0), nora=(.24, .15), tomas=(.20, 0), amara=(.36, .1), li=(.16, 0), ines=(.30, 0), kofi=(.30, .1), hana=(.24, .1), omar=(.30, 0), rosa=(.28, .1), sam=(.42, .15), lady=(.36, .2), karim=(.12, 0), dara=(.34, 0))


def panel(name, o, z_, m, n=260):
    """flat surface of a rounded outline in rows that get narrow towards the ends (no wedges in the round corners)"""
    P_ = np.vstack([o, o[:1]]); lo, hi = o[:, 1].min() + 1e-6, o[:, 1].max() - 1e-6; ys = (lo + hi) / 2 - (hi - lo) / 2 * np.cos(np.linspace(0, math.pi, n)); v, f = [], []
    for y in ys:
        a, b = P_[:-1], P_[1:]; k = (a[:, 1] - y) * (b[:, 1] - y) <= 0; a, b = a[k], b[k]; d = b[:, 1] - a[:, 1]; q = np.where(np.abs(d) < 1e-9, 1, d); x = np.concatenate([np.where(np.abs(d) < 1e-9, a[:, 0], a[:, 0] + (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / q), b[np.abs(d) < 1e-9][:, 0]]); v += [(x.min(), y, z_), (x.max(), y, z_)]
    for i in range(n - 1): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return mesh(name, v, f, mat=m, smooth=False)


def emblem(m, s=.44):
    t = np.linspace(-1, 1, 90); up_ = [(s * x, s * .50 * (1 - abs(x) ** 2.1) ** 1.12) for x in t]; lo = [(x, -y) for x, y in reversed(up_)]; ribbon("eye", up_ + lo[1:-1], .012, m)
    for r, w in ((.385, .011), (.345, .004), (.15, .011)): a = np.linspace(0, 2 * math.pi, 120, endpoint=False); ribbon("ir", [(s * r * math.cos(x), s * r * math.sin(x)) for x in a], w, m)
    for i in range(24): a = 2 * math.pi * i / 24; ribbon("ray", [(s * r * math.cos(a), s * r * math.sin(a)) for r in (.18, .325 if i % 2 else .295)], .0045, m, closed=False)
    for i in range(-5, 6):
        a = math.radians(90 + i * 12); x0 = 1.20 * math.cos(a); y0 = .22 + .60 * math.sin(a); l_ = .14 if i % 2 else .26
        for k in (1, -1): ribbon("ray", [(s * x0, s * k * y0), (s * (x0 + l_ * math.cos(a)), s * k * (y0 + l_ * math.sin(a)))], .006, m, closed=False)


def base(night=False):
    top = wood("top", (.030, .011, .006), (.125, .046, .021), 1.3, .22, .8, (7, .8, 1)); brass = mat("brass", (.90, .60, .24), .30, .8); lea = leather("lea", (.075, .0052, .0100)); lea2 = leather("lea2", (.036, .0030, .0060)); wd = wood("wd", (.016, .006, .005), (.040, .014, .010), 4)
    o = straight(TW, TH, .46); loft("rim", o, [(.03, .69), (0, .705), (-.014, .728), (-.014, .750), (0, .767), (.020, .776), (.128, .776), (.132, .772)], top); L = lambda d, w, z=.7788: loft("line", inset(o, d), [(0, .7755), (0, z), (w, z), (w, .7755)], brass, cap=False)
    L(.122, .016); panel("lea2", inset(o, .134), .7752, lea2); L(.230, .007, .7775); panel("lea", inset(o, .236), .7758, lea); emblem(brass)
    for y in (-1.42, 1.42):      # a little diamond of brass between emblem and ends
        for s in (.10, .06): ribbon("d", [(0, y + s * 1.5), (s, y), (0, y - s * 1.5), (-s, y)], .007, brass)
    loft("skirt", inset(o, .06), [(0, .70), (.02, .02)], wd)
    a = wood("fa", (.026, .013, .008), (.082, .042, .024), 2.2, .38, .25, (1, 7, 1)); b = wood("fb", (.034, .018, .011), (.104, .055, .032), 2.6, .36, .25, (7, 1, 1)); W_ = .15; vs, fs, ms = [], [], []; n_ = 5
    for i in range(-40, 41):
        for j in range(-40, 41):
            t_ = (i - j) % (2 * n_); r_ = (i * W_, j * W_, n_ * W_, W_) if t_ == 0 else (i * W_, j * W_, W_, n_ * W_) if t_ == 2 * n_ - 1 else None
            if not r_: continue
            x, y, w, h_ = r_; n = len(vs); g = .002; vs += [(x + g, y + g, 0), (x + w - g, y + g, 0), (x + w - g, y + h_ - g, 0), (x + g, y + h_ - g, 0)]; fs.append((n, n + 1, n + 2, n + 3)); ms.append(0 if t_ else 1)
    me = bpy.data.meshes.new("parquet"); me.from_pydata(vs, [], fs); me.materials.append(a); me.materials.append(b)
    for p, k in zip(me.polygons, ms): p.material_index = k
    ob = bpy.data.objects.new("parquet", me); bpy.context.scene.collection.objects.link(ob); ob.rotation_euler = (0, 0, math.radians(45)); mesh("under", [(-6, -7, -.004), (6, -7, -.004), (6, 7, -.004), (-6, 7, -.004)], [(0, 1, 2, 3)], mat=mat("blk0", (.004, .003, .003), .8), smooth=False)
    rug = cloth("rug", (.007, .046, .046), .5, 200); edge = cloth("edge", (.004, .020, .021), .5, 200); gold = mat("thread", (.55, .35, .13), .6, .3); q = straight(1.80, 3.42, .30); loft("rug0", q, [(0, .001), (0, .010), (.02, .013)], edge, cap=False); panel("r0", inset(q, .018), .0128, edge); panel("r1", inset(q, .12), .0140, rug)
    for d, w in ((.105, .014), (.17, .006)): loft("rl", inset(q, d), [(0, .0134), (0, .0156), (w, .0156), (w, .0134)], gold, cap=False)
    if night:
        lamp("SPOT", (-2.6, 3.4, 7.0), (0, 0, .4), 9500, (.40, .56, 1), .05, 52, .35); lamp("AREA", (0, 0, 4.2), (0, 0, 0), 130, (.20, .32, 1), 3.2); blk = mat("bars", (0, 0, 0), 1); e = bpy.data.objects.new("win", None); bpy.context.scene.collection.objects.link(e); d = np.array([2.6, -3.4, -6.6]); d /= np.linalg.norm(d)
        for i in range(-3, 4): rbox("bar", (.08, 4.2, .02), (i * .56, 0, 0), blk, .002, 1, parent=e)
        for j in (-2, -1, 0, 1, 2): rbox("bar", (4.4, .08, .02), (0, j * .78, 0), blk, .002, 1, parent=e)
        e.location = np.array([-2.6, 3.4, 7.0]) + d * 3.6; aim(e, e.location, (0, 0, .4)); e.rotation_euler.rotate_axis("Z", math.radians(24))
        for x in e.children: x.visible_camera = False
    else:
        for y in (-1.25, 1.25): lamp("SPOT", (0, y, 3.6), (0, y * .92, .7), 330, (1, .80, .54), .12, 62, 1.)
        lamp("AREA", (0, 0, 5.2), (0, 0, 0), 125, (1, .92, .82), 4.8)
        for s in (-1, 1): lamp("AREA", (s * 3.4, .4, 2.6), (s * 1.2, 0, 0), 60, (1, .66, .46), 2.4)


def chair():
    """round club chair from above, open side down (-y); the round portrait lies in it"""
    lea = leather("lea", (.010, .090, .076)); br = mat("br", (.90, .60, .24), .28, .85); wd = wood("wd", (.020, .008, .006), (.060, .022, .014), 4); a0, a1, N = math.radians(-38), math.radians(218), 420; R, r0 = .365, .262
    prof = [(0, .44), (0, .70), (.12, .775), (.32, .805), (.5, .812), (.68, .805), (.88, .775), (1, .70), (1, .44)]; v, f = [], []
    for i in range(N):
        t = i / (N - 1); a = a0 + (a1 - a0) * t; e = min(1, min(t, 1 - t) / .045) ** .5; ch = .017 * (abs(math.sin(11 * math.pi * t)) ** .55 - .55); m_ = (R + r0) / 2; h = (R - r0) / 2 * (.35 + .65 * e) + ch
        for u, z_ in prof: r = m_ + h * (1 - 2 * u); v.append((r * math.cos(a), r * math.sin(a), z_ - (1 - e) * .05 + (ch * .9 if .1 < u < .9 else 0)))
    M_ = len(prof)
    for i in range(N - 1):
        for j in range(M_ - 1): f.append((i * M_ + j, i * M_ + j + 1, (i + 1) * M_ + j + 1, (i + 1) * M_ + j))
    f += [tuple(range(M_)), tuple((N - 1) * M_ + j for j in reversed(range(M_)))]; mesh("back", v, f, mat=lea)
    t = np.linspace(a0 + .05, a1 - .05, 120); pts = [(.378 * math.cos(a), .378 * math.sin(a)) for a in t]; ribbon("piping", pts, .010, br, z0=.60, z1=.735, closed=False)
    lathe_("seat", [(.001, .47), (.24, .47), (.262, .455), (.268, .43), (.268, .36), (.001, .36)], lea, 96); lathe_("foot", [(.001, .0), (.30, .0), (.30, .03), (.001, .03)], wd, 96)


def head(who, k, path, w, h, sm):
    q = dict(C[who]); q["arms"] = {}; q["teeth"] = True; q["sit"] = dict(lean=2, head=(TURN.get(who, 6) * 1.5, -4, TURN.get(who, 0) * .35)); r = q["race"]; s0, b0 = MOOD[who]; x = dict(EX[k]); x["mouth-corner-puller"] = x.get("mouth-corner-puller", 0) + s0
    for s in ("left", "right"): x["eyebrows-%s-up" % s] = x.get("eyebrows-%s-up" % s, 0) + b0
    q["face"] = dict(q.get("face") or {}, **{"expression/units/%s/%s" % (r, n): v for n, v in x.items() if v}); person(q, (0, 0, 0), 0, "f")
    s = bpy.context.scene; bpy.context.view_layer.update(); e = [o for o in s.objects if o.name.startswith("fHighPolyEyes")][0]; ys = np.array([v.co[:] for v in e.data.vertices]); cx, cy, cz = (ys.max(0) + ys.min(0)) / 2
    lamp("AREA", (-.55, cy - 1.2, cz + .55), (0, cy, cz - .04), 25, (1, .91, .80), .45); lamp("AREA", (.5, cy - 1.4, cz + .1), (0, cy, cz - .05), 9, (1, .86, .78), .8)
    lamp("AREA", (1.0, cy + .45, cz + .30), (0, cy, cz - .02), 26, (1, .20, .16), .5); lamp("AREA", (-1.0, cy + .5, cz + .35), (0, cy, cz - .02), 22, (.10, .85, .80), .5); lamp("AREA", (0, cy + .5, cz + 1.0), (0, cy, cz + .05), 9, (1, .92, .82), .4)
    a = math.radians(7); d = 2.4; c = camera((0, cy - d * math.cos(a), cz - .055 + d * math.sin(a)), (0, cy, cz - .055), 50, ortho=.45); render(path, w, h, sm, film=True, world=(.05, .05, .055), exposure=.1)


if __name__ == "__main__":
    t = time.time(); m = sys.argv[1]; clear()
    if m in ("day", "night"): f, sm = float(sys.argv[2]), int(sys.argv[3]); base(m == "night"); shot(O + "base_%s.png" % m, round(430 * f), round(860 * f), sm, span=430 * P, world=(.030, .027, .028) if m == "day" else (.008, .012, .026))
    if m == "chair": chair(); lamp("AREA", (0, .5, 2.6), (0, 0, .6), 60, (1, .90, .76), .9); lamp("AREA", (-.9, 1.0, 1.7), (0, 0, .6), 28, (1, .84, .66), .5); lamp("AREA", (1.0, -.4, 1.6), (0, 0, .6), 12, (.7, .9, 1), .6); shot(O + "chair.png", 260, 260, int(sys.argv[2]), span=.84, film=True, world=(.06, .055, .055))
    if m == "face":
        for x in sys.argv[3:]:
            who, fr = (x.split(":") + ["0"])[:2]
            for k in fr: clear(); head(who, int(k), O + "h_%s_%s.png" % (who, k), 240, 300, int(sys.argv[2]))
    print(m, round(time.time() - t, 1))
