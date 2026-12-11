#!/usr/bin/env bash
# WAKHAN — «یک نسخه از داده‌هایم» (export my own data), server part (2026-12-11).
# Changes: wakhan_shop.py (new version, hooks it), wakhan_export.py (new). No new table.
# Only the person's own rows; never keys, session ids, PINs or payment proofs. wakhan_app.py / wakhan_signin.py unchanged (checked).
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=af2309fb9a21f741
APP_SHA=98a4d336d5d8912f
SIGN_SHA=082b8d7062871587
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/export10-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_export.py ] && { say "STOP: wakhan_export.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_app.py | cut -c1-16)" = "$APP_SHA" ] || { say "STOP: wakhan_app.py is not the expected version (nothing changed)"; finish 1; }
[ "$(sha256sum wakhan_signin.py | cut -c1-16)" = "$SIGN_SHA" ] || { say "STOP: wakhan_signin.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_export.py rules_test.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_export.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_export.py" "$A/wakhan_export.py" || rollback "copy export"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_export.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_export.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_export" ) || rollback "import"
# the rules on a throw-away database (no real data): only the person's rows, no secret columns, one-time link
OUT=$( cd "$A" && PYTHONPATH="$A" timeout 60 "$PY" "$TMP/rules_test.py" 2>&1 )
CHK=$(echo "$OUT" | grep '^{"account"' | tail -1); [ -n "$CHK" ] || CHK=$(echo "$OUT" | tail -3 | tr '\n' ' ' | cut -c1-400)
echo "$CHK" | grep -q '"account": \["me", true, false\], "sessions_no_sid": true, "only_me": true, "friends_both_sides": 2, "pin_never": true, "privacy_json": {"friends": "none"}, "unknown_tables_skipped": true, "link": \[true, 32, true\], "rate": "wait", "single_use": \[true, true, false\]' || rollback "rules test: $CHK"
say "rules test: $CHK"
REAL=$( cd "$A" && PYTHONPATH="$A" "$PY" - <<'PYX' 2>&1 | tail -1
import sqlite3, json
import wakhan_export as X
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
class S: pass
s = S(); s.db = db
u = db.execute('SELECT uid, COUNT(*) FROM wme_days GROUP BY uid ORDER BY 2 DESC LIMIT 1').fetchone()
raw = X.Export(s).build(u[0]) if u else b'{}'
d = json.loads(raw)
print(json.dumps({'bytes': len(raw), 'sections': {k: len(v) for k, v in d.items() if isinstance(v, dict) and k != 'account'}, 'no_sid': 'wka1.' not in raw.decode()}))
PYX
)
echo "$REAL" | grep -q '"no_sid": true' || rollback "real export test: $REAL"
say "real export (most active account, read only, sizes only): $REAL"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
RR=$(code "http://127.0.0.1:10010/api/app/me/receipts"); case "$RR" in 404|5*|000) rollback "me/receipts answers $RR";; esac
SV=$(code "http://127.0.0.1:10010/api/app/me/salon_invites"); case "$SV" in 404|5*|000) rollback "me/salon_invites answers $SV";; esac
LG=$(code "http://127.0.0.1:10010/api/app/me/logins"); case "$LG" in 404|5*|000) rollback "me/logins answers $LG";; esac
XP=$(code -X POST "http://127.0.0.1:10010/api/app/me/export"); case "$XP" in 404|5*|000) rollback "me/export answers $XP";; esac
XF=$(code "http://127.0.0.1:10010/api/app/me/export/file?t=nothing"); [ "$XF" = 404 ] || rollback "export/file answers $XF (should be 404 without a link)"
EM=$(code -X POST -H "Content-Type: application/json" -d "{}" "http://127.0.0.1:10010/api/app/email/send"); case "$EM" in 404|5*|000) rollback "email/send answers $EM";; esac
IV=$(code "http://127.0.0.1:10010/api/app/salon/invite?code=x"); case "$IV" in 404|5*|000) rollback "salon/invite answers $IV";; esac
S=$(code "http://127.0.0.1:10010/api/app/me/stats?range=7"); case "$S" in 404|5*|000) rollback "me/stats answers $S";; esac
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
P=$(code "http://127.0.0.1:10010/api/app/preferences"); case "$P" in 404|5*|000) rollback "preferences answers $P";; esac
say "service active · store/mine $BEFORE · me/quiet $Q · me/receipts $RR · me/salon_invites $SV · me/logins $LG · me/export $XP · export without link $XF · email/send $EM · salon/invite $IV · me/stats $S · store/bgv $B · preferences $P"
sleep 3
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan salon invites: «nobody» is kept" || true)
say "salon invites still follow their setting: $([ "$HK" -ge 1 ] && echo yes || echo 'not seen in log')"
RK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan receipts: private-chat read ticks" || true)
say "read ticks still follow their switch: $([ "$RK" -ge 1 ] && echo yes || echo 'not seen in log')"
say "wakhan_app.py unchanged: $([ "$(sha256sum "$A/wakhan_app.py" | cut -c1-16)" = "$APP_SHA" ] && echo yes || echo NO) · wakhan_signin.py unchanged: $([ "$(sha256sum "$A/wakhan_signin.py" | cut -c1-16)" = "$SIGN_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — «a copy of my data» (server part) installed${N}"
finish 0
