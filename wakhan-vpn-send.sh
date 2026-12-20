#!/usr/bin/env bash
# Wakhan VPN — READ-ONLY: build the client links from the existing wakhan-xray inbounds and send them
# to the OWNER's private Telegram chat through the music bot (tap-to-copy). Nothing is printed here but
# a status line; no token, key or link appears in the terminal or in the chat with Claude.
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

SEC=/opt/wakhan-musicbot/data/secrets.env
[ -f "$SEC" ] || { say "FAIL no secrets.env"; exit 1; }
TMP=$(mktemp); LINKS_FILE=$(mktemp); chmod 600 "$LINKS_FILE"
LINKS_OUT="$LINKS_FILE" XB="$XB" IP4="$IP4" python3 - "$CFG" >"$TMP" 2>&1 <<'PY'
import json, os, subprocess, sys, urllib.parse
cfg = json.load(open(sys.argv[1]))
xb, ip = os.environ["XB"], os.environ["IP4"]
import base64
P = 2 ** 255 - 19
def _x25519(k, u=9):
    """RFC 7748 X25519 in pure Python (no library needed on the server)."""
    k = bytearray(k); k[0] &= 248; k[31] &= 127; k[31] |= 64
    k = int.from_bytes(bytes(k), "little")
    x1, x2, z2, x3, z3, swap = u, 1, 0, u, 1, 0
    for t in range(254, -1, -1):
        kt = (k >> t) & 1
        swap ^= kt
        if swap:
            x2, x3 = x3, x2; z2, z3 = z3, z2
        swap = kt
        a = (x2 + z2) % P; aa = a * a % P; b = (x2 - z2) % P; bb = b * b % P
        e = (aa - bb) % P; c = (x3 + z3) % P; d = (x3 - z3) % P
        da = d * a % P; cb = c * b % P
        x3 = (da + cb) % P; x3 = x3 * x3 % P
        z3 = (da - cb) % P; z3 = x1 * (z3 * z3 % P) % P
        x2 = aa * bb % P; z2 = e * ((aa + 121665 * e) % P) % P
    if swap:
        x2, x3 = x3, x2; z2, z3 = z3, z2
    return (x2 * pow(z2, P - 2, P) % P).to_bytes(32, "little")
def pubkey(priv):
    try:
        raw = base64.urlsafe_b64decode(priv + "=" * (-len(priv) % 4))
        if len(raw) == 32:
            return base64.urlsafe_b64encode(_x25519(raw)).decode().rstrip("=")
    except Exception:
        pass
    try:                                       # fallback: xray's own tool
        r = subprocess.run([xb, "x25519", "-i", priv], capture_output=True, text=True, timeout=10)
        for line in (r.stdout + r.stderr).splitlines():
            k, _, v = line.partition(":")
            if k.strip().lower() in ("public key", "publickey", "password") and v.strip():
                return v.strip()
    except Exception:
        pass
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
            print(f"ST {tag}: pbk FAIL priv_len={len(r.get('privateKey', ''))} keys={sorted(r.keys())}"); continue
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
while IFS= read -r l; do say "$l"; done <"$TMP"; rm -f "$TMP"

SENT=$(SEC="$SEC" LINKS="$LINKS_FILE" python3 - <<'PY'
import json, os, urllib.request, urllib.parse, html
env = {}
for line in open(os.environ["SEC"]):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
tok, owner = env.get("BOT_TOKEN", ""), env.get("OWNER_ID", "")
if not tok or not owner:
    print("FAIL no BOT_TOKEN/OWNER_ID"); raise SystemExit
def send(text):
    data = urllib.parse.urlencode({"chat_id": owner, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode()).get("ok")
rows = [l.rstrip("\n").split("\t") for l in open(os.environ["LINKS"]) if l.strip()]
ok = 0
if rows:
    send("\U0001F6E1 <b>\u06a9\u0627\u0646\u0641\u06cc\u06af\u200c\u0647\u0627\u06cc \u0627\u06cc\u0631\u0627\u0646\u0633\u0644</b>\n\u0631\u0648\u06cc \u0647\u0631 \u0644\u06cc\u0646\u06a9 \u0628\u0632\u0646 \u062a\u0627 \u06a9\u067e\u06cc \u0634\u0648\u062f\u060c \u0628\u0639\u062f \u062f\u0631 v2rayNG: + \u2190 Import config from clipboard\n\u062a\u0631\u062a\u06cc\u0628 \u0627\u0645\u062a\u062d\u0627\u0646: 1\u060c \u0628\u0639\u062f 2\u060c \u0628\u0639\u062f 3")
for name, port, net, link in rows:
    if send(f"<b>{html.escape(name)}</b> \u00b7 \u067e\u0648\u0631\u062a {port}\n<code>{html.escape(link)}</code>"):
        ok += 1
print(f"SENT={ok}/{len(rows)} to=...{owner[-3:]}")
PY
)
rm -f "$LINKS_FILE"
say "$SENT"
say "SEND_DONE"
