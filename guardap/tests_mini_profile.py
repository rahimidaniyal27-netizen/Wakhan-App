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
ROLE={}; UPH=set(); SLOWU=5151; NPH=[]; INV=[]; SENT=[]; GONE=set(); FLAKY=set(); PHOTO={}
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
            if n=="get_user_profile_photos" and a[0]==SLOWU: await asyncio.sleep(60)
            if n=="get_user_profile_photos": NPH.append(a[0]); return types.SimpleNamespace(photos=[[types.SimpleNamespace(file_id="f9",width=160)]] if a[0] in UPH else [])
            if n=="get_chat_member" and a[0] in GONE: raise TelegramForbiddenError("Forbidden: bot was kicked from the supergroup chat")
            if n=="get_chat_member" and a[0] in FLAKY: raise asyncio.TimeoutError()
            if n=="get_chat" and a[0] in PHOTO: return types.SimpleNamespace(id=a[0],title="x",type="supergroup",permissions=None,photo=types.SimpleNamespace(small_file_id="f%d"%a[0],small_file_unique_id="AQ%d"%abs(a[0]),big_file_id="b",big_file_unique_id="B"))
            if n=="create_invoice_link": INV.append(k); return "https://t.me/$TESTINVOICE"
            if n in ("send_photo","send_message"): SENT.append((n,a,k)); return types.SimpleNamespace(message_id=1)
            if n=="download": k["destination"].write(_jpg(PHOTO[int(a[0][1:])])); return
            if n=="get_chat_member": return types.SimpleNamespace(status="administrator" if a[1]==123456 else "creator",user=types.SimpleNamespace(id=a[1],is_bot=False,first_name="X",username=None))
            if n=="get_chat_administrators" and a[0] in ROLE: return [types.SimpleNamespace(status=ROLE[a[0]],user=types.SimpleNamespace(id=OWN,is_bot=False,first_name="A",last_name=None,username=None),can_be_edited=False,custom_title=None,can_delete_messages=True,can_restrict_members=True)]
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
    ROLE.update({CID:'creator',ids[0]:'administrator',ids[1]:'creator',ids[2]:'administrator'})
    with B.db() as c:
        for x in (CID,ids[0],ids[1],ids[2]): c.execute('insert or ignore into admins values(?,?)',(x,OWN))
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

INVV=lambda t:int(''.join(c for c in t if c.isdigit()))
async def br():
    sys.path.append("/usr/local/lib/python3.13/site-packages"); from playwright.async_api import async_playwright
    bad=[0]
    def ck(ok,*n):
        print("OK  " if ok else "FAIL",*n); bad[0]+=0 if ok else 1
    import datetime, wtag, wstats, wmini as WM
    for M_ in (wtag,wstats): M_.APP.update(vars(B))
    for f in (getattr(wtag,"tables",None),getattr(wtag,"_tables",None),wstats.tables):
        try: f and f()
        except Exception as e: print("tab",e)
    now=int(time.time()); day=lambda k:(wstats.now_local(CID).date()-datetime.timedelta(days=k)).strftime("%Y-%m-%d")
    A,BB,CC=CID,IDS[0],IDS[1]; STR,OTHER,MEM=4242,5151,6161
    with B.db() as c:
        for t in ("wk_stat_user","xp","orders","pchats","pcmem","pcmsg"): c.execute("delete from "+t)
        c.execute("delete from wk_seen"); c.execute("delete from wk_applang"); WM._PREF.clear(); c.execute("insert or ignore into admins values(?,?)",(IDS[3],OWN))
        for k,n in enumerate((46,64,118,71,55,92,40,900)): c.execute("insert into wk_stat_user values(?,?,?,?,?)",(A,OWN,day(k),n,"me"))
        for w,n in ((901,700),(902,500),(903,10)): c.execute("insert into wk_stat_user values(?,?,?,?,?)",(A,w,day(1),n,"x"))
        c.execute("insert into wk_stat_user values(?,?,?,?,?)",(BB,OWN,day(0),5,"me")); c.execute("insert into wk_stat_user values(?,?,?,?,?)",(IDS[2],MEM,day(2),7,"m"))
        c.execute("insert into xp(chat_id,user_id,xp,msgs,name) values(?,?,?,?,?)",(A,OWN,1120,12840,"me")); c.execute("insert into xp(chat_id,user_id,xp,msgs,name) values(?,?,?,?,?)",(BB,OWN,9999,30,"me"))
        cols=[r[1] for r in c.execute("pragma table_info(wk_seen)")]; print("wk_seen",cols)
        def seen(cid,uid,ts,j,nm,un): c.execute("insert or replace into wk_seen(chat_id,user_id,ts,joined,name,username) values(?,?,?,?,?,?)",(cid,uid,ts,j,nm,un))
        seen(A,OWN,now-50,1762190000,"Ershad","ershad_t"); seen(IDS[2],MEM,now-86400,0,"Mem",""); seen(IDS[5],MEM,now-86400,0,"Mem",""); seen(IDS[1],MEM,now-200*86400,0,"Mem","")
        O=lambda oid,uid,cid,m,cur,am,me,st,ts,po=0: c.execute("insert into orders(oid,uid,cid,plan,days,cur,amount,method,status,ts,porn,months,promo) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",(oid,uid,cid,"m%d"%m,m*30,cur,am,me,st,ts,po,m,""))
        O("d1",OWN,A,3,"AFN",102,"afn","done",now-12*86400,1); O("r1",OWN,BB,1,"AFN",17,"afn","review",now-3600); O("n1",OWN,A,1,"IRT",40000,"card","new",now-7200); O("n2",OWN,A,1,"IRT",40000,"card","new",now-5*86400)
        O("s1",OWN,A,1,"XTR",8,"stars","new",now-60); O("s2",OWN,A,2,"XTR",15,"stars:CHARGE123","done",now-86400); O("c1",OWN,A,1,"USD",3,"card","canceled",now-40*86400); O("b1",OWN,A,1,"XTR",8,"stars:C9","refunded",now-50*86400); O("x1",OTHER,A,1,"AFN",17,"afn","review",now-100,1)
        for rid,ow,cl in (("aa11",OWN,0),("bb22",OTHER,0),("cc33",OWN,1),("dd44",OTHER,0)): c.execute("insert into pchats(id,cid,owner,ts,closed) values(?,?,?,?,?)",(rid,A,ow,now,cl))
        for rid,uid,s in (("aa11",OWN,0),("aa11",OTHER,0),("bb22",OWN,0),("bb22",OTHER,0),("cc33",OWN,0),("dd44",OTHER,0),("dd44",MEM,0)): c.execute("insert into pcmem(id,uid,name,ts,seen) values(?,?,?,?,?)",(rid,uid,"n",now,s))
        for rid,uid in (("aa11",0),("aa11",OTHER),("aa11",OTHER),("aa11",OWN),("bb22",OTHER),("cc33",OTHER),("dd44",OTHER)): c.execute("insert into pcmsg(id,uid,name,text,ts) values(?,?,?,?,?)",(rid,uid,"n","t",now))
        last=c.execute("select max(n) from pcmsg where id='bb22'").fetchone()[0]; c.execute("update pcmem set seen=? where id='bb22' and uid=?",(last,OWN))
    WM._COV.clear() if hasattr(WM,"_COV") and 0 else None
    H="http://127.0.0.1:8798/wk/"; frag=lambda age=30,uid=OWN:"#"+urllib.parse.urlencode({"tgWebAppData":signed(uid,age),"tgWebAppVersion":"8.0","tgWebAppPlatform":"ios"})
    async with aiohttp.ClientSession() as s:
        async def J_(p,body=None,uid=OWN,raw=False):
            async with s.request("POST" if body is not None else "GET","http://127.0.0.1:8798"+p,headers={"X-Init-Data":signed(uid)} if uid else {},json=body) as r:
                if raw: return r.status,await r.read(),r.headers
                t=await r.text(); return r.status,(json.loads(t) if t[:1]=="{" else t)
        st,me=await J_("/wk/api/s/me"); ck(st==200 and me["unread"]==2 and me["pic"].startswith("/wk/mp/"),"home knows my picture and 2 unread",me.get("unread"),me.get("pic","")[:20])
        st,d=await J_("/wk/api/s/profile"); ck(st==200,"profile answers",st); print("    ",{k:(v if k!="groups" else [(g["title"][:14],g["role"],g["since"]) for g in v]) for k,v in d.items() if k!="orders"}); print("    ",d["orders"])
        ck(d["username"]=="ershad_t" and d["role"]=="developer" and d["uid"]==OWN,"who I am",d["role"],d["username"])
        ck(d["chats"]=={"n":2,"unread":2},"closed and foreign chats are not counted",d["chats"])
        ck([o["st"] for o in d["orders"]]==["new","unpaid","done","done","no","back"],"purchases: receipt sent / no receipt / done / Stars / declined / refunded; old and unpaid Stars hidden",[o["st"] for o in d["orders"]])
        ck(all("CHARGE" not in json.dumps(o) for o in d["orders"]),"no payment number leaves the server")
        ck(d["groups"][0]["id"]==A and d["groups"][0]["since"]=="2025-11-03" and not {IDS[5],IDS[3]}&{g["id"] for g in d["groups"]},"most active group first, joined date, left groups hidden, groups with an old admin note hidden",[g["id"] for g in d["groups"]])
        st,a=await J_("/wk/api/s/profile/%d"%A); print("    ",a); ck(a["week"]==486 and a["total"]==12840 and a["rank"]==3,"week 486, rank 3, all 12840",a["week"],a["rank"],a["total"])
        wd=(wstats.now_local(CID).weekday()+2)%7; ck([x["n"] for x in a["days"]]==[40,92,55,71,118,64,46] and a["days"][-1]["w"]==wd,"seven days in order, today last",a["days"][-1])
        cur,nx=B.title_of("fa",1120); ck(a["level"]==cur[1] and a["next"]==nx[1] and a["left"]==nx[0]-1120 and a["pct"]==62,"level",a["level"],a["next"],a["left"],a["pct"])
        st,a=await J_("/wk/api/s/profile/%d"%BB); ck(a["next"]=="" and a["pct"]==100 and a["rank"]==1,"highest level",a["level"],a["pct"])
        st,x=await J_("/wk/api/s/profile",uid=None); ck(st==401,"without login",st)
        st,x=await J_("/wk/api/s/profile/%d"%A,uid=STR); ck(st==403,"a stranger asks for a group he is not in",st)
        st,x=await J_("/wk/api/s/profile",uid=STR); ck(st==200 and x["groups"]==[] and x["orders"]==[] and x["role"]=="member" and x["chats"]["n"]==0,"a stranger sees only an empty own page",x.get("role"))
        st,x=await J_("/wk/api/s/profile",uid=MEM); ck([g["id"] for g in x["groups"]]==[IDS[2]] and x["groups"][0]["role"]=="member" and x["chats"]=={"n":1,"unread":1},"a normal member: only his group of the last 90 days",[ (g["title"][:10],g["role"]) for g in x["groups"]],x["chats"])
        st,x=await J_("/wk/api/s/profile/abc"); ck(st==400,"nonsense address",st)
        # picture
        st,b_,h_=await J_(me["pic"],uid=None,raw=True); ck(st==204,"no picture in Telegram: nothing sent, letter stays",st); ck((await J_("/wk/api/s/me"))[1]["pic"]=="" and (await J_("/wk/api/s/profile"))[1]["pic"]=="","and it is not asked for again")
        import io as _i
        PHOTO[9]=2; UPH.add(OWN); WM._UPIC.clear(); NPH.clear(); await J_(me["pic"],uid=None,raw=True); st,b_,h_=await J_(me["pic"],uid=None,raw=True); ck(st==200 and h_["Content-Type"]=="image/jpeg","picture, asked from Telegram once",st,len(NPH)); ck(len(NPH)==1,"one request to Telegram")
        st,b_,h_=await J_("/wk/mp/%d/%s"%(OTHER,me["pic"].split("/")[-1]),uid=None,raw=True); ck(st==404,"the signature does not open another person's picture",st)
        t0=time.time(); st,b_,h_=await J_(WM._user_pic(OTHER),uid=None,raw=True); ck(st==204 and time.time()-t0<10,"Telegram does not answer: the page goes on",st,round(time.time()-t0,1))
        # staff payments
        st,r=await J_("/wk/api/s/staff/orders?f=new"); ids=[o["oid"] for o in r["orders"]]; ck(ids==["x1","r1","n1"],"waiting: receipts first, then transfers without receipt; no Stars, nothing old",ids)
        st,ov=await J_("/wk/api/s/staff/overview"); ck(ov["pending_orders"]==2,"red number = receipts waiting",ov["pending_orders"])
        st,r=await J_("/wk/api/s/staff/orders?f=all"); m={o["oid"]:o["method"] for o in r["orders"]}; ck("CHARGE" not in json.dumps(r) and m["s2"]=="استارز","Stars shown by name",m["s2"])
        p0=B.group(A)["paid_until"]; n0=len(SENT)
        rs=await asyncio.gather(*[J_("/wk/api/s/staff/order",{"oid":"x1","action":"approve"}) for _ in range(4)]); p1=B.group(A)["paid_until"]; await asyncio.sleep(.5)
        ck(sorted(x[0] for x in rs)==[200,400,400,400] and abs(p1-p0-30*86400)<5,"approve tapped 4 times at once: 30 days, once",[x[0] for x in rs],(p1-p0)/86400)
        ck(any(z[1] and z[1][0]==OTHER for z in SENT[n0:]),"the buyer is told",len(SENT)-n0)
        n0=len(SENT); st,x=await J_("/wk/api/s/staff/order",{"oid":"r1","action":"reject"}); ck(st==200 and any(z[1] and z[1][0]==OWN for z in SENT[n0:]),"reject + message",st)
        with B.db() as c: ck(c.execute("select status from orders where oid='r1'").fetchone()[0]=="canceled","state after reject"); 
        ck(B.fulfill("r1") is None,"the old button in the bot's chat cannot approve it any more")
        for oid in ("s1","r1","d1","zz"):
            st,x=await J_("/wk/api/s/staff/order",{"oid":oid,"action":"approve"}); ck(st==400,"cannot approve %s"%oid,st)
        st,x=await J_("/wk/api/s/staff/order",{"oid":"n1","action":"approve"},uid=STR); ck(st==403,"stranger cannot approve",st)
        with B.db() as c: c.execute("update orders set status='review' where oid='r1'")
        PHOTO[OWN]=1
    tot=n=0
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for lang in ("fa","ps","en"):
            cx=await b.new_context(viewport={"width":390,"height":760},device_scale_factor=2,has_touch=True); pg=await cx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.goto(H+frag()); await pg.wait_for_timeout(1500)
            if lang!="fa": await pg.evaluate("setLang('%s')"%lang); await pg.wait_for_timeout(600)
            async def aud(name,shot=True):
                nonlocal tot,n
                for w in (320,360,390,430):
                    await pg.set_viewport_size({"width":w,"height":760}); await pg.wait_for_timeout(90); r=await pg.evaluate(AUD); n+=1; r=r if isinstance(r,list) else r.get("bad",[])
                    for x in r[:4]: print("BAD",lang,w,name,x); tot+=1
                await pg.set_viewport_size({"width":390,"height":760}); await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(90)
                if shot: await pg.screenshot(path="/tmp/hvdbg/pf_%s_%s.png"%(name,lang))
            ck(await pg.evaluate("$('meb').classList.contains('on')&&$('meb').innerText.includes('2')&&!!$('meb').querySelector('img')"),lang,"home: my picture with the red number"); await aud("home")
            await pg.click("#meb"); await pg.wait_for_timeout(1200); ck(await pg.evaluate("curTab()")=="me" and await pg.evaluate("document.querySelectorAll('#pact .wk7 div').length")==7 and not await pg.evaluate("$('meb').classList.contains('on')"),lang,"profile opens with the activity"); await aud("top")
            raw=await pg.evaluate("[...document.querySelectorAll('#s-me *')].filter(e=>!e.children.length&&/^(pf_|sh_|wd_|cu_)|\\{[a-z]\\}/.test(e.textContent)).map(e=>e.textContent)"); ck(not raw,lang,"no raw text keys",raw)
            await pg.evaluate("scrollTo(0,1e6)"); await pg.wait_for_timeout(120); await pg.screenshot(path="/tmp/hvdbg/pf_end_%s.png"%lang)
            await pg.evaluate("document.querySelector('#s-me .more').click()"); await pg.wait_for_timeout(150); ck(await pg.evaluate("document.querySelectorAll('.ord').length")==await pg.evaluate("PF.orders.length"),lang,"all purchases"); await aud("all")
            await pg.click("#s-me .gother"); await pg.wait_for_timeout(450); await aud("sheet"); k=await pg.evaluate("document.querySelectorAll('#sheet .sr[data-t]').length"); ck(k==await pg.evaluate("PF.groups.length"),lang,"group chooser",k)
            await pg.evaluate("[...document.querySelectorAll('#sheet .sr[data-t]')].find(e=>e.innerText.normalize('NFKC').includes('RECOIL')).click()"); await pg.wait_for_timeout(900); ck(await pg.evaluate("PG")==IDS[0] and "RECOIL" in await pg.evaluate("document.querySelector('#s-me .sgrp').innerText.normalize('NFKC')") and await pg.evaluate("document.querySelector('#pact .kv b').innerText")=="5",lang,"other group: its own numbers")
            await pg.evaluate("topBtn()"); await pg.wait_for_timeout(200); ck(await pg.evaluate("curTab()")=="home" and await pg.evaluate("$('ttl').textContent")==await pg.evaluate("T('app_name')"),lang,"back leads home")
            await pg.evaluate("go('me')"); await pg.wait_for_timeout(300); ck(await pg.evaluate("PG")==IDS[0],lang,"remembers the group"); await pg.evaluate("openGuide()"); await pg.wait_for_timeout(900); ck(await pg.evaluate("curTab()==='home'&&$('help-card').getBoundingClientRect().top<innerHeight*.75"),lang,"guide opens")
            for t in ("group","sub","games","staff"):
                await pg.evaluate("go('%s')"%t); await pg.wait_for_timeout(500); ck(not await pg.evaluate("$('meb').classList.contains('on')"),lang,t,"without the picture"); await aud("t_"+t,t=="games")
            await pg.evaluate("stOrders('new')"); await pg.wait_for_timeout(600); await aud("orders"); ck(await pg.evaluate("document.querySelectorAll('#sobox .acts').length")==2,lang,"waiting orders have their buttons")
            await pg.evaluate("stOrders('all')"); await pg.wait_for_timeout(600); await aud("orders_all")
            if lang=="fa":
                await pg.goto("about:blank"); await pg.goto(H+"?p=me"+frag()); await pg.wait_for_timeout(1600); ck(await pg.evaluate("typeof curTab==='function'&&curTab()")=="me","old «profile» buttons open the new page")
                await pg.evaluate("oldApp('pc')"); await pg.wait_for_timeout(2600); ck("old=1" in pg.url and await pg.evaluate("PAGE")=="pc" and await pg.evaluate("PCV")=="list","private chats open directly",pg.url[:60]); await pg.screenshot(path="/tmp/hvdbg/pf_oldpc.png")
                await pg.evaluate("go('me')"); await pg.wait_for_timeout(1800); ck(await pg.evaluate("typeof curTab==='function'&&curTab()")=="me","and back to the red profile")
                await pg.evaluate("oldApp('arena')"); await pg.wait_for_timeout(2500); ck(await pg.evaluate("PAGE")=="arena","games still open")
                await pg.evaluate("VC={cid:'p:aa11',pcs:{}};1"); await pg.evaluate("(()=>{try{go('home')}catch(e){}})()"); await pg.wait_for_timeout(500); ck("old=1" in pg.url,"during a call the page is not left")
            if lang=="fa":
                cx2=await b.new_context(viewport={"width":390,"height":760},device_scale_factor=2); q2=await cx2.new_page(); q2.on("pageerror",lambda e:errs.append("stranger "+str(e))); await q2.goto(H+"?p=me"+frag(uid=STR)); await q2.wait_for_timeout(1600); ck(await q2.evaluate("curTab()")=="me" and not await q2.evaluate("!!document.querySelector('#s-me .gother')"),"person without any group"); await q2.screenshot(path="/tmp/hvdbg/pf_empty.png"); await cx2.close()
            ck(not errs,lang,"no page error",errs[:3]); await cx.close()
    print("AUDIT profile screens=%d bad=%d fails=%d"%(n,tot,bad[0]))
async def both(): await main(); await br()
asyncio.run(both())
