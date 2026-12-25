"""clothes: parts of the free garments (split at their pattern pieces), cloth simulation from the resting pose into the pose, fabric coordinates in metres"""
from kit import *
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as _cc
from scipy.spatial.transform import Rotation as Ro


def pieces(p):
    """number of the pattern piece (UV island) of every face"""
    e = np.array([(x[i], x[(i + 1) % len(x)]) for x in p["ft"] for i in range(len(x))]); q, inv = np.unique(np.round(p["uv"], 5), axis=0, return_inverse=True); inv = inv.ravel(); e = inv[e]
    k, l = _cc(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(q),) * 2)); l = l[inv]; return np.array([l[t[0]] for t in p["ft"]])


class Garment:
    """resting mesh: V (n,3) metres, F faces, FT uv ids, UV, W weights to the skeleton, piece per face"""
    def __init__(s, V, F, UV=None, FT=None, W=None, piece=None, name="g", hide=None):
        s.V = np.asarray(V, float); s.F = [list(f) for f in F]; s.UV = np.zeros((1, 2)) if UV is None else np.asarray(UV, float); s.FT = [[0] * len(f) for f in F] if FT is None else [list(f) for f in FT]; s.W = W; s.piece = np.zeros(len(s.F), int) if piece is None else np.asarray(piece); s.name = name; s.hide = hide; s.X = None

    def keep(s, m):
        """only the faces of mask m"""
        ids = np.unique([i for f, k in zip(s.F, m) if k for i in f]); mp = -np.ones(len(s.V), int); mp[ids] = np.arange(len(ids)); g = Garment(s.V[ids], [[mp[i] for i in f] for f, k in zip(s.F, m) if k], s.UV, [t for t, k in zip(s.FT, m) if k], None if s.W is None else s.W[ids], s.piece[m], s.name, s.hide); 
        if s.X is not None: g.X = s.X[ids]
        return g

    def weld(s, d=5):
        q, inv = np.unique(np.round(s.V, d), axis=0, return_inverse=True); inv = inv.ravel(); first = np.zeros(len(q), int); first[inv[::-1]] = np.arange(len(inv))[::-1]; F, T, P = [], [], []
        for f, t, p in zip(s.F, s.FT, s.piece):
            g = [int(inv[i]) for i in f]; k = [i for i in range(len(g)) if g[i] != g[i - 1]]
            if len(k) > 2 and len(set(g[i] for i in k)) == len(k): F.append([g[i] for i in k]); T.append([t[i] for i in k]); P.append(p)
        h = Garment(s.V[first], F, s.UV, T, None if s.W is None else s.W[first], P, s.name, s.hide); h.X = None if s.X is None else s.X[first]; return h

    def normals(s, X=None):
        X = s.V if X is None else X; N = np.zeros_like(X)
        for k in (3, 4):
            f = np.array([x for x in s.F if len(x) == k])
            if len(f): 
                n = np.cross(X[f[:, 2]] - X[f[:, 0]], X[f[:, -1]] - X[f[:, 1]]) if k == 4 else np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]])
                for i in range(k): np.add.at(N, f[:, i], n)
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def garment(name, body, drop=()):
    p = part("clothes", name, body.v); g = Garment(z(p["v"]), p["f"], p["uv"], p["ft"], p["w"], pieces(p), name, p["hide"] if len(p["hide"]) == len(body.v) else None); m = ~np.isin(g.piece, list(drop)); return g.keep(m) if len(drop) else g


def weights_from(body, V, k=6, power=2):
    """skin weights of the nearest places of the body"""
    ids = body.B[4]["body"]; D, I = cKDTree(body.vz[ids]).query(V, k=k); w = 1 / np.maximum(D, 1e-4) ** power; w /= w.sum(1, keepdims=True); W = (body.B[7][ids[I]] * w[..., None]).sum(1); return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def push_out(body, V, d, only=None):
    """points at least d outside of the resting body"""
    ids = body.B[4]["body"]; X = body.vz[ids]; f4 = np.array(body.B[2]); N = np.zeros_like(body.vz); nn = np.cross(body.vz[f4[:, 2]] - body.vz[f4[:, 0]], body.vz[f4[:, 3]] - body.vz[f4[:, 1]]); [np.add.at(N, f4[:, i], nn) for i in range(4)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); N = N[ids]; T_ = cKDTree(X); V = V.copy()
    for _ in range(4):
        D, i = T_.query(V, k=4); g = ((V[:, None] - X[i]) * N[i]).sum(2); j = g.argmin(1); need = d - g[np.arange(len(V)), j]; m = (need > 0) & (D[:, 0] < .09); V[m] += N[i[m, j[m]]] * need[m][:, None]
    return V


def poses(body, K):
    """skeleton between the resting pose and the present one"""
    Q1 = {n: body.Q[n].copy() for n in body.order}; mv = body.move.copy(); R = []
    for t in np.linspace(0, 1, K + 1):
        for n in body.order: body.Q[n] = Ro.from_rotvec(Ro.from_matrix(Q1[n]).as_rotvec() * t).as_matrix()
        body.move = mv * t; body.solve(); R.append(({n: body.R[n].copy() for n in body.order}, {n: body.P[n].copy() for n in body.order}))
    for n in body.order: body.Q[n] = Q1[n]
    body.move = mv; body.solve(); return R


def skin_at(body, pose, V, W):
    out = np.zeros_like(V)
    for i, n in enumerate(body.order):
        k = W[:, i]; m = k > 1e-4
        if m.any(): out[m] += k[m, None] * ((V[m] - body.j[n]) @ pose[0][n].T + pose[1][n])
    return out


def simulate(body, g, pin, K=8, step=4, settle=16, sub=1, quality=6, mass=.35, tension=25, shear=12, bend=2., damp=8, shrink=-.05, gap=.003, thick=.002, friction=8, selfcol=False, selfgap=.003, gravity=1., body_shrink=.002, air=2., pinstiff=1., tag="", extra=None, wind=None, bodymask=None, hull=False):
    """cloth moves with the arms into the pose; result: g.X (positions of the simulated mesh; mesh is the subdivided one) -> new Garment"""
    key = hashlib.md5(b"".join([np.round(a, 5).astype(np.float32).tobytes() for a in (g.V, pin, body.vz)] + [np.round(body.Q[n], 5).astype(np.float32).tobytes() for n in body.order]) + repr((K, step, settle, sub, quality, mass, tension, shear, bend, damp, shrink, gap, thick, friction, selfcol, selfgap, gravity, body_shrink, air, pinstiff, tag, len(g.F), [e["name"] for e in (extra or [])], hull)).encode()).hexdigest()[:16]
    pth = CACHE + "sim_%s_%s.npz" % (g.name, key)
    if not os.path.exists(pth):
        t0 = time.time(); clear(); B = base(); PS = poses(body, K); bid = B[4]["body"]
        # collider: the body, a little thinner, coarse is enough
        N = np.zeros_like(body.vz); f4 = np.array(B[2]); nn = np.cross(body.vz[f4[:, 2]] - body.vz[f4[:, 0]], body.vz[f4[:, 3]] - body.vz[f4[:, 1]]); [np.add.at(N, f4[:, i], nn) for i in range(4)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); bz = body.vz - N * body_shrink
        F_ = [f for f in B[2] if bz[f[0]][2] > body.P["pelvis"][2] - .45] if bodymask is None else [f for f in B[2] if bodymask[f].all()]
        if hull:                                                                        # smooth closed head instead of eyes, lips, nostrils
            from scipy.spatial import ConvexHull
            hw = B[7][:, body.order.index("head")]; bd = np.zeros(len(hw), bool); bd[bid] = True; HV = body.vz[(hw > .5) & bd]; hh = ConvexHull(HV); c_ = HV.mean(0); nu_, nv_ = 48, 30; th_ = np.linspace(.02, math.pi - .02, nv_); ph_ = np.linspace(0, 2 * math.pi, nu_, endpoint=False); D_ = np.array([(math.sin(a_) * math.cos(b_), math.sin(a_) * math.sin(b_), math.cos(a_)) for a_ in th_ for b_ in ph_]); den = D_ @ hh.equations[:, :3].T; num = -(hh.equations[:, 3] + hh.equations[:, :3] @ c_); tt = np.where(den > 1e-6, num[None] / np.maximum(den, 1e-6), 1e9).min(1); HP = c_ + D_ * (tt * 1.02 + .002)[:, None]
            HF = [[i * nu_ + k, (i + 1) * nu_ + k, (i + 1) * nu_ + (k + 1) % nu_, i * nu_ + (k + 1) % nu_] for i in range(nv_ - 1) for k in range(nu_)] + [list(reversed(range(nu_)))[::-1], [(nv_ - 1) * nu_ + k for k in range(nu_)][::-1]]; u = np.arange(len(HP))
            Wh = np.zeros((len(u), len(body.order))); Wh[:, body.order.index("head")] = 1; extra = list(extra or []) + [dict(name="hull", V=HP, F=HF, W=Wh)]; F_ = [f for f in F_ if hw[f].max() < .7]
        def moving(name, vs, f):
            o = mesh(name, vs[0], f, smooth=False); o.shape_key_add(name="Basis")
            for i in range(1, len(vs)):
                kb = o.shape_key_add(name="k%d" % i); kb.data.foreach_set("co", np.asarray(vs[i], np.float32).ravel())
                for j, val in ((i - 1, 0.), (i, 1.), (i + 1, 0.)):
                    if 0 <= j < len(vs): kb.value = val; kb.keyframe_insert("value", frame=1 + j * step)
            act = o.data.shape_keys.animation_data.action; fcs = [fc for la in act.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves] if hasattr(act, "layers") else act.fcurves
            for fc in fcs:
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            return o
        bo = moving("body", [skin_at(body, p, bz, B[7]) for p in PS], F_); bo.modifiers.new("col", "COLLISION"); bo.collision.thickness_outer = thick; bo.collision.thickness_inner = .02; bo.collision.cloth_friction = friction
        for e in (extra or []): eo = moving(e["name"], [skin_at(body, p, e["V"], e["W"]) for p in PS], e["F"]); eo.modifiers.new("col", "COLLISION"); eo.collision.thickness_outer = thick; eo.collision.thickness_inner = .02; eo.collision.cloth_friction = friction
        o = moving("cloth", [skin_at(body, p, g.V, g.W) for p in PS], g.F)
        # the uv goes along, so that the subdivided mesh keeps its coordinates and pieces
        me = o.data; uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", g.UV[[i for t in g.FT for i in t]].astype(np.float32).ravel()); me.polygons.foreach_set("material_index", (g.piece % 32767).astype(np.int32)); [me.materials.append(None) for _ in range(int(g.piece.max()) + 1)]
        ra = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); ra.data.foreach_set("vector", g.V.astype(np.float32).ravel()); vg = o.vertex_groups.new(name="pin")
        for i, w in enumerate(pin):
            if w > .004: vg.add([i], float(min(w, 1)), "REPLACE")
        if sub: sd = o.modifiers.new("sd", "SUBSURF"); sd.levels = sd.render_levels = sub; sd.uv_smooth = "NONE"
        cl = o.modifiers.new("cl", "CLOTH"); s = cl.settings; s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = shear; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = damp; s.shear_damping = damp; s.bending_damping = 1.; s.air_damping = air; s.vertex_group_mass = "pin"; s.pin_stiffness = pinstiff; s.shrink_min = shrink; s.effector_weights.gravity = gravity
        c = cl.collision_settings; c.collision_quality = 3; c.distance_min = gap; c.use_self_collision = selfcol; c.self_distance_min = selfgap; S = sc(); END = 1 + K * step + settle; S.frame_start = 1; S.frame_end = END; cl.point_cache.frame_start = 1; cl.point_cache.frame_end = END
        for f in range(1, END + 1): S.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = len(q.vertices); X = np.empty(n * 3, np.float32); q.vertices.foreach_get("co", X); L = np.empty(len(q.loops), np.int32); q.loops.foreach_get("vertex_index", L); st = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("loop_start", st); to = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("loop_total", to); pi = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("material_index", pi)
        u = np.empty(len(q.loops) * 2, np.float32); q.uv_layers[0].data.foreach_get("uv", u); r = np.empty(n * 3, np.float32); q.attributes["rest"].data.foreach_get("vector", r); np.savez(pth, X=X.reshape(-1, 3), L=L, st=st, to=to, pi=pi, u=u.reshape(-1, 2), r=r.reshape(-1, 3)); print("  sim", g.name, n, "verts", END, "frames", round(time.time() - t0, 1), "s", flush=True); clear()
    d = np.load(pth); L, st, to = d["L"], d["st"], d["to"]; F = [L[a:a + b].tolist() for a, b in zip(st, to)]; FT = [list(range(a, a + b)) for a, b in zip(st, to)]; h = Garment(d["r"], F, d["u"], FT, None, d["pi"], g.name, g.hide); h.X = d["X"].astype(float); return h


# ------------------------------------------------------------------ building the visible mesh
def fabric(g, along):
    """fabric coordinates in metres per pattern piece: t runs along the direction along(rest points), s across"""
    UV = g.UV.copy()
    for p in np.unique(g.piece):
        fs = np.where(g.piece == p)[0]; u = np.array([i for f in fs for i in g.FT[f]]); v = np.array([i for f in fs for i in g.F[f]]); a = along(g.V[v], p); A = np.c_[g.UV[u], np.ones(len(u))]; c = np.linalg.lstsq(A, a, rcond=None)[0][:2]; k = np.linalg.norm(c)
        if k < 1e-6: continue
        d = c / k; e = np.array([d[1], -d[0]]); UV[u] = np.stack([g.UV[u] @ e * k, g.UV[u] @ d * k], 1)
    return UV


def build(g, mats, uv=None, sub=1, name=None, solid=0., offset=-1., X=None, autosmooth=False, skip=()):
    """mats: piece -> material (or function)"""
    UV = g.UV if uv is None else uv; X = g.X if X is None else X; X = g.V if X is None else X; k = [i for i in range(len(g.F)) if g.piece[i] not in skip]; F = [g.F[i] for i in k]; o = mesh(name or g.name, X, F, UV, [g.FT[i] for i in k]); me = o.data; ps = np.unique(g.piece[k]); M_ = []; ix = {}
    for p in ps:
        m = mats(p) if callable(mats) else mats.get(p, mats.get("*"))
        if m not in M_: M_.append(m)
        ix[p] = M_.index(m)
    [me.materials.append(m) for m in M_]; me.polygons.foreach_set("material_index", np.array([ix[g.piece[i]] for i in k], np.int32))
    ra = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); ra.data.foreach_set("vector", g.V.astype(np.float32).ravel())
    if len(X): import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS"); bm.to_mesh(me); bm.free()
    if solid: m = o.modifiers.new("so", "SOLIDIFY"); m.thickness = solid; m.offset = offset; m.use_rim = True; m.use_even_offset = False
    if sub: m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub; m.uv_smooth = "NONE"
    return o


def shell(g, mat_, th=.0024, inner=None, sub=1, name="shell", edge=True):
    """cloth with thickness: outer side with mat_, inner side with another material, closed rim"""
    h = g.weld(6) if False else g; X = h.X if h.X is not None else h.V; N = h.normals(X); n = len(X); V = np.vstack([X + N * th / 2, X - N * th / 2]); F = [list(f) for f in h.F] + [[i + n for i in reversed(f)] for f in h.F]; FT = [list(t) for t in h.FT] + [list(reversed(t)) for t in h.FT]; mi = [0] * len(h.F) + [1] * len(h.F); e = {}
    for f, t in zip(h.F, h.FT):
        for i in range(len(f)): a, b = f[i], f[(i + 1) % len(f)]; k = (min(a, b), max(a, b)); e.setdefault(k, []).append((a, b, t[i], t[(i + 1) % len(f)]))
    for k, l in e.items():
        if len(l) == 1: a, b, ta, tb = l[0]; F.append([b, a, a + n, b + n]); FT.append([tb, ta, ta, tb]); mi.append(0)
    o = mesh(name, V, F, h.UV, FT); me = o.data; me.materials.append(mat_); me.materials.append(inner or mat_); me.polygons.foreach_set("material_index", np.array(mi, np.int32)); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS"); bm.to_mesh(me); bm.free()
    if sub: m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub; m.uv_smooth = "NONE"
    return o


def cut(g, fn, X=None):
    """clip a mesh exactly at fn(rest) = 0 (keeps fn > 0); all values are interpolated -> clean edges independent of the mesh"""
    T, U = tri(g.F, g.FT); P = np.repeat(g.piece, [len(f) - 2 for f in g.F]); val = fn(g.V); V = [g.V]; XX = g.X if X is None else X; Xs = [XX]; n = len(g.V); nu = len(g.UV); UVs = [g.UV]; E = {}; Ev, Ex, Eu = [], [], []; F, FT, pc = [], [], []; EU = {}
    s = val[T] > 0; full = s.all(1); 
    for t, u, p in zip(T[full], U[full], P[full]): F.append(list(t)); FT.append(list(u)); pc.append(p)
    def edge(a, b, ua, ub):
        k = (min(a, b), max(a, b)); w = val[a] / (val[a] - val[b])
        if k not in E: E[k] = n + len(Ev); Ev.append(g.V[a] * (1 - w) + g.V[b] * w); Ex.append(XX[a] * (1 - w) + XX[b] * w)
        ku = (min(ua, ub), max(ua, ub), k)
        if ku not in EU: EU[ku] = nu + len(Eu); Eu.append(g.UV[ua] * (1 - w) + g.UV[ub] * w)
        return E[k], EU[ku]
    for t, u, p in zip(T[s.any(1) & ~full], U[s.any(1) & ~full], P[s.any(1) & ~full]):
        q, r = [], []
        for i in range(3):
            a, b, ua, ub = t[i], t[(i + 1) % 3], u[i], u[(i + 1) % 3]
            if val[a] > 0: q.append(int(a)); r.append(int(ua))
            if (val[a] > 0) != (val[b] > 0): e, eu = edge(a, b, ua, ub); q.append(e); r.append(eu)
        if len(q) > 2: F.append(q); FT.append(r); pc.append(p)
    V = np.vstack([g.V] + ([np.array(Ev)] if Ev else [])); X_ = np.vstack([XX] + ([np.array(Ex)] if Ex else [])); UV = np.vstack([g.UV] + ([np.array(Eu)] if Eu else [])); h = Garment(V, F, UV, FT, None, pc, g.name + "_cut", None); h.X = X_; return h.keep(np.ones(len(F), bool))


def smooth_mesh(g, it=5, lam=.5, keep_edge=True):
    """relax the points (inner points only)"""
    n = len(g.V); e = np.array([(f[i], f[(i + 1) % len(f)]) for f in g.F for i in range(len(f))]); e2 = np.sort(e, 1); u, c = np.unique(e2, axis=0, return_counts=True); bd = np.zeros(n, bool); bd[u[c == 1].ravel()] = True; A = sp.coo_matrix((np.ones(len(u) * 2), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 0]])), shape=(n, n)).tocsr(); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); X = g.X.copy()
    for _ in range(it): Y = A @ X / d[:, None]; X = np.where((bd & keep_edge)[:, None], X, X + lam * (Y - X))
    g.X = X; return g
