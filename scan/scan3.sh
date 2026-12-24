#!/bin/bash
# read-only: what the guard's web app serves today (routes, pages, URL); changes nothing
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "SCAN_WEB host=$(hostname) bot=$(systemctl is-active wakhan-guard)"
echo "webapp_url=$(grep -o '^WEBAPP_URL=.*' $APP/.env 2>/dev/null | cut -d= -f2 | sed 's/[A-Za-z0-9]\{20,\}/<..>/g')"
echo "== py files"; ls -la $APP/*.py | awk '{print $5, $9}' | sed "s#$APP/##" | tr '\n' ' '; echo
echo "== web.py routes"; grep -nE "add_get|add_post|add_route|add_static|web\.(get|post)\(|@routes\." $APP/web.py 2>/dev/null | sed -E 's/^([0-9]+):\s*/\1 /' | cut -c1-120 | head -60
echo "== web.py size/listen"; wc -l $APP/web.py; grep -nE "TCPSite|port|listen|initData|init_data|hmac|WebAppInfo|web_app" $APP/web.py $APP/bot.py 2>/dev/null | cut -c1-120 | head -25
echo "== static"; for d in $APP/static $APP/web $APP/www $APP/public $APP/miniapp; do [ -d "$d" ] && { echo "$d:"; find "$d" -maxdepth 2 -type f | head -40 | sed "s#$APP/##" | xargs -I{} sh -c 'printf "%s %s\n" "$(stat -c %s '"$APP"'/{})" "{}"'; }; done
echo "== nginx"; grep -rlE "sub.kabulcafe|/wk/" /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | head -3; grep -hE "location|proxy_pass|server_name|root " $(grep -rlE "sub.kabulcafe|/wk/" /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | head -2) 2>/dev/null | sed 's/^ *//' | head -30
echo "== private start / p: panel"; grep -nE "p:home|def p_home|async def private_start|\"p:\"|startswith\(\"p:" $APP/bot.py | cut -c1-120 | head -10
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
