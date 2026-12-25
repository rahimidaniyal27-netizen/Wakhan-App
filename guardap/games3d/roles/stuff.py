"""materials, hands, hats, outfits"""
from cloth import *
from logo import lathe
from room import rbox


# ------------------------------------------------------------------ node helper
class NT:
    def __init__(s, name, base=None):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.n, s.l = s.m.node_tree.nodes, s.m.node_tree.links; s.b = s.n["Principled BSDF"]
        for k, v in (base or {}).items(): s.set(k, v)
    def set(s, k, v):
        i = s.b.inputs[k]
        if hasattr(v, "links") or hasattr(v, "is_linked"): s.l.new(v, i)
        else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == "RGBA" else v
    def _in(s, i, v):
        if v is None: return
        if hasattr(v, "is_linked"): s.l.new(v, i)
        else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == "RGBA" else v
    def m_(s, op, a, b=None, c=None):
        x = s.n.new("ShaderNodeMath"); x.operation = op; [s._in(i, v) for i, v in zip(x.inputs, (a, b, c))]; return x.outputs[0]
    def mix(s, f, a, b, blend="MIX"):
        x = s.n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = blend; s._in(x.inputs[0], f); s._in(x.inputs[6], a); s._in(x.inputs[7], b); return x.outputs[2]
    def uv(s):
        t = s.n.new("ShaderNodeTexCoord"); x = s.n.new("ShaderNodeSeparateXYZ"); s.l.new(t.outputs["UV"], x.inputs[0]); return x.outputs[0], x.outputs[1]
    def obj(s): return s.n.new("ShaderNodeTexCoord").outputs["Object"]
    def rest(s): a = s.n.new("ShaderNodeAttribute"); a.attribute_name = "rest"; return a.outputs["Vector"]
    def xyz(s, v): x = s.n.new("ShaderNodeSeparateXYZ"); s.l.new(v, x.inputs[0]); return x.outputs
    def noise(s, scale, detail=3, vec=None, rough=.55, dist=0.):
        x = s.n.new("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; x.inputs["Roughness"].default_value = rough; x.inputs["Distortion"].default_value = dist
        if vec is not None: s.l.new(vec, x.inputs["Vector"])
        return x.outputs["Fac"]
    def voro(s, scale, vec=None, feature="F1"):
        x = s.n.new("ShaderNodeTexVoronoi"); x.feature = feature; x.inputs["Scale"].default_value = scale
        if vec is not None: s.l.new(vec, x.inputs["Vector"])
        return x.outputs["Distance"]
    def ramp(s, f, a, b, lo=0., hi=1.):
        x = s.n.new("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"; s._in(x.inputs[0], f); x.inputs[1].default_value = a; x.inputs[2].default_value = b; x.inputs[3].default_value = lo; x.inputs[4].default_value = hi; return x.outputs[0]
    def bump(s, h, dist, strength=1., normal=None):
        x = s.n.new("ShaderNodeBump"); x.inputs["Distance"].default_value = dist; x.inputs["Strength"].default_value = strength; s.l.new(h, x.inputs["Height"])
        if normal is not None: s.l.new(normal, x.inputs["Normal"])
        return x.outputs[0]
    def edge(s): g = s.n.new("ShaderNodeNewGeometry"); return g.outputs["Pointiness"]


def wool(name, col, stripe=None, weave="twill", p=.0026, amp=.10, bump=.40, sheen=.35, rough=.86, check=None, spec=.18, melange=.16):
    """suit cloth from fabric coordinates (metres): fine diagonal, herringbone or plain weave, stripes, checks"""
    k = NT(name, {"Roughness": rough, "Specular IOR Level": spec, "Sheen Weight": sheen, "Sheen Roughness": .45}); s, t = k.uv(); w2 = 2 * math.pi / p; c = tuple(col)
    if weave == "herring": z_ = k.m_("PINGPONG", s, .011); h = k.m_("SINE", k.m_("MULTIPLY", k.m_("ADD", t, z_), w2))
    elif weave == "plain": h = k.m_("MULTIPLY", k.m_("SINE", k.m_("MULTIPLY", s, w2)), k.m_("SINE", k.m_("MULTIPLY", t, w2)))
    else: h = k.m_("SINE", k.m_("MULTIPLY", k.m_("ADD", t, s), w2))
    f = k.m_("ADD", k.m_("MULTIPLY", h, .5), .5); no = k.noise(900, 2, k.obj()); big = k.noise(9, 3, k.obj()); base_ = k.mix(k.m_("MULTIPLY", f, 1.), tuple(x * (1 - amp) for x in c), tuple(min(1, x * (1 + amp)) for x in c)); base_ = k.mix(k.ramp(no, .3, .7, 0, melange), base_, tuple(min(1, x * 1.9 + .012) for x in c)); base_ = k.mix(k.ramp(big, .3, .7, .0, .22), base_, tuple(x * .72 for x in c))
    if check:
        cc, d1, w1 = check; a = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", s, d1), d1 / 2)), w1); b = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", t, d1), d1 / 2)), w1); base_ = k.mix(k.m_("MULTIPLY", k.m_("ADD", a, b), .30), base_, cc)
    if stripe: cs, d, w = stripe[:3]; a = k.m_("SUBTRACT", 1., k.ramp(k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", s, d), d / 2)), w * .35, w * .75)); base_ = k.mix(k.m_("MULTIPLY", a, stripe[3] if len(stripe) > 3 else .55), base_, cs)
    k.set("Base Color", base_); k.set("Sheen Tint", tuple(min(1, .35 + x * 1.2) for x in c)); hh = k.m_("ADD", k.m_("MULTIPLY", h, .5), k.m_("MULTIPLY", no, 1.2)); k.set("Normal", k.bump(hh, .0006, bump)); return k.m


def cotton(name, col=(.78, .76, .72), stripe=None, rough=.8, sheen=.12, trans=.0):
    k = NT(name, {"Roughness": rough, "Specular IOR Level": .22, "Sheen Weight": sheen}); s, t = k.uv(); w2 = 2 * math.pi / .0016; h = k.m_("MULTIPLY", k.m_("SINE", k.m_("MULTIPLY", s, w2)), k.m_("SINE", k.m_("MULTIPLY", t, w2))); c = k.mix(k.ramp(k.noise(14, 3, k.obj()), .3, .7, 0, .16), tuple(col), tuple(x * .78 for x in col))
    if stripe: cs, d, w = stripe; a = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", s, d), d / 2)), w / 2); c = k.mix(k.m_("MULTIPLY", a, .8), c, cs)
    k.set("Base Color", c); k.set("Subsurface Weight", .15); k.set("Subsurface Radius", (1., .9, .8)); k.set("Subsurface Scale", .002); k.set("Normal", k.bump(k.m_("ADD", k.m_("MULTIPLY", h, .4), k.noise(420, 2, k.obj())), .0004, .5)); return k.m


def silk(name, col, col2=None, d=.011, w=.0035, ang=(1, 1), rough=.34, dots=None, sheen=.2):
    """tie silk: diagonal stripes or small dots, soft shine"""
    k = NT(name, {"Roughness": rough, "Specular IOR Level": .6, "Sheen Weight": sheen, "Anisotropic": .4}); s, t = k.uv(); q = k.m_("ADD", k.m_("MULTIPLY", s, ang[0]), k.m_("MULTIPLY", t, ang[1])); c = tuple(col); out = k.mix(k.ramp(k.noise(30, 2, k.obj()), .3, .7, 0, .3), c, tuple(x * .7 for x in c)); rib = k.m_("SINE", k.m_("MULTIPLY", k.m_("SUBTRACT", s, t), 2 * math.pi / .0011))
    if col2 is not None and not dots: a = k.m_("LESS_THAN", k.m_("FLOORED_MODULO", q, d), w); out = k.mix(a, out, tuple(col2))
    if dots: a = k.m_("SUBTRACT", k.m_("FLOORED_MODULO", k.m_("ADD", s, t), dots), dots / 2); b = k.m_("SUBTRACT", k.m_("FLOORED_MODULO", k.m_("SUBTRACT", s, t), dots), dots / 2); r = k.m_("SQRT", k.m_("ADD", k.m_("MULTIPLY", a, a), k.m_("MULTIPLY", b, b))); out = k.mix(k.m_("LESS_THAN", r, dots * .17), out, tuple(col2))
    k.set("Base Color", out); k.set("Normal", k.bump(rib, .0003, .35)); return k.m


def leather2(name, col, rough=.42, grain=760, coat=.12, wear=.5, bump=.30):
    k = NT(name, {"Specular IOR Level": .5, "Coat Weight": coat, "Coat Roughness": .22}); c = tuple(col); n1 = k.noise(18, 4, k.obj()); v = k.voro(grain, k.obj(), "SMOOTH_F1"); base_ = k.mix(k.ramp(n1, .35, .7, 0, .55), c, tuple(min(1, x * 1.8 + .004) for x in c)); base_ = k.mix(k.ramp(k.edge(), .52, .60, 0, wear), base_, tuple(min(1, x * 3.2 + .03) for x in c)); k.set("Base Color", base_); k.set("Roughness", k.ramp(k.noise(60, 3, k.obj()), .3, .7, rough - .08, rough + .12)); k.set("Normal", k.bump(k.m_("ADD", v, k.m_("MULTIPLY", k.noise(260, 3, k.obj()), .7)), .0006, bump)); return k.m


def metal(name, col=(.86, .55, .20), rough=.22, scratch=.25, dark=.35):
    """brass, steel, silver with fine scratches and darker hollows"""
    k = NT(name, {"Metallic": 1.}); c = tuple(col); n1 = k.noise(35, 4, k.obj()); d = k.ramp(k.edge(), .44, .50, dark, 0); k.set("Base Color", k.mix(d, k.mix(k.ramp(n1, .35, .7, 0, .25), c, tuple(x * .72 for x in c)), tuple(x * .12 for x in c))); k.set("Roughness", k.ramp(k.noise(140, 4, k.obj(), .7), .3, .75, max(.03, rough - .07), rough + .14)); k.set("Normal", k.bump(k.noise(260, 3, k.obj()), .0004, scratch)); return k.m


BRASS = lambda n="brass", r=.2: metal(n, (.88, .56, .20), r)
STEEL = lambda n="steel", r=.24: metal(n, (.56, .57, .60), r)
SILVER = lambda n="silver", r=.14: metal(n, (.82, .83, .87), r)
def plain(name, col, rough=.5, metal_=0., coat=0., spec=.5, emit=None, **k): return mat(name, col, rough, metal_, coat=coat, spec=spec, emit=emit, **k)
def glassmat(name, col=(1, 1, 1), rough=.02, ior=1.5, thin=True):
    """window glass without refraction (light passes), mirrors the lamps"""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n["Principled BSDF"]); tr = n.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*col, 1); gl = n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = rough; fr = n.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = ior; mx = n.new("ShaderNodeMixShader"); l.new(fr.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs["Surface"]); return m


# ------------------------------------------------------------------ hands
FG = ("index", "middle", "ring", "pinky"); FR = dict(index=.0088, middle=.0090, ring=.0085, pinky=.0076, thumb=.0105)
class Hand:
    """fingers of one hand; frame: d = along the fingers, n = out of the palm, s = towards the thumb"""
    def __init__(s, b, side):
        s.b, s.side = b, side; J = lambda n: b.j[n + "_" + side]; s.n0 = unit(np.cross(J("index_01") - J("hand"), J("pinky_01") - J("hand")) * (1 if side == "r" else -1)); s.d0 = unit(J("middle_01") - J("hand")); s.n0 = unit(s.n0 - s.d0 * (s.n0 @ s.d0)); s.s0 = np.cross(s.d0, s.n0); 
        if s.s0 @ (J("index_01") - J("pinky_01")) < 0: s.s0 = -s.s0
        s.flex = {}
    def bn(s, f, k): return "%s_0%d_%s" % (f, k, s.side)
    def frame(s): R = s.b.R["hand_" + s.side]; return R @ s.d0, R @ s.n0, R @ s.s0
    def at(s, d=0., n=0., t=0.): a, b_, c = s.frame(); return s.b.P["hand_" + s.side] + a * d + b_ * n + c * t
    def joint(s, f, k):  # 1..3 joints, 4 = tip
        n = s.bn(f, min(k, 3)); b = s.b; return b.P[n] if k < 4 else b.P[n] + b.R[n] @ (b.tail[n] - b.j[n])
    def set(s, f, m=0, p=None, d=None, spread=0., roll=0.):
        """bend of the three joints in degrees; spread towards the thumb positive"""
        p = m if p is None else p; d = p * .66 if d is None else d; s.flex[f] = [m, p, d, spread, roll]; b = s.b; sg = 1 if (np.cross(s.n0, s.d0) @ s.s0) > 0 else -1
        for k, a in ((1, m), (2, p), (3, d)):
            n = s.bn(f, k); fd = b.tail[n] - b.j[n]; ax = np.cross(fd, s.n0); q = rot(ax, a)
            if k == 1: q = rot(s.n0, spread * sg) @ q @ rot(fd, roll)
            b.Q[n] = q
        b.solve(); return s
    def all(s, m, p=None, d=None, spread=(6, 1, -4, -10)):
        for f, x in zip(FG, spread): s.set(f, m, p, d, x)
        return s
    def thumb(s, *dirs):
        """directions of the three thumb bones in the frame (d, n, s) of the hand"""
        R = s.b.R["hand_" + s.side]
        for k, v in enumerate(dirs):
            n = s.bn("thumb", k + 1); to = R @ (s.d0 * v[0] + s.n0 * v[1] + s.s0 * v[2]); cur = s.b.R[n] @ (s.b.tail[n] - s.b.j[n]); s.b.world(n, arc(cur, to) @ s.b.R[n])
        return s
    def close(s, f, sdf, m=(0, 85), p=(0, 100), d=(0, 70), spread=None, r=None, step=2., order=(1, 2, 3), skin=0.):
        """closes a finger joint by joint until it touches the thing (sdf = distance to its surface)"""
        r = (r or FR[f]) - .0008 + skin; lim = {1: m, 2: p, 3: d}; cur = [m[0], p[0], d[0]]; sp_ = s.flex.get(f, [0, 0, 0, 0, 0])[3] if spread is None else spread
        def hit(k):
            P = [s.joint(f, i) for i in range(1, 5)]; pts = np.concatenate([P[i - 1] + (P[i] - P[i - 1]) * np.linspace(.15 if i == 1 else 0, 1 if i < 3 else .86, 6)[:, None] for i in range(k, 4)]); return (sdf(pts) < r).any()
        s.set(f, *cur, sp_)
        for k in order:
            while cur[k - 1] < lim[k][1]:
                cur[k - 1] += step; s.set(f, *cur, sp_)
                if hit(k): cur[k - 1] -= step; s.set(f, *cur, sp_); break
        return s


def sd_capsule(a, b, r):
    a, b = np.array(a, float), np.array(b, float); ab = b - a; L2 = ab @ ab
    def f(p): t = np.clip(((p - a) @ ab) / L2, 0, 1); return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - r
    return f
def sd_box(c, R, h, r=0.):
    """box: centre, axes in the columns of R, half sizes"""
    c, R, h = np.array(c, float), np.array(R, float), np.array(h, float) - r
    def f(p): q = np.abs((p - c) @ R) - h; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f
def sd_disc(c, n, R, h):
    c, n = np.array(c, float), unit(np.array(n, float))
    def f(p): q = p - c; z_ = q @ n; r = np.linalg.norm(q - z_[:, None] * n, axis=1); a = np.stack([r - R, np.abs(z_) - h], 1); return np.linalg.norm(np.maximum(a, 0), axis=1) + np.minimum(a.max(1), 0)
    return f
def sd_union(*f): return lambda p: np.min([g(p) for g in f], axis=0)


# ------------------------------------------------------------------ shapes
def put(o, c, R):
    """object with its own axes = columns of R at the place c"""
    M_ = Matrix(np.array(R, float).tolist()).to_4x4(); M_.translation = Vector(tuple(c)); obs = o if isinstance(o, (list, tuple)) else [o]
    for x in obs: x.matrix_world = M_ @ x.matrix_world
    return o
def zto(d, up=(0, 0, 1)):
    """axes with z along d; x roughly across up"""
    d = unit(np.array(d, float)); u = np.array(up, float); x = np.cross(u, d); x = unit(x) if np.linalg.norm(x) > 1e-3 else unit(np.cross((0, 1, 0), d)); return np.stack([x, np.cross(d, x), d], 1)
def rod(name, r, a, b, m, N=32, cap=0., r2=None):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; c = max(cap, 1e-5); o = turn(name, [(0, 0), (r - c, 0), (r, c), (r2, L - c), (r2 - c, L), (0, L)], m, N, 40); return put(o, a, zto(b - a))
def turn(name, prof, m, N=96, sharp=30, closed=False):
    """lathe with real edges, open at the ends (a profile that starts at r = 0 closes itself)"""
    P_ = [(max(r, 1e-5), h) for r, h in prof]; t = np.linspace(0, 2 * np.pi, N, endpoint=False); V = np.concatenate([np.stack([r * np.cos(t), r * np.sin(t), np.full(N, h)], 1) for r, h in P_]); n = len(P_); F = [(k * N + i, k * N + (i + 1) % N, ((k + 1) % n) * N + (i + 1) % N, ((k + 1) % n) * N + i) for k in range(n if closed else n - 1) for i in range(N)]; o = mesh(name, V, F, mat=m); return crisp(o, sharp)
def crisp(o, ang=30):
    me = o.data; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); import bmesh; bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang))
    bm.to_mesh(me); bm.free(); return o
def tube(name, pts, r, m, N=16, closed=False, up=None, cap=True, taper=None, flat=1., k=None):
    """round profile along a line (k = points after smoothing)"""
    P = np.array(pts, float)
    if k:
        from scipy.interpolate import splprep, splev
        t, _ = splprep(P.T, s=0, k=min(3, len(P) - 1), per=closed); P = np.array(splev(np.linspace(0, 1, k, endpoint=not closed), t)).T
    n = len(P); T_ = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T_ /= np.maximum(np.linalg.norm(T_, axis=1, keepdims=True), 1e-12); u = np.array(up if up is not None else (0, 0, 1.), float); u = u - T_[0] * (u @ T_[0]); u = unit(u) if np.linalg.norm(u) > 1e-3 else unit(np.cross(T_[0], (1, 0, .3))); V, F = [], []; R_ = np.broadcast_to(r if taper is None else np.array(taper) * r, (n,))
    for i in range(n):
        u = unit(u - T_[i] * (u @ T_[i])); s_ = np.cross(T_[i], u)
        for j in range(N): a = 2 * math.pi * j / N; V.append(P[i] + R_[i] * (u * math.cos(a) * flat + s_ * math.sin(a)))
    for i in range(n if closed else n - 1):
        for j in range(N): a, b = i * N + j, i * N + (j + 1) % N; c, d = ((i + 1) % n) * N + (j + 1) % N, ((i + 1) % n) * N + j; F.append((a, b, c, d))
    if cap and not closed: F.append(tuple(reversed(range(N)))); F.append(tuple((n - 1) * N + j for j in range(N)))
    return mesh(name, V, F, mat=m)


# ------------------------------------------------------------------ hats
def headfit(body, lift=.050, tilt=8, hair=.004):
    """ellipse of the head where a hat sits: centre and half axes (resting head)"""
    F = Face(body); vz = body.vz; hd = body.B[7][:, body.order.index("head")] > .5; bd = np.zeros(len(vz), bool); bd[body.B[4]["body"]] = True; H = vz[hd & bd & ~((np.abs(vz[:, 0]) > .062) & (vz[:, 2] < F.eye[2] + .035))]
    R = rot((1, 0, 0), -tilt); c0 = np.array([0, F.eye[1] + .075, F.eye[2] + lift]); q = (H - c0) @ R; m = np.abs(q[:, 2]) < .012; q = q[m]; y0, y1 = q[:, 1].min(), q[:, 1].max(); a = np.abs(q[:, 0]).max() + hair; c = c0 + R @ np.array([0, (y0 + y1) / 2, 0]); return dict(c=c, R=R, a=a, b=(y1 - y0) / 2 + hair, body=body)


def wear(fit, obs, yaw=0., tilt=0., nod=0., dz=0., dy=0.):
    """things built in hat coordinates (z up, front = -y) onto the posed head"""
    b = fit["body"]; R = b.R["head"] @ fit["R"] @ rot((0, 0, 1), yaw) @ rot((0, 1, 0), tilt) @ rot((1, 0, 0), nod); c = b.R["head"] @ (fit["c"] + fit["R"] @ np.array([0, dy, dz]) - b.j["head"]) + b.P["head"]; put(obs, c, R); fit["Rw"], fit["cw"] = R, c; return obs


def under_hat(S, fit, z0=-.004, grow=1.03):
    """hair only where the hat does not sit: returns flat points and sizes"""
    q = (S - fit["cw"]) @ fit["Rw"]; r = (q[..., 0] / (fit["a"] * grow)) ** 2 + (q[..., 1] / (fit["b"] * grow)) ** 2; ok = q[..., 2] < z0; P, Z = [], []
    for s, k in zip(S, ok):
        i = 0; n = len(k)
        while i < n:
            if not k[i]: i += 1; continue
            j = i
            while j < n and k[j]: j += 1
            if j - i > 2: P.append(s[i:j]); Z.append(j - i)
            i = j
    return np.concatenate(P), Z


def felt(name, col, sheen=.5, bump=.35):
    k = NT(name, {"Roughness": .92, "Specular IOR Level": .12, "Sheen Weight": sheen, "Sheen Roughness": .4}); c = tuple(col); k.set("Sheen Tint", tuple(min(1, .3 + x) for x in c)); n1 = k.noise(24, 4, k.obj()); n2 = k.noise(700, 2, k.obj()); b = k.mix(k.ramp(n1, .3, .7, 0, .30), c, tuple(x * .74 for x in c)); b = k.mix(k.ramp(n2, .35, .7, 0, .16), b, tuple(min(1, x * 1.35 + .01) for x in c)); k.set("Base Color", b); k.set("Normal", k.bump(k.m_("ADD", n2, k.m_("MULTIPLY", k.noise(90, 3, k.obj()), 1.4)), .0008, bump)); return k.m


def ribbonmat(name, col, rough=.42):
    """grosgrain: fine ribs across"""
    k = NT(name, {"Roughness": rough, "Specular IOR Level": .5, "Sheen Weight": .25}); s, t = k.uv(); h = k.m_("SINE", k.m_("MULTIPLY", s, 2 * math.pi / .0022)); k.set("Base Color", k.mix(k.m_("ADD", k.m_("MULTIPLY", h, .5), .5), tuple(x * .75 for x in col), tuple(min(1, x * 1.15) for x in col))); k.set("Normal", k.bump(h, .0004, .6)); return k.m


def fedora(fit, fm, bm, height=.112, brim=.064, front=-.62, back=.55, sideup=.22, pinch=1.15, crease=.72, edge=None, bow=1, band=.036, flare=.0):
    """felt hat with a teardrop crown, pinched front, snapped brim, ribbon with a bow"""
    a, b = fit["a"], fit["b"]; N = 128; ph = np.linspace(0, 2 * np.pi, N, endpoint=False); from scipy.interpolate import PchipInterpolator as PI
    pr = PI(*zip(*[(0, .0), (.16, .30), (.34, .62), (.46, .80), (.55, .895), (.63, .945), (.72, .968), (.85, .988), (1, 1.)])); pz = PI(*zip(*[(0, .985), (.16, .985), (.34, .975), (.46, .945), (.55, .88), (.63, .78), (.72, .60), (.85, .30), (1, 0)])); U = np.linspace(0.012, 1, 44); V, F = [], []
    fr = np.cos(ph + np.pi / 2 + np.pi) * 1.                                                                                # +1 at the front (-y)
    def ell(p, k): return np.stack([k * a * np.cos(p), k * b * np.sin(p)], 1)
    for u in U:
        r, h = float(pr(u)), float(pz(u)); xy = ell(ph, r); x, y = xy[:, 0], xy[:, 1]; f = -y / b; z_ = h * height * (1 + .075 * f * (h > .5) + .0 * r); top = smooth(.55, .95, h)
        tear = np.exp(-(x / (.030 - .006 * f)) ** 2) * smooth(1.02, .55, np.abs(y + .012) / b); z_ = z_ - crease * .034 * tear * top * (1 + .25 * f)
        pn = np.exp(-((np.abs(x) - .040) / .020) ** 2) * smooth(.45, .95, f) * smooth(.30, .85, h) * pinch; y = y + pn * .015; x = x * (1 - .20 * smooth(.35, .95, f) * smooth(.35, .95, h) * pinch * .8)
        V.append(np.stack([x, y, z_], 1))
    W_ = 16
    for i in range(1, W_ + 1):
        t = i / W_; f = -np.sin(ph); sd = np.abs(np.cos(ph)); w = brim * (1 + .06 * f); lift_ = front * smooth(-.1, 1, f) + back * smooth(-.1, 1, -f) + sideup * sd ** 2; k_ = np.stack([np.cos(ph), np.sin(ph)], 1) * np.array([1, 1]); nrm = np.stack([np.cos(ph) / a, np.sin(ph) / b], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); d = t * w; xy = ell(ph, 1.) + nrm * d[:, None] * (1 - .05 * np.abs(lift_) * t)[:, None]; z_ = lift_ * brim * .42 * t ** 1.7 - .0025 * np.sin(np.pi * t) + flare * t; V.append(np.stack([xy[:, 0], xy[:, 1], z_], 1))
    n = len(V); V = np.concatenate(V)
    for i in range(n - 1):
        for j in range(N): F.append((i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j))
    F.append(tuple(reversed(range(N)))); o = mesh("fedora", V, F, mat=fm); m = o.modifiers.new("so", "SOLIDIFY"); m.thickness = .0026; m.offset = 1; m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; res = [o]
    if edge:                                                                                                                # bound edge
        e = V[-N:]; res.append(tube("edge", e + [0, 0, .0013], .0026, edge, 10, closed=True))
    # ribbon round the crown, follows it
    bh = band; bv, bf, uv = [], [], []; zs = [(.0030, .001), (.0036, .003), (.0036, bh - .002), (.0030, bh)]
    for i, (o_, h) in enumerate(zs):
        u = np.interp(1 - h / height, [0, 1], [0, 1]); uu = np.linspace(0, 1, 200); hh = pz(uu); q = float(uu[np.argmin(np.abs(hh * height - h))]); r = float(pr(q)); xy = ell(ph, r); x, y = xy.T; f = -y / b; hn = h / height; pn = np.exp(-((np.abs(x) - .040) / .020) ** 2) * smooth(.45, .95, f) * smooth(.30, .85, hn) * pinch; y = y + pn * .015; x = x * (1 - .20 * smooth(.35, .95, f) * smooth(.35, .95, hn) * pinch * .8); nn = np.stack([x / a ** 2, y / b ** 2], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); x = x + nn[:, 0] * o_; y = y + nn[:, 1] * o_; bv.append(np.stack([x, y, np.full(N, h * (1 + .0))], 1)); uv.append(np.stack([ph * (a + b) / 2, np.full(N, h)], 1))
    bv = np.concatenate(bv); uv = np.concatenate(uv); uvx = np.concatenate([uv, uv + [2 * np.pi * (a + b) / 2, 0]]); ft = []
    for i in range(len(zs) - 1):
        for j in range(N): k_ = (j + 1) % N; bf.append((i * N + j, i * N + k_, (i + 1) * N + k_, (i + 1) * N + j)); n_ = len(zs) * N; e_ = n_ if k_ == 0 else 0; ft.append((i * N + j, i * N + k_ + e_, (i + 1) * N + k_ + e_, (i + 1) * N + j))
    bo = mesh("band", bv, bf, uvx, ft, bm); m = bo.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; res.append(bo)
    if bow:                                                                                                                  # flat bow at the side
        s_ = bow; x0 = s_ * (a + .0052); 
        for k, (w, h, t_, dx) in enumerate(((.050, bh * .80, .0035, 0), (.012, bh * .96, .0055, .0015))):
            q = rbox("bow", (t_, w, h), (x0 + s_ * dx, .004, bh * .52), bm, .0016, 3); uvl = q.data.uv_layers.new(name="uv"); co = np.array([v.co[:] for v in q.data.vertices]); uvl.data.foreach_set("uv", (co[[l.vertex_index for l in q.data.loops]][:, [1, 2]]).astype(np.float32).ravel()); res.append(q)
    return res


# ------------------------------------------------------------------ suit
S_JACKET, S_SHIRT, S_CUFF, S_BTN, S_SLBTN, S_TROUSER = (1, 18, 17, 20, 21, 19, 22), (14, 10), (12, 11, 13, 15), (2, 3), (4, 5, 6, 7, 8, 9), (0, 16)
# outlines on the pattern pieces, in pixels of the 512 pattern picture (17 = right front, 18 = left front, 1 = back, 14 = shirt front)
TIE_ = {14: [(203.8, 40.5), (210.6, 42), (211.3, 53), (209, 57.5), (200, 79), (184, 97), (186.8, 70), (195.6, 55.2), (194.6, 51), (196.8, 45)]}; KNOT = {14: [(203.8, 40.0), (210.8, 41.5), (211.6, 53), (208.6, 57.8), (195.4, 55.6), (194.2, 51), (196.6, 44.6)]}
BACKC = [(48, 36), (55, 62.8), (70, 69.6), (83, 72), (100, 69), (112.5, 62), (118, 36)]
COLLAR = {17: [(246, 40), (245.6, 75), (248.2, 88), (253.4, 91.6), (264, 85.4), (280, 79), (280, 40)], 18: [(311, 40), (311.2, 75), (310.4, 88), (305.4, 91.2), (295, 84.8), (282, 80), (282, 40)], 1: BACKC}
NOTCH = {17: [(264.3, 84.6), (254.4, 91.2), (247.8, 96.0), (247.6, 102), (254.6, 122), (262, 143), (267.5, 159), (268.6, 167), (290, 167), (290, 76)], 18: [(294.7, 84.0), (304.4, 90.8), (311.6, 95.4), (311.6, 103), (304.2, 133), (298.4, 157), (293.4, 174), (278, 174), (278, 76)]}
PEAK = {17: [(264.6, 84.0), (252.0, 90.6), (241.6, 83.0), (238.2, 87.0), (243.5, 105), (253.5, 131), (263, 154), (268.6, 168), (290, 168), (290, 76)], 18: [(294.4, 83.4), (307.0, 90.2), (318.0, 82.6), (321.6, 86.6), (316.6, 105), (308, 133), (299.8, 158), (293.4, 175), (278, 175), (278, 76)]}
SHAWL = {17: [(281, 36), (243.5, 36), (242.6, 70), (243.6, 95), (249.6, 121), (259, 146), (268.6, 168), (290, 168), (290, 36)], 18: [(281, 36), (313, 36), (314.2, 70), (313.6, 95), (308, 121), (300.6, 148), (293.4, 175), (278, 175)], 1: BACKC}
POCKET = {18: [(312.6, 121.5), (331.6, 117.2), (332.2, 122.6), (313.2, 127.0)]}


def suit(body, trousers=False, grow=0., cuffs=False):
    drop = (() if trousers else S_TROUSER) + (() if cuffs else S_CUFF); g = garment("male_elegantsuit01", body, drop)
    if grow: N = g.normals(); m = np.isin(np.arange(len(g.V)), [i for f, p in zip(g.F, g.piece) if p in S_JACKET for i in f]); g.V = g.V + N * (grow * m)[:, None]
    g.sb = [np.mean([g.V[f].mean(0) for f, q in zip(g.F, g.piece) if q == k], axis=0) for k in S_SLBTN if (g.piece == k).any()]; h = g.keep(~np.isin(g.piece, S_BTN + S_SLBTN)); h.sb = g.sb; return h


def along_suit(body):
    """direction of the cloth: down the body, along the arms"""
    b = body
    def f(V, p):
        x = V[:, 0].mean()
        if abs(x) > .25 or (abs(x) > .17 and np.ptp(V[:, 0]) > .2): s = "l" if x > 0 else "r"; a = unit(b.j["hand_" + s] - b.j["upperarm_" + s]); return V @ a
        return V[:, 2]
    return f


def pin_suit(body, g, front=.45, lapel=.085, fixed=S_SHIRT + S_CUFF):
    """collar, shirt, tie, closed front and cuffs of the shirt go with the body; the rest is free"""
    V = g.V; x, y, h = V.T; pin = np.zeros(len(V)); fx = np.unique([i for f, p in zip(g.F, g.piece) if p in fixed for i in f]).astype(int); pin[fx] = 1
    j = body.j; z0 = j["neck_01"][2]; ax = np.abs(x); low = z0 - front; w = np.interp(h, [low - .05, low, z0 - .12, z0], [.012, .02, lapel, lapel + .02]); pin = np.maximum(pin, np.clip((w - ax) / .03, 0, 1) * (y < j["spine_03"][1]) * smooth(low - .16, low - .05, h)); pin = np.maximum(pin, smooth(z0 - .055, z0 - .03, h) * (ax < .10)); return pin


# ------------------------------------------------------------------ things lying on the cloth, drawn on the pattern
def denser(g, levels=1):
    """finer and smoother mesh with the same coordinates"""
    o = mesh("tmp", g.X if g.X is not None else g.V, g.F, g.UV, g.FT); me = o.data; me.polygons.foreach_set("material_index", (g.piece).astype(np.int32)); [me.materials.append(None) for _ in range(int(g.piece.max()) + 1)]; ra = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); ra.data.foreach_set("vector", g.V.astype(np.float32).ravel()); sd = o.modifiers.new("sd", "SUBSURF"); sd.levels = levels; sd.uv_smooth = "NONE"; sd.boundary_smooth = "PRESERVE_CORNERS"
    dg = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = len(q.vertices); X = np.empty(n * 3, np.float32); q.vertices.foreach_get("co", X); L = np.empty(len(q.loops), np.int32); q.loops.foreach_get("vertex_index", L); st = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("loop_start", st); to = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("loop_total", to); pi = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("material_index", pi); u = np.empty(len(q.loops) * 2, np.float32); q.uv_layers[0].data.foreach_get("uv", u); r = np.empty(n * 3, np.float32); q.attributes["rest"].data.foreach_get("vector", r)
    h = Garment(r.reshape(-1, 3), [L[a:a + b].tolist() for a, b in zip(st, to)], u.reshape(-1, 2), [list(range(a, a + b)) for a, b in zip(st, to)], None, pi, g.name, g.hide); h.X = X.reshape(-1, 3).astype(float); bpy.data.objects.remove(o); return h


def polydist(q, poly):
    """signed distance to an outline (inside positive)"""
    p = np.array(poly, float); a, b = p, np.roll(p, -1, 0); d = np.full(len(q), 1e9); ins = np.zeros(len(q), bool)
    for u, v in zip(a, b):
        e = v - u; t = np.clip(((q - u) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(q - u - t[:, None] * e, axis=1)); c = ((u[1] > q[:, 1]) != (v[1] > q[:, 1])); x = (v[0] - u[0]) * (q[:, 1] - u[1]) / (v[1] - u[1] if v[1] != u[1] else 1e-12) + u[0]; ins ^= c & (q[:, 0] < x)
    return np.where(ins, d, -d)


PX = .0037                       # metres of one pattern pixel
def layer(g, outline, off=(.0018, .0045), fine=2, roll=.012, lift=None, name="lay", flat=0, xz=False):
    """a second piece of cloth on the simulated garment: outline per pattern piece; off = height at the inner side / at the edge. Exact edges by cutting"""
    N = g.normals(g.X); X0 = g.X; parts = []; k = np.isin(g.piece, list(outline)); cen = np.array([g.UV[t].mean(0) if q else (0, 0) for t, q in zip(g.FT, k)]); near = np.zeros(len(g.F), bool)
    for p, o in outline.items(): i = np.where(g.piece == p)[0]; near[i] = polydist(np.array([g.V[g.F[t]].mean(0)[[0, 2]] for t in i]) / PX if xz else np.stack([cen[i, 0] * 512, (1 - cen[i, 1]) * 512], 1), np.array(o) / PX if xz else o) > -5
    gg = Garment(g.V, g.F, g.UV, g.FT, None, g.piece, g.name, None); gg.X = g.X; h = denser(gg.keep(near), fine); T_ = cKDTree(g.X); nn = h.normals(h.X); nn0 = N[T_.query(h.X)[1]]; s_ = np.sign((nn * nn0).sum(1)); s_[s_ == 0] = 1; nn = nn * s_[:, None]; Xo = h.X.copy()
    if flat:                                                                                                 # iron it: relax the piece, but keep it above the cloth below
        w0 = h.weld(6); smooth_mesh(w0, flat, .6); D_, I_ = cKDTree(w0.V).query(h.V); h.X = w0.X[I_]; nw = w0.normals(w0.X); ns = Garment(w0.V, w0.F, w0.UV, w0.FT, None, w0.piece); ns.X = nw; smooth_mesh(ns, 12, .6, False); nw = ns.X / np.maximum(np.linalg.norm(ns.X, axis=1, keepdims=True), 1e-9); nn = nw[I_]; s_ = np.sign((nn * nn0).sum(1)); s_[s_ == 0] = 1; nn = nn * s_[:, None]; up_ = ((Xo - h.X) * nn).sum(1); ug = Garment(w0.V, w0.F, w0.UV, w0.FT, None, w0.piece); u0 = np.zeros(len(w0.V)); np.maximum.at(u0, I_, np.maximum(up_, 0))
        for _ in range(6): ug.X = np.repeat(u0[:, None], 3, 1); smooth_mesh(ug, 4, .6, False); u0 = np.maximum(ug.X[:, 0], u0 * .9)
        h.X = h.X + nn * u0[I_][:, None]
    out = []
    for p, o in outline.items():
        m = h.piece == p
        if not m.any(): continue
        uv = np.zeros((len(h.V), 2)); idx = np.array([i for f, q in zip(h.F, m) if q for i in f]); ui = np.array([i for f, q in zip(h.FT, m) if q for i in f]); uv[idx] = h.UV[ui]; sd = np.full(len(h.V), -1e3); sd[idx] = polydist(h.V[idx][:, [0, 2]] / PX if xz else np.stack([uv[idx, 0] * 512, (1 - uv[idx, 1]) * 512], 1), np.array(o) / PX if xz else o) * PX; e = off[0] + (off[1] - off[0]) * np.exp(-np.maximum(sd, 0) / roll)
        if lift is not None: e = e + lift(h.V if xz else uv * 512 * (1, -1) + (0, 512), sd)
        q = Garment(h.V, [f for f, z_ in zip(h.F, m) if z_], h.UV, [f for f, z_ in zip(h.FT, m) if z_], None, h.piece[m], name, None); q.X = h.X + nn * e[:, None]; out.append(cut(q, lambda V, sd=sd: sd))
    return out


def lay(gs, m, along=None, solid=.0022, sub=0, name="lay", orig=None):
    """shows the cut pieces of layer()"""
    r = []
    for h in gs:
        uv = fabric(h, along) if along else None; o = build(h, lambda p: m, uv, sub=sub, name=name, solid=solid); r.append(o)
        n_ = h.normals(h.X)
        md = o.modifiers["so"]; md.offset = -1.
    return r


def surf(g, piece, uvpx, up=(0, 0, 1)):
    """place on the simulated cloth given by a point of the pattern: position and axes (across, up, out)"""
    k = np.where(g.piece == piece)[0]; c = np.array([g.UV[g.FT[i]].mean(0) for i in k]); q = np.stack([c[:, 0] * 512, (1 - c[:, 1]) * 512], 1); i = k[np.argsort(np.linalg.norm(q - np.array(uvpx), axis=1))[:6]]; N = g.normals(g.X); vs = np.unique([v for j in i for v in g.F[j]]); p = np.mean([g.X[g.F[j]].mean(0) for j in i[:2]], axis=0); n = unit(N[vs].mean(0)); u = np.array(up, float); u = unit(u - n * (u @ n)); return p, np.stack([np.cross(u, n), u, n], 1)


def cuff_geo(rest, side, length=.062, out=.006, ease=.0050, slim=.004):
    """shirt cuff round the resting wrist: points, faces, uv (rigid with the forearm)"""
    b = rest; B = b.B; w = b.j["hand_" + side]; ax = unit(w - b.j["lowerarm_" + side]); V = b.vz; k = B[7][:, b.order.index("lowerarm_" + side)] + B[7][:, b.order.index("hand_" + side)] > .8; bd = np.zeros(len(V), bool); bd[B[4]["body"]] = True; Q = V[k & bd]; a = (Q - w) @ ax
    q0 = Q[np.abs(a + .014) < .010] - w; q0 = q0 - np.outer(q0 @ ax, ax); c0 = q0.mean(0); vt = np.linalg.svd(q0 - c0)[2]; e1 = vt[0]; e2 = np.cross(ax, e1); r1 = np.abs((q0 - c0) @ e1).max() + ease; r2 = np.abs((q0 - c0) @ e2).max() + ease; N = 64; vs, fs, uv = [], [], []; R = [(-length, -slim), (-length * .5, -slim * .6), (-.010, .0002), (out - .003, .0014), (out - .0006, .0012), (out, .0004), (out - .0006, -.0004), (out - .003, -.0006), (-length * .5, -.0012 - slim)]
    for x, dr in R:
        for i in range(N): t = 2 * math.pi * i / N; vs.append(w + c0 + ax * x + e1 * (r1 + dr) * math.cos(t) + e2 * (r2 + dr) * math.sin(t)); uv.append((t * .032, x))
    for j in range(len(R) - 1):
        for i in range(N): fs.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
    J = lambda n: b.j[n + "_" + side]; d = unit(J("pinky_01") - J("index_01")); d = unit(d - ax * (d @ ax)); t = math.atan2(d @ e2, d @ e1); p = w + c0 - ax * .010 + e1 * (r1 + .0012) * math.cos(t) + e2 * (r2 + .0012) * math.sin(t); n = unit(e1 * math.cos(t) / r1 + e2 * math.sin(t) / r2); return np.array(vs), fs, np.array(uv), p, n


def cuff_col(rest, side):
    """the cuff as a body the sleeve rests on"""
    V, F, uv, p, n = cuff_geo(rest, side); W = np.zeros((len(V), len(rest.order))); W[:, rest.order.index("lowerarm_" + side)] = 1; k = 64 * 5; return dict(name="cuffc_" + side, V=V[:k], W=W[:k], F=[f for f in F if max(f) < k])


def cuff(b, rest, side, m, link=None):
    V, F, uv, p, n = cuff_geo(rest, side); l = "lowerarm_" + side; T = lambda q: (np.asarray(q) - b.j[l]) @ b.R[l].T + b.P[l]; o = mesh("cuff", T(V), F, uv, F, m, sub=1); r = [o]
    if link: k_ = turn("link", [(0, .0052), (.0040, .0050), (.0058, .0040), (.0062, .0025), (.0050, .0008), (.0022, 0), (.0022, -.004)][::-1], link, 40, 40); put(k_, T(p), zto(b.R[l] @ n)); r.append(k_)
    return r


def smoke(path, w, h, src, seed=1, steps=420, rise=1.0, drift=.0, width=1.):
    """a small fluid simulation: thin smoke that rises from src (x, y in 0..1 of the picture) -> alpha map (h, w)"""
    p = CACHE + "smoke_%s.npy" % hashlib.md5(repr((w, h, src, seed, steps, rise, drift, width)).encode()).hexdigest()[:12]
    if os.path.exists(p): return np.load(p)
    H, W = 450, 360; rs = np.random.RandomState(seed); D = np.zeros((H, W), np.float32); U = np.zeros((H, W), np.float32); V = np.zeros((H, W), np.float32); y, x = np.mgrid[0:H, 0:W].astype(np.float32); sx, sy = src[0] * W, src[1] * H; ky = np.fft.fftfreq(H)[:, None] * 2 * np.pi; kx = np.fft.fftfreq(W)[None] * 2 * np.pi; k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1; ph = rs.uniform(0, 6, 8)
    s_ = lambda A, a, b: cv2.remap(A, a, b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    for t in range(steps):
        jx = sx + 1.2 * np.sin(t * .031 + ph[0]) + .8 * np.sin(t * .083 + ph[1]); b = np.exp(-(((x - jx) / (1.5 * width)) ** 2 + ((y - sy) / 1.6) ** 2)); D += b * .55; V -= b * .55 * rise; U += b * (.10 * np.sin(t * .047 + ph[2]) + .07 * np.sin(t * .121 + ph[3])) + drift * b
        V -= D * .012 * rise; n1 = np.sin(y * .045 + t * .035 + ph[4]) * np.cos(x * .06 + ph[5]) + .6 * np.sin(y * .11 - t * .05 + ph[6]); U += n1 * .0035 * (D > .002) * smooth(0, 160, sy - y)
        fu, fv = np.fft.fft2(U), np.fft.fft2(V); dv = (kx * fu + ky * fv) / k2; fu -= kx * dv; fv -= ky * dv; dc = np.exp(-k2 * .012); U = np.real(np.fft.ifft2(fu * dc)).astype(np.float32) * .9985; V = np.real(np.fft.ifft2(fv * dc)).astype(np.float32) * .9985; U, V = s_(U, x - U, y - V), s_(V, x - U, y - V); D = s_(D, x - U, y - V) * .9965
    A = cv2.resize(D, (w, h), interpolation=cv2.INTER_CUBIC); A = np.clip(A, 0, None); A = 1 - np.exp(-A * .8); np.save(p, A.astype(np.float32)); return A


# ------------------------------------------------------------------ helpers for things on people
def on_cloth(g, pts, h=.004, front=True, body=None):
    """points (x, z) of the resting front view -> places on the simulated cloth, h above it; also the normals"""
    N0 = g.normals(g.V); N = g.normals(g.X); m = (N0[:, 1] < -.15) if front else (N0[:, 1] > .15); c = (g.V[m] * [1, 0, 1]).copy(); ids = np.where(m)[0]; ym = g.V[m][:, 1]; T_ = cKDTree(g.V[m][:, [0, 2]]); out, nn = [], []
    for x, z_ in pts:
        d, i = T_.query([x, z_], k=8); i = i[np.argsort(ym[i])[:4]] if front else i[np.argsort(-ym[i])[:4]]; w = 1 / (np.linalg.norm(g.V[ids[i]][:, [0, 2]] - [x, z_], axis=1) + 1e-4); w /= w.sum(); n = unit((N[ids[i]] * w[:, None]).sum(0)); p = (g.X[ids[i]] * w[:, None]).sum(0); sg = 1; out.append(p + n * h * sg); nn.append(n)
    return np.array(out), np.array(nn)


def glove(p, side, m, up=.045, th=.0016, seam=None, drop=True):
    """glove = the hand itself, a little thicker, with a cuff over the wrist"""
    b = p.b; B = p.B; W = B[7]; keep_b = [i for i, x in enumerate(b.order) if x.endswith("_" + side) and x.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]; q = b.skin(b.vz, W); hw = W[:, keep_b].sum(1); ax0 = unit(b.j["hand_" + side] - b.j["lowerarm_" + side]); al = (b.vz - b.j["hand_" + side]) @ ax0; la = W[:, b.order.index("lowerarm_" + side)] + hw
    k = (la > .5) & (al > -up); f = [i for i, x in enumerate(B[2]) if k[x].all()]; g = Garment(b.vz, [B[2][i] for i in f], B[1], [B[3][i] for i in f]); g.X = q; g = g.keep(np.ones(len(f), bool)); N = g.normals(g.X); c = g.X.mean(0); a = (g.V - b.j["hand_" + side]) @ ax0; g.X = g.X + N * (th + .0030 * smooth(-.012, -up, a))[:, None]; o = build(g, lambda q_: m, sub=2, name="glove", solid=.0012); 
    if drop: p.hide |= (la > .5) & (al > -up + .012)
    return o


def scalp_mask(sf, line=1.75, soft=.10): return scalpm(sf.fx, sf.fz, sf.P[..., 1], sf.F, line, soft) * sf.m


def afro(p, m, R=.050, n=9000, curl=.0036, pitch=.0085, k=46, seed=3, line=1.72, up=.25, base_=(.008, .005, .004), shape_=None, r0=.00016):
    """natural curly hair: spirals from the scalp to a round outline"""
    sf = p.sf; b = p.b; q = scalp_mask(sf, line) * sf.area; ys, xs = np.where(q > 1e-12); rs = np.random.RandomState(seed); w = q[ys, xs]; w = np.minimum(w, np.percentile(w, 99)); n = int(n * max(HAIRK[0], .3)); i = rs.choice(len(ys), n, p=w / w.sum()); P0 = sf.P[ys[i], xs[i]]; Nn = sf.n[ys[i], xs[i]]; F = sf.F; c = np.array([0, F.eye[1] + .085, F.eye[2] + .035]); d = Nn * .55 + (P0 - c) / np.linalg.norm(P0 - c, axis=1, keepdims=True) * .75 + [0, 0, up]; d /= np.linalg.norm(d, axis=1, keepdims=True); L = R * rs.uniform(.72, 1.06, n)
    h_ = (P0[:, 2] - F.eye[2]) / F.h; a_ = np.abs(P0[:, 0]) / F.h; fr = P0[:, 1] < F.eye[1] + .05; edge_ = np.where(fr, smooth(-.05, 1.05, h_ - (line - .55 * smooth(.9, 1.9, a_))), 1.); L = L * (.30 + .70 * edge_)
    t = np.linspace(0, 1, k)[None, :, None]; a = np.cross(d, rs.normal(0, 1, (n, 3))); a /= np.linalg.norm(a, axis=1, keepdims=True); b_ = np.cross(d, a); ph = rs.uniform(0, 6.28, (n, 1)); pt = pitch * rs.uniform(.7, 1.5, (n, 1)); cr = curl * rs.uniform(.6, 1.5, (n, 1)); ang = 2 * np.pi * t[..., 0] * L[:, None] / pt + ph; env = smooth(0, .18, t[..., 0]); S = P0[:, None] + d[:, None] * (t * L[:, None, None]) + a[:, None] * (np.cos(ang) * cr * env)[..., None] + b_[:, None] * (np.sin(ang) * cr * env)[..., None]; bend = nd.gaussian_filter1d(rs.normal(0, 1, (n, k, 3)), 9, axis=1) * .016 * t; S = S + bend; S[..., 2] -= .10 * L[:, None] * t[..., 0] ** 2
    T_ = lambda q_: (q_ - b.j["head"]) @ b.R["head"].T + b.P["head"]
    # dark core: the scalp blown up
    hd = np.where(b.B[7][:, b.order.index("head")] > .5)[0]; V = b.vz; fm = [f for f in b.B[2] if all(V[j][2] > F.eye[2] - .06 for j in f)]; g = Garment(V, fm); g = g.keep(np.ones(len(fm), bool)); m_ = cKDTree(P0).query(g.V)[0] < .012; m_ &= ~((g.V[:, 1] < F.eye[1] + .045) & (g.V[:, 2] < F.eye[2] + (line + .45) * F.h)); kf = np.array([m_[f].all() for f in g.F]); g = g.keep(kf); nn = g.normals(); s_ = np.sign(((g.V - c) * nn).sum(1)); g.X = T_(g.V + nn * s_[:, None] * R * .42); build(g, lambda q_: plain("core", base_, .95, spec=.05), sub=1, name="core")
    return strands("afro", T_(S), m, r0, r0 * .6)


HAIRK = [1.]
def earring(p, side, m, kind="hoop", r=.0085, stone=None):
    """from the lobe of the ear"""
    b = p.b; V = b.vz; F = p.F; s = 1 if side == "l" else -1; hd = np.zeros(len(V), bool); hd[b.B[4]["body"]] = True; ear = V[hd & (V[:, 0] * s > .066) & (V[:, 2] < F.eye[2] - .015) & (V[:, 2] > F.eye[2] - .052) & (V[:, 1] > F.eye[1] + .03) & (V[:, 1] < F.eye[1] + .11)]
    if not len(ear): return
    q = ear[np.argsort(ear[:, 2])[:10]]; q = q[np.argsort(-q[:, 0] * s)[:3]].mean(0) + [s * .0012, -.001, .004]; c = p.head(q); R = b.R["head"]
    if kind == "hoop": a = np.linspace(0, 2 * np.pi, 48, endpoint=False); o = tube("hoop", np.stack([np.zeros(48), r * np.sin(a), r * np.cos(a) - r], 1), .0009, m, 10, closed=True); put(o, c, R); return o
    if kind == "pearl": o = turn("pearl", [(0, -r)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-1.5, 1.5, 24)] + [(0, r)], m, 40, 80); put(o, c - R @ np.array([-s * r * .6, 0, r * .8]), R); return o


def button(g, piece, uvpx, m, r=.0085, h=.0022, sink=.0):
    """round button with a rim and four holes, lying on the cloth"""
    q, R = surf(g, piece, uvpx); b = turn("button", [(0, h * .62), (r * .66, h * .62), (r * .78, h * 1.02), (r * .90, h * 1.08), (r * .99, h * .72), (r, h * .3), (r * .92, 0)], m, 40, 50); dk = plain("hole", (.01, .008, .008), .9); o = [b] + [put(turn("h", [(0, h * .66), (r * .115, h * .66), (r * .12, h * .5)], dk, 12, 60), (sx * r * .24, sy * r * .24, 0), np.eye(3)) for sx in (-1, 1) for sy in (-1, 1)]; put(o, q + R[:, 2] * (.0008 - sink), R); return o


def clear_path(pts, gs, r, it=12, k=140):
    """moves a line out of all the cloth (gs = garments with positions) so that a tube of radius r lies on it"""
    from scipy.interpolate import splprep, splev
    t, _ = splprep(np.array(pts, float).T, s=0, k=3); P = np.array(splev(np.linspace(0, 1, k), t)).T; Xs = np.concatenate([g.X for g in gs]); Ns = np.concatenate([g.normals(g.X) for g in gs]); T_ = cKDTree(Xs); c = Xs.mean(0)
    s_ = np.sign(((Xs - c * [1, 1, 0] - Xs * [0, 0, 1]) * Ns).sum(1)); Ns = Ns * np.where(s_ == 0, 1, s_)[:, None]
    for _ in range(it):
        d, i = T_.query(P, k=10); gap = ((P[:, None] - Xs[i]) * Ns[i]).sum(2); near = d < r * 3 + .006; need = np.where(near, r + .0008 - gap, -1); j = need.argmax(1); m = need[np.arange(len(P)), j] > 0; P[m] += Ns[i[m, j[m]]] * need[m, j[m]][:, None]; Q = nd.gaussian_filter1d(P, 1.2, axis=0, mode="nearest"); Q[0], Q[-1] = P[0], P[-1]; P = Q
    return P


# ------------------------------------------------------------------ cloak and hood (own cut, falls by simulation)
def cape(body, top=.105, hem=.40, drop=.62, open_=26, nu=150, nv=84, name="cape", front=.0):
    """round cloak from the neck to the hips, open in front (degrees)"""
    j = body.j; z0 = j["neck_01"][2]; c = np.array([0, j["neck_01"][1] - .005, z0]); V, F = [], []; a = np.radians(np.linspace(-90 + open_ / 2, 270 - open_ / 2, nu)); sh = np.abs(j["upperarm_l"][0]) + .075
    for i in range(nv):
        t = i / (nv - 1); s = t * drop; k = min(1, s / .24); rx = top + (sh + .035 - top) * math.sin(k * math.pi / 2) + max(0, s - .24) * hem; ry = top * 1.05 + (.150 - top * 1.05) * math.sin(k * math.pi / 2) + max(0, s - .24) * hem * .62; h = z0 + .018 - .085 * k ** 1.7 - max(0, s - .22) * .95; rip = 1 + .035 * t * np.sin(a * 13)
        V.append(np.stack([c[0] + rx * np.cos(a) * rip, c[1] + ry * np.sin(a) * rip, np.full(nu, h)], 1))
    V = np.concatenate(V)
    for i in range(nv - 1):
        for k in range(nu - 1): F.append((i * nu + k, (i + 1) * nu + k, (i + 1) * nu + k + 1, i * nu + k + 1))
    UV = np.stack([np.tile(np.linspace(0, 2.2, nu), nv), np.repeat(np.linspace(0, drop, nv), nu)], 1); g = Garment(V, F, UV, F, weights_from(body, V, 8, 1.5), None, name); g.nu, g.nv = nu, nv; return g


def hood(body, front=.052, wide=.026, high=.018, nu=151, nv=70, name="hood", ring=.112, slack=.030, peak=.012, ringz=.020, back=.040, ringy=None, ph0=16):
    """hood: arches over the head (they follow the skull), from the rim in front to the back; the legs end on the neck line of the cloak"""
    F_ = Face(body); j = body.j; z0 = j["neck_01"][2]; cy = j["neck_01"][1] - .005; ey = F_.eye[1]; V, F = [], []; w = np.linspace(-1, 1, 401); W_ = 8; rows = []; hd = np.zeros(len(body.vz), bool); hd[body.B[4]["body"]] = True; H = body.vz[hd & (body.B[7][:, body.order.index("head")] > .5) & (body.vz[:, 2] > F_.eye[2] - .02) & (np.abs(body.vz[:, 0]) < .073)]
    yb = H[:, 1].max() + back; yf = F_.nose[1] - front + .02; ys = np.linspace(H[:, 1].min(), H[:, 1].max(), 26); tp = np.array([H[np.abs(H[:, 1] - q) < .012][:, 2].max() for q in ys]); wd = np.array([np.abs(H[np.abs(H[:, 1] - q) < .012][:, 0]).max() for q in ys]); tp[:7] = np.maximum(tp[:7], tp.max() - .012); tp = nd.gaussian_filter1d(tp, 1.5, mode="nearest"); wd = nd.gaussian_filter1d(np.maximum(wd, np.interp(ys, [ys[0], ys[8], ys[-4], ys[-1]], [.070, .078, .066, .045])), 1.5, mode="nearest")
    for i in range(nv + W_):
        t = min(1, i / (nv - 1)); clo = max(0, i - nv + 1) / W_; y = yf + (yb - yf) * t + .012 * math.sin(clo * math.pi / 2); bk = smooth(.70, 1.0, t); T_ = np.interp(y, ys, tp); D_ = np.interp(y, ys, wd); h = T_ + high + peak * math.exp(-(t / .14) ** 2) - .075 * bk ** 1.5 - .03 * clo; hw = (D_ + wide) * (1 - .35 * bk) * (1 - clo); ph = math.radians(ph0 + (172 - ph0) * t ** .9) if clo == 0 else math.radians(172 + 8 * clo); bx, by, bz = ring * math.sin(ph), cy - (ringy or ring * 1.02) * math.cos(ph), z0 + ringz; X = []; ah = .100 * (1 - .25 * bk); s_ = hw / (.078 + wide)
        for q in w:
            A = abs(q); sg = math.copysign(1, q)
            if A < .40: a_ = A / .40 * math.pi / 2; p = np.array([hw * math.sin(a_), y, h - ah * (1 - math.cos(a_))])
            else: e = (A - .40) / .60; k = smooth(0, 1, e) * .55 + e * .45; p = np.array([hw * (1 - k) + bx * k + slack * math.sin(math.pi * e) ** 1.2 * (.4 + .6 * s_), y * (1 - k) + by * k - slack * .5 * math.sin(math.pi * e) * (1 - t), (h - ah) * (1 - e) + bz * e])
            X.append((p[0] * sg, p[1], p[2]))
        rows.append(resample(np.array(X)[None], nu)[0][0].astype(float))
    V = np.concatenate(rows); n = len(rows)
    for i in range(n - 1):
        for k in range(nu - 1): F.append((i * nu + k, i * nu + k + 1, (i + 1) * nu + k + 1, (i + 1) * nu + k))
    UV = np.stack([np.tile(np.linspace(0, .9, nu), n), np.repeat(np.linspace(0, .42, n), nu)], 1); W = np.zeros((len(V), len(body.order))); W[:, body.order.index("head")] = 1; nb = weights_from(body, V, 8, 1.5); k = smooth(z0 + .13, z0 + .03, V[:, 2])[:, None]; W = W * (1 - k) + nb * k; g = Garment(V, F, UV, F, W, None, name); g.nu, g.nv = nu, n; return g


def chain(pts, m, n=26, r=.0021, w=.0006, k=None):
    """small links along a line"""
    from scipy.interpolate import splprep, splev
    t, _ = splprep(np.array(pts, float).T, s=0, k=min(3, len(pts) - 1)); P = np.array(splev(np.linspace(0, 1, n), t)).T; T_ = np.gradient(P, axis=0); r_ = []
    for i in range(n): a = np.linspace(0, 2 * np.pi, 20, endpoint=False); o = tube("link", np.stack([r * .72 * np.cos(a), np.zeros(20), r * 1.35 * np.sin(a)], 1), w, m, 8, closed=True, up=(0, 1, 0)); R = zto(T_[i], (0, 0, 1) if abs(unit(T_[i])[2]) < .9 else (1, 0, 0)); put(o, P[i], R if i % 2 else R @ rot((0, 0, 1), 90)); r_.append(o)
    return r_


# ------------------------------------------------------------------ more clothes
def neckpiece(p, m, top=.052, low=.30, off=.0045, th=.0022, fold=.030, tilt=.42, name="neck", sub=1, vee=(.125, .035)):
    """close knitted collar (turtle neck) and what is seen of the pullover below it (a wedge, thin), cut out of the body surface"""
    b = p.b; B = p.B; V = b.vz; j = b.j; z0 = j["neck_01"][2]; yn = j["neck_01"][1]; arms = sum(B[7][:, i] for i, n in enumerate(b.order) if n.split("_")[0] in ("upperarm", "lowerarm", "hand")); hd = np.zeros(len(V), bool); hd[B[4]["body"]] = True; ok = hd & (arms < .55) & (V[:, 2] > z0 - low - .06) & (V[:, 2] < z0 + top + .06); k = [i for i, f in enumerate(B[2]) if ok[f].all()]; g = Garment(V, [B[2][i] for i in k], B[1], [B[3][i] for i in k]); g.X = b.skin(V, B[7]); g = g.keep(np.ones(len(k), bool)); g = denser(g, 1); N = g.normals(g.X); c = g.X.mean(0); sg = np.sign(((g.X - c) * N).sum(1).mean()); N = N * (sg if sg else 1); X0 = g.X.copy(); r = []
    ztop = lambda V_, t: z0 + t + tilt * (V_[:, 1] - yn)                                       # higher at the back
    w = lambda V_: np.interp(V_[:, 2], [z0 - low, z0 - .06, z0 - .01], [vee[1], vee[0], .30]) - np.abs(V_[:, 0]) + 9. * (V_[:, 1] > yn + .02) * (V_[:, 2] > z0 - .05)
    f1 = lambda V_: np.minimum(np.minimum(ztop(V_, top) - V_[:, 2], V_[:, 2] - (z0 - low)), w(V_)); d = np.exp(-np.maximum(ztop(g.V, top) - g.V[:, 2], 0) / .004); lo = smooth(z0 - .02, z0 - .07, g.V[:, 2]); g.X = X0 + N * (off - .0012 * d - (off - .0014) * lo)[:, None]; r.append(shell(cut(g, f1), m, th * .6, sub=sub, name=name))
    if fold: f2 = lambda V_: np.minimum(ztop(V_, top + .0015) - V_[:, 2], V_[:, 2] - ztop(V_, top - fold)); e = np.minimum(ztop(g.V, top) - g.V[:, 2], g.V[:, 2] - ztop(g.V, top - fold)); g.X = X0 + N * (off + .0010 + .0042 * np.sqrt(np.clip(e / .008, 0, 1)))[:, None]; r.append(shell(cut(g, f2), m, th * 1.3, sub=sub, name=name + "f"))
    return r


def knit(name, col, p=.0042, bump=.9, rough=.9, sheen=.35):
    """ribbed knitting: ribs along the direction of height in the resting body"""
    k = NT(name, {"Roughness": rough, "Specular IOR Level": .15, "Sheen Weight": sheen}); x, y, z_ = k.xyz(k.rest()); a = k.m_("ARCTAN2", y, x); s = k.m_("ADD", k.m_("MULTIPLY", x, 1.), k.m_("MULTIPLY", y, .8)); r = k.m_("SINE", k.m_("MULTIPLY", s, 2 * math.pi / p)); v = k.m_("SINE", k.m_("ADD", k.m_("MULTIPLY", z_, 2 * math.pi / (p * .9)), k.m_("MULTIPLY", k.m_("ABSOLUTE", r), 2.2))); f = k.m_("ADD", k.m_("MULTIPLY", r, .5), .5); k.set("Base Color", k.mix(f, tuple(q * .62 for q in col), tuple(min(1, q * 1.15) for q in col))); k.set("Normal", k.bump(k.m_("ADD", r, k.m_("MULTIPLY", v, .45)), .0012, bump)); return k.m


def bandring(g, c, ax, h, th, m, pieces=None, reach=.30, slack=.0025, N=96, name="belt", smooth_=2.2, minr=None, uvs=True):
    """flat band round the simulated cloth (belt, garter): c = middle, ax = axis"""
    X = g.X if pieces is None else g.X[np.unique([i for f, q in zip(g.F, g.piece) if q in pieces for i in f])]; ax = unit(np.array(ax, float)); e1 = unit(np.cross(ax, (0, 1, 0)) if abs(ax[1]) < .9 else np.cross(ax, (1, 0, 0))); e2 = np.cross(ax, e1); q = X - c; a = q @ ax; u, v = q @ e1, q @ e2; r = np.hypot(u, v); t = np.arctan2(v, u); T_ = np.linspace(-np.pi, np.pi, N, endpoint=False); rows = []
    for d in (-h / 2, 0, h / 2):
        R = []
        for t0 in T_: k = (np.abs(a - d) < h * .45 + .004) & (np.abs((t - t0 + np.pi) % (2 * np.pi) - np.pi) < .10) & (r < reach); R.append(np.percentile(r[k], 92) if k.any() else np.nan)
        R = np.array(R); bad = np.isnan(R); 
        if bad.any(): R[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], R[~bad], period=N)
        rows.append(nd.gaussian_filter1d(R, smooth_, mode="wrap") + slack)
    S = []
    for d, R, o_ in ((-h / 2, rows[0], 0), (-h / 2, rows[0], th * .8), (-h / 2 + .0012, rows[0], th), (0, rows[1], th * 1.12), (h / 2 - .0012, rows[2], th), (h / 2, rows[2], th * .8), (h / 2, rows[2], 0)): S.append(np.array([c + ax * d + (e1 * math.cos(x) + e2 * math.sin(x)) * (y + o_) for x, y in zip(T_, R)]))
    F = [(i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k) for i in range(len(S) - 1) for k in range(N)]; o = mesh(name, np.concatenate(S), F, mat=m); crisp(o, 50)
    def at(d):  # place on the band nearest to a direction
        t0 = math.atan2(d @ e2, d @ e1); R = np.interp(t0, T_, rows[1], period=2 * np.pi); n = e1 * math.cos(t0) + e2 * math.sin(t0); return c + n * (R + th), np.stack([np.cross(ax, n), ax, n], 1)
    return o, at


def strap(P_, N_, w, th, m, name="strap", k=90, stitch=None):
    """flat leather band along points with normals"""
    from scipy.interpolate import splprep, splev
    t, _ = splprep(np.array(P_, float).T, s=0, k=min(3, len(P_) - 1)); u = np.linspace(0, 1, k); P = np.array(splev(u, t)).T; N = np.stack([np.interp(u, np.linspace(0, 1, len(N_)), np.array(N_)[:, i]) for i in range(3)], 1); N = nd.gaussian_filter1d(N, 3, axis=0, mode="nearest"); T_ = np.gradient(P, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N -= T_ * (N * T_).sum(1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(T_, N); pr = [(-w / 2, 0), (-w / 2, th * .7), (-w / 2 + .001, th), (w / 2 - .001, th), (w / 2, th * .7), (w / 2, 0)]; secs = [[P[i] + S[i] * a + N[i] * b for a, b in pr] for i in range(k)]; o = loft3(name, secs, m, smooth_=50); r = [o]
    if stitch:
        for s in (-1, 1): r.append(tube("st", P + S * s * (w / 2 - .0022) + N * (th + .0001), .00035, stitch, 6))
    return r


def loft3(name, secs, m, cap=True, smooth_=40):
    n = len(secs[0]); V = np.concatenate([np.asarray(s, float) for s in secs]); F = []
    for i in range(len(secs) - 1):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if cap: F += [tuple(reversed(range(n))), tuple((len(secs) - 1) * n + k for k in range(n))]
    return crisp(mesh(name, V, F, mat=m), smooth_)


def bowtie(c, R, m, w=.058, h=.030, knot=None):
    """butterfly at c, R = (across, up, out)"""
    obs = []; n = 40; u = np.linspace(0, 1, 26)
    for s in (-1, 1):
        for lay_, (sc_, dz, dr) in enumerate(((1., 0, 0), (.94, .0045, 3))):
            V = []; 
            for q in u:
                hw = h / 2 * (.36 + .64 * smooth(0, .75, q) + .06 * math.sin(q * 3)) * sc_
                for k in np.linspace(-1, 1, 15): V.append((s * (.006 + w * q * sc_ - .0035 * abs(k) ** 2 * q), k * hw, dz + .0075 * math.sin(math.pi * min(1, q * 1.02)) * (1 - .35 * k * k) + .0018 * math.cos(k * 7) * (1 - q) ** 1.5))
            F = [(i * 15 + j, i * 15 + j + 1, (i + 1) * 15 + j + 1, (i + 1) * 15 + j) for i in range(25) for j in range(14)]; V = np.array(V); o = mesh("bow", V, F, V[:, :2], F, m); q = o.modifiers.new("so", "SOLIDIFY"); q.thickness = .0022; q.offset = 0; q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 1; o.rotation_euler = (0, 0, math.radians(dr * s)); obs.append(o)
    k = rbox("bk", (.0165, h * .62, .0125), (0, 0, .0045), knot or m, .0050, 5); obs.append(k); bpy.context.view_layer.update(); put(obs, c, np.array(R)); return obs


def upcollar(p, g, m, inner, h=.085, r0=.088, flare=.038, gap=38, th=.0034, back=.018, front_drop=.030, seed=1, lean=.0, name="upc"):
    """collar turned up: stands round the neck, open in front, points a little outwards"""
    b = p.b; j = b.j; z0 = j["neck_01"][2]; cy = j["neck_01"][1] - .006; nu, nv = 90, 16; a = np.radians(np.linspace(-90 + gap, 270 - gap, nu)); V = []; f = np.clip(-np.sin(a), 0, 1); e = np.abs(np.linspace(-1, 1, nu)); rs = np.random.RandomState(seed); rip = nd.gaussian_filter1d(rs.normal(0, 1, nu), 8) * .010
    for i in range(nv): t = i / (nv - 1); H = h * (1 - .12 * f) + .012 * smooth(.80, 1, e); r = r0 + flare * t ** 1.3 * (.55 + .75 * smooth(.45, 1, e)) + rip * t; V.append(np.stack([r * 1.02 * np.cos(a), cy + (r + back * (1 - f)) * np.sin(a) * 1.06 - lean * t * f, z0 + .004 + .012 * (1 - f) - front_drop * f + H * t], 1))
    V = np.concatenate(V); F = [(i * nu + k, i * nu + k + 1, (i + 1) * nu + k + 1, (i + 1) * nu + k) for i in range(nv - 1) for k in range(nu - 1)]; UV = np.stack([np.tile(a * r0, nv), np.repeat(np.linspace(0, h, nv), nu)], 1); q = Garment(V, F, UV, F, weights_from(b, V, 10, 1.), None, name); W = np.zeros_like(q.W); W[:, b.order.index("neck_01")] = .35; W[:, b.order.index("spine_03")] = .65; q.W = W; q.X = b.skin(V, W); return shell(q, m, th, inner, sub=1, name=name)


def drape(p, front=.012, name="scarf", back=.060, wide=.020, high=.012, slack=.035, ring=.265, ringy=.175, ringz=-.155, ph0=24, nu=191, nv=84):
    """head cloth: lies over the head and falls over the shoulders by itself"""
    b = p.b; g = hood(b, front=front, wide=wide, high=high, slack=slack, ring=ring, ringy=ringy, peak=0., back=back, ringz=ringz, name=name, ph0=ph0, nu=nu, nv=nv); n = g.nu, g.nv; g.V = push_out(b, g.V, .014); L = np.linalg.norm(np.diff(g.V.reshape(g.nv, g.nu, 3), axis=1), axis=2); u = np.concatenate([np.zeros((g.nv, 1)), np.cumsum(L, 1)], 1); g.UV = np.stack([u.ravel(), np.repeat(np.arange(g.nv) * .0052, g.nu)], 1); return g


def headband_clip(S, plane_p, plane_n):
    """keeps the strands in front of a plane (hair under a scarf)"""
    ok = ((S - plane_p) @ plane_n) > 0; P, Z = [], []
    for s, k in zip(S, ok):
        i = 0; n = len(k)
        while i < n:
            if not k[i]: i += 1; continue
            j = i
            while j < n and k[j]: j += 1
            if j - i > 2: P.append(s[i:j]); Z.append(j - i)
            i = j
    return np.concatenate(P), Z


def at_rest(g, pt, pieces=None, front=None):
    """place on the cloth (and its normal) that was at the resting point pt"""
    c = np.array([g.V[f].mean(0) for f in g.F]); k = np.ones(len(c), bool) if pieces is None else np.isin(g.piece, list(pieces)); w = np.array([1, .15, 1]) if front else np.ones(3); d = np.linalg.norm((c - np.array(pt)) * w, axis=1) + 9. * ~k
    if front: d += .5 * (c[:, 1] > 0.02)
    i = np.argsort(d)[:5]; N = g.normals(g.X); n = unit(np.mean([N[g.F[j]].mean(0) for j in i], axis=0)); return np.mean([g.X[g.F[j]].mean(0) for j in i[:2]], axis=0), n


def axes(n, up=(0, 0, 1)):
    n = unit(np.array(n, float)); u = np.array(up, float); u = unit(u - n * (u @ n)); return np.stack([np.cross(u, n), u, n], 1)


def ridge(g, xs, pieces, h=.004, soft=0.):
    """top line of the shoulder: places and normals at the resting x"""
    vs = np.unique([i for f, q in zip(g.F, g.piece) if q in pieces for i in f]); N = g.normals(g.X); P_, Q = [], []
    for x in xs: k = vs[np.abs(g.V[vs, 0] - x) < .012]; j = k[np.argsort(-g.V[k, 2])[:4]]; n = unit(N[j].mean(0)); P_.append(g.X[j].mean(0) + n * h); Q.append(n)
    P_, Q = np.array(P_), np.array(Q)
    if soft: P_ = nd.gaussian_filter1d(P_, soft, axis=0, mode="nearest"); Q = nd.gaussian_filter1d(Q, soft * 1.5, axis=0, mode="nearest"); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    return P_, Q


def waistcoat(g, m, inner, z0, pieces=(3, 10, 4), off=.0045, vee=(.088, .030, .285), low=.60, arm=.150, th=.0026, left=3, open_=0., relax=8):
    """waistcoat cut out of the shirt"""
    h = denser(g.keep(np.isin(g.piece, pieces)), 1); N = h.normals(h.X); ref = g.normals(g.X); s_ = np.sign((N * ref[cKDTree(g.X).query(h.X)[1]]).sum(1)); N = N * np.where(s_ == 0, 1, s_)[:, None]; own = np.zeros(len(h.V)); [own.__setitem__(f, 1) for f, q in zip(h.F, h.piece) if q == left]; X0 = h.X.copy(); w0 = h.weld(5); smooth_mesh(w0, relax, .5); I_ = cKDTree(w0.V).query(h.V)[1]
    ns = Garment(w0.V, w0.F, w0.UV, w0.FT, None, w0.piece); ns.X = w0.normals(w0.X); smooth_mesh(ns, 8, .6, False); nw = ns.X / np.maximum(np.linalg.norm(ns.X, axis=1, keepdims=True), 1e-9); nn = nw[I_]; q_ = np.sign((nn * N).sum(1)); nn = nn * np.where(q_ == 0, 1, q_)[:, None]; u0 = np.zeros(len(w0.V)); np.maximum.at(u0, I_, np.maximum(((X0 - w0.X[I_]) * nn).sum(1), 0)); ug = Garment(w0.V, w0.F, w0.UV, w0.FT, None, w0.piece)
    for _ in range(5): ug.X = np.repeat(u0[:, None], 3, 1); smooth_mesh(ug, 4, .6, False); u0 = np.maximum(ug.X[:, 0], u0 * .92)
    top, a, b = vee; t_ = np.clip((z0 - a - h.V[:, 2]) / (b - a), 0, 1); ed = np.abs(h.V[:, 0]) - np.maximum(top * (1 - t_) ** .92, open_); h.X = w0.X[I_] + nn * (u0[I_] + off + .0012 * own + (.0048 if open_ else .0022) * np.exp(-np.maximum(ed, 0) / .022) * (h.V[:, 1] < .02))[:, None]
    def fn(V):
        x, y, z_ = np.abs(V[:, 0]), V[:, 1], V[:, 2]; t = np.clip((z0 - a - z_) / (b - a), 0, 1); fr = np.where(z_ > z0 - b, x - np.maximum(top * (1 - t) ** .92, open_), x - open_ if open_ else .05); bk = z0 + .012 - z_; neck = np.where(y < .0, fr, bk); ar = np.interp(z_, [z0 - .22, z0 - .14, z0 - .06, z0 + .02], [.30, arm + .012, arm, arm - .008]) - x; return np.minimum(np.minimum(neck, ar), z_ - (z0 - low))
    q = cut(h, fn); shell(q, m, th, inner, sub=0, name="vest"); return q


def waist(g, body, k=.14, wide=.115, dy=.55, gap=.006):
    """takes a jacket in at the waist (resting garment, before the simulation)"""
    b = body; arm = sum(g.W[:, i] for i, n in enumerate(b.order) if n.split("_")[0] in ("upperarm", "lowerarm", "hand")); V = b.vz[b.B[4]["body"]]; W = b.B[7][b.B[4]["body"]]; ar = sum(W[:, i] for i, n in enumerate(b.order) if n.split("_")[0] in ("upperarm", "lowerarm", "hand")); T_ = V[ar < .2]; z0 = b.j["neck_01"][2]; zs = np.linspace(z0 - .50, z0 - .24, 40); wd = [np.percentile(np.abs(T_[np.abs(T_[:, 2] - q) < .012][:, 0]), 98) for q in zs]; zw = zs[int(np.argmin(wd))]; e = np.exp(-((g.V[:, 2] - zw) / wide) ** 2) * smooth(.45, .15, arm); yc = b.j["spine_02"][1]; X = g.V.copy(); X[:, 0] *= 1 - k * e; X[:, 1] = yc + (X[:, 1] - yc) * (1 - k * dy * e); g.V = push_out(b, X, gap); return g


def hairfit(p, H, k=(.92, .97, .98)):
    """hair closer to the head"""
    b = p.b; R, P0 = b.R["head"], b.P["head"]; c = np.array([0, p.F.eye[1] + .075, p.F.eye[2] + .02]) - b.j["head"]; return (((H - P0) @ R - c) * np.array(k) + c) @ R.T + P0


def ironfront(g, z0, top=.066, low=.292, wide=((0, .024), (.07, .026), (.11, .029), (.16, .034), (.22, .040), (.30, .046)), piece=14, it=500):
    """the free suit has a tie modelled into the shirt: takes that shape out, the shirt front becomes plain (posed positions)"""
    vs = np.unique([i for f, q in zip(g.F, g.piece) if q == piece for i in f]); V = g.V; h = z0 - V[:, 2]; lim = np.interp(h, [a for a, _ in wide], [b for _, b in wide]); m = np.zeros(len(V), bool); m[vs] = True; m &= (np.abs(V[:, 0]) < lim) & (h > top) & (h < low); e = np.array([(f[i], f[(i + 1) % len(f)]) for f, q in zip(g.F, g.piece) if q == piece for i in range(len(f))]); u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); m[u[c == 1].ravel()] = False; n = len(V); A = sp.coo_matrix((np.ones(len(u) * 2), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 0]])), shape=(n, n)).tocsr()[m]; d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); X = g.X.copy()
    for _ in range(it): X[m] = (A @ X) / d[:, None]
    g.X = X; return g


def tieknot(c, R, m, w0=.0200, w1=.0122, h=.0310, d=.0085):
    """four in hand: broad at the top, narrow below, one slanting fold; R = (across, up, out)"""
    n = 56; t = np.linspace(0, 2 * np.pi, n, endpoint=False); secs = []
    for v in np.linspace(0, 1, 22):
        k = min(1, math.sin(math.pi * min(max(v, .0), 1.)) / .42) ** .5 if v in (0, 1) else min(1, (min(v, 1 - v) / .10)) ** .42; w = (w0 + (w1 - w0) * v ** .85) * (.90 + .10 * k); q = d * (.55 + .45 * k) * (1.08 - .22 * v); p = 2.9; x = w * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p); y = q * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p); z_ = h * (.5 - v) + .0016 * np.cos(np.pi * x / w) * (1 - 2 * v) * 0 + x * (.10 * (1 - v)); f = x / w * .62 + (v - .42) * 2.1; y = y - .0016 * np.exp(-(f / .16) ** 2) * (y > 0); secs.append(np.stack([x, z_, y], 1))
    V = np.concatenate([[secs[0].mean(0)]] + secs + [[secs[-1].mean(0)]]); F = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)] + [(1 + i * n + k, 1 + i * n + (k + 1) % n, 1 + (i + 1) * n + (k + 1) % n, 1 + (i + 1) * n + k) for i in range(21) for k in range(n)]; e = len(V) - 1; F += [(e, e - n + k, e - n + (k + 1) % n) for k in range(n)]
    a = math.radians(24); UV = np.stack([V[:, 0] * math.cos(a) + V[:, 1] * math.sin(a), -V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a)], 1); o = mesh("knot3", V, F, UV, F, m, sub=1); put(o, c, R); return o
