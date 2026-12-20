#!/usr/bin/env bash
# WAKHAN Guard — item 3: porn-site links. About a million adult domains (3 public lists, refreshed weekly) are
# checked in every link of a message: text, caption, hidden links, buttons, link preview. A hit is handled like
# porn media (deleted + the group's porn punishment). Big platforms (t.me, YouTube, Instagram …) are never blocked.
# Touches: bot.py (2 small inserts), new wkdomains.py + wk-porndomains-update.py, data/porndomains.npy, a weekly timer.
# Backup first; any failure restores the old bot.py and restarts the old bot.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=d2fd918653dc2da64a685611cc5e95d9caab3aa4
SHA_MOD=7e43207c1523a662e2f421bf813f1f94e7ad9727bc60ac3343db18891c779a38
SHA_UPD=45cb18f6ee275adb784279347d0b026b1e5164ae77fa643dfbdf70896110d4b7
SHA_PATCH=5401989b92d9789c3ae1d8eae43ffa2f1c10e9fd5ac227cac5a25928923ecee7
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
for f in wkdomains.py:$SHA_MOD wk-porndomains-update.py:$SHA_UPD patch_domains.py:$SHA_PATCH; do
  n=${f%%:*}; h=${f##*:}
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/$n" "$RAW/$CODE_COMMIT/guardap/$n" \
    && echo "$h  $TMP/$n" | sha256sum -c --quiet - || { say "FAIL download/sha $n"; exit 1; }
done
chown -R "$OWN" "$TMP"

# 1. the domain list (first build, as the bot user)
mkdir -p "$APP/data"; chown "$OWN" "$APP/data"
L=$(sudo -u "$U" timeout 600 "$PY" "$TMP/wk-porndomains-update.py" "$APP" 2>&1 | tail -4)
while IFS= read -r l; do say "  $l"; done <<< "$L"
grep -q "DOMAINS_OK" <<< "$L" || [ -s "$APP/data/porndomains.npy" ] || { say "${R}FAIL domain list (nothing changed)${N}"; exit 1; }

# 2. staging copy: patch + compile + test
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wkdomains.py" "$TMP/stage/" && ln -s "$APP/data" "$TMP/stage/data"
P=$(python3 "$TMP/patch_domains.py" "$TMP/stage" 2>&1 | tail -1); say "patch=$P"
grep -q "^DOM_OK" <<< "$P" || { say "FAIL patch (nothing changed)"; exit 1; }
chown -R "$OWN" "$TMP/stage"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile; py_compile.compile("bot.py", doraise=True); print("PF compile=OK")
from types import SimpleNamespace as NS
import wkdomains as W
def M(text, url=None):
    ents = [NS(type="text_link", url=url)] if url else []
    return NS(text=text, entities=ents, caption=None, caption_entities=None, reply_markup=None, link_preview_options=None)
cases = [(M("https://www.pornhub.com/x"), "pornhub.com"), (M("xvideos.com"), "xvideos.com"), (M("x", "https://es.xnxx.com/a"), "xnxx.com"),
         (M("https://t.me/a https://youtube.com/watch?v=1 google.com"), None), (M("سلام report.pdf"), None)]
ok = all(W.hit(m) == want for m, want in cases)
print(f"PF links={'OK' if ok else 'FAIL'} domains={len(W._S['arr'])}")
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF links=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }

# 3. weekly refresh (Sunday ~04:50, as the bot user)
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/wk-porndomains-update.py" "$APP/wk-porndomains-update.py"
cat > /etc/systemd/system/wakhan-porndomains.service <<EOF
[Unit]
Description=Refresh the Wakhan Guard porn-domain list
[Service]
Type=oneshot
User=$U
Nice=15
ExecStart=$PY $APP/wk-porndomains-update.py $APP
EOF
cat > /etc/systemd/system/wakhan-porndomains.timer <<EOF
[Unit]
Description=Weekly refresh of the Wakhan Guard porn-domain list
[Timer]
OnCalendar=Sun 04:50
RandomizedDelaySec=1800
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload && systemctl enable --now wakhan-porndomains.timer >/dev/null 2>&1
say "timer=$(systemctl is-active wakhan-porndomains.timer)"

# 4. switch + restart; any problem -> old bot.py back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-dom-$TS"; mkdir -p "$BK"; cp -a "$APP/bot.py" "$BK/"
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/wkdomains.py" "$APP/wkdomains.py"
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
TB=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  say "${G}DOM_LIVE — porn-site links are checked now${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB)"
  journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/bot.py" "$APP/bot.py"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old bot.py restored)"
  exit 1
fi
