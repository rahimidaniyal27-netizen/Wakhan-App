"""own kit for the 12 role portraits: people standing, skin with painted detail, real eyes, hair as strands, simulated cloth, light, render.
Only imports from /home/claude/d3 (nothing is changed there)."""
import sys, os, math, time, json, hashlib, functools
sys.path.insert(0, "/home/claude/d3")
from scene import *                      # bpy, np, mesh, mat, img, light, aim, camera + human.*
import cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from mathutils import Vector, Matrix
HERE = "/home/claude/agents/mfroles/"; TEX = HERE + "tex/"; CACHE = HERE + "cache/"
for _d in (TEX, CACHE, HERE + "t"): os.makedirs(_d, exist_ok=True)
sc = lambda: bpy.context.scene
add = lambda o: (sc().collection.objects.link(o), o)[1]


# ------------------------------------------------------------------ UV raster of the body: texel -> triangle + barycentric (once, cached)
def raster(uv, tris, tuv, N):
    """tris (n,3) vertex ids, tuv (n,3) uv ids -> per texel vertex ids and weights"""
    idx = np.zeros((N, N, 3), np.int32); wgt = np.zeros((N, N, 3), np.float32); m = np.zeros((N, N), bool)
    P = np.stack([uv[:, 0] * N, (1 - uv[:, 1]) * N], 1) - .5
    for t, u in zip(tris, tuv):
        a, b, c = P[u[0]], P[u[1]], P[u[2]]; lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2
        lo = np.clip(lo, 0, N - 1); hi = np.clip(hi, 0, N)
        if (hi <= lo).any(): continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]
        w0 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d; w1 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d; w2 = 1 - w0 - w1
        k = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        if not k.any(): continue
        yy, xx = y[k], x[k]; idx[yy, xx] = t; wgt[yy, xx] = np.stack([w0[k], w1[k], w2[k]], 1); m[yy, xx] = True
    return idx, wgt, m


def tri(f, ft):
    T, U = [], []
    for a, b in zip(f, ft):
        for k in range(1, len(a) - 1): T.append((a[0], a[k], a[k + 1])); U.append((b[0], b[k], b[k + 1]))
    return np.array(T), np.array(U)


@functools.lru_cache(None)
def body_raster(N=2048):
    p = CACHE + "body_raster_%d.npz" % N
    if not os.path.exists(p):
        B = base(); T, U = tri(B[2], B[3]); i, w, m = raster(B[1], T, U, N); np.savez(p, i=i, w=w, m=m)
    d = np.load(p); return d["i"], d["w"], d["m"]


def posmap(vz, N=2048):
    i, w, m = body_raster(N); return (vz[i] * w[..., None]).sum(2).astype(np.float32), m


def fbm(shape_, scale, seed=0, octs=4):
    r = np.random.RandomState(seed); out = np.zeros(shape_, np.float32); a = 1.
    for o in range(octs):
        n = max(2, int(shape_[0] / scale * 2 ** o)); g = r.normal(0, 1, (n + 2, n + 2)).astype(np.float32); out += a * cv2.resize(g, (shape_[1], shape_[0]), interpolation=cv2.INTER_CUBIC); a *= .5
    return out / 1.6


smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


# ------------------------------------------------------------------ skin
@functools.lru_cache(None)
def mouthline():
    """two points of the body on the inner edge of the upper and of the lower lip"""
    B = base(); T, U = tri(B[2], B[3]); r = []
    for u in ((.905, .4824), (.918, .4824)): d = np.linalg.norm(B[1][U.ravel()] - np.array(u), axis=1); r.append(int(T.ravel()[np.argmin(d)]))
    return r


class Face:
    """landmarks of the resting head (metres)"""
    def __init__(s, body):
        g = body.B[4]; vz = body.vz; J = lambda n: vz[g["joint-" + n]].mean(0); s.L, s.R = J("l-eye"), J("r-eye"); s.eye = (s.L + s.R) / 2; s.h = abs(s.L[0]); s.mouth = J("mouth"); s.jaw = J("jaw")
        head = body.B[7][:, body.order.index("head")] > .5; bd = np.zeros(len(vz), bool); bd[g["body"]] = True; h = vz[head & bd]; mid = h[np.abs(h[:, 0]) < .004]
        f = mid[mid[:, 1] < s.eye[1]]                                              # profile line of the face
        n = f[np.argmin(f[:, 1])]; s.nose = n; s.top = h[:, 2].max(); s.chin = f[:, 2].min()
        lo = f[(f[:, 2] < n[2] - .012) & (f[:, 2] > s.chin + .012)]; s.lipz = float(np.mean([vz[i][2] for i in mouthline()])); s.prof = f[np.argsort(f[:, 2])]


def strokes(fx, fz, lines):
    """sum of soft grooves along polylines given in face units; line = (points, width, depth)"""
    H = np.zeros_like(fx)
    for pts, w, d in lines:
        p = np.array(pts, float); t = np.linspace(0, 1, len(p)); q = np.linspace(0, 1, 40); from scipy.interpolate import interp1d
        k = "cubic" if len(p) > 3 else "quadratic" if len(p) > 2 else "linear"; c = interp1d(t, p, axis=0, kind=k)(q)
        lo, hi = c.min(0) - w * 4, c.max(0) + w * 4; m = (fx > lo[0]) & (fx < hi[0]) & (fz > lo[1]) & (fz < hi[1])
        if not m.any(): continue
        a = np.stack([fx[m], fz[m]], 1); D, I = cKDTree(c).query(a); fade = np.sin(np.pi * np.clip(I / 39. * .92 + .04, 0, 1)) ** .7
        H[m] -= d * np.exp(-(D / w) ** 2) * fade
        H[m] += d * .35 * np.exp(-((D - w * 1.9) / (w * 1.1)) ** 2) * fade
    return H


def scalpm(fx, fz, y, F, line=1.72, soft=.10, nape=-2.9):
    """where hair grows, in face units: front line, temples, side burns, down to the nape, not on the ears"""
    ax = np.abs(fx); back = (y - F.eye[1]) / F.h; hl = line - .55 * smooth(.9, 1.9, ax); top = smooth(hl - soft, hl + soft, fz); sd = smooth(1.65 - soft, 1.65 + soft, back) * smooth(nape - .2, nape + .2, fz); burn = smooth(1.15 - soft, 1.15 + soft, back) * smooth(-.25, .05, fz) * (ax > 1.6); ear = (ax > 2.16) & (back > 1.15) & (back < 3.0) & (fz > -1.7) & (fz < .45); return np.maximum(np.maximum(top, sd), burn) * ~ear


def paint_skin(body, name, skin, bright=1., sat=1., tint=(1, 1, 1), age=0., red=.25, shadow=0., lips=None, seed=1, freckles=0., eyeshade=.25, scalp=None, N=2048, spots=0., brows=None, makeup=0., roots=None, line=1.72):
    """colour + height (bump) + gloss map in the body UV; everything placed by the 3D position of the resting body"""
    P, m = posmap(body.vz, N); F = Face(body); sk = M + "skins/" + skin + "/textures/"; t = sk + sorted(os.listdir(sk))[-1 if skin == "young_caucasian_female" else 0]
    if skin == "young_caucasian_male": t = sk + "young_lightskinned_male_diffuse.png"
    if skin == "young_caucasian_female": t = sk + "young_lightskinned_female_diffuse.png"
    im = cv2.imread(t)[:, :, ::-1].astype(np.float32) / 255; im = cv2.resize(im, (N, N), interpolation=cv2.INTER_CUBIC); im = np.clip(im, 0, 1) ** 2.2      # linear
    fx = (P[..., 0] - F.eye[0]) / F.h; fz = (P[..., 2] - F.eye[2]) / F.h; fy = (P[..., 1] - F.nose[1]) / F.h; ax = np.abs(fx)                                   # face units: eyes at ±1
    head = m & (P[..., 2] > F.chin - .09) & (np.abs(P[..., 0]) < .13); front = head & (P[..., 1] < F.eye[1] + .035)
    lz = (F.lipz - F.eye[2]) / F.h; nz = (F.nose[2] - F.eye[2]) / F.h; cz = (F.chin - F.eye[2]) / F.h
    # ---- colour
    L = im.mean(2, keepdims=True); im = np.clip(L + (im - L) * sat, 0, None) * bright * np.array(tint, np.float32)
    if scalp is not None:                                                                                                           # painted stubble of the scalp away (bald, or under strands of another colour)
        k = head & (fz > 1.35 - .0 * ax) | head & (P[..., 1] > F.eye[1] + .045) & (fz > -1.6); ref = im[(np.abs(fx) < .5) & (fz > .8) & (fz < 1.15) & front]
        if len(ref): s_ = nd.gaussian_filter((k & head).astype(np.float32), 18)[..., None]; ref = ref.mean(0); im = im * (1 - s_) + s_ * (ref * (1 + .05 * fbm((N, N), 60, 5)[..., None]) * (1 - scalp) + scalp * im * 1.)
    if roots is not None:                                                                                                          # skin under the hair takes the colour of the hair: soft, uneven hair line
        q = nd.gaussian_filter(scalpm(fx + .10 * fbm((N, N), 26, 31, 3), fz + .10 * fbm((N, N), 22, 33, 3), P[..., 1], F, line, soft=.22) * head, 5) * roots[1]; im = im * (1 - q[..., None]) + q[..., None] * np.array(roots[0], np.float32)
    g = lambda x0, z0, sx, sz: np.exp(-(((ax - x0) / sx) ** 2 + ((fz - z0) / sz) ** 2)) * front
    r_ = red * (1.0 * g(0, nz + .05, .42, .42) + .75 * g(1.35, -1.15, .75, .55) + .35 * g(0, cz + .45, .5, .3) + .25 * g(1.0, -.42, .5, .16)); ears = head & (ax > 2.15) & (fz > -1.6) & (fz < .5) & (P[..., 1] > F.eye[1] + .03); r_ = r_ + red * .7 * ears
    r_ = nd.gaussian_filter(r_, 4); im *= np.stack([1 + .10 * r_, 1 - .34 * r_, 1 - .30 * r_], 2)
    sh = eyeshade * (g(1.0, .22, .85, .36) + .9 * g(.92, -.50, .62, .20) + .6 * g(.36, .05, .24, .38)); im *= (1 - np.stack([.42 * sh, .52 * sh, .46 * sh], 2))
    if shadow:                                                                                                                      # shaved beard: cool dark tone on jaw, chin, upper lip
        jl = lz + .95 - .0 * ax; beard = smooth(jl + .55, jl - .25, fz + .0) * smooth(cz - 1.4, cz - .6, fz) * front; beard = np.maximum(beard * smooth(.55, 1.15, ax + (lz - fz) * .9 + .25), smooth(.95, .72, ax) * smooth(nz - .18, nz - .34, fz) * smooth(lz + .10, lz + .22, fz) * front * .9)
        beard = np.maximum(beard, smooth(lz - .28, lz - .42, fz) * smooth(1.6, 1.2, ax) * front * smooth(cz - 1.0, cz - .5, fz)); side = head & (ax > 1.4); beard = nd.gaussian_filter(beard, 7) * (.82 + .30 * np.clip(fbm((N, N), 7, 3, 2), -1, 1)); beard = np.clip(beard, 0, 1.2) * shadow
        im *= np.stack([1 - .52 * beard, 1 - .46 * beard, 1 - .38 * beard], 2)
    mott = fbm((N, N), 46, seed, 4); im *= 1 + np.stack([.030 * mott, .052 * mott, .050 * mott], 2) * (1 + age)
    fine = fbm((N, N), 7, seed + 7, 2); im *= 1 + .035 * fine[..., None]
    if spots or freckles:
        rs = np.random.RandomState(seed + 3); ys, xs = np.where(front & (fz > cz - .2) & (fz < 2.6)); lay = np.zeros((N, N), np.float32)
        for k_ in range(int(70 * spots + 900 * freckles)):
            i = rs.randint(len(ys)); y, x = ys[i], xs[i]
            if freckles and k_ >= 70 * spots and (abs(fz[y, x] + .75) > .85 or ax[y, x] > 2.1): continue
            rr = rs.uniform(2.5, 8) if k_ < 70 * spots else rs.uniform(1.2, 3.); cv2.ellipse(lay, (int(x), int(y)), (max(1, int(rr)), max(1, int(rr * rs.uniform(.6, 1)))), rs.uniform(0, 180), 0, 360, float(rs.uniform(.25, .75)), -1)
        lay = nd.gaussian_filter(lay, 1.3); im *= 1 - lay[..., None] * np.array([.28, .42, .50])
    lipm = np.zeros((N, N), np.float32)
    lipw = 1.02; q = 1 - (ax / lipw) ** 2; lipm = smooth(0, .25, q) * smooth(.40, .28, np.abs(fz - (lz - .02)) / np.maximum(.30 + .70 * np.sqrt(np.clip(q, 0, 1)), .1)) * front * (P[..., 1] < F.eye[1] + .02)
    a_ = im[..., 0] / np.maximum(im[..., 1], 1e-3); med = np.median(a_[front]) if front.any() else 1; lipc = nd.gaussian_filter(smooth(1.10, 1.45, a_ / med) * (ax < 1.25) * (np.abs(fz - lz) < .55) * front, 2)
    if lips is not None: c_, k_ = lips; Lm = im.mean(2, keepdims=True); im = im * (1 - k_ * lipc[..., None]) + k_ * lipc[..., None] * np.array(c_) * np.clip(Lm / max(1e-3, Lm[lipc > .5].mean() if (lipc > .5).any() else 1), .5, 1.5)
    if makeup: e_ = g(1.02, .20, .62, .20) * makeup; im *= 1 - e_[..., None] * np.array([.55, .62, .55])
    # ---- height, in millimetres
    H = .035 * fbm((N, N), 5, seed + 11, 2) + .05 * fbm((N, N), 14, seed + 12, 2)
    lum = cv2.resize(cv2.imread(t).astype(np.float32).mean(2) / 255, (N, N), interpolation=cv2.INTER_CUBIC); hp = nd.gaussian_filter(lum, 2.) - nd.gaussian_filter(lum, 16.); lid = g(1.0, 0, .85, .30); H += np.clip(hp, -.10, .10) * (5.5 if age > .3 else 3.) * head * (1 - np.clip(lid * 1.4, 0, 1)) * (1 - lipc) * (fz < 1.7)
    if age > .05:
        A = age; W_ = []
        for s in (-1, 1):
            j = lambda *q_: [(s * x, y) for x, y in q_]
            W_ += [(j((.46, nz + .20), (.72, nz - .10), (1.02, lz + .28), (1.18, lz - .12), (1.12, lz - .42)), .085, .95 * A), (j((.98, lz - .10), (1.06, lz - .42), (1.0, lz - .75)), .07, .55 * A)]             # beside the nose down to the mouth, mouth corner down
            W_ += [(j((.42, -.22), (.62, -.50), (.98, -.62), (1.38, -.52)), .07, .60 * A), (j((.55, -.62), (.90, -.84), (1.35, -.78)), .08, .38 * A)]                                                       # bags under the eyes
            for i, (a, b, c) in enumerate(((.18, .55, .34), (.02, .62, .08), (-.14, .58, -.22), (-.28, .50, -.52))): W_.append((j((1.55, a), (1.55 + b * .55, a + (c - a) * .45), (1.55 + b, c)), .042, .42 * A))                    # crow's feet
            W_ += [(j((.16, .42), (.19, .62), (.14, .92)), .055, .55 * A), (j((.75, cz + .95), (1.25, cz + .9), (1.75, cz + 1.3)), .12, .35 * A)]
        for i, h in enumerate((1.05, 1.33, 1.60, 1.86)): W_.append(([(-1.55 + .1 * i, h - .10), (-.8, h + .05 + .03 * (i % 2)), (0, h - .03), (.8, h + .06 - .03 * (i % 2)), (1.5 - .1 * i, h - .10)], .06, (.48 - .05 * i) * A))
        W_ += [([(-.55, cz + .62), (0, cz + .70), (.55, cz + .62)], .08, .4 * A)]; H = H + strokes(fx, fz, W_) * front
        for i in range(3): H += strokes(fx, fz, [([(-1.6, cz - .35 - .33 * i), (0, cz - .55 - .33 * i), (1.6, cz - .35 - .33 * i)], .07, .5 * A)]) * (head & (P[..., 1] < F.eye[1] + .07))
        cav = strokes(fx, fz, W_) * front; im *= 1 + np.clip(cav, -1.2, 0)[..., None] * np.array([.16, .26, .26])
    H += lipc * .16 * np.sin(fx * 46 + 3 * fbm((N, N), 30, 9, 2)) * smooth(.9, .3, ax)
    im = np.clip(im, .002, .95); H8 = np.clip(128 + H * 60, 0, 255).astype(np.uint8)
    gl = .50 - .10 * g(0, nz, .35, .4) - .07 * g(0, 1.2, .9, .4) - .05 * g(0, -.45, .2, .8) - .05 * g(1.25, -.6, .5, .3) - .16 * lipc + .03 * fbm((N, N), 20, 21, 3); gl = np.clip(gl + .04 * (shadow > 0) * 0, .22, .8)
    c = TEX + "sk_%s_c.png" % name; h = TEX + "sk_%s_h.png" % name; r = TEX + "sk_%s_r.png" % name
    cv2.imwrite(c, (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]); cv2.imwrite(h, H8); cv2.imwrite(r, (gl * 255).astype(np.uint8)); return c, h, r


def skin_mat(maps, sss=1., scale=.0036, coat=.10, bump=1., spec=.45):
    m = bpy.data.materials.new("skin"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; c, h, r = maps
    t = n.new("ShaderNodeTexImage"); t.image = img(c); l.new(t.outputs[0], b.inputs["Base Color"]); q = n.new("ShaderNodeTexImage"); q.image = img(r, True); l.new(q.outputs[0], b.inputs["Roughness"])
    p = n.new("ShaderNodeTexImage"); p.image = img(h, True); p.interpolation = "Cubic"; bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .0042; l.new(p.outputs[0], bp.inputs["Height"])
    vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 900; b2 = n.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .22; b2.inputs["Distance"].default_value = .0004; l.new(vo.outputs["Distance"], b2.inputs["Height"]); l.new(bp.outputs[0], b2.inputs["Normal"]); l.new(b2.outputs[0], b.inputs["Normal"])
    b.subsurface_method = "RANDOM_WALK_SKIN"; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1, .34, .18); b.inputs["Subsurface Scale"].default_value = scale; b.inputs["Subsurface IOR"].default_value = 1.4; b.inputs["Subsurface Anisotropy"].default_value = .7
    b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .28; return m


# ------------------------------------------------------------------ eyes
def eye_tex(name, col, seed=1, N=512, pupil=.40, vein=.5, white=(.60, .545, .505)):
    """front view of the eyeball: x, y in units of the eye radius"""
    y, x = np.mgrid[0:N, 0:N]; x = (x + .5) / N * 2 - 1; y = 1 - (y + .5) / N * 2; r = np.hypot(x, y); a = np.arctan2(y, x); ri = .485; rs = np.random.RandomState(seed)
    w = np.array(white) * (1 - .30 * smooth(.55, 1., r))[..., None]; rd = smooth(.55, 1.0, r) * vein; w = w * np.stack([1 - .05 * rd, 1 - .30 * rd, 1 - .28 * rd], 2)
    for i in range(26):
        t = rs.uniform(0, 2 * np.pi); p = [(1.0, t)]; 
        for k in range(12): p.append((p[-1][0] - .035, p[-1][1] + rs.normal(0, .035)))
        q = np.array([((r_ * np.cos(t_) + 1) / 2 * N, (1 - r_ * np.sin(t_)) / 2 * N) for r_, t_ in p], np.int32); ly = np.zeros((N, N), np.float32); cv2.polylines(ly, [q], False, 1., 1, cv2.LINE_AA); w *= 1 - ly[..., None] * np.array([.12, .45, .42]) * vein
    c = np.array(col); f = np.zeros_like(r)
    for k in range(5): n = rs.randint(18, 90); f += np.sin(a * n + rs.uniform(0, 6) + 2.2 * np.sin(r * 9 + rs.uniform(0, 6))) * .22
    u = np.clip((r / ri - pupil) / (1 - pupil), 0, 1); I = c * (1 + .42 * f)[..., None]; I = I * (.72 + .75 * smooth(1.0, .35, u) * smooth(-.1, .22, u))[..., None]; inner = smooth(.40, .10, u)[..., None]; I = I * (1 + inner * np.array([.95, .75, .45]))
    I *= (1 - .85 * smooth(.80, 1.0, u))[..., None]; I = I * smooth(pupil - .02, pupil + .05, r / ri)[..., None]; e = smooth(ri + .03, ri - .035, r)[..., None]; out = w * (1 - e) + np.clip(I, .002, 1) * e
    p = TEX + "eye_%s.png" % name; cv2.imwrite(p, (np.clip(out, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]); return p


def eyes(body, place, name, col=(.16, .085, .035), look=(0, 0), seed=1, size=1.0, glow=0.):
    """eyeballs with iris behind a cornea that mirrors the lamps (no refraction: light gets in)"""
    p = part("eyes", "HighPolyEyes", body.v); pv = body.skin(z(p["v"]), p["w"]); x0 = z(p["v"])[:, 0]; t = eye_tex(name, col, seed); m = bpy.data.materials.new("eyeball"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; q = n.new("ShaderNodeTexImage"); q.image = img(t); l.new(q.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .35; b.inputs["Subsurface Weight"].default_value = .0; b.inputs["Specular IOR Level"].default_value = 0.
    if glow: l.new(q.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow
    c = bpy.data.materials.new("cornea"); c.use_nodes = True; n, l = c.node_tree.nodes, c.node_tree.links; n.remove(n["Principled BSDF"]); tr = n.new("ShaderNodeBsdfTransparent"); gl = n.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .035; fr = n.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.42; mx = n.new("ShaderNodeMixShader"); l.new(fr.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
    H = body.R["head"]; res = []
    for s in (1, -1):
        v = pv[(x0 * s) > 0]; A = np.c_[2 * v, np.ones(len(v))]; sol = np.linalg.lstsq(A, (v ** 2).sum(1), rcond=None)[0]; ce = sol[:3]; R_ = math.sqrt(sol[3] + ce @ ce)
        R_ = np.percentile(np.linalg.norm(v - ce, axis=1), 40) * size
        d = H @ (rot((0, 0, 1), look[0]) @ rot((1, 0, 0), look[1]) @ np.array([0, -1., 0])); up = H @ np.array([0, 0, 1.]); sd = unit(np.cross(d, up)); up = np.cross(sd, d); sd = -np.cross(d, up) * -1
        nr, na = 40, 48; V, UV, F = [], [], []; ri = .485; V2 = []
        for i in range(nr):
            th = (i / (nr - 1)) * math.pi * .62; rr = math.sin(th)
            zc = math.cos(th)
            zi = zc if rr > ri else (math.cos(math.asin(ri)) - .10 * (1 - (rr / ri) ** 2)) if rr > .001 else math.cos(math.asin(ri)) - .10
            if th > math.pi / 2: zi = zc
            bl = .105 * max(0, 1 - (rr / (ri * 1.12)) ** 2) if th < math.pi / 2 else 0
            for k in range(na):
                a = 2 * math.pi * k / na; V.append(ce + R_ * (d * zi + rr * (sd * math.cos(a) + up * math.sin(a)))); V2.append(ce + R_ * 1.012 * (d * (zc + bl) + rr * (sd * math.cos(a) + up * math.sin(a)))); UV.append((.5 + .5 * min(rr if th < math.pi / 2 else 1, 1) * math.cos(a), .5 + .5 * min(rr if th < math.pi / 2 else 1, 1) * math.sin(a)))
        for i in range(nr - 1):
            for k in range(na): F.append((i * na + k, (i + 1) * na + k, (i + 1) * na + (k + 1) % na, i * na + (k + 1) % na))
        o = mesh(name + "eye", place(np.array(V)), F, UV, F, m); o2 = mesh(name + "cornea", place(np.array(V2)), F, UV, F, c); o2.visible_shadow = False; res += [o, o2]
        s_ = place(ce[None])[0]; res[-2]["c"] = tuple(s_)
    return res


# ------------------------------------------------------------------ strands
def hairmat(name, melanin=.8, red=.4, rough=.32, radial=.45, rnd=.25, tint=None, coat=.0, white=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n["Principled BSDF"]); h = n.new("ShaderNodeBsdfHairPrincipled"); h.model = "CHIANG"; h.parametrization = "MELANIN" if tint is None else "COLOR"
    if tint is None: h.inputs["Melanin"].default_value = melanin; h.inputs["Melanin Redness"].default_value = red
    else: h.inputs["Color"].default_value = (*tint, 1)
    h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = radial; h.inputs["Coat"].default_value = coat; h.inputs["Random Color"].default_value = rnd; h.inputs["Random Roughness"].default_value = .2
    l.new(h.outputs[0], n["Material Output"].inputs["Surface"]); return m


def strands(name, S, m, r0=.00016, r1=.00005, sizes=None):
    """S: (n, k, 3) array, or flat points with sizes"""
    if sizes is None: S = np.asarray(S, np.float32); n, k = S.shape[:2]; sizes = [k] * n; P = S.reshape(-1, 3); t = np.tile(np.linspace(0, 1, k), n)
    else: P = np.asarray(S, np.float32); t = np.concatenate([np.linspace(0, 1, k) for k in sizes])
    c = bpy.data.hair_curves.new(name); c.add_curves(list(map(int, sizes))); c.points.foreach_set("position", P.ravel()); rad = np.broadcast_to(r0 + (r1 - r0) * t ** 1.5, t.shape).astype(np.float32)
    if "radius" not in c.attributes: c.attributes.new("radius", "FLOAT", "POINT")
    c.attributes["radius"].data.foreach_set("value", rad); c.materials.append(m); o = bpy.data.objects.new(name, c); return add(o)


def bil(A, x, y):
    """bilinear sampling of a map (H, W, C) at pixel positions"""
    H, W = A.shape[:2]; x = np.clip(x, 0, W - 1.001); y = np.clip(y, 0, H - 1.001); i, j = y.astype(int), x.astype(int); a, b = (y - i)[..., None], (x - j)[..., None]
    if A.ndim == 2: A = A[..., None]
    return A[i, j] * (1 - a) * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j] * a * (1 - b) + A[i + 1, j + 1] * a * b


def fill(A, m):
    """values outside of the mask = nearest value inside"""
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); return A[i[0], i[1]]


def resample(S, k):
    """polylines (n, m, 3) -> k points at equal distances"""
    d = np.linalg.norm(np.diff(S, axis=1), axis=2); c = np.concatenate([np.zeros((len(S), 1)), np.cumsum(d, 1)], 1); out = np.empty((len(S), k, S.shape[2]), np.float32)
    for i in range(len(S)):
        t = np.linspace(0, c[i, -1], k)
        for q in range(S.shape[2]): out[i, :, q] = np.interp(t, c[i], S[i, :, q])
    return out, c[:, -1]


def style(st, n, seed=0, k=12, length=(.7, 1.), depth=.003, lift=.0, clump=.35, clumps=220, frizz=.0006, wave=(0, .03), gravity=0., normals=None, tipspread=0.):
    """strands get length, thickness of the layer, clumps, waves, little faults"""
    rs = np.random.RandomState(seed); S, Nn = st; i = rs.randint(0, len(S), n); S = S[i].copy(); Nn = Nn[i].copy(); L = rs.uniform(*length, n); kk = S.shape[1]; t0 = np.linspace(0, 1, kk)
    T = np.linspace(0, 1, k)[None] * L[:, None]; j = np.clip((T * (kk - 1)).astype(int), 0, kk - 2); a = (T * (kk - 1) - j)[..., None]; I = np.arange(n)[:, None]; P = S[I, j] * (1 - a) + S[I, j + 1] * a; Q = Nn[I, j] * (1 - a) + Nn[I, j + 1] * a; Q /= np.maximum(np.linalg.norm(Q, axis=2, keepdims=True), 1e-9)
    t = np.linspace(0, 1, k)[None, :, None]; h = rs.uniform(-.25, 1, (n, 1, 1)) * depth; P = P + Q * (h * (.35 + .65 * np.sin(np.pi * np.clip(t * .8 + .1, 0, 1))) + lift * t ** 1.5)
    if clump and clumps:                                                                       # neighbours lean together towards the tips
        c = rs.choice(n, min(clumps, n), False); D, q = cKDTree(P[c, k // 3]).query(P[:, k // 3], k=1); q = c[q]; near = np.linalg.norm(P[:, 0] - P[q, 0], axis=1) < .035; w = clump * t ** 1.2 * rs.uniform(.5, 1.3, (n, 1, 1)) * near[:, None, None]; P = P * (1 - w) + P[q] * w
    A, lam = wave
    if A:
        d = np.gradient(P, axis=1); d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9); s = np.cross(d, Q); arc_ = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); ph = nd.gaussian_filter(rs.uniform(0, 1, 7), 1)[0] + (P[:, :1] @ np.array([31., 17., 23.])) * .9 + rs.normal(0, .35, (n, 1)); a_ = 2 * np.pi * arc_ / lam + ph
        P = P + A * t * (s * np.sin(a_)[..., None] + Q * np.cos(a_)[..., None] * .8)
    if frizz: P = P + nd.gaussian_filter1d(rs.normal(0, 1, P.shape), 1.6, axis=1) * frizz * 2.2 * (.25 + t)
    if tipspread: P = P + rs.normal(0, 1, (n, 1, 3)) * tipspread * t ** 2
    if gravity: P[..., 2] -= gravity * (t[..., 0] ** 2)
    return P


def trace(body, name, flow, n=9000, step=.004, length=.10, back=None, sigma=3., N=1024, seed=0, parts=None, v=None):
    """turns a hair piece (surface + picture) into strands: the direction is read from the picture, the way from root to tip from flow(p)"""
    p = part("hair", name, body.v if v is None else v); R = z(p["v"]); X = body.skin(R, p["w"]); T, U = tri(p["f"], p["ft"]); tx = p["tex"] + sorted(x for x in os.listdir(p["tex"]))[0]; im = cv2.resize(cv2.imread(tx, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255, (N, N), interpolation=cv2.INTER_CUBIC)
    al = im[..., 3]; g = im[..., :3].mean(2); ok = al > .55; g = fill(g, nd.binary_erosion(ok, iterations=3)); g = g - nd.gaussian_filter(g, 10); gx, gy = nd.sobel(g, 1), nd.sobel(g, 0); w = nd.binary_erosion(ok, iterations=5).astype(np.float32)
    A = [nd.gaussian_filter(q * w, sigma * 2) / np.maximum(nd.gaussian_filter(w, sigma * 2), 1e-4) for q in (gx * gx, gx * gy, gy * gy)]; th = .5 * np.arctan2(2 * A[1], A[0] - A[2]) + np.pi / 2; O = np.stack([np.cos(th), np.sin(th)], 2)          # along the hair
    from insp2 import comps
    K, lab = comps(p); rs = np.random.RandomState(seed); ar = np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1); out, outn = [], []; tot = ar.sum(); tl = lab[T[:, 0]]
    for c in np.argsort(-np.bincount(lab)):
        k = tl == c
        if parts is not None and c not in parts: continue
        nn = int(round(n * ar[k].sum() / tot))
        if nn < 3: continue
        idx, wg, m = raster(p["uv"], T[k], U[k], N)
        if m.sum() < 30: continue
        Pm = fill((X[idx] * wg[..., None]).sum(2), m); Pr = fill((R[idx] * wg[..., None]).sum(2), m); ys, xs = np.where(m & ok)
        if len(ys) < 10: continue
        ex = Pm[ys, np.minimum(xs + 1, N - 1)] - Pm[ys, np.maximum(xs - 1, 0)]; ey = Pm[np.minimum(ys + 1, N - 1), xs] - Pm[np.maximum(ys - 1, 0), xs]; a_ = np.linalg.norm(np.cross(ex, ey), axis=1); a_ = np.minimum(a_, np.percentile(a_, 98)); i = rs.choice(len(ys), nn, p=a_ / a_.sum()); q0 = np.stack([xs[i] + rs.uniform(-.5, .5, nn), ys[i] + rs.uniform(-.5, .5, nn)], 1)
        Mm = (m & (al > .30)).astype(np.float32); px = np.sqrt(max(np.median(a_) / 4, 1e-14)); h = step / px; dirs = []
        for sg in (1, -1):
            q = q0.copy(); d0 = None; L = [q.copy()]; alive = np.ones(nn, bool); K_ = int(length * (1 if sg == 1 else 1) / step)
            for it in range(K_):
                d = bil(O, q[:, 0], q[:, 1])
                if d0 is None:
                    P0 = bil(Pm, q[:, 0], q[:, 1]); P1 = bil(Pm, q[:, 0] + d[:, 0] * 2, q[:, 1] + d[:, 1] * 2); f = flow(bil(Pr, q[:, 0], q[:, 1])) @ body.R["head"].T; s = np.sign(((P1 - P0) * f).sum(1)); s[s == 0] = 1; d = d * s[:, None] * sg
                else: d = d * np.where((d * d0).sum(1) < 0, -1, 1)[:, None]
                d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); q1 = q + d * h; ins = bil(Mm, q1[:, 0], q1[:, 1])[:, 0] > .5; alive &= ins; q = np.where(alive[:, None], q1, q); d0 = d; L.append(q.copy())
            dirs.append(np.stack(L, 1))
        Q = np.concatenate([dirs[1][:, ::-1], dirs[0][:, 1:]], 1); S = bil(Pm, Q[..., 0], Q[..., 1]); gx_ = np.gradient(Pm, axis=1); gy_ = np.gradient(Pm, axis=0); Nn = np.cross(gx_, gy_); Nn = np.stack([nd.gaussian_filter(Nn[..., i_], 3) for i_ in range(3)], 2); Nn /= np.maximum(np.linalg.norm(Nn, axis=2, keepdims=True), 1e-12)
        hc = body.P["head"] + body.R["head"] @ np.array([0, -.02, .07]); Ns = bil(Nn, Q[..., 0], Q[..., 1]); s_ = np.sign(((S - hc) * Ns).sum(2).mean(1)); s_[s_ == 0] = 1; Ns = Ns * s_[:, None, None]; J = np.concatenate([S, Ns], 2); J, ln = resample(J, 24); good = ln > .012; out.append(J[good, :, :3]); outn.append(J[good, :, 3:])
    return np.concatenate(out), np.concatenate(outn)


def under(body, name, col=(.01, .008, .007), shrink=.0015, v=None):
    """the hair piece itself, dark and a little smaller, closes all holes below the strands"""
    p = part("hair", name, body.v if v is None else v); X = body.skin(z(p["v"]), p["w"]); c = body.P["head"] + body.R["head"] @ np.array([0, -.02, .07]); X = X - np.stack([unit(x - c) for x in X]) * shrink; tx = p["tex"] + sorted(os.listdir(p["tex"]))[0]; m = mat("under", tex=tx, alpha=True, rough=.7, spec=.1, bright=.0001); b = m.node_tree.nodes["Principled BSDF"]
    for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
    b.inputs["Base Color"].default_value = (*col, 1); return mesh("under", X, p["f"], p["uv"], p["ft"], m, sub=1)


class Skinface:
    """seeds on the face: chosen by a mask in face units, grown in the resting head, then carried into the pose"""
    def __init__(s, body, N=2048):
        s.b = body; s.F = Face(body); s.P, m = posmap(body.vz, N); F = s.F; s.fx = (s.P[..., 0] - F.eye[0]) / F.h; s.fz = (s.P[..., 2] - F.eye[2]) / F.h; ex = np.gradient(s.P, axis=1); ey = np.gradient(s.P, axis=0); n = np.cross(ex, ey); s.area = np.linalg.norm(n, axis=2); n = np.stack([nd.gaussian_filter(n[..., i], 2.5) for i in range(3)], 2); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        c = np.array([0, F.eye[1] + .06, F.eye[2]]); sg = np.sign(((s.P - c) * n).sum(2)); s.n = n * sg[..., None]; s.m = nd.binary_erosion(m, iterations=3) & (s.P[..., 2] > F.chin - .10) & (np.abs(s.P[..., 0]) < .12); s.front = s.m & (s.P[..., 1] < F.eye[1] + .05)
        s.lz = (F.lipz - F.eye[2]) / F.h; s.nz = (F.nose[2] - F.eye[2]) / F.h; s.cz = (F.chin - F.eye[2]) / F.h

    def grow(s, prob, n, direction, length, lift=.5, curl=.6, k=6, seed=0, jitter=.12, sink=.0004):
        rs = np.random.RandomState(seed); w = np.clip(prob, 0, None) * s.area * s.m; w = np.minimum(w, np.percentile(w[w > 0], 99.5)); ys, xs = np.where(w > 0); q = w[ys, xs]; i = rs.choice(len(ys), n, p=q / q.sum()); y, x = ys[i], xs[i]; p = s.P[y, x]; nn = s.n[y, x]; fx, fz = s.fx[y, x], s.fz[y, x]
        d = np.asarray(direction(fx, fz, p), float); d = d + rs.normal(0, jitter, d.shape); d = d - nn * (d * nn).sum(1, keepdims=True); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); L = (length(fx, fz) if callable(length) else length) * rs.uniform(.65, 1.15, n); t = np.linspace(0, 1, k)[None, :, None]; L = L[:, None, None]
        a = lift * rs.uniform(.6, 1.4, n)[:, None, None]; S = p[:, None] - nn[:, None] * sink + L * (d[:, None] * (t * np.cos(a)) + nn[:, None] * (np.sin(a) * (t - curl * t * t))); b = s.b; return (S - b.j["head"]) @ b.R["head"].T + b.P["head"]


def browmat(m):
    """brows shine less than hair"""
    h = [x for x in m.node_tree.nodes if x.type == "BSDF_HAIR_PRINCIPLED"][0]; h.inputs["Roughness"].default_value = .62; h.inputs["Radial Roughness"].default_value = .75; h.inputs["IOR"].default_value = 1.35; return m


def brows(sf, m, n=420, thick=1., arch=0., dz=0., length=.0085, seed=3, inner=.40, outer=1.78, r0=.00012, messy=.10, tilt=0.):
    """two eyebrows, hair by hair"""
    ax = np.abs(sf.fx); s = np.clip((ax - inner) / (outer - inner), 0, 1); c = .60 + dz + (.34 + arch) * np.sin(np.pi * np.clip(s * .80 + .02, 0, 1)) ** 1.0 - .20 * s ** 3 + tilt * (s - .15); w = thick * (.150 * (1 - s) ** .5 + .050) * smooth(-.02, .10, s) + .012; q = np.exp(-(((sf.fz - c) / w) ** 2) ** 1.6) * ((ax > inner - .05) & (ax < outer + .03)) * sf.front * (.22 + .78 * smooth(0, .30, s)) * (1 - .35 * s)
    def d(fx, fz, p): a_ = np.abs(fx); s_ = np.clip((a_ - inner) / (outer - inner), 0, 1); up = np.radians(58 - 50 * s_ ** .55 - 36 * s_ ** 2.2); up = up - (fz - np.interp(a_, [inner, 1, outer], [.62, .9, .74])) * .9; return np.stack([np.sign(fx) * np.cos(up), np.zeros_like(up), np.sin(up)], 1)
    browmat(m); S = sf.grow(q, n * 2, d, lambda fx, fz: length * (1 - .35 * np.clip((np.abs(fx) - inner) / (outer - inner), 0, 1)), .28, .75, 6, seed, messy); return strands("brow", S, m, r0, r0 * .35)


def lashes(body, place, name, tint=(.25, .2, .18)):
    p = part("eyelashes", "eyelashes02", body.v); pv = body.skin(z(p["v"]), p["w"]); return mesh(name + "lash", place(pv), p["f"], p["uv"], p["ft"], mat("lash", tex=p["tex"] + sorted(os.listdir(p["tex"]))[0], alpha=True, rough=.6, spec=.1, tint=tint))


# ------------------------------------------------------------------ pose
def stand(b, lean=0, turn=0, head=(0, 0, 0), side=0, shrug=(0, 0)):
    """standing, looking along -y; head = (turn, nod, tilt)"""
    b.Q["spine_01"] = rot((1, 0, 0), lean * .5) @ rot((0, 1, 0), side * .5); b.Q["spine_02"] = rot((0, 0, 1), turn * .4) @ rot((1, 0, 0), lean * .3) @ rot((0, 1, 0), side * .3); b.Q["spine_03"] = rot((0, 0, 1), turn * .6) @ rot((1, 0, 0), lean * .2)
    b.Q["neck_01"] = rot((0, 0, 1), head[0] * .42) @ rot((1, 0, 0), head[1] * .4 - lean * .4) @ rot((0, 1, 0), head[2] * .4); b.Q["head"] = rot((0, 0, 1), head[0] * .58) @ rot((1, 0, 0), head[1] * .6 - lean * .3) @ rot((0, 1, 0), head[2] * .6)
    b.Q["clavicle_l"] = rot((0, 1, 0), -shrug[0]); b.Q["clavicle_r"] = rot((0, 1, 0), shrug[1]); b.solve()


# ------------------------------------------------------------------ picture
def lamp(kind, loc, look, energy, color=(1, 1, 1), size=1., spot=60, blend=.6, gloss=False):
    o = light(kind, loc, look, energy, color, size, spot, blend); o.visible_camera = False; o.visible_glossy = gloss; return o


def cam(yaw, cz, span, pitch=4., d=3.4, dx=0., roll=0.):
    """camera circles round the person; span = height of the picture in metres at the person"""
    a, p = math.radians(yaw), math.radians(pitch); c = np.array([dx * math.cos(a), dx * math.sin(a), cz]); e = c + d * np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)]); o = camera(tuple(e), tuple(c), 50); o.data.sensor_fit = "VERTICAL"; o.data.sensor_height = 24; o.data.lens = 12 / (span / 2 / d); o.data.clip_end = 60
    if roll: o.rotation_euler.rotate_axis("Z", math.radians(roll))
    return o


def view(yaw):
    """directions in the picture -> room: (right, towards the camera, up)"""
    a = math.radians(yaw); r = np.array([math.cos(a), math.sin(a), 0]); f = np.array([math.sin(a), -math.cos(a), 0]); return lambda x, y, z_: r * x + f * y + np.array([0, 0, z_])


def shoot(path, w, h, samples=48, world=(.02, .02, .025), exposure=0., look="AgX - Medium High Contrast", threads=1, crop=None, bounces=6, exr=False, clamp=6., thr=.02, film=True):
    s = sc(); s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = 16
    c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 32; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = clamp; c.sample_clamp_direct = 0; c.film_transparent_glass = True; c.film_transparent_roughness = .1
    s.cycles_curves.shape = "RIBBONS"; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.film_transparent = film; s.render.threads_mode = "FIXED"; s.render.threads = threads; s.render.use_border = bool(crop)
    if crop: s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = crop[0], crop[2], 1 - crop[3], 1 - crop[1]
    if not s.world: s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True; bg = s.world.node_tree.nodes.get("Background") or s.world.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = 1
    s.view_settings.view_transform = "AgX"; s.view_settings.look = look; s.view_settings.exposure = exposure; im = s.render.image_settings; im.file_format = "PNG"; im.color_mode = "RGBA" if film else "RGB"; s.render.filepath = path; bpy.ops.render.render(write_still=True)
