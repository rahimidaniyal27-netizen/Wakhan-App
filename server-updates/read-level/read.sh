#!/usr/bin/env bash
# WAKHAN — read only: how the user level works (wakhan_level), the XP table, who the founder is, and the founder's salons.
# Prints code lines about levels only (no keys, no .env), table columns and a few numbers. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import sqlite3, sys, os, glob, re
A = sys.argv[1]
SECRET = re.compile(r'key|token|secret|passw|apikey|bearer', re.I)
for name in ('wakhan_level.py',):
    p = os.path.join(A, name)
    print('FILE', name, os.path.exists(p) and os.path.getsize(p))
    if os.path.exists(p):
        for i, l in enumerate(open(p, encoding='utf-8', errors='ignore'), 1):
            s = l.rstrip()
            if SECRET.search(s):
                continue
            if re.search(r'^\s*(def |class |[A-Z_]{3,}\s*=)|CREATE TABLE|wme_xp|max|cap|curve|level|founder|INSERT|UPDATE', s):
                print('%4d %s' % (i, s[:170]))
print('FOUNDER LINES')
for f in sorted(glob.glob(A + '/*.py')):
    try:
        for i, l in enumerate(open(f, encoding='utf-8', errors='ignore'), 1):
            if 'founder' in l and not SECRET.search(l):
                print('  %s:%d %s' % (os.path.basename(f), i, l.strip()[:150]))
    except Exception:
        pass
dbs = [p for p in glob.glob(A + '/**/*.db', recursive=True) + glob.glob(A + '/**/*.sqlite*', recursive=True) if os.path.getsize(p) > 0 and '/backup' not in p.lower()]
for db in dbs[:6]:
    try:
        c = sqlite3.connect('file:%s?mode=ro' % db, uri=True, timeout=3)
        ts = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for t in ts:
            if re.search(r'^wme_xp$|level|^wm70_rooms$|^rooms$|salon_level|room_xp', t):
                cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
                n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
                print('TABLE', db.replace(A, '.'), t, 'rows=%s' % n, ','.join(cols)[:240])
                if t == 'wme_xp':
                    xc = [x for x in cols if 'xp' in x.lower()] or cols[1:2]
                    print('  top:', c.execute('SELECT uid, "%s" FROM wme_xp ORDER BY "%s" DESC LIMIT 3' % (xc[0], xc[0])).fetchall())
        c.close()
    except Exception as e:
        print('DB', db.replace(A, '.'), 'ERR', str(e)[:90])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
