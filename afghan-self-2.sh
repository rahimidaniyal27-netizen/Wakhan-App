#!/usr/bin/env bash
# AFGHAN SELF rev 2 — own folder, own venv, own service. Touches nothing else on the server.
set -uo pipefail
trap '' HUP
CODE_COMMIT=f85ee7ac69e98e1608beb071b1f5d459da2bb27e
SHA_SELF=551f2f465dd81591542f51c5dbe300c914f8a43c8a59994bb6111719ef858f36
SHA_BOT=9871254fac47b32cf6cd908dd4e9bc9a975fa2bb5431f169a32d62fe29447e48
APP=/home/ubuntu/afghan-self; U=ubuntu; SVC=afghan-self; UNIT=/etc/systemd/system/$SVC.service
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
OUT=(); say(){ OUT+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${OUT[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "${TMP:-/nonexistent}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
id "$U" >/dev/null 2>&1 || { say "FAIL no user $U"; exit 1; }
say "host=$(hostname)"
TMP=$(mktemp -d); chmod 755 "$TMP"
curl -fsSL -o "$TMP/self.py" "$RAW/$CODE_COMMIT/selfap/self.py" && echo "$SHA_SELF  $TMP/self.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha self"; exit 1; }
curl -fsSL -o "$TMP/selfbot.py" "$RAW/$CODE_COMMIT/selfap/selfbot.py" && echo "$SHA_BOT  $TMP/selfbot.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha selfbot"; exit 1; }
OLD=0; WAS=0; [ -f "$APP/self.py" ] && OLD=1; systemctl is-active --quiet $SVC && WAS=1
BK="$APP/backup-$(date +%Y%m%d-%H%M%S)"
install -d -o $U -g $U -m 700 "$APP" "$APP/state"
if [ $OLD = 1 ]; then install -d -o $U -g $U -m 700 "$BK"; cp -a "$APP/self.py" "$BK/"; [ -f "$APP/selfbot.py" ] && cp -a "$APP/selfbot.py" "$BK/"; [ -f $UNIT ] && cp -a $UNIT "$BK/"; fi
back(){ systemctl stop $SVC afghan-selfbot 2>/dev/null
  if [ $OLD = 1 ]; then cp -a "$BK/self.py" "$APP/"; [ -f "$BK/selfbot.py" ] && cp -a "$BK/selfbot.py" "$APP/" || rm -f "$APP/selfbot.py"; [ -f "$BK/$SVC.service" ] && cp -a "$BK/$SVC.service" $UNIT; systemctl daemon-reload; [ $WAS = 1 ] && systemctl start $SVC; systemctl is-enabled afghan-selfbot >/dev/null 2>&1 && systemctl start afghan-selfbot 2>/dev/null
  else systemctl disable $SVC afghan-selfbot >/dev/null 2>&1; rm -f $UNIT /etc/systemd/system/afghan-selfbot.service "$APP/self.py" "$APP/selfbot.py"; systemctl daemon-reload; fi
  say "${R}ROLLBACK done${N}"; }
cd "$APP" || exit 1
[ -x venv/bin/python ] || sudo -u $U python3 -m venv venv || { say "FAIL venv"; back; exit 1; }
sudo -u $U venv/bin/pip -q install --disable-pip-version-check telethon==1.46.0 "aiogram==3.13.1" || { say "FAIL deps"; back; exit 1; }
systemctl stop $SVC 2>/dev/null
install -o $U -g $U -m 600 "$TMP/self.py" "$APP/self.py"
install -o $U -g $U -m 600 "$TMP/selfbot.py" "$APP/selfbot.py"
sudo -u $U venv/bin/python -m py_compile self.py selfbot.py || { say "FAIL compile"; back; exit 1; }
CFG=/home/ubuntu/wakhan/.profile_guard/config.json
if [ ! -f state/api.json ] && [ -f $CFG ]; then install -o $U -g $U -m 600 $CFG state/api.json; say "api=reused"; fi
if sudo -u $U venv/bin/python self.py check >/dev/null 2>&1; then say "login=already"; else
  echo; echo "${Y}== ورود به حساب خودت ==${N}"
  rm -f state/login.txt
  sudo -u $U venv/bin/python self.py login </dev/tty || { say "FAIL login reason=$(cat state/login.txt 2>/dev/null || echo none)"; back; exit 1; }
  say "login=OK"
fi
if [ ! -f state/bot.json ]; then
  echo; echo "${Y}== توکن ربات «واخان سلف» را از BotFather بچسبان (دیده نمی‌شود) ==${N}"
  read -r -s BT </dev/tty; echo
  if printf '%s' "$BT" | grep -qE '^[0-9]{6,12}:[A-Za-z0-9_-]{30,}$'; then
    printf '{"token":"%s"}' "$BT" > state/bot.json; chmod 600 state/bot.json; chown $U:$U state/bot.json; say "bot_token=saved"
  else say "${R}bot token format wrong — panel skipped, self still runs${N}"; fi
  unset BT
fi
cat > $UNIT <<EOF
[Unit]
Description=AFGHAN SELF
After=network-online.target
Wants=network-online.target
[Service]
User=$U
WorkingDirectory=$APP
ExecStart=$APP/venv/bin/python $APP/self.py run
Restart=always
RestartSec=30
MemoryMax=300M
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ReadWritePaths=$APP
[Install]
WantedBy=multi-user.target
EOF
if [ -f state/bot.json ]; then cat > /etc/systemd/system/afghan-selfbot.service <<EOF
[Unit]
Description=AFGHAN SELF control bot
After=network-online.target afghan-self.service
Wants=network-online.target
[Service]
User=$U
WorkingDirectory=$APP
ExecStart=$APP/venv/bin/python $APP/selfbot.py run
Restart=always
RestartSec=30
MemoryMax=200M
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ReadWritePaths=$APP
[Install]
WantedBy=multi-user.target
EOF
fi
systemctl daemon-reload; SINCE=$(date '+%Y-%m-%d %H:%M:%S'); systemctl enable $SVC >/dev/null 2>&1; systemctl restart $SVC
if [ -f state/bot.json ]; then systemctl enable afghan-selfbot >/dev/null 2>&1; systemctl restart afghan-selfbot; fi
ok=0; for i in $(seq 1 20); do sleep 2; journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -q "rev 2 ready" && ok=1 && break; done
sleep 4; J=$(journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null)
if [ $ok = 1 ] && systemctl is-active --quiet $SVC && ! grep -q Traceback <<< "$J"; then
  say "guard=$(systemctl is-active wakhan-guard) zemzema=$(systemctl is-active wakhan-zemzema)"
  BOTU=$(sudo -u $U venv/bin/python - <<PYU 2>/dev/null
import json,urllib.request
try:
  t=json.load(open("state/bot.json"))["token"]
  d=json.load(urllib.request.urlopen("https://api.telegram.org/bot%s/getMe"%t,timeout=15))
  print("@"+d["result"]["username"])
except Exception: print("?")
PYU
)
  say "panel=$(systemctl is-active afghan-selfbot 2>/dev/null || echo none) bot=$BOTU"
  say "${G}SELF2_LIVE${N}"
else
  say "${R}START_FAIL${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|ERROR" <<< "$J" | tail -4 | cut -c1-140); back; exit 1
fi
