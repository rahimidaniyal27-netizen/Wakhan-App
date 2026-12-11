#!/usr/bin/env bash
# WAKHAN — read only (4): the salon invite handler itself and every place that writes an «invite» membership.
# Code lines only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
f=wakhan_salon.py
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "$f sha: $(sha256sum $f | cut -c1-16)"
echo "## api_invite"; sed -n '657,700p' $f | cut -c1-220
echo "## writes to wks_members"; grep -n "INTO wks_members\|UPDATE wks_members\|via=" $f wakhan_salon_plus.py 2>/dev/null | cut -c1-220 | head -14
echo "## routes (how h is made)"; sed -n '1126,1150p' $f | cut -c1-200
echo "## aiohttp"; PY=$(systemctl show -p ExecStart wakhan-app | grep -o '/[^ ;]*python[0-9.]*' | head -1); "$PY" -c "import aiohttp;print(aiohttp.__version__)"
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
