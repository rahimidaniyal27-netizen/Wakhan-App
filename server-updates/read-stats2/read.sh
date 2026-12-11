#!/usr/bin/env bash
# WAKHAN — read only, for the stats page: table shapes, value kinds and ranges (no messages, names or titles).
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
T = {'wme_days': ['day'], 'wme_xp_log': ['day', 'ts'], 'wks_chatfrom': ['since', 'left_at'], 'plays': ['ts'], 'wm70_room_messages': ['ts'],
     'wm70_cinema_gifts': ['ts'], 'wm70_friends': ['ts'], 'wkc_visits': ['ts'], 'wme_gifts': ['ts'], 'wkc_messages': ['ts']}
G = {'wme_xp_log': ['src'], 'wm70_friends': ['state'], 'wm70_room_messages': ['kind'], 'wkc_messages': ['kind']}
for t, cols in T.items():
    try:
        sql = c.execute("SELECT sql FROM sqlite_master WHERE name=?", (t,)).fetchone()[0]
        print('##', re.sub(r'\s+', ' ', sql)[:260])
        for col in cols:
            r = c.execute('SELECT typeof("%s"), MIN("%s"), MAX("%s"), COUNT(*), SUM("%s" IS NULL OR "%s"=0) FROM "%s" GROUP BY typeof("%s")' % ((col,) * 6 + (t, col))).fetchall()
            print('  ', col, r)
        for col in G.get(t, []):
            print('  ', col, c.execute('SELECT "%s", COUNT(*) FROM "%s" GROUP BY 1 ORDER BY 2 DESC LIMIT 25' % (col, t)).fetchall())
    except Exception as e:
        print('##', t, 'ERR', str(e)[:100])
try:
    print('chatfrom rows per code+uid (max):', c.execute('SELECT MAX(n) FROM (SELECT COUNT(*) n FROM wks_chatfrom GROUP BY code, uid)').fetchone()[0])
    print('chatfrom sessions with left_at>since:', c.execute('SELECT COUNT(*), CAST(AVG(left_at-since) AS INT), MAX(left_at-since) FROM wks_chatfrom WHERE left_at>since').fetchone())
    print('xp_log sample days:', [r[0] for r in c.execute('SELECT DISTINCT day FROM wme_xp_log ORDER BY day DESC LIMIT 3')])
    print('days sample:', [r[0] for r in c.execute('SELECT DISTINCT day FROM wme_days ORDER BY day DESC LIMIT 3')])
    print('room msg senders type:', c.execute('SELECT typeof(sender), COUNT(*) FROM wm70_room_messages GROUP BY 1').fetchall())
except Exception as e:
    print('ERR', str(e)[:120])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
