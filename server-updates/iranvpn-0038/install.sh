#!/usr/bin/env bash
# WAKHAN — VPN configs for Iranian SIM cards (Irancell), owner's request 2026-12-13 16:02 («اره بساز … پورت های مختلف»).
# Own, separate service «wakhan-xray» (config /usr/local/etc/xray-wk/config.json); the dormant xray.service, afghan-guard,
# turnserver (443/444, calls), nginx, cloudflared and the Wakhan app are NOT touched.
# Three VLESS + Reality entrances on ports that are free on this server: 8443 (TCP), 2053 (XHTTP), 2083 (TCP, other SNI).
# Keys and the user id are made on the server and written only to /root/wakhan-iran-links.txt (600); they are shown on the
# screen OUTSIDE the yellow part, so they never have to be sent to anyone. Runs again safely: it then only shows the links.
# Any failure → everything this script made is removed again.
set -u
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; C='\033[1;36m'; N='\033[0m'
X=/usr/local/bin/xray; D=/usr/local/etc/xray-wk; U=/etc/systemd/system/wakhan-xray.service; L=/root/wakhan-iran-links.txt
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
show(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
links(){ [ -s "$L" ] || return 0; echo; echo -e "${C}══════ لینک‌های کانفیگ (این‌ها را برای کسی نفرستید، مستقیم در برنامهٔ VPN کپی کنید) ══════${N}"; cat "$L"; echo -e "${C}════════════════════════════════════════════════════════════════════${N}"; }
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
[ -x "$X" ] || { say "STOP: xray binary not found (nothing changed)"; show; exit 1; }
if [ -f "$D/config.json" ] && [ -s "$L" ]; then
  systemctl is-active --quiet wakhan-xray || systemctl restart wakhan-xray
  say "already installed · wakhan-xray: $(systemctl is-active wakhan-xray) · ports: $(ss -Htln | awk '{print $4}' | grep -oE ':(8443|2053|2083)$' | tr -d ':' | sort -n | tr '\n' ' ')"
  show; links; exit 0
fi
for p in 8443 2053 2083; do ss -Htln | awk '{print $4}' | grep -qE ":$p$" && { say "STOP: port $p is already in use (nothing changed)"; show; exit 1; }; done
APP0=$(systemctl is-active wakhan-app); TURN0=$(systemctl is-active coturn 2>/dev/null || true)
UFWADD=0; MADE=0
rollback(){ systemctl disable --now wakhan-xray >/dev/null 2>&1; rm -f "$U"; systemctl daemon-reload; [ "$MADE" = 1 ] && rm -rf "$D"; rm -f "$L"
  [ "$UFWADD" = 1 ] && ufw delete allow 2083/tcp >/dev/null 2>&1; say "${R}rolled back: nothing of this script is left${N}"; show; exit 1; }
IP=$(curl -4 -s -m 8 https://api.ipify.org); [[ "$IP" =~ ^[0-9.]+$ ]] || { say "STOP: could not read the server IP (nothing changed)"; show; exit 1; }
UUID=$($X uuid); K=$($X x25519)
PRIV=$(echo "$K" | grep -i 'private' | head -1 | awk -F': *' '{print $2}' | tr -d ' ')
PUB=$(echo "$K" | grep -iE 'public|password' | head -1 | awk -F': *' '{print $2}' | tr -d ' ')
SID=$(openssl rand -hex 4)
[ -n "$UUID" ] && [ -n "$PRIV" ] && [ -n "$PUB" ] || { say "STOP: could not make keys (nothing changed)"; show; exit 1; }
mkdir -p "$D" && MADE=1
reality(){ printf '{"show":false,"dest":"%s:443","serverNames":["%s"],"privateKey":"%s","shortIds":["%s",""]}' "$1" "$1" "$PRIV" "$SID"; }
cat > "$D/config.json" <<JSON
{"log":{"loglevel":"warning"},
 "inbounds":[
  {"tag":"ir-8443","listen":"0.0.0.0","port":8443,"protocol":"vless","settings":{"clients":[{"id":"$UUID","flow":"xtls-rprx-vision"}],"decryption":"none"},
   "streamSettings":{"network":"tcp","security":"reality","realitySettings":$(reality www.microsoft.com)},"sniffing":{"enabled":true,"destOverride":["http","tls","quic"]}},
  {"tag":"ir-2053","listen":"0.0.0.0","port":2053,"protocol":"vless","settings":{"clients":[{"id":"$UUID"}],"decryption":"none"},
   "streamSettings":{"network":"xhttp","xhttpSettings":{"path":"/wk","mode":"auto"},"security":"reality","realitySettings":$(reality www.microsoft.com)},"sniffing":{"enabled":true,"destOverride":["http","tls","quic"]}},
  {"tag":"ir-2083","listen":"0.0.0.0","port":2083,"protocol":"vless","settings":{"clients":[{"id":"$UUID","flow":"xtls-rprx-vision"}],"decryption":"none"},
   "streamSettings":{"network":"tcp","security":"reality","realitySettings":$(reality www.yahoo.com)},"sniffing":{"enabled":true,"destOverride":["http","tls","quic"]}}],
 "outbounds":[{"protocol":"freedom","tag":"direct"},{"protocol":"blackhole","tag":"block"}],
 "routing":{"rules":[{"type":"field","ip":["127.0.0.0/8","10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","169.254.0.0/16","::1/128","fc00::/7"],"outboundTag":"block"}]}}
JSON
chown root:nogroup "$D/config.json" && chmod 640 "$D/config.json"
T=$($X run -test -c "$D/config.json" 2>&1); echo "$T" | grep -qi 'configuration ok' || { say "STOP: config test: $(echo "$T" | tail -2 | tr '\n' ' ' | cut -c1-300)"; rollback; }
say "config test OK"
cat > "$U" <<UNIT
[Unit]
Description=Wakhan Xray (Iran entrances 8443/2053/2083)
After=network-online.target
Wants=network-online.target
[Service]
User=nobody
Group=nogroup
NoNewPrivileges=true
ExecStart=$X run -c $D/config.json
Restart=on-failure
RestartSec=3
LimitNOFILE=65535
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now wakhan-xray >/dev/null 2>&1 || rollback
ufw status | grep -qE '^2083/tcp' || { ufw allow 2083/tcp comment 'wakhan-xray' >/dev/null && UFWADD=1; }
sleep 3
systemctl is-active --quiet wakhan-xray || { say "STOP: service did not start: $(journalctl -u wakhan-xray -n 3 --no-pager | tail -2 | cut -c1-200 | tr '\n' ' ')"; rollback; }
P=$(ss -Htln | awk '{print $4}' | grep -oE ':(8443|2053|2083)$' | tr -d ':' | sort -n | tr '\n' ' ')
[ "$(echo $P | wc -w)" = 3 ] || { say "STOP: not all ports are listening ($P)"; rollback; }
[ "$(systemctl is-active wakhan-app)" = "$APP0" ] || { say "STOP: wakhan-app changed state"; rollback; }
{ echo "1) Irancell — port 8443 (TCP):"
  echo "vless://$UUID@$IP:8443?encryption=none&flow=xtls-rprx-vision&security=reality&sni=www.microsoft.com&fp=chrome&pbk=$PUB&sid=$SID&type=tcp#Wakhan-IR-8443"
  echo; echo "2) Irancell — port 2053 (XHTTP):"
  echo "vless://$UUID@$IP:2053?encryption=none&security=reality&sni=www.microsoft.com&fp=chrome&pbk=$PUB&sid=$SID&type=xhttp&path=%2Fwk&mode=auto#Wakhan-IR-2053"
  echo; echo "3) Irancell — port 2083 (TCP, yahoo):"
  echo "vless://$UUID@$IP:2083?encryption=none&flow=xtls-rprx-vision&security=reality&sni=www.yahoo.com&fp=chrome&pbk=$PUB&sid=$SID&type=tcp#Wakhan-IR-2083"; } > "$L"
chmod 600 "$L"
say "${G}wakhan-xray: active · ports listening: $P${N}"
say "ufw 2083 added: $UFWADD · wakhan-app: $(systemctl is-active wakhan-app) · afghan-guard/xray.service: untouched"
say "links saved: $L (only on the server)"
say "${G}DONE — 3 Irancell configs ready${N}"
show; links
