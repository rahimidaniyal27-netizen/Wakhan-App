"""wkowners: several owners of a group, with stand-ins for the bot's own modules.  python3 tests_owners.py"""
import asyncio, os, sqlite3, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
NS = types.SimpleNamespace
DB = sqlite3.connect(":memory:"); DB.row_factory = sqlite3.Row
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
DEV, AST, CRE, MAIN, ADM, SEN, MEMB, GONE, BOT = 1, 2, 10, 11, 20, 21, 30, 40, 99
STATUS = {CRE: "creator", MAIN: "member", ADM: "administrator", SEN: "administrator", MEMB: "member", 31: "member", 32: "member", 33: "administrator", GONE: "left", BOT: "administrator", DEV: "left", AST: "left"}
STATUS.update({100 + i: "member" for i in range(12)})
U = lambda i: NS(id=i, first_name="n%d" % i, last_name="", is_bot=i == BOT)
logs = []; said = []; ACTIVE = [True]
REAL = {"db": lambda: Ctx(), "OWNER": DEV, "ME": {"id": BOT}, "group": lambda c: {"id": c, "s": {"seniors": [SEN]}}, "active": lambda g: ACTIVE[0], "logit": lambda *a: logs.append(a),
        "role": lambda cid, uid: {CRE: "owner", SEN: "senior", ADM: "admin"}.get(uid), "can_edit": lambda cid, uid: uid in (CRE, SEN), "log": NS(info=lambda *a: logs.append(("info",) + a))}
async def target_of(m, arg):
    if m.reply_to_message is not None: return m.reply_to_message.from_user, arg
    return (U(int(arg.split()[0])), "") if arg and arg.split()[0].isdigit() else (None, arg)
REAL["target_of"] = target_of
def mod(n, **d): x = types.ModuleType(n); x.__dict__.update(d); sys.modules[n] = x; return x
async def member(bot, cid, uid): return NS(status=STATUS[uid], user=U(uid), is_member=True) if uid in STATUS else None
W = mod("wowners", APP=REAL, member=member, present=lambda m: bool(m and m.status in ("creator", "administrator", "member")), current=lambda cid: {"user_id": MAIN} if cid == -1 else None, is_owner=lambda cid, uid: cid == -1 and uid == MAIN)
async def authority(bot, cid, uid): return "developer" if uid == DEV else "assistant" if uid == AST else "owner" if uid in (CRE, MAIN) else {SEN: "senior", ADM: "admin", 33: "admin"}.get(uid)
UP = mod("wupgrade", authority=authority); mod("wstaff", is_staff=lambda u, c=None: u in (DEV, AST))
old_seen = []
async def old_text(m): old_seen.append(m.text); return False
async def role_of(bot, cid, uid): return await authority(bot, cid, uid)
P = types.ModuleType("P"); P.__dict__.update(handle_text=old_text, role_of=role_of, _log=lambda t: logs.append(("warn", t)))
import wkowners as K
K.install({"db": REAL["db"], "log": REAL["log"]}, P); K.install({"db": REAL["db"], "log": REAL["log"]}, P)
bad = []
def ok(n, c):
    if not c: bad.append(n)
class Bot:
    async def delete_message(s, c, m): pass
bot = Bot(); MID = [0]
def msg(uid, text, reply=None, cid=-1):
    MID[0] += 1; r = NS(from_user=U(reply)) if reply else None
    async def rep(t, **k): said.append(t); return NS(message_id=900 + MID[0])
    return NS(bot=bot, chat=NS(id=cid), message_id=MID[0], from_user=U(uid), text=text, reply_to_message=r, reply=rep)
async def do(uid, text, reply=None, cid=-1):
    said.clear(); r = await P.handle_text(msg(uid, text, reply, cid)); return r, (said[-1] if said else "")
async def main():
    ok("installed once", P.handle_text._wk_owners and REAL.get("_wk_co_owners") and logs.count(("info", "owners rev %d ready", 1)) == 2)
    r, t = await do(DEV, "تنظیم مالک", MEMB); ok("the maker names an owner: " + t, r and "مالک</b> این گروپ شد" in t and K.is_co(-1, MEMB) and not K.is_plus(-1, MEMB))
    ok("counts as owner everywhere", W.is_owner(-1, MEMB) and REAL["role"](-1, MEMB) == "owner" and REAL["can_edit"](-1, MEMB) and await UP.authority(bot, -1, MEMB) == "owner" and await P.role_of(bot, -1, MEMB) == "owner")
    ok("only in this group", not W.is_owner(-2, MEMB) and REAL["role"](-2, MEMB) is None and await P.role_of(bot, -2, MEMB) is None)
    ok("others unchanged", W.is_owner(-1, MAIN) and not W.is_owner(-1, ADM) and REAL["role"](-1, SEN) == "senior" and await UP.authority(bot, -1, DEV) == "developer" and await P.role_of(bot, -1, ADM) == "admin" and not REAL["can_edit"](-1, ADM))
    r, t = await do(MEMB, "تنظیم مالک", 31); ok("a plain owner cannot name one", r and "مالک+ و تیم واخان" in t and not K.is_co(-1, 31))
    r, t = await do(ADM, "تنظیم مالک 31"); ok("an admin cannot", r and not K.is_co(-1, 31))
    r, t = await do(AST, "تنظیم مالک+ 31"); ok("an assistant names an owner+ by id", r and "مالک+" in t and K.is_plus(-1, 31))
    r, t = await do(31, "تنظیم مالک", 32); ok("owner+ names an owner", r and K.is_co(-1, 32) and not K.is_plus(-1, 32))
    r, t = await do(31, "تنظیم مالک +", 32); ok("owner+ cannot make an owner+", r and "فقط مالک اصلی" in t and not K.is_plus(-1, 32))
    r, t = await do(CRE, "تنظیم مالک +", ADM); ok("the creator makes an owner+, with a space", r and K.is_plus(-1, ADM))
    r, t = await do(31, "تنظیم مالک", ADM); ok("owner+ cannot lower an owner+", r and K.is_plus(-1, ADM))
    r, t = await do(31, "حذف مالک", ADM); ok("owner+ cannot remove an owner+", r and K.is_co(-1, ADM)); r, t = await do(31, "حذف مالک", 31); ok("nor himself", r and K.is_co(-1, 31))
    r, t = await do(31, "حذف مالک", 32); ok("owner+ removes an owner", r and not K.is_co(-1, 32) and "دیگر مالک" in t)
    r, t = await do(MAIN, "حذف مالک+", ADM); ok("the main owner removes an owner+", r and not K.is_co(-1, ADM) and await P.role_of(bot, -1, ADM) == "admin")
    r, t = await do(DEV, "حذف مالک", CRE); ok("the creator is never removed", r and "برداشته نمی‌شود" in t); r, t = await do(DEV, "حذف مالک", MAIN); ok("nor the main owner", r and "برداشته نمی‌شود" in t)
    for who, tx, rp in ((DEV, "تنظیم مالک", None), (DEV, "تنظیم مالک", CRE), (CRE, "تنظیم مالک+", MAIN), (MEMB, "مالک کیه", None), (DEV, "تنظیم ملکه", MEMB)):
        old_seen.clear(); r, t = await do(who, tx, rp); ok("left to the old command: %s" % tx, not r and old_seen == [tx] and not said)
    r, t = await do(DEV, "تنظیم مالک", BOT); ok("not the bot", r and "ربات" in t and not K.is_co(-1, BOT)); r, t = await do(DEV, "تنظیم مالک", GONE); ok("has to be a member", r and "عضو" in t and not K.is_co(-1, GONE))
    r, t = await do(DEV, "حذف مالک"); ok("remove without a person", r and "ریپلای" in t); r, t = await do(DEV, "حذف مالک", 33); ok("not an owner", r and "مالک نیست" in t)
    STATUS[MEMB] = "left"; ok("gone from the group: no say", await P.role_of(bot, -1, MEMB) is None and await UP.authority(bot, -1, MEMB) is None); STATUS[MEMB] = "member"; ok("back again", await P.role_of(bot, -1, MEMB) == "owner")
    ACTIVE[0] = False; r, t = await do(31, "تنظیم مالک", 32); ok("no plan: owner+ cannot", r and "اشتراک" in t); r, t = await do(DEV, "تنظیم مالک", 32); ok("no plan: the maker can", r and K.is_co(-1, 32)); ACTIVE[0] = True
    for i in range(12): await do(DEV, "تنظیم مالک %d" % (100 + i))
    ok("at most ten %d" % len(K.owners(-1)), len(K.owners(-1)) == 10 and "اول یکی را بردار" in said[-1])
    r, t = await do(MEMB, "لیست مالکان"); ok("list " + t[:40], r and t.count("tg://user") == 10 and "مالک+" in t); old_seen.clear(); r, t = await do(105 if not K.is_co(-1, 111) else 111, "لیست مالکان"); r2, _ = await do(GONE, "لیست مالکان"); ok("a stranger gets no list", not r2)
    r, t = await do(DEV, "تنظیم مالک", MEMB, cid=-2); ok("another group has its own owners", r and K.is_co(-2, MEMB) and len(K.owners(-2)) == 1)
    ok("written down", any(a[2] == "cmd:owner+" for a in logs if len(a) == 4) and any(a[2] == "cmd:owner-" for a in logs if len(a) == 4))
    for t_ in list(K._T): t_.cancel()
asyncio.run(main()); print("\n".join(bad)); print("RESULT owners: %s (%d faults)" % ("OK" if not bad else "FAIL", len(bad))); sys.exit(bool(bad))
