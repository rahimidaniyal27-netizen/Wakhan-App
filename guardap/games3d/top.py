"""Mafia seen from above: long coffin shaped table, people from above, photographs on the table.
1 stage pixel = U metres; stage 390 x 625, middle of the table = (0, 0), y up = towards the far end."""
from mafia16 import *
import scene as _S
HAT = lambda n, t, b=1.: [dict(n=n, tex="fedora_texture%s.png" % t, rough=.9, bright=b)]
C["kofi"] = dict(C["kofi"], wear=C["kofi"]["wear"] + HAT("fedora_cocked", "_grey", .8)); C["dara"] = dict(C["dara"], wear=C["dara"]["wear"] + HAT("fedora_cocked", "", .75))
C["karim"] = dict(C["karim"], beard=["Moustache"], hairtint=(.25, .2, .18)); C["zaki"] = dict(C["zaki"], beard=["Full_beard"], hairtint=(.3, .28, .27)); C["omar"] = dict(C["omar"], beard=["Moustache"], hairtint=(1.6, 1.6, 1.6))
C["li"] = dict(C["li"], wear=C["li"]["wear"] + [dict(n="glasses", tex="glasses.png", rough=.2, alpha=True)])
TURN = dict(don=-8, mei=7, zaki=-6, nora=8, tomas=6, amara=-7, li=5, ines=-8, kofi=7, hana=-6, omar=6, rosa=-7, sam=5, lady=-8, karim=7, dara=-5)
U = .0088; O = D + "top/"
HW = [(-242, 86), (-236, 92), (112, 122), (128, 121), (236, 84), (242, 78)]      # outline: (y px, half width px), lower end to upper end


def hw(y): ys = [a for a, _ in HW]; return float(np.interp(y, ys, [b for _, b in HW]))


def coffin(grow=0., r=7):
    p = [(78, 242), (122, 120), (92, -242)]; p = p + [(-x, y) for x, y in reversed(p)]; p = np.array(p, float); n = len(p); out = []
    for i in range(n):                                                        # rounded corners
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]; u, v = unit(a - b), unit(c - b); k = min(r * 1.6, 30)
        for t in np.linspace(0, 1, 7): q0, q1 = b + u * k * (1 - t), b + v * k * t; out.append((q0 * (1 - t) + q1 * t) if True else b)
    out = np.array(out)[::-1]; seg = np.linalg.norm(np.roll(out, -1, 0) - out, axis=1); s = np.concatenate([[0], np.cumsum(seg)]); T = np.linspace(0, s[-1], 420, endpoint=False); c = np.vstack([out, out[:1]])
    q = np.stack([np.interp(T, s, c[:, 0]), np.interp(T, s, c[:, 1])], 1) * U
    return inset(q, -grow * U) if grow else q


def shot(path, w, h, sm, cx=0., cy=0., span=None, film=False, world=(.03, .026, .028), exposure=0., look="AgX - Medium High Contrast"):
    """orthographic, straight down; span = width of the picture in metres"""
    c = camera((cx, cy, 8), (cx, cy, 0), 50, ortho=(span or 390 * U) * max(1, h / w)); c.rotation_euler = (0, 0, 0); render(path, w, h, sm, film=film, world=world, exposure=exposure, look=look)


def table():
    top = wood("top", (.010, .005, .004), (.034, .013, .009), 1.6, .26, .7, (7, .8, 1)); wd = wood("wd", (.016, .006, .005), (.040, .014, .010), 4); brass = mat("brass", (.86, .56, .22), .42, .55); lea = leather("lea", (.034, .0034, .0062)); led = mat("led", (1, .02, .03), .5, emit=(1, .035, .045, 5))
    o = coffin(); loft("rim", o, [(.03, .69), (0, .705), (-.012, .728), (-.012, .752), (0, .768), (.018, .775), (.105, .775), (.108, .771)], top)
    a = inset(o, .100); loft("line", a, [(0, .7755), (0, .7785), (.016, .7785), (.016, .7755)], brass, cap=False); panel("lea", inset(o, .112), .7752, lea)
    b = inset(o, .150); loft("line2", b, [(0, .7755), (0, .7772), (.006, .7772), (.006, .7755)], brass, cap=False); eye(brass); loft("skirt", inset(o, .06), [(0, .70), (.02, .02)], wd)
    return dict(top=top, wd=wd, brass=brass, lea=lea, led=led)


def panel(name, o, z_, m, n=70):
    """flat surface of a convex outline, in rows (one big polygon shades with ugly lines)"""
    P_ = np.vstack([o, o[:1]]); ys = np.linspace(o[:, 1].min() + 1e-5, o[:, 1].max() - 1e-5, n); v, f = [], []
    for y in ys:
        a, b = P_[:-1], P_[1:]; k = (a[:, 1] - y) * (b[:, 1] - y) <= 0; a, b = a[k], b[k]; d = b[:, 1] - a[:, 1]; x = np.where(np.abs(d) < 1e-9, a[:, 0], a[:, 0] + (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(np.abs(d) < 1e-9, 1, d)); v += [(x.min(), y, z_), (x.max(), y, z_)]
    for i in range(n - 1): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return mesh(name, v, f, mat=m, smooth=False)


def ribbon(name, pts, w, m, z0=.7752, z1=.7768, closed=True):
    """thin inlay along a line"""
    p = np.array(pts, float); q = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed: q[0] = p[1] - p[0]; q[-1] = p[-1] - p[-2]
    n = np.stack([-q[:, 1], q[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); a, b = p + n * w / 2, p - n * w / 2; N = len(p); v = [(x, y, z1) for x, y in a] + [(x, y, z1) for x, y in b]
    f = [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N if closed else N - 1)]; return mesh(name, v, f, mat=m, smooth=False)


def eye(m):
    """the eye that never sleeps, inlaid in the middle of the table"""
    W_, H_ = .42, .205; t = np.linspace(-1, 1, 90); up = [(W_ * x, H_ * (1 - abs(x) ** 2.1) ** 1.12) for x in t]; lo = [(x, -y) for x, y in reversed(up)]; ribbon("eye", up + lo[1:-1], .009, m)
    for r, w in ((.158, .008), (.143, .003), (.062, .008)): a = np.linspace(0, 2 * math.pi, 120, endpoint=False); ribbon("ir", [(r * math.cos(x), r * math.sin(x)) for x in a], w, m)
    for i in range(24): a = 2 * math.pi * i / 24; ribbon("ray", [(r * math.cos(a), r * math.sin(a)) for r in (.074, .134 if i % 2 else .122)], .0035, m, closed=False)
    for i in range(-6, 7):
        a = math.radians(90 + i * 11); x0 = .56 * math.cos(a); y0 = .10 + .30 * math.sin(a); l_ = .10 if i % 2 else .16
        for s_ in (1, -1): ribbon("ray", [(x0, s_ * y0), (x0 + l_ * math.cos(a), s_ * (y0 + l_ * math.sin(a)))], .0045, m, closed=False)


def floor():
    # dark parquet laid in herringbone, a red carpet under the table
    a = wood("fa", (.028, .014, .009), (.085, .044, .026), 2.2, .42, .15, (1, 7, 1)); b = wood("fb", (.036, .019, .012), (.105, .056, .033), 2.6, .40, .15, (7, 1, 1)); L, W_ = .62, .124
    vs, fs, ms = [], [], []; n_ = 5
    for i in range(-44, 45):
        for j in range(-44, 45):
            t_ = (i - j) % (2 * n_); r_ = (i * W_, j * W_, n_ * W_, W_) if t_ == 0 else (i * W_, j * W_, W_, n_ * W_) if t_ == 2 * n_ - 1 else None
            if not r_: continue
            x, y, w, h_ = r_; n = len(vs); g = .0016; vs += [(x + g, y + g, 0), (x + w - g, y + g, 0), (x + w - g, y + h_ - g, 0), (x + g, y + h_ - g, 0)]; fs.append((n, n + 1, n + 2, n + 3)); ms.append(0 if t_ else 1)
    me = bpy.data.meshes.new("parquet"); me.from_pydata(vs, [], fs); me.materials.append(a); me.materials.append(b)
    for p, k in zip(me.polygons, ms): p.material_index = k
    ob = bpy.data.objects.new("parquet", me); bpy.context.scene.collection.objects.link(ob); ob.rotation_euler = (0, 0, math.radians(45)); ob.location = (0, 0, 0); mesh("under", [(-5, -6, -.004), (5, -6, -.004), (5, 6, -.004), (-5, 6, -.004)], [(0, 1, 2, 3)], mat=mat("blk0", (.004, .003, .003), .8), smooth=False)
    rug = cloth("rug", (.020, .016, .018), .5, 260); edge = cloth("rugedge", (.060, .008, .012), .5, 260); o = coffin(86, 7); loft("rug0", o, [(0, .001), (0, .010), (.02, .013)], edge); loft("rug1", inset(o, .10), [(0, .0132), (.004, .0145)], rug); bl = mat("goldthread", (.45, .28, .10), .6, .3); loft("rug2", inset(o, .085), [(0, .0134), (0, .0150), (.012, .0150), (.012, .0134)], bl, cap=False)


def lamp(*a):
    o = light(*a); o.visible_camera = False; o.visible_glossy = False; return o


def lights(kind):
    light = lamp
    if kind == "dim":
        light("AREA", (0, .3, 3.0), (0, .3, 0), 120, (1, .80, .60), 1.0); light("AREA", (0, -3.6, 3.2), (0, -.4, .7), 90, (1, .82, .68), 2.2); light("AREA", (0, 3.6, 3.2), (0, .4, .7), 60, (1, .82, .68), 2.2)
        for s in (-1, 1): light("AREA", (s * 3.2, .3, 2.6), (s * .8, .1, .2), 110, (1, .30, .24), 2.0)
    if kind == "lit":
        for y in (-1.6, -.55, .55, 1.6): light("AREA", (0, y, 2.6), (0, y, 0), 120, (1, .83, .62), .5)
        light("AREA", (0, -3.6, 3.2), (0, -.4, .7), 130, (1, .86, .72), 2.2); light("AREA", (0, 3.6, 3.2), (0, .4, .7), 90, (1, .86, .72), 2.2)
        for s in (-1, 1): light("AREA", (s * 3.2, .3, 2.6), (s * .8, .1, .2), 150, (1, .62, .46), 2.0)
    if kind == "night":
        # moonlight through a tall window with bars
        light("SPOT", (-2.6, 3.4, 6.0), (.05, 0, .7), 9000, (.46, .62, 1), .04, 44, .35); blk = mat("bars", (0, 0, 0), 1); e = bpy.data.objects.new("win", None); bpy.context.scene.collection.objects.link(e); d = np.array([2.65, -3.4, -5.3]); d /= np.linalg.norm(d)
        for i in range(-3, 4): rbox("bar", (.07, 3.4, .02), (i * .46, 0, 0), blk, .002, 1, parent=e)
        for j in (-2, -1, 0, 1, 2): rbox("bar", (3.6, .07, .02), (0, j * .62, 0), blk, .002, 1, parent=e)
        e.location = np.array([-2.6, 3.4, 6.0]) + d * 3.3; aim(e, e.location, (.05, 0, .7)); e.rotation_euler.rotate_axis("Z", math.radians(24))
        for o_ in e.children: o_.visible_camera = False
        light("AREA", (0, 0, 3.6), (0, 0, 0), 90, (.24, .36, 1), 2.6)


EX = {0: {}, 1: {"mouth-open": .22, "mouth-corner-puller": .12}, 2: {"mouth-open": .46, "mouth-corner-puller": .15, "eyebrows-left-up": .22, "eyebrows-right-up": .22}, 3: {"eye-left-closure": 1., "eye-right-closure": 1.}}
def face(who, k=0):
    q = dict(C[who]); q["arms"] = {}; q["teeth"] = True; q["sit"] = dict(lean=2, head=(TURN.get(who, 6), -3, TURN.get(who, 0) * .3)); r = q["race"]
    q["face"] = dict(q.get("face") or {}, **{"expression/units/%s/%s" % (r, n): w for n, w in EX[k].items()}); person(q, (0, 0, 0), 0, "f")


def shot_face(path, sz, sm):
    s = bpy.context.scene; bpy.context.view_layer.update(); e = [o for o in s.objects if o.name.startswith("fHighPolyEyes")][0]; ys = np.array([v.co[:] for v in e.data.vertices]); cx, cy, cz = (ys.max(0) + ys.min(0)) / 2
    w = mat("wall", (.46, .47, .46), .9); mesh("wall", [(-2, .75, 0), (2, .75, 0), (2, .75, 3), (-2, .75, 3)], [(0, 1, 2, 3)], mat=w, smooth=False); ln = mat("ln", (.05, .05, .055), .9)
    for i in range(-4, 6): z_ = cz - .02 + i * .055; mesh("l", [(-2, .748, z_), (2, .748, z_), (2, .748, z_ + (.0034 if i % 2 else .0065)), (-2, .748, z_ + (.0034 if i % 2 else .0065))], [(0, 1, 2, 3)], mat=ln, smooth=False)
    lamp("AREA", (.35, cy - 1.5, cz + .55), (0, cy, cz - .02), 15, (1, .95, .88), .45); lamp("AREA", (-1.1, cy - .5, cz + .2), (0, cy, cz), 9, (1, .42, .34), .6); lamp("AREA", (1.1, cy + .25, cz + .5), (0, cy, cz), 13, (.75, .85, 1), .5); lamp("AREA", (0, .1, cz + 1.0), (0, .75, cz), 7, (1, .96, .9), .8)
    camera((.02, cy - 1.55, cz + .015), (0, cy, cz - .046), 150); render(path, sz, sz, sm, world=(.05, .05, .055), exposure=.15)


if __name__ == "__main__":
    t = time.time(); mode = sys.argv[1]; clear()
    if mode == "base":
        kind, w, h, sm = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); table(); floor(); lights(kind); shot(O + "base_%s.png" % kind, w, h, sm, span=430 * U, world=(.02, .017, .019) if kind != "night" else (.006, .009, .022))
    if mode == "man":
        for who in sys.argv[4:]:
            clear(); w, sm = int(sys.argv[2]), int(sys.argv[3]); lea = leather("lea", (.085, .010, .015)); wd = wood("wd", (.016, .006, .005), (.040, .014, .010), 4); brass = mat("brass", (.80, .52, .20), .26, 1.); chair16((0, 0, 0), 0, lea, wd, brass); n = ORDER.index(who) + 1; person(pose(who, n, (0, 2, 0)), (0, 0, 0), 0, "s")
            h = mesh("hold", [(-1, -.34, .772), (1, -.34, .772), (1, -1.6, .772), (-1, -1.6, .772)], [(0, 1, 2, 3)], mat=mat("ho"), smooth=False); h.is_holdout = True
            lamp("AREA", (0, -1.3, 2.7), (0, -.1, 1.0), 150, (1, .84, .66), .7); lamp("AREA", (0, 1.1, 2.6), (0, .1, 1.1), 45, (1, .34, .28), 1.0); lamp("AREA", (0, 0, 3.4), (0, 0, 1), 60, (1, .93, .88), 1.6)
            shot(O + "man_%s.png" % who, w, w, sm, cy=-.06, span=1.02, film=True, world=(.05, .045, .05))
    if mode == "face":
        # police photograph: wall with height lines, flash from the front, frames: 0 rest 1 half open 2 open 3 blink
        sz, sm = int(sys.argv[2]), int(sys.argv[3]); fr = [int(c) for c in sys.argv[4]]
        for who in sys.argv[5:]:
            for k in fr:
                clear(); face(who, k); shot_face(O + "face_%s_%d.png" % (who, k), sz, sm)
    print(mode, sys.argv[2:], round(time.time() - t, 1))
