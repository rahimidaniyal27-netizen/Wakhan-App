import asyncio,html,base64
from playwright.async_api import async_playwright
b64=lambda f:base64.b64encode(open(f,"rb").read()).decode()
FT=b64("/home/claude/wakhan-app/public/vazirmatn.woff2")
CSS="""@font-face{font-family:V;src:url(data:font/woff2;base64,%s);font-weight:100 900}*{box-sizing:border-box}body{margin:0;width:430px;height:800px;font-family:V;background:radial-gradient(120%% 60%% at 80%% 15%%,#45344a,#171420 70%%);color:#fff;direction:rtl;overflow:hidden}
.top{height:108px;padding:60px 16px 0;text-align:center}.top b{background:#2b2933cc;border-radius:21px;padding:9px 28px;font-size:15.5px}
.m{margin:12px 44px 0 10px;width:376px;background:#211f28;border-radius:18px;padding:12px 14px;font-size:15.5px;line-height:1.7}.e{width:25px;height:25px;vertical-align:-6px;margin-inline-start:5px}.m h3{margin:0;font-size:18.5px;line-height:1.7}.m p{margin:0;color:#cfccd8;font-size:14.5px}
.g{margin:9px 0 3px;font-weight:700}.q{background:#8d5bd62e;border-left:3px solid #9a63e6;border-radius:7px;padding:5px 11px;line-height:1.86}.q div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e4e1ea;font-size:15px}code{font-family:V;color:#8ec9ff;font-weight:700}
.k{margin:5px 44px 0 10px;width:376px;display:grid;gap:5px;grid-template-columns:1fr 1fr}.k i{font-style:normal;text-align:center;background:#ffffff26;border-radius:12px;height:43px;line-height:43px;font-size:15px;font-weight:600}.k .r{background:#d8323f}.k .n{background:#2f9e5b}.k .w{grid-column:1/3}"""%FT
em=lambda k:'<img class="e" src="data:image/png;base64,%s">'%b64("d/%s.png"%k)
btn=lambda t,c="":'<i class="%s">%s</i>'%(c,t)
def menu(): return '<div class="m"><h3>راهنمای دستورها %s</h3><p>چه کاری می‌خواهی بکنی؟ یک بخش را بزن.</p><div class="g">سه نکته %s</div><div class="q"><div>روی پیام شخص <b>ریپلای</b> کن، بعد دستور را بنویس</div><div>روی نوشتهٔ <code>آبی</code> بزنی، کاپی می‌شود</div><div>زمان هم می‌گیرد: <code>سکوت 2 ساعت</code></div></div></div><div class="k">'%(em("help"),em("bulb"))+"".join(btn(t,"r") for t in ("مدیریت اعضا","پاکسازی","قفل‌ها","محافظت"))+"".join(btn(t) for t in ("ادمین‌ها","خوش‌آمد و متن‌ها","ابزارها","سرگرمی","اعضا","اشتراک"))+btn("باز کردن مینی‌اپ","w n")+'</div>'
def sec(t,ic,who,G):
    o='<div class="m"><h3>%s %s</h3><p>%s</p>'%(t,em(ic),who)
    for n,i,r in G: o+='<div class="g">%s %s</div><div class="q">%s</div>'%(n,em(i),"".join('<div><code>%s</code>: %s</div>'%x for x in r))
    return o+'</div><div class="k">'+btn("بخش قبل")+btn("بخش بعد")+btn("همهٔ بخش‌ها","w r")+'</div>'
S1=sec("مدیریت اعضا","guard","برای ادمین‌ها · با ریپلای روی پیام شخص",[("ساکت کردن","mute",[("سکوت","دیگر نمی‌تواند بنویسد"),("سکوت 2 ساعت","خودش بعد از 2 ساعت باز می‌شود"),("حذف سکوت","دوباره می‌تواند بنویسد"),("لیست سکوت","همهٔ ساکت‌شده‌ها")]),("بیرون کردن","ban",[("بن","بیرون و مسدود"),("بن پاک","بن، با پاک شدن پیام‌هایش"),("اخراج","بیرون، ولی می‌تواند برگردد"),("حذف بن","از مسدودی آزاد می‌شود")]),("هشدار و کمک","warn",[("اخطار","یک اخطار ثبت می‌شود"),("برگشت","آخرین بن یا سکوت را پس می‌گیرد"),("تنظیم ویژه","از قفل‌ها آزاد است، جز پورن")])])
S2=sec("پاکسازی","trash","برای ادمین‌ها",[("پاک کردن پیام","chat",[("پاکسازی","پنل باز می‌شود؛ انتخاب کن"),("حذف","همان پیام، با ریپلای"),("حذف 100","100 پیام آخر"),("حذف 10 دقیقه","پیام‌های 10 دقیقهٔ آخر"),("حذف همه","همهٔ پیام‌های یک نفر")]),("پاک کردن اعضا","group",[("پاکسازی دیلیت اکانت","اکانت‌های حذف‌شده"),("پاکسازی ربات‌ها","ربات‌هایی که ادمین نیستند")]),("خودکار · مالک و ارشد","time",[("پاکسازی خودکار 03:00","هر شب سر ساعت"),("بن پاک روشن","هر بن، پیام‌ها را هم پاک کند")])])
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for n,x in (("a",menu()),("b",S1),("c",S2)):
            pg=await b.new_page(viewport=dict(width=430,height=800),device_scale_factor=2); await pg.set_content("<style>%s</style><div class=top><b>Wakhan Guard</b></div>%s"%(CSS,x)); await pg.wait_for_timeout(500)
            print(n,await pg.evaluate("[document.querySelector('.k').getBoundingClientRect().bottom,[...document.querySelectorAll('.q div')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.textContent)]")); await pg.screenshot(path=n+".png")
        await b.close()
asyncio.run(m())
from PIL import Image
i=[Image.open(x+".png").convert("RGB") for x in "cba"]; w,h=i[0].size; o=Image.new("RGB",(3*w+80,h+40),"#E9DDE0")
for k,x in enumerate(i): o.paste(x,(20+k*(w+20),20))
o.save("help_sample.png")
