"""the message field sits on the keyboard: 13 screen sizes x 4 kinds of keyboards; python3 tests_chat_keyboard.py fa 0,1,2,..,12 [fs]
fs = the app is full screen (rev 34): Telegram's own buttons lie over the top of the page, the chat starts below them"""
import sys, asyncio, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tests_mock import *
GEO="""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),v=visualViewport,top=v.offsetTop,bot=Math.min(top+v.height,window.__tgvh||1e9),W=innerWidth,c=q('.cmp'),f=q('.cmp .fld'),s=q('#psd'),t=q('#ptx'),hd=q('.rhd'),pad=parseFloat(getComputedStyle(document.querySelector('#room')).paddingTop)||0,m=q('#msgs'),l=document.querySelector('#mlist').lastElementChild.getBoundingClientRect(),o=[];
const e=document.querySelector('#epan').getBoundingClientRect(),eo=e.height>4;const end=eo?e.bottom:c.bottom;
if(Math.abs(end-bot)>1.2)o.push('composer ends at '+end.toFixed(1)+' visible end '+bot.toFixed(1));if(hd.height&&(hd.top<top+pad-1||hd.top>top+pad+1))o.push('header at '+hd.top+' visible top '+top+' + '+pad);const fs=window.__fs||0,want=document.querySelector('#room').classList.contains('tiny')?(fs>60?54:0):fs;if(pad!==want)o.push('room starts '+pad+' below the top, wanted '+want);
if(s.bottom>bot+.5||t.bottom>bot+.5||f.bottom>bot+.5)o.push('field hidden');if(s.left<0||s.right>W+.5||f.left<0||f.right>W+.5)o.push('field outside');if(t.width<60)o.push('field narrow '+t.width);
if(m.height<(bot-top-(eo?e.height:0)<210?28:60))o.push('messages '+Math.round(m.height)+'px');if(RM.dist===0&&(l.bottom>m.bottom+1||l.bottom<m.bottom-14&&document.querySelector('#msgs').scrollHeight>m.height+2))o.push('last message '+l.bottom.toFixed(0)+' of '+m.bottom.toFixed(0));
if(document.querySelector('#room').classList.contains('kb')&&!eo&&c.bottom-f.bottom>12)o.push('gap under field '+(c.bottom-f.bottom));if(document.documentElement.scrollWidth>W)o.push('page wider');return o}"""
SZ=[(320,480,216),(320,568,253),(360,592,270),(360,740,300),(375,603,260),(390,760,336),(412,820,310),(430,860,346),(480,1000,380),(768,960,398),(844,320,190),(640,300,170),(932,360,205)]
LG=sys.argv[1]; part=[SZ[int(i)] for i in sys.argv[2].split(",")]
long_="این یک پیام دراز است که چند خط می‌گیرد و باید کامل دیده شود "*6
async def main():
    bad=n=0
    async with async_playwright() as p:
        b=await launch(p)
        for (w,hh,kb) in part:
            for mode in ("resize","overlay","pan","tg"):
                M=Mock(); pg=await M.open(b,w,hh,"ios" if mode in("resize","pan") else "android",LG,"p=pc",vv=True,scale=1); pr=[]
                if len(sys.argv)>3: await pg.evaluate("(n)=>{window.__fs=n;Telegram.WebApp.isFullscreen=true;const s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top',(n>60?54:0)+'px');s.setProperty('--tg-content-safe-area-inset-top',(n>60?n-54:n)+'px');roomFit()}",100 if hh>w else 40); await pg.wait_for_timeout(120)
                async def key(on):
                    if mode=="resize": await pg.set_viewport_size({"width":w,"height":hh-kb if on else hh})
                    elif mode=="tg": await pg.evaluate("(k)=>{window.__tgvh=k?innerHeight-k:0;__tg.emit('viewportChanged',{isStateStable:true})}",kb if on else 0)
                    else: await pg.evaluate("([k,p])=>__kb(k,p)",[kb if on else 0,(kb//2 if mode=="pan" else 0) if on else 0])
                async def g(tag):
                    nonlocal n; n+=1; o=await pg.evaluate(GEO)+await pg.evaluate(OUT_JS)
                    if o: pr.append((tag,o))
                await pg.evaluate("openRoom('%s')"%R1); await pg.wait_for_timeout(400); await pg.evaluate("toEnd()"); await pg.wait_for_timeout(80); await g("open")
                await pg.tap("#ptx",timeout=4000); await key(1); await pg.wait_for_timeout(620); await g("keyboard")
                if not await pg.evaluate("$('room').classList.contains('kb')"): pr.append("kb not noticed")
                await pg.evaluate("t=>{$('ptx').value=t;$('ptx').dispatchEvent(new Event('input'))}",long_); await pg.wait_for_timeout(100); await g("long text")
                await pg.evaluate("doReply(RM.msgs.find(m=>m.uid&&m.uid!==RM.me))"); await pg.wait_for_timeout(100); await g("long text + answer")
                await pg.tap("#psd"); await pg.wait_for_timeout(300); await g("sent")
                if not await pg.evaluate("document.activeElement===$('ptx')"): pr.append("keyboard lost after sending")
                Y="Math.round(document.querySelector('.cmp .fld').getBoundingClientRect().bottom-visualViewport.offsetTop)"
                await pg.evaluate("window.__ys=[];window.__t=setInterval(()=>__ys.push(%s),8)"%Y); y0=await pg.evaluate(Y)
                await pg.evaluate("emoTap()"); await pg.wait_for_timeout(60); await key(0); await pg.wait_for_timeout(280); await g("emoji board")
                await pg.evaluate("document.querySelector('#epan .eg span').click()")
                if await pg.evaluate("$('ptx').value")!="😂": pr.append("emoji not written")
                await pg.evaluate("document.querySelector('#epan .bk').click()")
                if await pg.evaluate("$('ptx').value")!="": pr.append("emoji not deleted")
                await pg.evaluate("$('ptx').focus()"); await pg.wait_for_timeout(60); await key(1); await pg.wait_for_timeout(450); await g("back to keyboard"); ys=await pg.evaluate("clearInterval(__t),__ys"); d=max(abs(y-y0) for y in ys) if ys else 0
                if d>2: pr.append("field jumped %d (%s..%s)"%(d,min(ys),max(ys)))
                if await pg.evaluate("RM.eo"): pr.append("board still open")
                await pg.evaluate("$('ptx').blur()"); await key(0); await pg.wait_for_timeout(450); await g("closed")
                await pg.evaluate("$('ptx').focus()"); await key(1); await pg.wait_for_timeout(420); await key(0); await pg.wait_for_timeout(280); await g("hidden by the phone")
                if mode=="resize": await pg.evaluate("$('ptx').blur()"); await pg.set_viewport_size({"width":hh,"height":w}); await pg.wait_for_timeout(1400); await g("turned"); await pg.set_viewport_size({"width":w,"height":hh}); await pg.wait_for_timeout(1400); await g("turned back")
                await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(150)
                if not await pg.evaluate("!RM&&getComputedStyle(document.querySelector('.dock')).display!=='none'"): pr.append("page not back")
                if pg.errs: pr.append(pg.errs[:2])
                bad+=bool(pr); print("FAIL" if pr else "OK  ",LG,w,"x",hh,mode,pr[:4],flush=True); await pg.context.close()
    print("DONE",LG,sys.argv[2],"checks",n,"bad",bad)
asyncio.run(main())
