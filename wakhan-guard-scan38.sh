#!/usr/bin/env bash
# WAKHAN Guard — read only. Shows the code behind «تنظیم مالک» (who may name an owner), the group lock, the cleaning commands and where people who started the bot are kept.
# Changes nothing. No token, key, message, name or id of a person is printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/-?\b[0-9]{8,}\b/N/g'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
trap 'echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"' EXIT
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
cd "$APP" || exit 1
ctx(){ # file, pattern, lines before, lines after, at most N places
  grep -nE "$2" "$1" 2>/dev/null | head -"${5:-3}" | cut -d: -f1 | while read -r n; do a=$((n>$3?n-$3:1)); echo "-- $1:$n"; sed -n "${a},$((n+$4))p" "$1" | cut -c1-230; done; }
{
echo "bot=$(systemctl is-active wakhan-guard) mini=$(sed -n 's/^MINI_REV = //p' wmini.py)"
echo "## owner: where"; grep -nE "مالک اصلی|تنظیم مالک|حذف مالک|مالک\+|لیست مالک" *.py | grep -v "^wmini" | cut -c1-200 | head -40
F=$(grep -lE "مالک اصلی" *.py | grep -v "^wmini" | head -3)
for f in $F; do echo "## owner: $f"; sha256sum "$f" | cut -c1-16; grep -nE "^(async )?def |^[A-Z_]+ ?=" "$f" | cut -c1-170 | head -70; ctx "$f" "مالک اصلی" 30 12 4; ctx "$f" "def (is_owner|present|owners|primary|add_owner|set_owner|can_set|authorized)\(" 1 14 8; done
echo "## owner: tables"; grep -hoE "create table if not exists [a-z_]*own[a-z_]*\([^)]*\)" *.py | sort -u | cut -c1-260
echo "## owner: used by"; grep -nE "\b(wowners|wco_owner|wgowner|O)\.(is_owner|present|owners|primary)\(" *.py | cut -c1-170 | head -30; grep -nE "^import .*own|^from .*own| as O\b" *.py | cut -c1-140 | head -20
echo "## lock group"; ctx bot.py '"lockall"' 2 2 3; ctx bot.py 'cmd == "lockall"|cmd in \("lockall"' 3 22 2; ctx bot.py "can_send_messages=True, can_send_audios" 6 8 1
echo "## cleaning"; grep -nE "^(async )?def |^[A-Z_]+ ?=" wpurge.py 2>/dev/null | cut -c1-200 | head -60; grep -nE "پاکسازی" bot.py wpurge.py wpanel.py 2>/dev/null | cut -c1-200 | head -30
echo "## people who started"; "$APP/venv/bin/python" - <<'PY'
import sqlite3
c = sqlite3.connect("file:/home/ubuntu/wakhan/data/wakhan.db?mode=ro", uri=True, timeout=20)
for name, sql in c.execute("select name, sql from sqlite_master where type='table' order by name"):
    low = (sql or "").lower()
    if any(k in name.lower() for k in ("user", "start", "pm", "people", "member", "lang", "seen", "priv")) or "user_id integer primary key" in low:
        try: n = c.execute('select count(*) from "%s"' % name).fetchone()[0]
        except Exception: n = "?"
        print("T %s rows=%s | %s" % (name, n, " ".join((sql or "").split())[:230]))
PY
grep -nE "CommandStart|Command\(\"start\"|commands=\[\"start\"|== \"/start\"|startswith\(\"/start\"" *.py | cut -c1-190 | head -12
} 2>&1 | sed -E "$RED"
