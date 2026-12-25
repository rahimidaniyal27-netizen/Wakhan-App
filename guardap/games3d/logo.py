"""six game logos as real 3D things: one light, one camera height, one family"""
from room import *
from PIL import Image, ImageDraw, ImageFont
import sys, time

GOLD = (.83, .52, .17)


def rrect(w, h, r, k=8):
    p = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(k + 1): t = math.radians(a + 90 * i / k); p.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return np.array(p)


def slab(name, w, h, r, t, face, side, back=None):
    o = rrect(w, h, r); N = len(o); b = t * .22
    v = [(x, y, 0) for x, y in inset(o, b)] + [(x, y, b) for x, y in o] + [(x, y, t - b) for x, y in o] + [(x, y, t) for x, y in inset(o, b)]
    f = [tuple(range(N - 1, -1, -1))] + [(k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i) for k in range(3) for i in range(N)] + [tuple(3 * N + i for i in range(N))]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); uv = me.uv_layers.new(name="uv")
    for p in me.polygons:
        for li in p.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (c.x / w + .5, c.y / h + .5)
    me.materials.append(side); me.materials.append(face); me.materials.append(back or face); me.polygons[len(me.polygons) - 1].material_index = 1; me.polygons[0].material_index = 2
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def lathe(name, prof, m, N=96):
    v = [(r * math.cos(a), r * math.sin(a), h) for r, h in prof for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]; f = []
    for k in range(len(prof) - 1):
        for i in range(N): j = (i + 1) % N; f.append((k * N + i, k * N + j, (k + 1) * N + j, (k + 1) * N + i))
    f.append(tuple(range(N - 1, -1, -1))); f.append(tuple((len(prof) - 1) * N + i for i in range(N))); return mesh(name, v, f, mat=m)


SUIT = {"s": ("♠", (22, 20, 24)), "h": ("♥", (190, 18, 34)), "d": ("♦", (190, 18, 34)), "c": ("♣", (22, 20, 24))}
def cardface(rank, suit, path, big=True, W=630, H=880):
    ch, col = SUIT[suit]; im = Image.new("RGB", (W, H), (250, 246, 238)); d = ImageDraw.Draw(im); fs = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n); fb = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", n)
    def corner(t): e = ImageDraw.Draw(t); e.text((78, 92), rank, font=fb(128 if len(rank) == 1 else 100), fill=col, anchor="mm"); e.text((78, 206), ch, font=fs(118), fill=col, anchor="mm")
    corner(im); im = im.rotate(180); corner(im); d = ImageDraw.Draw(im)
    if rank in ("K", "Q", "J"):
        d.rounded_rectangle((165, 120, W - 165, H - 120), 26, outline=(196, 150, 70), width=7); d.rounded_rectangle((180, 135, W - 180, H - 135), 18, fill=(246, 236, 214)); d.text((W / 2, H / 2 - 70), rank, font=fb(270), fill=col, anchor="mm"); d.text((W / 2, H / 2 + 140), ch, font=fs(210), fill=col, anchor="mm")
    else: d.text((W / 2, H / 2), ch, font=fs(470), fill=col, anchor="mm")
    im.save(path); return path


def studio(rim=(1, .25, .2), key=(1, .95, .88), s=1.):
    light("AREA", (-2.6, -3.0, 4.2), (0, 0, .4), 330 * s, key, 2.2); light("AREA", (3.2, -2.4, 1.8), (0, 0, .5), 70 * s, (1, .96, .92), 2.4)
    light("AREA", (2.6, 2.8, 2.6), (0, 0, .6), 300 * s, rim, 1.4); light("AREA", (-2.8, 2.6, 1.6), (0, 0, .6), 190 * s, rim, 1.4)


def pip(at, n, r, m):  # small dish on a face with normal n
    o = lathe("pip", [(0.001, -.01), (r, -.01), (r, .0035), (r * .82, .006), (.001, .006)], m, 40); from mathutils import Vector
    o.rotation_euler = Vector(n).to_track_quat("Z", "Y").to_euler(); o.location = at; return o


def die(size, m, p, at=(0, 0, 0), rot_=(0, 0, 0)):
    e = bpy.data.objects.new("die", None); bpy.context.scene.collection.objects.link(e); rbox("cube", (size,) * 3, (0, 0, 0), m, size * .16, 8, parent=e); h, q, r = size / 2, size * .25, size * .098
    P = {1: [(0, 0)], 2: [(-q, -q), (q, q)], 3: [(-q, -q), (0, 0), (q, q)], 4: [(-q, -q), (q, q), (-q, q), (q, -q)], 5: [(-q, -q), (q, q), (-q, q), (q, -q), (0, 0)], 6: [(-q, -q), (-q, 0), (-q, q), (q, -q), (q, 0), (q, q)]}
    for n, ax in ((5, (0, 0, 1)), (3, (0, -1, 0)), (6, (1, 0, 0)), (1, (-1, 0, 0)), (4, (0, 1, 0)), (2, (0, 0, -1))):
        for a, b in P[n]:
            c = (a, b, h * ax[2]) if ax[2] else (a, h * ax[1], b) if ax[1] else (h * ax[0], a, b); o = pip(c, ax, r, p); o.parent = e
    e.location = at; e.rotation_euler = tuple(math.radians(x) for x in rot_); return e


def pawn(at, m, s=1.):
    a = [(.001, 0), (.235, 0), (.25, .03), (.245, .075), (.20, .105), (.165, .13), (.125, .24), (.092, .38), (.080, .47), (.118, .49), (.122, .515), (.085, .535)]
    c, r = .655, .155; a += [(max(r * math.cos(t), .001), c + r * math.sin(t)) for t in np.linspace(-.88, math.pi / 2, 18)]
    o = lathe("pawn", [(x * s, y * s) for x, y in a], m); o.location = at; return o


def glyph(ch, size, m, depth=.012, bevel=.004, vox=0):
    """one letter as a mesh, centred on what is really seen"""
    c = bpy.data.curves.new("g", "FONT"); c.body = ch; c.size = size; c.extrude = depth; c.bevel_depth = bevel; c.bevel_resolution = 3; c.resolution_u = 24; c.font = bpy.data.fonts.load(D + "tex/vz-b.ttf", check_existing=True)
    o = bpy.data.objects.new("g", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v = np.array([x.co[:] for x in me.vertices]); mid = (v.min(0) + v.max(0)) / 2; me.vertices.foreach_set("co", (v - mid).astype(np.float32).ravel()); me.materials.clear(); me.materials.append(m)
    o = bpy.data.objects.new("glyph", me); bpy.context.scene.collection.objects.link(o)
    if vox:
        r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = vox; bpy.context.view_layer.update(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2
    o.data.shade_smooth() if vox else o.data.shade_auto_smooth() if hasattr(o.data, "shade_auto_smooth") else None
    return o


def lacquer(n, c, r=.16): return mat(n, c, r, coat=1., spec=.6)


def make(k):
    clear()
    if k == "chess":
        bpy.ops.import_scene.gltf(filepath=D + "gltf/Models/ABeautifulGame/glTF/ABeautifulGame.gltf"); keep = {"Knight_W1": (.20, -.34, 0, -122), "King_B": (-.24, .26, 0, 0)}
        for o in list(bpy.data.objects):
            if o.name in keep: x, y, z_, r = keep[o.name]; o.parent = None; o.rotation_mode = "XYZ"; o.scale = (10,) * 3; o.location = (x, y, z_); o.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1], math.radians(r))
            else: bpy.data.objects.remove(o)
        studio((.45, .60, 1), s=1.25); camera((0, -6.2, 2.3), (0, 0, .70), 118)
    if k == "ludo":
        die(.72, lacquer("red", (.62, .010, .018)), mat("w", (.95, .93, .9), .3), (-.02, -.50, .36), (0, 0, 32))
        pawn((-.62, .22, 0), lacquer("g", (.010, .30, .10)), 1.22); pawn((.60, .16, 0), lacquer("b", (.012, .10, .55)), 1.22); pawn((.02, .52, 0), lacquer("y", (.85, .42, .02)), 1.34)
        studio((.35, 1, .8)); camera((0, -6.2, 2.75), (0, 0, .50), 98)
    if k == "court":
        side = mat("side", (.80, .60, .32), .3, .6); hand = [("J", "d", 27), ("Q", "c", 9.5), ("K", "h", -8.5), ("A", "s", -26)]
        for i, (r, s, a) in enumerate(hand):
            m = mat("f%d" % i, tex=cardface(r, s, D + "tex/c_%s%s.png" % (r, s)), rough=.38, coat=.22, spec=.4); o = slab("card%d" % i, .86, 1.2, .075, .022, m, side)
            t = math.radians(a); pv = -.95; o.rotation_euler = (math.radians(68), 0, 0); e = bpy.data.objects.new("e", None); bpy.context.scene.collection.objects.link(e)
            o.rotation_euler = (0, 0, t); o.location = (-math.sin(t) * .95, pv + math.cos(t) * .95 + .02, i * .030); o.parent = e; e.rotation_euler = (math.radians(66), 0, 0); e.location = (0, 0, .70)
        studio((1, .62, .22)); camera((0, -6.2, 1.9), (0, 0, .60), 98)
    if k == "quiz":
        blk = mat("blk", (.018, .017, .020), .28, .4, coat=.6); g = mat("g", GOLD, .2, 1.); red = mat("red", (.66, .008, .014), .10, coat=1., spec=.7)
        lathe("base", [(.001, 0), (.86, 0), (.90, .03), (.90, .10), (.86, .16), (.72, .22), (.70, .24), (.001, .24)], blk); lathe("ring", [(.60, .22), (.715, .22), (.735, .245), (.735, .285), (.715, .31), (.66, .325), (.62, .31)], g)
        R = .62; lathe("dome", [(R, .24), (R, .36)] + [(R * math.cos(t) if t < 1.57 else .001, .36 + .30 * math.sin(t)) for t in np.linspace(.08, math.pi / 2, 26)], red)
        gl = glyph("؟", 1.72, mat("wt", (1, .97, .92), .25, coat=.5), .022, .006, .008); me = gl.data; v = np.array([x.co[:] for x in me.vertices]); v[:, 1] += -.10; rr = np.clip(np.hypot(v[:, 0], v[:, 1]) / R, 0, .995); v[:, 2] += .36 + .30 * np.sqrt(1 - rr ** 2) + .012; me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.update()
        studio((1, .3, .3)); camera((0, -5.0, 4.0), (0, .02, .27), 104)
    if k == "word":
        L = [("ک", (-.39, -.06, .36), 9, (.018, .36, .13)), ("ل", (.41, .02, .36), -11, (.80, .40, .02)), ("م", (.03, .08, 1.085), 4, (.86, .82, .74))]
        for ch, at, a, c in L:
            m = lacquer("t" + ch, c, .2); e = rbox("tile", (.72, .34, .72), at, m, .09, 6); e.rotation_euler = (0, 0, math.radians(a)); ink = mat("i" + ch, (1, .97, .92) if ch != "م" else (.10, .06, .05), .35)
            q = glyph(ch, .78 if ch != "ک" else .70, ink, .010, .004); q.rotation_euler = (math.radians(90), 0, 0); q.location = (0, -.176, 0); q.parent = e
        studio((1, .5, .75)); camera((0, -6.4, 2.5), (0, 0, .70), 104)
    if k == "mafia":
        q = dict(C["don"]); q["sit"] = dict(lean=4, head=(12, 6, 0)); q["skinbright"] = .72; q["wear"] = [w for w in q["wear"] if w["n"] != "fedora"]; obs, b = person(q, (0, 0, 0), -14, "don")
        # own hat: wide brim, pinched crown, red band, pulled over the eyes
        fl = cloth("feltblack", (.012, .011, .013), .25, 420, .8, .15); a = np.linspace(0, 2 * math.pi, 96, endpoint=False); V, F = [], []
        prof = [(.175, -.004), (.178, .0), (.172, .004), (.150, .001), (.125, .000), (.106, .003), (.101, .012), (.100, .030), (.0985, .055), (.094, .085), (.085, .108), (.068, .120), (.045, .121), (.022, .114), (.0008, .110)]
        for r, h in prof:
            for t in a:
                x, y = r * math.cos(t) * .90, r * math.sin(t) * 1.12; brim = max(0, (r - .106) / .07); z_ = h - brim * .020 * math.cos(2 * t + math.pi) * 1.0 + brim * .012
                if h > .06 and r < .100: z_ -= .030 * math.exp(-(x / .020) ** 2) * (h / .12); x *= 1 - .16 * max(0, -math.sin(t)) * (h / .12)
                V.append((x, y, z_))
        N = 96
        for k_ in range(len(prof) - 1):
            for i in range(N): F.append((k_ * N + i, k_ * N + (i + 1) % N, (k_ + 1) * N + (i + 1) % N, (k_ + 1) * N + i))
        F.append(tuple((len(prof) - 1) * N + i for i in range(N))); hat = mesh("hat", V, F, mat=fl, sub=1)
        band = lathe("band", [(.1015, .010), (.1030, .012), (.1022, .036), (.1005, .037)], mat("band", (.42, .012, .02), .45, sheen=.4)); band.scale = (.90, 1.12, 1)
        h = b.P["head"]; ca, sa = math.cos(math.radians(-14)), math.sin(math.radians(-14)); up = b.R["head"] @ np.array([0, -.022, .082]) + h; w_ = np.array([ca * up[0] - sa * up[1], sa * up[0] + ca * up[1], up[2]])
        for o in (hat, band): o.location = w_; o.rotation_euler = (math.radians(9), math.radians(-3), math.radians(-6))
        light("AREA", (-.9, -1.3, 2.7), (0, -.1, 1.35), 46, (1, .90, .78), .35); light("AREA", (1.2, .9, 1.8), (0, 0, 1.3), 120, (1, .05, .06), .7); light("AREA", (-1.2, .9, 1.8), (0, 0, 1.3), 100, (1, .05, .06), .7); light("AREA", (.8, -2.0, 1.1), (0, 0, 1.25), 7, (1, .75, .7), 1.2)
        camera((0, -3.0, 1.36), (0, 0, 1.335), 142)

if __name__ == "__main__":
    px, sm = int(sys.argv[1]), int(sys.argv[2])
    for k in sys.argv[3:]:
        t = time.time(); make(k); render(D + "out/logo_%s_%d.png" % (k, px), px, px, sm, film=True, world=(.10, .10, .11), look="AgX - High Contrast", exposure=.15); print(k, round(time.time() - t, 1), flush=True)
