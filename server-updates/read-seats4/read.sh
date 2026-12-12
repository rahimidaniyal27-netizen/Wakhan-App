#!/usr/bin/env bash
# WAKHAN — read only (cinema part 11): (1) where the presence limit is kept and read, (2) what a person who is in the
# salon but NOT on a seat may do today: chat, gifts, voice (mic). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## wakhan_salon.py: limit / cap lines:"; grep -n "limit\|'cap'\|\bcap\b" wakhan_salon.py | grep -v "^\s*#" | cut -c1-170 | head -40
echo "## wakhan_salon.py: class / put / state lines:"; grep -n "^class \|    def put\|    def get(\|    def info(\|    def state(\|    def profile_set\|    def set_profile\|    def save\|    def edit\|    async def profile" wakhan_salon.py | cut -c1-140 | head -20
echo "## lines 990-1006:"; sed -n '990,1006p' wakhan_salon.py | cut -c1-170
echo "## seat_required (chat / voice needs a seat?):"; grep -n "seat_required\|not on a seat\|need.*seat\|seated\b" ./*.py 2>/dev/null | grep -v "^./diagnose" | cut -c1-170 | head -25
echo "## voice join rules:"; grep -n "def vc\|vc_join\|/vc/\|'vc'\|voice.*join\|def join_voice\|can_talk\|mic_ok\|may_talk" ./*.py 2>/dev/null | grep -v "^./diagnose" | cut -c1-170 | head -25
echo "## gifts in a salon:"; grep -n "salon.*gift\|gift.*seat\|def gift\|/gift" ./*.py 2>/dev/null | grep -v "^./diagnose" | cut -c1-160 | head -15
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
