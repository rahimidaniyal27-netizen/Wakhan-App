#!/usr/bin/env bash
# Wakhan Music 0.7 — original-quality audio/video in voice chats:
# py-tgcalls 4 / NTgCalls 4 (already installed in $APP/venv4 by try4.sh) send YouTube's Opus and the
# video WITHOUT re-encoding. Switches the service to venv4 through a systemd drop-in.
# Backup: old release dir + old venv stay untouched. Any failure -> automatic rollback.
set -uo pipefail
APP=/opt/wakhan-musicbot
SVC=wakhan-musicbot
COMMIT=34e07721727b03462fb92834d879e0146b40de33
SHA=d1edf62049ca75522773797c6a025122b53428ba8b80d9d1149f3984bd698461
URL="https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$COMMIT/musicbot-core.tgz"
NEW="$APP/releases/core-${COMMIT:0:8}"
LOG="$APP/logs/musicbot.log"
V4="$APP/venv4"
DROP="/etc/systemd/system/$SVC.service.d"
CONF="$DROP/20-venv4.conf"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=(); say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }
cd "$APP" || { say "FAIL no app dir"; exit 1; }
[ -L "$APP/current" ] || { say "FAIL current is not a symlink"; exit 1; }
[ -x "$V4/bin/python" ] || { say "FAIL venv4 missing (run try4 first)"; exit 1; }
OLD=$(readlink -f "$APP/current")
say "old=$(basename "$OLD") v4=$("$V4/bin/python" -c 'import pytgcalls;print(pytgcalls.__version__)' 2>&1 | tail -1)"

# 1) download + verify
TMP=$(mktemp -d)
curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/b.tgz" "$URL" || { say "FAIL download"; rm -rf "$TMP"; exit 1; }
echo "$SHA  $TMP/b.tgz" | sha256sum -c --quiet - || { say "FAIL sha256"; rm -rf "$TMP"; exit 1; }
if [ "$NEW" != "$OLD" ]; then
  rm -rf "$NEW.tmp" && mkdir -p "$NEW.tmp" && tar xzf "$TMP/b.tgz" -C "$NEW.tmp" || { say "FAIL unpack"; rm -rf "$NEW.tmp" "$TMP"; exit 1; }
  chown -R --reference="$OLD" "$NEW.tmp"; rm -rf "$NEW" && mv "$NEW.tmp" "$NEW"
fi
rm -rf "$TMP"; say "bundle=OK"

# 2) preflight in venv4 (nothing switched yet): imports + passthrough decision on a cached file
A=$(ls -t "$APP"/cache/media/*.webm 2>/dev/null | head -1)
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 120 "$V4/bin/python" -u - "$A" <<'PY' 2>&1 | grep -v '^WARNING' | tail -8
import asyncio, sys
import app.main  # noqa: F401  whole app imports under py-tgcalls 4
from app.core import player as P
print("PF v4mode=", P._V4)
a = sys.argv[1]
async def go():
    if not a:
        print("PF nofile"); return
    for label, m, seek in (("plain", None, 0), ("seek", None, 30), ("quiet", {"input_i": -30, "input_tp": -12}, 0)):
        s = P.Player._build_stream_v4(None, a, None, measured=m, seek=seek)
        await s.check_stream()
        mic = s.microphone
        print(f"PF {label}: {mic.media_source.name} {mic.format.name}")
asyncio.run(go())
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "PF v4mode= True" <<< "$PF" || ! grep -q "PF plain: FILE" <<< "$PF"; then
  say "${R}PREFLIGHT_FAIL — nothing changed, old version still running${N}"
  [ "$NEW" != "$OLD" ] && rm -rf "$NEW"
  exit 1
fi

# 3) switch release + venv (drop-in), restart, watch the log; any problem -> full rollback
EXEC=$(systemctl cat "$SVC" 2>/dev/null | grep -m1 '^ExecStart=' | sed 's/^ExecStart=//')
case "$EXEC" in *\\) say "FAIL ExecStart continuation"; [ "$NEW" != "$OLD" ] && rm -rf "$NEW"; exit 1;; *"$APP/venv/bin/python"*) ;; *) say "FAIL unexpected ExecStart"; [ "$NEW" != "$OLD" ] && rm -rf "$NEW"; exit 1;; esac
NEWEXEC=${EXEC//$APP\/venv\/bin\/python/$V4\/bin\/python}
HAD_CONF=0; [ -f "$CONF" ] && HAD_CONF=1 && cp -a "$CONF" "$CONF.bak"
mkdir -p "$DROP"
printf '[Service]\nExecStart=\nExecStart=%s\n' "$NEWEXEC" > "$CONF"
systemctl daemon-reload
SZ=$(stat -c %s "$LOG" 2>/dev/null || echo 0)
ln -sfn "$NEW" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
[ "$(readlink -f "$APP/current")" = "$NEW" ] || say "WARN switch check"
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  if tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -q " started"; then ok=1; break; fi
  systemctl is-active --quiet "$SVC" || break
done
sleep 4
systemctl show -p ExecStart "$SVC" | grep -q "venv4/bin/python" || { say "WARN service not on venv4"; ok=0; }
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC"; then
  say "${G}UPDATE_OK 0.7 (core-${COMMIT:0:8}, py-tgcalls 4 passthrough)${N}"
  say "errors_after_start=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
  rm -f "$CONF.bak"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -E 'ERROR|Error|Traceback' | tail -3 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160)
  if [ $HAD_CONF = 1 ]; then mv -f "$CONF.bak" "$CONF"; else rm -f "$CONF"; fi
  systemctl daemon-reload
  ln -sfn "$OLD" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
  systemctl restart "$SVC"; sleep 6
  say "rollback=$(systemctl is-active "$SVC") -> $(basename "$(readlink -f "$APP/current")") venv=old"
  exit 1
fi
