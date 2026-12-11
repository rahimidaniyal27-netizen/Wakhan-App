#!/usr/bin/env bash
# WAKHAN — read only: what the server already offers for password and sign-in methods.
# Route lines, function names and table shapes only (no keys, tokens, hashes, e-mails or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
F=$(ls *.py 2>/dev/null)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "## auth / login / password routes"
grep -n "add_route\|add_get\|add_post\|router.add" $F 2>/dev/null | grep -i "auth\|login\|sign\|password\|passwd\|reset\|google\|facebook\|apple\|verify\|email\|session\|logout" | cut -c1-190 | head -30
echo "## password functions"
grep -n "def [a-z_]*pass[a-z_]*\|def [a-z_]*reset[a-z_]*\|def [a-z_]*verify[a-z_]*\|pbkdf2\|scrypt\|bcrypt\|argon2" $F 2>/dev/null | cut -c1-170 | head -16
echo "## api_login (me)"; N0=$(grep -n "async def api_login" wakhan_me_more.py | cut -d: -f1); [ -n "$N0" ] && sed -n "${N0},$((N0+18))p" wakhan_me_more.py | cut -c1-200
echo "## tables"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
for n, s in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE 'wka_acc%' OR name LIKE '%session%' OR name LIKE '%reset%' OR name LIKE '%otp%' OR name LIKE '%login%' OR name LIKE '%signin%' OR name LIKE '%identity%')"):
    print(n, '|', re.sub(r'\s+', ' ', s or '')[:260], '| rows', c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
