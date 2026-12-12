#!/usr/bin/env bash
# WAKHAN — read only (cinema part 8, second look): where a salon keeps what it is playing (code around it),
# what yt-dlp is used for in the archive, the shape of ythist, and the NAMES of saved settings (never their values).
# Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## wakhan_salon.py lines 222-246:"; sed -n '222,246p' wakhan_salon.py | cut -c1-170
echo "## wakhan_salon.py: where the cinema state per room lives:"; grep -n "def cin\|def state\|self\.C\b\|self\.CS\b\|CINEMA\|def cinema\|self\.rooms\b\|def room(" wakhan_salon.py | cut -c1-150 | head -25
echo "## wakhan_archive.py: what fills self.n / _flat:"; grep -n "_flat\|self\.n\b\|self\.n =\|yt_dlp\|ytdlp\|YoutubeDL" wakhan_archive.py native_wakhan2.py 2>/dev/null | cut -c1-160 | head -20
"$PY" - "$A" <<'PYX'
import sys, sqlite3, time
c = sqlite3.connect('file:%s/data/music.db?mode=ro' % sys.argv[1], uri=True, timeout=3)
print('## settings names:', [r[0] for r in c.execute('SELECT k FROM wkm_settings')])
r = c.execute('SELECT COUNT(DISTINCT uid), COUNT(DISTINCT vid), MIN(ts), MAX(ts) FROM ythist').fetchone()
print('## ythist: users %s, videos %s, oldest %s days, newest %s h ago' % (r[0], r[1], int((time.time() - (r[2] or 0)) / 86400), int((time.time() - (r[3] or 0)) / 3600)))
print('## ythist channels with most plays (counts only):', [n for (n,) in c.execute('SELECT COUNT(*) FROM ythist GROUP BY ch ORDER BY 1 DESC LIMIT 8')])
r = c.execute('SELECT media, playing FROM wkc_playback LIMIT 1').fetchone()
print('## wkc_playback media keys:', sorted(__import__('json').loads(r[0] or '{}').keys()) if r else None)
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
