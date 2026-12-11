#!/usr/bin/env bash
# WAKHAN — read only (3): find the salon invite handler (the route is built from parts). Code lines only. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "## files that build /api/app/salon routes"
grep -rln --include=*.py "api/app/salon" . 2>/dev/null | grep -v "/\.\|youtube-js\|/data/\|/cache/" | head -8
echo "## 'invite' in those files"
for f in $(grep -rln --include=*.py "api/app/salon" . 2>/dev/null | grep -v "/\.\|youtube-js\|/data/\|/cache/" | head -8); do
  grep -n "invite" "$f" | cut -c1-200 | head -12 | sed "s#^#$f:#"; done
echo "## salon route lines"
grep -rn --include=*.py "api/app/salon" . 2>/dev/null | grep -v "/\.\|youtube-js" | cut -c1-200 | head -14
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
