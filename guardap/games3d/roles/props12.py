"""the things the people hold or wear; every one built at the origin, placed with put()"""
from stuff import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def plate(name, pts, th, m, bevel=.0012, res=3, holes=()):
    """flat outline (x, y) with thickness along z and round edges"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = max(th / 2 - bevel, 1e-5); c.bevel_depth = bevel; c.bevel_resolution = res; c.offset = -bevel
    for q in [pts] + list(holes):
        s = c.splines.new("POLY"); s.points.add(len(q) - 1); s.use_cyclic_u = True
        for a, b in zip(s.points, q): a.co = (b[0], b[1], 0, 1)
    o = bpy.data.objects.new(name, c); add(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(m); o = add(bpy.data.objects.new(name, me)); return crisp(o, 32)


def spline(pts, n=80, closed=True):
    from scipy.interpolate import splprep, splev
    P_ = np.array(pts, float); P_ = np.vstack([P_, P_[:1]]) if closed else P_; t, _ = splprep(P_.T, s=0, k=3, per=closed); return np.array(splev(np.linspace(0, 1, n, endpoint=not closed), t)).T


def rrect2(w, h, r, k=8):
    p = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(k + 1): t = math.radians(a + 90 * i / k); p.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return p


def loft3(name, secs, m, cap=True, smooth_=40):
    """skin over a list of closed sections (n points each)"""
    n = len(secs[0]); V = np.concatenate([np.asarray(s, float) for s in secs]); F = []
    for i in range(len(secs) - 1):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if cap: F += [tuple(reversed(range(n))), tuple((len(secs) - 1) * n + k for k in range(n))]
    return crisp(mesh(name, V, F, mat=m), smooth_)


def shift(o, d=(0, 0, 0), R=None):
    """moves built parts"""
    for x in (o if isinstance(o, (list, tuple)) else [o]): put(x, d, np.eye(3) if R is None else R)
    return o


def woodmat(name="walnut", a=(.050, .018, .008), b=(.200, .085, .035), ax="z", rough=.26, coat=.6, scale=1.):
    k = NT(name, {"Coat Weight": coat, "Coat Roughness": .10, "Roughness": rough}); mp = k.n.new("ShaderNodeMapping"); s = {"x": (6, 60, 60), "y": (60, 6, 60), "z": (60, 60, 6)}[ax]; mp.inputs["Scale"].default_value = tuple(x * scale for x in s); k.l.new(k.obj(), mp.inputs[0]); n1 = k.noise(1.2, 6, mp.outputs[0], .6, 1.6); n2 = k.noise(6, 3, mp.outputs[0], .6); k.set("Base Color", k.mix(k.m_("MULTIPLY", k.ramp(n1, .33, .68), k.ramp(n2, .1, .7, .7, 1.)), a, b)); k.set("Normal", k.bump(n2, .0004, .25)); return k.m


def emblem_img(path, N=512, bg=(0, 0, 0, 0), col=(214, 160, 74, 255), w=1.):
    """the eye that never sleeps (sign of the table) as a picture"""
    S = N * 4; im = Image.new("RGBA", (S, S), bg); d = ImageDraw.Draw(im); c = S / 2; R = S * .46; L = lambda pts, k: d.line([(c + x * R, c - y * R) for x, y in pts], fill=col, width=int(k * R), joint="curve"); t = np.linspace(-1, 1, 160); up = [(x, .52 * (1 - abs(x) ** 2.1) ** 1.12) for x in t]; L(up + [(x, -y) for x, y in reversed(up)] + up[:1], .045 * w)
    for r, k in ((.39, .045), (.33, .018), (.155, .05)): d.ellipse([c - r * R, c - r * R, c + r * R, c + r * R], outline=col, width=int(k * R * w))
    for i in range(24): a = 2 * math.pi * i / 24; L([(r * math.cos(a), r * math.sin(a)) for r in (.19, .315 if i % 2 else .285)], .020 * w)
    for i in range(-5, 6):
        a = math.radians(90 + i * 12); x0, y0 = 1.02 * math.cos(a) * .95, .16 + .58 * math.sin(a); l_ = .13 if i % 2 else .24
        for k in (1, -1): L([(x0, k * y0), (x0 + l_ * math.cos(a), k * (y0 + l_ * math.sin(a)))], .026 * w)
    im = im.resize((N, N), Image.LANCZOS); im.save(path); return path


# ------------------------------------------------------------------ hats
def silkplush(name="plush", col=(.0085, .0080, .0105)):
    k = NT(name, {"Roughness": .30, "Specular IOR Level": .55, "Sheen Weight": .55, "Sheen Roughness": .3, "Coat Weight": .18, "Coat Roughness": .25}); mp = k.n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (260, 260, 14); k.l.new(k.obj(), mp.inputs[0]); n1 = k.noise(1., 4, mp.outputs[0], .6); k.set("Base Color", k.mix(k.ramp(n1, .3, .7), col, tuple(x * 2.1 for x in col))); k.set("Roughness", k.ramp(n1, .3, .7, .22, .42)); k.set("Normal", k.bump(n1, .0007, .35)); return k.m


def rings(name, V, F_m, N, solid=.0026, sub=1, off=1):
    F = []
    for i in range(len(V) - 1):
        for j in range(N): F.append((i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j))
    F.append(tuple(reversed(range(N)))); o = mesh(name, np.concatenate(V), F, mat=F_m)
    if solid: m = o.modifiers.new("so", "SOLIDIFY"); m.thickness = solid; m.offset = off
    if sub: m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub
    return o


def tophat(fit, m, bandm, H=.158, brim=.046, edge=None):
    a, b = fit["a"], fit["b"]; N = 128; ph = np.linspace(0, 2 * np.pi, N, endpoint=False); V = []; e = lambda k: np.stack([k * a * np.cos(ph), k * b * np.sin(ph)], 1)
    for r, h in [(.02, 1.0), (.3, 1.0), (.6, 1.0), (.85, 1.0), (.96, .998), (1.012, .990), (1.032, .972), (1.034, .955), (1.022, .90), (1.0, .80), (.975, .65), (.962, .5), (.960, .38), (.968, .25), (.982, .12), (.995, .04), (1, 0)]: V.append(np.c_[e(r), np.full(N, h * H - .004 * (1 - min(r, 1)) * 0)])
    nr = np.stack([np.cos(ph) / a, np.sin(ph) / b], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True); sd = np.abs(np.cos(ph)) ** 1.6; fr = np.abs(np.sin(ph)) ** 2
    for i in range(1, 17): t = i / 16; w = brim * (1 - .06 * sd); up_ = sd * 1.05 - fr * .34; curl = np.clip(up_, 0, None) * .55; V.append(np.c_[e(1.) + nr * (t * w * (1 - curl * t * .75))[:, None], up_ * brim * .62 * t ** 2.1 - .0015 * np.sin(np.pi * t)])
    o = rings("tophat", V, m, N); res = [o, tube("edge", V[-1] + [0, 0, .0013], .0030, edge or bandm, 10, closed=True)]; bh = .040; B_ = []
    for o_, h in [(.0012, .002), (.0034, .004), (.0034, bh - .002), (.0012, bh)]: k = np.interp(h / H, [0, .04, .12, .25, .38], [1, .995, .982, .968, .960]); B_.append(np.c_[e(k) + nr * o_, np.full(N, h)])
    F = []; uv = []; ft = []; M_ = N + 1
    for i in range(4): uv += [(t * (a + b) / 2, B_[i][0, 2]) for t in np.linspace(0, 2 * np.pi, M_)]
    for i in range(3):
        for j in range(N): F.append((i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j)); ft.append((i * M_ + j, i * M_ + j + 1, (i + 1) * M_ + j + 1, (i + 1) * M_ + j))
    bo = mesh("band", np.concatenate(B_), F, uv, ft, bandm); q = bo.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 1; return res + [bo]


def flatcap(fit, m, H=.074, brim=.052):
    """flat cap: soft top that is pulled forward and lies on a short stiff peak"""
    a, b = fit["a"], fit["b"]; N = 144; ph = np.linspace(0, 2 * np.pi, N, endpoint=False); c, s_ = np.cos(ph), np.sin(ph); f = np.clip(-s_, 0, 1); bk = np.clip(s_, 0, 1); sd = np.abs(c); V = []; rs = np.random.RandomState(3); rip = nd.gaussian_filter1d(rs.normal(0, 1, N), 5, mode="wrap") * .006
    Rx = 1.10 + .10 * sd ** 2; zr = .030 * (1 - f) + .004 * f + .006 * bk                           # widest line: height above the head band, low in front
    ex = .034 * f ** 1.4                                                                             # the top reaches forward over the peak
    for u in np.linspace(.012, 1, 30):
        q = np.sin(u * np.pi / 2) ** .90; h = (1 - u ** 2.35); y = Rx * q * b * s_ - ex * q ** 1.5; x = Rx * q * a * c; top = H * (1 - .30 * smooth(.1, 1.15, -y / b)); V.append(np.c_[x, y, zr * (1 - h) + top * h + rip * np.sin(np.pi * u) * u])
    e = V[-1]
    for t in np.linspace(.14, 1, 8): q = smooth(0, 1, t); w = np.c_[1.0 * a * c, 1.0 * b * s_, np.full(N, -.012)]; p_ = e * (1 - q) + w * q; p_[:, 2] = e[:, 2] * (1 - t) - .012 * t - .003 * np.sin(np.pi * t); V.append(p_)
    top = rings("cap", V, m, N, .003, 1, 1); uv = top.data.uv_layers.new(name="uv"); co = np.array([v.co[:] for v in top.data.vertices]); uv.data.foreach_set("uv", (co[[l.vertex_index for l in top.data.loops]][:, [0, 1]]).astype(np.float32).ravel())
    k = 70; t = np.radians(np.linspace(-90 - 66, -90 + 66, k)); W_ = np.cos(np.linspace(-1, 1, k) * np.pi / 2) ** .50 * brim; P_, F = [], []
    for q in np.linspace(0, 1, 10): d = W_ * q; P_.append(np.c_[np.cos(t) * (a * 1.0 + d * .72), np.sin(t) * (b * 1.0 + d), -.009 - .40 * d - .006 * np.abs(np.cos(t)) ** 2 * q * 3])
    for i in range(9):
        for j in range(k - 1): F.append((i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j))
    v = np.concatenate(P_); o = mesh("peak", v, F, v[:, :2], F, m); q = o.modifiers.new("so", "SOLIDIFY"); q.thickness = .0050; q.offset = 0; q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 2; bt = turn("bt", [(0, .0036), (.004, .0032), (.0068, .0016), (.0072, 0)], m, 32, 60); shift(bt, (0, 0, H + .001)); return [top, o, bt]


def tweedmat(name, cols=((.075, .052, .028), (.150, .110, .060), (.036, .030, .020)), check=((.24, .085, .030), .040, .0011)):
    """tweed for hats: flecks of three wools and thin overchecks, no fine lines that flicker"""
    k = NT(name, {"Roughness": .93, "Specular IOR Level": .12, "Sheen Weight": .45, "Sheen Roughness": .45}); s, t = k.uv(); n1, n2 = k.noise(520, 2, k.obj()), k.noise(340, 2, k.obj(), .6); c = k.mix(k.ramp(n1, .42, .60), cols[0], cols[1]); c = k.mix(k.ramp(n2, .55, .66, 0, .8), c, cols[2]); cc, d, w = check; L = lambda u: k.m_("SUBTRACT", 1., k.ramp(k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", u, d), d / 2)), w * .4, w)); c = k.mix(k.m_("MULTIPLY", k.m_("MAXIMUM", L(s), L(t)), k.ramp(n1, .3, .6, .25, .6)), c, cc); k.set("Base Color", c); k.set("Normal", k.bump(k.m_("ADD", n1, n2), .0010, .6)); return k.m


def beret(fit, m, R=1.34, H=.050, side=1, bandm=None):
    a, b = fit["a"], fit["b"]; N = 128; ph = np.linspace(0, 2 * np.pi, N, endpoint=False); c, s_ = np.cos(ph), np.sin(ph); V = []; rs = np.random.RandomState(5); rip = nd.gaussian_filter1d(rs.normal(0, 1, N), 3.5, mode="wrap") * .006; ex = (.030 * side, .012)
    lean = np.clip(c * side * .8 + s_ * .45, -1, 1)
    for u in np.linspace(.015, 1, 26): r = (R + .20 * np.clip(lean, 0, 1)) * np.sin(u * np.pi / 2) ** .9; V.append(np.c_[r * a * c + ex[0] * (1 - .0 * u), r * b * .97 * s_ + ex[1], H * (1 - u ** 2.6) + .016 * (1 - lean) * u ** 2 - .026 * np.clip(lean, 0, 1) * u ** 2 + rip * np.sin(np.pi * u) * u + .008])
    e = V[-1]
    for t in np.linspace(.12, 1, 9): q = smooth(0, 1, t); w = np.c_[1.0 * a * c, 1.0 * b * s_, np.full(N, .010)]; p_ = e * (1 - q) + w * q; p_[:, 2] -= .012 * np.sin(np.pi * t) * (.5 + .5 * lean); V.append(p_)
    V.append(np.c_[a * c, b * s_, np.full(N, -.004)]); o = rings("beret", V, m, N, .0026, 1, 1); st = tube("stem", [(ex[0], ex[1], H + .006), (ex[0] + .001, ex[1], H + .014), (ex[0] + .003, ex[1] + .001, H + .020)], .0016, m, 10, k=12); r = [o, st]
    if bandm: r.append(tube("bb", np.c_[a * 1.012 * c, b * 1.012 * s_, np.full(N, .001)], .0042, bandm, 12, closed=True, flat=1.6))
    return r


# ------------------------------------------------------------------ glasses
def shades(p, frame, lens, w=.047, h=.036, gap=.019, dz=-.003, dy=.0):
    """sunglasses in the resting head, then carried along"""
    b = p.b; F = p.F; V = b.vz[b.B[4]["body"]]; ez = F.eye[2] + dz; q = V[(np.abs(V[:, 0]) > .016) & (np.abs(V[:, 0]) < .052) & (np.abs(V[:, 2] - ez) < .022) & (V[:, 1] < F.eye[1] + .02)]; y0 = q[:, 1].min() - .0062 + dy; obs = []; e = V[(np.abs(V[:, 0]) > .066) & (np.abs(V[:, 2] - ez - .004) < .014) & (V[:, 1] > F.eye[1] + .03) & (V[:, 1] < F.eye[1] + .12)]; ear_y = np.percentile(e[:, 1], 45); ear_x = np.abs(e[:, 0]).min() + .003
    for s in (-1, 1):
        o = np.array(rrect2(w, h, h * .42, 10)); k = o[:, 0] * s; o[:, 1] += .0022 * (k / (w / 2)) * (o[:, 1] > 0) ; o[:, 0] *= 1 + .06 * (o[:, 1] > 0); o[o[:, 1] < 0, 0] *= .93; cx = s * (gap / 2 + w / 2); wrap = lambda x: .0030 * ((x - cx) / (w / 2)) ** 2 + .13 * max(0, (x * s - .030)) ** 1.0 * .55
        rim = np.array([(cx + x, y0 + wrap(cx + x), ez + z_) for x, z_ in o]); obs.append(tube("rim", rim, .0021, frame, 12, closed=True, flat=1.25, up=(0, 1, 0))); L = []; n = len(o)
        for r in (1, .8, .55, .3, .02): L.append(np.array([(cx + x * r, y0 + wrap(cx + x * r) - .0020 * (1 - r * r), ez + z_ * r) for x, z_ in o]))
        F_ = [(i * n + k_, i * n + (k_ + 1) % n, (i + 1) * n + (k_ + 1) % n, (i + 1) * n + k_) for i in range(4) for k_ in range(n)] + [tuple(4 * n + k_ for k_ in range(n))]; obs.append(mesh("lens", np.concatenate(L), F_, mat=lens)); xo = cx + s * (w / 2 + .0015); hz = ez + h * .22; obs.append(tube("temple", [(xo, y0 + wrap(xo) + .001, hz), (xo + s * .004, y0 + .010, hz + .0005), (s * max(ear_x, abs(xo) + .0055), y0 + .045, hz + .001), (s * ear_x, ear_y, hz), (s * (ear_x - .001), ear_y + .018, hz - .010), (s * (ear_x - .003), ear_y + .026, hz - .024)], .0019, frame, 12, k=50, flat=1.7, up=(0, 0, 1))); obs.append(shift(rbox("hinge", (.0045, .0055, .0060), (xo, y0 + wrap(xo) + .0004, hz), frame, .0012, 3)))
    obs.append(tube("bridge", [(-gap / 2 - .001, y0 + .0005, ez + h * .16), (-gap / 4, y0 - .0022, ez + h * .27), (0, y0 - .0030, ez + h * .30), (gap / 4, y0 - .0022, ez + h * .27), (gap / 2 + .001, y0 + .0005, ez + h * .16)], .0020, frame, 12, k=30)); H = b.R["head"]; put(obs, b.P["head"] - H @ b.j["head"], H); return obs


# ------------------------------------------------------------------ card, chip, wand
def cardimg(path):
    W, H = 750, 1050; im = Image.new("RGB", (W * 2, H * 2), (244, 236, 220)); d = ImageDraw.Draw(im); col = (22, 16, 20); red = (124, 12, 28); g = (178, 130, 58); f = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", n); fs = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
    d.rounded_rectangle((70, 70, 2 * W - 70, 2 * H - 70), 70, outline=g, width=9); d.rounded_rectangle((92, 92, 2 * W - 92, 2 * H - 92), 56, outline=g, width=3)
    def corner(q): e = ImageDraw.Draw(q); e.text((218, 250), "A", font=f(250), fill=col, anchor="mm"); e.text((218, 470), "♠", font=fs(230), fill=col, anchor="mm")
    corner(im); im = im.rotate(180); corner(im); d = ImageDraw.Draw(im); d.text((W, H - 40), "♠", font=fs(1180), fill=col, anchor="mm"); p = TEX + "eye_card.png"; emblem_img(p, 430, col=(222, 170, 84, 255), w=1.15); e = Image.open(p); im.paste(e, (W - 215, H - 190), e); im = im.resize((W, H), Image.LANCZOS); im.save(path); return path


def playcard(w=.066, h=.0925, th=.0007, bend=.010):
    """ace with the eye, a little curved; x across, y up, z = face"""
    face = NT("cface", {"Roughness": .34, "Coat Weight": .35, "Coat Roughness": .15}); t = face.n.new("ShaderNodeTexImage"); t.image = img(cardimg(TEX + "ace.png")); face.l.new(t.outputs[0], face.b.inputs["Base Color"]); bk = plain("cback", (.16, .010, .022), .35, coat=.3); o = np.array(rrect2(w, h, .0042, 6)); nx, ny = 14, 20; xs, ys = np.linspace(-.5, .5, nx), np.linspace(-.5, .5, ny); V, F, uv = [], [], []
    for y in ys:
        for x in xs: V.append((x * w, y * h, bend * (y * 2) ** 2 * .35 + bend * .12 * (x * 2) ** 2)); uv.append((x + .5, y + .5))
    for i in range(ny - 1):
        for j in range(nx - 1): F.append((i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j))
    g = Garment(np.array(V), F, np.array(uv), F); r = .0045; sdf = lambda P_: r - np.linalg.norm(np.maximum(np.abs(P_[:, :2]) - np.array([w / 2 - r, h / 2 - r]), 0), axis=1); return shell(cut(denser(g, 2), sdf), face.m, th, bk, sub=0, name="card")


def chip(m1=(.010, .16, .165), m2=(.72, .66, .54), gold=(.86, .58, .22), r=.0225, h=.0046):
    """poker chip: edge spots, golden middle with the eye"""
    em = emblem_img(TEX + "eye_chip.png", 512, col=(255, 255, 255, 255), w=1.5); k = NT("chip", {"Roughness": .34, "Coat Weight": .3, "Coat Roughness": .15}); x, y, z_ = k.xyz(k.obj()); rad = k.m_("SQRT", k.m_("ADD", k.m_("MULTIPLY", x, x), k.m_("MULTIPLY", y, y))); ang = k.m_("FLOORED_MODULO", k.m_("ADD", k.m_("ARCTAN2", y, x), math.pi), math.pi / 3); sp = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", ang, math.pi / 6)), .22); outer = k.m_("GREATER_THAN", rad, r * .70); c = k.mix(k.m_("MULTIPLY", sp, outer), m1, m2); dot = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", k.m_("FLOORED_MODULO", k.m_("ADD", k.m_("ARCTAN2", y, x), math.pi), math.pi / 12), math.pi / 24)), .055); ring_ = k.m_("MULTIPLY", dot, k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", rad, r * .645)), r * .022)); c = k.mix(ring_, c, m2); mp = k.n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (r * 1.16),) * 3; mp.inputs["Location"].default_value = (.5, .5, 0); k.l.new(k.obj(), mp.inputs[0]); t = k.n.new("ShaderNodeTexImage"); t.image = img(em); t.extension = "CLIP"; k.l.new(mp.outputs[0], t.inputs[0]); ins = k.m_("LESS_THAN", rad, r * .575); c = k.mix(ins, c, (.030, .018, .012)); go = k.m_("MULTIPLY", t.outputs["Alpha"], ins); rg = k.m_("LESS_THAN", k.m_("ABSOLUTE", k.m_("SUBTRACT", rad, r * .575)), r * .020); go = k.m_("MAXIMUM", go, rg); c = k.mix(go, c, gold); k.set("Base Color", c); k.set("Metallic", go)
    k.set("Normal", k.bump(k.noise(900, 2, k.obj()), .0002, .3)); o = turn("chip", [(0, -h * .42), (r * .60, -h * .42), (r * .62, -h * .5), (r * .95, -h * .5), (r, -h * .38), (r, h * .38), (r * .95, h * .5), (r * .62, h * .5), (r * .60, h * .42), (0, h * .42)], k.m, 96, 40); return o


# ------------------------------------------------------------------ clock with charges
def dialimg(path, N=768):
    S = N * 3; im = Image.new("RGB", (S, S), (3, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; R = S * .47; yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - c, yy - c) / R; g = np.clip(1.05 - r * .55, 0, 1) ** 1.6; a = np.zeros((S, S, 3)); a[..., 0] = 150 * g; a[..., 1] = 6 * g; a[..., 2] = 8 * g; im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); w = (255, 214, 176)
    for i in range(60): t = math.radians(i * 6); a_, b = (.80 if i % 5 == 0 else .87), .94; d.line([(c + R * a_ * math.sin(t), c - R * a_ * math.cos(t)), (c + R * b * math.sin(t), c - R * b * math.cos(t))], fill=w, width=int(R * (.040 if i % 5 == 0 else .014)))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", int(R * .27))
    for i in (12, 3, 6, 9): t = math.radians(i * 30); d.text((c + R * .60 * math.sin(t), c - R * .60 * math.cos(t)), str(i), font=f, fill=w, anchor="mm")
    d.pieslice([c - R * .5, c - R * .5, c + R * .5, c + R * .5], -90, -90 + 30, fill=(255, 40, 20)); im.resize((N, N), Image.LANCZOS).save(path); return path


def bomb(R=.036, dark=(.090, .006, .010)):
    """three charges in leather and brass with a clock whose dial glows; stands on the origin, front = -y"""
    br = BRASS("bbrass", .20); dk = leather2("charge", dark, .42, 300, wear=.3); st = STEEL("bst", .22); obs = []; L = .112; r = .0168
    for x, y in ((-.0338, .004), (0, .010), (.0338, .004)): obs += [shift(turn("ch", [(0, 0), (r - .002, 0), (r, .002), (r, L - .002), (r - .002, L), (0, L)], dk, 48, 40), (x, y, 0))] + [shift(turn("chc", [(0, z0 - .0004), (r - .001, z0 - .0004), (r + .0012, z0 + .001), (r + .0012, z0 + .009), (r - .0005, z0 + .0105), (0, z0 + .0105)], br, 48, 40), (x, y, 0)) for z0 in (0, L - .010)]
    o = rrect2(.106, .044, .0205, 10)
    for z0 in (.026, .080): obs.append(shift(loft3("strap", [[(x * s, y * s, h) for x, y in o] for s, h in ((1.0, 0), (1.022, .001), (1.022, .0085), (1.0, .0095))], br, cap=False), (0, .006, z0)))
    # clock case, axis along -y
    A = zto((0, -1, 0)); cz = .058; q = [turn("case", [(0, 0), (R * 1.0, 0), (R * 1.06, .002), (R * 1.06, .016), (R * 1.12, .018), (R * 1.13, .0215), (R * 1.10, .0245), (R * 1.02, .0255), (R * .98, .0240), (R * .97, .0205)], br, 96, 28)]; d = NT("dial", {"Roughness": .4}); t = d.n.new("ShaderNodeTexImage"); t.image = img(dialimg(TEX + "dial.png")); mp = d.n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.5 / R, .5 / R, 1); mp.inputs["Location"].default_value = (.5, .5, 0); d.l.new(d.obj(), mp.inputs[0]); d.l.new(mp.outputs[0], t.inputs[0]); d.l.new(t.outputs[0], d.b.inputs["Base Color"]); d.l.new(t.outputs[0], d.b.inputs["Emission Color"]); d.b.inputs["Emission Strength"].default_value = 5.5; q.append(turn("dial", [(0, .0190), (R * .985, .0190)], d.m, 96))
    hand = plain("chand", (.02, .012, .01), .4); q.append(shift(plate("h1", [(-.0011, -.006), (.0011, -.006), (.0007, R * .74), (0, R * .80), (-.0007, R * .74)], .0008, hand, .0002), (0, 0, .0206), rot((0, 0, 1), 8))); q.append(shift(plate("h2", [(-.0015, -.006), (.0015, -.006), (.0010, R * .48), (0, R * .54), (-.0010, R * .48)], .0008, hand, .0002), (0, 0, .0214), rot((0, 0, 1), -52))); q.append(turn("hub", [(0, .0226), (.0022, .0222), (.0026, .0208), (.0026, .0195)], br, 24, 50)); q.append(turn("glass", [(0, .0276), (R * .4, .0272), (R * .75, .0258), (R * .97, .0238)], glassmat("bglass"), 96, 60))
    for i in range(8): t_ = math.radians(22.5 + 45 * i); q.append(shift(turn("riv", [(0, .0016), (.0012, .0013), (.0019, .0004), (.0020, 0)], br, 16, 60), (R * 1.055 * math.cos(t_), R * 1.055 * math.sin(t_), .0246)))
    shift(q, (0, -.0125, cz), A); obs += q
    # winder and wires
    obs.append(rod("wk", .0022, (R * .9, -.022, cz + R * .62), (R * 1.35, -.022, cz + R * .98), st, 16, .0004)); obs.append(shift(tube("wkh", [(math.cos(a) * .0065, 0, math.sin(a) * .0045) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)], .0014, st, 10, closed=True), (R * 1.46, -.022, cz + R * 1.08)))
    for c, pts in (((.30, .012, .010), [(-.034, .004, L), (-.036, -.004, L + .020), (-.020, -.022, L + .026), (-.006, -.030, L + .008), (-.004, -.026, cz + R * 1.02)]), ((.008, .16, .15), [(0, .010, L), (.004, .004, L + .026), (.020, -.014, L + .024), (.016, -.026, L + .004), (.010, -.026, cz + R * 1.0)]), ((.55, .34, .08), [(.034, .004, L), (.040, .002, L + .016), (.034, -.014, L + .020), (.024, -.024, L + .000), (.020, -.024, cz + R * .9)])): obs.append(tube("wire", pts, .0016, plain("wm", c, .3, coat=.6), 10, k=50))
    return obs, np.array([0, -.045, cz])


# ------------------------------------------------------------------ magnifier, lantern, shield
def sheenimg(path, N=512):
    """soft light on glass: a bright crescent at the upper left, a weak one opposite, a faint broad streak"""
    y, x = np.mgrid[0:N, 0:N]; x = (x + .5) / N * 2 - 1; y = 1 - (y + .5) / N * 2; r = np.hypot(x, y); a = np.degrees(np.arctan2(y, x)); d = lambda c: np.abs((a - c + 180) % 360 - 180); band = smooth(.70, .82, r) * smooth(.95, .87, r); f = .62 * band * smooth(46, 12, d(128)) + .20 * smooth(.76, .85, r) * smooth(.94, .88, r) * smooth(30, 6, d(-48)); t = x * .72 + y * -.69; f += (.060 * smooth(-.42, -.30, t) * smooth(.02, -.10, t) + .030 * smooth(.08, .13, t) * smooth(.26, .20, t)) * smooth(.97, .90, r); f += .035 * smooth(1., .4, r); cv2.imwrite(path, (np.clip(f * (r < .985), 0, 1) * 255).astype(np.uint8)); return path


def magnifier(R=.043, L=.118, lens=True, t=.0020):
    """ring in the x-y plane, handle along -y, looks along z"""
    br = BRASS("mbrass", .15); wd = woodmat("mwood", ax="y"); obs = [turn("mring", [(R - .0012, -.0052), (R + .0012, -.0058), (R + .0040, -.0040), (R + .0050, 0), (R + .0040, .0040), (R + .0012, .0058), (R - .0012, .0052), (R - .0022, .0030), (R - .0022, -.0030)], br, 128, 40, closed=True)]
    g = bpy.data.materials.new("lens"); g.use_nodes = True; n, l = g.node_tree.nodes, g.node_tree.links; n.remove(n["Principled BSDF"]); gl = n.new("ShaderNodeBsdfGlass"); gl.inputs["IOR"].default_value = 1.46; gl.inputs["Roughness"].default_value = 0.; gl.inputs["Color"].default_value = (.97, .99, .98, 1); tr = n.new("ShaderNodeBsdfTransparent"); lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMixShader"); mxx = n.new("ShaderNodeMath"); mxx.operation = "MAXIMUM"; l.new(lp.outputs["Is Shadow Ray"], mxx.inputs[0]); l.new(lp.outputs["Is Diffuse Ray"], mxx.inputs[1]); l.new(mxx.outputs[0], mx.inputs[0]); l.new(gl.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
    if lens: r = np.linspace(0, 1, 18); obs.append(turn("lens", [(R * .985 * q, -t * (1 - q * q) - .0006) for q in r] + [(R * .985 * q, t * (1 - q * q) + .0006) for q in r[::-1]], g, 128, 80))
    sh = bpy.data.materials.new("sheen"); sh.use_nodes = True; n, l = sh.node_tree.nodes, sh.node_tree.links; n.remove(n["Principled BSDF"]); t_ = n.new("ShaderNodeTexImage"); t_.image = img(sheenimg(TEX + "sheen.png"), True); tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["UV"], t_.inputs[0]); em = n.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .95, .86, 1); em.inputs[1].default_value = 1.25; tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); l.new(t_.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs["Surface"]); r_ = R * .985; q = mesh("sheen", [(-r_, -r_, .0046), (r_, -r_, .0046), (r_, r_, .0046), (-r_, r_, .0046)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2, 3)], sh, smooth=False); q.visible_shadow = q.visible_diffuse = q.visible_glossy = False; obs.append(q)
    A = zto((0, -1, 0)); h = [turn("fer", [(0, 0), (.0042, .0), (.0048, .004), (.0046, .012), (.0062, .015), (.0084, .018), (.0088, .024), (.0080, .026)], br, 48, 30), turn("mhand", [(.0078, .025), (.0088, .034), (.0106, .055), (.0116, .078), (.0112, .098), (.0092, L - .006), (.0070, L)], wd, 48, 40), turn("mcap", [(.0074, L - .002), (.0084, L), (.0086, L + .004), (.0066, L + .008), (.0030, L + .0098), (0, L + .0100)], br, 48, 30)]; shift(h, (0, -R - .0040, 0), A); return obs + h


def lantern(s=1.):
    """small storm lantern hanging from its ring (origin = place of the fingers), z up"""
    br = BRASS("lbrass", .24); ir = metal("liron", (.055, .060, .062), .38, .5, .5); gm = glassmat("lglass", (1, .97, .90), .02, 1.45); fl = mat("flame", (1, .6, .2), .5, emit=(1, .50, .13, 60)); wx = mat("lwax", (.85, .74, .55), .45, sss=.5, emit=(1, .42, .12, 1.3)); obs = []; T_ = -.052        # top of the hood
    a = np.linspace(math.radians(-28), math.radians(208), 40); obs.append(tube("bail", np.c_[.036 * np.cos(a), np.zeros(40), -.036 + .036 * np.sin(a) * 1.0], .0021, ir, 12)); 
    hood = [(0, 0), (.006, -.001), (.010, -.004), (.0105, -.010), (.013, -.012), (.0135, -.018), (.026, -.026), (.040, -.037), (.0445, -.041), (.0445, -.044), (.036, -.0445)]; obs.append(shift(turn("hood", hood, br, 96, 30), (0, 0, T_ + .012))); obs.append(shift(turn("vent", [(.0140, 0), (.0150, 0), (.0150, .0022), (.0140, .0022)], ir, 48, 30, closed=True), (0, 0, T_ - .0035)))
    zt, zb = T_ - .033, T_ - .121; obs.append(turn("glass", [(.031, zt), (.0345, zt - .012), (.0365, zt - .040), (.0350, zt - .070), (.0315, zb)], gm, 96, 80)); obs.append(turn("ringt", [(.030, zt + .003), (.034, zt + .003), (.0345, zt - .002), (.030, zt - .002)], br, 96, 30, closed=True))
    for i in range(4):
        t = math.radians(45 + 90 * i); c, q = math.cos(t), math.sin(t); obs.append(tube("post", [(.041 * c, .041 * q, zt + .002), (.0415 * c, .0415 * q, zt - .044), (.041 * c, .041 * q, zb - .002)], .0018, br, 10, k=14))
    for dz in (.030, .058): obs.append(turn("guard", [(.0395 + .0012 * math.cos(x), zt - dz + .0012 * math.sin(x)) for x in np.linspace(0, 2 * np.pi, 9)[:-1]], br, 96, 90, closed=True))
    obs.append(turn("base", [(0, zb + .002), (.030, zb + .002), (.034, zb + .004), (.043, zb + .003), (.0455, zb - .001), (.0455, zb - .010), (.043, zb - .014), (.046, zb - .020), (.0475, zb - .026), (.046, zb - .030), (0, zb - .030)], br, 96, 28)); hc = .040; obs.append(turn("wax", [(0, zb + .002), (.0135, zb + .002), (.0132, zb + hc), (.0100, zb + hc - .002), (0, zb + hc - .003)], wx, 40, 50)); f = turn("flame", [(0, zb + hc - .001), (.0040, zb + hc + .004), (.0056, zb + hc + .011), (.0046, zb + hc + .020), (.0022, zb + hc + .029), (0, zb + hc + .036)], fl, 24, 90); f.visible_shadow = False; obs.append(f); obs.append(rod("wick", .0008, (0, 0, zb + hc - .004), (0, 0, zb + hc + .005), plain("wick", (.02, .012, .01), .9), 8)); return obs, np.array([0, 0, zb + hc + .014]), zb - .030


def shield(W=.40, H=.48, bulge=.055, face=(.0045, .060, .064)):
    """convex shield with a brass edge, rivets and the eye; z = towards the opponent, y up"""
    br = BRASS("sbrass", .20); k = NT("sface", {"Coat Weight": .5, "Coat Roughness": .16, "Specular IOR Level": .5}); n1 = k.noise(14, 5, k.obj(), .6); n2 = k.voro(230, k.obj(), "SMOOTH_F1"); sc_ = k.n.new("ShaderNodeMapping"); sc_.inputs["Scale"].default_value = (420, 14, 14); sc_.inputs["Rotation"].default_value = (0, 0, .8); k.l.new(k.obj(), sc_.inputs[0]); s3 = k.ramp(k.noise(1, 3, sc_.outputs[0]), .70, .74, 0, .5); c = k.mix(k.ramp(n1, .3, .7), face, tuple(x * 1.9 for x in face)); c = k.mix(s3, c, tuple(x * 3.4 + .02 for x in face)); k.set("Base Color", c); k.set("Roughness", k.ramp(n1, .3, .7, .30, .46)); k.set("Normal", k.bump(k.m_("ADD", n2, k.m_("MULTIPLY", s3, -1.)), .0012, .55))
    o = spline([(0, H * .500), (W * .24, H * .475), (W * .43, H * .455), (W * .497, H * .40), (W * .500, H * .18), (W * .462, -H * .08), (W * .36, -H * .28), (W * .19, -H * .43), (0, -H * .51), (-W * .19, -H * .43), (-W * .36, -H * .28), (-W * .462, -H * .08), (-W * .500, H * .18), (-W * .497, H * .40), (-W * .43, H * .455), (-W * .24, H * .475)], 200); zf = lambda x, y: bulge * (1 - (x / (W * .5)) ** 2 * .82 - (y / (H * .5)) ** 2 * .30) - .010; V, F = [], []; n = len(o); R_ = np.linspace(0, 1, 26)[1:]
    for r in R_: V += [(x * r, y * r, zf(x * r, y * r)) for x, y in o]
    for i in range(len(R_) - 1):
        for j in range(n): F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    F.append(tuple(range(n))[::-1]); m = mesh("shield", V, F, mat=k.m); md = m.modifiers.new("so", "SOLIDIFY"); md.thickness = .006; md.offset = -1; obs = [m]; E = lambda r, dz=0.: np.array([(x * r, y * r, zf(x * r, y * r) + dz) for x, y in o]); obs.append(tube("srim", E(1.), .0088, br, 16, closed=True, up=(0, 0, 1))); obs.append(tube("sline", E(.875, .0005), .0026, br, 10, closed=True, up=(0, 0, 1)))
    for i in range(0, 200, 10): x, y = o[i] * .938; nn = unit(np.array([bulge * .82 * 2 * x / (W * .5) ** 2, bulge * .30 * 2 * y / (H * .5) ** 2, 1])); obs.append(put(turn("rv", [(0, .0044), (.0028, .0038), (.0046, .0018), (.0052, 0)], br, 24, 70), (x, y, zf(x, y)), zto(nn)))
    s = W * .345; yc = H * .055; t = np.linspace(-1, 1, 70); up_ = [(x, .52 * (1 - abs(x) ** 2.1) ** 1.12) for x in t]; pj = lambda P_: np.array([(x * s, y * s + yc, zf(x * s, y * s + yc) + .0012) for x, y in P_]); obs.append(tube("eye", pj(up_ + [(x, -y) for x, y in reversed(up_)][1:-1]), .0042, br, 12, closed=True, up=(0, 0, 1)))
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for r, w in ((.385, .0036), (.325, .0014)): obs.append(tube("ir", pj([(r * math.cos(x), r * math.sin(x)) for x in a]), w, br, 10, closed=True, up=(0, 0, 1)))
    obs.append(put(turn("pupil", [(0, .0085), (.010, .0078), (.017, .0050), (.0205, .0010), (.021, -.002)], br, 48, 60), (0, yc, zf(0, yc)), np.eye(3)))
    for i in range(24): q = 2 * math.pi * i / 24; obs.append(tube("ray", pj([(r * math.cos(q), r * math.sin(q)) for r in (.19, .315 if i % 2 else .28)]), .0016, br, 8, up=(0, 0, 1)))
    for i in range(-4, 5):
        q = math.radians(90 + i * 14)
        for sg in (1, -1): x0, y0 = 1.02 * math.cos(q) * .92, .18 + .58 * math.sin(q); l_ = .13 if i % 2 else .24; obs.append(tube("ray", pj([(x0, sg * y0), (x0 + l_ * math.cos(q), sg * (y0 + l_ * math.sin(q)))]), .0022, br, 8, up=(0, 0, 1)))
    return obs, zf


# ------------------------------------------------------------------ weapons
def rifle():
    """hunting rifle: z = muzzle, x = up (scope), y = side; origin = the grip behind the trigger"""
    wd = woodmat("rstock", (.055, .020, .009), (.24, .105, .042), "z", .24, .7); bl = metal("blued", (.115, .125, .15), .24, .03, .0); bk = plain("rblack", (.010, .010, .012), .30, coat=.4); br = BRASS("rbrass", .2); obs = []; el = lambda x0, rx, ry, h, n=28, p=2.4: [(x0 + rx * np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / p), ry * np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / p), h) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    sec = [(-.335, -.060, .058, .018), (-.330, -.060, .061, .0205), (-.24, -.046, .053, .0205), (-.16, -.033, .042, .0195), (-.10, -.020, .030, .0175), (-.05, -.012, .0215, .0160), (0, -.006, .0200, .0160), (.035, -.004, .0215, .0175), (.07, -.004, .0225, .0190), (.16, -.004, .0215, .0190), (.28, .000, .0170, .0165), (.375, .003, .0135, .0140), (.385, .004, .0110, .0115)]; from scipy.interpolate import PchipInterpolator as PI; S = np.array(sec); z_ = np.linspace(S[0, 0], S[-1, 0], 90); q = [PI(S[:, 0], S[:, i])(z_) for i in (1, 2, 3)]; o = loft3("stock", [el(a, b, c, h) for h, a, b, c in zip(z_, *q)], wd); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; obs.append(o); obs.append(loft3("butt", [el(-.060, .0615, .0210, h) for h in (-.342, -.335)], bk))
    rx = .021; obs.append(loft3("receiver", [el(rx - .004, .0150 * s, .0145 * s, h, 32, 3.) for h, s in ((.018, .7), (.024, 1), (.175, 1), (.182, .8))], bl)); obs.append(rod("barrel", .0092, (rx, 0, .18), (rx, 0, .625), bl, 40, .0006, .0074)); obs.append(rod("crown", .0088, (rx, 0, .600), (rx, 0, .632), bl, 40, .0012)); obs.append(rod("bore", .0042, (rx, 0, .6318), (rx, 0, .6326), plain("bore", (0, 0, 0), 1), 24)); obs.append(rod("bolt", .0068, (rx + .001, 0, -.004), (rx + .001, 0, .03), STEEL("rst", .16), 32, .0012)); obs.append(tube("bh", [(rx - .002, .010, .034), (rx - .006, .026, .030), (rx - .016, .040, .024)], .0036, STEEL("rst2", .16), 12, k=16)); obs.append(shift(turn("bk", [(0, -.0085)] + [(.0085 * math.cos(t), .0085 * math.sin(t)) for t in np.linspace(-1.5, 1.5, 18)] + [(0, .0085)], bk, 32, 80), (rx - .019, .045, .022)))
    sx = .062; obs += [rod("tube", .0128, (sx, 0, .010), (sx, 0, .215), bk, 48), turn("obj", [(.0128, .205), (.0135, .212), (.0205, .245), (.0212, .250), (.0212, .292), (.0196, .294), (.0188, .290)], bk, 64, 30), turn("eyep", [(.0128, .020), (.0140, .012), (.0180, -.004), (.0186, -.010), (.0186, -.040), (.0172, -.043), (.0164, -.040)], bk, 64, 30)]; [shift(x, (sx, 0, 0)) for x in obs[-2:]]; gl = NT("rlens", {"Metallic": 0., "Roughness": .03, "Coat Weight": 1., "Specular IOR Level": 1.}); gl.set("Base Color", (.010, .030, .050)); obs += [shift(turn("l1", [(0, .2885), (.0100, .2872), (.0190, .2845)], gl.m, 64, 80), (sx, 0, 0)), shift(turn("l2", [(0, -.0392), (.0165, -.0368)], gl.m, 64, 80), (sx, 0, 0))]
    for z0 in (.050, .160): obs.append(shift(turn("mount", [(.0126, 0), (.0160, .0005), (.0160, .0145), (.0126, .015)], bl, 48, 30), (sx, 0, z0))); obs.append(rbox("mb", (.030, .014, .013), (sx - .024, 0, z0 + .0075), bl, .002, 2))
    obs.append(rod("tur", .0085, (sx + .008, 0, .108), (sx + .024, 0, .108), bk, 40, .0012)); obs.append(rod("tur2", .0085, (sx, .008, .108), (sx, .023, .108), bk, 40, .0012)); obs.append(rod("turb", .0140, (sx, 0, .094), (sx, 0, .122), bk, 48, .002))
    obs.append(tube("guard", [(-.022, 0, -.002), (-.040, 0, .004), (-.050, 0, .024), (-.049, 0, .050), (-.040, 0, .068), (-.024, 0, .074)], .0026, bl, 12, k=40, flat=.6)); obs.append(tube("trig", [(-.020, 0, .036), (-.032, 0, .036), (-.042, 0, .029)], .0022, STEEL("rst3", .2), 10, k=14)); obs.append(shift(rbox("plate", (.004, .024, .070), (-.0275, 0, .115), bl, .0015, 2)))
    for z0, x in ((-.27, -.108), (.33, -.020)): obs.append(tube("sw", [(x + .006 * math.cos(t) - .006, .010 * math.sin(t), z0) for t in np.linspace(0, 2 * np.pi, 20, endpoint=False)], .0014, bl, 8, closed=True))
    return obs


def revolver(L=.098):
    """x = muzzle, z = up, y = side; origin = behind the cylinder at the axis of the bore"""
    st = metal("gst", (.60, .61, .64), .20, .15, .3); dk = metal("gdk", (.20, .21, .23), .22, .2, .3); wd = woodmat("gwood", (.060, .020, .010), (.26, .110, .045), "z", .25, .7); br = BRASS("gbrass", .16); X = rot((1, 0, 0), 90); obs = []; V_ = lambda pts, th, m, bev=.0016: shift(plate("pl", pts, th, m, bev), (0, 0, 0), X)          # outline in x-z
    fr = [(.0465, .0205), (.0470, .0), (.046, -.021), (.041, -.0265), (.030, -.0275), (.012, -.0275), (.000, -.030), (-.008, -.036), (-.018, -.041), (-.024, -.036), (-.0235, -.026), (-.026, -.012), (-.023, .002), (-.016, .0095), (-.008, .0125), (-.002, .0165), (.004, .0205)]; win = [(.0025, .0165), (.0385, .0165), (.0385, -.0215), (.0025, -.0215)]
    obs.append(shift(plate("frame", fr, .0125, st, .0016, holes=[win[::-1]]), (0, 0, 0), X)); r = .0188; zc = -.0035; n = 96; fl = lambda t, k: r - .0042 * k * max(0, math.cos(6 * t)) ** 1.5; secs = [[(x, fl(t, k) * s * math.sin(t), zc + fl(t, k) * s * math.cos(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)] for x, k, s in ((.0036, 0, .94), (.0045, 0, 1), (.0135, 0, 1), (.0165, .55, 1), (.0195, 1, 1), (.0365, 1, 1), (.0375, 1, .95))]; obs.append(loft3("cyl", secs, st, smooth_=35))
    for i in range(6): t = math.radians(60 * i + 30); c = np.array([.0374, .0118 * math.sin(t), zc + .0118 * math.cos(t)]); obs.append(rod("cham", .0052, c, c + [.0004, 0, 0], plain("hole", (.004, .004, .005), .6), 24)); obs.append(rod("nt", .0016, (.0085, (r + .0002) * math.sin(t), zc + (r + .0002) * math.cos(t)), (.0120, (r + .0002) * math.sin(t), zc + (r + .0002) * math.cos(t)), dk, 10))
    zb = .0083; x0 = .044; obs.append(rod("barrel", .0088, (x0, 0, zb), (x0 + L, 0, zb), st, 48, .001)); obs.append(rod("bore", .0046, (x0 + L, 0, zb), (x0 + L + .0003, 0, zb), plain("bore2", (0, 0, 0), 1), 24)); obs.append(rbox("rib", (L - .002, .0062, .0050), (x0 + L / 2 - .001, 0, zb + .0098), st, .0009, 2)); obs.append(rbox("lug", (L * .86, .0098, .0105), (x0 + L * .43, 0, zb - .0125), st, .0036, 4)); obs.append(rod("ej", .0030, (x0 + L * .1, 0, zb - .0140), (x0 + L * .93, 0, zb - .0140), dk, 20, .0006)); obs.append(V_([(x0 + L - .018, zb + .0118), (x0 + L - .004, zb + .0118), (x0 + L - .004, zb + .0185), (x0 + L - .009, zb + .0185)], .0030, dk, .0005)); obs.append(V_([(-.004, .0165), (.004, .0205), (.004, .0235), (-.002, .0225)], .0070, dk, .0006))
    obs.append(V_([(-.012, .004), (-.006, .010), (-.007, .0195), (-.013, .0255), (-.023, .0265), (-.0245, .0235), (-.0165, .0205), (-.0155, .0125), (-.0195, .004)], .0062, dk, .0010))                                         # hammer
    obs.append(tube("tg", [(.036, 0, -.0265), (.0375, 0, -.036), (.031, 0, -.0475), (.018, 0, -.0510), (.004, 0, -.0465), (-.004, 0, -.0345)], .0022, st, 12, k=40, flat=1.9, up=(0, 1, 0))); obs.append(tube("tr", [(.016, 0, -.026), (.0175, 0, -.034), (.0150, 0, -.0415), (.0105, 0, -.0450)], .0022, dk, 10, k=16))
    P_ = [((-.0180, -.0120), (.0010, -.0310), .0078), ((-.0265, -.0230), (-.0010, -.0395), .0098), ((-.0325, -.0380), (-.0040, -.0505), .0122), ((-.0370, -.0550), (-.0080, -.0640), .0128), ((-.0420, -.0730), (-.0110, -.0800), .0128), ((-.0475, -.0900), (-.0140, -.0960), .0134), ((-.0500, -.1000), (-.0165, -.1055), .0128), ((-.0485, -.1040), (-.0195, -.1085), .0100)]; S_ = []
    from scipy.interpolate import PchipInterpolator as PI; q = np.array([[a[0], a[1], b[0], b[1], w] for a, b, w in P_]); u = np.linspace(0, 1, len(q)); uu = np.linspace(0, 1, 40); q = np.stack([PI(u, q[:, i])(uu) for i in range(5)], 1)
    for a0, a1, b0, b1, w in q: c = np.array([(a0 + b0) / 2, (a1 + b1) / 2]); e = np.array([b0 - a0, b1 - a1]) / 2; S_.append([(c[0] + e[0] * math.cos(t), w * np.sign(math.sin(t)) * abs(math.sin(t)) ** .8, c[1] + e[1] * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 32, endpoint=False)])
    g = loft3("grip", S_, wd); m = g.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; obs.append(g)
    for sg in (-1, 1): obs.append(put(turn("med", [(0, .0016), (.0040, .0014), (.0052, .0008), (.0056, -.001)], br, 32, 50), (-.0205, sg * .0118, -.0500), zto((0, sg, 0)))); obs.append(put(turn("scr", [(0, .0008), (.0020, .0007), (.0026, 0)], dk, 20, 50), (-.0085, sg * .0062, -.0085), zto((0, sg, 0)))); obs.append(put(turn("scr", [(0, .0008), (.0020, .0007), (.0026, 0)], dk, 20, 50), (.0290, sg * .0062, -.0242), zto((0, sg, 0))))
    return obs
