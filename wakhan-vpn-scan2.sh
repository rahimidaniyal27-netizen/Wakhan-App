#!/usr/bin/env bash
# Wakhan VPN — READ-ONLY, step 2: where wakhan-xray keeps its config, and what its inbounds look like
# (ids, keys, passwords masked). Also how the Xray ports are reached (nginx / cloudflared / direct).
# Changes NOTHING.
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

say "unit=$(systemctl show -p FragmentPath --value wakhan-xray.service 2>/dev/null)"
say "exec=$(systemctl show -p ExecStart --value wakhan-xray.service 2>/dev/null | sed -n 's/.*argv\[\]=\([^;]*\);.*/\1/p' | head -1)"
say "active=$(systemctl is-active wakhan-xray.service) since=$(systemctl show -p ActiveEnterTimestamp --value wakhan-xray.service)"
say "user=$(systemctl show -p User --value wakhan-xray.service)"
CFG=$(systemctl show -p ExecStart --value wakhan-xray.service 2>/dev/null | grep -oE '(-c|-config|--config)[ =]?[^ ;]+' | head -1 | sed -E 's/^(-c|-config|--config)[ =]?//')
CONFDIR=$(systemctl show -p ExecStart --value wakhan-xray.service 2>/dev/null | grep -oE '(-confdir|--confdir)[ =]?[^ ;]+' | head -1 | sed -E 's/^(-confdir|--confdir)[ =]?//')
say "config_arg=${CFG:-none} confdir_arg=${CONFDIR:-none}"
ENVF=$(systemctl show -p EnvironmentFiles --value wakhan-xray.service 2>/dev/null | awk '{print $1}')
say "env_file=${ENVF:-none}"
FILES=()
[ -n "$CFG" ] && [ -f "$CFG" ] && FILES+=("$CFG")
[ -n "$CONFDIR" ] && [ -d "$CONFDIR" ] && while IFS= read -r f; do FILES+=("$f"); done < <(ls "$CONFDIR"/*.json 2>/dev/null)
if [ ${#FILES[@]} -eq 0 ]; then
  while IFS= read -r f; do FILES+=("$f"); done < <(grep -lsE '"inbounds"' /opt/*/*.json /opt/*/*/*.json /etc/*/*.json /root/*.json /usr/local/etc/*/*.json 2>/dev/null | head -5)
fi
say "config_files=${FILES[*]:-none}"

TMP=$(mktemp)
printf '%s\n' "${FILES[@]}" | python3 - >"$TMP" 2>&1 <<'PY'
import json, sys, os
def desc_stream(s):
    s = s or {}
    net = s.get("network", "tcp"); sec = s.get("security", "none")
    bits = [f"net={net}", f"sec={sec}"]
    if sec == "reality":
        r = s.get("realitySettings", {})
        bits += [f"dest={r.get('dest') or r.get('target')}", f"sni={','.join(r.get('serverNames', [])[:3])}", f"shortIds={len(r.get('shortIds', []))}"]
    if sec == "tls":
        t = s.get("tlsSettings", {})
        bits += [f"sni={t.get('serverName')}", f"certs={len(t.get('certificates', []))}", f"alpn={t.get('alpn')}"]
        for c in t.get("certificates", []):
            bits.append(f"certfile={os.path.basename(str(c.get('certificateFile', '')))}")
    if net == "ws":
        w = s.get("wsSettings", {}); bits += [f"path={w.get('path')}", f"host={(w.get('headers') or {}).get('Host') or w.get('host')}"]
    if net == "grpc":
        bits.append(f"svc={s.get('grpcSettings', {}).get('serviceName')}")
    if net in ("xhttp", "splithttp", "httpupgrade"):
        x = s.get("xhttpSettings") or s.get("splithttpSettings") or s.get("httpupgradeSettings") or {}
        bits += [f"path={x.get('path')}", f"host={x.get('host')}"]
    return " ".join(bits)
for path in [l.strip() for l in sys.stdin if l.strip()]:
    try:
        c = json.load(open(path))
    except Exception as e:
        print(f"{path}: unreadable {type(e).__name__}"); continue
    for ib in c.get("inbounds", []):
        st = ib.get("settings") or {}
        cl = st.get("clients") or st.get("accounts") or []
        flows = sorted({str(x.get("flow") or "-") for x in cl if isinstance(x, dict)})
        print(f"{os.path.basename(path)} tag={ib.get('tag')} proto={ib.get('protocol')} port={ib.get('port')} listen={ib.get('listen') or '*'} "
              f"{desc_stream(ib.get('streamSettings'))} clients={len(cl)} flows={','.join(flows) or '-'} "
              f"sniff={(ib.get('sniffing') or {}).get('enabled')}")
    print(f"{os.path.basename(path)} outbounds={[o.get('protocol') for o in c.get('outbounds', [])]} "
          f"rules={len((c.get('routing') or {}).get('rules', []))} dns={'yes' if c.get('dns') else 'no'} "
          f"log={(c.get('log') or {}).get('loglevel')}")
PY
while IFS= read -r l; do say "IB $l"; done <"$TMP"; rm -f "$TMP"

# how are 2053 / 2083 / 8443 reached?
say "cloudflared_cfg=$(ls /etc/cloudflared/*.yml /etc/cloudflared/*.yaml 2>/dev/null | tr '\n' ' ')"
say "cloudflared_mode=$(systemctl show -p ExecStart --value cloudflared.service 2>/dev/null | grep -oE 'token-file|--token|run [a-z0-9-]+|--config' | head -2 | tr '\n' ' ')"
say "nginx_upstreams=$(grep -rhoE 'proxy_pass[[:space:]]+[^;]+' /etc/nginx 2>/dev/null | sort -u | tr '\n' ' ')"
say "nginx_listen=$(grep -rhoE 'listen[[:space:]]+[^;]+' /etc/nginx 2>/dev/null | sort -u | tr '\n' ' ')"
say "ufw_allow=$(ufw status 2>/dev/null | awk 'NR>3 && /ALLOW/ {printf "%s ", $1}' | tr -s ' ')"
say "turn_cfg=$(ls /etc/turnserver.conf /etc/coturn/turnserver.conf 2>/dev/null | head -1) turn_ports=$(grep -hoE '^(listening-port|tls-listening-port|alt-listening-port|alt-tls-listening-port)=.*' /etc/turnserver.conf /etc/coturn/turnserver.conf 2>/dev/null | tr '\n' ' ')"
say "vpn_bot=$(systemctl list-units --type=service --all --no-legend 2>/dev/null | awk '{print $1}' | grep -iE 'vpn|afghan' | tr '\n' ' ')"
say "free_ports_check=$(for p in 2096 2087 2086 2082 8080 8880 2052 2095; do ss -tlnH "sport = :$p" | grep -q . || printf '%s ' "$p"; done)"
say "SCAN2_DONE"
