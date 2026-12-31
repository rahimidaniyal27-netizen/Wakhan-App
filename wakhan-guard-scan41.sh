#!/usr/bin/env bash
# WAKHAN Guard — read only. Shows the code that takes the pictures out of a film and the code that decides whether a message may be removed, plus counts of the log by kind.
# Changes nothing. No key, token, message, name or id of a person or a group is printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/-?\b[0-9]{8,}\b/N/g'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
trap 'echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"' EXIT
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
cd "$APP" || exit 1
fn(){ awk -v f="$2" '!p && $0 ~ "^(async )?def "f"\\("{p=1; print "-- " FILENAME " " f; print FNR": "$0; next} p&&/^[^ \t#)]/{exit} p&&NF{print FNR": "$0}' "$1" | cut -c1-230; }
{
echo "bot=$(systemctl is-active wakhan-guard) hyper=$(sed -n 's/^HYPER_REV = //p' wkhyper.py)"
sha256sum nsfw.py wexceptions.py | awk '{print "S",$2,substr($1,1,16)}'
echo "## film"; sed -n '1,26p' nsfw.py | cut -c1-200
for f in _frames _to_jpg classify_file aggregate image_indices scan_order read_images classify_images check; do fn nsfw.py $f; done
echo "## may it be removed"; for f in media_keys signature current may_enforce enforce_media; do fn wexceptions.py $f; done
echo "## who calls the media check"; grep -nE "media_of\(|media_pipeline\(" bot.py | cut -c1-200 | head -20
echo "## log by kind, 30 days"
sudo -u "$(stat -c %U bot.py)" venv/bin/python - <<'PY' 2>&1 | cut -c1-160
import sqlite3, time
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True, timeout=20)
print(" · ".join("%s %d" % (k, n) for k, n in c.execute("select kind, count(*) from logs where ts>=? group by 1 order by 2 desc limit 45", (int(time.time()) - 30 * 86400,))).replace("\n", " ")[:150] or "none")
for k, n in c.execute("select kind, count(*) from logs where ts>=? group by 1 order by 2 desc limit 45", (int(time.time()) - 30 * 86400,)): print("L", k, n)
PY
} 2>&1 | sed -E "$RED"
