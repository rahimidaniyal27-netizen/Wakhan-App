#!/usr/bin/env bash
# WAKHAN Guard — read only. Shows the code that decides who is an owner of a group and who may name one (wowners.py, wupgrade.py, the role part of wpanel.py).
# Changes nothing. No token, key, message, name or id of a person is printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/-?\b[0-9]{8,}\b/N/g'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
trap 'echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"' EXIT
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
cd "$APP" || exit 1
ctx(){ # file, pattern, lines before, lines after, at most N places
  grep -nE "$2" "$1" 2>/dev/null | head -"${5:-3}" | cut -d: -f1 | while read -r n; do a=$((n>$3?n-$3:1)); echo "-- $1:$n"; sed -n "${a},$((n+$4))p" "$1" | cut -c1-230; done; }
{
echo "bot=$(systemctl is-active wakhan-guard) mini=$(sed -n 's/^MINI_REV = //p' wmini.py)"
sha256sum wowners.py wupgrade.py wdelegation.py wowners_web.py wpanel.py wstaff.py 2>/dev/null | awk '{print "S",$2,substr($1,1,16)}'
echo "## wowners.py (whole)"; cat -n wowners.py | cut -c1-330
echo "## wupgrade.py 1-62"; sed -n '1,62p' wupgrade.py | cat -n | cut -c1-420
echo "## wupgrade.py role_command, the rest"; awk '/^async def role_command\(/{p=1} /^def install\(/{p=0} p{print FNR": "$0}' wupgrade.py | sed -n '36,80p' | cut -c1-330
echo "## wupgrade.py install"; awk '/^def install\(/{p=1} p{print FNR": "$0}' wupgrade.py | cut -c1-300 | head -90
echo "## wdelegation.py"; grep -nE "^(async )?def " wdelegation.py | cut -c1-170; sed -n '1,40p' wdelegation.py | cat -n | cut -c1-300
echo "## wpanel.py rights_of"; awk '/^async def rights_of\(/{p=1} p{print FNR": "$0} p&&/^$/{n++} n>=2{exit}' wpanel.py | cut -c1-260; grep -nE "^def can_grant|^def is_boss|^async def role_of" -A6 wpanel.py | cut -c1-220 | head -30
echo "## wowners_web.py"; grep -nE "^(async )?def |add_(get|post)" wowners_web.py | cut -c1-200
echo "## wstaff.py"; grep -nE "^(async )?def |^class " wstaff.py | cut -c1-170 | head -40
echo "## profile_users"; grep -nE "profile_users" *.py | cut -c1-200 | head -14
} 2>&1 | sed -E "$RED"
