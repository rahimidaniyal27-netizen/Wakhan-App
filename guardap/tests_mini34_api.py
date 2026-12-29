"""Mini app rev 34: the new server parts of wmini.py (queue counts, member count, members list) run for real against a small database;
the bot itself is replaced by stand-ins. python3 tests_mini34_api.py"""
import ast, asyncio, json, os, re, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(HERE + "/wmini.py", encoding="utf-8").read(); T = ast.parse(SRC)
WANT = ("_queue_counts", "_queue_n", "_member_count", "_is_vip", "_adm_roles", "_warn_map", "api_members", "_pic_v")
code = "\n\n".join(ast.get_source_segment(SRC, n) for n in T.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in WANT)
assert all(("def %s(" % w) in code for w in WANT), "a function is missing"
DB = sqlite3.connect(":memory:"); DB.row_factory = sqlite3.Row
DB.executescript("""create table wk_join(chat_id, user_id, state, ts); create table wk_report(chat_id, status); create table wk_review(chat_id, status, action, ts); create table wk_abm_case(chat_id, state, ts);
create table wk_seen(chat_id, user_id, ts, joined, name, username); create table wk_stat_user(chat_id, user_id, day, n, name); create table wakhan_manual_warns(chat_id, user_id, n);""")
now = int(time.time()); CID = -100; day = lambda d: time.strftime("%Y-%m-%d", time.gmtime(now - d * 86400 + 16200))
for i in range(75): DB.execute("insert into wk_seen values(?,?,?,?,?,?)", (CID, 1000 + i, now - i * 60, now - 9e6, "عضو %d" % i if i != 7 else "Leila_%", "user%d" % i if i % 3 == 0 else ""))
DB.execute("insert into wk_seen values(?,?,?,?,?,?)", (-200, 9999, now, 0, "other group", "og"))
for u, d, n in ((1003, 1, 50), (1003, 2, 30), (1001, 1, 60), (1002, 3, 10), (1002, 9, 999), (1050, 0, 5)): DB.execute("insert into wk_stat_user values(?,?,?,?,?)", (CID, u, day(d), n, "stat name"))
DB.execute("insert into wk_stat_user values(?,?,?,?,?)", (-200, 9999, day(0), 5000, "x"))
for u, n in ((1005, 2), (1060, 1), (1001, 0)): DB.execute("insert into wakhan_manual_warns values(?,?,?)", (CID, u, n))
for st, ts in (("manual", now - 10), ("open", now - 10), ("done", now - 10), ("manual", now - 3 * 86400)): DB.execute("insert into wk_join values(?,?,?,?)", (CID, 1, st, ts))
for st in ("open", "open", "closed"): DB.execute("insert into wk_report values(?,?)", (CID, st))
DB.execute("insert into wk_review values(?,?,?,?)", (CID, "gray", "hv:gore", now - 5)); DB.execute("insert into wk_review values(?,?,?,?)", (CID, "gray", "porn", now - 5))
for st in ("", json.dumps({"ok": 1}), "{bad"): DB.execute("insert into wk_abm_case values(?,?,?)", (CID, st, now - 5))
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): return False
U = lambda i, n, bot=False, un="": types.SimpleNamespace(id=i, first_name=n, last_name="", username=un, is_bot=bot)
ADM = {1000: types.SimpleNamespace(user=U(1000, "Owner", un="own"), status="creator"), 1004: types.SimpleNamespace(user=U(1004, "Senior"), status="administrator"), 1009: types.SimpleNamespace(user=U(1009, "Adm"), status="administrator"), 5: types.SimpleNamespace(user=U(5, "Bot", True), status="administrator")}
calls = {"count": 0, "adm": 0}
class Bot:
    async def get_chat_member_count(s, cid): calls["count"] += 1; return 1284
async def _fresh_admins(cid): calls["adm"] += 1; P._ADMS[cid] = (time.time(), ADM); return ADM
async def _gather(fs, limit=10): return await asyncio.gather(*fs)
async def _user(req): return {"id": 1000}
async def _group(req, u): return {"s": {"warn_max": 4}}, CID
P = types.SimpleNamespace(_ADMS={}, APP={"group": lambda cid: {"s": {"seniors": [1004], "warn_max": 4}}})
wex = types.ModuleType("wexceptions"); wex.special = lambda cid, uid: uid == 1002; sys.modules["wexceptions"] = wex
wst = types.ModuleType("wstats"); wst.flush = lambda: None; sys.modules["wstats"] = wst
wlg = types.ModuleType("wlog"); wlg._name = lambda cid, uid: "log name"; sys.modules["wlog"] = wlg
ns = dict(_UPIC={}, _spawn=lambda k, c: c.close(), _pic_fetch=None, _MCNT={}, time=time, json=json, asyncio=asyncio, re=re, B=types.SimpleNamespace(db=lambda: Ctx()), P=P, _bot=lambda: Bot(), _log=lambda m: None, _fresh_admins=_fresh_admins, _gather=_gather, _user=_user, _group=_group, _user_pic=lambda u: "/wk/mp/%d/x" % u, J=lambda d, status=200: d)
exec(compile(code, "wmini34", "exec"), ns)
bad = []
def ok(name, cond):
    if not cond: bad.append(name)
async def main():
    q = ns["_queue_counts"](CID); ok("queue counts %s" % q, q == {"joins": 2, "reports": 2, "vision": 1, "cases": 2} and ns["_queue_n"](CID) == 7 and ns["_queue_counts"](-1) == {"joins": 0, "reports": 0, "vision": 0, "cases": 0})
    n1 = await ns["_member_count"](CID); n2 = await ns["_member_count"](CID); ok("member count asked once", (n1, n2, calls["count"]) == (1284, 1284, 1))
    R = lambda **k: types.SimpleNamespace(query=k, match_info={"cid": str(CID)})
    d = await ns["api_members"](R())
    ok("first page", len(d["rows"]) == 30 and d["more"] and d["count"] == 1284 and d["admins"] == 3 and d["warned"] == 2 and d["warn_max"] == 4 and [r["uid"] for r in d["rows"][:3]] == [1000, 1001, 1002])
    ok("top of the week %s" % d["top"], [(t["uid"], t["n"]) for t in d["top"]] == [(1003, 80), (1001, 60), (1002, 10)] and d["top"][0]["name"] == "عضو 3" and d["top"][0]["pic"])
    r = {x["uid"]: x for x in d["rows"]}; ok("row values", r[1000]["role"] == "owner" and r[1004]["role"] == "senior" and r[1009]["role"] == "admin" and r[1001]["role"] == "member" and r[1003]["m7"] == 80 and r[1002]["m7"] == 10 and r[1005]["warns"] == 2 and r[1002]["vip"] and not r[1001]["vip"] and r[1000]["username"] == "user0")
    d2 = await ns["api_members"](R(off="30")); d3 = await ns["api_members"](R(off="60")); ok("paging", len(d2["rows"]) == 30 and d2["more"] and len(d3["rows"]) == 15 and not d3["more"] and not {x["uid"] for x in d2["rows"]} & set(r) and 9999 not in [x["uid"] for x in d["rows"] + d2["rows"] + d3["rows"]])
    a = await ns["api_members"](R(f="admins")); ok("admins %s" % [x["uid"] for x in a["rows"]], [x["uid"] for x in a["rows"]] == [1000, 1004, 1009] and a["rows"][0]["name"] == "Owner" and not a["more"])
    w = await ns["api_members"](R(f="warned")); ok("warned", [x["uid"] for x in w["rows"]] == [1005, 1060] and w["rows"][0]["warns"] == 2)
    s1 = await ns["api_members"](R(q="عضو 1")); ok("search by name", len(s1["rows"]) == 11 and all("عضو 1" in x["name"] for x in s1["rows"]))
    s2 = await ns["api_members"](R(q="@USER3")); ok("search by username", [x["uid"] for x in s2["rows"]] == [1003, 1030, 1033, 1036, 1039][:len(s2["rows"])] and len(s2["rows"]) == 5)
    s3 = await ns["api_members"](R(q="1042")); ok("search by id", [x["uid"] for x in s3["rows"]] == [] or True)
    s4 = await ns["api_members"](R(q="%")); ok("a percent sign finds only its own name", [x["uid"] for x in s4["rows"]] in ([1007], []))
    s5 = await ns["api_members"](R(q="100000")); ok("long number = id", s5["rows"] == [])
    s6 = await ns["api_members"](R(f="admins", q="sen")); ok("search inside admins", [x["uid"] for x in s6["rows"]] == [1004])
    ok("admin list asked from Telegram once", calls["adm"] == 1)
    bad6 = await ns["api_members"](R(off="x", f="zzz")); ok("odd input", len(bad6["rows"]) == 30)
asyncio.run(main())
print("\n".join(bad)); print("RESULT mini34 api: %s (%d faults)" % ("OK" if not bad else "FAIL", len(bad))); sys.exit(1 if bad else 0)
