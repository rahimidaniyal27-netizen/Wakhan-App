#!/usr/bin/env bash
# WAKHAN — read only (cinema part 11, second look): the code that saves a salon's seat count, so the next update can
# allow only 4, 6, 8 or 10 seats without touching wakhan_salon.py. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
echo "## wakhan_salon.py: profile route and seat saving:"; grep -n "salon/profile\|def profile\|'seats' in\|seats=\|min_seats\|def set_seats\|def seats(" wakhan_salon.py | cut -c1-170 | head -20
echo "## wakhan_salon.py lines 1025-1060:"; sed -n '1025,1060p' wakhan_salon.py | cut -c1-190
echo "## who loads room_tools (two copies exist):"; grep -n "room_tools" ./*.py | grep -i "import\|load\|spec" | cut -c1-160 | head
echo "## wakhan_room_tools.py lines 48-95:"; sed -n '48,95p' wakhan_room_tools.py | cut -c1-190
echo "## wakhan_shop.py: how hook modules are loaded:"; grep -n "import\|archshelf\|ytfeed\|saldoor\|def setup\|add_route\|router" wakhan_shop.py | cut -c1-150 | head -30
echo "## sha16:"; for f in wakhan_salon.py wakhan_room_tools.py room_tools.py wakhan_shop.py app_core.py; do printf '%s %s\n' "$f" "$(sha256sum "$f" | cut -c1-16)"; done
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
