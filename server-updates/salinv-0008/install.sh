#!/usr/bin/env bash
# WAKHAN — «چه کسی مرا به سالون دعوت کند», server part (2026-12-11).
# Changes: wakhan_shop.py (new version, hooks it), wakhan_salinv.py (new), table wkp_salon_inv (new).
# wakhan_salon.py and native_chat.py are NOT changed: their checksums are compared before and after.
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=da214a1db17082cc
CHAT_SHA=8a9662969a0c80cf
SALON_SHA=eb8709f0ff94083b
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/salinv8-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_salinv.py ] && { say "STOP: wakhan_salinv.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_salon.py | cut -c1-16)" = "$SALON_SHA" ] || { say "STOP: wakhan_salon.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum native_chat.py | cut -c1-16)" = "$CHAT_SHA" ] || { say "STOP: native_chat.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_salinv.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_salinv.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_salinv.py" "$A/wakhan_salinv.py" || rollback "copy salinv"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_salinv.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_salinv.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_salinv" ) || rollback "import"
# the rules on a throw-away aiohttp app with a stand-in salon built like the real one (no real data, no real salon)
OUT=$( cd "$A" && PYTHONPATH="$A" timeout 60 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^{"hooked"' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '"hooked": true, "set_none": "none", "list": \[2\], "invite_closed": \[403, "privacy"\], "invite_open": 200, "kick_untouched": 3, "invite_reopened": 200, "bad": 403, "inserted": \[2, 3\]' || rollback "rules test: $CHK"
say "rules test: $CHK"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
RR=$(code "http://127.0.0.1:10010/api/app/me/receipts"); case "$RR" in 404|5*|000) rollback "me/receipts answers $RR";; esac
SV=$(code "http://127.0.0.1:10010/api/app/me/salon_invites"); case "$SV" in 404|5*|000) rollback "me/salon_invites answers $SV";; esac
IV=$(code "http://127.0.0.1:10010/api/app/salon/invite?code=x"); case "$IV" in 404|5*|000) rollback "salon/invite answers $IV";; esac
S=$(code "http://127.0.0.1:10010/api/app/me/stats?range=7"); case "$S" in 404|5*|000) rollback "me/stats answers $S";; esac
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
P=$(code "http://127.0.0.1:10010/api/app/preferences"); case "$P" in 404|5*|000) rollback "preferences answers $P";; esac
say "service active · store/mine $BEFORE · me/quiet $Q · me/receipts $RR · me/salon_invites $SV · salon/invite $IV · me/stats $S · store/bgv $B · preferences $P"
sleep 3
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon invites: «nobody» is kept" || true)
say "salon invites follow the setting: $([ "$HK" -ge 1 ] && echo yes || echo 'not seen in log')"
RK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan receipts: private-chat read ticks" || true)
say "read ticks still follow their switch: $([ "$RK" -ge 1 ] && echo yes || echo 'not seen in log')"
say "native_chat.py unchanged: $([ "$(sha256sum "$A/native_chat.py" | cut -c1-16)" = "$CHAT_SHA" ] && echo yes || echo NO) · wakhan_salon.py unchanged: $([ "$(sha256sum "$A/wakhan_salon.py" | cut -c1-16)" = "$SALON_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — salon invite setting installed${N}"
finish 0
