#!/usr/bin/env bash
# WAKHAN — new user id + new short id for the Irancell configs of wakhan-xray (the old links stop working).
# Only /usr/local/etc/xray-wk/config.json and /root/wakhan-iran-links.txt change. Backup first, rollback on any failure.
set -u
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; C='\033[1;36m'; N='\033[0m'
X=/usr/local/bin/xray; D=/usr/local/etc/xray-wk; F=$D/config.json; L=/root/wakhan-iran-links.txt
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
show(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
[ -f "$F" ] && [ -s "$L" ] || { say "STOP: wakhan-xray is not installed (nothing changed)"; show; exit 1; }
B=$(mktemp -d); cp -a "$F" "$L" "$B/"
back(){ cp -a "$B/config.json" "$F"; cp -a "$B/wakhan-iran-links.txt" "$L"; systemctl restart wakhan-xray; say "${R}rolled back: old config kept${N}"; show; exit 1; }
OLDU=$(grep -oE '"id":"[0-9a-f-]{36}"' "$F" | head -1 | cut -d'"' -f4); OLDS=$(grep -oE '"shortIds":\["[0-9a-f]+"' "$F" | head -1 | cut -d'"' -f4)
NEWU=$($X uuid); NEWS=$(openssl rand -hex 4)
[ -n "$OLDU" ] && [ -n "$OLDS" ] && [ -n "$NEWU" ] || { say "STOP: could not read the old ids (nothing changed)"; show; exit 1; }
sed -i "s/$OLDU/$NEWU/g; s/\"$OLDS\"/\"$NEWS\"/g" "$F"
$X run -test -c "$F" 2>&1 | grep -qi 'configuration ok' || { say "STOP: config test failed"; back; }
sed -i "s/$OLDU/$NEWU/g; s/sid=$OLDS/sid=$NEWS/g" "$L"
systemctl restart wakhan-xray; sleep 2
systemctl is-active --quiet wakhan-xray || { say "STOP: service did not start"; back; }
grep -q "$OLDU" "$F" "$L" && { say "STOP: old id still present"; back; }
rm -rf "$B"
say "${G}new id made · old links no longer work · wakhan-xray: $(systemctl is-active wakhan-xray) · wakhan-app: $(systemctl is-active wakhan-app)${N}"
say "${G}DONE — links renewed${N}"
show
echo; echo -e "${C}══════ لینک‌های تازه (برای هیچ کس، حتی Claude، نفرستید) ══════${N}"; cat "$L"; echo -e "${C}═════════════════════════════════════════════════════${N}"
