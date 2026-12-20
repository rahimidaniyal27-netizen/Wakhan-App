"""WAKHAN world: city search (GeoNames, offline), prayer times (computed here), weather (MET Norway), local time.
Data credits: GeoNames (CC BY 4.0), MET Norway (CC BY 4.0)."""
import asyncio, json, math, os, re, sqlite3, time, unicodedata
from datetime import datetime, timedelta, date as _date
from zoneinfo import ZoneInfo

BASE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(BASE, "data", "wkgeo.sqlite")
COUNTRIES = json.load(open(os.path.join(BASE, "data", "wkcountries.json"), encoding="utf-8"))
UA = "WakhanGuardBot/1.0 (+https://t.me/WakhanGuardBot)"
AR = re.compile(r"[\u0600-\u06ff]")
WEEK = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
AF_M = ["حمل", "ثور", "جوزا", "سرطان", "اسد", "سنبله", "میزان", "عقرب", "قوس", "جدی", "دلو", "حوت"]
IR_M = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
EN_M = ["جنوری", "فبروری", "مارچ", "اپریل", "می", "جون", "جولای", "اگست", "سپتمبر", "اکتوبر", "نومبر", "دسمبر"]


def norm(t):
    t = unicodedata.normalize("NFKC", t or "").casefold()
    t = t.translate(str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
                                   "ؤ": "و", "ئ": "ی", "\u200c": "", "ـ": "", "-": "", "'": "", "’": "", ".": "", "(": "", ")": ""}))
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    return re.sub(r"\s+", "", t)


_DB = None


def _db():
    global _DB
    if _DB is None:
        _DB = sqlite3.connect("file:%s?mode=ro" % GEO, uri=True, check_same_thread=False)
    return _DB


def find(query):
    """'کابل', 'هرات افغانستان', 'London Canada', 'لندن، کانادا' -> city dict or None"""
    q = re.sub(r"[،,]", " ", (query or "")).strip()
    if not q:
        return None
    words = q.split()
    db = _db()
    tries = [(q, None)]
    for cut in (1, 2):                      # last 1-2 words may be the country
        if len(words) > cut:
            cc = db.execute("select cc from country where k=?", (norm(" ".join(words[-cut:])),)).fetchone()
            if cc:
                tries.insert(0, (" ".join(words[:-cut]), cc[0]))
    for name, cc in tries:
        sql = "select c.* from name n join city c on c.id=n.id where n.k=?" + (" and c.cc=?" if cc else "") + " order by c.pop desc limit 1"
        r = db.execute(sql, (norm(name), cc) if cc else (norm(name),)).fetchone()
        if r:
            gid, en, fa, lat, lon, ccode, pop, tz = r
            shown = name.strip() if AR.search(name) else (fa or en)
            return {"id": gid, "name": shown, "en": en, "lat": lat, "lon": lon, "cc": ccode, "pop": pop, "tz": tz,
                    "country": COUNTRIES.get(ccode, {}).get("fa", ccode)}
    return None


# ---------------- calendars ----------------
def g2j(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1]
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def date_line(dt, cc):
    jy, jm, jd = g2j(dt.year, dt.month, dt.day)
    months = IR_M if cc == "IR" else AF_M
    return "%s %d %s %d • %d %s %d" % (WEEK[dt.weekday()], jd, months[jm - 1], jy, dt.day, EN_M[dt.month - 1], dt.year)


# ---------------- prayer times ----------------
METHODS = {  # fajr angle, isha angle or minutes ("90m"), maghrib angle, name
    "karachi": (18, 18, None, "دانشگاه علوم اسلامی کراچی"),
    "tehran": (17.7, 14, 4.5, "مؤسسه ژئوفیزیک تهران"),
    "mwl": (18, 17, None, "رابطه جهان اسلام"),
    "isna": (15, 15, None, "انجمن اسلامی امریکای شمالی"),
    "egypt": (19.5, 17.5, None, "سازمان مساحت مصر"),
    "makkah": (18.5, "90m", None, "ام‌القری مکه"),
    "gulf": (19.5, "90m", None, "منطقه خلیج"),
    "kuwait": (18, 17.5, None, "کویت"),
    "qatar": (18, "90m", None, "قطر"),
    "singapore": (20, 18, None, "سنگاپور و مالیزیا"),
    "turkey": (18, 17, None, "دیانت ترکیه"),
    "russia": (16, 15, None, "مسلمانان روسیه"),
}
BY_COUNTRY = {**{c: "karachi" for c in ("AF", "PK", "IN", "BD", "NP", "LK")}, "IR": "tehran", "TR": "turkey",
              "SA": "makkah", "AE": "gulf", "OM": "gulf", "BH": "gulf", "KW": "kuwait", "QA": "qatar",
              **{c: "egypt" for c in ("EG", "SD", "LY", "SY", "LB", "JO", "PS", "IQ", "DZ", "TN", "MA")},
              **{c: "singapore" for c in ("SG", "MY", "ID", "BN")}, "US": "isna", "CA": "isna", "RU": "russia"}
STANDARD_ASR = {"IR", "SA", "AE", "OM", "BH", "KW", "QA", "EG", "SD", "LY", "SY", "LB", "JO", "PS", "IQ", "DZ", "TN", "MA",
                "SG", "MY", "ID", "BN"}
NAMES = [("fajr", "🌄", "صبح"), ("sunrise", "☀️", "طلوع آفتاب"), ("dhuhr", "🕛", "پیشین"), ("asr", "🌤", "دیگر"),
         ("maghrib", "🌇", "شام"), ("isha", "🌙", "خفتن")]
D2R = math.pi / 180


def _sun(jd):
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360
    q = (280.459 + 0.98564736 * d) % 360
    lam = (q + 1.915 * math.sin(g * D2R) + 0.020 * math.sin(2 * g * D2R)) % 360
    e = 23.439 - 0.00000036 * d
    ra = math.atan2(math.cos(e * D2R) * math.sin(lam * D2R), math.cos(lam * D2R)) / D2R / 15
    decl = math.asin(math.sin(e * D2R) * math.sin(lam * D2R)) / D2R
    eqt = q / 15 - (ra % 24)
    eqt = (eqt + 12) % 24 - 12
    return decl, eqt


def prayer_times(lat, lon, day, tzname, method="karachi", hanafi=True):
    """local datetimes for one day; high latitudes use the angle-based rule"""
    tz = ZoneInfo(tzname)
    noon = datetime(day.year, day.month, day.day, 12, tzinfo=tz)
    off = noon.utcoffset().total_seconds() / 3600
    jd0 = 367 * day.year - (7 * (day.year + (day.month + 9) // 12)) // 4 + (275 * day.month) // 9 + day.day + 1721013.5 - off / 24
    fa, ia, ma, _ = METHODS[method]

    def mid(t):
        _, eqt = _sun(jd0 + t / 24)
        return 12 - eqt - lon / 15 + off

    def angle_time(angle, t, ccw):
        decl, _ = _sun(jd0 + t / 24)
        cosv = (-math.sin(angle * D2R) - math.sin(decl * D2R) * math.sin(lat * D2R)) / (math.cos(decl * D2R) * math.cos(lat * D2R))
        if abs(cosv) > 1:
            return None
        h = math.acos(cosv) / D2R / 15
        return mid(t) + (-h if ccw else h)

    def asr_time(t):
        decl, _ = _sun(jd0 + t / 24)
        f = 2 if hanafi else 1
        a = -math.atan(1 / (f + math.tan(abs(lat - decl) * D2R))) / D2R  # negative angle => above horizon
        return angle_time(a, t, False)

    t = {"fajr": 5, "sunrise": 6, "dhuhr": 12, "asr": 13, "maghrib": 18, "isha": 18}
    for _ in range(2):                                  # refine with the sun at each time
        t = {"fajr": angle_time(fa, t["fajr"] or 5, True), "sunrise": angle_time(0.833, t["sunrise"] or 6, True),
             "dhuhr": mid(t["dhuhr"] or 12), "asr": asr_time(t["asr"] or 13),
             "maghrib": angle_time(ma if ma else 0.833, t["maghrib"] or 18, False),
             "isha": angle_time(ia, t["isha"] or 18, False) if not isinstance(ia, str) else None}
    sunset = angle_time(0.833, 18, False)
    if isinstance(ia, str) and t["maghrib"] is not None:
        t["isha"] = t["maghrib"] + int(ia[:-1]) / 60
    if t["sunrise"] is not None and sunset is not None:     # high latitude adjustment (angle based)
        night = 24 - (sunset - t["sunrise"])
        pf, pi = fa / 60 * night, (ia if not isinstance(ia, str) else 18) / 60 * night
        if t["fajr"] is None or t["sunrise"] - t["fajr"] > pf:
            t["fajr"] = t["sunrise"] - pf
        if not isinstance(ia, str) and (t["isha"] is None or t["isha"] - sunset > pi):
            t["isha"] = sunset + pi
    out = {}
    base = datetime(day.year, day.month, day.day, tzinfo=tz)
    for k, v in t.items():
        if v is not None:
            out[k] = (base + timedelta(minutes=round(v * 60))).replace(tzinfo=tz)
    return out


def pick_method(cc, flag=""):
    f = norm(flag)
    if f in ("جعفری", "شیعه", "jafari"):
        return "tehran", False, "جعفری"
    m = BY_COUNTRY.get(cc, "mwl")
    if f in ("حنفی", "hanafi"):
        return (m if m != "tehran" else "mwl"), True, "حنفی"
    if f in ("شافعی", "مالکی", "حنبلی", "shafi"):
        return (m if m != "tehran" else "mwl"), False, "شافعی"
    if m == "tehran":
        return m, False, "جعفری"
    hanafi = cc not in STANDARD_ASR
    return m, hanafi, "حنفی" if hanafi else "شافعی"


def dur(mins):
    h, m = divmod(int(mins), 60)
    return ("%d ساعت و %d دقیقه" % (h, m)) if h and m else ("%d ساعت" % h) if h else ("%d دقیقه" % max(1, m))


def prayer_text(city, flag=""):
    tz = ZoneInfo(city["tz"])
    now = datetime.now(tz)
    method, hanafi, school = pick_method(city["cc"], flag)
    today = prayer_times(city["lat"], city["lon"], now.date(), city["tz"], method, hanafi)
    nxt = next(((k, v) for k, v in today.items() if k != "sunrise" and v > now), None)
    if not nxt:
        tom = prayer_times(city["lat"], city["lon"], now.date() + timedelta(days=1), city["tz"], method, hanafi)
        nxt = ("fajr", tom["fajr"])
    lines = ["🕌 <b>اوقات نماز %s</b> • %s" % (city["name"], city["country"]), "📅 " + date_line(now, city["cc"]), ""]
    for key, emo, label in NAMES:
        v = today.get(key)
        tm = v.strftime("%H:%M") if v else "--:--"
        if v and v == nxt[1]:
            lines.append("%s <b>%s: %s</b>  ◀ نماز بعدی" % (emo, label, tm))
        else:
            lines.append("%s %s: <b>%s</b>" % (emo, label, tm))
    left = (nxt[1] - now).total_seconds() / 60
    label = dict((k, l) for k, _, l in NAMES)[nxt[0]]
    lines += ["", "⏳ تا نماز «%s»%s: <b>%s</b>" % (label, "" if nxt[1].date() == now.date() else " فردا", dur(left)),
              "⚙️ %s • عصر %s" % (METHODS[method][3], school),
              "🕐 ساعت حالا در %s: %s" % (city["name"], now.strftime("%H:%M"))]
    return "\n".join(lines)


# ---------------- weather (MET Norway) ----------------
_WX = {}
SYMBOLS = [("thunder", "⛈", "رعد و برق"), ("heavysnow", "❄️", "برف شدید"), ("lightsnow", "🌨", "برف سبک"), ("snow", "🌨", "برفی"),
           ("sleet", "🌨", "برف و باران"), ("heavyrain", "🌧", "باران شدید"), ("lightrainshowers", "🌦", "رگبار سبک"),
           ("rainshowers", "🌦", "رگبار"), ("lightrain", "🌦", "باران سبک"), ("rain", "🌧", "بارانی"), ("fog", "🌫", "مه‌آلود"),
           ("cloudy", "☁️", "ابری"), ("partlycloudy", "⛅", "نیمه ابری"), ("fair", "🌤", "کمی ابری"), ("clearsky", "☀️", "صاف")]


def symbol(code):
    code = code or ""
    for k, e, t in SYMBOLS:
        if code.startswith(k):
            if k == "clearsky" and code.endswith("night"):
                return "🌙", "صاف"
            if k == "fair" and code.endswith("night"):
                return "🌙", "کمی ابری"
            return e, t
    return "🌡", "-"


def feels(t, wind_kmh, rh):
    if t <= 10 and wind_kmh > 4.8:
        v = wind_kmh ** 0.16
        return 13.12 + 0.6215 * t - 11.37 * v + 0.3965 * t * v
    if t >= 27 and rh >= 40:
        f = t * 9 / 5 + 32
        hi = (-42.379 + 2.04901523 * f + 10.14333127 * rh - 0.22475541 * f * rh - 0.00683783 * f * f
              - 0.05481717 * rh * rh + 0.00122874 * f * f * rh + 0.00085282 * f * rh * rh - 0.00000199 * f * f * rh * rh)
        return (hi - 32) * 5 / 9
    return t


async def forecast(lat, lon):
    import aiohttp
    key = (round(lat, 2), round(lon, 2))
    hit = _WX.get(key)
    if hit and hit[0] > time.time():
        return hit[1]
    url = "https://api.met.no/weatherapi/locationforecast/2.0/compact?lat=%.4f&lon=%.4f" % key
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12), headers={"User-Agent": UA}, trust_env=True) as s:
        async with s.get(url) as r:
            if r.status != 200:
                raise RuntimeError("weather http %d" % r.status)
            data = await r.json(content_type=None)
    if len(_WX) > 2000:
        _WX.clear()
    _WX[key] = (time.time() + 1800, data)
    return data


def r0(v):
    v = round(v)
    return "0" if v == 0 else "%d" % v


async def weather_text(city):
    data = await forecast(city["lat"], city["lon"])
    tz = ZoneInfo(city["tz"])
    ts = data["properties"]["timeseries"]
    now = datetime.now(tz)
    cur = ts[0]["data"]
    d = cur["instant"]["details"]
    t, rh = d.get("air_temperature", 0), d.get("relative_humidity", 0)
    wind = d.get("wind_speed", 0) * 3.6
    emo, txt = symbol((cur.get("next_1_hours") or cur.get("next_6_hours") or {}).get("summary", {}).get("symbol_code"))
    days = {}
    for p in ts:
        lt = datetime.fromisoformat(p["time"].replace("Z", "+00:00")).astimezone(tz)
        day = days.setdefault(lt.date(), {"t": [], "rain": 0.0, "sym": None, "symh": 99})
        dt = p["data"]
        days[lt.date()]["t"].append(dt["instant"]["details"].get("air_temperature"))
        n1 = dt.get("next_1_hours")
        if n1:
            day["rain"] += n1.get("details", {}).get("precipitation_amount", 0) or 0
        n6 = dt.get("next_6_hours") or n1
        if n6:
            code = n6.get("summary", {}).get("symbol_code")
            if abs(lt.hour - 12) < day["symh"]:
                day["symh"], day["sym"] = abs(lt.hour - 12), code
            day.setdefault("codes", []).append(code)
    lines = ["%s <b>هوای %s</b> • %s" % (emo, city["name"], city["country"]),
             "🕐 %s، ساعت %s به وقت محلی" % (WEEK[now.weekday()], now.strftime("%H:%M")), "",
             "🌡 حالا: <b>%s°</b>  %s %s" % (r0(t), emo, txt),
             "🤗 احساس: %s° • 💧 رطوبت %d٪ • 💨 باد %d km/h" % (r0(feels(t, wind, rh)), round(rh), round(wind)), "",
             "<b>📅 سه روز آینده</b>"]
    for i, dday in enumerate(sorted(days)[:3]):
        v = days[dday]
        temps = [x for x in v["t"] if x is not None]
        if not temps:
            continue
        code = v["sym"]
        if v["rain"] >= 0.5:      # a wet day shows its wettest sky, not the noon sky
            order = [k for k, _, _ in SYMBOLS]
            wet = [c for c in v.get("codes", []) if c and any(c.startswith(k) for k in order[:10])]
            if wet:
                code = min(wet, key=lambda c: next(i for i, k in enumerate(order) if c.startswith(k)))
        e2, t2 = symbol(code)
        name = "امروز" if i == 0 and dday == now.date() else WEEK[dday.weekday()]
        rain = " • 💧 %.1f mm" % v["rain"] if v["rain"] >= 0.2 else ""
        lines.append("%s %s: <b>%s°</b> تا <b>%s°</b> • %s%s" % (e2, name, r0(min(temps)), r0(max(temps)), t2, rain))
    lines += ["", "<i>داده: MET Norway</i>"]
    return "\n".join(lines)


def time_text(city):
    now = datetime.now(ZoneInfo(city["tz"]))
    off = now.utcoffset().total_seconds() / 3600
    return ("🕐 <b>ساعت %s</b> • %s\n\n⏰ <b>%s</b>\n📅 %s\n🌐 UTC%s%s") % (
        city["name"], city["country"], now.strftime("%H:%M"), date_line(now, city["cc"]),
        "+" if off >= 0 else "-", ("%g" % abs(off)).replace(".5", ":30"))


# ---------------- bot commands ----------------
FLAGS = {norm(x) for x in ("جعفری", "شیعه", "jafari", "حنفی", "hanafi", "شافعی", "مالکی", "حنبلی", "shafi")}


def by_id(gid):
    r = _db().execute("select * from city where id=?", (gid,)).fetchone()
    if not r:
        return None
    gid, en, fa, lat, lon, cc, pop, tz = r
    return {"id": gid, "name": fa or en, "en": en, "lat": lat, "lon": lon, "cc": cc, "pop": pop, "tz": tz,
            "country": COUNTRIES.get(cc, {}).get("fa", cc)}


def group_city(g):
    s = g.get("s") or {}
    c = by_id(s["city_id"]) if s.get("city_id") else None
    if c and s.get("city_name"):
        c["name"] = s["city_name"]
    return c or find("کابل")


def utc_offset(tzname):
    try:
        return datetime.now(ZoneInfo(tzname)).utcoffset().total_seconds()
    except Exception:
        return 4.5 * 3600


async def command(m, g, cmd, arg):
    """«اوقات نماز / هوا / ساعت [شهر]»; False = it was ordinary chat"""
    a = re.sub(r"\s+", " ", (arg or "").strip())
    flag = ""
    if cmd == "prayer" and a:
        w = a.split()
        if norm(w[-1]) in FLAGS:
            flag, a = w[-1], " ".join(w[:-1])
        elif norm(w[0]) in FLAGS:
            flag, a = w[0], " ".join(w[1:])
    if a:
        city = await asyncio.to_thread(find, a)
        if not city:
            if cmd == "time" or len(a.split()) > 3:
                return False
            await m.reply("🔎 شهر «%s» پیدا نشد.\nاسم شهر را به دری یا انگلیسی بنویسید، مثلاً «هوا هرات» یا «هوا Hamburg». "
                          "برای شهرهای هم‌نام اسم کشور را هم بنویسید: «هوا لندن کانادا»." % re.sub(r"[<>&]", "", a[:40]))
            return True
    else:
        city = group_city(g)
    if cmd == "prayer":
        text = prayer_text(city, flag)
    elif cmd == "weather":
        try:
            text = await weather_text(city)
        except Exception:
            text = "⏳ هواشناسی حالا جواب نمی‌دهد؛ چند دقیقه بعد دوباره امتحان کنید."
    else:
        text = time_text(city)
    await m.reply(text, disable_web_page_preview=True)
    return True


async def set_city(m, g, arg, save):
    a = re.sub(r"\s+", " ", (arg or "").strip())
    if not a:
        c = group_city(g)
        return await m.reply("📍 شهر این گروپ: <b>%s</b> • %s\nبرای تغییر: «تنظیم شهر گروپ هامبورگ»" % (c["name"], c["country"]))
    city = await asyncio.to_thread(find, a)
    if not city:
        return await m.reply("🔎 شهر «%s» پیدا نشد؛ به دری یا انگلیسی بنویسید." % re.sub(r"[<>&]", "", a[:40]))
    g["s"]["city_id"], g["s"]["city_name"], g["s"]["city_tz"] = city["id"], city["name"], city["tz"]
    save(g)
    now = datetime.now(ZoneInfo(city["tz"]))
    await m.reply(("📍 <b>شهر این گروپ: %s</b> • %s\n🕐 ساعت آنجا حالا: %s\n\n"
                   "از این به بعد با ساعت %s کار می‌کنند:\n• حالت شبانه\n• پیام‌های زمان‌دار\n• آمار روزانه\n"
                   "• «هوا»، «اوقات نماز» و «ساعت» بدون اسم شهر") % (city["name"], city["country"], now.strftime("%H:%M"), city["name"]))
