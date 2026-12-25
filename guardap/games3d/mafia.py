from room import *
import time
A, BL = .64, 1.62      # half width / half length of the table
# who sits where: x, y, turn, person, looks (head turn)
SEATS = [("don", 0, 2.06, 0), ("lady", -.70, 1.80, 34), ("omar", .70, 1.80, -34),
         ("kofi", -1.03, .93, 66), ("mei", 1.03, .93, -66), ("sam", -1.05, .02, 68), ("nora", 1.05, .02, -68), ("li", -1.03, -.89, 70), ("amara", 1.03, -.89, -70)]


def build(cast=True, empty=(), skip=(), night=False, awake=()):
    lea = leather("lea", (.085, .012, .016)); wd = wood("wd", (.020, .008, .005), (.055, .022, .012), 5); brass = mat("brass", (.72, .46, .18), .25, 1.)
    top = wood("top", (.028, .010, .006), (.10, .038, .018), 2.2, .2, .8, (6, 1.2, 1)); felt = cloth("felt", (.115, .010, .018)); dark = mat("dark", (.01, .006, .005), .5)
    o = sup(A, BL)
    loft("rim", o, [(.03, .70), (.0, .715), (-.012, .735), (-.012, .752), (.0, .768), (.022, .775), (.12, .775), (.125, .770)], top)
    loft("line", inset(o, .117), [(0, .7755), (.0, .7768), (.008, .7768), (.008, .7755)], brass, cap=False)
    loft("felt", inset(o, .124), [(0, .7735), (.006, .7752)], felt)
    loft("ring", sup(.30, .30, 2, 120), [(0, .7753), (0, .7760), (.006, .7760), (.006, .7753)], brass, cap=False)
    loft("skirt", inset(o, .10), [(0, .70), (.02, .60), (.10, .56)], wd); loft("foot", sup(.30, .95), [(0, .58), (0, .06), (-.08, .0)], wd)
    # floor, carpet, wall
    fl = wood("floor", (.016, .009, .006), (.045, .024, .014), 1.6, .35, .3, (9, .8, 1)); mesh("floor", [(-6, -7, 0), (6, -7, 0), (6, 5, 0), (-6, 5, 0)], [(0, 1, 2, 3)], mat=fl, smooth=False)
    rug = cloth("rug", (.060, .010, .014), .5, 260); loft("rug", sup(1.85, 2.75, 2.4), [(0, .001), (0, .010), (.01, .014)], rug); gold = cloth("rugline", (.30, .17, .06), .5, 260); loft("rl", sup(1.70, 2.60, 2.4), [(0, .0145), (.0, .0155), (.035, .0155), (.035, .0145)], gold, cap=False)
    wall = wood("wall", (.014, .007, .005), (.040, .019, .011), 2.2, .4, .25, (5, 5, .7)); mesh("wall", [(-6, 3.7, 0), (6, 3.7, 0), (6, 3.7, 4), (-6, 3.7, 4)], [(0, 1, 2, 3)], mat=wall, smooth=False)
    for i in range(-4, 5): rbox("panel", (.78, .04, 1.9), (i * .92, 3.67, 1.35), wall, .012, 2); rbox("panel2", (.60, .05, 1.70), (i * .92, 3.655, 1.35), wall, .03, 3)
    for s in (-1, 1):
        x = s * .92 * 1.0
        rbox("sc", (.05, .06, .20), (x, 3.60, 1.72), brass, .012); sh = mat("shade", (1, .8, .55), .6, emit=(1, .62, .30, 9)); c = loft("shade", sup(.085, .085, 2, 40), [(0, 1.70), (.03, 1.94)], sh, cap=False); c.location = (x, 3.50, 0)
        light("POINT", (x, 3.42, 1.86), (x, 3, 0), 9, (1, .62, .32), .08)
    # cards and number plates
    from PIL import Image, ImageDraw
    N = 256; im = Image.new("RGB", (N, int(N * 1.5)), (120, 12, 24)); d = ImageDraw.Draw(im); d.rounded_rectangle((12, 12, N - 13, int(N * 1.5) - 13), 18, outline=(226, 186, 120), width=5)
    for i in range(-12, 30): d.line((i * 22, 24, i * 22 + 360, 384), fill=(150, 26, 40), width=3); d.line((i * 22 + 360, 24, i * 22, 384), fill=(150, 26, 40), width=3)
    d.rounded_rectangle((12, 12, N - 13, int(N * 1.5) - 13), 18, outline=(226, 186, 120), width=5); d.ellipse((N / 2 - 46, 192 - 46, N / 2 + 46, 192 + 46), fill=(120, 12, 24), outline=(226, 186, 120), width=5); im.save(D + "tex/cardback.png")
    cb = mat("cb", tex=D + "tex/cardback.png", rough=.35, coat=.4); n, l = cb.node_tree.nodes, cb.node_tree.links; tc = n.new("ShaderNodeTexCoord"); ti = [x for x in n if x.type == "TEX_IMAGE"][0]; l.new(tc.outputs["Generated"], ti.inputs["Vector"])
    pl = mat("plate", (.60, .38, .15), .3, 1.); ink = mat("ink", (.01, .008, .008), .5)
    for k, (who, x, y, yaw) in enumerate(SEATS):
        chair((x, y, 0), yaw, lea, wd, brass)
        r = math.radians(yaw); fx, fy = math.sin(r), -math.cos(r)       # forward
        px, py = x + fx * .60, y + fy * .60
        card((px + fx * .13 + math.cos(r) * .0, py + fy * .13 + math.sin(r) * .0, .779), yaw + 6, cb, None, .118, .177)
        if cast and who not in skip:
            q = C[who] if not night or who in awake else asleep(C[who], k)
            person(dict(q, wear=q["wear"] + SHOES), (x, y, 0), yaw, who)
    return SEATS


def lights(speaker=None, night=False, pick=None):
    if night:
        light("AREA", (0, .45, 3.0), (0, .45, 0), 40, (.35, .50, 1), 1.6); light("AREA", (0, -4.2, 2.6), (0, .5, 1.0), 66, (.42, .55, 1), 3.0)
        light("AREA", (-3.4, 2.2, 2.4), (-.4, .4, 1.0), 90, (.16, .28, 1), 1.2); light("AREA", (3.4, 2.2, 2.4), (.4, .4, 1.0), 90, (.16, .28, 1), 1.2)
        for who in (pick or ()):
            k = [x for x in SEATS if x[0] == who][0]; light("SPOT", (k[1] * .55, k[2] - .9, 3.0), (k[1] * .93, k[2] - .06, 1.0), 230, (1, .06, .05), .10, 24, .7)
        return
    light("AREA", (0, .45, 2.9), (0, .45, 0), 80, (1, .80, .58), 1.1)                      # lamp over the table
    light("AREA", (0, -4.2, 2.2), (0, .5, 1.0), 95, (1, .90, .82), 3.0)                    # soft from the front, so that faces are readable
    light("AREA", (-3.6, 2.4, 2.3), (-.4, .4, 1.0), 95, (1, .10, .10), 1.2); light("AREA", (3.6, 2.4, 2.3), (.4, .4, 1.0), 95, (1, .10, .10), 1.2)
    if speaker:
        k = [x for x in SEATS if x[0] == speaker][0]; light("SPOT", (k[1] * .5, k[2] - 1.0, 3.1), (k[1] * .96, k[2], 1.05), 210, (1, .84, .60), .12, 20, .8)


def points():
    from bpy_extras.object_utils import world_to_camera_view as W
    from mathutils import Vector
    s = bpy.context.scene; bpy.context.view_layer.update(); f = lambda *p: [round(x, 4) for x in (lambda q: (q.x, 1 - q.y))(W(s, s.camera, Vector(p)))]
    r = {}
    for who, x, y, yaw in SEATS:
        a = math.radians(yaw); fx, fy = math.sin(a), -math.cos(a); r[who] = dict(head=f(x + fx * .10, y + fy * .10, 1.40), chest=f(x + fx * .12, y + fy * .12, 1.0), card=f(x + fx * .73, y + fy * .73, .78), chair=f(x - fx * .25, y - fy * .25, 1.12))
    r["_table"] = [f(0, y, .776) for y in (-1.6, -.8, 0, .8, 1.6)]; r["_w"] = [f(-A, 0, .776), f(A, 0, .776)]; return r


if __name__ == "__main__":
    import sys, json
    mode, w, h, sm, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; t = time.time(); clear()
    if mode == "day": build(skip=("omar",)); lights("nora")
    else:
        build(skip=("omar",), night=True, awake=("kofi",)); lights(night=True, pick=("nora",))
        k = [x for x in SEATS if x[0] == "kofi"][0]; light("SPOT", (-.35, -.10, 2.5), (k[1] + .06, k[2] - .04, 1.15), 95, (1, .22, .16), .15, 22, .8)
    pitch, dist, look, lens = 36, 7.15, (0, .34, .62), 47; p = math.radians(pitch); camera((0, look[1] - dist * math.cos(p), look[2] + dist * math.sin(p)), look, lens)
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = w, h; json.dump(points(), open(out.replace(".png", ".json"), "w"))
    if mode == "night":
        for m in bpy.data.materials:
            if m.name.startswith("shade"): m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .25
        for l in bpy.data.objects:
            if l.type == "LIGHT" and l.data.type == "POINT": l.data.energy = .15
    render(out, w, h, sm, world=(.02, .018, .02) if mode == "day" else (.010, .016, .04)); print("all", round(time.time() - t, 1))
