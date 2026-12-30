"""wcare: undo of a removed message, closing and cleaning by button, the people of before; and the new pages of the mini app.  python3 tests_care.py [shots]"""
import asyncio, json, os, re, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
bad, cnt = [], [0]
def ok(n, v):
    cnt[0] += 1
    if not v: bad.append("FAULT " + n)
DB = sqlite3.connect(":memory:", check_same_thread=False); DB.row_factory = sqlite3.Row
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
import wkx as X, wcare as C, wtools as T, wtrust
now = int(time.time()); CID = -100777
DB.executescript("""create table logs(id integer primary key, chat_id, user_id, kind, detail, ts); create table wk_x_done(chat_id integer, k text, ts integer, primary key(chat_id,k));
 create table users(user_id integer, lang text, ts integer); create table profile_users(user_id integer, name text, username text); insert into users values(11,'fa',%d),(12,'en',null),(13,'fa',5),(-5,'fa',1),(11,'fa',1);
 insert into profile_users values(11,'<b>Ali','ali'),(13,'Sara',null);""" % (now - 86400))
G = {"id": CID, "s": {}}; LOG, CALLS, NO = [], [], set()
def logit(cid, uid, kind, detail=""): LOG.append((uid, kind, detail)); DB.execute("insert into logs(chat_id,user_id,kind,detail,ts) values(?,?,?,?,?)", (cid, uid, kind, detail, int(time.time())))
P = types.SimpleNamespace(_log=lambda m: WARN.append(m), _whisper_bots=lambda: {99}, E=lambda n, f="": f, _emoji_err=lambda r: False, _plain_text=lambda t: t, _plain_kb=lambda k: k, can_grant=lambda r: r == "owner", _apply=lambda c, u, l, f: f(G["s"]))
WARN = []; APP = {"db": lambda: Ctx(), "logit": logit, "group": lambda c: G, "ME": {"id": 1}, "BOT": None}
PERM = {"can_send_messages": True, "can_send_photos": False}
async def api(bot, method, _lang=None, **k):
    CALLS.append((method, k))
    if method in NO: return False, "not enough rights"
    if method == "getChat": return True, {"permissions": dict(PERM), "pinned_message": {"message_id": 3}}
    if method == "setChatPermissions": PERM.update(k["permissions"])
    return True, {"message_id": 900} if method.startswith("send") else True
P.api = api; X.P = P; X.APP.update(APP); T.P = P; T.APP.update(APP); T.tables(); wtrust.P = P; wtrust.APP.update(APP)
async def nothing(*a, **k): pass
wtrust.purged = nothing
import datetime
X.now = lambda cid: datetime.datetime.now()
U = lambda i, n="Kawa", b=False: types.SimpleNamespace(id=i, first_name=n, last_name="", is_bot=b)
class Sess:
    def __init__(s): s.mw = []
    def middleware(s, f): s.mw.append(f)
BOT = types.SimpleNamespace(session=Sess())
def msg(mid, uid, text=None, voice=None, photo=None, via=None, html=None): return types.SimpleNamespace(bot=BOT, chat=types.SimpleNamespace(id=CID), message_id=mid, from_user=U(uid), text=text, html_text=html or text, voice=voice, photo=photo, via_bot=via, sender_chat=None, has_media_spoiler=None)
class DeleteMessage:
    def __init__(s, c, m): s.chat_id, s.message_id = c, m
async def delete(mid):
    async def make(b, m): return True
    return await BOT.session.mw[0](make, BOT, DeleteMessage(CID, mid))
rows = lambda: [tuple(r) for r in DB.execute("select log_id, user_id, what, html, done from wk_undo order by log_id")]
async def server():
    rs = asyncio.sleep; asyncio.sleep = lambda s: rs(min(s, .01))
    C.install(APP, P); ok("no warnings but the count %s" % WARN, WARN == ["people of before: 3"])
    pp = {r[0]: tuple(r) for r in DB.execute("select user_id, name, username, first, last, how from wk_people")}
    ok("old people, once each, names clean", set(pp) == {11, 12, 13} and pp[11][1:3] == ("bAli", "ali") and pp[11][5] == "start" and pp[11][4] == now - 86400 and pp[13][4] == 0); C.install(APP, P); ok("not twice", len(WARN) == 1)
    for b_ in range(3): C.seen(msg(10 + b_, 5, "سلام https://x.y", html="سلام <a href=\"https://x.y\">x</a>"))
    ok("one hook only", len(BOT.session.mw) == 1)
    logit(CID, 5, "lock:link"); await delete(10); await rs(.08); r = rows(); ok("a link that a lock took is kept", len(r) == 1 and r[0][1] == 5 and "href" in r[0][3])
    await delete(11); await rs(.08); ok("no reason in the log: not kept", len(rows()) == 1)
    for k in ("porn:text", "hv:child_sexual", "hv:gore", "drug", "tabchi:ban", "gban", "lock:porn", "cmd:mute"):
        DB.execute("delete from logs where user_id=7"); C.seen(msg(50, 7, "x")); logit(CID, 7, k); await delete(50); await rs(.08); ok("never kept: " + k, len(rows()) == 1)
    DB.execute("delete from logs where user_id=7"); C.seen(msg(51, 7, "x")); logit(CID, 7, "lock:link"); logit(CID, 7, "hv:child_abuse"); await delete(51); await rs(.08); ok("two reasons, one of them forbidden: not kept", len(rows()) == 1)
    C.seen(msg(52, 8, photo=[1])); logit(CID, 8, "lock:photo"); await delete(52); await rs(.08); ok("a picture is not kept", len(rows()) == 1)
    C.seen(msg(53, 8, "نجوا", via=U(99, b=True))); ok("a whisper is not even remembered", (CID, 53) not in C.MEM)
    C.seen(msg(54, 9, voice=types.SimpleNamespace(file_id="V"))); logit(CID, 9, "newbie:media"); await delete(54); await rs(.08); r = rows(); ok("a voice is kept", len(r) == 2 and r[1][2] == "voice")
    i = r[0][0]; it = [{"id": i}, {"id": 999}, {"id": -4}]; C.attach(CID, it, True); ok("shown in the log", it[0]["msg"] == {"what": "text", "tx": "سلام x", "done": False, "can": True} and "msg" not in it[1])
    CALLS.clear(); ok("another group can not", await C.put_back(BOT, -5, 1, i) == "gone" and not CALLS); NO.add("sendMessage"); ok("not sent: may be tried again", await C.put_back(BOT, CID, 1, i) == "send" and rows()[0][4] == 0); NO.clear()
    CALLS.clear(); a, b_ = await asyncio.gather(C.put_back(BOT, CID, 1, i), C.put_back(BOT, CID, 2, i)); ok("two taps: one message", sorted(map(str, (a, b_))) == ["None", "done"] and sum(c[0] == "sendMessage" for c in CALLS) == 1); ok("says who wrote it", "Kawa" in CALLS[-1][1]["text"] and "href" in CALLS[-1][1]["text"])
    ok("voice back", await C.put_back(BOT, CID, 1, r[1][0]) is None and CALLS[-1][0] == "sendVoice"); DB.execute("update wk_undo set ts=ts-90000, done=0"); ok("after a day: gone", await C.put_back(BOT, CID, 1, i) == "gone"); await C.tick(BOT); ok("and forgotten", not rows())
    for q in range(4100): C.MEM[(1, q)] = {}
    C.seen(msg(60, 5, "x")); ok("memory has a limit", len(C.MEM) == 4000)
    # ---- close and clean
    A = lambda d, role="owner", rights=(): C.act(BOT, CID, U(1), set(rights), role, d)
    pg = await C.page(BOT, CID, 1, set(), "owner"); ok("open", not pg["closed"] and pg["can"] == {"lock": True, "purge": True, "ban": True, "auto": True} and json.dumps(pg)); ok("an admin without rights", (await C.page(BOT, CID, 1, set(), "admin"))["can"] == {"lock": False, "purge": False, "ban": False, "auto": False})
    for d in ({"action": "lock", "secs": 3600}, {"action": "open"}, {"action": "purge", "mask": 1}, {"action": "look"}, {"action": "kick"}, {"action": "auto_add", "t": "03:00"}): ok("refused %s" % d, (await A(d, "admin"))[1] == 403)
    ok("odd time", (await A({"action": "lock", "secs": 77}))[1] == 400); ok("unknown", (await A({"action": "x"}))[1] == 400)
    ok("closed for an hour", (await A({"action": "lock", "secs": 3600}))[0]["ok"] and PERM["can_send_messages"] is False); pg = await C.page(BOT, CID, 1, set(), "owner"); ok("says until when", pg["closed"] and re.fullmatch(r"\d\d:\d\d.*", pg["until"]))
    ok("opened as it was", (await A({"action": "open"}))[0]["ok"] and PERM["can_send_messages"] is True and PERM["can_send_photos"] is False and not T.timer_get(CID, "lock"))
    await A({"action": "lock", "secs": 0}); pg = await C.page(BOT, CID, 1, set(), "owner"); ok("until I open it", pg["closed"] and pg["until"] == "" and T.timer_get(CID, "lock")[0] > now + 9e7); await A({"action": "open"}); NO.add("setChatPermissions"); ok("the bot may not", (await A({"action": "lock", "secs": 0}))[0]["error"] == "no_bot_right"); NO.clear()
    DB.executemany("insert into wk_msgidx values(?,?,?,?,?,?)", [(CID, 1000 + n, 5, now - n * 1000, "photo" if n % 2 else "text", 0) for n in range(20)] + [(CID, 3, 5, now, "photo", 1)])
    pg = await C.page(BOT, CID, 1, set(), "owner"); ok("counts", pg["n"][47] == {"photo": 10, "text": 10} and pg["n"][1] == {"photo": 2, "text": 2}); ok("nothing chosen", (await A({"action": "purge", "mask": 0}))[0]["error"] == "nothing")
    CALLS.clear(); a = await A({"action": "purge", "mask": 1, "hrs": 47}); b_ = await A({"action": "purge", "mask": 1, "hrs": 47}); ok("runs; a second one waits", a[1] == 200 and b_[1] == 409); await rs(.2)
    pg = await C.page(BOT, CID, 1, set(), "owner"); ok("done", pg["job"]["st"] == "ok" and pg["job"]["n"] == 10 and pg["n"][47] == {"text": 10}); ok("in the log", LOG[-1][1:] == ("cmd:purge", "10")); ok("the pinned one stays", not any(3 in c[1].get("message_ids", []) for c in CALLS))
    async def ppl(b, c, bots): return [21, 22], False
    async def kick(b, c, ids): return len(ids)
    T.people, T.kick = ppl, kick; ok("kick before looking", (await A({"action": "kick"}))[0]["error"] == "old"); await A({"action": "look", "bots": 1}); await rs(.05); pg = await C.page(BOT, CID, 1, set(), "owner"); ok("found; the numbers stay inside", pg["job"]["st"] == "found" and pg["job"]["tot"] == 2 and "ids" not in pg["job"])
    ok("another person can not press", (await C.act(BOT, CID, U(2), set(), "owner", {"action": "kick"}))[0]["error"] == "old"); await A({"action": "kick"}); await rs(.05); ok("out", (await C.page(BOT, CID, 1, set(), "owner"))["job"]["n"] == 2)
    for h in range(5): await A({"action": "auto_add", "t": "0%d:00" % h, "media": h % 2})
    ok("five times", G["s"]["ac"][1] == ["01:00", "media"] and (await A({"action": "auto_add", "t": "09:00"}))[0]["error"] == "full"); await A({"action": "auto_del", "t": "01:00"}); ok("one less", len(G["s"]["ac"]) == 4); ok("odd clock", (await A({"action": "auto_add", "t": "25:00"}))[1] == 400)
    ok("quiet %s" % WARN[1:], WARN[1:] == ["send -100777: not enough rights"]); asyncio.sleep = rs
async def web_():
    """the real handlers of wmini.py for the log, the cleaning page and putting back"""
    import ast, wlog
    SRC = open(HERE + "/wmini.py", encoding="utf-8").read(); T_ = ast.parse(SRC); WANT = ("api_timeline", "api_clean", "api_msgback", "_log_entries", "_plainify", "_is_removed", "_when", "_tz", "_g2j")
    code = "\n\n".join(ast.get_source_segment(SRC, n) for n in T_.body if getattr(n, "name", "") in WANT or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("CAT_FA", "_ICON_TOKEN", "UNDO_KINDS", "PROT_KINDS")))
    class H(Exception): pass
    R = {"r": (set(), "owner")}; SUBS = {"active": True}
    async def rights_of(b, c, u): return R["r"]
    async def user(q): return {"id": 1, "first_name": "Boss"}
    async def group(q, u): return G, CID
    async def tr(t, l): return t
    P.rights_of = rights_of; P.APP = APP; wlog.P = P; wlog.APP.update(APP) if hasattr(wlog, "APP") else None; wlog._name = lambda c, u: "Kawa"; wlog._who = lambda c, u: "<a href='x'>Kawa</a>"
    ns = dict(time=time, json=json, re=re, web=types.SimpleNamespace(HTTPForbidden=lambda: H("403"), HTTPBadRequest=lambda: H("400")), B=types.SimpleNamespace(db=lambda: Ctx()), P=P, W={"sub_of": lambda g: SUBS}, _bot=lambda: BOT, _log=lambda m: WARN.append(m), _user=user, _group=group, _t=tr, _lang=lambda c: "fa", _pic_v=lambda u: "/pic/%d" % u, J=lambda d, status=200: dict(d, _st=status))
    exec(compile(code, "wmini42", "exec"), ns)
    class Rq:
        def __init__(s, method="GET", body=None, **q): s.query, s.method, s._b, s.match_info = q, method, body, {"cid": str(CID)}
        async def json(s): return s._b
    rs = asyncio.sleep; asyncio.sleep = lambda s: rs(min(s, .01)); DB.execute("delete from logs"); C.MEM.clear(); C.JOB.clear(); PERM["can_send_messages"] = True
    C.seen(msg(70, 5, "x")); logit(CID, 5, "lock:link"); await delete(70); await rs(.08); logit(CID, 6, "porn:photo"); logit(CID, 6, "cmd:mute", "1"); logit(CID, 6, "porn:pfp")
    d = await ns["api_timeline"](Rq(cat="del")); a = {x["why"]: x for x in d["items"]}; ok("only what was removed, with reason %s" % list(a), set(a) == {"قفل لینک", "پورن پاک شد"} and a["قفل لینک"]["msg"]["can"] and "msg" not in a["پورن پاک شد"] and a["قفل لینک"]["pic"] == "/pic/5" and a["قفل لینک"]["nm"] == "Kawa")
    d = await ns["api_timeline"](Rq()); ok("the whole log as before", len(d["items"]) >= 3 and d["items"][0]["nm"] == "")
    i = a["قفل لینک"]["id"]; R["r"] = ({"ban"}, "admin")
    try: await ns["api_msgback"](Rq("POST", {"id": i})); ok("without the right", False)
    except H as e: ok("without the right: 403", str(e) == "403")
    R["r"] = ({"purge"}, "admin"); ok("put back", (await ns["api_msgback"](Rq("POST", {"id": i})))["ok"]); r = await ns["api_msgback"](Rq("POST", {"id": i})); ok("second time", r["_st"] == 409 and r["error"] == "done")
    R["r"] = (set(), "owner"); r = await ns["api_clean"](Rq()); ok("page", r["can"]["purge"] and r["_st"] == 200); r = await ns["api_clean"](Rq("POST", {"action": "lock", "secs": 1800})); ok("locked", r["ok"] and PERM["can_send_messages"] is False)
    SUBS["active"] = False; ok("without a plan: no cleaning, but opening goes", (await ns["api_clean"](Rq("POST", {"action": "purge", "mask": 1})))["error"] == "no_plan" and (await ns["api_clean"](Rq("POST", {"action": "open"})))["ok"])
    try: await ns["api_clean"](Rq("POST", [1])); ok("odd body", False)
    except H as e: ok("odd body: 400", str(e) == "400")
    asyncio.sleep = rs
CLN = {"closed": False, "until": "", "kinds": [list(x) for x in T.PK], "n": {str(h): {"photo": h * 3, "video": h, "text": h * 21, "sticker": h * 5, "svc": 4} for h in (1, 6, 24, 47)}, "auto": [["03:00", "all"], ["15:30", "media"]], "job": None, "can": {"lock": True, "purge": True, "ban": True, "auto": True}}
async def pages(shots):
    import tests_mini37 as M37
    from tests_mock import Mock, launch, async_playwright, UI
    out = "/tmp/care"; os.makedirs(out, exist_ok=True); W = [(390, 844, "ios"), (320, 568, "ios"), (430, 932, "ios"), (360, 800, "android")]
    DELS = [("لینک", "14:05", {"what": "text", "tx": "بچه‌ها این کانال را ببینید https://t.me/example", "done": False, "can": True}), ("کلمهٔ ممنوع پاک شد", "13:40", {"what": "text", "tx": "x", "done": True, "can": True}), ("پورن پاک شد", "12:10", None), ("ضد فلود", "11:58", {"what": "voice", "tx": "", "done": False, "can": True})]
    async with async_playwright() as p:
        b = await launch(p)
        for w, hh, plat in W:
            for lang in (("fa", "ps", "en") if w == 390 else ("fa",)):
                S = json.loads(json.dumps(CLN)); ST = {"lang": lang}; SENT = []
                def ans(p_, q_, r_):
                    if p_.endswith("/clean"):
                        if r_.method == "POST":
                            d = json.loads(r_.post_data); SENT.append(d)
                            if d["action"] == "lock": S.update(closed=True, until="23:10")
                            if d["action"] == "open": S.update(closed=False)
                            if d["action"] == "purge": S["job"] = {"kind": "msgs", "st": "ok", "tot": 141, "n": 141, "ts": 1}
                            if d["action"] == "look": S["job"] = {"kind": "dead", "st": "found", "tot": 7, "n": 0, "ts": 1, "full": False}
                            return {"ok": True}
                        return S
                    if p_.endswith("/msgback"): SENT.append(json.loads(r_.post_data)); return {"ok": True}
                    if p_.endswith("/timeline") and q_.get("cat") == "del": return {"items": [{"id": 70 + i, "day": "امروز", "t": t, "ic": "lock", "html": y, "uid": 5000 + i, "nm": M37.NAMES[i + (4 if i == 3 else 0)], "why": y if i != 0 else "قفل لینک", "pic": "", "msg": m} for i, (y, t, m) in enumerate(DELS)], "next": 0, "cats": []}
                    if p_.endswith("/api/s/shop") and ST.get("none"): d = M37.answers37(p_, q_, r_, ST); return dict(d, groups=[])
                    return M37.answers37(p_, q_, r_, ST)
                pg = await Mock().open(b, w, hh, plat=plat, lang=lang, extra=ans); ev, wt = pg.evaluate, pg.wait_for_timeout; tag = "%dx%d %s " % (w, hh, lang)
                async def look(name, full=True):
                    await wt(420)
                    for o in await ev(M37.OUT34): bad.append(tag + name + " " + o)
                    if "sheet" not in name:
                        u = await ev(M37.UNDER)
                        if u > 0 and not name.startswith("sales"): bad.append(tag + name + " last row under the bar %d" % u)
                        await ev("scrollTo(0,0)")
                    raw = await ev("[...document.querySelectorAll('.scr.on,.top,#sheet.on')].map(e=>e.innerText).join(' ')")
                    for k in re.findall(r"\b(?:sl|cl|dl|ck)_\w+\b", raw): bad.append(tag + "text key shown " + k)
                    if lang == "en" and name in ("clean", "sales", "sales_none") and re.search(r"[\u0600-\u06ff]", re.sub("PULSAR|واخان.*?آزمایش", "", raw)) and name == "clean": bad.append(tag + "dari text on " + name)
                    if shots and (w == 390 or w == 320): await pg.screenshot(path="%s/%s_%d_%s.png" % (out, name, w, lang))
                await ev("openGroup(-1001,true)"); await look("summary"); ok(tag + "two new rows", await ev("[...document.querySelectorAll('#s-gsum .rw b')].filter(e=>e.textContent===T('cl_t')||e.textContent===T('dl_t')).length===2"))
                await ev("openClean()"); await look("clean"); await ev("scrollTo(0,520)"); await wt(100)
                if shots and w == 390: await pg.screenshot(path=out + "/clean2_390_%s.png" % lang)
                await ev("clAsk('lock')"); await look("clean_sheet"); await ev("document.querySelector('#sheet .bt.s').click()"); await wt(500); ok(tag + "locked", SENT[-1] == {"action": "lock", "secs": 3600} and await ev("document.querySelector('.clk').classList.contains('off')&&!$('sheet').classList.contains('on')")); await look("clean_locked"); await ev("document.querySelector('.clk .bt.t').click()"); await wt(400); ok(tag + "open", SENT[-1] == {"action": "open"} and await ev("!document.querySelector('.clk').classList.contains('off')"))
                ok(tag + "nothing chosen: the button is off", await ev("document.querySelector('.ck9~.bts .bt').classList.contains('dis')")); await ev("document.querySelectorAll('.ck9>div')[0].click()"); ok(tag + "a kind chosen", "141" in await ev("document.querySelector('.ck9~.bts .bt').textContent")); await look("clean_picked"); await ev("clAsk('purge')"); await wt(300); await ev("document.querySelector('#sheet .bt.s').click()"); await wt(500); ok(tag + "cleaned", SENT[-1] == {"action": "purge", "mask": 1, "hrs": 47} and "141" in await ev("$('clb').innerText"))
                await ev("clSet({mask:511})"); ok(tag + "all: also what has no name", str(47 * 30 + 4) in (await ev("document.querySelector('.ck9~.bts .bt').textContent")).replace(",", "")); await ev("clSet({mask:0})")
                await ev("clGo(document.createElement('i'),{action:'look',bots:0})"); await wt(400); await look("clean_found"); await ev("clAuto()"); await look("clean_auto_sheet"); await ev("$('cl-h').value='05';$('cl-m').value='30';document.querySelector('#sheet .bt.s').click()"); await wt(400); ok(tag + "time added", SENT[-1] == {"action": "auto_add", "t": "05:30", "media": 0})
                await ev("__tg.back()"); await wt(250); ok(tag + "back", await ev("curTab()==='gsum'&&!SUB"))
                await ev("openDeleted()"); await look("deleted"); ok(tag + "list", await ev("document.querySelectorAll('#dlb .rw').length===4&&document.querySelectorAll('#dlb .pill').length===3")); await ev("dlOpen(2)"); await look("deleted_not_sheet"); ok(tag + "porn has no way back", await ev("!document.querySelector('#sheet .bt.s')")); await ev("dlOpen(0)"); await look("deleted_sheet"); await ev("document.querySelector('#sheet .bt.s').click()"); await wt(400); ok(tag + "put back", SENT[-1] == {"id": 70} and await ev("DL.items[0].msg.done&&!$('sheet').classList.contains('on')"))
                await ev("openTimeline()"); await look("timeline"); await ev("openStats(30)"); await look("stats")
                await ev("openGroup(-1002,true);SH.d=null;shopFor(-1002)"); await wt(500); await look("sales"); ok(tag + "purchase page", await ev("!!document.querySelector('.sl4')&&document.querySelectorAll('.stp2').length===3&&$('pbar').classList.contains('on')"))
                await ev("shopFor(-1001)"); await wt(400); ok(tag + "who has a plan sees the plain page", await ev("!document.querySelector('.sl4')"))
                ST["none"] = 1; await ev("SH.d=null;SH.cid=null;go('home');go('sub')"); await wt(500); await look("sales_none"); ok(tag + "no group: prices and a way in", await ev("document.querySelectorAll('.pl.st').length===4&&!$('pbar').classList.contains('on')&&!!document.querySelector('#s-sub .bt.s')"))
                bad.extend(tag + "page error " + e for e in pg.errs); await pg.context.close()
        await b.close()
async def main():
    await server(); await web_(); await pages(len(sys.argv) > 1)
    print("\n".join(sorted(set(bad))[:50])); print("RESULT care: %s (%d checks, %d faults)" % ("OK" if not bad else "FAIL", cnt[0], len(set(bad)))); sys.stdout.flush(); os._exit(bool(bad))
asyncio.run(main())
