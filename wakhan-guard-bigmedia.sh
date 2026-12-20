#!/usr/bin/env bash
# WAKHAN Guard — step 1B: switch @WakhanGuardBot to the LOCAL Bot API server (127.0.0.1:8081, built in step 1A)
# and check videos/files up to 400 MB (before: anything over 20 MB was skipped). Long videos are sampled by
# jumping to each time point instead of decoding the whole file.
# Order: preflight in a staging copy -> backup -> stop bot -> log the bot out of Telegram's cloud server
# (required by Telegram before using a local server) -> start bot on the local server -> verify.
# Downtime: about 15 seconds. If the new start fails, the old files come back; Telegram then lets the bot
# back onto its cloud server only after 10 minutes, so in that rare case the bot returns by itself within ~10 min.
# The bot token is read from the bot's own .env and never printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=6d8ccf382bdda8f9488e65803209963ec4077fd7
SHA_PATCH=8050d785677e3bad963bd78a9969cce2182d5b9198bb6010a1763b8fb29ce7ae
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py")
systemctl is-active --quiet telegram-bot-api || { say "FAIL local Bot API server is not running (run step 1A first)"; exit 1; }
LOCAL=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8081/); [ "${LOCAL:-000}" != 000 ] || { say "FAIL local Bot API not answering"; exit 1; }
"$PY" -c "from aiogram.client.telegram import TelegramAPIServer; TelegramAPIServer.from_base('http://127.0.0.1:8081', is_local=True)" 2>/dev/null \
  || { say "FAIL this aiogram cannot use a local server"; exit 1; }
say "host=$(hostname) bot=$(systemctl is-active $SVC) local_api=$LOCAL"

TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_bigmedia.py" "$RAW/$CODE_COMMIT/guardap/patch_bigmedia.py" \
  && echo "$SHA_PATCH  $TMP/patch_bigmedia.py" | sha256sum -c --quiet - || { say "FAIL patch download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && ln -s "$APP/models" "$TMP/stage/models"
P=$(python3 "$TMP/patch_bigmedia.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^BIG_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already switched; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"

# preflight: compile with the bot's venv, and sample a 3-minute 720p video by seeking
PF=$(cd "$TMP/stage" && sudo -u "${OWN%%:*}" timeout 240 "$PY" - <<'PYF' 2>&1 | grep -E '^PF' | tail -6
import py_compile, subprocess, time, os, tempfile
for f in ("bot.py", "nsfw.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
d = tempfile.mkdtemp(); v = os.path.join(d, "long.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=25", "-t", "180", "-c:v", "libx264",
                "-preset", "ultrafast", v], check=True, timeout=180)
import nsfw
t = time.time(); tmp, files = nsfw._frames(v, 16)
print(f"PF long_video_frames={len(files)} {time.time()-t:.1f}s size={os.path.getsize(v)//1048576}MB")
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF long_video_frames=16" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

# switch
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-big-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/nsfw.py" "$BK/"
TOKEN=$(grep -E '^\s*BOT_TOKEN\s*=' "$APP/.env" | head -1 | cut -d= -f2- | tr -d '"'"'"' \r')
[ -n "$TOKEN" ] || { say "FAIL no BOT_TOKEN in .env"; rm -rf "$BK"; exit 1; }
systemctl stop "$SVC"
LO=$(curl -s --max-time 20 -X POST "https://api.telegram.org/bot$TOKEN/logOut" | python3 -c "import json,sys; d=json.load(sys.stdin); print('ok' if d.get('ok') else 'no:'+str(d.get('description',''))[:60])" 2>/dev/null)
say "cloud_logout=${LO:-fail}"
case "$LO" in ok|*"Logged out"*|*"not found"*|*"Unauthorized"*) ;; *) systemctl start "$SVC"; say "${R}FAIL cloud logout -> old bot started again, nothing changed${N}"; rm -rf "$BK"; exit 1;; esac
install -o "${OWN%%:*}" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
install -o "${OWN%%:*}" -g "${OWN##*:}" -m 644 "$TMP/stage/nsfw.py" "$APP/nsfw.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
ME=$(curl -s --max-time 10 "http://127.0.0.1:8081/bot$TOKEN/getMe" | python3 -c "import json,sys; d=json.load(sys.stdin); print('@'+d['result']['username'] if d.get('ok') else 'fail')" 2>/dev/null)
unset TOKEN
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "${ME:-fail}" != fail ]; then
  say "${G}BIG_OK — $ME now runs on the local Bot API; media up to 400 MB is checked${N} backup=$BK"
  say "tracebacks_since_start=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -c Traceback)"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok getMe=${ME:-fail})"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/nsfw.py" "$APP/"
  systemctl restart "$SVC"
  say "old code restored; Telegram lets the bot back on its cloud server about 10 minutes after the logout, then it works as before"
  exit 1
fi
