#!/usr/bin/env bash
# WAKHAN — read only, for WAKHAN CONTROL part 2: where /api/ctl lives, its routes and functions, the tables it uses.
# Changes nothing. Prints no messages, names, tokens, keys or passwords (lines that mention them are dropped).
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import os, re, sys, sqlite3
A = sys.argv[1]
BAD = re.compile(r'token|secret|passw|api_?key|bearer|private|\.env|getenv|environ', re.I)
files = []
for root, dirs, fs in os.walk(A):
    dirs[:] = [d for d in dirs if d not in ('node_modules', '.git', 'venv', '.venv', '__pycache__', 'backups', 'data', 'public')]
    for f in fs:
        if f.endswith('.py'):
            p = os.path.join(root, f)
            try:
                s = open(p, encoding='utf-8', errors='ignore').read()
            except Exception:
                continue
            if '/api/ctl/' in s:
                files.append((p, s))
print('FILES', [(p[len(A):], len(s.splitlines())) for p, s in files])
for p, s in files:
    L = s.splitlines()
    print('##', p[len(A):])
    for i, l in enumerate(L, 1):
        if BAD.search(l):
            continue
        if re.search(r"'/api/ctl/|\"/api/ctl/|add_(get|post|route)|^\s*(async\s+)?def |CREATE TABLE|^import |^from |^[A-Z_]{3,}\s*=", l):
            print('%5d %s' % (i, l.rstrip()[:180]))
    # bodies of the functions part 2 needs (moderation, permission and pin checks, the users list and one user)
    want = re.compile(r'def\s+(\w*(moderat|perm|can_|_can|role|pin|users|user_h|user\b|me_h|ctl_me|counts|block|limit|audit_add|log_act|act_log)\w*)\s*\(', re.I)
    for i, l in enumerate(L):
        m = want.search(l)
        if not m:
            continue
        ind = len(l) - len(l.lstrip())
        print('---- body', m.group(1), 'line', i + 1)
        for j in range(i, min(len(L), i + 70)):
            x = L[j]
            if j > i and x.strip() and (len(x) - len(x.lstrip())) <= ind and not x.lstrip().startswith(('#', ')', ']', '}')):
                break
            if BAD.search(x):
                print('      [line hidden]')
                continue
            print('%5d %s' % (j + 1, x.rstrip()[:180]))
db = os.path.join(A, 'data', 'music.db')
try:
    c = sqlite3.connect('file:%s?mode=ro' % db, uri=True, timeout=3)
    for (n, sql) in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        if re.search(r'ctl|block|ban|limit|mute|strike|note|report|role|perm|staff|audit|user|account|session|gift|online|presence', n, re.I):
            k = c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0]
            print('TABLE', n, k, re.sub(r'\s+', ' ', sql or '')[:300])
except Exception as e:
    print('DB ERR', str(e)[:120])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
