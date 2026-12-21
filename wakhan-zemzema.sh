#!/usr/bin/env bash
# WAKHAN — @ZemZemaBot (زمزمه): the short whisper bot as its own service (wakhan-zemzema), same database as WAKHAN Guard.
# Installs wnajwa.py rev 11 (shared «نجوا» state, ZemZema helper button), zemzema.py, a small web.py addition
# (ZemZema's pictures at /wk/up/<uid>.jpg). The token is typed here, hidden, saved owner-only; never printed.
# Backup first; automatic rollback. Does not touch VPN, Xray or afghan-guard.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
ZSVC=wakhan-zemzema
ZBOT=zemzemabot
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=c9d028713ead89e106529cb442ae3ab75b2d4a0f
SHA_MOD=737f2ac8ce391108a47c9715ff5b1622892dd49e49c316deed208e3028ca7b5e
SHA_ZZ=7f0ec30017ac70476923bf33e2f6e7e8232728a702f6d7a4a6aa1fcad7d38546
SHA_WEB=e9689d61f65faf7142250eab6fe88bb4c20a53b319748a100029a8c6461d671f
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" && get guardap/zemzema.py "$TMP/zemzema.py" "$SHA_ZZ" \
  && get guardap/patch_zzweb.py "$TMP/patch_zzweb.py" "$SHA_WEB" || { say "FAIL download/sha — nothing changed"; exit 1; }
grep -q "WK_NAJWA_V3" "$APP/bot.py" || { say "FAIL najwa v3 is not installed — nothing changed"; exit 1; }

# ---- token: typed here, hidden; checked with Telegram; saved owner-only ----
TF="$APP/zemzema.token"
tg_me(){ printf 'url = "https://api.telegram.org/bot%s/getMe"\n' "$1" | curl -s --max-time 20 -K - 2>/dev/null; }
uname_of(){ python3 -c 'import json,sys
try:
    d=json.load(sys.stdin); print((d["result"]["username"] if d.get("ok") else "").lower())
except Exception: print("")'; }
TOK=""
if [ -s "$TF" ]; then TOK=$(tr -d ' \r\n' < "$TF"); fi
if [ -z "$TOK" ] || [ "$(tg_me "$TOK" | uname_of)" != "$ZBOT" ]; then
  for try in 1 2 3; do
    echo
    echo "${Y}توکن @ZemZemaBot را از BotFather کپی کن و اینجا paste کن، بعد Enter (دیده نمی‌شود):${N}"
    IFS= read -rs TOK < /dev/tty; echo
    TOK=$(printf '%s' "$TOK" | tr -d ' \r\n')
    if ! [[ "$TOK" =~ ^[0-9]{5,15}:[A-Za-z0-9_-]{30,}$ ]]; then echo "${R}شکل توکن درست نیست، دوباره${N}"; TOK=""; continue; fi
    GOT=$(tg_me "$TOK" | uname_of)
    if [ "$GOT" = "$ZBOT" ]; then break; fi
    if [ -z "$GOT" ]; then echo "${R}تلگرام این توکن را قبول نکرد، دوباره${N}"; else echo "${R}این توکن مال @$GOT است، نه @ZemZemaBot${N}"; fi
    TOK=""
  done
  [ -n "$TOK" ] || { say "FAIL token not accepted (api.telegram.org reachable: $(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://api.telegram.org/)) — nothing changed"; exit 1; }
  umask 077; printf '%s\n' "$TOK" > "$TMP/token"; umask 022
fi
INL=$(tg_me "$TOK" | python3 -c 'import json,sys
try: print("on" if json.load(sys.stdin)["result"].get("supports_inline_queries") else "off")
except Exception: print("?")')
say "token=ok (@ZemZemaBot) inline=$INL"
unset TOK GOT

# ---- preflight in a copy ----
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/zemzema.py" "$TMP/stage/"
python3 "$TMP/patch_zzweb.py" "$TMP/stage" > "$TMP/web.out" 2>&1; WEBR=$(cat "$TMP/web.out")
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
for f in ("bot.py", "web.py", "wnajwa.py", "zemzema.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wnajwa
print("PF compile=OK")
print("PF rev=" + ("OK" if wnajwa.NAJWA_REV == 11 else "FAIL"))
import aiogram.types as T
T.InlineKeyboardMarkup.model_validate({"inline_keyboard": [[{"text": "a", "switch_inline_query_chosen_chat": {"query": "", "allow_group_chats": True}}]]})
print("PF aiogram=OK")
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
say "web=$WEBR"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF aiogram=OK" <<< "$PF" \
  && grep -q "^ZZWEB_" <<< "$WEBR" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

# ---- backup + install ----
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-zemzema-$TS"; mkdir -p "$BK"
for f in bot.py web.py wnajwa.py zemzema.py; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
UNIT=/etc/systemd/system/$ZSVC.service; [ -f "$UNIT" ] && cp -a "$UNIT" "$BK/"
G_=${OWN##*:}
install -o "$U" -g "$G_" -m 644 "$TMP/stage/wnajwa.py" "$APP/wnajwa.py"
install -o "$U" -g "$G_" -m 644 "$TMP/stage/zemzema.py" "$APP/zemzema.py"
install -o "$U" -g "$G_" -m 644 "$TMP/stage/web.py" "$APP/web.py"
[ -f "$TMP/token" ] && install -o "$U" -g "$G_" -m 600 "$TMP/token" "$TF"
install -d -o "$U" -g "$G_" -m 755 "$APP/data/zz_up"
cat > "$UNIT" <<EOF
[Unit]
Description=WAKHAN ZemZema whisper bot (@ZemZemaBot)
After=network-online.target $SVC.service
Wants=network-online.target

[Service]
User=$U
WorkingDirectory=$APP
ExecStart=$PY $APP/zemzema.py
Restart=always
RestartSec=5
MemoryMax=200M
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
systemctl enable --now "$ZSVC" >/dev/null 2>&1; systemctl restart "$ZSVC"
ok=0; zok=0
for i in $(seq 1 45); do
  sleep 2
  grep -q "Run polling for bot" <<< "$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && ok=1
  grep -q "zemzema up as" <<< "$(journalctl -u "$ZSVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && zok=1
  [ $ok = 1 ] && [ $zok = 1 ] && break
done
sleep 6
TB=$(journalctl -u "$SVC" -u "$ZSVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
NW=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c "najwa:")
if [ $ok = 1 ] && [ $zok = 1 ] && systemctl is-active --quiet "$SVC" && systemctl is-active --quiet "$ZSVC" && [ "$TB" = 0 ] && [ "$NW" = 0 ]; then
  say "guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active $ZSVC) ram=$(systemctl show -p MemoryCurrent --value $ZSVC | awk '{printf "%dMB", $1/1048576}')"
  [ "$INL" = off ] && say "${Y}NEXT: @BotFather -> /setinline -> @ZemZemaBot -> 💬 @id${N}"
  say "${G}ZEMZEMA_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (guard=$ok zemzema=$zok tracebacks=$TB najwa_errors=$NW)"
  journalctl -u "$SVC" -u "$ZSVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback|najwa:|inline:|warning" | tail -5 \
    | sed -E 's/[0-9]{5,15}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  systemctl disable --now "$ZSVC" >/dev/null 2>&1
  if [ -f "$BK/$ZSVC.service" ]; then cp -a "$BK/$ZSVC.service" "$UNIT"; else rm -f "$UNIT"; fi
  systemctl daemon-reload
  for f in bot.py web.py wnajwa.py; do cp -a "$BK/$f" "$APP/" 2>/dev/null; done
  if [ -f "$BK/zemzema.py" ]; then cp -a "$BK/zemzema.py" "$APP/"; else rm -f "$APP/zemzema.py"; fi
  systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored; token file kept for the next try)"
  exit 1
fi
