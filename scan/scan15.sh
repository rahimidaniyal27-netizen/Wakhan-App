#!/usr/bin/env bash
# WAKHAN Guard — read-only scan 15: the mini app's rejected-login diagnostics (journal lines «mini 401»: lengths and field names only).
set -uo pipefail
SVC=wakhan-guard
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S15 service=$(systemctl is-active $SVC) now_utc=$(date -u +%H:%M:%S)"
sudo journalctl -u "$SVC" --since '-30min' --no-pager -o cat 2>/dev/null | grep -E "mini 401|mini app rev" | tail -12 | cut -c1-200 | sed 's/^/S15 j| /'
echo "S15 n401_30min=$(sudo journalctl -u "$SVC" --since '-30min' --no-pager -o cat 2>/dev/null | grep -c 'mini 401')"
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
