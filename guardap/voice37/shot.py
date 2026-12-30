import sys,asyncio; sys.path.insert(0,"/home/claude/new36/repo/guardap")
from tests_mini37 import *
from PIL import Image
D="/home/claude/new36/voice/"
async def m():
    async with async_playwright() as p:
        b=await launch(p)
        for k in (1,2,3,4):
            M=Mock(); ST={"lang":"fa"}; pg=await M.open(b,430,932,plat="ios",lang="fa",extra=lambda a,q,r:answers37(a,q,r,ST)); await pg.wait_for_timeout(500)
            await pg.evaluate("const s=document.documentElement.style;s.setProperty('--tg-safe-area-inset-top','59px');s.setProperty('--tg-content-safe-area-inset-top','41px');s.setProperty('--tg-safe-area-inset-bottom','20px')")
            await pg.evaluate("go('home')" if k==4 else "0"); await pg.wait_for_timeout(300)
            await pg.evaluate("k=>("+open(D+"sample.js").read().strip()+")(k)",k); await pg.wait_for_timeout(400); await pg.screenshot(path=D+"s%d.png"%k); print(k,pg.errs)
        await b.close()
asyncio.run(m())

for name,ks in (("voice_room",(1,2)),("voice_call",(3,4))):
    i=[Image.open(D+"s%d.png"%k).convert("RGB") for k in ks]; w,h=i[0].size; g=w//16; o=Image.new("RGB",(2*w+3*g,h+2*g),"#E9DDE0")
    for k,x in enumerate(reversed(i)): o.paste(x,(g+k*(w+g),g))
    o.save(D+name+".png")
