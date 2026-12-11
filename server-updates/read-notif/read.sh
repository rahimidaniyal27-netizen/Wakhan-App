#!/usr/bin/env bash
# WAKHAN — read only, for «ساعت سکوت» and «توقف موقت»: how phone notifications are sent today.
# Prints code locations and kinds only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "shop sha: $(sha256sum wakhan_shop.py | cut -c1-16)"
echo "prefs file: $(ls native_preferences.py 2>/dev/null) $(sha256sum native_preferences.py 2>/dev/null | cut -c1-16)"
echo "## who installs the shop / preferences / namespace"
grep -n "wakhan_namespace\|install_preferences\|Shop(\|\.routes(app" --include=*.py -r . 2>/dev/null | grep -v "/data/\|/cache/\|/web/" | cut -c1-170 | head -20
echo "## push: class, send(), key()"
grep -n "\.push *=\|self\.push=\|class .*Push\|def send(self\|def key(self" --include=*.py -r . 2>/dev/null | grep -v "/data/\|/cache/\|/web/" | cut -c1-170 | head -20
echo "## kinds sent with push.send"
grep -ho "push\.send([^)]\{0,90\}" --include=*.py -r . 2>/dev/null | sed "s/[[:space:]]\+/ /g" | sort | uniq -c | head -25
echo "## me.n (namespace for the shop)"
grep -n "self\.n *=\|self\.n, *self\.db\|self\.me, *self\.n" wakhan_me.py wakhan_shop.py 2>/dev/null | cut -c1-170 | head -6
grep -rn "Me(\|wakhan_me\.install\|import wakhan_me" --include=*.py . 2>/dev/null | grep -v "/data/\|/cache/\|/web/" | cut -c1-170 | head -6
echo "## preferences fields"
grep -n "^FIELDS" native_preferences.py 2>/dev/null
grep -n "async def send" -A4 native_preferences.py 2>/dev/null | cut -c1-200
echo "## tables"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
for n, s in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE '%push%' OR name LIKE '%notif%' OR name LIKE '%device%' OR name LIKE '%quiet%')"):
    print(n, '|', re.sub(r'\s+', ' ', s or '')[:200], '| rows', c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0])
import zoneinfo; print('zoneinfo ok', zoneinfo.ZoneInfo('Europe/Berlin'))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
