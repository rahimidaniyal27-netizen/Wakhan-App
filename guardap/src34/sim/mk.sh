#!/usr/bin/env bash
# builds the made-up server for the simulation of wakhan-guard-mini34.sh: $1 = 32 | 33 (the revision that is "installed")
S=/home/claude/new36/m34/sim; R=/home/claude/new36/repo; B=97dbc94bc4b37ede5582e23f4602aef49b1adb16
rm -rf "$S/app" /var/tmp/wk-mini34; mkdir -p "$S/app/data" "$S/app/wkgames/ui" "$S/app/venv/bin"; rm -f "$S"/mode "$S"/nostart "$S"/calls.log "$S"/journal.txt
cd "$S/app" && git -C "$R" show $B:guardap/wmini.py > wmini.py && git -C "$R" show $B:guardap/mini.html > mini.html && git -C "$R" show $B:guardap/wmini_tr.py > wmini_tr.py && cp "$R/guardap/wpanel.py" . && echo "# bot" > bot.py && echo "# web" > web.py
[ "$1" = 32 ] && sed -i 's/^MINI_REV = 33$/MINI_REV = 32/' wmini.py
ln -s "$(command -v python3)" venv/bin/python
printf 'BOT_TOKEN=123456:SIMtokenSIMtokenSIMtokenSIMtokenSIM\nOWNER_ID=777\n' > .env
python3 - <<'PY'
import sqlite3, time
c = sqlite3.connect("data/wakhan.db"); now = int(time.time())
c.executescript("""create table groups(chat_id, paid_until); create table wk_seen(chat_id, user_id, ts, joined, name, username); create table wk_stat_user(chat_id, user_id, day, n, name);
create table wakhan_manual_warns(chat_id, user_id, n); create table wk_join(chat_id, user_id, state, ts); create table wk_report(chat_id, status); create table wk_review(chat_id, status, action, ts); create table wk_abm_case(chat_id, state, ts);""")
c.execute("insert into groups values(-1001, ?)", (now + 9e6,))
for i in range(40): c.execute("insert into wk_seen values(-1001,?,?,?,?,?)", (100 + i, now - i, now - 1e6, "n%d" % i, "u%d" % i))
c.execute("insert into wk_stat_user values(-1001,100,?,5,'n')", (time.strftime("%Y-%m-%d"),)); c.execute("insert into wakhan_manual_warns values(-1001,101,2)"); c.commit()
PY
