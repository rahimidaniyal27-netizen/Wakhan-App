"""python sim.py [games] [tell]: win rates for n = 4..16 with simple, sensible players on the real engine (wmafia.act / tick).

Everybody keeps a number per other person, `sus`: how much they suspect them. It moves with what people say:
- a speaker leaves an impression: evil ones look worse on average, by `tell`, but the noise of one speech is much bigger, and most of
  it is the same for all who listen: a big table does not see through people any better than a small one. The zodiac hides well;
- speakers name their top suspect, listeners follow as far as they trust the speaker. The detective hints at results the same way, only
  stronger; now and then a mafia does the same with a lie. Who hints gets into the sights of the mafia;
- people vote for those they suspect most, with noise; the mafia spare their own and push the ones who look bad anyway;
- the doctor saves whoever looks trustworthy or hinted, the pro and the holder of a gun only fire when they feel sure, the zodiac talks and
  votes like a citizen.
`tell` is the only number that was tuned: so that the fixed row of 12 lands in the middle of the aim. All rows use the same."""
import collections
import math
import os
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wmafia as M                                                   # noqa: E402

TELL, NOISE, OWN = 0.16, 0.6, 0.35   # impression of one speech: +-tell, noise that all share, noise of each listener
HIDE = 0.4                       # the zodiac gives away so much of what a mafia gives away
NAME, HINT, LIE = 0.35, 1.6, 0.10    # weight of an accusation, of a detective's hint; how often a mafia fakes such a hint
SURE = 1.25                      # the pro and a gun holder fire from this suspicion on
GUESS = 0.30                     # chance to guess the bomb code (a little better than 1 of 4: the table talks about it)


class Game:
    def __init__(self, n, rng, tell=TELL):
        self.rng, self.tell, self.now = rng, tell, 0.0
        r = self.r = M.new_room("SIMSIM", 0, "P", 0.0)
        M.set_opts(r, {"size": 16})
        for u in range(n):                                           # person u sits on seat u
            M.join(r, u, "P", 0.0)
            self.do(u, do="seat", t=u)
        self.do(0, do="start")
        g = self.g = r["g"]
        self.side = [M.side(g, s) if s < n else None for s in range(16)]
        self.sus = [[rng.gauss(0, .2) for _ in range(16)] for _ in range(16)]
        self.face = [rng.uniform(.3, 1.7) for _ in range(16)]        # some people are read easily, others are not
        self.claim, self.told, self.top = [0.0] * 16, set(), {}

    def do(self, s, **a):
        err = M.act(self.r, s, a, self.now, self.rng)
        assert err is None, (err, a, self.r["phase"])

    def run(self):
        r = self.r
        while r["phase"] != "over":
            f = getattr(self, r["phase"], None)
            if f:
                f(self.g)
            if r["phase"] != "over":
                self.now = r["until"]
                for p in r["seats"]:
                    if p:
                        p["seen"] = self.now
                M.tick(r, self.now, self.rng)
        return self.g["win"]

    # ---- helpers ----
    def mean(self, x):
        """what the table thinks of x"""
        live = [i for i in self.g["live"] if i != x]
        return sum(self.sus[i][x] for i in live) / max(1, len(live))

    def impression(self, s, k=1.0):
        mu = self.tell * self.face[s] * k * {"m": 1, "z": HIDE, "c": -1}[self.side[s]] + self.rng.gauss(0, NOISE)
        for i in self.g["live"]:
            self.sus[i][s] += self.rng.gauss(mu, OWN)

    def accuse(self, s, x, weight):
        for i in self.g["live"]:
            if i != x and i != s:
                self.sus[i][x] += weight / (1 + math.exp(max(-20, min(20, self.sus[i][s]))))

    def foes(self, s):
        return [x for x in self.g["live"] if x != s and (self.side[s] != "m" or self.side[x] != "m")]

    def best(self, lst, score, noise=.5):
        return max(lst, key=lambda x: score(x) + self.rng.gauss(0, noise))

    # ---- day ----
    def talk(self, g):
        if g["shot"]:
            return
        s, rng = g["turn"]["seat"], self.rng
        self.impression(s)
        foes = self.foes(s)
        found = [c["t"] for c in g["checks"] if c["r"] == "mafia" and c["t"] in g["live"]] if g["role"][s] == "detective" else []
        if found:
            self.accuse(s, found[-1], HINT)
            self.claim[s] += 1
        elif self.side[s] == "m":
            x = self.best(foes, self.mean, .3)
            fake = rng.random() < LIE
            self.accuse(s, x, HINT if fake else NAME)
        else:
            x = self.best(foes, lambda x: self.sus[s][x], .3)
            self.accuse(s, x, NAME)
        if g["role"][s] == "detective":                              # who came out clean gets a good word
            for c in g["checks"]:
                if c["r"] == "clean" and c["t"] not in self.told:
                    self.told.add(c["t"])
                    self.accuse(s, c["t"], -.6)
                    self.claim[s] += .3
        if any(x["s"] == s and not x["ghost"] for x in g["guns"]):
            x = self.best(foes, self.mean if self.side[s] == "m" else lambda x: self.sus[s][x], .2)
            if rng.random() < .4 if self.side[s] == "m" else self.sus[s][x] > SURE:
                self.do(s, do="shoot", t=x)
                if g["shot"]["real"]:
                    for i in g["live"]:
                        self.sus[i][s] += .8 if self.side[x] == "c" else -1.5

    def defence(self, g):
        self.impression(g["turn"]["seat"], 1.5)

    def bomb(self, g):
        b, guard = g["bomb"], M.living(g, "guard")
        if b["step"] == "guard" and guard not in (None, b["t"]) and self.sus[guard][b["t"]] < .3 and self.rng.random() < .6:
            self.do(guard, do="shield")
        if b["step"] == "code":
            right = self.rng.random() < GUESS
            self.do(b["who"], do="code", code=b["code"] if right else b["code"] % 4 + 1)

    def vote(self, g):
        live, c = g["live"], g["vote"]["cand"]
        if not g["vote"]["done"]:                                    # everybody has a list of the worst before the vote begins
            k = 1 + (len(live) >= 7) + (len(live) >= 11)
            self.top = {}
            for s in live:
                see = self.mean if self.side[s] == "m" else self.sus[s].__getitem__
                self.top[s] = sorted(self.foes(s), key=lambda x: -see(x) - self.rng.gauss(0, .4))[:k]
        for s in live:
            if s == c:
                continue
            if self.side[s] == "m" and self.side[c] == "m":
                up = self.rng.random() < (.3 if self.mean(c) > .8 else .08)
            else:
                up = c in self.top[s] and (self.side[s] == "m" or self.sus[s][c] > .1)
            if up:
                self.do(s, do="vote", t=c)

    def vote2(self, g):
        rng = self.rng
        for s in list(g["live"]):
            lst = [x for x in g["def"] if x != s]
            if not lst:
                continue
            if self.side[s] == "m":
                others = [x for x in lst if self.side[x] != "m"]
                x = self.best(others, self.mean, .2) if others else lst[0]
                go = bool(others) or rng.random() < .15
            else:
                x = self.best(lst, lambda x: self.sus[s][x], .4)
                go = g["nap"] or self.sus[s][x] + rng.gauss(0, .3) > .15
            if go:
                self.do(s, do="vote2", t=x)

    def chaos(self, g):
        town = [s for s in g["live"] if self.side[s] == "c"]
        for s in town:
            if self.r["phase"] == "chaos":
                self.do(s, do="shake", t=self.best([x for x in g["live"] if x != s], lambda x: -self.sus[s][x], .3))
        for s in g["live"]:                                          # the evil take every hand they get, but not each other's
            for t in town:
                if self.r["phase"] == "chaos" and s not in town and g["hold"].get(str(t)) == s:
                    self.do(s, do="shake", t=t)

    # ---- night ----
    def night(self, g):
        if not g["night"]:
            return
        rng, live = self.rng, g["live"]

        def worth(x):
            """how much the mafia want this one gone: whoever hinted, whoever the table trusts"""
            return self.claim[x] - .5 * self.mean(x)
        aim = None
        for s in sorted(live, key=lambda s: g["role"][s] != "capone" and s != M.decider(g)):
            for c in M.can(self.r, s):
                if c["do"] != "night":
                    continue
                k, lst, sus, a = c["k"], c["t"], self.sus[s], None
                if k == "shot":
                    a = aim = self.best(lst, worth, .6)
                elif k == "block":
                    a = self.best([x for x in lst if x != aim] or lst, worth, .8)
                elif k == "bomb" and rng.random() < .45:
                    self.do(s, do="night", k=k, t=self.best(lst, worth, .6), code=rng.randint(1, 4))
                elif k == "zod":
                    a = self.best(lst, lambda x: .5 * self.claim[x] + .3 * self.mean(x), 1.0)
                elif k == "save":
                    lst = sorted(lst, key=lambda x: -(1.0 if x == s and g["night"] > 1 else self.claim[x] - .8 * sus[x]) - rng.gauss(0, .5))
                    a = lst[:c["n"]]
                elif k == "check":
                    new = [x for x in lst if x not in [y["t"] for y in g["checks"] if y["r"] != "blocked"] + g["ties"][s]]
                    a = self.best(new, sus.__getitem__, .4) if new else None
                elif k == "pro":
                    a = max(lst, key=sus.__getitem__)
                    a = a if sus[a] > SURE else None
                elif k == "guns":
                    lst = sorted(lst, key=lambda x: sus[x] + rng.gauss(0, .4))[:2]
                    self.do(s, do="night", k=k, t=lst, real=[c["stock"] > 0 and rng.random() < .7, False])
                elif k == "ocean":
                    a = min(lst, key=sus.__getitem__)
                    a = a if sus[a] < -.6 else None
                if a is not None:
                    self.do(s, do="night", k=k, t=a)

    def morning(self, g):
        for s in g["live"]:                                          # friends of the ocean trust each other
            for x in g["ties"][s]:
                self.sus[s][x] = -6.0


def rates(n, games, seed=1, tell=TELL, deck=None):
    keep = M.ROLES[n]
    if deck:
        M.ROLES[n] = M._deck(*deck)
        assert len(M.ROLES[n]) == n
    try:
        rng, wins, days = random.Random(seed * 1000 + n), collections.Counter(), 0
        for _ in range(games):
            x = Game(n, rng, tell)
            wins[x.run()] += 1
            days += x.g["day"]
        return {w: 100 * wins[w] / games for w in ("c", "m", "z", "draw")}, days / games
    finally:
        M.ROLES[n] = keep


def line(n, x, days, note=""):
    off = [w for w, lo, hi in (("c", 40, 55), ("m", 35, 50), ("z", 8, 18)) if not lo <= x[w] <= hi and (w != "z" or n >= 10)]
    zod = "%.1f" % x["z"] if n >= 10 else "-"
    print("%4s  %6.1f %6.1f %6s %6.1f %7.1f  " % (n, x["c"], x["m"], zod, x["draw"], days), note, "outside: " + " ".join(off) if off else "", flush=True)


if __name__ == "__main__":
    games, tell = int(sys.argv[1]) if len(sys.argv) > 1 else 3000, float(sys.argv[2]) if len(sys.argv) > 2 else TELL
    t = time.time()
    print("%d games per row, tell %.2f. Aim: citizens 40-55, mafia 35-50, zodiac 8-18 %%" % (games, tell))
    print("   n  citiz.  mafia zodiac   draw    days")
    for n in range(4, 17):
        line(n, *rates(n, games, tell=tell))
    print("%.0f s" % (time.time() - t))
