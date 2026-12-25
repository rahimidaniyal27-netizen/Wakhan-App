"""Ludo table seen straight from above: board in the middle, one dice tray at every corner next to its player.
Board and trays are one picture; pawns and die are single pictures that stand on it (that is how the game moves them)."""
from logo import *
from cast import *
import json, sys, time

PX = 231.0                                   # css pixels per unit; screen 390 x 844
def at(px, py): return ((px - 195) / PX, (422 - py) / PX)
BY = 437                                     # middle of the board on the screen
TRAY = dict(g=(128, 192), y=(262, 192), r=(128, 682), b=(262, 682))
COL = {"r": (.80, .012, .022), "g": (.006, .40, .095), "y": (1.0, .60, .008), "b": (.008, .150, .80)}
U = .1
def cxy(i, j): x, y = at(195, BY); return x + (i - 7) * U, y + (j - 7) * U


def star(at_, r, h, m, z0):
    p = [(r * (1 if k % 2 == 0 else .46) * math.sin(k * math.pi / 5), r * (1 if k % 2 == 0 else .46) * math.cos(k * math.pi / 5)) for k in range(10)][::-1]
    N = 10; v = [(x, y, z0) for x, y in p] + [(x * .90, y * .90, z0 + h) for x, y in p] + [(0, 0, z0 + h * 1.9)]
    f = [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)] + [(N + i, N + (i + 1) % N, 2 * N) for i in range(N)]
    o = mesh("star", v, f, mat=m, smooth=False); o.location = (at_[0], at_[1], 0); return o


def board():
    clear(); bx, by = at(195, BY)
    S = {k: mat("s" + k, c, .34, coat=.35) for k, c in COL.items()}; white = mat("white", (.96, .95, .93), .42, coat=.2); brass = mat("brass", (.80, .52, .20), .24, 1.)
    wd = wood("lw", (.032, .012, .007), (.105, .042, .020), 2.2, .30, .5, (1, 7, 1)); bed = mat("bed", (.42, .36, .29), .6)
    fe = cloth("felt", (.006, .125, .118), .35, 420, .95, .30); mesh("table", [(-1.2, -2.2, -.09), (1.2, -2.2, -.09), (1.2, 2.2, -.09), (-1.2, 2.2, -.09)], [(0, 1, 2, 3)], mat=fe, smooth=False)
    # frame: wood with a brass line
    fr = rrect(1.62, 1.62, .075, 10); o = loft("frame", fr, [(0, -.09), (0, -.012), (.008, .004), (.020, .008), (.046, .008), (.052, .000), (.052, -.02)], wd, cap=False); o.location = (bx, by, 0)
    o = loft("line", inset(fr, .026), [(0, .0075), (0, .0098), (.007, .0098), (.007, .0075)], brass, cap=False); o.location = (bx, by, 0)
    rbox("bed", (1.53, 1.53, .02), (bx, by, -.012), bed, .004, 2)
    start = {(6, 1): "r", (1, 8): "g", (8, 13): "y", (13, 6): "b"}; safe = [(6, 12), (12, 8), (8, 2), (2, 6)]
    path = {(i, j) for i in (6, 7, 8) for j in range(15)} | {(i, j) for i in range(15) for j in (6, 7, 8)}
    for i, j in path:
        if 6 <= i <= 8 and 6 <= j <= 8: continue
        k = "r" if i == 7 and 0 < j < 6 else "y" if i == 7 and 8 < j < 14 else "g" if j == 7 and 0 < i < 6 else "b" if j == 7 and 8 < i < 14 else start.get((i, j)); x, y = cxy(i, j)
        rbox("cell", (.0945, .0945, .024), (x, y, .008), S[k] if k else white, .012, 4)
    for c in safe: star(cxy(*c), .036, .004, brass, .0202)
    for c in start: star(cxy(*c), .036, .004, mat("sw", (.95, .93, .90), .3), .0202)
    pits = {}; P_ = {k: mat("p" + k, c, .55, coat=0., spec=.25) for k, c in COL.items()}
    for k, (cx, cy) in dict(r=(2.5, 2.5), g=(2.5, 11.5), y=(11.5, 11.5), b=(11.5, 2.5)).items():
        x, y = cxy(cx, cy); rbox("home", (.592, .592, .034), (x, y, .010), S[k], .034, 6); q = loft("yardround", rrect(.425, .425, .080, 12), [(0, .018), (0, .031), (.003, .036), (.009, .038)], white); q.location = (x, y, 0); pits[k] = []
        for a, b in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            c = (x + a * .098, y + b * .098); q = lathe("pit", [(.001, .037), (.068, .037), (.070, .0385), (.067, .0405), (.058, .0408), (.055, .0392), (.001, .0392)], P_[k], 64); q.location = (*c, 0); pits[k].append(c)
    for k, a in dict(r=((6, 6), (9, 6)), b=((9, 6), (9, 9)), y=((9, 9), (6, 9)), g=((6, 9), (6, 6))).items():
        P = [((p - 7.5) * U, (q - 7.5) * U) for p, q in a] + [(0, 0)]; m = np.array(P).mean(0); P = [(m[0] + (x - m[0]) * .945, m[1] + (y - m[1]) * .945) for x, y in P]
        o = mesh("tri", [(x, y, 0) for x, y in P] + [(x, y, .021) for x, y in P], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], mat=S[k], smooth=False); o.location = (bx, by, 0)
    # dice trays, lined with the colour of the player
    for k, p in TRAY.items():
        x, y = at(*p); r = rrect(.325, .325, .072, 10); o = loft("tray", r, [(0, -.09), (0, -.025), (.006, -.012), (.022, -.010), (.032, -.016), (.036, -.05), (.040, -.066)], wd, cap=False); o.location = (x, y, 0)
        o = loft("tl", inset(r, .012), [(0, -.0115), (0, -.0095), (.0055, -.0095), (.0055, -.0115)], brass, cap=False); o.location = (x, y, 0)
        o = loft("lining", inset(r, .036), [(0, -.066)], cloth("l" + k, tuple(c * .62 for c in COL[k]), .3, 420, .95, .3)); o.location = (x, y, 0)
    light("AREA", (-1.7, 1.9, 2.5), (0, 0, 0), 118, (1, .97, .92), .8); light("AREA", (2.1, .9, 2.6), (0, 0, 0), 46, (1, .97, .95), 1.8); light("AREA", (.2, -2.6, 2.4), (0, -.2, 0), 40, (1, .96, .92), 1.8)
    camera((0, 0, 6), (0, 1e-5, 0), ortho=844 / PX); return pits


def sprite(kind, k):
    clear()
    if kind == "pawn":
        m = mat("p", tuple(c * 1.05 for c in COL[k]), .14, coat=1., spec=.6); iv = mat("iv", (.95, .93, .90), .25, coat=.6)
        lathe("foot", [(.001, 0), (.262, 0), (.276, .020), (.270, .050), (.235, .062), (.001, .062)], iv); a = [(.001, .055), (.215, .055), (.222, .080), (.200, .115), (.160, .160), (.124, .260), (.100, .370), (.092, .430), (.128, .448), (.134, .470), (.100, .492)]
        c, r = .625, .172; a += [(max(r * math.cos(t), .001), c + r * math.sin(t)) for t in np.linspace(-.90, math.pi / 2, 22)]; lathe("pawn", a, m); look, sc = (0, 0, .36), 1.02
    else: die(.62, lacquer("d", COL["r"]), mat("w", (.96, .94, .91), .3), (0, 0, .31), (0, -90, 20)); look, sc = (0, 0, .30), 1.12
    light("AREA", (-2.4, -1.2, 3.6), (0, 0, .3), 230, (1, .97, .93), 1.4); light("AREA", (2.6, -1.8, 2.0), (0, 0, .3), 60, (1, .97, .95), 2.2); light("AREA", (.6, 2.6, 2.0), (0, 0, .4), 90, (1, .96, .92), 1.4)
    p = math.radians(50 if kind == "pawn" else 60); camera((0, -6 * math.cos(p), look[2] + 6 * math.sin(p)), look, ortho=sc)


def face(who):
    clear(); q = dict(C[who]); q["sit"] = dict(lean=2, head=(0, -4, 0)); _, b = person(q, (0, 0, 0), 14 if who in ("nora", "sam") else -14, who); hz = b.P["head"][2] + .062; hx = b.P["head"][0]
    light("AREA", (-1.0, -1.7, 2.3), (0, 0, 1.3), 42, (1, .94, .88), .8); light("AREA", (1.4, -1.2, 1.5), (0, 0, 1.3), 14, (1, .92, .88), 1.2); light("AREA", (1.0, 1.0, 1.9), (0, 0, 1.3), 40, (.9, .95, 1), .7)
    camera((hx, -3.0, hz + .03), (hx, 0, hz - .012), 268)


if __name__ == "__main__":
    t = time.time(); what, scale, sm = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); O = D + "out/l2_"; look = "AgX - Punchy"
    if what == "board":
        pits = board(); render(O + "board.png", round(390 * scale), round(844 * scale), sm, world=(.34, .34, .36), look=look, exposure=.32)
        px = lambda c: [round(195 + c[0] * PX, 2), round(422 - c[1] * PX, 2)]
        json.dump(dict(pits={k: [px(c) for c in v] for k, v in pits.items()}, cell={"%d,%d" % (i, j): px(cxy(i, j)) for i in range(15) for j in range(15)}, tray=TRAY, by=BY), open(O + "board.json", "w"))
    if what == "sprites":
        for k in "rgyb": sprite("pawn", k); render(O + "pawn_%s.png" % k, round(200 * scale), round(200 * scale), sm, film=True, world=(.35, .35, .37), look=look, exposure=.1)
        sprite("die", "r"); render(O + "die.png", round(220 * scale), round(220 * scale), sm, film=True, world=(.35, .35, .37), look=look, exposure=.1)
    if what == "faces":
        for w_ in ("kofi", "nora", "sam", "mei"): face(w_); render(O + "face_%s.png" % w_, round(200 * scale), round(200 * scale), sm, world=dict(kofi=(.30, .06, .06), nora=(.05, .22, .13), sam=(.34, .22, .05), mei=(.05, .13, .34))[w_], strength=1.)
    print(what, round(time.time() - t, 1))
