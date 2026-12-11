#!/usr/bin/env bash
# WAKHAN — read only, for the privacy page: where profile privacy, online/last-seen and «read» ticks are decided.
# Prints file names, line numbers and short code lines only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
F=$(ls *.py 2>/dev/null)
g(){ grep -n "$1" $F 2>/dev/null | cut -c1-190 | head -${2:-12}; }
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "## /api/app/social/privacy";            g "social/privacy" 6
echo "## privacy fields (messages/online/last_seen)"; g "'last_seen'" 12
echo "## /api/app/me/profile privacy keys";   g "PRIVACY_KEYS\|'achievements'" 10
echo "## presence (green dot)";               g "api/app/presence" 6; g "presence_visible\|wka_presence\|def visible" 8
echo "## chat ack / read status";             g "'ack'\|\"ack\"\|state *== *'read'\|'read' *in\|status.*'read'" 14
echo "## who calls the read status for the sender"; g "def status\|'delivered'" 10
echo "## tables"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
"$PY" - "$A/data/music.db" <<'PYX'
import sqlite3, sys, re
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
for n, s in c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND (name LIKE '%privacy%' OR name LIKE '%presence%' OR name LIKE '%receipt%' OR name LIKE '%read%' OR name LIKE '%seen%' OR name LIKE '%chatx_set%' OR name LIKE '%settings%')"):
    print(n, '|', re.sub(r'\s+', ' ', s or '')[:230])
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
