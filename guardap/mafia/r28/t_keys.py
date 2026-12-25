"""the keyboard inside the frame of the mafia: four kinds of phones x sizes; the field at the lower end of the page always sits on the keyboard, the page behind never moves"""
import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
SZ = [(390, 745, 336), (320, 568, 253), (360, 740, 300), (430, 860, 346), (768, 960, 398), (844, 320, 190)]
GEO = """(kb)=>{const o=[],B=document.querySelector('.gfr');if(!B)return ['no frame'];const b=B.getBoundingClientRect(),f=B.querySelector('iframe'),d=f.contentDocument,v=visualViewport,top=v.offsetTop,end=Math.min(top+v.height,window.__tgvh||1e9),q=i=>d.getElementById(i).getBoundingClientRect(),l=q('low'),s=q('say'),h=q('top');
if(Math.abs(b.top-top)>1||Math.abs(b.bottom-end)>1||b.left!==0||b.width!==innerWidth)o.push('frame '+[b.left,b.top,b.right,b.bottom]+' visible '+top+'..'+end);
if(Math.abs(b.top+l.bottom-end)>1)o.push('lower end of the page at '+(b.top+l.bottom)+' visible end '+end);const gap=end-(b.top+s.bottom);
if(kb&&(gap<0||gap>12))o.push('field '+gap+' above the keyboard');if(!kb&&Math.abs(gap-42)>1.5)o.push('field '+gap+' above the end, safe edge 34+8');if(Math.abs(b.top+h.top-top)>1)o.push('head at '+(b.top+h.top));
if(scrollX||scrollY)o.push('page behind moved '+scrollY);if(f.contentWindow.scrollY||d.documentElement.scrollTop||d.body.scrollTop)o.push('page inside moved');const e=document.elementFromPoint(innerWidth/2,Math.max(top+2,end-3));if(e!==f)o.push('not on top: '+(e&&e.className));
const sf=mafiaHost.safe.bottom;if(sf!==(kb?0:34))o.push('safe edge '+sf);return o}"""
async def keys(P, w, h, kb, mode):
    pg = await P.open(OWN, w=w, h=h, scale=1, inset=34); pr = []; n = 0
    async def key(on):
        if mode == "resize": await pg.set_viewport_size({"width": w, "height": h - kb if on else h})
        elif mode == "tg": await pg.evaluate("k=>{window.__tgvh=k?innerHeight-k:0;__tg.emit('viewportChanged',{isStateStable:true})}", kb if on else 0)
        else: await pg.evaluate("([k,p])=>__kb(k,p)", [kb if on else 0, (kb // 2 if mode == "pan" else 0) if on else 0])
    async def g(tag, on):
        nonlocal n; n += 1; o = await pg.evaluate(GEO, on)
        if o: pr.append((tag, o))
    await pg.evaluate("go('games')"); await pg.wait_for_timeout(200); await pg.evaluate("$('s-games').style.paddingBottom='700px',scrollTo(0,25)"); y0 = await pg.evaluate("scrollY"); await pg.evaluate("document.querySelector('.gx-t.mafia').click()"); await until(pg, "document.querySelector('.gfr.on.ok')"); await pg.wait_for_timeout(450); await g("open", 0)
    f = fr(pg); await f.focus("#say"); await key(1); await pg.wait_for_timeout(500); await g("keyboard", 1); await f.type("#say", "سلام به همه"); await pg.wait_for_timeout(1500); await g("still typing", 1)
    await f.evaluate("window.__h=[];window.__i=setInterval(()=>__h.push(innerHeight),30)"); await f.evaluate("document.getElementById('send').focus()"); await f.focus("#say"); await pg.wait_for_timeout(500); z = await f.evaluate("clearInterval(__i),[...new Set(__h)]"); await g("focus went and came", 1)
    if len(z) > 1: pr.append(("jumped", z))
    await key(0); await pg.wait_for_timeout(500); await g("hidden by the phone, field still marked", 0); await key(1); await pg.wait_for_timeout(500); await g("again", 1)
    await f.evaluate("document.activeElement.blur()"); await key(0); await pg.wait_for_timeout(1500); await g("closed", 0)
    if mode == "resize":
        await pg.set_viewport_size({"width": h, "height": w}); await pg.wait_for_timeout(1400); await g("turned", 0); await pg.set_viewport_size({"width": w, "height": h}); await pg.wait_for_timeout(1400); await g("turned back", 0)
    await f.focus("#say"); await key(1); await pg.wait_for_timeout(400); await pg.evaluate("__tg.back()"); await pg.wait_for_timeout(60); await key(0); await pg.wait_for_timeout(1200)
    s = await pg.evaluate("[document.querySelectorAll('.gfr').length,scrollY,Math.round(document.querySelector('.dock').getBoundingClientRect().bottom),innerHeight]")
    if s[0] or s[1] != y0 or abs(s[2] - s[3]) > 1: pr.append(("after closing with the keyboard open", s, y0))
    if quiet(pg): pr.append(quiet(pg)[:2])
    ck(not pr, "%dx%d %s (%d looks)" % (w, h, mode, n), pr[:4]); await pg.context.close()
async def both():
    await main()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await chrome(p); P = Phones(b)
        for w, h, kb in SZ[:int(os.environ.get("SIZES") or 99)]:
            for mode in ("resize", "overlay", "pan", "tg"): await keys(P, w, h, kb, mode)
        await b.close()
    print("DONE", "%d FAIL %s" % (len(BAD), BAD) if BAD else "all green", flush=True); os._exit(bool(BAD))
asyncio.run(both())
