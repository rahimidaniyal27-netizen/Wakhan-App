#!/usr/bin/env bash
# WAKHAN — read only, for cinema part 6: which code answers /api/app/cinema/home and how the archive is stored
# (table shapes and counts only; no titles, names or messages). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## files that mention cinema/home or cinema/progress:"
grep -l "cinema/home\|cinema/progress" *.py 2>/dev/null
"$PY" - "$A" <<'PYX'
import sys, re, os, glob, sqlite3
A = sys.argv[1]
for f in sorted(glob.glob(A + '/*.py')):
    s = open(f, encoding='utf-8', errors='replace').read()
    for route in ('cinema/home', 'cinema/progress'):
        for m in re.finditer(r"add_(?:get|post)\(\s*['\"]([^'\"]*%s[^'\"]*)['\"]\s*,\s*([^)]*)\)" % re.escape(route), s):
            print('## route', m.group(1), '->', os.path.basename(f), m.group(2).strip()[:80])
            name = re.sub(r'.*?\.?(\w+)\)?$', r'\1', m.group(2).strip().split('(')[-1].rstrip(')'))
            d = re.search(r'\n([ \t]*)(?:async )?def %s\(.*?(?=\n\1(?:async )?def |\n\S|\Z)' % re.escape(name), s, re.S)
            if d:
                body = d.group(0).strip('\n').split('\n')
                print('\n'.join(l[:160] for l in body[:90]))
                if len(body) > 90: print('   … (%d more lines)' % (len(body) - 90))
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % A, uri=True, timeout=3)
for (t, sql) in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE '%cin%' OR name LIKE '%arch%' OR name LIKE '%title%' OR name LIKE '%film%' OR name LIKE '%episode%' OR name LIKE '%progress%' OR name LIKE '%watch%')"):
    try: n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
    except Exception as e: n = 'ERR'
    print('## table', t, 'rows:', n); print('  ', re.sub(r'\s+', ' ', sql or '')[:300])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
