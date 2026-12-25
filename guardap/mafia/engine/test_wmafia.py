"""python test_wmafia.py [games]: the rules, the refusals, the secrets, random games and the routes of wmafia.py.
One line per group, `ok N` at the end (N groups). `games` = random games per table size, 3000 if not given."""
import asyncio
import collections
import itertools
import json
import marshal
import os
import random
import re
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aiohttp                                                       # noqa: E402
from aiohttp import web                                              # noqa: E402
import wmafia as M                                                   # noqa: E402

GAMES = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
UID = 1000                                                           # the person on seat s of a Table is UID + s
MAFIA = ("capone", "magician", "bomber", "mafia")
ALL12 = "capone magician bomber zodiac doctor detective pro gunner guard ocean citizen citizen"
#        0      1        2      3      4      5         6   7      8     9     10      11
DICE = random.Random(0)                                              # for actions that do not roll any
CHECKS = 0


def eq(a, b, what=""):
    global CHECKS
    CHECKS += 1
    assert a == b, "%s: %r != %r" % (what, a, b)


def yes(x, what=""):
    global CHECKS
    CHECKS += 1
    assert x, what


def sit(r, uid, s, now, name="x"):
    """everybody comes in as a spectator and takes a place from there"""
    eq(M.join(r, uid, name, now), None)
    eq(M.act(r, uid, {"do": "seat", "t": s}, now, DICE), None, (uid, s))


def lobby(n, now=0.0, **opts):
    """a table for 16 with the people 1..n on the seats 0..n-1; person 1 opened it"""
    r = M.new_room("AAAAAA", 1, "n1", now)
    eq(M.set_opts(r, dict({"size": 16}, **opts)), None)
    for u in range(1, n + 1):
        sit(r, u, u - 1, now, "n%d" % u)
    return r


class Table:
    """a running game with known cards (cards[i] on seat i) and a clock that only moves when told to; `s` of a spectator is 50 or more"""

    def __init__(self, cards, seed=7, watch=0, **opts):
        cards = cards.split()
        self.rng, self.now, self.away = random.Random(seed), 5000.0, set()
        r = self.r = M.new_room("TESTED", UID, "P0", self.now)
        eq(M.set_opts(r, dict({"intro": False, "size": 16}, **opts)), None)
        for s in range(len(cards)):
            sit(r, UID + s, s, self.now, "P%d" % s)
        self.come(*range(50, 50 + watch))
        eq(self.do(0, "start"), None)
        self.g = r["g"]
        self.g["role"][:len(cards)] = cards
        self.g["first"] = 0

    def come(self, *who):
        """through the link, for the first time or again"""
        for s in who:
            eq(M.join(self.r, UID + s, "P%d" % s, self.now), None)
        M.tick(self.r, self.now, self.rng)
        return self

    def do(self, s, do, **a):
        return M.act(self.r, UID + s, dict(a, do=do), self.now, self.rng)

    def ok(self, s, do, **a):
        eq(self.do(s, do, **a), None, (self.r["phase"], s, do, a))
        return self

    def no(self, err, s, do, **a):
        M.touch(self.r, (UID + s,), self.now)                        # being there is no change, that is not what is meant here
        M.tick(self.r, self.now, self.rng)
        before = json.dumps(self.r)
        eq(self.do(s, do, **a), err, (self.r["phase"], s, do, a))
        eq(json.dumps(self.r), before, "a refused action changed something")
        return self

    def wait(self, secs):
        """the time goes on in steps of the ticker; everybody but `away` keeps polling"""
        end = self.now + secs
        while self.now < end - 1e-9:
            self.now = min(end, self.now + 0.25)
            M.touch(self.r, {u for u in M.people(self.r) if u - UID not in self.away}, self.now)
            M.tick(self.r, self.now, self.rng)
        return self

    def skip(self):
        """to the end of the phase, or of the turn in it"""
        return self.wait(self.r["until"] - self.now)

    def to(self, phase, day=None):
        """the first time that this phase comes up from now on"""
        for _ in range(500):
            if self.r["phase"] == phase and day in (None, self.g["day"]):
                return self
            assert self.r["phase"] != "over", "over before " + phase
            self.skip()
        raise AssertionError("never came to " + phase)

    def seat(self, card):
        return self.g["role"].index(card)

    def choose(self, **k):
        """night choices by their owner: shot=3, save=[1, 2], bomb=(5, 2), guns=[(3, True)]"""
        for key, t in k.items():
            s, x = M.decider(self.g) if key == "shot" else self.seat(M.NIGHT[key]), {}
            if key == "bomb":
                t, x = t[0], {"code": t[1]}
            if key == "guns":
                t, x = [y[0] for y in t], {"real": [y[1] for y in t]}
            self.ok(s, "night", k=key, t=t, **x)
        return self

    def dawn(self, night=None, **k):
        """to the night (the next one, or number `night`), choose, sleep: who died"""
        if self.r["phase"] == "night" and night in (None, self.g["night"]) and self.g["night"]:
            pass
        else:
            self.to("night", night if night is not None else max(1, self.g["day"]))
        self.choose(**k).skip()
        eq(self.r["phase"], "morning")
        return sorted(self.g["died"])

    def view(self, s):
        return json.loads(json.dumps(M.view(self.r, UID + s, self.now)))

    def can(self, s, do, k=None):
        return next((c for c in self.view(s)["mine"]["can"] if c["do"] == do and c.get("k") == k), None)

    def vote(self, seat, n, day=None):
        """n people want this seat out in the first vote; goes on to what comes after the vote"""
        self.to("vote", day)
        while self.r["phase"] == "vote":
            if self.g["vote"]["cand"] == seat:
                for s in [s for s in self.g["live"] if s != seat][:n]:
                    self.ok(s, "vote", t=seat, on=True)
            self.skip()
        return self


def hear(t, talk=(), nxt=(), all=None, room="day", **more):
    """`links` in seats: who talks, who is next, who takes part in the voice (None: everybody who is here and online)"""
    all = [p["uid"] for p in t.r["seats"] + t.r["watch"] if p and p["on"]] if all is None else [UID + s for s in all]
    return dict({"talk": [UID + s for s in talk], "next": [UID + s for s in nxt], "all": all, "room": room}, **more)


# ---------------- the rules one by one ----------------
def t_tables():
    want = {4: "capone|doctor detective|1", 5: "capone|doctor detective|2", 6: "capone|doctor detective pro|2",
            7: "capone magician|doctor detective pro|2", 8: "capone magician|doctor detective pro|3",
            9: "capone magician|doctor detective pro gunner|3", 10: "capone magician|zodiac doctor detective pro gunner guard|2"}
    town = "zodiac doctor detective pro gunner guard ocean"
    for n in range(11, 17):
        want[n] = "capone magician bomber%s|%s|%d" % (" mafia" if n > 14 else "", town, n - 10 if n < 15 else n - 11)
    for n in range(4, 17):
        evil, rest, cit = want[n].split("|")
        eq(sorted(M.ROLES[n]), sorted(evil.split() + rest.split() + ["citizen"] * int(cit)), n)
        eq(len(M.ROLES[n]), n)
        r = lobby(n)
        eq(M.act(r, 1, {"do": "start"}, 0.0, random.Random(n)), None)
        eq(sorted(x for x in r["g"]["role"] if x), sorted(M.ROLES[n]), "dealt")
        eq(M.view(r, 1, 0.0)["opts"]["intro"], n >= 7, "introduction day by default from 7 on")
    seen = set()
    for seed in range(300):                                          # everybody gets every card and starts first sometimes
        r = lobby(4)
        M.act(r, 1, {"do": "start"}, 0.0, random.Random(seed))
        seen |= {(s, r["g"]["role"][s]) for s in range(4)} | {r["g"]["first"]}
    eq(len(seen), 4 * 4 + 4)


def t_lobby():
    now, rng = 100.0, random.Random(1)
    r = lobby(3, now)

    def do(uid, do, **a):
        return M.act(r, uid, dict(a, do=do), now, rng)

    def can(uid):
        return {c["do"]: c for c in M.view(r, uid, now)["mine"]["can"]}
    eq(do(1, "start"), "few")
    for u in range(4, 17):
        sit(r, u, u - 1, now)
    ver = r["ver"]
    eq(M.join(r, 5, "x", now), None)
    eq((len(M.people(r)), M.seat_of(r, 5), r["ver"] > ver), (16, 4, True), "who is here already stays where they are")
    eq(can(3)["seat"]["t"], [])
    eq(do(9, "leave"), None)
    eq(M.view(r, 9, now), None)
    eq(do(9, "leave"), "not_in_room")
    eq(can(3)["seat"]["t"], [8])
    for bad in (0, 2, 16, -1, "8", 8.0, True, None, [8]):
        eq(do(3, "seat", t=bad), "target", bad)
    eq(do(3, "seat", t=8), None)
    eq((M.seat_of(r, 3), r["seats"][2]), (8, None))
    eq(set(can(3)), {"leave", "say", "mic", "seat", "stand"})
    eq(set(can(1)), {"leave", "say", "mic", "seat", "stand", "opts", "kick", "host", "start"})
    for a in ({"do": "opts", "opts": {"talk": 30}}, {"do": "kick", "t": 4}, {"do": "host", "t": 4}, {"do": "start"}):
        eq(M.act(r, 3, a, now, rng), "host")
    for bad in ({"talk": 31}, {"talk": 45.0}, {"talk": True}, {"intro": 1}, {"reveal": None}, {"x": 1}, [], None, "talk",
                {"size": 4}, {"size": 9}, {"size": 18}, {"size": 12.0}, {"size": "12"}, {"size": None}, {"talk": 30, "size": 7}):
        eq(do(1, "opts", opts=bad), "bad", bad)
    eq(do(1, "opts", opts={"talk": 60, "reveal": True, "intro": False}), None)
    eq(M.view(r, 3, now)["opts"], {"size": 16, "talk": 60, "intro": False, "reveal": True, "auto": False})
    eq(do(1, "opts", opts={"intro": None}), None)
    eq(M.view(r, 3, now)["opts"]["intro"], True, "15 people")
    eq(do(1, "kick", t=0), "target")
    eq(do(1, "kick", t=4), None)
    eq((M.person(r, 5), M.join(r, 5, "x", now + 119)), (None, "kicked"))
    eq((M.join(r, 5, "x", now + 121), M.seat_of(r, 5), do(5, "seat", t=2)), (None, None, None))
    eq((M.seat_of(r, 5), do(1, "host", t=4), do(1, "host", t=2)), (2, "target", None))
    eq((r["host"], do(1, "start"), do(5, "leave"), r["host"]), (5, "host", None, 4), "the host leaves: the next seat")
    # microphones: eight at most, only in the lobby and when the game is over
    on = [u for u in M.people(r) if do(u, "mic", on=True) is None]
    eq((len(on), len(M.view(r, on[0], now)["links"]["talk"])), (8, 8))
    late = next(u for u in M.people(r) if u not in on)
    eq((do(late, "mic", on=True), "mic" in can(late), do(on[0], "mic", on=1)), ("full", False, "bad"))
    eq((do(on[0], "mic", on=False), do(late, "mic", on=True)), (None, None))
    now += 13
    M.touch(r, set(M.people(r)) - {late}, now)
    M.tick(r, now, rng)
    eq(M.view(r, on[1], now)["links"]["talk"], on[1:], "away: the microphone is off")
    M.touch(r, {late}, now)
    # an absent host is replaced, but only by somebody who is there; ghosts get no card
    host = r["host"]
    now += 119
    here = [u for u in M.people(r) if u != host][:5]
    M.touch(r, here, now)
    M.tick(r, now, rng)
    eq((r["host"], [p["on"] for p in r["seats"] if p].count(True)), (host, 5))
    now += 2
    M.tick(r, now, rng)
    eq((r["host"] in here, sorted(M.people(r))), (True, sorted(here)), "their places are free for others")
    eq(can(r["host"])["start"]["n"], 5)
    eq((do(r["host"], "start"), r["phase"], sorted(M.people(r)), r["g"]["n"]), (None, "deal", sorted(here), 5))
    eq(M.view(r, host, now), None)
    for a in ("seat", "stand", "opts", "kick", "host", "start", "again", "mic", "vote", "shake", "night", "code"):
        eq(do(r["host"], a, t=3), "phase", a)
    for a in (None, 5, [], "", "x", {"do": 1}, {"do": ["leave"]}, {"do": None}, {"t": 1}, {"do": {}}):
        eq(M.act(r, r["host"], a, now, rng), "bad", a)
    # three are not enough: nobody is thrown out by the attempt. With enough people whoever is away for more than 90 s gets no card
    r, now = lobby(4), 95.0
    M.touch(r, {1, 2, 3}, now)
    eq((do(1, "start"), len(M.people(r)), "start" in can(1)), ("few", 4, False))
    sit(r, 5, 9, now)
    eq((do(1, "start"), r["g"]["live"], M.people(r)), (None, [0, 1, 2, 9], [1, 2, 3, 5]))


def log_of(t, until, limit=4000):
    """[(phase, who, seconds)] measured with the 0.25 s clock"""
    out, last, at = [], None, t.now

    def key():
        g, ph = t.g, t.r["phase"]
        if g["turn"]:
            return ph, (g["turn"]["kind"], g["turn"]["seat"])
        return ph, g["vote"]["cand"] if ph == "vote" else g["bomb"]["step"] if ph == "bomb" else None
    last = key()
    while not until(t):
        t.wait(0.25)
        k = key()
        if k != last:
            out.append((*last, t.now - at))
            last, at = k, t.now
        limit -= 0.25
        assert limit > 0, "endless"
    return out


def t_flow():
    t = Table(ALL12, intro=True)
    eq(t.view(0)["mine"]["role"], "capone")
    got = log_of(t, lambda t: t.r["phase"] == "talk" and t.g["day"] == 2 and t.g["turn"]["seat"] == 3)
    want = [("deal", None, 12)] + [("talk", ("talk", s), 20) for s in range(12)] + [("night", None, 25), ("morning", None, 8)]
    want += [("talk", ("talk", s % 12), 45) for s in range(1, 13)] + [("vote", s, 4) for s in range(12)]
    want += [("out", None, 5), ("night", None, 35), ("morning", None, 8), ("talk", ("talk", 2), 45)]
    eq(got, want)
    for talk, chal in ((30, 20), (45, 30), (60, 30)):
        t = Table("capone doctor detective citizen citizen", talk=talk).to("talk")
        t.ok(3, "hand", on=True).ok(0, "give", t=3)
        t.wait(1)
        got = log_of(t, lambda t: t.r["phase"] == "out")
        want = [("talk", ("talk", 0), talk - 1), ("talk", ("chal", 3), chal)] + [("talk", ("talk", s), talk) for s in range(1, 5)]
        eq(got, want + [("vote", s, 5) for s in range(5)], talk)
    t = Table("capone doctor detective citizen citizen")
    eq(log_of(t, lambda t: t.r["phase"] == "talk"), [("deal", None, 12), ("night", None, 20), ("morning", None, 8)], "no introduction")
    # nine living: 4 s, eight: 5 s. The first speaker moves on by one LIVING seat
    t = Table("capone magician doctor detective pro gunner citizen citizen citizen").to("vote")
    eq(t.r["until"] - t.now, 4)
    eq(t.dawn(shot=1 + 5), [6])
    t.to("talk")
    eq([t.g["turn"]["seat"]] + t.g["queue"], [1, 2, 3, 4, 5, 7, 8, 0])
    eq(t.to("vote").r["until"] - t.now, 5)
    t.dawn(shot=2)
    eq([t.to("talk").g["turn"]["seat"]] + t.g["queue"], [3, 4, 5, 7, 8, 0, 1])
    # the rest of a day: defence, second vote, last words
    t = Table("capone magician doctor detective pro citizen citizen citizen", talk=60).vote(5, 4)
    got = log_of(t, lambda t: t.r["phase"] == "vote2")
    eq(got, [("defence", ("def", 5), 60)])
    for s in (0, 1, 2, 3):
        t.ok(s, "vote2", t=5)
    got = log_of(t, lambda t: t.r["phase"] == "morning")
    eq(got, [("vote2", None, 8), ("out", None, 8), ("last", ("last", 5), 15), ("night", None, 35)])


def t_talk():
    t = Table("capone magician doctor detective pro citizen citizen citizen", intro=True).to("talk")
    eq((t.g["day"], t.can(1, "hand"), t.can(1, "sign")), (0, None, {"do": "sign", "cur": 0}), "introduction: no challenge")
    t.no("no", 1, "hand").no("no", 1, "done").no("no", 0, "sign", v=1).no("no", 0, "give", t=1).no("no", 0, "shoot", t=1)
    t.to("talk", 1)
    a = t.g["turn"]["seat"]
    b, c, d = t.g["queue"][:3]
    t.no("no", a, "hand").no("no", a, "give", t=b).no("no", b, "give", t=c).no("bad", b, "hand", on=1)
    t.ok(b, "hand", on=True).ok(c, "hand", on=True).ok(d, "hand", on=True).ok(d, "hand", on=False).ok(d, "hand", on=False)
    eq((t.view(6)["hands"], t.can(a, "give")["t"], t.can(b, "hand")["cur"]), ([b, c], [b, c], True))
    t.no("target", a, "give", t=d).no("target", a, "give", t=a)
    t.ok(a, "give", t=c)
    eq((t.view(6)["given"], t.view(6)["hands"], t.view(6)["links"]["next"]), (c, [], [UID + c]))
    t.no("no", a, "give", t=b).no("no", b, "hand")
    t.ok(b, "sign", v=1).ok(c, "sign", v=-1).ok(d, "sign", v=1).ok(d, "sign", v=0).no("bad", d, "sign", v=2).no("bad", d, "sign", v=True)
    eq(t.view(6)["signs"], {str(b): 1, str(c): -1})
    t.ok(a, "done")
    v = t.view(6)
    eq((v["turn"]["kind"], v["turn"]["seat"], v["turn"]["by"], v["signs"], v["turn"]["left"][0]), ("chal", c, a, {}, b), "at once, signs gone")
    t.no("no", d, "hand").no("no", c, "give", t=d).ok(a, "sign", v=1).ok(c, "done")
    eq((t.g["turn"]["seat"], t.g["turn"]["kind"]), (b, "talk"))
    # the one with the challenge leaves: the speaker may choose again
    t.ok(c, "hand").ok(b, "give", t=c).ok(c, "leave")
    eq((t.g["given"], t.view(b).get("given")), (None, None))
    t.ok(d, "hand").ok(b, "give", t=d).skip()
    eq((t.g["turn"]["seat"], t.g["turn"]["kind"]), (d, "chal"))
    # a speaker who is away is skipped after 5 s, one who comes back in time goes on
    t = Table("capone magician doctor detective pro citizen citizen citizen").to("talk")
    t.away = {1, 2}
    t.wait(20)
    eq([s for s in range(8) if not t.view(0)["seats"][s]["on"]], [1, 2])
    t.ok(0, "done")
    eq((t.g["turn"]["seat"], t.view(0)["turn"]["skip"] - t.now), (1, 5))
    t.away = {2}
    t.wait(3)
    eq((t.g["turn"]["seat"], "skip" in t.view(0)["turn"]), (1, False), "back in time")
    t.ok(1, "done").wait(4.75)
    eq(t.g["turn"]["seat"], 2)
    t.wait(0.25)
    eq(t.g["turn"]["seat"], 3, "skipped")
    t.away = {3}
    t.wait(12.25)
    eq((t.g["turn"]["seat"], t.view(0)["seats"][3]["on"]), (3, False))
    t.wait(5)
    eq(t.g["turn"]["seat"], 4, "went away in the middle of the turn")


def t_guns():
    cards = "capone magician bomber zodiac doctor detective pro gunner guard ocean citizen citizen"
    t = Table(cards)
    t.to("night", 1)
    eq(t.can(7, "night", "guns"), {"do": "night", "k": "guns", "t": [s for s in range(12) if s != 7], "n": 2, "cur": [], "stock": 2, "real": []})
    for x, err in (({"t": [7], "real": [True]}, "target"), ({"t": [1, 1], "real": [True, True]}, "target"), ({"t": [1, 2, 3], "real": [False] * 3}, "target"),
                   ({"t": [1, 2], "real": [True]}, "bad"), ({"t": [1]}, "bad"), ({"t": [1], "real": [1]}, "bad"), ({"t": [12], "real": [True]}, "target")):
        t.no(err, 7, "night", k="guns", **x)
    t.dawn(guns=[(5, True), (6, False)])
    eq([t.view(s)["mine"].get("gun") for s in (5, 6, 7, 4)], [True, True, None, None])
    eq((t.view(7)["mine"]["left"], t.view(7)["mine"]["gave"]), ({"guns": 1}, [{"s": 5, "real": True}, {"s": 6, "real": False}]))
    t.to("talk", 2)
    while t.g["turn"]["seat"] != 5:
        t.no("no", 5, "shoot", t=1).skip()
    # a real one: the target is out, the side is shown even without `reveal`, the speaker's clock stands still for 6 s
    t.wait(5)
    left = t.g["turn"]["until"] - t.now
    for bad in (5, 12, None, "3", [3]):
        t.no("target", 5, "shoot", t=bad)
    t.no("no", 7, "shoot", t=3).ok(8, "hand").ok(6, "hand").ok(5, "give", t=6).ok(5, "shoot", t=6)
    v = t.view(11)
    eq((v["shot"], v["phase"], v["until"] - t.now), ({"from": 5, "t": 6, "real": True, "side": "c"}, "talk", 6))
    eq((v["seats"][6]["alive"], v["seats"][6]["side"], v["turn"]["left"][0], "given" in v), (False, "c", 7, False), "the order is repaired")
    t.no("no", 5, "done").no("no", 5, "shoot", t=1).no("dead", 6, "hand").wait(6)
    eq((t.g["shot"], t.g["turn"]["until"] - t.now, t.can(5, "shoot"), t.g["turn"]["seat"]), (None, left, None, 5), "fired once")
    # the blank was in the hands of the one who died; the evening takes the rest back
    t.dawn(guns=[(5, True), (0, False)])
    eq(t.view(7)["mine"]["left"], {"guns": 0})
    t.to("talk", 3)
    while t.g["turn"]["seat"] != 0:
        t.skip()
    t.ok(0, "shoot", t=5)
    eq((t.view(11)["shot"], 5 in t.g["live"]), ({"from": 0, "t": 5, "real": False}, True), "blank")
    yes("side" not in t.view(11)["seats"][5])
    t.to("night", 3)
    eq((t.g["stock"], t.g["guns"], t.view(5)["mine"].get("gun")), (1, [], None), "not fired: back at the end of the day")
    # the holder of a real gun dies the same night: it goes back at once
    t.dawn(guns=[(11, True)], shot=11)
    eq((t.g["stock"], t.g["guns"]), (1, []))
    # used up: no real one is left, blanks always are
    t.dawn(guns=[(10, True)])
    t.to("talk")
    while t.g["turn"]["seat"] != 10:
        t.skip()
    t.ok(10, "shoot", t=3)                                           # a real gun also takes the zodiac
    eq((3 in t.g["live"], t.view(0)["seats"][3]["side"]), (False, "z"))
    t.to("night")
    t.no("stock", 7, "night", k="guns", t=[1], real=[True]).ok(7, "night", k="guns", t=[1, 2], real=[False, False])
    # a challenge counts as speaking, the introduction and a defence do not; the last mafia falls: over after the 6 s
    t = Table("capone doctor detective gunner citizen citizen")
    t.dawn(guns=[(4, True)])
    t.to("talk", 2)
    s = t.g["turn"]["seat"]
    t.ok(4, "hand").ok(s, "give", t=4).ok(s, "done").ok(4, "shoot", t=0).wait(5.75)
    eq((t.r["phase"], t.g["win"], "over" in t.view(1)), ("talk", "c", False), "the win is not shown before its time")
    t.wait(0.25)
    eq((t.r["phase"], t.view(1)["over"]["win"]), ("over", "c"))
    t = Table("capone doctor detective gunner citizen citizen")
    t.dawn(guns=[(5, True)])
    t.vote(5, 3)
    eq((t.r["phase"], t.can(5, "shoot"), t.can(5, "done")), ("defence", None, {"do": "done"}))
    # the shooter leaves during the 6 s: the turn ends with them
    t = Table("capone doctor detective gunner citizen citizen citizen")
    t.dawn(guns=[(5, False)])
    t.to("talk", 2)
    while t.g["turn"]["seat"] != 5:
        t.skip()
    t.ok(5, "shoot", t=1).ok(5, "leave").wait(3)
    eq((t.g["turn"]["seat"], t.g["shot"] is not None), (5, True))
    t.wait(3)
    eq((t.g["turn"]["seat"], t.g["shot"]), (6, None))


def t_vote():
    t = Table("capone magician doctor detective pro citizen citizen").to("vote")     # 7 living: 4 hands
    v = t.view(3)["vote"]
    eq((v["cand"], v["hands"], v["left"], v["need"]), (0, [], [1, 2, 3, 4, 5, 6], 4))
    eq(t.can(3, "vote"), {"do": "vote", "t": [0], "cur": False})
    t.no("no", 0, "vote", t=0).no("target", 3, "vote", t=1).no("bad", 3, "vote", t=0, on="yes").no("phase", 3, "vote2", t=0)
    t.ok(3, "vote", t=0, on=True).ok(4, "vote", on=True).ok(5, "vote", t=0, on=True).ok(5, "vote", t=0, on=False).ok(6, "vote", t=0)
    eq((t.view(0)["vote"]["hands"], t.can(3, "vote")["cur"]), ([3, 4, 6], True))
    t.skip().no("target", 3, "vote", t=0)                            # too late for candidate 0: must not hit candidate 1
    for s in (0, 2, 3, 4):
        t.ok(s, "vote", t=1)
    t.skip()
    eq(t.view(0)["vote"]["done"], [{"s": 0, "n": 3, "hands": [3, 4, 6]}, {"s": 1, "n": 4, "hands": [0, 2, 3, 4]}])
    t.to("defence")
    eq((t.g["def"], t.r["until"] - t.now, t.view(0)["def"]), ([1], 45, [1]), "3 of 7 are not enough, 4 are")
    t.no("no", 1, "sign", v=1).no("phase", 0, "hand").ok(0, "sign", v=-1).no("no", 0, "done").ok(1, "done")
    # one defender: open hands, half of the living
    eq((t.r["phase"], t.r["until"] - t.now, t.view(0)["vote2"]), ("vote2", 8, {"nap": False, "need": 4, "hands": []}))
    eq((t.can(1, "vote2"), t.can(0, "vote2")), (None, {"do": "vote2", "t": [1], "cur": None}))
    t.no("no", 1, "vote2", t=1).no("target", 0, "vote2", t=2)
    for s in (0, 2, 3, 4):
        t.ok(s, "vote2", t=1)
    t.ok(4, "vote2", t=None)
    eq(t.view(6)["vote2"]["hands"], [0, 2, 3])
    t.skip()
    eq((t.view(6)["out"], t.r["until"] - t.now), ({"seat": None, "need": 4, "totals": [{"s": 1, "n": 3, "hands": [0, 2, 3]}]}, 8), "3 of 7: stays")
    t.skip()
    eq(t.r["phase"], "night")
    # even table: exactly half is enough
    t = Table("capone magician doctor detective pro citizen").vote(5, 3)
    eq(t.g["def"], [5])
    t.vote(5, 2, day=2)
    eq((t.r["phase"], t.view(1)["out"]["seat"], t.r["until"] - t.now), ("out", None, 5), "2 of 6: nobody")

    # two or more: the nap. Secret, the most votes, a tie saves both
    def nap(votes, leave=()):
        t = Table("capone magician doctor detective pro citizen citizen citizen").to("vote")
        while t.r["phase"] == "vote":
            if t.g["vote"]["cand"] in (2, 5, 6):
                for s in [s for s in range(8) if s != t.g["vote"]["cand"]][:4]:
                    t.ok(s, "vote")
            t.skip()
        eq(t.view(0)["def"], [2, 5, 6])
        for s in (2, 5, 6):
            eq(t.g["turn"]["seat"], s)
            t.ok(s, "done")
        eq((t.r["phase"], t.r["until"] - t.now, t.view(0)["vote2"]), ("vote2", 12, {"nap": True, "need": 4}))
        t.no("target", 2, "vote2", t=2)
        for s, x in votes.items():
            t.ok(s, "vote2", t=x)
            eq(t.can(s, "vote2")["cur"], x)
        for s in leave:
            t.ok(s, "leave")
        return t.skip()
    t = nap({0: 2, 1: 2, 2: 5, 3: 5, 4: 5})
    eq(t.view(7)["out"], {"seat": 5, "need": 4, "totals": [{"s": 2, "n": 2}, {"s": 5, "n": 3}, {"s": 6, "n": 0}]}, "only the totals")
    t.no("phase", 5, "vote").skip()
    eq((t.r["phase"], t.view(0)["turn"]["kind"], t.view(0)["links"]["talk"], t.can(5, "say")["to"]), ("last", "last", [UID + 5], "all"))
    t.no("no", 0, "done").no("phase", 0, "sign", v=1).ok(5, "say", text="bye").ok(5, "done")
    eq(t.r["phase"], "night", "ended the last words early")
    eq(nap({0: 2, 1: 2, 3: 5, 4: 5}).g["out"]["seat"], None, "a tie")
    eq(nap({}).g["out"]["seat"], None, "no votes")
    t = nap({0: 2, 1: 5, 3: 5, 4: 5, 7: 2}, leave=(5,))
    eq((t.g["out"]["seat"], t.g["out"]["totals"]), (2, [{"s": 2, "n": 2}, {"s": 6, "n": 0}]), "a defender left: those votes are gone")
    t = nap({0: 2, 1: 2}, leave=(5, 6))
    eq((len(t.g["live"]), t.g["out"]["seat"]), (6, None), "only one is left: half of the living, 2 of 6 are not enough")
    t = nap({}, leave=(2, 5, 6))
    eq((t.r["phase"], t.g["win"]), ("night", None))


def t_bomb():
    def bombed(target, code=3, cards=ALL12, **k):
        t = Table(cards)
        eq(t.dawn(bomb=(target, code), **k), [])
        eq(t.view(4)["bomb"], {"t": target, "step": None})
        yes("code" not in json.dumps(t.view(target)["bomb"]) and t.view(2)["mine"]["bomb"] == {"t": target, "code": code})
        t.to("bomb")
        eq((t.view(4)["bomb"], t.r["until"] - t.now), ({"t": target, "step": "guard", "who": target}, 10))
        return t
    # nobody steps in: 10 s, then 15 s for the target
    t = bombed(10)
    eq((t.can(8, "shield"), t.can(9, "shield"), t.can(10, "code")), ({"do": "shield"}, None, None))
    t.no("no", 9, "shield").no("no", 10, "code", code=3).wait(9.75)
    eq(t.g["bomb"]["step"], "guard")
    t.wait(0.25)
    eq((t.g["bomb"]["step"], t.r["until"] - t.now, t.can(10, "code"), t.can(8, "shield")), ("code", 15, {"do": "code", "codes": [1, 2, 3, 4]}, None))
    t.no("no", 8, "code", code=3).no("bad", 10, "code", code=5).no("bad", 10, "code", code="3").no("bad", 10, "code", code=True).no("bad", 10, "code")
    t.ok(10, "code", code=3)
    eq((t.view(4)["bomb"], t.r["until"] - t.now), ({"t": 10, "step": "end", "who": 10, "ok": True, "code": 3, "guess": 3}, 6))
    t.skip()
    eq((t.r["phase"], 10 in t.g["live"], "bomb" in t.view(4)), ("vote", True, False))
    # wrong, and no answer
    for a in ({"code": 1}, None):
        t = bombed(10)
        t.skip()
        t.ok(10, "code", **a) if a else t.skip()
        eq((t.g["bomb"]["step"], t.g["bomb"]["ok"], 10 in t.g["live"], t.view(0)["seats"][10]["alive"]), ("end", False, False, False))
        eq("side" in t.view(0)["seats"][10], False)
        eq(t.skip().r["phase"], "vote")
        eq(10 in t.g["vote"]["left"], False)
    # the guard steps in: known to all, guesses, and pays for it
    for code, lives in ((3, True), (4, False)):
        t = bombed(10)
        t.wait(2).ok(8, "shield")
        v = t.view(0)
        eq((v["bomb"], v["seats"][8]["tag"], v["until"] - t.now), ({"t": 10, "step": "code", "who": 8}, "guard", 15))
        t.no("no", 10, "code", code=3).ok(8, "code", code=code).skip()
        eq((8 in t.g["live"], 10 in t.g["live"]), (lives, True))
    # a dead guard makes no difference to see
    t = Table(ALL12)
    t.dawn(pro=0, shot=8)
    t.dawn(bomb=(10, 3))
    t.to("bomb").wait(9.75)
    eq(t.g["bomb"]["step"], "guard")
    # bomb in front of the guard: guesses anyway and does not have to show the card
    t = bombed(8)
    eq(t.can(8, "shield"), None)
    t.wait(9.75)
    eq(t.g["bomb"]["step"], "guard")
    t.wait(0.25).ok(8, "code", code=3)
    eq("tag" in t.view(0)["seats"][8], False)
    # the zodiac can die by the bomb, the bomb wins over the shot, once per game, never on the own side
    t = bombed(3, shot=10)
    eq([x["r"] for x in t.g["story"] if x["k"] == "shot"], ["dropped"])
    t.skip().skip()
    eq((3 in t.g["live"], t.to("night").can(2, "night", "bomb"), t.view(2)["mine"]["left"]), (False, None, {"bomb": 0}))
    t = Table(ALL12).to("night", 1)
    eq(t.can(2, "night", "bomb"), {"do": "night", "k": "bomb", "t": list(range(3, 12)), "n": 1, "cur": None, "codes": [1, 2, 3, 4], "code": None})
    for a, err in (({"t": 1, "code": 1}, "target"), ({"t": 3, "code": 0}, "bad"), ({"t": 3}, "bad"), ({"t": 3, "code": 2.0}, "bad"), ({"t": [3, 4], "code": 1}, "target")):
        t.no(err, 2, "night", k="bomb", **a)
    # the target dies in the same night, or before the bomb phase: no bomb phase. The one who guesses leaves: the vote begins
    t = Table(ALL12)
    t.dawn()
    t.dawn(bomb=(10, 1), zod=10)
    eq((t.g["died"], t.g["bomb"], t.g["bombs"]), ([10], None, 0))
    t = Table(ALL12)
    t.dawn(bomb=(10, 1))
    t.to("talk").ok(10, "leave").to("vote")
    t = bombed(10).ok(10, "leave")
    eq(t.r["phase"], "vote")
    t = bombed(10).ok(8, "shield").ok(10, "leave")
    eq(t.g["bomb"]["who"], 8)
    t.ok(8, "leave")
    eq(t.r["phase"], "vote")
    # it can end the game
    t = Table("capone bomber doctor detective citizen citizen citizen")
    t.dawn(bomb=(4, 1))
    t.ok(5, "leave")
    t.to("bomb").skip().ok(4, "code", code=2)
    eq((t.r["phase"], t.g["win"]), ("bomb", None))
    t.ok(6, "leave")
    eq((t.r["phase"], t.g["win"]), ("over", "m"))


def t_night():
    def died(**k):
        t = Table(ALL12)
        return t.dawn(**k)
    t = Table(ALL12).to("night")
    eq((t.g["night"], [t.can(s, "night", "shot") for s in range(12)]), (0, [None] * 12), "night 0: nobody acts")
    t.no("no", 0, "night", k="shot", t=5)
    eq((t.view(0)["mine"]["team"], t.view(0)["links"]["room"], t.view(4)["links"]["room"]),
       ([{"s": 0, "role": "capone"}, {"s": 1, "role": "magician"}, {"s": 2, "role": "bomber"}], "mafia", "none"))
    eq(t.view(0)["mine"].get("picks"), None)
    t.to("night", 1)
    want = {0: ["shot"], 1: ["block"], 2: ["bomb"], 3: [], 4: ["save"], 5: ["check"], 6: ["pro"], 7: ["guns"], 8: [], 9: ["ocean"], 10: [], 11: []}
    eq({s: [c["k"] for c in t.view(s)["mine"]["can"] if c["do"] == "night"] for s in range(12)}, want)
    eq((t.can(0, "night", "shot")["t"], t.can(1, "night", "block")["t"]), (list(range(3, 12)),) * 2)
    eq((t.can(5, "night", "check")["t"], t.can(6, "night", "pro")["t"], t.can(9, "night", "ocean")["t"]),
       tuple([x for x in range(12) if x != s] for s in (5, 6, 9)))
    t.no("no", 1, "night", k="shot", t=5).no("target", 0, "night", k="shot", t=1).no("target", 1, "night", k="block", t=0)
    t.no("target", 5, "night", k="check", t=5).no("target", 9, "night", k="ocean", t=9).no("target", 6, "night", k="pro", t=[1, 2])
    t.no("no", 10, "night", k="check", t=1).no("no", 5, "night", k="x", t=1).no("no", 5, "night", t=1)
    # choices can be changed and taken back until the time is over; the night has its full length
    t.ok(0, "night", k="shot", t=5).ok(0, "night", k="shot", t=[6]).ok(4, "night", k="save", t=5).ok(6, "night", k="pro", t=0).ok(6, "night", k="pro", t=None)
    eq((t.can(0, "night", "shot")["cur"], t.can(4, "night", "save")["cur"], t.can(6, "night", "pro")["cur"]), (6, [5], None))
    eq(t.view(1)["mine"]["picks"], {"by": 0, "shot": 6, "block": None, "bomb": None})
    for s in (1, 2, 5, 7, 9):
        eq(t.r["phase"], "night")
    t.wait(34.75)
    eq(t.r["phase"], "night")
    t.wait(0.25)
    eq((t.r["phase"], t.g["died"]), ("morning", [6]))
    # mafia shot, zodiac, doctor
    eq(died(shot=10), [10])
    eq(died(shot=10, save=[10, 11]), [])
    eq(died(shot=3), [], "the zodiac does not die at night")
    eq(died(shot=8), [8], "the guard is only safe from the zodiac")
    t = Table(ALL12)
    eq((t.dawn(), t.dawn(zod=10, shot=10, save=[10])), ([], []), "saved from both")
    eq(t.to("night", 3).can(3, "night", "zod"), None, "odd night")
    t.no("no", 3, "night", k="zod", t=1)
    eq(t.to("night", 4).can(3, "night", "zod")["t"], [s for s in range(12) if s != 3])
    eq(t.dawn(zod=8, save=[3]), [3], "the guard lives, the zodiac dies, no doctor helps")
    orders = set()
    for seed in range(40):
        t = Table(ALL12, seed=seed)
        t.dawn()
        eq(t.dawn(zod=10, shot=11, pro=10), [6, 10, 11], "three at once")
        eq((t.view(0)["died"], t.view(0)["log"][-1]["t"]), (t.g["died"],) * 2)
        orders.add(tuple(t.g["died"]))
    eq(len(orders), 6, "the order in the morning is random")
    # the side of the dead: only with `reveal`. The whole night as it is told at the end, in the order of the contract
    for reveal in (False, True):
        t = Table(ALL12, reveal=reveal)
        t.dawn()
        t.dawn(shot=5, block=11, bomb=(10, 2), zod=0, save=[1, 4], check=1, pro=2, guns=[(11, True), (7 + 1, False)], ocean=3)
        eq((sorted(t.g["died"]), t.view(4)["seats"][2].get("side"), t.view(4)["seats"][9].get("side")), ([0, 2, 9], "m" if reveal else None, "c" if reveal else None))
        eq([tuple(x.values())[1:] for x in t.g["story"] if x["at"] == "n2"],
           [("block", 1, 11, "ok"), ("bomb", 2, 10, "ok", 2), ("shot", 0, 5, "dropped"), ("zod", 3, 0, "hit"), ("pro", 6, 2, "hit"), ("save", 4, [1, 4], "ok"),
            ("check", 5, 1, "mafia"), ("guns", 7, [11, 8], "ok", [True, False]), ("ocean", 9, 3, "dead"), ("died", [0, 2, 9])])
        eq([x["dud"] for x in t.g["guns"]], [True, False])
    # who gets two saves, and the own seat once
    for cards, n in ((ALL12, 2), ("capone magician zodiac doctor detective pro gunner guard citizen citizen", 2),
                     ("capone magician doctor detective pro gunner citizen citizen citizen", 1)):
        t = Table(cards)
        d = t.seat("doctor")
        for night in (1, 2, 3, 4):
            t.to("night", night)
            eq((t.can(d, "night", "save")["n"], d in t.can(d, "night", "save")["t"]), (n if night < 4 else 1, night < 3), (len(cards.split()), night))
            t.no("target", d, "night", k="save", t=[0, 1, 2]).no("target", d, "night", k="save", t=[1, 1])
            t.dawn(**({"save": [d]} if night == 2 else {}))
            eq(t.view(d)["mine"]["left"], {"self": int(night < 2)})
    # detective: capone and the zodiac look clean
    t = Table(ALL12)
    for night, (s, r) in enumerate(((0, "clean"), (1, "mafia"), (2, "mafia"), (3, "clean"), (10, "clean")), 1):
        t.dawn(night=night, check=s)
        eq(t.view(5)["mine"]["checks"][-1], {"n": night, "t": s, "r": r})
        yes("checks" not in t.view(0)["mine"])
        t.g["calm"] = 0
    # pro: mafia dies (no doctor helps), a citizen costs the own life, the zodiac nothing
    eq((died(pro=1, save=[1]), died(pro=10), died(pro=3), died(pro=10, save=[6, 10])), ([1], [6], [], [6]))
    # ocean
    t = Table(ALL12)
    eq((t.dawn(ocean=10), t.view(9)["mine"]["allies"], t.view(10)["mine"]["allies"], t.view(9)["mine"]["left"]), ([], [10], [9], {"ocean": 1}))
    eq(t.to("night").can(9, "night", "ocean")["t"], [s for s in range(12) if s not in (9, 10)])
    t.dawn(ocean=5)
    eq([t.view(s)["mine"].get("allies") for s in (9, 10, 5, 4)], [[10, 5], [9, 5], [9, 10], None], "all friends know each other")
    eq(t.to("night").can(9, "night", "ocean"), None, "twice per game")
    eq((died(ocean=1), died(ocean=3), died(ocean=0, save=[9])), ([9], [9], [9]))
    # what the gunner and the ocean did counts although they die in the same night
    t = Table(ALL12)
    eq((t.dawn(ocean=10, guns=[(5, True)], shot=7, pro=11), t.view(5)["mine"]["gun"]), ([6, 7], True))
    eq((t.dawn(ocean=11, shot=9), t.view(11)["mine"]["allies"], t.view(10)["mine"]["allies"]), ([9], [9, 10], [9, 11]))
    # a friend who is out learns nothing new
    t = Table(ALL12)
    t.dawn(ocean=10, shot=10)
    t.dawn(ocean=11)
    eq((t.view(10)["mine"]["allies"], t.view(11)["mine"]["allies"]), ([9], [9, 10]))
    # the shot goes to the next one of the mafia, also in the middle of the night; the choice of the team stays
    t = Table(ALL12.replace("citizen citizen", "mafia citizen"))
    t.to("night", 1)
    for s, heir in ((0, 1), (1, 2), (2, 10)):
        t.ok(M.decider(t.g), "night", k="shot", t=4).ok(s, "leave")
        eq((M.decider(t.g), t.can(heir, "night", "shot")["cur"], t.view(10)["mine"]["picks"]["by"]), (heir, 4, heir))
    eq(t.dawn(), [4])
    # everything one person chose or was chosen for goes when they leave in the night
    t = Table(ALL12).to("night", 2)
    t.choose(shot=10, block=10, bomb=(10, 1), zod=10, save=[10], check=10, pro=10, guns=[(10, True), (4, False)], ocean=10)
    t.ok(10, "leave")
    eq(t.g["picks"], {"guns": [[4, False]]})
    t.choose(save=[11], check=0, pro=1).ok(4, "leave").ok(5, "leave").ok(6, "leave")
    eq(t.g["picks"], {})


def t_block():
    t = Table(ALL12).to("night", 1)
    t.dawn(block=4, save=[10, 4], shot=10)
    eq((t.g["died"], t.view(4)["mine"]["left"]), ([10], {"self": 0}), "the save did nothing, but it looks used")
    eq(t.to("night", 2).can(1, "night", "block")["t"], [3, 5, 6, 7, 8, 9, 11], "not the same one twice in a row")
    t.no("target", 1, "night", k="block", t=4)
    t.dawn(block=3, zod=11)
    eq(t.g["died"], [])
    eq(t.to("night", 3).can(1, "night", "block")["t"], [4, 5, 6, 7, 8, 9, 11])
    t.dawn(block=5, check=1)
    eq(t.view(5)["mine"]["checks"], [{"n": 3, "t": 1, "r": "blocked"}])
    eq(t.dawn(block=6, pro=1), [])
    eq(t.dawn(), [])                                                 # no block tonight: the same one is allowed tomorrow
    t.g["calm"] = 0
    eq(t.dawn(block=6, pro=9), [])
    eq(t.dawn(block=9, ocean=0), [], "a blocked ocean wakes nobody, not even a mafia")
    eq((t.view(9)["mine"]["left"], "allies" in t.view(9)["mine"]), ({"ocean": 1}, False))
    # passive traits are no choices: the guard still kills the zodiac
    t = Table(ALL12)
    t.dawn()
    eq(t.dawn(block=8, zod=8), [3])

    # guns: the gunner is blocked, the holder is blocked, nobody is. The gunner's own page looks the same in all cases
    def guns(block):
        t = Table(ALL12)
        t.dawn(guns=[(5, True), (6, False)], **({} if block is None else {"block": block}))
        seen = [t.view(7)["mine"]]
        t.to("talk", 2)
        seen.append(t.view(7)["mine"])
        while t.g["turn"]["seat"] != 5:
            t.skip()
        return t, seen
    a, b, c = guns(None), guns(7), guns(5)
    eq(a[1], b[1])
    eq(a[1], c[1])
    eq([x[0].view(5)["mine"].get("gun") for x in (a, b, c)], [True, None, True])
    b[0].no("no", 5, "shoot", t=1)
    a[0].ok(5, "shoot", t=1)
    c[0].ok(5, "shoot", t=1)
    eq([x[0].g["shot"]["real"] for x in (a, c)], [True, False])
    b[0].to("night", 2)
    c[0].to("night", 2)
    eq((b[0].g["stock"], c[0].g["stock"]), (2, 1), "ghost guns come back in the evening like any other; a fired one is gone")
    # blocked or not: no other view differs in the morning if nothing visible came out of it
    for k in ({"save": [10, 11]}, {"pro": 3}, {"guns": []}):
        key = next(iter(k))
        s = Table(ALL12).seat(M.NIGHT[key])
        x, y = Table(ALL12, watch=1), Table(ALL12, watch=1)
        x.dawn(**k)
        y.dawn(block=s, **k)
        eq([x.view(i) for i in (*range(3, 12), 50)], [y.view(i) for i in (*range(3, 12), 50)], key)


def t_chaos():
    cases = [("capone citizen citizen", {(1, 2): "c", (0, 1): "m", (0, 2): "m", None: "m"}),
             ("capone zodiac citizen", {(0, 2): "m", (0, 1): "z", (1, 2): "z", None: "z"}),
             ("zodiac citizen citizen", {(1, 2): "c", (0, 1): "z", None: "z"}),
             ("capone magician zodiac", {(0, 1): "m", (0, 2): "z", (1, 2): "z", None: "z"})]
    for cards, ends in cases:
        for pair, win in ends.items():
            t = Table(cards + " doctor")
            t.to("night").ok(3, "leave").to("chaos")
            eq((t.r["until"] - t.now, t.view(0)["links"], t.can(0, "say")["to"]), (90, hear(t, [0, 1, 2]), "all"))
            eq(t.can(1, "shake"), {"do": "shake", "t": [0, 2], "cur": None})
            t.no("target", 1, "shake", t=1).no("target", 1, "shake", t=3).no("phase", 1, "vote").wait(40)
            if pair:
                a, b = pair
                c = 3 - a - b
                t.ok(a, "shake", t=c).ok(a, "shake", t=None).ok(a, "shake", t=b).ok(c, "shake", t=a)
                eq((t.view(b)["chaos"]["hands"], t.r["phase"]), ({str(a): b, str(c): a}, "chaos"))
                t.ok(b, "shake", t=a)
            else:
                t.ok(0, "shake", t=1).wait(49.75)
                eq(t.r["phase"], "chaos")
                t.wait(0.25)
            eq((t.r["phase"], t.g["win"]), ("over", win), (cards, pair))
    t = Table("capone zodiac citizen doctor").to("night").ok(3, "leave").to("chaos").ok(0, "leave")
    eq((t.r["phase"], t.g["win"]), ("over", "z"), "somebody leaves the last three")
    # four living at dawn and three in the evening: chaos only when the next day begins
    t = Table("capone citizen citizen doctor").vote(3, 2)
    for s in (0, 1):
        t.ok(s, "vote2" if t.r["phase"] == "vote2" else "sign", **({"t": 3} if t.r["phase"] == "vote2" else {"v": 1}))
    t.to("vote2").ok(0, "vote2", t=3).ok(1, "vote2", t=3)
    eq((t.to("night", 1).g["live"], t.dawn(), t.to("chaos").g["day"]), ([0, 1, 2], [], 2))


def t_winner():
    for m, z, c in itertools.product(range(5), range(2), range(12)):
        g = {"role": ["capone", "magician", "bomber", "mafia"][:m] + ["zodiac"] * z + ["citizen"] * c, "live": list(range(m + z + c))}
        want = ("draw" if m + z + c == 0 else "c" if m + z == 0 else ("z" if m + c <= 1 else None) if z else "m" if m >= c else None)
        eq(M.winner(g), want, (m, z, c))
    # everybody shoots everybody: nobody is left
    t = Table("capone zodiac pro citizen citizen")
    t.dawn()
    eq(t.dawn(shot=2, zod=0, pro=3), [0, 2])
    t = Table("capone citizen citizen pro")
    t.to("night", 1).ok(1, "leave").ok(2, "leave")
    eq((t.r["phase"], t.g["win"]), ("over", "m"))
    t = Table("capone citizen pro doctor citizen")
    t.to("night", 1).ok(1, "leave").ok(3, "leave")
    eq((t.dawn(shot=2, pro=0), t.g["win"]), ([0, 2], "c"))
    t = Table("capone citizen pro doctor")
    t.to("night", 1).ok(1, "leave")
    eq((t.dawn(shot=2, pro=0), t.g["win"]), ([0, 2], "c"))
    t.g["live"] = []
    eq(M.winner(t.g), "draw")
    # all are gone in the same moment
    t = Table("capone citizen pro doctor").to("talk")
    t.away = {0, 1, 2, 3}
    t.wait(120)
    eq((t.r["phase"], t.g["win"], t.g["left"]), ("over", "draw", [0, 1, 2, 3]))
    # a table of sleepers ends after five days without anybody getting out
    t = Table("capone citizen pro doctor citizen")
    while t.r["phase"] != "over":
        t.skip()
    eq((t.g["win"], t.g["day"]), ("draw", 6))
    # a decided game shows its morning first, and nobody can change the result any more
    t = Table("capone citizen pro doctor")
    t.to("night", 1).ok(3, "leave")
    eq((t.dawn(shot=1), t.r["phase"], t.g["win"], "over" in t.view(1)), ([1], "morning", "m", False))
    t.ok(0, "leave")
    eq((t.r["phase"], t.skip().r["phase"], t.g["win"]), ("morning", "over", "m"))
    # the last words come before the result
    t = Table("capone doctor citizen citizen citizen").vote(0, 3)
    t.ok(0, "done")
    for s in (1, 2, 3):
        t.ok(s, "vote2", t=0)
    t.skip()
    eq([(t.r["phase"], "over" in t.view(1), t.skip() is None) for _ in range(2)], [("out", False, False), ("last", False, False)])
    v = t.view(1)
    eq((v["phase"], v["over"]["win"], v["over"]["roles"][:6], v["until"]), ("over", "c", ["capone", "doctor", "citizen", "citizen", "citizen", None], None))


def t_leave():
    big = "capone magician bomber zodiac doctor detective pro gunner guard ocean citizen citizen"
    t = Table(big).to("talk")
    b, c = t.g["queue"][:2]
    t.ok(b, "leave")
    eq((t.g["queue"][0], t.view(0)["seats"][b]["left"], t.view(0)["seats"][b]["alive"], M.view(t.r, UID + b, t.now)), (c, True, False, None))
    yes("side" not in t.view(0)["seats"][b])
    t.ok(0, "leave")
    eq((t.g["turn"]["seat"], t.r["host"]), (c, UID + c), "the speaker leaves: the next one; the host too")
    # coming back to watch is fine, but out is out
    eq(M.join(t.r, UID + b, "x", t.now), None)
    v = t.view(b)
    eq((v["me"], v["mine"]["alive"], sorted(x["do"] for x in v["mine"]["can"])), (b, False, ["leave", "say"]))
    t.no("dead", b, "sign", v=1)
    # with `reveal` the side of everybody who is out is shown
    t = Table(big, reveal=True).to("talk").ok(3, "leave")
    eq((t.view(4)["seats"][3]["side"], [x for x in t.view(4)["seats"] if x and x["s"] != 3 and "side" in x]), ("z", []))
    # away for 90 s in a row: out; 89 s: still in the game
    t = Table(big).to("talk")
    t.away = {5, 6}
    t.wait(89)
    M.touch(t.r, (UID + 6,), t.now)
    t.wait(1)
    eq((5 in t.g["live"], 6 in t.g["live"]), (True, True))
    t.wait(0.25)
    eq((5 in t.g["live"], 6 in t.g["live"], t.view(0)["seats"][5]["left"]), (False, True, True))
    t.away = set()
    t.wait(1)
    eq((t.view(5)["mine"]["alive"], t.view(0)["seats"][5]["on"]), (False, True), "comes back and watches")
    # leaving in the vote
    t = Table(big).to("vote")
    t.ok(3, "vote").ok(4, "vote").ok(4, "leave")
    eq(t.view(1)["vote"]["hands"], [3])
    t.ok(0, "leave")
    eq((t.g["vote"]["cand"], t.g["vote"]["done"], 4 in t.g["vote"]["left"]), (1, [], False), "the candidate leaves: the next one at once")
    # the only defender leaves
    t = Table(big).vote(10, 6)
    t.ok(10, "leave")
    eq((t.r["phase"], t.view(0)["out"]["seat"]), ("out", None))
    t = Table(big).vote(10, 6).ok(10, "done").ok(10, "leave")
    eq(t.r["phase"], "out")
    # voted out and gone: no last words
    t = Table(big).vote(10, 6).ok(10, "done")
    for s in range(6):
        t.ok(s, "vote2", t=10)
    t.skip().ok(10, "leave").skip()
    eq(t.r["phase"], "night")
    t = Table(big).vote(10, 6).ok(10, "done")
    for s in range(6):
        t.ok(s, "vote2", t=10)
    t.skip().skip().wait(3).ok(10, "leave")
    eq(t.r["phase"], "night", "leaves during the last words")
    # the last mafia leaves: over at once
    t = Table("capone doctor detective citizen").to("talk").ok(0, "leave")
    eq((t.r["phase"], t.g["win"]), ("over", "c"))
    # again: the same people, without those who are gone
    t = Table("capone doctor detective citizen citizen").to("talk").ok(3, "leave").ok(0, "leave")
    t.away = {4}
    t.wait(100)
    eq(t.r["host"], UID + 1)
    t.no("host", 2, "again").no("phase", 1, "start").ok(1, "say", text="gg").ok(1, "mic").ok(1, "again")
    v = t.view(1)
    eq((v["phase"], [x and x["uid"] for x in v["seats"]][:5], v["log"], v["mine"]["role"], "over" in v), ("lobby", [None, UID + 1, UID + 2, None, None], [], None, False))
    eq((v["day"], v["until"], v["links"]["talk"]), (0, None, []))
    for u, s in ((71, 0), (72, 9)):
        sit(t.r, u, s, t.now)
    t.ok(1, "start")
    eq((t.r["g"]["n"], t.r["phase"], t.view(1)["say"]), (4, "deal", []))
    # the numbers of a person never go down after a night full of secret choices: not in the audience, not after coming back
    t = Table("capone doctor detective citizen citizen").to("night", 1)
    for _ in range(9):
        t.ok(1, "night", k="save", t=2).ok(1, "night", k="save", t=3)
    t.ok(0, "leave").ok(1, "again")
    old = t.view(1)["ver"]
    yes(old >= t.r["ver"] + 18)
    for step in (lambda: t.ok(1, "stand"), lambda: t.ok(1, "seat", t=6), lambda: t.ok(1, "seat", t=0), lambda: t.ok(1, "leave").come(1),
                 lambda: t.ok(1, "seat", t=8).ok(1, "leave").come(1)):
        step()
        yes(t.view(1)["ver"] > old)
        old = t.view(1)["ver"]


def t_say():
    eq(M.clean("  a\u202eb<b>\n\tc\x00\x7f\ud800\u2066d\ufeff ", 160), "abb cd")
    eq(M.clean("می\u200cخواهم 👨\u200d👩\u200d👧", 160), "می\u200cخواهم 👨\u200d👩\u200d👧", "ZWNJ and ZWJ stay")
    eq((M.clean("x" * 300, 160), M.clean("\u200c \u200d", 9), M.clean("<>", 9)), ("x" * 160, "", ""))
    t = Table(ALL12)
    t.dawn(ocean=10)
    t.to("night", 2)
    # by night: the mafia among themselves, the ocean's friends among themselves
    t.ok(0, "say", text="hi mafia").ok(9, "say", text="hi friend").no("no", 11, "say", text="x").no("no", 3, "say", text="x")
    heard = {s: [(m["ch"], m["x"], m["s"]) for m in t.view(s)["say"]] for s in range(12)}
    m, o = [("mafia", "hi mafia", 0)], [("ocean", "hi friend", 9)]
    eq(heard, {0: m, 1: m, 2: m, 9: o, 10: o, 3: [], 4: [], 5: [], 6: [], 7: [], 8: [], 11: []})
    # the dead and the audience among themselves; who joins them does not see what was written before, nor what the team writes now
    def reads(s):
        return [m["x"] for m in t.view(s)["say"]]
    t.ok(2, "leave").ok(11, "leave").come(2, 11, 50, 51)
    eq([reads(s) for s in (2, 11, 50)], [[], [], []], "nothing of the night before")
    t.ok(2, "say", text="boo").ok(0, "say", text="more")
    eq([reads(s) for s in (0, 1, 2, 11, 50, 51, 3)], [["hi mafia", "more"]] * 2 + [["boo"]] * 4 + [[]])
    eq((t.can(50, "say")["to"], t.ok(50, "say", text="hush").view(2)["say"][-1]), ("dead", {"i": 2, "ch": "dead", "s": None, "uid": UID + 50, "name": "P50", "x": "hush", "at": t.now}))
    t.ok(1, "leave").come(1, 52)
    eq([reads(s) for s in (1, 52, 51, 11, 0, 3)], [[], [], ["boo", "hush"], ["boo", "hush"], ["hi mafia", "more"], []], "came later")
    t.ok(50, "leave").come(50).ok(1, "say", text="late")
    eq([reads(s) for s in (1, 52, 50)], [["late"], ["late"], ["boo", "hush", "late"]], "who comes back finds what they had read")
    t.ok(11, "leave").ok(51, "leave").ok(2, "say", text="meanwhile").come(11, 51)
    eq([reads(s) for s in (11, 51, 1)], [["boo", "hush", "late"]] * 2 + [["late", "meanwhile"]], "but not what was written meanwhile, dead or spectator")
    t.no("no", 0, "say", text="alone now")
    t.to("talk")
    a, b = t.g["turn"]["seat"], t.g["queue"][0]
    t.no("no", b, "say", text="x").no("bad", a, "say", text=5).no("empty", a, "say", text=" <> ").ok(a, "say", text="hello\u202e")
    eq(t.view(b)["say"][-1], {"i": 1, "ch": "all", "s": a, "uid": UID + a, "name": "P%d" % a, "x": "hello", "at": t.now})
    eq(reads(50)[-1], "hello", "what is said at the table everybody hears")
    for i in range(5):
        t.ok(a, "say", text="x")
    t.no("rate", a, "say", text="x").wait(10).ok(a, "say", text="x")
    for i in range(6):
        t.ok(51, "say", text="x").ok(51, "leave").come(51)
    t.no("rate", 51, "say", text="x")                                # leaving and coming back does not help
    for ph in ("vote", "out", "morning"):
        t.to(ph)
        eq([s for s in t.g["live"] if t.can(s, "say")], [], ph)
        eq([t.can(s, "say")["to"] for s in (2, 50, 52)], ["dead"] * 3)
    # only what is newer than the page already has
    full = t.view(50)["say"]
    yes(len(full) > 3 and all(M.view(t.r, UID + 50, t.now, since=m["at"])["say"] == [x for x in full if x["at"] > m["at"]] for m in full))
    # in the lobby and when the game is over everybody writes to everybody, with or without a seat
    t = Table("capone citizen citizen doctor", watch=2).to("talk").ok(1, "leave").ok(2, "leave")
    eq((t.r["phase"], t.can(51, "say")["to"], t.ok(51, "say", text="gg").view(0)["say"][-1]["x"]), ("over", "all", "gg"))
    eq((t.ok(0, "again").ok(50, "say", text="again?").view(3)["say"][-1]["x"], t.view(51)["say"][-1]["ch"]), ("again?", "all"))


def t_links():
    t = Table(ALL12, intro=True, watch=2)
    none = hear(t, all=[], room="none")
    eq([t.view(s)["links"] for s in (5, 50)], [hear(t, nxt=[0])] * 2, "the first speaker of the introduction")
    t.to("night")
    eq([t.view(s)["links"] for s in (1, 3, 50)], [hear(t, [0, 1, 2], all=[0, 1, 2], room="mafia"), none, none])
    t.to("morning")
    eq(t.view(3)["links"], hear(t, nxt=[1]))
    t.to("talk")
    eq([t.view(s)["links"] for s in (1, 3, 51)], [hear(t, [1], [2])] * 3, "the same for whoever speaks, sits or watches")
    t.ok(7, "hand").ok(1, "give", t=7)
    eq(t.view(3)["links"], hear(t, [1], [7]))
    t.ok(1, "done")
    eq(t.view(3)["links"], hear(t, [7], [2]))
    t.to("vote")
    while t.g["vote"]["cand"] < 6:
        eq(t.view(3)["links"], hear(t, nxt=[4] if t.g["vote"]["cand"] > 4 else []), "a sure defender")
        for s in range(5, 11) if t.g["vote"]["cand"] == 4 else ():
            t.ok(s, "vote", t=4)
        t.skip()
    t.to("defence")
    eq(t.view(3)["links"], hear(t, [4]))
    t.ok(4, "done")
    for s in range(3):
        t.ok(s, "vote2", t=4)
    for s in range(5, 8):
        t.ok(s, "vote2", t=4)
    t.skip()
    eq((t.r["phase"], t.view(3)["links"]), ("out", hear(t, nxt=[4])))
    t.to("night", 1).ok(1, "leave").come(1)
    eq([t.view(s)["links"] for s in (0, 1, 4, 50)], [hear(t, [0, 2], all=[0, 2], room="mafia"), none, none, none], "the dead hear nothing by night")


# ---------------- the audience ----------------
DEAF = {"talk": [], "next": [], "all": [], "room": "none", "deaf": True}
NOBODY = {"role": None, "side": None, "alive": False}


def t_audience():
    """everybody comes in as a spectator and chooses a place; the size of the table"""
    now, rng = 50.0, random.Random(3)
    r = M.new_room("ABCDEF", 1, "n1", now)

    def do(uid, do, **a):
        return M.act(r, uid, dict(a, do=do), now, rng)

    def can(uid):
        return {c["do"]: c for c in M.view(r, uid, now)["mine"]["can"]}

    def table():
        """who sits where, and the audience: everybody must get the same picture"""
        vs = [M.view(r, u, now) for u in M.people(r)]
        yes(all((v["seats"], v["watch"]) == (vs[0]["seats"], vs[0]["watch"]) for v in vs))
        eq([v["me"] for v in vs], [next((x["s"] for x in v["seats"] if x and x["uid"] == u), None) for v, u in zip(vs, M.people(r))])
        eq((len(v0 := vs[0]["seats"]), [x["s"] for x in v0 if x]), (16, [i for i, x in enumerate(v0) if x]), "always 16 entries, absolute numbers")
        return {x["s"]: x["uid"] for x in v0 if x}, [x["uid"] for x in vs[0]["watch"]]
    v = M.view(r, 1, now)
    eq((v["me"], v["host"], v["seats"], v["watch"], v["opts"]["size"]), (None, 1, [None] * 16, [{"uid": 1, "name": "n1", "on": True}], 12))
    eq(({k: v["mine"][k] for k in NOBODY}, set(can(1))), (NOBODY, {"leave", "say", "mic", "seat", "opts", "kick", "host"}), "the host without a seat")
    for u in (5, 3, 4, 2):
        eq(M.join(r, u, "n%d" % u, now), None)
    eq(table(), ({}, [1, 5, 3, 4, 2]), "in the order they came")
    eq((can(3)["seat"], "stand" in can(3)), ({"do": "seat", "t": list(range(12)), "cur": None}, False))
    eq((do(3, "seat", t=7), table()), (None, ({7: 3}, [1, 5, 4, 2])))
    eq((do(4, "seat", t=7), table()), ("target", ({7: 3}, [1, 5, 4, 2])), "two on the same place: the first one gets it")
    for bad in (12, 15, 16, -1, "6", 6.0, True, None, [6]):
        eq(do(4, "seat", t=bad), "target", bad)
    eq((can(3)["seat"]["cur"], 7 in can(4)["seat"]["t"], M.view(r, 3, now)["mine"]["alive"]), (7, False, True))
    eq((do(3, "seat", t=0), table()), (None, ({0: 3}, [1, 5, 4, 2])), "from one place to another")
    eq((do(5, "stand"), do(3, "stand"), table()), ("no", None, ({}, [1, 5, 4, 2, 3])), "back to the audience")
    eq((do(3, "stand"), M.join(r, 3, "x", now), table()), ("no", None, ({}, [1, 5, 4, 2, 3])))
    # the size: whoever sits on a place that vanishes is a spectator again
    for u, s in ((1, 11), (2, 5), (3, 6), (4, 2), (5, 8)):
        eq(do(u, "seat", t=s), None)
    eq(M.join(r, 3, "x", now), None)
    eq(table(), ({2: 4, 5: 2, 6: 3, 8: 5, 11: 1}, []), "who belongs to the room comes back to where they were")
    eq(can(1)["opts"], {"do": "opts", "cur": {"size": 12, "talk": 45, "intro": None, "reveal": False}, "size": [6, 8, 10, 12, 14, 16], "talk": [30, 45, 60]})
    eq((do(1, "opts", opts={"size": 8}), table()), (None, ({2: 4, 5: 2, 6: 3}, [5, 1])))
    eq((M.view(r, 4, now)["opts"]["size"], can(5)["seat"]["t"], do(5, "seat", t=8), r["host"]), (8, [0, 1, 3, 4, 7], "target", 1))
    eq((do(1, "opts", opts={"size": 16}), do(5, "seat", t=15), do(1, "seat", t=12)), (None, None, None))
    for n in M.SIZES:
        x = marshal.loads(marshal.dumps(r))
        eq(M.set_opts(x, {"size": n}), None)
        eq(([c["t"] for c in M.can(x, 1) if c["do"] == "seat"], len(M.people(x))), ([[s for s in range(n) if s not in (2, 5, 6, 12, 15)]], 5))
    # the game: only those with a place play, their numbers stay with all the gaps, the audience stays the audience
    eq((M.join(r, 6, "n6", now), M.join(r, 7, "n7", now), do(1, "start")), (None, None, None))
    eq((table(), r["g"]["live"], r["g"]["n"]), (({2: 4, 5: 2, 6: 3, 12: 1, 15: 5}, [6, 7]), [2, 5, 6, 12, 15], 5))
    eq([s for s, x in enumerate(r["g"]["role"]) if x], [2, 5, 6, 12, 15])
    v = M.view(r, 6, now)
    eq((v["phase"], v["me"], {k: v["mine"][k] for k in NOBODY}, set(can(6))), ("deal", None, NOBODY, {"leave", "say"}))
    eq((do(6, "seat", t=0), do(6, "stand"), do(6, "hand"), do(6, "again")), ("phase",) * 4)
    # whoever leaves the running game comes back as the dead person of this seat, a spectator as a spectator
    eq((do(3, "leave"), do(6, "leave"), table()[1], M.join(r, 3, "x", now), M.join(r, 6, "x", now)), (None, None, [7], None, None))
    eq((table(), 6 in r["g"]["live"], M.view(r, 3, now)["mine"]["alive"]), (({2: 4, 5: 2, 6: 3, 12: 1, 15: 5}, [7, 6]), False, False))
    # over, and again: the same people on their places; only now the audience may sit down
    for u in (4, 2, 5):
        if r["phase"] != "over":
            eq(do(u, "leave"), None)
    eq((r["phase"], do(6, "seat", t=0), M.join(r, 8, "n8", now), M.view(r, 8, now)["me"]), ("over", "phase", None, None))
    old = {s: u for s, u in table()[0].items() if M.seat_of(r, u) is not None}
    eq((do(1, "again"), table(), do(6, "seat", t=0), do(8, "seat", t=1)), (None, (old, [7, 6, 8]), None, None))
    eq(table(), ({**old, 0: 6, 1: 8}, [7]))
    # through the link in every phase
    seen = set()
    for x, at, _ in states(31, 12):
        if x["phase"] not in seen:
            x = marshal.loads(marshal.dumps(x))
            eq(M.join(x, 9999, "late", at), None, x["phase"])
            v = M.view(x, 9999, at)
            eq((v["me"], v["watch"][-1]["uid"], {k: v["mine"][k] for k in NOBODY}), (None, 9999, NOBODY))
            seen.add(x["phase"])
        if len(seen) == 13:
            break


def t_host():
    """the host may watch; who comes next; kick and host by seat or by person"""
    now, rng = 10.0, random.Random(5)

    def make(host=1):
        """2 3 4 5 sit on the places 0 3 4 9; 1, who opened the room, 6, 7 and 8 watch"""
        r = M.new_room("ABCDEF", 1, "n1", now)
        for u, s in ((2, 0), (3, 3), (4, 4), (5, 9)):
            sit(r, u, s, now)
        for u in (6, 7, 8):
            eq(M.join(r, u, "x", now), None)
        r["host"] = host
        return r

    def heir(host, off=()):
        """who gets it when this host leaves while these are offline"""
        r = make(host)
        M.touch(r, set(M.people(r)) - set(off), now + 13)
        eq(M.act(r, host, {"do": "leave"}, now + 13, rng), None)
        return r["host"]
    eq([heir(1), heir(7), heir(3), heir(5), heir(5, {2, 3})], [2, 2, 4, 2, 4], "the next one in seat order")
    eq([heir(1, {2, 3, 4, 5}), heir(3, {2, 4, 5, 1, 6}), heir(6, {2, 3, 4, 5, 1, 7})], [6, 7, 8], "nobody at the table is online: the audience")
    eq([heir(1, range(2, 9)), heir(5, {1, 2, 3, 4, 6, 7, 8})], [2, 2], "nobody is online: anybody")
    r = make()

    def do(uid, do, **a):
        return M.act(r, uid, dict(a, do=do), now, rng)

    def can(uid):
        return {c["do"]: c for c in M.view(r, uid, now)["mine"]["can"]}
    eq([can(1)[k] for k in ("kick", "host", "start")], [{"do": k, "t": [0, 3, 4, 9], "u": [2, 3, 4, 5, 6, 7, 8]} for k in ("kick", "host")] + [{"do": "start", "n": 4}])
    for bad in (1, 99, "7", 7.0, True, [7], {}, -1):
        eq((do(1, "kick", u=bad), do(1, "host", u=bad), do(1, "kick", u=bad, t=0)), ("target",) * 3, bad)
    eq((do(1, "kick"), do(1, "host", t=1), do(6, "kick", u=7), do(6, "host", u=7)), ("target", "target", "host", "host"))
    eq((do(1, "kick", u=7), do(1, "kick", t=3), do(1, "kick", u=5)), (None, None, None))
    eq((M.people(r), [M.join(r, u, "x", now + 119) for u in (7, 3, 5)]), ([2, 4, 1, 6, 8], ["kicked"] * 3))
    # five people are here, but only two have a place; four with a place are enough, wherever the host is
    eq((do(1, "start"), do(6, "seat", t=3), do(8, "seat", t=9), can(1)["start"]["n"]), ("few", None, None, 4))
    eq((do(1, "host", u=6, t=0), r["host"], set(can(1)) & set(M.HOST_ONLY), do(1, "start")), (None, 6, set(), "host"), "u counts if both are there")
    eq((do(6, "host", u=1), do(1, "start"), r["g"]["live"]), (None, None, [0, 3, 4, 9]))
    eq((M.view(r, 1, now)["me"], M.view(r, 1, now)["mine"]["role"], r["host"]), (None, None, 1), "a host in the audience has no card")
    for u in (2, 4, 6, 8):
        if r["phase"] != "over":
            eq(do(u, "leave"), None)
    eq((r["phase"], set(can(1)), do(1, "again"), "start" in can(1)), ("over", {"leave", "say", "mic", "again"}, None, False))


def t_presence():
    """without a sign of life: the audience goes after 45 s, in the lobby a place after 120 s, but only when somebody is there"""
    rng = random.Random(6)

    def at(now, *here):
        M.touch(r, here, now)
        M.tick(r, now, rng)
        return M.people(r)
    r = lobby(4)
    for u in (5, 6):
        eq(M.join(r, u, "x", 0.0), None)
    eq((at(20.0, 1, 2, 5), at(45.0, 1), at(45.25, 1)), ([1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5]))
    ver = r["ver"]
    eq(([x["uid"] for x in M.view(r, 1, 45.25)["watch"]], at(65.0, 1), at(65.25, 1), r["ver"] > ver), ([5], [1, 2, 3, 4, 5], [1, 2, 3, 4], True))
    eq((at(120.0, 1), at(120.25, 1), M.can(r, 1)[3]["t"][:3]), ([1, 2, 3, 4], [1, 2], [2, 3, 4]), "their places are free again")
    eq((at(140.0, 1), at(140.25, 1)), ([1, 2], [1]))
    eq((M.join(r, 3, "x", 141.0), M.seat_of(r, 3)), (None, None), "too late: comes in as everybody does")
    # a host who only watches has as long as somebody with a place: he is sending the link; another spectator has not
    r = M.new_room("ABCDEF", 1, "n1", 0.0)
    sit(r, 2, 4, 0.0)
    eq((M.join(r, 3, "x", 0.0), at(45.0, 2), at(45.25, 2), r["host"]), (None, [2, 1, 3], [2, 1], 1))
    eq((at(120.0, 2), r["host"], at(120.25, 2), r["host"]), ([2, 1], 1, [2], 2))
    # nobody there (the one who opened the room is sending the link): nobody loses anything, until somebody comes in
    r = M.new_room("ABCDEF", 1, "n1", 0.0)
    eq((at(1000.0), at(1700.0), at(1700.0, 1), r["host"]), ([1], [1], [1], 1))
    eq((M.join(r, 2, "x", 1821.0), at(1821.0, 2), r["host"]), (None, [2], 2))
    # a running game: the audience as in the lobby, a player as before: out of the game after 90 s, but still in the room
    t = Table("capone magician doctor detective pro citizen citizen", watch=3).to("talk")
    t.away = {5, 50}
    t.wait(45)
    eq([x["uid"] - UID for x in t.view(0)["watch"]], [50, 51, 52])
    t.wait(0.25)
    eq([x["uid"] - UID for x in t.view(0)["watch"]], [51, 52])
    t.wait(200)
    eq((5 in t.g["live"], M.seat_of(t.r, UID + 5), M.seat_of(t.r, UID + 4)), (False, 5, 4))
    # the host watches the running game and goes away
    t = Table("capone magician doctor detective pro citizen citizen", watch=2).ok(0, "leave")
    t.r["host"], t.away = UID + 50, {50}
    eq((t.wait(120).r["host"], t.wait(0.25).r["host"]), (UID + 50, UID + 1))
    # over: seats stay as before
    t = Table("capone citizen citizen doctor", watch=2).to("talk").ok(1, "leave").ok(2, "leave")
    t.away = {3, 51}
    t.wait(300)
    eq((t.r["phase"], [u - UID for u in M.people(t.r)]), ("over", [0, 3, 50]))
    # forty spectators; seats do not matter, whoever is here already comes back, ghosts take nobody's place
    r = lobby(6, size=6)
    eq([M.join(r, u, "x", 0.0) for u in range(100, 141)], [None] * 40 + ["full"])
    eq((M.join(r, 105, "x", 0.0), M.join(r, 3, "x", 0.0), len(M.people(r))), (None, None, 46))
    eq((M.act(r, 3, {"do": "leave"}, 0.0, rng), M.join(r, 200, "x", 1.0)), (None, "full"), "a free seat is no place in the audience")
    eq((M.act(r, 105, {"do": "seat", "t": 2}, 1.0, rng), M.join(r, 200, "x", 1.0), M.join(r, 201, "x", 1.0)), (None, None, "full"))
    eq((M.join(r, 201, "x", 45.0), M.join(r, 201, "x", 45.5), at(45.5, 201)[-2:]), ("full", None, [200, 201]))


def t_ears():
    """at most 22 people take part in the voice: the players first, then the audience in the order they came; eight microphones"""
    now, rng = 10.0, random.Random(2)
    r = lobby(14, now)
    for u in range(101, 113):
        eq(M.join(r, u, "x", now), None)

    def do(uid, do, **a):
        return M.act(r, uid, dict(a, do=do), now, rng)

    def links(uid):
        return M.view(r, uid, now)["links"]

    def mics():
        v = M.view(r, 1, now)
        on = [x["uid"] for x in v["seats"] + v["watch"] if x and "mic" in x]
        eq(v["links"]["talk"], on)
        return on
    near = [*range(1, 15), *range(101, 109)]
    eq([links(u) for u in (1, 108, 109)], [{"talk": [], "next": [], "all": near, "room": "day"}] * 2 + [DEAF])
    eq(([do(u, "mic") for u in (109, 1, 2, 3, 4, 101, 102, 107, 108, 5, 103)], mics()), (["full"] + [None] * 8 + ["full"] * 2, [1, 2, 3, 4, 101, 102, 107, 108]))
    eq([any(c["do"] == "mic" for c in M.can(r, u)) for u in (1, 108, 5, 109)], [True, True, False, False])
    # somebody from the back sits down: the last one drops out of the voice, the microphone goes off and stays off
    eq((do(112, "seat", t=15), links(112)["all"], links(108), mics()), (None, [*range(1, 15), 112, *range(101, 108)], DEAF, [1, 2, 3, 4, 101, 102, 107]))
    eq((do(2, "stand"), links(2), links(108)["all"][-1], mics()), (None, DEAF, 108, [1, 3, 4, 101, 102, 107]), "stood up: behind all others")
    # the table gets smaller: those who lose their place go to the end as well
    x = marshal.loads(marshal.dumps(r))
    eq((M.act(x, 1, {"do": "opts", "opts": {"size": 6}}, now, rng), M.ears(x)), (None, [1, 3, 4, 5, 6, *range(101, 112), 2, *range(7, 12)]))
    # whoever is offline takes no place
    now += 13
    M.touch(r, set(M.people(r)) - {3, 101}, now)
    M.tick(r, now, rng)
    eq((links(110)["all"], links(111), mics()), ([1, *range(4, 15), 112, *range(102, 111)], DEAF, [1, 4, 102, 107]))
    # signals are only passed on inside this circle, and only to or from an open microphone: two listeners never learn each other's address
    eq([M.may_connect(r, *x) for x in ((1, 110), (110, 1), (102, 103), (5, 6), (110, 5), (1, 111), (111, 1), (111, 2), (1, 3))], [True] * 3 + [False] * 6)
    # a running game: also dead players come before the audience
    t = Table(ALL12, watch=12).to("talk")
    a, b = t.g["turn"]["seat"], t.g["queue"][0]
    circle = [*range(12), *range(50, 60)]
    eq([t.view(s)["links"] for s in (a, 11, 50, 59, 60, 61)], [hear(t, [a], [b], circle)] * 4 + [DEAF] * 2)
    t.no("phase", 50, "mic").ok(10, "leave")
    eq(t.view(60)["links"], hear(t, [a], [b], [*range(10), 11, *range(50, 61)]))
    t.come(10)
    eq([t.view(s)["links"] for s in (10, 59, 60)], [hear(t, [a], [b], circle)] * 2 + [DEAF])
    eq([M.may_connect(t.r, UID + x, UID + y) for x, y in ((a, 59), (59, a), (b, 59), (59, b), (a, 60), (60, a), (58, 59), (59, 58), (t.g["queue"][1], 59))], [True] * 4 + [False] * 5)
    t.to("night", 1)
    none = hear(t, all=[], room="none")
    eq([t.view(s)["links"] for s in (0, 1, 5, 10, 50, 60)], [hear(t, [0, 1, 2], all=[0, 1, 2], room="mafia")] * 2 + [none] * 3 + [DEAF], "by night the audience hears nothing")
    eq([M.may_connect(t.r, UID + x, UID + y) for x, y in ((0, 1), (2, 0), (0, 5), (5, 0), (0, 50), (50, 0), (50, 51), (5, 6))], [True] * 2 + [False] * 6)


# ---------------- random walks ----------------
def rules(r, uid):
    """what the contract lets this person do now, written without looking at can(): {(action, target)}; ("u", 5) is person 5"""
    g, ph, out = r["g"], r["phase"], {("leave", None)}
    taken = [x for x in range(16) if r["seats"][x]]
    s = next((x for x in taken if r["seats"][x]["uid"] == uid), None)
    boss = uid == r["host"]
    if ph in ("lobby", "over"):
        folk = [r["seats"][x] for x in taken if not r["seats"][x]["gone"]] + r["watch"]
        out.add(("say", "all"))
        mics = [p["uid"] for p in folk if p["mic"]]
        if uid in mics or len(mics) < 8 and uid in [p["uid"] for p in folk if p["on"]][:22]:
            out.add(("mic", None))
        if ph == "lobby":
            out |= {("seat", x) for x in range(r["opts"]["size"]) if x not in taken}
            if s is not None:
                out.add(("stand", None))
        if ph == "lobby" and boss:
            others = [x for x in taken if x != s] + [("u", p["uid"]) for p in folk if p["uid"] != uid]
            out |= {(a, x) for a in ("kick", "host") for x in others} | {("opts", None)}
            if len(taken) >= 4:
                out.add(("start", None))
        if ph == "over" and boss:
            out.add(("again", None))
        return out
    role, live, t = g["role"], g["live"], g["turn"]
    mafia = [x for x in live if role[x] in MAFIA]
    rest = [x for x in live if x != s]
    speaks = t is not None and t["seat"] == s
    if speaks or ph == "chaos" and s in live:
        out.add(("say", "all"))
    elif s not in live:
        out.add(("say", "dead"))
    elif ph == "night" and s in mafia and len(mafia) > 1:
        out.add(("say", "mafia"))
    elif ph == "night" and set(g["ties"][s]) & set(live):
        out.add(("say", "ocean"))
    if speaks and not g["shot"]:
        out.add(("done", None))
    if s not in live or g["shot"]:
        return out
    if ph in ("talk", "defence") and not speaks:
        out.add(("sign", None))
    if ph == "talk":
        if t["kind"] == "talk" and g["given"] is None:
            if speaks:
                out |= {("give", x) for x in g["hands"]}
            elif g["day"] > 0:
                out.add(("hand", None))
        if speaks and [x for x in g["guns"] if x["s"] == s and not x["ghost"]]:
            out |= {("shoot", x) for x in rest}
    if ph == "bomb" and g["bomb"]["step"] == "guard" and role[s] == "guard" and g["bomb"]["t"] != s:
        out.add(("shield", None))
    if ph == "bomb" and g["bomb"]["step"] == "code" and g["bomb"]["who"] == s:
        out.add(("code", None))
    if ph == "vote" and g["vote"]["cand"] != s:
        out.add(("vote", g["vote"]["cand"]))
    if ph == "vote2":
        out |= {("vote2", x) for x in g["def"] if x != s}
    if ph == "chaos":
        out |= {("shake", x) for x in rest}
    if ph == "night" and g["night"] > 0:
        n, enemy = g["night"], [x for x in live if x not in mafia]
        boss = next((x for c in MAFIA for x in mafia if role[x] == c), None)
        aims = {"shot": enemy if s == boss else [],
                "block": [x for x in enemy if x != g["held"]] if role[s] == "magician" else [],
                "bomb": enemy if role[s] == "bomber" and g["bombs"] else [],
                "zod": rest if role[s] == "zodiac" and n % 2 == 0 else [],
                "save": (live if g["selfs"] else rest) if role[s] == "doctor" else [],
                "check": rest if role[s] == "detective" else [], "pro": rest if role[s] == "pro" else [],
                "guns": rest if role[s] == "gunner" else [],
                "ocean": [x for x in rest if x not in g["ties"][s]] if role[s] == "ocean" and g["wakes"] else []}
        out |= {(k, x) for k, lst in aims.items() for x in lst}
    return out


def pick(c, rng):
    """a random action out of one entry of `can`, built from this entry alone"""
    a, do = {"do": c["do"]}, c["do"]
    if do == "night":
        a["k"], t = c["k"], rng.sample(c["t"], rng.randint(0 if rng.random() < .1 else 1, min(c["n"], len(c["t"]))))
        a["t"] = t if c["k"] in ("save", "guns") else t[0] if t else None
        if c["k"] == "bomb":
            a["code"] = rng.choice(c["codes"])
        if c["k"] == "guns":
            left, a["real"] = c["stock"], []
            for _ in t:
                a["real"].append(left > 0 and rng.random() < .6)
                left -= a["real"][-1]
    elif do in ("vote2", "shake"):
        a["t"] = rng.choice(c["t"] + [None])
    elif c.get("u") and (not c["t"] or rng.random() < .5):
        a["u"] = rng.choice(c["u"])
    elif "t" in c:
        a["t"] = rng.choice(c["t"]) if c["t"] else None
    if "cur" in c and type(c["cur"]) is bool:
        a["on"] = not c["cur"]
    a.update({"sign": {"v": rng.choice((-1, 0, 1))}, "code": {"code": rng.choice(c.get("codes", [1]))},
              "say": {"text": "%s %d" % (c.get("to"), rng.randrange(10 ** 9))},
              "opts": {"opts": {"talk": rng.choice((30, 45, 60)), "reveal": rng.random() < .5, "intro": rng.choice((None, True, False)),
                                "size": rng.choice(M.SIZES)}}}.get(do, {}))
    return a


def nonsense(r, uid, now, rng):
    """this person presses something that is not offered: an error, and nothing changes"""
    M.touch(r, (uid,), now)                                          # being there is no change
    M.tick(r, now, rng)
    before, can = marshal.dumps(r), {c.get("k", c["do"]) for c in M.can(r, uid)}
    do = rng.choice(sorted(M.ACTIONS - can - {"night"}) + ["night"] * 3)
    k = rng.choice([k for k in (*M.NIGHT, "shot") if k not in can])
    a = {"do": do, "k": k, "t": rng.choice((None, rng.randrange(16), [rng.randrange(16)])), "u": rng.choice((None, *M.people(r))), "on": True, "v": 1,
         "code": 2, "real": [True], "text": "x", "opts": {"talk": 30}}
    assert M.act(r, uid, a, now, rng) is not None, (a, r["phase"])
    assert r == marshal.loads(before), ("a refused action changed something", a)


WEIGHT = {"leave": .0015, "say": .12, "mic": .1, "seat": .1, "stand": .02, "opts": .1, "kick": .02, "host": .03, "start": .5, "again": .3, "done": .3,
          "hand": .15, "sign": .15, "vote": .5, "shoot": .5, "code": .7, "shield": .3}


def walk(n, rng, over=2):
    """plays by `can` alone and yields (room, now, what happened) after every action and every step of the clock. Others come to watch, write,
    leave, come back, press nonsense, and sit down as soon as there is a lobby again; sometimes the host only watches"""
    now = 1000.0
    r = M.new_room("RANDOM", UID, "P0", now)
    M.set_opts(r, {"size": next(x for x in M.SIZES if x >= n)})
    for u, s in enumerate(rng.sample(range(r["opts"]["size"]), n), rng.random() < .3):
        assert M.join(r, UID + u, "P%d" % u, now) is None and M.act(r, UID + u, {"do": "seat", "t": s}, now, rng) is None
    yield r, now, None
    asleep, left, new = {}, [], itertools.count(UID + 50)
    while True:
        if rng.random() < .12:
            uid = left.pop(rng.randrange(len(left))) if left and rng.random() < .6 else next(new)
            if M.join(r, uid, "P%d" % (uid - UID), now) is None:
                M.tick(r, now, rng)                                  # the server does the same: whoever comes back is online at once
                yield r, now, None
        for uid in rng.sample(M.people(r), len(M.people(r))):
            if M.person(r, uid) is None or asleep.get(uid, 0) > now:
                continue
            seated = M.seat_of(r, uid) is not None
            if rng.random() < (.01 if seated else .1):
                nonsense(r, uid, now, rng)
                yield r, now, None
            for c in M.can(r, uid):
                if rng.random() < WEIGHT.get(c["do"], .8) * (1 if seated or c["do"] != "leave" else 20):
                    a = pick(c, rng)
                    if c.get("t") == [] and not c.get("u"):
                        continue
                    err = M.act(r, uid, a, now, rng)
                    assert err is None or err == "rate", (err, a, c)
                    left += [uid] if c["do"] == "leave" else []
                    yield r, now, (uid, a)
                    break                                            # the other entries are out of date now
        if rng.random() < .02:
            asleep[rng.choice(M.people(r) or [0])] = now + rng.choice((15, 40, 95))
        if r["phase"] == "over":
            over -= 1
            if over < 0 or not M.people(r):
                return
        elif r["phase"] == "lobby" and len(M.people(r)) < 4:
            return
        # sometimes the next event, sometimes in between
        now = r["until"] if r["until"] and rng.random() < .8 else now + rng.random() * 12
        M.touch(r, {u for u in M.people(r) if asleep.get(u, 0) <= now}, now)
        M.tick(r, now, rng)
        yield r, now, None


def states(seed, every, count=None):
    """(room, now, rng) of random moments of random games, all table sizes; what is rare in a game comes more often here"""
    rng, left = random.Random(seed), count or 10 ** 9
    for i in itertools.count():
        for r, now, _ in walk(4 + i % 13, rng):
            common = r["phase"] in ("lobby", "vote") or r["phase"] == "talk" and not r["g"]["guns"] or (
                r["phase"] == "night" and r["g"]["night"] != 2)          # the second night is the first one of the zodiac
            if rng.random() * every < (1 if common else every if r["phase"] == "bomb" else 5):
                yield r, now, rng
                left -= 1
                if not left:
                    return


AIMED = ("night", "seat", "kick", "host", "give", "shoot", "vote", "vote2", "shake")
JUNK = [None, -1, 16, 99, "3", 2.0, True, [1], [1, 2], [None], {}, "x" * 50]


def t_can():
    """act() takes exactly what `can` offers, and `can` offers exactly what the contract allows"""
    every = {("talk", x) for x in ("hand", "give", "done", "sign", "shoot", "say")} | {("bomb", "shield"), ("bomb", "code"), ("vote", "vote"),
            ("vote2", "vote2"), ("chaos", "shake"), ("last", "done"), ("defence", "sign"), ("over", "again"), ("lobby", "start"), ("lobby", "stand"),
            ("watch", "lobby", "seat"), ("watch", "lobby", "start"), ("watch", "over", "again"), ("watch", "night", "say"), ("watch", "talk", "say")}
    every |= {("night", k) for k in (*M.NIGHT, "shot")}
    seen, count = set(), 0
    for r, now, rng in states(11, 60):
        count += 1
        if count > 800 and every <= seen:                            # every action came up, in the hands of its owner and of all others
            break
        assert count < 5000, ("never came up", every - seen)
        M.touch(r, set(M.people(r)), now)
        M.tick(r, now, rng)
        before = marshal.dumps(r)
        eq(M.act(r, 5, {"do": "leave"}, now, rng), "not_in_room")
        for uid in M.people(r):
            may, can = rules(r, uid), M.can(r, uid)
            has = {(c.get("k", c["do"]), x) for c in can for x in (c["t"] if "t" in c else [c.get("to")])}
            has |= {(c["do"], ("u", u)) for c in can for u in c.get("u", ())}
            eq(has, may, (r["phase"], uid))
            eq(len(can), len({(c["do"], c.get("k")) for c in can}))
            seen |= {(r["phase"], x[0]) for x in may} | {("watch", r["phase"], x[0]) for x in may if M.seat_of(r, uid) is None}
            names = {x[0] for x in may}
            for do in ["night/" + k for k in (*M.NIGHT, "shot", "?")] + sorted(M.ACTIONS - {"night"}) + ["fly"]:
                do, k = do.split("/") if "/" in do else (do, None)
                name, targets = k or do, list(range(16)) + JUNK
                if do not in AIMED:
                    targets = [None]
                elif name not in names:                              # not their turn, not their card, not now: a few targets are enough
                    targets = rng.sample(targets, 3)
                for t in targets:
                    a = {"do": do, "t": t, "on": not next((c["cur"] for c in can if c["do"] == do and type(c.get("cur")) is bool), False),
                         "v": 1, "code": 2, "text": "x", "opts": {"talk": 45}, "real": [False] * (len(t) if type(t) is list else 1)}
                    if k:
                        a["k"] = k
                    if t is None or t == [] or do not in AIMED:
                        want = name in names and not (t is None and do in ("seat", "kick", "host", "give", "shoot"))
                    elif type(t) is list:
                        n = next((c["n"] for c in can if k and c.get("k") == k), 0)
                        want = do == "night" and len(t) <= n and all(type(x) is int and (name, x) in may for x in t)
                    else:
                        want = type(t) is int and (name, t) in may
                    if want:
                        err = M.act(marshal.loads(before), uid, a, now, random.Random(1))
                        assert err is None or err == "rate", (err, a, r["phase"])
                    else:
                        assert M.act(r, uid, a, now, rng) is not None, (a, r["phase"])
            for do in ("kick", "host"):
                for u in [*M.people(r), 5, *JUNK] if uid == r["host"] else rng.sample(M.people(r), 1):
                    fresh = marshal.loads(before)
                    err = M.act(fresh, uid, {"do": do, "u": u}, now, rng)
                    eq(err is None, type(u) is int and (do, ("u", u)) in may, (do, u))
                    if err is None:
                        yes(M.person(fresh, u) is None if do == "kick" else fresh["host"] == u)
        eq(r, marshal.loads(before), "refused actions changed the room")
    return "%d rooms" % count


def scramble(r, me, rng):
    """the same room with everything different that this person must not know. Their view must stay the same"""
    r = marshal.loads(marshal.dumps(r))
    g, s0 = r["g"], M.seat_of(r, me)
    for p in M.everybody(r):
        if p["uid"] != me:
            r["said"][str(p["uid"])], r["pv"][str(p["uid"])] = [1.0] * rng.randrange(5), rng.randrange(99)
    r["ban"] = [[7, rng.random()]]
    if not g or r["phase"] == "over":
        return r
    role, live = g["role"], g["live"]
    mine = role[s0] if s0 is not None else "audience"
    team = mine in MAFIA and s0 in g["met"]
    # cards: I know my own, as mafia my team; of the others at most a side
    known = {s0} | ({s for s in range(16) if role[s] in MAFIA} if team else set())
    groups = collections.defaultdict(list)
    for s in range(16):
        if role[s] and s not in known and s != g["known"]:
            open_side = s in g["shown"] or s0 is not None and s in g["ties"][s0]
            groups[M.side(g, s) if open_side else "?"].append(s)
    for x in groups.values():
        cards = [role[s] for s in x]
        rng.shuffle(cards)
        for s, c in zip(x, cards):
            role[s] = c
    picks_team = team and s0 in live and r["phase"] == "night"
    for k in (*M.NIGHT, "shot"):
        if picks_team and k in ("shot", "block", "bomb") or M.NIGHT.get(k) == mine:
            continue
        g["picks"].pop(k, None)
        if rng.random() < .6:
            x = rng.randrange(16)
            g["picks"][k] = {"bomb": [x, 1], "save": [x], "guns": [[x, True]]}.get(k, x)
    if "bomb" in g["picks"] and mine != "bomber":
        g["picks"]["bomb"][1] = rng.randint(1, 4)
    if g["bomb"] and mine != "bomber" and g["bomb"]["step"] != "end":
        g["bomb"]["code"] = rng.randint(1, 4)
    for x in g["guns"]:
        x["dud"] = rng.random() < .5
        if mine != "gunner":
            x["real"] = rng.random() < .5
        if x["s"] != s0:
            x["ghost"] = rng.random() < .5
    if mine != "gunner":
        g["guns"] = [x for x in g["guns"] if x["s"] == s0 or rng.random() < .5]
        g["stock"] = rng.randrange(3)
    if mine != "detective":
        g["checks"] = [{"n": 1, "t": rng.randrange(16), "r": rng.choice(("mafia", "clean", "blocked"))}]
    if g["nap"]:
        g["pick"] = {k: v for k, v in g["pick"].items() if k == str(s0)}
        if r["phase"] == "vote2":
            g["pick"].update((str(s), rng.choice(g["def"])) for s in live if s != s0 and rng.random() < .5)
    for s in range(16):
        if s != s0:
            g["ties"][s] = rng.sample(range(16), rng.randrange(3))
    for ch in ("mafia", "ocean", "dead"):
        r["say"][ch] = [m for m in r["say"][ch] if me in m["to"]]
        for _ in range(rng.randrange(3)):
            r["say"][ch].insert(rng.randrange(len(r["say"][ch]) + 1),
                                {"i": 9, "s": 1, "uid": 1, "name": "x", "x": "SECRET", "at": 1.0, "to": [u for u in M.people(r) if u != me]})
    if not team:
        g["held"] = rng.choice((None, rng.randrange(16)))
    for k, card in (("bombs", "bomber"), ("selfs", "doctor"), ("wakes", "ocean")):
        if mine != card:
            g[k] = rng.randrange(2)
    g["story"] = [{"k": "SECRET"}]
    g["win"] = rng.choice((None, "m", "c", "z"))                     # decided, but the morning, the shot or the last words still run
    g["calm"], g["fell"] = rng.randrange(5), rng.random() < .5
    return r


# all that may be public: whatever is added to the log or to a seat has to be thought about here first
LOG = {"start": "n", "died": "t", "bomb": "t", "fire": "s t real", "shield": "s", "boom": "s ok", "vote": "done", "out": "s totals", "left": "s",
       "chaos": "", "shake": "t", "over": "win"}
SEAT, WATCH = {"s", "uid", "name", "alive", "on", "left", "side", "tag", "mic"}, {"uid", "name", "on", "mic"}
VIEW = set("code ver now host chat opts me mine phase day night until seats watch links log say".split())
MORE = {"talk": "turn signs hands given shot bomb", "defence": "turn signs def", "last": "turn signs out", "morning": "died bomb", "bomb": "bomb",
        "vote": "vote", "vote2": "vote2 def", "out": "out", "chaos": "chaos", "over": "over"}


def t_secrets():
    """a view must not change when anything changes that its owner must not know; and no foreign card is in it by name"""
    seen, words = collections.Counter(), re.compile('"(%s)"' % "|".join({c for x in M.ROLES.values() for c in x}))
    for r, now, rng in states(12, 45, 4000):
        g = r["g"]
        for e in r["log"]:
            eq(set(e), {"i", "at", "k", *LOG[e["k"]].split()})
        for uid in M.people(r):
            s = M.seat_of(r, uid)
            a = M.view(r, uid, now)
            b = M.view(scramble(r, uid, rng), uid, now)
            assert a == b, "seat %s in %s:\n%s" % (s, r["phase"], "\n".join("%s\n%s" % (a[k], b.get(k)) for k in a if a[k] != b.get(k)))
            seen[r["phase"], s is None] += 1
            # nor when something public happens: the number must not make a jump that tells how much the others heard before
            go = [p["uid"] for p in (M.everybody(r) if r["phase"] in ("lobby", "over") else r["watch"]) if p["uid"] != uid]
            if go and rng.random() < .3:
                x, y, u = marshal.loads(marshal.dumps(r)), scramble(r, uid, rng), rng.choice(go)
                for z in (x, y):
                    eq(M.act(z, u, {"do": "leave"}, now, DICE), None)
                eq(M.view(x, uid, now), M.view(y, uid, now), "somebody left")
            yes(set(a) <= VIEW | set(MORE.get(r["phase"], "").split()), set(a))
            yes(all(set(x) <= SEAT for x in a["seats"] if x) and all(set(x) <= WATCH for x in a["watch"]))
            if s is None:                                            # exactly the public things
                eq((a["me"], {k: x for k, x in a["mine"].items() if k != "can"}), (None, NOBODY))
                yes({c["do"] for c in a["mine"]["can"]} == {"leave", "say"} or r["phase"] in ("lobby", "over"))
                yes({m["ch"] for m in a["say"]} <= {"all", "dead"})
            if g and r["phase"] != "over":
                known = {g["role"][s]} | ({x for x in g["role"] if x in MAFIA} if s in g["met"] else set()) if s is not None else set()
                rest = json.dumps(dict(a, seats=[x and dict(x, tag=None) for x in a["seats"]], links=dict(a["links"], room=""), say=[]))
                rest = re.sub('"(do|k|to|r|step)": "[a-z]+"', "", rest)             # some cards are also names of choices, chats, results
                yes(set(words.findall(rest)) <= known, rest)
                sides = {x["s"]: x["side"] for x in a["seats"] if x and "side" in x}
                eq(set(sides), set(g["shown"]))
                yes(all(x not in g["live"] for x in sides))
                if s not in g["met"]:
                    yes("team" not in a["mine"] and "picks" not in a["mine"] and a["links"]["room"] != "mafia")
                yes(("team" in a["mine"]) == (s in g["met"]))
    phases = "deal talk night morning bomb vote defence vote2 out last chaos over lobby".split()
    eq({(ph, w) for ph in phases for w in (False, True)} - set(seen), set(), "everything was seen, from the table and from the audience")
    # nobody knows the team before night 0, not even the mafia
    t = Table(ALL12, intro=True)
    for ph in ("deal", "talk"):
        yes("team" not in t.to(ph).view(0)["mine"])
    # the dead and the audience see what the living see: no cards, no private talk
    t = Table(ALL12, watch=1).to("talk", 1).ok(11, "leave").come(11)
    a, b, c = t.view(10), t.view(11), t.view(50)
    for k in ("me", "mine", "ver"):
        a.pop(k), b.pop(k), c.pop(k)
    eq((a, a), (b, c))

    # a night full of secret choices without a visible result looks, second by second and with its numbers, like one in which nobody did anything
    def night(k, **choices):
        t, seen = Table(ALL12, watch=2).to("night", k), []
        if choices:
            t.choose(**choices).ok(0, "say", text="psst")
        while t.r["phase"] != "talk" or len(seen) < 60:
            seen.append([t.wait(1).view(s) for s in (50, 51, 8, 11)])
        return seen
    for k, choices in ((1, [dict(block=4), dict(check=1, pro=3), dict(save=[5, 6]), dict(guns=[(5, True), (6, False)]), dict(ocean=10), dict(shot=10, save=[10, 4])]),
                       (2, [dict(zod=9, save=[9], block=5, check=0), dict(block=3, zod=9), dict(shot=3, block=6, pro=11)])):
        calm = night(k)
        for x in choices:
            eq(night(k, **x) == calm, True, x)
    return "%d looks from the table, %d from the audience" % tuple(sum(n for k, n in seen.items() if k[1] == w) for w in (False, True))


def t_versions():
    """the number moves with every change of the own view, never because of somebody else's secret action, and never down: not even for
    those who sit down, stand up, leave and come back"""
    secret, back = collections.Counter(), 0
    for i in range(39):
        rng, old, last, pub = random.Random(500 + i), {}, {}, (0, "")
        for r, now, what in walk(4 + i % 13, rng, over=0):
            new, who, was, pub = {}, None, pub, (r["ver"], json.dumps(M.public(r)))
            assert pub == was or pub[0] > was[0], "the public part changed and the number of the room did not"
            for uid in M.people(r):
                v = M.view(r, uid, now)
                n = v.pop("ver")
                del v["now"]
                new[uid] = (n, json.dumps(v))
            if what:
                g, (uid, a) = r["g"], what
                seat = {u: M.seat_of(r, u) for u in new}
                if a["do"] == "night":
                    who = [u for u, s in seat.items() if s in g["live"] and M.side(g, s) == "m"] if a["k"] in ("shot", "block", "bomb") else [uid]
                elif a["do"] == "vote2" and g and g["nap"] and r["phase"] == "vote2":
                    who = [uid]
                elif a["do"] == "say" and not a["text"].startswith("all"):
                    chat = {u: "dead" if s not in g["live"] else "mafia" if M.side(g, s) == "m" else "ocean" for u, s in seat.items()}
                    who = [u for u in new if a["text"].startswith(chat[u])]
            for uid, (n, v) in new.items():
                assert n >= last.get(uid, 0), "a lower number than before"
                back += uid in last and uid not in old
                if uid in old:
                    if v != old[uid][1]:
                        assert n > old[uid][0], ("changed without a new number", what)
                    if who is not None and uid not in who:
                        secret[M.seat_of(r, uid) is None] += 1
                        assert (n, v) == old[uid], ("a secret action of others is visible", what)
                last[uid] = n
            old = new
    yes(secret[False] > 10000 and secret[True] > 3000 and back > 100, (secret, back))
    return "%d looks at others after a secret action, %d from the audience; %d came back" % (secret[False], secret[True], back)


def game(n, rng):
    """one fast random game: only the engine, the clock jumps from event to event"""
    now = 0.0
    r = M.new_room("RANDOM", 0, "P", now)
    for u in range(1, n):
        M.join(r, u, "P", now)
    for s, p in zip(rng.sample(range(16), n), r["watch"]):           # quicker than sitting down one by one
        r["seats"][s] = p
    r["watch"], r["opts"]["size"] = [], 16
    M.act(r, 0, {"do": "start"}, now, rng)
    g, folk, steps, rnd, new = r["g"], [p for p in r["seats"] if p], 0, rng.random, itertools.count(100)
    mob, count = (), 0

    def do(s, **a):
        err = M.act(r, r["seats"][s]["uid"], a, now, rng)
        assert err is None, (err, a, r["phase"], g)
    while r["phase"] != "over":
        steps += 1
        assert steps < 2500, "endless"
        if rnd() < .08:                                              # the audience: comes, goes, writes, presses what it finds
            x, uid = rnd(), rng.choice(r["watch"])["uid"] if r["watch"] else None
            if uid is None or x < .3:
                M.join(r, next(new), "W", now)
            elif x < .8:
                err = M.act(r, uid, {"do": "leave"} if x < .4 else {"do": "say", "text": "x"}, now, rng)
                assert err in (None, "rate"), err
            else:
                nonsense(r, uid, now, rng)
        ph, live = r["phase"], g["live"]
        if ph == "talk":
            t = g["turn"]
            if g["guns"] and not g["shot"] and t["kind"] != "def" and rnd() < .4 and M.can(r, r["seats"][t["seat"]]["uid"])[-1]["do"] == "shoot":
                do(t["seat"], do="shoot", t=rng.choice([s for s in live if s != t["seat"]]))
            elif t["kind"] == "talk" and g["day"] and rnd() < .05:
                s = rng.choice(live)
                if s != t["seat"] and not g["shot"]:
                    do(s, do="hand", on=True)
                    do(t["seat"], do="give", t=s)
        elif ph == "night" and g["night"]:
            for s in list(live):
                if g["role"][s] not in ("citizen", "guard"):
                    for c in M.can(r, r["seats"][s]["uid"]):
                        if c["do"] == "night" and rnd() < .8:
                            do(s, **pick(c, rng))
        elif ph == "vote":
            v = g["vote"]
            if not v["done"]:
                mob = rng.sample(live, rng.choice((0, 1, 1, 2)))
            if v["cand"] in mob:
                for s in rng.sample([s for s in live if s != v["cand"]], rng.randint(len(live) // 3, len(live) - 1)):
                    do(s, do="vote", t=v["cand"])
        elif ph == "vote2":
            for s in live:
                if g["def"] != [s] and rnd() < .7:
                    do(s, do="vote2", t=rng.choice([x for x in g["def"] if x != s]))
        elif ph == "bomb":
            b, guard = g["bomb"], M.living(g, "guard")
            if b["step"] == "guard" and guard not in (None, b["t"]) and rnd() < .5:
                do(guard, do="shield")
            elif b["step"] == "code" and rnd() < .8:
                do(b["who"], do="code", code=rng.randint(1, 4))
        elif ph == "chaos":
            for s in rng.sample(live, 3):
                if r["phase"] == "chaos" and rnd() < .6:
                    do(s, do="shake", t=rng.choice([x for x in live if x != s]))
        if rnd() < .002 and r["phase"] != "over":
            do(rng.choice(g["live"]), do="leave")
        if r["phase"] == "over":
            break
        if len(g["live"]) != count:
            count = len(g["live"])
            assert M.winner(g) is None or g["win"], "a decided game goes on"
            assert g["live"] == sorted(set(g["live"]))
        assert r["until"] >= now
        now = r["until"]
        for p in folk + r["watch"]:
            p["seen"] = now
        M.tick(r, now, rng)
        assert r["phase"] == "over" or r["until"] > now, "the clock stands still"
    assert g["win"] in ("m", "c", "z", "draw")
    assert all(M.view(r, u, now)["over"]["win"] == g["win"] for u in M.people(r)[-2:])
    return g["win"], steps, now


def t_games():
    total, longest = collections.Counter(), 0
    for n in range(4, 17):
        rng = random.Random(n)
        for _ in range(GAMES):
            win, steps, secs = game(n, rng)
            total[win] += 1
            longest = max(longest, steps)
        yes(all(total[w] for w in ("mc" if n < 10 else "mcz")))
    yes(total["draw"] <= 13 * GAMES * .01, total)
    return "%d games for every n = 4..16, wins %s, at most %d steps" % (GAMES, dict(total), longest)


def t_json():
    """a room can be written and read at any moment: the game goes on exactly as it would have"""
    for i in range(120):
        ends = []
        for cut in (False, True):
            rng, dice = random.Random(900 + i), random.Random(i)
            box = None
            for r, now, what in walk(4 + i % 13, rng, over=0):
                if cut and dice.random() < .1:
                    fresh = json.loads(json.dumps(r))
                    assert fresh == r
                    r.clear()
                    r.update(fresh)                                  # the walk goes on with what came back from the file
                box = r
            ends.append(json.dumps(box, sort_keys=True))
        eq(ends[0], ends[1])
    for r, now, rng in states(21, 90, 300):                          # later in time: the same picture with the same time left
        uid = rng.choice(M.people(r))
        M.touch(r, set(M.people(r)), now)
        M.tick(r, now, rng)
        a = M.view(r, uid, now)
        a = json.loads(json.dumps(a))
        M.shift(r, 777.0, now + 777)
        M.tick(r, now + 777, rng)
        b = json.loads(json.dumps(M.view(r, uid, now + 777)))
        yes(b.pop("ver") > a.pop("ver"))
        for x, y in ((a, b), (a.get("turn") or {}, b.get("turn") or {})):
            for k in ("now", "until", "skip"):
                t = (x.pop(k, None), y.pop(k, None))
                yes(t[0] is t[1] is None or abs(t[1] - t[0] - 777) < .01, (k, t))
        eq(a, b)


# ---------------- the routes ----------------
API = "/wk/api/s/mf/"
PORT = itertools.cycle(range(8901, 8949))


def J(obj, status=200):
    return web.json_response(obj, status=status, dumps=lambda o: json.dumps(o, ensure_ascii=False))


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


class Site:
    """a server like web.py with fake people: the header of person 5 is "u5"; group -100 has the members 1..29"""

    def __init__(self, path, clock=None, mini=True):
        self.path, self.clock, self.asked = path, clock, 0

        async def person(req):
            u = check(req.headers.get("X-Init-Data", ""))
            if not u:
                raise web.HTTPUnauthorized(text="init")
            return u

        def check(raw):
            return {"id": int(raw[1:]), "first_name": "P" + raw[1:], "last_name": "<b>"} if raw[:1] == "u" and raw[1:].isdigit() else None

        async def member(cid, uid):
            self.asked += 1
            await asyncio.sleep(0)
            return cid == -100 and uid < 30
        self.W = {"J": J, "v_member": member, "ice_servers": lambda uid: [{"urls": ["stun:x"], "username": str(uid)}],
                  "__file__": os.path.join(path, "web.py"), "check_init": check}
        if mini:
            self.W["_mini_user"] = person

    async def __aenter__(self):
        app = web.Application(client_max_size=12 * 1024 * 1024)
        self.st = M.install(app, self.W)
        if self.clock:
            self.st.clock = self.clock
        # like web.py starts it, not aiohttp's TestServer: that one stops the handler of a broken connection, the real one does not
        self.run = web.AppRunner(app, access_log=None)
        await self.run.setup()
        port = next(PORT)
        await web.TCPSite(self.run, "127.0.0.1", port).start()
        self.http = aiohttp.ClientSession("http://127.0.0.1:%d" % port, connector=aiohttp.TCPConnector(limit=0))
        return self

    async def __aexit__(self, *_):
        await self.run.cleanup()
        await self.http.close()

    async def call(self, uid, name, body=None, status=200, **q):
        h = {"X-Init-Data": "u%s" % uid}
        if body is None:
            res = await self.http.get(API + name, params=q, headers=h)
        else:
            res = await self.http.post(API + name, headers=h, **({"data": body} if isinstance(body, (bytes, str)) else {"json": body}))
        eq((res.status, res.headers["Cache-Control"]), (status, "no-store"))
        d = json.loads(await res.text(), parse_constant=lambda x: 1 / 0)
        eq(d["ok"], "err" not in d)
        return d

    async def act(self, uid, code, do, **a):
        return await self.call(uid, "act", {"code": code, "a": dict(a, do=do)})

    async def room(self, *uids, chat=0, opts=None, watch=()):
        """uids sit down in this order, the first one is the host; `watch` stays in the audience"""
        code = (await self.call(uids[0], "new", {"chat": chat, "opts": opts}))["v"]["code"]
        for u in [*uids[1:], *watch]:
            eq((await self.call(u, "join", {"code": code}))["v"]["me"], None)
        for s, u in enumerate(uids):
            eq((await self.act(u, code, "seat", t=s))["v"]["me"], s)
        return code


async def h_errors(tmp):
    """sign-in, rooms, groups, sizes, rate limit"""
    async with Site(tmp) as x:
        for uid in ("", "x", "5x"):
            eq(await x.call(uid, "rooms", status=401), {"ok": False, "err": "auth"})
        d = await x.call(1, "new", {"chat": 0, "opts": {"talk": 30}})
        v = d["v"]
        eq((v["me"], v["host"], v["phase"], v["watch"][0]["name"], v["opts"]["talk"], d["ice"][0]["username"]), (None, 1, "lobby", "P1 b", 30, "1"))
        yes(len(v["code"]) == 6 and not set(v["code"]) - set(M.LETTERS) and not set("IL01O") & set(M.LETTERS))
        code = v["code"]
        eq((await x.call(2, "join", {"code": "  %s " % code.lower()}))["v"]["me"], None)
        eq([y["uid"] for y in (await x.call(2, "join", {"code": code}))["v"]["watch"]], [1, 2])
        eq((await x.call(3, "join", {"code": "AAAAAA"}))["err"], "no_room")
        for name, body in (("act", {"code": code, "a": {"do": "say", "text": "x"}}), ("sig", {"code": code, "to": 1, "type": "ice"})):
            eq((await x.call(3, name, body))["err"], "not_in_room", "a foreign room")
            eq((await x.call(3, name, dict(body, code="AAAAAA")))["err"], "no_room")
            eq((await x.call(3, name, dict(body, code=None)))["err"], "no_room")
        eq((await x.call(3, "state", code=code))["err"], "not_in_room")
        # groups
        eq([(await x.call(40, "new", {"chat": -100}))["err"], (await x.call(4, "new", {"chat": -5}))["err"], (await x.call(4, "new", {"chat": "-100"}))["err"]],
           ["not_member", "not_member", "bad"])
        eq((await x.call(4, "new", {"opts": {"talk": 1}}))["err"], "bad")
        eq((await x.call(4, "rooms"))["mine"], None, "nothing is left of the failed attempts")
        group = await x.room(4, 5, chat=-100)
        eq((await x.call(41, "join", {"code": group}))["err"], "not_member")
        eq((await x.call(41, "rooms", chat=-100))["err"], "not_member")
        n = x.asked
        for _ in range(5):
            await x.call(6, "rooms", chat=-100)
        yes(x.asked <= n + 1, "Telegram is not asked every time")
        n, now = x.asked, x.st.clock()
        x.st.clock = lambda: now
        for _ in range(5):
            eq((await x.call(42, "rooms", chat=-100))["err"], "not_member")
        eq(x.asked, n + 1, "a no is remembered too")
        now += 16
        eq(((await x.call(42, "rooms", chat=-100))["err"], x.asked), ("not_member", n + 2), "but not long: they may have joined")
        x.W["_mini_cov"] = lambda chat: chat == -100
        eq([(await x.call(7, "rooms", chat=-1000 - i))["err"] for i in range(3)] + [x.asked], ["not_member"] * 3 + [n + 2], "groups without our bot are not asked for")
        del x.W["_mini_cov"]
        got = [(await x.call(8, "rooms", chat=-1000 - i))["err"] for i in range(M.ASKS + 2)]
        eq((got, x.asked), (["not_member"] * M.ASKS + ["rate"] * 2, n + 2 + M.ASKS))
        now += 61
        eq((await x.call(8, "rooms", chat=-100))["ok"], True)
        made = [(await x.call(30, "new", {})).get("err") for _ in range(M.MADE + 1)]
        eq((made, (await x.call(30, "rooms"))["mine"] is not None), ([None] * M.MADE + ["rate"], True))
        now += M.MADE_T
        old, M.ROOMS = M.ROOMS, len(x.st.rooms)
        eq((await x.call(31, "new", {}))["ok"], True, "the house is full: an empty old lobby makes room")
        eq(len(x.st.rooms), M.ROOMS)
        for u in [u for u in x.st.where]:
            M.touch(x.st.rooms[x.st.where[u]], (u,), now)
        eq((await x.call(32, "new", {}))["err"], "busy", "there is somebody in every room")
        eq((await x.call(32, "rooms"))["mine"], None)
        mine = x.st.where[31]
        waits = asyncio.create_task(x.call(31, "state", code=mine, v=(await x.call(31, "state", code=mine))["v"]["ver"]))
        await until(lambda: any(p.uid == 31 and p.fut for p in x.st.polls.get(mine, ())))
        now += 60
        for r in x.st.rooms.values():
            r["ts"] = now + (r["code"] != mine)
        eq((await x.call(32, "new", {"opts": {"talk": 1}}))["err"], "bad")
        eq(len(x.st.rooms), M.ROOMS, "a bad wish closes nobody's table")
        for _ in range(M.ROOMS - 1):                                 # all the empty ones may go, but not the one where 31 waits without a sound
            eq(((await x.call(32, "new", {}))["ok"], mine in x.st.rooms), (True, True))
        waits.cancel()
        await asyncio.gather(waits, return_exceptions=True)
        x.st.rooms[mine]["ts"] = 0
        await until(lambda: not x.st.polls.get(mine))
        now += 60
        d = await x.call(31, "new", {})
        eq((d.get("err"), d["ok"] and d["v"]["host"], mine in x.st.rooms), (None, 31, False), "my own empty table is the oldest: it goes, I get the new one")
        M.ROOMS = old
        now += 61
        eq((await x.call(8, "rooms", chat=-100))["ok"], True)
        x.st.sweep()
        eq((sorted(x.st.made), list(x.st.asks)), ([31, 32], [8]), "old times are forgotten")
        x.st.clock = time.time
        code = (await x.call(1, "new", {}))["v"]["code"]             # the first table has made room
        eq((await x.call(2, "join", {"code": code}))["ok"], True)
        # two people tap the same place: the second one gets the error and the fresh view
        eq((await x.act(1, code, "seat", t=1))["v"]["me"], 1)
        d = await x.act(2, code, "seat", t=1)
        eq((d["ok"], d["err"], d["v"]["me"], d["v"]["seats"][1]["uid"]), (False, "target", None, 1))
        eq((await x.act(2, code, "seat", t=0))["v"]["me"], 0)
        # leaving and kicking
        eq(await x.act(2, code, "leave"), {"ok": True, "v": None})
        eq((await x.call(2, "rooms"))["mine"], None)
        await x.call(2, "join", {"code": code})
        eq((await x.act(1, code, "kick", u=2))["v"]["watch"], [])
        eq(((await x.call(2, "state", code=code))["err"], (await x.call(2, "join", {"code": code}))["err"], (await x.call(2, "new", {}))["ok"]), ("not_in_room", "kicked", True))
        await x.act(1, code, "leave")
        eq((await x.call(1, "state", code=code))["err"], "no_room", "an empty lobby is gone")
        eq(code in x.st.rooms, False)
        # what is not JSON, too big, or not an object
        for body in ("", "{", "[]", "5", "null", '"x"', "[" * 6000, '{"code":' * 900, b"\xff\xfe\x00", '{"a":' + "9" * 5000 + "}"):
            for name in ("act", "join", "sig"):
                yes((await x.call(9, name, body))["err"] in ("bad", "no_room"), (name, body[:20]))
        eq((await x.call(9, "act", "x" * 9000))["err"], "too_big")
        # 400 requests in 60 s, the next person is not concerned
        got = [(await x.call(20, "rooms")).get("err") for _ in range(403)]
        eq((got[:400], got[400:]), ([None] * 400, ["rate"] * 3))
        eq((await x.call(21, "rooms"))["ok"], True)
        x.st.clock = lambda now=x.st.clock() + 61: now
        eq((await x.call(20, "rooms"))["ok"], True)
    async with Site(tmp, mini=False) as x:                           # without _mini_user: check_init and the header
        eq((await x.call(7, "rooms"))["ok"], True)
        eq((await x.call("?", "rooms", status=401))["err"], "auth")


async def h_rooms(tmp):
    """one room per person, the list of a group, pictures, 40 spectators, and how long a poll may wait"""
    clock = Clock()
    async with Site(tmp, clock) as x:
        st = x.st

        async def me(uid):
            return (await x.call(uid, "rooms"))["mine"]

        async def listed(uid=9):
            return {d.pop("code"): d for d in (await x.call(uid, "rooms", chat=-100))["rooms"]}
        a = await x.room(1, 2, chat=-100, opts={"size": 8}, watch=(3,))
        lobby = {"host": 1, "name": "P1 b", "n": 2, "w": 1, "size": 8, "started": False, "phase": "lobby"}
        eq(await listed(), {a: lobby})
        eq([await me(u) for u in (1, 3, 4)], [dict(lobby, code=a, chat=-100)] * 2 + [None])
        # everybody's own Telegram picture, on the seats and in the audience: signed address, "" without one; an error there never stops the game
        d = (await x.call(3, "state", code=a))["v"]
        eq(any("pic" in y for y in d["seats"] + d["watch"] if y), False)
        asked = []
        x.W["_mini_pic"] = lambda uid: (asked.append(uid), "/wk/mp/%d/abc" % uid if uid != 2 else 1 / 0)[1]
        for d in (await x.act(3, a, "mic", on=True), await x.call(3, "state", code=a), await x.call(1, "state", code=a), await x.act(2, a, "mic", on=False)):
            eq([y["pic"] for y in d["v"]["seats"] + d["v"]["watch"] if y], ["/wk/mp/1/abc", "", "/wk/mp/3/abc"])
        eq(asked, [1, 2, 3], "once per version, not for everybody who looks")
        # a new room or another room: the old one is left, from the lobby, the audience, as a dead person or when it is over
        b = (await x.call(3, "new", {"chat": -100}))["v"]["code"]
        eq((M.people(st.rooms[a]), (await me(3))["code"]), ([1, 2], b))
        eq((await x.call(3, "join", {"code": a}))["v"]["me"], None)
        eq((b in st.rooms, st.where[3]), (False, a), "nobody was left in it")
        eq(((await x.call(3, "new", {"opts": {"size": 5}}))["err"], (await me(3))["code"]), ("bad", a), "a failed attempt costs nothing")
        for u in (4, 5):
            await x.call(u, "join", {"code": a})
            await x.act(u, a, "seat", t=u - 2)
        c = await x.room(11, 12)
        eq(((await x.act(1, c, "say", text="x"))["err"], (await x.call(1, "join", {"code": c}))["v"]["me"], st.rooms[a]["host"]), ("not_in_room", None, 2))
        await x.call(1, "join", {"code": a})
        await x.act(1, a, "seat", t=0)
        eq((await x.act(2, a, "start"))["v"]["phase"], "deal")
        st.rooms[a]["g"]["role"][:4] = "capone doctor detective citizen".split()
        eq(await listed(), {a: dict(lobby, host=2, name="P2 b", n=4, started=True, phase="deal")}, "running games are in the list")
        for name, body in (("new", {}), ("join", {"code": c})):
            eq(await x.call(4, name, body), {"ok": False, "err": "in_room", "code": a}, "alive in a running game")
        eq((M.seat_of(st.rooms[a], 4), 4 in M.people(st.rooms[c])), (2, False))
        eq((await x.call(6, "join", {"code": a}))["v"]["watch"][-1]["uid"], 6, "in a running game too")
        eq(((await x.call(6, "join", {"code": c}))["ok"], M.people(st.rooms[a])), (True, [1, 2, 4, 5, 3]), "a spectator goes when they like")
        await x.act(5, a, "leave")
        eq((await me(5), (await x.call(5, "join", {"code": a}))["v"]["mine"]["alive"], (await x.call(5, "new", {}))["ok"]), (None, False, True), "so do the dead")
        eq((await listed())[a]["n"], 3)
        eq((await x.act(3, a, "say", text="hm"))["ok"], True)
        eq([len((await x.call(u, "state", code=a))["v"]["say"]) for u in (3, 1)], [1, 0], "the audience is not heard at the table")
        await x.act(1, a, "leave")
        eq((st.rooms[a]["phase"], await listed(), (await me(4))["phase"], (await x.call(4, "new", {}))["ok"]), ("over", {}, "over", True))
        # nobody looks into the lobby any more: from outside one sees who is really there. The first one who comes in is alone, and host
        a = await x.room(1, 2, 7, chat=-100, watch=(8,))
        clock.now += 46
        eq((await listed())[a], dict(lobby, n=3, w=0, size=12))
        clock.now += 75
        eq((await listed())[a], dict(lobby, n=0, w=0, size=12))
        eq((await me(7))["code"], a)
        v = (await x.call(9, "join", {"code": a}))["v"]
        eq((v["host"], [y for y in v["seats"] if y], [y["uid"] for y in v["watch"]], await me(7)), (9, [], [9], None))
        eq((await x.call(7, "state", code=a))["err"], "not_in_room")
        # forty spectators; whoever does not get in stays where they are
        for u in range(100, 139):                                    # they are no members of the group: not through the route
            eq(M.join(st.rooms[a], u, "x", clock.now), None)
        eq(((await x.call(7, "join", {"code": c}))["ok"], (await x.call(7, "join", {"code": a}))["err"], (await me(7))["code"]), (True, "full", c))
        eq(((await x.act(9, a, "seat", t=0))["ok"], (await x.call(7, "join", {"code": a}))["ok"], c in st.rooms), (True, True, False), "7 was alone there")
        # taps come twice, and several requests of one person are on the way at the same time
        a = await x.room(13, 14, chat=-100)
        got = await asyncio.gather(*[x.call(15, "join", {"code": a}) for _ in range(4)])
        eq(([[y["uid"] for y in d["v"]["watch"]] for d in got], st.where[15]), ([[15]] * 4, a))
        v = got[-1]["v"]["ver"]
        poll = asyncio.create_task(x.call(15, "state", code=a, v=v))
        await until(lambda: any(p.uid == 15 and p.fut for p in st.polls.get(a, ())))
        got = [d["v"]["code"] for d in await asyncio.gather(*[x.call(15, "new", {}) for _ in range(3)])]
        eq((await asyncio.wait_for(poll, 5))["err"], "not_in_room", "the poll in the room that was left ends at once")
        eq(([c in st.rooms for c in got].count(True), st.rooms[st.where[15]]["host"], 15 in M.people(st.rooms[a])), (1, 15, False))
        # the longest wait: 2 to 20 seconds as the page likes
        eq((M.POLL_MIN, M.POLL), (2, 20))
        M.POLL = 3
        c = await x.room(21, 22, 23, 24, 25)
        v, t0 = {u: (await x.call(u, "state", code=c))["v"]["ver"] for u in range(21, 26)}, time.monotonic()

        async def wait(uid, **w):
            d = await x.call(uid, "state", code=c, v=v[uid], **w)
            eq(d["v"], None)
            return round(time.monotonic() - t0, 1)
        got = await asyncio.gather(wait(21), wait(22, w=2), wait(23, w=1), wait(24, w=99), wait(25, w="x"))
        yes(all(y <= z < y + .5 for y, z in zip((3, 2, 2, 3, 2), got)), got)


async def h_signals(tmp):
    async with Site(tmp) as x:
        code = await x.room(1, 2)
        await x.call(1, "sig", {"code": code, "to": 2, "type": "offer", "data": 1})
        eq(2 in x.st.box, False, "nobody has a microphone on: no offers")
        await x.act(1, code, "mic", on=True)
        v = (await x.call(2, "state", code=code))["v"]["ver"]

        async def sig(uid, to, kind="ice", data=None, **k):
            return await x.call(uid, "sig", dict(code=code, to=to, type=kind, data=data, **k))
        wait = asyncio.create_task(x.call(2, "state", code=code, v=v, s=0))
        await asyncio.sleep(.1)
        eq(wait.done(), False)
        sdp = {"type": "offer", "sdp": "v=0\r\n" + "a" * 5000}
        eq(await sig(1, 2, "offer", sdp), {"ok": True})
        d = await wait
        eq((d["v"], len(d["sig"]), d["sig"][0]["from"], d["sig"][0]["type"], d["sig"][0]["data"], d["s"]), (None, 1, 1, "offer", sdp, d["sig"][0]["id"]))
        again = await x.call(2, "state", code=code, v=v, s=0)
        eq(again["sig"], d["sig"], "an answer that got lost comes again")
        for i in range(3):
            await sig(1, 2, "ice", [{"candidate": "c%d" % i, "sdpMLineIndex": 0}])
        d2 = await x.call(2, "state", code=code, v=v, s=d["s"])
        eq([y["data"][0]["candidate"] for y in d2["sig"]], ["c0", "c1", "c2"])
        for bad in (dict(to=2, kind="x"), dict(to="2"), dict(to=1), dict(to=2, data=[[[[[1]]]]]), dict(to=2, data=[[]] * 60), dict(to=2, data={str(i): i for i in range(60)})):
            eq((await sig(1, **bad))["err"], "bad", bad)
        eq((await sig(1, 3))["err"], "not_in_room", "only people of the same room")
        for raw in ('"\\ud800"', "NaN", "1e999", '{"a":-Infinity}', '{"\\udc00":1}'):       # would break the poll of the other one
            eq((await x.call(1, "sig", '{"code":"%s","to":2,"type":"ice","data":%s}' % (code, raw)))["err"], "bad", raw)
        eq((await sig(1, 2, "ice", "y" * 65000))["ok"], True)
        eq((await sig(1, 2, "ice", "y" * 66000))["err"], "too_big", "64 kB")
        eq((await x.call(1, "sig", b"z" * 300000))["err"], "too_big")
        for i in range(230):
            await sig(1, 2, "ice", i)
        d3 = await x.call(2, "state", code=code, v=v, s=d2["s"])
        eq((len(d3["sig"]), d3["sig"][-1]["data"], d3["sig"][0]["data"]), (200, 229, 30), "at most 200, the newest stay")
        eq((await x.call(2, "state", code=code, v=0, s=d3["s"]))["sig"], [])
        for i in range(20):
            await sig(1, 2, "ice", "y" * 65000)
        yes(sum(q[1] for q in x.st.box[2]["q"]) <= M.SIG_BYTES, "not more than 1 MB waits for one person")
        yes("ice" in await x.call(2, "state", code=code) and "ice" not in d3)
        # by night only the mafia among themselves; who tries it from outside learns nothing, not even that it did not work
        code = await x.room(11, 12, 13, 14, watch=(15,))
        await x.act(11, code, "start")
        r = x.st.rooms[code]
        r["g"]["role"][:4] = "capone magician doctor citizen".split()
        r["phase"], r["until"] = "night", r["until"] + 60
        for a, b, kind, comes in ((13, 11, "offer", 0), (11, 13, "offer", 0), (13, 14, "offer", 0), (11, 12, "offer", 1), (12, 11, "ice", 1), (13, 11, "bye", 1),
                                  (15, 11, "offer", 0), (11, 15, "offer", 0), (15, 12, "ice", 0)):
            before = len(x.st.box.get(b, {"q": ()})["q"])
            eq(await x.call(a, "sig", {"code": code, "to": b, "type": kind, "data": 1}), {"ok": True})
            eq(len(x.st.box.get(b, {"q": ()})["q"]) - before, comes, (a, b, kind))
        r["phase"] = "chaos"
        await x.call(13, "sig", {"code": code, "to": 11, "type": "offer", "data": 1})
        eq(len(x.st.box[11]["q"]), 3)
        # by day with the audience too, as far as it takes part in the voice
        eq([await x.call(a, "sig", {"code": code, "to": b, "type": "offer", "data": 1}) for a, b in ((15, 11), (11, 15))], [{"ok": True}] * 2)
        eq((len(x.st.box[11]["q"]), len(x.st.box[15]["q"])), (4, 1))
        for u in range(30, 50):
            M.join(r, u, "x", x.st.clock())
        eq(([await x.call(11, "sig", {"code": code, "to": u, "type": "offer", "data": 1}) for u in (46, 47)], 46 in x.st.box, 47 in x.st.box), ([{"ok": True}] * 2, True, False))


async def until(f, secs=20):
    end = time.monotonic() + secs
    while not f():
        assert time.monotonic() < end, "waited too long"
        await asyncio.sleep(.002)


class Player:
    """a page: one long poll after the other; plays only by what `can` in its last view offers"""

    def __init__(self, x, uid, code, seed):
        self.x, self.uid, self.code, self.rng = x, uid, code, random.Random(seed)
        self.v, self.s, self.did, self.sigs, self.polls, self.gone = None, 0, None, [], 0, False
        self.task = None

    def go(self):
        self.gone, self.task = False, asyncio.create_task(self.loop())
        return self

    async def drop(self):
        """the phone is off: the connection breaks"""
        self.gone = True
        self.task.cancel()
        await asyncio.gather(self.task, return_exceptions=True)

    def take(self, v):
        if v and (not self.v or v["ver"] > self.v["ver"] or v["ver"] < self.v["ver"] - 500):
            self.v = v

    async def loop(self):
        while not self.v or self.v["phase"] != "over":
            d = await self.x.call(self.uid, "state", code=self.code, v=self.v["ver"] if self.v else 0, s=self.s)
            self.polls += 1
            eq(d["ok"], True, d)
            self.sigs += d["sig"]
            self.s = d["s"]
            self.take(d["v"])
            await self.play()

    def key(self):
        v = self.v
        t = v.get("turn") or {}
        return v["phase"], v["day"], t.get("seat"), t.get("kind"), (v.get("vote") or {}).get("cand"), (v.get("bomb") or {}).get("step")

    async def play(self):
        if self.did == self.key() or self.v["phase"] in ("lobby", "over"):
            return
        self.did = self.key()
        for c in self.v["mine"]["can"]:
            if self.rng.random() < {"leave": 0, "say": .3, "done": .8, "hand": .3, "sign": .3, "shoot": 1, "vote": .7}.get(c["do"], .95):
                d = await self.x.call(self.uid, "act", {"code": self.code, "a": pick(c, self.rng)})
                yes(d["ok"] or d["err"] in ("no", "phase", "target", "rate", "dead"), d)     # somebody else was faster
                self.take(d["v"])
                if not d["ok"] or c["do"] == "done":
                    return

    def idle(self, st):
        """has the newest view and waits in an open poll"""
        r = st.rooms[self.code]
        return self.gone or self.task.done() or any(p.uid == self.uid and p.fut and not p.fut.done() and p.v == M.version(r, self.uid)
                                                    for p in st.polls.get(self.code, ()))


async def drive(x, clock, players, r, hook=lambda: None):
    """the clock only moves on while all pages wait: independent of how fast the machine is"""
    while True:
        await until(lambda: all(p.idle(x.st) for p in players) or r["phase"] == "over")
        if r["phase"] == "over":
            break
        res = hook()
        if res:
            await res
            continue
        old = r["until"]
        here = clock.now = min(old, clock.now + 8)
        await until(lambda: r["until"] != old or r["phase"] == "over" or here < old and all(
            p["seen"] >= here for p in M.everybody(r) if any(y.uid == p["uid"] and not y.gone for y in players)))
    for p in players:
        if not p.gone:
            await asyncio.wait_for(p.task, 20)


async def h_game(tmp):
    """five people play whole games over the routes; one drops out and comes back, one leaves. One watches from the beginning, one from the middle"""
    M.TICK, M.GAP, M.GATHER, M.STALL = .003, .002, .001, 1e9         # the clock of the test makes leaps
    clock, polls, wins, stages, wrote = Clock(), 0, collections.Counter(), [], 0
    async with Site(tmp, clock) as x:
        for seed in range(10):
            uids, late = [seed * 10 + i for i in range(1, 7)], seed * 10 + 7
            code = await x.room(*uids[:5], opts={"talk": 30}, watch=uids[5:])
            r, st = x.st.rooms[code], x.st
            eq((st.task, (await x.act(uids[1], code, "start"))["err"]), (None, "host"), "no ticker for a lobby")
            players = [Player(x, u, code, seed * 100 + u).go() for u in uids]
            eq((await x.act(uids[0], code, "start"))["ok"], True)
            yes(st.task is not None)
            stage = {"n": 0, "at": clock.now + 8 * (seed % 5)}       # another moment in every game

            def hook():
                g = r["g"]
                if stage["n"] == 0 and clock.now >= stage["at"]:
                    stage.update(n=1, at=clock.now)

                    async def off():
                        await players[2].drop()                      # the connection breaks
                        eq((await x.call(late, "join", {"code": code}))["v"]["me"], None)
                        players.append(Player(x, late, code, late).go())
                    return off()
                if stage["n"] == 1 and clock.now - stage["at"] >= 60:
                    stage["n"] = 2
                    eq((players[0].v["seats"][2]["on"], 2 in g["left"]), (False, False))

                    async def back():
                        players[2].go()
                        await until(lambda: r["seats"][2]["on"])
                    return back()
                if stage["n"] == 2 and clock.now - stage["at"] >= 80 and 4 in g["live"]:
                    stage["n"] = 3

                    async def bye():
                        await players[4].drop()
                        eq(await x.act(uids[4], code, "leave"), {"ok": True, "v": None})
                        eq((await x.call(uids[4], "state", code=code))["err"], "not_in_room")
                        eq((4 in g["live"], 4 in g["left"]), (False, True))
                    return bye()
            await drive(x, clock, players, r, hook)
            views = [p.v for p in players if not p.gone]
            yes(len({json.dumps(v["over"]) for v in views}) == 1 and views[0]["over"]["win"] == r["g"]["win"])
            eq([v["me"] for v in views[-2:]], [None, None])
            wrote += sum(m["uid"] in (uids[5], late) for m in r["say"]["dead"])
            wins[r["g"]["win"]] += 1
            polls += sum(p.polls for p in players)
            stages.append(stage["n"])
            # the host brings the same people back
            boss = next(u for u in uids if u == r["host"])
            v = (await x.act(boss, code, "again"))["v"]
            eq((v["phase"], [y["uid"] for y in v["watch"]]), ("lobby", [uids[5], late]))
            for u in M.people(r):
                await x.act(u, code, "leave")
            eq((code in st.rooms, [u for u in (*uids, late) if u in st.where]), (False, []))
            eq([code in d for d in (st.folk, st.told, st.pubs, st.polls)], [False] * 4, "nothing is left of it")
            await until(lambda: st.task is None)
    yes(stages.count(3) >= 2 and min(stages) >= 1 and wrote, (stages, wrote))
    return "%d games with 5 people and 2 spectators, %d long polls, wins %s" % (len(stages), polls, dict(wins))


async def h_poll(tmp):
    """waiting, presence, the lobby without a ticker, dead rooms"""
    M.TICK, M.GAP, M.GATHER, M.STALL = .003, .002, .001, 1e9         # the clock of the test makes leaps
    clock = Clock()
    async with Site(tmp, clock) as x:
        code = await x.room(1, 2, 3, 4, watch=(5, 6))
        r, st = x.st.rooms[code], x.st
        M.POLL = .15
        v = (await x.call(1, "state", code=code))["v"]["ver"]
        t0 = time.monotonic()
        eq(await x.call(1, "state", code=code, v=v, s=7), {"ok": True, "v": None, "sig": [], "s": 7})
        yes(time.monotonic() - t0 >= .15)
        # texts: with `t` only the newer ones, in the answer to a question and to an action
        for u, w in ((1, "one"), (2, "two"), (5, "three")):
            clock.now += .5
            d = await x.act(u, code, "say", text=w)
        at = [m["at"] for m in d["v"]["say"]]
        for q, want in ((None, ["one", "two", "three"]), (at[0], ["two", "three"]), (at[2], []), ("x", ["one", "two", "three"]), ("nan", ["one", "two", "three"]), (-1, ["one", "two", "three"]), ("1e999", ["one", "two", "three"])):
            eq([m["x"] for m in (await x.call(1, "state", code=code, **({} if q is None else {"t": q})))["v"]["say"]], want, q)
            eq([m["x"] for m in (await x.call(1, "act", {"code": code, "a": {"do": "mic", "on": False}, "t": q}))["v"]["say"]], want, q)
        for q in ([], {}, True, 10 ** 400, "9" * 5000):
            eq((await x.call(1, "act", {"code": code, "a": {"do": "mic", "on": False}, "t": q}))["ok"], True)
        v = (await x.call(1, "state", code=code))["v"]["ver"]
        clock.now += 13                                              # the others did not poll: the lobby sees it with its next poll
        d = await x.call(1, "state", code=code, v=v)
        eq([y["on"] for y in d["v"]["seats"][:4] + d["v"]["watch"]], [True] + [False] * 5)
        M.POLL = 20
        d = await x.call(1, "state", code=code, v="abc", s="-1")
        yes(d["v"] and d["ice"])
        # an open poll is woken by somebody else's action, and counts as presence for as long as it is open
        for u in (2, 3, 4, 5, 6):
            await x.call(u, "state", code=code)
        await x.act(1, code, "start")
        ver = {u: (await x.call(u, "state", code=code))["v"]["ver"] for u in (1, 2, 3, 4)}
        t = {u: asyncio.create_task(x.call(u, "state", code=code, v=ver[u])) for u in (1, 2, 3)}
        await until(lambda: len(st.polls[code]) == 3)
        clock.now = r["until"]
        got = await asyncio.wait_for(asyncio.gather(*t.values()), 10)
        eq({d["v"]["phase"] for d in got}, {"night"})
        # secret choices: only the poll of the one who chose is answered. What the audience writes wakes only those who may read it
        clock.now = r["until"]
        await until(lambda: r["phase"] == "morning")
        r["g"]["role"][:4] = "capone doctor detective citizen".split()
        r["phase"], r["until"] = "night", clock.now + 35
        r["g"].update(night=1, day=1, met=[0])
        M._bump(r)
        for u in range(1, 7):
            await x.call(u, "state", code=code)
        ver = {u: M.version(r, u) for u in range(1, 7)}
        t = {u: asyncio.create_task(x.call(u, "state", code=code, v=ver[u])) for u in range(1, 7)}
        await until(lambda: len(st.polls[code]) == 6 and all(p.fut for p in st.polls[code]))
        await x.act(2, code, "night", k="save", t=[4 - 1])
        d = await asyncio.wait_for(t[2], 10)
        eq(d["v"]["mine"]["can"][-1]["cur"], [3])
        await asyncio.sleep(.1)
        eq([t[u].done() for u in (1, 3, 4, 5, 6)], [False] * 5)
        await x.act(5, code, "say", text="ssst")
        d = await asyncio.wait_for(asyncio.gather(t[5], t[6]), 10)
        eq([y["v"]["say"][-1]["x"] for y in d], ["ssst"] * 2)
        await asyncio.sleep(.1)
        eq([t[u].done() for u in (1, 3, 4)], [False] * 3)
        # a broken connection is not presence any more
        t[4].cancel()
        await asyncio.gather(t[4], return_exceptions=True)
        await until(lambda: sum(p.alive() for p in st.polls[code]) == 2)
        clock.now += 13
        d = await asyncio.wait_for(t[1], 10)
        eq([y["on"] for y in d["v"]["seats"][:4]], [True, False, True, False])
        # more than four polls of one person: all older ones are sent home, without news and without a new wait
        ver = M.version(r, 3)
        many = [asyncio.create_task(x.call(3, "state", code=code, v=ver)) for _ in range(30)]
        await until(lambda: t[3].done() and sum(y.done() for y in many) == 30 - M.POLLS)
        await asyncio.sleep(.1)
        eq((sum(p.uid == 3 for p in st.polls[code]), sum(y.done() for y in many)), (M.POLLS, 30 - M.POLLS))
        eq({json.dumps(y.result()) for y in many if y.done()}, {'{"ok": true, "v": null, "sig": [], "s": 0}'})
        await x.act(1, code, "leave")
        await asyncio.gather(*many, t[3])
        eq((r["phase"], r["g"]["win"]), ("over", "c"))
        # over does not hold anybody: a new room can be opened at once
        eq((await x.call(2, "new", {}))["ok"], True)
        eq(M.people(r), [3, 4, 5, 6])
        # dead rooms: 10 minutes after the end, 30 minutes in a lobby
        clock.now += 599
        await x.call(9, "rooms")
        yes(code in st.rooms)
        clock.now += 20
        await x.call(9, "rooms")
        eq((code in st.rooms, 3 in st.where, 2 in st.where), (False, False, True))
        clock.now += 1200
        await x.call(9, "rooms")
        eq((st.rooms, st.where, st.folk, st.told, st.pubs), ({},) * 5)
        # the whole bot stood still for 20 s: that is nobody's time
        a = await x.room(1, 2, 3, 4)
        await x.act(1, a, "start")
        r, M.STALL = x.st.rooms[a], 3
        clock.now += 20
        ver = r["ver"]
        await until(lambda: r["ver"] != ver)
        yes(r["phase"] == "deal" and 11 < r["until"] - clock.now <= 12.1, r["until"] - clock.now)
        M.STALL = 1e9
        await x.act(1, a, "leave")
        for u in (2, 3, 4):
            await x.act(u, a, "leave")
        # somebody keeps switching: the others get at most one answer per GAP
        a = await x.room(1, 2, 3, 4)
        M.GAP, t0, n = .1, time.monotonic(), 0
        v = (await x.call(1, "state", code=a))["v"]["ver"]
        while time.monotonic() - t0 < .5:
            await x.act(2, a, "mic", on=not n % 2)
            d = await x.call(1, "state", code=a, v=v)
            v, n = d["v"]["ver"], n + 1
        yes(1 <= n <= 6, n)
        M.GAP = .002
        for u in (1, 2, 3, 4):
            await x.act(u, a, "leave")
        # whatever breaks in one room ends this room, not the ticker
        a, b = await x.room(1, 2, 3, 4), await x.room(11, 12, 13, 14)
        await x.act(1, a, "start")
        await x.act(11, b, "start")
        x.st.rooms[a]["g"]["live"] = None
        M.log.disabled = True
        clock.now += 12.5
        await until(lambda: x.st.rooms[b]["phase"] == "night")
        M.log.disabled = False
        eq((x.st.rooms[a]["phase"], x.st.rooms[a]["g"]["win"]), ("over", "draw"))


async def h_restart(tmp):
    M.TICK, M.GAP, M.GATHER, M.STALL = .003, .002, .001, 1e9         # the clock of the test makes leaps
    clock = Clock()
    path = os.path.join(tmp, "data", "wmafia.json")
    async with Site(tmp, clock) as x:
        code = await x.room(1, 2, 3, 4, 5, watch=(6,))
        r = x.st.rooms[code]
        await x.act(1, code, "start")
        g = r["g"]
        g["role"][:5] = "capone doctor detective pro citizen".split()
        while (r["phase"], g["night"]) != ("night", 1):
            old = r["until"]
            M.touch(r, set(M.people(r)), old)
            clock.now = old
            await until(lambda: r["until"] != old)
        lobby = await x.room(21, 22, watch=(23,))
        await x.act(6, code, "say", text="quiet")
        for u, a in ((1, dict(k="shot", t=4)), (2, dict(k="save", t=[4])), (3, dict(k="check", t=0)), (4, dict(k="pro", t=2))):
            eq((await x.act(u, code, "night", **a))["ok"], True)
        clock.now += 6
        M.touch(r, set(M.people(r)), clock.now)
        await until(lambda: '"check":0' in open(path).read())        # not later than 5 s after a change
        old = {u: (await x.call(u, "state", code=code))["v"] for u in range(1, 7)}
        eq(old[6]["say"][-1]["x"], "quiet")
        crash = json.load(open(path))
        eq(sorted(r["code"] for r in crash["rooms"]), sorted([code, lobby]))
        yes(not os.path.exists(path + ".tmp"))
        copy = open(path).read()
        # the file: a change of phase at most once a second, closed rooms once per sweep, and nothing is lost when the bot just ends
        n, save = [0], x.st.save
        x.st.save = lambda: (n.__setitem__(0, n[0] + 1), save())
        clock.now += 1.1
        for _ in range(6):
            await x.call(24, "new", {})
        eq(n[0], 1)
        for u in range(40, 60):
            await x.call(u, "new", {})
        clock.now, n[0] = clock.now + 1900, 0
        M.touch(r, set(M.people(r)), clock.now)
        x.st.sweep()
        yes(n[0] <= 2 and all(c["phase"] != "lobby" for c in x.st.rooms.values()), n)
        eq(sorted(c["code"] for c in json.load(open(path))["rooms"]), sorted(x.st.rooms))
        d = (await x.call(61, "new", {}))["v"]["code"]
        await x.act(61, d, "say", text="last word")
        x.st.save = save
        yes("last word" not in open(path).read())
        x.st.bye()
        yes("last word" in open(path).read())
    clock2 = Clock()
    clock2.now = clock.now + 500                                     # the server was away for more than eight minutes
    open(path, "w").write(copy)
    async with Site(tmp, clock2) as x:
        r = x.st.rooms[code]
        eq((x.st.task is not None, sorted(x.st.where), len(x.st.rooms)), (True, [1, 2, 3, 4, 5, 6, 21, 22, 23], 2))
        for u in range(1, 7):
            d = await asyncio.wait_for(x.call(u, "state", code=code, v=old[u]["ver"], s=3), 5)
            v = d["v"]
            yes(v["ver"] > old[u]["ver"])
            eq(round(v["until"] - v["now"], 1), round(old[u]["until"] - old[u]["now"], 1), "the time that was left")
            for y in (v, old[u]):
                for k in ("ver", "now", "until"):
                    y.pop(k)
            eq(v, old[u], "everybody finds their own page as it was")
        players = [Player(x, u, code, u).go() for u in range(1, 7)]
        eq({k: r["g"]["picks"][k] for k in ("shot", "save", "check", "pro")}, {"shot": 4, "save": [4], "check": 0, "pro": 2})
        await drive(x, clock2, players, r)                           # and the game goes on to its end
        yes(r["g"]["win"])
    # nothing to read, nonsense in the file, or rooms of the layout before the audience
    eq(crash["state"], 2)
    for text in ("", "{", "[]", '{"state":0,"rooms":[1]}', '{"state":%d,"at":1,"rooms":[{"code":"AAAAAA"},5]}' % M.STATE, json.dumps(dict(crash, state=1))):
        open(path, "w").write(text)
        M.log.disabled = True
        async with Site(tmp, clock2) as x:
            eq(x.st.rooms, {})
            eq((await x.call(1, "new", {}))["ok"], True)
        M.log.disabled = False


async def h_garbage(tmp):
    """whatever is sent: an answer in JSON, never a 500, and the others can still read their view"""
    rng = random.Random(4)
    M.TICK, M.GAP, M.GATHER, M.STALL = .003, .002, .001, 1e9         # the clock of the test makes leaps

    def junk(deep=2):
        x = rng.randrange(12 if deep else 9)
        return [None, True, -1, rng.randrange(20), 1e308, "x", "\u202e<b>", 2 ** 70, "\ud83d"][x] if x < 9 else (
            {rng.choice(("do", "t", "k", "code", "on", "v", "text", "real", "opts", "q")): junk(deep - 1) for _ in range(4)} if x < 11 else [junk(deep - 1) for _ in range(3)])
    M.log.disabled = True
    clock = Clock()
    async with Site(tmp, clock) as x:
        bad = []
        for lap in range(3):
            uids = [lap * 100 + i for i in range(1, 17)]
            code = await x.room(*uids[:12], watch=uids[12:])
            r = x.st.rooms[code]
            for i in range(900):
                uid = rng.choice(uids)
                a = junk() if rng.random() < .15 else dict({k: junk(1) for k in rng.sample(("t", "k", "code", "on", "v", "text", "real", "opts"), 3)},
                                                           do=rng.choice(sorted(M.ACTIONS - {"leave", "kick"})))
                if rng.random() < .6:                                # a good action with one bad part
                    good = [c for c in M.can(r, uid) if c["do"] not in ("leave", "kick") and c.get("t") != []] if M.person(r, uid) else []
                    if good:
                        a = pick(rng.choice(good), rng)
                        if rng.random() < .3:
                            a[rng.choice(list(a))] = junk(1)
                body = json.dumps({"code": code, "a": a})
                res = await x.call(uid, "act", body)
                bad += [res["err"]] if res.get("err") == "server" else []
                if rng.random() < .1:
                    res = await x.call(uid, rng.choice(("sig", "join", "new")), json.dumps(dict(code=code, to=junk(1), type="ice", data=junk(3), chat=junk(1), opts=junk(1))))
                    bad += [res["err"]] if res.get("err") == "server" else []
                    await x.call(uid, "join", {"code": code})        # `new` may have worked: that leaves this room
                if r["until"] and rng.random() < .25:
                    M.touch(r, set(M.people(r)), r["until"])
                    clock.now = r["until"]
                x.st.hits.clear()
            yes(len(M.people(r)) >= 12 and not any("." in str(u) for u in r["pv"]))
            for uid in M.people(r):
                json.dumps(M.view(r, uid, 0), ensure_ascii=False).encode()
        eq(bad, [])
    M.log.disabled = False


def http(f):
    async def main():
        keep = {k: getattr(M, k) for k in ("TICK", "POLL", "GATHER", "GAP", "STALL")}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                return await f(tmp)
        finally:
            for k, x in keep.items():
                setattr(M, k, x)
    return lambda: asyncio.run(main())


GROUPS = [("tables and cards", t_tables), ("lobby", t_lobby), ("phases and times", t_flow), ("talk, challenge, signs, absent speaker", t_talk),
          ("guns", t_guns), ("vote, defence, nap, last words", t_vote), ("bomb and shield", t_bomb), ("night choices", t_night),
          ("magician: silent blocks", t_block), ("chaos", t_chaos), ("winner, draw, decided games", t_winner), ("leaving, absence, again", t_leave),
          ("texts", t_say), ("voice links", t_links), ("audience: come in, sit down, stand up", t_audience), ("audience: the host", t_host),
          ("audience: presence, 40 spectators", t_presence), ("audience: 22 ears, 8 microphones", t_ears), ("can = contract = act", t_can), ("secrets", t_secrets), ("version numbers", t_versions),
          ("save and go on at any moment", t_json), ("random full games", t_games), ("http: sign-in, rooms, errors, limits", http(h_errors)),
          ("http: one room, room list, waiting", http(h_rooms)), ("http: signals", http(h_signals)), ("http: long poll and presence", http(h_poll)), ("http: whole games", http(h_game)),
          ("http: restart", http(h_restart)), ("http: garbage", http(h_garbage))]

if __name__ == "__main__":
    start = time.time()
    for name, f in GROUPS:
        t, n = time.time(), CHECKS
        note = f()
        print("%-42s %7d checks %6.1f s%s" % (name, CHECKS - n, time.time() - t, "  " + note if note else ""), flush=True)
    print("%d checks in %.0f s" % (CHECKS, time.time() - start))
    print("ok %d" % len(GROUPS))
