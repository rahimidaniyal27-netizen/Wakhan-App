"""the real tables: chess, ludo, card game"""
from logo import *
from mafia import *
import json


def proj(*pts):
    from bpy_extras.object_utils import world_to_camera_view as W
    from mathutils import Vector
    s = bpy.context.scene; bpy.context.view_layer.update(); return [[round(q.x, 4), round(1 - q.y, 4)] for q in (W(s, s.camera, Vector(p)) for p in pts)]


FEN = "r4rk1/1pp3pp/p1nppnq1/4p3/3PP3/2P1RN1P/PP3PP1/RN1Q2K1"
def chess_scene():
    clear(); bpy.ops.import_scene.gltf(filepath=D + "gltf/Models/ABeautifulGame/glTF/ABeautifulGame.gltf")
    src = {"p": "Pawn_Body_B1", "r": "Castle_B1", "n": "Knight_B1", "b": "Bishop_B1", "q": "Queen_B", "k": "King_B", "P": "Pawn_Body_W1", "R": "Castle_W1", "N": "Knight_W1", "B": "Bishop_W1", "Q": "Queen_W", "K": "King_W"}
    O = bpy.data.objects; use = []
    def dup(o):
        c = o.copy(); bpy.context.scene.collection.objects.link(c)
        for ch in o.children: k = ch.copy(); bpy.context.scene.collection.objects.link(k); k.parent = c; k.matrix_parent_inverse = ch.matrix_parent_inverse.copy(); use.append(k)
        return c
    for r, row in enumerate(FEN.split("/")):
        f = 0
        for ch in row:
            if ch.isdigit(): f += int(ch); continue
            o = dup(O[src[ch]]); o.location = (.21875 - f * .0625, -.21875 + r * .0625, .0168); use.append(o); f += 1
    for o in list(O):
        if o not in use and o.name != "Chessboard": bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        k = 2.05 if "hite" in m.name or m.name.endswith("_W") else 1.45 if "oard" in m.name else 1.0
        if k == 1.0: continue
        n, l = m.node_tree.nodes, m.node_tree.links; b = [x for x in n if x.type == "BSDF_PRINCIPLED"][0]
        if not b.inputs["Base Color"].links: continue
        src_ = b.inputs["Base Color"].links[0].from_socket; h_ = n.new("ShaderNodeHueSaturation"); h_.inputs["Value"].default_value = k; h_.inputs["Saturation"].default_value = .75; l.new(src_, h_.inputs["Color"]); l.new(h_.outputs["Color"], b.inputs["Base Color"])
    print("materials", [m.name for m in bpy.data.materials])
    w = wood("tbl", (.012, .005, .004), (.040, .016, .010), 3, .72, 0., (3, 14, 1)); mesh("tbl", [(-3, -3, -.001), (3, -3, -.001), (3, 3, -.001), (-3, 3, -.001)], [(0, 1, 2, 3)], mat=w, smooth=False)
    light("AREA", (.60, .10, 1.15), (0, 0, 0), 15, (1, .95, .88), .40); light("AREA", (-.9, 1.0, .9), (0, 0, 0), 8, (1, .95, .92), .9); light("AREA", (-.2, -1.2, .7), (0, 0, 0), 5, (1, .55, .48), .7)
    p = math.radians(70); d = 2.6; camera((0, d * math.cos(p) + .05, d * math.sin(p)), (0, .05, 0), 74.4)
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = SZ
    # what can be done now lies on the board itself, under the pieces
    def flat(sqn, col, strength, dot=False):
        f, r = "abcdefgh".index(sqn[0]), 8 - int(sqn[1]); x, y, m = .21875 - f * .0625, -.21875 + r * .0625, mat("mk" + sqn, col, .6, emit=(*col, strength))
        if dot: o = lathe("mk", [(.001, .0004), (.0098, .0004), (.0098, .0010), (.001, .0010)], m, 48); o.location = (x, y, .0172)
        else:
            h = .0305; o = loft("mk", np.array([(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]), [(0, .0174), (0, .0180), (.0036, .0180), (.0036, .0174)], m, cap=False); o.data.shade_flat()
    for q_ in ("d2", "e1", "h2", "h4", "g5"): flat(q_, (.03, .62, .24), 1.5, True)
    flat("f3", (.03, .62, .24), 1.6); flat("g6", (1, .52, .06), 1.3); flat("e5", (1, .03, .04), 1.6)
    sq = {}
    for r in range(8):
        for f in range(8): x, y = .21875 - f * .0625, -.21875 + r * .0625; h = .03125; sq["abcdefgh"[f] + str(8 - r)] = proj((x + h, y - h, .0175), (x - h, y - h, .0175), (x - h, y + h, .0175), (x + h, y + h, .0175))
    return sq


def ludo_scene():
    clear(); COL = {"r": (.60, .010, .018), "g": (.010, .26, .085), "y": (.80, .38, .015), "b": (.012, .085, .46)}
    M_ = {k: lacquer("m" + k, c, .22) for k, c in COL.items()}; S = {k: mat("s" + k, c, .42, coat=.25) for k, c in COL.items()}; cream = mat("cream", (.78, .70, .58), .45, coat=.2); wd = wood("lw", (.030, .012, .007), (.095, .040, .020), 2.4, .25, .7, (1, 7, 1))
    u = .1; c = lambda i: (i - 7) * u
    rbox("frame", (1.70, 1.70, .09), (0, 0, -.052), wd, .035, 6); rbox("bed", (1.52, 1.52, .02), (0, 0, -.008), mat("bed", (.10, .045, .025), .5), .004, 2)
    path = {(6, j) for j in range(15)} | {(7, j) for j in range(15)} | {(8, j) for j in range(15)} | {(i, j) for i in range(15) for j in (6, 7, 8)}
    for i, j in path:
        if 6 <= i <= 8 and 6 <= j <= 8: continue
        k = "r" if i == 7 and 0 < j < 6 else "y" if i == 7 and 8 < j < 14 else "g" if j == 7 and 0 < i < 6 else "b" if j == 7 and 8 < i < 14 else None
        k = {(6, 1): "r", (1, 8): "g", (8, 13): "y", (13, 6): "b"}.get((i, j), k)
        rbox("cell", (.092, .092, .024), (c(i), c(j), .010), S[k] if k else cream, .009, 3)
    for k, (cx, cy) in dict(r=(2.5, 2.5), g=(2.5, 11.5), y=(11.5, 11.5), b=(11.5, 2.5)).items():
        x, y = (cx - 7) * u, (cy - 7) * u; rbox("home", (.585, .585, .03), (x, y, .013), S[k], .03, 5); rbox("yard", (.40, .40, .02), (x, y, .024), cream, .05, 5)
        for a in (-1, 1):
            for b in (-1, 1): q = lathe("pit", [(.001, 0), (.062, 0), (.064, .004), (.060, .008), (.001, .008)], S[k], 48); q.location = (x + a * .095, y + b * .095, .030)
    for k, a in dict(r=((6, 6), (9, 6)), b=((9, 6), (9, 9)), y=((9, 9), (6, 9)), g=((6, 9), (6, 6))).items():
        P = [((p - 7.5) * u, (q - 7.5) * u) for p, q in a] + [(0, 0)]; P = [(x * .97, y * .97) for x, y in P]; mesh("tri", [(x, y, 0) for x, y in P] + [(x, y, .022) for x, y in P], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], mat=S[k], smooth=False)
    star = lathe("hub", [(.001, .02), (.052, .02), (.056, .026), (.050, .034), (.001, .036)], mat("g", GOLD, .22, 1.), 48)
    yard = lambda k, n: dict(r=(-.45, -.45), g=(-.45, .45), y=(.45, .45), b=(.45, -.45))[k] + ([(-.095, -.095), (.095, -.095), (-.095, .095), (.095, .095)][n],)
    def put(k, at, z_=.030): pawn((at[0], at[1], z_), M_[k], .215)
    for k, ns in dict(r=(1, 3), g=(0, 2, 3), y=(1, 2), b=(0, 1, 3)).items():
        for n in ns: a, b, o = yard(k, n); put(k, (a + o[0], b + o[1]), .036)
    for k, (i, j) in (("r", (6, 4)), ("r", (3, 8)), ("g", (8, 10)), ("y", (12, 8)), ("y", (8, 3)), ("b", (9, 6))): put(k, (c(i), c(j)), .022)
    die(.21, lacquer("dr", (.62, .010, .018)), mat("w", (.95, .93, .9), .3), (.0, -1.13, .007), (0, 0, 24))
    w = wood("tbl", (.012, .005, .004), (.040, .016, .010), 1, .72, 0., (3, 14, 1)); mesh("tbl", [(-8, -8, -.098), (8, -8, -.098), (8, 8, -.098), (-8, 8, -.098)], [(0, 1, 2, 3)], mat=w, smooth=False)
    light("AREA", (-1.6, -1.2, 3.2), (0, 0, 0), 84, (1, .93, .82), 1.2); light("AREA", (2.4, -1.6, 2.2), (0, 0, 0), 22, (1, .92, .86), 1.8); light("AREA", (0, 3.4, 1.9), (0, .4, 0), 26, (1, .45, .38), 1.6)
    p = math.radians(60); d = 7.6; camera((0, -d * math.cos(p) - .20, d * math.sin(p)), (0, -.20, 0), 65); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = SZ
    return {"die": proj((0, -1.13, .1)), "corners": proj((-.8, .8, 0), (.8, .8, 0), (.8, -.8, 0), (-.8, -.8, 0))}


def hold(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .085, -.33, .93), pole=(k * .62, -.10, .62), palm=(-k * .9, .25, .1), fingers=(-k * .10, -.40, .9), curl=[36, 40, 44, 48])


def court_scene():
    clear(); lea = leather("lea", (.030, .014, .010)); wd = wood("wd", (.020, .008, .005), (.055, .022, .012), 5); brass = mat("brass", (.72, .46, .18), .25, 1.); top = wood("top", (.028, .010, .006), (.10, .038, .018), 2.2, .2, .8, (6, 1.2, 1))
    felt = cloth("felt", (.008, .075, .042)); o = sup(.60, .92, 2.9)
    loft("rim", o, [(.03, .70), (.0, .715), (-.012, .735), (-.012, .752), (.0, .768), (.022, .775), (.12, .775), (.125, .770)], top); loft("line", inset(o, .117), [(0, .7755), (.0, .7768), (.008, .7768), (.008, .7755)], brass, cap=False); loft("felt", inset(o, .124), [(0, .7735), (.006, .7752)], felt)
    loft("skirt", inset(o, .10), [(0, .70), (.02, .60), (.10, .56)], wd); loft("foot", sup(.30, .30), [(0, .58), (0, .06), (-.08, .0)], wd)
    fl = wood("floor", (.016, .009, .006), (.045, .024, .014), 1.6, .35, .3, (9, .8, 1)); mesh("floor", [(-6, -7, 0), (6, -7, 0), (6, 5, 0), (-6, 5, 0)], [(0, 1, 2, 3)], mat=fl, smooth=False)
    rug = cloth("rug", (.012, .030, .022), .5, 260); loft("rug", sup(1.9, 2.9, 2.4), [(0, .001), (0, .010), (.01, .014)], rug)
    wall = wood("wall", (.014, .007, .005), (.040, .019, .011), 2.2, .4, .25, (5, 5, .7)); mesh("wall", [(-6, 2.9, 0), (6, 2.9, 0), (6, 2.9, 4), (-6, 2.9, 4)], [(0, 1, 2, 3)], mat=wall, smooth=False)
    for i in range(-4, 5): rbox("panel", (.78, .04, 1.9), (i * .92, 2.87, 1.35), wall, .012, 2); rbox("panel2", (.60, .05, 1.70), (i * .92, 2.855, 1.35), wall, .03, 3)
    im = Image.new("RGB", (630, 880), (16, 60, 44)); d = ImageDraw.Draw(im)
    for i in range(-20, 40): d.line((i * 44, 0, i * 44 + 880, 880), fill=(28, 84, 62), width=7); d.line((i * 44 + 880, 0, i * 44, 880), fill=(28, 84, 62), width=7)
    d.rectangle((0, 0, 629, 879), outline=(238, 232, 220), width=34); d.rounded_rectangle((40, 40, 590, 840), 26, outline=(216, 170, 90), width=10); d.ellipse((205, 330, 425, 550), fill=(16, 60, 44), outline=(216, 170, 90), width=12); im.save(D + "tex/back2.png")
    bk = mat("bk", tex=D + "tex/back2.png", rough=.4, coat=.3); side = mat("side", (.88, .85, .78), .5)
    P = [("nora", -.93, .34, 56), ("karim", 0, 1.32, 0), ("li", .93, .34, -56)]
    for who, x, y, yaw in P:
        chair((x, y, 0), yaw, lea, wd, brass); q = dict(C[who]); q["sit"] = dict(lean=4, head=(0, 2, 0)); q["arms"] = dict(l=hold("l"), r=hold("r")); q["wear"] = q["wear"] + SHOES; person(q, (x, y, 0), yaw, who)
        a = math.radians(yaw); e = bpy.data.objects.new("e", None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, 0); e.rotation_euler = (0, 0, a)
        for i in range(7):
            t = math.radians((i - 3) * 9.5); f = slab("h", .072, .102, .006, .0008, bk, side, bk); f.parent = e; g_ = bpy.data.objects.new("g", None); bpy.context.scene.collection.objects.link(g_); g_.parent = e; g_.location = (0, -.385, .955); g_.rotation_euler = (math.radians(74), 0, 0); f.parent = g_
            f.rotation_euler = (0, 0, t); f.location = (-math.sin(t) * .115, math.cos(t) * .115 - .06, i * .0012)
    for (r, s_), (x, y), a in ((("9", "h"), (-.17, .20), 70), (("K", "h"), (.0, .42), 5), (("4", "h"), (.17, .17), -78)):
        f = slab("t", .185, .258, .013, .0016, mat("tc" + r, tex=cardface(r, s_, D + "tex/c_%s%s.png" % (r, s_)), rough=.35, coat=.3), side); f.location = (x, y, .7768); f.rotation_euler = (0, 0, math.radians(a))
    light("AREA", (0, .1, 2.8), (0, .1, 0), 70, (1, .82, .60), .9); light("AREA", (0, -3.4, 2.1), (0, .5, 1.0), 85, (1, .90, .82), 2.6); light("AREA", (-3.0, 2.0, 2.2), (-.4, .4, 1.0), 70, (1, .42, .12), 1.2); light("AREA", (3.0, 2.0, 2.2), (.4, .4, 1.0), 70, (1, .42, .12), 1.2)
    p = math.radians(37); d = 5.7; look = (0, .10, .64); camera((0, look[1] - d * math.cos(p), look[2] + d * math.sin(p)), look, 47); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = SZ
    r = {}
    for who, x, y, yaw in P: r[who] = dict(head=proj((x, y - .05, 1.42))[0], chest=proj((x, y, .95))[0])
    r["mid"] = proj((0, .12, .776), (0, -.75, .776)); return r


if __name__ == "__main__":
    k, w, h, sm, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; SZ = (w, h); t = time.time()
    r = dict(chess=chess_scene, ludo=ludo_scene, court=court_scene)[k](); json.dump(r, open(out.replace(".png", ".json"), "w")); print("built", round(time.time() - t, 1), flush=True)
    render(out, w, h, sm, world=dict(chess=(.05, .045, .05), ludo=(.05, .045, .05), court=(.02, .018, .02))[k], look="AgX - Medium High Contrast"); print(k, round(time.time() - t, 1))
