#!/usr/bin/env bash
# WAKHAN — let the app show its own YouTube player page (/wk/yt) again.
# Cause: wakhan_security.py puts "X-Frame-Options: DENY" on every answer, also on /wk/yt, which the app shows in a frame,
# so no video or song from YouTube can start (music tab and rooms). /wk/yt is a public player page with no account data.
# Change: one line in wakhan_security.py; every other page keeps DENY. No database, .env, VPN, Xray or afghan-guard change.
# Backs up first, rolls back by itself on any failure.
set -u
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
L=${WK_L:-http://127.0.0.1:10010}
PUB=${WK_PUB:-https://music.kabulcafe.uk}
F=wakhan_security.py
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
BK=${WK_BK:-/opt/wakhan-backups}/ytframe41-$(date +%Y%m%d-%H%M%S)
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; exit "$1"; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$1"; }
xfo(){ curl -s -o /dev/null -D - -m 15 "$1" | tr -d '\r' | awk -F': ' 'tolower($1)=="x-frame-options"{v=$2} END{print v?v:"none"}'; }
cd "$A" || { say "FAIL: app folder missing"; finish 1; }
[ -f "$F" ] || { say "STOP: $F not found (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
[ -x "$PY" ] || { say "FAIL: service python not found (nothing changed)"; finish 1; }
C0=$(code "$L/wk/yt"); X0=$(xfo "$L/wk/yt"); M0=$(code "$L/api/me")
say "before: /wk/yt $C0, frame rule: $X0, api/me $M0, $F $(sha $F)"
[ "$C0" = 200 ] || { say "STOP: /wk/yt does not answer 200 (nothing changed)"; finish 1; }
[ "$X0" = none ] && { say "STOP: the server does not send the block itself; it is added in front of it (nothing changed)"; finish 1; }
mkdir -p "$BK" && cp -a "$F" "$BK/" || { say "FAIL: backup (nothing changed)"; finish 1; }
say "backup: $BK"
rollback(){ say "${R}ROLLBACK: $1${N}"; cp -a "$BK/$F" "$A/$F"; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), api/me $(code "$L/api/me")"; finish 1; }
"$PY" - "$A/$F" <<'PYEOF'
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
old = "    response.headers.setdefault('X-Frame-Options', 'DENY')\n"
new = "    if req.path != '/wk/yt':  # the app shows this public player page in a frame\n        response.headers.setdefault('X-Frame-Options', 'DENY')\n"
if s.count(old) != 1 or new in s:
    sys.exit(3)
with open(p, 'w', encoding='utf-8') as f:
    f.write(s.replace(old, new))
PYEOF
[ $? = 0 ] || { cp -a "$BK/$F" "$A/$F"; say "STOP: $F is not the expected version (nothing changed)"; finish 1; }
"$PY" -m py_compile "$F" || { cp -a "$BK/$F" "$A/$F"; say "STOP: compile failed (file restored, no restart)"; finish 1; }
systemctl restart "$SVC"; ok=0
for i in $(seq 1 25); do sleep 1; [ "$(code "$L/api/me")" = "$M0" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "api/me changed"
[ "$(code "$L/wk/yt")" = 200 ] || rollback "/wk/yt does not answer 200"
[ "$(xfo "$L/wk/yt")" = none ] || rollback "/wk/yt is still blocked"
[ "$(xfo "$L/")" = DENY ] || rollback "the home page lost its protection"
sleep 2
say "after: /wk/yt 200, frame rule: none; home page: DENY; api/me $M0; $F $(sha $F)"
P=$(xfo "$PUB/wk/yt"); say "from the internet: /wk/yt frame rule: $P"
[ "$P" = none ] || say "NOTE: the public address still adds a block; send this text back"
say "${G}DONE — YouTube player page can open inside the app${N}"
finish 0
