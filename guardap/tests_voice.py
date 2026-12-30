"""voice room and call: the real server part, the real page and real sound (Chrome with an artificial microphone), several people at once"""
import asyncio, json, os, sqlite3, sys, time, types, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tests_mini37 import *
import tests_mock
from aiohttp import web, ClientSession
OUT = os.environ.get("VOUT", "/tmp/vc"); os.makedirs(OUT, exist_ok=True)
CID, RID, RID3 = -1001234567, "a1" * 6, "b2" * 6
PEOPLE = {1: "احمد", 2: "مریم", 3: "امید", 4: "سحر", 5: "کاوه", 6: "نادیه", 7: "بهرام", 8: "گلناز با یک نام خیلی خیلی دراز", 9: "نهم"}
bad = []; n = [0]; REQ = []
import logging; logging.basicConfig(level=logging.INFO, format="%(message)s"); logging.getLogger("aiohttp").setLevel(logging.ERROR)
def ck(x, t, *more):
    n[0] += 1
    if not x: bad.append(t); print("FAULT", t, *more)
class BOT:
    log = []; i = 100
    async def send_message(s, to, text, **k): BOT.i += 1; BOT.log.append(("send", to, text, BOT.i)); return types.SimpleNamespace(message_id=BOT.i)
    async def delete_message(s, to, mid): BOT.log.append(("del", to, mid))
    async def edit_message_text(s, text, chat_id=0, message_id=0, **k): BOT.log.append(("edit", chat_id, text, message_id))
DB = sqlite3.connect(":memory:"); DB.row_factory = sqlite3.Row
DB.executescript("create table groups(chat_id integer, title text); create table admins(chat_id integer, user_id integer); create table wk_seen(chat_id, user_id, ts); insert into groups values(%d,'PULSAR'); insert into groups values(-1009999999,'دور');" % CID)
for u in PEOPLE: DB.execute("insert into wk_seen values(?,?,1)", (CID, u))
class _db:
    def __enter__(s): return DB
    def __exit__(s, *a): return False
ROOMS = {RID: [1, 3], RID3: [1, 2, 3, 4]}; RANKS = {1: "owner", 4: "admin"}; MEMB = set(PEOPLE)
B = types.SimpleNamespace(db=_db, PC_MAX=6, pc_is=lambda r, u: u in ROOMS.get(r, []), pc_room=lambda r: {"id": r, "mem": [{"uid": u, "seen": 0} for u in ROOMS[r]]} if r in ROOMS else None, pc_link=lambda r: "https://t.me/WakhanGuardBot?startapp=p" + r,
    ulang=lambda u: "fa", KM=lambda **k: k, btn=lambda t, **k: (t, k), group=lambda c: {"title": "PULSAR", "lang": "fa"})
fake = types.ModuleType("wpanel"); fake.APP = {"BOT": BOT()}
async def role_of(bot, cid, uid): return RANKS.get(uid)
fake.role_of = role_of; sys.modules["wpanel"] = fake
import wvoice
async def user(req): return {"id": int(req.headers["X-U"]), "first_name": PEOPLE[int(req.headers["X-U"])]}
async def member(c, u): return u in MEMB
def mine(u, d):
    if isinstance(d, dict) and "ui" in d and "groups" in d: d.update(uid=u, name=PEOPLE[u], gv={**d.get("gv", {}), "voice": "v1"})
    return d
class One(tests_mock.Mock):
    def __init__(s, uid): super().__init__(); s.u = uid; s.gv = {"voice": "v1"}
    def me(s, lang): d = super().me(lang); d["uid"] = s.u; d["name"] = PEOPLE[s.u]; return d
async def main():
    app = web.Application(); W = {"B": B, "_mini_user": user, "_mini_pic": lambda u: "", "_mini_cov": lambda c: True, "v_member": member, "ice_servers": lambda u: []}
    V = wvoice.install(app, W); run = web.AppRunner(app, access_log=None); await run.setup(); site = web.TCPSite(run, "127.0.0.1", 0); await site.start(); port = site._server.sockets[0].getsockname()[1]; base = "http://127.0.0.1:%d" % port; cs = ClientSession()
    async def call(u, name, d=None, get=False):
        async with (cs.get(base + "/wk/api/s/vc/" + name, params=d or {}, headers={"X-U": str(u)}) if get else cs.post(base + "/wk/api/s/vc/" + name, json=d or {}, headers={"X-U": str(u)})) as r: return await r.json()
    K = "g:%d" % CID; sid = lambda u: "sidsidsid%d" % u
    # ================= the server alone
    for i in range(1, 9): r = await call(i, "join", {"room": K, "sid": sid(i)}); ck(r["ok"] and r["view"]["p"][str(i)]["seat"] == i - 1, "seat %d" % i, r)
    ck((await call(9, "join", {"room": K, "sid": sid(9)}))["err"] == "full", "a ninth person"); MEMB.discard(9); V.yes.clear(); ck((await call(9, "join", {"room": K, "sid": sid(9)}))["err"] == "member", "no member"); MEMB.add(9)
    ck((await call(2, "admin", {"room": K, "sid": sid(2), "to": 3, "do": "out"}))["err"] == "right", "member has no rights"); ck((await call(4, "admin", {"room": K, "sid": sid(4), "to": 1, "do": "hush"}))["err"] == "right", "admin against owner")
    ck((await call(4, "admin", {"room": K, "sid": sid(4), "to": 3, "do": "hush"}))["ok"], "hush"); ck((await call(3, "mic", {"room": K, "sid": sid(3), "on": True}))["err"] == "hush", "hushed microphone")
    ck((await call(4, "admin", {"room": K, "sid": sid(4), "to": 3, "do": "free"}))["ok"] and (await call(3, "mic", {"room": K, "sid": sid(3), "on": True}))["ok"], "free again")
    ck((await call(1, "admin", {"room": K, "sid": sid(1), "to": 8, "do": "out"}))["ok"] and (await call(8, "join", {"room": K, "sid": sid(8)}))["err"] == "out", "put out stays out")
    ck((await call(2, "seat", {"room": K, "sid": sid(2), "n": 7}))["ok"] and (await call(3, "seat", {"room": K, "sid": sid(3), "n": 7}))["err"] == "taken", "change of seats")
    ck((await call(2, "sig", {"room": K, "sid": sid(2), "to": 3, "type": "offer", "data": {"x": 1}}))["ok"], "signal"); r = await call(3, "state", {"room": K, "sid": sid(3), "v": "0", "s": "0"}, True); ck([x["type"] for x in r["sig"]] == ["offer"] and r["sig"][0]["from"] == 2, "signal arrives", r)
    ck((await call(3, "sig", {"room": K, "sid": sid(3), "to": 9, "type": "offer", "data": {}}))["err"] == "gone", "signal to a stranger"); ck((await call(3, "sig", {"room": K, "sid": sid(3), "to": 2, "type": "x", "data": {}}))["err"] == "bad", "strange signal")
    r = await call(2, "leave", {"room": K, "sid": sid(2)}); r = await call(2, "join", {"room": K, "sid": sid(2)}); ck(r["view"]["p"]["2"]["seat"] == 7, "comes back to the old seat", r)
    ck((await call(2, "join", {"room": K, "sid": "othersid22"}))["ok"] and (await call(2, "state", {"room": K, "sid": sid(2), "v": "0", "s": "0"}, True))["err"] == "moved", "second phone takes over")
    r = await call(5, "call", {"room": K, "sid": sid(5)}); ck(r["ok"] and BOT.log[-1][1] == CID, "invitation in the group", r, BOT.log); ck((await call(6, "call", {"room": K, "sid": sid(6)}))["err"] == "told", "only one invitation in 10 minutes")
    V.rooms[K]["p"][5]["seen"] -= 100; V.sweep(); ck(5 not in V.rooms[K]["p"], "a lost phone loses its seat")
    for i, s in ((1, sid(1)), (2, "othersid22"), (3, sid(3)), (4, sid(4)), (6, sid(6)), (7, sid(7))): await call(i, "leave", {"room": K, "sid": s})
    await asyncio.sleep(.1); ck(K not in V.rooms and BOT.log[-1][0] == "del", "empty room: closed and the line in the group is gone", BOT.log[-1])
    ck((await call(1, "rooms", get=True))["list"][0]["title"] == "PULSAR" and len((await call(1, "rooms", get=True))["list"]) == 1, "list of groups"); ck((await call(2, "join", {"room": "p:" + RID, "sid": sid(2)}))["err"] == "member", "stranger in a private call")
    BOT.log.clear(); await call(1, "join", {"room": "p:" + RID, "sid": sid(1)}); await asyncio.sleep(.1); ck([x[1] for x in BOT.log] == [3] and "احمد" in BOT.log[0][2], "the bot rings", BOT.log); await call(1, "leave", {"room": "p:" + RID, "sid": sid(1)}); await asyncio.sleep(.1); ck(BOT.log[-1][0] == "edit" and "بی‌جواب" in BOT.log[-1][2], "missed call", BOT.log)
    V.rooms.clear(); V.where.clear(); BOT.log.clear(); V.yes.clear()
    # ================= the page with real sound
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns"])
        net = {}
        async def phone(u, w=430, h=932, lang="fa", q="", full=True):
            M = One(u); pg = await M.open(b, w, h, plat="ios", lang=lang, extra=lambda a, q_, r: mine(u, answers37(a, q_, r, {"lang": lang})), scale=1, q="")
            net[u] = True
            async def api(r):
                REQ.append((u, r.request.url.split("/vc/")[1][:14], net[u]))
                if not net[u]: return await r.abort()
                U = r.request.url.split("/vc/")[1]
                try:
                    async with cs.request(r.request.method, base + "/wk/api/s/vc/" + U, data=r.request.post_data, headers={"X-U": str(u)}) as a: await r.fulfill(status=a.status, body=await a.text(), content_type="application/json")
                except Exception: pass
            async def f(r): await r.fulfill(body=open(HERE + "/voice37/page/" + r.request.url.split("/")[-1].split("?")[0], encoding="utf-8").read(), content_type="text/javascript")
            await pg.route("**/wk/api/s/vc/**", api); await pg.route("**/wk/gs/voice/**", f)
            if full: await pg.evaluate("const s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top','59px');s.setProperty('--tg-content-safe-area-inset-top','41px');s.setProperty('--tg-safe-area-inset-bottom','20px')")
            return pg
        async def until(pg, js, t=12):
            for _ in range(int(t * 10)):
                if await pg.evaluate(js): return True
                await pg.wait_for_timeout(100)
            return False
        KEY = lambda a: '#vcf [data-v=%s]' % a
        async def enter(pg): await pg.evaluate("go('games')"); await pg.wait_for_timeout(250); await pg.locator("#s-games .row").click(); await pg.locator("[data-g]").first.click(timeout=5000); ck(await until(pg, "!!document.querySelector('#vcg .se.me')"), "enters")
        P = {}
        for u in (1, 2, 3): P[u] = await phone(u); await enter(P[u])
        A1 = P[1]; ck(await until(A1, "document.querySelectorAll('#vcg .se[data-u]').length===3"), "three seats filled"); ck(await A1.evaluate("[...document.querySelectorAll('#vcg .se.fr span')].map(e=>e.textContent).join()") == "4,5,6,7,8", "numbers stand at the free seats")
        await A1.screenshot(path=OUT + "/1quiet.png"); ck(await A1.evaluate("document.querySelector('.st').textContent.includes('بسته')"), "starts with the microphone closed")
        await P[2].locator(KEY("mic")).click(); ck(await until(A1, "!!document.querySelector('#vcs .P.on')", 15), "the others see and hear who speaks"); ck(await A1.evaluate("document.querySelector('#vcs b').textContent") == PEOPLE[2], "name of the speaker")
        play = "[...document.querySelectorAll('audio')].filter(a=>a.srcObject&&!a.muted&&!a.paused).length"; ck(await until(P[3], play + "===1"), "sound plays", await P[3].evaluate(play)); await A1.screenshot(path=OUT + "/2talk.png")
        await P[2].locator(KEY("mic")).click(); ck(await until(A1, "!document.querySelector('#vcs .P.on')", 6), "silence is seen"); ck(await until(P[3], play + "===0"), "closed means closed: nobody gets sound", await P[3].evaluate(play))
        for _ in range(5): await P[2].locator(KEY("mic")).click()
        await asyncio.sleep(1.5); ck(V.rooms[K]["p"][2]["mic"] and await P[2].evaluate("document.querySelector('.st').textContent.includes('باز است')"), "five quick taps: page and server agree"); await P[2].locator(KEY("mic")).click(); await asyncio.sleep(.8); ck(not V.rooms[K]["p"][2]["mic"], "and closed again")
        await A1.locator("#vcg .se.fr").nth(3).click(); ck(await until(P[3], "document.querySelectorAll('#vcg .se')[6].dataset.u==='1'"), "I move to seat 7"); ck(await P[3].evaluate("document.querySelectorAll('#vcg .se')[0].querySelector('span').textContent") == "1", "the number is back")
        # the green strip: another page, a chat, back
        await A1.locator(KEY("mic")).click(); await A1.wait_for_timeout(600); await A1.locator(KEY("small")).click(); ck(await A1.evaluate("!!document.querySelector('.dock .vmin') && !document.querySelector('#vcx')"), "strip"); await A1.evaluate("go('home')"); await A1.wait_for_timeout(300); await A1.screenshot(path=OUT + "/3strip.png")
        ck(await until(P[3], play + "===1"), "the sound goes on in the background"); await A1.evaluate("openRoom('a1a1a1a1a1a1')"); await A1.wait_for_timeout(700); ck(await A1.evaluate("(()=>{const e=document.querySelector('.vmin.pill');if(!e)return 0;const r=e.getBoundingClientRect();return r.top>55&&r.bottom<100})()"), "small microphone above the chat"); await A1.screenshot(path=OUT + "/4chat.png")
        await A1.locator(".vmin [data-v=mic]").click(); await A1.wait_for_timeout(700); ck(not V.rooms[K]["p"][1]["mic"], "closed from the small strip"); ck(await A1.evaluate("__tg.back()") != "hidden", "back"); await A1.wait_for_timeout(300); ck(await A1.evaluate("!RM && !!document.querySelector('.dock .vmin')"), "back leaves the chat, the strip returns")
        await A1.locator(".vmin [data-v=open]").first.click(); ck(await A1.evaluate("!!document.querySelector('#vcx')"), "open again"); await A1.evaluate("__tg.back()"); ck(await A1.evaluate("!document.querySelector('#vcx') && !!document.querySelector('.vmin')"), "Telegram's back makes it small"); await A1.locator(".vmin [data-v=open]").first.click()
        # rights: the owner closes a microphone and puts somebody out
        await P[3].locator(KEY("mic")).click(); await P[3].wait_for_timeout(700); await A1.locator("#vcg [data-u='3']").click(); await A1.wait_for_timeout(300); await A1.screenshot(path=OUT + "/5admin.png"); await A1.locator("[data-w=hush]").click(); ck(await until(P[3], "document.querySelector('.st').textContent.includes('ادمین')"), "sees that an admin closed it"); ck(await A1.evaluate("!!document.querySelector('#vcx')"), "the room stays after the sheet")
        await P[2].locator("#vcg [data-u='3']").click(); await P[2].wait_for_timeout(300); ck(await P[2].evaluate("document.querySelectorAll('#sheet [data-w]').length") == 1, "a member can only mute for himself"); await P[2].evaluate("closeSheet()"); ck(await P[2].evaluate("(__tg.back(),!!document.querySelector('.vmin'))"), "back after a sheet still belongs to the room"); await P[2].locator(".vmin [data-v=open]").first.click()
        await A1.locator("#vcg [data-u='3']").click(); await A1.wait_for_timeout(250); await A1.locator("[data-w=out]").click(); ck(await until(P[3], "!document.querySelector('#vcx') && !document.querySelector('.vmin')"), "put out: the page closes"); ck(await until(A1, "document.querySelectorAll('#vcg .se[data-u]').length===2"), "seat free again")
        # internet gone, restart of the server
        net[2] = False; await asyncio.sleep(24); ck(await until(P[2], "document.querySelector('.st').classList.contains('bad')", 10), "says that the internet is gone"); net[2] = True; ck(await until(P[2], "!document.querySelector('.st').classList.contains('bad')", 12), "comes back by itself", await P[2].evaluate("VMOD.v._()?JSON.stringify((c=>({bad:c.bad,run:c.run,st:c.st,v:c.v,h:(document.querySelector('.st')||{}).textContent}))(VMOD.v._())):'out'"), {k: len(x) for k, x in V.hits.items()})
        s1 = V.rooms[K]["p"][1]["seat"]; old = V.rooms.pop(K); V.where.clear(); [old["ev"].set()]; [x.update(end="left") for x in old["p"].values()]; await asyncio.sleep(3); ck(await until(A1, "document.querySelectorAll('#vcg .se[data-u]').length===2", 12) and len(V.rooms.get(K, {"p": ()})["p"]) == 2, "after a restart both are back"); ck(V.rooms[K]["p"][1]["seat"] == s1, "on the same seat")
        await P[2].locator(KEY("mic")).click(); ck(await until(A1, "!!document.querySelector('#vcs .P.on')", 15), "and the sound works again"); await P[2].locator(KEY("end")).click(); ck(await until(P[2], "!document.querySelector('#vcx')"), "leaves")
        await A1.locator(KEY("end")).click(); await A1.wait_for_timeout(300); ck(K not in V.rooms, "last one closes the room"); ck(await A1.evaluate("document.querySelectorAll('audio').length") == 0, "nothing of the sound is left")
        # a call between two people
        BOT.log.clear(); await A1.evaluate("openRoom('a1a1a1a1a1a1')"); await A1.wait_for_timeout(600); await A1.locator("#rhd .ib.g").click(); ck(await until(A1, "!!document.querySelector('#vcx.ca') && document.querySelector('#vcc').textContent.includes('منتظر')"), "calling"); await A1.screenshot(path=OUT + "/6ring.png"); ck(BOT.log and BOT.log[0][1] == 3, "bot rings the other one")
        Q = await phone(3); await Q.evaluate("voice(V=>V.join('p:%s'))" % RID); ck(await until(A1, "/^00:0/.test(document.querySelector('#vcc').textContent)", 15), "connected, the clock runs"); ck(any(x[0] == "del" for x in BOT.log), "the ringing message is gone", BOT.log)
        await Q.locator(KEY("mic")).click(); ck(await until(A1, "!!document.querySelector('#vcx .P.on')", 12), "he is heard"); await A1.screenshot(path=OUT + "/7call.png"); await A1.locator(KEY("chat")).click(); await A1.wait_for_timeout(400); ck(await A1.evaluate("!!RM && !!document.querySelector('.vmin.pill')"), "to the chat during the call")
        await Q.locator(KEY("end")).click(); ck(await until(A1, "!document.querySelector('.vmin')", 8), "he hung up: the call ends here too")
        # sizes and languages
        for w, h, lang in ((320, 568, "fa"), (375, 667, "ps"), (390, 745, "en"), (360, 800, "fa")):
            X = await phone(8, w, h, lang, full=h > 700); await enter(X); await X.locator(KEY("mic")).click(); await X.wait_for_timeout(1500); await X.screenshot(path=OUT + "/s%d%s.png" % (w, lang))
            o = await X.evaluate("""()=>{const o=[];for(const e of document.querySelectorAll('#vcx .vk,#vcx .se,#vcx .vf,#vcx .st,#vcx .vt *')){const r=e.getBoundingClientRect();if(r.width&&(r.left<-.5||r.right>innerWidth+.5))o.push(e.className)}const f=document.querySelector('.vf').getBoundingClientRect();if(f.bottom>innerHeight+.5)o.push('foot');for(const e of document.querySelectorAll('.st,.vk'))if(e.scrollWidth>e.clientWidth+1)o.push('cut '+e.textContent);return o}"""); ck(not o, "%d %s: nothing outside or cut" % (w, lang), o)
            await X.locator(KEY("small")).click(); await X.evaluate("go('home')"); await X.wait_for_timeout(300); ck(await X.evaluate("(()=>{const a=document.querySelector('.vmin').getBoundingClientRect(),b=document.querySelector('.tab').getBoundingClientRect();return a.bottom<=b.top+1&&a.left>=0&&a.right<=innerWidth})()"), "%d strip above the bar" % w); await X.locator(".vmin [data-v=end]").click(); await X.wait_for_timeout(200); ck(not X.errs, "no page errors %d" % w, X.errs); await X.close()
        # an old server without the voice folder: the old way stays
        O = One(1); O.gv = {}; z = await O.open(b, 390, 844, extra=lambda a, q_, r: answers37(a, q_, r, {"lang": "fa"}), scale=1); await z.evaluate("go('games')"); await z.wait_for_timeout(200); ck(not z.errs, "without the folder no error", z.errs)
        for u, x in {**P, "Q": Q}.items(): ck(not x.errs, "no page errors %s" % u, x.errs)
        await b.close()
    await cs.close(); await run.cleanup(); print("\nRESULT voice: %s (%d faults, %d checks)" % ("OK" if not bad else "FAULTY", len(bad), n[0]))
asyncio.run(main())
