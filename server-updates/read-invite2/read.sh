#!/usr/bin/env bash
# WAKHAN — read only (2): salon invites live in a sub-folder; also where friend requests check «requests».
# Prints code lines only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
L=$(grep -rn --include=*.py "salon/invite" . 2>/dev/null | grep -v "/\.\|/data/\|/cache/\|/web/\|youtube-js" | head -4)
echo "## route"; echo "$L" | cut -c1-200
FILE=$(echo "$L" | head -1 | cut -d: -f1)
if [ -n "$FILE" ]; then
  echo "$FILE sha: $(sha256sum "$FILE" | cut -c1-16)"
  grep -n "^class \|^def install\|def routes\|namespace\[\|ns\[\|self\.n\[" "$FILE" | cut -c1-170 | head -14
  H=$(echo "$L" | head -1 | grep -o "self\.[a-z_]*" | tail -1 | cut -d. -f2)
  N0=$(grep -n "def $H\b" "$FILE" | head -1 | cut -d: -f1)
  echo "## handler $H"; [ -n "$N0" ] && sed -n "${N0},$((N0+40))p" "$FILE" | cut -c1-210
fi
echo "## friend requests: where «requests» privacy is read"
grep -n "get('requests'\|\['requests'\]\|'fof'" wakhan_social.py wakhan_me_more.py 2>/dev/null | cut -c1-200 | head -10
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
