import sys
src=open("/tmp/t_sec.py").read().split("from types import SimpleNamespace")[0].replace("/tmp/bt","/tmp/hvdbg/real")
exec(src)
import json,hmac,hashlib,urllib.parse,time,asyncio,types
from unittest.mock import AsyncMock, MagicMock
import py_compile,glob,os
for f in glob.glob("/tmp/hvdbg/real/*.py"):
    try: compile(open(f,encoding="utf-8").read(),f,"exec")
    except SyntaxError: sys.modules[os.path.basename(f)[:-3]]=MagicMock(); print("STUB",os.path.basename(f))
sys.path.insert(0,"/tmp/hvdbg/real"); sys.path.append("/tmp/tnj/stubs")
import web as WEB, aiohttp
B.TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken"; B.ME.update(id=123456,username="WakhanGuardBot")
CID=-1001234567; OWN=B.OWNER or 777
g=B.group(CID,"Test"); g["paid_until"]=int(time.time())+864000; B.save(g)
class FB:
    token=B.TOKEN; id=123456
    def __getattr__(s,n):
        async def f(*a,**k):
            if n=="get_chat_member": return types.SimpleNamespace(status="administrator" if a[1]==123456 else "creator",user=types.SimpleNamespace(id=a[1],is_bot=False,first_name="X",username=None))
            if n=="get_chat_administrators": return []
            if n=="get_chat": return types.SimpleNamespace(id=a[0],title="Test",type="supergroup",photo=None,permissions=None)
            raise RuntimeError(n)
        return f
B.BOT=FB()
def signed(uid,age=30):
    d={"auth_date":str(int(time.time())-age),"user":json.dumps({"id":uid,"first_name":"𝑨'𝒓𝒂𝒃𝒊"},ensure_ascii=False),"query_id":"AAH","signature":"zz"}
    k=hmac.new(b"WebAppData",B.TOKEN.encode(),hashlib.sha256).digest()
    d["hash"]=hmac.new(k,"\n".join(f"{x}={d[x]}" for x in sorted(d)).encode(),hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
COOKIE=True
async def main():
    P0=None
    import aiohttp.web as aw
    orig=aw.TCPSite.__init__
    def init(s,r,host=None,port=None,**k): orig(s,r,"127.0.0.1",8799,**k)
    aw.TCPSite.__init__=init
    import wpanel
    wpanel.APP.update(vars(B)); wpanel.APP["BOT"]=B.BOT
    import re as _re,glob as _g
    with B.db() as c:
        for f in _g.glob("/home/claude/wk/guardap/w*.py"):
            for m in _re.finditer(r'"(create table if not exists wk_[^"]*?\))"',open(f).read()):
                try: c.execute(m.group(1))
                except Exception as e: pass
        c.execute("insert or ignore into admins(chat_id,user_id) values(?,?)",(CID,OWN)) if 0 else None
    for mod in ("wpanel","wbetray","wjoin","wreport"):
        M=__import__(mod)
        if isinstance(getattr(M,"APP",None),dict): M.APP.update(wpanel.APP)
        try: M._tables()
        except Exception as e: print("tables",mod,e)
    t=asyncio.create_task(WEB.start(B)); await asyncio.sleep(2)
    if t.done() and t.exception(): raise t.exception()
    import wstaff as _ws; _ws.approved=lambda c: c==CID
    _oa=B.active; B.active=lambda g: g['id']==CID or _oa(g)
    U="http://127.0.0.1:8798"
    import aiohttp.web as W2
    async def prox(req):
        keep={k:v for k,v in req.headers.items() if k.lower() in ("x-init-data","content-type","user-agent") + (("cookie",) if COOKIE else ())}
        async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as cs:
            async with cs.request(req.method,"http://127.0.0.1:8799"+str(req.rel_url),headers=keep,data=await req.read()) as r:
                o=W2.Response(body=await r.read(),status=r.status,content_type=r.content_type)
                for c in r.headers.getall("Set-Cookie",[]): o.headers.add("Set-Cookie",c)
                return o
    PX=W2.Application(); PX.router.add_route("*","/{t:.*}",prox); rn=W2.AppRunner(PX); await rn.setup(); aw.TCPSite.__init__=orig; await W2.TCPSite(rn,"127.0.0.1",8798).start()
    async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as s:
        async def go(n,p,h=None,ck=None,want=None,body=None):
            async with s.request("POST" if body is not None else "GET",U+p,headers=h or {},cookies=ck or {},json=body) as r:
                x=await r.text(); ok=(r.status==want); print("OK  " if ok else "FAIL",n,"->",r.status,"want",want,x[:90].replace("\n"," ") if not ok else "", "cookie" if "wk_s" in r.cookies else ""); return r,x
        i=signed(OWN)
        r,_=await go("me fresh login","/wk/api/s/me",{"X-Init-Data":i},want=200); ck={"wk_s":r.cookies["wk_s"].value} if "wk_s" in r.cookies else {}
        await go("me stale + session cookie","/wk/api/s/me",{"X-Init-Data":signed(OWN,200000)},ck,want=200)
        await go("me none","/wk/api/s/me",want=401)
        await go("me forged","/wk/api/s/me",{"X-Init-Data":i[:-4]+"0000"},want=401)
        await go("ui","/wk/api/s/ui?lang=fa",{"X-Init-Data":i},want=200)
        await go("help","/wk/api/s/help",{"X-Init-Data":i},want=200)
        await go("group","/wk/api/s/g/%d"%CID,{"X-Init-Data":i},want=200)
        await go("group none","/wk/api/s/g/%d"%CID,want=401)
        _,x=await go("SAVE a setting","/wk/api/s/g/%d/set"%CID,{"X-Init-Data":i},want=200,body={"key":"captcha","value":0}); print("     saved:",x[:60],"db:",B.group(CID)["s"].get("captcha"))
        await go("SAVE stranger","/wk/api/s/g/%d/set"%CID,{"X-Init-Data":signed(4242)},want=403,body={"key":"captcha","value":1})
        await go("set none","/wk/api/s/g/%d/set"%CID,body={"k":"porn","v":0},want=401)
        for x in ("overview","groups","feed","health","black","orders","assistants","bcast"):
            await go("staff "+x,"/wk/api/s/staff/"+x,{"X-Init-Data":i},want=200); await go("staff "+x+" none","/wk/api/s/staff/"+x,want=401); 
            await go("staff "+x+" stranger","/wk/api/s/staff/"+x,{"X-Init-Data":signed(4242)},want=403)
        await go("old api needs login","/wk/api/me",want=401)
        await go("old api with login","/wk/api/me",{"X-Init-Data":i},want=200)
        for p,m in (("/wk/","Wakhan Panel"),("/wk/?old=1",None),("/wk/s","Wakhan Panel")):
            async with s.get(U+p) as r: x=await r.text(); print("OK  " if ("Wakhan Panel" in x)==bool(m) else "FAIL","page",p)
async def br():
    sys.path.append("/usr/local/lib/python3.13/site-packages"); from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for name,path,uid,want in (("main","/wk/",OWN,"s-home"),("staff","/wk/?p=staff",OWN,"s-staff"),("group link","/wk/?tgWebAppStartParam=gm1001234567",OWN,"s-group")):
            cx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2); pg=await cx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("response",lambda r:errs.append((r.status,r.url)) if r.status>=400 else None)
            await pg.goto("http://127.0.0.1:8798"+path+"#"+urllib.parse.urlencode({"tgWebAppData":signed(uid),"tgWebAppVersion":"8.0","tgWebAppPlatform":"ios"})); await pg.wait_for_timeout(2500)
            got=await pg.evaluate("document.querySelector('.scr.on').id"); fail=await pg.evaluate("document.body.innerText.includes('ورود تأیید نشد')")
            if name=="group link":
                before=B.group(CID)["s"].get("raid"); await pg.evaluate("document.getElementById('k-raid').click()"); await pg.wait_for_timeout(900); print("TAP raid in the real page:",before,"->",B.group(CID)["s"].get("raid"))
            print("OK  " if got==want and not fail and not errs else "FAIL","browser",name,got,"authfail=",fail,errs); await pg.screenshot(path="/tmp/hvdbg/real_%s.png"%name.split()[0])
_m=main
async def both(): await _m(); await br()
asyncio.run(both())
