"""wmafia - server side of the Mafia party game («زودیاک» scenario) for the guard mini app.

Part 1, the engine: functions on one plain JSON-able dict per room. The caller passes the clock (`now`, seconds) and the dice
(`rng`, a random.Random); nothing in this part does I/O. Part 2, the rooms on the server: sign-in, long poll, presence, signalling,
saving, and the routes /wk/api/s/mf/... (web.py calls wmafia.install(app, globals())).
The contract is SPEC.md, the rules it leaves open are in NOTES.md. People get codes and numbers from here, never sentences."""
import asyncio
import atexit
import json
import logging
import math
import os
import random
import re
import time
from collections import deque

from aiohttp import web

log = logging.getLogger("wakhan.mafia")

# ================ 1. engine: tables ================
SEATS, MIN_PEOPLE, MICS = 16, 4, 8
SIZES, SIZE = (6, 8, 10, 12, 14, 16), 12                             # how many of the seats a table has: to choose from, at first
CROWD, EARS = 40, 22                 # spectators per room; people in the voice: a phone cannot send to very many


def _deck(cards, citizens):
    return cards.split() + ["citizen"] * citizens


ROLES = {
    4: _deck("capone doctor detective", 1),
    5: _deck("capone doctor detective", 2),
    6: _deck("capone doctor detective pro", 2),
    7: _deck("capone magician doctor detective pro", 2),
    8: _deck("capone magician doctor detective pro", 3),
    9: _deck("capone magician doctor detective pro gunner", 3),
    10: _deck("capone magician zodiac doctor detective pro gunner guard", 2),
    11: _deck("capone magician bomber zodiac doctor detective pro gunner guard ocean", 1),
    12: _deck("capone magician bomber zodiac doctor detective pro gunner guard ocean", 2),        # fixed by the contract
    13: _deck("capone magician bomber zodiac doctor detective pro gunner guard ocean", 3),
    14: _deck("capone magician bomber zodiac doctor detective pro gunner guard ocean", 4),
    15: _deck("capone magician bomber mafia zodiac doctor detective pro gunner guard ocean", 4),
    16: _deck("capone magician bomber mafia zodiac doctor detective pro gunner guard ocean", 5),
}
MAFIA = ("capone", "magician", "bomber", "mafia")                    # also the order in which they inherit the mafia shot
SIDE = dict({x: "m" for x in MAFIA}, zodiac="z")                     # everybody else: "c"
NIGHT = {"block": "magician", "bomb": "bomber", "zod": "zodiac", "save": "doctor", "check": "detective", "pro": "pro",
         "guns": "gunner", "ocean": "ocean"}                         # night choice -> whose it is ("shot": see decider)
# seconds
T = {"deal": 12, "intro": 20, "night0": 20, "night0_intro": 25, "night": 35, "morning": 8, "shot": 6, "guard": 10, "code": 15,
     "boom": 6, "vote": 4, "vote_few": 5, "vote2": 8, "nap": 12, "out": 8, "out_none": 5, "last": 15, "chaos": 90, "skip": 5}
CHAL = {30: 20, 45: 30, 60: 30}                                      # option `talk` -> length of a challenge
AWAY, LOST = 12, 90              # no sign of life for so long: offline / out of the running game
WATCH_AWAY, SEAT_AWAY = 45, 120  # ... out of the audience / off a place in the lobby, others wait for it
HOST_AWAY, BAN = 120, 120        # when the game is over an absent host is replaced; a kicked person has to wait
CALM = 5                         # so many days and nights in a row without anybody getting out: draw (a table of sleepers must end)
SAY_MAX, SAY_N, SAY_T, SAY_KEEP = 160, 6, 10, 30
LOG_KEEP = 60

WHEN = {k: x.split() for k, x in {
    "opts": "lobby", "seat": "lobby", "stand": "lobby", "kick": "lobby", "host": "lobby", "start": "lobby", "again": "over",
    "mic": "lobby over",
    "hand": "talk", "give": "talk", "shoot": "talk", "sign": "talk defence", "done": "talk defence last", "shield": "bomb",
    "code": "bomb", "vote": "vote", "vote2": "vote2", "shake": "chaos", "night": "night"}.items()}
ACTIONS = {"leave", "say", *WHEN}
HOST_ONLY = ("opts", "kick", "host", "start", "again")

BAD = re.compile("[<>\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ufeff\ud800-\udfff]")
BLANK = " \u200b\u200c\u200d\u200e\u200f\u2060"


def clean(text, n):
    """one line of plain text, at most n characters ("" if nothing visible is left). ZWNJ and ZWJ stay: Dari and emoji need them"""
    x = BAD.sub("", " ".join(str(text).split()))[:n].strip()
    return x if x.strip(BLANK) else ""


# ================ 1. engine: who is who ================
def running(r):
    return r["phase"] not in ("lobby", "over")


def everybody(r):
    """who is in the room: the people on the seats, then the audience in the order they came"""
    return [p for p in r["seats"] if p and not p["gone"]] + r["watch"]


def people(r):
    return [p["uid"] for p in everybody(r)]


def person(r, uid):
    return next((p for p in everybody(r) if p["uid"] == uid), None)


def seat_of(r, uid):
    """None: in the audience, or not here at all"""
    return next((s for s, p in enumerate(r["seats"]) if p and p["uid"] == uid and not p["gone"]), None)


def _uids(r, seats):
    return [r["seats"][s]["uid"] for s in seats]


def side(g, s):
    return SIDE.get(g["role"][s], "c")


def living(g, role):
    """seat of the living person with this card, or None (every card with a night choice exists once)"""
    return next((s for s in g["live"] if g["role"][s] == role), None)


def decider(g):
    """who aims the mafia shot"""
    return next((s for s in (living(g, x) for x in MAFIA) if s is not None), None)


def half(g):
    return (len(g["live"]) + 1) // 2


def winner(g):
    live = g["live"]
    if not live:
        return "draw"
    mafia = sum(side(g, s) == "m" for s in live)
    if living(g, "zodiac") is not None:
        return "z" if len(live) <= 2 else None
    if not mafia:
        return "c"
    return "m" if mafia >= len(live) - mafia else None


def version(r, uid):
    """the version number of ONE person's view. Secret events only move the numbers of those who may know them, so nobody can
    count the night choices of the others by watching their own number. `pv`, the personal part, belongs to the person and not to
    the place, and the room never forgets it: who sits down, stands up, leaves or comes back never gets a lower number"""
    return r["ver"] + r["pv"].get(str(uid), 0)


def _bump(r, who=None):
    """the views of these people have changed (None: of everybody)"""
    if who is None:
        r["ver"] += 1
    else:
        for u in who:
            r["pv"][str(u)] = r["pv"].get(str(u), 0) + 1             # JSON has no number keys


def _note(r, k, /, **x):
    """public event"""
    g, lst = r["g"], r["log"]
    at = "n%d" % g["night"] if r["phase"] == "night" else "d%d" % g["day"]
    lst.append(dict(i=lst[-1]["i"] + 1 if lst else 1, at=at, k=k, **x))
    del lst[:-LOG_KEEP]


def _tell(r, k, /, **x):
    """event for the story that everybody sees when the game is over"""
    g = r["g"]
    g["story"].append(dict(at="n%d" % g["night"] if r["phase"] == "night" else "d%d" % g["day"], k=k, **x))


# ================ 1. engine: lobby ================
def new_room(code, uid, name, now, chat=0):
    r = {"code": code, "ver": 1, "pv": {}, "host": uid, "chat": chat,                             # pv: see version()
         "opts": {"size": SIZE, "talk": 45, "intro": None, "reveal": False},
         "seats": [None] * SEATS, "watch": [], "phase": "lobby", "until": None, "ts": now, "ban": [],
         "say": {"all": [], "mafia": [], "ocean": [], "dead": []}, "said": {},                    # said: when who wrote the last texts
         "log": [], "g": None}
    join(r, uid, name, now)
    return r


def join(r, uid, name, now):
    """None or why not. Everybody comes in as a spectator, in every phase. Who belongs to the room is back where they were; who left
    the running game is back on their seat and may watch, but stays out of the game"""
    p = next((p for p in r["seats"] + r["watch"] if p and p["uid"] == uid), None)
    if p:
        p["gone"], p["seen"] = False, now
    elif any(u == uid and now < t for u, t in r["ban"]):
        return "kicked"
    elif sum(now - p["seen"] <= WATCH_AWAY for p in r["watch"]) >= CROWD:              # ghosts take nobody's place, see tick()
        return "full"
    else:
        # gone: left a running game, the seat stays on the table
        r["watch"].append({"uid": uid, "name": name, "seen": now, "on": True, "mic": False, "gone": False})
    _bump(r)
    return None


def _lift(r, uid):
    """takes this person off the seat or out of the audience"""
    s = seat_of(r, uid)
    if s is None:
        p = person(r, uid)
        r["watch"].remove(p)
    else:
        p, r["seats"][s] = r["seats"][s], None
    return p


def set_opts(r, o):
    new = dict(r["opts"])
    for k, x in (o if isinstance(o, dict) else {"?": 0}).items():
        if (k == "talk" and type(x) is int and x in CHAL or k == "size" and type(x) is int and x in SIZES
                or k == "intro" and (x is None or type(x) is bool) or k == "reveal" and type(x) is bool):
            new[k] = x
        else:
            return "bad"
    if new != r["opts"]:
        r["opts"] = new
        for p in [p for p in r["seats"][new["size"]:] if p]:         # their places are gone
            r["watch"].append(_lift(r, p["uid"]))
        _hush(r)
        _bump(r)
    return None


def _intro(r, n):
    return n >= 7 if r["opts"]["intro"] is None else r["opts"]["intro"]


def _here(r, now):
    """seats of the people who would get a card now: ghosts of a lobby are not dealt in"""
    return [s for s, p in enumerate(r["seats"]) if p and not p["gone"] and now - p["seen"] <= LOST]


def _pass_host(r):
    """the next one in seat order becomes host, then the audience in their order; somebody who is online first"""
    h = next((s for s, p in enumerate(r["seats"]) if p and p["uid"] == r["host"]), 0)
    rest = [p for p in r["seats"][h:] + r["seats"][:h] + r["watch"] if p and not p["gone"] and p["uid"] != r["host"]]
    if rest:
        r["host"] = next((p for p in rest if p["on"]), rest[0])["uid"]
        _bump(r)


def _clear(r, now):
    """a new game or a new lobby: the places of those who are not here any more are free, all microphones are off"""
    here = _here(r, now)
    r["seats"] = [p if s in here else None for s, p in enumerate(r["seats"])]
    for p in everybody(r):
        p["mic"] = False
    return here


def _start(r, now, rng):
    here = _clear(r, now)
    for s in here:
        r["seats"][s]["seen"] = now
    n = len(here)
    cards = list(ROLES[n])
    rng.shuffle(cards)
    role = [None] * SEATS
    for s, c in zip(here, cards):
        role[s] = c
    r["g"] = {
        "n": n, "role": role, "live": here, "left": [], "shown": [], "known": None, "met": [],       # shown: the side is public
        "day": 0, "night": 0, "first": rng.choice(here), "calm": 0, "fell": False, "win": None, "story": [],
        "turn": None, "queue": [], "hands": [], "given": None, "signs": {}, "shot": None,
        "bomb": None, "vote": None, "def": [], "pick": {}, "nap": False, "out": None, "hold": {}, "died": [],
        "picks": {}, "held": None, "checks": [], "ties": [[] for _ in range(SEATS)],                  # held: blocked last night
        "bombs": 1, "selfs": 1, "wakes": 2, "stock": 2, "guns": []}                                   # what is left of each
    r["say"] = {ch: [] for ch in r["say"]}
    r["log"] = []
    _note(r, "start", n=n)
    _enter(r, "deal", T["deal"], now)


def _again(r, now):
    _clear(r, now)
    r.update(phase="lobby", until=None, g=None, log=[])
    _bump(r)


# ================ 1. engine: the flow of a game ================
def _enter(r, phase, secs, now):
    r["phase"], r["until"] = phase, now + secs
    r["g"].update(turn=None, queue=[], hands=[], given=None, signs={}, shot=None)
    _bump(r)


def _go(r, now, rng):
    """the time of the phase, or of the turn in it, is over"""
    g, ph = r["g"], r["phase"]
    if g["shot"]:
        _shot_over(r, now)
    elif g["turn"]:                                                  # talk, defence, last
        _next_turn(r, now)
    elif ph == "deal":
        _talk(r, now) if _intro(r, g["n"]) else _night(r, now)
    elif ph == "night":
        _dawn(r, now, rng)
    elif ph == "morning":
        _day(r, now)
    elif ph == "bomb":
        _bomb_step(r, now)
    elif ph == "vote":
        _next_cand(r, now)
    elif ph == "vote2":
        _count(r, now)
    elif ph == "out":
        _last(r, now)
    elif ph == "chaos":
        g["win"] = "z" if living(g, "zodiac") is not None else "m"
        _over(r, now)


def _order(g):
    """the living in seat order, beginning with the first speaker"""
    i = next((i for i, s in enumerate(g["live"]) if s >= g["first"]), 0)
    return g["live"][i:] + g["live"][:i]


def _talk(r, now):
    g = r["g"]
    _enter(r, "talk", 0, now)
    g["queue"] = _order(g)
    g["first"] = g["queue"][0] + 1                                   # tomorrow the next living seat begins
    _next_turn(r, now)


def _turn(r, s, kind, secs, now, by=None):
    skip = None if r["seats"][s]["on"] else now + T["skip"]          # nobody waits long for a speaker who is not there: see tick()
    r["g"].update(turn={"seat": s, "kind": kind, "until": now + secs, "skip": skip, "by": by}, hands=[], given=None, signs={})
    r["until"] = now + secs
    _bump(r)


def _next_turn(r, now):
    """the speaker is through: the challenge that was given, the next one in the queue, or the next phase"""
    g, t, ph, talk = r["g"], r["g"]["turn"], r["phase"], r["opts"]["talk"]
    if t and t["kind"] == "talk" and g["given"] is not None:
        _turn(r, g["given"], "chal", CHAL[talk], now, t["seat"])
    elif g["queue"]:
        s = g["queue"].pop(0)
        if ph == "defence":
            _turn(r, s, "def", talk, now)
        else:
            _turn(r, s, "talk", talk if g["day"] else T["intro"], now)
    elif ph == "last":
        _evening(r, now)
    elif ph == "defence":
        _vote2(r, now)
    elif g["day"]:
        _bomb(r, now)
    else:
        _night(r, now)


def _shoot(r, s, t, now):
    g = r["g"]
    gun = next(x for x in g["guns"] if x["s"] == s and not x["ghost"])
    g["guns"].remove(gun)
    real = gun["real"] and not gun["dud"]
    g["shot"] = {"from": s, "t": t, "real": real}
    g["turn"]["until"] += T["shot"]                                  # the speaker's clock stands still meanwhile
    r["until"] = now + T["shot"]
    _note(r, "fire", s=s, t=t, real=real)
    _tell(r, "fire", s=s, t=t, real=real)
    if real:
        _strike(r, [t], show=True)


def _shot_over(r, now):
    g = r["g"]
    g["shot"] = None
    if g["win"]:
        _over(r, now)
    elif g["turn"]["seat"] not in g["live"]:                         # the shooter left the game meanwhile
        _next_turn(r, now)
    else:
        r["until"] = g["turn"]["until"]
        _bump(r)


def _bomb(r, now):
    g, b = r["g"], r["g"]["bomb"]
    if not b or b["t"] not in g["live"]:
        return _vote(r, now)
    _enter(r, "bomb", T["guard"], now)
    b.update(step="guard", who=b["t"])


def _bomb_step(r, now):
    g, b = r["g"], r["g"]["bomb"]
    if b["step"] == "guard":
        b["step"], r["until"] = "code", now + T["code"]
        _bump(r)
    elif b["step"] == "code":
        _boom(r, None, now)
    elif g["win"]:
        _over(r, now)
    else:
        _vote(r, now)


def _boom(r, guess, now):
    b = r["g"]["bomb"]
    b.update(step="end", guess=guess, ok=guess == b["code"])
    r["until"] = now + T["boom"]
    _note(r, "boom", s=b["who"], ok=b["ok"])
    _tell(r, "boom", s=b["who"], ok=b["ok"], code=b["code"], guess=guess)
    if not b["ok"]:
        _strike(r, [b["who"]])
    _bump(r)


def _vote(r, now):
    g = r["g"]
    _enter(r, "vote", 0, now)
    g.update(bomb=None, vote={"cand": None, "left": list(g["live"]), "hands": [], "done": []})
    g["def"] = []
    _next_cand(r, now)


def _next_cand(r, now):
    g, v = r["g"], r["g"]["vote"]
    if v["cand"] in g["live"]:
        v["done"].append({"s": v["cand"], "n": len(v["hands"]), "hands": v["hands"]})
        if len(v["hands"]) >= half(g):
            g["def"].append(v["cand"])
    v["cand"], v["hands"] = None, []
    if v["left"]:
        v["cand"] = v["left"].pop(0)
        r["until"] = now + T["vote_few" if len(g["live"]) <= 8 else "vote"]
        _bump(r)
        return
    _note(r, "vote", done=[[x["s"], x["n"]] for x in v["done"] if x["n"]])
    if not g["def"]:
        return _out(r, None, T["out_none"], now)
    _enter(r, "defence", 0, now)
    g["queue"] = list(g["def"])
    _next_turn(r, now)


def _vote2(r, now):
    g = r["g"]
    if not g["def"]:
        return _out(r, None, T["out_none"], now)
    g["pick"], g["nap"] = {}, len(g["def"]) > 1
    _enter(r, "vote2", T["nap" if g["nap"] else "vote2"], now)


def _count(r, now):
    g = r["g"]
    n = {s: [int(v) for v, t in g["pick"].items() if t == s] for s in g["def"]}
    top = max(len(x) for x in n.values())
    best = [s for s in n if len(n[s]) == top]
    # one defender (also when the others left during the nap): half of the living must want it
    seat = best[0] if (top >= half(g) if len(n) == 1 else top and len(best) == 1) else None
    totals = [dict(s=s, n=len(x), **({} if g["nap"] else {"hands": sorted(x)})) for s, x in n.items()]
    _out(r, seat, T["out"], now, totals)


def _out(r, seat, secs, now, totals=()):
    g = r["g"]
    need = half(g)
    if seat is not None:
        _strike(r, [seat])
    g["out"] = {"seat": seat, "totals": list(totals), "need": need}
    _enter(r, "out", secs, now)
    _note(r, "out", s=seat, totals=[[x["s"], x["n"]] for x in totals])
    if seat is not None:
        _tell(r, "out", s=seat, n=next(x["n"] for x in totals if x["s"] == seat))


def _last(r, now):
    s = r["g"]["out"]["seat"]
    if s is None or r["seats"][s]["gone"]:
        return _evening(r, now)
    _enter(r, "last", 0, now)
    _turn(r, s, "last", T["last"], now)


def _evening(r, now):
    g = r["g"]
    if g["win"]:
        return _over(r, now)
    g["stock"] += sum(x["real"] for x in g["guns"])                  # guns that were not fired go back
    g["guns"], g["bomb"] = [], None
    _night(r, now)


def _night(r, now):
    g = r["g"]
    g["night"], g["picks"] = g["day"], {}
    if g["day"]:
        secs = T["night"]
    else:                                                            # the mafia open their eyes for the first time
        secs = T["night0_intro" if _intro(r, g["n"]) else "night0"]
        g["met"] = [s for s in g["live"] if side(g, s) == "m"]
    _enter(r, "night", secs, now)


def _dawn(r, now, rng):
    g = r["g"]
    died = _resolve(r) if g["night"] else []
    rng.shuffle(died)                                                # the order must not tell who did it
    if g["night"]:
        g["calm"] = 0 if g["fell"] else g["calm"] + 1
        if g["calm"] >= CALM and not g["win"]:
            g["win"] = "draw"
    g["fell"], g["day"], g["died"], g["picks"] = False, g["night"] + 1, died, {}
    _enter(r, "morning", T["morning"], now)
    if g["night"]:
        _note(r, "died", t=died)
    if g["bomb"]:
        _note(r, "bomb", t=g["bomb"]["t"])


def _day(r, now):
    g = r["g"]
    if g["win"]:
        _over(r, now)
    elif len(g["live"]) == 3:
        g["hold"] = {}
        _enter(r, "chaos", T["chaos"], now)
        _note(r, "chaos")
    else:
        _talk(r, now)


def _over(r, now):
    _note(r, "over", win=r["g"]["win"])
    _enter(r, "over", 0, now)
    r["until"] = None


def abort(r, now):
    """emergency exit of the ticker: a room that cannot go on ends as a draw instead of standing still"""
    r["g"]["win"] = "draw"
    r["phase"], r["until"], r["ts"] = "over", None, now
    _bump(r)


def _strike(r, out, show=False):
    """these living people are out: take them off every list that is still in use, then look for a winner"""
    g = r["g"]
    for s in out:
        g["live"].remove(s)
        if show or r["opts"]["reveal"]:
            g["shown"].append(s)
    for k in ("hands", "queue", "def"):
        g[k] = [s for s in g[k] if s not in out]
    if g["given"] in out:
        g["given"] = None                                            # the speaker may give the challenge to somebody else
    for box in (g["signs"], g["pick"], g["hold"]):                   # {"seat": choice}, JSON has no number keys
        for k in [k for k, t in box.items() if int(k) in out or box is not g["signs"] and t in out]:
            del box[k]
    if g["vote"]:
        for k in ("left", "hands"):
            g["vote"][k] = [s for s in g["vote"][k] if s not in out]
    p = g["picks"]
    if "save" in p:
        p["save"] = [s for s in p["save"] if s not in out]
    if "guns" in p:
        p["guns"] = [x for x in p["guns"] if x[0] not in out]
    for k, x in list(p.items()):
        aim_gone = not x if k in ("save", "guns") else (x[0] if k == "bomb" else x) in out
        owner = decider(g) if k == "shot" else living(g, NIGHT[k])   # the mafia shot stays, the next decider takes it over
        if aim_gone or owner is None:
            del p[k]
    g["fell"] = True
    g["win"] = g["win"] or winner(g)


def _quit(r, out, now):
    """these living people left the game or were away for too long; the game goes on at once"""
    g, had, ph = r["g"], r["g"]["win"], r["phase"]
    for s in out:
        g["left"].append(s)
        _note(r, "left", s=s)
        _tell(r, "left", s=s)
    _strike(r, out)
    _bump(r)
    if g["win"] and not had:                                         # decided before: morning, bomb or out are shown to their end
        _over(r, now)
    elif g["shot"]:
        pass                                                         # _shot_over looks after it
    elif g["turn"] and g["turn"]["kind"] != "last" and g["turn"]["seat"] not in g["live"]:
        _next_turn(r, now)
    elif ph == "vote" and g["vote"]["cand"] not in g["live"]:
        _next_cand(r, now)
    elif ph == "vote2" and not g["def"]:
        _out(r, None, T["out_none"], now)
    elif ph == "bomb" and g["bomb"]["step"] != "end" and g["bomb"]["who"] not in g["live"]:
        _vote(r, now)


def _walk_out(r, uid, now):
    """`leave`"""
    s, g = seat_of(r, uid), r["g"]
    if r["host"] == uid:
        _pass_host(r)
    if s is None or r["phase"] == "lobby":
        _lift(r, uid)
        return
    r["seats"][s].update(gone=True, on=False, mic=False)
    if running(r) and s in g["live"]:
        _quit(r, [s], now)
    elif running(r) and g["turn"] and g["turn"]["seat"] == s:        # in the middle of their last words
        _next_turn(r, now)


# ================ 1. engine: the night ================
def _resolve(r):
    """the choices take effect in the order of the contract; returns who died"""
    g, p = r["g"], r["g"]["picks"]
    role, die = g["role"], set()
    who = {k: living(g, x) for k, x in NIGHT.items()}
    held = g["held"] = p.get("block")

    def tell(k, s, t, res, **x):
        _tell(r, k, s=s, t=t, r=res, **x)

    def shot(k, s, t):
        """mafia or zodiac shot, the only ones that a doctor can stop"""
        res = "immune" if role[t] == "zodiac" else "saved" if t in saves else "hit"
        if res == "hit":
            die.add(t)
        tell(k, s, t, res)

    saves = p.get("save", []) if who["save"] != held else []
    if held is not None:
        tell("block", who["block"], held, "ok")
    if "bomb" in p:
        t, code = p["bomb"]
        g["bombs"], g["bomb"] = 0, {"t": t, "code": code, "step": None, "who": t, "guess": None, "ok": None}
        tell("bomb", who["bomb"], t, "ok", code=code)
    if "shot" in p and "bomb" in p:
        tell("shot", decider(g), p["shot"], "dropped")
    elif "shot" in p:
        shot("shot", decider(g), p["shot"])
    if "zod" in p:
        s, t = who["zod"], p["zod"]
        if s == held:
            tell("zod", s, t, "blocked")
        elif role[t] == "guard":
            die.add(s)
            tell("zod", s, t, "guard")
        else:
            shot("zod", s, t)
    if "pro" in p:
        s, t = who["pro"], p["pro"]
        res = "blocked" if s == held else {"m": "hit", "z": "immune", "c": "self"}[side(g, t)]
        die.update({"hit": [t], "self": [s]}.get(res, []))
        tell("pro", s, t, res)
    if "save" in p:
        s = who["save"]
        if s in p["save"]:
            g["selfs"] = 0                                           # used up even when blocked: a block must not show
        tell("save", s, p["save"], "blocked" if s == held else "ok")
    if "check" in p:
        s, t = who["check"], p["check"]
        res = "blocked" if s == held else "mafia" if side(g, t) == "m" and role[t] != "capone" else "clean"
        g["checks"].append({"n": g["night"], "t": t, "r": res})
        tell("check", s, t, res)
    if "guns" in p:
        s = who["guns"]
        for t, real in p["guns"]:
            # dud: the holder is blocked, the gun is blank · ghost: the gunner is blocked, nobody has this gun, it only keeps the
            # gunner's own list and stock looking normal until the evening
            g["guns"].append({"s": t, "real": real, "dud": t == held, "ghost": s == held})
            g["stock"] -= real
        tell("guns", s, [t for t, _ in p["guns"]], "blocked" if s == held else "ok", real=[x for _, x in p["guns"]])
    if "ocean" in p:
        s, t = who["ocean"], p["ocean"]
        g["wakes"] -= 1
        res = "blocked" if s == held else "ally" if side(g, t) == "c" else "dead"
        if res == "ally":
            ring = [s, *g["ties"][s], t]
            for x in [x for x in ring if x in g["live"]]:
                g["ties"][x] = [y for y in ring if y != x]
        elif res == "dead":
            die.add(s)
        tell("ocean", s, t, res)
    died = sorted(die)
    if died:
        _strike(r, died)
        _tell(r, "died", t=list(died))
    for x in [x for x in g["guns"] if x["s"] not in g["live"]]:
        g["guns"].remove(x)
        g["stock"] += x["real"]
    if g["bomb"] and g["bomb"]["t"] not in g["live"]:
        g["bomb"] = None
    return died


def _night_can(g, s):
    """the night entries of can() for one living person: for whom, how many, what is chosen now"""
    role, live, p, out = g["role"][s], g["live"], g["picks"], []
    rest = [x for x in live if x != s]

    def add(k, t, n=1, **x):
        if t:
            out.append(dict(dict(do="night", k=k, t=t, n=n, cur=p.get(k)), **x))

    if side(g, s) == "m":
        foes = [x for x in live if side(g, x) != "m"]
        if s == decider(g):
            add("shot", foes)
        if role == "magician":
            add("block", [x for x in foes if x != g["held"]])
        if role == "bomber" and g["bombs"]:
            t, code = p.get("bomb", (None, None))
            add("bomb", foes, codes=[1, 2, 3, 4], cur=t, code=code)
    elif role == "zodiac" and g["night"] % 2 == 0:
        add("zod", rest)
    elif role == "doctor":
        add("save", list(live) if g["selfs"] else rest, 2 if g["n"] >= 10 and g["night"] <= 3 else 1, cur=p.get("save", []))
    elif role == "detective":
        add("check", rest)
    elif role == "pro":
        add("pro", rest)
    elif role == "gunner":
        guns = p.get("guns", [])
        add("guns", rest, 2, stock=g["stock"], cur=[t for t, _ in guns], real=[x for _, x in guns])
    elif role == "ocean" and g["wakes"]:
        add("ocean", [x for x in rest if x not in g["ties"][s]], left=g["wakes"])
    return out


def _choose(r, s, c, a):
    """one night choice; null or an empty list takes it back"""
    k, t, p = c["k"], a.get("t"), r["g"]["picks"]
    t = [] if t is None else t if isinstance(t, list) else [t]
    if len(t) > c["n"] or any(type(x) is not int or x not in c["t"] for x in t) or len(set(t)) < len(t):
        return "target"
    if not t:
        p.pop(k, None)
    elif k == "bomb":
        if type(a.get("code")) is not int or a["code"] not in c["codes"]:
            return "bad"
        p[k] = [t[0], a["code"]]
    elif k == "guns":
        real = a.get("real")
        if not isinstance(real, list) or len(real) != len(t) or any(type(x) is not bool for x in real):
            return "bad"
        if sum(real) > c["stock"]:
            return "stock"
        p[k] = [[x, y] for x, y in zip(t, real)]
    else:
        p[k] = t if k == "save" else t[0]
    _bump(r, _friends(r, s, "mafia") if k in ("shot", "block", "bomb") else _uids(r, [s]))
    return None


# ================ 1. engine: what a person may do ================
def _channel(g, s):
    """the private text chat of this person. The audience (seat None) and the dead share one"""
    if s not in g["live"]:
        return "dead"
    return "mafia" if side(g, s) == "m" else "ocean" if g["ties"][s] else None


def _friends(r, s, ch):
    """uids of those who hear what seat s writes into this chat (None: everybody)"""
    g = r["g"]
    if ch == "all":
        return None
    if ch == "dead":                                                 # who is here now: whoever comes later does not see it
        return [p["uid"] for x, p in enumerate(r["seats"]) if p and not p["gone"] and x not in g["live"]] + [
            p["uid"] for p in r["watch"]]
    return _uids(r, [x for x in g["live"] if (side(g, x) == "m" if ch == "mafia" else x == s or x in g["ties"][s])])


def _may_write(r, s):
    """into which chat this person may write now, or None"""
    g, ph = r["g"], r["phase"]
    if not running(r) or g["turn"] and g["turn"]["seat"] == s:
        return "all"
    if s not in g["live"]:
        return "dead"
    if ph == "chaos":
        return "all"
    ch = _channel(g, s) if ph == "night" else None
    return ch if ch and len(_friends(r, s, ch)) > 1 else None


def can(r, uid):
    """everything this person may do right now. act() accepts exactly this, so the page needs nothing else for its buttons"""
    g, ph, s = r["g"], r["phase"], seat_of(r, uid)
    out = [{"do": "leave"}]

    def add(do, **x):
        out.append(dict(do=do, **x))

    ch = _may_write(r, s)
    if ch:
        add("say", to=ch, max=SAY_MAX)
    if not running(r):
        mics = [p["uid"] for p in everybody(r) if p["mic"]]
        if uid in mics or len(mics) < MICS and uid in ears(r):
            add("mic", cur=uid in mics)
        if ph == "lobby":
            add("seat", t=[x for x, p in enumerate(r["seats"][:r["opts"]["size"]]) if p is None], cur=s)
            if s is not None:
                add("stand")
        if r["host"] == uid and ph == "lobby":
            rest = {"t": [x for x, p in enumerate(r["seats"]) if p and x != s], "u": [x for x in people(r) if x != uid]}
            add("opts", cur=dict(r["opts"]), size=list(SIZES), talk=list(CHAL))
            add("kick", **rest)
            add("host", **rest)
            n = len(_here(r, r["ts"]))
            if n >= MIN_PEOPLE:
                add("start", n=n)
        elif r["host"] == uid:
            add("again")
        return out
    turn = g["turn"]
    if turn and turn["seat"] == s and not g["shot"]:
        add("done")
    if s not in g["live"] or g["shot"]:
        return out
    rest = [x for x in g["live"] if x != s]
    if turn and turn["seat"] == s:
        if turn["kind"] == "talk" and g["given"] is None and g["hands"]:
            add("give", t=list(g["hands"]))
        if turn["kind"] in ("talk", "chal") and any(x["s"] == s and not x["ghost"] for x in g["guns"]):
            add("shoot", t=rest)
    elif turn and turn["kind"] != "last":
        add("sign", cur=g["signs"].get(str(s), 0))
        if turn["kind"] == "talk" and g["day"] and g["given"] is None:
            add("hand", cur=s in g["hands"])
    elif ph == "bomb":
        b = g["bomb"]
        if b["step"] == "guard" and g["role"][s] == "guard" and b["t"] != s:
            add("shield")
        elif b["step"] == "code" and b["who"] == s:
            add("code", codes=[1, 2, 3, 4])
    elif ph == "vote" and g["vote"]["cand"] != s:
        add("vote", t=[g["vote"]["cand"]], cur=s in g["vote"]["hands"])
    elif ph == "vote2" and g["def"] != [s]:
        add("vote2", t=[x for x in g["def"] if x != s], cur=g["pick"].get(str(s)))
    elif ph == "chaos":
        add("shake", t=rest, cur=g["hold"].get(str(s)))
    elif ph == "night" and g["night"]:
        out += _night_can(g, s)
    return out


def _why(r, uid, do):
    """can() has no such entry: the reason"""
    if do in WHEN and r["phase"] not in WHEN[do]:
        return "phase"
    if do in HOST_ONLY and r["host"] != uid:
        return "host"
    if do in ("start", "mic"):
        return "few" if do == "start" else "full"
    return "dead" if r["g"] and seat_of(r, uid) not in r["g"]["live"] else "no"


def touch(r, uids, now):
    """sign of life of these people"""
    for p in everybody(r):
        if p["uid"] in uids:
            p["seen"] = r["ts"] = now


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
    c = next((c for c in can(r, uid) if c["do"] == do and c.get("k") == (a.get("k") if do == "night" else None)), None)
    if c is None:
        return _why(r, uid, do)
    g, t, on, u = r["g"], a.get("t"), a.get("on", True), a.get("u") if do in ("kick", "host") else None
    if u is not None:                                                # spectators have no seat to point at
        if type(u) is not int or u not in c["u"]:
            return "target"
    elif do in ("seat", "kick", "host", "give", "shoot", "vote", "vote2", "shake"):
        # vote: t is the candidate the person saw; a hand that comes too late must not hit the next one
        if t is None and do in ("vote", "vote2", "shake"):
            pass
        elif type(t) is not int or t not in c["t"]:
            return "target"
        elif do in ("kick", "host"):
            u = r["seats"][t]["uid"]
    if do in ("mic", "hand", "vote"):
        if type(on) is not bool:
            return "bad"
        if on == c["cur"]:
            return None
    if do in ("vote2", "shake") and t == c["cur"]:
        return None

    if do == "night":
        return _choose(r, s, c, a)
    if do == "opts":
        return set_opts(r, a.get("opts"))
    if do == "say":
        return _say(r, p, s, c["to"], a.get("text"), now)
    if do == "vote2" and g["nap"]:
        _put(g["pick"], s, t)
        _bump(r, [uid])                                              # secret: only their own view changes
        return None

    if do == "leave":
        _walk_out(r, uid, now)
    elif do == "seat":
        r["seats"][t] = _lift(r, uid)
        _hush(r)
    elif do == "stand":
        r["watch"].append(_lift(r, uid))
        _hush(r)
    elif do == "kick":
        r["ban"] = [x for x in r["ban"] if x[1] > now] + [[u, now + BAN]]
        _lift(r, u)
    elif do == "host":
        r["host"] = u
    elif do == "start":
        _start(r, now, rng)
    elif do == "again":
        _again(r, now)
    elif do == "mic":
        p["mic"] = on
    elif do == "hand":
        g["hands"].append(s) if on else g["hands"].remove(s)
    elif do == "give":
        g["given"], g["hands"] = t, []
    elif do == "done":
        _next_turn(r, now)
    elif do == "sign":
        v = a.get("v")
        if type(v) is not int or v not in (-1, 0, 1):
            return "bad"
        if v == c["cur"]:
            return None
        _put(g["signs"], s, v or None)
    elif do == "shoot":
        _shoot(r, s, t, now)
    elif do == "shield":
        g["known"] = g["bomb"]["who"] = s
        g["bomb"]["step"], r["until"] = "code", now + T["code"]
        _note(r, "shield", s=s)
        _tell(r, "shield", s=s)
    elif do == "code":
        if type(a.get("code")) is not int or a["code"] not in c["codes"]:
            return "bad"
        _boom(r, a["code"], now)
    elif do == "vote":
        hands = g["vote"]["hands"]
        hands.append(s) if on else hands.remove(s)
    elif do == "vote2":
        _put(g["pick"], s, t)
    elif do == "shake":
        _put(g["hold"], s, t)
        if t is not None and g["hold"].get(str(t)) == s:
            sides = side(g, s) + side(g, t)
            g["win"] = "z" if "z" in sides else "m" if "m" in sides else "c"
            _note(r, "shake", t=[s, t])
            _tell(r, "shake", t=[s, t])
            _over(r, now)
    _bump(r)
    return None


def _put(box, s, x):
    if x is None:
        box.pop(str(s), None)
    else:
        box[str(s)] = x


def _say(r, p, s, ch, text, now):
    if not isinstance(text, str):
        return "bad"
    text = clean(text, SAY_MAX)
    if not text:
        return "empty"
    said = [t for t in r["said"].get(str(p["uid"]), []) if now - t < SAY_T]
    if len(said) >= SAY_N:
        return "rate"
    r["said"][str(p["uid"])] = said + [now]                          # kept by the room: leaving and coming back does not reset it
    box, to = r["say"][ch], _friends(r, s, ch)
    # numbered per chat: one common counter would tell everybody how much the mafia write
    box.append({"i": box[-1]["i"] + 1 if box else 1, "s": s, "uid": p["uid"], "name": p["name"], "x": text, "at": round(now, 3),
                "to": to})
    del box[:-SAY_KEEP]
    _bump(r, to)
    return None


def ghosts(r, now):
    """uids of those who lose their place in the room: the audience, and in the lobby everybody, because others wait. A host who only
    watches gets as long as somebody with a place: he is just sending the link to his friends"""
    out = [p["uid"] for p in r["watch"] if now - p["seen"] > (SEAT_AWAY if p["uid"] == r["host"] else WATCH_AWAY)]
    if r["phase"] == "lobby":
        out += [p["uid"] for p in r["seats"] if p and now - p["seen"] > SEAT_AWAY]
    return out


def tick(r, now, rng):
    """what time alone does: presence, people away for too long, the end of a turn or a phase"""
    g, folk = r["g"] if running(r) else None, everybody(r)
    turned = [p for p in folk if (now - p["seen"] <= AWAY) != p["on"]]
    for p in turned:
        p["on"] = not p["on"]
    there = any(p["on"] for p in folk)
    out = ghosts(r, now) if there else []                            # nobody there: nobody waits, all find their places as they were
    for uid in out:
        _lift(r, uid)
    if turned or out:
        _hush(r)
        _bump(r)
    host = person(r, r["host"])
    if there and (not host or g is None and now - host["seen"] > HOST_AWAY):
        _pass_host(r)
    if g is None:
        return
    lost = [s for s in g["live"] if now - r["seats"][s]["seen"] > LOST]
    if lost:
        _quit(r, lost, now)
    t = g["turn"]
    if t and not g["shot"] and running(r):
        if r["seats"][t["seat"]]["on"]:
            if t["skip"]:
                t["skip"] = None
                _bump(r)
        elif t["skip"] is None:
            t["skip"] = now + T["skip"]
            _bump(r)
        elif now >= t["skip"]:
            _next_turn(r, now)
    while running(r) and now >= r["until"]:
        _go(r, now, rng)


def shift(r, by, now):
    """the server was away for `by` seconds: every clock goes on with the time that was left, and nobody was absent meanwhile"""
    g = r["g"]
    if r["until"] is not None:
        r["until"] += by
    if g and g["turn"]:
        g["turn"]["until"] += by
        if g["turn"]["skip"]:
            g["turn"]["skip"] += by
    for p in everybody(r):
        p["seen"] = now
    r["said"], r["ban"] = {}, [[u, t + by] for u, t in r["ban"]]
    r["ts"] = now
    r["ver"] += 1000                                                 # pages may know numbers that were not saved any more


# ================ 1. engine: what a person sees ================
def ears(r):
    """uids of those who take part in the voice: the players first, also dead ones, then the audience in the order they came"""
    return [p["uid"] for p in everybody(r) if p["on"]][:EARS]


def _hush(r):
    """a microphone needs a place in the voice: off for everybody who is away or got pushed out by somebody who sat down"""
    near = ears(r)
    for p in everybody(r):
        p["mic"] = p["mic"] and p["uid"] in near


def links(r, uid):
    """for this person: whose microphone may be open now (talk), with whom to connect in advance (next), and everybody who takes part
    in the voice (all): whoever speaks is connected with all of them"""
    g, ph, near, me = r["g"], r["phase"], ears(r), seat_of(r, uid)
    talk, nxt = [], []
    if uid not in near:
        return {"talk": [], "next": [], "all": [], "room": "none", "deaf": True}
    if not running(r):
        return {"talk": [p["uid"] for p in everybody(r) if p["mic"]], "next": [], "all": near, "room": "day"}
    if ph == "night":
        if me in g["live"] and side(g, me) == "m":
            talk = _friends(r, me, "mafia")
        return {"talk": talk, "next": [], "all": talk, "room": "mafia" if talk else "none"}
    if g["turn"]:
        talk = [g["turn"]["seat"]]
        nxt = [g["given"]] if g["given"] is not None else g["queue"][:1]
    elif ph == "chaos":
        talk = g["live"]
    elif ph == "morning" and len(g["live"]) == 3:
        nxt = g["live"]
    elif ph == "morning" or ph == "deal" and _intro(r, g["n"]):
        nxt = _order(g)[:1] if g["live"] else []
    elif ph == "vote":
        nxt = g["def"][:1]                                           # has enough hands already: speaks first in the defence
    elif ph == "out" and g["out"]["seat"] is not None:
        nxt = [g["out"]["seat"]]
    talk, nxt = (_uids(r, [s for s in x if not r["seats"][s]["gone"]]) for x in (talk, nxt))
    return {"talk": talk, "next": nxt, "all": near, "room": "day"}


def may_connect(r, a, b):
    """may a send signals for the voice to b now? By night only the mafia among themselves: a changed page of somebody else must not
    get itself into their talk. By day one of the two must be the one who speaks now or next: whoever answers an offer shows the
    address of the phone, so nobody gets offers from people they need not hear"""
    x = links(r, a)
    return b in x["all"] and not {a, b}.isdisjoint(x["talk"] + x["next"])


def _mine(r, uid):
    g, me = r["g"], seat_of(r, uid)
    if not g or me is None:
        return {"role": None, "side": None, "alive": me is not None, "can": can(r, uid)}
    role, alive, my = g["role"][me], me in g["live"], side(g, me)
    m = {"role": role, "side": my, "alive": alive, "can": can(r, uid)}
    if me in g["met"]:
        m["team"] = [{"s": s, "role": x} for s, x in enumerate(g["role"]) if x in MAFIA]
        if alive and r["phase"] == "night" and g["night"]:
            p = g["picks"]
            m["picks"] = {"by": decider(g), "shot": p.get("shot"), "block": p.get("block"), "bomb": p["bomb"][0] if "bomb" in p else None}
    if g["ties"][me]:
        m["allies"] = g["ties"][me]
    if alive and any(x["s"] == me and not x["ghost"] for x in g["guns"]):
        m["gun"] = True
    if role == "detective":
        m["checks"] = g["checks"]
    elif role == "doctor":
        m["left"] = {"self": g["selfs"]}
    elif role == "ocean":
        m["left"] = {"ocean": g["wakes"]}
    elif role == "gunner":
        m["left"] = {"guns": g["stock"]}
        m["gave"] = [{"s": x["s"], "real": x["real"]} for x in g["guns"]]
    elif role == "bomber":
        m["left"] = {"bomb": g["bombs"]}
        if g["bomb"]:
            m["bomb"] = {"t": g["bomb"]["t"], "code": g["bomb"]["code"]}
    return m


def public(r):
    """what everybody sees, at the table and in the audience: the part of the view that only changes together with r["ver"]"""
    g, ph, o = r["g"], r["phase"], r["opts"]
    n = g["n"] if g else sum(p is not None for p in r["seats"])
    seats = [None] * SEATS
    for s, p in enumerate(r["seats"]):
        if p is None:
            continue
        x = seats[s] = {"s": s, "uid": p["uid"], "name": p["name"], "alive": not g or s in g["live"], "on": p["on"]}
        if p["mic"]:
            x["mic"] = True
        if g:
            if s in g["left"] or p["gone"]:
                x["left"] = True
            if s in g["shown"] or ph == "over":
                x["side"] = side(g, s)
            if s == g["known"]:
                x["tag"] = "guard"
    watch = [dict({"uid": p["uid"], "name": p["name"], "on": p["on"]}, **({"mic": True} if p["mic"] else {})) for p in r["watch"]]
    v = {"code": r["code"], "host": r["host"], "chat": r["chat"],
         "opts": {"size": o["size"], "talk": o["talk"], "intro": _intro(r, n), "reveal": o["reveal"], "auto": o["intro"] is None},
         "phase": ph, "day": g["day"] if g else 0, "night": g["night"] if g else 0, "until": r["until"] and round(r["until"], 3),
         "seats": seats, "watch": watch, "log": r["log"]}
    if not g:
        return v
    t, b = g["turn"], g["bomb"]
    if t:
        v["turn"] = {"seat": t["seat"], "kind": t["kind"], "until": round(t["until"], 3), "left": g["queue"]}
        if t["skip"]:
            v["turn"]["skip"] = round(t["skip"], 3)
        if t["by"] is not None:
            v["turn"]["by"] = t["by"]
        v["signs"] = g["signs"]
        if t["kind"] == "talk" and g["day"]:
            v["hands"] = g["hands"]
            if g["given"] is not None:
                v["given"] = g["given"]
    if g["shot"]:
        v["shot"] = dict(g["shot"], **({"side": side(g, g["shot"]["t"])} if g["shot"]["real"] else {}))
    if b and ph in ("morning", "talk", "bomb"):
        v["bomb"] = {"t": b["t"], "step": b["step"]}
        if b["step"]:
            v["bomb"]["who"] = b["who"]
        if b["step"] == "end":
            v["bomb"].update(ok=b["ok"], code=b["code"], guess=b["guess"])
    if ph == "morning":
        v["died"] = g["died"]
    elif ph == "vote":
        v["vote"] = {"cand": g["vote"]["cand"], "hands": g["vote"]["hands"], "done": g["vote"]["done"], "left": g["vote"]["left"],
                     "need": half(g)}
    elif ph == "vote2":
        v["vote2"] = {"nap": g["nap"], "need": half(g)}
        if not g["nap"]:
            v["vote2"]["hands"] = [int(k) for k in g["pick"]]
    elif ph in ("out", "last"):
        v["out"] = g["out"]
    elif ph == "chaos":
        v["chaos"] = {"hands": g["hold"]}
    elif ph == "over":
        v["over"] = {"win": g["win"], "roles": g["role"], "story": g["story"]}
    if ph in ("defence", "vote2"):
        v["def"] = g["def"]
    return v


def view(r, uid, now, pub=None, since=0):
    """what this person gets: everything public (`pub`, if it was made already), their own secrets in `mine`, the voice and the texts for
    them that are newer than `since`. None for somebody who is not in the room"""
    if person(r, uid) is None:
        return None
    me = seat_of(r, uid)
    ch = _channel(r["g"], me) if r["g"] else None
    say = [(c, m) for c in ("all", ch) if c for m in r["say"][c] if m["at"] > since and (m["to"] is None or uid in m["to"])]
    say.sort(key=lambda x: x[1]["at"])
    return dict(pub or public(r), ver=version(r, uid), now=round(now, 3), me=me, mine=_mine(r, uid), links=links(r, uid),
                say=[{"i": m["i"], "ch": c, "s": m["s"], "uid": m["uid"], "name": m["name"], "x": m["x"], "at": m["at"]}
                     for c, m in say[-SAY_KEEP:]])


# ================ 2. rooms on the server ================
TICK, POLL, POLL_MIN = 0.25, 20, 2       # ticker while a game runs; longest wait of a poll, and what a page may shorten it to
GATHER, GAP = 0.04, 0.25                 # news wait a moment for more news; least time between two answers to one person: without it
                                         # one player who keeps switching a hand on and off would eat up the request limit of all
SAVE, SOON, SWEEP, STALL = 5, 1, 15, 3   # save at most so often, after a change of phase so often; look for dead rooms so often; a longer gap of the ticker is a stall
IDLE = {"lobby": 1800, "over": 600}
RATE_N, RATE_T, POLLS = 400, 60, 4       # requests per person and minute; polls that one person may hold open
BODY, SIG_BODY = 8 * 1024, 64 * 1024
SIG_N, SIG_BYTES, SIG_T, PARTS = 200, 1024 * 1024, 60, 60
MEMBER_T, MEMBER_NO, ASKS = 60, 15, 12   # Telegram is asked again after so long whether somebody is in the group (after a no: may have joined now); so often per person
ROOMS, MADE, MADE_T = 400, 12, 600       # rooms altogether; new ones per person in so many seconds
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
STATE = 2                                # layout of the saved rooms; others are dropped


def _clock(_base=time.time() - time.monotonic()):
    """wall time that never jumps backwards"""
    return _base + time.monotonic()


class Refuse(Exception):
    """answer {ok: false, err: code}"""

    def __init__(self, err, **more):
        super().__init__(err)
        self.out = dict(ok=False, err=err, **more)


class Poll:
    """one open long poll"""

    def __init__(self, uid, v, s, req):
        self.uid, self.v, self.s, self.req, self.fut, self.stop = uid, v, s, req, None, False

    def alive(self):
        t = self.req.transport
        return t is not None and not t.is_closing()

    def wake(self):
        if self.fut and not self.fut.done():
            self.fut.set_result(None)


def _number(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


def _since(x):
    """`t` of a request: the time of the newest text the page has. The last 30 texts are two thirds of a view, nobody needs them every time"""
    try:
        x = float(x)
    except (TypeError, ValueError, OverflowError):
        return 0
    return x if 0 < x < 1e12 else 0


def _parts(x):
    """how many values are in it: 64 kB of empty lists are 1.4 MB of memory. A real offer has four, a real candidate about ten"""
    return 1 + sum(map(_parts, x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()))


def _plain(x, deep=4):
    """JSON that can safely be sent on: a deep nest, a broken character or an endless number would break the poll of the receiver"""
    if isinstance(x, dict):
        return deep > 0 and all(_plain(k) and _plain(v, deep - 1) for k, v in x.items())
    if isinstance(x, list):
        return deep > 0 and all(_plain(v, deep - 1) for v in x)
    if isinstance(x, str):
        return not re.search("[\ud800-\udfff]", x)
    return not isinstance(x, float) or math.isfinite(x)


async def _body(req, limit):
    """the JSON object of a request and its size; what is too big is not even read to the end"""
    buf, size = bytearray(), req.content_length or 0
    while size <= limit:
        part = await req.content.read(16384)
        if not part:
            break
        buf += part
        size = max(size, len(buf))
    if size > limit:
        raise Refuse("too_big")
    try:
        d = json.loads(buf or b"{}")
    except (ValueError, RecursionError):
        d = None
    if not isinstance(d, dict):
        raise Refuse("bad")
    return d, size


class Store:
    """all rooms of this process; one asyncio loop, no threads"""

    def __init__(self, W, path):
        self.W, self.path, self.clock, self.rng = W, path, _clock, random.SystemRandom()
        self.rooms, self.where, self.folk = {}, {}, {}   # code -> room, uid -> code, code -> uids of the people in it
        self.polls, self.marks = {}, {}                  # code -> open polls, code -> mark() at the last save
        self.told, self.pubs = {}, {}                    # code -> mark() when the polls were woken, code -> (version, public part)
        self.box, self.hits, self.last = {}, {}, {}      # uid -> signals waiting for them, times of their requests, last answer
        self.members = {}                                # (chat, uid) -> when Telegram said yes
        self.asks, self.made = {}, {}                    # uid -> times: Telegram asked for them, rooms opened by them
        self.task, self.closing, self.saved, self.swept, self.late = None, False, 0, 0, False

    # ---- file ----
    async def open(self, app=None):
        """on start: the rooms of the last run go on"""
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            rooms = d["rooms"] if d["state"] == STATE else []
        except FileNotFoundError:
            return
        except Exception as e:
            log.warning("saved rooms not readable: %s", e)
            return
        now = self.clock()
        for r in rooms:
            try:
                shift(r, now - d["at"], now)
                tick(r, now, self.rng)
                for uid in people(r):
                    view(r, uid, now)
                    self.where[uid] = r["code"]
                self.rooms[r["code"]] = r
            except Exception as e:
                log.warning("saved room dropped: %r", e)
        self.where = {u: c for u, c in self.where.items() if c in self.rooms}
        self.folk = {c: set(people(r)) for c, r in self.rooms.items()}
        self._run()
        log.info("mafia: %d room(s) restored", len(self.rooms))

    def save(self):
        d = {"state": STATE, "at": self.clock(), "rooms": list(self.rooms.values())}
        self.saved, self.late, self.marks = d["at"], False, {c: self.mark(r) for c, r in self.rooms.items()}
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
            os.replace(self.path + ".tmp", self.path)
        except Exception as e:
            log.warning("rooms not saved: %s", e)

    def mark(self, r):
        return r["phase"], r["ver"] + sum(r["pv"].values())

    async def close(self, app=None):
        """on shutdown: open polls answer now, the running games are on disk"""
        self.closing = True
        for p in [p for x in self.polls.values() for p in x]:
            p.wake()
        if self.task:
            self.task.cancel()
        if self.rooms:
            self.save()

    def bye(self):
        """the process ends, and nobody shut the web part down before: what happened since the last save"""
        if not self.closing and (self.rooms or self.late):
            self.save()

    # ---- time ----
    def _run(self):
        if not self.task and not self.closing and any(running(r) for r in self.rooms.values()):
            self.task = asyncio.get_running_loop().create_task(self._ticker())

    async def _ticker(self):
        last = self.clock()
        try:
            while True:
                now = self.clock()
                busy = [r for r in self.rooms.values() if running(r)]
                if not busy:
                    break
                for r in busy:
                    try:
                        if now - last > STALL:                       # the whole bot stood still: that is nobody's time
                            shift(r, now - last - TICK, now)
                        self.step(r)
                    except Exception:
                        log.exception("room %s ended by an error", r["code"])
                        abort(r, now)
                        self.after(r)
                self.sweep()
                last = now
                await asyncio.sleep(TICK)
        finally:
            self.task = None

    def step(self, r):
        """time and presence of one room"""
        tick(r, self.present(r), self.rng)
        self.after(r)

    def present(self, r):
        """an open poll counts as a sign of life; returns the time"""
        now = self.clock()
        touch(r, {p.uid for p in self.polls.get(r["code"], ()) if p.alive()}, now)
        return now

    def after(self, r):
        """something may have happened in this room: save it, start the ticker, forget who is gone, wake those who have news"""
        code = r["code"]
        if self.rooms.get(code) is not r:
            return
        old, new = self.marks.get(code, (None, 0)), self.mark(r)
        if new != old and self.clock() - self.saved >= (SOON if new[0] != old[0] else SAVE):
            self.save()                                              # a new phase soon, everything else later; what waits is seen by the next one
        self._run()
        if self.told.get(code) == new:                               # most of the time nothing has happened
            return
        was, self.folk[code], self.told[code] = self.folk.get(code, set()), set(people(r)), new
        for uid in was - self.folk[code]:
            self.unlink(uid)
        for p in self.polls.get(code, ()):
            if self.news(r, p):
                p.wake()

    def sweep(self):
        """rooms that nobody uses, signals that nobody fetched, old request times"""
        now = self.clock()
        if now - self.swept < SWEEP:
            return
        self.swept = now
        for r in list(self.rooms.values()):
            self.present(r)
            if now - r["ts"] > IDLE.get(r["phase"], 3600):
                self.drop(r)
        if self.late:
            self.save()
        self.hits = {u: q for u, q in self.hits.items() if q and now - q[-1] < RATE_T}
        self.members = {k: x for k, x in self.members.items() if now - x[0] < MEMBER_T}
        for d, secs in (self.asks, MEMBER_T), (self.made, MADE_T):
            for u in [u for u, q in d.items() if not q or now - q[-1] >= secs]:
                del d[u]

    def drop(self, r):
        """closes a room. The file follows with the next save: a room that comes back after a crash dies again by itself"""
        for uid in self.folk.get(r["code"], ()):
            if self.where.get(uid) == r["code"]:
                self.unlink(uid)
        del self.rooms[r["code"]]
        for d in (self.folk, self.told, self.pubs):
            d.pop(r["code"], None)
        for p in self.polls.pop(r["code"], []):
            p.wake()
        self.late = True

    def unlink(self, uid):
        for d in (self.where, self.box, self.last):
            d.pop(uid, None)

    # ---- people ----
    def shown(self, r, uid, since=0):
        """the view with everybody's own Telegram picture (a signed address of the mini app; empty: the page shows the first letter).
        Up to 56 people look at the same table, and the addresses are what costs: the public part is made once per version"""
        if person(r, uid) is None:                                   # just left, and the room may be closed by now
            return None
        ver, pub = self.pubs.get(r["code"], (0, None))
        if ver != r["ver"]:
            pub, pic = public(r), self.W.get("_mini_pic")
            for x in pub["seats"] + pub["watch"] if pic else ():
                if x:
                    try:
                        x["pic"] = pic(x["uid"]) or ""
                    except Exception:
                        x["pic"] = ""
            self.pubs[r["code"]] = r["ver"], pub
        return view(r, uid, self.clock(), pub, since)

    async def user(self, req):
        """the signed-in Telegram user"""
        f = self.W.get("_mini_user")
        try:
            u = await f(req) if f else self.W["check_init"](req.headers.get("X-Init-Data", ""))
        except web.HTTPUnauthorized:
            u = None
        if not u:
            return None
        q, now = self.hits.setdefault(u["id"], deque()), self.clock()
        while q and now - q[0] >= RATE_T:
            q.popleft()
        if len(q) >= RATE_N:
            raise Refuse("rate")
        q.append(now)
        return u

    def handler(self, name):
        f, limit = getattr(self, "on_" + name), SIG_BODY if name == "sig" else BODY

        async def h(req):
            status = 200
            try:
                u = await self.user(req)
                if u:
                    self.sweep()
                    d, size = await _body(req, limit) if req.method == "POST" else (req.query, 0)
                    out = await f(req, u["id"], d, name=clean("%s %s" % (u.get("first_name") or "", u.get("last_name") or ""), 24)
                                  or clean(u.get("username") or "", 24) or "?", size=size)
                else:
                    out, status = {"ok": False, "err": "auth"}, 401
            except Refuse as e:
                out = e.out
            except (asyncio.CancelledError, web.HTTPException):
                raise
            except Exception:
                log.exception("mf/%s", name)
                out = {"ok": False, "err": "server"}
            res = self.W["J"](out, status)
            res.headers["Cache-Control"] = "no-store"
            return res
        return h

    def room(self, code, uid):
        r = self.rooms.get(str(code or "").strip().upper())
        if not r:
            raise Refuse("no_room")
        if person(r, uid) is None:
            raise Refuse("not_in_room")
        return r

    def held(self, uid):
        """one room per person: the one to leave before going to another. Only a game in which this person still lives does not let go"""
        r = self.rooms.get(self.where.get(uid))
        if r and running(r) and seat_of(r, uid) in r["g"]["live"]:
            raise Refuse("in_room", code=r["code"])
        return r

    def enter(self, r, uid, old):
        if old and self.rooms.get(old["code"]) is old:               # it may have been the one that made room
            self.do(old, uid, {"do": "leave"})
        self.rooms[r["code"]], self.where[uid] = r, r["code"]

    async def member(self, chat, uid):
        if not chat:
            return
        now, ours, x = self.clock(), self.W.get("_mini_cov"), self.members.get((chat, uid))
        if not x or now - x[0] >= (MEMBER_T if x[1] else MEMBER_NO):
            if ours and not ours(chat):
                raise Refuse("not_member")
            self.often(self.asks, uid, ASKS, MEMBER_T)
            x = self.members[chat, uid] = now, bool(await self.W["v_member"](chat, uid))
        if not x[1]:
            raise Refuse("not_member")

    def often(self, d, uid, n, secs):
        """at most n times in secs"""
        now, q = self.clock(), d.setdefault(uid, deque())
        while q and now - q[0] >= secs:
            q.popleft()
        if len(q) >= n:
            raise Refuse("rate")
        q.append(now)

    def do(self, r, uid, a):
        err = act(r, uid, a, self.present(r), self.rng)
        if people(r):
            self.after(r)
        else:
            self.drop(r)
        return err

    def answer(self, r, uid, **more):
        return dict(ok=True, v=self.shown(r, uid), **more)

    # ---- routes ----
    async def on_new(self, req, uid, d, name, size):
        chat = d.get("chat") or 0
        if type(chat) is not int:
            raise Refuse("bad")
        await self.member(chat, uid)
        old = self.held(uid)
        self.often(self.made, uid, MADE, MADE_T)
        code = "".join(self.rng.choice(LETTERS) for _ in range(6))
        while code in self.rooms:
            code = "".join(self.rng.choice(LETTERS) for _ in range(6))
        r = new_room(code, uid, name, self.clock(), chat)
        if d.get("opts") is not None and set_opts(r, d["opts"]):
            raise Refuse("bad")
        if len(self.rooms) >= ROOMS and not self.make_way():
            raise Refuse("busy")
        self.enter(r, uid, old)
        self.after(r)
        return self.answer(r, uid, ice=self.W["ice_servers"](uid))

    async def on_join(self, req, uid, d, name, size):
        code = str(d.get("code") or "").strip().upper()
        r = self.rooms.get(code)
        if not r:
            raise Refuse("no_room")
        if person(r, uid) is None:
            await self.member(r["chat"], uid)
            if self.rooms.get(code) is not r:                        # it was closed while Telegram was asked
                raise Refuse("no_room")
        if person(r, uid) is None:                                   # still: two taps come as two requests
            old = self.held(uid)
            err = join(r, uid, name, self.clock())
            if err:
                raise Refuse(err)
            self.enter(r, uid, old)
        touch(r, (uid,), self.clock())
        self.step(r)
        return self.answer(r, uid, ice=self.W["ice_servers"](uid))

    def make_way(self):
        """the house is full: the oldest lobby or finished game in which nobody is any more has to go"""
        now = self.clock()
        for r in self.rooms.values():
            self.present(r)                                          # an open poll is somebody who waits there
        r = min((r for r in self.rooms.values() if not running(r) and not any(now - p["seen"] <= AWAY for p in everybody(r))),
                key=lambda r: r["ts"], default=None)
        if r:
            self.drop(r)
        return r is not None

    def brief(self, r):
        """a room from outside. Only who is really there counts: ghosts stay until somebody comes in"""
        here = set(people(r)) - set(ghosts(r, self.clock()))
        w = sum(p["uid"] in here for p in r["watch"])
        return {"code": r["code"], "host": r["host"], "name": (person(r, r["host"]) or {"name": ""})["name"], "n": len(here) - w, "w": w,
                "size": r["opts"]["size"], "started": r["phase"] != "lobby", "phase": r["phase"]}

    async def on_rooms(self, req, uid, d, name, size):
        chat, mine = _number(d.get("chat")), self.rooms.get(self.where.get(uid))
        await self.member(chat, uid)
        lst = [r for r in self.rooms.values() if chat and r["chat"] == chat and r["phase"] != "over"]
        return {"ok": True, "rooms": [self.brief(r) for r in sorted(lst, key=lambda r: -r["ts"])],
                "mine": mine and dict(self.brief(mine), chat=mine["chat"])}

    async def on_act(self, req, uid, d, name, size):
        r = self.room(d.get("code"), uid)
        err = self.do(r, uid, d.get("a"))
        out = {"ok": not err, "v": self.shown(r, uid, _since(d.get("t")))}
        return dict(out, err=err) if err else out

    async def on_sig(self, req, uid, d, name, size):
        r, to, kind, data = self.room(d.get("code"), uid), d.get("to"), d.get("type"), d.get("data")
        if kind not in ("offer", "answer", "ice", "bye") or type(to) is not int or to == uid or not _plain(data) or _parts(data) > PARTS:
            raise Refuse("bad")
        if person(r, to) is None:
            raise Refuse("not_in_room")
        now = self.clock()
        touch(r, (uid,), now)
        if kind != "bye" and not may_connect(r, uid, to):
            return {"ok": True}                                      # dropped, but not said: an error would tell who is mafia
        box = self.box.setdefault(to, {"id": 0, "q": deque()})
        box["id"] = max(box["id"] + 1, int(now * 1000))              # grows over a restart too
        q = box["q"]
        q.append((now, size, {"id": box["id"], "from": uid, "type": kind, "data": data}))
        while len(q) > SIG_N or sum(x[1] for x in q) > SIG_BYTES:
            q.popleft()
        for p in self.polls.get(r["code"], ()):
            if p.uid == to:
                p.wake()
        return {"ok": True}

    def signals(self, uid, s):
        """signals after number s; what the page has got (up to s) and what is too old is forgotten"""
        q, now = self.box.get(uid, {"q": ()})["q"], self.clock()
        while q and (q[0][2]["id"] <= s or now - q[0][0] > SIG_T):
            q.popleft()
        return [x[2] for x in q]

    def news(self, r, p):
        return p.stop or self.closing or version(r, p.uid) != p.v or bool(self.signals(p.uid, p.s))

    async def on_state(self, req, uid, d, name, size):
        r, loop = self.room(d.get("code"), uid), asyncio.get_running_loop()
        p = Poll(uid, _number(d.get("v")), _number(d.get("s")), req)
        polls = self.polls.setdefault(r["code"], [])
        for x in [x for x in polls if x.uid == uid and not x.stop][:-(POLLS - 1)]:
            x.stop = True
            x.wake()
        polls.append(p)
        touch(r, (uid,), self.clock())
        end = loop.time() + min(max(_number(d.get("w", POLL)), POLL_MIN), POLL)
        try:
            self.step(r)
            while not self.closing and not p.stop:
                if self.news(r, p):
                    wait = self.last.get(uid, 0) + GAP - loop.time()
                    if wait <= 0:
                        break
                    await asyncio.sleep(wait)
                elif loop.time() >= end:
                    break
                else:
                    p.fut = loop.create_future()
                    if (await asyncio.wait([p.fut], timeout=end - loop.time()))[0]:
                        await asyncio.sleep(GATHER)
                self.room(r["code"], uid)                            # closed, kicked or left meanwhile
                self.step(r)                                         # a lobby has no ticker: its polls look who is away
        finally:
            polls.remove(p)
        if p.stop:
            return {"ok": True, "v": None, "sig": [], "s": p.s}
        self.last[uid] = loop.time()
        sig, ver = self.signals(uid, p.s), version(r, uid)
        out = {"ok": True, "v": self.shown(r, uid, _since(d.get("t"))) if ver != p.v else None, "sig": sig, "s": sig[-1]["id"] if sig else p.s}
        if p.v <= 0:
            out["ice"] = self.W["ice_servers"](uid)
        return out


def install(app, W, path=None):
    """routes, restart and shutdown; W is the globals dict of web.py. Returns the Store"""
    st = Store(W, path or os.path.join(os.path.dirname(os.path.abspath(W.get("__file__") or __file__)), "data", "wmafia.json"))
    for verb, name in (("POST", "new"), ("POST", "join"), ("GET", "rooms"), ("GET", "state"), ("POST", "act"), ("POST", "sig")):
        app.router.add_route(verb, "/wk/api/s/mf/" + name, st.handler(name))
    app.on_startup.append(st.open)
    app.on_shutdown.append(st.close)
    atexit.register(st.bye)
    return st
