"""People for the game table: body shape from the free MakeHuman base (CC0) and its shape files, clothes / hair / eyes fitted to it,
own skeleton with arms that reach a given point on the table. Everything is computed with numpy; Blender only gets finished meshes."""
import json, gzip, os, math, functools
import numpy as np
D = "/home/claude/d3/"
T = D + "mpfb2/src/mpfb/data/targets/"
M = D + "mhd/public/data/"


@functools.lru_cache(None)
def base():
    v, vt, f, ft, groups, g = [], [], [], [], {}, None
    for l in open(D + "mpfb2/src/mpfb/data/3dobjs/base.obj"):
        p = l.split()
        if not p: continue
        if p[0] == "v": v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt": vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g": g = p[1]
        elif p[0] == "f":
            a = [x.split("/") for x in p[1:]]
            vi = [int(x[0]) - 1 for x in a]
            groups.setdefault(g, set()).update(vi)
            if g == "body": f.append(vi); ft.append([int(x[1]) - 1 for x in a])
    rig = json.load(open(D + "mpfb2/src/mpfb/data/rigs/standard/rig.game_engine.json")); rig = rig.get("bones", rig)
    wt = json.load(open(D + "mpfb2/src/mpfb/data/rigs/standard/weights.game_engine.json"))["weights"]
    names = list(rig)
    order = []
    def add(n):
        if n in order: return
        if rig[n]["parent"]: add(rig[n]["parent"])
        order.append(n)
    for n in names: add(n)
    W = np.zeros((len(v), len(order)), np.float32)
    for n, l in wt.items():
        if n in order and l:
            a = np.array(l); W[a[:, 0].astype(int), order.index(n)] = a[:, 1]
    s = W.sum(1, keepdims=True); W = np.where(s > 0, W / np.maximum(s, 1e-9), W)
    W[s[:, 0] == 0, order.index("pelvis")] = 1
    return np.array(v), np.array(vt), f, ft, {k: np.array(sorted(x)) for k, x in groups.items()}, rig, order, W


def z(v):  # y-up decimetres -> z-up metres (person looks along -y)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1


def target(path, v, w):
    if not w: return
    p = T + path + ".target.gz"
    if not os.path.exists(p): print("no target", path); return
    a = np.array([[float(x) for x in l.split()] for l in gzip.open(p, "rt") if l.strip() and l[0] != "#"])
    if a.size: v[a[:, 0].astype(int)] += w * a[:, 1:4]


def shape(sex="male", old=0., race="caucasian", muscle=.5, weight=.5, height=.5, face=None, seed=1):
    v = base()[0].copy()
    for age, wa in (("young", 1 - old), ("old", old)):
        target("macrodetails/%s-%s-%s" % (race, sex, age), v, wa)
        for mu, wm in (("minmuscle", max(0, 1 - 2 * muscle)), ("averagemuscle", 1 - abs(2 * muscle - 1)), ("maxmuscle", max(0, 2 * muscle - 1))):
            for we, ww in (("minweight", max(0, 1 - 2 * weight)), ("averageweight", 1 - abs(2 * weight - 1)), ("maxweight", max(0, 2 * weight - 1))):
                k = wa * wm * ww
                if k < .01: continue
                target("macrodetails/universal-%s-%s-%s-%s" % (sex, age, mu, we), v, k)
                h = height * 2 - 1
                if abs(h) > .02: target("macrodetails/height/%s-%s-%s-%s-%s" % (sex, age, mu, we, "maxheight" if h > 0 else "minheight"), v, k * abs(h))
    r = np.random.RandomState(seed)
    for n in ("nose/nose-scale-horiz", "nose/nose-hump", "nose/nose-volume", "nose/nose-scale-vert", "chin/chin-width", "chin/chin-prominent", "chin/chin-height",
              "mouth/mouth-scale-horiz", "mouth/mouth-lowerlip-volume", "head/head-scale-vert", "head/head-fat", "forehead/forehead-scale-vert"):
        a = r.uniform(-.45, .45); target(n + ("-incr" if a > 0 else "-decr"), v, abs(a))
    for n in ("cheek/%s-cheek-bones", "cheek/%s-cheek-volume", "eyes/%s-eye-scale", "eyes/%s-eye-height2"):
        a = r.uniform(-.4, .4)
        for s in "lr": target(n % s + ("-incr" if a > 0 else "-decr"), v, abs(a))
    for n, w in (face or {}).items(): target(n, v, w)
    return v


def part(kind, name, v):
    """clothes, hair, eyes … -> vertices on this body, faces, uv, weights, vertices of the body to hide"""
    p = M + "proxies/%s/%s/%s.json" % (kind, name, name)
    j = json.load(open(p)); B = base()
    ref = np.array(j["ref_vIdxs"]); w = np.array(j["weights"]); off = np.array(j["offsets"])
    pv = (v[ref] * w[:, :, None]).sum(1) + off
    pw = (B[7][ref] * np.clip(w, 0, 1)[:, :, None]).sum(1); pw /= np.maximum(pw.sum(1, keepdims=True), 1e-9)
    q, inv = np.unique(np.round(pv, 3), axis=0, return_inverse=True); inv = inv.ravel(); n_ = np.bincount(inv, minlength=len(q))      # points lying on each other move together: no slits at the seams
    if n_.max() > 1: m_ = np.zeros((len(q), pw.shape[1])); np.add.at(m_, inv, pw); pw = (m_ / n_[:, None])[inv]
    uv = np.array(j["uvs"][0]).reshape(-1, 2); f, ft = [], []
    a = j["faces"]; i = 0
    while i < len(a):
        t = a[i]; i += 1; n = 4 if t & 1 else 3
        vi = a[i:i + n]; i += n
        if t & 2: i += 1
        ui = a[i:i + n] if t & 8 else [0] * n; i += n if t & 8 else 0
        assert not t & ~11, t
        f.append(vi); ft.append(ui)
    hide = np.array(j["metadata"].get("deleteVerts") or [], bool)
    return dict(v=pv, f=f, uv=uv, ft=ft, w=pw, hide=hide, tex=os.path.dirname(p) + "/textures/", mats=j["materials"])


# ---------------------------------------------------------------- skeleton
def rot(axis, deg):
    a = np.array(axis, float); a /= np.linalg.norm(a); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, q = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - q * s, x * q * (1 - c) + y * s], [y * x * (1 - c) + q * s, c + y * y * (1 - c), y * q * (1 - c) - x * s],
                     [q * x * (1 - c) - y * s, q * y * (1 - c) + x * s, c + q * q * (1 - c)]])


def unit(a): return a / max(np.linalg.norm(a), 1e-9)


def arc(a, b):
    a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-6 else rot(c, math.degrees(math.atan2(s, a @ b)))


def frame(d, n):  # columns: direction, normal, side
    d = unit(d); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)


class Body:
    def __init__(s, v):
        s.B = base(); s.v = v; s.vz = z(v); g = s.B[4]; s.rig, s.order = s.B[5], s.B[6]
        s.j = {n: s.vz[g[s.rig[n]["head"]["cube_name"]]].mean(0) if s.rig[n]["head"].get("cube_name") in g else np.array(s.rig[n]["head"]["default_position"]) for n in s.order}
        s.tail = {n: s.vz[g[s.rig[n]["tail"]["cube_name"]]].mean(0) if s.rig[n]["tail"].get("cube_name") in g else np.array(s.rig[n]["tail"]["default_position"]) for n in s.order}
        s.Q = {n: np.eye(3) for n in s.order}; s.move = np.zeros(3); s.solve()

    def solve(s):
        s.R, s.P = {}, {}
        for n in s.order:
            p = s.rig[n]["parent"]
            if not p: s.R[n] = s.Q[n]; s.P[n] = s.j[n] + s.move
            else: s.R[n] = s.R[p] @ s.Q[n]; s.P[n] = s.P[p] + s.R[p] @ (s.j[n] - s.j[p])

    def world(s, n, R):  # give a bone a direction in the room
        s.Q[n] = s.R[s.rig[n]["parent"]].T @ R; s.solve()

    def arm(s, side, wrist, pole, palm, fingers, curl=18, twist=.5):
        """hand to a point (room), elbow towards pole, palm = where the palm looks, fingers = where the fingers point"""
        u, l, h = "upperarm_" + side, "lowerarm_" + side, "hand_" + side
        S = s.P[u]; W = np.array(wrist, float); a = np.linalg.norm(s.j[l] - s.j[u]); b = np.linalg.norm(s.j[h] - s.j[l])
        d = W - S; L = min(np.linalg.norm(d), (a + b) * .995); d = unit(d); W = S + d * L
        x = (a * a - b * b + L * L) / (2 * L); hgt = math.sqrt(max(a * a - x * x, 0)); pl = np.array(pole, float) - S; pl = unit(pl - d * (pl @ d))
        E = S + d * x + pl * hgt
        ru, rl = s.j[l] - s.j[u], s.j[h] - s.j[l]
        # bend plane decides the turning of the upper arm
        n0 = np.cross(ru, rl); n1 = np.cross(E - S, W - E)
        if np.linalg.norm(n0) > 1e-4 and np.linalg.norm(n1) > 1e-4:
            s.world(u, frame(E - S, n1) @ frame(ru, n0).T); s.world(l, frame(W - E, n1) @ frame(rl, n0).T)
        else: s.world(u, arc(ru, E - S)); s.world(l, arc(rl, W - E))
        m, i_, p_ = s.j["middle_01_" + side], s.j["index_01_" + side], s.j["pinky_01_" + side]
        n = np.cross(i_ - s.j[h], p_ - s.j[h]) * (1 if side == "r" else -1)      # points out of the palm
        H = frame(np.array(fingers, float), np.array(palm, float)) @ frame(m - s.j[h], n).T
        # part of the turning of the hand happens in the forearm
        rel = s.R[l].T @ H; ax = unit(rl); q = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]); w4 = 1 + np.trace(rel)
        ang = 2 * math.atan2(q @ ax, w4); ang = (ang + math.pi) % (2 * math.pi) - math.pi
        s.Q[l] = s.Q[l] @ rot(ax, math.degrees(ang) * twist); s.solve(); s.world(h, H)
        c = curl if isinstance(curl, (list, tuple)) else [curl] * 5
        for k, f in enumerate(("index", "middle", "ring", "pinky")):
            for t in (1, 2, 3):
                bn = "%s_0%d_%s" % (f, t, side); fd = s.tail[bn] - s.j[bn]
                s.Q[bn] = rot(np.cross(fd, n), c[k] * (1 if t > 1 else .8))
        s.solve()

    def skin(s, v, w):
        out = np.zeros_like(v)
        for i, n in enumerate(s.order):
            k = w[:, i]
            m = k > 1e-4
            if m.any(): out[m] += k[m, None] * ((v[m] - s.j[n]) @ s.R[n].T + s.P[n])
        return out


def sit(b, seat=.47, lean=6, turn=0, head=(0, 0, 0), knees=8):
    """on a chair at the origin, looking along -y"""
    for a in "lr":
        k = 1 if a == "l" else -1
        b.Q["thigh_" + a] = rot((0, 0, 1), k * knees) @ rot((1, 0, 0), -86)
        b.Q["calf_" + a] = rot((1, 0, 0), 84)
    b.Q["spine_01"] = rot((1, 0, 0), lean * .5); b.Q["spine_02"] = rot((0, 0, 1), turn * .4) @ rot((1, 0, 0), lean * .3); b.Q["spine_03"] = rot((0, 0, 1), turn * .6) @ rot((1, 0, 0), lean * .2)
    b.Q["neck_01"] = rot((0, 0, 1), head[0] * .4) @ rot((1, 0, 0), head[1] * .4 - lean * .4); b.Q["head"] = rot((0, 0, 1), head[0] * .6) @ rot((1, 0, 0), head[1] * .6 - lean * .3) @ rot((0, 1, 0), head[2])
    b.solve(); b.move = np.array([0, 0, seat + .085]) - b.P["pelvis"]; b.solve()
