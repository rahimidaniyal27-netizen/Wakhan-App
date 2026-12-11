#!/usr/bin/env bash
# WAKHAN — read only: what «delete account» removes today, and which tables hold a person's own rows (names only).
# Code lines and table/column names only (no data, keys, tokens, e-mails or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
L=$(grep -n "'/api/app/delete'" *.py | head -1); echo "## route: $L" | cut -c1-200
F=$(echo "$L" | cut -d: -f1); H=$(echo "$L" | grep -o "self\.[a-z_]*)" | tail -1 | tr -d ')' | cut -d. -f2)
N0=$(grep -n "def $H\b" "$F" | head -1 | cut -d: -f1); echo "## $F $H"; [ -n "$N0" ] && sed -n "${N0},$((N0+40))p" "$F" | cut -c1-200
echo "## tables with a person column"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
out = []
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
    who = [x for x in cols if x in ('uid', 'actor', 'owner', 'sender', 'a', 'b', 'user', 'user_id', 'reporter', 'recipient', 'peer', 'target', 'from_uid', 'to_uid')]
    if who:
        out.append('%s(%s)' % (t, ','.join(cols)[:110]))
print(len(out), 'tables'); print('\n'.join(out))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
