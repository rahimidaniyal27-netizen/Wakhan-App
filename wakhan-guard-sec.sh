#!/usr/bin/env bash
# WAKHAN Guard — security fixes 1: mini-app sign-in valid 24 h (was 7 days); Stars payments checked against the
# order (currency, exact amount, one use per charge, orders older than a day not payable); Stars refunds take the
# days back and tell the owner; promo codes reserved by unpaid orders and one use per person.
# Touches web.py and bot.py only (small inserts). Backup first; any failure restores both and restarts the old bot.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=6119eee4ea1816c003dd105f606a7381e997afac
SHA_PATCH=ae6ac1f0bb5cb3811566ced7e1a1818c0867e6bdcfe7fd32e0d293ce90c8caa2
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_sec.py" "$RAW/$CODE_COMMIT/guardap/patch_sec.py" \
  && echo "$SHA_PATCH  $TMP/patch_sec.py" | sha256sum -c --quiet - || { say "FAIL patch download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/"
P=$(python3 "$TMP/patch_sec.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^SEC_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, hashlib, hmac, json, time, urllib.parse
from types import SimpleNamespace
for f in ("bot.py", "web.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
import web
web.B = SimpleNamespace(TOKEN="123456:TESTtoken")
def signed(age):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": 7, "first_name": "A"})}
    dcs = "\n".join("%s=%s" % (k, d[k]) for k in sorted(d))
    sk = hmac.new(b"WebAppData", web.B.TOKEN.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(sk, dcs.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
ok = web.check_init(signed(60)) is not None and web.check_init(signed(2 * 86400)) is None and web.check_init(signed(60) + "x") is None
print(f"PF signin_24h={'OK' if ok else 'FAIL'}")
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF signin_24h=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-sec-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/web.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/web.py" "$APP/web.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
A1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:10003/wk/up/1.jpg); A2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:10003/wk/api/me)
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  say "${G}SEC_LIVE${N} avatar_without_signin=$A1 api_without_signin=$A2 (401 = protected) backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/web.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
