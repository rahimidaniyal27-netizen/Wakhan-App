#!/usr/bin/env bash
# WAKHAN Guard — dragon2: no emoji on ANY button (owner's rule). Premium emoji stay in message text.
# The bot passes every outgoing inline keyboard through wvisual.py; that one place now drops the pack icon of each
# button and the decorative emoji at the start of its label (arrows and emoji-only labels stay).
# Touches only: wvisual.py and the key "button_strip" in wbrand_map.json. Backup first; automatic rollback.
# The whisper bot and the mini app are not touched.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=ca80c02082b58290d15b93d89b9c9c13b97f2733
SHA_WORKER=390598d886510c7147fd5e36863462d08d33ff759c459251332074c9893ea2b5
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
red(){ sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-230; }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"
[ -f "$APP/bot.py" ] && [ -f "$APP/wvisual.py" ] && [ -f "$APP/wbrand_map.json" ] && [ -x "$PY" ] || { say "FAIL app layout (is this the guard bot?)"; exit 1; }
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
systemctl is-active --quiet "$SVC" || { say "FAIL the bot is not running — nothing changed"; exit 1; }
if grep -q "dragon2: buttons carry no emoji" "$APP/wvisual.py"; then
  say "${G}DRAGON2_ALREADY${N} — buttons already carry no emoji; nothing changed"; exit 0
fi

WORK=/var/tmp/wk-dragon2
rm -rf /var/tmp/wk-dragon2; mkdir -p "$WORK/stage/data" || { say "FAIL work folder"; exit 1; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/wkdragon2.py" "$RAW/$CODE_COMMIT/guardap/wkdragon2.py" \
  && echo "$SHA_WORKER  $WORK/wkdragon2.py" | sha256sum -c --quiet - || { say "FAIL download/sha — nothing changed"; exit 1; }
cp -a "$APP"/*.py "$WORK/stage/" && cp -a "$APP/wbrand_map.json" "$WORK/stage/" && { cp -a "$APP/data/icons.json" "$WORK/stage/data/" 2>/dev/null; true; }
P=$(python3 "$WORK/wkdragon2.py" patch "$WORK/stage" 2>&1 | tail -1 | red); say "patch: $P"
[ "$P" = "BTN2_OK patched" ] || { say "${R}PATCH_FAIL${N} — nothing changed"; exit 1; }
chown -R "$OWN" "$WORK"
(cd "$WORK/stage" && sudo -u "$U" "$PY" -m py_compile wvisual.py) 2>/dev/null || { say "${R}PREFLIGHT_FAIL${N} compile — nothing changed"; exit 1; }
ST=$(cd "$WORK/stage" && sudo -u "$U" timeout 120 "$PY" "$WORK/wkdragon2.py" selftest "$WORK/stage" 2>&1 | grep -E '^SELF_' | tail -1 | red); say "selftest: ${ST:-no answer}"
[ "$ST" = "SELF_OK" ] || { say "${R}PREFLIGHT_FAIL${N} — nothing changed"; exit 1; }

TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-dragon2-$TS"; mkdir -p "$BK"
cp -a "$APP/wvisual.py" "$APP/wbrand_map.json" "$BK/" || { say "FAIL backup — nothing changed"; exit 1; }
restore(){ cp -a "$BK/wvisual.py" "$APP/wvisual.py"; cp -a "$BK/wbrand_map.json" "$APP/wbrand_map.json"; return 0; }
SL=$(sudo -u "$U" "$PY" "$WORK/wkdragon2.py" strip "$APP" 2>&1 | tail -1 | red); say "labels: $SL"
if ! grep -q "^STRIP_OK" <<< "$SL"; then restore; say "${R}STRIP_FAIL -> ROLLBACK${N} old files restored (bot not restarted)"; exit 1; fi
cat "$WORK/stage/wvisual.py" > "$APP/wvisual.py"

systemctl stop "$SVC"; sleep 1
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
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  say "${G}DRAGON2_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "Error|Traceback" | tail -4 | red | cut -c1-160)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
