#!/usr/bin/env bash
# WAKHAN — «ساعت سکوت» و «توقف موقت» for phone notifications, server part (2026-12-11).
# Changes: wakhan_shop.py (new version, hooks quiet hours), wakhan_quiet.py (new), table wkq_quiet (new).
# Messages, friend requests and gifts still arrive in the app; only the phone push is held.
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=b027c8b60cd2c743
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/quiet6-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_quiet.py ] && { say "STOP: wakhan_quiet.py already exists (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_quiet.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_quiet.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_quiet.py" "$A/wakhan_quiet.py" || rollback "copy quiet"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_quiet.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_quiet.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_quiet" ) || rollback "import"
# the rules on a throw-away database (not the real one): night window, pause, resume, bad input
CHK=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import asyncio, sqlite3, json
from datetime import datetime
from zoneinfo import ZoneInfo
import wakhan_quiet as Q
sent = []
class P:
    async def send(self, uid, kind, sender, extra=''): sent.append(uid)
class Acc: push = P()
class S: pass
s = S(); s.db = sqlite3.connect(':memory:'); s.n = {'WM_APP': Acc()}
class Ro:
    def add_get(self, *a): pass
    add_post = add_get
class Ap(dict): router = Ro(); on_startup = []
class Rq:
    def __init__(self, m, b=None): self.method, self.b = m, b
    def clone(self, **k): return self
    async def json(self): return self.b
q = Q.Quiet(s); q.init(); q.routes(Ap(), lambda f: f)
r = asyncio.run
r(q.api_quiet(Rq('POST', {'on': True, 'from': '23:00', 'to': '08:00', 'tz': 'Europe/Berlin'}), 1))
z = ZoneInfo('Europe/Berlin')
night = [q.silent(1, datetime(2026, 12, 12, h, 30, tzinfo=z).timestamp()) for h in (22, 23, 3, 8)]
r(q.api_quiet(Rq('POST', {'pause': 3600}), 2)); r(Acc.push.send(2, 'dm', 1)); held = sent == []
r(q.api_quiet(Rq('POST', {'pause': 0}), 2)); r(Acc.push.send(2, 'dm', 1)); back = sent == [2]
bad = 0
for b in ({'on': 1}, {'from': '25:00'}, {'pause': -1}, {'x': 1}):
    try: r(q.api_quiet(Rq('POST', b), 3))
    except Exception: bad += 1
print(json.dumps({'night': night, 'pause_held': held, 'resume_sends': back, 'bad_rejected': bad, 'hooked': q.hooked}))
PYX
)
echo "$CHK" | grep -q '"night": \[false, true, true, false\], "pause_held": true, "resume_sends": true, "bad_rejected": 4, "hooked": true' || rollback "rules test: $CHK"
say "rules test: $CHK"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
S=$(code "http://127.0.0.1:10010/api/app/me/stats?range=7"); case "$S" in 404|5*|000) rollback "me/stats answers $S";; esac
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
P=$(code "http://127.0.0.1:10010/api/app/preferences"); case "$P" in 404|5*|000) rollback "preferences answers $P";; esac
say "service active · store/mine $BEFORE · me/quiet $Q · me/stats $S · store/bgv $B · preferences $P"
sleep 3
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan quiet: phone pushes follow quiet hours" || true)
say "push sender follows quiet hours: $([ "$HK" -ge 1 ] && echo yes || echo 'not seen in log')"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "phones registered for push: $("$PY" -c "import sqlite3;print(sqlite3.connect('file:$A/data/music.db?mode=ro',uri=True).execute('SELECT COUNT(*) FROM wka_push').fetchone()[0])" 2>/dev/null)"
say "${G}DONE — quiet hours server part installed${N}"
finish 0
