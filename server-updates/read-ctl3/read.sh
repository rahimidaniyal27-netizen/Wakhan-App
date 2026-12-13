#!/usr/bin/env bash
# WAKHAN — read only, for WAKHAN CONTROL part 3 «گزارش‌ها»: the reports code of wakhan_control.py, the report and room-message
# table shapes (no texts, names or ids), and the names of the functions that delete a message or remove someone from a room.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" <<'PYX'
import os, re, sys, sqlite3
A = sys.argv[1]
BAD = re.compile(r'token|secret|passw|api_?key|bearer|private|\.env|getenv|environ', re.I)
def body(path, names, maxl=70):
    try:
        L = open(os.path.join(A, path), encoding='utf-8', errors='ignore').read().splitlines()
    except Exception as e:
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
            print('%5d %s' % (j + 1, '      [line hidden]' if BAD.search(x) else x.rstrip()[:170]))
def defs(path, pat):
    try:
        L = open(os.path.join(A, path), encoding='utf-8', errors='ignore').read().splitlines()
    except Exception:
        print('NOFILE', path); return
    out = []
    for i, l in enumerate(L):
        m = re.match(r'^\s*(async\s+)?def\s+(\w+)\s*\(([^)]{0,90})', l)
        if m and re.search(pat, m.group(2), re.I):
            out.append('%d %s(%s)' % (i + 1, m.group(2), m.group(3)))
        if re.search(r"add_(get|post|route)\(.*(report|delete|remove|kick|ban|hall|msg|message)", l, re.I) and not BAD.search(l):
            out.append('%d ROUTE %s' % (i + 1, l.strip()[:150]))
    print('DEFS', path, out[:60])
body('wakhan_control.py', {'api_reports'}, 60)
defs('wakhan_community_v70.py', r'report|delet|remov|kick|ban|hall|room_msg|message|mute|hide')
defs('wakhan_salon.py', r'kick|remove|ban|report|leave|chatban')
defs('native_chat.py', r'report|delet|remov|hide')
defs('wakhan_signin.py', r'report')
try:
    c = sqlite3.connect('file:%s?mode=ro' % os.path.join(A, 'data', 'music.db'), uri=True, timeout=3)
    for (n, sql) in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        if re.search(r'report|room_msg|room_messages|hall_msg|wkc_messages|wkchat_msg|messages$|kick|chatban', n, re.I):
            k = c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0]
            print('TABLE', n, k, re.sub(r'\s+', ' ', sql or '')[:420])
    for t, col in (('wka_reports', 'reason'), ('soc_reports', 'reason'), ('wkm_reports', 'src'), ('wka_reports', 'hall')):
        try:
            if col == 'hall':
                print('  ', t, 'hall kinds', c.execute("SELECT typeof(hall), length(hall)>0, count(*) FROM wka_reports GROUP BY 1,2").fetchall())
            else:
                print('  ', t, col, c.execute('SELECT "%s", count(*) FROM "%s" GROUP BY 1 ORDER BY 2 DESC LIMIT 12' % (col, t)).fetchall())
        except Exception as e:
            print('  ', t, 'ERR', str(e)[:80])
except Exception as e:
    print('DB ERR', str(e)[:120])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
