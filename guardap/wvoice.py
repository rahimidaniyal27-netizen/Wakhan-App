"""wvoice — voice room of a group (8 numbered seats) and the call inside a private chat, for the light mini app.

The sound goes from phone to phone (WebRTC); this module only keeps who sits where, carries the signals and lets the bot ring.
Rooms live in memory: after a restart the phones come back by themselves and take their old seats.
install(app, W): W = globals of web.py plus _mini_user, _mini_pic, _mini_cov, _mini_lang (set by wmini)."""
import asyncio
import collections
import json
import logging
import re
import time

from aiohttp import web

log = logging.getLogger("wakhan")
SEATS = 8
GONE = 60            # a phone that was not heard of for so long loses its seat
RING = 60            # so long a call waits for an answer
WAIT = 20            # a question of the page waits at most so long for news
OUT = 600            # somebody put out by an admin stays out
SIGS, SIG_MAX = 300, 65536
HITS = 600           # requests per minute and person (eight people exchange many addresses at the start)
RANK = {"developer": 5, "assistant": 4, "owner": 3, "senior": 2, "admin": 1}
TX = {"ring": {"fa": "<b>{n}</b> با تو تماس گرفت", "ps": "<b>{n}</b> تاسو ته زنګ وهلی", "en": "<b>{n}</b> is calling you"},
      "go": {"fa": "جواب دادن", "ps": "ځواب ورکول", "en": "Answer"},
      "missed": {"fa": "تماس بی‌جواب از <b>{n}</b>", "ps": "د <b>{n}</b> بې ځوابه زنګ", "en": "Missed call from <b>{n}</b>"},
      "back": {"fa": "باز کردن چت", "ps": "چټ خلاصول", "en": "Open the chat"},
      "open": {"fa": "<b>اتاق صوتی گروپ باز است</b>\n{n} دعوتتان کرد · حالا {k} نفر داخل است", "ps": "<b>د ګروپ غږیزه خونه خلاصه ده</b>\n{n} تاسو رابللي یاست · اوس {k} کسان دننه دي",
               "en": "<b>The group voice room is open</b>\n{n} invites you · {k} inside now"},
      "in": {"fa": "ورود به اتاق صوتی", "ps": "غږیزې خونې ته ننوتل", "en": "Join the voice room"}}


class Err(Exception):
    """an answer the page has words for"""


def tx(key, lang, **kw):
    d = TX[key]
    return (d.get(lang) or d["fa"]).format(**kw)


def clean(name):
    return re.sub(r"[<>&]", "", str(name or ""))[:40].strip() or "?"


class Voice:
    def __init__(self, W):
        self.W, self.clock = W, time.monotonic
        self.rooms, self.where = {}, {}          # key -> room, uid -> key
        self.yes, self.hits = {}, {}             # (key, uid) -> until when Telegram's yes counts
        self.jobs, self.closing = set(), False

    # ---- who may ----
    async def may(self, key, uid):
        """is this person a member of the group / of the private chat?"""
        B = self.W["B"]
        if key[0] == "p":
            return bool(B.pc_is(key[2:], uid))
        cid, now = int(key[2:]), self.clock()
        if self.yes.get((key, uid), 0) > now:
            return True
        with B.db() as c:
            if not c.execute("select 1 from groups where chat_id=?", (cid,)).fetchone():
                return False
        cov = self.W.get("_mini_cov")
        if cov and not cov(cid):
            return False
        ok = bool(await self.W["v_member"](cid, uid))
        if ok:
            self.yes[key, uid] = now + 60
        return ok

    async def rank(self, key, uid):
        """0 = an ordinary member; only groups have people with rights"""
        if key[0] != "g":
            return 0
        try:
            import wpanel
            return RANK.get(await wpanel.role_of(self.bot(), int(key[2:]), uid), 0)
        except Exception as e:
            log.info("voice: role %s", type(e).__name__)
            return 0

    # ---- rooms ----
    def new(self, key):
        n = SEATS
        if key[0] == "p":
            n = max(2, min(SEATS, int(getattr(self.W["B"], "PC_MAX", SEATS) or SEATS)))
        return {"key": key, "seats": [0] * n, "p": {}, "v": 1, "t0": self.clock(), "ev": asyncio.Event(), "out": {}, "hush": {}, "old": {}, "rang": {}, "note": None, "told": -1e9, "n": 0, "two": False}

    def bump(self, r):
        r["v"] += 1
        ev, r["ev"] = r["ev"], asyncio.Event()
        ev.set()

    def drop(self, uid, why=""):
        """this person leaves the room it is in; the last one closes it"""
        r = self.rooms.get(self.where.pop(uid, None))
        if not r or uid not in r["p"]:
            return
        p = r["p"].pop(uid)
        r["old"][uid] = p["seat"]
        r["seats"][p["seat"]] = 0
        p["end"] = why or "left"
        self.bump(r)
        if not r["p"]:
            self.rooms.pop(r["key"], None)
            self.spawn(self.tidy(r))

    def sweep(self):
        now = self.clock()
        for r in list(self.rooms.values()):
            for uid, p in list(r["p"].items()):
                if now - p["seen"] > GONE and not p["open"]:
                    self.drop(uid, "lost")
        for k in [k for k, t in self.yes.items() if t < now]:
            del self.yes[k]

    def spawn(self, job):
        if self.closing:
            job.close()
            return
        t = asyncio.get_running_loop().create_task(job)
        self.jobs.add(t)
        t.add_done_callback(self.jobs.discard)

    def mine(self, uid, d):
        """the room this phone sits in; another phone of the same person that came later has taken the seat"""
        key = str(d.get("room") or "")
        r = self.rooms.get(key)
        if not r or uid not in r["p"]:
            raise Err("gone")
        p = r["p"][uid]
        if p["sid"] != str(d.get("sid") or ""):
            raise Err("moved")
        return r, p

    def shown(self, r, uid):
        pic, now = self.W.get("_mini_pic"), self.clock()
        out = {}
        for u, p in r["p"].items():
            try:
                q = pic(u) if pic else ""
            except Exception:
                q = ""
            out[u] = {"n": p["name"], "pic": q or "", "mic": 1 if p["mic"] and u not in r["hush"] else 0, "h": 1 if u in r["hush"] else 0, "sid": p["sid"][:8], "seat": p["seat"]}
        return {"room": r["key"], "seats": list(r["seats"]), "p": out, "t": int(now - r["t0"]), "me": uid, "boss": r["p"][uid]["rank"], "title": r.get("title", ""), "photo": r.get("photo", ""), "all": r.get("all", 0),
                "two": 1 if r["two"] else 0}

    # ---- the bot ----
    def link(self, key):
        """the button into this room; the address of a private chat is known, the one of a group is made from it"""
        try:
            a = self.W["B"].pc_link(key[2:] if key[0] == "p" else "0" * 12)
        except Exception:
            return None
        m = re.fullmatch(r"(https://t\.me/[^?]+\?startapp=)p[0-9a-f]{12}", a or "")
        if not m:
            return None
        return a + "c" if key[0] == "p" else m[1] + "v_m%d" % abs(int(key[2:]))

    def bot(self):
        import wpanel
        return wpanel.APP.get("BOT") or getattr(self.W["B"], "BOT", None)

    def keys(self, text, url):
        B = self.W["B"]
        return B.KM(inline_keyboard=[[B.btn(text, style="success", url=url)]])

    async def ring(self, r, by, name):
        """a call begins: the bot writes to everybody of this chat who is not in it"""
        B, rid = self.W["B"], r["key"][2:]
        room, url = B.pc_room(rid), self.link(r["key"])
        if not room or not url:
            return 0
        n = 0
        for x in room["mem"]:
            uid = x["uid"]
            if uid == by or uid in r["p"] or self.clock() - r["rang"].get(uid, (-1e9,))[0] < RING:
                continue
            lg = B.ulang(uid) or "fa"
            r["rang"][uid] = (self.clock(), 0, name)
            try:
                m = await self.bot().send_message(uid, tx("ring", lg, n=clean(name)), reply_markup=self.keys(tx("go", lg), url))
                r["rang"][uid] = (self.clock(), m.message_id, name)
                n += 1
                if uid in r["p"]:
                    await self.answered(r, uid)
            except Exception:
                pass                                  # never started the bot, or blocked it
        return n

    async def answered(self, r, uid):
        t = r["rang"].pop(uid, None)
        if t and t[1]:
            try:
                await self.bot().delete_message(uid, t[1])
            except Exception:
                pass

    async def tidy(self, r):
        """the room is empty: what the bot wrote about it is put right"""
        B = self.W["B"]
        for uid, (_t, mid, name) in list(r["rang"].items()):
            if not mid:
                continue
            lg = B.ulang(uid) or "fa"
            try:
                await self.bot().edit_message_text(tx("missed", lg, n=clean(name)), chat_id=uid, message_id=mid, reply_markup=self.keys(tx("back", lg), B.pc_link(r["key"][2:])))
            except Exception:
                pass
        if r["note"]:
            try:
                await self.bot().delete_message(int(r["key"][2:]), r["note"])
            except Exception:
                pass

    # ---- what the page asks ----
    async def do_rooms(self, uid, u, d):
        """the groups this person is known in, the open rooms first"""
        B, ids = self.W["B"], []
        with B.db() as c:
            for q in ("select chat_id from admins where user_id=?", "select chat_id from wk_seen where user_id=? order by ts desc limit 60", "select distinct chat_id from wk_stat_user where user_id=? limit 60"):
                try:
                    ids += [int(x[0]) for x in c.execute(q, (uid,))]
                except Exception:
                    pass
            have = {int(x[0]): x[1] for x in c.execute("select chat_id, title from groups")}
        cov, out = self.W.get("_mini_cov"), []
        for cid in dict.fromkeys(ids):
            if cid in have and (not cov or cov(cid)):
                r = self.rooms.get("g:%d" % cid)
                out.append({"id": cid, "title": have[cid] or str(cid), "n": len(r["p"]) if r else 0, "photo": self.photo(cid)})
        out.sort(key=lambda x: -x["n"])
        key = self.where.get(uid)
        return {"list": out[:40], "mine": key if key in self.rooms else ""}

    def photo(self, cid):
        try:
            import wmini
            return wmini._photo_url(cid) or ""
        except Exception:
            return ""

    async def do_join(self, uid, u, d):
        key, sid = str(d.get("room") or ""), str(d.get("sid") or "")
        if not re.fullmatch(r"g:-\d{5,20}|p:[0-9a-f]{12}", key) or not re.fullmatch(r"[A-Za-z0-9]{8,24}", sid):
            raise Err("bad")
        r = self.rooms.get(key)
        if r and r["out"].get(uid, 0) > self.clock():
            raise Err("out")
        if not await self.may(key, uid):
            raise Err("member")
        rank = await self.rank(key, uid)
        self.sweep()
        r = self.rooms.get(key)                       # both questions took time
        name = ((u.get("first_name") or "") + " " + (u.get("last_name") or "")).strip() or u.get("username") or str(uid)
        old = r["p"].get(uid) if r else None
        if not old:
            if r and 0 not in r["seats"]:
                raise Err("full")
            self.drop(uid)
            r = self.rooms.get(key)
            first = r is None
            if first:
                r = self.rooms[key] = self.new(key)
                B = self.W["B"]
                if key[0] == "g":
                    g = B.group(int(key[2:]))
                    r["title"], r["photo"] = (g["title"] if g else "") or "", self.photo(int(key[2:]))
                else:
                    r["all"] = len((B.pc_room(key[2:]) or {}).get("mem", []))
            free = [i for i, x in enumerate(r["seats"]) if not x]
            want = d.get("seat")
            seat = want if isinstance(want, int) and want in free else r["old"].get(uid)
            if seat not in free:
                seat = free[0]
            r["seats"][seat] = uid
            r["p"][uid] = {"seat": seat, "mic": False}
            self.where[uid] = key
            if key[0] == "p":
                if first:
                    self.spawn(self.ring(r, uid, name))
                else:
                    self.spawn(self.answered(r, uid))
        p = r["p"][uid]
        p.update(sid=sid, name=clean(name), rank=rank, seen=self.clock(), sig=collections.deque(maxlen=SIGS), open=0, mic=bool(d.get("mic")) and uid not in r["hush"])
        r["two"] = r["two"] or len(r["p"]) > 1
        self.bump(r)
        ice = self.W["ice_servers"](uid)
        return {"ice": ice, "v": r["v"], "view": self.shown(r, uid), "s": r["n"]}

    async def do_state(self, uid, u, d):
        """waits for news: somebody came or went, a microphone, a signal for me"""
        r, p = self.mine(uid, d)
        try:
            v, s = int(d.get("v") or 0), int(d.get("s") or 0)
        except ValueError:
            raise Err("bad")
        end = self.clock() + WAIT
        p["open"] += 1
        try:
            while not self.closing:
                p["seen"] = self.clock()
                if p.get("end"):
                    break
                if p["sid"] != str(d.get("sid")):
                    raise Err("moved")
                sig = [x for x in p["sig"] if x["id"] > s]
                if sig or r["v"] != v or self.clock() >= end:
                    break
                try:
                    await asyncio.wait_for(r["ev"].wait(), min(5, max(.05, end - self.clock())))
                except asyncio.TimeoutError:
                    self.sweep()
            else:
                sig = []
        finally:
            p["open"] -= 1
            p["seen"] = self.clock()
        if p.get("end"):
            raise Err("out" if p["end"] == "out" else "gone")
        if not await self.may(r["key"], uid):         # left the group or the chat meanwhile
            self.drop(uid, "member")
            raise Err("member")
        return {"v": r["v"], "view": self.shown(r, uid) if r["v"] != v else None, "sig": sig, "s": sig[-1]["id"] if sig else s}

    async def do_mic(self, uid, u, d):
        r, p = self.mine(uid, d)
        on = bool(d.get("on"))
        if on and uid in r["hush"]:
            raise Err("hush")
        if p["mic"] != on:
            p["mic"] = on
            self.bump(r)
        return {}

    async def do_seat(self, uid, u, d):
        r, p = self.mine(uid, d)
        n = d.get("n")
        if not isinstance(n, int) or not 0 <= n < len(r["seats"]):
            raise Err("bad")
        if r["seats"][n] == uid:
            return {}
        if r["seats"][n]:
            raise Err("taken")
        r["seats"][p["seat"]], r["seats"][n], p["seat"] = 0, uid, n
        self.bump(r)
        return {}

    async def do_sig(self, uid, u, d):
        r, _p = self.mine(uid, d)
        to, kind, data = d.get("to"), d.get("type"), d.get("data")
        if kind not in ("offer", "answer", "ice", "bye") or not isinstance(data, dict) or not isinstance(to, int):
            raise Err("bad")
        if to not in r["p"] or to == uid:
            raise Err("gone")
        r["n"] += 1
        r["p"][to]["sig"].append({"id": r["n"], "from": uid, "type": kind, "data": data})
        ev, r["ev"] = r["ev"], asyncio.Event()
        ev.set()
        return {}

    async def do_leave(self, uid, u, d):
        try:
            self.mine(uid, d)
        except Err:
            return {}
        self.drop(uid)
        return {}

    async def do_admin(self, uid, u, d):
        """an admin of the group closes the microphone of somebody, opens it again or puts them out (10 minutes)"""
        r, p = self.mine(uid, d)
        to, what = d.get("to"), d.get("do")
        if to not in r["p"] or to == uid:
            raise Err("gone")
        a, b = await self.rank(r["key"], uid), await self.rank(r["key"], to)
        if not a or a <= b:
            raise Err("right")
        if to not in r["p"]:
            raise Err("gone")
        if what == "hush":
            r["hush"][to] = 1
            r["p"][to]["mic"] = False
        elif what == "free":
            r["hush"].pop(to, None)
        elif what == "out":
            r["out"][to] = self.clock() + OUT
            self.drop(to, "out")
            return {}
        else:
            raise Err("bad")
        self.bump(r)
        return {}

    async def do_call(self, uid, u, d):
        """invite: in a private chat the bot rings again; in a group it writes one line with a button (once in 10 minutes)"""
        r, p = self.mine(uid, d)
        if r["key"][0] == "p":
            n = await self.ring(r, uid, p["name"])
            if not n:
                raise Err("rang")
            return {"n": n}
        if self.clock() - r["told"] < OUT:
            raise Err("told")
        url, B = self.link(r["key"]), self.W["B"]
        if not url:
            raise Err("bad")
        r["told"], cid = self.clock(), int(r["key"][2:])
        g = B.group(cid)
        lg = (g["lang"] if g else "") or "fa"
        try:
            old, m = r["note"], await self.bot().send_message(cid, tx("open", lg, n=clean(p["name"]), k=len(r["p"])), reply_markup=self.keys(tx("in", lg), url))
            r["note"] = m.message_id
            if old:
                await self.bot().delete_message(cid, old)
        except Exception as e:
            if r["note"] is None:
                r["told"] = -1e9
                log.info("voice: note %s %s", type(e).__name__, str(e)[:80])
                raise Err("note")
        if r["key"] not in self.rooms:                # everybody left while Telegram was asked
            self.spawn(self.tidy(r))
        return {}

    # ---- web ----
    def handler(self, name):
        job = getattr(self, "do_" + name)

        async def run(req):
            u = await self.W["_mini_user"](req)
            uid, now = int(u["id"]), self.clock()
            q = self.hits.setdefault(uid, collections.deque())
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= HITS:
                return self.J({"ok": False, "err": "slow"}, 429)
            q.append(now)
            if len(self.hits) > 5000:
                self.hits = {k: x for k, x in self.hits.items() if x and now - x[-1] < 60}
            if req.method == "GET":
                d = dict(req.query)
            else:
                raw = await req.read() if (req.content_length or 0) <= SIG_MAX + 4096 else None
                if raw is None or len(raw) > SIG_MAX + 4096:
                    return self.J({"ok": False, "err": "bad"}, 413)
                try:
                    d = json.loads(raw or b"{}")
                except ValueError:
                    d = None
            if not isinstance(d, dict):
                return self.J({"ok": False, "err": "bad"}, 400)
            try:
                return self.J({"ok": True, **await job(uid, u, d)})
            except Err as e:
                return self.J({"ok": False, "err": str(e)})
        return run

    def J(self, o, status=200):
        return web.Response(text=json.dumps(o, ensure_ascii=False), content_type="application/json", status=status, headers={"Cache-Control": "no-store"})

    async def close(self, app=None):
        self.closing = True
        for r in self.rooms.values():
            r["ev"].set()

    def count(self, key):
        r = self.rooms.get(key)
        return len(r["p"]) if r else 0


V = None


def install(app, W):
    global V
    V = Voice(W)
    for verb, name in (("GET", "rooms"), ("GET", "state"), ("POST", "join"), ("POST", "mic"), ("POST", "seat"), ("POST", "sig"), ("POST", "leave"), ("POST", "admin"), ("POST", "call")):
        app.router.add_route(verb, "/wk/api/s/vc/" + name, V.handler(name))
    app.on_shutdown.append(V.close)
    return V
