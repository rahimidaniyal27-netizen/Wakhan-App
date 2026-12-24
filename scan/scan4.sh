#!/bin/bash
# read-only: pages the guard's web app serves (short); changes nothing
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "SCAN_WEB2 host=$(hostname)"
echo "url=$(grep -o '^WEBAPP_URL=.*' $APP/.env 2>/dev/null | cut -d= -f2)"
echo "== page routes (not /api/)"; grep -nE "add_(get|post|static)\(" $APP/web.py | grep -v "/api/" | sed -E 's/^([0-9]+):\s*app\.router\./\1 /' | cut -c1-90 | head -40
echo "== api routes: $(grep -cE 'add_(get|post)\(' $APP/web.py) total; settings-like:"; grep -nE "add_(get|post)\(" $APP/web.py | grep -E "setting|group|me\b|groups|toggle|sub|pay|invoice|buy|admin|lock|stat" | sed -E 's/^([0-9]+):\s*app\.router\./\1 /' | cut -c1-90 | head -40
echo "== html files"; find $APP -maxdepth 3 \( -name "*.html" -o -name "*.js" -o -name "*.css" \) -not -path "*/venv/*" -not -path "*/node_modules/*" 2>/dev/null | head -30 | while read f; do printf "%s %s\n" "$(stat -c %s "$f")" "${f#$APP/}"; done
echo "== inline html in web.py: $(grep -c '<html\|<!doctype\|<!DOCTYPE' $APP/web.py) ; mini-app buttons in bot.py: $(grep -c 'web_app=\|WebAppInfo' $APP/bot.py)"
grep -nE "WebAppInfo\(url=|web_app=WebAppInfo" $APP/bot.py $APP/w*.py 2>/dev/null | cut -c1-110 | head -8
echo "== proxy"; (ls /etc/nginx/sites-enabled /etc/caddy 2>/dev/null; grep -rlsE "10003" /etc/nginx /etc/caddy /etc/apache2 2>/dev/null) | head -6
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
