#!/usr/bin/env bash
# WAKHAN — read only: where wakhan_salon.py checks «chat closed» (lines around 'salon_chat_off') and how that check is attached.
# Prints code lines only (no keys, no .env). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import os, re, sys
A = sys.argv[1]
SECRET = re.compile(r'key\s*=|token\s*=|secret|passw|apikey|bearer|environ\[', re.I)
L = open(os.path.join(A, 'wakhan_salon.py'), encoding='utf-8', errors='ignore').read().split('\n')
for i in range(58, 100):
    if i < len(L) and not SECRET.search(L[i]):
        print('%5d %s' % (i + 1, L[i].rstrip()[:200]))
names = set()
for i in range(58, 100):
    m = re.match(r'\s*(?:async\s+)?def\s+(\w+)', L[i] if i < len(L) else '')
    if m: names.add(m.group(1))
print('NAMES', sorted(names))
for f in ('wakhan_salon.py', 'wakhan_community_v70.py', 'wakhan_hall51.py', 'wakhan_room_tools.py', 'native_wakhan2.py'):
    p = os.path.join(A, f)
    if not os.path.exists(p): continue
    for j, l in enumerate(open(p, encoding='utf-8', errors='ignore'), 1):
        if any(re.search(r'\b%s\b' % n, l) for n in names) and not SECRET.search(l) and not re.match(r'\s*(async\s+)?def ', l):
            print('  %s:%d %s' % (f, j, l.strip()[:170]))
p = os.path.join(A, 'wakhan_community_v70.py')
for j, l in enumerate(open(p, encoding='utf-8', errors='ignore'), 1):
    if re.search(r'gate|guard|hook|allow|check_send|can_send|salon', l) and not SECRET.search(l):
        print('  v70:%d %s' % (j, l.strip()[:170]))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
