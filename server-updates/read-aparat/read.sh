#!/usr/bin/env bash
# WAKHAN — read only: where Aparat is used (code lines that mention it, and counts in the archive tables). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## files that mention aparat:"; grep -lic "aparat" *.py 2>/dev/null | head -20
echo "## lines in wakhan_archive.py:"; grep -n -i "aparat\|def src_\|provider" wakhan_archive.py | cut -c1-170 | head -60
for f in $(grep -li "aparat" *.py 2>/dev/null | grep -v '^wakhan_archive.py$' | head -6); do echo "## $f ($(sha256sum "$f" | cut -c1-16)):"; grep -n -i "aparat" "$f" | cut -c1-170 | head -12; done
"$PY" - "$A" <<'PYX'
import sys, re, sqlite3
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % sys.argv[1], uri=True, timeout=3)
print('## wks_sources', re.sub(r'\s+', ' ', c.execute("SELECT sql FROM sqlite_master WHERE name='wks_sources'").fetchone()[0])[:300])
cols = [r[1] for r in c.execute('PRAGMA table_info(wks_sources)')]
pc = 'provider' if 'provider' in cols else None
if pc:
    print('## sources by provider:', c.execute('SELECT provider, COUNT(*), COUNT(DISTINCT tid) FROM wks_sources GROUP BY 1 ORDER BY 2 DESC').fetchall())
    print('## titles whose only source is aparat:', c.execute("SELECT COUNT(*) FROM (SELECT tid FROM wks_sources GROUP BY tid HAVING SUM(lower(provider) LIKE '%aparat%')=COUNT(*))").fetchone()[0])
for t in ('wks_titles', 'wks_progress', 'wks_history', 'wks_cache'):
    try:
        cs = [r[1] for r in c.execute('PRAGMA table_info(%s)' % t)]
        txt = [x for x in cs if x in ('id', 'tid', 'cat', 'kind', 'key', 'poster', 'backdrop', 'url', 'src')]
        hits = {x: c.execute('SELECT COUNT(*) FROM %s WHERE lower(%s) LIKE "%%aparat%%"' % (t, x)).fetchone()[0] for x in txt}
        print('##', t, 'rows mentioning aparat:', hits)
    except Exception as e:
        print('##', t, 'ERR', str(e)[:80])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
