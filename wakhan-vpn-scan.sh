#!/usr/bin/env bash
# Wakhan VPN — READ-ONLY scan of the VPN server before adding an Irancell config.
# Prints: which server this is, Xray / panel kind and version, inbounds (protocol, port, transport,
# security, SNI) with EVERY id, key and password masked, listening ports, certificates, kernel settings.
# Changes NOTHING. Nothing secret is printed.
set -uo pipefail
Y=$'\e[1;33m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){
  echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
  printf '%s\n' "${out[@]}"
  echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
}
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }

say "host=$(hostname) kernel=$(uname -r) os=$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-?}")"
say "cpu=$(nproc) ram_mb=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo) disk_free=$(df -h / | awk 'NR==2{print $4}')"
IP4=$(curl -4 -fsS --max-time 8 https://api.ipify.org 2>/dev/null || echo "?")
say "ipv4=$IP4 ipv6=$(ip -6 addr show scope global 2>/dev/null | awk '/inet6/{print "yes"; exit}' || true)"

# --- which server is this -------------------------------------------------------------------------
WK=$(systemctl list-units --type=service --all --no-legend 2>/dev/null | awk '{print $1}' | grep -E '^(wakhan|afghan-guard|xray|x-ui|3x-ui|marzban|hiddify|sing-box|nginx|cloudflared|v2ray)' | tr '\n' ' ')
say "services=${WK:-none}"
if systemctl list-units --type=service --all --no-legend 2>/dev/null | grep -qE 'wakhan-app|wakhan-musicbot|afghan-guard'; then
  say "server_kind=WAKHAN-MAIN (قانون: به Xray این سرور دست نمی‌زنیم؛ فقط خواندن)"
else
  say "server_kind=VPN-ONLY"
fi

# --- panel / core ---------------------------------------------------------------------------------
PANEL=none
[ -f /etc/x-ui/x-ui.db ] && PANEL=3x-ui
[ -d /opt/marzban ] && PANEL=marzban
[ -d /opt/hiddify-manager ] && PANEL=hiddify
[ -f /etc/sing-box/config.json ] && PANEL="$PANEL+sing-box"
say "panel=$PANEL"
XB=$(command -v xray || ls /usr/local/x-ui/bin/xray-linux-* 2>/dev/null | head -1 || true)
if [ -n "$XB" ]; then say "xray_bin=$XB version=$($XB version 2>/dev/null | head -1 | awk '{print $2}')"; else say "xray_bin=none"; fi
say "sing_box=$(command -v sing-box >/dev/null && sing-box version 2>/dev/null | head -1 || echo none)"
say "docker=$(command -v docker >/dev/null && docker ps --format '{{.Names}}' 2>/dev/null | tr '\n' ' ' || echo none)"

# --- inbounds, masked -----------------------------------------------------------------------------
TMP=$(mktemp)
python3 - >"$TMP" 2>&1 <<'PY'
import json, os, re, sqlite3, glob
SECRET = re.compile(r'(id|uuid|password|privateKey|publicKey|shortIds|shortId|key|token|auth|flow|email|subId|tgId)$', re.I)
def mask(v):
    if isinstance(v, str):
        return f"<masked {len(v)}>"
    if isinstance(v, list):
        return f"<masked list {len(v)}>"
    return "<masked>"
def desc_stream(ss):
    try:
        s = json.loads(ss) if isinstance(ss, str) else (ss or {})
    except Exception:
        return "stream=?"
    net = s.get("network", "tcp"); sec = s.get("security", "none")
    bits = [f"net={net}", f"sec={sec}"]
    if sec == "reality":
        r = s.get("realitySettings", {})
        bits.append(f"dest={r.get('dest') or r.get('target')}")
        bits.append(f"sni={','.join(r.get('serverNames', [])[:3])}")
        bits.append(f"shortIds={len(r.get('shortIds', []))}")
        bits.append(f"fp={r.get('fingerprint') or (r.get('settings') or {}).get('fingerprint')}")
    if sec == "tls":
        t = s.get("tlsSettings", {})
        bits.append(f"sni={t.get('serverName')}")
        bits.append(f"certs={len(t.get('certificates', []))}")
    if net == "ws":
        w = s.get("wsSettings", {}); bits.append(f"path={w.get('path')}")
    if net in ("grpc",):
        bits.append(f"svc={s.get('grpcSettings', {}).get('serviceName')}")
    if net in ("xhttp", "splithttp"):
        bits.append(f"path={(s.get('xhttpSettings') or s.get('splithttpSettings') or {}).get('path')}")
    return " ".join(bits)
def desc_clients(settings):
    try:
        s = json.loads(settings) if isinstance(settings, str) else (settings or {})
    except Exception:
        return "clients=?"
    c = s.get("clients") or s.get("accounts") or []
    flows = {x.get("flow") or "-" for x in c if isinstance(x, dict)}
    return f"clients={len(c)} flows={','.join(sorted(flows)) or '-'} decryption={s.get('decryption', '-')}"
found = False
db = "/etc/x-ui/x-ui.db"
if os.path.exists(db):
    found = True
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = con.execute("select id, enable, remark, protocol, port, listen, settings, stream_settings, sniffing from inbounds").fetchall()
        for i, en, remark, proto, port, listen, settings, ss, sniff in rows:
            print(f"3xui#{i} enable={en} proto={proto} port={port} listen={listen or '*'} {desc_stream(ss)} {desc_clients(settings)} remark={str(remark)[:24]!r}")
        srows = con.execute("select key, value from settings").fetchall()
        for k, v in srows:
            if k in ("webPort", "webBasePath", "webListen", "webCertFile", "webKeyFile", "subPort", "subPath", "subEnable", "xrayTemplateConfig"):
                if k == "xrayTemplateConfig":
                    print(f"3xui.setting {k}=<{len(str(v))} chars>")
                elif SECRET.search(k):
                    print(f"3xui.setting {k}={mask(v)}")
                else:
                    print(f"3xui.setting {k}={v}")
    except Exception as e:
        print("3xui.db error", type(e).__name__, str(e)[:80])
for cfg in ["/usr/local/etc/xray/config.json", "/etc/xray/config.json", "/usr/local/x-ui/bin/config.json"] + glob.glob("/usr/local/etc/xray/*.json") + glob.glob("/opt/marzban/xray_config.json"):
    if not os.path.exists(cfg):
        continue
    found = True
    try:
        c = json.load(open(cfg))
    except Exception as e:
        print(f"cfg {cfg} unreadable {type(e).__name__}"); continue
    for ib in c.get("inbounds", []):
        print(f"cfg {cfg} tag={ib.get('tag')} proto={ib.get('protocol')} port={ib.get('port')} listen={ib.get('listen') or '*'} {desc_stream(ib.get('streamSettings'))} {desc_clients(ib.get('settings'))}")
    ob = [o.get("protocol") for o in c.get("outbounds", [])]
    print(f"cfg {cfg} outbounds={ob} routing_rules={len((c.get('routing') or {}).get('rules', []))}")
if not found:
    print("no xray config or 3x-ui database found")
PY
while IFS= read -r l; do say "IB $l"; done <"$TMP"; rm -f "$TMP"

# --- ports, certs, kernel -------------------------------------------------------------------------
say "listen_tcp=$(ss -tlnpH 2>/dev/null | awk '{split($4,a,":"); p=a[length(a)]; match($6,/"[^"]+"/); printf "%s:%s ", p, substr($6,RSTART+1,RLENGTH-2)}' | tr -s ' ')"
say "listen_udp=$(ss -ulnpH 2>/dev/null | awk '{split($4,a,":"); p=a[length(a)]; match($6,/"[^"]+"/); printf "%s:%s ", p, substr($6,RSTART+1,RLENGTH-2)}' | tr -s ' ')"
say "port443=$(ss -tlnpH 'sport = :443' 2>/dev/null | awk 'match($6,/"[^"]+"/){print substr($6,RSTART+1,RLENGTH-2); exit}')"
say "certs_letsencrypt=$(ls /etc/letsencrypt/live 2>/dev/null | tr '\n' ' ')"
say "certs_root=$(ls /root/cert 2>/dev/null | tr '\n' ' ')"
say "bbr=$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null) qdisc=$(sysctl -n net.core.default_qdisc 2>/dev/null) ip_forward=$(sysctl -n net.ipv4.ip_forward 2>/dev/null)"
say "ufw=$(command -v ufw >/dev/null && ufw status 2>/dev/null | head -1 || echo none) nft_rules=$(nft list ruleset 2>/dev/null | grep -c . || echo 0)"
say "domain_hint=$(grep -rhoE 'server_name[[:space:]]+[^;]+' /etc/nginx 2>/dev/null | head -3 | tr '\n' ' ')"
say "reality_test=$(timeout 6 openssl s_client -connect www.microsoft.com:443 -servername www.microsoft.com -tls1_3 </dev/null 2>/dev/null | grep -c 'TLSv1.3' ) (1 = سرور به مقصد Reality می‌رسد)"
say "SCAN_DONE"
