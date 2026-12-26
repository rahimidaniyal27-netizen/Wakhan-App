#!/usr/bin/env bash
# WAKHAN — read only: what the YouTube player on the phones reported in the last 60 minutes (/wk/yt and /wk/yt/log).
# Prints player events only (loaded, ready, playing, error number). No names, keys, tokens or addresses. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || exit 1
date '+now %H:%M:%S'
echo "frame rule on /wk/yt: $(curl -s -o /dev/null -D - -m 10 http://127.0.0.1:10010/wk/yt | tr -d '\r' | awk -F': ' 'tolower($1)=="x-frame-options"{v=$2} END{print v?v:"none"}')"
clean(){ sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/<ip>/g; s/([0-9a-fA-F]{1,4}:){3,}[0-9a-fA-F:]+/<ip>/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<mail>/g; s/wka1\.[A-Za-z0-9._-]+/<key>/g; s/(lease|token|key|initData)=[^&" ]+/\1=<hidden>/gI' | cut -c1-230; }
F=$(grep -l "/wk/yt/log" ./*.py 2>/dev/null | head -1)
echo "## handler: ${F:-not found}"
[ -n "$F" ] && grep -n -A14 -E "def [a-z_0-9]*yt[a-z_0-9]*log|def [a-z_0-9]*log[a-z_0-9]*yt|def ytp[a-z_0-9]*|wk/yt/log" "$F" | clean | head -45
echo "## player events, newest last:"
journalctl -u "$SVC" --since "-60 min" --no-pager -o cat 2>/dev/null | grep -aE "wk/yt|wkyt|wk yt|ytp|\"ev\"|'ev'|yt player|player yt" | clean | tail -60
echo "## player log files:"
find "$A" /var/log -maxdepth 3 -type f \( -name '*yt*log*' -o -name '*ytp*' -o -name 'wk_yt*' \) -mmin -120 2>/dev/null | head -5 | while read -r f; do echo "-- $(basename "$f")"; tail -n 60 "$f" | clean; done
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
