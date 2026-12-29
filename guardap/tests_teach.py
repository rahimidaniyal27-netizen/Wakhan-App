"""wteach + wkhyper: teaching with a command, with a made-up bot, a small database and a stand-in for the picture model.  python3 tests_teach.py"""
import asyncio, io, json, os, sqlite3, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
import wkhyper as H, wpanel as RP
NS = types.SimpleNamespace
DB = sqlite3.connect(":memory:", check_same_thread=False)
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
DB.executescript("create table wakhan_moderation_labels(scope,k,label,actor,ts,primary key(scope,k)); create table wakhan_clean_media(scope,kind,asset,actor,ts,primary key(scope,kind,asset));")
calls = []; logs = []; NEXT = [1000]
async def api(bot, method, _lang=None, **k):
    calls.append((method, k)); NEXT[0] += 1
    return True, ({"message_id": NEXT[0]} if method.startswith("send") else {"message_id": k.get("message_id")} if method.startswith("edit") else True)
ROLE = {1: "developer", 2: "owner", 3: "admin", 4: "admin", 5: "assistant"}
async def rights_of(bot, cid, uid): return ({"warn", "purge"} if uid == 3 else {"warn"} if uid == 4 else {"ban"} if uid in ROLE else set()), ROLE.get(uid)
seen_old = []
async def old_text(m): seen_old.append(m.text); return False
P = types.ModuleType("P"); P.__dict__.update(api=api, E=lambda n, f: f, B=RP.B, KB=RP.KB, _plain_text=RP._plain_text, _plain_kb=RP._plain_kb, _emoji_err=RP._emoji_err, _log=lambda m: logs.append(m), rights_of=rights_of, _norm=RP._norm, handle_text=old_text)
def mod(n, **d): x = types.ModuleType(n); x.__dict__.update(d); sys.modules[n] = x; return x
def keys(m):
    for a in ("sticker", "animation", "video"):
        if getattr(m, a, None): return [("file", getattr(m, a).file_unique_id)]
    return [("file", m.photo[-1].file_unique_id)] if getattr(m, "photo", None) else []
def med(m):
    for a, k in (("sticker", "photo"), ("animation", "gif"), ("video", "video")):
        v = getattr(m, a, None)
        if v: return v.file_id, v.file_unique_id, k
    return (m.photo[-1].file_id, m.photo[-1].file_unique_id, "photo") if getattr(m, "photo", None) else None
PIC = {}
def pic(seed, noise=0, flat=False):
    r = np.random.default_rng(seed); a = np.kron(r.integers(0, 255, (8, 8, 3)), np.ones((32, 32, 1))) if not flat else np.zeros((256, 256, 3))
    b = io.BytesIO(); Image.fromarray(np.clip(a + np.random.default_rng(9).integers(0, noise + 1, a.shape), 0, 255).astype(np.uint8)).save(b, "PNG"); return b.getvalue()
async def read_images(bot, fid, fuid, kind): return PIC[fid]
async def nsfw_check(bot, fid, fuid, kind, level):
    out = {"__frames__": []}
    for d in PIC[fid]:
        H._EID[0] += 1; H.EMBS[H._EID[0]] = H._embed_arr(H._arr(H._rgb(Image.open(io.BytesIO(d))))); out["__frames__"].append({"__HV_eid__": H._EID[0], "__HV_gore__": 0.0})
    N.CACHE[(fuid, kind, 1)] = (0, out); return False, []
N = mod("nsfw", read_images=read_images, check=nsfw_check, CACHE={}, REVISION=1)
async def may(bot, m, g, k, require_porn=True): return g
import collections
def clean(cid, ks): return any(DB.execute("select 1 from wakhan_clean_media where scope in (0,?) and kind=? and asset=?", (cid, k, a)).fetchone() for k, a in ks)
mod("wexceptions", media_keys=keys, current=lambda m: True, signature=lambda m: "s", REMOVED=collections.OrderedDict(), may_enforce=may)
mod("wstaff", is_staff=lambda u: u == 5); mod("wowner", handle_private=old_text); mod("wi18n", LANGS=(), lang_of=lambda c: "fa"); mod("wlog", cats=lambda s: {})
R = np.random.default_rng(1).normal(size=(3 * 256, 768))
H._embed_arr = lambda x: (lambda v: v / np.linalg.norm(v))((x[0, :, 8::16, 8::16].reshape(-1) @ R).astype(np.float32))
H.ready = lambda: True; PORN = {-1: True, -2: True, -3: False}; SET = collections.defaultdict(dict); notices = []
async def notice(*a): notices.append(a)
APP = dict(db=lambda: Ctx(), logit=lambda *a: None, OWNER=1, notice=notice, unrestrict=None, punish=None, name_of=lambda u: "x", media_of=med, active=lambda g: g["id"] != -9, porn_on=lambda g: PORN[g["id"]], group=lambda c: {"id": c, "s": SET[c], "lang": "fa"})
H._warm = lambda: None; H._wrap_vision = lambda: None
H.install(APP, P); import wteach as T
bad = []; gone = []
def ok(n, c):
    if not c: bad.append(n)
class Bot:
    async def delete_message(s, c, m): gone.append((c, m)); return True
    async def get_chat(s, c): return NS(title="G")
bot = Bot(); MID = [10]
def msg(chat, uid, text=None, reply=None, **k): MID[0] += 1; return NS(bot=bot, chat=NS(id=chat, title="G"), message_id=MID[0], from_user=NS(id=uid, first_name="n%d" % uid), text=text, reply_to_message=reply, **k)
def gif(fid, uniq=None): return dict(animation=NS(file_id=fid, file_unique_id=uniq or fid))
class Q:
    def __init__(s, data, chat, mid, uid): s.bot = bot; s.data = data; s.from_user = NS(id=uid, first_name="n"); s.message = NS(chat=NS(id=chat), message_id=mid); s.a = []
    async def answer(s, t="", show_alert=False): s.a.append((t, show_alert))
async def settle():
    for _ in range(200):
        await asyncio.sleep(.005)
        if not T._TASKS: return
async def seen(chat, **k):
    """a member sends it: does the bot take it away?"""
    m = msg(chat, 50, **k)
    if clean(chat, keys(m)): return False
    return bool(await H.branch(bot, m, APP["group"](chat), med(m)))
def btn(c): return [b["callback_data"] for r in c[1]["reply_markup"]["inline_keyboard"] for b in r]
async def main():
    PIC.update(A=[pic(1, flat=True), pic(1), pic(2)], A2=[pic(1, 6)], B=[pic(3)], C=[pic(4)], D=[pic(5)], S=[pic(6)], S2=[pic(7)], K=[pic(1, flat=True)], W=[pic(8)], W2=[pic(8, 5)])
    ok("before: not recognised", not await seen(-1, **gif("A")))
    # admin with the right to delete: only this group
    r = msg(-1, 50, **gif("A")); c = msg(-1, 3, "پورنه", r); calls.clear()
    ok("handled", await P.handle_text(c)); await settle()
    ok("message and command gone", (-1, r.message_id) in gone and (-1, c.message_id) in gone)
    s = [x for x in calls if x[0] == "sendMessage"]; ok("one answer", len(s) == 1 and "یاد گرفتم: پورن" in s[0][1]["text"] and "همین گروپ" in s[0][1]["text"] and len(btn(s[0])) == 1)
    ok("same file", await seen(-1, **gif("A"))); ok("same gif, sent anew", await seen(-1, **gif("A2"))); ok("another gif stays", not await seen(-1, **gif("B")))
    ok("black frame was not learned", not await seen(-1, **gif("K"))); ok("other group untouched", not await seen(-2, **gif("A")) and not await seen(-2, **gif("A2")))
    # take back
    data = btn(s[0])[0]; q = Q(data, -1, NEXT[0], 4); await H.on_callback(q); ok("admin without the right cannot take back", q.a[0][1] and await seen(-1, **gif("A")))
    q = Q(data, -1, NEXT[0], 3); await H.on_callback(q); ok("taken back", not await seen(-1, **gif("A")) and not await seen(-1, **gif("A2")) and DB.execute("select count(*) from wk_hv_mem").fetchone()[0] == 0)
    q = Q(data, -1, NEXT[0], 3); await H.on_callback(q); ok("second press is harmless", "دیگر" in q.a[0][0])
    # who may not
    for uid in (4, 50): seen_old.clear(); n = len(gone); ok("no right %d" % uid, not await P.handle_text(msg(-1, uid, "پورنه", msg(-1, 9, **gif("B")))) and seen_old == ["پورنه"] and len(gone) == n)
    ok("without a reply / long text / text message", not await P.handle_text(msg(-1, 3, "پورنه")) and not await P.handle_text(msg(-1, 3, "این پورنه", msg(-1, 9, **gif("B")))) and not await P.handle_text(msg(-1, 3, "پورنه", msg(-1, 9, "hi"))))
    ok("expired group", not await P.handle_text(msg(-9, 2, "پورنه", msg(-9, 9, **gif("B")))))
    # assistant: every group; group with porn protection off is left alone
    await P.handle_text(msg(-1, 5, "پورنه!", msg(-1, 50, **gif("C")))); await settle()
    ok("everywhere", await seen(-2, **gif("C")) and await seen(-1, **gif("C"))); ok("not where it is off", not await seen(-3, **gif("C"))); ok("text everywhere", "همهٔ گروپ" in calls[-1][1]["text"])
    # a group admin says it is fine here; the others keep the lesson
    await P.handle_text(msg(-2, 2, "سالمه", msg(-2, 50, **gif("C")))); await settle(); ok("fine here, bad elsewhere", not await seen(-2, **gif("C")) and await seen(-1, **gif("C")))
    lid = DB.execute("select max(id) from wk_teach_log").fetchone()[0]; q = Q("wp:Y:tu:%d" % DB.execute("select id from wk_teach_log where scope=0").fetchone()[0], -1, 1, 2); await H.on_callback(q); ok("owner of a group cannot undo a general lesson", q.a[0][1])
    # the word that is also ordinary talk
    calls.clear(); n = len(gone); r = msg(-1, 50, **gif("W")); c = msg(-1, 2, "خرابه", r); await P.handle_text(c); s = [x for x in calls if x[0] == "sendMessage"][0]
    ok("asks first, file stays", (-1, r.message_id) not in gone and len(btn(s)) == 6 and not await seen(-1, **gif("W")))
    await H.on_callback(Q("wp:Y:tk3:%s" % btn(s)[0].split(":")[-1], -1, NEXT[0], 2)); await settle(); e = [x for x in calls if x[0] == "editMessageText"][-1]
    ok("weapon learned", (-1, r.message_id) in gone and "اسلحه" in e[1]["text"] and await seen(-1, **gif("W")) and await seen(-1, **gif("W2")))
    # a waiting card about the same message is closed
    DB.execute("insert into wk_review(chat_id,user_id,name,keys,action,ts,status) values(-1,50,'x',?, 'hv:weapon:review',1,'gray')", (json.dumps({"mid": 777, "keys": []}),)); r = msg(-1, 50, **gif("B")); r.message_id = 777
    await P.handle_text(msg(-1, 2, "اسلحه است", r)); await settle(); ok("card closed", tuple(DB.execute("select status, actor from wk_review where keys like '%777%'").fetchone()) == ("del", "n2"))
    # fine after bad, in the same scope: also look-alikes; taken back = bad again
    await P.handle_text(msg(-1, 2, "سالمه", msg(-1, 2, **gif("W")))); await settle(); ok("fine after bad", not await seen(-1, **gif("W")) and not await seen(-1, **gif("W2")))
    lid = DB.execute("select max(id) from wk_teach_log").fetchone()[0]; await H.on_callback(Q("wp:Y:tu:%d" % lid, -1, 1, 2)); ok("bad again", await seen(-1, **gif("W")) and await seen(-1, **gif("W2")))
    # sticker pack
    st = lambda f, p="pk": dict(sticker=NS(file_id=f, file_unique_id=f, set_name=p)); calls.clear(); await P.handle_text(msg(-1, 3, "پورنه", msg(-1, 50, **st("S")))); await settle(); s = [x for x in calls if x[0] == "sendMessage"][0]
    ok("pack is offered, not blocked", len(btn(s)) == 2 and not await seen(-1, **st("S2"))); lid = btn(s)[0].split(":")[-1]; await H.on_callback(Q("wp:Y:tp:" + lid, -1, 5, 3)); ok("pack blocked here only", await seen(-1, **st("S2")) and not await seen(-2, **st("S2")))
    await H.on_callback(Q("wp:Y:tu:" + lid, -1, 5, 3)); ok("pack open again", not await seen(-1, **st("S2")) and not await seen(-1, **st("S")))
    # private chat: only the maker and his assistants
    W = sys.modules["wowner"]; ok("private, stranger", not await W.handle_private(msg(77, 77, "پورنه", msg(77, 77, **gif("D"))))); n = len(gone)
    ok("private, assistant", await W.handle_private(msg(5, 5, "پورنه", msg(5, 5, **gif("D"))))); await settle(); ok("private: learned everywhere, nothing deleted", await seen(-2, **gif("D")) and (5, MID[0]) not in gone)
    # unreadable file: the exact file is still learned
    await P.handle_text(msg(-1, 3, "پورنه", msg(-1, 50, **gif("ZZ")))); await settle(); PIC["ZZ"] = [pic(30)]; ok("unreadable", await seen(-1, **gif("ZZ")))
    ok("never a picture sent", not [c for c in calls if c[0] in ("sendPhoto", "sendAnimation", "sendVideo", "copyMessage", "forwardMessage")])
    ok("answer goes by itself", len(T._LATER) > 0); [t.cancel() for t in T._LATER.values()]
asyncio.run(main()); print("\n".join(bad)); print("log", logs[:6]); print("RESULT teach: %s (%d faults)" % ("OK" if not bad else "FAIL", len(bad))); sys.exit(bool(bad))
