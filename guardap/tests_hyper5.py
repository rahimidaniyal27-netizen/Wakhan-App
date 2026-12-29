"""wkhyper rev 5: the cards, with a made-up bot and a small database. python3 tests_hyper5.py"""
import asyncio, io, json, os, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wkhyper as H
import wpanel as RP
DB = sqlite3.connect(":memory:"); 
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
DB.executescript("create table wakhan_moderation_labels(scope,k,label,actor,ts,primary key(scope,k)); create table wakhan_clean_media(scope,kind,asset,actor,ts,primary key(scope,kind,asset));")
calls = []; NEXT = [100]; FAIL = set(); logs = []
async def api(bot, method, _lang=None, **k):
    calls.append((method, k))
    if method in FAIL: return False, "Bad Request: x"
    NEXT[0] += 1; return True, ({"message_id": NEXT[0]} if method.startswith("send") else True)
P = types.SimpleNamespace(api=api, E=lambda n, f: '<tg-emoji emoji-id="1">%s</tg-emoji>' % f, B=RP.B, KB=RP.KB, _plain_text=RP._plain_text, _plain_kb=RP._plain_kb, _emoji_err=RP._emoji_err, _log=lambda m: logs.append(m))
async def rights_of(bot, cid, uid): return ({"ban"}, "admin") if uid != 66 else (set(), None)
P.rights_of = rights_of; H.P = P
H.APP = dict(db=lambda: Ctx(), logit=lambda *a: None, OWNER=1, notice=None, unrestrict=None, group=lambda c: {"s": {}}); H._tables()
for n, d in (("wbetray", {}), ("wi18n", {"LANGS": ("ps", "en"), "lang_of": lambda c: "fa"}), ("wexceptions", {"media_keys": lambda m: [("file", "u1")]}), ("wlog", {"cats": lambda s: {"prot": 1}}), ("wstaff", {"is_staff": lambda u: False})):
    x = types.ModuleType(n); x.__dict__.update(d); sys.modules[n] = x
async def creator(bot, cid): return types.SimpleNamespace(id=2)
sys.modules["wbetray"]._creator = creator
from PIL import Image
class Bot:
    up = []
    async def get_chat(s, c): return types.SimpleNamespace(title="NIGHT <CLUB>")
    async def delete_message(s, c, m): calls.append(("del_group", {"chat_id": c, "message_id": m})); return True
    async def download(s, fid, destination): Image.new("RGBA", (128, 100), (255, 0, 0, 90)).save(destination, "WEBP")
    async def send_photo(s, chat, f, **k): s.up.append((chat, len(f.data), k)); NEXT[0] += 1; return types.SimpleNamespace(message_id=NEXT[0])
bot = Bot(); NS = types.SimpleNamespace; bad = []
def ok(n, c):
    if not c: bad.append(n)
def msg(**k): return NS(chat=NS(id=-1005551, title="NIGHT <CLUB>"), message_id=77, from_user=NS(id=9, first_name="حامد"), **k)
g = lambda ch=None: {"id": -1005551, "s": {"log_chat": ch}}
class Q:
    def __init__(s, data, chat, mid, uid=2): s.bot = bot; s.from_user = NS(id=uid, first_name="Ahmad"); s.data = data; s.message = NS(chat=NS(id=chat), message_id=mid); s.a = []
    async def answer(s, t, show_alert=False): s.a.append((t, show_alert))
async def main():
    V = dict(cat="weapon", action="review", score=.67)
    await H.card(bot, msg(animation=NS(file_id="G")), g(), None, V, "gray")
    s = [c for c in calls if c[0].startswith("send")]; cap = s[0][1]["caption"]
    ok("gif to maker and owner", [c[0] for c in s] == ["sendAnimation"] * 2 and {c[1]["chat_id"] for c in s} == {1, 2} and all(c[1]["has_spoiler"] for c in s))
    ok("short text: " + cap, cap.count("\n") == 1 and "اسلحه؟" in cap and "67%" in cap and "حامد" in cap and "پیام پاک نشده" not in cap)
    kb = s[0][1]["reply_markup"]["inline_keyboard"]; ok("three buttons", len(kb) == 2 and len(kb[0]) == 2 and kb[1][0]["url"] == "https://t.me/c/5551/77")
    rid = DB.execute("select max(id) from wk_review").fetchone()[0]; mids = DB.execute("select chat_id, mid from wk_hv_dm where rid=?", (rid,)).fetchall(); ok("both numbers kept", len(mids) == 2)
    calls.clear(); q = Q("wp:Y:ok:%d" % rid, 2, dict(mids)[2]); await H.on_callback(q)
    t = [c[1] for c in calls if c[0] == "sendMessage"]; ok("replaced in both chats", len([c for c in calls if c[0] == "deleteMessage"]) == 2 and len(t) == 2 and all("سالم بود" in x["text"] and "تصمیم" in x["text"] and "Ahmad" in x["text"] and x["reply_markup"]["inline_keyboard"] == [] for x in t))
    calls.clear(); m2 = dict(DB.execute("select chat_id, mid from wk_hv_dm where rid=?", (rid,)).fetchall()); q = Q("wp:Y:del:%d" % rid, 1, 5555, 1); await H.on_callback(q)
    ok("second press on an old card shows the outcome, nothing is deleted in the group", q.a[0][1] and not any(c[0] == "del_group" for c in calls) and any(c[0] == "deleteMessage" and c[1]["message_id"] == 5555 for c in calls))
    # delete: message in the group goes, card says so; card older than 48 h is edited
    calls.clear(); await H.card(bot, msg(photo=[NS(file_id="P")]), g(), None, dict(V, cat="gore"), "gray"); rid += 1; FAIL.add("deleteMessage"); q = Q("wp:Y:del:%d" % rid, 2, 1); await H.on_callback(q); FAIL.clear()
    ok("deleted in the group", any(c[0] == "del_group" and c[1]["message_id"] == 77 for c in calls)); e = [c[1] for c in calls if c[0] == "editMessageCaption"]; ok("old card edited without buttons", len(e) >= 2 and all("پاک شد" in x["caption"] and not x["reply_markup"]["inline_keyboard"] for x in e))
    # sticker: preview is uploaded
    calls.clear(); Bot.up.clear(); await H.card(bot, msg(sticker=NS(file_id="S", is_animated=True, is_video=False, thumbnail=NS(file_id="T"))), g(), None, V, "gray"); ok("sticker preview uploaded %s %s" % (len(Bot.up), logs[-1:]), len(Bot.up) == 2 and Bot.up[0][1] > 500 and Bot.up[0][2]["has_spoiler"])
    # child categories: never the picture
    for cat, ch in (("child_abuse", None), ("child_sexual", -100777)):
        calls.clear(); Bot.up.clear(); await H.card(bot, msg(photo=[NS(file_id="P")]), g(ch), None, dict(V, cat=cat), "gray"); ok("no picture for " + cat, not Bot.up and [c[0] for c in calls if c[0].startswith("send")] and all(c[0] == "sendMessage" for c in calls if c[0].startswith("send")))
    calls.clear(); await H.card(bot, msg(photo=[NS(file_id="P")]), g(), None, dict(V, child=.99), "gray"); ok("no picture when a child may be in it", all(c[0] == "sendMessage" for c in calls if c[0].startswith("send")))
    # log channel, removed by the bot, then "it was wrong"
    async def notice(*a): calls.append(("notice", {}))
    H.APP["notice"] = notice; calls.clear(); await H.card(bot, msg(video=NS(file_id="V")), g(-100777), None, dict(V, action="delete", cat="drugs", score=.9), "open"); r = DB.execute("select id, log_mid from wk_review order by id desc limit 1").fetchone()
    ok("channel card", calls[0][0] == "sendVideo" and calls[0][1]["chat_id"] == -100777 and "پاک شد" in calls[0][1]["caption"] and r[1] > 0); q = Q("wp:Y:no:%d" % r[0], -100777, r[1]); await H.on_callback(q); ok("wrong: undone", "اشتباه بود" in [c[1] for c in calls if c[0] == "sendMessage"][-1]["text"] and q.a == [("برگردانده شد", False)])
    calls.clear(); q = Q("wp:Y:ok:%d" % r[0], 5, 5, 66); await H.on_callback(q); ok("a stranger can do nothing", q.a[0][1] and not calls)
asyncio.run(main()); print("\n".join(bad)); print("log", logs[:3]); print("RESULT hyper5: %s (%d faults)" % ("OK" if not bad else "FAIL", len(bad))); sys.exit(bool(bad))
