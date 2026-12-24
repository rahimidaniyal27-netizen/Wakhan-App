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
GONE=set(); FLAKY=set(); PHOTO={}
class TelegramForbiddenError(Exception): pass
import io as _io
from PIL import Image as _I, ImageDraw as _D
def _jpg(n):
    im=_I.new("RGB",(160,160)); d=_D.Draw(im)
    for y in range(160): d.line((0,y,160,y),fill=((40+n*60)%255,(y+n*40)%255,180-y//2))
    d.ellipse((40,40,120,120),fill=(255,220,120)); b=_io.BytesIO(); im.save(b,"JPEG",quality=85); return b.getvalue()
class FB:
    token=B.TOKEN; id=123456
    def __getattr__(s,n):
        async def f(*a,**k):
            if n=="get_chat_member" and a[0] in GONE: raise TelegramForbiddenError("Forbidden: bot was kicked from the supergroup chat")
            if n=="get_chat_member" and a[0] in FLAKY: raise asyncio.TimeoutError()
            if n=="get_chat" and a[0] in PHOTO: return types.SimpleNamespace(id=a[0],title="x",type="supergroup",permissions=None,photo=types.SimpleNamespace(small_file_id="f%d"%a[0],small_file_unique_id="AQ%d"%abs(a[0]),big_file_id="b",big_file_unique_id="B"))
            if n=="download": k["destination"].write(_jpg(PHOTO[int(a[0][1:])])); return
            if n=="get_chat_member": return types.SimpleNamespace(status="administrator" if a[1]==123456 else "creator",user=types.SimpleNamespace(id=a[1],is_bot=False,first_name="X",username=None))
            if n=="get_chat_administrators": return [types.SimpleNamespace(status=st,user=types.SimpleNamespace(id=i,is_bot=False,first_name=nm,last_name=None,username=None),can_be_edited=e,can_delete_messages=True,can_restrict_members=True,can_pin_messages=True,custom_title=None) for i,nm,st,e in ((11,"𝐑𝐞𝐜𝐨𝐢𝐥 a very very long administrator name","creator",False),(12,"علی","administrator",True),(13,"Karim","administrator",False))]
            if n=="get_chat": return types.SimpleNamespace(id=a[0],title="Test",type="supergroup",photo=None,permissions=None)
            raise RuntimeError(n)
        return f
B.BOT=FB()
def signed(uid,age=30):
    d={"auth_date":str(int(time.time())-age),"user":json.dumps({"id":uid,"first_name":"𝑨'𝒓𝒂𝒃𝒊"},ensure_ascii=False),"query_id":"AAH","signature":"zz"}
    k=hmac.new(b"WebAppData",B.TOKEN.encode(),hashlib.sha256).digest()
    d["hash"]=hmac.new(k,"\n".join(f"{x}={d[x]}" for x in sorted(d)).encode(),hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
COOKIE=False
SLOW={'s':0,'fail':0}; HIT={'n':0}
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
        if req.path.endswith("/set"):
            HIT["n"]+=1
            if SLOW["s"]: await asyncio.sleep(SLOW["s"])
            if SLOW["fail"]: return W2.Response(status=500,text="{}")
        async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as cs:
            async with cs.request(req.method,"http://127.0.0.1:8799"+str(req.rel_url),headers=keep,data=await req.read()) as r:
                o=W2.Response(body=await r.read(),status=r.status,content_type=r.content_type)
                for c in r.headers.getall("Set-Cookie",[]): o.headers.add("Set-Cookie",c)
                return o
    PX=W2.Application(); PX.router.add_route("*","/{t:.*}",prox); rn=W2.AppRunner(PX); await rn.setup(); aw.TCPSite.__init__=orig; await W2.TCPSite(rn,"127.0.0.1",8798).start()
    for n_ in range(6):
        g_=B.group(-1009990000-n_,"Extra %d"%n_); g_["paid_until"]=int(time.time())+86400*300; B.save(g_)
    with B.db() as c:
        c.execute("delete from groups where chat_id<>? and chat_id not between -1009990005 and -1009990000",(CID,)); ids=sorted(r["chat_id"] for r in c.execute("select chat_id from groups") if r["chat_id"]!=CID)
    for x,tt in zip(ids,["𝐑𝐄𝐂𝐎𝐈𝐋 𝐂𝐇𝐀𝐓","〛⊱ ࿐ 🇮🇷 🇦🇫 【⊰ 𝐉𝐎𝐊𝐄𝐑","𝗣𝗨𝗟𝗦𝗔𝗥","Averyveryverylonggroupnamewithoutanyspacesinsideitatall","واخان | گپ و گفت"]):
        g=B.group(x); g["title"]=tt; g["paid_until"]=int(time.time())+86400*300; B.save(g)
    GONE.add(ids[5]); FLAKY.add(ids[4]); PHOTO.update({CID:1,ids[0]:2,ids[1]:3})
    global IDS; IDS=ids
    g_=B.group(CID); g_['s']['sched']=[]; B.save(g_)  # sched_reset
    with B.db() as c: c.execute("update groups set title='GONE-GROUP', paid_until=? where chat_id=?",(int(time.time())+9e6,ids[5]))
    for x in ids[6:]:
        with B.db() as c: c.execute("delete from groups where chat_id=?",(x,))
    import wstaff as _w2; _w2.approved=lambda c: True
    B.active=lambda g: True
AUD="""()=>{const W=document.documentElement.clientWidth,bad=[];const scr=document.querySelector('.scr.on');
 for(const e of document.querySelectorAll('.top *, .scr.on *, .tab *')){const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;let sc=false;for(let p=e.parentElement;p;p=p.parentElement){const o=getComputedStyle(p).overflowX;if(o!=='visible'&&p!==document.body&&p!==document.documentElement){sc=true;break}}if(sc||e.closest('.hero'))continue;
  if(r.left<-0.5||r.right>W+0.5)bad.push('SCREEN '+e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(r.left)+'..'+Math.round(r.right)+' '+(e.textContent||'').slice(0,25));
  const c=e.parentElement&&e.parentElement.closest('.card,.tile,.tool,.hb,.kpi div,.stat div,.tp,.lg,.lgm');if(c){const q=c.getBoundingClientRect();if(r.left<q.left-0.5||r.right>q.right+0.5||r.bottom>q.bottom+1.5)bad.push('CARD '+e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(r.left)+'..'+Math.round(r.right)+' in '+Math.round(q.left)+'..'+Math.round(q.right)+' '+(e.textContent||'').slice(0,25))}
  if(e.scrollWidth>e.clientWidth+2&&e.clientWidth>0&&e.matches('.seg span,.btn2,.btn3,.pill,.tool b,.tile b,.kpi small,.stat small,.tab span'))bad.push('CLIP '+e.className+' '+e.textContent.slice(0,25));}
 scrollTo(0,1e6);const tab=document.querySelector('.tab').getBoundingClientRect().top;const k=[...scr.children].filter(e=>e.getBoundingClientRect().height>0).pop();const gap=k?Math.round(tab-k.getBoundingClientRect().bottom):99;if(gap<8)bad.push('BOTTOM hidden gap='+gap);scrollTo(0,0);return [...new Set(bad)]}"""
async def br():
    sys.path.append("/usr/local/lib/python3.13/site-packages"); from playwright.async_api import async_playwright
    tot=0;n=0
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        H="http://127.0.0.1:8798/wk/"; frag=lambda age=30:"#"+urllib.parse.urlencode({"tgWebAppData":signed(OWN,age),"tgWebAppVersion":"8.0","tgWebAppPlatform":"ios"})
        for lang in ("fa","ps","en"):
            cx=await b.new_context(viewport={"width":390,"height":760},device_scale_factor=2); pg=await cx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.goto(H+frag()); await pg.wait_for_timeout(1500)
            if 1: await pg.evaluate("setLang('%s')"%lang); await pg.wait_for_timeout(700)
            async def aud(name,shot=False):
                nonlocal tot,n
                for w in (320,360,390,430):
                    await pg.set_viewport_size({"width":w,"height":760}); await pg.wait_for_timeout(60); r=await pg.evaluate(AUD); n+=1
                    for x in r[:4]: print("BAD",lang,w,name,x); tot+=1
                await pg.set_viewport_size({"width":390,"height":760})
                if shot: await pg.screenshot(path="/tmp/hvdbg/v_%s_%s.png"%(name,lang),full_page=shot=="full")
            await aud("home",True); await pg.click("#lg"); await pg.wait_for_timeout(250); await aud("langmenu",True); await pg.evaluate("document.body.click()")
            await pg.evaluate("openGroup(%d)"%CID); await pg.wait_for_timeout(700)
            keys=await pg.evaluate("G.sections.map(s=>s.key)")
            for k in keys:
                await pg.evaluate("document.querySelectorAll('.sec').forEach(e=>e.classList.toggle('open',e.id==='sec-%s'))"%k)
                await pg.evaluate("document.querySelectorAll('.ad').forEach(e=>e.classList.add('open'))"); await aud("sec_"+k,"full" if k in("join","lang","porn") else False)
            for fn in ("openTimeline()","openQueue()","openStats()","openHealth()","openBackup()","openMember()"):
                await pg.evaluate("go('group')"); await pg.wait_for_timeout(150); await pg.evaluate(fn); await pg.wait_for_timeout(500); await aud(fn[:-2],fn=="openHealth()")
            for t in ("sub","games","staff"): await pg.evaluate("go('%s')"%t); await pg.wait_for_timeout(500); await aud(t,t=="staff")
            for fn in ("stGroups()","stBcast()","stOrders()","stAssist()","stBlack()","stFeed()","stUser()","stHealth()"):
                try: await pg.evaluate(fn)
                except Exception as e: print("NOFN",fn,str(e)[:80]); continue
                await pg.wait_for_timeout(400); await aud(fn[:-2])
            await pg.evaluate("openHelp('m')"); await pg.wait_for_timeout(600); await aud("help")
            left=await pg.evaluate("go('home'),[...document.querySelectorAll('#s-home *,.tab *')].filter(e=>!e.children.length&&/[\u0600-\u06ff]/.test(e.textContent)).map(e=>e.textContent.trim())")
            if lang=="en": print("DARI left on the English home:",left[:12])
            print("OK  " if not errs else "FAIL","lang",lang,errs[:3]); await cx.close()
        print("AUDIT screens=%d bad=%d"%(n,tot))
        # behaviour
        async with aiohttp.ClientSession() as s:
            hd={"X-Init-Data":signed(OWN)}; U="http://127.0.0.1:8798"
            async def J_(p,body=None):
                async with s.request("POST" if body else "GET",U+p,headers=hd,json=body) as r: return await r.json()
            me=await J_("/wk/api/s/me"); t={g["id"]:g for g in me["groups"]}
            def ck(ok,*n): print("OK  " if ok else "FAIL",*n)
            ck(IDS[5] not in t and IDS[4] in t and len(t)==5+1,"home: left group hidden, group with a timeout stays",len(t))
            sg=await J_("/wk/api/s/staff/groups"); ck(IDS[5] not in [g["id"] for g in sg["groups"]] and len(sg["groups"])==6,"staff list",len(sg["groups"])); ov=await J_("/wk/api/s/staff/overview"); ck(ov["groups"]["total"]==6,"staff counts",ov["groups"])
            bc=await J_("/wk/api/s/staff/bcast",{"action":"count","seg":"all"}); ck(bc["n"]==6,"broadcast count",bc["n"])
            with B.db() as c:
                for x in IDS[:6]: c.execute("insert or ignore into admins values(?,?)",(x,OWN))
            ck(IDS[5] not in [r["chat_id"] for r in B.my_groups_rows(OWN)] and len(B.my_groups_rows(OWN))>=5,"bot menu «my groups»",len(B.my_groups_rows(OWN)))
            import wowner
            with B.db() as c: ck(c.execute("select count(*) from groups where chat_id=?",(IDS[5],)).fetchone()[0]==1,"nothing deleted from the database")
            import wmanaged as WG
            WG.APP=WG.APP or vars(B); WG.CACHE[IDS[5]]=(True,time.monotonic(),"administrator"); me2=await J_("/wk/api/s/me"); ck(IDS[5] in [g["id"] for g in me2["groups"]],"bot added again: the group is back"); WG.CACHE[IDS[5]]=(False,time.monotonic(),"kicked"); me2=await J_("/wk/api/s/me"); ck(IDS[5] not in [g["id"] for g in me2["groups"]],"removed again: gone at once")
            # CREDIT ENDED: the bot leaves by itself (exactly what wexpiry does: note 'left', record the departure, forget the cached state)
            import wexpiry as WX, wmini as WMN
            async def ids_(): 
                WMN._LEFT["t"]=0; a=[g["id"] for g in (await J_("/wk/api/s/me"))["groups"]]; b_=[g["id"] for g in (await J_("/wk/api/s/staff/groups"))["groups"]]; return a,b_,[r["chat_id"] for r in B.my_groups_rows(OWN)]
            X=IDS[3]; past=int(time.time())-90000
            with B.db() as c: c.execute("update groups set paid_until=? where chat_id=?",(past,X))
            WG.CACHE[X]=(True,time.monotonic(),"administrator"); r=await ids_(); ck(all(X in z for z in r),"credit ended, bot still inside: shown")
            WMN._COV[X]=("in",int(time.time())-30); WX.initialize(vars(B)); WX.record(X,past,"departure","left",5); WG.CACHE.pop(X,None); FLAKY.add(X)
            r=await ids_(); ck(not any(X in z for z in r),"bot left at the end of the credit: gone from app, staff and bot menu at once (even while Telegram does not answer)",[X in z for z in r])
            FLAKY.discard(X); new_=int(time.time())+86400*30
            with B.db() as c: c.execute("update groups set paid_until=? where chat_id=?",(new_,X))
            await WMN._cover_one(X); r=await ids_(); ck(all(X in z for z in r),"renewed and added again: back")
            Y=IDS[2]
            with B.db() as c: c.execute("update groups set paid_until=? where chat_id=?",(past,Y))
            WG.CACHE.pop(Y,None); WMN._COV[Y]=("in",int(time.time())-60); GONE.add(Y); r=await ids_(); ck(not any(Y in z for z in r[:2]),"credit ended and removed without any notice: found out on opening",[Y in z for z in r])
            GONE.discard(Y); WMN._COV.pop(Y,None)
            with B.db() as c: c.execute("update groups set paid_until=? where chat_id=?",(new_,Y))
            ph=t[CID]["photo"]; 
            async with s.get(U+ph) as r: b1=await r.read(); ck(r.status==200 and b1[:2]==b"\xff\xd8","picture without a login header",r.status,len(b1))
            async with s.get(U+ph[:-3]+"abc") as r: ck(r.status==404,"forged picture address",r.status)
            ck(t[IDS[2]]["photo"]=="","group without a picture",repr(t[IDS[2]]["photo"]))
        async with b_ctx(b) as pg:
            await pg.goto(H+frag()); await pg.wait_for_timeout(1500)
            lg=await pg.evaluate("[LANG,document.getElementById('lgt').textContent]"); print("remembered language:",lg)
            await pg.evaluate("setLang('fa')"); await pg.wait_for_timeout(400)
            q=await pg.evaluate("[...document.querySelectorAll('.gp .av img')].filter(i=>i.naturalWidth>50).length"); print("OK  " if q==3 else "FAIL","pictures drawn on the home page",q); await pg.screenshot(path="/tmp/hvdbg/f1.png"); await pg.click("#lg"); await pg.wait_for_timeout(300); await pg.screenshot(path="/tmp/hvdbg/f2.png"); await pg.evaluate("document.body.click()"); await pg.evaluate("openGroup(%d)"%CID); await pg.wait_for_timeout(500); await pg.evaluate("document.querySelectorAll('.sec').forEach(e=>e.classList.toggle('open',e.id==='sec-lang'));scrollTo(0,1e6)"); await pg.wait_for_timeout(200); await pg.screenshot(path="/tmp/hvdbg/f3.png"); await pg.evaluate("document.querySelectorAll('.sec').forEach(e=>e.classList.toggle('open',e.id==='sec-join'));$('sc-h').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(200); await pg.screenshot(path="/tmp/hvdbg/f4.png")
            await pg.evaluate("openGroup(%d)"%CID); await pg.wait_for_timeout(600)
            HIT["n"]=0; SLOW["s"]=1.0; v0=B.group(CID)["s"].get("raid"); 
            r=await pg.evaluate("(()=>{const e=$('k-raid'),a=e.classList.contains('on');e.click();return [a,e.classList.contains('on')]})()"); print("OK  " if r[0]!=r[1] else "FAIL","switch answers at once (server 1 s slow)",r)
            await pg.wait_for_timeout(1500); print("OK  " if bool(B.group(CID)["s"].get("raid"))==r[1] else "FAIL","and is saved")
            await pg.evaluate("for(let i=0;i<5;i++)$('k-raid').click()"); await pg.wait_for_timeout(6500); e=await pg.evaluate("$('k-raid').classList.contains('on')"); print("OK  " if e==bool(B.group(CID)["s"].get("raid")) and e!=r[1] else "FAIL","5 quick taps: page = server",e)
            SLOW["s"]=0; SLOW["fail"]=1; await pg.evaluate("$('k-raid').click();$('k-raid').click();$('k-raid').click()"); await pg.wait_for_timeout(900); f=await pg.evaluate("[$('k-raid').classList.contains('on'),modelOf('raid').v]"); print("OK  " if f[0]==e and bool(f[1])==e else "FAIL","server refuses: switch goes back",f); SLOW["fail"]=0; print("     requests that met the slow/failing server:",HIT["n"])
            w0=B.group(CID)["s"].get("warn_max"); st=await pg.evaluate("[...document.querySelectorAll('.stepper')].map(e=>e.id+'='+e.querySelector('b').textContent)"); k=st[0].split("=")[0][2:]; v=int(st[0].split("=")[1])
            await pg.evaluate('step("%s",-1);step("%s",-1)'%(k,k)); await pg.wait_for_timeout(900); print("OK  " if B.group(CID)["s"].get(k)==v-2 else "FAIL","stepper",k,v,"->",B.group(CID)["s"].get(k))
            await pg.evaluate("go('home');go('group')"); await pg.wait_for_timeout(500); x=await pg.evaluate("$('k-%s').querySelector('b').textContent"%k); print("OK  " if int(x)==v-2 else "FAIL","value stays after leaving and coming back",x)
            await pg.evaluate("$('sc-text').value='سلام';$('sc-h').value='21';$('sc-m').value='35';document.querySelector('#sec-join .form .btn2').click()"); await pg.wait_for_timeout(900); sc=B.group(CID)["s"].get("sched"); print("OK  " if sc and sc[-1]["h"]==21 and sc[-1]["m"]==35 else "FAIL","scheduled message",sc and (sc[-1]["h"],sc[-1]["m"]), await pg.evaluate("document.querySelector('#sec-join').innerText.includes('21:35')"))
            # second visit: home drawn before the server answers
            await pg.goto("about:blank"); await pg.route("**/wk/api/s/me",lambda ro: asyncio.create_task(late(ro))); await pg.goto(H+frag(),wait_until="domcontentloaded"); await pg.wait_for_timeout(250); q=await pg.evaluate("document.querySelectorAll('.gp').length"); print("OK  " if q>=5 else "FAIL","second opening: groups on screen before the answer",q); await pg.wait_for_timeout(2600); await pg.unroute("**/wk/api/s/me")
            # a login older than a day
            await pg.goto("about:blank"); await pg.goto(H+frag(200000)); await pg.wait_for_timeout(1200); q=await pg.evaluate("[document.querySelectorAll('.gp').length,!!TOK,document.body.innerText.includes('نشستِ تلگرامش')]"); print("OK  " if q[0]>=5 and q[1] and not q[2] else "FAIL","old login works through the saved session",q)
            await pg.evaluate("localStorage.removeItem('wk_tok_'+UID0)"); await pg.goto("about:blank"); await pg.goto(H+frag(200000)); await pg.wait_for_timeout(1200); q=await pg.evaluate("[document.querySelectorAll('.gp').length,document.body.innerText.includes('نشستِ تلگرامش')]"); print("OK  " if q==[0,True] else "FAIL","old login without a session is refused",q)
import contextlib
@contextlib.asynccontextmanager
async def b_ctx(b):
    cx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2); pg=await cx.new_page(); pg.on("pageerror",lambda e:print("FAIL pageerror",e)); yield pg; await cx.close()
async def late(ro):
    await asyncio.sleep(2)
    try: await ro.continue_()
    except Exception: pass
async def both(): await main(); await br()
asyncio.run(both())
