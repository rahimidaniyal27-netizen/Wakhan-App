#!/usr/bin/env bash
# WAKHAN — read only (cinema part 11): how many seats a salon may have today, where that number is decided,
# and how many salons use each seat count. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## where the seat count is set (python files of the app):"
grep -n -E "seat_?(count|n|num|max|limit|s_n)|max_?seats|MAX_SEATS|SEATS *=|\[None\] *\* *[0-9a-z_]+|seats *= *\[None\]|'seats' *:|n_?seats|limit *= *(4|6|8|10|12|16)\b" ./*.py 2>/dev/null | grep -v -i "token\|secret\|password" | cut -c1-170 | head -60
"$PY" - "$A" <<'PYX'
import sys, sqlite3, json
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % sys.argv[1], uri=True, timeout=3)
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
for t in tabs:
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
    hit = [x for x in cols if 'seat' in x.lower() or x.lower() in ('lim', 'limit', 'cap', 'capacity', 'size', 'slots')]
    if not hit: continue
    n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
    print('## table %s (%d rows) columns: %s' % (t, n, cols[:25]))
    for x in hit:
        try:
            rows = c.execute('SELECT "%s", COUNT(*) FROM "%s" GROUP BY 1 ORDER BY 2 DESC LIMIT 12' % (x, t)).fetchall()
            out = []
            for v, k in rows:
                if isinstance(v, str) and v[:1] in '[{':
                    try:
                        j = json.loads(v); v = 'list of %d' % len(j) if isinstance(j, list) else 'object'
                    except Exception: v = 'text'
                elif isinstance(v, str): v = v[:20]
                out.append((v, k))
            print('   %s -> %s' % (x, out))
        except Exception as e:
            print('   %s -> (%s)' % (x, e))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
