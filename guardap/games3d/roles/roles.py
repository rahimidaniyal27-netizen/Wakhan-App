"""the 12 roles: each function builds one person with clothes, hair, prop, light and camera.   python3 roles.py <role> <mode> [samples] [scale]"""
from props12 import *
DRY = False; HAIR = 1.; ME = lambda p: p
MF, CT, ZO = (1, .075, .05), (.03, .72, .66), (.40, .25, 1.)        # rim colours: mafia, citizens, zodiac


class P:
    """one person"""
    def __init__(s, name, sex, old, race, muscle, weight, height, face, sid, skin, **sk):
        s.name = name; hs = sk.pop("hs", .22); face = dict({"head/head-scale-vert-incr": hs, "head/head-scale-horiz-incr": hs, "head/head-scale-depth-incr": hs * 1.8}, **(face or {})) if hs else face; s.b = Body(shape(sex, old, race, muscle, weight, height, face, sid)); s.B = base(); s.rest = Body(s.b.v); s.skinargs = dict(sk); s.skinname = skin; s.hide = np.zeros(len(s.b.v), bool); s.z0 = s.b.j["neck_01"][2]; s.F = Face(s.b)
        s.hr, s.hl = None, None
    def hands(s): s.hr, s.hl = Hand(s.b, "r"), Hand(s.b, "l"); return s.hr, s.hl
    def clothes(s, g, pin, **k):
        """simulate (or only skin) a garment"""
        if DRY: g.X = s.b.skin(g.V, g.W); return g
        if g.hide is not None: s.hide |= g.hide
        return simulate(s.b, g, pin, **k)
    def body(s, sub=2, hide=True, **sk):
        a = dict(s.skinargs); a.update(sk); maps = paint_skin(s.b, s.name, s.skinname, **a); bv = s.b.skin(s.b.vz, s.B[7]); s.hide |= s.covered(); f = s.B[2]; ft = s.B[3]; k = [i for i in range(len(f)) if not (hide and s.hide[f[i]].any())]; o = mesh("body", bv, [f[i] for i in k], s.B[1], [ft[i] for i in k], skin_mat(maps), sub=sub); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS"); bm.to_mesh(o.data); bm.free(); s.o = o; s.sf = Skinface(s.b); return o
    def covered(s):
        """skin that no picture may show: trunk, shoulders and arms below the clothes (neck, throat, hands and wrists stay)"""
        b = s.b; W = s.B[7]; V = b.vz; w = lambda *p: sum(W[:, i] for i, n in enumerate(b.order) if n.startswith(p)); bd = np.zeros(len(V), bool); bd[s.B[4]["body"]] = True; tr = w("pelvis", "spine", "clavicle", "upperarm", "thigh", "calf", "foot", "ball", "Root") > .55; x, y, h = np.abs(V[:, 0]), V[:, 1], V[:, 2] - s.z0; keep = (x < .082) & (h > -.060) | (x < .060) & (h > -.215) & (y < b.j["spine_03"][1]); c = bd & tr & ~keep
        for q in "lr": ax = unit(b.j["hand_" + q] - b.j["lowerarm_" + q]); c |= bd & (W[:, b.order.index("lowerarm_" + q)] > .5) & (((V - b.j["hand_" + q]) @ ax) < -.080)
        return c
    def head(s, p): b = s.b; return b.P["head"] + b.R["head"] @ (np.array(p, float) - b.j["head"])
    def eyes(s, col, target=None, seed=1, lash=(.25, .2, .18), dy=0, dx=0, men=False, **k):
        look = (0, 0)
        if target is not None:
            e = s.head(s.F.eye); d = s.b.R["head"].T @ unit(np.array(target) - e); look = (float(np.clip(math.degrees(math.atan2(d[0], -d[1])), -26, 26)) + dx, float(np.clip(-math.degrees(math.asin(d[2])), -14, 14)) + dy)
        s.corneas = eyes(s.b, ME, "e", col, look, seed, **k)[1::2]
        if not men: lashes(s.b, ME, "e", lash)
    def hair(s, piece, m, flow, n=16000, seeds=5000, length=.10, base=(.012, .009, .008), hat=None, r=(.00014, .00006), **st):
        S = trace(s.b, piece, flow, seeds, length=length); H = style(S, int(n * HAIR), **st)
        if hat: q, z_ = under_hat(H, hat); return strands("hair", q, m, *r, sizes=z_)
        return strands("hair", H, m, *r)


def stage(yaw, cz, span=.95, rim=MF, key=(1, .80, .58), pitch=3., dx=0., at=None, K=1., R=1., R2=.55, F=1., side=-1, keyh=.75, keyx=1.05, keyy=1.5, top=.0, roll=0., d=3.4, G=1., cardkey=(1, .90, .80), RG=.32, rim2=None, front=0.):
    """camera and the light of the series. side -1: key from the left of the picture"""
    c = cam(yaw, cz, span, pitch, d, dx, roll); V = view(yaw); o = np.array(at if at is not None else (0, -.03, cz + .10)); L = lambda x, y, z_: tuple(o + V(x, y, z_)); T_ = tuple(o); s = side
    lamp("AREA", L(s * keyx, keyy, keyh), T_, 40 * K, key, .32, gloss=True)                                                      # warm key
    rim2 = rim2 or ((1, .60, .24) if rim is CT else rim)
    for x, y, z_, e, sz, rc in ((-s * 1.05, -1.05, .55, 105 * R, .55, rim), (s * 1.15, -1.0, .42, 105 * R * R2 * (.62 if rim is CT else 1), .5, rim2)): lamp("AREA", L(x, y, z_), T_, e, rc, sz); q = lamp("AREA", L(x, y, z_), T_, e * RG, rc, sz, gloss=True); q.visible_diffuse = False    # rims
    lamp("AREA", L(-s * 1.5, 1.3, -.25), T_, 4.0 * F, (.55, .62, 1), 1.2)                                                         # dark cool fill
    if top: lamp("AREA", L(0, -.35, 1.3), T_, 24 * top, (1, .86, .70), .5)
    if front: q = lamp("AREA", L(-s * .62, 2.6, .62), T_, 60 * front, (.96, .97, 1), .9, gloss=True); q.visible_diffuse = False         # window behind the camera: metal and glass that look at us get light
    if G:                                                                                                                          # cards that only show as reflections in metal, leather, silk, eyes
        for x, y, z_, e, col, sz in ((s * 1.25, .95, .25, 9, cardkey, 1.1), (-s * 1.35, .55, .10, 9, tuple(.35 + .65 * q for q in rim), .9)): q = lamp("AREA", L(x, y, z_), T_, e * G, col, sz, gloss=True); q.visible_diffuse = False
    return c


lay0 = lay


def eyelight(p, E=70., col=(1, .95, .88), side=-1):
    """a small light that only the eyes see: one living point in every eye"""
    if not getattr(p, "corneas", None): return
    c = np.array(sc().camera.location); e = p.head(p.F.eye); d = unit(c - e); rt = unit(np.cross(-d, (0, 0, 1.))); u = np.cross(rt, -d); a = math.radians(27); w = unit(d * math.cos(a) + (rt * side * .72 + u * .69) * math.sin(a)); q = lamp("AREA", tuple(e + w * 1.2), tuple(e), E, col, .42, gloss=True); q.visible_diffuse = False; co = bpy.data.collections.new("eyes"); [co.objects.link(o) for o in p.corneas]; q.light_linking.receiver_collection = co


def dress(p, g, main, shirt, tie=None, lapel=NOTCH, lapelmat=None, collar=True, btn=None, knot=None, pocket=True, square=None, shirtneck=None, off=(.0016, .0052), th=.0024):
    """suit with own collar, lapels, tie, buttons, breast pocket"""
    b = p.b; p.lay = []; al = along_suit(b); fab = fabric(g, al); g = g.keep(~np.isin(g.piece, S_BTN + S_SLBTN)); ironfront(g, p.z0, .066 if tie else .030) if (g.piece == 14).any() else None; p.lay.append(g)
    def lay(gs, *a, **k): p.lay.extend(gs); return lay0(gs, *a, **k)
    build(g, lambda q: shirt if q in S_SHIRT + S_CUFF else btn if q in S_BTN + S_SLBTN else main, fab)
    if lapel: lm = lapelmat or main; lay(layer(g, lapel, off, 2, flat=46 if lapelmat else 24), lm, al, th, name="lapel")
    if collar: lay(layer(g, COLLAR, (off[0] + .0014, off[1] + .0012), 2, flat=16), lapelmat or main, al, th, name="collar")
    if tie:
        z0 = p.z0; BL = [(-.0118, -.060), (.0118, -.060), (.0150, -.078), (.0190, -.110), (.0228, -.150), (.0262, -.195), (.0300, -.250), (.0315, -.285), (-.0315, -.285), (-.0300, -.250), (-.0262, -.195), (-.0228, -.150), (-.0190, -.110), (-.0150, -.078)]; hw = lambda h: np.interp(-h, [.06, .078, .11, .15, .195, .25, .30], [.0118, .015, .019, .0228, .0262, .03, .032]); lf = lambda V, sd: (lambda h: .0034 * np.clip(1 - (V[:, 0] / hw(h)) ** 2, 0, 1) - .0030 * np.exp(-(V[:, 0] / .0042) ** 2) * smooth(-.125, -.070, h))(V[:, 2] - z0)
        lay(layer(g, {14: [(x, z0 + h) for x, h in BL]}, (.0030, .0022), 2, roll=.006, xz=True, lift=lf), tie, al, .0018, name="tie"); c_, n_ = at_rest(g, (0, -.115, z0 - .050), (14,)); tieknot(c_ + n_ * .0010, axes(n_, up=b.R["spine_03"] @ np.array([0, .25, 1.])), knot or tie)
    if pocket: lay(layer(g, POCKET, (.0030, .0036), 2, flat=6), main, al, .0022, name="pocket")
    if square: lay(layer(g, {18: [(319.6, 119.6), (325.9, 107.4), (331.2, 116.6), (331.3, 118.6)]}, (.0012, .0014), 2, flat=8), square, al, .0010, name="square"); lay(layer(g, {18: [(314.5, 122.2), (314.4, 117.4), (318.3, 109.8), (326.2, 118.0), (326.4, 119.6)]}, (.0024, .0026), 2, flat=8), square, al, .0010, name="square2")
    if btn:
        for u in ((298.6, 174.8), (304.2, 206.5)): button(g, 18, u, btn, .0098, .0026)
        for q in getattr(p, "slb", []): sleeve_button(g, q, btn)
    return p.lay


def sleeve_button(g, at, m, r=.0068):
    """small button at a place of the resting sleeve"""
    c = np.array([g.V[f].mean(0) for f in g.F]); k = np.isin(g.piece, (20, 21, 19, 22)); d = np.linalg.norm(c - at, axis=1) + 9 * ~k; i = int(np.argmin(d)); N = g.normals(g.X); n = unit(N[g.F[i]].mean(0)); q = g.X[g.F[i]].mean(0); b = turn("sbtn", [(0, .0016), (r * .7, .0016), (r * .85, .0026), (r * .98, .0018), (r, 0)], m, 28, 60); put(b, q + n * .0008, zto(n)); return b


def capone():
    f = {"head/head-fat-incr": .50, "neck/neck-double-incr": .55, "nose/nose-scale-horiz-incr": .35, "nose/nose-hump-incr": .35, "nose/nose-volume-incr": .3, "cheek/l-cheek-volume-incr": .45, "cheek/r-cheek-volume-incr": .45, "eyes/l-eye-bag-incr": .5, "eyes/r-eye-bag-incr": .5, "head/head-age-incr": .5, "eyebrows/eyebrows-trans-down": .5, "eyebrows/eyebrows-angle-up": .55, "chin/chin-width-incr": .4, "expression/units/caucasian/eyebrows-left-down": .35, "expression/units/caucasian/eyebrows-right-down": .35}
    p = P("capone", "male", .85, "caucasian", .5, .82, .5, f, 11, "old_caucasian_male", bright=.66, sat=.95, tint=(1, .95, .90), age=1., red=.45, shadow=.35, seed=3, spots=.5, scalp=1.); b = p.b; z0 = p.z0; yaw = 28
    stand(b, -1, 6, (14, -3, -3), shrug=(3, 5)); hr, hl = p.hands()
    b.arm("r", wrist=(-.075, -.325, z0 - .125), pole=(-.50, -.12, z0 - .80), palm=(.62, .52, .10), fingers=(-.10, -.20, .95), curl=20)
    hr.set("index", 16, 34, 16, 9); hr.set("middle", 24, 30, 16, -5); hr.set("ring", 58, 72, 34, -4); hr.set("pinky", 64, 78, 34, -8); hr.thumb((.62, .42, .55), (.80, .55, .02), (.86, .44, -.18))
    b.arm("l", wrist=(.135, -.255, z0 - .375), pole=(.80, .16, z0 - .50), palm=(-.10, .95, -.18), fingers=(-.95, -.16, -.10), curl=20)
    hl.set("index", 20, 24, 14, 5); hl.set("middle", 24, 28, 16, 1); hl.set("ring", 28, 30, 18, -3); hl.set("pinky", 30, 32, 18, -8); hl.thumb((.55, .10, .80), (.80, .28, .50), (.90, .30, .25))
    g = suit(b); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=4., shrink=-.045, tag="v2", extra=[cuff_col(p.rest, s) for s in "rl"])
    wo = wool("wine", (.105, .0075, .014), stripe=((.42, .16, .14), .0165, .0011, .50), sheen=.45); sh = cotton("shirt", (.70, .66, .58)); ti = silk("tie", (.012, .010, .012), (.52, .36, .14), dots=.0095); bt = plain("btn", (.03, .012, .012), .25, coat=.6); br = BRASS("gold", .14)
    p.slb = SB; dress(p, g, wo, sh, ti, PEAK, btn=bt, square=silk("sq", (.62, .52, .38), rough=.5)); [cuff(b, p.rest, s, sh, br) for s in "rl"]
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.085, .045, .020), (e[0], e[1], z0 + .16), men=True)
    hat = headfit(b, .056, 9, .006); H = fedora(hat, felt("cream", (.62, .50, .345)), ribbonmat("bandm", (.030, .008, .010)), height=.116, brim=.070, edge=ribbonmat("em", (.030, .008, .010)), bow=1); wear(hat, H, yaw=-4, tilt=-5, nod=2)
    if not DRY:
        gm = hairmat("grey", .07, .15, rnd=.9); brows(p.sf, hairmat("bg", .50, .15, rnd=.7), 640, 1.25, length=.0110, messy=.20, arch=-.13, dz=-.05, tilt=.20)
        S = trace(b, "short04", lambda q: np.stack([q[:, 0] * 2, np.ones(len(q)), -.35 * np.ones(len(q))], 1), 5000, length=.05); S = style(S, int(24000 * HAIR), 1, 12, (.6, 1.), .004, clumps=500, clump=.45); q, zz = under_hat(S, hat); strands("hair", q, gm, .00014, .00006, sizes=zz)
        moustache(p.sf, hairmat("mg", .19, .12, rnd=.9), 7000, .0150)
    tip = cigar(hr); ring(hr, "ring"); ring(hl, "ring", stone=(.35, .004, .010)); p.smoke = (tip + np.array([0, 0, .008]), dict(s=.62, seed=3)); p.glow = [(tip, (1, .34, .10), .016, .45)]
    stage(yaw, z0 - .045, .875, MF, dx=-.028, key=(1, .84, .66)); return p


def moustache(sf, m, n=8000, L=.0135, wide=1.45, droop=.42, seed=5, r0=.00015):
    lz, nz = sf.lz, sf.nz; ax = np.abs(sf.fx); lo = lz + .02 - .10 * smooth(.7, wide, ax); hi = nz - .17 - .26 * smooth(.3, wide, ax); q = smooth(wide, wide - .35, ax) * smooth(hi + .05, hi - .05, sf.fz) * smooth(lo, lo + .10, sf.fz) * sf.front
    return strands("mous", sf.grow(q, int(n * HAIR), lambda fx, fz, p_: np.stack([np.sign(fx) * (.30 + .95 * np.abs(fx)), 0 * fx, -1 + droop * np.abs(fx)], 1), lambda fx, fz: L * (.75 + .30 * np.abs(fx)), .55, .85, 8, seed, .14), m, r0, r0 * .45)


def cigar(h, L=.135, r=.0083):
    """between the fore and the middle finger, lit"""
    a = (h.joint("index", 2) + h.joint("middle", 2)) / 2 * .55 + (h.joint("index", 3) + h.joint("middle", 3)) / 2 * .45; d, n, s = h.frame(); ax = unit(-n * .93 + d * .36 + s * .05); m0 = a - ax * .046; e = m0 + ax * L
    k = NT("leaf", {"Roughness": .62, "Specular IOR Level": .3}); x, y, z_ = k.xyz(k.obj()); w = k.noise(45, 5, k.obj(), .65); wr = k.m_("SINE", k.m_("ADD", k.m_("MULTIPLY", z_, 330), k.m_("MULTIPLY", k.m_("ARCTAN2", y, x), 1.))); k.set("Base Color", k.mix(k.ramp(w, .3, .72), (.050, .018, .007), (.145, .062, .024))); k.set("Normal", k.bump(k.m_("ADD", k.m_("MULTIPLY", w, 1.), k.m_("MULTIPLY", k.ramp(wr, .86, 1.), .7)), .0009, .7))
    o = turn("cigar", [(0, 0), (r * .62, .0005), (r * .86, .004), (r * .97, .012), (r, .03), (r * 1.02, .07), (r, L - .012), (r * .985, L - .0085)], k.m, 40, 60)
    ak = NT("ash", {"Roughness": .95}); nn = ak.noise(420, 4, ak.obj(), .7); ak.set("Base Color", ak.mix(nn, (.10, .095, .09), (.52, .50, .48))); ak.set("Normal", ak.bump(nn, .002, 1.)); em = NT("ember", {"Roughness": .9}); q = em.noise(700, 3, em.obj()); em.set("Base Color", (.05, .01, .005)); em.set("Emission Color", em.mix(q, (1, .06, .004), (1, .42, .06))); em.set("Emission Strength", em.ramp(q, .35, .65, 1.5, 16.))
    rs = np.random.RandomState(2); a_ = turn("emb", [(r * .985, L - .0088), (r * 1.0, L - .0068), (r * .985, L - .0050)], em.m, 40, 60); c = turn("ashs", [(r * .97, L - .0052), (r * .985, L - .003), (r * .95, L + .004), (r * .84, L + .0085), (r * .5, L + .0105), (0, L + .0108)], ak.m, 40, 60); m = c.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1; dm = c.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("n", "CLOUDS"); tx.noise_scale = .004; dm.texture = tx; dm.strength = .0022
    bd = NT("cband", {"Roughness": .28, "Metallic": .6}); x, y, z2 = bd.xyz(bd.obj()); bd.set("Base Color", bd.mix(bd.m_("GREATER_THAN", bd.m_("ABSOLUTE", bd.m_("SUBTRACT", z2, .036)), .0048), (.30, .012, .018), (.86, .55, .20))); b_ = turn("cb", [(r * 1.0, .029), (r * 1.045, .0292), (r * 1.045, .0428), (r * 1.0, .043)], bd.m, 40, 40)
    put([o, a_, c, b_], m0, zto(ax)); l = light("POINT", tuple(e + ax * .012), tuple(e), .05, (1, .28, .06), .006); l.visible_camera = False; h.cig = (m0, e, ax); return e


def ring(h, f="ring", stone=(.01, .16, .14), k=.46):
    """signet ring round the first link of a finger"""
    a, b_ = h.joint(f, 1), h.joint(f, 2); c = a + (b_ - a) * k; ax = unit(b_ - a); d, n, s = h.frame(); R = h.b.R[h.bn(f, 1)] @ h.n0; back = unit(-R + ax * (R @ ax)); r = FR[f] * 1.03; g = BRASS("gold", .13); q = np.stack([np.cross(back, ax), ax, back], 1)
    o = turn("ringb", [(r - .0002, -.0026), (r + .0013, -.0024), (r + .0019, 0), (r + .0013, .0024), (r - .0002, .0026)], g, 48, 50); put(o, c, zto(ax)); t = rbox("rt", (.0115, .0105, .0032), (0, 0, r + .0018), g, .0014, 3); u = rbox("rs", (.0082, .0074, .0022), (0, 0, r + .0034), plain("stone", stone, .08, coat=1., spec=.8), .0010, 3); put([t, u], c, q); return o


def stethoscope(p, g, h, holdat):
    """round the neck: tube on the right side to the chest piece in the hand, ear tubes on the left side"""
    b = p.b; z0 = p.z0; rub = plain("rubber", (.004, .030, .030), .34, coat=.35, spec=.5); st = BRASS("chrome", .12); r = .0042; T_ = lambda q: (np.asarray(q) - b.j["neck_01"]) @ b.R["spine_03"].T + b.P["neck_01"]
    U = lambda piece, pts, h: [(lambda q: q[0] + q[1][:, 2] * h)(surf(g, piece, u)) for u in pts]; hh = r + .0085
    R_ = np.array(U(17, [(250, 52), (250, 72), (255.5, 92), (258, 112), (262, 130)], hh)); L_ = np.array(U(18, [(305, 52), (305, 72), (302, 92), (302, 112), (299, 131)], hh)); nl = [surf(g, 18, (299, 131))[1][:, 2]]; nk = np.array(U(1, [(56, 53), (69, 62), (83, 65), (99, 61), (112, 53)], hh + .001)); 
    if nk[0][0] > nk[-1][0]: nk = nk[::-1]
    c, n, back = holdat; low = (R_[-1] + c) / 2 + np.array([0, -.035, -.085]); body_ = clear_path(np.vstack([R_[::-1], nk, L_]), p.lay, r + .0022, 16, 200); tube("tube", np.vstack([[c - n * .010 + back * .020], [c + back * .052 - n * .012], [low], body_[::6], body_[-1:]]), r, rub, 14, k=260); L_ = body_[-8::7]
    # ear tubes: metal fork
    e = L_[-1]; d = unit(L_[-1] - L_[-2]); n_ = nl[-1]; s_ = unit(np.cross(d, n_)); rod("yk", .0058, e - d * .004, e + d * .022, rub, 24, .001)
    for k in (-1, 1):
        q = [e + d * .018, e + d * .040 + s_ * k * .014, e + d * .085 + s_ * k * .030 + n_ * .004, e + d * .130 + s_ * k * .028 + n_ * .006, e + d * .150 + s_ * k * .014 + n_ * .010]; tube("ear", q, .0024, st, 12, k=60); t = unit(q[-1] - q[-2]); o = turn("tip", [(0, 0), (.0030, .0004), (.0058, .004), (.0062, .008), (.0040, .0125), (0, .0138)], plain("tipm", (.01, .012, .013), .4, coat=.3), 32, 60); put(o, q[-1] - t * .002, zto(t))
    # chest piece
    R = zto(n); o = turn("chest", [(0, -.0150), (.0110, -.0150), (.0125, -.0138), (.0128, -.0095), (.0060, -.0080), (.0060, -.0042), (.0150, -.0030), (.0215, -.0010), (.0232, .0012), (.0232, .0040), (.0220, .0052), (.0200, .0055), (.0196, .0046), (0, .0046)], st, 80, 28); d_ = turn("dia", [(0, .0056), (.0060, .0055), (.0066, .0050), (.0128, .0050), (.0134, .0044), (.0140, .0050), (.0194, .0050), (.0196, .0046)], plain("dia", (.60, .57, .50), .26, coat=.7), 80, 25); o2 = turn("rim", [(.0198, .0052), (.0232, .0046), (.0240, .0028), (.0232, .0008)], rub, 80, 60); put([o, d_, o2], c, R); rod("stem", .0036, c - n * .0062 + back * .004, c - n * .0085 + back * .026, st, 20, .0006); return c


def doctor():
    f = {"cheek/l-cheek-bones-incr": .4, "cheek/r-cheek-bones-incr": .4, "expression/units/african/mouth-corner-puller": .52, "nose/nose-scale-horiz-decr": .25, "head/head-oval": .3, "eyes/l-eye-scale-incr": .15, "eyes/r-eye-scale-incr": .15, "chin/chin-width-decr": .2}
    p = P("doctor", "female", .22, "african", .5, .46, .5, f, 52, "young_african_female", bright=1.62, sat=.92, tint=(1, .99, .97), age=.12, red=.12, seed=4, eyeshade=.18, lips=((.20, .040, .040), .40), roots=((.010, .007, .006), .92), line=1.98); b = p.b; z0 = p.z0; yaw = -26
    stand(b, 0, -5, (-13, -1, 3), shrug=(3, 4)); hr, hl = p.hands()
    b.arm("l", wrist=(.115, -.315, z0 - .215), pole=(.52, -.10, z0 - .85), palm=(-.70, -.02, .55), fingers=(-.42, -.52, .62), curl=20)
    hl.set("middle", 40, 52, 24, 2); hl.set("ring", 46, 58, 28, -3); hl.set("pinky", 50, 60, 30, -8); hl.set("index", 34, 40, 18, 5); hl.thumb((.70, .50, .45), (.88, .44, .10), (.93, .34, .02))
    b.arm("r", wrist=(-.250, -.120, z0 - .520), pole=(-.62, .30, z0 - .35), palm=(.80, .30, .0), fingers=(.20, -.35, -.90), curl=22); hr.set("index", 20, 24, 14, 4); hr.set("middle", 24, 28, 16, 1); hr.set("ring", 28, 32, 18, -3); hr.set("pinky", 32, 34, 18, -8); hr.thumb((.60, .12, .78), (.80, .30, .50), (.88, .34, .30))
    g = suit(b, grow=.004); SB = g.sb; waist(g, b, .10); g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=5., shrink=-.05, tag="v2", extra=[cuff_col(p.rest, s) for s in "rl"])
    co = cotton("coat", (.58, .60, .61), rough=.70, sheen=.1); bl = silk("blouse", (.008, .115, .118), rough=.42); wb = plain("wb", (.62, .61, .58), .3, coat=.5)
    p.slb = SB; dress(p, g, co, bl, None, NOTCH, btn=wb, off=(.0018, .0060), th=.0026); [cuff(b, p.rest, s, bl) for s in "rl"]
    for h_ in (.058, .112, .166, .220): q_, n_ = at_rest(p.lay[0], (0, -.12, z0 - h_), (14,), front=True); put(turn("bb", [(0, .0020), (.0030, .0020), (.0042, .0028), (.0054, .0018), (.0056, 0)], wb, 28, 60), q_ + n_ * .0008, zto(n_))
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.045, .020, .009), (e[0], e[1], z0 + .15), lash=(.05, .04, .04))
    c = (hl.joint("index", 4) + hl.joint("thumb", 4)) / 2; d, n, s = hl.frame(); V = view(yaw); face_ = unit(V(-.10, 1, .22)); stethoscope(p, g, hl, (c + unit(d) * .010 + face_ * .004, face_, unit(-d * .9 + np.array([0, 0, -.5]))))
    gold = BRASS("gold", .13); [earring(p, s, gold, "hoop", .0095) for s in "rl"]
    if not DRY: brows(p.sf, hairmat("bk", 1., .3), 400, .84, arch=-.04, dz=-.13, length=.0080); afro(p, hairmat("afrom", .97, .35, rough=.40, rnd=.3), .050, 13000, line=1.98)
    badge(p, g); stage(yaw, z0 - .045, .875, CT, side=1, dx=.0, key=(1, .84, .66)); p.side = 1; return p


def badge(p, g):
    """name plate with clip on the right side of the chest"""
    q, R = surf(g, 17, (243.5, 126)); pth = TEX + "badge.png"; W, H = 600, 400; im = Image.new("RGB", (W, H), (236, 234, 226)); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 92), fill=(8, 92, 96)); d.rounded_rectangle((36, 130, 190, 350), 16, fill=(196, 200, 196)); d.ellipse((82, 160, 144, 228), fill=(120, 124, 122)); d.pieslice((60, 236, 166, 420), 180, 360, fill=(120, 124, 122)); d.rectangle((36, 350, 190, 400), fill=(236, 234, 226))
    for i, w in enumerate((300, 240, 270, 150)): d.rounded_rectangle((226, 146 + i * 52, 226 + w, 166 + i * 52), 8, fill=(70, 74, 76) if i == 0 else (150, 154, 152))
    im.save(pth); k = NT("badge", {"Roughness": .22, "Coat Weight": .7}); t = k.n.new("ShaderNodeTexImage"); t.image = img(pth); k.l.new(t.outputs[0], k.b.inputs["Base Color"]); w, h = .056, .0373; V = [(-w / 2, -h / 2, .0020), (w / 2, -h / 2, .0020), (w / 2, h / 2, .0020), (-w / 2, h / 2, .0020)]; f = mesh("bface", V, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2, 3)], k.m, smooth=False); o = rbox("bbody", (w + .003, h + .003, .0034), (0, 0, 0), plain("bframe", (.62, .62, .60), .3), .0014, 3); c = rbox("bclip", (.012, .010, .004), (0, h / 2 + .004, .001), BRASS("bcl", .15), .001, 2); put([f, o, c], q + R[:, 2] * .0085, R)


def pens(p, g):
    q, R = surf(g, 18, (324, 119)); a = R @ np.array([.12, .985, .02]); 
    for k, (m, r) in enumerate(((plain("pen1", (.006, .05, .055), .2, coat=.8), .0038), (BRASS("penb", .16), .0036))):
        o = q + R @ np.array([-.012 + k * .013, -.004, .0052]); rod("pen", r, o - a * .03, o + a * .034, m, 20, .001); rod("clip", .0011, o + R @ np.array([0, 0, r + .0012]) + a * .030, o + R @ np.array([0, 0, r + .0012]) - a * .002, BRASS("clipm", .12), 8)


def grip(h, r=.0115, at=(.080, .028), ax=(0, .0, 1), L=.12, curl=(8, 95, 105, 72), thumb=((.55, .55, .55), (.80, .55, -.10), (.70, .35, -.60)), sp=(3, 0, -3, -7)):
    """fist round a handle: axis given in the frame (d, n, s) of the hand; fingers close until they touch it"""
    d, n, s = h.frame(); c = h.at(at[0], at[1], 0); a = unit(d * ax[0] + n * ax[1] + s * ax[2]); f = sd_capsule(c - a * L, c + a * L, r)
    for k, x in zip(FG, sp): h.close(k, f, (curl[0], curl[1]), (10, curl[2]), (5, curl[3]), spread=x)
    if thumb: h.thumb(*thumb)
    return c, a


def star(m, R=.022, r=.0085, n=8, h=.005, inner=None):
    """star with ridges (long and short rays)"""
    V = [(0, 0, h), (0, 0, -h * .5)]; F = []; N = n * 2
    for i in range(N): a = math.pi * 2 * i / N + math.pi / 2; q = (R if i % 4 == 0 else R * .66) if i % 2 == 0 else r; V.append((q * math.cos(a), q * math.sin(a), 0))
    for i in range(N): j = (i + 1) % N; F += [(0, 2 + i, 2 + j), (1, 2 + j, 2 + i)]
    return mesh("star", V, F, mat=m, smooth=False)


def dagger(c, a, face_, L=.185):
    """slim double edged blade, guard, wrapped handle, star as pommel; a = up, face_ = flat side"""
    x = unit(np.cross(a, face_)); y = np.cross(a, x); R = np.stack([x, -y, a], 1); st = mat("blade", (.74, .77, .84), .17, 1.); sv = SILVER("sv", .16); z_ = [0, .02, .06, .11, .150, L - .018, L - .004, L]; w = [.0112, .0116, .0110, .0098, .0078, .0036, .0010, .0]; V, F = [], []
    for h, q in zip(z_, w): t = .0030 * (.35 + .65 * q / .0116); V += [(-q, 0, h), (-q * .22, t, h), (0, t * .55, h), (q * .22, t, h), (q, 0, h), (q * .22, -t, h), (0, -t * .55, h), (-q * .22, -t, h)]
    for i in range(len(z_) - 1):
        for k in range(8): F.append((i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k))
    o = mesh("blade", V, F, mat=st, smooth=False); o.location = (0, 0, .062); bpy.context.view_layer.update(); lt = leather2("grip", (.012, .010, .030), .4); obs = [o]
    gu = tube("guard", [(-.036, 0, .066), (-.026, 0, .058), (0, 0, .056), (.026, 0, .058), (.036, 0, .066)], .0048, sv, 16, k=40, taper=np.interp(np.linspace(-1, 1, 40), [-1, -.7, 0, .7, 1], [.55, .75, 1.1, .75, .55])); obs += [gu, turn("col", [(0, .050), (.0098, .050), (.0112, .054), (.0104, .062), (0, .064)], sv, 40)]
    obs.append(turn("hand", [(.0088, -.050), (.0100, -.030), (.0112, 0), (.0104, .030), (.0092, .052)], lt, 32)); q = np.linspace(0, 1, 160); wr = np.interp(q, [0, .2, .5, .8, 1], [.0092, .0102, .0116, .0108, .0096]); obs.append(tube("wire", np.stack([wr * np.cos(q * 2 * np.pi * 11), wr * np.sin(q * 2 * np.pi * 11), -.048 + q * .098], 1), .0008, sv, 8)); obs.append(turn("pom", [(0, -.056), (.0098, -.054), (.0104, -.050), (.0088, -.046)], sv, 40))
    s1 = star(sv, .0215, .0078, 8, .0062); s1.location = (0, 0, -.074); s1.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.update(); obs.append(s1); put(obs, c, R); return c + a * (.062 + L)


def zodiac():
    f = {"head/head-oval": .5, "cheek/l-cheek-bones-incr": .7, "cheek/r-cheek-bones-incr": .7, "cheek/l-cheek-volume-decr": .7, "cheek/r-cheek-volume-decr": .7, "nose/nose-scale-vert-incr": .3, "nose/nose-hump-incr": .25, "nose/nose-point-width-decr": .3, "chin/chin-prominent-incr": .3, "chin/chin-width-decr": .2, "eyebrows/eyebrows-angle-up": .5, "eyebrows/eyebrows-trans-down": .4, "eyes/l-eye-height2-decr": .2, "eyes/r-eye-height2-decr": .2, "expression/units/caucasian/eyebrows-left-down": .3, "expression/units/caucasian/eyebrows-right-down": .3}
    p = P("zodiac", "male", .30, "caucasian", .5, .34, .56, f, 27, "young_caucasian_male", bright=.86, sat=.62, tint=(.98, .98, 1.02), age=.30, red=.10, shadow=.12, seed=6, eyeshade=.6, scalp=.5); b = p.b; z0 = p.z0; yaw = 24
    stand(b, 0, 4, (12, 6, 2), shrug=(2, 6)); hr, hl = p.hands()
    b.arm("r", wrist=(-.055, -.300, z0 - .250), pole=(-.60, -.02, z0 - .80), palm=(.90, .30, -.10), fingers=(.22, -.80, .42), curl=20); c, a = grip(hr, .0108, (.082, .029), (-.16, .02, 1)); b.arm("l", wrist=(.225, .020, z0 - .54), pole=(.40, .60, z0 - .30), palm=(-.95, .10, 0), fingers=(-.05, -.12, -.98), curl=22)
    g = suit(b); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=12, bend=4., shrink=-.045, tag="v2", extra=[cuff_col(p.rest, s) for s in "rl"])
    cp = cape(b); NU = cp.nu; cp.V = push_out(b, cp.V, .012); pin = np.zeros(len(cp.V)); pin[:cp.nu * 3] = 1; cp = p.clothes(cp, pin, K=6, step=5, settle=30, sub=0, bend=3., tension=20, shrink=0., mass=.45, thick=.013, gap=.004, tag="c2")
    hd = hood(b, front=.064, slack=.036); hd.V = push_out(b, hd.V, .012); k = np.arange(len(hd.V)) % hd.nu; row = np.arange(len(hd.V)) // hd.nu; pin = np.interp(row, [0, 4, 16, 40], [.75, .7, .35, .06]); pin[(k < 4) | (k > hd.nu - 5)] = 1; hd = p.clothes(hd, pin, K=6, step=5, settle=26, sub=0, bend=2., tension=14, shrink=0., mass=.4, thick=.003, gap=.004, quality=8, gravity=.8, tag="h4", hull=True)
    bl = wool("night", (.010, .010, .016), sheen=.4); sh = cotton("bshirt", (.010, .010, .016), rough=.5); ti = silk("ztie", (.020, .014, .060), (.050, .040, .130), d=.0115, w=.0022, rough=.42)
    p.slb = SB; dress(p, g, bl, sh, ti, PEAK, lapelmat=silk("lap", (.010, .010, .018), rough=.46), btn=plain("bb", (.01, .01, .02), .2, coat=1.)); [cuff(b, p.rest, s, sh) for s in "rl"]
    cl = felt("cloak", (.012, .010, .024), .8, .3); li = silk("lining", (.040, .016, .165), rough=.36); shell(cp, cl, .0026, li, name="cape"); shell(hd, cl, .0030, li, name="hoodo"); sv = SILVER("sv0", .20)
    glove(p, "r", leather2("glovem", (.010, .009, .013), .38, 700, coat=.2))
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.22, .32, .50), (e[0], e[1], z0 + .12), lash=(.2, .2, .22), glow=.06)
    V = view(yaw); tip = dagger(c, a, unit(V(-.42, 1, .18)))
    N = cp.normals(cp.X); q = []; vw = V(0, 1, .05)
    sp_ = mat("starm", (.86, .87, .92), .30, 1.)
    for k, R_, rw in ((10, .026, 12), (NU - 13, .044, 17)):
        i = NU * rw + k; m0 = N[i] * (1 if N[i] @ vw > 0 else -1); n = unit(m0 * .6 + vw * .8); pt = cp.X[i] + m0 * .004 + vw * .008; s1 = star(sp_, R_, R_ * .34, 8, .0052); y = unit(np.array([0, 0, 1.]) - n * n[2]); put(s1, pt, np.stack([np.cross(y, n), y, n], 1)); ge = turn("gem", [(0, .0098), (.0034, .0090), (.0054, .0064), (.0056, .003)], plain("gem", (.06, .03, .60), .04, coat=1., spec=.9), 32, 60); put(ge, pt, zto(n)); q.append(pt)
    for dz in (.030, .052): chain([q[0], (q[0] * .75 + q[1] * .25) + V(0, .006, -dz * .75), (q[0] + q[1]) / 2 + V(0, .012, -dz), (q[0] * .25 + q[1] * .75) + V(0, .006, -dz * .75), q[1]], sv, 62, r=.0018)
    if not DRY:
        hm = hairmat("zh", 1., .1, rnd=.2); brows(p.sf, hm, 520, 1.05, length=.0095, arch=-.10, tilt=.18); S = trace(b, "bob02", lambda q_: np.stack([0 * q_[:, 0], 0 * q_[:, 0], -np.ones(len(q_))], 1), 4000, length=.12); under(b, "bob02", (.004, .004, .005)); strands("hair", style(S, int(15000 * HAIR), 2, 14, (.7, 1.), .004, clumps=260, clump=.55), hm, .00015, .00006)
    stage(yaw, z0 - .045, .915, ZO, dx=.0, key=(.80, .87, 1.), K=1.25, R=1.1, F=.5, keyx=1.45, keyy=.95, keyh=.60, G=1.6, cardkey=(.80, .84, 1), front=1.); return p


def raised(b, h, side, x=.075, y=-.325, dz=-.125, tilt=.10, out=.50):
    """fore arm up, hand beside the shoulder, little finger towards the viewer, fingers up"""
    k = 1 if side == "l" else -1; z0 = b.j["neck_01"][2]; b.arm(side, wrist=(k * x, y, z0 + dz), pole=(k * out, -.12, z0 - .80), palm=(-k * .62, .52, .10), fingers=(-k * tilt * -1 if False else k * tilt * -1, -.20, .95), curl=20)


def two_fingers(h, spread=(4, -3), bend=((10, 16, 8), (12, 16, 8)), rest=((64, 82, 40), (70, 86, 40)), thumb=((.62, .46, .50), (.72, .66, -.10), (.55, .55, -.62))):
    """fore and middle finger straight, the others closed"""
    h.set("index", *bend[0], spread[0]); h.set("middle", *bend[1], spread[1]); h.set("ring", *rest[0], -5); h.set("pinky", *rest[1], -9); h.thumb(*thumb)


def between(h, k=.80):
    """place and axes between fore and middle finger near the tips: (point, up along the fingers, normal of the gap)"""
    a, b_ = h.joint("index", 4), h.joint("middle", 4); a3, b3 = h.joint("index", 3), h.joint("middle", 3); p = (a3 + (a - a3) * k + b3 + (b_ - b3) * k) / 2; up = unit((a - a3) + (b_ - b3)); n = unit(a - b_); n = unit(n - up * (n @ up)); return p, up, n


def magician():
    f = {"head/head-oval": .4, "cheek/l-cheek-bones-incr": .55, "cheek/r-cheek-bones-incr": .55, "cheek/l-cheek-volume-decr": .5, "cheek/r-cheek-volume-decr": .5, "nose/nose-hump-incr": .30, "nose/nose-scale-vert-incr": .25, "nose/nose-point-width-decr": .2, "chin/chin-prominent-incr": .25, "chin/chin-height-incr": .25, "eyebrows/eyebrows-angle-up": .35, "eyebrows/eyebrows-trans-down": .45, "expression/units/caucasian/eyebrows-left-down": .20, "expression/units/caucasian/eyebrows-right-down": .20, "expression/units/caucasian/mouth-corner-puller": .30, "head/head-age-incr": .1}
    p = P("magician", "male", .34, "caucasian", .5, .36, .62, f, 71, "middleage_caucasian_male", bright=.62, sat=1.05, tint=(1, .90, .78), age=.42, red=.25, shadow=.55, seed=12, eyeshade=.45, scalp=.6); b = p.b; z0 = p.z0; yaw = -25
    stand(b, 0, -5, (-13, 0, 3), shrug=(5, 2)); hr, hl = p.hands(); raised(b, hl, "l", .128, -.300, -.110, .02, .56); two_fingers(hl)
    b.arm("r", wrist=(-.095, -.275, z0 - .385), pole=(-.70, .05, z0 - .62), palm=(.35, .80, .30), fingers=(.86, -.45, .10), curl=22); c, a = grip(hr, .0060, (.086, .020), (.18, .10, 1), curl=(20, 95, 105, 75), thumb=((.60, .45, .60), (.85, .50, .05), (.85, .45, -.25)))
    g = suit(b); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=12, bend=4., shrink=-.045, tag="v3", extra=[cuff_col(p.rest, s) for s in "rl"])
    bk = wool("tail", (.0095, .0090, .0110), sheen=.45, melange=.10); sa = silk("satin", (.016, .013, .017), rough=.40, sheen=.15); sh = cotton("wshirt", (.72, .70, .66)); wc = silk("vest", (.200, .010, .022), (.42, .20, .10), dots=.0125, rough=.30); br = BRASS("gold", .14); p.slb = SB
    dress(p, g, bk, sh, None, SHAWL, lapelmat=sa, collar=False, btn=plain("mb", (.012, .010, .012), .15, coat=1.), square=silk("sq", (.35, .012, .022), rough=.42)); lay(layer(g, {14: [(168, 101), (170, 70), (184.5, 77.5), (190.5, 84.0), (199.5, 78.5), (212, 74), (212, 101)]}, (.0030, .0036), 2), wc, along_suit(b), .0016, name="vest"); [cuff(b, p.rest, s, sh, br) for s in "rl"]
    q, R = surf(g, 14, (206.5, 46.0)); u = R[:, 2]; bowtie(q + u * .0085 + np.array([0, 0, .004]), R, silk("wbow", (.74, .72, .67), rough=.45), .056, .034); [put(turn("stud", [(0, .0028), (.0026, .0024), (.0036, .0010), (.0038, 0)], br, 28, 60), (lambda s_: s_[0] + s_[1][:, 2] * .001)(surf(g, 14, w)), zto(surf(g, 14, w)[1][:, 2])) for w in ((201.5, 62), (198, 71))]
    gm = cotton("wglove", (.80, .78, .74), rough=.75, sheen=.35); [glove(p, s, gm, up=.050, th=.0012) for s in "rl"]
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.11, .055, .020), (e[0], e[1], z0 + .15), men=True)
    hat = headfit(b, .052, 7, .005); wear(hat, tophat(hat, silkplush(), ribbonmat("tb", (.120, .008, .016))), yaw=5, tilt=6, nod=1)
    P_, up, n = between(hl, .86); V = view(yaw); f_ = -n if (-n) @ V(0, 1, 0) > 0 else n; o = playcard(); y = unit(up + V(.10, 0, 0) * .8); y = unit(y - f_ * (y @ f_)); put(o, P_ + y * .0385, np.stack([np.cross(y, f_), y, f_], 1))
    L = .30; wm = plain("wand", (.010, .008, .010), .12, coat=1.); wt = plain("wtip", (.80, .77, .70), .22, coat=.6); s0 = c - a * .085; [rod("wd", .0058, s0 + a * u0 * L, s0 + a * u1 * L, m, 40, .0008) for u0, u1, m in ((0, .13, wt), (.13, .87, wm), (.87, 1, wt))]; [rod("wr", .0063, s0 + a * (u * L - .0014), s0 + a * (u * L + .0014), br, 40, .0004) for u in (.13, .87)]
    if not DRY:
        hm = hairmat("mh", .93, .6, rnd=.3, rough=.40); brows(p.sf, hm, 500, .88, length=.0090, arch=-.10, dz=-.06, tilt=.24); S = trace(b, "short04", lambda q: np.stack([q[:, 0] * 2, np.ones(len(q)), -.35 * np.ones(len(q))], 1), 5000, length=.05); S = style(S, int(24000 * HAIR), 1, 12, (.6, 1.), .004, clumps=500, clump=.45); q, zz = under_hat(S, hat); strands("hair", q, hm, .00014, .00006, sizes=zz); under(b, "short04", (.006, .005, .005)) if False else None
        goatee(p.sf, hm)
    stage(yaw, z0 - .012, .90, MF, side=1, dx=.012, key=(1, .84, .66)); p.side = 1; return p


def goatee(sf, m, n=3600, L=.0115, seed=8, wide=.95):
    """thin moustache with fine ends and a small pointed beard on the chin"""
    lz, nz, cz = sf.lz, sf.nz, sf.cz; ax = np.abs(sf.fx); q1 = smooth(1.05, .82, ax) * smooth(.04, .14, ax) * smooth(lz + .52 - .20 * ax, lz + .44 - .20 * ax, sf.fz) * smooth(lz + .20 - .16 * ax, lz + .28 - .16 * ax, sf.fz) * sf.front; strands("mo", sf.grow(q1, int(n * .62 * HAIR), lambda fx, fz, p_: np.stack([np.sign(fx) * (.80 + .5 * np.abs(fx)), 0 * fx, -.85 + .10 * np.abs(fx)], 1), lambda fx, fz: L * (.50 + .30 * np.abs(fx)), .38, .8, 7, seed, .14), m, .00013, .00005)
    q2 = .55 * smooth(.50, .28, ax) * smooth(lz - .30, lz - .46, sf.fz) * smooth(cz - .30, cz - .12, sf.fz) * sf.front + .8 * smooth(.16, .09, ax) * smooth(lz - .12, lz - .20, sf.fz) * smooth(lz - .55, lz - .40, sf.fz) * sf.front; strands("go", sf.grow(q2, int(n * HAIR), lambda fx, fz, p_: np.stack([-fx * .9, -.35 + 0 * fx, -1 + 0 * fx], 1), lambda fx, fz: L * (.55 + .75 * np.clip((lz - .35 - fz) / .8, 0, 1)), .50, .9, 7, seed + 1, .17), m, .00013, .00005)


def bomber():
    f = {"head/head-oval": .5, "cheek/l-cheek-bones-incr": .35, "cheek/r-cheek-bones-incr": .35, "chin/chin-width-decr": .35, "chin/chin-triangle": .25, "mouth/mouth-upperlip-volume-incr": .3, "mouth/mouth-lowerlip-volume-incr": .3, "nose/nose-scale-horiz-decr": .3, "eyes/l-eye-corner2-up": .4, "eyes/r-eye-corner2-up": .4, "eyebrows/eyebrows-angle-up": .4, "expression/units/asian/mouth-corner-puller": .20, "expression/units/asian/eyebrows-left-down": .15, "expression/units/asian/eyebrows-right-down": .15}
    p = P("bomber", "female", .10, "asian", .5, .38, .5, f, 83, "young_asian_female", bright=.80, sat=.95, tint=(1, .97, .93), age=.05, red=.30, seed=14, eyeshade=.35, lips=((.30, .020, .030), .65), makeup=.55, roots=((.006, .005, .006), .97), line=2.10); b = p.b; z0 = p.z0; yaw = 25
    stand(b, 0, 5, (13, 2, -4), shrug=(2, 3)); hr, hl = p.hands()
    b.arm("r", wrist=(-.055, -.235, z0 - .285), pole=(-.62, .02, z0 - .62), palm=(.06, .02, 1), fingers=(-.30, -.95, -.06), curl=12)
    for q, m, sp_ in zip(FG, (5, 4, 7, 12), (7, 1, -5, -12)): hr.set(q, m, 14, 10, sp_)
    hr.thumb((.55, .30, .78), (.72, .62, .30), (.80, .60, .05)); b.arm("l", wrist=(.250, -.110, z0 - .52), pole=(.62, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = suit(b, grow=.003); SB = g.sb; waist(g, b, .13); g = g.keep(~np.isin(g.piece, S_SHIRT)); g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=12, bend=14., tension=45, shrink=-.060, tag="lea", extra=None)
    le = leather2("jacket", (.0190, .0090, .0100), .43, 800, coat=.14, wear=.60); br = BRASS("gold", .16); p.slb = []
    dress(p, g, le, le, None, NOTCH, btn=None, pocket=False, off=(.0020, .0072), th=.0036); neckpiece(p, knit("roll", (.105, .008, .014)), low=.42)
    zipper(p, g, br)
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.030, .014, .007), (e[0], e[1], z0 + .14), lash=(.03, .02, .02))
    V = view(yaw); o, q = bomb(); d, n, s = hr.frame(); c = hr.at(.074, .0145, .002); f_ = unit(V(-.12, 1, 0)); up = unit(np.array([0, 0, 1.]) + n * .15); x = unit(np.cross(-f_, up)); y = np.cross(up, x); R = np.stack([x, y, up], 1); put(o, c, R); dial = c + R @ (q + [0, -.05, 0]); l = light("AREA", tuple(dial), tuple(dial + f_ * -1 + np.array([0, 0, .0])), .9, (1, .05, .03), .05); aim(l, tuple(dial), tuple(b.P["head"])); l.visible_camera = False; l.visible_glossy = False; p.glow = [(c + R @ q, (1, .10, .07), .075, .62)]
    if not DRY:
        hm = hairmat("bh", .94, .25, rough=.22, rnd=.25, coat=.4); brows(p.sf, hm, 380, .74, length=.0074, arch=-.06, dz=-.12); down = lambda q_: np.stack([0 * q_[:, 0], 0 * q_[:, 0], -np.ones(len(q_))], 1); S = trace(b, "bob01", down, 6000, length=.14); H = style(S, int(42000 * HAIR), 2, 18, (.75, 1.), .0050, clumps=420, clump=.30, frizz=.0004); fl = lambda X: ((X - b.P["head"]) @ b.R["head"] * [-1, 1, 1]) @ b.R["head"].T + b.P["head"]; H = hairfit(p, H, (.90, .97, .98)); q, zz = bangs(p, H); strands("hair", q, hm, .00015, .00006, sizes=zz)
    stage(yaw, z0 - .050, .86, MF, key=(1, .84, .68), R=1.35, top=.9); return p


def zipper(p, g, m, w=.0042):
    """teeth of a zip along the front edges"""
    for piece, pts in ((18, [(295.6, 90), (293.0, 110), (291.2, 130), (290.2, 150), (291.4, 166), (293.6, 178), (296.6, 196)]), (17, [(266.4, 92), (269.8, 110), (272.6, 128), (273.4, 142), (270.8, 156), (268.6, 170), (267.8, 186)])):
        Q = [surf(g, piece, q) for q in pts]; P_ = np.array([q + R[:, 2] * .0090 for q, R in Q]); N_ = [R[:, 2] for q, R in Q]; strap(P_, N_, .0085, .0012, plain("tape", (.010, .008, .009), .8), k=60); from scipy.interpolate import splprep, splev; t, _ = splprep(P_.T, s=0, k=3); u = np.linspace(.01, .99, 64); C = np.array(splev(u, t)).T; T_ = np.gradient(C, axis=0); 
        for i in range(0, 64): n = unit(np.array([np.interp(u[i], np.linspace(0, 1, len(N_)), np.array(N_)[:, k]) for k in range(3)])); a = unit(T_[i]); o = rbox("tooth", (w, .0022, .0018), (0, 0, .0018), m, .0005, 1); put(o, C[i], np.stack([np.cross(a, n), a, n], 1))


def mafia():
    f = {"head/head-square": .25, "chin/chin-width-incr": .3, "chin/chin-prominent-incr": .3, "chin/chin-cleft-incr": .4, "cheek/l-cheek-bones-incr": .3, "cheek/r-cheek-bones-incr": .3, "nose/nose-scale-vert-incr": .2, "nose/nose-width2-incr": .2, "neck/neck-scale-horiz-incr": .3}
    p = P("mafia", "male", .22, "caucasian", .66, .46, .60, f, 92, "young_caucasian_male", bright=.72, sat=1.0, tint=(1, .92, .82), age=.25, red=.30, shadow=.95, seed=16, eyeshade=.2, scalp=.5); b = p.b; z0 = p.z0; yaw = -25
    stand(b, -1, -5, (-14, 1, -3), shrug=(2, 5)); hr, hl = p.hands()
    b.arm("r", wrist=(-.128, -.232, z0 - .325), pole=(-.72, .02, z0 - .55), palm=(.18, .98, .03), fingers=(.30, -.02, .95), curl=20); hr.set("index", 26, 30, 16, 5); hr.set("middle", 30, 34, 18, 1); hr.set("ring", 34, 38, 20, -3); hr.set("pinky", 38, 40, 20, -8); hr.thumb((.60, .10, .75), (.88, .28, .30), (.92, .36, .05)); b.arm("l", wrist=(.250, -.100, z0 - .53), pole=(.62, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = suit(b); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=4., shrink=-.045, tag="v3", extra=[cuff_col(p.rest, s) for s in "rl"])
    bk = wool("black", (.0105, .0100, .0118), stripe=((.20, .19, .21), .0145, .0009, .35), sheen=.4, melange=.12); sh = cotton("sshirt", (.030, .028, .032), rough=.55); ti = silk("rtie", (.26, .007, .014), (.050, .005, .010), d=.0125, w=.0030, rough=.40); p.slb = SB
    dress(p, g, bk, sh, ti, NOTCH, btn=plain("mb", (.014, .012, .013), .18, coat=1.), square=silk("sq", (.28, .008, .016), rough=.42)); br = BRASS("gold", .14); [cuff(b, p.rest, s, sh, br) for s in "rl"]
    p.body(); shades(p, plain("fr", (.010, .009, .010), .16, coat=1.), NTshade()); hat = headfit(b, .053, 8, .005); wear(hat, fedora(hat, felt("bfelt", (.0135, .0125, .0145), .55), ribbonmat("bb", (.115, .007, .013)), height=.112, brim=.064, edge=ribbonmat("be", (.010, .009, .010)), bow=-1), yaw=6, tilt=8, nod=5)
    ring(hr, "pinky", stone=(.010, .010, .012))
    if not DRY:
        hm = hairmat("mh", .97, .3, rnd=.2); brows(p.sf, hm, 520, 1.05, length=.0095, arch=-.10, dz=-.04, tilt=.14); S = trace(b, "short01", lambda q: np.stack([q[:, 0] * 2, np.ones(len(q)), -.5 * np.ones(len(q))], 1), 5000, length=.03); S = style(S, int(22000 * HAIR), 1, 10, (.6, 1.), .004, clumps=500, clump=.35); q, zz = under_hat(S, hat); strands("hair", q, hm, .00014, .00006, sizes=zz); stubble(p.sf, hm)
    stage(yaw, z0 - .035, .875, MF, side=1, key=(1, .84, .66)); p.side = 1; return p


def NTshade():
    k = NT("shade", {"Roughness": .05, "Coat Weight": 1., "Coat Roughness": .03, "Specular IOR Level": .9}); k.set("Base Color", (.004, .003, .004)); return k.m


def beardmask(sf, up=.0, chin=1.):
    """full beard: cheeks from the ear down, jaw, chin, under the chin"""
    ax = np.abs(sf.fx); lz, nz, cz = sf.lz, sf.nz, sf.cz; back = (sf.P[..., 1] - sf.F.eye[1]) / sf.F.h; line = np.interp(ax, [0, .55, 1.0, 1.5, 2.0, 2.4], [lz - .34, lz - .22, lz + .05, lz + .55 + up, -.62 + up, -.10]); q = smooth(line + .06, line - .10, sf.fz) * smooth(cz - .95, cz - .60, sf.fz + .25 * np.clip(back - .8, 0, 3)); q *= smooth(3.0, 2.5, back + .0 * ax); lip = smooth(.62, .74, ax / 1.0) + smooth(lz - .26, lz - .36, sf.fz); return np.clip(q * np.clip(lip, 0, 1), 0, 1) * sf.m


def stubble(sf, m, n=6000, L=.0022, seed=4):
    q = beardmask(sf); ax = np.abs(sf.fx); mo = smooth(1.15, .9, ax) * smooth(sf.nz - .16, sf.nz - .30, sf.fz) * smooth(sf.lz + .16, sf.lz + .26, sf.fz) * sf.front; return strands("stub", sf.grow(np.maximum(q, mo), int(n * HAIR), lambda fx, fz, p_: np.stack([.25 * np.sign(fx), -.15 + 0 * fx, -1 + 0 * fx], 1), L, .9, .3, 3, seed, .25), m, .00010, .00007)


def beard(sf, m, n=16000, L=.020, seed=4, up=.0, r0=.00015, chin=1.35, curl_=.0):
    """full beard and moustache as strands"""
    q = beardmask(sf, up); lz, cz = sf.lz, sf.cz
    def ln(fx, fz): a = np.abs(fx); return L * (.42 + .58 * smooth(1.9, .9, a)) * (1 + (chin - 1) * smooth(lz - .3, cz, fz) * smooth(1.0, .3, a))
    S = sf.grow(q, int(n * HAIR), lambda fx, fz, p_: np.stack([.30 * np.sign(fx) * np.clip(np.abs(fx) - .2, 0, 1), -.45 + 0 * fx, -1 + 0 * fx], 1), ln, .62, .95, 9, seed, .20); rs = np.random.RandomState(seed); S = S + nd.gaussian_filter1d(rs.normal(0, 1, S.shape), 1.5, axis=1) * .0011 * np.linspace(0, 1, 9)[None, :, None]; strands("beard", S, m, r0, r0 * .45); return moustache(sf, m, int(n * .30), L * .78, 1.32, .30, seed + 1, r0)


def bangs(p, H, level=.80, side=1.60, seed=1):
    """cuts a fringe: strands in front of the face end above the brows, beside the face they go on"""
    b = p.b; R, h0, P0 = b.R["head"], b.j["head"], b.P["head"]; X = (H - P0) @ R + h0; F = p.F; rs = np.random.RandomState(seed); fx, fz, fr = np.abs(X[..., 0]) / F.h, (X[..., 2] - F.eye[2]) / F.h, X[..., 1] < F.eye[1] + .03; lim = level + rs.normal(0, .05, (len(H), 1)) + .10 * (fx / side) ** 2; z_ = (fx < side * np.interp(fz, [-3, -1.5, .6, 1], [.86, .92, 1, 1])) & (fz < lim) & (fz > -3.3) & fr; P_, Z = [], []
    for s, k in zip(H, z_):
        e = int(np.argmax(k)) if k.any() else len(k)
        if e > 3: P_.append(s[:e]); Z.append(e)
    return np.concatenate(P_), Z


TWEED = dict(weave="herring", p=.0036, amp=.26, bump=.6, melange=.30)


def bobhair(p, piece, m, n=15000, seed=2, mirror=False, trim=None, wave=(0, .05), depth=.004, under_=(.01, .006, .004), hat=None, clump=.5, length=(.75, 1.), r0=.00015, S=None, frizz=.0006, plane=None, free=0.):
    """long hair pieces: falling strands, may be mirrored, trimmed at a height, cut under a hat or a scarf"""
    b = p.b; down = lambda q_: np.stack([0 * q_[:, 0], 0 * q_[:, 0], -np.ones(len(q_))], 1); S = trace(b, piece, down, 5000, length=.16, seed=seed); H = style(S, int(n * HAIR), seed, 16, length, depth, clumps=300, clump=clump, wave=wave, frizz=frizz); R, h0, P0 = b.R["head"], b.j["head"], b.P["head"]
    if mirror: H = ((H - P0) @ R * [-1, 1, 1]) @ R.T + P0
    if free: X = (H - P0) @ R + h0; F = p.F; fx, fz, fr = np.abs(X[..., 0]) / F.h, (X[..., 2] - F.eye[2]) / F.h, X[..., 1] < F.eye[1] + .035; H = H[~((fx < free * np.interp(fz, [-3, -1.6, .2, 1.1, 1.5], [.80, .92, 1., .92, .55])) & (fz < 1.5) & (fz > -3.2) & fr).any(1)]
    if hat: q, zz = under_hat(H, hat)
    elif plane: q, zz = headband_clip(H, *plane)
    else: q, zz = H.reshape(-1, 3), [H.shape[1]] * len(H)
    if trim is not None:
        idx = np.concatenate([[0], np.cumsum(zz)]); P_, Z = [], []
        for i in range(len(zz)):
            s = q[idx[i]:idx[i + 1]]; k = s[:, 2] > trim + .004 * math.sin(i * 1.7)
            if k.sum() > 3: e = int(np.argmin(k)) if not k.all() else len(k); e = e if e > 3 else 0; (P_.append(s[:e]), Z.append(e)) if e else None
        q, zz = np.concatenate(P_), Z
    return strands("hair", q, m, r0, r0 * .4, sizes=zz)


def detective():
    f = {"head/head-oval": .45, "cheek/l-cheek-bones-incr": .45, "cheek/r-cheek-bones-incr": .45, "chin/chin-width-decr": .15, "nose/nose-scale-horiz-decr": .2, "nose/nose-hump-incr": .1, "eyebrows/eyebrows-angle-up": .35, "eyes/l-eye-scale-incr": .15, "eyes/r-eye-scale-incr": .15, "expression/units/caucasian/mouth-corner-puller": .26, "expression/units/caucasian/eyebrows-left-up": .22, "mouth/mouth-lowerlip-volume-incr": .25}
    p = P("detective", "female", .36, "caucasian", .5, .42, .54, f, 47, "young_caucasian_female", bright=.80, sat=1.0, tint=(1, .95, .90), age=.28, red=.35, seed=18, eyeshade=.28, lips=((.27, .040, .035), .50), freckles=.35, makeup=.25, roots=((.10, .030, .010), .85), line=2.25); b = p.b; z0 = p.z0; yaw = 25
    stand(b, 0, 5, (15, 0, -4), shrug=(2, 5)); hr, hl = p.hands()
    b.arm("r", wrist=(-.022, -.290, z0 - .150), pole=(-.56, -.08, z0 - .80), palm=(.80, .45, -.10), fingers=(.10, -.62, .72), curl=20); c, a = grip(hr, .0098, (.083, .027), (-.12, .05, 1)); b.arm("l", wrist=(.250, -.110, z0 - .53), pole=(.62, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = suit(b, grow=.006); SB = g.sb; waist(g, b, .15); g = g.keep(~np.isin(g.piece, S_SHIRT)); g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=7., tension=30, shrink=-.055, tag="tr"); smooth_mesh(g, 7, .5)
    ga = wool("gabardine", (.330, .215, .110), weave="twill", p=.0022, amp=.06, bump=.3, sheen=.18, rough=.74, melange=.05, spec=.25); li = wool("checked", (.150, .095, .050), check=((.02, .16, .15), .034, .0040), sheen=.2); hb = plain("horn", (.045, .020, .010), .22, coat=.8); p.slb = []; br = BRASS("gold", .16)
    p.lay = []; al = along_suit(b); dress(p, g, ga, ga, None, None, collar=False, btn=None, pocket=False); lay(layer(g, {17: [(210, 68), (230, 54), (246, 48), (262, 48), (264, 84), (267, 116), (252, 127), (236, 129), (224, 121), (229, 100)]}, (.0016, .0032), 2, flat=8), ga, al, .0024, name="flap")
    BIG = {17: [(290, 36), (243.5, 36), (243.0, 72), (240.5, 80), (237.0, 86), (241.0, 106), (250.5, 134), (260.5, 157), (265.0, 168), (290, 168)], 18: [(278, 36), (313.5, 36), (314.2, 72), (317.0, 80), (321.0, 86), (317.5, 106), (309, 135), (301, 159), (296.4, 171), (278, 171)]}; lay(layer(g, BIG, (.0068, .0098), 2, flat=60), ga, al, .0030, name="lapel")
    for piece, u in ((18, (303, 157)), (18, (303.5, 182)), (18, (305, 207)), (17, (257.5, 157)), (17, (256.5, 182)), (17, (255.5, 207))): button(g, piece, u, hb, .0118, .0030, sink=-.003 if piece == 17 else 0)
    for s in (-1, 1):
        P_, N_ = ridge(g, np.linspace(.094, .168, 11) * s, (17, 18, 1), .0068, soft=2.); strap(P_, N_, .040, .0032, ga, k=50); q, n = P_[1], N_[1]; put(turn("eb", [(0, .0035), (.0060, .0035), (.0078, .0045), (.0090, .0030), (.0092, 0)], hb, 32, 60), q + n * .0030, zto(n))
    neckpiece(p, knit("roll", (.006, .070, .070)), low=.40); upcollar(p, g, ga, li, h=.088, r0=.090, flare=.040, gap=40)
    w = b.P["spine_02"] * .5 + b.P["spine_03"] * .5; o, at = bandring(g, np.array([0, .0, z0 - .405]), (0, 0, 1), .046, .0040, ga, (1, 17, 18), name="belt"); q, R = at(view(yaw)(-.10, 1, 0)); bu = tube("buckle", [(x, y, .003) for x, y in rrect2(.050, .062, .012, 6)], .0040, leather2("bk", (.060, .024, .010), .3), 12, closed=True, up=(0, 0, 1)); put(bu, q, np.stack([-R[:, 0], R[:, 1], R[:, 2]], 1)); put(rod("prong", .0020, (0, 0, .005), (.030, 0, .006), br, 12, .0005), q, R)
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.060, .115, .060), (e[0], e[1], z0 + .15), lash=(.06, .03, .02))
    hat = headfit(b, .060, 14, .010); wear(hat, beret(hat, felt("bfelt", (.0060, .060, .062), .6), side=-1, bandm=leather2("bband", (.015, .010, .008))), yaw=0, tilt=-5, nod=-2)
    V = view(yaw); o = magnifier(); fz = unit(V(.10, 1, .06)); y = unit(a - fz * (a @ fz)); put(o, c + y * (.043 + .118 * .60), np.stack([np.cross(y, fz), y, fz], 1))
    if not DRY: brows(p.sf, hairmat("db", .66, .8, rnd=.3), 400, .80, length=.0080, arch=-.05, dz=-.12); bobhair(p, "bob02", hairmat("copper", .42, 1.0, rough=.28, rnd=.35), 34000, trim=z0 + .012, wave=(.0050, .055), hat=hat, free=1.95)
    stage(yaw, z0 - .042, .875, CT, key=(1, .84, .66)); return p


def cam_loc(): return np.array(sc().camera.location)


def pro():
    f = {"head/head-rectangular": .3, "cheek/l-cheek-bones-incr": .4, "cheek/r-cheek-bones-incr": .4, "cheek/l-cheek-volume-decr": .3, "cheek/r-cheek-volume-decr": .3, "nose/nose-scale-vert-incr": .3, "nose/nose-hump-incr": .4, "nose/nose-scale-horiz-incr": .15, "eyes/l-eye-bag-incr": .4, "eyes/r-eye-bag-incr": .4, "eyebrows/eyebrows-trans-down": .45, "eyebrows/eyebrows-angle-up": .60, "head/head-age-incr": .4, "expression/units/caucasian/eyebrows-left-down": .25, "expression/units/caucasian/eyebrows-right-down": .25, "expression/units/caucasian/eye-left-slit": .12, "expression/units/caucasian/eye-right-slit": .12}
    p = P("pro", "male", .62, "caucasian", .62, .50, .58, f, 118, "middleage_caucasian_male", bright=.70, sat=1.05, tint=(1, .91, .82), age=.85, red=.60, seed=20, eyeshade=.2, spots=.5, roots=((.085, .050, .025), .7), line=2.35); b = p.b; z0 = p.z0; yaw = -24
    stand(b, 0, -5, (-14, 2, 2), shrug=(2, 4)); hr, hl = p.hands()
    b.arm("r", wrist=(-.150, -.280, z0 - .330), pole=(-.62, .02, z0 - .70), palm=(.92, .30, -.12), fingers=(.14, -.86, .36), curl=20); c, a = grip(hr, .0175, (.086, .034), (-.38, -.02, .92), L=.16, curl=(5, 85, 95, 65)); b.arm("l", wrist=(.215, -.115, z0 - .53), pole=(.62, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = suit(b, grow=.003); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=7., tension=30, shrink=-.05, tag="tw", extra=[cuff_col(p.rest, s) for s in "rl"])
    tw = wool("tweed", (.088, .066, .036), check=((.21, .080, .030), .042, .0010), sheen=.45, rough=.92, **TWEED); sh = cotton("cshirt", (.55, .50, .40), stripe=((.10, .16, .13), .012, .0022)); ti = knit("ktie", (.010, .055, .045), p=.0034); lt = leather2("patch", (.085, .036, .015), .42, 300); p.slb = SB
    dress(p, g, tw, sh, ti, NOTCH, btn=leather2("lbtn", (.10, .045, .02), .35)); [cuff(b, p.rest, s, sh) for s in "rl"]; lay(layer(g, {17: [(217, 66), (232, 56), (243, 52), (244.6, 75), (244, 96), (236, 104), (228, 102), (226.5, 88)]}, (.0014, .0022), 2, flat=6), lt, along_suit(b), .0018, name="gunpatch")
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.11, .19, .24), (e[0], e[1], z0 + .15), men=True)
    hat = headfit(b, .062, 7, .006); wear(hat, flatcap(hat, tweedmat("tweedc")), yaw=5, tilt=4, nod=2)
    V = view(yaw); ax = unit(a * 1. + np.array([0, .16, .1])); x = unit(V(-1, .25, 0) - ax * (V(-1, .25, 0) @ ax)); R = np.stack([x, np.cross(ax, x), ax], 1); o = rifle(); put(o, c - R @ np.array([-.004, 0, -.012]) + R @ np.array([-.0, 0, 0]), R); G_ = lambda q: c + R @ np.array(q); strap([G_((-.110, 0, -.27)), G_((-.13, -.02, -.15)), G_((-.095, -.035, .02)), G_((-.055, -.03, .20)), G_((-.022, 0, .33))], [x * -1 + 0 * x] * 5, .022, .0022, leather2("sling", (.075, .032, .013), .4), stitch=plain("sti", (.45, .32, .18), .8)) if True else None
    if not DRY:
        gm = hairmat("ginger", .30, .62, rnd=.85, rough=.38); brows(p.sf, hairmat("gb", .42, .6, rnd=.5), 580, 1.15, length=.0105, messy=.20, arch=-.13, dz=-.05, tilt=.20); S = trace(b, "short02", lambda q: np.stack([q[:, 0] * 2, np.ones(len(q)), -.6 * np.ones(len(q))], 1), 5000, length=.035); S = style(S, int(22000 * HAIR), 1, 10, (.6, 1.), .005, clumps=500, clump=.4); q, zz = under_hat(S, hat, -.008); strands("hair", q, gm, .00014, .00006, sizes=zz); beard(p.sf, gm, 20000, .021, up=.05)
    stage(yaw, z0 - .018, .90, CT, side=1, key=(1, .84, .66), dx=-.012); p.side = 1; return p


def gunner():
    f = {"head/head-square": .2, "forehead/forehead-scale-vert-incr": .3,  "nose/nose-scale-vert-incr": .35, "nose/nose-hump-incr": .5, "nose/nose-volume-incr": .25, "nose/nose-scale-horiz-incr": .2, "cheek/l-cheek-bones-incr": .3, "cheek/r-cheek-bones-incr": .3, "chin/chin-width-incr": .25, "eyebrows/eyebrows-trans-down": .50, "eyebrows/eyebrows-angle-up": .70, "expression/units/caucasian/eyebrows-left-down": .35, "expression/units/caucasian/eyebrows-right-down": .35, "eyes/l-eye-bag-incr": .35, "eyes/r-eye-bag-incr": .35, "expression/units/caucasian/mouth-corner-puller": .15}
    p = P("gunner", "male", .55, "caucasian", .72, .56, .56, f, 131, "middleage_caucasian_male", bright=.50, sat=1.02, tint=(1, .87, .72), age=.55, red=.35, seed=22, eyeshade=.30, roots=((.040, .030, .022), .85), line=2.45); b = p.b; z0 = p.z0; yaw = 24
    stand(b, 1, 5, (14, 1, 2), shrug=(2, 3)); hr, hl = p.hands()
    b.arm("r", wrist=(-.075, -.255, z0 - .285), pole=(-.62, .0, z0 - .72), palm=(.16, -.72, .67), fingers=(-.12, -.72, -.68), curl=12)
    for q, m, sp_ in zip(FG, (10, 12, 14, 18), (7, 1, -5, -12)): hr.set(q, m, 18, 12, sp_)
    hr.thumb((.55, .25, .80), (.75, .45, .50), (.85, .45, .25)); b.arm("l", wrist=(.205, -.120, z0 - .53), pole=(.55, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = garment("male_casualsuit03", b, (2, 6)); x, y, h = g.V.T; fx = np.unique([i for f_, q in zip(g.F, g.piece) if q in (1, 5) for i in f_]); pin = np.zeros(len(g.V)); pin[fx] = 1; pin = np.maximum(pin, (np.abs(x) < .022) * (y < 0) * 1.); g = p.clothes(g, pin, K=8, step=4, settle=16, sub=2, bend=.8, tension=16, shrink=-.06, mass=.25, tag="shirt")
    sh = cotton("wshirt", (.62, .57, .47), stripe=((.16, .10, .08), .013, .0012)); fab = fabric(g, along_suit(b)); build(g, lambda q: sh, fab, sub=1, name="shirt", solid=.0012)
    vm = leather2("vestm", (.060, .024, .011), .46, 620, wear=.7, bump=.35); vs = waistcoat(g, vm, silk("vin", (.02, .02, .02)), z0, th=.0034); br = BRASS("gold", .15); lt = leather2("holster", (.020, .010, .007), .36, 700, coat=.2); st = plain("sti", (.50, .36, .20), .8)
    for dz in (.315, .372, .429, .486): q, n = at_rest(vs, (.004, -.15, z0 - dz), front=True); put(turn("vb", [(0, .0052), (.0050, .0048), (.0072, .0034), (.0078, 0)], br, 32, 60), q + n * .0030, zto(n))
    q1, n1 = at_rest(vs, (.004, -.15, z0 - .400), front=True); q2, n2 = at_rest(vs, (.105, -.12, z0 - .405), front=True); dn = np.array([0, 0, -1.]); C = clear_path([q1 + n1 * .006, (q1 * .7 + q2 * .3) + n1 * .008 + dn * .018, (q1 + q2) / 2 + n1 * .008 + dn * .026, (q1 * .3 + q2 * .7) + n2 * .008 + dn * .018, q2 + n2 * .006], [vs], .0050, 14, 60); chain(C[::4], br, 36)
    for s in (-1, 1): P_, N_ = on_cloth(vs, [(s * .118, z0 - .035), (s * .126, z0 - .075), (s * .131, z0 - .12), (s * .137, z0 - .165), (s * .150, z0 - .205)], .0040); strap(P_, N_, .026, .0032, lt, stitch=st)
    q, n = on_cloth(vs, [(-.129, z0 - .108)], .0078); R = axes(n[0]); put(tube("bk", [(x_, y_, 0) for x_, y_ in rrect2(.034, .026, .005, 5)], .0022, br, 10, closed=True, up=(0, 0, 1)), q[0], R)
    for s, pc in (("r", (8, 0)), ("l", (9, 7))): u, l = b.P["upperarm_" + s], b.P["lowerarm_" + s]; o, at = bandring(g, u + (l - u) * .56, l - u, .020, .0026, leather2("garter", (.012, .010, .010), .4), pc, reach=.13, name="garter")
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.075, .036, .014), (e[0], e[1], z0 + .15), men=True)
    d, n, s = hr.frame(); V = view(yaw); c = hr.at(.092, .0245, .004); mz = unit(s * .92 - d * .30); mz = unit(mz - n * (mz @ n)); R = np.stack([mz, n, np.cross(mz, n)], 1); o = revolver(); put(o, c, R)
    if not DRY:
        hm = hairmat("gh", .50, .22, rnd=.9, rough=.36); brows(p.sf, hairmat("gbr", .82, .30, rnd=.5), 540, 1.05, length=.0092, arch=-.13, dz=-.05, tilt=.22); S = trace(b, "short04", lambda q: np.stack([q[:, 0] * 2, np.ones(len(q)), -.35 * np.ones(len(q))], 1), 7000, length=.060); strands("hair", style(S, int(40000 * HAIR), 1, 14, (.55, 1.), .009, clumps=420, clump=.40, wave=(.0012, .05), frizz=.0009), hm, .00014, .00006); beard(p.sf, hairmat("gbd", .36, .22, rnd=.9, rough=.38), 21000, .0120, up=.02, chin=1.25)
    stage(yaw, z0 - .055, .915, CT, key=(1, .84, .66), dx=-.012); return p


def guard():
    f = {"head/head-square": .45, "chin/chin-width-incr": .5, "chin/chin-prominent-incr": .3, "neck/neck-scale-horiz-incr": .8, "neck/neck-scale-depth-incr": .5, "cheek/l-cheek-bones-incr": .4, "cheek/r-cheek-bones-incr": .4, "eyebrows/eyebrows-trans-down": .55, "eyebrows/eyebrows-angle-up": .75, "expression/units/african/eyebrows-left-down": .45, "expression/units/african/eyebrows-right-down": .45, "expression/units/african/eye-left-slit": .10, "expression/units/african/eye-right-slit": .10, "torso/torso-vshape-incr": .4, "torso/measure-shoulder-dist-incr": .30}
    p = P("guard", "male", .22, "african", .92, .58, .68, f, 144, "middleage_african_male", bright=1.12, sat=.95, tint=(1, .97, .93), age=.12, red=.10, seed=24, eyeshade=.12, scalp=.12, shadow=.25); b = p.b; z0 = p.z0; yaw = -22
    stand(b, -1, -4, (-13, -2, -2), shrug=(4, 4)); hr, hl = p.hands(); V = view(yaw); fz = unit(V(.10, 1, .10)); yv = unit(np.array([0, 0, 1.]) - fz * fz[2] + V(.05, 0, 0)); R = np.stack([np.cross(yv, fz), yv, fz], 1); W_, H_ = .325, .39; c = np.array([-.020, -.350, z0 - .305])
    b.arm("l", wrist=(.045, -.225, z0 - .325), pole=(.66, .08, z0 - .60), palm=(-.1, -.9, 0), fingers=(-.95, .05, .1), curl=[70, 72, 74, 76]); g0 = c + R @ np.array([-W_ * .47, H_ * .20, -.012]); b.arm("r", wrist=tuple(g0 + R @ np.array([-.078, -.040, -.014])), pole=(-.62, .02, z0 - .72), palm=tuple(R @ np.array([.35, .05, -.93])), fingers=tuple(R @ np.array([.88, .40, .20])), curl=20)
    hr.set("index", 30, 42, 26, 5); hr.set("middle", 30, 44, 26, 1); hr.set("ring", 30, 44, 26, -3); hr.set("pinky", 30, 42, 26, -8); hr.thumb((.55, -.45, .70), (.85, -.40, .35), (.95, -.10, .15))
    g = suit(b, grow=.002); SB = g.sb; g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=5., shrink=-.045, tag="gd", extra=[cuff_col(p.rest, s) for s in "rl"])
    bk = wool("black", (.0115, .0115, .0130), sheen=.4, melange=.12); sh = cotton("wshirt", (.72, .71, .68)); ti = silk("btie", (.0045, .036, .038), (.010, .085, .085), d=.013, w=.0026, rough=.38); br = BRASS("gold", .14); p.slb = SB
    dress(p, g, bk, sh, ti, NOTCH, btn=plain("mb", (.014, .012, .013), .18, coat=1.), pocket=True); [cuff(b, p.rest, s, sh, br) for s in "rl"]
    o, zf = shield(W_, H_); put(o, c, R); p.body(); e = cam(yaw, 0, 1).location; p.eyes((.045, .020, .009), (e[0], e[1], z0 + .16), men=True); earpiece(p, "r" if yaw < 0 else "l")
    if not DRY: hm = hairmat("gb", 1., .2, rnd=.2, rough=.5); brows(p.sf, hm, 460, 1.0, length=.0072, arch=-.10, dz=-.05, tilt=.12); stubble(p.sf, hm, 9000, .0030)
    stage(yaw, z0 - .068, .985, CT, side=1, key=(1, .84, .66), dx=-.020); p.side = 1; return p


def earpiece(p, side):
    b = p.b; F = p.F; s = 1 if side == "l" else -1; V = b.vz[b.B[4]["body"]]; e = V[(V[:, 0] * s > .066) & (np.abs(V[:, 2] - F.eye[2] + .012) < .035) & (V[:, 1] > F.eye[1] + .03) & (V[:, 1] < F.eye[1] + .12)]; c = np.array([s * (np.abs(e[:, 0]).max() - .012), np.percentile(e[:, 1], 30), F.eye[2] - .018]); m = plain("ep", (.55, .56, .55), .35, coat=.4); t = np.linspace(0, 1, 170); base_ = np.array([np.interp(t, [0, .12, .3, .6, 1], a) for a in ((c[0], c[0] + s * .012, c[0] + s * .004, c[0] - s * .010, c[0] - s * .012), (c[1], c[1] + .012, c[1] + .030, c[1] + .034, c[1] + .040), (c[2], c[2] - .012, c[2] - .036, c[2] - .075, c[2] - .110))]).T; w = 2 * np.pi * 17 * t; k = smooth(.12, .25, t) * .0030; pts = base_ + np.stack([np.cos(w) * k, np.sin(w) * k, 0 * w], 1); H = b.R["head"]; o = [tube("coil", pts, .0008, m, 8), shift(turn("bud", [(0, .0055), (.0045, .0045), (.0062, .0010), (.0055, -.0045), (0, -.0060)], m, 32, 70), c, zto((s, 0, 0)))]; put(o, b.P["head"] - H @ b.j["head"], H); return o


def ocean():
    f = {"head/head-oval": .55, "cheek/l-cheek-bones-incr": .65, "cheek/r-cheek-bones-incr": .65, "cheek/l-cheek-volume-decr": .25, "cheek/r-cheek-volume-decr": .25, "chin/chin-width-decr": .2, "nose/nose-point-up": .15, "nose/nose-scale-horiz-decr": .3, "eyebrows/eyebrows-angle-up": .35, "expression/units/caucasian/mouth-corner-puller": .32, "mouth/mouth-lowerlip-volume-incr": .2, "neck/neck-double-decr": .3}
    p = P("ocean", "female", .48, "caucasian", .48, .38, .56, f, 157, "middleage_caucasian_female", bright=.84, sat=.92, tint=(1, .96, .92), age=.38, red=.30, seed=26, eyeshade=.35, lips=((.33, .030, .040), .62), makeup=.45, roots=((.30, .28, .26), .85), line=2.40); b = p.b; z0 = p.z0; yaw = 25
    stand(b, -1, 5, (14, -1, -4), shrug=(2, 5)); hr, hl = p.hands(); raised(b, hr, "r", .118, -.305, -.125, .05, .54); two_fingers(hr, bend=((12, 20, 10), (14, 20, 10))); b.arm("l", wrist=(.245, -.110, z0 - .53), pole=(.62, .30, z0 - .35), palm=(-.80, .30, 0), fingers=(-.2, -.35, -.9), curl=22)
    g = suit(b); SB = g.sb; waist(g, b, .16); g = p.clothes(g, pin_suit(b, g), K=8, step=4, settle=14, bend=5., shrink=-.045, tag="oc", extra=[cuff_col(p.rest, s) for s in "rl"])
    iv = wool("ivory", (.720, .650, .535), weave="twill", p=.0022, amp=.05, bump=.3, sheen=.3, melange=.05, rough=.78); sa = silk("isatin", (.76, .69, .57), rough=.27, sheen=.1); bl = silk("bblouse", (.010, .010, .012), rough=.38); go = BRASS("gold", .13); p.slb = SB
    dress(p, g, iv, bl, None, SHAWL, lapelmat=sa, collar=False, btn=plain("mb", (.60, .52, .40), .18, coat=1.), square=silk("sq", (.006, .13, .13), rough=.36)); [cuff(b, p.rest, s, bl, go) for s in "rl"]
    q, R = surf(g, 14, (206.8, 45.5)); bowtie(q + R[:, 2] * .0085 + np.array([0, 0, .004]), R, cloth_velvet("vbow", (.012, .010, .013)), .046, .028)
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.10, .20, .26), (e[0], e[1], z0 + .15), lash=(.05, .04, .04)); pe = NT("pearl", {"Roughness": .18, "Coat Weight": .8, "Specular IOR Level": .7}); pe.set("Base Color", (.74, .69, .62)); [earring(p, s, pe.m, "pearl", .0068) for s in "rl"]
    ring(hr, "ring", stone=(.004, .16, .17)); P_, up, n = between(hr, .80); V = view(yaw); f_ = n if n @ V(0, 1, 0) > 0 else -n; o = chip(r=.0275); y = unit(up - f_ * (up @ f_)); xx = V(1, 0, -.16); xx = unit(xx - f_ * (xx @ f_)); put(o, P_ + y * .0170, np.stack([xx, np.cross(f_, xx), f_], 1))
    if not DRY: brows(p.sf, hairmat("ob", .52, .0, rnd=.3), 380, .72, length=.0076, arch=-.05, dz=-.13); bobhair(p, "bob02", hairmat("silver", .040, .1, rough=.22, rnd=.6), 36000, trim=z0 + .010, wave=(.0030, .075), mirror=True, free=1.80)
    stage(yaw, z0 - .038, .875, CT, key=(1, .84, .66), K=.92); return p


def cloth_velvet(name, c): return NTv(name, c)
def NTv(name, c): k = NT(name, {"Roughness": .7, "Sheen Weight": 1., "Sheen Roughness": .3, "Specular IOR Level": .2}); k.set("Base Color", c); k.set("Normal", k.bump(k.noise(900, 2, k.obj()), .0004, .4)); return k.m


def citizen():
    f = {"head/head-oval": .5, "cheek/l-cheek-bones-incr": .35, "cheek/r-cheek-bones-incr": .35, "chin/chin-width-decr": .25, "eyes/l-eye-scale-incr": .30, "eyes/r-eye-scale-incr": .30, "nose/nose-scale-horiz-decr": .2, "expression/units/caucasian/mouth-corner-puller": .55, "expression/units/caucasian/eyebrows-left-up": .15, "expression/units/caucasian/eyebrows-right-up": .15, "mouth/mouth-lowerlip-volume-incr": .3, "mouth/mouth-upperlip-volume-incr": .2}
    p = P("citizen", "female", .06, "caucasian", .5, .44, .48, f, 163, "young_caucasian_female", bright=.70, sat=1.0, tint=(1, .90, .78), age=.02, red=.45, seed=28, eyeshade=.18, lips=((.32, .070, .060), .40), roots=((.020, .011, .007), .95), line=1.98); b = p.b; z0 = p.z0; yaw = -24
    stand(b, 0, -4, (-12, 0, 4), shrug=(6, 2)); hr, hl = p.hands()
    b.arm("l", wrist=(.105, -.300, z0 + .060), pole=(.58, -.05, z0 - .60), palm=(-.10, .22, -1), fingers=(-.12, -.98, .02), curl=20); h0 = hl.at(.088, .016, 0); d, n, s = hl.frame(); F0 = sd_capsule(h0 - s * .06, h0 + s * .06, .0040); [hl.close(q, F0, (20, 70), (30, 105), (20, 75), spread=sp_) for q, sp_ in zip(FG, (2, 0, -2, -5))]; hl.thumb((.62, .42, .55), (.70, .70, -.05), (.45, .70, -.55))
    b.arm("r", wrist=(-.075, -.205, z0 - .290), pole=(-.62, .05, z0 - .62), palm=(.25, .95, .0), fingers=(.70, -.05, .70), curl=20); hr.set("index", 24, 30, 16, 4); hr.set("middle", 28, 34, 18, 1); hr.set("ring", 32, 38, 20, -3); hr.set("pinky", 36, 40, 20, -8); hr.thumb((.55, .20, .78), (.82, .40, .35), (.90, .38, .15))
    g = garment("male_casualsuit03", b, (2, 6)); x, y, h = g.V.T; fx = np.unique([i for f_, q in zip(g.F, g.piece) if q in (1, 5) for i in f_]); pin = np.zeros(len(g.V)); pin[fx] = 1; pin = np.maximum(pin, smooth(.052, .030, np.abs(x)) * (y < 0)); g = p.clothes(g, pin, K=8, step=4, settle=16, sub=2, bend=.8, tension=16, shrink=-.07, mass=.25, tag="blouse2")
    sc_ = drape(p); row = np.arange(len(sc_.V)) // sc_.nu; k = np.abs((np.arange(len(sc_.V)) % sc_.nu) / (sc_.nu - 1) * 2 - 1); pin = np.where((row < 3) & (k < .30), .35, 0.); sc_ = p.clothes(sc_, pin, K=6, step=5, settle=44, sub=0, bend=.4, tension=12, shrink=0., mass=.3, thick=.011, gap=.0035, quality=8, tag="sc2", hull=True)
    li = cotton("linen", (.56, .50, .40)); build(g, lambda q: li, fabric(g, along_suit(b)), sub=1, name="blouse", solid=.0012); vm = wool("vestm", (.150, .030, .022), weave="herring", p=.0036, amp=.22, sheen=.4); vs = waistcoat(g, vm, silk("vin", (.02, .02, .02)), z0, vee=(.082, .03, .235), relax=26)
    wb = woodmat("wbtn", (.10, .045, .018), (.26, .13, .06), "z", .3, .5)
    for dz in (.268, .330, .392, .454, .516): q_, n_ = at_rest(vs, (.004, -.15, z0 - dz), front=True); put(turn("vb", [(0, .0040), (.0052, .0040), (.0066, .0048), (.0084, .0036), (.0088, 0)], wb, 32, 60), q_ + n_ * .0030, zto(n_))
    ch = NT("scarf", {"Roughness": .82, "Sheen Weight": .45, "Specular IOR Level": .15}); s_, t_ = ch.uv(); rim_ = ch.m_("LESS_THAN", ch.m_("ABSOLUTE", ch.m_("SUBTRACT", t_, .013)), .0042); rim2 = ch.m_("LESS_THAN", ch.m_("ABSOLUTE", ch.m_("SUBTRACT", t_, .0225)), .0013); wv = ch.m_("MULTIPLY", ch.m_("SINE", ch.m_("MULTIPLY", s_, 2 * math.pi / .0024)), ch.m_("SINE", ch.m_("MULTIPLY", t_, 2 * math.pi / .0024))); c0 = ch.mix(ch.ramp(ch.noise(10, 3, ch.obj()), .3, .7, 0, .3), (.0090, .098, .112), (.0050, .060, .072)); ch.set("Base Color", ch.mix(ch.m_("MAXIMUM", rim_, rim2), c0, (.66, .44, .15))); ch.set("Normal", ch.bump(ch.m_("ADD", wv, ch.noise(500, 2, ch.obj())), .0005, .5)); ch.set("Subsurface Weight", .25); ch.set("Subsurface Radius", (1, .7, .4)); ch.set("Subsurface Scale", .003); shell(sc_, ch.m, .0014, sub=1, name="scarf")
    p.body(); e = cam(yaw, 0, 1).location; p.eyes((.060, .100, .040), (e[0], e[1], z0 + .14), lash=(.03, .02, .02))
    V = view(yaw); o, fl, bot = lantern(); x_ = unit(s - np.array([0, 0, 1.]) * s[2]); R = np.stack([x_, np.cross((0, 0, 1.), x_), (0, 0, 1.)], 1); put(o, h0 + np.array([0, 0, -.0015]), R); q = h0 + fl; l = light("POINT", tuple(q), (0, 0, 0), 3.4, (1, .56, .22), .012); l.visible_camera = False; p.glow = [(q, (1, .60, .24), .115, .85)]
    if not DRY: hm = hairmat("ch", .82, .6, rnd=.25); brows(p.sf, hairmat("cbr", .85, .5, rnd=.3), 380, .76, length=.0078, arch=-.04, dz=-.12); bobhair(p, "long01", hm, 30000, trim=z0 + .05, wave=(.002, .08), plane=(b.P["head"] + b.R["head"] @ (np.array([0, p.F.eye[1] + .055, p.F.eye[2] + .05]) - b.j["head"]), b.R["head"] @ unit(np.array([0, -1., -.10]))))
    stage(yaw, z0 - .030, .90, CT, side=1, key=(1, .84, .66), K=.72, dx=.034); p.side = 1; return p


ALL = {f.__name__: f for f in (capone, magician, bomber, mafia, zodiac, doctor, detective, pro, gunner, guard, ocean, citizen)}
def meta(p, path):
    """places of glow and smoke in the picture for post.py"""
    from bpy_extras.object_utils import world_to_camera_view as V
    s = sc(); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 720, 900, 100; bpy.context.view_layer.update(); f = lambda q: (lambda v: (round(v.x, 4), round(1 - v.y, 4)))(V(s, s.camera, Vector(tuple(q)))); m = dict(glow=[], smoke=None)
    for q, c, r, k in getattr(p, "glow", []): x, y = f(q); m["glow"].append(dict(x=x, y=y, c=c, r=r, s=k))
    if getattr(p, "smoke", None): x, y = f(p.smoke[0]); m["smoke"] = dict(x=x, y=y, **p.smoke[1])
    json.dump(m, open(path, "w"))


if __name__ == "__main__":
    who, mode = sys.argv[1], sys.argv[2]; sm = int(sys.argv[3]) if len(sys.argv) > 3 else 48; k = float(sys.argv[4]) if len(sys.argv) > 4 else .5; t = time.time(); DRY = mode == "dry"; HAIR = .35 if mode == "fast" else 1.; HAIRK[0] = HAIR
    clear(); pp = ALL[who](); eyelight(pp, side=getattr(pp, "side", -1), col=(.80, .88, 1) if who == "zodiac" else (1, .95, .88)); meta(pp, HERE + "t/%s_%s.json" % (who, mode)); print(who, "built", round(time.time() - t, 1), flush=True); t = time.time(); crop = [float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
    shoot(HERE + "t/%s_%s.png" % (who, mode + ("_c" if crop else "")), round(720 * k), round(900 * k), sm, crop=crop, exposure=.1); print(who, "render", round(time.time() - t, 1))
