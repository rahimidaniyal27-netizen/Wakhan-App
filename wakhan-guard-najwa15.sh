#!/usr/bin/env bash
# WAKHAN Guard — نجوا rev 15: card pictures at the separate signed address /wk/zp/<uid>.jpg?s=… (the /wk/up and /wk/api
# area keeps its login). Touches web.py + wnajwa.py; restarts guard and ZemZema. Backup first; auto rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=534f5b3710f12353ef1e30ca136235e2fdc04fe3
SHA_MOD=738df88e5e02c8c0826aac16523d32ca7dcf157f87fef80c2099e249ed75ef00
SHA_P=36a6430dd8ecc20010a3b4f5f6240c717c23c49397adcd3925b43198dcb8f5b1
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) zemzema=$(systemctl is-active wakhan-zemzema)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" && get guardap/patch_upsig3.py "$TMP/p.py" "$SHA_P" || { say "FAIL download/sha — nothing changed"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/stage/"
P=$(python3 "$TMP/p.py" "$TMP/stage" 2>&1 | tail -1); say "web=$P"
grep -q "^UPSIG3_OK" <<< "$P" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 60 "$PY" -c 'import py_compile,sys
for f in ("web.py","wnajwa.py","bot.py"): py_compile.compile(f, doraise=True)
sys.path.insert(0,".");import wnajwa;print("PF compile=OK rev=%d" % wnajwa.NAJWA_REV)' 2>&1 | grep "^PF")
say "$PF"; grep -q "PF compile=OK rev=15" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
[ -s "$APP/data/up.key" ] || { say "${R}FAIL data/up.key missing (run najwa14 first) — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-najwa15-$TS"; mkdir -p "$BK"; cp -a "$APP/web.py" "$APP/wnajwa.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/web.py" "$APP/web.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wnajwa.py" "$APP/wnajwa.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  grep -q "Run polling for bot" <<< "$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
ZZ=none
if systemctl cat wakhan-zemzema >/dev/null 2>&1; then systemctl restart wakhan-zemzema; sleep 8; ZZ=$(systemctl is-active wakhan-zemzema); fi
sleep 3
TB=$(journalctl -u "$SVC" -u wakhan-zemzema --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if ! { [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$ZZ" != failed ] && [ "$ZZ" != inactive ]; }; then
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok zemzema=$ZZ tracebacks=$TB)"
  journalctl -u "$SVC" -u wakhan-zemzema --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{5,15}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/web.py" "$BK/wnajwa.py" "$APP/"; systemctl restart "$SVC"; [ "$ZZ" != none ] && systemctl restart wakhan-zemzema; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"; exit 1
fi
L=$(cd "$APP" && sudo -u "$U" "$PY" -c 'import glob,os,sys;sys.path.insert(0,".");import wnajwa as N;N.APP["_dir"]=".";fs=sorted(glob.glob("data/zz_up/*.jpg"),key=os.path.getmtime);u=int(os.path.basename(fs[-1])[:-4]) if fs else 1;url=next((l.split("=",1)[1].strip().strip("\"'"'"'") for l in open(".env") if l.startswith("WEBAPP_URL=")),"") or "https://sub.kabulcafe.uk/wk/";print(N._up_url(url.rstrip("/")+"/",u))' 2>/dev/null)
LP="/wk/${L#*/wk/}"
say "local_signed=$(curl -s -o /dev/null -w '%{http_code} %{content_type}' --max-time 10 "http://127.0.0.1:10003$LP") local_unsigned=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:10003${LP%%\?*}") local_bad=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:10003${LP%%\?*}?s=bad")"
say "public_signed=$(curl -s -o /dev/null -w '%{http_code} %{content_type}' --max-time 15 "$L")"
say "zemzema=$ZZ"
say "${G}NAJWA15_LIVE${N} backup=$BK"
