"""Two games for several people at one table. Rooms, audience, waiting answers, saving and limits are those of the mafia server (wmafia.py): each game loads
it as a private copy, so the games share the tested code but no table.

quiz — up to 8 people get the same questions, each with 4 answers, at the same time. A right answer is worth 100 points and up to 100 more for speed. Nobody
       sees the right answer or what the others chose before the time is over or everybody has answered. The texts go out in three languages, the page
       picks one.
word — up to 6 people look for the same word of 5 letters, each with 6 tries. After every try the server says for each letter: right place (g), other place
       (y), not in the word (x). The others see only these colours. Who finds it first wins. Every row of 5 letters counts, there is no dictionary: no real
       word is ever refused.

The word and the right answers never leave the server before they are due.  Routes: /wk/api/s/{qz,wd}/{new,join,rooms,state,act}"""
import atexit
import importlib.util
import logging
import os
import types

import wparty_data as D

HERE = os.path.dirname(os.path.abspath(__file__))
SEATS = {"quiz": 8, "word": 6}
ROUTE = {"quiz": "qz", "word": "wd"}
OPTS = {"quiz": {"n": (5, 10, 15), "secs": (10, 15, 20), "cat": ("all",) + tuple(D.CATS)}, "word": {"lang": ("fa", "en"), "mins": (2, 3, 5)}}
FIRST = {"quiz": {"n": 10, "secs": 15, "cat": "all"}, "word": {"lang": "fa", "mins": 3}}
READY = 3            # so long everybody sees "get ready"
SHOW = 4             # so long the right answer stays
TRIES, LEN = 6, 5
ABC = {"fa": "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی", "en": "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
FOLD = {"آ": "ا", "أ": "ا", "إ": "ا", "ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "\u200c": "", "\u200d": "", " ": ""}
LOBBY = {"seat", "stand", "opts", "kick", "host", "start"}


def norm(w, lang):
    """the letters of a try as the game counts them, or None if it is not a row of 5 letters of this alphabet"""
    if not isinstance(w, str) or len(w) > 3 * LEN:
        return None
    w = "".join(FOLD.get(c, c) for c in w.strip()).upper() if lang == "en" else "".join(FOLD.get(c, c) for c in w.strip())
    return w if len(w) == LEN and all(c in ABC[lang] for c in w) else None


def letters(text, lang):
    """only the letters of this alphabet, as the game counts them: «s-t o.n e» is the word too"""
    text = "".join(FOLD.get(c, c) for c in text)
    return "".join(c for c in (text.upper() if lang == "en" else text) if c in ABC[lang])


def colours(guess, word):
    out, rest = ["x"] * LEN, {}
    for i in range(LEN):
        if guess[i] == word[i]:
            out[i] = "g"
        else:
            rest[word[i]] = rest.get(word[i], 0) + 1
    for i in range(LEN):
        if out[i] == "x" and rest.get(guess[i], 0) > 0:
            out[i] = "y"
            rest[guess[i]] -= 1
    return "".join(out)


def make(kind):
    """the game `kind` on a house of its own; returns what wquiz.py / wword.py hand on"""
    spec = importlib.util.spec_from_file_location("w%s_house" % kind, os.path.join(HERE, "wmafia.py"))
    K = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(K)
    K.log = logging.getLogger("w" + kind)
    K.STATE = {"quiz": 301, "word": 401}[kind]
    N, quiz = SEATS[kind], kind == "quiz"
    ACTIONS = {"leave", "say", "seat", "stand", "opts", "kick", "host", "start", "again", "ans" if quiz else "guess"}
    running, everybody, people, person, seat_of, touch = K.running, K.everybody, K.people, K.person, K.seat_of, K.touch
    _bump, _lift, _pass_host, version, ghosts, join = K._bump, K._lift, K._pass_host, K.version, K.ghosts, K.join

    def new_room(code, uid, name, now, chat=0):
        r = {"code": code, "ver": 1, "pv": {}, "host": uid, "chat": chat, "opts": dict(FIRST[kind], size=N), "seats": [None] * N, "watch": [], "phase": "lobby",
             "until": None, "ts": now, "ban": [], "say": {"all": []}, "said": {}, "log": [], "g": None, "used": []}
        join(r, uid, name, now)
        return r

    def set_opts(r, o):
        new = dict(r["opts"])
        for k, x in (o if isinstance(o, dict) else {"?": 0}).items():
            ok = OPTS[kind].get(k)
            if not ok or type(x) is not type(ok[0]) or x not in ok:
                return "bad"
            new[k] = x
        if new != r["opts"]:
            r["opts"] = new
            _bump(r)
        return None

    def here(r):
        """the places of those who play and have a connection"""
        return [s for s, p in enumerate(r["seats"]) if p and not p["gone"] and p["on"]]

    def _start(r, now, rng):
        r["seats"] = [p if p and not p["gone"] and now - p["seen"] <= K.LOST else None for p in r["seats"]]
        o = r["opts"]
        if quiz:
            pool = [q for q in D.QUIZ if o["cat"] in ("all", q[0])]
            fresh = [q for q in pool if q[1][0] not in r["used"]]
            if len(fresh) < o["n"]:                                      # all seen: from the beginning
                mine = {q[1][0] for q in pool}
                r["used"], fresh = [u for u in r["used"] if u not in mine], pool
            qs = []
            for c, t, opts in rng.sample(fresh, o["n"]):
                order = rng.sample(range(4), 4)
                qs.append({"c": c, "t": list(t), "o": [list(opts[j]) for j in order], "a": order.index(0)})
                r["used"].append(t[0])
            g = {"stage": "ready", "qs": qs, "i": -1, "pick": [None] * N, "score": [0] * N, "ok": [0] * N, "gain": [0] * N, "t0": now, "win": None, "why": None}
        else:
            words = D.WORDS[o["lang"]]
            fresh = [w for w in words if w not in r["used"]]
            if not fresh:
                r["used"], fresh = [u for u in r["used"] if u not in words], words
            w = rng.choice(fresh)
            r["used"].append(w)
            g = {"stage": "ready", "word": norm(w, o["lang"]), "show": w, "lang": o["lang"], "rows": [[] for _ in range(N)], "fin": [None] * N, "rank": [], "t0": now, "win": None, "why": None}
        r["used"] = r["used"][-600:]
        g["live"] = [s for s, p in enumerate(r["seats"]) if p]            # the house asks: who is in a game and may not open another table
        r["g"], r["phase"], r["until"] = g, "play", now + READY
        _bump(r)

    def _ask(r, now):
        g = r["g"]
        g.update(i=g["i"] + 1, stage="ask", pick=[None] * N, gain=[0] * N, t0=now)
        r["until"] = now + r["opts"]["secs"]
        _bump(r)

    def _show(r, now):
        g = r["g"]
        a = g["qs"][g["i"]]["a"]
        for s, p in enumerate(g["pick"]):
            if p and p[0] == a:
                g["gain"][s] = 100 + round(100 * min(1., max(0., p[1])))
                g["score"][s] += g["gain"][s]
                g["ok"][s] += 1
        g["stage"], r["until"] = "show", now + SHOW
        _bump(r)

    def _end(r, now, why="done"):
        g = r["g"]
        if quiz:
            sat = [s for s, p in enumerate(r["seats"]) if p]
            top = max([g["score"][s] for s in sat] or [0])
            g["win"] = [s for s in sat if g["score"][s] == top] if top > 0 else []
        else:
            g["win"] = g["rank"][:1]
        g["stage"], g["why"] = "end", why
        r["phase"], r["until"], r["ts"] = "over", None, now
        _bump(r)

    def _go_on(r, now):
        """after an answer, a try or somebody leaving: is this step finished?"""
        g, on = r["g"], here(r)
        if not any(p and not p["gone"] for p in r["seats"]):
            return _end(r, now, "left")
        if quiz:
            if g["stage"] == "ask" and on and all(g["pick"][s] for s in on):
                _show(r, now)
        elif g["stage"] == "go":
            # who still looks for the word. Somebody who is away (another app, a call) keeps the tries: the others wait K.LOST for
            # him, not longer; if nobody is here at all, nobody waits and the clock decides
            live = [p for s, p in enumerate(r["seats"]) if p and not p["gone"] and not g["fin"][s]]
            if not live or on and not any(now - p["seen"] <= K.LOST for p in live):
                _end(r, now)

    def abort(r, now):
        if r["g"] is None:
            r["phase"], r["until"] = "lobby", None
        else:
            _end(r, now, "cut")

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
                out += [dict({"do": "opts", "cur": {k: r["opts"][k] for k in OPTS[kind]}}, **{k: list(v) for k, v in OPTS[kind].items()}), dict(do="kick", **rest), dict(do="host", **rest)]
                n = sum(p is not None for p in r["seats"])
                if n:
                    out.append({"do": "start", "n": n})
            return out
        if ph == "over":
            return out + [{"do": "again"}] * (host or s is not None)
        if s is not None:
            if quiz and g["stage"] == "ask" and g["pick"][s] is None:
                out.append({"do": "ans", "t": [0, 1, 2, 3], "q": g["i"]})
            if not quiz and g["stage"] == "go" and g["fin"][s] is None:
                out.append({"do": "guess", "n": len(g["rows"][s])})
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
            if type(t) is not int or t not in c["t"]:
                return "target"
            if do in ("kick", "host"):
                u = r["seats"][t]["uid"]
        if do == "ans":
            if type(a.get("q")) is int and a["q"] != g["i"]:
                return "target"                                          # meant for the question before
            g["pick"][s] = [t, (r["until"] - now) / r["opts"]["secs"]]
            _bump(r)
            _go_on(r, now)
            return None
        if do == "guess":
            w = norm(a.get("w"), g["lang"])
            if w is None or type(a.get("n")) is int and a["n"] != len(g["rows"][s]):
                return "target"
            col = colours(w, g["word"])
            g["rows"][s].append([w, col])
            if w == g["word"] or len(g["rows"][s]) >= TRIES:
                g["fin"][s] = {"ok": w == g["word"], "n": len(g["rows"][s]), "sec": round(now - g["t0"], 1)}
                if w == g["word"]:
                    g["rank"].append(s)
            _bump(r)
            _go_on(r, now)
            return None
        if do == "start":
            if not any(p and not p["gone"] and now - p["seen"] <= K.LOST for p in r["seats"]):
                return "few"
            _start(r, now, rng)
            return None
        if do == "opts":
            return set_opts(r, a.get("opts"))
        if do == "say":
            if not quiz and g and g["stage"] == "go" and s is not None and (g["fin"][s] or {}).get("ok") and isinstance(a.get("text"), str) \
                    and g["word"] in letters(a["text"], g["lang"]):
                return "secret"                                          # the others are still looking for it. Only who found it is
            return K._say(r, p, s, "all", a.get("text"), now)            # checked: otherwise the chat would test every guess
        if do == "leave":
            if r["host"] == uid:
                _pass_host(r)
            if s is None or r["phase"] == "lobby":
                _lift(r, uid)
            else:                                                        # the name and the points stay
                p.update(gone=True, on=False)
                if running(r):
                    if not quiz and g["fin"][s] is None:
                        g["fin"][s] = {"ok": False, "n": len(g["rows"][s]), "sec": round(now - g["t0"], 1), "left": True}
                    _go_on(r, now)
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
        late = now >= r["until"]
        if g["stage"] == "ready":
            if late and quiz:
                _ask(r, now)
            elif late:
                g["stage"], g["t0"], r["until"] = "go", now, now + r["opts"]["mins"] * 60
                _bump(r)
        elif g["stage"] == "ask":
            if late:
                _show(r, now)
            elif turned:
                _go_on(r, now)
        elif g["stage"] == "show":
            if late:
                (_ask if g["i"] + 1 < len(g["qs"]) else _end)(r, now)
        elif late:
            _end(r, now, "time")
        else:                                                            # every time: K.LOST passes without anybody turning
            _go_on(r, now)

    def shift(r, by, now):
        """the server was away: every clock goes on with the time that was left"""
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
        v = {"code": r["code"], "host": r["host"], "chat": r["chat"], "opts": {k: r["opts"][k] for k in OPTS[kind]}, "phase": r["phase"], "day": 0, "night": 0,
             "until": r["until"] and round(r["until"], 3), "seats": seats, "watch": [{"uid": p["uid"], "name": p["name"], "on": p["on"]} for p in r["watch"]], "log": []}
        if not g:
            return v
        over = r["phase"] == "over"
        if quiz:
            x = {"stage": g["stage"], "i": g["i"], "n": len(g["qs"]), "score": g["score"], "ok": g["ok"], "t0": round(g["t0"], 3), "secs": r["opts"]["secs"], "done": [bool(p) for p in g["pick"]]}
            if g["i"] >= 0:
                q = g["qs"][g["i"]]
                x["q"] = {"c": q["c"], "t": q["t"], "o": q["o"]}
                if g["stage"] != "ask":
                    x.update(right=q["a"], pick=[p and p[0] for p in g["pick"]], gain=g["gain"])
        else:
            x = {"stage": g["stage"], "lang": g["lang"], "t0": round(g["t0"], 3), "grid": [[c for _, c in rows] for rows in g["rows"]], "fin": g["fin"], "rank": g["rank"]}
            if over:
                x.update(word=g["show"], full=[[w for w, _ in rows] for rows in g["rows"]])
        if over:
            x.update(win=g["win"], why=g["why"])
        v["g"] = x
        return v

    def view(r, uid, now, pub=None, since=0):
        if person(r, uid) is None:
            return None
        me, g = seat_of(r, uid), r["g"]
        my = None
        if g and me is not None:
            my = {"pick": g["pick"][me] and g["pick"][me][0]} if quiz else {"rows": g["rows"][me]}
        return dict(pub or public(r), ver=version(r, uid), now=round(now, 3), me=me, links=links(r, uid), mine={"alive": me is not None, "can": can(r, uid)}, my=my,
                    say=[{"i": m["i"], "ch": "all", "s": m["s"], "uid": m["uid"], "name": m["name"], "x": m["x"], "at": m["at"]} for m in r["say"]["all"] if m["at"] > since])

    def links(r, uid):
        """no voice at this table"""
        return {"talk": [], "next": [], "all": [], "room": "none"}

    for k, f in (("new_room", new_room), ("set_opts", set_opts), ("act", act), ("tick", tick), ("shift", shift), ("abort", abort), ("public", public), ("view", view), ("links", links), ("can", can)):
        setattr(K, k, f)
    K._friends = lambda r, s, ch: None
    K.may_connect = lambda r, a, b: False

    def install(app, W, path=None):
        """routes, restart and shutdown; W is the globals dict of web.py. Returns the Store"""
        st = K.Store(W, path or os.path.join(os.path.dirname(os.path.abspath(W.get("__file__") or __file__)), "data", "w%s.json" % kind))
        for verb, name in (("POST", "new"), ("POST", "join"), ("GET", "rooms"), ("GET", "state"), ("POST", "act")):
            app.router.add_route(verb, "/wk/api/s/%s/%s" % (ROUTE[kind], name), st.handler(name))
        app.on_startup.append(st.open)
        app.on_shutdown.append(st.close)
        atexit.register(st.bye)
        return st
    return types.SimpleNamespace(K=K, install=install, new_room=new_room, act=act, tick=tick, view=view, public=public, can=can, shift=shift, join=join, touch=touch, kind=kind, N=N)
