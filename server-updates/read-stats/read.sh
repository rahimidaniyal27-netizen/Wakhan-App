#!/usr/bin/env bash
# WAKHAN — read only: what activity data the server already keeps (table names, columns, row counts; no content).
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import sqlite3, sys, os, glob, re
A = sys.argv[1]
dbs = [p for p in glob.glob(A + '/**/*.db', recursive=True) + glob.glob(A + '/**/*.sqlite*', recursive=True) if os.path.getsize(p) > 0 and '/backup' not in p.lower()]
KEY = re.compile(r'xp|level|streak|day|act|presence|seen|visit|room|salon|listen|play|msg|message|chat|gift|friend|follow|mission|ach|time|session|login|history|log|stat|watch|song|music|voice|speak|mic', re.I)
for db in dbs[:6]:
    try:
        c = sqlite3.connect('file:%s?mode=ro' % db, uri=True, timeout=3)
        ts = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        print('DB', db.replace(A, '.'), round(os.path.getsize(db) / 1e6, 1), 'MB', len(ts), 'tables')
        for t in ts:
            if not KEY.search(t):
                continue
            cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
            try:
                n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
            except Exception:
                n = '?'
            print('  %s  rows=%s  cols=%s' % (t, n, ','.join(cols)[:220]))
        c.close()
    except Exception as e:
        print('DB', db, 'ERR', str(e)[:80])
routes = set()
for f in glob.glob(A + '/*.py'):
    try:
        s = open(f, encoding='utf-8', errors='ignore').read()
    except Exception:
        continue
    for m in re.finditer(r"""['"](/api/app/[a-z0-9_/{}-]*(?:stat|activ|history|xp|streak|level|mission|achiev|presence|listen)[a-z0-9_/{}-]*)['"]""", s):
        routes.add(os.path.basename(f) + '  ' + m.group(1))
print('ROUTES')
for r in sorted(routes)[:40]:
    print('  ' + r)
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
