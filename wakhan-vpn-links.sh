#!/usr/bin/env bash
# Wakhan VPN — READ-ONLY: build ready-to-use client links (Irancell order) from the existing
# wakhan-xray inbounds. Changes NOTHING on the server. The links hold the shared UUID, so they are
# printed ABOVE the yellow block, for the owner's phone only; the yellow block carries no secret.
set -uo pipefail
Y=$'\e[1;33m'; R=$'\e[1;31m'; G=$'\e[1;32m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){
  echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
  printf '%s\n' "${out[@]}"
  echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
}
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }
CFG=/usr/local/etc/xray-wk/config.json
XB=/usr/local/bin/xray
[ -f "$CFG" ] || { say "FAIL no $CFG"; exit 1; }
[ -x "$XB" ] || { say "FAIL no xray binary"; exit 1; }
IP4=$(curl -4 -fsS --max-time 8 https://api.ipify.org 2>/dev/null || echo "")
[ -n "$IP4" ] || { say "FAIL public ip"; exit 1; }

TMP=$(mktemp); LINKS_FILE=$(mktemp)
LINKS_OUT="$LINKS_FILE" XB="$XB" IP4="$IP4" python3 - "$CFG" >"$TMP" 2>&1 <<'PY'
import json, os, subprocess, sys, urllib.parse
cfg = json.load(open(sys.argv[1]))
xb, ip = os.environ["XB"], os.environ["IP4"]
def pubkey(priv):
    r = subprocess.run([xb, "x25519", "-i", priv], capture_output=True, text=True, timeout=10)
    for line in (r.stdout + r.stderr).splitlines():
        k, _, v = line.partition(":")
        if k.strip().lower() in ("public key", "publickey", "password") and v.strip():
            return v.strip()
    return ""
ORDER = {"ir-2083": 1, "ir-8443": 2, "ir-2053": 3}          # yahoo first (steadier on Irancell), then microsoft, then xhttp
NAMES = {"ir-2083": "WAKHAN Irancell 1", "ir-8443": "WAKHAN Irancell 2", "ir-2053": "WAKHAN Irancell 3 (xhttp)"}
n = 0
with open(os.environ["LINKS_OUT"], "w") as f:
    for ib in sorted(cfg.get("inbounds", []), key=lambda i: ORDER.get(i.get("tag", ""), 9)):
        tag = ib.get("tag")
        ss = ib.get("streamSettings") or {}
        if ib.get("protocol") != "vless":
            continue
        if ss.get("security") != "reality":
            print(f"ST {tag}: skipped (not reality)"); continue
        r = ss.get("realitySettings") or {}
        pbk = pubkey(r.get("privateKey", ""))
        if not pbk:
            print(f"ST {tag}: pbk FAIL"); continue
        clients = (ib.get("settings") or {}).get("clients") or []
        if not clients:
            print(f"ST {tag}: no client"); continue
        c = clients[0]
        sni = (r.get("serverNames") or [""])[0]
        sid = (r.get("shortIds") or [""])[0]
        net = ss.get("network", "tcp")
        q = {"security": "reality", "encryption": "none", "pbk": pbk, "fp": "chrome", "sni": sni, "sid": sid, "type": net}
        if net == "tcp":
            q["headerType"] = "none"
            if c.get("flow"):
                q["flow"] = c["flow"]
        elif net == "xhttp":
            x = ss.get("xhttpSettings") or {}
            q["path"] = x.get("path", "/"); q["mode"] = "auto"
            if x.get("host"):
                q["host"] = x["host"]
        name = NAMES.get(tag, tag)
        f.write(f"{name}\t{ib['port']}\t{net}\tvless://{c['id']}@{ip}:{ib['port']}?{urllib.parse.urlencode(q)}#{urllib.parse.quote(name)}\n")
        n += 1
        print(f"ST {tag}: ok port={ib['port']} net={net} sni={sni} sid={'yes' if sid else 'empty'}")
print(f"LINKS={n}")
PY

echo
echo "${R}================ این لینک‌ها فقط برای گوشی خودت است؛ برای من نفرست ================${N}"
n=0
while IFS=$'\t' read -r name port net link; do
  n=$((n+1))
  echo "${G}$n) $name  (پورت $port، $net)${N}"
  echo "$link"
  echo
done <"$LINKS_FILE"
if command -v qrencode >/dev/null 2>&1; then
  first=$(head -1 "$LINKS_FILE" | cut -f4)
  [ -n "$first" ] && { echo "${G}QR لینک 1:${N}"; qrencode -t ANSIUTF8 -m 1 "$first"; }
else
  echo "(qrencode نصب نیست؛ لینک را کپی کن و در v2rayNG «Import from clipboard» بزن)"
fi
echo "${R}=====================================================================================${N}"
rm -f "$LINKS_FILE"

while IFS= read -r l; do say "$l"; done <"$TMP"; rm -f "$TMP"
say "ip_shown=$IP4 reality_dest_reach=$(timeout 6 openssl s_client -connect www.yahoo.com:443 -servername www.yahoo.com -tls1_3 </dev/null 2>/dev/null | grep -c 'TLSv1.3')"
say "LINKS_DONE"
