#!/usr/bin/env bash
# AFGHAN SELF rev 7 — own folder, own venv, own service. Touches nothing else on the server.
set -uo pipefail
trap '' HUP
CODE_COMMIT=fe135d58e2f23211b4019522c9595941d27a7df1
SHA_SELF=9a6267a5ce6643870f668d7ea53304d82f05b23904e575d17d88c654b130395d
SHA_PLUS=039d337434350d7a5c1cfa06632a1fd54b8dda270f7eda659bd4b2eb4c7ae356
SHA_BOT=1a5431e6c65e22f8a469ce691caceddaf3e29affc10a357af5486032e3d5214c
APP=/home/ubuntu/afghan-self; U=ubuntu; SVC=afghan-self; UNIT=/etc/systemd/system/$SVC.service
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/[0-9a-fA-F]{32,}/<redacted>/g; s/\+?[0-9]{9,}/<redacted>/g'
TMP=            # never the TMP of the caller: finish() deletes this folder
OUT=(); say(){ OUT+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${OUT[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; [ -z "$TMP" ] || rm -rf "$TMP"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
id "$U" >/dev/null 2>&1 || { say "FAIL no user $U"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server: $(hostname)"; exit 1; }
say "host=$(hostname)"
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
if [ "$(sha "$APP/self.py")" = "$SHA_SELF" ] && [ "$(sha "$APP/selfbot.py")" = "$SHA_BOT" ] && [ "$(sha "$APP/selfplus.py")" = "$SHA_PLUS" ] && systemctl is-active --quiet $SVC && { [ ! -f "$APP/state/bot.json" ] || systemctl is-active --quiet afghan-selfbot; }; then
  say "${G}SELF7 already installed and running${N}"; exit 0
fi
TMP=$(mktemp -d /tmp/self7.XXXXXX) || { TMP=; say "FAIL no temp folder"; exit 1; }; chmod 755 "$TMP"
curl -fsSL -o "$TMP/self.py" "$RAW/$CODE_COMMIT/selfap/self.py" && echo "$SHA_SELF  $TMP/self.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha self"; exit 1; }
curl -fsSL -o "$TMP/selfbot.py" "$RAW/$CODE_COMMIT/selfap/selfbot.py" && echo "$SHA_BOT  $TMP/selfbot.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha selfbot"; exit 1; }
curl -fsSL -o "$TMP/selfplus.py" "$RAW/$CODE_COMMIT/selfap/selfplus.py" && echo "$SHA_PLUS  $TMP/selfplus.py" | sha256sum -c - >/dev/null || { say "FAIL download/sha selfplus"; exit 1; }
OLD=0; WAS=0; WASB=0; systemctl is-active --quiet afghan-selfbot && WASB=1; [ -f "$APP/self.py" ] && OLD=1; systemctl is-active --quiet $SVC && WAS=1
BK="$APP/backup-$(date +%Y%m%d-%H%M%S)"
install -d -o $U -g $U -m 700 "$APP" "$APP/state"
if [ $OLD = 1 ]; then install -d -o $U -g $U -m 700 "$BK"; cp -a "$APP/self.py" "$BK/"; [ -f "$APP/selfbot.py" ] && cp -a "$APP/selfbot.py" "$BK/"; [ -f "$APP/selfplus.py" ] && cp -a "$APP/selfplus.py" "$BK/"; [ -f $UNIT ] && cp -a $UNIT "$BK/"; [ -f /etc/systemd/system/afghan-selfbot.service ] && cp -a /etc/systemd/system/afghan-selfbot.service "$BK/"
  # settings and answers only: kept messages of other people are not copied
  sudo -u $U python3 - "$APP/state/self.db" "$BK/settings.db" <<'PYB' || { say "FAIL settings backup"; exit 1; }
import os, sqlite3, sys
if os.path.exists(sys.argv[1]):
    os.umask(0o077)
    c = sqlite3.connect(sys.argv[1], timeout=30)
    c.execute("attach ? as b", (sys.argv[2],))
    for t in ("conf", "kw", "short", "cloud"):
        if c.execute("select 1 from main.sqlite_master where name=?", (t,)).fetchone():
            c.execute("create table b.%s as select * from main.%s" % (t, t))
    c.commit()
PYB
fi
BT_NEW=0
back(){ systemctl stop $SVC afghan-selfbot 2>/dev/null
  [ $BT_NEW = 1 ] && rm -f "$APP/state/bot.json"      # a wrong token must not block the next try
  if [ $OLD = 1 ]; then
    cp -a "$BK/self.py" "$APP/"
    if [ -f "$BK/selfbot.py" ]; then cp -a "$BK/selfbot.py" "$APP/"; else rm -f "$APP/selfbot.py"; fi
    if [ -f "$BK/selfplus.py" ]; then cp -a "$BK/selfplus.py" "$APP/"; else rm -f "$APP/selfplus.py"; fi
    [ -f "$BK/$SVC.service" ] && cp -a "$BK/$SVC.service" $UNIT
    if [ -f "$BK/afghan-selfbot.service" ]; then cp -a "$BK/afghan-selfbot.service" /etc/systemd/system/; else systemctl disable afghan-selfbot >/dev/null 2>&1; rm -f /etc/systemd/system/afghan-selfbot.service; fi
    systemctl daemon-reload
    [ $WAS = 1 ] && systemctl start $SVC; [ $WASB = 1 ] && systemctl start afghan-selfbot
    if [ "$(sha "$APP/self.py")" = "$(sha "$BK/self.py")" ]; then say "${R}ROLLBACK done${N} self=$(systemctl is-active $SVC)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  else systemctl disable $SVC afghan-selfbot >/dev/null 2>&1; rm -f $UNIT /etc/systemd/system/afghan-selfbot.service "$APP/self.py" "$APP/selfbot.py" "$APP/selfplus.py"; systemctl daemon-reload; say "${R}ROLLBACK done (nothing was installed before)${N}"; fi; }
trap 'say "FAIL interrupted"; back; exit 1' INT TERM
cd "$APP" || exit 1
[ -x venv/bin/python ] || sudo -u $U python3 -m venv venv || { say "FAIL venv"; back; exit 1; }
sudo -u $U venv/bin/python -c 'from importlib.metadata import version as v; assert v("telethon") == "1.46.0" and v("aiogram") == "3.13.1"' 2>/dev/null || sudo -u $U venv/bin/pip -q install --disable-pip-version-check telethon==1.46.0 "aiogram==3.13.1" || { say "FAIL deps"; back; exit 1; }
systemctl stop $SVC afghan-selfbot 2>/dev/null
install -o $U -g $U -m 600 "$TMP/self.py" "$APP/self.py"
install -o $U -g $U -m 600 "$TMP/selfbot.py" "$APP/selfbot.py"
install -o $U -g $U -m 600 "$TMP/selfplus.py" "$APP/selfplus.py"
sudo -u $U venv/bin/python -m py_compile self.py selfbot.py selfplus.py || { say "FAIL compile"; back; exit 1; }
CFG=/home/ubuntu/wakhan/.profile_guard/config.json
if [ ! -f state/api.json ] && [ -f $CFG ]; then install -o $U -g $U -m 600 $CFG state/api.json; say "api=reused"; fi
sudo -u $U venv/bin/python self.py check >/dev/null 2>&1; CK=$?
[ $CK = 2 ] && { say "FAIL Telegram not reached, login untouched"; back; exit 1; }
if [ $CK = 0 ]; then say "login=already"; else
  echo; echo "${Y}== ورود به حساب خودت ==${N}"
  rm -f state/login.txt
  sudo -u $U venv/bin/python self.py login </dev/tty || { say "FAIL login reason=$(cat state/login.txt 2>/dev/null || echo none)"; back; exit 1; }
  say "login=OK"
fi
if [ ! -f state/bot.json ]; then
  echo; echo "${Y}== توکن ربات «واخان سلف» را از BotFather بچسبان (دیده نمی‌شود) ==${N}"
  read -r -s BT </dev/tty; echo
  if printf '%s' "$BT" | grep -qE '^[0-9]{6,12}:[A-Za-z0-9_-]{30,}$'; then
    printf '{"token":"%s"}' "$BT" > state/bot.json; chmod 600 state/bot.json; chown $U:$U state/bot.json; BT_NEW=1; say "bot_token=saved"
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
ok=0; for i in $(seq 1 20); do sleep 2; journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -q "AFGHAN SELF rev 7 ready" && ok=1 && break; done
PANEL=1; if [ -f state/bot.json ]; then PANEL=0; for i in $(seq 1 20); do journalctl -u afghan-selfbot --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -q "control bot rev 7 ready" && PANEL=1 && break; sleep 2; done; fi
sleep 6; JB=$(journalctl -u afghan-selfbot --since "$SINCE" --no-pager -o cat 2>/dev/null); J=$(journalctl -u $SVC --since "$SINCE" --no-pager -o cat 2>/dev/null)
if [ $ok = 1 ] && systemctl is-active --quiet $SVC && [ $PANEL = 1 ] && { [ ! -f state/bot.json ] || systemctl is-active --quiet afghan-selfbot; } && ! grep -q Traceback <<< "$J$JB"; then
  trap - INT TERM
  say "guard=$(systemctl is-active wakhan-guard) zemzema=$(systemctl is-active wakhan-zemzema)"
  BOTU=$(sudo -u $U venv/bin/python - <<PYU 2>/dev/null
import json,urllib.request
try:
  t=json.load(open("state/bot.json"))["token"]
  d=json.load(urllib.request.urlopen("https://api.telegram.org/bot%s/getMe"%t,timeout=15))
  print("@"+d["result"]["username"], "inline="+("on" if d["result"].get("supports_inline_queries") else "OFF"))
except Exception: print("?")
PYU
)
  say "panel=$(systemctl is-active afghan-selfbot 2>/dev/null || echo none) bot=$BOTU"
  say "${G}SELF7_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL self=$ok panel=$PANEL${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|ERROR" <<< "$J"$'\n'"$JB" | tail -6 | sed -E "$RED" | cut -c1-140); back; exit 1
fi
