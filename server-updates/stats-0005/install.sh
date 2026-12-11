#!/usr/bin/env bash
# WAKHAN — «آمار و فعالیت», server part (2026-12-11).  Each person sees only their own numbers.
# Changes: wakhan_shop.py (new version, hooks the stats), wakhan_stats.py (new), table wkst_time (new, salon minutes).
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=38630b429fb7c53b
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/stats5-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_stats.py ] && { say "STOP: wakhan_stats.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_stats.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_stats.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_stats.py" "$A/wakhan_stats.py" || rollback "copy stats"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_stats.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_stats.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_stats" ) || rollback "import"
# the stats of one real account, read only, numbers only (no names), before the service restarts
CHK=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import asyncio, sqlite3, json
import wakhan_stats as W
db = sqlite3.connect('file:data/music.db?mode=ro', uri=True)
class Sh: pass
s = Sh(); s.db = db
st = W.Stats(s)
u = db.execute('SELECT uid, COUNT(*) FROM wme_days GROUP BY uid ORDER BY 2 DESC LIMIT 1').fetchone()
class Rq:
    query = {'range': '30'}
o = asyncio.run(st.api_stats(Rq(), u[0])) if u else {}
print(json.dumps({'streak': o.get('streak'), 'now': o.get('now'), 'chart_days': len(o.get('chart') or []), 'src': o.get('src'), 'rec': sorted((o.get('rec') or {}).keys())}))
PYX
)
echo "$CHK" | grep -q '"streak"' || rollback "stats test: $CHK"
say "stats test (most active account, 30 days): $CHK"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
S=$(code "http://127.0.0.1:10010/api/app/me/stats?range=7"); case "$S" in 404|5*|000) rollback "me/stats answers $S";; esac
T=$(code -X POST "http://127.0.0.1:10010/api/app/me/stats/beat"); case "$T" in 404|5*|000) rollback "stats/beat answers $T";; esac
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
say "service active · store/mine $BEFORE · me/stats $S · stats/beat $T · store/bgv $B"
sleep 3; ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — stats server part installed${N}"
finish 0
