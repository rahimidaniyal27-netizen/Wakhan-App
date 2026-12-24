#!/bin/bash
# read-only: how bot.py handles edited messages, join requests and the captcha; changes nothing
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "SCAN_JOIN host=$(hostname) bot=$(systemctl is-active wakhan-guard)"
sudo -u ubuntu python3 "$(dirname "$0")/scan-join.py" "$APP/bot.py" 2>&1 | head -260
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
