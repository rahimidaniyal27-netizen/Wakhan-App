"""Chess for two, with the full rules on the server: a phone only says "e2e4", and what is not legal does not happen.  Rooms, audience, waiting answers,
saving and limits are those of the mafia server (wmafia.py): it is loaded as a private copy, so the games share the tested code but no table.

Place 0 has the white pieces, place 1 the black ones. Each side has its own clock. The game ends by mate, stalemate, too little material, the third
repetition, 50 moves without a capture or a pawn, time, resigning, an agreed draw, or when somebody has been away for too long. An empty place is taken by
a robot (marked as such).  Routes: /wk/api/s/ch/{new,join,rooms,state,act}, file data/wchess.json"""
import atexit
import importlib.util
import logging
import os
import time

_s = importlib.util.spec_from_file_location("wchess_house", os.path.join(os.path.dirname(os.path.abspath(__file__)), "wmafia.py"))
K = importlib.util.module_from_spec(_s)
_s.loader.exec_module(K)

K.log = log = logging.getLogger("wchess")
K.STATE = STATE = 201                      # layout of the saved tables
SEATS = 2
MINS, LEVELS = (3, 5, 10, 15), (1, 2, 3)   # minutes for each side; how strong the robot is
GONE = 90                                  # somebody without a connection for so long has lost
FIRST = 3                                  # the clock of white starts a moment later: everybody has to see the board first
OFFER = 5                                  # own moves between two draw offers
THINK = (0.9, 2.2)                         # a robot takes so long
ACTIONS = {"leave", "say", "seat", "stand", "opts", "kick", "host", "start", "again", "move", "draw", "yes", "no", "resign"}
LOBBY = {"seat", "stand", "opts", "kick", "host", "start"}

running, everybody, people, person, seat_of, touch = K.running, K.everybody, K.people, K.person, K.seat_of, K.touch
_bump, _lift, _pass_host, version, ghosts, join = K._bump, K._lift, K._pass_host, K.version, K.ghosts, K.join


# ================ the board ================
# 120 squares with a border (99); a8 = 21 ... h1 = 98. White pieces are 1..6 (pawn knight bishop rook queen king), black ones -1..-6
START = "rnbqkbnrpppppppp" + "." * 32 + "PPPPPPPPRNBQKBNR"
SQ = [21 + i % 8 + 10 * (i // 8) for i in range(64)]
NAME = {s: "abcdefgh"[i % 8] + str(8 - i // 8) for i, s in enumerate(SQ)}
AT = {n: s for s, n in NAME.items()}
CODE = {c: (i + 1) * d for d, l in ((1, "PNBRQK"), (-1, "pnbrqk")) for i, c in enumerate(l)}
CHAR = {0: ".", **{v: k for k, v in CODE.items()}}
KN, DI, ST = (-21, -19, -12, -8, 8, 12, 19, 21), (-11, -9, 9, 11), (-10, -1, 1, 10)
SLIDE = {3: DI, 4: ST, 5: DI + ST}
LOSE = {21: "q", 28: "k", 25: "kq", 91: "Q", 98: "K", 95: "KQ"}      # who leaves or takes these squares ends the right to castle
PROMO = {"n": 2, "b": 3, "r": 4, "q": 5}
VAL = (0, 100, 320, 330, 500, 900, 20000)


def _tables():
    """where a piece stands well, seen from white (first row = rank 8)"""
    rows = {
        1: ((0,) * 8, (50,) * 8, (10, 10, 20, 30, 30, 20, 10, 10), (5, 5, 10, 25, 25, 10, 5, 5), (0, 0, 0, 20, 20, 0, 0, 0), (5, -5, -10, 0, 0, -10, -5, 5), (5, 10, 10, -20, -20, 10, 10, 5), (0,) * 8),
        2: ((-50, -40, -30, -30, -30, -30, -40, -50), (-40, -20, 0, 0, 0, 0, -20, -40), (-30, 0, 10, 15, 15, 10, 0, -30), (-30, 5, 15, 20, 20, 15, 5, -30), (-30, 0, 15, 20, 20, 15, 0, -30), (-30, 5, 10, 15, 15, 10, 5, -30), (-40, -20, 0, 5, 5, 0, -20, -40), (-50, -40, -30, -30, -30, -30, -40, -50)),
        3: ((-20, -10, -10, -10, -10, -10, -10, -20), (-10, 0, 0, 0, 0, 0, 0, -10), (-10, 0, 5, 10, 10, 5, 0, -10), (-10, 5, 5, 10, 10, 5, 5, -10), (-10, 0, 10, 10, 10, 10, 0, -10), (-10, 10, 10, 10, 10, 10, 10, -10), (-10, 5, 0, 0, 0, 0, 5, -10), (-20, -10, -10, -10, -10, -10, -10, -20)),
        4: ((0,) * 8, (5, 10, 10, 10, 10, 10, 10, 5)) + ((-5, 0, 0, 0, 0, 0, 0, -5),) * 5 + ((0, 0, 0, 5, 5, 0, 0, 0),),
        5: ((-20, -10, -10, -5, -5, -10, -10, -20), (-10, 0, 0, 0, 0, 0, 0, -10), (-10, 0, 5, 5, 5, 5, 0, -10), (-5, 0, 5, 5, 5, 5, 0, -5), (0, 0, 5, 5, 5, 5, 0, -5), (-10, 5, 5, 5, 5, 5, 0, -10), (-10, 0, 5, 0, 0, 0, 0, -10), (-20, -10, -10, -5, -5, -10, -10, -20)),
        6: ((-30, -40, -40, -50, -50, -40, -40, -30),) * 4 + ((-20, -30, -30, -40, -40, -30, -30, -20), (-10, -20, -20, -20, -20, -20, -20, -10), (20, 20, 0, 0, 0, 0, 20, 20), (20, 30, 10, 0, 0, 10, 30, 20)),
        7: ((-50, -40, -30, -20, -20, -30, -40, -50), (-30, -20, -10, 0, 0, -10, -20, -30), (-30, -10, 20, 30, 30, 20, -10, -30), (-30, -10, 30, 40, 40, 30, -10, -30), (-30, -10, 30, 40, 40, 30, -10, -30), (-30, -10, 20, 30, 30, 20, -10, -30), (-30, -30, 0, 0, 0, 0, -30, -30), (-50, -30, -30, -30, -30, -30, -30, -50)),
    }
    out = {}
    for p, t in rows.items():
        w, b = [0] * 120, [0] * 120
        for i, s in enumerate(SQ):
            v = VAL[min(p, 6)]
            w[s], b[s] = v + t[i // 8][i % 8], -v - t[7 - i // 8][i % 8]
        out[p], out[-p] = w, b
    return out


TAB = _tables()


class Pos:
    """a position; moves are (from, to, promoted piece or 0)"""
    __slots__ = ("b", "t", "c", "ep", "k", "sc", "tab")

    def __init__(self, board, turn, castle, ep):
        self.b = [99] * 120
        for s, x in zip(SQ, board):
            self.b[s] = CODE.get(x, 0)
        self.t, self.c, self.ep = 1 if turn == 0 else -1, castle, AT[ep] if ep else 0
        self.k = {d: self.b.index(6 * d) for d in (1, -1)}
        heavy = sum(VAL[abs(x)] for x in self.b if x != 99 and 1 < abs(x) < 6)
        self.tab = TAB if heavy > 2600 else {**TAB, 6: TAB[7], -6: TAB[-7]}      # few pieces left: the king goes to the middle
        self.sc = sum(self.tab[x][s] for s, x in enumerate(self.b) if x and x != 99)

    def board(self):
        return "".join(CHAR[self.b[s]] for s in SQ)

    def hit(self, s, by):
        """is square s attacked by side `by`"""
        b = self.b
        if b[s + 9 * by] == by or b[s + 11 * by] == by:
            return True
        n = 2 * by
        for d in KN:
            if b[s + d] == n:
                return True
        k = 6 * by
        for ds, x in ((DI, 3 * by), (ST, 4 * by)):
            for d in ds:
                q = s + d
                if b[q] == k:
                    return True
                while not b[q]:
                    q += d
                if b[q] == x or b[q] == 5 * by:
                    return True
        return False

    def check(self):
        return self.hit(self.k[self.t], -self.t)

    def moves(self, caps=False):
        """moves by the way the pieces go; the own king may be left in check"""
        b, t, out = self.b, self.t, []
        for s in SQ:
            p = b[s] * t
            if p <= 0 or p > 6:
                continue
            if p == 1:
                f = s - 10 * t
                far = f < 30 if t > 0 else f > 90
                if not b[f]:
                    if far:
                        out += [(s, f, 5 * t), (s, f, 2 * t), (s, f, 4 * t), (s, f, 3 * t)]
                    elif not caps:
                        out.append((s, f, 0))
                        if (80 < s < 89 if t > 0 else 30 < s < 39) and not b[f - 10 * t]:
                            out.append((s, f - 10 * t, 0))
                for q in (f - 1, f + 1):
                    x = b[q]
                    if x != 99 and x * t < 0 or q == self.ep and self.ep:
                        if far:
                            out += [(s, q, 5 * t), (s, q, 2 * t), (s, q, 4 * t), (s, q, 3 * t)]
                        else:
                            out.append((s, q, 0))
            elif p == 2 or p == 6:
                for d in KN if p == 2 else DI + ST:
                    x = b[s + d]
                    if x != 99 and (x * t < 0 or not x and not caps):
                        out.append((s, s + d, 0))
                if p == 6 and not caps and self.c:
                    for w, step in (("K" if t > 0 else "k", 1), ("Q" if t > 0 else "q", -1)):
                        if w in self.c and not b[s + step] and not b[s + 2 * step] and (step > 0 or not b[s - 3]) \
                                and not self.hit(s, -t) and not self.hit(s + step, -t):
                            out.append((s, s + 2 * step, 0))
            else:
                for d in SLIDE[p]:
                    q = s + d
                    while not b[q]:
                        if not caps:
                            out.append((s, q, 0))
                        q += d
                    if b[q] != 99 and b[q] * t < 0:
                        out.append((s, q, 0))
        return out

    def make(self, m):
        """plays the move; returns what undo() needs"""
        (a, z, pr), b, t, tab = m, self.b, self.t, self.tab
        p, x = b[a], b[z]
        u = (m, p, x, self.c, self.ep, self.sc)
        sc = self.sc - tab[p][a] + tab[pr or p][z]
        if x:
            sc -= tab[x][z]
        b[a], b[z] = 0, pr or p
        ep, self.ep = self.ep, 0
        if p == t:
            if z == ep and ep:
                b[z + 10 * t] = 0
                sc -= tab[-t][z + 10 * t]
            elif abs(z - a) == 20:
                self.ep = (a + z) // 2
        elif p == 6 * t:
            self.k[t] = z
            if abs(z - a) == 2:
                r, q = (z + 1, z - 1) if z > a else (z - 2, z + 1)
                b[r], b[q] = 0, 4 * t
                sc += tab[4 * t][q] - tab[4 * t][r]
        if self.c and (a in LOSE or z in LOSE):
            self.c = "".join(w for w in self.c if w not in LOSE.get(a, "") and w not in LOSE.get(z, ""))
        self.sc, self.t = sc, -t
        return u

    def undo(self, u):
        (a, z, pr), p, x, self.c, self.ep, self.sc = u
        b, t = self.b, -self.t
        self.t = t
        b[a], b[z] = p, x
        if p == t and z == self.ep and self.ep:
            b[z + 10 * t] = -t
        elif p == 6 * t:
            self.k[t] = a
            if abs(z - a) == 2:
                r, q = (z + 1, z - 1) if z > a else (z - 2, z + 1)
                b[r], b[q] = 4 * t, 0

    def legal(self):
        out = []
        for m in self.moves():
            u = self.make(m)
            if not self.hit(self.k[-self.t], self.t):
                out.append(m)
            self.undo(u)
        return out


def text(m):
    return NAME[m[0]] + NAME[m[1]] + (CHAR[-abs(m[2])] if m[2] else "")


def bare(board):
    """too little material for a mate, whatever both do: only kings, one minor piece, or bishops of one colour"""
    left = [(x.lower(), (i + i // 8) % 2) for i, x in enumerate(board) if x not in ".Kk"]
    return not left or len(left) == 1 and left[0][0] in "nb" or all(x == "b" for x, _ in left) and len({c for _, c in left}) == 1


# ================ the robot ================
class Out(Exception):
    pass


class Search:
    """alpha-beta with the captures played out at the end; stops after so many nodes or so much time"""

    def __init__(self, pos, nodes, secs):
        self.p, self.left, self.end = pos, nodes, time.perf_counter() + secs
        kings = {t: [x for x in pos.b if x and x != 99 and x * t > 0] for t in (1, -1)}
        self.hunt = next((t for t in (1, -1) if len(kings[-t]) == 1 and any(abs(x) > 3 for x in kings[t])), 0)      # a bare king is driven to the edge

    def value(self):
        p = self.p
        if self.hunt:
            a, z = divmod(p.k[-self.hunt] - 21, 10), divmod(p.k[self.hunt] - 21, 10)
            mid = max(3 - a[0], a[0] - 4) + max(3 - a[1], a[1] - 4)
            return (p.sc + self.hunt * (12 * mid + 6 * (14 - abs(a[0] - z[0]) - abs(a[1] - z[1])))) * p.t
        return p.sc * p.t

    def tick(self):
        self.left -= 1
        if self.left < 0 or not self.left & 63 and time.perf_counter() > self.end:
            raise Out

    def order(self, l, first=None):
        b = self.p.b
        return sorted(l, key=lambda m: (m != first, -(10 * VAL[abs(b[m[1]])] - VAL[abs(b[m[0]])] + 10000 if b[m[1]] else 0) - abs(m[2]) * 1000))

    def quiet(self, a, z, deep=0):
        self.tick()
        v = self.value()
        if v >= z or deep > 5:
            return v
        a = max(a, v)
        p = self.p
        for m in self.order(p.moves(True)):
            if abs(p.b[m[1]]) == 6:
                return 30000
            if v + VAL[abs(p.b[m[1]])] + 200 < a and not m[2]:
                continue
            u = p.make(m)
            try:
                w = -self.quiet(-z, -a, deep + 1)
            finally:
                p.undo(u)
            if w >= z:
                return w
            a = max(a, w)
        return a

    def go(self, d, a, z, ply):
        p = self.p
        chk = p.check()
        if d <= 0 and not (chk and ply < 8):
            return self.quiet(a, z)
        self.tick()
        any_ = False
        for m in self.order(p.moves()):
            u = p.make(m)
            try:
                if p.hit(p.k[-p.t], p.t):
                    continue
                any_ = True
                w = -self.go(d - 1, -z, -a, ply + 1)
            finally:
                p.undo(u)
            if w >= z:
                return w
            a = max(a, w)
        if not any_:
            return -29000 + ply if chk else 0
        return a

    def root(self, depth, legal, score):
        """fills score{move: value}: the best one is exact, the others are at most that good"""
        for d in range(1, depth + 1):
            now, a = {}, -31000
            try:
                for m in sorted(legal, key=lambda m: -score.get(m, 0)):
                    u = self.p.make(m)
                    try:
                        now[m] = -self.go(d - 1, -31000, -a + 12, 1)      # a small window more: nearly equal moves stay in the choice
                    finally:
                        self.p.undo(u)
                    a = max(a, now[m])
            except Out:
                if d == 1:                                               # a wild position: what the moves win at once has to do
                    for m in legal:
                        if m not in now:
                            u = self.p.make(m)
                            now[m] = -self.value()
                            self.p.undo(u)
                    score.update(now)
                elif now:                                        # the first ones were the best of the last round
                    best = max(now, key=now.get)
                    score.update({m: min(v, now[best]) if m not in now else now[m] for m, v in score.items()})
                return
            score.update(now)


def robot_move(g, level, rng):
    """1: sees one move ahead and errs often, 2: two moves and some mistakes, 3: as deep as it gets in a moment"""
    p = pos(g)
    legal = p.legal()
    if len(legal) == 1:
        return text(legal[0])
    score = {}
    Search(p, *((1500, .05), (4000, .1), (9000, .12))[level - 1]).root((1, 2, 5)[level - 1], legal, score)
    noise = (110, 28, 7)[level - 1]
    lead = max(score.values()) > 60
    best, top = None, None
    for m in legal:
        v = score.get(m, -9999) + (rng.uniform(0, noise) if abs(score.get(m, 0)) < 20000 else 0)
        if lead:                                                         # winning: no third repetition
            u = p.make(m)
            n = g["keys"].count(key(p)) if not u[2] and abs(u[1]) != 1 else 0
            p.undo(u)
            v -= 400 * n if v < 20000 else 0
        if top is None or v > top:
            best, top = m, v
    g["eval"] = int(max(score.values()))
    return text(best)


# ================ a game ================
def pos(g):
    return Pos(g["b"], g["t"], g["c"], g["ep"])


def key(p):
    return "%s%s%s%s" % (p.board(), "w" if p.t > 0 else "b", p.c, NAME.get(p.ep, ""))


def _look(g, p):
    """the legal moves of the new position; the square behind a pawn counts only if somebody can really take there"""
    legal = p.legal()
    if p.ep and not any(m[1] == p.ep and abs(p.b[m[0]]) == 1 for m in legal):
        p.ep = 0
    g.update(b=p.board(), t=0 if p.t > 0 else 1, c=p.c, ep=NAME.get(p.ep), check=p.check(), can=[text(m) for m in legal])
    g["keys"].append(key(p))


def play(g, mv):
    """one legal move; returns (result, why) if the game is over by it: 0 / 1 / "draw" """
    p = pos(g)
    m = (AT[mv[:2]], AT[mv[2:4]], PROMO[mv[4]] * p.t if len(mv) > 4 else 0)
    s, pawn = g["t"], abs(p.b[m[0]]) == 1
    x = CHAR[p.b[m[1]]] if p.b[m[1]] else CHAR[-p.t] if pawn and m[1] == p.ep and p.ep else ""
    p.make(m)
    if x:
        g["cap"][s].append(x)
    g["half"] = 0 if x or pawn else g["half"] + 1
    if not g["half"]:
        g["keys"] = []                                                   # what was before cannot come again
    g["n"] += s
    g["last"], g["hit"] = mv, bool(x)
    g["mvs"].append(mv)
    _look(g, p)
    if not g["can"]:
        return (s, "mate") if g["check"] else ("draw", "stale")
    if bare(g["b"]):
        return "draw", "bare"
    if g["keys"].count(g["keys"][-1]) >= 3:
        return "draw", "three"
    if g["half"] >= 100:
        return "draw", "fifty"
    return None


def new_game(mins):
    g = {"live": [0, 1], "keys": [], "cap": [[], []], "half": 0, "n": 1, "last": None, "hit": False, "mvs": [], "clock": [mins * 60.] * 2, "offer": None, "asked": [-99, -99],
         "off": [None, None], "win": None, "why": None, "eval": 0}
    _look(g, Pos(START, 0, "KQkq", None))
    return g


# ================ table ================
def new_room(code, uid, name, now, chat=0):
    r = {"code": code, "ver": 1, "pv": {}, "host": uid, "chat": chat, "opts": {"size": SEATS, "mins": 10, "lvl": 2}, "seats": [None] * SEATS,
         "watch": [], "phase": "lobby", "until": None, "ts": now, "ban": [], "say": {"all": []}, "said": {}, "log": [], "g": None}
    join(r, uid, name, now)
    return r


def set_opts(r, o):
    new = dict(r["opts"])
    for k, x in (o if isinstance(o, dict) else {"?": 0}).items():
        if type(x) is not int or not (k == "mins" and x in MINS or k == "lvl" and x in LEVELS):
            return "bad"
        new[k] = x
    if new != r["opts"]:
        r["opts"] = new
        _bump(r)
    return None


def _robot():
    return {"uid": 0, "name": "", "seen": 0, "on": True, "mic": False, "gone": True, "bot": True}


def _clean_seats(r, now, keep):
    r["seats"] = [p if p and not p["gone"] and now - p["seen"] <= keep else None for p in r["seats"]]


def _start(r, now, rng):
    _clean_seats(r, now, K.LOST)
    r["seats"] = [p or _robot() for p in r["seats"]]
    r["g"], r["phase"] = new_game(r["opts"]["mins"]), "play"
    _turn(r, now, rng, FIRST)


def _turn(r, now, rng, wait=0.):
    """the clock of the side to move runs from now on"""
    g = r["g"]
    g["since"] = now + wait
    g["think"] = now + wait + rng.uniform(*THINK)
    r["until"] = g["since"] + g["clock"][g["t"]]
    _bump(r)


def _stop(g, now):
    """takes the time of this turn off the clock"""
    s = g["t"]
    g["clock"][s] = max(0., g["clock"][s] - max(0., now - g["since"]))
    g["since"] = now


def _over(r, win, why, now):
    g = r["g"]
    if g["win"] is None and why != "time":
        _stop(g, now)
    g.update(win=win, why=why, offer=None, can=[])
    r["phase"], r["until"], r["ts"] = "over", None, now
    _bump(r)


def _move(r, mv, now, rng):
    g = r["g"]
    s = g["t"]
    _stop(g, now)
    if g["offer"] == 1 - s:                                              # who plays on does not want a draw
        g["offer"] = None
    end = play(g, mv)
    if end:
        _over(r, end[0], end[1], now)
    else:
        _turn(r, now, rng)


def _flag(r, now):
    """no time left. The other side wins only with something to win with"""
    g = r["g"]
    s = g["t"]
    g["clock"][s] = 0.
    alone = not any(x.lower() != "k" and (x.isupper() if s else x.islower()) for x in g["b"] if x != ".")
    _over(r, "draw" if alone else 1 - s, "time", now)


def abort(r, now):
    g = r["g"]
    if g is None:
        r["phase"], r["until"] = "lobby", None
        return
    g.update(win="draw", why="cut", offer=None, can=[])
    r["phase"], r["until"], r["ts"] = "over", None, now
    _bump(r)


# ================ what somebody may do ================
def can(r, uid):
    g, ph, s = r["g"], r["phase"], seat_of(r, uid)
    out = [{"do": "leave"}, {"do": "say", "to": "all", "max": K.SAY_MAX}]
    host = r["host"] == uid
    if ph == "lobby":
        out.append({"do": "seat", "t": [x for x, p in enumerate(r["seats"]) if p is None], "cur": s})
        if s is not None:
            out.append({"do": "stand"})
        if host:
            rest = {"t": [x for x, p in enumerate(r["seats"]) if p and x != s], "u": [x for x in people(r) if x != uid]}
            out += [{"do": "opts", "cur": dict(r["opts"]), "mins": list(MINS), "lvl": list(LEVELS)}, dict(do="kick", **rest), dict(do="host", **rest)]
            n = sum(p is not None for p in r["seats"])
            if n:
                out.append({"do": "start", "n": n})
        return out
    if ph == "over":
        return out + [{"do": "again"}] * (host or s is not None)
    if s is None:
        return out
    if g["offer"] == 1 - s:
        out += [{"do": "yes"}, {"do": "no"}]
    elif g["offer"] is None and len(g["mvs"]) > 1 and len(g["mvs"]) - g["asked"][s] >= 2 * OFFER:
        out.append({"do": "draw"})
    out.append({"do": "resign"})
    if g["t"] == s:
        out.append({"do": "move", "t": g["can"]})
    return out


def act(r, uid, a, now, rng):
    """one action of one person; returns None or an error code. Refused actions change nothing"""
    touch(r, (uid,), now)
    tick(r, now, rng)
    p, s = person(r, uid), seat_of(r, uid)
    if p is None:
        return "not_in_room"
    do = a.get("do") if isinstance(a, dict) else None
    if not isinstance(do, str) or do not in ACTIONS:
        return "bad"
    c = next((c for c in can(r, uid) if c["do"] == do), None)
    if c is None:
        return "phase" if (do in LOBBY) != (r["phase"] == "lobby") else "host" if do in ("opts", "kick", "host", "start", "again") and r["host"] != uid \
            else "few" if do == "start" else "no"
    t, u, g = a.get("t"), a.get("u") if do in ("kick", "host") else None, r["g"]
    if u is not None:
        if type(u) is not int or u not in c["u"]:
            return "target"
    elif "t" in c:
        if type(t) is not (str if do == "move" else int) or t not in c["t"]:
            return "target"
        if do in ("kick", "host"):
            u = r["seats"][t]["uid"]
    if do == "move":
        if type(a.get("n")) is int and a["n"] != len(g["mvs"]):
            return "target"                                              # meant for another position
        _move(r, t, now, rng)
        return None
    if do == "start" and not any(p and now - p["seen"] <= K.LOST for p in r["seats"]):
        return "few"
    if do == "opts":
        return set_opts(r, a.get("opts"))
    if do == "say":
        return K._say(r, p, s, "all", a.get("text"), now)
    if do == "leave":
        if r["host"] == uid:
            _pass_host(r)
        if s is None or r["phase"] == "lobby":
            _lift(r, uid)
        else:                                                            # the name stays at the board
            if running(r):
                _over(r, 1 - s, "left", now)
            p.update(gone=True, on=False)
    elif do == "seat":
        r["seats"][t] = _lift(r, uid)
    elif do == "stand":
        r["watch"].append(_lift(r, uid))
    elif do == "kick":
        r["ban"] = [x for x in r["ban"] if x[1] > now] + [[u, now + K.BAN]]
        _lift(r, u)
    elif do == "host":
        r["host"] = u
    elif do == "start":
        _start(r, now, rng)
    elif do == "again":                                                  # the colours change; robots and those who went leave their places
        _clean_seats(r, now, K.LOST)
        r["seats"].reverse()
        r.update(phase="lobby", until=None, g=None, log=[])
    elif do == "resign":
        _over(r, 1 - s, "resign", now)
    elif do == "yes":
        _over(r, "draw", "agreed", now)
    elif do == "no":
        g["offer"] = None
    elif do == "draw":
        g["asked"][s] = len(g["mvs"])
        g["offer"] = s
        if r["seats"][1 - s].get("bot"):                                 # the robot answers at once
            if g["eval"] <= -80 or g["n"] > 40 and g["eval"] < 60:
                _over(r, "draw", "agreed", now)
            else:
                g["offer"] = None
    _bump(r)
    return None


# ================ time ================
def tick(r, now, rng):
    g, folk = r["g"] if running(r) else None, everybody(r)
    turned = [p for p in folk if (now - p["seen"] <= K.AWAY) != p["on"]]
    for p in turned:
        p["on"] = not p["on"]
    there = any(p["on"] for p in folk)
    out = ghosts(r, now) if there else []
    for uid in out:
        _lift(r, uid)
    if turned or out:
        _bump(r)
    host = person(r, r["host"])
    if there and (not host or now - host["seen"] > K.HOST_AWAY):
        _pass_host(r)
    if g is None:
        return
    if not any(p["on"] and not p["gone"] for p in r["seats"]):           # neither player is here: the clocks wait
        by = now - g.get("still", now)
        if "still" not in g:
            _bump(r)
        g["still"] = now
        r["until"] += by
        g["since"] += by
        g["think"] += by
        g["off"] = [x and x + by for x in g["off"]]
        return
    if g.pop("still", None) is not None:
        _bump(r)
    for s, p in enumerate(r["seats"]):
        if p.get("bot"):
            continue
        if p["on"]:
            if g["off"][s] is not None:
                g["off"][s] = None
                _bump(r)
        elif g["off"][s] is None:
            g["off"][s] = now
            _bump(r)
        elif now - g["off"][s] >= GONE - K.AWAY:
            return _over(r, 1 - s, "away", now)
    if now >= r["until"]:
        return _flag(r, now)
    p = r["seats"][g["t"]]
    if p.get("bot") and now >= g["think"]:
        _move(r, robot_move(g, r["opts"]["lvl"], rng), now, rng)


def shift(r, by, now):
    """the server was away: the clocks go on with the time that was left, and nobody was absent meanwhile"""
    g = r["g"]
    if r["until"] is not None:
        r["until"] += by
    if g:
        g["since"] += by
        g["think"] += by
        g["off"] = [None, None]
        g.pop("still", None)
    for p in everybody(r):
        p["seen"] = now
    r["said"], r["ban"], r["ts"] = {}, [[u, t + by] for u, t in r["ban"]], now
    r["ver"] += 1000


# ================ what a person sees ================
def public(r):
    g, seats = r["g"], [None] * SEATS
    for s, p in enumerate(r["seats"]):
        if p:
            seats[s] = {"s": s, "uid": p["uid"], "name": p["name"], "alive": True, "on": p["on"]}
            if p.get("bot"):
                seats[s]["bot"] = True
            elif g and running(r) and g["off"][s] is not None:
                seats[s]["lost"] = round(g["off"][s] + GONE - K.AWAY, 3)      # then the game is lost
    v = {"code": r["code"], "host": r["host"], "chat": r["chat"], "opts": dict(r["opts"]), "phase": r["phase"], "day": 0, "night": 0, "until": r["until"] and round(r["until"], 3), "seats": seats,
         "watch": [{"uid": p["uid"], "name": p["name"], "on": p["on"]} for p in r["watch"]], "log": []}
    if g:
        v.update(b=g["b"], turn=g["t"] if running(r) else None, n=g["n"], ply=len(g["mvs"]), last=g["last"], hit=g["hit"], check=g["check"], stm=g["t"], cap=g["cap"], clock=[round(x, 2) for x in g["clock"]],
                 since=round(g["since"], 3), offer=g["offer"])
        if r["phase"] == "over":
            v.update(win=g["win"], why=g["why"])
        elif "still" in g:                                               # neither player is here: a clock that stands, for whoever watches
            v["clock"][g["t"]] = round(max(0., g["clock"][g["t"]] - max(0., g["still"] - g["since"])), 2)
            v["since"] = round(g["still"] + 1e7, 3)
    return v


def view(r, uid, now, pub=None, since=0):
    if person(r, uid) is None:
        return None
    me = seat_of(r, uid)
    return dict(pub or public(r), ver=version(r, uid), now=round(now, 3), me=me, links=links(r, uid), mine={"alive": me is not None, "can": can(r, uid)},
                say=[{"i": m["i"], "ch": "all", "s": m["s"], "uid": m["uid"], "name": m["name"], "x": m["x"], "at": m["at"]} for m in r["say"]["all"] if m["at"] > since])


def links(r, uid):
    """no voice at this table"""
    return {"talk": [], "next": [], "all": [], "room": "none"}


for _k in ("new_room", "set_opts", "act", "tick", "shift", "abort", "public", "view", "links", "can"):
    setattr(K, _k, globals()[_k])
K._friends = lambda r, s, ch: None
K.may_connect = lambda r, a, b: False
Store = K.Store


def install(app, W, path=None):
    """routes, restart and shutdown; W is the globals dict of web.py. Returns the Store"""
    st = Store(W, path or os.path.join(os.path.dirname(os.path.abspath(W.get("__file__") or __file__)), "data", "wchess.json"))
    for verb, name in (("POST", "new"), ("POST", "join"), ("GET", "rooms"), ("GET", "state"), ("POST", "act")):
        app.router.add_route(verb, "/wk/api/s/ch/" + name, st.handler(name))
    app.on_startup.append(st.open)
    app.on_shutdown.append(st.close)
    atexit.register(st.bye)
    return st
