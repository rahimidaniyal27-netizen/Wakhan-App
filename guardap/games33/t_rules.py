"""the rules without a browser: python3 -B t_rules.py"""
import sys, json, random, itertools, asyncio, tempfile, os, copy
sys.dont_write_bytecode = True
APP = "/home/claude/agents/g34/app"; sys.path.insert(0, APP)
import wfisk as F
K = F.K; BAD = []
def ck(ok, name, *x):
    print("OK  " if ok else "FAIL", name, *(x if not ok else ()))
    if not ok: BAD.append(name)
h = lambda s: F.hand3(s.split())
order = ["Ah Kd Js", "5h 4d 2s", "2h 2d 3s", "2h 2d As", "Kh Kd Qs", "Ah Ad Ks", "5h 3h 2h", "Ah Kh Jh", "Ah 2d 3s", "2h 3d 4s", "Qh Kd Js", "Ah Kd Qs", "Ah 2h 3h", "2h 3h 4h", "Ah Kh Qh", "2h 2d 2s", "Ah Ad As"]
order[0], order[1] = order[1], order[0]
ck(all(h(a) < h(b) for a, b in zip(order, order[1:])), "every class and the order inside it, A-2-3 lowest", [(a, b) for a, b in zip(order, order[1:]) if not h(a) < h(b)])
ck(h("Ah 9d 4s") == h("As 9c 4d") and h("Ah 9h 4h") == h("As 9s 4s") and h("2h 3d 4s") == h("3c 4c 2h"), "suits never decide")
n = {}
for c in itertools.combinations(F.DECK, 3): n[F.hand3(c)[0]] = n.get(F.hand3(c)[0], 0) + 1
ck(n == {5: 52, 4: 48, 3: 720, 2: 1096, 1: 3744, 0: 16440}, "all 22100 hands fall into the right classes", n)

class T:
    def __init__(s, people=2, seed=1, seats=None):
        s.now, s.rng = 1000.0, random.Random(seed); s.r = F.new_room("AAAAAA", 1, "a", s.now)
        for u in range(1, people + 1):
            if u > 1: F.join(s.r, u, "p%d" % u, s.now)
            s.act(u, do="seat", t=u - 1)
        F.join(s.r, 99, "w", s.now); s.on = set(range(1, people + 1)) | {99}
    def act(s, u, **a): return F.act(s.r, u, a, s.now, s.rng)
    def run(s, secs=0, until=None, each=None):
        end = s.now + secs if secs else s.now + 200
        while s.now < end and not (until and until(s.r)):
            s.now += .25; K.touch(s.r, s.on, s.now); F.tick(s.r, s.now, s.rng)
            if each: each()
        return s
    def v(s, u): return json.loads(json.dumps(F.view(s.r, u, s.now)))
    def to(s, ph, **k): return s.run(until=lambda r: r["phase"] == ph, **k)
faces = lambda v: set(__import__("re").findall('"([2-9TJQKA][shcd])"', json.dumps(v)))

# ---- the draw
t = T(); t.act(1, do="start"); d = t.r["g"]["draw"]; ck(t.r["phase"] == "draw" and all(len(c) == 3 for c in d["cards"]) and len({x for c in d["cards"] for x in c}) == 12, "12 different cards on the table")
ck(not any(faces(t.v(u)) for u in (1, 2, 99)), "nobody is told a face-down card")
t.run(.25); ck(t.act(1, do="turn", t=1) is None and faces(t.v(2)) == {d["cards"][0][1]} == faces(t.v(99)), "a turned card is seen by everybody at once"); ck(t.act(1, do="turn", t=1) == "target" and t.act(99, do="turn", t=0) == "no", "no card twice, no watcher")
at = t.now; t.run(until=lambda r: sum(d["open"][0]) == 2); ck(8 <= t.now - at <= 8.5, "8 s after the last one the server turns the next", t.now - at)
seen = []; t2 = T(seed=5); t2.act(1, do="start"); st = t2.now
t2.run(12, each=lambda: seen.extend((t2.now - st, s) for s in (2, 3) if t2.r["g"]["draw"] and sum(t2.r["g"]["draw"]["open"][s]) > sum(x[1] == s for x in seen)))
gaps = [b[0] - a[0] for s in (2, 3) for a, b in zip([x for x in seen if x[1] == s], [x for x in seen if x[1] == s][1:])]; ck(len(seen) == 6 and all(.75 <= g <= 2.3 for g in gaps), "robots turn theirs after 0.8 to 2 s each", seen)
t3 = T(seed=5); t3.act(1, do="start"); t3.on.discard(2); t3.run(20); ck(all(t3.r["g"]["draw"]["open"][1]) if t3.r["g"]["draw"] else True, "somebody without a connection is not waited for long")
# ties
t = T(seed=3); t.act(1, do="start"); d = t.r["g"]["draw"]; d["cards"] = [["Ah", "Kd", "9s"], ["2h", "3d", "7s"], ["As", "Kc", "9d"], ["4h", "3c", "7d"]]
t.to("drawn"); ck(t.r["g"]["draw"]["win"] == [0, 2] and t.r["g"]["caller"] is None and t.v(1)["caller"] is None, "equal best hands: no winner yet"); t.to("draw"); d = t.r["g"]["draw"]
ck([len(c) for c in d["cards"]] == [3, 0, 3, 0] and d["no"] == 2 and not [c for c in t.v(2)["mine"]["can"] if c["do"] == "turn"] and [c for c in t.v(1)["mine"]["can"] if c["do"] == "turn"], "only the two of them draw again")
d["cards"][0], d["cards"][2] = ["2s", "3c", "8h"], ["2d", "2c", "8d"]; t.to("drawn"); at = t.now; ck(t.r["g"]["caller"] == 2 and t.v(1)["caller"] == 2, "then one wins"); t.to("deal"); ck(3 <= t.now - at <= 3.3 and t.r["g"]["caller"] == 2, "3 s later the first deal, by that seat")

# ---- the deal
def table(caller=0, seed=7, people=2):
    t = T(seed=seed, people=people); t.act(1, do="start"); g = t.r["g"]; c = [["2h", "3d", "7s"], ["2s", "3c", "8h"], ["4h", "3h", "7d"], ["4s", "5d", "9c"]]; c[caller] = ["Ah", "Ad", "As"]; g["draw"]["cards"] = c; t.to("deal"); return t
def secrets(t, name):
    """what every person is told must be inside what they may know"""
    g, r = t.r["g"], t.r; bad = []
    for u in (1, 2, 99):
        s = K.seat_of(r, u); v = t.v(u); k = F.SUM[g["batch"]]
        may = set() if s is None else set(g["hands"][s][:k]) if r["phase"] not in ("play", "take") else set(g["hands"][s])
        if g["blind"] and s == g["caller"]: may -= set(g["hands"][s][k - 4:k])
        if r["phase"] == "show": may.add(g["luck"]["c"])
        may |= {c for _, c in g["trick"] + (g["prev"] or [])}
        if g["draw"]: may |= {c for cs, os_ in zip(g["draw"]["cards"], g["draw"]["open"]) for c, o in zip(cs, os_) if o}
        if faces(v) - may: bad.append((r["phase"], g["batch"], u, faces(v) - may))
        if v["phase"] == "deal" and len(v["mine"]["new"]) != (0 if s is None or g["blind"] and s == g["caller"] else F.BATCH[g["batch"] - 1]): bad.append(("new", g["batch"], u))
    if bad and name not in BAD: BAD.append(name); print("FAIL", name, bad[:3])
t = table(); g = t.r["g"]; ck(len({c for h in g["hands"] for c in h}) == 52 and all(len(x) == 13 for x in g["hands"]), "52 cards, 13 each")
ck([len(t.v(u)["mine"]["hand"]) for u in (1, 2)] == [0, 0] and [len(t.v(u)["mine"]["new"]) for u in (1, 2)] == [5, 5], "part 1: five on their way"); ck(t.act(1, do="pick", t="s") == "no", "no trump before the cards have landed")
at = t.now; t.to("pick"); ck(3.9 <= t.now - at <= 4.3 and t.r["until"] - t.now == 25, "the clock starts when they have landed", t.now - at, t.r["until"] - t.now)
ck([len(t.v(u)["mine"]["hand"]) for u in (1, 2)] == [5, 5] and t.v(1)["n"] == [5] * 4, "five for everybody, then it waits"); t.run(5); ck(t.r["phase"] == "pick", "still waiting")
ck(t.act(1, do="pick", t="h") is None and t.r["phase"] == "deal" and g["batch"] == 2, "a suit: part 2"); steps = []
t.run(until=lambda r: r["phase"] == "play", each=lambda: (secrets(t, "suit: secrets"), steps.append((g["batch"], len(t.v(2)["mine"]["hand"])))))
ck(sorted(set(steps)) == [(2, 5), (3, 9), (3, 13)] and g["turn"] == 0 and g["trump"] == "h", "4, then 4, then play", set(steps))
# by chance, second part
def luck(t): t.to("pick"); return t.act(1, do="luck")
t = table(); g = t.r["g"]; ck(luck(t) is None, "by chance"); t.to("blind", each=lambda: secrets(t, "chance: secrets")); secrets(t, "blind: secrets"); c = g["hands"][0][5 + 2]
ck(t.r["until"] - t.now == 12 and t.act(2, do="blind", t=0) == "no" and t.act(1, do="blind", t=4) == "target" and t.act(1, do="pick", t="s") == "no", "12 s; only the caller, only 0-3"); v = t.v(2); ck(v["blind"] and v["n"] == [9] * 4 and v["turn"] == 0, "the others know that four lie face down")
ck(t.act(1, do="blind", t=2) is None and t.r["phase"] == "show" and g["trump"] == c[1] and t.v(99)["luck"] == {"c": c, "i": 2} and c not in t.v(1)["mine"]["hand"] and len(t.v(1)["mine"]["hand"]) == 8, "the picked card is the trump and everybody sees it"); secrets(t, "show: secrets")
at = t.now; t.to("deal"); ck(2.5 <= t.now - at <= 2.75 and c in t.v(1)["mine"]["hand"], "2.5 s, then it is in the hand"); t.to("play", each=lambda: secrets(t, "after chance: secrets")); ck(g["turn"] == 0 and len(t.v(1)["mine"]["hand"]) == 13, "part 3, play")
# not from these, then part three
t = table(); g = t.r["g"]; luck(t); t.to("blind"); ck(t.act(1, do="skip") is None and t.r["phase"] == "deal" and g["batch"] == 3 and len(t.v(1)["mine"]["hand"]) == 9, "not from these: the four are in the hand, part 3 comes"); t.to("blind", each=lambda: secrets(t, "part 3: secrets")); secrets(t, "blind 3: secrets"); c = g["hands"][0][9 + 3]
t2 = copy.deepcopy(t); ck(t.act(1, do="blind", t=3) is None and g["trump"] == c[1], "a pick in part 3"); t.to("play"); ck(len(t.v(1)["mine"]["hand"]) == 13, "play")
g = t2.r["g"]; ck(t2.act(1, do="skip") is None and t2.r["phase"] == "pick" and t2.r["until"] - t2.now == 12 and len(t2.v(1)["mine"]["hand"]) == 13 and t2.act(1, do="luck") == "no", "I name it myself: all 13, a suit, 12 s"); secrets(t2, "last pick: secrets")
t3 = copy.deepcopy(t2); t3.to("play"); ck(t3.r["g"]["trump"] == F.robot_pick(g["hands"][0]), "no answer: the longest suit of all 13"); ck(t2.act(1, do="pick", t="c") is None and t2.r["phase"] == "play", "a suit: play at once")
# time runs out
got = set()
for seed in range(40):
    t = table(seed=seed); g = t.r["g"]; luck(t); t.to("blind"); part = 2
    if seed % 2: t.act(1, do="skip"); t.to("blind"); part = 3
    at = t.now; t.to("show"); i = g["luck"]["i"]; got.add(i)
    if not (12 <= t.now - at <= 12.25 and g["luck"]["c"] == g["hands"][0][F.SUM[part] - 4 + i] and g["trump"] == g["luck"]["c"][1]): ck(False, "time out", seed, t.now - at); break
ck(got == {0, 1, 2, 3}, "no answer in 12 s: one of the four at random", got)
# robots as callers, whole games, all the time nobody learns anything
for seed in range(60):
    t = T(seed=seed); t.act(1, do="start"); rounds = set()
    def bot():
        r = t.r; secrets(t, "whole game: secrets"); rounds.add((r["g"]["round"], r["g"]["caller"])); json.dumps(r)
        for u in (1, 2):
            c = {c["do"]: c for c in F.can(r, u)}
            for k in ("turn", "luck", "blind", "skip", "pick", "play", "back"):
                if k in c and t.rng.random() < .3: t.act(u, **({"do": k, "t": t.rng.choice(c[k]["t"])} if "t" in c[k] else {"do": k})); break
    t.run(until=lambda r: r["phase"] == "over", each=bot) if False else None
    for _ in range(6000):
        t.now += .25; K.touch(t.r, t.on, t.now); F.tick(t.r, t.now, t.rng); bot()
        if t.r["phase"] == "over": break
    else: ck(False, "a game does not end", seed)
ck(not BAD, "60 whole games with people who take chances")
# ---- the server was away, nobody there, somebody comes late
for ph, go in (("draw", 0), ("deal", 0), ("pick", 0), ("blind", 1), ("show", 1)):
    t = T() if ph == "draw" else table()
    if ph == "draw": t.act(1, do="start")
    if go: luck(t); t.to("blind"); go and ph == "show" and t.act(1, do="blind", t=0)
    elif ph == "pick": t.to("pick")
    t.run(1) if ph != "show" else None; r = json.loads(json.dumps(t.r)); a = t.v(1); left = r["until"] - t.now; F.shift(r, 500, t.now + 500); F.tick(r, t.now + 500, t.rng); b = json.loads(json.dumps(F.view(r, 1, t.now + 500)))
    cut = lambda v: {k: x for k, x in v.items() if k not in ("ver", "now", "until", "deal", "draw")}; ck(cut(a) == cut(b) and abs(r["until"] - t.now - 500 - left) < .01 and (ph != "deal" or abs(b["deal"]["at"] - a["deal"]["at"] - 500) < .01), "a restart in %s: the same picture, the same time left" % ph)
    t.on = set(); t.run(20); a = json.dumps([t.r["phase"], t.r["g"]["hands"], t.r["g"]["trump"], t.r["g"]["batch"], t.r["g"]["draw"] and t.r["g"]["draw"]["open"]]); t.run(300); ck(a == json.dumps([t.r["phase"], t.r["g"]["hands"], t.r["g"]["trump"], t.r["g"]["batch"], t.r["g"]["draw"] and t.r["g"]["draw"]["open"]]), "%s: the cards wait while nobody is there" % ph, t.r["phase"])
t = table(); luck(t); t.to("blind"); t.act(1, do="leave"); ck(t.act(99, do="seat", t=0) is None and not faces({"m": t.v(99)["mine"]["hand"]}) & set(t.r["g"]["hands"][0][5:9]), "who takes the caller's place finds the four still face down")
# ---- tables of the old version
import importlib.util
sp = importlib.util.spec_from_file_location("old", APP + "/../fisk/src.orig/wfisk.py"); O = importlib.util.module_from_spec(sp)
src = open(APP + "/../fisk/src.orig/wfisk.py").read(); O.__file__ = APP + "/wfisk.py"; exec(compile(src, "old", "exec"), O.__dict__)
rooms, rng = [], random.Random(2)
for i, want in enumerate(("lobby", "pick", "play", "take", "end", "over")):
    r = O.new_room("ROOM%02d" % i, 10 + i, "x", 1000.0); O.act(r, 10 + i, {"do": "seat", "t": 0}, 1000.0, rng); now = 1000.0
    if want != "lobby":
        O.act(r, 10 + i, {"do": "start"}, now, rng)
        while r["phase"] != want: now += .25; O.K.touch(r, {10 + i}, now); O.tick(r, now, rng)
    rooms.append(r)
fn = tempfile.mktemp(); json.dump({"state": 101, "at": 1500.0, "rooms": rooms}, open(fn, "w"))
async def old():
    st = F.Store({}, fn); st.clock = lambda: 1600.0; await st.open(); ck(sorted(st.rooms) == sorted(r["code"] for r in rooms), "six old tables load", list(st.rooms)); st.task and st.task.cancel(); return st
st = asyncio.run(old())
for r in st.rooms.values():
    u, now, ph = r["host"], 1600.0, r["phase"]; v = F.view(r, u, now); ck(v["me"] == 0, "old table in %s" % ph)
    if ph in ("lobby", "over"): continue
    while r["phase"] != "over" and now < 9000: now += .25; K.touch(r, {u}, now); F.tick(r, now, rng); json.dumps(F.view(r, u, now))
    ck(r["phase"] == "over", "... is played to its end")
# ---- the waiting room
t = T(); r = t.r; t.on = {2, 99}; t.run(590); ck(K.seat_of(r, 1) == 0 and r["host"] == 1, "590 s away: the seat and the host role are kept"); t.run(15); ck(K.person(r, 1) is None and r["host"] == 2, "605 s: gone")
t = T(); t.act(1, do="stand"); t.on = {2}; t.run(118); a = t.r["host"]; t.run(6); ck(a == 1 and t.r["host"] == 2, "a host who only watches: two minutes as before")
t = table(); t.on = {2, 99}; t.run(125); ck(t.r["host"] == 2, "during play the host role goes on after two minutes as before")
print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green"); sys.exit(bool(BAD))
