"""wludot — the table of the ludo in the guard mini app: who sits on which colour, who watches, and when it begins.

Rooms, audience, chat, waiting answers, saving and limits are those of the mafia server (wmafia.py), loaded as a private copy like the other games do. The
game itself — board, dice, rules, the screen while it runs — stays the Wakhan app's own (wkludo/, shown by wkgames/ludo/games-ui). When the host starts,
this module asks the app's match service for a match with exactly the people who sit here and hands its number to them; nothing of the app's own start
(quick play, its lobby, getting ready, invitations, rematch votes) is used any more. What the table knows of a running match it reads from the service:
whose turn it is, how many pawns are home, who is out, and the result.

A place is a colour of the board: 0 red, 1 blue, 2 green, 3 yellow — the corner in which the app draws it.
Routes: /wk/api/s/ld/{new,join,rooms,state,act}"""
import atexit
import importlib.util
import logging
import os

HERE = os.path.dirname(os.path.abspath(__file__))
N = 4
OPTS = {"turn": (15, 30, 60)}        # seconds for one move: the app's own choices
FIRST = {"turn": 30}
READY = 4                            # so long everybody sees "get ready"; the match begins when it is over
LOBBY = {"seat", "stand", "opts", "kick", "host", "start"}
ACTIONS = {"leave", "say", "seat", "stand", "opts", "kick", "host", "start", "again"}
ST = None                            # the Store, once install() has run
LINK = None                          # the match service: table_begin(seats, turn, chat, wait) -> (id, why) · table_look(id) -> dict or None · table_leave(id, uid) · table_stop(id)

spec = importlib.util.spec_from_file_location("wludot_house", os.path.join(HERE, "wmafia.py"))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
K.log = logging.getLogger("wludot")
K.STATE = 501
running, everybody, people, person, seat_of, touch = K.running, K.everybody, K.people, K.person, K.seat_of, K.touch
_bump, _lift, _pass_host, version, ghosts, join = K._bump, K._lift, K._pass_host, K.version, K.ghosts, K.join


def new_room(code, uid, name, now, chat=0):
    r = {"code": code, "ver": 1, "pv": {}, "host": uid, "chat": chat, "opts": dict(FIRST, size=N), "seats": [None] * N, "watch": [], "phase": "lobby",
         "until": None, "ts": now, "ban": [], "say": {"all": []}, "said": {}, "log": [], "g": None}
    join(r, uid, name, now)
    return r


def set_opts(r, o):
    new = dict(r["opts"])
    for k, x in (o if isinstance(o, dict) else {"?": 0}).items():
        ok = OPTS.get(k)
        if ok is None or type(x) is not type(ok[0]) or x not in ok:
            return "bad"
        new[k] = x
    if new != r["opts"]:
        r["opts"] = new
        _bump(r)
    return None


def _start(r, now):
    r["seats"] = [p if p and not p["gone"] and now - p["seen"] <= K.LOST else None for p in r["seats"]]
    sit = [(s, p) for s, p in enumerate(r["seats"]) if p]
    if len(sit) < 2:
        _bump(r)
        return "few"
    mid, why = LINK.table_begin([(s, p["uid"], p["name"]) for s, p in sit], r["opts"]["turn"], r["chat"], READY)
    if not mid:
        K.log.warning("ludo table %s: no match (%s)", r["code"], why)
        return "busy" if why == "busy" else "nomatch"
    r["g"] = {"stage": "ready", "mid": mid, "sat": [s for s, _ in sit], "live": [s for s, _ in sit], "out": [], "turn": None, "home": [0] * N, "t0": now,
              "rank": [], "win": [], "why": None}
    r["phase"], r["until"] = "play", now + READY
    _bump(r)
    return None


def _end(r, now, why, look=None):
    g = r["g"]
    g.update(stage="end", why=why, turn=None, live=[], rank=[c for c in (look or {}).get("rank", []) if c in g["sat"]], win=[c for c in (look or {}).get("win", []) if c in g["sat"]])
    if look:
        g["home"], g["out"] = list(look["home"]), [c for c in look["left"] if c in g["sat"]]
    r["phase"], r["until"], r["ts"] = "over", None, now
    _bump(r)


def _follow(r, now):
    """the table shows what the match service says"""
    g = r["g"]
    look = LINK.table_look(g["mid"])
    if look is None or look["status"] == "cancelled":
        return _end(r, now, "cut", look)
    if look["status"] == "finished":
        return _end(r, now, look.get("why") or "normal", look)
    new = {"stage": "go" if look["status"] == "active" else "ready", "turn": look["turn"], "home": list(look["home"]), "out": [c for c in look["left"] if c in g["sat"]]}
    new["live"] = [c for c in g["sat"] if c not in new["out"]]
    if any(g[k] != x for k, x in new.items()):
        if new["stage"] == "go" and g["stage"] == "ready":
            r["until"] = None
        g.update(new)
        _bump(r)


def abort(r, now):
    if r["g"] is None or r["phase"] != "play":
        r["phase"], r["until"] = ("over" if r["g"] else "lobby"), None
        return
    try:
        LINK.table_stop(r["g"]["mid"])
    except Exception as e:
        K.log.warning("ludo table %s: stop %s", r["code"], type(e).__name__)
    _end(r, now, "cut")


def can(r, uid):
    ph, s = r["phase"], seat_of(r, uid)
    out = [{"do": "leave"}, {"do": "say", "to": "all", "max": K.SAY_MAX}]
    host = r["host"] == uid
    if ph == "lobby":
        out.append({"do": "seat", "t": [x for x, p in enumerate(r["seats"]) if p is None], "cur": s})
        if s is not None:
            out.append({"do": "stand"})
        if host:
            rest = {"t": [x for x, p in enumerate(r["seats"]) if p and x != s], "u": [x for x in people(r) if x != uid]}
            out += [dict({"do": "opts", "cur": {k: r["opts"][k] for k in OPTS}}, **{k: list(v) for k, v in OPTS.items()}), dict(do="kick", **rest), dict(do="host", **rest)]
            n = sum(p is not None for p in r["seats"])
            if n >= 2:
                out.append({"do": "start", "n": n})
        return out
    if ph == "over":
        return out + [{"do": "again"}] * (host or s is not None)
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
    t, u = a.get("t"), a.get("u") if do in ("kick", "host") else None
    if u is not None:
        if type(u) is not int or u not in c["u"]:
            return "target"
    elif "t" in c:
        if type(t) is not int or t not in c["t"]:
            return "target"
        if do in ("kick", "host"):
            u = r["seats"][t]["uid"]
    if do == "start":
        return _start(r, now)
    if do == "opts":
        return set_opts(r, a.get("opts"))
    if do == "say":
        return K._say(r, p, s, "all", a.get("text"), now)
    if do == "leave":
        if r["host"] == uid:
            _pass_host(r)
        if s is None or r["phase"] == "lobby":
            _lift(r, uid)
        else:                                                        # the name stays on the place
            g = r["g"]
            p.update(gone=True, on=False)
            if running(r) and s in g["live"]:
                try:
                    LINK.table_leave(g["mid"], uid)                        # in the match this is giving up: the others play on
                except Exception as e:
                    K.log.warning("ludo table %s: leave %s", r["code"], type(e).__name__)
                _bump(r)
                _follow(r, now)
                return None
    elif do == "seat":
        r["seats"][t] = _lift(r, uid)
    elif do == "stand":
        r["watch"].append(_lift(r, uid))
    elif do == "kick":
        r["ban"] = [x for x in r["ban"] if x[1] > now] + [[u, now + K.BAN]]
        _lift(r, u)
    elif do == "host":
        r["host"] = u
    elif do == "again":                                              # who went leaves the place; the others stay where they sit
        r["seats"] = [p if p and not p["gone"] and now - p["seen"] <= K.LOST else None for p in r["seats"]]
        r.update(phase="lobby", until=None, g=None, log=[])
    _bump(r)
    return None


def tick(r, now, rng):
    folk = everybody(r)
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
    if running(r):
        _follow(r, now)


def shift(r, by, now):
    """the server was away: the match service kept its own clock; here only the people are counted afresh"""
    if r["until"] is not None:
        r["until"] += by
    if r["g"]:
        r["g"]["t0"] += by
    for p in everybody(r):
        p["seen"] = now
    r["said"], r["ban"], r["ts"] = {}, [[u, t + by] for u, t in r["ban"]], now
    r["ver"] += 1000


def public(r):
    g, seats = r["g"], [None] * N
    for s, p in enumerate(r["seats"]):
        if p:
            seats[s] = {"s": s, "uid": p["uid"], "name": p["name"], "alive": True, "on": p["on"] and not p["gone"]}
            if p["gone"]:
                seats[s]["left"] = True
    v = {"code": r["code"], "host": r["host"], "chat": r["chat"], "opts": {k: r["opts"][k] for k in OPTS}, "phase": r["phase"], "day": 0, "night": 0,
         "until": r["until"] and round(r["until"], 3), "seats": seats, "watch": [{"uid": p["uid"], "name": p["name"], "on": p["on"]} for p in r["watch"]], "log": []}
    if g:
        v["g"] = {k: g[k] for k in ("stage", "sat", "live", "out", "turn", "home", "rank", "win", "why")}
    else:
        v["g"] = None
    return v


def view(r, uid, now, pub=None, since=0):
    if person(r, uid) is None:
        return None
    me, g = seat_of(r, uid), r["g"]
    my = {"mid": g["mid"]} if g and r["phase"] == "play" and me in g["live"] else None      # only who plays gets the number of the match
    return dict(pub or public(r), ver=version(r, uid), now=round(now, 3), me=me, links=links(r, uid), mine={"alive": me is not None, "can": can(r, uid)}, my=my,
                say=[{"i": m["i"], "ch": "all", "s": m["s"], "uid": m["uid"], "name": m["name"], "x": m["x"], "at": m["at"]} for m in r["say"]["all"] if m["at"] > since])


def links(r, uid):
    """no voice at this table: while the game runs, the app's own screen has it"""
    return {"talk": [], "next": [], "all": [], "room": "none"}


for k, f in (("new_room", new_room), ("set_opts", set_opts), ("act", act), ("tick", tick), ("shift", shift), ("abort", abort), ("public", public), ("view", view), ("links", links), ("can", can)):
    setattr(K, k, f)
K._friends = lambda r, s, ch: None
K.may_connect = lambda r, a, b: False


def install(app, W, path=None, link=None):
    """routes, restart and shutdown; W is the globals dict of web.py. `link` is the match service (default: the ludo adapter's). Returns the Store"""
    global LINK, ST
    if link is None:
        import wludo
        link = wludo.G
    LINK = link
    st = ST = K.Store(W, path or os.path.join(os.path.dirname(os.path.abspath(W.get("__file__") or __file__)), "data", "wludot.json"))
    for verb, name in (("POST", "new"), ("POST", "join"), ("GET", "rooms"), ("GET", "state"), ("POST", "act")):
        app.router.add_route(verb, "/wk/api/s/ld/" + name, st.handler(name))
    app.on_startup.append(st.open)
    app.on_shutdown.append(st.close)
    atexit.register(st.bye)
    return st
