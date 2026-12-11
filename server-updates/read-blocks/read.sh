#!/usr/bin/env bash
# WAKHAN — read only: are the two «blocked» lists (settings and friends page) the same, and what does a block stop?
# Code lines and counts only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
F=$(ls *.py 2>/dev/null)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "## /api/app/me/blocks"; grep -n "me/blocks" $F | cut -c1-180 | head -3
H=$(grep -n "def api_blocks" $F | head -1); echo "$H" | cut -c1-120
HF=$(echo "$H" | cut -d: -f1); HN=$(echo "$H" | cut -d: -f2); [ -n "$HN" ] && sed -n "${HN},$((HN+16))p" "$HF" | cut -c1-200
echo "## social list kind=blocked / options block"
grep -n "'blocked'\|== 'block'\|'unblock'\|'restrict'" wakhan_social.py | cut -c1-200 | head -12
echo "## where a block is checked (file: count)"
for f in $F; do n=$(grep -c "blocked(" "$f"); [ "$n" -gt 0 ] && echo "$f: $n"; done
echo "## tables"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
for n, s in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE '%block%' OR name LIKE '%restrict%' OR name LIKE '%soc_flag%' OR name LIKE '%flags%')"):
    print(n, '|', re.sub(r'\s+', ' ', s or '')[:200], '| rows', c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
