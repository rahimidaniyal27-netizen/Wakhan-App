#!/usr/bin/env bash
# WAKHAN — read only, for WAKHAN CONTROL parts 5–10 (coins, gifts, items, subscriptions, stats, history, settings): the
# functions of wakhan_control.py those pages use, and the wallet functions it calls (names only). Changes nothing.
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
body('wakhan_control.py', {'api_me', 'need', 'table', 'setting', 'slow', 'key', 'caps_ok', 'rows', 'api_coins', 'gifts', 'api_gift', 'api_sub', 'api_items', 'api_stats', 'api_audit', 'api_settings'}, 75)
try:
    L = open(os.path.join(A, 'wakhan_control.py'), encoding='utf-8', errors='ignore').read().splitlines()
    for i, l in enumerate(L[:60]):
        if re.match(r'^(PERMS|DEFAULT_PERMS|DEFAULT_CAPS|DEFAULT_PIN_FOR)\b', l) or (i and re.match(r'^\s+[\'"]', l) and i < 40):
            print('%5d %s' % (i + 1, l.rstrip()[:170]))
except Exception as e:
    print('ERR', e)
defs('wakhan_wallet.py', r'grant|credit|admin|balance|add|move|transfer|ledger')
try:
    c = sqlite3.connect('file:%s?mode=ro' % os.path.join(A, 'data', 'music.db'), uri=True, timeout=3)
    for (n, sql) in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        if re.search(r'wallet|ledger|coin|wctl_gifts|wkt_|tier|sub', n, re.I):
            k = c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0]
            print('TABLE', n, k, re.sub(r'\s+', ' ', sql or '')[:300])
    print('settings keys', [r[0] for r in c.execute('SELECT k FROM wctl_settings')])
except Exception as e:
    print('DB ERR', str(e)[:120])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
