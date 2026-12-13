#!/usr/bin/env bash
# WAKHAN — «نظم اتاق» v2 (2026-12-13, for app 0.2.85): adds POST /api/app/salon/order/gain (one person's voice for everyone,
#   50–150 %, owner/admins; listeners read «gains» from GET /api/app/salon/order). Only wakhan_salonorder.py changes (own table so_gain).
# wakhan_shop.py / wakhan_salon.py / wakhan_app.py unchanged (checked). Backs up first, rolls back on any failure.
# Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
MOD_OK="71175a4ba26ca9c5"     # wakhan_salonorder.py from salonord-0022
SHOP_OK="1483b9e5496c02a8"
SALON_SHA=eb8709f0ff94083b
APP_SHA=98a4d336d5d8912f
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salonord23-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha wakhan_salonorder.py)" = "$MOD_OK" ] || { say "STOP: wakhan_salonorder.py is not the salonord-0022 version (nothing changed)"; finish 1; }
[ "$(sha wakhan_shop.py)" = "$SHOP_OK" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha wakhan_salon.py)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
say "before: salonord-0022"
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_salonorder.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
OUT=$( cd "$TMP" && PYTHONPATH="$TMP:$A" timeout 90 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^RULES_' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '^RULES_OK' || { say "STOP: rules test: $CHK (nothing changed)"; finish 1; }
say "rules test (fake data): $CHK"
mkdir -p "$BK" && cp -a wakhan_salonorder.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_salonorder.py" "$A/"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
OWNER=$(stat -c '%U:%G' "$A/wakhan_salonorder.py")
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_salonorder.py" "$A/wakhan_salonorder.py" || rollback "copy"
"$PY" -m py_compile "$A/wakhan_salonorder.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salonorder" ) || rollback "import"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null)
GL=$(echo "$LOG" | grep -o 'wakhan salon order: rules, timeouts, voice gains and log (gate [^)]*)' | tail -1)
[ -n "$GL" ] || rollback "order module not loaded (log: $(echo "$LOG" | grep -o 'wakhan salon order: .*' | tail -1))"
echo "$GL" | grep -q "gate not found" && rollback "the hall chat check was not found"
for pair in "wakhan_salonlevel.py|wakhan salon level: levels 1-15" "wakhan_homewhere.py|wakhan home where:" "wakhan_seatcap.py|wakhan seat cap:"; do
  f=${pair%%|*}; m=${pair#*|}; [ -e "$A/$f" ] || continue
  [ "$(echo "$LOG" | grep -c "$m" || true)" -ge 1 ] || rollback "an earlier module is not loaded any more ($m)"; done
GN=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/app/salon/order/gain"); case "$GN" in 404|5*|000) rollback "order/gain answers $GN";; esac
OR=$(code "http://127.0.0.1:10010/api/app/salon/order?code=x"); case "$OR" in 404|5*|000) rollback "salon/order answers $OR";; esac
VH=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/v70/hall"); case "$VH" in 404|5*|000) rollback "room chat answers $VH";; esac
say "service active · store/mine $BEFORE · order/gain $GN (needs sign-in) · salon/order $OR · room chat $VH · $GL"
say "wakhan_salon.py unchanged: $([ "$(sha "$A/wakhan_salon.py")" = "$SALON_SHA" ] && echo yes || echo NO) · wakhan_app.py unchanged: $([ "$(sha "$A/wakhan_app.py")" = "$APP_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — voice for everyone installed${N}"
finish 0
