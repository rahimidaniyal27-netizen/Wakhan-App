"""Mini app rev 34 (the light look): made-up answers of the server for every new page, pictures of all pages at several phone sizes, and checks:
no page error, nothing sticks out of the screen, nothing lies under the lower bar at the end of a page, the back button leads back, every text has its translation.
  python3 tests_mini34.py [shots]      (pictures go to /tmp/m34shots when "shots" is given)"""
import ast, asyncio, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tests_mock import *
SRC = open(HERE + "/wmini.py", encoding="utf-8").read()
MODEL = LOCKS = None
for n in ast.walk(ast.parse(SRC)):
    if isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "MODEL" for x in n.targets): MODEL = n.value
    if isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "LOCK_STATES" for x in n.targets): LOCKS = ast.literal_eval(n.value)
LK = [("link", "لینک", "link"), ("forward", "فوروارد", "forward"), ("tg", "تگ", "mention"), ("bot", "ربات", "bot"), ("photo", "عکس", "photo"), ("video", "ویدیو", "video"), ("gif", "گیف", "gif"), ("sticker", "استیکر", "sticker"), ("voice", "ویس", "voice"), ("file", "فایل", "file"), ("english", "انگلیسی", "text"), ("cmd", "دستور", "text")]
ON = {"porn", "tabchi", "raid", "captcha", "welcome", "hyper", "abm", "flood", "games", "xp", "replies"}
STATE = {"locks": {"link": "delete", "forward": "warn", "bot": "ban", "gif": "mute"}}
def lit(e, d=None):
    try: return ast.literal_eval(e)
    except Exception: return d
def group(cid, title="PULSAR", can=True, queue=(3, 2, 1, 0), bad=0, days=42, active=True):
    secs = []
    for sec in MODEL.elts:
        key, ttl, icon = [lit(e) for e in sec.elts[:3]]; its = []
        for it in sec.elts[3].elts:
            k, typ, label, hint, default = [lit(e) for e in it.elts[:5]]; d = {"k": k, "t": typ, "label": label, "hint": hint or ""}
            if typ == "t": d["v"] = 1 if k in ON else 0
            elif typ == "c":
                opts = lit(it.elts[5]) if len(it.elts) > 5 else None
                if not opts: opts = [("off", "خاموش"), ("review", "بررسی"), ("delete", "پاک"), ("ban", "بن")] if k.startswith("hv_") else [("Asia/Kabul", "کابل"), ("Asia/Tehran", "تهران")]
                d["opts"] = [[a, b] for a, b in opts]; d["v"] = STATE.get(k, d["opts"][min(1, len(opts) - 1)][0])
            elif typ == "r": d["v"] = default or 3; d["min"], d["max"] = lit(it.elts[5], (1, 10))
            elif typ == "x": d["v"] = "به گروپ خوش آمدی" if k == "welcome_text" else ""
            elif typ == "L": d["locks"] = [{"k": a, "label": b, "v": STATE["locks"].get(a, "free"), "ic": c} for a, b, c in LK]; d["states"] = [list(x) for x in LOCKS]
            elif typ == "A": d["admins"] = [{"id": 5151, "name": "شبنم رسولی", "owner": True, "safe": False, "senior": False, "title": "", "rights": []}, {"id": 6161, "name": "حامد", "owner": False, "safe": True, "senior": True, "title": "ارشد", "rights": ["ban", "mute"]}]
            elif typ == "S": d["v"] = False; d["text"] = "وصل نیست"; d["cats"] = []; d["pick"] = "https://t.me/x"
            elif typ == "R": d["rows"] = [{"i": 0, "q": "سلام", "a": "سلام، خوش آمدی"}] * 5; d["max"] = 30
            elif typ == "W": d["photo"] = False
            elif typ == "D": d["rows"] = [{"i": 0, "h": 9, "m": 0, "t": "صبح بخیر دوستان"}, {"i": 1, "h": 20, "m": 0, "t": "جمعه‌ها مسابقه داریم"}]; d["max"] = 5
            elif typ == "K": d["age_h"] = 20
            elif typ == "V": d["rows"] = []; d["sum"] = {"cards": 4, "removed": 9, "right": 3, "wrong": 0, "pending": 1}
            elif typ == "M": d["rows"] = []; d["kind"] = "mute" if k == "list_mute" else "ban"; d["can"] = True
            its.append(d)
        secs.append({"key": key, "title": ttl, "icon": icon, "items": its})
    q = dict(zip(("joins", "reports", "vision", "cases"), queue))
    return {"photo": "", "app_lang": "fa", "id": cid, "title": title, "lang": "fa", "sub": {"active": active, "until": "1405/11/02", "days": days if active else 0}, "can_edit": can, "role": "owner", "rights": [], "can_grant": True, "is_owner": True,
            "sections": secs, "days": [{"day": "12-%02d" % (23 + i), "msgs": m, "joins": 4, "removed": r} for i, (m, r) in enumerate(((920, 9), (1180, 12), (860, 6), (1460, 18), (1090, 11), (1310, 14), (1600, 26)))],
            "today": {"removed": 12, "tabchi": 2, "abm": 0}, "safe": 6, "manual": 3, "queue_n": sum(queue), "queue": q, "members": 1284,
            "health": {"bad": bad, "items": [{"ok": True, "label": "ربات ادمین است", "hint": ""}, {"ok": not bad, "label": "پشتیبان گروپ", "hint": "آخرین پشتیبان 3 روز پیش", "fix": "backup"}]}, "welcome_photo": False}
NAMES = ["شبنم رسولی", "حامد", "لیلا نوری", "کاوه", "نوید احمدی", "ثریا", "فرهاد کریمی", "Mustafa 🇩🇪 Long Latin Name Here", "𝐑𝐄𝐂𝐎𝐈𝐋", "مریم"]
def members(qs):
    f, q, off = qs.get("f", "all"), qs.get("q", ""), int(qs.get("off", 0))
    rows = [{"uid": 5000 + i, "name": n, "username": "user%d" % i if i % 2 else "", "m7": [612, 540, 471, 38, 120, 4, 0, 77, 9, 15][i], "warns": [0, 0, 1, 2, 0, 0, 0, 0, 3, 0][i], "role": ["owner", "senior", "member", "member", "admin", "member", "member", "member", "member", "member"][i], "vip": i == 5} for i, n in enumerate(NAMES)]
    if f == "admins": rows = [r for r in rows if r["role"] != "member"]
    if f == "warned": rows = [r for r in rows if r["warns"]]
    if q: rows = [r for r in rows if q.lower() in r["name"].lower()]
    return {"count": 1284, "admins": 9, "warned": 3, "warn_max": 3, "more": f == "all" and not q and off == 0, "off": off, "f": f, "top": [{"uid": 5000 + i, "n": [612, 540, 471][i], "name": NAMES[i], "pic": ""} for i in range(3)], "rows": rows}
def member(qs):
    uid = int(qs.get("uid") or 5002); i = (uid - 5000) % len(NAMES)
    return {"uid": uid, "name": NAMES[i], "username": "leila_n", "status": "restricted" if i == 3 else "member", "until": 0, "role": ["owner", "senior", "member", "member", "admin"][i] if i < 5 else "member", "joined": "1403/08/12", "m7": 471, "m30": 1620, "xp": 640,
            "warns": 1, "warn_max": 3, "shield": {}, "gban": False, "viol": {"porn": 0, "lock": 3, "word": 1, "flood": 0, "warn": 1, "mute": 0, "ban": 0}, "can": {"mute": True, "ban": True, "warn": True, "kick": True}, "protected": i < 2,
            "is_bot": False, "last": "امروز 14:05", "lvl": {"title": "همراه", "next": "ستاره", "left": 360, "pct": 64}, "vip": i == 5, "pic": ""}
def queue():
    t = {"t": "14:05", "day": "امروز"}
    return {"n": 6, "joins": [dict(t, uid=7001, name="نوید احمدی", username="navid_a", bio="", can=True), dict(t, uid=7002, name="ثریا", username="", bio="دانشجوی کابل", can=True), dict(t, uid=7003, name="فرهاد کریمی", username="farhad_k", bio="", can=True)],
            "reports": [dict(t, id=31, name="کاوه", n=3, reason="توهین", link="https://t.me/c/1/2", body="این پیام گزارش شده است و متن آن اینجا دیده می‌شود", can={"del": True, "warn": True, "mute": True, "ban": True}), dict(t, id=32, name="Mustafa", n=1, reason="", link="", body="", can={"del": True, "warn": True, "mute": False, "ban": False})],
            "vision": [dict(t, id=41, name="مریم", cat_fa="خون و جسد", score=71, link="https://t.me/c/1/3", can=True)], "cases": []}
def stats(qs):
    d = int(qs.get("days", 30)); cmp = lambda a, p: {"now": a, "pct": p}
    return {"days": d, "labels": {"msgs": "پیام", "joins": "ورود", "left": "خروج", "removed": "پاک‌شده", "net": "رشد"}, "cmp": {"msgs": cmp(8420, 12), "joins": cmp(37, 5), "left": cmp(9, -10), "removed": cmp(96, 0), "net": cmp(28, None)}, "rate": 12,
            "series": [{"day": "2026-12-%02d" % (1 + i % 28), "msgs": 600 + (i * 137) % 900, "joins": 3} for i in range(d)], "best_day": "2026-12-%02d" % (1 + (d - 1) % 28), "hours": [(h * 37) % 90 + 5 for h in range(24)], "best_hour": 21,
            "top": [{"uid": 5000 + i, "name": NAMES[i], "n": [612, 540, 471, 120, 77][i]} for i in range(5)], "viol": {"lock": 41, "word": 28, "porn": 15, "flood": 12}}
def answers(path, qs, req, state={}):
    m = re.fullmatch(r"/wk/api/s/g/(-?\d+)(?:/(\w+))?", path)
    if m:
        cid, act = int(m.group(1)), m.group(2); post = req.method == "POST"
        if not act: return group(cid, {-1001: "PULSAR", -1002: "𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓", -1003: "واخان | گپ و گفت"}.get(cid, "G"), queue=state.get("queue", (3, 2, 1, 0)), bad=state.get("bad", 0), active=cid != -1003)
        if act == "set":
            d = json.loads(req.post_data or "{}"); k, v = d.get("key"), d.get("value")
            if k == "preset": STATE["preset"] = str(v); return {"ok": True, "v": v, "reload": True}
            if str(k).startswith("locks."): STATE["locks"][k[6:]] = v
            return {"ok": True, "v": v}
        if act == "queue": return {"ok": True} if post else queue()
        if act == "members": return members(qs)
        if act == "member": return {"ok": True} if post else member(qs)
        if act == "stats": return stats(qs)
        if act == "timeline": return {"items": [{"id": 1, "day": "امروز", "t": "14:05", "ic": "lock", "html": "لینک از <b>کاوه</b> پاک شد"}, {"id": 2, "day": "امروز", "t": "13:40", "ic": "mute", "html": "<b>مریم</b> در سکوت رفت", "undo": {"uid": 5, "kind": "mute"}}], "next": 0, "cats": [["mod", "مدیریت"], ["prot", "محافظت"]]}
        if act == "backup": return {"backups": [{"title": "PULSAR", "day": "دیروز", "t": "22:10", "admins": 9, "photo": True}], "diff": [], "can": True}
        return {"ok": True}
    if path == "/wk/api/s/lang":
        l = json.loads(req.post_data or "{}").get("lang", "fa"); return {"ok": True, "ui": dict(UI) if l == "fa" else {**UI, **wmini_tr.UI[l]}}
    if path == "/wk/api/s/shop":
        tb = lambda u: [[u * m * 17, u * m * 22, u * m * 5, u * m * 30] for m in range(1, 25)]
        return {"groups": [{"id": -1001, "title": "PULSAR", "photo": "", "own": True, "until": int(time.time()) + 42 * 86400, "porn_until": 0, "sub": {"active": True, "until": "1405/11/02", "days": 42}}, {"id": -1002, "title": "𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓", "photo": "", "own": False, "until": 0, "porn_until": 0, "sub": {"active": False}}],
                "cur": ["AFN", "XTR", "IRT", "USDT", "TON"], "table": {"AFN": tb(1), "XTR": tb(1), "IRT": tb(2400), "USDT": tb(.25), "TON": tb(.1)}, "max": 24, "help": "WakhanHelp", "bot": "WakhanGuardBot"}
    if path == "/wk/api/s/staff/overview": return {"groups": {"total": 12, "active": 9, "exp7": 2, "expired": 1, "new7": 3}, "today": {"removed": 40, "tabchi": 6, "abm": 1}, "msgs_today": 15200, "queue": 4}
    if re.fullmatch(r"/wk/api/s/(ld|mf|fk|ch|qz|wd)/rooms", path): return {"rooms": [], "mine": {"code": "ABC234", "phase": "play", "started": True, "n": 9, "w": 2} if path.endswith("/mf/rooms") and state.get("run") else None}
    return None
# like OUT_JS of tests_mock; what lies inside a row that scrolls sideways may reach past the edge, the row itself may not
OUT34 = """()=>{const W=innerWidth,b=[];for(const e of document.querySelectorAll('.scr.on *,.top *,#room.on *,#sheet.on *,.dock *')){if(e.closest('.wm')||e.closest('svg')||(e.closest('.sc')&&!e.classList.contains('sc')))continue;const r=e.getBoundingClientRect();if(r.width&&(r.left<-.5||r.right>W+.5))b.push('out '+e.className+' '+(e.textContent||'').slice(0,24)+' '+Math.round(r.left)+'..'+Math.round(r.right))}if(document.documentElement.scrollWidth>W+1)b.push('the page scrolls sideways '+document.documentElement.scrollWidth);return [...new Set(b)]}"""
SIZES = [(320, 568, "ios"), (375, 667, "ios"), (390, 844, "ios"), (430, 932, "ios"), (360, 800, "android")]
UNDER = """()=>{const d=document.querySelector('.tab').getBoundingClientRect(),s=document.querySelector('.scr.on');if(!s||!s.lastElementChild)return 0;scrollTo(0,1e6);const r=s.lastElementChild.getBoundingClientRect();return Math.round(r.bottom-d.top)}"""
PAGES = [("home", "go('home')"), ("protect", "go('group')"), ("locksheet", "go('group');lockSheet('link')"), ("section_join", "go('group');openSection('join')"), ("queue", "go('home');openQueue('joins')"), ("queue_reports", "go('home');openQueue('reports')"),
         ("members", "go('mem')"), ("member", "go('mem');openMember(5002)"), ("stats", "go('home');openStats(30)"), ("games", "go('games')"), ("more", "go('more')"), ("sched", "go('more');openSection('join',['sched'])"),
         ("sub", "go('sub')"), ("timeline", "go('more');openTimeline()"), ("backup", "go('more');openBackup()"), ("health", "go('more');openHealth()"), ("help", "go('more');openHelpHome()"), ("profile", "go('me')"), ("chats", "go('pc')"), ("staff", "go('staff')"), ("langsheet", "go('more');langSheet()")]
async def flows(pg):
    """the things a hand does on the pages: every one must end in the state it promises"""
    bad = []; ev = pg.evaluate; W = pg.wait_for_timeout
    async def ok(name, js):
        if not await ev(js): bad.append("flow: " + name)
    await ev("go('home')"); await W(300); await ev("document.querySelectorAll('#s-home .lvs .seg span')[0].click()"); await W(500)
    await ok("level on the home page", "curTab()==='home'&&!SUB&&document.querySelector('#s-home .lvs .seg span.on')===document.querySelectorAll('#s-home .lvs .seg span')[0]")
    await ev("go('group')"); await W(300); await ok("level on the protection page", "document.querySelector('#s-group .lv3 div.on')===document.querySelectorAll('#s-group .lv3 div')[0]")
    await ev("lockSheet('link')"); await W(350); await ok("sheet of a lock", "$('sheet').classList.contains('on')&&document.querySelectorAll('#sheet .sr.pk').length===5&&__tg.nb()===1")
    await ev("document.querySelectorAll('#sheet .sr.pk')[4].click()"); await W(500)
    await ok("lock saved and shown", "!$('sheet').classList.contains('on')&&document.querySelector('#lkl .rw .pill').classList.contains('st-ban')&&lockItem().locks[0].v==='ban'&&__tg.nb()===0")
    await ev("$('k-night').click()"); await W(300); await ok("switch", "$('k-night').classList.contains('on')&&modelOf('night').v===1")
    await ev("openSection('spam')"); await W(250); await ev("step('flood_n',1)"); await W(600); await ok("stepper in a part of the settings", "SUB==='sec'&&+$('k-flood_n').querySelector('b').textContent===modelOf('flood_n').v&&document.querySelectorAll('[id=\"k-flood_n\"]').length===1")
    await ev("ensureHelp().then(()=>openHelp(HELP.topics[1].key))"); await W(500); await ok("help of a part", "HTOPIC===HELP.topics[1].key&&curTab()==='group'&&__tg.nb()===1"); await ev("openHelp('nothing-like-this')"); await W(300); await ok("an unknown help page changes nothing", "HTOPIC===HELP.topics[1].key"); await ev("__tg.back()"); await W(300); await ok("back from help to the part", "SUB==='sec'&&SECK==='spam'&&!HTOPIC")
    await ev("go('home');openQueue('joins')"); await W(450); await ev("document.querySelector('#qbox .qc .bt.s').click()"); await W(450)
    await ok("a join request answered", "document.querySelectorAll('#qbox .qc').length===2&&G.queue.joins===2&&G.queue_n===5")
    await ev("__tg.back()"); await W(300); await ok("home shows one request less", "document.querySelector('#s-home .ls .bg').textContent==='2'")
    await ev("go('mem')"); await W(400); await ok("members list", "document.querySelectorAll('#mbb .ls .rw').length===10&&document.querySelectorAll('#mbb .tp3 div[role]').length===3")
    await ev("$('mbq').value='حامد';memType('حامد')"); await W(800); await ok("search", "document.querySelectorAll('#mbb .ls .rw').length===1&&!document.querySelector('#mbb .tp3')&&$('mbq').value==='حامد'")
    await ev("$('mbq').value='';memType('');memFilter('admins')"); await W(800); await ok("admins only", "document.querySelectorAll('#mbb .ls .rw').length===3&&document.querySelector('#mbf .chip.on').textContent.includes('9')")
    await ev("memFilter('all');"); await W(500); await ev("document.querySelector('#mbb .bts .bt').click()"); await W(500); await ok("more rows", "MB.rows.length===20")
    await ev("openMember(5003)"); await W(450); await ok("member card", "SUB==='mem'&&!!document.querySelector('#mbox .mcd')&&document.querySelectorAll('#mbox .bts .bt').length>=3")
    await ev("document.querySelector('#mbox .bts .bt.y').click()"); await W(450); await ok("after a warning the card is still there", "SUB==='mem'&&!!document.querySelector('#mbox .mcd')")
    await ev("go('home');pickProt()"); await W(350); await ev("protPick(-1002)"); await W(500); await ok("another group", "CID===-1002&&curTab()==='home'&&G&&G.id===-1002&&$('ttl').textContent.includes('𝐑𝐄𝐂𝐎𝐈𝐋')&&LS.get('wk_cid_'+UID0)===-1002")
    await ev("go('more')"); await W(300); await ok("more belongs to that group", "$('sub').textContent.includes('𝐑𝐄𝐂𝐎𝐈𝐋')"); await ev("protPick(-1001)"); await W(400)
    await ev("setLang('en')"); await W(600); await ok("english", "LANG==='en'&&document.documentElement.dir==='ltr'&&$('t-more').textContent.trim()==='More'&&curTab()==='home'")
    await ev("setLang('fa')"); await W(600); await ok("back to dari", "LANG==='fa'&&document.documentElement.dir==='rtl'")
    await ev("go('more');openSection('join',['sched'])"); await W(300); await ev("$('sc-text').value='آزمایش';document.querySelector('#s-more .form .btn2').click()"); await W(700)
    await ok("after adding a scheduled message the same small page is back", "curTab()==='more'&&SUB==='sec'&&SECK==='join'&&SECF&&SECF[0]==='sched'&&!!$('sc-text')&&!$('k-captcha')")
    await ev("go('games')"); await W(300); await ok("games", "document.querySelectorAll('#s-games .gx-t').length===6&&$('sub').textContent.length>3")
    for frm in ("home", "more", "me"):
        await ev("go('%s')" % frm); await W(250); await ev("go('pc')"); await W(300); await ev("__tg.back()"); await W(300); await ok("back from the chats to " + frm, "curTab()==='%s'" % frm)
    await ev("go('home');scrollTo(0,300)"); await W(200); await ok("title strip", "$('stk').classList.contains('on')&&$('stk').textContent===$('ttl').textContent")
    await ev("go('group')"); await W(300); await ok("free to strict", "[...document.querySelectorAll('#s-group .lv3 div')].map(d=>d.querySelectorAll('i.f').length+d.querySelector('b').textContent).join()==='1باز,2معمولی,3آرام'")
    await ev("openSection('join')"); await W(300); await ok("join in parts", "document.querySelectorAll('#s-group .sec.card').length===4&&!$('sc-text')&&!!$('k-tb_ocr')&&!!$('k-captcha')")
    await ev("go('home')"); await W(200); await ok("one page of the group in the document", "!$('s-group').innerHTML&&!$('s-mem').innerHTML&&!$('s-more').innerHTML&&!!$('s-home').innerHTML")
    return bad
async def main(shots):
    bad = []; out = "/tmp/m34shots"; os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await launch(p)
        for w, hh, plat in (SIZES if not shots else [(390, 844, "ios"), (320, 568, "ios")]):
            for lang in (("fa", "ps", "en") if (w, not shots) == (390, True) else ("fa",)):
                M = Mock(); pg = await M.open(b, w, hh, plat=plat, lang=lang, extra=answers)
                for name, js in PAGES:
                    await pg.evaluate("closeSheet()"); await pg.evaluate(js); await pg.wait_for_timeout(450); tag = "%s %dx%d %s" % (name, w, hh, lang)
                    for o in await pg.evaluate(OUT34): bad.append(tag + " " + o)
                    if "sheet" not in name:
                        u = await pg.evaluate(UNDER)
                        if u > 0: bad.append("%s last row %dpx under the lower bar" % (tag, u))
                        await pg.evaluate("scrollTo(0,0)")
                    if shots: await pg.screenshot(path="%s/%s_%d_%s.png" % (out, name, w, lang), full_page=False)
                    raw = await pg.evaluate("[...document.querySelectorAll('.scr.on,.top,#sheet.on')].map(e=>e.innerText).join(' ')")
                    for k in re.findall(r"\b(?:[a-z]{1,3}_[a-z0-9_]+)\b", raw):
                        if k in UI or k.startswith(("h_", "p_", "m_", "q_", "mo_", "g_", "s_", "t_")): bad.append(tag + " text key shown: " + k)
                # the back button: a sub page of every tab leads back to its tab
                for tab, js in (("home", "openQueue()"), ("group", "openSection('spam')"), ("mem", "openMember(5002)"), ("more", "openTimeline()")):
                    await pg.evaluate("go('%s')" % tab); await pg.wait_for_timeout(250); await pg.evaluate(js); await pg.wait_for_timeout(250); n = await pg.evaluate("__tg.nb()"); await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(250)
                    st = await pg.evaluate("[curTab(), SUB, __tg.nb()]")
                    if n != 1 or st != [tab, None, 0]: bad.append("back %s %s: %s %s" % (tab, js, n, st))
                for tab in ("sub", "me", "staff"):
                    await pg.evaluate("go('more');go('%s')" % tab); await pg.wait_for_timeout(250); await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(250)
                    if await pg.evaluate("curTab()") != "more": bad.append("back from %s does not reach More" % tab)
                if (w, lang) == (390, "fa"): bad += await flows(pg)
                bad += ["%dx%d %s page error: %s" % (w, hh, lang, e) for e in pg.errs]; await pg.context.close()
        await b.close()
    keys = set(re.findall(r"""\bT\(\s*["']([a-z0-9_]+)["']""", open(HERE + "/mini.html", encoding="utf-8").read()))
    bad += ["no text for key " + k for k in sorted(keys) if k not in UI and not k.endswith("_") and k not in ("d", "m")]
    bad += ["no %s text for %s" % (l, k) for l in ("ps", "en") for k in sorted(UI) if not wmini_tr.UI[l].get(k)]
    print("\n".join(sorted(set(bad))[:60])); print("RESULT mini34: %s (%d faults)" % ("OK" if not bad else "FAIL", len(set(bad)))); return not bad
if __name__ == "__main__": sys.exit(0 if asyncio.run(main(len(sys.argv) > 1)) else 1)
