#!/usr/bin/env bash
# WAKHAN — read only: does sending a gift in a salon need the SENDER to be on a seat, or does "seat" there only mean
# the people who receive it? Prints the lines of the gift code that mention a seat. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
awk '/async def gift_quote/{f=1} f&&/async def /&&!/gift_quote|async def gift\(/{if(seen)f=0} /async def gift\(/{seen=1} f' wakhan_community_v70.py > /tmp/wk_gift.txt
echo "## gift code length: $(wc -l < /tmp/wk_gift.txt) lines; lines that mention a seat:"
grep -n -i "seat\|sit\b\|seated" /tmp/wk_gift.txt | cut -c1-200 | head -20
echo "## errors the gift code can give:"
grep -o "CommunityError('[a-z_]*'" /tmp/wk_gift.txt | sort | uniq -c
rm -f /tmp/wk_gift.txt
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
