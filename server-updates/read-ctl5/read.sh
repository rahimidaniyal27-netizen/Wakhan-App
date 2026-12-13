#!/usr/bin/env bash
# WAKHAN — read only, for WAKHAN CONTROL part 12 «سالون‌های زنده»: how a salon keeps its seats, listeners and voice in memory,
# how room chat is sent, and how someone is removed. Prints code only (no texts, names, ids or secrets). Writes /tmp/wk-read5.txt.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A" > /tmp/wk-read5.txt 2>&1 <<'PYX'
import os, re, sys, hashlib, glob
A = sys.argv[1]
BAD = re.compile(r'token|secret|passw|api_?key|bearer|private_key|\.env|getenv|environ', re.I)
def lines(path):
    try:
        return open(os.path.join(A, path), encoding='utf-8', errors='ignore').read().splitlines()
    except Exception:
        return None
def body(path, names, maxl=80):
    L = lines(path)
    if L is None:
        print('NOFILE', path); return
    for i, l in enumerate(L):
        m = re.match(r'^(\s*)(async\s+)?def\s+(\w+)\s*\(', l)
        if not m or m.group(3) not in names:
            continue
        ind = len(m.group(1)); print('---- %s:%d %s' % (path, i + 1, m.group(3)))
        for j in range(i, min(len(L), i + maxl)):
            x = L[j]
            if j > i and x.strip() and (len(x) - len(x.lstrip())) <= ind and not x.lstrip().startswith(('#', ')', ']', '}')):
                break
            print('%5d %s' % (j + 1, '      [line hidden]' if BAD.search(x) else x.rstrip()[:180]))
for f in ('wakhan_salon.py', 'wakhan_hall51.py', 'wakhan_community_v70.py'):
    try:
        print('SHA', f, hashlib.sha256(open(os.path.join(A, f), 'rb').read()).hexdigest()[:16])
    except Exception:
        print('SHA', f, 'missing')
pys = sorted(glob.glob(os.path.join(A, '*.py')))
main = []
for p in pys:
    t = open(p, encoding='utf-8', errors='ignore').read()
    if re.search(r'def\s+api_cin\s*\(|def\s+api_cv\s*\(|def\s+cin\s*\(|def\s+cbump\s*\(', t):
        main.append(os.path.basename(p))
print('MAIN', main)
for m in main:
    body(m, {'api_cin', 'api_cinctl', 'api_cv', 'cin', 'cbump', 'cvbump', 'cv', 'cstate', 'cin_state', 'cv_state'}, 90)
for p in pys:
    L = open(p, encoding='utf-8', errors='ignore').read().splitlines()
    for i, l in enumerate(L):
        if re.search(r"\['seen'\]|get\('seen'|\['ban'\]|get\('ban'|\"seen\"", l) and not BAD.search(l):
            print('SEEN %s:%d %s' % (os.path.basename(p), i + 1, l.strip()[:170]))
body('wakhan_community_v70.py', {'send_room', 'room', 'room_messages', 'post_room', 'add_room_message', 'system_message'}, 70)
L = lines('wakhan_community_v70.py') or []
for i, l in enumerate(L):
    if re.search(r'INSERT INTO wm70_room_messages|kind', l) and not BAD.search(l):
        print('RMSG %d %s' % (i + 1, l.strip()[:170]))
PYX
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "read5: $(wc -l < /tmp/wk-read5.txt) lines written to /tmp/wk-read5.txt — please send that file"
head -5 /tmp/wk-read5.txt
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
