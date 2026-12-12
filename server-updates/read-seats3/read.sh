#!/usr/bin/env bash
# WAKHAN — read only (cinema part 11, third look): where the salon's presence limit is kept and read, so the next update
# can make it automatic (25 for every salon). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## wakhan_salon.py: limit / cap lines:"; grep -n "limit\|'cap'\|\bcap\b" wakhan_salon.py | grep -v "^\s*#" | cut -c1-170 | head -40
echo "## wakhan_salon.py: def put / def get / class lines:"; grep -n "^class \|    def put\|    def get(\|    def info(\|    def state(\|    def set_profile\|    def save\|    def edit" wakhan_salon.py | cut -c1-140 | head -20
echo "## method around line 990-1006 (start of the profile save):"; sed -n '990,1006p' wakhan_salon.py | cut -c1-170
echo "## other files that read the limit:"; grep -ln "\['limit'\]\|\"limit\"\|'limit'" ./*.py | head -15
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
