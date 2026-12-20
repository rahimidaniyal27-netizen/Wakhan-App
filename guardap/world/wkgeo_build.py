"""Build data/wkgeo.sqlite from GeoNames cities5000.txt (CC BY 4.0, geonames.org).
Usage: wkgeo_build.py cities5000.txt countries.json out.sqlite"""
import json, re, sqlite3, sys, unicodedata

AR = re.compile(r"[\u0600-\u06ff]")
LAT = re.compile(r"^[A-Za-z\u00c0-\u024f0-9 .'\-()]+$")
# common Afghan / Iranian spellings that GeoNames does not have
EXTRA = {"مزارشریف": "Mazar-e Sharif", "مزار": "Mazar-e Sharif", "پلخمری": "Pul-e Khumri", "پل خمری": "Pul-e Khumri",
         "کندز": "Kunduz", "قندوز": "Kunduz", "جلالاباد": "Jalalabad", "ننگرهار": "Jalalabad", "بلخ": "Balkh",
         "میمنه": "Maymana", "شبرغان": "Sheberghan", "تالقان": "Taloqan", "فیض آباد": "Fayzabad", "فیض‌آباد": "Fayzabad",
         "سرپل": "Sar-e Pul", "ایبک": "Aibak", "چاریکار": "Charikar", "میدان شهر": "Maidan Shahr", "پل علم": "Pul-e Alam",
         "گردیز": "Gardez", "خوست": "Khost", "اسدآباد": "Asadabad", "مهترلام": "Mehtar Lam", "شرنه": "Sharan",
         "قلات": "Qalat", "ترینکوت": "Tarinkot", "لشکرگاه": "Lashkar Gah", "زرنج": "Zaranj", "چغچران": "Chaghcharan",
         "قلعه نو": "Qala i Naw", "بازارک": "Bazarak", "نیلی": "Nili", "محمودراقی": "Mahmud-e Raqi",
         "مونشن": "Munich", "مونیخ": "Munich", "اشتوتگارت": "Stuttgart", "فرانکفورت": "Frankfurt am Main",
         "دوسلدورف": "Düsseldorf", "کلن": "Cologne", "کلن آلمان": "Cologne", "اسن": "Essen", "دورتموند": "Dortmund",
         "لایپزیک": "Leipzig", "درسدن": "Dresden", "هانوفر": "Hanover", "برمن": "Bremen", "نورنبرگ": "Nuremberg",
         "استانبول": "Istanbul", "اسلامبول": "Istanbul", "پیشاور": "Peshawar", "کویته": "Quetta", "اسلام آباد": "Islamabad",
         "دوشنبه تاجیکستان": "Dushanbe", "نیویورک": "New York City", "لس آنجلس": "Los Angeles", "ونکوور": "Vancouver",
         "تورنتو": "Toronto", "سیدنی": "Sydney", "ملبورن": "Melbourne", "دبی": "Dubai", "استکهلم": "Stockholm",
         "وین": "Vienna", "لندن": "London", "پاریس": "Paris", "رم": "Rome", "مسکو": "Moscow"}


PURE = re.compile(r"^[\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc\u0622\u200c ]+$")
NOT_FA = set("ټډړږښګڼېۍےٹڈڑںھۀةىك")


def pick_fa(alts):
    """best Dari/Persian spelling among the alternate names (pure Persian letters, no Pashto/Urdu/Arabic-only letters)"""
    good = [a for a in alts if PURE.match(a) and not (set(a) & NOT_FA)]
    if not good:
        return ""
    fa_letters = set("پچژگی")
    good.sort(key=lambda a: (-len(set(a) & fa_letters), len(a)))
    return good[0]


def norm(t):
    t = unicodedata.normalize("NFKC", t or "").casefold()
    t = t.translate(str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
                                   "ؤ": "و", "ئ": "ی", "\u200c": "", "ـ": "", "-": "", "'": "", "’": "", ".": "", "(": "", ")": ""}))
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    return re.sub(r"\s+", "", t)


def main(src, cfile, out):
    countries = json.load(open(cfile, encoding="utf-8"))
    db = sqlite3.connect(out)
    db.executescript("""DROP TABLE IF EXISTS city; DROP TABLE IF EXISTS name; DROP TABLE IF EXISTS country;
        CREATE TABLE city(id INTEGER PRIMARY KEY, name TEXT, fa TEXT, lat REAL, lon REAL, cc TEXT, pop INTEGER, tz TEXT);
        CREATE TABLE name(k TEXT, id INTEGER);
        CREATE TABLE country(k TEXT, cc TEXT);""")
    byname = {}
    n = 0
    for line in open(src, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 18:
            continue
        gid, name, ascii_, alts = int(f[0]), f[1], f[2], f[3].split(",") if f[3] else []
        lat, lon, cc, pop, tz = float(f[4]), float(f[5]), f[8], int(f[14] or 0), f[17]
        if not tz:
            continue
        fa = pick_fa(alts)
        db.execute("insert into city values(?,?,?,?,?,?,?,?)", (gid, name, fa, lat, lon, cc, pop, tz))
        keys = {norm(name), norm(ascii_)}
        for a in alts:
            if AR.search(a) or LAT.match(a):
                keys.add(norm(a))
        for k in keys:
            if k:
                db.execute("insert into name values(?,?)", (k, gid))
        byname.setdefault(name, []).append((pop, gid))
        n += 1
    for k, en in EXTRA.items():
        best = max(byname.get(en, [(0, None)]))[1]
        if best:
            db.execute("insert into name values(?,?)", (norm(k), best))
    for cc, names in countries.items():
        for v in set(names.values()):
            db.execute("insert into country values(?,?)", (norm(v), cc))
    db.execute("insert into country values(?,?)", (norm("امریکا"), "US"))
    db.execute("insert into country values(?,?)", (norm("آمریکا"), "US"))
    db.execute("insert into country values(?,?)", (norm("انگلستان"), "GB"))
    db.execute("insert into country values(?,?)", (norm("انگلیس"), "GB"))
    db.execute("CREATE INDEX name_k ON name(k)")
    db.execute("CREATE INDEX country_k ON country(k)")
    db.commit()
    db.execute("VACUUM")
    db.close()
    print("GEO_BUILT %d cities" % n)


if __name__ == "__main__":
    main(*sys.argv[1:4])
