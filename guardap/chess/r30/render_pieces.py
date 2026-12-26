"""chess set of our own look. board F SAMPLES: carpet, table and the 64 squares from straight above (like the approved tables). pieces SIZE SAMPLES: every piece alone, seen
from a little above, without background. The shapes of the pieces come from "A Beautiful Game" (CC BY 4.0, ASWF / MaterialX project), the materials are ours."""
import sys, time; _a = sys.argv; sys.argv = _a[:1]
import rnd
from rnd import *
sys.argv = _a; O2 = D + "chess/"; t0 = time.time()
def board(f, sm):
    rnd.TW = rnd.TH = 191 * P; H = 176 * P; c = H / 4
    def squares(m, s=.44):
        la = wood("la", (.42, .27, .14), (.60, .42, .24), 2.6, .30, .45, (1, 7, 1)); lb = wood("lb", (.52, .36, .20), (.68, .50, .30), 2.2, .30, .45, (7, 1, 1)); da = wood("da", (.085, .030, .016), (.165, .066, .034), 2.4, .28, .55, (1, 7, 1)); db = wood("db", (.10, .036, .018), (.19, .078, .040), 2.0, .28, .55, (7, 1, 1))
        for i in range(8):
            for j in range(8): x, y, g = -H + i * c, -H + j * c, .0012; q = (la, lb)[(i * 3 + j) % 4 < 2] if (i + j) % 2 else (da, db)[(i * 3 + j) % 4 < 2]; mesh("sq", [(x + g, y + g, .7800), (x + c - g, y + g, .7800), (x + c - g, y + c - g, .7800), (x + g, y + c - g, .7800)], [(0, 1, 2, 3)], mat=q, smooth=False)
        mesh("bed", [(-H, -H, .7796), (H, -H, .7796), (H, H, .7796), (-H, H, .7796)], [(0, 1, 2, 3)], mat=mat("bed", (.02, .008, .004), .6), smooth=False)
    rnd.emblem = squares; r_ = rnd.ribbon; rnd.ribbon = lambda n, *a, **k: None if n == "d" else r_(n, *a, **k); c_ = rnd.cloth; rnd.cloth = lambda n, col, *a, **k: c_(n, {"rug": (.007, .016, .060), "edge": (.004, .008, .026)}.get(n, col), *a, **k)
    st_ = rnd.straight; rnd.straight = lambda w, h, r: st_(w, h, .15 if r == .46 else r)
    clear(); rnd.base(False); shot(O2 + "board.png", round(430 * f), round(860 * f), sm, span=430 * P, world=(.030, .027, .028))
def pieces(n, sm):
    src = {"p": "Pawn_Body_%s1", "r": "Castle_%s1", "n": "Knight_%s1", "b": "Bishop_%s1", "q": "Queen_%s", "k": "King_%s"}
    for col in "WB":
        for k, nm in src.items():
            clear(); bpy.ops.import_scene.gltf(filepath=D + "gltf/Models/ABeautifulGame/glTF/ABeautifulGame.gltf"); o = bpy.data.objects[nm % col]; keep = [o] + list(o.children)
            for x in list(bpy.data.objects):
                if x not in keep: bpy.data.objects.remove(x)
            o.location = (0, 0, 0); body = mat("ivory", (.82, .66, .44), .24, coat=.6, sss=.12) if col == "W" else mat("ebony", (.011, .010, .012), .17, coat=.8); gold = mat("gold", (.95, .62, .24), .22, 1.)
            for i, x in enumerate(keep):
                for j in range(len(x.data.materials)): x.data.materials[j] = body
            if k == "n": o.rotation_euler = (*o.rotation_euler[:2], math.radians(62)) if o.rotation_mode != "QUATERNION" else o.rotation_euler; o.rotation_mode = "XYZ"; o.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1], math.radians(62 if col == "B" else 62))
            def box(): bpy.context.view_layer.update(); q = np.array([x.matrix_world @ v.co for x in keep for v in x.data.vertices]); return q.min(0), q.max(0)
            lo, hi = box(); W_, H_ = dict(p=(.047, .066), r=(.050, .072), n=(.052, .083), b=(.049, .090), q=(.052, .099), k=(.053, .106))[k]; fx, fz = W_ / max(hi[0] - lo[0], hi[1] - lo[1]) * (1.04 if k == "n" else 1), H_ / (hi[2] - lo[2]); o.scale = (o.scale[0] * fx, o.scale[1] * fx, o.scale[2] * fz)
            lo, hi = box(); c = (lo + hi) / 2; zz = lo[2];
            el = math.radians(27); d = 1.; m_ = (c[0], c[1], zz + .0475); kk = 1.75 if col == "B" else .50
            lamp("AREA", (c[0] - .20, c[1] - .22, zz + .34), m_, 5.2 * kk, (1, .94, .85), .09); lamp("AREA", (c[0] + .24, c[1] - .16, zz + .12), m_, .9 * kk, (1, .86, .72), .10); lamp("AREA", (c[0] + .13, c[1] + .22, zz + .20), m_, 4.4 * kk, (.80, .90, 1), .10); lamp("AREA", (c[0] - .22, c[1] + .16, zz + .10), m_, 2.4 * kk, (1, .70, .42), .08)
            for x in bpy.data.objects:
                if x.type == "LIGHT": x.visible_glossy = True
            camera((m_[0], m_[1] - d * math.cos(el), m_[2] + d * math.sin(el)), m_, 50, ortho=.118); render(O2 + "%s%s.png" % (col.lower(), k), n, n, sm, film=True, world=(.035, .035, .045), exposure=.1)
if _a[1] == "board": board(float(_a[2]), int(_a[3]))
else: pieces(int(_a[2]), int(_a[3]))
print(round(time.time() - t0, 1))
