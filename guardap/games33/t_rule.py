"""the pair rule, without a browser: python3 t_rule.py [APP]"""
import copy, importlib, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/home/claude/agents/g34/ludo2/app")
L = importlib.import_module("wkludo.ludo")
BAD = []
def ck(ok, name, *x):
    print("OK  " if ok else "FAIL", name, *(() if ok else x)); ok or BAD.append(name)
def game(mine, theirs, die, hits=None, ohits=None):
    s = L.create(["a", "b"], random.Random(1), 1000); s.update(turn=0, phase="move", die=die); s["gate"] = [True, True]; s["connected"] = [True, True]
    s["tokens"] = [list(mine), list(theirs)]; s["hits"] = [list(hits or [0] * 4), list(ohits or [0] * 4)]; return s
# colours 0 and 2: seat 0 starts at cell 0, seat 1 at cell 26
def at(cell, seat=1): return (cell - (0, 26)[seat]) % 52      # step of `seat` that lies on track cell
OUT4 = [-1] * 4
for cell in (3, 6, 10, 30):
    assert cell not in L.SAFE
# 1 moving onto an own pawn
s = game([3, 6, -1, -1], OUT4, 3)
ck(0 in L.legal(s, 0), "a pawn may move onto an own pawn on an ordinary square", L.legal(s, 0))
L.move(s, 0, 0, 1001); ck(s["tokens"][0][:2] == [6, 6], "and stands there with it", s["tokens"][0])
s = game([3, 6, 9, -1], OUT4, 3); s["tokens"][0] = [3, 6, 6, -1]; ck(0 in L.legal(s, 0), "a third one too", L.legal(s, 0))
# 2 a pair cannot be captured on an ordinary square, a single can
def hit(mine, frm, die, hits=None):
    """seat 1 moves from track cell `frm` by die; returns (state, captured)"""
    s = game(mine, [at(frm), -1, -1, -1], die, hits); s["turn"] = 1; L.move(s, 1, 0, 1001); return s, s["last_move"]["captured"]
s, c = hit([6, 6, -1, -1], 3, 3); ck(c == [] and s["tokens"][0][:2] == [6, 6] and s["tokens"][1][0] == at(6), "a pair is not captured; the opponent lands there", c, s["tokens"])
s, c = hit([6, 6, 6, -1], 3, 3); ck(c == [], "a trio is not captured", c)
s, c = hit([6, -1, -1, -1], 3, 3); ck(c == [[0, 0]] and s["tokens"][0][0] == -1, "a single pawn is captured", c)
s, c = hit([6, 6, -1, -1], 3, 5); ck(c == [] and s["tokens"][1][0] == at(8), "an opponent may pass over a pair", c)
# 3 a star as before
s, c = hit([8, -1, -1, -1], 5, 3); ck(c == [], "a single pawn on a star is safe", c)
s, c = hit([8, -1, -1, -1], 5, 3, [3, 0, 0, 0]); ck(c == [[0, 0]], "a stage 3 pawn on a star is not", c)
s, c = hit([8, 8, -1, -1], 5, 3); ck(c == [], "a pair on a star is safe", c)
# 4 wounded pawns: exactly as on a star
for st in range(6):
    single_star = hit([8, -1, -1, -1], 5, 3, [st, 0, 0, 0])[1]
    pair = hit([6, 6, -1, -1], 3, 3, [st, st, 0, 0])[1]
    ck(bool(pair) == bool(single_star) and (len(pair) == 2 if pair else True), "stage %d pair = a star" % st, single_star, pair)
s, c = hit([6, 6, -1, -1], 3, 3, [3, 0, 0, 0]); ck(c == [[0, 0]] and s["tokens"][0][1] == 6, "one of the two wounded: only that one is captured, the healthy one stays protected by the company it had", c, s["tokens"])
# 5 the pair dissolves when one leaves
s = game([6, 6, -1, -1], [at(3), -1, -1, -1], 4); L.move(s, 0, 0, 1001)
s.update(turn=1, phase="move", die=3); L.move(s, 1, 0, 1002); ck(s["last_move"]["captured"] == [[0, 1]], "when one leaves, the one left alone is ordinary again", s["last_move"]["captured"], s["tokens"])
# 6 danger and auto_pick
opp = [at(3), -1, -1, -1]
s = game([6, 6, -1, -1], opp, 1)
ck(not L.danger(s, 0, 6, 0) and not L.danger(s, 0, 6), "danger: a pair is not in danger")
s = game([6, -1, -1, -1], opp, 1); ck(L.danger(s, 0, 6, 0) and L.danger(s, 0, 6), "danger: a single pawn is")
s = game([6, 6, -1, -1], opp, 1, [3, 0, 0, 0]); ck(L.danger(s, 0, 6, 0) and not L.danger(s, 0, 6, 1), "danger: in a pair the stage 3 pawn is, the healthy one is not")
s = game([9, 7, 30, -1], [at(6), -1, -1, -1], 2)
ck(L.danger(s, 0, 7, 1) and not L.danger(s, 0, 9, 1), "danger: the square of an own pawn is a safe place to go to")
ck(L.auto_pick(s, 0) == 1, "auto_pick: the pawn in danger joins the other one", L.auto_pick(s, 0), L.legal(s, 0))
s = game([20, 6, 6, -1], opp, 1); ck(L.auto_pick(s, 0) == 0, "auto_pick: a paired pawn counts as out of danger (the furthest moves)", L.auto_pick(s, 0))
# agreement on random boards: what a roll can capture, danger names; what is protected (star or company, not wounded), no roll captures and danger does not name
# (danger may still name a pawn that no roll reaches, because the opponent turns into its home column first: unchanged behaviour)
rng = random.Random(7); n = missed = wrong = 0
for _ in range(4000):
    mine = [rng.choice([-1, rng.randrange(1, 51), 6, 8, 30]) for _ in range(4)]; theirs = [rng.randrange(0, 51) for _ in range(4)]
    hits = [rng.choice([0, 0, 1, 3, 4]) for _ in range(4)]; base = game(mine, theirs, 1, hits)
    for i, p in enumerate(mine):
        if p < 0: continue
        can = False
        for die in range(1, 7):
            for j in range(4):
                t = copy.deepcopy(base); t.update(turn=1, die=die)
                if j in L.legal(t, 1):
                    L.move(t, 1, j, 1001)
                    can |= [0, i] in t["last_move"].get("captured", [])
        n += 1; danger = L.danger(base, 0, p, i); missed += can and not danger
        guarded = (p % 52 in L.SAFE or mine.count(p) >= 2) and hits[i] < 3
        wrong += guarded and (can or danger)
ck(not missed and not wrong, "danger and the captures agree on %d pawns of random boards" % n, missed, wrong)
print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green"); sys.exit(bool(BAD))
