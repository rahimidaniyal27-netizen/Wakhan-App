#!/usr/bin/env bash
# WAKHAN — read only (cinema part 6, second look): the archive module's routes, the function that builds the home
# answer, and the shape of the titles table (counts and ranges only; no titles). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## wakhan_archive.py sha16: $(sha256sum wakhan_archive.py | cut -c1-16) lines: $(wc -l < wakhan_archive.py)"
echo "## who loads it:"; grep -ln "wakhan_archive" *.py
echo "## routes and functions:"; grep -n "cinema/\|^\s*\(async \)\?def \|^class " wakhan_archive.py | cut -c1-150 | head -70
"$PY" - "$A" <<'PYX'
import sys, re, sqlite3
A = sys.argv[1]
s = open(A + '/wakhan_archive.py', encoding='utf-8', errors='replace').read()
for m in re.finditer(r'\n([ \t]*)(async )?def (\w+)\(.*?(?=\n\1(?:async )?def |\n\S|\Z)', s, re.S):
    b = m.group(0)
    if "'featured'" in b or '"featured"' in b:
        L = b.strip('\n').split('\n'); print('## function', m.group(3), '(%d lines)' % len(L)); print('\n'.join(l[:170] for l in L[:110]))
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % A, uri=True, timeout=3)
for t in ('wks_titles', 'wks_progress'):
    print('##', t, re.sub(r'\s+', ' ', c.execute("SELECT sql FROM sqlite_master WHERE name=?", (t,)).fetchone()[0]))
    for (cid, name, typ, *_ ) in c.execute('PRAGMA table_info("%s")' % t):
        if typ.upper() in ('INTEGER', 'REAL'):
            print('  ', name, c.execute('SELECT MIN("%s"), MAX("%s"), SUM("%s"=0) FROM "%s"' % (name, name, name, t)).fetchone())
for col in ('kind', 'cat'):
    print('## titles by', col, c.execute('SELECT "%s", COUNT(*) FROM wks_titles GROUP BY 1 ORDER BY 2 DESC LIMIT 15' % col).fetchall())
print('## with poster / backdrop:', c.execute("SELECT SUM(poster!=''), SUM(backdrop!='') FROM wks_titles").fetchone())
print('## other tables starting wks_:', [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'wks%'")])
print('## progress: users, titles, newest age (h):', c.execute("SELECT COUNT(DISTINCT uid), COUNT(DISTINCT tid), (strftime('%s','now')-MAX(ts))/3600 FROM wks_progress").fetchone())
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
