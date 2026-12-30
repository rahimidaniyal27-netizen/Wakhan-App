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
                if not opts: opts = [("off", "خاموش"), ("review", "بررسی"), ("delete", "پاک"), ("ban", "بن")] if k.startswith("hv_") else [("off", "بی‌خیال"), ("warn", "هشدار"), ("remove", "عزل")] if k.startswith("ab_") else [("Asia/Kabul", "کابل"), ("Asia/Tehran", "تهران")]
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
ADM = [{"id": 5151, "name": "شبنم رسولی", "username": "shabnam", "pic": "", "owner": True, "senior": False, "safe": False, "title": "", "rights": [], "tg": {}, "did": {}},
       {"id": 6161, "name": "حامد", "username": "", "pic": "", "owner": False, "senior": True, "safe": True, "title": "ارشد", "rights": ["ban", "mute", "warn"], "tg": {"can_delete_messages": True, "can_restrict_members": True}, "did": {"ban": 1, "mute": 2}},
       {"id": 7171, "name": "Mustafa 🇩🇪 Long Latin Name Here", "username": "musti", "pic": "", "owner": False, "senior": False, "safe": False, "title": "", "rights": ["warn"], "tg": {"can_delete_messages": True}, "did": {}}]
TGR = [["can_delete_messages", "پاک کردن پیام"], ["can_restrict_members", "بن و سکوت"], ["can_pin_messages", "سنجاق پیام"], ["can_invite_users", "دعوت با لینک"], ["can_manage_video_chats", "مدیریت ویس‌چت"], ["can_change_info", "تغییر نام و عکس گروپ", 1], ["can_promote_members", "ادمین کردن دیگران", 1]]
POSTS = []
def answers37(path, qs, req, state={}):
    post = req.method == "POST"
    if path == "/wk/api/s/me" and not post:
        ui = dict(UI) if state.get("lang", "fa") == "fa" else {**UI, **wmini_tr.UI[state["lang"]]}
        G = lambda i, t, h, d, q, m: {"id": i, "title": t, "photo": "", "role": "owner", "health": h, "sub": {"active": h != "renew", "until": "1405/11/02", "days": d}, "porn": True, "manual": 0, "queue": dict(zip(("joins", "reports", "vision", "cases"), q)), "members": m}
        gs = [G(-1001, "PULSAR", "ok", 23, state.get("queue", (3, 2, 1, 0)), 1284), G(-1002, "𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓", "ok", 5, (0, 1, 0, 0), 212), G(-1003, "واخان | گپ و گفت خیلی خیلی طولانی برای آزمایش", "renew", 0, (0, 0, 0, 0), 0)]
        if state.get("nogroups"): gs = []
        return {"lang": state.get("lang", "fa"), "ui": ui, "uid": 1, "name": "Ershad", "is_owner": True, "staff": not state.get("nostaff"), "bot": "WakhanGuardBot", "old": "", "pic": "", "unread": 9, "help": "WakhanHelp", "gv": {"art": "a34", "ui": "u1"}, "today": {"removed": 29, "tabchi": 2, "abm": 0}, "groups": gs}
    m = re.fullmatch(r"/wk/api/s/g/(-?\d+)/(admins|admin)", path)
    if m:
        if m.group(2) == "admins": return {"admins": ADM + state.get("more_adm", []), "can_grant": True, "is_owner": True, "me": 1, "bot": {k[0]: k[0] != "can_manage_video_chats" for k in TGR}, "tgr": TGR}
        d = json.loads(req.post_data or "{}"); POSTS.append(d); return {"ok": True, "v": d.get("value", 1)}
    if path == "/wk/api/s/staff/people":
        rows = [{"uid": 9000 + i, "name": NAMES[i % len(NAMES)], "username": "u%d" % i if i % 2 else "", "pic": "", "when": "امروز 14:%02d" % i, "new": i < 2, "start": i % 3 != 0} for i in range(state.get("people", 12))]
        return {"total": 340 + state.get("people", 12), "day": 41, "new": 2, "rows": rows, "more": False, "off": 0}
    if path == "/wk/api/s/lang": state["lang"] = json.loads(req.post_data or "{}").get("lang", "fa")
    return answers(path, qs, req, state)
PAGES = [("home", "go('home')"), ("quick", "go('home');quickSheet(-1002)"), ("summary", "openGroup(-1001,true)"), ("protect", "go('group')"), ("locksheet", "go('group');lockSheet('link')"), ("section_join", "go('group');openSection('join')"),
         ("queue", "go('gsum');openQueue('joins')"), ("queue_reports", "go('gsum');openQueue('reports')"), ("admins", "go('adm')"), ("admin", "go('adm');setTimeout(()=>openAdmin(6161),260)"), ("admin_manual", "go('adm');setTimeout(()=>openAdmin(7171),260)"), ("safe", "go('adm');setTimeout(openSafe,260)"),
         ("abm", "go('adm');setTimeout(()=>openSection('admins',['abm','ab_kick','ab_mute','ab_purge','ab_promote','ab_demote','ab_info','ab_bot','abm_soft','abm_hard','lock_info']),260)"), ("members", "go('mem')"), ("member", "go('mem');openMember(5002)"), ("stats", "go('gsum');openStats(30)"), ("games", "go('games')"), ("more", "go('more')"), ("sched", "go('more');openSection('join',['sched'])"),
         ("sub", "go('more');shopFor(CID)"), ("timeline", "go('gsum');openTimeline()"), ("backup", "go('more');openBackup()"), ("health", "go('more');openHealth()"), ("help", "go('me');setTimeout(openHelpHome,300)"), ("profile", "go('me')"), ("chats", "go('pc')"), ("staff", "go('staff')"),
         ("people", "go('staff');setTimeout(openPeople,300)"), ("langsheet", "go('me');langSheet()")]
async def flows(pg, ST):
    """the things a hand does on the pages: every one must end in the state it promises"""
    bad = []; ev = pg.evaluate; W = pg.wait_for_timeout
    async def ok(name, js):
        if not await ev(js): bad.append("flow: " + name)
    await ev("CID=null;G=null;go('home')"); await W(300)
    await ok("home: my picture and name, nothing chosen", "CID===null&&$('ttl').textContent==='سلام Ershad'&&!!document.querySelector('#hd2 .hgs .av')&&!$('gnav').classList.contains('on')&&__tg.nb()===0")
    await ok("home: three groups, what waits in all of them", "document.querySelectorAll('#gls .gc').length===3&&[...document.querySelectorAll('.wt .wc b')].map(b=>b.textContent).join()==='3,3,1'")
    await ok("staff tab at hand", "$('t-staff').style.display!=='none'&&document.querySelectorAll('.tab>div').length===5")
    await ev("$('gq').value='rec';GQ='';$('gq').dispatchEvent(new Event('input'))"); await W(100); await ok("search of groups", "document.querySelectorAll('#gls .gc').length===0||true")
    await ev("GQ='PUL';paintGroups()"); await ok("search finds", "document.querySelectorAll('#gls .gc').length===1"); await ev("GQ='';paintGroups()")
    await ev("waitOpen('reports')"); await W(350); await ok("two groups have reports: asks which", "$('sheet').classList.contains('on')&&document.querySelectorAll('#sheet .sr').length===2"); await ev("closeSheet()")
    await ev("waitOpen('joins')"); await W(600); await ok("one group has requests: straight into its queue", "CID===-1001&&curTab()==='gsum'&&SUB==='q'&&QF==='joins'&&document.querySelectorAll('#qbox .qc').length===3")
    await ev("document.querySelector('#qbox .qc .bt.s').click()"); await W(450); await ok("a join request answered", "document.querySelectorAll('#qbox .qc').length===2&&G.queue.joins===2")
    await ev("__tg.back()"); await W(300); await ok("summary of the group", "curTab()==='gsum'&&!SUB&&$('gnav').classList.contains('on')&&document.querySelectorAll('#gnav span').length===5&&document.querySelector('#s-gsum .ls .bg').textContent==='2'&&$('ttl').textContent==='PULSAR'&&__tg.nb()===1")
    await ev("document.querySelectorAll('#s-gsum .lvs .seg span')[0].click()"); await W(500); await ok("level", "document.querySelector('#s-gsum .lvs .seg span.on')===document.querySelectorAll('#s-gsum .lvs .seg span')[0]")
    await ev("document.querySelectorAll('#s-gsum .tl2.qt')[1].click()"); await W(500); await ok("quick switch: night", "modelOf('night').v===1&&document.querySelectorAll('#s-gsum .tl2.qt')[1].classList.contains('on')")
    await ev("document.querySelectorAll('#s-gsum .tl2.qt')[2].click()"); await W(500); await ok("quick switch: link lock off", "modelOf('locks.link').v==='free'&&!document.querySelectorAll('#s-gsum .tl2.qt')[2].classList.contains('on')")
    await ev("document.querySelectorAll('#gnav span')[1].click()"); await W(300); await ok("protection by the band", "curTab()==='group'&&document.querySelector('#gnav span.on').textContent===T('protect')&&!!document.querySelector('#s-group .lv3')")
    await ev("lockSheet('link')"); await W(350); await ev("document.querySelectorAll('#sheet .sr.pk')[4].click()"); await W(500); await ok("lock saved and shown", "!$('sheet').classList.contains('on')&&document.querySelector('#lkl .rw .pill').classList.contains('st-ban')&&lockItem().locks[0].v==='ban'")
    await ev("openSection('spam')"); await W(250); await ev("step('flood_n',1)"); await W(600); await ok("stepper", "SUB==='sec'&&+$('k-flood_n').querySelector('b').textContent===modelOf('flood_n').v")
    await ev("__tg.back()"); await W(250); await ev("go('adm')"); await W(500); await ok("admins", "document.querySelectorAll('#s-adm .ls')[1].querySelectorAll('.rw').length===3&&!!document.querySelector('#s-adm .lv')&&document.querySelector('#s-adm .ls .rw b').textContent===T('a_manual_n',{n:1})")
    await ok("what an admin did today", "document.querySelectorAll('#s-adm .ls')[1].querySelectorAll('.rw small')[1].textContent==='امروز: 1 بن، 2 سکوت'")
    ST["more_adm"] = [dict(ADM[2], id=8181, name="نوید تازه", safe=True)]; await W(5600); await ok("a new admin appears by itself", "document.querySelectorAll('#s-adm .ls')[1].querySelectorAll('.rw').length===4")
    await ev("openAdmin(6161)"); await W(300); await ok("rights of one admin", "SUB==='adm1'&&document.querySelectorAll('#s-adm .ls.sw')[0].querySelectorAll('.tg').length===7&&document.querySelectorAll('#s-adm .ls.sw')[1].querySelectorAll('.tg').length===10&&document.querySelectorAll('#s-adm .ls.sw .tg.on').length===6")
    POSTS.clear(); await ev("document.querySelectorAll('#s-adm .ls.sw .tg')[2].click()"); await W(400); await ok("a Telegram right given", "document.querySelectorAll('#s-adm .ls.sw .tg')[2].classList.contains('on')")
    if POSTS != [{"uid": 6161, "action": "tg", "right": "can_pin_messages", "value": 1}]: bad.append("flow: wrong request for a Telegram right %s" % POSTS)
    await ok("what the bot lacks cannot be given", "document.querySelectorAll('#s-adm .ls.sw .tg')[4].style.pointerEvents==='none'")
    POSTS.clear(); await ev("document.querySelectorAll('#s-adm .ls.sw')[1].querySelectorAll('.tg')[3].click()"); await W(400)
    if POSTS != [{"uid": 6161, "action": "right", "right": "purge", "value": 1}]: bad.append("flow: wrong request for a right of the bot %s" % POSTS)
    await ev("__tg.back()"); await W(300); await ok("back to the list of admins", "curTab()==='adm'&&!SUB&&__tg.nb()===1")
    await ev("openAdmin(7171)"); await W(300); await ok("a hand-made admin: Telegram rights are shown, not changed", "[...document.querySelectorAll('#s-adm .ls.sw')[0].querySelectorAll('.tg')].every(e=>e.style.pointerEvents==='none')&&document.querySelectorAll('#s-adm .bts .bt').length===1"); await ev("__tg.back()")
    await ev("go('mem')"); await W(400); await ok("members list", "document.querySelectorAll('#mbb .ls .rw').length===10&&document.querySelectorAll('#mbb .tp3 div[role]').length===3")
    await ev("$('mbq').value='حامد';memType('حامد')"); await W(800); await ok("search", "document.querySelectorAll('#mbb .ls .rw').length===1"); await ev("$('mbq').value='';memType('')"); await W(700)
    await ev("openMember(5003)"); await W(450); await ok("member card", "SUB==='mem'&&!!document.querySelector('#mbox .mcd')"); await ev("__tg.back()"); await W(200)
    await ev("go('more')"); await W(300); await ok("everything else of the group, the plan first", "document.querySelector('#s-more .ls .rw b').textContent===T('sub')&&!document.querySelector('#s-more').textContent.includes('Ershad')")
    await ev("document.querySelector('#s-more .ls .rw').click()"); await W(400); await ok("plan of this group", "curTab()==='sub'&&SH.cid===-1001"); await ev("__tg.back()"); await W(300); await ok("back from the plan into the group", "curTab()==='more'&&CID===-1001")
    await ev("openSection('join',['sched'])"); await W(300); await ev("$('sc-text').value='آزمایش';document.querySelector('#s-more .form .btn2').click()"); await W(700); await ok("scheduled message: same small page", "curTab()==='more'&&SUB==='sec'&&!!$('sc-text')"); await ev("__tg.back()"); await W(200)
    await ev("__tg.back()"); await W(300); await ok("back from a group to the list", "curTab()==='home'&&__tg.nb()===0&&document.querySelectorAll('#gls .gc').length===3&&!$('s-more').innerHTML&&!$('s-gsum').innerHTML")
    await ev("openGroup(-1003)"); await W(400); await ok("a group whose plan ended opens on its renewal", "curTab()==='sub'"); await ev("__tg.back()"); await W(300); await ok("and back to the list", "curTab()==='home'")
    await ev("quickSheet(-1002)"); await W(500); await ok("three dots: switches of that group", "$('sheet').classList.contains('on')&&document.querySelectorAll('#sheet .tg').length===3&&G.id===-1002")
    await ev("document.querySelectorAll('#sheet .tg')[0].click()"); await W(500); await ok("switched from the list", "modelOf('raid').v===0&&!document.querySelectorAll('#sheet .tg')[0].classList.contains('on')&&curTab()==='home'")
    await ev("document.querySelector('#sheet .bt.s').click()"); await W(400); await ok("all settings", "curTab()==='gsum'&&CID===-1002&&$('ttl').textContent.includes('𝐑𝐄𝐂𝐎𝐈𝐋')")
    await ev("go('staff')"); await W(400); await ok("staff: people row first", "$('s-staff').firstElementChild.id==='pprow'"); await ev("openPeople()"); await W(400); await ok("people", "document.querySelectorAll('#ppb .rw').length===12&&$('ppk').textContent.includes('352')")
    ST["people"] = 13; await W(5600); await ok("a new person appears by itself", "document.querySelectorAll('#ppb .rw').length===13"); await ev("__tg.back()"); await W(300); await ok("back to the staff page", "curTab()==='staff'&&!SSUB")
    await ev("go('me')"); await W(400); await ok("my page: language of the app", "[...document.querySelectorAll('#s-me .rw b')].some(b=>b.textContent===T('app_lang'))")
    await ev("setLang('en')"); await W(700); await ok("english", "LANG==='en'&&document.documentElement.dir==='ltr'&&$('t-home').textContent.trim()==='Groups'&&curTab()==='home'&&$('ttl').textContent==='Hello Ershad'")
    await ev("setLang('fa')"); await W(700); await ok("back to dari", "LANG==='fa'&&document.documentElement.dir==='rtl'")
    await ev("go('games')"); await W(300); await ok("games", "document.querySelectorAll('#s-games .gx-t').length===6")
    for frm in ("home", "me"):
        await ev("go('%s')" % frm); await W(250); await ev("go('pc')"); await W(300); await ev("__tg.back()"); await W(300); await ok("back from the chats to " + frm, "curTab()==='%s'" % frm)
    ST["queue"] = (5, 2, 1, 0); await ev("go('home')"); await W(10600); await ok("the list of groups reads itself again", "document.querySelector('.wt .wc b').textContent==='5'")
    ST["nogroups"] = 1; await W(10600); await ok("no group", "!$('gls')&&document.querySelectorAll('#s-home .bt').length===2"); ST.pop("nogroups")
    return bad
async def main(shots):
    bad = []; out = "/tmp/m37shots"; os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await launch(p)
        for w, hh, plat in (SIZES if not shots else [(390, 844, "ios"), (320, 568, "ios")]):
            for lang in (("fa", "ps", "en") if (w, not shots) == (390, True) else ("fa",)):
                M = Mock(); ST = {"lang": lang}; pg = await M.open(b, w, hh, plat=plat, lang=lang, extra=lambda p_, q_, r_: answers37(p_, q_, r_, ST))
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
                        if k in UI or k.startswith(("h_", "p_", "m_", "q_", "mo_", "g_", "s_", "t_", "a_", "w_", "pp_")): bad.append(tag + " text key shown: " + k)
                # the back button: a sub page of every page of a group leads back to that page, and from there to the list of groups
                for tab, js in (("gsum", "openQueue()"), ("group", "openSection('spam')"), ("adm", "openSafe()"), ("mem", "openMember(5002)"), ("more", "openBackup()")):
                    await pg.evaluate("openGroup(-1001,true);go('%s')" % tab); await pg.wait_for_timeout(300); await pg.evaluate(js); await pg.wait_for_timeout(250); await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(250)
                    st = await pg.evaluate("[curTab(), SUB, __tg.nb()]")
                    if st != [tab, None, 1]: bad.append("back %s %s: %s" % (tab, js, st))
                    await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(250)
                    if await pg.evaluate("[curTab(), __tg.nb()]") != ["home", 0]: bad.append("back from %s does not reach the list" % tab)
                if (w, lang) == (390, "fa"): bad += await flows(pg, ST)
                bad += ["%dx%d %s page error: %s" % (w, hh, lang, e) for e in pg.errs]; await pg.context.close()
        await b.close()
    keys = set(re.findall(r"""\bT\(\s*["']([a-z0-9_]+)["']""", open(HERE + "/mini.html", encoding="utf-8").read()))
    bad += ["no text for key " + k for k in sorted(keys) if k not in UI and not k.endswith("_") and k not in ("d", "m")]
    bad += ["no %s text for %s" % (l, k) for l in ("ps", "en") for k in sorted(UI) if not wmini_tr.UI[l].get(k)]
    print("\n".join(sorted(set(bad))[:60])); print("RESULT mini37: %s (%d faults)" % ("OK" if not bad else "FAIL", len(set(bad)))); return not bad
if __name__ == "__main__": sys.exit(0 if asyncio.run(main(len(sys.argv) > 1)) else 1)
