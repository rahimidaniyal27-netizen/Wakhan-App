#!/usr/bin/env bash
# Wakhan Music 1.0.23 — «شروع کال» / «اتمام کال» (admins). Changes 4 files and adds 1 in a COPY of
# the live release; the old release stays as the backup; automatic rollback.
set -uo pipefail
trap '' HUP
COMMIT=8cae6c768effa36176a1fdb6a454465e50c61517
SHA=6c00df3054a8fddce7bb30bf4ac65f8c1e13d0cc2e73d41bb8c1980f14c1a29a
BASE="d3a03187ef48da28bd348ed299520f82ae8553392ddc0681a59d4cf45332302c  app/utils/parse.py
4c2180a05f9b14f814a6132c491c567f9e2a0bd671db36c13e54f44b0162590d  app/handlers/commands.py
f8e9d2bb22cc5bc63aaba92df7da7d7d88b1d4fe1fac00e2acfa9400919e33d3  app/i18n/dari.json
58d9884b71e5ed3f404a6bce3c86292f40af895d9a5c86784169e9c6a57c8eb5  app/main.py"
FRESH="e2405be4546f8b6273e37b4d977a8bbbb5908ff8ec0f1a84b552dd880dec954b  app/utils/parse.py
44cfbee2460303126046cc92049ee1d41167a55ea40382401b73b9b10285d8f2  app/handlers/commands.py
f13e722d0a3239b02193bc6e085cf9dd37c45f19cd41c649e1c853b2b8566f68  app/i18n/dari.json
fa1d2a5a62ab26cb0e28cc9785f41ea2b5725c23fb8c896cb01c64123855d639  app/main.py
b0efa1768eb67070e5d14b7d633cdc9358fca97f10cdf26f8d0166933501b7fb  app/core/vchat.py"
APP=/opt/wakhan-musicbot; SVC=wakhan-musicbot; LOG="$APP/logs/musicbot.log"; V4="$APP/venv4"
URL="https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$COMMIT/musicbot-core.tgz"
NEW="$APP/releases/core-${COMMIT:0:8}"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=(); say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "${TMP:-/nonexistent}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ -L "$APP/current" ] && [ -x "$V4/bin/python" ] || { say "FAIL app layout"; exit 1; }
OLD=$(readlink -f "$APP/current"); say "old=$(basename "$OLD")"
if (cd "$OLD" && sha256sum -c --quiet - <<< "$FRESH") >/dev/null 2>&1; then say "${G}CALLS_LIVE already installed${N} bot=$(systemctl is-active $SVC)"; exit 0; fi
DIFF=$(cd "$OLD" && sha256sum -c - <<< "$BASE" 2>/dev/null | grep -v ': OK' | cut -d: -f1 | tr '\n' ' ')
[ -z "$DIFF" ] || { say "${R}FAIL live code differs: $DIFF— nothing changed${N}"; exit 1; }
TMP=$(mktemp -d); mkdir "$TMP/x"
curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/b.tgz" "$URL" && echo "$SHA  $TMP/b.tgz" | sha256sum -c --quiet - || { say "FAIL download/sha"; exit 1; }
tar xzf "$TMP/b.tgz" -C "$TMP/x" || { say "FAIL unpack"; exit 1; }
rm -rf "$NEW"; cp -a "$OLD" "$NEW" || { say "FAIL copy"; rm -rf "$NEW"; exit 1; }
while read -r _ f; do cat "$TMP/x/$f" > "$NEW/$f"; chmod a+r "$NEW/$f"; done <<< "$FRESH"
(cd "$NEW" && sha256sum -c --quiet - <<< "$FRESH") >/dev/null 2>&1 || { say "FAIL files"; rm -rf "$NEW"; exit 1; }
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" PYTHONDONTWRITEBYTECODE=1 timeout 90 "$V4/bin/python" - <<'PY' 2>&1 | grep '^PF\|Error' | tail -5 | cut -c1-150
import app.main
from app.utils.parse import parse_command as p
from app.core.vchat import VoiceChat
from pyrogram.raw.functions import phone as f
print("PF words=" + ("OK" if p("شروع کال") == ("call_start", "") and p("اتمام کال") == ("call_end", "") and p("اتمام") == ("stop", "") else "FAIL"))
print("PF api=" + ("OK" if all(hasattr(f, x) for x in ("CreateGroupCall", "DiscardGroupCall", "GetGroupCall", "StartScheduledGroupCall")) else "FAIL"))
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "words=OK" <<< "$PF" || ! grep -q "api=OK" <<< "$PF"; then say "${R}PREFLIGHT_FAIL — nothing changed${N}"; rm -rf "$NEW"; exit 1; fi
SZ=$(stat -c %s "$LOG" 2>/dev/null || echo 0)
sw(){ ln -sfn "$1" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"; }
sw "$NEW"; systemctl restart $SVC; ok=0
for i in $(seq 1 45); do sleep 2; tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -q " started" && { ok=1; break; }; systemctl is-active --quiet $SVC || break; done
sleep 4
if [ $ok = 1 ] && systemctl is-active --quiet $SVC; then
  say "bot=active errors=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
  say "${G}CALLS_LIVE 1.0.23${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -E 'Error|ERROR' | tail -3 | cut -c1-150 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g')
  sw "$OLD"; systemctl restart $SVC; sleep 6; say "rollback=$(systemctl is-active $SVC) -> $(basename "$(readlink -f "$APP/current")")"; exit 1
fi
