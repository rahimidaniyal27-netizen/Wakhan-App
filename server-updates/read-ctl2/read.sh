#!/usr/bin/env bash
# WAKHAN — read only, part 2 of the look at WAKHAN CONTROL: the live wakhan_control.py only (no candidate copies),
# and only the functions the new «اخطار / سکوت / یادداشت» part must work with. Changes nothing; hides any line about secrets.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import os, re, sys
A = sys.argv[1]
BAD = re.compile(r'token|secret|passw|api_?key|bearer|private|\.env|getenv|environ', re.I)
live, users = None, []
for root, dirs, fs in os.walk(A):
    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('node_modules', 'venv', '__pycache__', 'backups', 'data', 'public', 'candidate')]
    for f in fs:
        if not f.endswith('.py'):
            continue
        p = os.path.join(root, f)
        s = open(p, encoding='utf-8', errors='ignore').read()
        if f == 'wakhan_control.py' and live is None:
            live = (p, s)
        elif 'wakhan_control' in s or 'Control(' in s:
            users.append((p, [l.strip()[:160] for l in s.splitlines() if 'wakhan_control' in l or re.search(r'\bControl\(|\.routes\(app|\.hooks\(', l)]))
print('LIVE', live and live[0][len(A):], live and len(live[1].splitlines()))
for p, ls in users:
    print('USED IN', p[len(A):], ls[:8])
if live:
    L = live[1].splitlines()
    want = re.compile(r'^\s*(async\s+)?def\s+(__init__|init|handler|person|state|short|find|target|guard|reason|audit|hooks|granted|limited|me)\s*\(')
    for i, l in enumerate(L):
        if not want.search(l):
            continue
        ind = len(l) - len(l.lstrip())
        print('---- line', i + 1)
        for j in range(i, min(len(L), i + 90)):
            x = L[j]
            if j > i and x.strip() and (len(x) - len(x.lstrip())) <= ind and not x.lstrip().startswith(('#', ')', ']', '}')):
                break
            print('%5d %s' % (j + 1, '      [line hidden]' if BAD.search(x) else x.rstrip()[:170]))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
