#!/bin/bash
APP=/home/ubuntu/wakhan; Y=$'\e[1;33m'; N=$'\e[0m'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "SCAN_WEB3"
sudo -u ubuntu python3 "$(dirname "$0")/scan-web.py" "$APP/web.py" 2>&1 | head -330
echo "== menu button"; grep -n "set_chat_menu_button\|MenuButtonWebApp" $APP/bot.py | cut -c1-160 | head -3
echo "== index.html sections"; grep -oE 'id="[a-zA-Z_-]+"' $APP/index.html | sort -u | tr '\n' ' ' | cut -c1-900; echo
echo "== index.html api calls"; grep -oE "/wk/api/[a-zA-Z_/{}$]+" $APP/index.html | sort | uniq -c | sort -rn | head -25 | tr '\n' ';'; echo
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
