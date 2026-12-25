"""Mafia, third look: the people themselves.  A long table seen by a long lens from above the lower end; everybody turns the face to the viewer.
Orthographic camera, elevation E: nobody is smaller than the others, so one picture per person fits every place (right side = mirrored).
K stage pixels per metre; pictures are rendered with DENS picture pixels per stage pixel."""
import sys, time, math, json, os
_a = sys.argv; sys.argv = _a[:1]
from mafia16 import *
sys.argv = _a
import scene as _S
E, K, DENS = 37., 220., 3.; O = D + "cine/"
HAT = lambda n, t, b=1.: [dict(n=n, tex="fedora_texture%s.png" % t, rough=.9, bright=b)]
C["karim"] = dict(C["karim"], beard=["Moustache"], hairtint=(.25, .2, .18)); C["zaki"] = dict(C["zaki"], beard=["Full_beard"], hairtint=(.3, .28, .27)); C["omar"] = dict(C["omar"], beard=["Moustache"], hairtint=(1.6, 1.6, 1.6))
C["li"] = dict(C["li"], wear=C["li"]["wear"] + [dict(n="glasses", tex="glasses.png", rough=.2, alpha=True)])
C["tomas"] = dict(C["tomas"], hair="short01", beard=["Full_beard"], hairtint=(1.5, .62, .26), hairbright=1.5)
EX = {0: {}, 1: {"mouth-open": .24, "mouth-corner-puller": .12}, 2: {"mouth-open": .5, "mouth-corner-puller": .15, "eyebrows-left-up": .25, "eyebrows-right-up": .25}, 3: {"eye-left-closure": 1., "eye-right-closure": 1.}}
# nobody looks the same: a little smile, a stern look, a raised brow
MOOD = dict(don=(-.10, 0), mei=(.34, .1), zaki=(.05, 0), nora=(.24, .15), tomas=(.20, 0), amara=(.36, .1), li=(.16, 0), ines=(.30, 0), kofi=(.30, .1), hana=(.22, .1), omar=(.30, 0), rosa=(.26, .1), sam=(.42, .15), lady=(.36, .2), karim=(.10, 0), dara=(.34, 0))
CZ = dict(side=.64, far=.98, me=.72)      # height of the middle of the picture: on the sides down to the shoes
HW_, REACH = .34, .335                 # half width of the table, distance from a person's seat to the edge


def lamp(*a):
    o = light(*a); o.visible_camera = False; o.visible_glossy = False; return o


def lap(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .10, -.30, .70), pole=(k * .60, .10, .45), palm=(0, 0, -1), fingers=(-k * .6, -.7, -.1), curl=20)
def up(kind):
    """a raised hand that nobody else hides: beside the table on the long sides, beside the head at the ends"""
    if kind == "side": return "l", dict(wrist=(.085, -.375, 1.0), pole=(.55, -.28, .55), palm=(-.83, -.56, .22), fingers=(-.06, -.04, 1), curl=[5, 4, 6, 10])
    if kind == "far": return "r", dict(wrist=(-.30, -.20, 1.20), pole=(-.70, .02, .70), palm=(.05, -.98, .20), fingers=(-.05, -.06, 1), curl=[5, 4, 6, 10])
    return "r", dict(wrist=(-.31, -.12, 1.30), pole=(-.72, .02, .75), palm=(.05, -.98, .10), fingers=(-.05, -.04, 1), curl=[5, 4, 6, 10])
def desk(side, x=.10, y=-.40): k = 1 if side == "l" else -1; return dict(wrist=(k * x, y, TBL + .028), pole=(k * .60, .10, .35), palm=(0, 0, -1), fingers=(-k * .8, -.6, -.05), curl=16)


def look(who, k, turn, pitch, roll=0., hand=None, lean=5):
    q = dict(C[who]); q["teeth"] = True; r = q["race"]; q["face"] = dict(q.get("face") or {}, **{"expression/units/%s/%s" % (r, n): w for n, w in dict({"mouth-corner-puller": max(0, MOOD[who][0]), "eyebrows-left-up": MOOD[who][1], "eyebrows-right-up": MOOD[who][1]}, **{a: b + (max(0, MOOD[who][0]) if a == "mouth-corner-puller" else 0) for a, b in EX[k].items()}).items()})
    q["wear"] = q["wear"] + SHOES
    q["arms"] = dict(l=desk("l"), r=desk("r", .11, -.38))
    if hand: a, b = up(hand); q["arms"][a] = b
    q["sit"] = dict(lean=lean, knees=3, head=(turn, pitch, roll)); return q


def cam(cx, cy, cz, w, h):
    """picture of w x h stage pixels around the point (cx, cy, cz)"""
    a = math.radians(E); d = 12.; c = camera((cx, cy - d * math.cos(a), cz + d * math.sin(a)), (cx, cy, cz), 50, ortho=max(w, h) / K); c.data.clip_end = 60; return c


def night_light(side, red):
    """moon from behind the left shoulder; who is awake with the mafia sits in a red light"""
    lamp("AREA", (-.9, 1.3, 2.6), (0, 0, 1.1), 85, (.34, .50, 1), .7); lamp("AREA", (.2, -2.6, 2.8), (0, 0, 1.1), 14 if not red else 7, (.40, .56, 1), 1.4)
    if red: lamp("AREA", (.8 if side < 0 else 0, -1.1, 1.35), (0, 0, 1.1), 34, (1, .07, .06), .5); lamp("AREA", (.1, -1.9, 2.2), (0, 0, 1.12), 16, (1, .34, .28), .6)


def room_light(side):
    """side -1: person on the left, 1: at the far end or seen from behind; warm light comes from the table, red from behind"""
    x = .9 if side < 0 else 0
    lamp("AREA", (x + .1, -.9, 1.55), (0, 0, 1.12), 15, (1, .80, .60), .45); lamp("AREA", (.10, -2.4, 2.9), (0, 0, 1.1), 50, (1, .93, .86), 1.3)
    lamp("AREA", (-1.0 if side < 0 else -.9, .9, 1.9), (0, 0, 1.1), 40, (1, .16, .13), .8); lamp("AREA", (.7, 1.0, 2.3), (0, 0, 1.15), 22, (1, .60, .46), .7)


def one(who, kind="side", k=0, hand=False, w=160, h=310, sm=48, path=None, chair=True, man=True, crop=None, mode="day"):
    clear(); lea = leather("lea", (.115, .012, .018)); wd = wood("wd", (.016, .006, .005), (.040, .014, .010), 4); brass = mat("brass", (.80, .52, .20), .26, 1.)
    yaw = {"side": 56, "far": 0, "me": 180}[kind]
    if chair: chair16((0, 0, 0), yaw, lea, wd, brass, gold=(kind == "me"))
    if man:
        q = look(who, 3 if mode == "asleep" else k, *({"side": (-20, 6, 5), "far": (0, 4, 4), "me": (0, 14, 0)} if mode == "asleep" else {"side": (-34, -33, 0), "far": (0, -33, 0), "me": (0, 4, 0)})[kind], hand=kind if hand else None, lean=9 if mode == "asleep" else 5); person(q, (0, 0, 0), yaw, "s")
    # what lies under the table top is hidden
    if kind == "side": e = [(REACH, -4, .772), (6, -4, .772), (6, 6, .772), (REACH, 6, .772)]
    elif kind == "far": e = [(-.34, -REACH, .772), (.34, -REACH, .772), (.34, -6, .772), (-.34, -6, .772)]
    if kind != "me": o = mesh("hold", e, [(0, 1, 2, 3)], mat=mat("ho"), smooth=False); o.is_holdout = True
    if man and path is None and mode == "day" and not hand:
        e = [o for o in bpy.context.scene.objects if o.name.startswith("sHighPolyEyes")][0]; bpy.context.view_layer.update(); p_ = np.array([v.co[:] for v in e.data.vertices]).mean(0); c_ = (.10 if kind == "side" else 0, 0, CZ[kind]); a_ = math.radians(E)
        with open(O + "eyes.txt", "a") as fh: fh.write("%s %s %d %.1f %.1f\n" % (kind, who, k, w / 2 + (p_[0] - c_[0]) * K, h / 2 - ((p_[1] - c_[1]) * math.sin(a_) + (p_[2] - c_[2]) * math.cos(a_)) * K))
    (room_light if mode == "day" else lambda s_: night_light(s_, mode == "red"))(-1 if kind == "side" else 1); cam(.10 if kind == "side" else 0, 0, CZ[kind], w, h)
    if crop: os.environ["CROP"] = ",".join(str(x) for x in crop)
    else: os.environ.pop("CROP", None)
    render(path or O + "%s_%s_%d%s.png" % (kind, who, k, "h" if hand else {"day": "", "asleep": "n", "red": "r"}[mode]), round(w * DENS), round(h * DENS), sm, film=True, world=(.045, .038, .042) if mode == "day" else (.010, .015, .034), exposure=0.)


if __name__ == "__main__":
    t = time.time(); mode = sys.argv[1]
    if mode == "one":      # who:kind:frame:what   what = nothing, h (hand up), n (asleep at night), r (awake with the mafia)
        for x in sys.argv[3:]:
            who, kind, k, z_ = (x.split(":") + ["side", "0", ""][x.count(":"):])[:4]; one(who, kind, int(k or 0), z_ == "h", sm=int(sys.argv[2]), mode={"n": "asleep", "r": "red"}.get(z_, "day"))
    if mode == "chairs":
        for kind in ("side", "far", "me"): one("don", kind, sm=int(sys.argv[2]), man=False, path=O + kind + "_chair.png")
    print(mode, round(time.time() - t, 1))
