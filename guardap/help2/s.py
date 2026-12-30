import sys,asyncio,html,re; sys.path.insert(0,"/home/claude/new36/repo/guardap")
src=open("/home/claude/new36/repo/guardap/whelp.py",encoding="utf-8").read(); ns={}; exec(src[src.index("CMDS = ["):src.index("WHO = ")],ns); C={k:(t,r) for k,t,i,r in ns["CMDS"]}
from playwright.async_api import async_playwright
CSS="""@import url();*{box-sizing:border-box}body{margin:0;width:430px;height:730px;font-family:Vazirmatn,'Noto Sans Arabic',sans-serif;background:radial-gradient(120% 60% at 80% 20%,#3b3550,#15131f 70%);color:#fff;direction:rtl;overflow:hidden}
.top{height:112px;padding:62px 16px 0;display:flex;justify-content:center}.top b{background:#2b2933cc;border-radius:22px;padding:6px 30px;height:42px;font-size:16px;text-align:center;line-height:30px}
.m{margin:14px 48px 0 10px;width:372px;background:#201f27;border-radius:18px;padding:13px 16px 12px;font-size:16px;line-height:1.72;text-align:right}.m h3{margin:0 0 3px;font-size:18px;display:flex;gap:8px;align-items:center}.m p{margin:0;color:#d9d7e0}.m .g{margin:13px 0 3px;font-weight:700;color:#fff;font-size:15.5px}.m .l{padding:1.5px 0;color:#d9d7e0;font-size:15px;line-height:1.7}.m code{font-family:inherit;color:#8ec5ff;font-weight:600}.em{width:23px;height:23px;border-radius:50%;background:linear-gradient(145deg,#ff6a5e,#c5203f);display:grid;place-items:center;font-size:14px;font-weight:800}
.k{margin:5px 48px 0 10px;width:372px;display:grid;gap:5px;grid-template-columns:1fr 1fr}.k i{font-style:normal;text-align:center;background:#ffffff24;border-radius:12px;height:43px;line-height:43px;font-size:15px;font-weight:600}.k .r{background:#d8323f}.k .w{grid-column:1/3}"""
btn=lambda t,c="":'<i class="%s">%s</i>'%(c,t)
def menu(): return '<div class="m"><h3>راهنمای دستورها<span class="em">?</span></h3><p>یک بخش را انتخاب کن.<br>روی هر دستور بزنی، کاپی می‌شود.</p></div><div class="k">'+"".join(btn(t) for t in ("مدیریت اعضا","پاکسازی","قفل‌ها","محافظت","ادمین‌ها","خوش‌آمد و متن‌ها","ابزارها","سرگرمی","اعضا","اشتراک"))+btn("صفحهٔ اصلی","w r")+'</div>'
def sec(k,sym):
    t,r=C[k]; o='<div class="m"><h3>%s<span class="em">%s</span></h3>'%(t,sym)
    for w,n in (("a","برای ادمین‌ها"),("o","برای مالک و ارشد"),("m","فقط مالک"),("","برای همه")):
        x=[(c,d) for c,d,q in r if q==w]
        if x: o+='<div class="g">%s</div>'%n+"".join('<div class="l"><code>%s</code> — %s</div>'%(html.escape(c),html.escape(d)) for c,d in x)
    return o+'</div><div class="k">'+btn("بخش قبل")+btn("بخش بعد")+btn("همهٔ بخش‌ها","w r")+'</div>'
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for n,x in (("a",menu()),("b",sec("m","!")),("c",sec("c","×"))):
            pg=await b.new_page(viewport=dict(width=430,height=730),device_scale_factor=2); await pg.set_content("<style>%s</style><div class=top><b>Wakhan Guard</b></div>%s"%(CSS.replace("@import url();",""),x)); await pg.wait_for_timeout(300); print(n,await pg.evaluate("document.body.scrollHeight")); await pg.screenshot(path=n+".png")
        await b.close()
asyncio.run(m())
from PIL import Image
i=[Image.open(x+".png").convert("RGB") for x in "cba"]; w,h=i[0].size; o=Image.new("RGB",(3*w+80,h+40),"#E9DDE0")
for k,x in enumerate(i): o.paste(x,(20+k*(w+20),20))
o.save("help_sample.png")
