"""white gloves, black sleeve: the signs people give at the table"""
from top import *


def hand(kind):
    v = shape(muscle=.55, seed=3); b = Body(v); B = base(); n_ = lambda x: b.order.index(x)
    W_ = np.array([0, 0, 1.2])
    if kind in ("up", "down"): f, p_, cu, pole = (-1, 0, .05), (0, -1, 0), [88, 92, 94, 96], (.6, .3, .9)
    if kind == "palm": f, p_, cu, pole = (.02, 0, 1), (0, -1, -.05), [7, 4, 7, 12], (.25, .3, .4)
    if kind == "point": f, p_, cu, pole = (-1, 0, .02), (0, -.25, -1), [2, 88, 92, 94], (.6, .3, .9)
    # a free hand: the arm is only a carrier, so the shoulder is moved to where the forearm should come from
    d = np.array([.52, .06, -.05]) if kind != "palm" else np.array([.03, .05, -.52]); b.move = W_ + d - b.P["upperarm_r"] + b.move; b.solve(); b.arm("r", W_, pole, p_, f, cu, twist=.5)
    def aimb(n, to): cur = b.R[n] @ (b.tail[n] - b.j[n]); b.world(n, arc(cur, to) @ b.R[n])
    if kind in ("up", "down"): aimb("thumb_01_r", (-.10, -.25, 1)); aimb("thumb_02_r", (.06, -.05, 1)); aimb("thumb_03_r", (.16, .02, 1))
    if kind == "point": aimb("thumb_01_r", (-.8, -.5, .3)); aimb("thumb_02_r", (-.8, -.3, -.5)); aimb("thumb_03_r", (-.6, -.1, -.8))
    q = b.skin(b.vz, B[7]); w = B[7]; keep_b = [n_(x) for x in b.order if x.endswith("_r") and x.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]
    hw_ = w[:, keep_b].sum(1); el = b.P["lowerarm_r"]; wr = b.P["hand_r"]; ax = unit(wr - el); along = (q - wr) @ ax
    k = (hw_ > .5) | ((w[:, n_("lowerarm_r")] > .3) & (along > -.075)); f_ = [x for x in B[2] if k[x].all()]
    g = mat("glove", (.80, .775, .73), .78, sheen=.25, spec=.2); nt = g.node_tree; no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 420; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .10; bp.inputs["Distance"].default_value = .001; nt.links.new(no.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    if kind == "down": q = q * (1, 1, -1) + (0, 0, 2.4); wr = wr * (1, 1, -1) + (0, 0, 2.4); ax = ax * (1, 1, -1); f_ = [x[::-1] for x in f_]
    o = mesh("glove", q, f_, mat=g, sub=2); m = o.modifiers.new("d", "DISPLACE"); m.strength = .0022; m.mid_level = 0
    from mathutils import Vector
    rot_ = Vector(-ax).to_track_quat("Z", "Y").to_euler(); add = lambda n, pr, m_: (lambda t: (setattr(t, "location", tuple(wr)), setattr(t, "rotation_euler", rot_)))(lathe_(n, pr, m_))
    shirt = mat("shirt", (.70, .69, .66), .8); slv = cloth("sleeve", (.012, .011, .013), .3, 420); br = mat("brass", (.86, .56, .22), .3, .9)
    add("band", [(.0335, .040), (.0362, .040), (.0372, .046), (.0362, .054), (.0335, .054)], mat("cuffb", (.72, .69, .64), .8)); add("shirt", [(.036, .062), (.0405, .060), (.042, .066), (.043, .10)], shirt); add("sl", [(.040, .080), (.0475, .078), (.0495, .084), (.052, .16), (.060, .42)], slv)
    c = lathe_("link", [(.001, 0), (.0062, 0), (.0066, .002), (.005, .0045), (.001, .005)], br, 32); s_ = Vector((0, -1, 0)); c.location = tuple(np.array(wr) - ax * .071 + np.array([0, -.0412, 0])); c.rotation_euler = s_.to_track_quat("Z", "Y").to_euler()
    return wr


if __name__ == "__main__":
    t = time.time(); sz, sm = int(sys.argv[1]), int(sys.argv[2])
    for kind in sys.argv[3:]:
        clear(); wr = hand(kind); L = {"up": (-.045, 0, 1.235), "down": (-.045, 0, 1.165), "palm": (0, 0, 1.265), "point": (-.07, 0, 1.19)}[kind]
        lamp("AREA", (-.7, -1.2, 2.3), L, 13, (1, .95, .88), .5); lamp("AREA", (.9, .5, 1.9), L, 12, (1, .42, .34), .4); lamp("AREA", (-.9, .5, .7), L, 7, (.7, .82, 1), .5); lamp("AREA", (0, -1.8, 1.1), L, 3, (1, 1, 1), 1.)
        camera((L[0] + .10, -1.6, L[2] + .10), L, 1); bpy.context.scene.camera.data.type = "ORTHO"; bpy.context.scene.camera.data.ortho_scale = .30; render(O + "g_%s.png" % kind, sz, sz, sm, film=True, world=(.16, .15, .155), exposure=.45)
    print("gloves", round(time.time() - t, 1))
