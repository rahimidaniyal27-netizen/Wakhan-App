#!/usr/bin/env bash
# WAKHAN — «خوانده شد» switch for private chats, server part (2026-12-11; owner allowed it to sit on top of native_chat.py).
# Changes: wakhan_shop.py (new version, hooks the switch), wakhan_readr.py (new), table wkr_receipts (new).
# native_chat.py itself is NOT changed: its checksum is compared before and after.
# Backs up first and rolls back on any failure.  Does not touch VPN, Xray or afghan-guard.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
SHOP_SHA=965ba6f490ce6f3d
CHAT_SHA=8a9662969a0c80cf
BASE="$1"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/readr7-$TS; TMP=$(mktemp -d)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@"; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ "$(sha256sum wakhan_shop.py | cut -c1-16)" = "$SHOP_SHA" ] || { say "STOP: wakhan_shop.py is not the expected version (nothing changed)"; finish 1; }
[ -e wakhan_readr.py ] && { say "STOP: wakhan_readr.py already exists (nothing changed)"; finish 1; }
[ "$(sha256sum native_chat.py | cut -c1-16)" = "$CHAT_SHA" ] || { say "STOP: native_chat.py is not the expected version (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
for f in wakhan_shop.py wakhan_readr.py SHA256SUMS; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "FAIL: download $f (nothing changed)"; finish 1; }; done
( cd "$TMP" && sha256sum -c SHA256SUMS --quiet ) || { say "FAIL: checksum mismatch (nothing changed)"; finish 1; }
say "download + checksums OK"
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
BEFORE=$(code "http://127.0.0.1:10010/api/app/store/mine")
say "backup: $BK   (store/mine before: $BEFORE)"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/wakhan_shop.py" "$A/"; rm -f "$A/wakhan_readr.py"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), store/mine $(code http://127.0.0.1:10010/api/app/store/mine)"; finish 1; }
install -m 644 "$TMP/wakhan_shop.py" "$A/wakhan_shop.py" || rollback "copy shop"
install -m 644 "$TMP/wakhan_readr.py" "$A/wakhan_readr.py" || rollback "copy readr"
chown --reference="$BK/wakhan_shop.py" "$A/wakhan_shop.py" "$A/wakhan_readr.py" 2>/dev/null
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_readr.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_readr" ) || rollback "import"
# the rules on a throw-away database (not the real one) and a stand-in chat: dm read → delivered when either side is off
CHK=$( cd "$A" && "$PY" - <<'PYX' 2>&1 | tail -1
import asyncio, sqlite3, json
import wakhan_readr as R
class Chat:
    def status(self, c, row): return 'read'
chat = Chat()
class S: pass
s = S(); s.db = sqlite3.connect(':memory:'); s.n = {'WM_CHAT2': chat}
class Ro:
    def add_get(self, *a): pass
    add_post = add_get
class Ap(dict): router = Ro(); on_startup = []
class Rq:
    def __init__(self, m, b=None): self.method, self.b = m, b
    def clone(self, **k): return self
    async def json(self): return self.b
r = R.ReadReceipts(s); r.init(); r.routes(Ap(), lambda f: f)
run = asyncio.run
dm = lambda me, peer: chat.status({'kind': 'dm', 'uid': me, 'id': peer}, None)
both_on = dm(1, 2)
run(r.api(Rq('POST', {'on': False}), 2))
reader_off = dm(1, 2); sender_side = dm(2, 1)
group = chat.status({'kind': 'group', 'uid': 1, 'id': 9}, None)
run(r.api(Rq('POST', {'on': True}), 2)); back = dm(1, 2)
bad = 0
for b in ({'on': 1}, {'x': True}, {}):
    try: run(r.api(Rq('POST', b), 3))
    except Exception: bad += 1
print(json.dumps({'both_on': both_on, 'reader_off': reader_off, 'sender_side': sender_side, 'group': group, 'back_on': back, 'bad_rejected': bad, 'hooked': r.hooked}))
PYX
)
echo "$CHK" | grep -q '"both_on": "read", "reader_off": "delivered", "sender_side": "delivered", "group": "read", "back_on": "read", "bad_rejected": 3, "hooked": true' || rollback "rules test: $CHK"
say "rules test: $CHK"
systemctl restart "$SVC"; ok=0
for i in $(seq 1 20); do sleep 1; [ "$(code http://127.0.0.1:10010/api/app/store/mine)" = "$BEFORE" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "store/mine changed"
Q=$(code "http://127.0.0.1:10010/api/app/me/quiet"); case "$Q" in 404|5*|000) rollback "me/quiet answers $Q";; esac
RR=$(code "http://127.0.0.1:10010/api/app/me/receipts"); case "$RR" in 404|5*|000) rollback "me/receipts answers $RR";; esac
S=$(code "http://127.0.0.1:10010/api/app/me/stats?range=7"); case "$S" in 404|5*|000) rollback "me/stats answers $S";; esac
B=$(code "http://127.0.0.1:10010/api/app/store/bgv"); case "$B" in 404|5*|000) rollback "store/bgv answers $B";; esac
P=$(code "http://127.0.0.1:10010/api/app/preferences"); case "$P" in 404|5*|000) rollback "preferences answers $P";; esac
say "service active · store/mine $BEFORE · me/quiet $Q · me/receipts $RR · me/stats $S · store/bgv $B · preferences $P"
sleep 3
HK=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null | grep -c "wakhan receipts: private-chat read ticks" || true)
say "chat read ticks follow the switch: $([ "$HK" -ge 1 ] && echo yes || echo 'not seen in log')"
say "native_chat.py unchanged: $([ "$(sha256sum "$A/native_chat.py" | cut -c1-16)" = "$CHAT_SHA" ] && echo yes || echo NO)"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback\|error" || true)
say "log errors in the last 40 s: $ERR"
say "${G}DONE — «خوانده شد» server part installed${N}"
finish 0
