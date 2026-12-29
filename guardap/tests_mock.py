"""Opens the red mini app (mini.html) in Chrome with a made-up server, for pictures and tests.
  from mock import *            (run with python3; put this folder on sys.path)
  async with async_playwright() as p:
      M = Mock(html="/path/mini.html"); b = await launch(p); pg = await M.open(b, 390, 844, lang="fa", q="p=pc")
      await pg.screenshot(path=...)
pg.errs = page errors. Pages: go('home'|'group'|'sub'|'games'|'staff'|'me'|'pc'), openRoom('a1a1a1a1a1a1')."""
import ast, asyncio, json, os, re, sys, time, urllib.parse
sys.path.append("/usr/local/lib/python3.13/site-packages")
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wmini_tr
UI = None
for n in ast.walk(ast.parse(open(HERE + "/wmini.py", encoding="utf-8").read())):
    if isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "UI" for x in n.targets): UI = ast.literal_eval(n.value)
A, B1, C1 = 777000111, 5151, 6161
R1, R2, R3 = "a1" * 6, "b2" * 6, "d4" * 6
TGJS = """(()=>{const L={};const W=window.__tg={calls:[],emit(k,v){(L[k]||[]).slice().forEach(f=>f(v||{}))}};
const h=new URLSearchParams(location.hash.slice(1));let bb=[],vis=false;const ud=new URLSearchParams(h.get('tgWebAppData')||'');
window.Telegram={WebApp:{initData:h.get('tgWebAppData')||'',initDataUnsafe:{user:JSON.parse(ud.get('user')||'null'),auth_date:ud.get('auth_date'),start_param:new URLSearchParams(location.search).get('tgWebAppStartParam')||undefined},platform:window.__plat||'ios',version:'8.0',isExpanded:true,
get viewportHeight(){return window.__tgvh||innerHeight},viewportStableHeight:innerHeight,ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},close(){},disableVerticalSwipes(){W.sw=0},enableVerticalSwipes(){W.sw=1},
onEvent(k,f){(L[k]=L[k]||[]).push(f)},offEvent(k,f){L[k]=(L[k]||[]).filter(x=>x!==f)},openLink(u){W.calls.push(['link',u])},openTelegramLink(u){W.calls.push(['tg',u])},HapticFeedback:{impactOccurred(){},notificationOccurred(){}},
BackButton:{onClick(f){bb.push(f)},offClick(f){bb=bb.filter(x=>x!==f)},show(){vis=true},hide(){vis=false}}}};W.back=()=>{if(!vis)return 'hidden';bb.slice().forEach(f=>f());return bb.length};W.nb=()=>vis?bb.length:0})();"""
# what Telegram for iPhone itself runs in every page at the end of the document (WebAppWebView.swift, selectionSource): global variables css, head, style.
# Rev 34 had a function called head: every page stayed empty on the phone.
IOSJS = "document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('script');s.textContent=%s;document.documentElement.appendChild(s)});" % json.dumps('var css = \'*{-webkit-touch-callout:none;} :not(input):not(textarea):not([contenteditable="true"]){-webkit-user-select:none;}\'; var head = document.head || document.getElementsByTagName(\'head\')[0]; var style = document.createElement(\'style\'); style.type = \'text/css\'; style.appendChild(document.createTextNode(css)); head.appendChild(style);')
VV = """(()=>{const v=window.visualViewport;let k=0,o=0;Object.defineProperty(v,'height',{get:()=>innerHeight-k});Object.defineProperty(v,'offsetTop',{get:()=>o});
window.__kb=(h,pan)=>{k=h;o=pan||0;v.dispatchEvent(new Event('resize'));v.dispatchEvent(new Event('scroll'))}})();"""
# anything that sticks out of the screen or is cut, in the visible page / room / sheet
OUT_JS = """()=>{const W=innerWidth,b=[];for(const e of document.querySelectorAll('.scr.on *,.top *,#room.on *,#sheet.on *')){if(e.closest('.wm')||e.closest('svg'))continue;const r=e.getBoundingClientRect();if(r.width&&(r.left<-.5||r.right>W+.5))b.push('out '+e.className+' '+(e.textContent||'').slice(0,24)+' '+Math.round(r.left)+'..'+Math.round(r.right))}return [...new Set(b)]}"""
class Mock:
    def __init__(s, html=None):
        s.html = html or HERE + "/mini.html"; now = int(time.time()); s.n = 100; s.keys = {}
        nm = {A: "Ershad", B1: "امید", C1: "نادیه"}; P = lambda u, seen=0: {"uid": u, "name": nm[u], "seen": seen, "pic": ""}
        s.names = nm; s.rooms = {}
        def room(rid, mem, owner, texts, call=0, new=0):
            m = []
            for i, (u, t) in enumerate(texts): s.n += 1; m.append({"n": s.n, "uid": u, "name": nm.get(u, ""), "text": t, "ts": now - (len(texts) - i) * 50})
            s.rooms[rid] = {"id": rid, "owner": owner, "max": 6, "group": "PULSAR", "call": call, "msgs": m, "mem": [P(u, m[-1 - new]["n"] if u == A else m[-1]["n"]) for u in mem]}
        room(R1, [A, B1], A, [(0, "new"), (B1, "سلام، خوبی؟"), (A, "سلام! همه خوب است"), (B1, "https://example.com/a?b=1&c=2، ببین"), (A, "🌹"), (B1, "خیلی خوب " * 40)])
        room(R2, [B1, A, C1], B1, [(0, "new")] + [((B1, C1, A)[i % 3], "پیام شماره %d " % i + "کلمه " * (i % 9)) for i in range(90)], call=2, new=8)
        room(R3, [A, C1], A, [(0, "new")])
    def me(s, lang):
        ui = dict(UI) if lang == "fa" else {**UI, **wmini_tr.UI[lang]}
        G = lambda i, t, h, d, p: {"id": i, "title": t, "photo": "", "role": "owner", "health": h, "sub": {"active": h != "renew", "until": "1405/11/02", "until_text": "1405/11/02", "days": d}, "porn": p, "manual": 0}
        return {"lang": lang, "ui": ui, "uid": A, "name": "Ershad", "is_owner": True, "staff": True, "bot": "WakhanGuardBot", "old": "", "pic": "", "unread": 9, "help": "WakhanHelp", "gv": dict({"art": "a34", "ui": "u1"}, **getattr(s, "gv", {})), "today": {"removed": 14, "tabchi": 2, "abm": 1},
                "groups": [G(-1001, "PULSAR", "ok", 23, True), G(-1002, "𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓", "ok", 5, False), G(-1003, "واخان | گپ و گفت", "renew", 0, False)]}
    def state(s, r, after, first):
        msgs = [m for m in r["msgs"] if m["n"] > after][-120:]; me = next(m for m in r["mem"] if m["uid"] == A)
        d = {k: r[k] for k in ("id", "owner", "max", "call", "mem")}; d.update(me=A, now=int(time.time()), alive=[m["n"] for m in r["msgs"]], top=s.n, msgs=msgs, sig=s.sig(r))
        if first: d.update(more=False, seen0=me["seen"], group=r["group"])
        return d
    def sig(s, r): return "%s|%d|%d" % (",".join("%d:%d" % (m["uid"], m["seen"]) for m in r["mem"]), r["call"], sum(m["n"] for m in r["msgs"]))
    def say(s, rid, uid, text, **k): s.n += 1; m = dict({"n": s.n, "uid": uid, "name": s.names[uid], "text": text, "ts": int(time.time())}, **k); s.rooms[rid]["msgs"].append(m); return m
    async def open(s, b, w=390, h=844, plat="ios", lang="fa", q="", vv=False, scale=2, extra=None):
        cx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale, has_touch=True); pg = await cx.new_page(); pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.on("dialog", lambda d: asyncio.ensure_future(d.accept())); await pg.add_init_script("window.__plat=%r;" % plat + TGJS + IOSJS + (VV if vv else ""))
        async def rt(r):
            u = r.request.url; U = urllib.parse.urlparse(u); path, qs = U.path, dict(urllib.parse.parse_qsl(U.query)); J = lambda o, st=200: r.fulfill(status=st, body=json.dumps(o, ensure_ascii=False), content_type="application/json")
            try:
                if path in ("/wk/", "/wk"): return await r.fulfill(body=open(s.html, encoding="utf-8").read(), content_type="text/html; charset=utf-8")
                if path.startswith("/wk/font/"): return await r.fulfill(body=open(HERE + "/" + os.path.basename(path), "rb").read(), content_type="font/woff2")
                if path.startswith("/wk/gs/ui/"):
                    import tarfile
                    with tarfile.open(HERE + "/wkgames-r33.tgz") as t: return await r.fulfill(body=t.extractfile("wkgames/ui/" + os.path.basename(path)).read(), content_type="image/webp")
                if path.startswith("/wk/gs/art/"): return await r.fulfill(body=open(HERE + "/art34/" + os.path.basename(path), "rb").read(), content_type="image/webp")
                if "telegram-web-app" in u: return await r.fulfill(body="", content_type="text/javascript")
                if extra:
                    x = extra(path, qs, r.request)
                    if x is not None: return await J(x)
                if path == "/wk/api/s/me": return await J(s.me(lang))
                if path == "/wk/api/s/profile": return await J({"uid": A, "name": "Ershad", "username": "ershad_t", "role": "developer", "pic": "", "help": "WakhanHelp", "chats": {"n": 3, "unread": 9}, "groups": [{"id": -1001, "title": "PULSAR", "photo": "", "role": "owner", "since": "1404/08/12"}], "orders": []})
                if path.startswith("/wk/api/s/profile/"): return await J({"days": [{"n": n, "w": i} for i, n in enumerate((40, 92, 55, 71, 118, 64, 46))], "week": 486, "rank": 3, "total": 12840, "level": "حرفه‌ای", "next": "استاد", "left": 380, "pct": 74})
                if path == "/wk/api/s/help": return await J({"top": ["بن", "سکوت", "قفل لینک"], "topics": [{"key": k, "icon": ic, "title": t, "items": []} for k, ic, t in (("prot", "shield", "محافظت"), ("games", "game", "بازی‌ها"), ("chat", "chat", "چت خصوصی"), ("adm", "user", "ادمین‌ها"))]})
                if path == "/wk/api/s/pc":
                    o = []
                    for x in s.rooms.values():
                        l = x["msgs"][-1]; me = next(m for m in x["mem"] if m["uid"] == A)["seen"]; o.append({"id": x["id"], "mem": x["mem"], "unread": sum(m["n"] > me and m["uid"] not in (0, A) for m in x["msgs"]), "call": x["call"], "ts": l["ts"], "last": {"uid": l["uid"], "name": l["name"], "text": l["text"], "img": 0}})
                    return await J({"rooms": o})
                m = re.fullmatch(r"/wk/api/s/pc/([0-9a-f]{12})(?:/(\w+))?", path)
                if m and m[1] in s.rooms:
                    x, act = s.rooms[m[1]], m[2]; d = r.request.post_data_json if r.request.method == "POST" else {}
                    if act == "send":
                        if d["k"] not in s.keys: q_ = next((z for z in x["msgs"] if z["n"] == d.get("re")), None); s.keys[d["k"]] = s.say(m[1], A, d["text"], k=d["k"], **({"re": {"n": q_["n"], "uid": q_["uid"], "name": q_["name"], "text": q_["text"][:90], "img": 0}} if q_ else {}))
                        return await J({"ok": True, "n": s.keys[d["k"]]["n"], "ts": s.keys[d["k"]]["ts"], "img": ""})
                    if act == "del": x["msgs"] = [z for z in x["msgs"] if z["n"] != d["n"]]; return await J({"ok": True})
                    if act == "cands": return await J({"ok": True, "left": 3, "list": [{"uid": 300 + i, "name": "نفر %d" % i, "inv": i == 2, "pic": ""} for i in range(14)]})
                    if act: return await J({"ok": True})
                    if qs.get("before"): return await J({"old": [], "more": False})
                    me = next(z for z in x["mem"] if z["uid"] == A); me["seen"] = max(me["seen"], int(qs.get("seen") or 0)); aft = int(qs.get("after") or 0)
                    if qs.get("wait"):
                        for _ in range(60):
                            if s.sig(x) != qs.get("sig") or x["msgs"][-1]["n"] > aft: break
                            await asyncio.sleep(.1)
                    return await J(s.state(x, aft, not aft))
                return await r.fulfill(status=404, body="{}")
            except Exception: pass
        await pg.route("**/*", rt); ini = urllib.parse.urlencode({"user": json.dumps({"id": A, "first_name": "Ershad"}), "auth_date": int(time.time()), "hash": "x"})
        await pg.goto("https://x.test/wk/?" + q + "#" + urllib.parse.urlencode({"tgWebAppData": ini, "tgWebAppVersion": "8.0", "tgWebAppPlatform": plat})); await pg.wait_for_timeout(700); return pg
async def launch(p): return await p.webkit.launch() if os.environ.get("WK_ENGINE") == "webkit" else await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
