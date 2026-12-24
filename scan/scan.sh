#!/bin/bash
# read-only: shows how the current «ضد خیانت» (abm) in bot.py works, so the new module fits it; changes nothing
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "SCAN_ABM host=$(hostname) bot=$(systemctl is-active wakhan-guard) wpanel=$(grep -m1 -o 'PANEL_REV = [0-9]*' $APP/wpanel.py)"
sudo -u ubuntu python3 "$(dirname "$0")/scan-abm.py" "$APP/bot.py" 2>&1 | head -230
echo "GT keys:"; grep -o '"abm[a-z_]*"\|"raid[a-z_]*"\|"adm_[a-z_]*"' "$APP/bot.py" | sort | uniq -c | head -12
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
