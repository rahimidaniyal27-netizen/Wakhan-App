#!/usr/bin/env bash
# Wakhan Music 1.0.22 — «شارژ پلیر 300» (bot owner only, in a group): +300 days of group premium. Changes 3 files in a COPY of
# the live release; the old release stays as the backup; automatic rollback.
set -uo pipefail
trap '' HUP
COMMIT=eac3d50d4678cb3416dfb7bb2a7b038fcff9ca88
SHA=599c58f498d830d3232f368d3f79152350c823b7273b11930915d163acc7e88c
BASE="ab4b80d4a9b9962ef2cd4e81b8e412a214e98b0278b659bbacfb2bf7522c2ac6  app/utils/parse.py
ccae90da93dd1857ac367005839975ff77809110fbe6afd9ff2fa4625dcf031c  app/handlers/commands.py
a06750ca9f69faecb9010a97f76503a266f75146835f67941fa153f8c26b2fa4  app/i18n/dari.json"
FRESH="d3a03187ef48da28bd348ed299520f82ae8553392ddc0681a59d4cf45332302c  app/utils/parse.py
4c2180a05f9b14f814a6132c491c567f9e2a0bd671db36c13e54f44b0162590d  app/handlers/commands.py
f8e9d2bb22cc5bc63aaba92df7da7d7d88b1d4fe1fac00e2acfa9400919e33d3  app/i18n/dari.json"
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
if (cd "$OLD" && sha256sum -c --quiet - <<< "$FRESH") >/dev/null 2>&1; then say "${G}CHARGE_LIVE already installed${N} bot=$(systemctl is-active $SVC)"; exit 0; fi
DIFF=$(cd "$OLD" && sha256sum -c - <<< "$BASE" 2>/dev/null | grep -v ': OK' | cut -d: -f1 | tr '\n' ' ')
[ -z "$DIFF" ] || { say "${R}FAIL live code differs: $DIFF— nothing changed${N}"; exit 1; }
TMP=$(mktemp -d); mkdir "$TMP/x"
curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/b.tgz" "$URL" && echo "$SHA  $TMP/b.tgz" | sha256sum -c --quiet - || { say "FAIL download/sha"; exit 1; }
tar xzf "$TMP/b.tgz" -C "$TMP/x" || { say "FAIL unpack"; exit 1; }
rm -rf "$NEW"; cp -a "$OLD" "$NEW" || { say "FAIL copy"; rm -rf "$NEW"; exit 1; }
while read -r _ f; do cat "$TMP/x/$f" > "$NEW/$f"; done <<< "$FRESH"
(cd "$NEW" && sha256sum -c --quiet - <<< "$FRESH") >/dev/null 2>&1 || { say "FAIL files"; rm -rf "$NEW"; exit 1; }
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" PYTHONDONTWRITEBYTECODE=1 timeout 90 "$V4/bin/python" - <<'PY' 2>&1 | grep '^PF\|Error' | tail -5 | cut -c1-150
import app.main
from app.config import load
from app.utils.parse import parse_command as p
print("PF words=" + ("OK" if p("شارژ پلیر ۳۰۰") == ("charge", "300") and p("شارژ پلیر تمام شد") is None and p("پخش x")[0] == "play" else "FAIL"))
print("PF owner=" + ("set" if load().owner_id else "MISSING"))
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "words=OK" <<< "$PF" || ! grep -q "owner=set" <<< "$PF"; then say "${R}PREFLIGHT_FAIL — nothing changed${N}"; rm -rf "$NEW"; exit 1; fi
SZ=$(stat -c %s "$LOG" 2>/dev/null || echo 0)
sw(){ ln -sfn "$1" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"; }
sw "$NEW"; systemctl restart $SVC; ok=0
for i in $(seq 1 45); do sleep 2; tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -q " started" && { ok=1; break; }; systemctl is-active --quiet $SVC || break; done
sleep 4
if [ $ok = 1 ] && systemctl is-active --quiet $SVC; then
  say "bot=active errors=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
  say "${G}CHARGE_LIVE 1.0.22${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -E 'Error|ERROR' | tail -3 | cut -c1-150 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g')
  sw "$OLD"; systemctl restart $SVC; sleep 6; say "rollback=$(systemctl is-active $SVC) -> $(basename "$(readlink -f "$APP/current")")"; exit 1
fi
