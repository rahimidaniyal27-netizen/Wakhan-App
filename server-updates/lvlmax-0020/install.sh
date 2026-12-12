#!/usr/bin/env bash
# WAKHAN — founder level to MAX (owner request 2026-12-13 00:03).
# Uses the app's own level rules (wakhan_me: MAX_LEVEL, level_of). Finds the one account whose role is 'owner',
# backs up the database, then adds the missing XP as an owner correction (src='fix' in wme_xp_log, like /api/app/level/admin).
# Rollback: bash install.sh --rollback   (removes exactly the XP this script added)
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
cd "$A" || exit 1
mkdir -p /opt/wakhan-backups
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
"$PY" - "$A" "${1:-}" <<'PYX'
import sqlite3, sys, os, time, json, datetime
A, mode = sys.argv[1], sys.argv[2]
sys.path.insert(0, A)
DB = os.path.join(A, 'data/music.db')
MARK = '/opt/wakhan-backups/lvlmax-0020.json'
c = sqlite3.connect(DB, timeout=10)
if mode == '--rollback':
    m = json.load(open(MARK))
    with c:
        c.execute("DELETE FROM wme_xp_log WHERE uid=? AND src='fix' AND ref=?", (m['uid'], m['ref']))
        c.execute('UPDATE wme_xp SET xp=MAX(0, xp-?) WHERE uid=?', (m['delta'], m['uid']))
    print('ROLLBACK_OK uid=%s removed=%s xp_now=%s' % (m['uid'], m['delta'], c.execute('SELECT xp FROM wme_xp WHERE uid=?', (m['uid'],)).fetchone()))
    sys.exit(0)
try:
    from wakhan_me import MAX_LEVEL, level_of
except Exception as e:
    print('FAIL import wakhan_me', str(e)[:120]); sys.exit(1)
def lv(x):
    r = level_of(x); return int(r['level'] if isinstance(r, dict) else r)
# smallest XP that reaches MAX_LEVEL, using the app's own curve
lo, hi = 0, 1
while lv(hi) < MAX_LEVEL and hi < 10**12: hi *= 2
if lv(hi) < MAX_LEVEL: print('FAIL curve never reaches', MAX_LEVEL); sys.exit(1)
while lo < hi:
    mid = (lo + hi) // 2
    if lv(mid) >= MAX_LEVEL: hi = mid
    else: lo = mid + 1
target = lo
# the owner account: a 'role' column with value 'owner' (wakhan_me_more maps owner → founder)
owners = set()
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'"):
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % t)]
    if 'role' in cols:
        idc = next((x for x in ('uid', 'user_id', 'id') if x in cols), None)
        if idc:
            try:
                for (u,) in c.execute('SELECT "%s" FROM "%s" WHERE role=?' % (idc, t), ('owner',)):
                    if u: owners.add((t, int(u)))
            except Exception:
                pass
import re
team = {(t, u) for t, u in owners if re.search(r'ctl|team|staff|admin|role', t, re.I)}
uids = sorted({u for _, u in (team or owners)})
print('MAX_LEVEL', MAX_LEVEL, 'xp_needed', target, 'owner_rows', sorted(owners)[:6])
if len(uids) != 1:
    print('STOP owner account not unique — nothing changed'); sys.exit(2)
uid = uids[0]
row = c.execute('SELECT xp FROM wme_xp WHERE uid=?', (uid,)).fetchone(); cur = int(row[0]) if row else 0
print('owner', uid, 'xp', cur, 'level', lv(cur))
if lv(cur) >= MAX_LEVEL:
    print('ALREADY_MAX'); sys.exit(0)
bk = '/opt/wakhan-backups/lvlmax-%s.db' % time.strftime('%Y%m%d-%H%M%S')
b = sqlite3.connect(bk); c.backup(b); b.close()
delta, now = target - cur, int(time.time())
ref = 'lvlmax-0020:%d' % now
try:
    with c:
        c.execute('INSERT INTO wme_xp_log(uid, src, ref, delta, day, ts) VALUES(?,?,?,?,?,?)', (uid, 'fix', ref, delta, datetime.date.today().isoformat(), now))
        if row:
            c.execute('UPDATE wme_xp SET xp=xp+?, ts=? WHERE uid=?', (delta, now, uid))
        else:
            c.execute('INSERT INTO wme_xp(uid, xp, ts) VALUES(?,?,?)', (uid, delta, now))
except Exception as e:
    print('FAIL write', str(e)[:120], '— database unchanged (transaction rolled back)'); sys.exit(1)
new = int(c.execute('SELECT xp FROM wme_xp WHERE uid=?', (uid,)).fetchone()[0])
json.dump({'uid': uid, 'delta': delta, 'ref': ref, 'backup': bk}, open(MARK, 'w'))
print('LVLMAX_OK uid=%s xp %s→%s level %s→%s backup %s' % (uid, cur, new, lv(cur), lv(new), bk))
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
