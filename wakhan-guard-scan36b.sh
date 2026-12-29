#!/usr/bin/env bash
# WAKHAN Guard — read only. Shows the code lines behind the two start buttons and the functions the next version needs (mini app; teaching the bot a bad file by reply). Changes nothing.
# No token, key, message, name or id of a person is printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/\b-?[0-9]{8,}\b/N/g'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
trap 'echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"' EXIT
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
cd "$APP" || exit 1
{
echo "bot=$(systemctl is-active wakhan-guard) mini=$(sed -n 's/^MINI_REV = //p' wmini.py)"
sha256sum bot.py wmenu.py wmini.py mini.html wmini_tr.py wkhyper.py wbetray.py wexceptions.py wpanel.py wvisual.py web.py 2>/dev/null | awk '{print "S",$2,substr($1,1,16)}'
echo "## address"; grep -nE "WEBAPP_URL" *.py | grep -v "^wmini.py" | cut -c1-190 | head -20
echo "webapp_env=$(grep -oE '^WEBAPP_URL=.*' .env | cut -c1-90)"
echo "## start buttons"; grep -nE "باز کردن واخان|مدیریت واخان|گروپ‌های من|\"open_app\"|open_wakhan" *.py | cut -c1-260 | head -20
echo "## web_app"; grep -nE "web_app|WebAppInfo" *.py | grep -v "^wmini.py" | cut -c1-230 | head -40
echo "## vip"; grep -nE "^(async )?def " wexceptions.py | cut -c1-140; grep -nE "ویژه" bot.py wexceptions.py | cut -c1-190 | head -20
echo "## rules, close, purge"; grep -nE "قوانین|\"rules\"|بازکردن گروپ|قفل گروپ|set_chat_permissions|def .*(purge|clean|closed|lock_chat|unlock_chat)" bot.py wpurge.py wclean.py 2>/dev/null | cut -c1-200 | head -40
echo "## alert"; awk '/^async def alert\(/{p=1} p{print FNR": "$0} p&&/^$/{exit}' wbetray.py | cut -c1-200 | head -60
echo "## teach"; for f in nsfw.py wmedia_review.py; do echo "-- $f"; grep -nE "^(async )?def |^CACHE|^REVISION" "$f" | cut -c1-150; done
grep -nE "wakhan_moderation_labels|wakhan_clean_media|wakhan_sticker|set_name|media_pipeline|hyper\.branch|wkhyper\.branch" *.py | grep -v "^wkhyper.py" | cut -c1-210 | head -45
echo "-- media_keys"; awk '/^def (media_keys|signature|current|special)\(/{p=1} p{print FNR": "$0} p&&/^$/{p=0}' wexceptions.py | cut -c1-190 | head -60
echo "-- pipeline"; awk '/async def media_pipeline\(/{p=1;n=0} p{print FNR": "$0; if(++n>75) exit}' bot.py | cut -c1-200
} 2>&1 | sed -E "$RED"
