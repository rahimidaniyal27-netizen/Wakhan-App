#!/usr/bin/env bash
# Wakhan VPN — subscription link ("refresh") for the owner's three Reality configs.
# What it does (nothing in Xray is touched):
#   1. /usr/local/bin/wakhan-sub-gen  : reads the wakhan-xray config, builds the 3 vless links (Irancell order),
#      writes them base64-encoded to /var/www/sub/<token> (token stays the same on every run)
#   2. systemd timer wakhan-sub.timer : re-generates every 10 min, so a changed config/IP reaches every phone
#   3. nginx front (127.0.0.1:10010, our own wakhan-front.conf): location /sub/ serves that folder, no cache
#      -> public URL https://music.kabulcafe.uk/sub/<token>  (backup + nginx -t + automatic rollback)
#   4. the URL is sent to the owner's Telegram through the music bot; it is never printed here.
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
CFG=/usr/local/etc/xray-wk/config.json
SEC=/opt/wakhan-musicbot/data/secrets.env
FRONT=/etc/nginx/conf.d/wakhan-front.conf
SUBDIR=/var/www/sub
STATE=/var/lib/wakhan-sub
GEN=/usr/local/bin/wakhan-sub-gen
PUB=https://music.kabulcafe.uk
TS=$(date +%Y%m%d-%H%M%S)
for f in "$CFG" "$SEC" "$FRONT"; do [ -f "$f" ] || { say "FAIL missing $f"; exit 1; }; done
[ "$(grep -cE '^(export )?(BOT_TOKEN|OWNER_ID)=' "$SEC")" = 2 ] || { say "FAIL secrets.env lacks BOT_TOKEN/OWNER_ID"; exit 1; }
systemctl is-active --quiet wakhan-xray || { say "FAIL wakhan-xray not active"; exit 1; }

# ---- 1. generator ---------------------------------------------------------------------------------
install -d -m 755 "$SUBDIR"; install -d -m 700 "$STATE"
cat >"$GEN.new" <<'PY'
#!/usr/bin/env python3
"""Build the WAKHAN subscription file from the live wakhan-xray config. Reads only. Safe to run any time."""
import base64, ipaddress, json, os, secrets, socket, sys, urllib.parse, urllib.request
CFG = "/usr/local/etc/xray-wk/config.json"
SUBDIR = "/var/www/sub"                                  # served by nginx as /sub/<token>
STATE = "/var/lib/wakhan-sub"                            # root only: token + last ip
TOKEN_FILE = os.path.join(STATE, "token-owner")
ORDER = {"ir-2083": 1, "ir-8443": 2, "ir-2053": 3}
NAMES = {"ir-2083": "WAKHAN Irancell 1", "ir-8443": "WAKHAN Irancell 2", "ir-2053": "WAKHAN Irancell 3 (xhttp)"}
P = 2 ** 255 - 19

def x25519(k, u=9):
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
    raw = base64.urlsafe_b64decode(priv + "=" * (-len(priv) % 4))
    return base64.urlsafe_b64encode(x25519(raw)).decode().rstrip("=")

def local_ip():
    """IPv4 the box itself uses to reach the internet (Hetzner: the public address sits on the interface)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
        s.connect(("1.1.1.1", 53)); ip = s.getsockname()[0]; s.close()
        a = ipaddress.IPv4Address(ip)
        return "" if (a.is_private or a.is_loopback or a.is_reserved or a.is_link_local) else ip
    except Exception:
        return ""


def public_ip():
    """Public IPv4. IPv4-only services (plain hosts answer IPv6 on a dual-stack box). Any service that agrees
    with the interface address wins; behind NAT two services must agree; no answer -> interface address."""
    local = local_ip()
    seen = {}
    for url in ("https://api4.ipify.org", "https://ipv4.icanhazip.com", "https://v4.ident.me"):
        try:
            with urllib.request.urlopen(url, timeout=8) as r:
                ip = r.read(64).decode(errors="ignore").strip()
            a = ipaddress.IPv4Address(ip)
            if a.is_private or a.is_loopback or a.is_reserved or a.is_multicast:
                continue
            if ip == local:
                return ip
            seen[ip] = seen.get(ip, 0) + 1
            if seen[ip] >= 2:
                return ip
        except Exception:
            continue
    return local

def links(ip):
    cfg = json.load(open(CFG))
    out = []
    for ib in sorted(cfg.get("inbounds", []), key=lambda i: ORDER.get(str(i.get("tag") or ""), 9)):
        try:
            ss = ib.get("streamSettings") or {}
            if ib.get("protocol") != "vless" or ss.get("security") != "reality":
                continue
            r = ss.get("realitySettings") or {}
            clients = (ib.get("settings") or {}).get("clients") or []
            if not clients or not r.get("privateKey") or not ib.get("port"):
                continue
            c = clients[0]; net = ss.get("network", "tcp")
            q = {"security": "reality", "encryption": "none", "pbk": pubkey(r["privateKey"]), "fp": "chrome",
                 "sni": (r.get("serverNames") or [""])[0], "sid": (r.get("shortIds") or [""])[0], "type": net}
            if net == "tcp":
                q["headerType"] = "none"
                if c.get("flow"):
                    q["flow"] = c["flow"]
            elif net == "xhttp":
                x = ss.get("xhttpSettings") or {}
                q["path"] = x.get("path", "/"); q["mode"] = "auto"
                if x.get("host"):
                    q["host"] = x["host"]
            tag = str(ib.get("tag") or "vless")
            name = NAMES.get(tag, "WAKHAN " + tag)
            out.append(f"vless://{c['id']}@{ip}:{int(ib['port'])}?{urllib.parse.urlencode(q)}#{urllib.parse.quote(name)}")
        except Exception:          # one odd inbound never stops the others
            continue
    return out

def main():
    ip_file = os.path.join(STATE, "last-ip")
    ip = public_ip() or (open(ip_file).read().strip() if os.path.exists(ip_file) else "")
    if not ip:
        print("GEN FAIL no public ip"); return 1
    ls = links(ip)
    if not ls:
        print("GEN FAIL no reality inbounds"); return 1
    token = open(TOKEN_FILE).read().strip() if os.path.exists(TOKEN_FILE) else ""
    if len(token) != 32 or not all(ch in "0123456789abcdef" for ch in token):
        token = secrets.token_hex(16)
        tmp_t = TOKEN_FILE + ".tmp"
        fd = os.open(tmp_t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.write(fd, token.encode()); os.close(fd)
        os.replace(tmp_t, TOKEN_FILE)
    body = base64.b64encode(("\n".join(ls) + "\n").encode()).decode()
    path = os.path.join(SUBDIR, token)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(body)
    os.chmod(tmp, 0o644); os.replace(tmp, path)
    with open(ip_file, "w") as f:
        f.write(ip)
    print(f"GEN OK links={len(ls)} ip={ip} file={token[:4]}…")
    if "--print-url" in sys.argv:
        print("URL " + "https://music.kabulcafe.uk/sub/" + token)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
PY
python3 -m py_compile "$GEN.new" || { say "FAIL generator does not compile"; rm -f "$GEN.new"; exit 1; }
chmod 755 "$GEN.new"; mv -f "$GEN.new" "$GEN"
GENOUT=$("$GEN" 2>&1 | tail -3); say "$GENOUT"
grep -q "GEN OK" <<< "$GENOUT" || { say "FAIL generator"; exit 1; }
TOKEN=$(cat "$STATE/token-owner")

# ---- 2. timer -------------------------------------------------------------------------------------
cat >/etc/systemd/system/wakhan-sub.service <<EOF
[Unit]
Description=WAKHAN VPN subscription file refresh
After=network-online.target
[Service]
Type=oneshot
ExecStart=$GEN
Nice=15
TimeoutStartSec=60
EOF
cat >/etc/systemd/system/wakhan-sub.timer <<EOF
[Unit]
Description=Refresh WAKHAN VPN subscription every 10 minutes
[Timer]
OnBootSec=2min
OnActiveSec=1min
OnUnitActiveSec=10min
AccuracySec=1min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload && systemctl enable --now wakhan-sub.timer >/dev/null 2>&1
say "timer=$(systemctl is-active wakhan-sub.timer) next=$(systemctl list-timers wakhan-sub.timer --no-legend --no-pager 2>/dev/null | grep -oE '[0-9]+[a-z]+( [0-9]+[a-z]+)? left' | head -1)"

# ---- 3. nginx /sub/ (backup -> edit -> test -> reload, rollback on any failure) --------------------
if grep -q "location /sub/" "$FRONT"; then
  say "nginx=already-has-/sub/"
else
  cp -a "$FRONT" "$FRONT.bak-$TS"
  python3 - "$FRONT" <<'PY' || { cp -a "$FRONT.bak-$TS" "$FRONT"; say "FAIL could not insert /sub/ into $FRONT (restored)"; exit 1; }
import re, sys
p = sys.argv[1]; s = open(p).read()
block = '''    # WAKHAN VPN subscription files (static, unguessable names; never cached)
    location ^~ /sub/ {
        root /var/www;
        autoindex off;
        access_log off;
        default_type text/plain;
        limit_except GET HEAD { deny all; }
        add_header Cache-Control "no-store, max-age=0" always;
        add_header profile-update-interval "6" always;
        add_header profile-title "base64:V0FLSEFOIFZQTg==" always;
        try_files $uri =404;
    }
'''
m = re.search(r'^\s*location /panel/', s, re.M)
if not m:
    m = re.search(r'^\s*location / ', s, re.M)
if not m:
    sys.exit("no location found")
s = s[:m.start()] + block + s[m.start():]
open(p, "w").write(s)
PY
  if ! nginx -t >/dev/null 2>&1; then
    cp -a "$FRONT.bak-$TS" "$FRONT"; nginx -t >/dev/null 2>&1 || true
    say "FAIL nginx config test; restored $FRONT.bak-$TS"; exit 1
  fi
  systemctl reload nginx || { cp -a "$FRONT.bak-$TS" "$FRONT"; systemctl reload nginx; say "FAIL nginx reload; restored"; exit 1; }
  say "nginx=/sub/-added backup=$FRONT.bak-$TS"
fi
# a reload is asynchronous: old workers may still answer for a moment -> poll up to 10 s
TF=$(mktemp); LOCAL=000; LINES=0; SAME=no; TRIES=0
for i in $(seq 1 20); do
  TRIES=$i
  LOCAL=$(curl -s -o "$TF" -w '%{http_code}' --max-time 5 "http://127.0.0.1:10010/sub/$TOKEN" 2>/dev/null); LOCAL=${LOCAL:-000}
  LINES=$(base64 -d "$TF" 2>/dev/null | grep -c '^vless://')
  cmp -s "$TF" "$SUBDIR/$TOKEN" && SAME=yes
  [ "$LOCAL" = 200 ] && [ "$SAME" = yes ] && break
  sleep 0.5
done
say "local_sub=$LOCAL links_in_sub=$LINES same_as_file=$SAME tries=$TRIES"
if [ "$LOCAL" != "200" ] || [ "$LINES" -lt 1 ]; then
  # diagnosis for Claude (counts and headers only; no body, no token)
  say "  body_bytes=$(stat -c %s "$TF") $(curl -sI --max-time 5 "http://127.0.0.1:10010/sub/$TOKEN" 2>/dev/null | tr -d '\r' | awk 'tolower($1)=="server:"{s=$2} tolower($1)=="content-type:"{c=$2} END{printf "server=%s ctype=%s", s, c}')"
  say "  file_bytes=$(stat -c %s "$SUBDIR/$TOKEN" 2>/dev/null) sub_block_in_conf=$(grep -c 'location \^~ /sub/' "$FRONT") workers=$(pgrep -c -P "$(systemctl show -p MainPID --value nginx)")"
  rm -f "$TF"
  [ -f "$FRONT.bak-$TS" ] && { cp -a "$FRONT.bak-$TS" "$FRONT"; systemctl reload nginx; say "rolled back nginx"; }
  say "FAIL subscription not served"; exit 1
fi
rm -f "$TF"
PUBLIC=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$PUB/sub/$TOKEN" 2>/dev/null); PUBLIC=${PUBLIC:-000}
say "public_sub=$PUBLIC (200 = از بیرون هم می‌رسد)"
say "panel_still=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$PUB/panel/") app_still=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$PUB/")"

# ---- 4. send the URL to the owner (Telegram, via the music bot) ------------------------------------
SENT=$(SEC="$SEC" URL="$PUB/sub/$TOKEN" python3 - <<'PY'
import json, os, urllib.request, urllib.parse, html
env = {}
for line in open(os.environ["SEC"]):
    line = line.strip()
    if line.startswith("export "):
        line = line[7:].strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
tok, owner, url = env.get("BOT_TOKEN", ""), env.get("OWNER_ID", ""), os.environ["URL"]
if not tok or not owner:
    print("SENT=FAIL no BOT_TOKEN/OWNER_ID"); raise SystemExit
text = ("\U0001F501 <b>لینک اشتراک واخان (با رفرش)</b>\n"
        f"<code>{html.escape(url)}</code>\n\n"
        "V2Box: + ← Subscribe ← لینک را بچسبان ← Update\n"
        "v2rayNG: + ← Import from subscription\n"
        "هر وقت کانفیگ سرور عوض شود، با یک Update همهٔ 3 کانفیگ تازه می‌شوند. این لینک را به کسی نده.")
data = urllib.parse.urlencode({"chat_id": owner, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data)
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print("SENT=" + ("ok" if json.loads(r.read().decode()).get("ok") else "fail") + f" to=...{owner[-3:]}")
except Exception as e:                       # the error text never carries the token
    print("SENT=FAIL " + type(e).__name__)
PY
)
say "$SENT"
say "SUB_OK token=$(echo "$TOKEN" | cut -c1-4)… (کامل در تلگرام)"
