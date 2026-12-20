#!/usr/bin/env bash
# WAKHAN Guard — anti-tabchi v1: scored signals across all Wakhan groups (same ad in 2+ groups, newcomer ads,
# mass adding, group hopping, join-and-leave, bio ads, member reports, admin marks). 80+ ban everywhere + Wakhan
# tabchi list 30 days, 50-79 delete + mute 24 h + private report with buttons, 25-49 watch 48 h.
# Adds wtabchi.py, small hooks in bot.py and wprofile_guard.py. Backup first; any failure restores everything.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=5768171781eced965e03d459422703432d0cc36b
SHA_PATCH=226f842bd1951be308e802f22314f789dba1e9c53b174cb3af996e8e80dbaf53
SHA_MOD=66f8f7fb0ba6e034f8f9cf0d5cb0689f9b48c362082670e1f5684721a1095a26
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
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_tabchi.py" "$RAW/$CODE_COMMIT/guardap/patch_tabchi.py" \
  && echo "$SHA_PATCH  $TMP/patch_tabchi.py" | sha256sum -c --quiet - \
  && curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/wtabchi.py" "$RAW/$CODE_COMMIT/guardap/wtabchi.py" \
  && echo "$SHA_MOD  $TMP/wtabchi.py" | sha256sum -c --quiet - || { say "FAIL download/sha"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wtabchi.py" "$TMP/stage/wtabchi.py"
P=$(python3 "$TMP/patch_tabchi.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^TB_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
if grep -q already <<< "$P"; then say "already installed; nothing to do"; exit 0; fi
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, time
for f in ("bot.py", "wprofile_guard.py", "wtabchi.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
import wtabchi as T
T.SCORES.clear()
T._add(1, "promo", -1); a = T.score(1)[0]
T._add(1, "fresh", -1); T._add(1, "empty", -1); b = T.score(1)[0]
T._add(2, "fresh", -1); c = T.score(2)[0]
T._add(1, "dup", -2); d = T.score(1)[0]
ok = (a, b, c, d) == (45, 70, 0, 130) and T.PROMO_RX.search("بیا عضو شو") and not T.PROMO_RX.search("سلام خوبین")
print("PF score=" + ("OK" if ok else "FAIL %s" % ((a, b, c, d),)))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF score=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-tabchi-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$APP/wprofile_guard.py" "$BK/"; [ -f "$APP/wtabchi.py" ] && cp -a "$APP/wtabchi.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wprofile_guard.py" "$APP/wprofile_guard.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wtabchi.py" "$APP/wtabchi.py"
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
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  TB2=$(q "select count(*) from sqlite_master where name like 'wk_tb_%'")
  ON=$(q "select count(*) from groups where coalesce(json_extract(settings,'$.tabchi'),1)=1")
  say "${G}TABCHI_LIVE${N} tables=$TB2/4 groups_with_tabchi_on=$ON backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$BK/wprofile_guard.py" "$APP/"; if [ -f "$BK/wtabchi.py" ]; then cp -a "$BK/wtabchi.py" "$APP/"; else rm -f "$APP/wtabchi.py"; fi; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
