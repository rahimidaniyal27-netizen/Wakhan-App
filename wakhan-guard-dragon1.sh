#!/usr/bin/env bash
# WAKHAN Guard — dragon1: the new «dragon» premium emoji pack (62 emoji) for message text, and no emoji on buttons.
#  1) uploads the pack THROUGH @WakhanGuardBot as a new emoji set (continues where it stopped on a second run),
#  2) proves with a test message to the owner that the bot may show custom emoji (nothing is switched otherwise),
#  3) points data/icons.json and wbrand_map.json at the new pack (icons the pack lacks fall back to normal emoji),
#  4) wpanel.py: buttons carry no pack icon any more (only when the live file is the expected version).
# Touches only: the new emoji set, wpanel.py, data/icons.json, wbrand_map.json. Backup first; automatic rollback.
# The token and the owner id are read from the bot's own .env by the worker and are NEVER printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=a6d5f8757c60d5ed538671d0d84a670f5444e176
SHA_BUNDLE=e34334161fde1d37bc302e847c53078344e3c44a99d00a08b706233af6789969
SHA_WORKER=6df602eb1ba283d0ef5321ae8938e19764cf945a4ac4af36b96ee80914b4d9bb
SHA_PATCH=46597bf5cde720ee81142bbded83f180b55f1028ea9388aa0db3a8e00147b498
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
red(){ sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-230; }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"
[ -f "$APP/.env" ] && [ -f "$APP/bot.py" ] && [ -f "$APP/wpanel.py" ] && [ -f "$APP/data/icons.json" ] && [ -x "$PY" ] || { say "FAIL app layout (is this the guard bot?)"; exit 1; }
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
systemctl is-active --quiet "$SVC" || { say "FAIL the bot is not running — nothing changed"; exit 1; }

WORK=/var/tmp/wk-dragon1
rm -rf /var/tmp/wk-dragon1; mkdir -p "$WORK/stage" || { say "FAIL work folder"; exit 1; }
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/dragon/guard-emoji-dragon.tgz "$WORK/e.tgz" "$SHA_BUNDLE" && get guardap/wkdragon.py "$WORK/wkdragon.py" "$SHA_WORKER" \
  && get guardap/patch_btnicons.py "$WORK/patch_btnicons.py" "$SHA_PATCH" || { say "FAIL download/sha — nothing changed"; exit 1; }
tar xzf "$WORK/e.tgz" -C "$WORK" && [ "$(ls "$WORK/guard-emoji-dragon"/*.webm 2>/dev/null | wc -l)" = 62 ] || { say "FAIL bundle — nothing changed"; exit 1; }
cp -a "$APP/wpanel.py" "$WORK/stage/wpanel.py"
chown -R "$OWN" "$WORK"
W(){ sudo -u "$U" "$PY" "$WORK/wkdragon.py" "$APP" "$@" 2>&1 | red; }

CK=$(W check | tail -1); say "before: $CK"
while IFS= read -r l; do say "$l"; done <<< "$(W scan | grep '^SCAN')"
if grep -q "style=guard-dragon" <<< "$CK" && grep -q "dragon1:" "$APP/wpanel.py"; then
  say "${G}DRAGON1_ALREADY${N} — the dragon pack is already live and buttons carry no emoji; nothing changed"; exit 0
fi

# 1+2) upload through the bot and test Premium — no file of the bot is changed here
UP=$(W upload "$WORK/guard-emoji-dragon" "$WORK/ids.json")
while IFS= read -r l; do say "$l"; done <<< "$UP"
grep -q "^UP_OK" <<< "$UP" && [ -s "$WORK/ids.json" ] || { say "${R}UPLOAD_FAIL${N} — no file of the bot was changed; the bot keeps its old emoji"; exit 1; }

# 4) buttons: patch a copy, compile it with the bot's own python
BT=$(python3 "$WORK/patch_btnicons.py" "$WORK/stage" 2>&1 | tail -1); say "buttons: $BT"
PATCHED=0; [ "$BT" = "BTN_OK patched" ] && PATCHED=1
if [ $PATCHED = 1 ]; then
  chown -R "$OWN" "$WORK/stage"
  (cd "$WORK/stage" && sudo -u "$U" "$PY" -m py_compile wpanel.py) 2>/dev/null || { say "${R}PREFLIGHT_FAIL${N} — nothing changed"; exit 1; }
fi

TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-dragon1-$TS"; mkdir -p "$BK"
cp -a "$APP/wpanel.py" "$APP/data/icons.json" "$BK/" || { say "FAIL backup — nothing changed"; exit 1; }
HASB=0; [ -f "$APP/wbrand_map.json" ] && { cp -a "$APP/wbrand_map.json" "$BK/" && HASB=1 || { say "FAIL backup — nothing changed"; exit 1; }; }
restore(){ cp -a "$BK/wpanel.py" "$APP/wpanel.py"; cp -a "$BK/icons.json" "$APP/data/icons.json"; [ $HASB = 1 ] && cp -a "$BK/wbrand_map.json" "$APP/wbrand_map.json"; return 0; }

# 3) switch the two icon maps
SW=$(W switch "$WORK/ids.json" | tail -1); say "switch: $SW"
if ! grep -q "^SW_OK" <<< "$SW"; then restore; say "${R}SWITCH_FAIL -> ROLLBACK${N} old files restored (bot not restarted)"; exit 1; fi
[ $PATCHED = 1 ] && cat "$WORK/stage/wpanel.py" > "$APP/wpanel.py"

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
  say "after: $(W check | tail -1)"
  say "${G}DRAGON1_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "Error|Traceback" | tail -4 | red | cut -c1-160)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored; the new emoji set stays in Telegram unused)"
  exit 1
fi
