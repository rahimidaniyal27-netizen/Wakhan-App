"""the little table of the installer (text of table.py taken out of the installer) against a game server; usage: t_table.py WMAFIA.PY  -- also: does it notice a broken server, does it clean up?"""
import asyncio, importlib.util, json, os, re, sys, tempfile
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
src = open('/home/claude/agents/r28/pub/wakhan-guard-mini28.sh', encoding='utf-8').read(); exec(re.search(r"<<'PYT'\n(.*?)\nPYT\n", src, re.S)[1])
def load(path, name="wmafia_t"): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
async def once(M, breaker=None):
    async def who(req): a = req.headers.get("X-Init-Data", ""); return {"id": int(a), "first_name": "check"} if a else None
    J = lambda o, status=200: web.Response(text=json.dumps(o, ensure_ascii=False), content_type="application/json", status=status)
    app = web.Application(); st = M.install(app, {"_mini_user": who, "J": J, "ice_servers": lambda u: [], "v_member": None}, tempfile.mkdtemp() + "/m.json"); c = TestClient(TestServer(app)); await c.start_server(); n = 0
    t = table(); q = next(t)
    try:
        while True:
            n += 1; r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/mf/" + q[1], json=q[2], headers={"X-Init-Data": str((1 << 41) + q[0])}); a = (r.status, await r.json())
            if breaker: a = breaker(q, a)
            q = t.send(a)
    except StopIteration as e: return e.value, n, len(st.rooms)
    finally: await c.close()
def lose(what, answer): return lambda q, a: answer if q[1].startswith("act") and (q[2] or {}).get("a", {}).get("do") == what or q[1].split("?")[0] == what else a
async def go():
    M = load(sys.argv[1]); print("good server:", await once(M))
    for what, ans in (("new", (500, {})), ("join", (0, {})), ("seat", (200, {"ok": False, "err": "target", "v": {}})), ("start", (200, {"ok": False, "err": "few", "v": {}})), ("state", (200, {"ok": True, "v": None})), ("state", (504, {}))): print("%-6s answers %s:" % (what, ans[0]), await once(M, lose(what, ans)))
    def see(q, a):      # a view that shows somebody else's card to the audience
        if q[1].startswith("state") and a[1].get("v") and a[1]["v"].get("me") is None: a[1]["v"]["mine"]["role"] = "capone"
        return a
    print("audience sees a card:", await once(M, see))
asyncio.run(go())
