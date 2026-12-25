# Test rig for the Wakhan guard bot.  Use:  exec(open("/home/claude/rig/head.py",encoding="utf-8").read())  then  await main()
import sys, os, json, hmac, hashlib, urllib.parse, time, asyncio, types, glob, io as _io
from unittest.mock import MagicMock
sys.dont_write_bytecode = True
APPDIR = os.path.abspath(os.environ.get("RIG_APP") or "/home/claude/rig/real25")
if not os.path.isfile(APPDIR + "/bot.py"): raise SystemExit("no app in " + APPDIR)
sys.path.insert(0, APPDIR)
sys.path.append("/home/claude/rig/stubs"); sys.path.append("/usr/local/lib/python3.13/site-packages")
STUBBED = []
for _f in glob.glob(APPDIR + "/*.py"):       # a few files of the stand-in do not compile (masked secrets): fake them
    try: compile(open(_f, encoding="utf-8").read(), _f, "exec")
    except SyntaxError:
        _n = os.path.basename(_f)[:-3]; sys.modules[_n] = MagicMock(); STUBBED.append(_n)
import bot as B
import aiohttp, web as WEB
from PIL import Image as _I, ImageDraw as _D
B.ME.update(id=123456, username="WakhanGuardBot")
CID = -1001234567; OWN = B.OWNER or 777
ROLE = {}; UPH = set(); SLOWU = 5151; NPH = []; INV = []; SENT = []; GONE = set(); FLAKY = set(); PHOTO = {}; IDS = []
class TelegramForbiddenError(Exception): pass
def _jpg(n):
    im = _I.new("RGB", (160, 160)); d = _D.Draw(im)
    for y in range(160): d.line((0, y, 160, y), fill=((40+n*60) % 255, (y+n*40) % 255, 180-y//2))
    d.ellipse((40, 40, 120, 120), fill=(255, 220, 120)); b = _io.BytesIO(); im.save(b, "JPEG", quality=85); return b.getvalue()
class FB:
    token = B.TOKEN; id = 123456
    def __getattr__(s, n):
        async def f(*a, **k):
            NS = types.SimpleNamespace
            def usr(i, nm="X"): return NS(id=i, is_bot=False, first_name=nm, last_name=None, username=None)
            if n == "get_user_profile_photos":
                if a[0] == SLOWU: await asyncio.sleep(60)
                NPH.append(a[0]); return NS(photos=[[NS(file_id="f9", width=160)]] if a[0] in UPH else [])
            if n == "get_chat_member" and a[0] in GONE: raise TelegramForbiddenError("Forbidden: bot was kicked from the supergroup chat")
            if n == "get_chat_member" and a[0] in FLAKY: raise asyncio.TimeoutError()
            if n == "get_chat" and a[0] in PHOTO: return NS(id=a[0], title="x", type="supergroup", permissions=None, photo=NS(small_file_id="f%d" % a[0], small_file_unique_id="AQ%d" % abs(a[0]), big_file_id="b", big_file_unique_id="B"))
            if n == "create_invoice_link": INV.append(k); return "https://t.me/$TESTINVOICE"
            if n in ("send_photo", "send_message"): SENT.append((n, a, k)); return NS(message_id=1)
            if n == "download": k["destination"].write(_jpg(PHOTO.get(int(a[0][1:]), 9))); return
            if n == "get_chat_member": return NS(status="administrator" if a[1] == 123456 else "creator", user=usr(a[1]))
            if n == "get_chat_administrators" and a[0] in ROLE: return [NS(status=ROLE[a[0]], user=usr(OWN, "A"), can_be_edited=False, custom_title=None, can_delete_messages=True, can_restrict_members=True)]
            if n == "get_chat_administrators": return [NS(status=st, user=usr(i, nm), can_be_edited=e, can_delete_messages=True, can_restrict_members=True, can_pin_messages=True, custom_title=None) for i, nm, st, e in ((11, "𝐑𝐞𝐜𝐨𝐢𝐥 a very very long administrator name", "creator", False), (12, "علی", "administrator", True), (13, "Karim", "administrator", False))]
            if n == "get_chat": return NS(id=a[0], title="Test", type="supergroup", photo=None, permissions=None)
            raise RuntimeError(n)
        return f
B.BOT = FB()

def signed(uid, age=30):
    d = {"auth_date": str(int(time.time())-age), "user": json.dumps({"id": uid, "first_name": "𝑨'𝒓𝒂𝒃𝒊"}, ensure_ascii=False), "query_id": "AAH", "signature": "zz"}
    k = hmac.new(b"WebAppData", B.TOKEN.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(k, "\n".join(f"{x}={d[x]}" for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
COOKIE = False
SLOW = {'s': 0, 'fail': 0}; HIT = {'n': 0}

def tables():
    """every table the modules of the app create themselves"""
    import wpanel; wpanel.APP.update(vars(B)); wpanel.APP["BOT"] = B.BOT
    for f in sorted(glob.glob(APPDIR + "/w*.py")):
        name = os.path.basename(f)[:-3]
        src = open(f, encoding="utf-8").read()
        if name in STUBBED or "create table" not in src.lower() or "backup" in name: continue
        try: M = __import__(name)
        except Exception as e: print("tables: import", name, e); continue
        if isinstance(getattr(M, "APP", None), dict): M.APP.update(vars(B))
        if name != "wpanel" and hasattr(M, "P") and M.P is None: M.P = wpanel
        if name in ("web", "wmini") and M.B is None: M.B = B
        for fn in ("initialize",) if name == "wmanaged" else ("tables", "_tables", "_cov_tables", "_mem_tables", "initialize", "setup", "_gdb", "_fp_db"):
            g = getattr(M, fn, None)
            if not callable(g): continue
            try: g(vars(B)) if fn in ("initialize", "setup") else g()
            except Exception as e: print("tables:", name, fn, type(e).__name__, e)

async def main():
    global IDS
    import aiohttp.web as aw
    g = B.group(CID, "Test"); g["paid_until"] = int(time.time())+864000; B.save(g)
    orig = aw.TCPSite.__init__
    def init(s, r, host=None, port=None, **k): orig(s, r, "127.0.0.1", 8799, **k)
    aw.TCPSite.__init__ = init
    import wpanel
    wpanel.APP.update(vars(B)); wpanel.APP["BOT"] = B.BOT
    tables()
    for mod in ("wpanel", "wbetray", "wjoin", "wreport"):
        M = __import__(mod)
        if isinstance(getattr(M, "APP", None), dict): M.APP.update(wpanel.APP)
    try: await WEB.start(B)
    finally: aw.TCPSite.__init__ = orig
    async def prox(req):
        keep = {k: v for k, v in req.headers.items() if k.lower() in ("x-init-data", "content-type", "user-agent") + (("cookie",) if COOKIE else ())}
        if req.path.endswith("/set"):
            HIT["n"] += 1
            if SLOW["s"]: await asyncio.sleep(SLOW["s"])
            if SLOW["fail"]: return aw.Response(status=500, text="{}")
        async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as cs:
            async with cs.request(req.method, "http://127.0.0.1:8799"+str(req.rel_url), headers=keep, data=await req.read()) as r:
                o = aw.Response(body=await r.read(), status=r.status, content_type=r.content_type)
                for c in r.headers.getall("Set-Cookie", []): o.headers.add("Set-Cookie", c)
                return o
    PX = aw.Application(client_max_size=12*1024*1024); PX.router.add_route("*", "/{t:.*}", prox)
    rn = aw.AppRunner(PX, access_log=None); await rn.setup(); await aw.TCPSite(rn, "127.0.0.1", 8798).start()
    for n_ in range(6):
        g_ = B.group(-1009990000-n_, "Extra %d" % n_); g_["paid_until"] = int(time.time())+86400*300; B.save(g_)
    with B.db() as c:
        c.execute("delete from groups where chat_id<>? and chat_id not between -1009990005 and -1009990000", (CID,))
        ids = sorted(r["chat_id"] for r in c.execute("select chat_id from groups") if r["chat_id"] != CID)
    for x, tt in zip(ids, ["𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓", "〛⊱ ࿐ 🇮🇷 🇦🇫 【⊰ 𝐉𝐎𝐊𝐄𝐑", "𝗣𝗨𝗟𝗦𝗔𝗥", "Averyveryverylonggroupnamewithoutanyspacesinsideitatall", "واخان | گپ و گفت"]):
        g = B.group(x); g["title"] = tt; g["paid_until"] = int(time.time())+86400*300; B.save(g)
    GONE.add(ids[5]); FLAKY.add(ids[4]); PHOTO.update({CID: 1, ids[0]: 2, ids[1]: 3})
    IDS = ids
    ROLE.update({CID: 'creator', ids[0]: 'administrator', ids[1]: 'creator', ids[2]: 'administrator'})
    with B.db() as c:
        for x in (CID, ids[0], ids[1], ids[2]): c.execute('insert or ignore into admins values(?,?)', (x, OWN))
        c.execute("update groups set title='GONE-GROUP', paid_until=? where chat_id=?", (int(time.time()+9e6), ids[5]))
        for x in ids[6:]: c.execute("delete from groups where chat_id=?", (x,))
    import wstaff as _w2; _w2.approved = lambda c: True
    B.active = lambda g: True
