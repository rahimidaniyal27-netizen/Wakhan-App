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
ROLE={}; INV=[]; SENT=[]; GONE=set(); FLAKY=set(); PHOTO={}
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
    def ck(ok,*n): print("OK  " if ok else "FAIL",*n)
    H="http://127.0.0.1:8798/wk/"; frag=lambda age=30:"#"+urllib.parse.urlencode({"tgWebAppData":signed(OWN,age),"tgWebAppVersion":"8.0","tgWebAppPlatform":"ios"})
    async with aiohttp.ClientSession() as s:
        async def J_(p,body=None,uid=OWN):
            async with s.request("POST" if body is not None else "GET","http://127.0.0.1:8798"+p,headers={"X-Init-Data":signed(uid)} if uid else {},json=body) as r:
                t=await r.text(); return r.status,(json.loads(t) if t[:1]=="{" else t)
        st,d=await J_("/wk/api/s/shop"); ck(st==200 and {g["id"] for g in d["groups"]}=={CID,IDS[0],IDS[1],IDS[2]} and [g["own"] for g in d["groups"]]==[True,True,False,False],"only my own groups, owner first",[(g["title"][:12],g["own"]) for g in d["groups"]])
        ck(d["table"]["AFN"][0]==[17,34,17,30],"prices",d["table"]["AFN"][0]); ck(d["cur"]==["AFN","XTR","IRT","USDT","TON"],"no dollar, no euro; Stars instead",d["cur"],d["table"]["XTR"][0],d["table"]["XTR"][2])
        for bad in ("USD","EUR"):
            st,x=await J_("/wk/api/s/shop/order",{"cid":CID,"months":1,"cur":bad}); ck(st==400,"order in %s refused"%bad,st)
        import wmenu as WMM
        pr=WMM.prices(); cap=WMM.PLAN_T["fa"]["cap"].format(trial=0,**pr); ck("استارز" in cap and "$" not in cap and "€" not in cap and pr["stars"]==str(d["table"]["XTR"][0][0]),"the bot's price card: Stars, no $ / €",pr["stars"])
        st,x=await J_("/wk/api/s/shop",uid=None); ck(st==401,"without login",st)
        st,x=await J_("/wk/api/s/shop",uid=4242); ck(st==200 and x["groups"]==[],"stranger sees no group",st)
        st,x=await J_("/wk/api/s/shop/order",{"cid":CID,"months":1,"cur":"AFN"},uid=4242); ck(st==403,"stranger cannot order",st)
        st,x=await J_("/wk/api/s/shop/order",{"cid":CID,"months":3,"cur":"AFN","porn":1}); ck(x.get("ok") and x["amount"]==102,"order 3 months + anti-porn = 102 AFN",x.get("amount")); oid=x["oid"]
        st,x=await J_("/wk/api/s/shop/receipt",{"oid":oid,"note":"t1"}); ck(x.get("ok") and SENT and SENT[-1][0]=="send_message","receipt reaches the owner",st)
        st,x=await J_("/wk/api/s/shop/receipt",{"oid":oid,"note":"t1"},uid=4242); ck(st==400,"receipt of another person refused",st)
        with B.db() as c: c.execute("insert or replace into promos values('WAKHAN20',20,5,0,?)",(int(time.time())+9999,))
        st,x=await J_("/wk/api/s/shop/promo",{"code":"wakhan20"}); ck(x.get("ok") and x["pct"]==20,"promo",x)
        me=(await J_("/wk/api/s/me"))[1]; st0=await s.post("http://127.0.0.1:8798/wk/api/s/shop/order",headers={"X-Init-Data":"wks:"+me["tok"]},json={"cid":CID,"months":1,"cur":"AFN"}); ck((await st0.json()).get("ok"),"order through the saved login")
    tot=n=0
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for lang in ("fa","ps","en"):
            cx=await b.new_context(viewport={"width":390,"height":760},device_scale_factor=2,has_touch=True); pg=await cx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.goto(H+"?p=plan"+frag()); await pg.wait_for_timeout(1500)
            if lang=="fa": ck(await pg.evaluate("curTab()")=="sub","old «plan» buttons open the new page")
            if 1: await pg.evaluate("setLang('%s')"%lang); await pg.wait_for_timeout(500); await pg.evaluate("go('sub')"); await pg.wait_for_timeout(500)
            async def aud(name,shot=True):
                nonlocal tot,n
                for w in (320,360,390,430):
                    await pg.set_viewport_size({"width":w,"height":760}); await pg.wait_for_timeout(80); r=await pg.evaluate(AUD.replace(".scr.on *, ",".scr.on *, .pbar *, .sheet.on *, ").replace("const tab=document.querySelector('.tab')","const tab=document.querySelector('.pbar.on')||document.querySelector('.tab')") if "sheet" not in name else AUD.replace(".scr.on *, ",".sheet.on *, ").split("scrollTo(0,1e6)")[0]+"return [...new Set(bad)]}"); n+=1
                    for x in r[:4]: print("BAD",lang,w,name,x); tot+=1
                await pg.set_viewport_size({"width":390,"height":760}); await pg.wait_for_timeout(80)
                if shot: await pg.screenshot(path="/tmp/hvdbg/w_%s_%s.png"%(name,lang))
            ck(await pg.evaluate("shopGroup().title")==("Test" if lang=="fa" else await pg.evaluate("shopGroup().title")) and await pg.evaluate("document.querySelectorAll('.pl').length")==6 and await pg.evaluate("$('pbar').classList.contains('on')"),"a group is there from the start and the prices with it",await pg.evaluate("shopGroup().title"),await pg.evaluate("shopGroup().sub.days"))
            await aud("folder"); await pg.click("#s-sub .gother"); await pg.wait_for_timeout(450); await aud("sheet")
            box=await pg.evaluate("(()=>{const r=$('sheet').getBoundingClientRect();return [r.top/innerHeight,r.bottom/innerHeight]})()")
            if lang=="fa": ck(.38<box[0]<.46 and abs(box[1]-1)<.01,"sheet is about half the page",[round(z,2) for z in box])
            await pg.click("#sheet .sr >> nth=1"); await pg.wait_for_timeout(500); await aud("prices"); await pg.evaluate("shopSet({m:3,other:0});shopSet({porn:1})"); await pg.wait_for_timeout(100)
            if lang=="fa":
                ck("102" in await pg.evaluate("$('pbar').innerText"),"bar shows the sum",(await pg.evaluate("$('pbar').innerText")).replace("\n"," | "))
                await pg.evaluate("shopSet({cur:'XTR'})"); await aud("usd"); inv0=len(INV); await pg.evaluate("void (TG.openInvoice=(u,cb)=>{window._inv=u;cb('paid')})"); await pg.click("#shpay"); await pg.wait_for_timeout(700); ck(await pg.evaluate("window._inv")=="https://t.me/$TESTINVOICE" and len(INV)==inv0+1 and INV[-1]["prices"][0].amount==await pg.evaluate("total().v"),"Stars invoice equals the shown Stars",INV[-1]["prices"][0].amount); await pg.wait_for_timeout(2200)
                await pg.evaluate("SH.code=true;drawShop()"); await pg.fill("#shcode","WAKHAN20"); await pg.click(".promo .btn2"); await pg.wait_for_timeout(500); i0=len(INV); shown=await pg.evaluate("document.querySelector('#pbar b').innerText"); await pg.click("#shpay"); await pg.wait_for_timeout(700); ck(len(INV)==i0+1 and INV[-1]["prices"][0].amount==INVV(shown),"with a code: invoice equals the shown Stars",INV[-1]["prices"][0].amount); await pg.wait_for_timeout(2100); await pg.evaluate("SH.promo||(SH.promo={ok:true,code:'WAKHAN20',pct:20})"); await pg.evaluate("shopSet({cur:'AFN'})"); pv=await pg.evaluate("total().v")
            else: await pg.evaluate("shopSet({m:7,other:7})"); await aud("other")
            await pg.click("#shpay"); await pg.wait_for_timeout(700); await aud("pay")
            if lang=="fa":
                ck(await pg.evaluate("SH.ord.amount")==pv==82,"discounted sum equals the server's order",pv)
                await pg.set_input_files("#shlab input","/tmp/hvdbg/x.png"); await pg.wait_for_timeout(400); k=len(SENT); await pg.click("#shsend"); await pg.wait_for_timeout(900); ck(len(SENT)==k+1 and SENT[-1][0]=="send_photo" and await pg.evaluate("!!SH.ord.done"),"receipt photo sent to the owner"); await aud("done")
                await pg.evaluate("topBtn()"); await pg.wait_for_timeout(300); ck(await pg.evaluate("!SH.ord&&!!document.querySelector('.pl')"),"back arrow returns to the prices")
                await pg.evaluate("pickGroup()"); await pg.wait_for_timeout(400); await pg.mouse.move(195,340); await pg.evaluate("1"); bb=await pg.evaluate("(()=>{const r=document.querySelector('#sheet .gb').getBoundingClientRect();return r.top+r.height/2})()"); await pg.mouse.move(195,bb); await pg.mouse.down(); await pg.mouse.move(195,bb+60,steps=4); await pg.mouse.move(195,bb+150,steps=4); await pg.mouse.up(); await pg.wait_for_timeout(400); ck(not await pg.evaluate("$('sheet').classList.contains('on')"),"pull down closes the sheet")
                # PROT: the group card on top of the protection page
                await pg.evaluate("openGroup(%d)"%CID); await pg.wait_for_timeout(700); await pg.evaluate("scrollTo(0,0)"); await aud("prot"); y=await pg.evaluate("[...document.querySelector('#s-group').children].findIndex(e=>e.querySelector('.gother'))"); ck(y==0 and "Test" in await pg.evaluate("document.querySelector('#s-group .sgrp').innerText"),"protection: the group is the first thing on the page",y)
                # KEYB: Telegram shortens the page while the keyboard is open
                await pg.evaluate("go('home')"); await pg.wait_for_timeout(200); Y="document.querySelector('.tab').getBoundingClientRect().top"; y0=await pg.evaluate(Y); await pg.evaluate("$('hq').scrollIntoView({block:'end'})"); await pg.evaluate("$('hq').focus()"); await pg.set_viewport_size({"width":390,"height":430}); await pg.wait_for_timeout(50); y1=await pg.evaluate(Y); await pg.wait_for_timeout(900); y2=await pg.evaluate(Y); r=await pg.evaluate("(()=>{const r=$('hq').getBoundingClientRect();return [r.top,r.bottom,innerHeight]})()"); await pg.screenshot(path="/tmp/hvdbg/w_keyb_fa.png")
                ck(y0==y1==y2 and y0>430,"keyboard open: the bar stays where it was (behind the keyboard)",y0,y1,y2); ck(0<=r[0] and r[1]<=r[2],"and the field being typed in is visible",[round(z) for z in r])
                await pg.evaluate("document.activeElement.blur()"); await pg.set_viewport_size({"width":390,"height":760}); await pg.wait_for_timeout(700); ck(await pg.evaluate(Y)==y0,"keyboard closed: same place")
                await pg.set_viewport_size({"width":390,"height":690}); await pg.wait_for_timeout(700); ck(abs(await pg.evaluate("document.querySelector('.tab').getBoundingClientRect().bottom")-690)<1,"smaller window without keyboard: the bar follows"); await pg.set_viewport_size({"width":390,"height":760}); await pg.wait_for_timeout(200)
                await pg.evaluate("go('group')"); await pg.wait_for_timeout(300)
                await pg.click("#s-group .gother"); await pg.wait_for_timeout(450); await aud("protsheet"); k=await pg.evaluate("document.querySelectorAll('#sheet .sr[data-t]').length"); ck(k==await pg.evaluate("ME.groups.length"),"all groups come up",k)
                await pg.evaluate("[...document.querySelectorAll('#sheet .sr[data-t]')].find(e=>e.innerText.normalize('NFKC').includes('RECOIL')).click()"); await pg.wait_for_timeout(900); o=await pg.evaluate("G.id"); r0={x:B.group(x)["s"].get("raid") for x in [CID]+IDS[:5]}
                ck(o==IDS[0] and "RECOIL" in await pg.evaluate("document.querySelector('#s-group .sgrp').innerText.normalize('NFKC')"),"another group chosen: its settings are open"); await pg.evaluate("$('k-raid').click()"); await pg.wait_for_timeout(700); r1={x:B.group(x)["s"].get("raid") for x in [CID]+IDS[:5]}
                ck([x for x in r0 if r0[x]!=r1[x]]==[o],"a switch changes only this group",len([x for x in r0 if r0[x]!=r1[x]])); await pg.evaluate("go('home')"); await pg.evaluate("go('group')"); await pg.wait_for_timeout(300); ck(await pg.evaluate("CID")==o,"the choice stays"); await pg.evaluate("go('sub')"); await pg.wait_for_timeout(500)
                t0=await pg.evaluate("SH.cid"); await pg.goto("about:blank"); await pg.goto(H+"?p=plan"+frag()); await pg.wait_for_timeout(1500); ck(await pg.evaluate("SH.cid")==t0 and t0!=CID,"next opening remembers the chosen group")
                await pg.evaluate("shopFor(%d)"%CID); await pg.wait_for_timeout(500); ck(await pg.evaluate("SH.cid")==CID,"«renew» on a group opens that group")
                await pg.evaluate("void(SH.keep=SH.d,SH.d=Object.assign({},SH.d,{groups:[]}),drawShop())"); await aud("nogroup"); ck(await pg.evaluate("!!$('shgrp')&&!$('pbar').classList.contains('on')"),"without any group: the option to add one"); await pg.evaluate("void(SH.d=SH.keep,drawShop())")
                await pg.goto("about:blank"); await pg.goto(H+"?old=1"+frag()); await pg.wait_for_timeout(2500); await pg.evaluate("go('plan')"); await pg.wait_for_timeout(2000); ck(await pg.evaluate("typeof curTab==='function'&&curTab()")=="sub","the old page's shop leads to the new one"); await pg.evaluate("go('home')"); await pg.wait_for_timeout(200); ck(not await pg.evaluate("$('pbar').classList.contains('on')"),"pay bar gone on other tabs")
            print("OK  " if not errs else "FAIL","shop",lang,errs[:3]); await cx.close()
    print("AUDIT shop screens=%d bad=%d"%(n,tot))
async def both(): await main(); await br()
asyncio.run(both())
