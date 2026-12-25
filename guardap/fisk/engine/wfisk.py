"""Fiskot (court piece): four people, two teams, 13 cards each.  The rules are here; rooms, audience, waiting answers, saving and limits are those of
the mafia server (wmafia.py): it is loaded a second time as a private copy, so the two games share the tested code but no table.

A round: the caller sees 5 cards and names the trump ("rang"), then everybody has 13. Who can follow suit must. The team with 7 tricks wins the round:
1 point, 7:0 counts 2. The caller stays as long as the own team wins, otherwise the next one calls. First team with `goal` points wins the game.
Empty places are taken by robots (marked as such); a robot also plays for somebody who left or fell asleep, until they are back.
Routes: /wk/api/s/fk/{new,join,rooms,state,act}, file data/wfisk.json"""
import atexit
import importlib.util
import logging
import os

_s = importlib.util.spec_from_file_location("wfisk_house", os.path.join(os.path.dirname(os.path.abspath(__file__)), "wmafia.py"))
K = importlib.util.module_from_spec(_s)
_s.loader.exec_module(K)

K.log = log = logging.getLogger("wfisk")
K.STATE = STATE = 101                      # layout of the saved tables
SEATS, RANKS, SUITS = 4, "23456789TJQKA", "shcd"
DECK = [r + s for s in SUITS for r in RANKS]
GOALS, SECS = (3, 5, 7), (15, 20, 30)
T = {"pick": 25, "take": 1.5, "end": 7, "away": 6}      # seconds: name the trump, look at the full trick, result of a round, somebody without a connection
THINK = (0.9, 1.7)                         # a robot takes so long
MISS = 2                                   # so many turns in a row slept through: a robot plays until the person taps
ACTIONS = {"leave", "say", "seat", "stand", "opts", "kick", "host", "start", "again", "pick", "play", "back"}
LOBBY = {"stand", "opts", "kick", "host", "start"}

running, everybody, people, person, seat_of, touch = K.running, K.everybody, K.people, K.person, K.seat_of, K.touch
_bump, _lift, _pass_host, version, ghosts, join = K._bump, K._lift, K._pass_host, K.version, K.ghosts, K.join


# ================ cards ================
def rank(c):
    return RANKS.index(c[0])


def power(c, led, trump):
    return (2 if c[1] == trump else 1 if c[1] == led else 0, rank(c))


def legal(g, s):
    """the cards seat s may play now"""
    h = g["hands"][s]
    same = [c for c in h if g["trick"] and c[1] == g["trick"][0][1][1]]
    return same or list(h)


def best(g):
    """[seat, card] that takes the trick as it lies"""
    led = g["trick"][0][1][1]
    return max(g["trick"], key=lambda x: power(x[1], led, g["trump"]))


def robot_pick(five):
    """the suit with the most cards, strong ones count more"""
    return max(SUITS, key=lambda s: (sum(10 + rank(c) for c in five if c[1] == s), s))


def robot_card(g, s):
    """plays with what a person at this place knows: the own cards and everything that has been on the table"""
    ok, trump, trick = legal(g, s), g["trump"], g["trick"]
    if len(ok) == 1:
        return ok[0]
    out = set(g["gone"]) | {c for _, c in trick} | set(g["hands"][s])
    others = [c for c in DECK if c not in out]                       # with the other three
    top = lambda c: not any(x[1] == c[1] and rank(x) > rank(c) for x in others)
    low = lambda l: min(l, key=lambda c: (c[1] == trump, rank(c)))
    if not trick:
        mine, theirs = [c for c in ok if c[1] == trump], [c for c in others if c[1] == trump]
        if mine and theirs and len(mine) >= 4 and s % 2 == g["caller"] % 2 and top(max(mine, key=rank)):
            return max(mine, key=rank)                               # take their trumps away first
        sure = [c for c in ok if c[1] != trump and top(c)]
        if sure:
            return max(sure, key=lambda c: (rank(c), -sum(x[1] == c[1] for x in ok)))
        side = [c for c in ok if c[1] != trump]
        if side:                                                     # low from the shortest suit: soon it can be trumped
            return min(side, key=lambda c: (sum(x[1] == c[1] for x in side), rank(c)))
        return max(ok, key=rank) if top(max(ok, key=rank)) else min(ok, key=rank)
    led, (bs, bc) = trick[0][1][1], best(g)
    wins = [c for c in ok if power(c, led, trump) > power(bc, led, trump)]
    last, ours = len(trick) == 3, bs % 2 == s % 2
    if not wins or ours and (last or top(bc) and (bc[1] == trump or not theirs_trump(others, trump))):
        return low(ok)
    if last:
        return min(wins, key=lambda c: power(c, led, trump))
    if wins[0][1] == led and led != trump:                           # in suit
        big = max(wins, key=rank)
        if top(big):
            return big
        return low(ok) if ours or len(trick) == 1 else big           # third hand high, second hand low
    if ours and top(bc):
        return low(ok)
    return min(wins, key=lambda c: power(c, led, trump))


def theirs_trump(others, trump):
    return any(c[1] == trump for c in others)


# ================ table ================
def new_room(code, uid, name, now, chat=0):
    r = {"code": code, "ver": 1, "pv": {}, "host": uid, "chat": chat, "opts": {"size": SEATS, "goal": 3, "secs": 20}, "seats": [None] * SEATS,
         "watch": [], "phase": "lobby", "until": None, "ts": now, "ban": [], "say": {"all": []}, "said": {}, "log": [], "g": None}
    join(r, uid, name, now)
    return r


def set_opts(r, o):
    new = dict(r["opts"])
    for k, x in (o if isinstance(o, dict) else {"?": 0}).items():
        if type(x) is not int or not (k == "goal" and x in GOALS or k == "secs" and x in SECS):
            return "bad"
        new[k] = x
    if new != r["opts"]:
        r["opts"] = new
        _bump(r)
    return None


def _robot():
    return {"uid": 0, "name": "", "seen": 0, "on": True, "mic": False, "gone": True, "bot": True}


def _auto(p):
    """a robot plays this hand"""
    return bool(p["gone"] or p.get("auto"))


def _note(r, k, /, **x):
    lst = r["log"]
    lst.append(dict(i=lst[-1]["i"] + 1 if lst else 1, at="r%d" % r["g"]["round"], k=k, **x))
    del lst[:-K.LOG_KEEP]


def _clean_seats(r, now, keep):
    """only people who are really here keep their places"""
    r["seats"] = [p if p and not p["gone"] and now - p["seen"] <= keep else None for p in r["seats"]]
    for p in r["seats"]:
        if p:
            p.update(auto=False, miss=0)


def _start(r, now, rng):
    _clean_seats(r, now, K.LOST)
    here = [s for s, p in enumerate(r["seats"]) if p]
    r["seats"] = [p or _robot() for p in r["seats"]]
    r["log"] = []
    r["g"] = {"live": [0, 1, 2, 3], "round": 0, "score": [0, 0], "caller": rng.choice(here), "win": None,
              "team": {str(p["uid"]): s % 2 for s, p in enumerate(r["seats"]) if p["uid"]}}      # who saw cards of one team never gets a hand of the other
    _deal(r, now, rng)


def _deal(r, now, rng):
    g, d = r["g"], list(DECK)
    rng.shuffle(d)
    g.update(round=g["round"] + 1, hands=[d[i * 13:i * 13 + 13] for i in range(4)], trump=None, trick=[], prev=None, gone=[], tricks=[0, 0], res=None)
    r["phase"] = "pick"
    _turn(r, g["caller"], T["pick"], now, rng)


def _turn(r, s, secs, now, rng):
    g = r["g"]
    g.update(turn=s, since=now, think=now + rng.uniform(*THINK))
    r["until"] = now + secs
    _bump(r)


def _pick(r, suit, now, rng):
    g = r["g"]
    g["trump"] = suit
    _note(r, "rang", s=g["caller"], x=suit)
    r["phase"] = "play"
    _turn(r, g["caller"], r["opts"]["secs"], now, rng)


def _play(r, c, now, rng):
    g, s = r["g"], r["g"]["turn"]
    g["hands"][s].remove(c)
    g["trick"].append([s, c])
    if len(g["trick"]) < 4:
        _turn(r, (s + 1) % 4, r["opts"]["secs"], now, rng)
        return
    w = best(g)[0]
    g["tricks"][w % 2] += 1
    g.update(turn=None, took=w)
    r["phase"], r["until"] = "take", now + T["take"]
    _bump(r)


def _taken(r, now, rng):
    """the full trick goes away; the round may be over"""
    g = r["g"]
    g["gone"] += [c for _, c in g["trick"]]
    g["prev"], g["trick"], w = g["trick"], [], g["took"]
    t = next((t for t in (0, 1) if g["tricks"][t] >= 7), None)
    if t is None:
        r["phase"] = "play"
        _turn(r, w, r["opts"]["secs"], now, rng)
        return
    n = 1 if g["tricks"][1 - t] else 2
    g["score"][t] += n
    g["res"] = {"team": t, "n": n, "tricks": list(g["tricks"]), "caller": g["caller"]}
    _note(r, "round", team=t, n=n, x=list(g["tricks"]))
    if g["caller"] % 2 != t:
        g["caller"] = (g["caller"] + 1) % 4
    g["turn"] = None
    if g["score"][t] >= r["opts"]["goal"]:
        g["win"] = t
        r["phase"], r["until"] = "over", None
        _note(r, "over", team=t)
    else:
        r["phase"], r["until"] = "end", now + T["end"]
    _bump(r)


def abort(r, now):
    r["g"]["win"] = "draw"
    r["g"]["turn"] = None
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
            out += [{"do": "opts", "cur": dict(r["opts"]), "goal": list(GOALS), "secs": list(SECS)}, dict(do="kick", **rest), dict(do="host", **rest)]
            n = sum(p is not None for p in r["seats"])
            if n:
                out.append({"do": "start", "n": n})
        return out
    if ph == "over":
        return out + [{"do": "again"}] * host
    if s is None:
        team = g["team"].get(str(uid))
        free = [x for x, p in enumerate(r["seats"]) if p["gone"] and team in (None, x % 2)]
        return out + ([{"do": "seat", "t": free, "cur": None}] if free else [])      # somebody comes late: takes the hand a robot plays
    if r["seats"][s].get("auto"):
        return out + [{"do": "back"}]
    if g["turn"] == s:
        out.append({"do": "pick", "t": list(SUITS)} if ph == "pick" else {"do": "play", "t": legal(g, s)})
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
        return "phase" if (do in LOBBY) != (r["phase"] == "lobby") and do not in ("seat", "back") else "host" if do in ("opts", "kick", "host", "start", "again") \
            and r["host"] != uid else "few" if do == "start" else "no"
    t, u = a.get("t"), a.get("u") if do in ("kick", "host") else None
    if u is not None:
        if type(u) is not int or u not in c["u"]:
            return "target"
    elif "t" in c:
        if type(t) is not (str if do in ("pick", "play") else int) or t not in c["t"]:
            return "target"
        if do in ("kick", "host"):
            u = r["seats"][t]["uid"]
    if do == "start" and not any(p and now - p["seen"] <= K.LOST for p in r["seats"]):
        return "few"                                                 # only sleepers have a seat: robots alone make no game
    if do == "opts":
        return set_opts(r, a.get("opts"))
    if do == "say":
        return K._say(r, p, s, "all", a.get("text"), now)
    if do == "leave":
        if r["host"] == uid:
            _pass_host(r)
        if s is None or not running(r):
            _lift(r, uid)
        else:
            p.update(gone=True, on=False)
    elif do == "seat":
        q = _lift(r, uid)
        r["seats"][t] = dict(q, auto=False, miss=0)
        if r["g"]:
            r["g"]["team"][str(uid)] = t % 2
    elif do == "stand":
        r["watch"].append(_lift(r, uid))
    elif do == "kick":
        r["ban"] = [x for x in r["ban"] if x[1] > now] + [[u, now + K.BAN]]
        _lift(r, u)
    elif do == "host":
        r["host"] = u
    elif do == "start":
        _start(r, now, rng)
    elif do == "again":
        _clean_seats(r, now, K.LOST)
        r.update(phase="lobby", until=None, g=None, log=[])
    elif do == "back":
        p.update(auto=False, miss=0)
        if r["g"]["turn"] == s:                                      # it was my turn: a fair time to look
            r["until"] = max(r["until"], now + 8)
            r["g"]["since"] = now
    else:
        p["miss"] = 0
        (_pick if do == "pick" else _play)(r, t, now, rng)
        return None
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
    if not any(p["on"] and not p["gone"] for p in r["seats"]):       # nobody of the players is here: the cards wait for them
        by = now - g.get("still", now)
        g["still"] = now
        r["until"] += by
        g["since"] += by
        g["think"] += by
        return
    g.pop("still", None)
    for _ in range(60):
        if not running(r):
            return
        ph = r["phase"]
        if ph in ("pick", "play"):
            s = g["turn"]
            p = r["seats"][s]
            end = g["think"] if _auto(p) else r["until"] if p["on"] else min(r["until"], g["since"] + T["away"])
            if now < end:
                return
            if not _auto(p):
                p["miss"] = p.get("miss", 0) + 1
                if p["miss"] >= MISS:
                    p["auto"] = True
            if ph == "pick":
                _pick(r, robot_pick(g["hands"][s][:5]), now, rng)
            else:
                _play(r, robot_card(g, s), now, rng)
        elif now < r["until"]:
            return
        elif ph == "take":
            _taken(r, now, rng)
        else:
            _deal(r, now, rng)


def shift(r, by, now):
    """the server was away: every clock goes on with the time that was left, and nobody was absent meanwhile"""
    g = r["g"]
    if r["until"] is not None:
        r["until"] += by
    if g:
        g["since"] += by
        g["think"] += by
        g.pop("still", None)
    for p in everybody(r):
        p["seen"] = now
    r["said"], r["ban"], r["ts"] = {}, [[u, t + by] for u, t in r["ban"]], now
    r["ver"] += 1000


# ================ what a person sees ================
def public(r):
    g, ph, seats = r["g"], r["phase"], [None] * SEATS
    for s, p in enumerate(r["seats"]):
        if p:
            x = seats[s] = {"s": s, "uid": p["uid"], "name": p["name"], "alive": True, "on": p["on"]}
            if p.get("bot"):
                x["bot"] = True
            elif g and running(r) and _auto(p):
                x["auto"] = True
    v = {"code": r["code"], "host": r["host"], "chat": r["chat"], "opts": dict(r["opts"]), "phase": ph, "day": g["round"] if g else 0, "night": 0,
         "until": r["until"] and round(r["until"], 3), "seats": seats, "watch": [{"uid": p["uid"], "name": p["name"], "on": p["on"]} for p in r["watch"]], "log": r["log"]}
    if g:
        v.update(round=g["round"], score=g["score"], tricks=g["tricks"], caller=g["res"]["caller"] if ph in ("end", "over") and g["res"] else g["caller"], trump=g["trump"], turn=g["turn"], trick=g["trick"],
                 prev=g["prev"], n=[5 if ph == "pick" and s == g["caller"] else 0 if ph == "pick" else len(h) for s, h in enumerate(g["hands"])])
        if g["trick"]:
            v["lead"] = best(g)[0]
        if ph in ("end", "over"):
            v["res"] = g["res"]
        if ph == "over":
            v["win"] = g["win"]
    return v


def view(r, uid, now, pub=None, since=0):
    if person(r, uid) is None:
        return None
    me, g = seat_of(r, uid), r["g"]
    hand = [] if g is None or me is None or r["phase"] in ("end", "over") else g["hands"][me] if r["phase"] != "pick" else g["hands"][me][:5] if me == g["caller"] else []
    return dict(pub or public(r), ver=version(r, uid), now=round(now, 3), me=me, links=links(r, uid),
                mine={"alive": me is not None, "hand": sorted(hand, key=lambda c: (SUITS.index(c[1]), -rank(c))), "can": can(r, uid)},
                say=[{"i": m["i"], "ch": "all", "s": m["s"], "uid": m["uid"], "name": m["name"], "x": m["x"], "at": m["at"]} for m in r["say"]["all"] if m["at"] > since])


def links(r, uid):
    """no voice at this table yet"""
    return {"talk": [], "next": [], "all": [], "room": "none"}


for _k in ("new_room", "set_opts", "act", "tick", "shift", "abort", "public", "view", "links", "can"):
    setattr(K, _k, globals()[_k])
K._friends = lambda r, s, ch: None
K.may_connect = lambda r, a, b: False
Store = K.Store


def install(app, W, path=None):
    """routes, restart and shutdown; W is the globals dict of web.py. Returns the Store"""
    st = Store(W, path or os.path.join(os.path.dirname(os.path.abspath(W.get("__file__") or __file__)), "data", "wfisk.json"))
    for verb, name in (("POST", "new"), ("POST", "join"), ("GET", "rooms"), ("GET", "state"), ("POST", "act")):
        app.router.add_route(verb, "/wk/api/s/fk/" + name, st.handler(name))
    app.on_startup.append(st.open)
    app.on_shutdown.append(st.close)
    atexit.register(st.bye)
    return st
