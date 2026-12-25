"""Mafia studio for 16 players: long oval desk, 7 places on each side and one at each end, numbers on the desk,
big screen on the wall that shows the close camera. Views: table (whole desk), close WHO (one player from the front)."""
from room import *
from logo import glyph
import json, sys, time
W2, B2 = .50, 2.02            # half width / half length of the desk
STEP, X0 = .545, .86          # distance between two places, distance from the middle line

def nar(side, x=.09, y=-.41): k = 1 if side == "l" else -1; return dict(wrist=(k * x, y, TBL + .028), pole=(k * .62, .12, .28), palm=(0, 0, -1), fingers=(-k * .75, -.65, -.05), curl=16)
def fol(side): k = 1 if side == "l" else -1; return dict(wrist=(-k * .04, -.37 - (.045 if k > 0 else 0), TBL + (.075 if k > 0 else .03)), pole=(k * .60, .02, .45), palm=(0, 0, -1), fingers=(-k * 1, -.12, 0), curl=14)
def talk(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .20, -.42, 1.00), pole=(k * .62, -.05, .52), palm=(-k * .30, -.35, .88), fingers=(k * .10, -.85, .35), curl=[10, 14, 18, 24])
C.update({
 "rosa": dict(sex="female", old=.85, race="caucasian", muscle=.45, weight=.55, height=.45, seed=101, skin="old_caucasian_female", hair="ponytail01", hairtint=(1, 1, 1), hairbright=2.6, hairsat=0, wear=suitw("char"), brow="eyebrow012", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
 "dara": dict(sex="male", old=.12, race="asian", muscle=.55, weight=.42, height=.6, seed=112, skin="young_asian_male", hair="short02", hairbright=.35, wear=suitw("wine"), brow="eyebrow004", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
 "zaki": dict(sex="male", old=.45, race="african", muscle=.62, weight=.62, height=.62, seed=123, skin="middleage_african_male", hair="short01", hairbright=.5, wear=suitw("navy"), brow="eyebrow001", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
 "hana": dict(sex="female", old=.42, race="asian", muscle=.45, weight=.42, height=.48, seed=134, skin="middleage_asian_female", hair="long01", hairbright=.30, wear=suitw("teal"), brow="eyebrow009", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
 "tomas": dict(sex="male", old=.25, race="caucasian", muscle=.5, weight=.5, height=.6, seed=145, skin="young_caucasian_male", hair="short03", hairbright=.55, wear=suitw("grey"), brow="eyebrow003", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
 "ines": dict(sex="female", old=.12, race="caucasian", muscle=.45, weight=.42, height=.5, seed=156, skin="young_caucasian_female", hair="Braid01", hairtint=(.75, .42, .22), wear=suitw("cream"), brow="eyebrow010", eye="green_eye.png", sit=dict(lean=5, head=(0, -8, 0)), arms={}),
})
C["lady"] = dict(C["lady"], hair="ponytail01", hairtint=(.55, .16, .08), hairbright=1.1, hairsat=1.2)
ORDER = ["don", "mei", "zaki", "nora", "tomas", "amara", "li", "ines", "kofi", "hana", "omar", "rosa", "sam", "lady", "karim", "dara"]     # place 1 … 16, clockwise from the far end


def places():
    """(number, x, y, yaw): 1 far end, 2-8 right side down, 9 near end, 10-16 left side up"""
    r = [(1, 0, B2 + .32, 0)]
    for i in range(7): r.append((2 + i, X0, (3 - i) * STEP, -80))
    r.append((9, 0, -B2 - .32, 180))
    for i in range(7): r.append((10 + i, -X0, (i - 3) * STEP, 80))
    return r


def chair16(at, yaw, lea, wd, brass, gold=False):
    e = bpy.data.objects.new("chair", None); bpy.context.scene.collection.objects.link(e); tilt = -.12
    rbox("seat", (.47, .48, .10), (0, .02, .42), lea, .040, parent=e); rbox("frame", (.45, .46, .05), (0, .02, .355), wd, .012, parent=e)
    rbox("back", (.49, .070, .66), (0, .300, .815), brass if gold else wd, .055, rx=tilt, parent=e)
    for i in range(4): x = (i - 1.5) * .110; rbox("roll", (.112, .085, .585 - .012 * abs(i - 1.5)), (x, .262, .815), lea, .046, 5, rx=tilt, parent=e)
    for s in (-1, 1):
        for y in (-.17, .22): rbox("leg", (.035, .035, .335), (s * .185, y, .168), wd, .010, taper=.35, parent=e)
    e.location = at; e.rotation_euler = (0, 0, math.radians(yaw)); return e


def studio16(numbers=True, cards=True):
    top = wood("top", (.030, .011, .006), (.110, .042, .020), 2.0, .34, .25, (7, 1.0, 1)); wd = wood("wd", (.020, .008, .005), (.055, .022, .012), 5); brass = mat("brass", (.78, .50, .19), .24, 1.); lea = leather("lea", (.090, .012, .017))
    led = mat("led", (1, .02, .03), .5, emit=(1, .035, .045, 9)); felt = cloth("felt", (.120, .011, .019)); blk = mat("blk", (.012, .010, .011), .35, coat=.4)
    o = sup(W2, B2, 3.4, 200)
    loft("rim", o, [(.03, .69), (.0, .705), (-.012, .728), (-.012, .752), (.0, .768), (.018, .775), (.245, .775), (.250, .771)], top); fo_ = sup(W2 - .245, B2 - .245, 3.0, 200); loft("line", fo_, [(0, .7755), (0, .7770), (.007, .7770), (.007, .7755)], brass, cap=False)
    loft("felt", inset(fo_, .006), [(0, .7735), (.004, .7750)], felt).data.shade_flat(); loft("led", inset(o, .012), [(0, .688), (0, .700), (.012, .700)], led, cap=False); loft("skirt", inset(o, .05), [(0, .70), (.015, .30), (.05, .02)], blk)
    fl = wood("floor", (.012, .009, .010), (.030, .021, .022), 1.2, .55, 0., (7, .6, 1)); mesh("floor", [(-7, -8, 0), (7, -8, 0), (7, 6, 0), (-7, 6, 0)], [(0, 1, 2, 3)], mat=fl, smooth=False)
    loft("ringled", sup(1.40, 2.92, 3.0, 200), [(0, .002), (0, .010), (.022, .010), (.022, .002)], led, cap=False); rug = cloth("rug", (.050, .010, .014), .5, 260); loft("rug", sup(1.34, 2.86, 3.0, 200), [(0, .001), (0, .008), (.01, .011)], rug)
    # wall and big screen
    wall = mat("wall", (.020, .011, .013), .6); mesh("wall", [(-7, YW + .08, 0), (7, YW + .08, 0), (7, YW + .08, 6), (-7, YW + .08, 6)], [(0, 1, 2, 3)], mat=wall, smooth=False)
    for i in range(-7, 8):
        if abs(i * .5) > SW / 2 + .02: rbox("slat", (.10, .07, 5.6), (i * .5, YW + .03, 2.8), wood("sl", (.020, .009, .006), (.050, .022, .012), 4), .02, 2)
    e = bpy.data.objects.new("bigscreen", None); bpy.context.scene.collection.objects.link(e); scr = mat("scr", (.02, .02, .024), .25, emit=(.10, .03, .04, .5))
    rbox("frame", (SW + .10, SH + .10, .09), (0, 0, -.05), blk, .03, 4, parent=e); rbox("screen", (SW, SH, .02), (0, 0, .0), scr, .008, 2, parent=e); q = loft("sled", rrect_(SW + .12, SH + .12, .05), [(0, -.02), (0, .012), (.016, .012), (.016, -.02)], led, cap=False); q.parent = e
    for sx in (-1, 1): rbox("rod", (.03, .03, 2.4), (sx * SW * .36, SH / 2 + .02, 1.1), blk, .01, 2, parent=e).rotation_euler = (math.radians(-40), 0, 0)
    e.location = (0, YS, ZS); e.rotation_euler = (math.radians(90 - PITCH), 0, 0)
    from PIL import Image, ImageDraw
    cb = mat("cb", tex=D + "tex/cardback.png", rough=.35, coat=.4); n, l = cb.node_tree.nodes, cb.node_tree.links; tc = n.new("ShaderNodeTexCoord"); ti = [x for x in n if x.type == "TEX_IMAGE"][0]; l.new(tc.outputs["Generated"], ti.inputs["Vector"])
    ink = mat("ink", (.018, .010, .010), .4); disc = mat("disc", (.62, .40, .15), .55, .25); r = {}
    for num, x, y, yaw in places():
        a = math.radians(yaw); fx, fy = math.sin(a), -math.cos(a); d = .32 if num in (1, 9) else X0 - W2
        far = .305 if num not in (1, 9) else .36; nx, ny = x + fx * (d + far), y + fy * (d + far)
        if numbers:
            q = lathe_("disc", [(.001, .7752), (.078, .7752), (.082, .779), (.077, .782), (.001, .782)], disc); q.location = (nx, ny, 0); g = glyph(str(num), .118 if num < 10 else .104, ink, .0012, .0006); g.location = (nx, ny, .7832); g.hide_render = NUMS_HTML
        sx, sy = -fy, fx; mx, my = x + fx * (d + .10) + sx * .135, y + fy * (d + .10) + sy * .135; b_ = lathe_("mb", [(.001, .775), (.030, .775), (.030, .782), (.024, .788), (.001, .788)], blk); b_.location = (mx, my, 0)
        from mathutils import Vector
        nk = lathe_("neck", [(.0045, 0), (.0045, .21)], blk, 12); fo = lathe_("foam", [(.001, .205), (.012, .207), (.0185, .220), (.0185, .245), (.012, .260), (.001, .264)], blk, 24); rg = lathe_("ring", [(.0125, .2), (.0135, .2), (.0135, .206), (.0125, .206)], led, 24)
        for o_ in (nk, fo, rg): o_.location = (mx, my, .785); o_.rotation_euler = Vector((-fx * .45 - sx * .25, -fy * .45 - sy * .25, 1)).to_track_quat("Z", "Y").to_euler()
        if cards: card((x + fx * (d + .135) - fy * -.0 - (-fy) * .135, y + fy * (d + .135) - fx * .135, .779), yaw + 5, cb, None, .088, .132)
        r[num] = (nx, ny)
    return dict(lea=lea, wd=wd, brass=brass, led=led, num=r)


def rrect_(w, h, r, k=8):
    from logo import rrect
    return rrect(w, h, r, k)
def lathe_(*a):
    from logo import lathe
    return lathe(*a)


PITCH = 50; NUMS_HTML = False
YW, SW, SH, YS, ZS = 4.3, 3.46, 1.46, 3.20, 1.94          # wall, big screen (width, height, middle)
PAL = {2: ("n", "f"), 3: ("f", "f"), 4: ("n", "c"), 5: ("f", "f"), 6: ("n", "n"), 7: ("f", "f"), 8: ("c", "n"), 10: ("f", "f"), 11: ("n", "n"), 12: ("c", "f"), 13: ("n", "t"), 14: ("f", "f"), 15: ("n", "n"), 16: ("n", "c"), 1: ("n", "n"), 9: ("n", "n")}
def pose(who, num, look=None):
    q = dict(C[who]); f = dict(n=nar, f=fol, c=chin, t=talk); l, r = PAL[num]; q["arms"] = dict(l=f[l]("l"), r=f[r]("r")); s = dict(q.get("sit", {})); s["knees"] = 3; s["lean"] = 5
    if look is not None: s["head"] = look
    q["sit"] = s; q["wear"] = q["wear"] + SHOES; return q


def seat_all(M_, me=9, dead=(), night=False, awake=(), only=None):
    for num, x, y, yaw in places():
        if only and num not in only: continue
        chair16((x, y, 0), yaw, M_["lea"], M_["wd"], M_["brass"], gold=(num == me))
        if num in dead: continue
        side = 0 if num in (1, 9) else (1 if num < 9 else -1); tw = {1: 0, 9: 0}.get(num, side * -16)
        q = pose(ORDER[num - 1], num, (tw, -11 if num != 9 else 2, 0))
        if night and num not in awake: q["sit"] = dict(lean=26, knees=3, head=(8 if num % 2 else -8, 42, 6)); q["arms"] = dict(l=fol("l"), r=fol("r"))
        person(q, (x, y, 0), yaw, "s%d" % num)


def cam_table(pitch, S, look, w=390, h=844, d=15.):
    L = 36 * d * S / h; p = math.radians(pitch); return camera((0, look[1] - d * math.cos(p), look[2] + d * math.sin(p)), look, L)


def pts(M_):
    from bpy_extras.object_utils import world_to_camera_view as V
    from mathutils import Vector
    s = bpy.context.scene; bpy.context.view_layer.update(); f = lambda *p: (lambda q: [round(q.x * 390, 1), round((1 - q.y) * 844, 1)])(V(s, s.camera, Vector(p))); r = {}
    for num, x, y, yaw in places(): a = math.radians(yaw); fx, fy = math.sin(a), -math.cos(a); r[num] = dict(head=f(x + fx * .08, y + fy * .08, 1.27), top=f(x + fx * .08, y + fy * .08, 1.42), chest=f(x + fx * .08, y + fy * .08, .98), num=f(*M_["num"][num], .78), back=f(x - fx * .34, y - fy * .34, .95), who=ORDER[num - 1])
    u_ = math.radians(90 - PITCH); g = lambda x, y: f(x, YS + y * math.cos(u_), ZS + y * math.sin(u_)); r["screen"] = [g(-SW / 2, SH / 2), g(SW / 2, SH / 2), g(-SW / 2, -SH / 2), g(SW / 2, -SH / 2)]; r["mid"] = f(0, 0, .776); return r


def light16(speaker=None, night=False, awake=(), pick=()):
    if night:
        light("AREA", (0, -.2, 3.6), (0, -.2, 0), 60, (.30, .46, 1), 2.0); light("AREA", (0, -4.4, 4.2), (0, .2, 1.0), 95, (.38, .52, 1), 3.0)
        for s in (-1, 1): light("AREA", (s * 3.0, .4, 2.6), (s * .5, 0, 1.0), 60, (.14, .28, 1), 2.2)
        for n, x, y, yaw in places():
            if n in awake: light("SPOT", (x * .55, y - .9, 3.2), (x, y, 1.1), 95, (1, .30, .22), .12, 15, .7)
            if n in pick: light("SPOT", (x * .45, y - .7, 3.2), (x * .95, y, .95), 420, (1, .05, .05), .10, 17, .6)
        return
    light("AREA", (0, -.2, 3.4), (0, -.2, 0), 110, (1, .84, .66), 1.4); light("AREA", (0, 2.2, 3.2), (0, 1.0, .8), 45, (1, .86, .70), 1.2); light("AREA", (0, -4.4, 4.2), (0, .2, 1.0), 200, (1, .93, .87), 3.0)
    for s in (-1, 1): light("AREA", (s * 3.0, .4, 2.6), (s * .5, 0, 1.0), 75, (1, .16, .15), 2.2)
    if speaker:
        k = [p for p in places() if p[0] == speaker][0]; light("SPOT", (k[1] * .35, k[2] - 1.2, 3.4), (k[1], k[2], 1.1), 260, (1, .86, .62), .10, 15, .7)


if __name__ == "__main__":
    t = time.time(); mode, w, h, sm, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; NUMS_HTML = mode in ("table", "night"); clear(); M_ = studio16()
    if mode == "table":
        seat_all(M_, dead=(5, 11)); light16(13); S, ly = [float(x) for x in sys.argv[6:8]]; cam_table(PITCH, S, (0, ly, .5)); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = w, h
        json.dump(pts(M_), open(out.replace(".png", ".json"), "w")); render(out, w, h, sm, world=(.03, .026, .028))
    if mode == "night":
        aw = (9, 3, 14); seat_all(M_, dead=(5, 11), night=True, awake=aw); light16(night=True, awake=aw, pick=(7,)); S, ly = [float(x) for x in sys.argv[6:8]]; cam_table(PITCH, S, (0, ly, .5)); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = w, h
        bpy.data.materials["led"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.05, .16, 1, 1); bpy.data.materials["led"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5
        json.dump(pts(M_), open(out.replace(".png", ".json"), "w")); render(out, w, h, sm, world=(.012, .018, .042), exposure=.55)
    if mode == "close":
        num = int(sys.argv[6]); sd = [n for n in range(1, 17) if (n < 9) == (num < 9) and abs(n - num) < 4 or n in (1,)]; seat_all(M_, dead=(5, 11), only=sd); light16(num); k = [p for p in places() if p[0] == num][0]
        a = math.radians(k[3]); fx, fy = math.sin(a), -math.cos(a); L = (k[1] + fx * .05, k[2] + fy * .05, 1.115); c = camera((k[1] + fx * 2.45 + fy * .50, k[2] + fy * 2.45 - fx * .50, 1.40), L, 62); c.data.dof.use_dof = True; c.data.dof.focus_distance = 2.42; c.data.dof.aperture_fstop = 1.1
        light("AREA", (k[1] + fx * 1.7, k[2] + fy * 1.7 - .5, 2.2), L, 26, (1, .92, .84), .7); render(out, w, h, sm, world=(.03, .026, .028))
    print(mode, round(time.time() - t, 1))
