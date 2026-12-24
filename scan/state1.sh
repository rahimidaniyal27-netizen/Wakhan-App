#!/usr/bin/env bash
# read-only: which versions are live on the server (sha256 of the mini-app files, revs, backups, hyper status)
APP=/home/ubuntu/wakhan; Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
for f in mini.html wmini.py wpanel.py wlog.py wkhyper.py bot.py; do printf 'ST %s %s %s\n' "$f" "$(sha256sum "$APP/$f" 2>/dev/null | cut -c1-16)" "$(stat -c '%y' "$APP/$f" 2>/dev/null | cut -c1-19)"; done
echo "ST revs: $(grep -m1 -o 'PANEL_REV = [0-9]*' "$APP/wpanel.py") / $(grep -m1 -o 'MINI_REV = [0-9]*' "$APP/wmini.py") / hook=$(grep -c WK_HYPER_V1 "$APP/bot.py")"
echo "ST models: $(ls -l "$APP/models" 2>/dev/null | awk 'NR>1{printf "%s=%.0fMB ", $9, $5/1048576}')"
echo "ST backups: $(ls -d "$APP"/backup-hyper1* "$APP"/backup-panel33* 2>/dev/null | xargs -n1 basename | tr '\n' ' ')"
echo "ST service=$(systemctl is-active wakhan-guard) hyper_ready_24h=$(sudo journalctl -u wakhan-guard --since '-24h' --no-pager 2>/dev/null | grep -c 'hyper vision ready') hyper_err=$(sudo journalctl -u wakhan-guard --since '-24h' --no-pager 2>/dev/null | grep -ci 'hyper vision unavailable\|hyper: missing\|hyper install\|hyper wrap')"
sudo journalctl -u wakhan-guard --since '-24h' --no-pager 2>/dev/null | grep -i 'hyper' | tail -4 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/<redacted>/g' | cut -c1-170 | sed 's/^/ST j| /'
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
