"""«پینگ» shows the bot's real speed; «ربات» answers with a different line every time (shuffled bag, ~60 lines,
time-of-day and Friday lines). Usage: patch_fun.py APP_DIR -> FUN_OK / FUN_OK already / FUN_FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")

FA_LINES = [
    "🛡 جانم {n}! چشم واخان همیشه بازه 👀", "⚡ اینجام {n} جان، گروپ در امان است", "🛡 بیدارم {n}؛ هیچ چیز از چشمم تیر نمیشه",
    "👀 {n} جان، واخان سر وظیفه است", "🛡 بلی {n}! دیده‌بانی ادامه داره", "⚡ حاضرم {n}، چی خدمت کنم؟",
    "🛡 {n} جان، {g} زیر محافظت کامل است", "👑 واخان در خدمت شماست {n}", "🛡 خواب؟ واخان خواب نداره {n} جان 😎",
    "⚡ یک صدا کافیه {n}، من اینجام", "🛡 {n} جان، امروز {p} پیام بد ره پاک کردم 💪", "👀 همه چیز زیر نظره {n}",
    "🛡 مثل کوه‌های واخان؛ بیدار و استوار", "⚡ جانم! بگو {n} جان", "🛡 {n}، تا من هستم غم نخور",
    "😎 صدایم کدی {n}؟ زود آمدم!", "🫡 بلی قربان! واخان حاضر است", "🦅 مثل عقاب بالای {g} پرواز می‌کنم {n} جان",
    "☕ چای‌مه نیمه ماندم و آمدم {n} جان، بگو", "🛡 {n} جان، اسپمرها از نامم می‌ترسن 😏", "💎 واخان همیشه آماده است، تو چطوری {n}؟",
    "🌙 شب و روز برایم فرق نداره {n}، همیشه بیدارم", "⚡ سریع‌تر از برق آمدم {n} جان!", "🤖 ربات هستم ولی دلم با گروپ است ❤️",
    "🛡 {n} جان، تبچی‌ها ره دم دروازه برمی‌گردانم 🚪", "👀 چشمایم چهار تا است {n}، هیچ چیز پنهان نمی‌مانه",
    "🏔 از بلندی‌های واخان سلام {n} جان!", "😊 جان دلم {n}؟", "🛡 کار و بارم محافظت از {g} است، تو کار داشتی؟",
    "💪 تا واخان هست، {g} آرام است", "🎯 هر چی بگی {n} جان، در خدمتم", "🛡 خبر خوب: امروز همه چیز آرام است {n} 🌿",
    "😄 باز صدایم کدی {n}؟ خوشحال شدم!", "🫶 {n} جان، تو مهمان عزیز {g} هستی", "🛡 نگهبان {g} حاضر است!",
    "⚡ واخان اینجاست، اسپم آنجا نیست 😎", "🛡 {n}، اگر کسی اذیت کرد فقط ریپلای کن «گزارش»", "🌟 بلی {n} جان، گوش به فرمانم",
    "🤝 دوست خوب گروپ‌ها، واخان! چی کمک کنم {n}؟", "🛡 پهره‌دار {g} هستم، با خیال راحت گپ بزن {n}",
    "🔥 انرژی واخان امروز صد در صد است {n}!", "🛡 {n} جان، یک ثانیه هم چشمم ره نمی‌بندم", "😌 آرامش گروپ، کار من است {n}",
    "🦁 شیر {g} بیدار است {n} جان", "🛡 {n} جان، {p} بار امروز از گروپ دفاع کردم 💪", "👋 سلام {n}! واخان همیشه کنارت است",
]
FA_TIMED = '''
    {"morning": ["☀️ صبح بخیر {n} جان! واخان از صبح زود بیدار است", "🌅 صبحت بخیر {n}، روز خوبی داشته باشی", "☕ صبح بخیر! چای صبح ره خوردی {n}؟"],
     "noon": ["🌤 ظهر بخیر {n} جان، واخان سر وظیفه است", "🍽 نوش جان {n}! نان چاشت ره خوردی؟"],
     "evening": ["🌇 عصر بخیر {n} جان", "🌆 شام‌ت بخیر {n}، واخان هنوز بیدار است"],
     "night": ["🌙 این وقت شب هم بیدارم {n} جان 😎", "🌌 شب بخیر {n}! تو بخواب، من پهره می‌دهم", "⭐ نیمه شب است {n}، ولی واخان خواب نداره"],
     "friday": ["🕌 جمعه‌ت مبارک {n} جان", "🌸 جمعه مبارک {n}! روز خوش داشته باشی"]}'''

PING_CODE = '''
WK_BOOT = time.time()  # WK_FUN_V1
PING_BAG = {}
PING_TIMED = {"fa": %s}


def _ping_pool(lg):
    pool = list(PING.get(lg) or PING["fa"])
    tm = time.gmtime(time.time() + KABUL)
    tl = PING_TIMED.get(lg) or {}
    h = tm.tm_hour
    slot = "morning" if 5 <= h < 11 else "noon" if 11 <= h < 15 else "evening" if 15 <= h < 21 else "night"
    pool += tl.get(slot, [])
    if tm.tm_wday == 4:
        pool += tl.get("friday", [])
    return pool


def ping_text(lg, u, g):
    """«ربات»: a different line every time; every line is used once before any repeats"""
    with db() as c:
        p = c.execute("select count(*) from logs where chat_id=? and ts>? and kind not like 'cmd%%' and kind!='pay'",
                      (g["id"], int(time.time()) - 86400)).fetchone()[0]
    pool = [x for x in _ping_pool(lg) if "{p}" not in x or p > 0]
    key = (g["id"], lg)
    bag = [x for x in PING_BAG.get(key, ([], ""))[0] if x in pool]
    last = PING_BAG.get(key, ([], ""))[1]
    if not bag:
        bag = pool[:]
        random.shuffle(bag)
        if len(bag) > 1 and bag[0] == last:
            bag.append(bag.pop(0))
    s = bag.pop(0)
    PING_BAG[key] = (bag, s)
    if len(PING_BAG) > 5000:
        PING_BAG.clear()
    nm = re.sub(r"[<>&]", "", (u.first_name or "").strip())[:20] or "رفیق"
    return s.replace("{n}", "<b>%%s</b>" %% nm).replace("{g}", "<b>%%s</b>" %% re.sub(r"[<>&]", "", g["title"])[:30]).replace("{p}", str(p))


def _dur(secs):
    secs = int(secs)
    d, h, mi = secs // 86400, secs %% 86400 // 3600, secs %% 3600 // 60
    if d:
        return "%%d روز و %%d ساعت" %% (d, h)
    if h:
        return "%%d ساعت و %%d دقیقه" %% (h, mi)
    return "%%d دقیقه" %% max(1, mi)


async def ping_cmd(m, g):
    """«پینگ»: real speed of the bot, measured now"""
    t0 = time.perf_counter()
    msg = await m.reply("🏓 ...")
    api = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    with db() as c:
        c.execute("select count(*) from groups").fetchone()
    dbms = (time.perf_counter() - t1) * 1000
    try:
        load = os.getloadavg()[0] / max(1, os.cpu_count() or 1) * 100
    except Exception:
        load = 0
    try:
        mi = dict(l.split(":", 1) for l in open("/proc/meminfo"))
        tot = int(mi["MemTotal"].split()[0]); av = int(mi["MemAvailable"].split()[0])
        ram = "%%.1f از %%.0f گیگ" %% ((tot - av) / 1048576, tot / 1048576)
    except Exception:
        ram = "-"
    late = max(0.0, time.time() - m.date.timestamp())
    mark = "🟢 عالی" if api < 150 else "🟡 خوب" if api < 400 else "🟠 کمی کند" if api < 1000 else "🔴 کند"
    act = "✅ فعال" if active(g) else "⛔️ غیرفعال"
    txt = ("🏓 <b>پونگ!</b>\\n\\n"
           "⚡ سرعت پاسخ ربات: <b>%%d ms</b>  %%s\\n"
           "📨 رسیدن پیام تو: <b>%%s</b>\\n"
           "🗄 دیتابیس: <b>%%.1f ms</b>\\n"
           "🖥 سرور: پردازنده <b>%%d٪</b> • حافظه <b>%%s</b>\\n"
           "⏱ روشن از: <b>%%s</b>\\n"
           "🛡 محافظت این گروپ: %%s") %% (
        api, mark, "کمتر از 1 ثانیه" if late < 1.5 else "%%.0f ثانیه" %% late, dbms, min(100, load), ram, _dur(time.time() - WK_BOOT), act)
    try:
        await msg.edit_text(txt)
    except Exception:
        await m.reply(txt)
''' % FA_TIMED

E = [
    ('"آنلاینی": "ping", "انلاینی": "ping", "bot": "ping", "ping": "ping",',
     '"آنلاینی": "ping", "انلاینی": "ping", "bot": "ping", "ping": "pingms", "پینگ": "pingms", "پینگ ربات": "pingms",'),
    ('PUBLIC = {"pchat", ', 'PUBLIC = {"pingms", "pchat", '),
    ('    if cmd == "ping":\n        if arg:\n            return await guard(m)\n',
     '    if cmd == "pingms":\n        if arg:\n            return await guard(m)\n        k = (cid, u.id, "pingms")\n'
     '        if time.time() - RATE_P.get(k, 0) < 3:\n            return\n        RATE_P[k] = time.time()\n'
     '        return await ping_cmd(m, g)\n'
     '    if cmd == "ping":\n        if arg:\n            return await guard(m)\n'),
]
s = open(P, encoding="utf-8").read()
if "WK_FUN_V1" in s:
    print("FUN_OK already"); raise SystemExit
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("FUN_FAIL before-text found %d times: %r" % (n, a[:50])); raise SystemExit(1)
    s = s.replace(a, b)
# the Dari list of «ربات» lines
a = s.index('    "fa": ["🛡 جانم {n}! چشم واخان همیشه بازه 👀"')
b = s.index('],\n', a) + 3
s = s[:a] + '    "fa": ' + repr(FA_LINES) + ',\n' + s[b:]
# replace the old ping_text with the new one (+ ping_cmd)
a = s.index("def ping_text(lg, u, g):")
b = s.index("\n\n\ndef gt(lg, k, **kw):", a)
s = s[:a] + PING_CODE.strip() + s[b:]
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("FUN_OK")
