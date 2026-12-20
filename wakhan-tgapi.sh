#!/usr/bin/env bash
# WAKHAN Guard — step 1A: build and start a LOCAL Telegram Bot API server on this Oracle server
# (lets the guard bot download files up to 2 GB instead of 20 MB, so big videos can be checked too).
# This step does NOT switch the bot: @WakhanGuardBot keeps using Telegram's normal server until step 1B.
# Run the same command several times: 1st run starts the build in the background (~20-30 min),
# later runs show progress, and when the build is done they ask once for API ID / API HASH (typed only
# here on the server, never shown) and start the server on 127.0.0.1:8081 (not reachable from outside).
set -uo pipefail
trap '' HUP
TGAPI_COMMIT=5df614c91dab8662cfbb24a501ec89949fdcfebb       # tdlib/telegram-bot-api master, 2026-12-20
PREFIX=/opt/telegram-bot-api
SRC=/opt/telegram-bot-api-src
DATA=/var/lib/telegram-bot-api
ENVF=/etc/telegram-bot-api.env
LOGB=/var/log/wk-tgapi-build.log
RUNAS=ubuntu                                                  # the guard bot's own user (it must read the files)
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname)); run on afg-vpn-vcn"; exit 1; }
say "host=$(hostname) arch=$(uname -m) cores=$(nproc) ram_free=$(free -m | awk '/Mem:/{print $7}')MB disk_free=$(df -h / | awk 'NR==2{print $4}')"

BIN="$PREFIX/bin/telegram-bot-api"
# ---- A. build (background, survives SSH disconnects) -----------------------------------------------
if [ ! -x "$BIN" ]; then
  if systemctl is-active --quiet wk-tgapi-build 2>/dev/null; then
    say "BUILD_RUNNING $(grep -oE '\[ *[0-9]+%\]' "$LOGB" 2>/dev/null | tail -1) since $(systemctl show -p ActiveEnterTimestamp --value wk-tgapi-build | cut -c5-20)"
    say "run the same command again in a few minutes"
    exit 0
  fi
  if [ -f "$LOGB" ] && grep -qE "BUILD_FAILED" "$LOGB"; then
    say "${R}last build failed:${N}"; tail -n 6 "$LOGB" | cut -c1-150 | while IFS= read -r l; do say "  $l"; done
    say "starting a fresh build"
  fi
  export DEBIAN_FRONTEND=noninteractive
  apt-get -qq update >/dev/null 2>&1
  apt-get -y -qq install git make cmake g++ gperf zlib1g-dev libssl-dev >/dev/null 2>&1 || { say "FAIL apt install of build tools"; exit 1; }
  rm -rf "$SRC" && mkdir -p "$SRC"
  cat > /usr/local/sbin/wk-tgapi-build <<EOF
#!/usr/bin/env bash
set -eo pipefail
exec >"$LOGB" 2>&1
trap 'echo "BUILD_FAILED at line \$LINENO"' ERR
echo "build start \$(date -u)"
git clone --recursive https://github.com/tdlib/telegram-bot-api.git "$SRC/telegram-bot-api"
cd "$SRC/telegram-bot-api"
git checkout -q $TGAPI_COMMIT
[ "\$(git rev-parse HEAD)" = "$TGAPI_COMMIT" ] || { echo "BUILD_FAILED commit mismatch"; exit 1; }
git submodule update --init --recursive
mkdir -p build && cd build
cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX:PATH=$PREFIX .. || { echo BUILD_FAILED cmake; exit 1; }
cmake --build . --target install -j 3 || { echo BUILD_FAILED compile; exit 1; }
echo "BUILD_DONE \$(date -u)"
EOF
  chmod 755 /usr/local/sbin/wk-tgapi-build
  systemctl reset-failed wk-tgapi-build >/dev/null 2>&1 || true
  systemd-run --unit=wk-tgapi-build --description="build telegram-bot-api" -p Nice=15 -p IOSchedulingClass=idle \
    /usr/local/sbin/wk-tgapi-build >/dev/null 2>&1 || { say "FAIL could not start the build"; exit 1; }
  say "${G}BUILD_STARTED${N} (about 20-30 minutes, low priority: the bots keep working normally)"
  say "run the same command again later to see progress / finish"
  exit 0
fi
say "binary=OK $("$BIN" --version 2>/dev/null | head -1 | cut -c1-60)"

# ---- B. API ID / HASH (asked once, stored root-only) ---------------------------------------------------
HELPER_CFG=/home/ubuntu/wakhan/.profile_guard/config.json      # the guard's helper account already has them
if [ ! -s "$ENVF" ] && [ -f "$HELPER_CFG" ] && [ ! -L "$HELPER_CFG" ]; then
  umask 077
  python3 - "$HELPER_CFG" "$ENVF" <<'PY' && say "api_keys=taken from the helper account's settings (root-only file, not shown)"
import json, re, sys
d = json.load(open(sys.argv[1]))
aid, ah = str(d.get("api_id", "")).strip(), str(d.get("api_hash", "")).strip()
if not re.fullmatch(r"[0-9]{4,12}", aid) or not re.fullmatch(r"[0-9a-fA-F]{32}", ah):
    raise SystemExit(1)
open(sys.argv[2], "w").write(f"TELEGRAM_API_ID={aid}\nTELEGRAM_API_HASH={ah.lower()}\n")
PY
  [ -s "$ENVF" ] && chmod 600 "$ENVF"
fi
if [ ! -s "$ENVF" ]; then
  echo
  echo "${Y}API ID و API HASH را وارد کن (از my.telegram.org، همان که برای ربات موزیک ساختی هم درست است).${N}"
  echo "${Y}هیچ‌چیز روی صفحه دیده نمی‌شود و جایی فرستاده نمی‌شود.${N}"
  read -r -p "API ID: " AID </dev/tty
  read -r -s -p "API HASH: " AHASH </dev/tty; echo
  [[ "$AID" =~ ^[0-9]{4,12}$ ]] || { say "FAIL API ID must be digits"; exit 1; }
  [[ "$AHASH" =~ ^[0-9a-f]{32}$ ]] || { say "FAIL API HASH must be 32 hex characters"; exit 1; }
  umask 077; printf 'TELEGRAM_API_ID=%s\nTELEGRAM_API_HASH=%s\n' "$AID" "$AHASH" > "$ENVF"; chmod 600 "$ENVF"; unset AHASH
  say "api_keys=saved (root-only file)"
else
  say "api_keys=present"
fi

# ---- C. service (127.0.0.1 only) + cleanup of downloaded files ---------------------------------------
mkdir -p "$DATA/tmp" && chown -R "$RUNAS:$RUNAS" "$DATA" && chmod 700 "$DATA"
cat > /etc/systemd/system/telegram-bot-api.service <<EOF
[Unit]
Description=Local Telegram Bot API server (Wakhan Guard: big media)
After=network-online.target
Wants=network-online.target
[Service]
User=$RUNAS
Group=$RUNAS
EnvironmentFile=$ENVF
ExecStart=$BIN --local --http-ip-address=127.0.0.1 --http-port=8081 --dir=$DATA --temp-dir=$DATA/tmp --verbosity=1
Restart=always
RestartSec=3
Nice=5
[Install]
WantedBy=multi-user.target
EOF
cat > /usr/local/sbin/wk-tgapi-clean <<'CLEAN'
#!/usr/bin/env bash
# delete media files older than 2 hours; the bot session files (td.binlog etc.) are never touched
D=/var/lib/telegram-bot-api
for sub in photos videos documents animations stickers video_notes voice music thumbnails profile_photos temp; do
  find "$D" -mindepth 2 -maxdepth 2 -type d -name "$sub" -print0 2>/dev/null | xargs -0 -r -I{} find {} -type f -mmin +120 -delete
done
find "$D/tmp" -type f -mmin +120 -delete 2>/dev/null
exit 0
CLEAN
chmod 755 /usr/local/sbin/wk-tgapi-clean
cat > /etc/systemd/system/telegram-bot-api-clean.service <<EOF
[Unit]
Description=Delete media the local Bot API downloaded more than 2 hours ago (never the session files)
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/wk-tgapi-clean
EOF
cat > /etc/systemd/system/telegram-bot-api-clean.timer <<EOF
[Unit]
Description=Clean local Bot API media every 30 minutes
[Timer]
OnBootSec=10min
OnUnitActiveSec=30min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now telegram-bot-api.service telegram-bot-api-clean.timer >/dev/null 2>&1
sleep 4
CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8081/ 2>/dev/null); CODE=${CODE:-000}
PUBLIC=$(ss -ltn 2>/dev/null | awk '$4 ~ /:8081$/ {print $4}' | tr '\n' ' ')
if systemctl is-active --quiet telegram-bot-api && [ "$CODE" != 000 ]; then
  say "${G}TGAPI_READY${N} service=active http=$CODE listen=$PUBLIC (local only)"
  say "the guard bot is NOT switched yet (step 1B); it keeps working as before"
else
  say "${R}TGAPI_FAIL${N} service=$(systemctl is-active telegram-bot-api) http=$CODE"
  journalctl -u telegram-bot-api -n 5 --no-pager -o cat 2>/dev/null | cut -c1-150 | while IFS= read -r l; do say "  $l"; done
  exit 1
fi
