#!/usr/bin/env bash
# WAKHAN — read only: how salon chat sending, chat-ban, admin roles and sign-in work, so «نظم سالون» can be added
# as its own module. Prints code lines only (no keys, no .env) and table columns. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import sqlite3, sys, os, glob, re
A = sys.argv[1]
SECRET = re.compile(r'key\s*=|token\s*=|secret|passw|apikey|bearer|environ\[', re.I)
def show(name, pat, ctx=0, limit=60):
    p = os.path.join(A, name)
    if not os.path.exists(p):
        print('FILE', name, 'missing'); return
    L = open(p, encoding='utf-8', errors='ignore').read().split('\n')
    print('FILE', name, len(L))
    keep = set()
    for i, l in enumerate(L):
        if re.search(pat, l):
            for k in range(max(0, i - ctx), min(len(L), i + ctx + 1)):
                keep.add(k)
    n = 0
    for i in sorted(keep):
        s = L[i].rstrip()
        if SECRET.search(s): continue
        print('%5d %s' % (i + 1, s[:180])); n += 1
        if n >= limit: print('  …'); break
# 1 sign-in wrapper used by modules (self.me.handler)
show('wakhan_me.py', r'def handler|def _uid|def uid_of|def auth|async def wrapped|return web\.json_response|req\[|request\[', 3, 40)
# 2 the salon chat send (POST /api/v70/hall with text) and its error codes
for f in ('wakhan_community_v70.py', 'native_chat.py', 'wakhan_salon.py'):
    show(f, r"/api/v70/hall|chat_closed|hall_muted|chatban|chat_ban|'slow'|too_fast|def hall_post|def post_hall|def say\b|def send_text|async def api_hall|add_route|add_post|middlewares", 1, 70)
# 3 admin role storage + x/role + kick/ban
show('wakhan_salon.py', r"x/role|make_admin|unadmin|'admin'|role\s*=|CREATE TABLE|def is_admin|def role|def manage|banned|def kick|def chatban", 0, 70)
# 4 where modules are attached and whether middlewares are used / app frozen
for f in sorted(glob.glob(A + '/*.py')):
    b = os.path.basename(f)
    try:
        for i, l in enumerate(open(f, encoding='utf-8', errors='ignore'), 1):
            if re.search(r'middlewares|web\.middleware|\.freeze\(|run_app\(|AppRunner\(|ShopStore\(|\.routes\(app', l) and not SECRET.search(l):
                print('  %s:%d %s' % (b, i, l.strip()[:150]))
    except Exception:
        pass
dbs = [p for p in glob.glob(A + '/**/*.db', recursive=True) if os.path.getsize(p) > 0 and '/backup' not in p.lower()]
for db in dbs[:6]:
    try:
        c = sqlite3.connect('file:%s?mode=ro' % db, uri=True, timeout=3)
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            if re.search(r'admin|role|ban|mute|hall|salon_x|room_mem|members|chat_rule', t):
                cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
                n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
                print('TABLE', db.replace(A, '.'), t, 'rows=%s' % n, ','.join(cols)[:220])
    except Exception as e:
        print('DB', db.replace(A, '.'), type(e).__name__)
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
