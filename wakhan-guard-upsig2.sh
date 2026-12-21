#!/usr/bin/env bash
# WAKHAN Guard — card pictures for whispers: signed links (/wk/up/<uid>.jpg?s=…) open without login; the staff
# panel's own picture handler stays in charge of everything else. Touches web.py only. Backup first; auto rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=6b08e841d74aad9c64ab665fd9b5d08a0a3ee326
SHA_P=707d6bc37fdbbafe242a2364e5a8f02d7654d65c05def0e5b1184f8aa2a4fb9a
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
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/p.py" "$RAW/$CODE_COMMIT/guardap/patch_upsig2.py" \
  && echo "$SHA_P  $TMP/p.py" | sha256sum -c --quiet - || { say "FAIL download/sha — nothing changed"; exit 1; }
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/"
P=$(python3 "$TMP/p.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^UPSIG2_OK" <<< "$P" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 60 "$PY" -c 'import py_compile; py_compile.compile("web.py", doraise=True); print("PF compile=OK")' 2>&1)
say "$PF"; grep -q "PF compile=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
if [ ! -s "$APP/data/up.key" ]; then ( umask 077; head -c 32 /dev/urandom | od -An -tx1 | tr -d " \n" > "$APP/data/up.key" ); chown "$OWN" "$APP/data/up.key"; chmod 600 "$APP/data/up.key"; fi
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-upsig2-$TS"; mkdir -p "$BK"; cp -a "$APP/web.py" "$BK/"
if grep -q "already" <<< "$P"; then say "already installed"; else
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/web.py" "$APP/web.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  grep -q "Run polling for bot" <<< "$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if ! { [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; }; then
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  cp -a "$BK/web.py" "$APP/"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old web.py restored)"; exit 1
fi
fi
L=$(cd "$APP" && sudo -u "$U" "$PY" -c 'import glob,os,sys;sys.path.insert(0,".");import wnajwa as N;N.APP["_dir"]=".";fs=sorted(glob.glob("data/zz_up/*.jpg"),key=os.path.getmtime);u=int(os.path.basename(fs[-1])[:-4]) if fs else 1;url=next((l.split("=",1)[1].strip().strip("\"'"'"'") for l in open(".env") if l.startswith("WEBAPP_URL=")),"") or "https://sub.kabulcafe.uk/wk/";print(N._up_url(url.rstrip("/")+"/",u))' 2>/dev/null)
LP="/wk/${L#*/wk/}"
say "local_signed=$(curl -s -o /dev/null -w '%{http_code} %{content_type}' --max-time 10 "http://127.0.0.1:10003$LP") local_unsigned=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:10003${LP%%\?*}") local_bad=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:10003${LP%%\?*}?s=bad")"
say "public_signed=$(curl -s -o /dev/null -w '%{http_code} %{content_type}' --max-time 15 "$L")"
say "${G}UPSIG2_LIVE${N} backup=$BK"
