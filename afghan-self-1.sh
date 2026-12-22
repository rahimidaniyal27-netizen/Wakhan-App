#!/usr/bin/env bash
# AFGHAN SELF rev 1 — own folder, own venv, own service. Touches nothing else on the server.
set -uo pipefail
trap '' HUP
CODE_COMMIT=dcfcd3a4b41b096e008cd5f1775644c506b7e74b
SHA_SELF=0112e15ed31e91215d574c132d8f901f1413a1fd2a87469f0da6f1cd8d6a4efb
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
curl -fsSL -o "$TMP/self.py" "$RAW/$CODE_COMMIT/selfap/self.py" && echo "$SHA_SELF  $TMP/self.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha"; exit 1; }
OLD=0; WAS=0; [ -f "$APP/self.py" ] && OLD=1; systemctl is-active --quiet $SVC && WAS=1
BK="$APP/backup-$(date +%Y%m%d-%H%M%S)"
install -d -o $U -g $U -m 700 "$APP" "$APP/state"
if [ $OLD = 1 ]; then install -d -o $U -g $U -m 700 "$BK"; cp -a "$APP/self.py" "$BK/"; [ -f $UNIT ] && cp -a $UNIT "$BK/"; fi
back(){ systemctl stop $SVC 2>/dev/null
  if [ $OLD = 1 ]; then cp -a "$BK/self.py" "$APP/"; [ -f "$BK/$SVC.service" ] && cp -a "$BK/$SVC.service" $UNIT; systemctl daemon-reload; [ $WAS = 1 ] && systemctl start $SVC
  else systemctl disable $SVC >/dev/null 2>&1; rm -f $UNIT "$APP/self.py"; systemctl daemon-reload; fi
  say "${R}ROLLBACK done${N}"; }
cd "$APP" || exit 1
[ -x venv/bin/python ] || sudo -u $U python3 -m venv venv || { say "FAIL venv"; back; exit 1; }
sudo -u $U venv/bin/pip -q install --disable-pip-version-check telethon==1.46.0 || { say "FAIL telethon"; back; exit 1; }
systemctl stop $SVC 2>/dev/null
install -o $U -g $U -m 600 "$TMP/self.py" "$APP/self.py"
sudo -u $U venv/bin/python -m py_compile self.py || { say "FAIL compile"; back; exit 1; }
CFG=/home/ubuntu/wakhan/.profile_guard/config.json
if [ ! -f state/api.json ] && [ -f $CFG ]; then install -o $U -g $U -m 600 $CFG state/api.json; say "api=reused"; fi
if sudo -u $U venv/bin/python self.py check >/dev/null 2>&1; then say "login=already"; else
  echo; echo "${Y}== ورود به حساب خودت ==${N}"
  rm -f state/login.txt
  sudo -u $U venv/bin/python self.py login </dev/tty || { say "FAIL login reason=$(cat state/login.txt 2>/dev/null || echo none)"; back; exit 1; }
  say "login=OK"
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
systemctl daemon-reload; SINCE=$(date '+%Y-%m-%d %H:%M:%S'); systemctl enable $SVC >/dev/null 2>&1; systemctl restart $SVC
ok=0; for i in $(seq 1 20); do sleep 2; journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -q "rev 1 ready" && ok=1 && break; done
sleep 4; J=$(journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null)
if [ $ok = 1 ] && systemctl is-active --quiet $SVC && ! grep -q Traceback <<< "$J"; then
  say "guard=$(systemctl is-active wakhan-guard) zemzema=$(systemctl is-active wakhan-zemzema)"
  say "${G}SELF1_LIVE${N}"
else
  say "${R}START_FAIL${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|ERROR" <<< "$J" | tail -4 | cut -c1-140); back; exit 1
fi
