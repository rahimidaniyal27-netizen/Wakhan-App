#!/usr/bin/env bash
# WAKHAN — read only (2): how linking an e-mail / Google / Apple to an existing account is written, so unlink and
# change-e-mail can be built safely. Code lines and the table shape only (no keys, tokens, e-mails or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "wakhan_app.py sha: $(sha256sum wakhan_app.py | cut -c1-16) · wakhan_signin.py sha: $(sha256sum wakhan_signin.py | cut -c1-16)"
N0=$(grep -n "async def email_verify" wakhan_app.py | cut -d: -f1)
echo "## email_verify"; [ -n "$N0" ] && sed -n "${N0},$((N0+45))p" wakhan_app.py | cut -c1-210
echo "## link writes in wakhan_signin.py"
grep -n "link\|UPDATE wka_accounts\|INSERT INTO wka_accounts" wakhan_signin.py | cut -c1-200 | head -24
echo "## wka_accounts columns"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
print([(r[1], r[2]) for r in c.execute('PRAGMA table_info(wka_accounts)')])
cols = [r[1] for r in c.execute('PRAGMA table_info(wka_accounts)')]
for k in ('email', 'google', 'facebook', 'apple'):
    if k in cols:
        print(k, 'set on', c.execute('SELECT COUNT(*) FROM wka_accounts WHERE %s IS NOT NULL AND %s<>""' % (k, k)).fetchone()[0], 'accounts')
print('index:', [r[1] for r in c.execute("PRAGMA index_list(wka_accounts)")])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
