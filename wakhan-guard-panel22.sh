#!/usr/bin/env bash
# WAKHAN Guard — panel rev 22 (wshield.py): «برگرداندن بن» / «برگرداندن سکوت» (undo the last one, whoever did it); links to porn
# channels are looked up (title, description, photo) and removed with the group's porn punishment; «سپر مشترک»: a newcomer caught
# for porn or tabchi in another guarded group -> private warning to the owner with «بن» / «سکوت» / «نادیده» (nothing automatic).
# Changes wpanel.py (21 -> 22), wbetray.py, wjoin.py, wlog.py; adds wshield.py. bot.py is NOT touched. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=6c7a1020a75c5226dd2afcb7d39e6a5b4e32fa85
declare -A NEW=([wpanel.py]=70e29f9e0d8de69391f61a7415507098f0042cbb6f6fc04b81054b2575535484 [wshield.py]=c280781bd19e3b0ecf8757cb6173279a819423c7da9749c35f57d9f438dc47f8
                [wbetray.py]=123a349ad7cfe6afe7226fd8b89a64fd7cb9d3e19a8799f8e764fc3282a5857f [wjoin.py]=ac421d87489de9619fb0b5d9c291e4c671a7eaca9d03ba28771ccc2876ddb527
                [wlog.py]=bf3c43cbb5f7bc15d64e557cd9a10a35eeeaf503dde703e2b7f8fba71bb714a1)
declare -A OLD=([wpanel.py]=a8d68f1866b4362f0bdec61c8877dad3811a6f4ed80dd2b9a7c5a33bc539db42 [wbetray.py]=e14032146b10494fd8af0d42654545e37f4d17c5a4e26d5c9cc330c95ddb80c7
                [wjoin.py]=7f5afeeb81b5eaf1898386a80f1cd44010585b04bbc72b43a2aa201ad811c774 [wlog.py]=29e944af9c0880a8954c1e5184e0fad45dcdc3ef99be19b78a4d791a9f055f7c)
FILES="wpanel.py wshield.py wbetray.py wjoin.py wlog.py"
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
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
for f in $FILES; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
done_all=1; for f in $FILES; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
[ $done_all = 1 ] && { say "${G}PANEL22_LIVE already installed${N}"; exit 0; }
for f in "${!OLD[@]}"; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the rev 21 version — run panel 21 first; nothing changed${N}"; exit 1; }; done
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $FILES; do cp "$TMP/$f" "$TMP/stage/"; done && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
for f in ("bot.py", "wpanel.py", "wrank.py", "wbetray.py", "wjoin.py", "wshield.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wrank, wbetray, wjoin, wshield, wlog
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 22 and wshield.SHIELD_REV == 1 else "FAIL"))
ok = all(wshield.matches(x) for x in ("برگرداندن بن", "برگرداندن سکوت", "لغو بن")) and not wshield.matches("بن") and \
     wshield.TME_RX.search("https://t.me/sexkanal").group(1) == "sexkanal" and not wshield.TME_RX.search("t.me/+AbC")
print("PF words=" + ("OK" if ok else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF words=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel22-$TS"; mkdir -p "$BK"; for f in $FILES; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
for f in $FILES; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|rank:\|betray:\|join:\|shield:" <<< "$J")
PR=$(grep -c "panel rev 22 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') shield_table=$(q "select count(*) from sqlite_master where name='wk_shield'")"
  say "${G}PANEL22_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the group try «برگرداندن بن»; send a t.me link of a porn channel from a normal member's account to see it vanish${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel|rank|betray|join|shield" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $FILES; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
