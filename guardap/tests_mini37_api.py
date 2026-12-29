"""Mini app rev 37: the new server parts of wmini.py (live admins, a Telegram right of an admin, the people of the bot) run for real against a small database;
the bot and Telegram are stand-ins.  python3 tests_mini37_api.py"""
import ast, asyncio, json, os, re, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(HERE + "/wmini.py", encoding="utf-8").read(); T = ast.parse(SRC)
WANT = ("api_admins", "api_admin", "api_staff_people", "_pic_v", "_seen_person", "_start_seen")
code = "\n\n".join(ast.get_source_segment(SRC, n) for n in T.body if (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in WANT) or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("TG_RIGHTS", "TG_OWNER_ONLY", "_SEENP")))
assert all(("def %s(" % w) in code for w in WANT), "a function is missing"
DB = sqlite3.connect(":memory:"); DB.row_factory = sqlite3.Row
DB.executescript("create table wk_abm_ev(id integer primary key, chat_id, actor, victim, kind, ts); create table wk_people(user_id integer primary key, name text default '', username text default '', first integer, last integer, how text default 'app');")
now = int(time.time()); CID = -100
for a, v, k, age in ((20, 1, "ban", 60), (20, 2, "ban", 61), (20, 2, "ban", 62), (20, 3, "kick", 63), (20, 4, "mute", 64), (30, 5, "mute", 65), (20, 6, "ban", 3 * 86400)): DB.execute("insert into wk_abm_ev(chat_id, actor, victim, kind, ts) values(?,?,?,?,?)", (CID, a, v, k, now - age))
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
NS = types.SimpleNamespace
U = lambda i, n, bot=False, un="": NS(id=i, first_name=n, last_name="", username=un, is_bot=bot)
def A(i, n, st="administrator", edit=False, title=None, bot=False, **r): return NS(user=U(i, n, bot, "u%d" % i), status=st, can_be_edited=edit, custom_title=title, **r)
ADM = {10: A(10, "Owner", "creator"), 20: A(20, "Safe", edit=True, title="معاون", can_delete_messages=True, can_restrict_members=True, can_manage_chat=True), 30: A(30, "Hand", can_delete_messages=True), 40: A(40, "Senior", edit=True),
       99: A(99, "Wakhan", bot=True, can_promote_members=True, can_delete_messages=True, can_restrict_members=True, can_pin_messages=True, can_invite_users=True, can_change_info=True, can_manage_chat=True)}
calls = []; ROLE = {10: "owner", 20: "admin", 30: "admin", 40: "senior", 1: "developer"}; WHO = [10]; REFUSE = [False]; S = {"seniors": [40]}
async def _fresh_admins(cid): return ADM
async def rights_of(bot, cid, uid): return ({"ban", "warn"} if uid == 20 else {"warn"}), ROLE.get(uid)
async def papi(bot, method, **k): calls.append((method, k)); return (False, "Bad Request: RIGHT_FORBIDDEN") if REFUSE[0] else (True, True)
async def _me(bot, cid, fresh=False): return ADM[99]
async def _user(req): return {"id": WHO[0], "first_name": "x"}
async def _group(req, u):
    if WHO[0] not in ROLE: raise PermissionError("403")
    return {"s": S}, CID
async def _role(cid, uid): return ROLE.get(uid)
async def _is_staff(uid): return uid == 1
async def _t(fa, lang): return fa
P = NS(rights_of=rights_of, api=papi, _me=_me, _ADMS={}, _MEM={}, APP={"ME": {"id": 99}, "logit": lambda *a: calls.append(("log", a))}, can_grant=lambda r: r in ("developer", "assistant", "owner", "senior"), RIGHTS=("ban",), R_FA={"ban": "بن"}, _apply=lambda *a: None)
wr = types.ModuleType("wrank"); wr.ALL_RIGHTS = ("is_anonymous", "can_manage_chat", "can_delete_messages", "can_manage_video_chats", "can_restrict_members", "can_promote_members", "can_change_info", "can_invite_users", "can_pin_messages", "can_manage_topics"); sys.modules["wrank"] = wr
class HTTP(Exception): pass
web = NS(HTTPForbidden=lambda: HTTP("403"), HTTPBadRequest=lambda: HTTP("400"))
class Bot:
    async def get_chat(s, i): return NS(first_name="Start", last_name="Person", username="starter")
spawned = []
ns = dict(time=time, json=json, asyncio=asyncio, re=re, web=web, B=NS(db=lambda: Ctx(), KABUL=16200), P=P, _bot=lambda: Bot(), _log=lambda m: calls.append(("warn", m)), _fresh_admins=_fresh_admins, _user=_user, _group=_group, _role=_role, _is_staff=_is_staff, _t=_t,
          _pref_lang=lambda u: None, _lang=lambda c: "fa", _user_pic=lambda u: "/wk/mp/%d/x" % u, _UPIC={20: (time.time() + 21600 - 100, b"JPEG" * 50)}, _pic_fetch=lambda u: ("fetch", u), _spawn=lambda k, c: spawned.append(k),
          _when=lambda cid, ts, now=None: ("14:05", "امروز", ""), J=lambda d, status=200: dict(d, _st=status))
exec(compile(code, "wmini37", "exec"), ns)
bad = []
def ok(name, cond):
    if not cond: bad.append(name)
class Rq:
    def __init__(s, body=None, **q): s.query = q; s.match_info = {"cid": str(CID)}; s._b = body
    async def json(s): return s._b
async def tg(uid, right, value, who=10):
    WHO[0] = who; calls.clear()
    try: return await ns["api_admin"](Rq({"uid": uid, "action": "tg", "right": right, "value": value}))
    except HTTP as e: return {"http": str(e)}
async def main():
    WHO[0] = 10; d = await ns["api_admins"](Rq()); a = {x["id"]: x for x in d["admins"]}
    ok("list without the bot, owner first %s" % [x["id"] for x in d["admins"]], [x["id"] for x in d["admins"]] == [10, 40, 20, 30])
    ok("flags", a[10]["owner"] and a[40]["senior"] and a[20]["safe"] and not a[30]["safe"] and a[20]["title"] == "معاون" and a[20]["username"] == "u20")
    ok("Telegram rights", a[20]["tg"]["can_delete_messages"] and not a[20]["tg"]["can_pin_messages"] and all(a[10]["tg"].values()) and a[30]["tg"]["can_delete_messages"] and len(d["tgr"]) == 7 and d["tgr"][-1][2] == 1)
    ok("what the bot itself may %s" % d["bot"], d["bot"]["can_promote_members"] and not d["bot"]["can_manage_video_chats"])
    ok("today's actions %s" % a[20]["did"], a[20]["did"] == {"ban": 2, "kick": 1, "mute": 1} and a[30]["did"] == {"mute": 1} and a[10]["did"] == {})
    ok("picture address changes with the picture, old ones are looked at again", "?v=" in a[20]["pic"] and ("up", 20) in spawned and "?v=" not in a[30]["pic"])
    ok("who may", d["can_grant"] and d["is_owner"]); WHO[0] = 20; d2 = await ns["api_admins"](Rq()); ok("a plain admin sees, cannot grant", not d2["can_grant"] and not d2["is_owner"] and len(d2["admins"]) == 4)
    WHO[0] = 555
    try: await ns["api_admins"](Rq()); ok("stranger", False)
    except Exception: pass
    r = await tg(20, "can_pin_messages", 1); pr = [c for c in calls if c[0] == "promoteChatMember"]
    ok("right given %s" % r, r.get("ok") and r["v"] == 1 and len(pr) == 1 and pr[0][1]["user_id"] == 20 and pr[0][1]["can_pin_messages"] is True and pr[0][1]["can_delete_messages"] is True and pr[0][1]["can_restrict_members"] is True and pr[0][1]["can_promote_members"] is False and pr[0][1]["can_manage_chat"] is True)
    ok("title kept", ("setChatAdministratorCustomTitle", {"chat_id": CID, "user_id": 20, "custom_title": "معاون"}) in calls and any(c[0] == "log" for c in calls))
    r = await tg(20, "can_delete_messages", 0); pr = [c for c in calls if c[0] == "promoteChatMember"]; ok("right taken, still an admin", r.get("ok") and r["v"] == 0 and pr[0][1]["can_delete_messages"] is False and pr[0][1]["can_manage_chat"] is True)
    r = await tg(30, "can_pin_messages", 1); ok("hand-made admin refused", r.get("error") == "not_bot_promoted" and not calls)
    r = await tg(10, "can_pin_messages", 0); ok("owner protected", r.get("error") == "protected" and not calls)
    r = await tg(20, "can_manage_video_chats", 1); ok("the bot lacks it", r.get("error") == "bot_lacks" and not calls)
    r = await tg(20, "can_post_messages", 1); ok("unknown right", r.get("error") == "bad_value")
    r = await tg(20, "can_promote_members", 1, who=40); ok("a senior may not hand out «add admins»", r.get("error") == "owner_only" and not calls)
    r = await tg(20, "can_pin_messages", 1, who=40); ok("a senior may hand out an ordinary right", r.get("ok"))
    r = await tg(40, "can_pin_messages", 1, who=40); ok("a senior cannot change a senior", r.get("error") == "owner_only")
    r = await tg(20, "can_pin_messages", 1, who=20); ok("a plain admin cannot", r.get("http") == "403" and not calls)
    REFUSE[0] = True; r = await tg(20, "can_pin_messages", 1); ok("Telegram refuses", r.get("error") == "tg_refused" and not any(c[0] == "log" for c in calls)); REFUSE[0] = False
    ADM[99].can_promote_members = False; r = await tg(20, "can_pin_messages", 1); ok("bot may not add admins", r.get("error") == "bot_no_promote"); ADM[99].can_promote_members = True
    # people
    sp = ns["_seen_person"]; sp(501, "Ali <b>", "ali"); sp(502, "", "", "start"); sp(501, "Changed", "x"); ns["_SEENP"].clear(); sp(501, "", "", "start"); sp(503, "Leila_%", "lei")
    rows = [tuple(r) for r in DB.execute("select user_id, name, username, how from wk_people order by user_id")]
    ok("people noted %s" % rows, rows == [(501, "Ali b", "ali", "start"), (502, "", "", "start"), (503, "Leila_%", "lei", "app")])
    ns["_SEENP"].clear(); await ns["_start_seen"](Bot(), 502); ok("name after /start", tuple(DB.execute("select name, username, how from wk_people where user_id=502").fetchone()) == ("Start Person", "starter", "start"))
    await ns["_start_seen"](Bot(), -100123); ok("a group is not a person", DB.execute("select count(*) from wk_people").fetchone()[0] == 3)
    WHO[0] = 1; p = await ns["api_staff_people"](Rq()); ok("list %s" % p, p["total"] == 3 and p["day"] == 3 and p["new"] == 3 and len(p["rows"]) == 3 and all(k in p["rows"][0] for k in ("uid", "name", "username", "pic", "when", "new", "start")) and not p["more"])
    p = await ns["api_staff_people"](Rq(q="%")); ok("percent sign", [x["uid"] for x in p["rows"]] == [503]); p = await ns["api_staff_people"](Rq(q="502")); ok("by id", [x["uid"] for x in p["rows"]] == [502]); p = await ns["api_staff_people"](Rq(q="@ALI")); ok("by username", [x["uid"] for x in p["rows"]] == [501])
    for i in range(60): DB.execute("insert into wk_people values(?,?,?,?,?,?)", (1000 + i, "n%d" % i, "", now - 9 * 86400, now - 86400 * 2 - i, "app"))
    p = await ns["api_staff_people"](Rq()); p2 = await ns["api_staff_people"](Rq(off="40")); ok("pages", len(p["rows"]) == 40 and p["more"] and len(p2["rows"]) == 23 and not p2["more"] and p["total"] == 63 and p["day"] == 3)
    WHO[0] = 10
    try: await ns["api_staff_people"](Rq()); ok("only the staff", False)
    except HTTP: pass
asyncio.run(main())
print("\n".join(bad)); print("RESULT mini37 api: %s (%d faults)" % ("OK" if not bad else "FAIL", len(bad))); sys.exit(1 if bad else 0)
