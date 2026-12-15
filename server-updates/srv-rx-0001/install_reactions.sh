#!/usr/bin/env bash
# WAKHAN — voice-room reactions seen by everyone (srv-rx-0001), v2 after server-guard review.
# New module wakhan_reactions.py + ONE 5-line loader block in wakhan_shop.py (same style as the other modules).
# Protected files, VPN, Xray and afghan-guard are not touched. No .env keys, no DB writes.
# Backs up first, rolls back automatically on any failure. Run as root:  bash install_reactions.sh
set -Eeuo pipefail
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
PORT=10010
PIN="5924306207f479d016df45be0274edf9a707d90b"                                   # full 40-char commit sha, filled in before the owner sees the script
MOD_SHA256="71fbd6cdb210e5a93f08fb0e8584f3156e7e3e98a7eed24f09b6f32516bf058a"
URL="https://raw.githubusercontent.com/rahimidaniyal27-netizen/wakhan-app/$PIN/server-updates/srv-rx-0001/wakhan_reactions.py"
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/srvrx1-$TS; TMP=$(mktemp -d)
MAINPID=$$
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@" || true; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16 || true; }
PROT="wakhan_community_v70.py native_chat.py wakhan_salon.py wakhan_archive.py wakhan_control.py"

# before the backup exists: any failure only stops, nothing was changed
trap 'say "STOP: unexpected error at line $LINENO (nothing changed)"; finish 1' ERR
trap 'say "STOP: interrupted (nothing changed)"; finish 1' INT TERM HUP

[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { say "STOP: commit pin not set in this script (nothing changed)"; finish 1; }
cd "$A" 2>/dev/null || { say "STOP: app folder missing (nothing changed)"; finish 1; }
[ -f wakhan_shop.py ] || { say "STOP: wakhan_shop.py missing (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" 2>/dev/null | grep -o '/[^ ;]*python[0-9.]*' | head -1 || true)
[ -n "$PY" ] && [ -x "$PY" ] || { say "STOP: service python not found (nothing changed)"; finish 1; }
case "$PY" in
  "$A"/*|*/venv/*|*/.venv/*|*/venvs/*|*/virtualenv/*) say "python: $PY (venv/app folder, OK)";;
  *) say "STOP: service python is $PY — not inside the app folder or a venv; refusing to run (nothing changed)"; finish 1;;
esac

# 1. download (plain https, no auth header) + sha256 check
curl -fsSL -m 60 "$URL" -o "$TMP/wakhan_reactions.py" || { say "STOP: download failed (nothing changed)"; finish 1; }
[ "$(sha256sum "$TMP/wakhan_reactions.py" | cut -d' ' -f1)" = "$MOD_SHA256" ] || { say "STOP: sha256 mismatch (nothing changed)"; finish 1; }
"$PY" -m py_compile "$TMP/wakhan_reactions.py" || { say "STOP: module does not compile (nothing changed)"; finish 1; }
say "download + sha256 OK"

# 2. baseline: service must be healthy before we touch anything
BEFORE=$(code "http://127.0.0.1:$PORT/health")
[ "$BEFORE" = 200 ] || { say "STOP: health before = $BEFORE (nothing changed)"; finish 1; }
ANCH='        if self.library:
            self.library.routes(app, h)'
HOOKED=0
if grep -q 'wakhan_reactions' wakhan_shop.py; then HOOKED=1; else
  CNT=$("$PY" -I -c 'import sys;print(open(sys.argv[1]).read().count(sys.argv[2]))' wakhan_shop.py "$ANCH")
  [ "$CNT" = 1 ] || { say "STOP: loader anchor found $CNT times in wakhan_shop.py (nothing changed)"; finish 1; }
fi
declare -A PS; for f in $PROT; do PS[$f]=$(sha "$f"); done

prot_check(){ local s=yes f; for f in $PROT; do [ -e "$f" ] || continue; [ "$(sha "$A/$f")" = "${PS[$f]}" ] || s=NO; done; echo "$s"; }

# 3. backup
mkdir -p "$BK" && cp -a wakhan_shop.py "$BK/" || { say "STOP: backup failed (nothing changed)"; finish 1; }
HAD=0
if [ -e wakhan_reactions.py ]; then HAD=1; cp -a wakhan_reactions.py "$BK/" || { say "STOP: backup failed (nothing changed)"; finish 1; }; fi
say "backup: $BK   (health before: $BEFORE)"

rollback(){
  # from here on a failure must never skip the restore, and the trap must not recurse
  trap - ERR
  trap '' INT TERM HUP      # a second Ctrl-C must not stop a rollback half-way
  set +e
  if [ "$BASHPID" != "$MAINPID" ]; then exit 1; fi        # inside a $( ) subshell: let the main shell roll back
  say "${R}ROLLBACK: $1${N}"
  cp -a "$BK/wakhan_shop.py" "$A/wakhan_shop.py" || say "WARN: could not restore wakhan_shop.py from $BK"
  if [ $HAD = 1 ]; then cp -a "$BK/wakhan_reactions.py" "$A/" || say "WARN: could not restore wakhan_reactions.py from $BK"
  else rm -f "$A/wakhan_reactions.py"; fi
  rm -f "$A"/__pycache__/wakhan_reactions.* 2>/dev/null
  systemctl restart "$SVC"; sleep 6
  local act hc; act=$(systemctl is-active "$SVC" 2>/dev/null); hc=$(code "http://127.0.0.1:$PORT/health")
  say "after rollback: service ${act:-unknown}, health $hc, protected files unchanged: $(prot_check)"
  if [ "$act" != active ]; then say "ری‌استارت ناموفق بود؛ اجرا کن: systemctl status wakhan-app"; fi
  finish 1; }
trap 'rollback "error line $LINENO"' ERR
trap 'rollback "interrupted"' INT TERM HUP

# 4. install: module + one loader block
OWNER=$(stat -c '%U:%G' "$A/wakhan_shop.py")
install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/wakhan_reactions.py" "$A/wakhan_reactions.py" || rollback "copy module"
if [ $HOOKED = 0 ]; then
  "$PY" -I - "$A/wakhan_shop.py" "$ANCH" <<'PYEOF' || rollback "patch loader"
import os, sys
p, anchor = sys.argv[1], sys.argv[2]
s = open(p, encoding='utf-8').read()
if s.count(anchor) != 1:
    sys.exit(1)
block = anchor + """
        try:                                                # voice-room reactions seen by everyone (srv-rx, its own module)
            import wakhan_reactions; wakhan_reactions.hook(self, app, h)
        except Exception as e:
            print('wakhan reactions: not loaded (%s)' % type(e).__name__, flush=True)"""
tmp = p + '.new'
open(tmp, 'w', encoding='utf-8').write(s.replace(anchor, block))
os.chmod(tmp, os.stat(p).st_mode & 0o777)
os.replace(tmp, p)
PYEOF
  chown "${OWNER%%:*}:${OWNER##*:}" "$A/wakhan_shop.py" || rollback "chown"
fi
"$PY" -m py_compile "$A/wakhan_shop.py" "$A/wakhan_reactions.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_shop, wakhan_reactions" ) >/dev/null 2>&1 || rollback "import"

# 5. restart + health check (port $PORT)
systemctl restart "$SVC" || rollback "restart failed"
ok=0
for i in $(seq 1 25); do sleep 1; if [ "$(code "http://127.0.0.1:$PORT/health")" = 200 ]; then ok=1; break; fi; done
[ "$(systemctl is-active "$SVC" || true)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "health did not come back"
sleep 4
LOG=$(journalctl -u "$SVC" --since "-60 sec" --no-pager 2>/dev/null || true)
grep -q 'wakhan reactions: salon react + since' <<<"$LOG" || rollback "reactions module not loaded"
if grep -q 'wakhan reactions: not loaded' <<<"$LOG"; then rollback "reactions module reported an error"; fi
# routes exist and need sign-in (404 = not registered, 5xx/000 = broken)
P1=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/salon/react")
P2=$(code "http://127.0.0.1:$PORT/api/app/salon/react/since?code=x")
for c in "$P1" "$P2"; do case "$c" in 401|403) ;; *) rollback "react route answers $c (expected 401/403 without sign-in)";; esac; done
# other modules still there
for m in "wakhan salon level" "wakhan seat cap" "wakhan ctlx"; do
  grep -q "$m" <<<"$LOG" || rollback "an earlier module is not loaded any more ($m)"; done
SL=$(code "http://127.0.0.1:$PORT/api/app/salon/level?code=x"); case "$SL" in 404|5*|000) rollback "salon/level answers $SL";; esac
SAME=$(prot_check)
[ "$SAME" = yes ] || rollback "a protected file changed"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback" || true)
trap - ERR INT TERM HUP
say "service active · health $(code "http://127.0.0.1:$PORT/health") · react POST $P1 · react/since GET $P2 (both need sign-in) · salon/level $SL"
say "protected files unchanged: $SAME · tracebacks in last 40 s: $ERR"
say "backup kept at: $BK"
say "${G}DONE — reactions: POST /api/app/salon/react, GET /api/app/salon/react/since${N}"
finish 0
