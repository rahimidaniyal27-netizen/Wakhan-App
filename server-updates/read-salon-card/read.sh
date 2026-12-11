#!/usr/bin/env bash
# WAKHAN — read only: how a salon card is built today (name, notice, topic, status) and whether a game state exists,
# so the salon «bio» and the «بازی» filter can be planned. Code lines and table/column names only. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
F=wakhan_salon.py; echo "## $F $(wc -l <$F) lines · sha $(sha256sum $F | cut -c1-16)"
echo "## status / filter / notice / topic / game lines"
grep -n "'watching'\|'music'\|'chatting'\|'talking'\|'idle'\|'game\|game_\|\bf ==\|'f'\]\|get('f'\|notice\|topic\|'bio'\|about\|descr" $F | cut -c1-170 | head -60
echo "## routes"; grep -n "add_get\|add_post\|add_route" $F | cut -c1-150 | head -40
echo "## other files mentioning a game state"; grep -ln "game_state\|'game'\|games" *.py | head
echo "## salon tables"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    if any(k in t for k in ('salon','wks','hall','room','game','cinema')):
        cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
        n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
        print('%s[%d](%s)' % (t, n, ','.join(cols)[:160]))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
