#!/usr/bin/env bash
# WAKHAN Guard — panel rev 23 (wi18n.py): Pashto / English groups. Every panel text, button, toast, notice and callback answer of the
# panel modules is translated at the boundary for a group whose language is ps / en (names, links, numbers, emoji, HTML and «commands»
# are protected); each template is translated once (AI of «ترجمه», Google fallback) and kept in wk_i18n. Dari groups: nothing changes.
# «نمونه انگلیسی» / «نمونه پشتو» show the settings panel in that language without switching the group.
# Changes wpanel.py (22 -> 23), wbetray.py, wjoin.py, wlog.py; adds wi18n.py. bot.py is NOT touched. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=61d191c2258bde0c7c2d8b572dc5f697b6aae3e0
declare -A NEW=([wpanel.py]=7cd87fb54c465f356fc66c06f9eb9ec92c547afb3e28a455f6b9cdb71ab6807d [wi18n.py]=9aa27db461be64a6ec979e1870e921c5c463e1ce12b908a62cfcfcaa1bce8606
                [wbetray.py]=e3f65af0195dba38fb66b6516ddcc0018c3ff5adccf67f43ffe84b76fc629a1b [wjoin.py]=2aab6b8a40b54a178240ed3518dd8970eb4453a95a21a94c376a82b9968f7a4a
                [wlog.py]=511178c3e69617eafa48c1713b9c888f59f337954215ecfbd84f675f146bade5)
declare -A OLD=([wpanel.py]=70e29f9e0d8de69391f61a7415507098f0042cbb6f6fc04b81054b2575535484 [wbetray.py]=123a349ad7cfe6afe7226fd8b89a64fd7cb9d3e19a8799f8e764fc3282a5857f
                [wjoin.py]=ac421d87489de9619fb0b5d9c291e4c671a7eaca9d03ba28771ccc2876ddb527 [wlog.py]=bf3c43cbb5f7bc15d64e557cd9a10a35eeeaf503dde703e2b7f8fba71bb714a1)
FILES="wpanel.py wi18n.py wbetray.py wjoin.py wlog.py"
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
[ $done_all = 1 ] && { say "${G}PANEL23_LIVE already installed${N}"; exit 0; }
for f in "${!OLD[@]}"; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the rev 22 version — run panel 22 first; nothing changed${N}"; exit 1; }; done
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $FILES; do cp "$TMP/$f" "$TMP/stage/"; done && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
for f in ("bot.py", "wpanel.py", "wrank.py", "wbetray.py", "wjoin.py", "wshield.py", "wi18n.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wrank, wbetray, wjoin, wshield, wi18n, wlog
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 23 and wi18n.I18N_REV == 1 else "FAIL"))
tpl, sp = wi18n._template('<a href="tg://user?id=1">Ali</a> در 2 دقیقه «ترفیع» https://t.me/x')
ok = "Ali" not in tpl and "ترفیع" not in tpl and wi18n._fill(tpl, sp) == '<a href="tg://user?id=1">Ali</a> در 2 دقیقه «ترفیع» https://t.me/x' and bool(wpanel.PREVIEW_RX.match("نمونه انگلیسی"))
print("PF words=" + ("OK" if ok else "FAIL"))
try:
    import wai
    print("PF ai=%s" % ("ready" if wai.ready() else "no key (Google only)"))
except Exception as e:
    print("PF ai=missing %s" % type(e).__name__)
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF words=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel23-$TS"; mkdir -p "$BK"; for f in $FILES; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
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
PW=$(grep -c "panel:\|rank:\|betray:\|join:\|shield:\|i18n:" <<< "$J")
PR=$(grep -c "panel rev 23 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') i18n_table=$(q "select count(*) from sqlite_master where name='wk_i18n'")"
  say "${G}PANEL23_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the group write «نمونه انگلیسی» and «نمونه پشتو» (the first one takes a few seconds)${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel|rank|betray|join|shield|i18n" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $FILES; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
