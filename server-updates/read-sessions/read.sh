#!/usr/bin/env bash
# WAKHAN — read only: the active-devices list (why «Invalid Date»), and where a new session is created.
# Code lines and value kinds only (no keys, session ids, agents or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
N0=$(grep -n "async def api_sessions" wakhan_me_more.py | cut -d: -f1); echo "## api_sessions"; [ -n "$N0" ] && sed -n "${N0},$((N0+26))p" wakhan_me_more.py | cut -c1-210
echo "## new_key (where a session row is written)"; N1=$(grep -n "def new_key" wakhan_app.py | head -1 | cut -d: -f1); [ -n "$N1" ] && sed -n "${N1},$((N1+12))p" wakhan_app.py | cut -c1-200
echo "## where seen is updated"; grep -n "update wka_sessions\|UPDATE wka_sessions" *.py | cut -c1-190 | head -6
echo "## value kinds"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
print('ts', c.execute('SELECT typeof(ts), MIN(ts), MAX(ts) FROM wka_sessions').fetchall())
print('seen', c.execute('SELECT typeof(seen), MIN(seen), MAX(seen) FROM wka_sessions').fetchall())
print('agents empty', c.execute("SELECT COUNT(*) FROM wka_sessions WHERE agent=''").fetchone()[0], 'of', c.execute('SELECT COUNT(*) FROM wka_sessions').fetchone()[0])
print('agent kinds', [r[0] for r in c.execute("SELECT DISTINCT CASE WHEN agent LIKE '%iPhone%' THEN 'iPhone' WHEN agent LIKE '%Android%' THEN 'Android' WHEN agent LIKE '%Macintosh%' THEN 'Mac' WHEN agent LIKE '%Windows%' THEN 'Windows' WHEN agent='' THEN 'empty' ELSE 'other' END FROM wka_sessions")])
print('sessions per account (max)', c.execute('SELECT MAX(n) FROM (SELECT COUNT(*) n FROM wka_sessions GROUP BY uid)').fetchone()[0])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
