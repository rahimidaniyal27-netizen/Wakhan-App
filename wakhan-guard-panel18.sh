#!/usr/bin/env bash
# WAKHAN Guard — panel rev 18 (porn review; log channel; forced channel note; automatic replies; newcomer period; «گزارش» to admins; owner helper card; «آمار» cards; truth-or-dare lobby; dice shows the thrower; «بازی» menu; games; «ترجمه»; «یادآوری»; «تگ» picker + persistent tags, reply mode; short welcome; coloured buttons): «راهنما» and «تنظیمات» as private in-group panels (visible only to the opener), per-admin rights
# («دسترسی مدیران»), five-state locks (آزاد/پاک/اخطار/سکوت/بن) with 8 new lock types, presets, confirm + undo, mute/ban lists,
# «پیکربندی», «حذف N», «قفل گروپ 23 تا 7», full «ویژه» (free from every lock except porn).
# Adds wpanel.py and one hook line in bot.py. Backup first; automatic rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=e4734b345ba82e0bc2096c566dc9dc292a72091c
SHA_MOD=9f0034eb69da483a8df01dbbc48db7d5c3a5b94ea93e2db5efd4e744c857ec84
SHA_TAG=d4e537e79c418aee8df5a9c84d9eab22c291613d01c357f20da28be755eb968b
SHA_REM=ff71ece70a77650d0d62e1d6f3d97dbb8e0ac2f5caaf7645e4a2554f63999c54
SHA_TR=0a248c72b0ca2016fd4c0654c98724f7b695f58b88327be13b56a3d003c2cfdc
SHA_G1=c59c64b0c20996cd366cc1471d4e53d65d925b2608eb56110705a944ecf3adf8
SHA_G2=3125311c8d5448e4d6db150a4f92de72e8ddacc04c623ac93e87b03785ca9e69
SHA_G3=8b423a0ae526a16116639987b5e67b06ac0cb4c571c7d340cc0767bc3dd5d2dc
SHA_ST=5b60260f063f79c47147b547ecb9fd685c1c8d2dea1c78a1455af80fb6644f17
SHA_OW=d7eb40621e80ac61b6a36dcffc03e0d4ef6060c8570d975ba3b304f6eded9917
SHA_RP=9f741b6d004971c823d7ffe538bfaa7a27fff8f11d8f4d2fdb722148de07d202
SHA_NB=a06c80a2412f198849d058f0540ff88aacf43a93d648326583bc6cd2e20e8a1b
SHA_RY=f4b05b3a0a76b97bda068ee53978eae03bed601d1fc7f165fad7753ea1384b8e
SHA_FC=fa1731782dac6017d9a6c6f2f353a7706a8d36bbe35377ff9dfdf7b6f6a3e89b
SHA_LG=f1506019abaacf1756d43cc7dfc93f3212089e082dbd20d223946dfb9dae72cb
SHA_RV=f4b2485c2cef3067d08fdf756f504ae00f268951d7aec4459ca31953e51f845c
SHA_PATCH=4fd3b9531d1436f997c5b4acbc75928fb63f21871783f537b77022a184d79ef2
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
get guardap/wpanel.py "$TMP/wpanel.py" "$SHA_MOD" || { say "FAIL download/sha wpanel"; exit 1; }
get guardap/wtag.py "$TMP/wtag.py" "$SHA_TAG" || { say "FAIL download/sha wtag"; exit 1; }
get guardap/wremind.py "$TMP/wremind.py" "$SHA_REM" || { say "FAIL download/sha wremind"; exit 1; }
get guardap/wtrans.py "$TMP/wtrans.py" "$SHA_TR" || { say "FAIL download/sha wtrans"; exit 1; }
get guardap/wgames.py "$TMP/wgames.py" "$SHA_G1" || { say "FAIL download/sha wgames"; exit 1; }
get guardap/wgames_data.py "$TMP/wgames_data.py" "$SHA_G2" || { say "FAIL download/sha wgames_data"; exit 1; }
get guardap/patch_games.py "$TMP/patch_games.py" "$SHA_G3" || { say "FAIL download/sha patch_games"; exit 1; }
get guardap/wstats.py "$TMP/wstats.py" "$SHA_ST" || { say "FAIL download/sha wstats"; exit 1; }
get guardap/wowner.py "$TMP/wowner.py" "$SHA_OW" || { say "FAIL download/sha wowner"; exit 1; }
get guardap/wreport.py "$TMP/wreport.py" "$SHA_RP" || { say "FAIL download/sha wreport"; exit 1; }
get guardap/wnewbie.py "$TMP/wnewbie.py" "$SHA_NB" || { say "FAIL download/sha wnewbie"; exit 1; }
get guardap/wreply.py "$TMP/wreply.py" "$SHA_RY" || { say "FAIL download/sha wreply"; exit 1; }
get guardap/wfch.py "$TMP/wfch.py" "$SHA_FC" || { say "FAIL download/sha wfch"; exit 1; }
get guardap/wlog.py "$TMP/wlog.py" "$SHA_LG" || { say "FAIL download/sha wlog"; exit 1; }
get guardap/wreview.py "$TMP/wreview.py" "$SHA_RV" || { say "FAIL download/sha wreview"; exit 1; }
get guardap/patch_panel.py "$TMP/patch_panel.py" "$SHA_PATCH" || { say "FAIL download/sha patch"; exit 1; }
if [ -f "$APP/wreview.py" ] && [ -f "$APP/wlog.py" ] && [ -f "$APP/wfch.py" ] && [ -f "$APP/wreply.py" ] && [ -f "$APP/wnewbie.py" ] && [ -f "$APP/wreport.py" ] && [ -f "$APP/wowner.py" ] && [ -f "$APP/wstats.py" ] && [ "$(sha256sum < "$APP/wgames.py" 2>/dev/null)" = "$(sha256sum < "$TMP/wgames.py")" ] && grep -q poll_answer "$APP/bot.py" && [ -f "$APP/wtrans.py" ] && [ -f "$APP/wremind.py" ] && [ -f "$APP/wtag.py" ] && [ -f "$APP/wpanel.py" ] && [ "$(sha256sum < "$APP/wpanel.py")" = "$(sha256sum < "$TMP/wpanel.py")" ]; then say "already installed; nothing to do"; exit 0; fi
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wpanel.py" "$TMP/stage/wpanel.py" && cp "$TMP/wtag.py" "$TMP/stage/wtag.py" && cp "$TMP/wremind.py" "$TMP/stage/wremind.py" && cp "$TMP/wtrans.py" "$TMP/stage/wtrans.py" && cp "$TMP/wgames.py" "$TMP/wgames_data.py" "$TMP/wstats.py" "$TMP/wowner.py" "$TMP/wreport.py" "$TMP/wnewbie.py" "$TMP/wreply.py" "$TMP/wfch.py" "$TMP/wlog.py" "$TMP/wreview.py" "$TMP/stage/" && { [ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$TMP/stage/"; true; }
chown -R "$OWN" "$TMP"
PATCH=$(cd "$TMP/stage" && sudo -u "$U" python3 "$TMP/patch_panel.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$PATCH"
grep -q "PANEL_OK" <<< "$PATCH" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PATCH2=$(cd "$TMP/stage" && sudo -u "$U" python3 "$TMP/patch_games.py" "$TMP/stage" 2>&1 | tail -1); say "patch2=$PATCH2"
grep -q "GAMES_OK" <<< "$PATCH2" || { say "${R}PATCH_FAIL — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys
py_compile.compile("bot.py", doraise=True)
py_compile.compile("wpanel.py", doraise=True)
py_compile.compile("wtag.py", doraise=True)
py_compile.compile("wremind.py", doraise=True)
py_compile.compile("wtrans.py", doraise=True)
py_compile.compile("wgames.py", doraise=True)
py_compile.compile("wgames_data.py", doraise=True)
py_compile.compile("wstats.py", doraise=True)
py_compile.compile("wowner.py", doraise=True)
py_compile.compile("wreport.py", doraise=True)
py_compile.compile("wnewbie.py", doraise=True)
py_compile.compile("wreply.py", doraise=True)
py_compile.compile("wfch.py", doraise=True)
py_compile.compile("wlog.py", doraise=True)
py_compile.compile("wreview.py", doraise=True)
try:
    import wkidcard, os
    print("PF card_fonts=%d raqm=%s" % (len([x for x in os.listdir(wkidcard.FONTS) if x.endswith(".ttf")]), wkidcard.RAQM))
except Exception as e:
    print("PF card_fonts=FAIL %s" % type(e).__name__)
import wgames_data
print("PF games words=%d quiz=%d riddles=%d" % (sum(len(v) for v in wgames_data.WORDS.values()), len(wgames_data.QUIZ), len(wgames_data.RIDDLES)))
sys.path.insert(0, ".")
import wpanel
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 18 else "FAIL"))
print("PF locks=%d rights=%d" % (len(wpanel.LK), len(wpanel.RIGHTS)))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

q(){ sudo -u "$U" python3 -c 'import sqlite3,sys;print(sqlite3.connect("file:"+sys.argv[1]+"?mode=ro",uri=True).execute(sys.argv[2]).fetchone()[0])' "$APP/data/wakhan.db" "$1" 2>/dev/null || echo "?"; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel18-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"; [ -f "$APP/wpanel.py" ] && cp -a "$APP/wpanel.py" "$BK/"; [ -f "$APP/wtag.py" ] && cp -a "$APP/wtag.py" "$BK/"; [ -f "$APP/wremind.py" ] && cp -a "$APP/wremind.py" "$BK/"; [ -f "$APP/wtrans.py" ] && cp -a "$APP/wtrans.py" "$BK/"; for f in wgames.py wgames_data.py wstats.py wowner.py wreport.py wnewbie.py wreply.py wfch.py wlog.py wreview.py; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wpanel.py" "$APP/wpanel.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wtag.py" "$APP/wtag.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wremind.py" "$APP/wremind.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wtrans.py" "$APP/wtrans.py"
for f in wgames.py wgames_data.py wstats.py wowner.py wreport.py wnewbie.py wreply.py wfch.py wlog.py wreview.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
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
PW=$(grep -c "panel:" <<< "$J")
PR=$(grep -c "panel rev 18 ready" <<< "$J")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ]; then
  say "panel_ready=yes groups=$(q 'select count(*) from groups') restrict_table=$(q "select count(*) from sqlite_master where name='wk_restrict'") seen_table=$(q "select count(*) from sqlite_master where name='wk_seen'") remind_table=$(q "select count(*) from sqlite_master where name='wk_remind'") stats_table=$(q "select count(*) from sqlite_master where name='wk_stat_hour'")"
  FL=$(sudo -u "$U" "$PY" -c 'import json,urllib.request;d=json.load(urllib.request.urlopen(urllib.request.Request("https://api.ganjoor.net/api/ganjoor/hafez/faal",headers={"User-Agent":"WakhanGuard"}),timeout=15));print("OK" if d.get("plainText") else "empty")' 2>/dev/null || echo FAIL)
  say "hafez_api=$FL"
  GT=$(sudo -u "$U" "$PY" -c 'import json,urllib.request,urllib.parse;u="https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=fa&dt=t&q="+urllib.parse.quote("good morning");d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=15));print("OK" if d[0][0][0] else "empty")' 2>/dev/null || echo FAIL)
  AI=$(grep -qE '^(AI_KEY|GEMINI_KEY)=.+' "$APP/.env" && echo yes || echo no)
  say "translate_google=$GT ai_key=$AI"
  say "${G}PANEL18_LIVE${N} backup=$BK"
  say "${Y}NEXT: porn removals now appear in the log channel with review buttons${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB panel_errors=$PW ready=$PR)"
  grep -E "Error|Traceback|panel" <<< "$J" | tail -5 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/"; if [ -f "$BK/wpanel.py" ]; then cp -a "$BK/wpanel.py" "$APP/"; else rm -f "$APP/wpanel.py"; fi; if [ -f "$BK/wtag.py" ]; then cp -a "$BK/wtag.py" "$APP/"; else rm -f "$APP/wtag.py"; fi; if [ -f "$BK/wremind.py" ]; then cp -a "$BK/wremind.py" "$APP/"; else rm -f "$APP/wremind.py"; fi; if [ -f "$BK/wtrans.py" ]; then cp -a "$BK/wtrans.py" "$APP/"; else rm -f "$APP/wtrans.py"; fi; for f in wgames.py wgames_data.py wstats.py wowner.py wreport.py wnewbie.py wreply.py wfch.py wlog.py wreview.py; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
