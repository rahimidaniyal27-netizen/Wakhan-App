"""wludo — the Wakhan app's own ludo inside the guard mini app.
Engine, match service and page are the app's files (folder wkludo/, page folder wkgames/ludo/); this module is only the adapter:
people and pictures come from Telegram, the sign-in from the mini app, the app's WebSocket travels as long polls (the proxy in front
passes none). Own database data/wkludo.db: nothing of the bot's data is read except names and in which guarded groups somebody writes."""
import asyncio, copy, json, logging, marshal, os, re, secrets, sqlite3, time
from types import SimpleNamespace
from aiohttp import web
from wkludo import service as _svc
from wkludo.common import GameError, require

log = logging.getLogger("wk.ludo")
HERE = os.path.dirname(os.path.abspath(__file__))
BASE, FILES = "/wk/api/s/lg", os.path.join(HERE, "wkgames")
W, B, G = {}, None, None
SOCKS, HITS, NAMES, TOLD = {}, {}, {}, {}
MEMBER, VER, CHECK, JOINED = {}, {}, {}, {}      # (group, person) -> (time, yes/no) · person -> (time, groups) · running checks · person -> {group: time} by a group's button
POLL, GONE, OUT_MAX = 20, 14, 400        # seconds one poll waits, seconds without a poll until the person counts as gone, kept messages
BODY, ONE, KEEP = 200_000, 20_000, 1_500_000        # bytes: one request, one message of a phone, everything that waits for one phone


# ---------------------------------------------------------------- the app's socket, carried by polls
class Sock:
    """what the service sees instead of aiohttp's WebSocketResponse"""
    def __init__(self, *a, **k):
        self.closed, self.code, self.inq, self.out, self.n, self.ev = False, None, asyncio.Queue(), [], 0, asyncio.Event()
        self.seen, self.polling, self.sid, self.uid, self.size = time.time(), 0, secrets.token_hex(16), 0, 0

    async def prepare(self, req):
        req.ready(self)

    def __aiter__(self):
        return self

    async def __anext__(self):
        m = None if self.closed else await self.inq.get()
        if m is None:
            raise StopAsyncIteration
        return m

    async def send_json(self, v):
        if self.closed:
            raise ConnectionError("closed")
        self.n += 1
        self.out.append((self.n, v))
        self.size += len(json.dumps(v)) if v.get("type") == "voice" else 4000
        if len(self.out) > OUT_MAX or self.size > KEEP:      # nobody fetched for a long time: start again with a fresh state
            await self.close(code=1013)
        self.ev.set()

    async def close(self, code=1000, message=b""):
        if not self.closed:
            self.closed, self.code = True, code
            self.inq.put_nowait(None)
            self.ev.set()

    def feed(self, m):
        d = json.dumps(m)
        if not self.closed and self.inq.qsize() < 600 and len(d) <= ONE:
            self.inq.put_nowait(SimpleNamespace(type=web.WSMsgType.TEXT, data=d))


class _Web:
    """aiohttp.web for the service, with our Sock in place of the WebSocket"""
    WebSocketResponse = Sock

    def __getattr__(self, n):
        return getattr(web, n)


_svc.web = _Web()


def _copy(x):
    """the service copies a whole match many times a second (deepcopy was half of its cost); a match is plain JSON data, which marshal copies in C"""
    try:
        return marshal.loads(marshal.dumps(x))
    except ValueError:
        return copy.deepcopy(x)


_svc.copy = SimpleNamespace(deepcopy=_copy)


async def sock_post(req):
    uid = req["u"]["id"]
    try:
        b = await req.clone(client_max_size=BODY).json()
    except ValueError:
        b = None
    if not isinstance(b, dict):
        return J(dict(ok=False, err="bad_request"), 400)
    if b.get("ticket"):
        got = asyncio.get_running_loop().create_future()
        fake = SimpleNamespace(query={"ticket": str(b["ticket"])}, ready=lambda s: got.done() or got.set_result(s))
        task = asyncio.create_task(G.websocket(fake))
        await asyncio.wait({task, got}, return_when=asyncio.FIRST_COMPLETED, timeout=10)
        if not got.done():
            r = task.result() if task.done() and not task.cancelled() and not task.exception() else None
            task.cancel()
            return J(dict(ok=False, err="another_device" if r is not None and r.status == 409 else "auth"))
        s = got.result()
        s.uid, s.task = uid, task
        SOCKS[s.sid] = s
        for x in sorted((x for x in SOCKS.values() if x.uid == uid), key=lambda x: x.seen)[:-3]:      # nobody needs more than three lines
            SOCKS.pop(x.sid, None)
            await x.close(code=4000)
        return J(dict(ok=True, sid=s.sid))
    s = SOCKS.get(str(b.get("sid")))
    if not s or s.uid != uid:
        return J(dict(ok=False, err="gone"))
    s.seen = time.time()
    if b.get("close"):
        await s.close()
        SOCKS.pop(s.sid, None)
        return J(dict(ok=True))
    for m in (b.get("send") or [])[:60]:
        if isinstance(m, dict):
            s.feed(m)
    return J(dict(ok=True))


async def sock_get(req):
    s = SOCKS.get(req.query.get("sid", ""))
    if not s or s.uid != req["u"]["id"]:
        return J(dict(ok=False, err="gone"))
    try:
        a, w = int(req.query.get("a") or 0), min(POLL, max(2, int(req.query.get("w") or POLL)))
    except ValueError:
        a, w = 0, POLL
    s.out = [x for x in s.out if x[0] > a]
    if not s.out:
        s.size = 0
    s.polling += 1
    s.seen = time.time()
    try:
        if not s.out and not s.closed:
            s.ev.clear()
            try:
                await asyncio.wait_for(s.ev.wait(), w)
            except asyncio.TimeoutError:
                pass
            if s.out and not s.closed:
                await asyncio.sleep(.02)             # what belongs together travels together
    finally:
        s.polling -= 1
        s.seen = time.time()
    if s.closed:
        SOCKS.pop(s.sid, None)
    return J(dict(ok=True, m=s.out[:120], closed=s.closed, code=s.code))


async def _sweep():
    while True:
        await asyncio.sleep(3)
        now = time.time()
        for sid, s in list(SOCKS.items()):
            if s.closed or (not s.polling and now - s.seen > GONE):
                SOCKS.pop(sid, None)
                try:
                    await s.close(code=4000)
                except Exception:
                    pass
        for d, keep, at in ((HITS, 120, lambda v: v[-1]), (TOLD, 3600, lambda v: v[-1]), (MEMBER, 1200, lambda v: v[0]), (VER, 7200, lambda v: v[0]), (JOINED, 3600, lambda v: max(v.values()))):
            for k in [k for k, v in d.items() if now - at(v) > keep]:
                d.pop(k, None)


# ---------------------------------------------------------------- people
def J(v, status=200):
    return web.json_response(v, status=status, dumps=lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")))


def auth(fn):
    async def run(req):
        who = W.get("_mini_user")
        u = await who(req) if who else W["check_init"](req.headers.get("X-Init-Data", ""))
        if not u:
            raise web.HTTPUnauthorized(text="init")
        uid, now = int(u["id"]), time.time()
        q = [x for x in HITS.get(uid, []) if now - x < 60]
        if len(q) >= 500:
            return J(dict(ok=False, err="slow_down"), 429)
        q.append(now)
        HITS[uid] = q
        know(uid, ((u.get("first_name") or "") + " " + (u.get("last_name") or "")).strip())
        await ensure(uid)
        req["u"] = {"id": uid}
        return await fn(req)
    return run


def know(uid, name):
    name = re.sub(r"[<>&\x00-\x1f\u202a-\u202e\u2066-\u2069]", "", name or "")[:40].strip()
    if NAMES.get(uid) == name and uid in NAMES:
        return
    with G.db:
        G.db.execute("INSERT OR IGNORE INTO wka_accounts VALUES(?,1,0)", (uid,))
        if name or uid not in NAMES:
            G.db.execute("INSERT INTO users VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET name=CASE WHEN excluded.name='' THEN users.name ELSE excluded.name END", (uid, name))
    NAMES[uid] = name
    if len(NAMES) > 20000:
        NAMES.clear()


async def member(cid, uid):
    """is this person in the group right now?  Telegram is asked; a yes is kept for ten minutes, a no for one"""
    t, ok = MEMBER.get((cid, uid), (0, False))
    if time.time() - t < (600 if ok else 60):
        return ok
    try:
        ok = bool(await W["v_member"](cid, uid))
    except Exception:
        ok = False
    if len(MEMBER) > 20000:
        MEMBER.clear()
    MEMBER[(cid, uid)] = (time.time(), ok)
    return ok


def guarded(cid):
    """a group of this bot, and the bot is still in it"""
    try:
        with B.db() as c:
            there = c.execute("select 1 from groups where chat_id=?", (cid,)).fetchone()
        return bool(there) and bool(W["_mini_cov"](cid) if W.get("_mini_cov") else True)
    except Exception:
        return False


async def verify(uid):
    """the groups that count for rooms and friends: guarded ones in which this person writes AND still is (who left or was banned no longer counts)"""
    ids = []
    try:
        with B.db() as c:
            ids = [int(r[0]) for r in c.execute("select g.chat_id from groups g cross join xp x on x.chat_id=g.chat_id and x.user_id=? order by x.msgs desc limit 12", (uid,))]
    except Exception as e:
        log.warning("groups: %s", type(e).__name__)
    ids = [c for c in ids if guarded(c)]
    ok = await asyncio.gather(*(member(c, uid) for c in ids))
    if len(VER) > 5000:
        VER.clear()
    VER[uid] = (time.time(), {c for c, y in zip(ids, ok) if y})


async def ensure(uid):
    """the first request of a person waits for the check, later ones let it run beside them"""
    v = VER.get(uid)
    if v and time.time() - v[0] < 600:
        return
    t = CHECK.get(uid)
    if not t:
        t = CHECK[uid] = asyncio.create_task(verify(uid))
        t.add_done_callback(lambda _: CHECK.pop(uid, None))
    if not v:
        await asyncio.wait({t}, timeout=4)


def groups_of(uid):
    now, v = time.time(), VER.get(uid)
    return (v[1] if v else set()) | {c for c, t in JOINED.get(uid, {}).items() if now - t < 3600}


def title_of(cid):
    try:
        with B.db() as c:
            r = c.execute("select title from groups where chat_id=?", (cid,)).fetchone()
        return str(r[0] or "") if r else ""
    except Exception:
        return ""


def picture(uid):
    f = W.get("_mini_pic")
    try:
        return (f(uid) if f else "") or None
    except Exception:
        return None


# ---------------------------------------------------------------- the app's service with the guard's people
class Guard(_svc.Games):
    _quick = None

    def features(self):
        return dict(super().features(), coins=False, chips=False, wallet=False)

    def req_begin(self, request):
        super().req_begin(request)
        self.ctx = {}                                # device and address marks belong to coin games only: nothing is stored here

    def shared(self, a, b):
        return a == b or bool(groups_of(a) & groups_of(b))

    def blocked(self, a, b):
        return super().blocked(a, b) or (self._quick is not None and not self.shared(a, b))

    def origin(self, code, uid, required=False):
        if not code:
            return None
        ok = bool(re.fullmatch(r"-\d{5,20}", str(code))) and int(code) in groups_of(uid)
        if required:
            require(ok, "salon_forbidden")
        return dict(code=str(code), name=title_of(int(code))[:80]) if ok else None

    def profile(self, uid, viewer):
        p = super().profile(uid, viewer)
        p["avatar"] = picture(uid)
        return p

    def lobbies(self, uid, game=None):
        """open rooms only of people from my own groups: strangers do not meet here"""
        mine = groups_of(uid)
        return [v for v in super().lobbies(uid, game) if (v.get("origin") and int(v["origin"]["code"]) in mine) or any(self.shared(uid, m["id"]) for m in v["members"])]

    async def quick(self, uid, b):
        self._quick = uid                            # nothing inside quick() waits, so nobody else is judged by this
        try:
            return await super().quick(uid, b)
        finally:
            self._quick = None

    # friends = people I have a private chat with in the guard, or played with before
    def circle(self, uid):
        ids = []
        try:
            with B.db() as c:
                chats = c.execute("select b.uid, b.name from pcmem a join pchats p on p.id=a.id and p.closed=0 join pcmem b on b.id=a.id where a.uid=? and b.uid<>? order by p.ts desc limit 40", (uid, uid)).fetchall()
            for x, name in chats:
                know(int(x), name or "")
                ids.append(int(x))
        except Exception as e:
            log.warning("chats: %s", type(e).__name__)
        for (x,) in self.db.execute("SELECT DISTINCT b.uid FROM wkg_result_people a JOIN wkg_result_people b ON a.match_id=b.match_id WHERE a.uid=? AND b.uid<>? ORDER BY b.created DESC LIMIT 30", (uid, uid)):
            ids.append(x)
        return [x for i, x in enumerate(ids) if x != uid and x not in ids[:i] and not super(Guard, self).blocked(uid, x)][:30]

    def friend(self, a, b):
        return b in self.circle(a) or self.shared(a, b)

    def online(self, uid):
        c = self.connections.get(uid)
        t = (W.get("RATE") or {}).get(uid) or HITS.get(uid) or []
        return bool(c and not c["ws"].closed) or bool(t and time.time() - t[-1] < 150)

    def people(self, uid, inside=None):
        out = []
        for x in self.circle(uid):
            if inside and self.member(inside, x):
                continue
            try:
                self.account(x)
            except GameError:
                continue
            p = self.profile(x, uid)
            out.append(dict(id=x, name=p["name"], avatar=p["avatar"], online=self.online(x)))
        return dict(ok=True, items=sorted(out, key=lambda p: (not p["online"], p["name"])))

    async def action(self, uid, mid, b):
        """coming back to a room must not fail because somebody else came back in the same moment (both had read the same version)"""
        if isinstance(b.get("action"), dict) and b["action"].get("type") == "resume":
            b = dict(b, expected_version=self.load(mid)["version"])
        return await super().action(uid, mid, b)

    def invitees(self, l, uid):
        require(l["status"] == "waiting" and l["host"] == uid and self.member(l, uid), "host_only")
        return self.people(uid, l)

    async def invite(self, uid, mid, b):
        waits = lambda: {t for (t,) in self.db.execute("SELECT target FROM wkg_invites WHERE match_id=? AND state='pending' AND expires>?", (str(mid), self.clock()))}
        before = waits()
        r = await super().invite(uid, mid, b)
        near, now = set(self.circle(uid)), time.time()
        for t in (waits() - before) & near:           # a message only for a new invitation, and only to people one already knows from here
            told = [x for x in TOLD.get(t, []) if now - x < 3600]
            if len(told) >= 5 or told and now - told[-1] < 90:      # whoever invites: nobody gets more than one in 90 seconds and five in an hour
                continue
            TOLD[t] = told + [now]
            asyncio.create_task(tell(t, uid, self.link(uid, mid)["token"]))
        return r

    def heal(self):
        fresh = self.clock() - self.last_clean >= 3600
        super().heal()
        if fresh:
            old = self.clock() - 3 * 86400
            with self.db:
                for q in ("DELETE FROM wkg_matches WHERE status IN ('finished','cancelled') AND updated<?", "DELETE FROM wkg_actions WHERE created<?", "DELETE FROM wkg_invites WHERE created<?"):
                    self.db.execute(q, (old,))
                self.db.execute("DELETE FROM wkg_members WHERE match_id NOT IN (SELECT id FROM wkg_matches)")

    def routes(self, app):
        def add(method, path, op):
            async def endpoint(req):
                req.match_info["op"] = op
                return await self.dispatch(req)
            app.router.add_route(method, BASE + path, auth(endpoint))
        for method, path, fn in (("POST", "/sock", sock_post), ("GET", "/sock", sock_get), ("GET", "/people", people), ("GET", "/ice", ice), ("GET", "/group", group)):
            app.router.add_route(method, BASE + path, auth(fn))
        for x in (("GET", "/catalog", "catalog"), ("GET", "/history", "history"), ("GET", "/home", "home"), ("GET", "/lobbies", "lobbies"), ("GET", "/graves", "graves"), ("POST", "/create", "create"), ("POST", "/socket", "socket"),
                  ("POST", "/invites/{invite_id}", "reply"), ("POST", "/join_link", "join_link"), ("POST", "/quick", "quick"), ("GET", "/{mid:[a-f0-9]{32}}", "get"), ("POST", "/{mid:[a-f0-9]{32}}/join", "join"),
                  ("POST", "/{mid:[a-f0-9]{32}}/action", "action"), ("POST", "/{mid:[a-f0-9]{32}}/invite", "invite"), ("GET", "/{mid:[a-f0-9]{32}}/invitees", "invitees"), ("POST", "/{mid:[a-f0-9]{32}}/next", "next"),
                  ("POST", "/{mid:[a-f0-9]{32}}/rematch", "rematch"), ("GET", "/{mid:[a-f0-9]{32}}/chat", "chat_since"), ("POST", "/{mid:[a-f0-9]{32}}/chat", "chat"), ("POST", "/{mid:[a-f0-9]{32}}/link", "link")):
            add(*x)

        async def start(app):
            self.task, self.sweep = asyncio.create_task(self.loop()), asyncio.create_task(_sweep())

        async def stop(app):
            self.stopped = True
            for t in (self.task, getattr(self, "sweep", None)):
                if t:
                    t.cancel()
            for c in list(self.connections.values()):
                await c["ws"].close()
        app.on_startup.append(start)
        app.on_cleanup.append(stop)


async def people(req):
    return J(G.people(req["u"]["id"]))


async def ice(req):
    return J(dict(ok=True, ice=W["ice_servers"](req["u"]["id"])))


async def group(req):
    """opened from a group's button: may this person play there, and is a room of the group already waiting?"""
    uid = req["u"]["id"]
    try:
        cid = int(req.query.get("cid") or 0)
    except ValueError:
        cid = 0
    try:
        if time.time() - MEMBER.get((cid, uid), (0,))[0] >= 60:
            G.limited(uid, "group", 10, 60)
    except GameError:
        return J(dict(ok=False, err="slow_down"), 429)
    if cid >= 0 or not guarded(cid) or not await member(cid, uid):
        return J(dict(ok=False, err="not_member"))
    JOINED.setdefault(uid, {})[cid] = time.time()
    async with G.lock:
        mine = G.active_for(uid)
        if mine:
            return J(dict(ok=True, origin=str(cid), room=mine["id"], inside=True))
        room = next((v["id"] for v in G.lobbies(uid, "ludo") if (v.get("origin") or {}).get("code") == str(cid)), None)
    return J(dict(ok=True, origin=str(cid), room=room, inside=False))


TXT = {"fa": ("🎲 <b>%s</b> تو را به لدو دعوت کرد.\nتا یک دقیقه منتظر توست.", "قبول می‌کنم"), "ps": ("🎲 <b>%s</b> لوډو ته بللي یاست.\nتر یوې دقیقې ستاسو په تمه دی.", "منم یې"), "en": ("🎲 <b>%s</b> invited you to play Ludo.\nThe seat is kept for a minute.", "Accept")}


async def tell(uid, by, token):
    """an invitation also arrives as a message of the bot, because the mini app is usually closed"""
    try:
        from aiogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as KM
        lg = (W["_mini_lang"](uid) if W.get("_mini_lang") else None) or "fa"
        t = TXT.get(lg, TXT["fa"])
        name = G.profile(by, uid)["name"]
        await B.BOT.send_message(uid, t[0] % name, parse_mode="HTML", reply_markup=KM(inline_keyboard=[[IB(text=t[1], url="https://t.me/%s?startapp=ludo_%s" % (B.ME["username"], token))]]))
    except Exception as e:
        log.info("invite message: %s", type(e).__name__)      # the person never started the bot: the app still shows the invitation


# ---------------------------------------------------------------- the page
async def static(req):
    """/wk/gs/<folder>/<version>/<file>: the version is part of the address, so a phone keeps every file until it changes"""
    root = os.path.join(FILES, req.match_info["k"])
    p = os.path.normpath(os.path.join(root, req.match_info["p"]))
    if not p.startswith(root + os.sep) or not os.path.isfile(p):
        raise web.HTTPNotFound()
    ext = p.rsplit(".", 1)[-1]
    ct = {"js": "text/javascript", "css": "text/css", "html": "text/html", "json": "application/json", "svg": "image/svg+xml", "webp": "image/webp", "jpg": "image/jpeg", "m4a": "audio/mp4", "woff2": "font/woff2"}.get(ext)
    if not ct:
        raise web.HTTPNotFound()
    return web.FileResponse(p, headers={"Content-Type": ct + ("; charset=utf-8" if ext in ("js", "css", "html", "json") else ""), "Cache-Control": "public, max-age=2592000, immutable", "X-Content-Type-Options": "nosniff"})


def version(k="ludo"):
    try:
        with open(os.path.join(FILES, k, "VERSION")) as f:
            return f.read().strip()[:16] or "0"
    except OSError:
        return "0"


def open_db(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    db = sqlite3.connect(path, check_same_thread=False)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("PRAGMA busy_timeout=3000")
    db.executescript("""CREATE TABLE IF NOT EXISTS wka_accounts(uid INTEGER PRIMARY KEY, done INTEGER, blocked INTEGER);
CREATE TABLE IF NOT EXISTS users(uid INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE IF NOT EXISTS wm70_blocks(actor INTEGER, target INTEGER);
CREATE TABLE IF NOT EXISTS wm70_friends(a INTEGER, b INTEGER, state TEXT);""")
    return db


def install(app, wglobals, path=None):
    """called by wmini.install with web.py's globals; needs nothing else to be changed"""
    global B, G
    W.update(wglobals)
    B = W["B"]
    me = SimpleNamespace(com=SimpleNamespace(row=lambda uid: {}), more=SimpleNamespace(can_see=lambda *a: False), shop=SimpleNamespace(active=lambda uid: {}), level=None)
    G = Guard(dict(DB=open_db(path or os.path.join(HERE, "data", "wkludo.db")), WME=me, auth=auth, J=J, log=log))
    app.router.add_get("/wk/gs/{k:[a-z]{2,12}}/{v}/{p:.+}", static)
    G.routes(app)
    return G
