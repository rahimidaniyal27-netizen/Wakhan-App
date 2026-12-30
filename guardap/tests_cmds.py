"""wkx / wfun / wtools / whelp with the real wpanel, wstats, wnewbie, wrank, wkowners and a stand-in Telegram.  python3 tests_cmds.py"""
import asyncio, copy, datetime, io, os, re, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
NS = types.SimpleNamespace
DB = sqlite3.connect(":memory:"); DB.row_factory = sqlite3.Row
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
DEV, CRE, SEN, ADM, MEMB, M2, BOT, GHOST, SPAMBOT, ANON = 1, 10, 21, 20, 30, 31, 99, 50, 60, 1087968824
CID = -1001
def U(i, nm=None, bot=None): return NS(id=i, first_name=("n%d" % i) if nm is None else nm, last_name="", username=None, is_bot=i in (BOT, SPAMBOT, ANON) if bot is None else bot)
def adm(i, st="administrator", edit=False, **k): return NS(user=U(i), status=st, can_be_edited=edit, custom_title=None, is_member=True, **{**dict(can_restrict_members=True, can_delete_messages=True, can_pin_messages=True, can_promote_members=True, can_invite_users=True), **k})
ADMINS = [adm(CRE, "creator"), adm(SEN), adm(ADM, edit=True), adm(BOT)]
G = {}
def group(cid): return G.setdefault(cid, {"id": cid, "s": {"seniors": [SEN], "locks": {}}, "lang": "fa", "paid_until": time.time() + 9e6})
def mod(n, **d): x = types.ModuleType(n); x.__dict__.update(d); sys.modules[n] = x; return x
async def member(bot, cid, uid): return next((a for a in ADMINS if a.user.id == uid), NS(status="member", user=U(uid), is_member=True))
WO = mod("wowners", APP=None, member=member, present=lambda m: bool(m), current=lambda cid: None, is_owner=lambda c, u: False)
async def authority(bot, cid, uid): return None
mod("wupgrade", authority=authority); mod("wstaff", is_staff=lambda u, c=None: u == DEV); kept = []; mod("wcleanup", keep=lambda c, m: kept.append(m)); mod("wexceptions", special=lambda c, u: u == 77, media_keys=lambda m: [], locks=None)
logs = []; warns = []
LOG = NS(info=lambda *a: logs.append(a), warning=lambda *a: warns.append(a))
class Bot:
    token = "x"; session = NS(middleware=lambda f: None)
    async def get_chat_administrators(s, cid): return ADMINS
    async def get_chat_member(s, cid, uid): return await member(s, cid, uid)
    async def download(s, fid, destination):
        from PIL import Image
        Image.new("RGB", (900, 300), (200, 30, 40)).save(destination, "JPEG" if fid == "ph" else "WEBP")
    async def send_sticker(s, cid, f, **k): SENT.append(("sticker", f.data, k)); return NS(message_id=7001)
    async def send_photo(s, cid, f, **k): SENT.append(("photo", f.data, k)); return NS(message_id=7002)
    async def restrict_chat_member(s, *a, **k): pass
bot = Bot(); SENT, CALLS, GONE = [], [], []
async def _del(b, cid, mid): GONE.append(mid)
async def punish(b, g, u, st, **k): CALLS.append(("punish", u.id, st)); return "اخطار 1"
async def noop(*a, **k): CALLS.append(("noop",) + a[1:])
APP = {"db": lambda: Ctx(), "group": group, "active": lambda g: g.get("on", True), "save": lambda g: None, "logit": lambda *a: logs.append(a), "_del": _del, "OWNER": DEV, "ME": {"id": BOT, "username": "b"}, "BOT": bot, "ADM": {CID: [0, {CRE}, 0, CRE]},
       "log": LOG, "notice": noop, "punish": punish, "unrestrict": noop, "porn_on": lambda g: 0, "admins": noop, "name_of": lambda u: u.first_name, "media_of": lambda m: None, "role": lambda c, u: None, "can_edit": lambda c, u: False, "is_admin": noop, "target_of": None}
WO.APP = APP
DB.execute("create table groups(chat_id integer, title text)"); DB.execute("insert into groups values(?, 'g')", (CID,)); DB.execute("create table daily(chat_id integer, day text, msgs integer, joins integer)"); DB.execute("create table wk_seen(chat_id integer, user_id integer, ts integer, joined integer, name text, username text)")
import re as _r; WP = mod("wpurge", COMMAND=_r.compile(r"^[/!]?(?:پاکسازی|پاک سازی)(?:@([A-Za-z0-9_]+))?$")); mod("wi18n", lang_of=lambda c: "fa", LANGS=()); import wbetray
import wpanel as P, wstats, wnewbie, wreply, wrank, wowner, wkowners, wkhyper
P.APP.update(APP); P._bot_cmd = lambda t: {"سکوت": "mute", "بن": "ban", "اخطار": "warn", "حذف": "del", "سنجاق": "pin", "چپ باش": "mute", "اخراج": "kick"}.get(" ".join(t.split(" ")[:2]) if t.startswith("چپ باش") else t.split(" ")[0])
P._tables(); [m.__dict__.__setitem__("P", P) or m.APP.update(APP) for m in (wstats, wnewbie, wreply, wrank, wowner, wbetray)]; wbetray._tables(); wstats.tables(); wnewbie._tables(); wreply._tables(); wrank._tables()
BANNED = set(); NOCHAT = []; NOPERM = []; MID = [9000]; FAILDEL = set()
async def api(b, method, _lang=None, **k):
    CALLS.append((method, k)); MID[0] += 1
    if method == "getChat" and NOCHAT: return False, "x"
    if method == "setChatPermissions" and NOPERM: return False, "not enough rights"
    if method == "getChat": return True, {"permissions": {"can_send_messages": True, "can_send_photos": False}, "pinned_message": {"message_id": 505}}
    if method == "getChatMember": return True, {"status": "kicked" if k["user_id"] in BANNED else "member", "user": {"id": k["user_id"], "first_name": "" if k["user_id"] == GHOST else "x"}}
    if method == "deleteMessages" and FAILDEL & set(k["message_ids"]): return False, "Bad Request: x"
    if method == "deleteMessage" and k["message_id"] in FAILDEL: return False, "no"
    if method == "exportChatInviteLink": return True, "https://t.me/+NEW"
    if k.get("ephemeral_message_parameters"): return True, {"ephemeral_message_id": MID[0]}
    return True, {"message_id": MID[0]}
P.api = api
import wkx as X, wfun as F, wtools as T, whelp as H
X.start = lambda: None
handled = []
async def old_text(m): handled.append(m.text); return False
P.handle_text_real = P.handle_text
P.handle_text = old_text
wkowners.install({"db": APP["db"], "log": LOG}, P)
X.install(APP, P); X.install(APP, P)
bad = []; count = [0]
def ok(n, c):
    count[0] += 1
    if not c: bad.append(n)
N = [100]
def msg(uid, text=None, reply=None, cid=CID, ago=0, **k):
    N[0] += 1
    d = dict(pinned_message=None, photo=None, animation=None, video=None, video_note=None, voice=None, audio=None, sticker=None, document=None, caption=None, via_bot=None, sender_chat=None, edit_date=None, new_chat_members=None, left_chat_member=None, media_group_id=None, entities=None, caption_entities=None, forward_origin=None, reply_markup=None)
    d.update(k); return NS(bot=bot, chat=NS(id=cid, type="supergroup" if cid < 0 else "private"), message_id=N[0], from_user=U(uid), text=text, reply_to_message=reply, date=datetime.datetime.fromtimestamp(time.time() - ago, datetime.timezone.utc), **d)
def out(): return [k.get("text", "") for m, k in [c for c in CALLS if isinstance(c[1], dict)] if m in ("sendMessage", "editMessageText", "editEphemeralMessageText")]
async def do(uid, text, reply=None, **k):
    F._RATE.clear(); T._W.clear(); CALLS.clear(); handled.clear(); m = msg(uid, text, reply, **k); r = await P.handle_text(m); await asyncio.sleep(0); t = out(); return r, (t[-1] if t else "")
def cb(uid, data, chat=CID, typ="supergroup", mid=5):
    ans = []
    async def answer(t="", **k): ans.append(t)
    return NS(bot=bot, from_user=U(uid), data=data, message=NS(chat=NS(id=chat, type=typ), message_id=mid), answer=answer, ans=ans)
def last(method): return next((k for m, k in reversed([c for c in CALLS if isinstance(c[1], dict)]) if m == method), None)
real_sleep = asyncio.sleep
async def main():
    ok("all parts ready %s" % warns, X.READY == ["wfun", "wtools", "wtrust", "whelp", "wcare"] and len(X.TEXT) == 3)
    # ---- texts without repeats
    seen = set()
    for i in range(28):
        r, t = await do(MEMB, "بیو غمگین"); seen.add(re.search(r"<code>(.*)</code>", t).group(1)); ok("bio style", "بیوی غمگین" in t)
    ok("28 different sad bios", len(seen) == 28)
    r, t = await do(MEMB, "بیو غمگین"); ok("goes on after all were shown", r and "<code>" in t)
    a = [F.pick(CID, "joke")[1] for _ in range(100)]; ok("100 different jokes", len(set(a)) == 100); b = [F.pick(CID, "joke")[1] for _ in range(40)]; ok("the next round has no early repeat", not set(b) & set(a[-40:]) and len(set(b)) == 40)
    ok("another group on its own", F.pick(-5, "joke"))
    r, t = await do(MEMB, "فکاهی"); ok("fukahi", r and t); r, t = await do(MEMB, "جوک کوتاه"); ok("short", r and t); r, t = await do(MEMB, "جوک ملا"); ok("mulla", r and "ملا" in t)
    for tx in ("بیو من رو ببین", "جوک نگو", "داستان من", "شعر بگو", "اصل موضوع این است", "ارز ندارم", "تاریخ تولد", "تولد مبارک", "قیمت نان", "فونت"): r, t = await do(MEMB, tx); ok("ordinary talk: " + tx, not r or tx == "فونت")
    k = P.KB([[1]]); r, t = await do(MEMB, "بیو"); mk = last("sendMessage")["reply_markup"]["inline_keyboard"]; ok("copy button without emoji", any(b.get("copy_text") for row in mk for b in row) and all("icon_custom_emoji_id" not in b for row in mk for b in row))
    F._RATE.clear(); q = cb(M2, "wp:Y:fn:bio:sad"); CALLS.clear(); await wkhyper.on_callback(q); ok("another one", last("editMessageText") and "غمگین" in last("editMessageText")["text"]); q = cb(M2, "wp:Y:fn:bio:sad"); CALLS.clear(); await wkhyper.on_callback(q); ok("not too fast", q.ans == ["کمی آهسته‌تر."] and not CALLS)
    for tx in ("شعر", "شعر حافظ", "داستان", "دیالوگ", "تاریخ"): r, t = await do(MEMB, tx); ok(tx, r and t)
    r, t = await do(MEMB, "جوک خاموش"); ok("a member cannot switch", not r and "fun_off" not in group(CID)["s"]); r, t = await do(CRE, "جوک خاموش"); ok("switched off", r and group(CID)["s"]["fun_off"] == ["joke"]); r, t = await do(MEMB, "جوک"); ok("silent", not r); await do(CRE, "فکاهی روشن"); r, t = await do(MEMB, "جوک"); ok("on again", r)
    group(CID)["on"] = False; r, t = await do(MEMB, "بیو"); ok("no plan: nothing", not r); group(CID)["on"] = True
    # ---- money
    async def get(u): return {"rates": {"USD": 1, "EUR": .8, "AFN": 70, "GBP": .7, "PKR": 280, "AED": 3.67, "TRY": 45}} if "er-api" in u else {"stats": {"usdt-rls": {"latest": "1200000"}}}
    F._get = get; r, t = await do(MEMB, "ارز"); ok("rates " + t[:60], r and "120,000" in t and "70" in t and "یورو: <b>0.8" in t and "exchangerate-api" in t); r, t = await do(MEMB, "ارز 100 یورو"); ok("amount " + t, "8,750" in t and "125" in t); r, t = await do(MEMB, "قیمت افغانی"); ok("one", r)
    async def dead(u): raise OSError
    F._MONEY.update(t=0, r={}); F._MONEY["try"] = 0; F._get = dead; r, t = await do(MEMB, "ارز"); ok("no network: says so", r and "گرفته نشد" in t)
    r, t = await do(MEMB, "فونت Ahmad"); ok("fonts", r and t.count("<code>") == 11); r, t = await do(MEMB, "فونت <b>ا"); ok("escaped", "<b>ا" not in t.split("کپی شود</b>")[1])
    # ---- points
    m0 = msg(M2, "سلام"); r, t = await do(MEMB, "+", m0); ok("plus", r and ">1<" in t); F_R = dict(F._RATE); r = await P.handle_text(msg(MEMB, "+", m0)); ok("10 minutes", "10 دقیقه" in out()[-1]); r, t = await do(M2, "+", m0); ok("not oneself", not r); r, t = await do(CRE, "منفی", m0); ok("minus", ">0<" in t); r, t = await do(MEMB, "+"); ok("without reply", not r); r, t = await do(MEMB, "لیست امتیاز"); ok("list", r)
    # ---- asl
    intro = msg(M2, "احمد، 25، <کابل>"); r, t = await do(MEMB, "تایید اصل", intro); ok("a member cannot confirm", not r and F.asl_get(CID, M2) is None); r, t = await do(ADM, "تایید اصل", intro); ok("an admin confirms", r and "ثبت شد" in t)
    asker = msg(MEMB, "اصل بده"); r, t = await do(M2, "اصل من", asker); ok("on the asker's message", r and "&lt;کابل&gt;" in t and "تایید: n20" in t and last("sendMessage")["reply_parameters"]["message_id"] == asker.message_id); r, t = await do(MEMB, "اصل من", asker); ok("none yet", "ثبت نیست" in t)
    r, t = await do(MEMB, "اصل", intro); ok("asl of him", r and "احمد" in t); r, t = await do(MEMB, "اصل"); ok("alone: talk", not r); r, t = await do(MEMB, "حذف اصل", intro); ok("not somebody else's", not r and F.asl_get(CID, M2)); r, t = await do(ADM, "لیست اصل"); ok("list", r and "احمد" in t); r, t = await do(M2, "حذف اصل"); ok("one's own", r and not F.asl_get(CID, M2))
    # ---- birthday
    d = X.now(CID); y, mo, dd = X.g2s(d.year, d.month, d.day); r, t = await do(MEMB, "تولد من %d %s" % (dd, F.AF[mo - 1])); ok("birthday " + t, r and "ثبت شد" in t); r, t = await do(M2, "تولد من 31 فبروری"); ok("no such day", r and "این‌طور" in t); r, t = await do(M2, "تولد من ۴ اپریل"); ok("persian digits", r and "4 اپریل" in t)
    r, t = await do(MEMB, "تولدها"); ok("today first", r and "امروز" in t); old_now = X.now; X.now = lambda c: old_now(c).replace(hour=9, minute=5); CALLS.clear(); await F.tick(bot); ok("said", "تولد" in (out() or [""])[-1]); CALLS.clear(); await F.tick(bot); ok("only once", not out()); X.now = old_now
    ok("30 hut in a short year", F.birth_today.__name__ and (DB.execute("insert into wk_birth values(-9, 1, 'a', 's', 12, 30)") and [u for u, _ in F.birth_today(-9, datetime.datetime(2026, 3, 20))] == [1]))
    ok("29 february", DB.execute("insert into wk_birth values(-8, 1, 'a', 'g', 2, 29)") and [u for u, _ in F.birth_today(-8, datetime.datetime(2027, 2, 28))] == [1] and not F.birth_today(-8, datetime.datetime(2028, 2, 28)))
    # ---- say, sticker
    r, t = await do(MEMB, "بگو: سلام"); ok("only admins", not r); r, t = await do(ADM, "بگو ببینم چرا نیامدی"); ok("talk of an admin", not r); r, t = await do(ADM, "بگو: سلام <b>بچه‌ها"); ok("says it", r and t == "سلام &lt;b&gt;بچه‌ها")
    asyncio.sleep = lambda s, *a: real_sleep(0)
    SENT.clear(); ph = msg(M2, photo=[NS(file_id="ph")]); r, t = await do(MEMB, "استیکر", ph); [await real_sleep(.05) for _ in range(6)]; ok("sticker", r and SENT and SENT[-1][0] == "sticker" and SENT[-1][1][:4] == b"RIFF" and SENT[-1][2]["reply_parameters"].allow_sending_without_reply is False and 7001 in kept)
    from PIL import Image; ok("512", max(Image.open(io.BytesIO(SENT[-1][1])).size) == 512)
    st = msg(M2, sticker=NS(file_id="st", is_animated=False, is_video=False)); r, t = await do(MEMB, "عکس کن", st); [await real_sleep(.05) for _ in range(6)]; ok("photo", SENT[-1][0] == "photo")
    # ---- cleaning
    ZZ = [i for i in P._whisper_bots()][0]
    ms = [msg(MEMB, "x", ago=300) for _ in range(5)] + [msg(M2, "y", ago=5000) for _ in range(120)]; wh = msg(MEMB, "نجوا", ago=100, via_bot=NS(id=ZZ)); pin = msg(MEMB, "pin", ago=50); pin.message_id = 505
    for m in ms + [wh, pin]: wstats.observe(m)
    ok("the whisper is never on the list", wh.message_id not in T.find(CID) and len(T.find(CID)) == 126); r, t = await do(MEMB, "حذف 10 دقیقه"); ok("a member: nothing", not r and not last("deleteMessages"))
    r, t = await do(ADM, "حذف 10 دقیقه"); ids = last("deleteMessages")["message_ids"]; ok("ten minutes: 5, not the pinned, not the whisper", r and sorted(ids) == sorted(m.message_id for m in ms[:5]) and "5 پیام پاک شد" in t)
    r, t = await do(ADM, "حذف 2 ساعت"); ok("many: asks first", r and "121 پیام" in t and not last("deleteMessages")); btn = [b["callback_data"] for row in (last("editEphemeralMessageText") or last("sendMessage"))["reply_markup"]["inline_keyboard"] for b in row if ":xk:" in b.get("callback_data", "")][0]
    q = cb(SEN, btn); await wkhyper.on_callback(q); ok("somebody else's button", q.ans == ["این برای شما نیست."]); q = cb(ADM, btn); CALLS.clear(); FAILDEL.add(ms[10].message_id); await wkhyper.on_callback(q); [await real_sleep(.02) for _ in range(20)]; ok("done, one could not go %s" % out()[-1:], "119 از 121" in out()[-1]); FAILDEL.clear(); q = cb(ADM, btn); await wkhyper.on_callback(q); ok("only once", "کهنه" in q.ans[0])
    for _ in range(3): wstats.observe(msg(M2, "z"))
    r, t = await do(ADM, "حذف پیام‌هایش", msg(M2, "z")); ok("his messages " + t, r and "3 پیام" in t); r, t = await do(ADM, "بن پاک", msg(M2, "z")); ok("ban and wipe " + t, r and last("banChatMember")["user_id"] == M2 and "3 پیامش" in t); r, t = await do(ADM, "بن پاک", msg(SEN, "z")); ok("not an admin", not last("banChatMember"))
    r, t = await do(ADM, "بن پاک روشن"); ok("owner only", r and "ban_wipe" not in group(CID)["s"]); await do(CRE, "بن پاک روشن"); wstats.observe(msg(M2, "z")); CALLS.clear(); P._record(CID, M2, "ban", 0); [await real_sleep(.02) for _ in range(5)]; kk = T.find(CID, 0, M2); ok("a kick does not wipe", kk); BANNED.add(M2); P._record(CID, M2, "ban", 0); [await real_sleep(.02) for _ in range(5)]; ok("every ban wipes", not T.find(CID, 0, M2)); BANNED.clear(); P._record(CID, M2, "mute", 0); await do(CRE, "بن پاک خاموش")
    r, t = await do(CRE, "پاکسازی خودکار 03:00"); await do(CRE, "پاکسازی خودکار رسانه 15"); ok("times %s" % group(CID)["s"].get("ac"), group(CID)["s"]["ac"] == [["03:00", "all"], ["15:00", "media"]]); r, t = await do(CRE, "پاکسازی خودکار 25:00"); ok("bad time", "این‌طور" in t); r, t = await do(CRE, "پاکسازی خودکار"); ok("page", "15:00" in t)
    wstats.observe(msg(MEMB, "z")); wstats.observe(msg(MEMB, photo=[1])); X.now = lambda c: old_now(c).replace(hour=15, minute=2); CALLS.clear(); await T.tick(bot); [await real_sleep(.02) for _ in range(5)]; ok("media only", len(last("deleteMessages")["message_ids"]) == 1); CALLS.clear(); await T.tick(bot); [await real_sleep(.02) for _ in range(5)]; ok("once a day", not last("deleteMessages")); X.now = old_now
    q = cb(CRE, "wp:Y:xa:03:00"); await wkhyper.on_callback(q); ok("one time out", group(CID)["s"]["ac"] == [["15:00", "media"]]); await do(CRE, "پاکسازی خودکار خاموش"); ok("off", group(CID)["s"]["ac"] == [])
    DB.executemany("insert into wk_seen values(?,?,?,?,?,?)", [(CID, GHOST, 1, 0, "", ""), (CID, MEMB, 2, 0, "", ""), (CID, ADM, 3, 0, "", "")]); r, t = await do(ADM, "پاکسازی دیلیت اکانت‌ها"); [await real_sleep(.02) for _ in range(10)]; ok("deleted accounts " + out()[-1], "1 اکانت" in out()[-1] and "هلپر" in out()[-1]); btn = [b["callback_data"] for row in (last("editEphemeralMessageText") or last("sendMessage"))["reply_markup"]["inline_keyboard"] for b in row if ":xk:" in b.get("callback_data", "")][0]
    CALLS.clear(); await wkhyper.on_callback(cb(ADM, btn)); [await real_sleep(.02) for _ in range(8)]; ok("out", last("banChatMember")["user_id"] == GHOST and last("unbanChatMember"))
    wstats.observe(msg(MEMB, new_chat_members=[U(SPAMBOT)])); r, t = await do(ADM, "پاکسازی ربات‌ها"); [await real_sleep(.02) for _ in range(10)]; ok("bots " + out()[-1], "1 ربات" in out()[-1])
    p2 = msg(MEMB, "old pin"); wstats.observe(p2); wstats.observe(msg(MEMB, pinned_message=p2)); ok("an older pin stays", p2.message_id not in T.find(CID)); x_ = msg(MEMB, "a"); wstats.observe(x_); NOCHAT.append(1); CALLS.clear(); ok("chat not read: nothing goes", await T.wipe(bot, CID, [x_.message_id]) == 0 and not last("deleteMessages")); NOCHAT.clear()
    P.set_lock(group(CID)["s"], "sticker", "delete"); SENT.clear(); await do(MEMB, "استیکر", ph); [await real_sleep(.05) for _ in range(4)]; ok("a locked kind is not made for a member", not SENT); P.set_lock(group(CID)["s"], "sticker", "free")
    # ---- timed lock
    await do(CRE, "قفل گروپ 2 ساعت"); group(CID)["s"].update(night=1, night_from=0, night_to=24); DB.execute("update wk_timer set due=1"); NOPERM.append(1); CALLS.clear(); await T.tick(bot); ok("no right: says so and tries again", T.timer_get(CID, "lock")[0] > time.time() and "حق" in out()[-1]); NOPERM.clear(); DB.execute("update wk_timer set due=1"); CALLS.clear(); await T.tick(bot); ok("opens at night too", last("setChatPermissions")["permissions"]["can_send_messages"] and not T.timer_get(CID, "lock")); group(CID)["s"].pop("night")
    r, t = await do(MEMB, "قفل گروپ 2 ساعت"); ok("no", not r); r, t = await do(CRE, "قفل گروپ 2 ساعت"); pm = last("setChatPermissions")["permissions"]; ok("closed " + t, r and pm["can_send_messages"] is False and "2 ساعت" in t and T.timer_get(CID, "lock")[1]["can_send_photos"] is False)
    r, t = await do(MEMB, "بازکردن گروپ"); ok("a member does not touch the clock", not r and T.timer_get(CID, "lock")); r, t = await do(CRE, "قفل گروپ 23 تا 7"); ok("the night lock is the old one", handled == ["قفل گروپ 23 تا 7"])
    DB.execute("update wk_timer set due=1"); CALLS.clear(); await T.tick(bot); pm = last("setChatPermissions")["permissions"]; ok("opens as it was", pm["can_send_messages"] and pm["can_send_photos"] is False and not T.timer_get(CID, "lock")); await do(CRE, "قفل گروپ 30 دقیقه"); r, t = await do(CRE, "بازکردن گروپ"); ok("by hand", not r and handled and not T.timer_get(CID, "lock"))
    # ---- limit
    r, t = await do(CRE, "لیمیت 3 در 30 دقیقه"); ok("limit " + t, group(CID)["s"]["lim"] == [3, 30]); GONE.clear(); CALLS.clear(); rs = [await wnewbie.check(msg(MEMB, "a")) for _ in range(5)]; ok("three pass %s" % rs, rs == [False] * 3 + [True] * 2 and len(GONE) == 2 and sum("سقف" in x for x in out()) == 1)
    ok("admins and special are free", not any([await wnewbie.check(msg(ADM, "a")) for _ in range(5)]) and not any([await wnewbie.check(msg(77, "a")) for _ in range(5)])); rs = [await wnewbie.check(msg(41, photo=[1], media_group_id="A")) for _ in range(6)] + [await wnewbie.check(msg(41, "a")) for _ in range(3)]; ok("an album is one %s" % rs, rs == [False] * 8 + [True]); await do(CRE, "لیمیت خاموش"); ok("off", not await wnewbie.check(msg(MEMB, "a")))
    # ---- numbers
    r, t = await do(MEMB, "آمار 10 نفر"); ok("top " + t[:150], r and "n30" in t and "عکس" in t); r, t = await do(CRE, "آمار خودکار 23:00"); ok("auto", group(CID)["s"]["as_t"] == "23:00"); X.now = lambda c: old_now(c).replace(hour=23, minute=1); CALLS.clear(); await T.tick(bot); ok("sent", any("آمار امروز" in x for x in out())); CALLS.clear(); await T.tick(bot); ok("once", not out()); X.now = old_now; await do(CRE, "آمار خودکار خاموش")
    # ---- link, forced add
    group(CID)["s"]["glink"] = "https://t.me/+OLD"; r, t = await do(CRE, "لینک جدید"); ok("new link", r and "+NEW" in t and group(CID)["s"]["glink"].endswith("NEW")); r, t = await do(ADM, "لینک جدید"); ok("not an admin", not last("exportChatInviteLink"))
    r, t = await do(CRE, "اد اجباری 3 برای 1 روز"); ok("for a day", group(CID)["s"]["fadd"] == 3 and "1 روز" in t); DB.execute("update wk_timer set due=1"); await T.tick(bot); ok("over", group(CID)["s"]["fadd"] == 0); r, t = await do(CRE, "اد اجباری 3"); ok("the old command stays", handled == ["اد اجباری 3"])
    # ---- locks
    L = lambda **k: {**k}; ok("locks known", P.LOCK_WORDS["متن"] == "text" and len([x for x in P.LK if x[0] == "text"]) == 1); ok("text", P.extra_hit(msg(MEMB, "سلام"), {"text": 1}) == "text" and P.extra_hit(msg(MEMB, "سلام", via_bot=NS(id=ZZ)), {"text": 1}) is None and P.extra_hit(msg(MEMB, "سلام"), {}) is None)
    ok("command", P.extra_hit(msg(MEMB, "/start"), {"command": 1}) == "command" and P.extra_hit(msg(MEMB, "s/s"), {"command": 1}) is None); ok("long", P.extra_hit(msg(MEMB, "آ ب " * 101), {"long": 1}) == "long"); ok("round video", P.extra_hit(msg(MEMB, video_note=1), {"vnote": 1}) == "vnote"); ok("moving sticker", P.extra_hit(st, {"asticker": 1}) is None and P.extra_hit(msg(M2, sticker=NS(is_animated=True, is_video=False)), {"asticker": 1}) == "asticker")
    P._apply(CID, CRE, "همه قفل", lambda s: [P.set_lock(s, k, "delete") for k, *_ in P.LK]); ok("«all» leaves plain text free", P.lock_state(group(CID)["s"], "text") == "free" and P.lock_state(group(CID)["s"], "vnote") == "delete"); P._apply(CID, CRE, "همه آزاد", lambda s: [P.set_lock(s, k, "free") for k, *_ in P.LK]); ok("free", P.lock_state(group(CID)["s"], "vnote") == "free")
    # ---- the unnamed admin
    an = lambda t, r=None, sc=CID: msg(ANON, t, r, sender_chat=NS(id=sc)); CALLS.clear(); ok("off by itself", not await wnewbie.check(an("بن", msg(M2, "a"))) and not last("banChatMember")); r, t = await do(CRE, "ادمین ناشناس روشن"); ok("on", group(CID)["s"]["anon_ok"] == 1)
    CALLS.clear(); ok("ban", await wnewbie.check(an("بن", msg(M2, "a"))) and last("banChatMember")["user_id"] == M2); CALLS.clear(); await wnewbie.check(an("بن", msg(SEN, "a"))); ok("never an admin", not last("banChatMember")); CALLS.clear(); ok("a channel is not an admin", not await wnewbie.check(an("بن", msg(M2, "a"), -777)) and not CALLS)
    CALLS.clear(); await wnewbie.check(an("سکوت 2 ساعت", msg(M2, "a"))); ok("mute with time", 7000 < last("restrictChatMember")["until_date"] - time.time() < 7300); CALLS.clear(); await wnewbie.check(an("اخطار", msg(M2, "a"))); ok("warn", ("punish", M2, "warn") in CALLS); await wnewbie.check(an("قفل لینک")); ok("lock", P.lock_state(group(CID)["s"], "link") == "delete"); CALLS.clear(); ok("a sentence is no command", not await wnewbie.check(an("بن علی", msg(M2, "a"))) and not CALLS); CALLS.clear(); ok("two words", await wnewbie.check(an("چپ باش", msg(M2, "a"))) and last("restrictChatMember")); CALLS.clear(); await wnewbie.check(an("حذف", wh)); ok("the unnamed admin can not delete a whisper", not last("deleteMessages")); CALLS.clear(); await wnewbie.check(an("سکوت 0 دقیقه", msg(M2, "a"))); ok("0 minutes", not last("restrictChatMember")); ok("no ranks", not await wnewbie.check(an("تنظیم مالک", msg(M2, "a"))))
    # ---- treacherous admins
    import wtrust as W; B = wbetray; s = group(CID)["s"]; GON = []
    cmu = lambda a, v, o, n, edit=False, **k: NS(chat=NS(id=CID, type="supergroup"), from_user=U(a), old_chat_member=adm(v, o, edit, can_change_info=True, **k) if o == "administrator" else NS(user=U(v), status=o, is_member=True, can_send_messages=True), new_chat_member=adm(v, n) if n == "administrator" else NS(user=U(v), status=n, is_member=True, can_send_messages=False))
    prom = lambda: [k for m, k in [c for c in CALLS if isinstance(c[1], dict)] if m == "promoteChatMember"]
    def clean(): CALLS.clear(); B._EV.clear(); B._SENT.clear(); B._ALLOW.clear(); W._PUR.clear()
    clean(); [await B.on_member(bot, cmu(ADM, 300 + i, "member", "kicked")) for i in range(6)]; ok("default: six bans, out", prom() and prom()[-1]["user_id"] == ADM and any("همان لحظه عزلش کرد" in x for x in out()))
    clean(); s["ab_kick"] = "warn"; [await B.on_member(bot, cmu(ADM, 300 + i, "member", "kicked")) for i in range(6)]; ok("warn: only told", not prom() and any("قانون تو" in x for x in out())); clean(); s["ab_kick"] = "off"; [await B.on_member(bot, cmu(ADM, 300 + i, "member", "kicked")) for i in range(9)]; ok("off: nothing", not out()); s.pop("ab_kick")
    clean(); await B.on_member(bot, cmu(ADM, 301, "member", "administrator")); ok("names an admin: told", not prom() and any("ادمین کرد" in x for x in out())); clean(); s["ab_promote"] = "remove"; await B.on_member(bot, cmu(ADM, 301, "member", "administrator")); t = out()[-1]; ok("names an admin: out", prom()[-1]["user_id"] == ADM and "عزلش کرد" in t and any("wp:X:rp:" in b.get("callback_data", "") for r_ in last("sendMessage")["reply_markup"]["inline_keyboard"] for b in r_)); clean(); await B.on_member(bot, cmu(SEN, 301, "member", "administrator")); ok("made by hand: said honestly", not prom() and "نتوانست" in out()[-1]); clean(); await B.on_member(bot, cmu(CRE, 301, "member", "administrator")); ok("the owner is free", not prom()); s["abm"] = 0; clean(); await B.on_member(bot, cmu(ADM, 301, "member", "administrator")); ok("switched off: only told", not prom() and out()); s["abm"] = 1; s.pop("ab_promote")
    clean(); s["ab_info"] = "remove"; m_ = msg(ADM); m_.new_chat_title = "x"; m_.new_chat_photo = None; await B.on_message(m_); ok("name changed: out", prom() and "نام گروپ" in out()[-1]); s.pop("ab_info"); clean(); s["ab_bot"] = "remove"; await B.on_my_member(bot, NS(chat=NS(id=CID, type="supergroup"), from_user=U(ADM), old_chat_member=adm(BOT), new_chat_member=adm(BOT, can_delete_messages=False))); ok("took a right of the bot: out", prom()); s.pop("ab_bot")
    clean(); await W.purged(bot, CID, U(ADM), 200); ok("200: quiet", not out()); await W.purged(bot, CID, U(ADM), 150); ok("350: told", "350 پیام" in out()[-1] and not prom()); clean(); await W.purged(bot, CID, U(CRE), 900); ok("not the owner", not out()); s["ab_purge"] = "remove"; await W.purged(bot, CID, U(ADM), 400); ok("out", prom()); s.pop("ab_purge")
    P._apply(CID, SEN, "پیش‌تنظیم باز", lambda s_: s_.update(abm=0, ab_kick="off", x1=1)); ok("a senior can not switch it off by any way", s["abm"] == 1 and "ab_kick" not in s and s["x1"] == 1); r, t = await do(SEN, "ضد خیانت خاموش"); ok("nor by text", r and "فقط مالک" in t)
    r, t = await do(CRE, "قانون خیانت"); ok("rules " + t[:60], r and "عزل" in t); q = cb(CRE, "wp:Y:zr:ab_promote"); await wkhyper.on_callback(q); ok("next", s["ab_promote"] == "remove"); q = cb(SEN, "wp:Y:zr:ab_promote"); await wkhyper.on_callback(q); ok("only the owner", s["ab_promote"] == "remove" and "مالک" in q.ans[0]); s.pop("ab_promote")
    clean(); C2 = cmu(CRE, SEN, "administrator", "member", can_promote_members=True); ok("not armed: the old way", not await W.adopt(bot, C2)); r, t = await do(CRE, "امن کردن ادمین‌ها"); ok("page " + t[:80], r and "id=21" in t and "id=20" not in t); await wkhyper.on_callback(cb(CRE, "wp:Y:zs:1")); ok("armed", W.armed(s and group(CID)) > 3500); clean(); ok("a safe one taken out stays out", not await W.adopt(bot, cmu(CRE, ADM, "administrator", "member", True))); ok("out of the group: no", not await W.adopt(bot, cmu(CRE, SEN, "administrator", "kicked"))); ok("not by an admin", not await W.adopt(bot, cmu(ADM, SEN, "administrator", "member"))); await wrank.on_member(bot, C2); p_ = prom()[-1]; ok("appointed again, without «add admins»", p_["user_id"] == SEN and p_["can_delete_messages"] and p_["can_promote_members"] is False and "امن شد" in out()[-1]); await wkhyper.on_callback(cb(CRE, "wp:Y:zs:0")); ok("off", not W.armed(group(CID)))
    clean(); await do(CRE, "ادمین ناشناس روشن"); [await wnewbie.check(an("بن", msg(320 + i, "a"))) for i in range(6)]; ok("the unnamed one is counted", any("ناشناس" in x and "6 نفر" in x for x in out())); clean()
    # ---- the cleaning panel
    for k_ in (dict(photo=[1]), dict(photo=[1]), dict(animation=1)): wstats.observe(msg(MEMB, **k_))
    kb_ = lambda: [b for row in (last("editEphemeralMessageText") or last("sendMessage"))["reply_markup"]["inline_keyboard"] for b in row]
    r, t = await do(ADM, "پاکسازی"); ok("panel " + t[:40], r and "هنوز هیچ" in t and not any("xg" in b.get("callback_data", "") for b in kb_())); nph = len(T.chosen(CID, 1, 47))
    CALLS.clear(); await wkhyper.on_callback(cb(ADM, "wp:Y:xp:1:47")); g_ = [b for b in kb_() if ":xg:" in b.get("callback_data", "")]; ok("photo picked", g_ and "%d پیام" % nph in g_[0]["text"]); CALLS.clear(); await wkhyper.on_callback(cb(ADM, g_[0]["callback_data"])); ok("asks", "%d پیام پاک شود" % nph in out()[-1] and "عکس" in out()[-1]); j_ = [b["callback_data"] for b in kb_() if ":xk:" in b.get("callback_data", "")][0]; CALLS.clear(); await wkhyper.on_callback(cb(ADM, j_)); [await real_sleep(.02) for _ in range(6)]; ok("only the photos went", not T.chosen(CID, 1, 47) and len(T.chosen(CID, 4, 47)) >= 1)
    q = cb(MEMB, "wp:Y:xg:511:47"); await wkhyper.on_callback(q); ok("not a member", "نداری" in q.ans[0]); r, t = await do(ADM, "پاکسازی گیف 2 ساعت"); ok("by command " + t, r and "گیف" in t and "2 ساعت" in t); r, t = await do(MEMB, "پاکسازی"); ok("member: nothing", not r); r, t = await do(ADM, "پاکسازی لیست سکوت"); ok("the list command stays", handled == ["پاکسازی لیست سکوت"]); r, t = await do(ADM, "پاکسازی خانه"); ok("talk", not r); r, t = await do(CRE, "پاکسازی قدیمی"); ok("the old one", handled == ["پاکسازی قدیمی"] and WP.COMMAND.match("پاکسازی قدیمی") and not WP.COMMAND.match("پاکسازی")); r, t = await do(CRE, "پاکسازی خودکار"); ok("auto stays", "پاکسازی خودکار" in t)
    CALLS.clear(); T._W.clear(); await wkhyper.on_callback(cb(ADM, "wp:Y:xd:0")); [await real_sleep(.02) for _ in range(10)]; ok("deleted accounts from the panel", any("اکانت" in x for x in out())); await wkhyper.on_callback(cb(CRE, "wp:Y:xo")); ok("auto from the panel", "پاکسازی خودکار" in out()[-1])
    # ---- short names
    for who, sh, lg in ((CRE, "برگشت", "برگرداندن بن"), (ADM, "ورود روشن", "ورود با تأیید روشن"), (MEMB, "یادآوری ۲", "یادآوری 2 ساعت"), (MEMB, "یاداوری 30 چای با احمد", "یادآوری 30 دقیقه چای با احمد"), (MEMB, "یادآوری 2 روز متن", "یادآوری 2 روز متن"), (MEMB, "یادآوری ساعت 21:30 متن", "یادآوری ساعت 21:30 متن"), (MEMB, "اوقات نماز کابل", "اوقات نماز کابل")): r, t = await do(who, sh); ok("short %s %s" % (sh, handled), handled == [lg])
    for who, sh in ((MEMB, "برگشت"), (MEMB, "نماز بخوان"), (MEMB, "یادش بخیر"), (MEMB, "ورود روشن"), (ADM, "خیانت"), (SEN, "امن"), (MEMB, "خیانت"), (MEMB, "پاکش"), (ADM, "حذف همه")): r, t = await do(who, sh); ok("talk %s" % sh, not r and handled == [sh])
    r, t = await do(CRE, "خیانت"); ok("short rules", r and "قانون ضد خیانت" in t); r, t = await do(CRE, "امن"); ok("short safe", r and "ادمین" in t); r, t = await do(CRE, "لیمیت 10 30"); ok("short limit", group(CID)["s"]["lim"] == [10, 30]); await do(CRE, "لیمیت خاموش"); r, t = await do(CRE, "اد 3 1 روز"); ok("short add", group(CID)["s"]["fadd"] == 3); group(CID)["s"]["fadd"] = 0; T.timer(CID, "fadd", 0)
    r, t = await do(CRE, "آمار 23"); ok("short numbers", group(CID)["s"]["as_t"] == "23:00"); await do(CRE, "آمار خاموش"); ok("off", group(CID)["s"]["as_t"] == ""); r, t = await do(MEMB, "تولد 15 حمل"); ok("short birthday", r and "ثبت" in t); wstats.observe(msg(MEMB, "zz")); r, t = await do(ADM, "حذف همه", msg(MEMB, "zz")); ok("short wipe", r and "پاک شود" in t)
    REAL = [a for a in ADMINS]; ANONON = [True]
    async def api2(b_, method, _lang=None, **k):
        if method == "promoteChatMember":
            ADMINS[:] = [a for a in ADMINS if a.user.id != k["user_id"]]
            if k.get("can_manage_chat"): ADMINS.append(adm(k["user_id"], edit=True, is_anonymous=bool(k.get("is_anonymous")) and ANONON[0]))
        return await api(b_, method, _lang, **k)
    P.api = api2; group(CID)["s"]["anon_ok"] = 0
    r, t = await do(CRE, "ادمین ناشناس"); ok("nobody named: the list " + t[:60], r and "هیچ ادمینی ناشناس نیست" in t and not last("promoteChatMember")); r, t = await do(ADM, "ادمین ناشناس", msg(M2, "a")); ok("not by an admin", not last("promoteChatMember")); r, t = await do(MEMB, "ادمین ناشناس", msg(M2, "a")); ok("nor a member", not r)
    r, t = await do(CRE, "ادمین ناشناس", msg(M2, "a")); p_ = last("promoteChatMember"); ok("becomes one " + t[:60], p_["user_id"] == M2 and p_["is_anonymous"] and p_["can_delete_messages"] and not p_.get("can_promote_members") and "ناشناس شد" in t and group(CID)["s"]["anon_ok"]); r, t = await do(CRE, "ادمین ناشناس", msg(SEN, "a")); ok("made by hand: said", not last("promoteChatMember") and "دستی" in t)
    clean(); [await wnewbie.check(an("بن", msg(360 + i, "a"))) for i in range(6)]; ok("a treacherous unnamed admin is found and put out", any(k["user_id"] == M2 and not k.get("can_manage_chat") for k in prom()) and "id=%d" % M2 in out()[-1] + out()[-2]); ok("he is out", not [a for a in ADMINS if a.user.id == M2])
    clean(); await do(CRE, "ادمین ناشناس", msg(M2, "a")); r, t = await do(CRE, "عزل ناشناس"); ok("the only one, out " + t[:60], prom()[-1]["user_id"] == M2 and "برداشته شد" in t and not group(CID)["s"]["anon_ok"])
    await do(CRE, "ادمین ناشناس", msg(M2, "a")); await do(CRE, "ادمین ناشناس", msg(MEMB, "a")); clean(); r, t = await do(CRE, "عزل ناشناس"); ok("two: choose", not prom() and "id=%d" % M2 in t and "id=%d" % MEMB in t); await wkhyper.on_callback(cb(ADM, "wp:Y:zh:%d" % M2)); ok("not an admin's button", not prom()); await wkhyper.on_callback(cb(CRE, "wp:Y:zh:%d" % M2)); ok("chosen", prom()[-1]["user_id"] == M2 and group(CID)["s"]["anon_ok"]); r, t = await do(CRE, "عزل ناشناس", msg(MEMB, "a")); ok("by reply", prom()[-1]["user_id"] == MEMB and not group(CID)["s"]["anon_ok"])
    ANONON[0] = False; r, t = await do(CRE, "ادمین ناشناس", msg(M2, "a")); ok("Telegram did not hide him: said", "ناشناس ماندن" in t); ADMINS[:] = REAL; P._ADMS.clear(); P.api = api; clean()
    # ---- configure and help
    DB.execute("insert into wk_owners(chat_id, user_id, plus, name, actor, ts) values(?, 44, 1, 'n44', 1, 1)", (CID,)); wkowners._C.clear(); CALLS.clear(); P.SESS.clear(); await P._configure(msg(CRE, "پیکربندی"), group(CID)); t = out()[-1]; ok("everybody by name " + t, all("id=%d" % i in t for i in (CRE, SEN, ADM, 44, BOT)) and t.index("id=20") > t.index("از طریق ربات") and "مالک+" in t)
    ADMINS.append(adm(34)); P._ADMS.clear(); CALLS.clear(); await P._configure(msg(CRE, "پیکربندی"), group(CID)); t = out()[-1]; ok("made by hand", t.index("id=34") > t.index("دستی از تلگرام"))
    allc = []
    flat = lambda k: [b for r in k["inline_keyboard"] for b in r]
    for s_ in H.sections(True):
        t, k = await P.page_help(bot, CID, CRE, s_[0]); allc.append(t); n = len(re.sub(r"<[^>]+>", "", t)); en = len(re.findall(r"<(?:b|i|code|tg-emoji)\b", t))
        ok("page %s fits %d letters %d entities" % (s_[0], n, en), n < 4000 and en < 90); ok("no box, no code " + s_[0], "<blockquote" not in t and "<b><code" not in t)
        ok("every line starts from the right " + s_[0], all(l.startswith("\u200f") for l in t.split("\n") if l)); ok("one line each " + s_[0], all(len(re.sub(r"<[^>]+>", "", l)) < 64 for l in t.split("\n")))
        ok("ways on " + s_[0], {b["callback_data"] for b in flat(k)} >= {"wp:h:z0", "wp:s", "wp:x"} and all(len(b.get("callback_data", "").encode()) <= 64 for b in flat(k)))
    ok("every command is there", all(("<code>%s</code>" % X.h(c)) in " ".join(allc) for *_, rows in H.CMDS for c, _, _ in rows))
    for z in (None, "z0", "z5"):
        t, k = await P.page_help(bot, CID, CRE, z); ok("menu", [b["callback_data"] for b in flat(k)].count("wp:h:m") == 1 and sum(b.get("callback_data", "").startswith("wp:h:") for b in flat(k)) == 10)
        ok("four are red, the others grey", [b.get("style") for b in flat(k) if b["callback_data"].startswith("wp:h:")].count("danger") == 4 and not any(b.get("style") == "primary" for b in flat(k)))
    t, k = await P.page_help(bot, CID, MEMB); ok("a member: only his sections", {b["callback_data"] for b in flat(k)} == {"wp:h:%s" % x for x in "rwtfes"} | {"wp:x"})
    mt_ = " ".join([(await P.page_help(bot, CID, MEMB, x))[0] for x in "rwtfes"]); ok("a member sees only his", "<code>بیو</code>" in mt_ and not any("<code>%s</code>" % c in mt_ for c in ("سکوت", "تایید اصل", "ترفیع", "تنظیمات", "بگو: متن")))
    t, k = await P.page_help(bot, CID, MEMB, "m"); ok("a member at an admin page gets something", bool(t))
    t, k = await P.page_help(bot, CID, CRE, None, "لیمیت"); ok("search", "لیمیت 10 30" in t and "wp:h:l" in [b["callback_data"] for b in flat(k)]); t, k = await P.page_help(bot, CID, CRE, None, "سکوت"); ok("the word itself comes first", t.index("<code>سکوت</code>:") < t.index("سکوت 2"))
    t, k = await P.page_help(bot, CID, MEMB, None, "سکوت"); ok("a member finds nothing of the admins", "پیدا نشد" in t); t, k = await P.page_help(bot, CID, CRE, None, "<b>x&"); ok("search is escaped", "&lt;b&gt;x&amp;" in t)
    CALLS.clear(); ok("private", await wowner.handle_private(msg(CRE, "راهنما", cid=CRE)) and "چهار نکته" in out()[-1]); c_ = last("sendMessage"); ok("private: mini app button, no close", "web_app" in str(c_) and "wp:x" not in str(c_))
    CALLS.clear(); await wowner.handle_private(msg(CRE, "راهنما سکوت", cid=CRE)); ok("private search", "حذف سکوت" in out()[-1]); CALLS.clear(); await wowner.handle_private(msg(MEMB, "/help", cid=MEMB)); ok("private, a member", "wp:Y:hp:f" in str(last("sendMessage")) and "wp:Y:hp:m" not in str(last("sendMessage")))
    for d_ in ("m", "z0", "0", "1", "zz"):
        CALLS.clear(); await wkhyper.on_callback(cb(CRE, "wp:Y:hp:" + d_, CRE, "private")); ok("private page " + d_, last("editMessageText"))
    CALLS.clear(); await wkhyper.on_callback(cb(CRE, "wp:Y:hs:0", CRE, "private")); ok("from the start message", last("sendMessage"))
    # ---- every command of the help is known to somebody
    w_ = [w for w in warns if "clean list" not in str(w) and "chat not read" not in str(w)]; ok("no warnings %s" % w_[:4], not w_); ok("everything balanced", all(t.count("<b>") == t.count("</b>") and t.count("<blockquote") == t.count("</blockquote>") for t in allc))
    for t_ in list(X._T): t_.cancel()
asyncio.run(main()); print("\n".join(bad)); print("RESULT cmds: %s (%d checks, %d faults)" % ("OK" if not bad else "FAIL", count[0], len(bad))); sys.stdout.flush(); os._exit(bool(bad))
