#!/usr/bin/env bash
# WAKHAN — read only (cinema part 8): how the YouTube part of the archive works (search/feed code, quota guard),
# where a salon keeps the video it is playing, and which tables hold YouTube plays. Prints code and table shapes,
# never key values. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
"$PY" - "$A" <<'PYX'
import sys, re, sqlite3, glob, os
A = sys.argv[1]
def funcs(path, names, maxl=70):
    s = open(path, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'\n([ \t]*)(async )?def (\w+)\(.*?(?=\n\1(?:async )?def |\n\S|\Z)', s, re.S):
        if m.group(3) in names:
            L = m.group(0).strip('\n').split('\n')
            print('## %s :: %s (%d lines)' % (os.path.basename(path), m.group(3), len(L)))
            for l in L[:maxl]:
                l = re.sub(r'(key|token|secret)(["\']?\s*[:=]\s*)["\'][^"\']{12,}["\']', r'\1\2"<hidden>"', l, flags=re.I)
                print(l[:170])
funcs(A + '/wakhan_archive.py', {'yt', 'api_yt_feed', 'api_yt_search', 'http', 'get_json'})
print('## lines in wakhan_archive.py mentioning googleapis / KEY / quota:')
for i, l in enumerate(open(A + '/wakhan_archive.py', encoding='utf-8', errors='replace'), 1):
    if re.search(r'googleapis|_KEY|api_key|quota', l, re.I):
        print('  %d: %s' % (i, re.sub(r'["\'][A-Za-z0-9_\-]{30,}["\']', '"<hidden>"', l.rstrip())[:170]))
for f in ('wakhan_salon.py', 'native_wakhan2.py'):
    p = A + '/' + f
    if not os.path.exists(p): continue
    print('## %s sha16 %s — lines with vid / youtube (first 45):' % (f, __import__('hashlib').sha256(open(p, 'rb').read()).hexdigest()[:16]))
    n = 0
    for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
        if re.search(r"\bvid\b|'vid'|youtube|yt_", l):
            print('  %d: %s' % (i, l.rstrip()[:160])); n += 1
            if n >= 45: break
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % A, uri=True, timeout=3)
for (t, sql) in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE '%yt%' OR name LIKE '%youtube%' OR name LIKE '%cinema_state%' OR name LIKE '%room%' OR name LIKE 'wkm_settings' OR name LIKE '%play%')"):
    try: n = c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
    except Exception: n = 'ERR'
    print('## table', t, 'rows:', n); print('  ', re.sub(r'\s+', ' ', sql or '')[:260])
try:
    print('## wkm_settings keys (names only):', [r[0] for r in c.execute("SELECT key FROM wkm_settings WHERE key LIKE '%yt%' OR key LIKE '%youtube%'")])
except Exception as e:
    print('## wkm_settings', str(e)[:80])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
