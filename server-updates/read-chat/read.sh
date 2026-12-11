#!/usr/bin/env bash
# WAKHAN — read only: the few code lines that decide «read» ticks and online/last-seen privacy.
# Prints code lines only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
s(){ echo "## $1:$2-$3"; sed -n "$2,$3p" "$1" | cut -c1-230; }
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "native_chat sha: $(sha256sum native_chat.py | cut -c1-16)"
grep -n "^class \|^def install\|namespace\[\|ns\[\|n\['WM\|def routes\|async def ack\|def ack" native_chat.py | cut -c1-170 | head -20
s native_chat.py 158 180
s native_chat.py 352 375
s native_chat.py 744 752
grep -n "def can_see" -A8 wakhan_me_more.py | cut -c1-200
s wakhan_social.py 144 154
s wakhan_social.py 538 566
grep -n "WM_PRESENCE\|presence" native_social.py wakhan_social.py wakhan_me_more.py 2>/dev/null | cut -c1-170 | head -8
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
