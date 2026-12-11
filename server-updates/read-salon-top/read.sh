#!/usr/bin/env bash
# WAKHAN — read only: where a salon's present people, gifts, names/photos and running games come from, so the ticket can show
# the top 3 members, «X is here» and the game's own icon. Code lines, table/column names and value shapes only. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
F=wakhan_salon.py
echo "## card builder (lines 220-300)"; sed -n '220,300p' $F | cut -c1-190
echo "## names / photos / friends helpers"; grep -n "def \|photo\|avatar" $F | grep -in "def name\|def photo\|def who\|def card\|def person\|def friend\|avatar\|def people\|def present" | cut -c1-170 | head -20
echo "## games: files and lines that tie a game to a room/code"
for f in native_wakhan2.py app_core.py room_tools.py wakhan_room_tools.py; do [ -f $f ] && grep -n "game" $f | grep -i "room\|code\|hall\|salon\|instance\|context" | cut -c1-170 | head -12 | sed "s|^|$f:|"; done
ls -d games* wakhan_games* 2>/dev/null; grep -ln "fiskot\|ludo" *.py 2>/dev/null | head
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
codes = {r[0] for r in c.execute('SELECT code FROM wkc_rooms')}
rooms = [r[0] for r in c.execute('SELECT DISTINCT room FROM wm70_cinema_gifts LIMIT 50')]
shape = lambda v: ('int' if isinstance(v, int) else 'code' if str(v) in codes else 'str%d' % len(str(v)))
print('## gift room values:', sorted({shape(v) for v in rooms}), '· in wkc_rooms:', sum(1 for v in rooms if str(v) in codes), 'of', len(rooms))
print('## gift ts range days:', c.execute('SELECT (MAX(ts)-MIN(ts))/86400 FROM wm70_cinema_gifts').fetchone()[0])
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    if re.search(r'game|match|lobby|instance|ludo|chess', t):
        cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
        n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
        print('%s[%d](%s)' % (t, n, ','.join(cols)[:170]))
for t in ('users', 'wm70_profiles', 'wka_accounts'):
    try:
        cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
        if cols: print('%s(%s)' % (t, ','.join(cols)[:170]))
    except Exception: pass
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
