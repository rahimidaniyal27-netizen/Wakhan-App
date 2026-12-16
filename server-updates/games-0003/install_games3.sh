#!/usr/bin/env bash
# WAKHAN — games pack 1 + 2 + 3 together (srv-games-0003). Same safety pattern as srv-games-0001 / 0002.
# Pack 3: the approved Ludo «blood system» (server side): per-pawn kill/hit counts, per-cell capture counts, damage stages 1-5 with their gameplay rules,
# the blood gate (home column opens at the first kill, locks again on a grave), execution on the 6th hit + grave, silent revenge (x2), board rot stage,
# «قبرستان من» records (new table wkg_graves, new route GET /api/app/games/graves, own graves only), and the 8-coin «blood price» (coin matches only,
# moved between two payouts of the same pot at settle; nothing is ever minted; friendly matches move no coins).
# Starts from ANY of: audited games0239 / pack 1 / pack 2 (or already pack 3). Changes ONLY wakhan_games/: common.py ludo.py service.py coins.py social.py.
# Protected files, VPN, Xray and afghan-guard are not touched. No .env keys (optional read-only DB settings in wkm_settings:
# games_invite_seconds games_rematch_seconds games_link_seconds games_min_moves games_pair_daily_cap games_stake_max). «لعل» is never touched.
# New table, only with CREATE IF NOT EXISTS: wkg_graves (plus the pack 2 tables if missing). Wallet tables are only READ at install time.
# Backs up first, rolls back automatically on any failure. The database is NEVER restored; its read-only snapshot is kept.
# Run as root:  bash install_games3.sh
set -Eeuo pipefail
# A (app folder) is found from the running service below (step 0a); WK_A overrides it
SVC=wakhan-app
PORT=10010
PIN="89133faae6f452b33a7698ac7604150b0d2db99f"                                                                                      # full 40-char commit sha, filled in before the owner sees the script
BASE="https://raw.githubusercontent.com/rahimidaniyal27-netizen/wakhan-app/$PIN/server-updates/games-0003"
declare -A NEWSHA=( [common.py]="b18413a8e0de84b84a85026933cd8dfaee302f8973c98d36933306ed406ca79f" [ludo.py]="617a3f6d8c96458792fea20f2d3426f0c3dc8a65ebb963a8ee9d92a509743a2b" [service.py]="d135f9ac6c4c2dc99cc1d1e5a2241f3bda4850b3a6931c4f12f312e62682f51f" [coins.py]="ea40da262443fc3fb5af5ccba6067ff1bd99d9c62a2d9f96784ba83e64f33e26" [social.py]="417828f706fb38e70e06b069a8138371eff13b469fcdcf12a4c70f8132d52bfc" )
CHANGED="common.py ludo.py service.py coins.py social.py"      # all five are written
NEWFILES="coins.py social.py"                                   # absent in the games0239 and pack 1 states (a rollback removes them again)
# the 8 files this pack never changes (first 12 hex chars of sha256): must match in BOTH starting states
declare -A KEEP=( [__init__.py]=bf9b47af2188 [catalog.py]=eb496e81c71b [chess_game.py]=19159ae7bd38 [fiskot.py]=4547d457f17c [maps.py]=c356ac364a38 [ono.py]=d04e1e3d9a91 [rankings.py]=f0c1c8c391f1 [world.py]=8618fe73f634 )
# starting states for the files this pack replaces: A = audited 0.2.39 (12 chars), P1 = pack 1 (full sha256), P2 = pack 2 (full sha256; coins.py and social.py exist only here)
declare -A OLD12=( [common.py]=cbc788154fbe [ludo.py]=13e473614055 [service.py]=489185061782 )
declare -A PACK1=( [ludo.py]="6df5d800ceee9e6173b8484a1c917052d0844a54131656594ab2e5150c221b04" [service.py]="9358ac96c4771faf15c272d65b2c07e4e4d9845795725f04f80f15b1083b13b3" [common.py]="171d9536c2e4f199b8bb960673028c2c66c885641f6e21f1fc9a227fdbc7dd56" )
declare -A PACK2=( [common.py]="b18413a8e0de84b84a85026933cd8dfaee302f8973c98d36933306ed406ca79f" [ludo.py]="2c29afe479307c57e0783a52cf4633d68305e0b6e43b902eb186681e1ba80b80" [service.py]="b7d8918d8b58770c64380a183ef9906c729ad46fd1084d1260aa17989fa9a748" [coins.py]="ea40da262443fc3fb5af5ccba6067ff1bd99d9c62a2d9f96784ba83e64f33e26" [social.py]="417828f706fb38e70e06b069a8138371eff13b469fcdcf12a4c70f8132d52bfc" )
Y='\033[1;33m'; GR='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
TS=$(date +%Y%m%d-%H%M%S); BK=${WK_BK:-/opt/wakhan-backups}/srvgames3-$TS; TMP=$(mktemp -d)
MAINPID=$$
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$@" || true; }
sha(){ sha256sum "$1" 2>/dev/null | cut -c1-16 || true; }
PROT="wakhan_community_v70.py native_chat.py wakhan_salon.py wakhan_archive.py wakhan_control.py"

# before the backup exists: any failure only stops, nothing was changed
trap 'say "STOP: unexpected error at line $LINENO (nothing changed)"; finish 1' ERR
trap 'say "STOP: interrupted (nothing changed)"; finish 1' INT TERM HUP

[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { say "STOP: commit pin not set in this script (nothing changed)"; finish 1; }
# 0a. find the LIVE app folder from the running service (read-only; nothing is changed here). Two layouts are possible:
#     (1) code in /opt/wakhan-app-0.2.11-li9z037x, python from /opt/wakhan-app-stage-*/.venv (the layout srv-goals-0001 / srv-rx-0001 were installed into);
#     (2) code + venv in one folder. Order: WK_A (manual) > folder the running python imports from (its script folder, or its cwd for -m/-c)
#     > the unit's WorkingDirectory > the known default. Only an /opt/wakhan-app-* folder with wakhan_shop.py and data/music.db is accepted.
app_ok(){ [ -n "$1" ] && [ -d "$1" ] && [ -f "$1/wakhan_shop.py" ] && [ -f "$1/data/music.db" ]; }
svc_prop(){ systemctl show -p "$1" "$SVC" 2>/dev/null | sed -n "s/^$1=//p" | head -1 || true; }
SPID=$(svc_prop MainPID); SWD=$(svc_prop WorkingDirectory); SWD=${SWD#[-!+]}
IROOT=""
if [[ "${SPID:-0}" =~ ^[1-9][0-9]*$ ]] && [ -r "/proc/$SPID/cmdline" ]; then
  PCWD=$(readlink -f "/proc/$SPID/cwd" 2>/dev/null || true)
  ARGV=(); mapfile -d '' -t ARGV < "/proc/$SPID/cmdline" || true
  IROOT="$PCWD"; i=1
  while [ "$i" -lt "${#ARGV[@]}" ]; do
    a=${ARGV[$i]}
    case "$a" in
      -m|-c) IROOT="$PCWD"; break;;
      -W|-X) i=$((i+2));;
      -*) i=$((i+1));;
      *) case "$a" in /*) s="$a";; *) s="$PCWD/$a";; esac
         IROOT=$(dirname "$(readlink -f "$s" 2>/dev/null || echo "$s")"); break;;
    esac
  done
fi
if [ -n "${WK_A:-}" ]; then A=$WK_A; FROM="WK_A"
elif app_ok "$IROOT"; then A=$IROOT; FROM="running service"
elif app_ok "$SWD"; then A=$SWD; FROM="WorkingDirectory"
else A=/opt/wakhan-app-0.2.11-li9z037x; FROM="default"; fi
A=$(readlink -f "$A" 2>/dev/null || echo "$A")
[[ "$A" =~ ^/opt/wakhan-app-[A-Za-z0-9._-]+$ ]] || { say "STOP: app folder $A is not an /opt/wakhan-app-* folder (nothing changed)"; finish 1; }
app_ok "$A" || { say "STOP: app folder $A has no wakhan_shop.py or data/music.db (nothing changed)"; finish 1; }
if [ -n "$IROOT" ] && [ -f "$IROOT/wakhan_shop.py" ] && [ "$(readlink -f "$IROOT/wakhan_shop.py")" != "$(readlink -f "$A/wakhan_shop.py")" ]; then
  say "STOP: the running service loads $IROOT, not $A (nothing changed)"; finish 1; fi
say "app folder: $A (from: $FROM · service imports from: ${IROOT:-unknown} · WorkingDirectory: ${SWD:-none})"
G="$A/wakhan_games"
DB="$A/data/music.db"
cd "$A" 2>/dev/null || { say "STOP: app folder missing (nothing changed)"; finish 1; }
[ -d "$G" ] || { say "STOP: wakhan_games folder missing (nothing changed)"; finish 1; }
[ -f "$DB" ] || { say "STOP: database file not found (nothing changed)"; finish 1; }
PY=$(systemctl show -p ExecStart "$SVC" 2>/dev/null | grep -o '/[^ ;]*python[0-9.]*' | head -1 || true)
[ -n "$PY" ] && [ -x "$PY" ] || { say "STOP: service python not found (nothing changed)"; finish 1; }
case "$PY" in
  "$A"/*|*/venv/*|*/.venv/*|*/venvs/*|*/virtualenv/*) say "python: $PY (venv/app folder, OK)";;
  *) say "STOP: service python is $PY — not inside the app folder or a venv; refusing to run (nothing changed)"; finish 1;;
esac

# blood guard (pack 3): a match with the blood rules (executed pawns = token -3, gate state) must never be continued by older code. Counts LIVE matches with blood=true (read-only; unreadable counts as live).
blood_live(){ "$PY" -I - "$DB" <<'PYEOF' 2>/dev/null || echo 99
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=5)
print(c.execute("SELECT COUNT(*) FROM wkg_matches WHERE status IN ('waiting','starting','active') AND payload LIKE ?", ('%"blood":true%',)).fetchone()[0])
PYEOF
}

full(){ sha256sum "$1" | cut -d' ' -f1; }
twelve(){ sha256sum "$1" | cut -c1-12; }

# 0. already installed? (all 5 = new, the other 8 = audited): report, health check, exit without touching anything
DONE_ALREADY=1
for f in $CHANGED; do [ -f "$G/$f" ] && [ "$(full "$G/$f")" = "${NEWSHA[$f]}" ] || DONE_ALREADY=0; done
for f in "${!KEEP[@]}"; do [ -f "$G/$f" ] && [ "$(twelve "$G/$f")" = "${KEEP[$f]}" ] || DONE_ALREADY=0; done
if [ "$DONE_ALREADY" = 1 ]; then
  H0=$(code "http://127.0.0.1:$PORT/health")
  say "قبلاً نصب شده — فایل‌های بازی‌ها همین حالا نسخهٔ جدید هستند؛ چیزی تغییر نکرد (health $H0)"
  [ "$H0" = 200 ] && finish 0
  say "STOP: health is $H0 (nothing changed)"; finish 1
fi

# 1. starting state: the 8 untouched files are the audited ones, and the 5 replaced files are EXACTLY one known set: audited 0.2.39, pack 1 or pack 2 (anything else = stop)
for f in "${!KEEP[@]}"; do
  [ -f "$G/$f" ] || { say "STOP: $f missing in wakhan_games (nothing changed)"; finish 1; }
  [ "$(twelve "$G/$f")" = "${KEEP[$f]}" ] || { say "STOP: live $f is not the audited file (nothing changed)"; finish 1; }
done
S_A=1; S_P=1; S_2=1
for f in common.py ludo.py service.py; do
  [ -f "$G/$f" ] || { say "STOP: $f missing in wakhan_games (nothing changed)"; finish 1; }
  [ "$(twelve "$G/$f")" = "${OLD12[$f]}" ] || S_A=0
  [ "$(full "$G/$f")" = "${PACK1[$f]}" ] || S_P=0
  [ "$(full "$G/$f")" = "${PACK2[$f]}" ] || S_2=0
done
for f in $NEWFILES; do
  if [ -e "$G/$f" ]; then S_A=0; S_P=0; [ "$(full "$G/$f")" = "${PACK2[$f]}" ] || S_2=0; else S_2=0; fi
done
if [ "$S_A" = 1 ]; then START="audited 0.2.39"; elif [ "$S_P" = 1 ]; then START="pack 1"; elif [ "$S_2" = 1 ]; then START="pack 2"; else say "STOP: live common.py/ludo.py/service.py/coins.py/social.py are not exactly the audited 0.2.39 files, pack 1 or pack 2 (nothing changed)"; finish 1; fi
say "live wakhan_games = $START (all files match a known state)"

# 2. download (plain https, no auth header) + sha256 check
for f in $CHANGED; do
  curl -fsSL -m 60 "$BASE/$f" -o "$TMP/$f" || { say "STOP: download of $f failed (nothing changed)"; finish 1; }
  [ "$(full "$TMP/$f")" = "${NEWSHA[$f]}" ] || { say "STOP: sha256 mismatch for $f (nothing changed)"; finish 1; }
done
say "download + sha256 OK (5 files, plain https)"

# 3. wallet tables, READ-ONLY on the live database (opened with mode=ro): the exact shape the escrow code needs
"$PY" -I - "$DB" <<'PYEOF' || { say "STOP: coin tables are not as expected — no coin code installed (nothing changed)"; finish 1; }
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=5)
need = {'wm_coin_accounts': ('uid', 'balance'), 'wm_coin_ops': ('id', 'kind', 'uid', 'target', 'units', 'request_key', 'meta', 'ts'), 'wm_coin_entries': ('op', 'uid', 'delta')}
for t, cols in need.items():
    have = {r[1] for r in c.execute('PRAGMA table_info(%s)' % t)}
    miss = [x for x in cols if x not in have]
    assert have and not miss, 'table %s: missing %s' % (t, miss or 'table')
# insert shape: balance must have a DEFAULT, and no column we do not write may be NOT NULL without a default (else the escrow INSERT would fail)
ours = {'wm_coin_accounts': ('uid', 'balance'), 'wm_coin_ops': need['wm_coin_ops'], 'wm_coin_entries': need['wm_coin_entries']}
for t, cols in ours.items():
    for r in c.execute('PRAGMA table_info(%s)' % t):
        if r[1] not in cols and r[3] and r[4] is None and not r[5]:
            raise AssertionError('%s.%s is NOT NULL without default' % (t, r[1]))
bal = [r for r in c.execute('PRAGMA table_info(wm_coin_accounts)') if r[1] == 'balance'][0]
assert bal[4] is not None, 'wm_coin_accounts.balance has no DEFAULT at all'   # NOT NULL DEFAULT 0, or nullable with a default (the code COALESCEs)
assert str(bal[4]).strip().strip("'\"()") in ('0', '0.0'), 'wm_coin_accounts.balance DEFAULT is not 0: %r' % (bal[4],)   # a non-zero default would mint coins for the escrow row
uniq = False
for r in c.execute('PRAGMA index_list(wm_coin_ops)').fetchall():
    if r[2] and {x[2] for x in c.execute('PRAGMA index_info(%s)' % r[1])} == {'uid', 'request_key'}:
        uniq = True
assert uniq, 'wm_coin_ops has no UNIQUE(uid, request_key) — a second payment would not be blocked'
neg = c.execute('SELECT COUNT(*) FROM wm_coin_accounts WHERE balance<0 AND uid!=0').fetchone()[0]
assert neg == 0, 'negative balances exist'
esc = c.execute('SELECT balance FROM wm_coin_accounts WHERE uid=-9001').fetchone()
assert esc is None or esc[0] == 0, 'escrow account is not empty'
done = c.execute("SELECT COUNT(*) FROM wm_coin_ops WHERE kind LIKE 'games_%'").fetchone()[0]
print('coin tables OK: accounts=%d ops=%d game_ops=%d (read-only)' % (c.execute('SELECT COUNT(*) FROM wm_coin_accounts').fetchone()[0], c.execute('SELECT COUNT(*) FROM wm_coin_ops').fetchone()[0], done))
for t in ('wkg_matches', 'wka_accounts', 'wkm_settings'):
    assert c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone(), 'missing table ' + t
PYEOF
say "coin-table check OK (read-only): wm_coin_accounts / wm_coin_ops (unique key) / wm_coin_entries"

# 4. stage test: full copy of wakhan_games with the 5 new files, compile + import + Ludo + token + a coin escrow/payout on a throw-away in-memory database
mkdir -p "$TMP/stage" && cp -a "$G" "$TMP/stage/wakhan_games" && for f in $CHANGED; do cp "$TMP/$f" "$TMP/stage/wakhan_games/$f"; done
rm -rf "$TMP/stage/wakhan_games/__pycache__"
"$PY" -I -m py_compile "$TMP/stage/wakhan_games/common.py" "$TMP/stage/wakhan_games/ludo.py" "$TMP/stage/wakhan_games/service.py" "$TMP/stage/wakhan_games/coins.py" "$TMP/stage/wakhan_games/social.py" || { say "STOP: new files do not compile (nothing changed)"; finish 1; }
"$PY" -I - "$TMP/stage" <<'PYEOF' || { say "STOP: stage self-test failed (nothing changed)"; finish 1; }
import random, sqlite3, sys
sys.path.insert(0, sys.argv[1])
from wakhan_games import service, ludo, common, coins, social
s = ludo.create([1, 2, 3], random.Random(1), 0, dict(seed='a' * 32, turn_seconds=15))
assert s['deadline'] == 15 and common.AFK_LIMIT == 3
for _ in range(400):
    if s['result']:
        break
    s['connected'] = [True, False, True]
    ludo.tick(s, s['phase_at'] + 100, random.Random(2))
assert 'seed' not in ludo.view(s, 0, 1)
# pack 3: blood rules on a throw-away state (no database, no server)
b = ludo.create([1, 2, 3], random.Random(3), 0, dict(stake_kind='coins', stake_amount=100))
assert b['blood'] and len(b['cell_hits']) == 52 and b['gate'] == [False] * 3 and ludo.VERSION == 'ludo-wakhan-blood-1'
b.update(phase='move', die=6, turn=0)
b['tokens'][0][:] = [14, -1, -1, -1]
b['tokens'][1][:] = [7, -1, -1, -1]
b['hits'][1][0] = 5
ludo.move(b, 0, 0, 1)
assert b['tokens'][1][0] == ludo.GRAVE and len(b['graves']) == 1 and b['kills'][0] == 3 and b['gate'][0] is True and b['gate'][1] is False
assert ludo.legal(dict(b, die=6), 1, 6) == [1, 2, 3] and 'debts' not in ludo.view(b, 0, 1)
b['finished'] = [0, 1]; b['active'] = [2]
pz = ludo.prize(b, [0, 1, 2])
assert sum(pz['by_seat']) + pz['returned'] == 300 and min(pz['by_seat']) >= 0 and ludo.prize(dict(b, stake_kind='friendly', stake_amount=0), [0, 1, 2])['by_seat'] == [0, 0, 0]
assert 'wkg_graves' in open(service.__file__, encoding='utf8').read() and 'os.environ' not in open(ludo.__file__, encoding='utf8').read()
try:
    common.clean_settings(dict(stake_kind='chips', stake_amount=5), 'ludo')
    raise SystemExit('chips must be rejected')
except common.GameError as e:
    assert e.code == 'chips_unavailable'
key = b'k' * 32
t = social.make_token(key, 'ab' * 16, 2000000000)
assert len(t) == 40 and social.read_token(key, t, 1) == 'ab' * 16
for bad in (t[:-1], t[:5] + ('A' if t[5] != 'A' else 'B') + t[6:]):
    try:
        social.read_token(key, bad, 1)
        raise SystemExit('tampered token accepted')
    except common.GameError as e:
        assert e.code == 'link_invalid'
try:
    social.read_token(key, t, 2000000001)
    raise SystemExit('expired token accepted')
except common.GameError as e:
    assert e.code == 'link_expired'
assert social.clean_text(' a  b ') == 'a b'
try:
    social.clean_text('<b>x</b>')
    raise SystemExit('html accepted')
except common.GameError as e:
    assert e.code == 'bad_text'
db = sqlite3.connect(':memory:')
db.executescript('''CREATE TABLE wm_coin_accounts(uid INTEGER PRIMARY KEY,balance INTEGER NOT NULL DEFAULT 0,CHECK(uid=0 OR balance>=0));
CREATE TABLE wm_coin_ops(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,uid INTEGER NOT NULL,target INTEGER NOT NULL,units INTEGER NOT NULL CHECK(units>0),request_key TEXT NOT NULL,meta TEXT NOT NULL,ts INTEGER NOT NULL,UNIQUE(uid,request_key));
CREATE TABLE wm_coin_entries(op INTEGER NOT NULL,uid INTEGER NOT NULL,delta INTEGER NOT NULL,PRIMARY KEY(op,uid));
INSERT INTO wm_coin_accounts VALUES(1,50000),(2,50000),(3,50000);''')
c = coins.Coins(db, lambda: 1000.0)
c.create_tables()
l = dict(id='c' * 32, game='ludo', members=[dict(uid=i, seat=i - 1, left=False) for i in (1, 2, 3)])
assert c.escrow(l, 100) == 30000
res = dict(winners=[0], reason='normal', draw=False, details=dict(prize=dict(kind='coins', stake=100, pot=300, by_seat=[200, 100, 0], returned=0)))
assert c.settle(dict(l, state=dict(left=[])), res)['paid'] == 30000
assert c.settle(dict(l, state=dict(left=[])), res)['duplicate']
total = db.execute('SELECT SUM(balance) FROM wm_coin_accounts').fetchone()[0]
assert total == 150000 and c.balance(coins.ESCROW) == 0 and c.balance(1) == 50000 + 10000 and c.balance(2) == 50000 and c.balance(3) == 40000
print('stage ok')
PYEOF
say "stage self-test OK (compile, Ludo + blood rules, execution, blood price conservation, link token, chat text rule, coin escrow + payout on a throw-away database)"

# 5. baseline: service must be healthy before we touch anything
BEFORE=$(code "http://127.0.0.1:$PORT/health")
[ "$BEFORE" = 200 ] || { say "STOP: health before = $BEFORE (nothing changed)"; finish 1; }
declare -A PS; for f in $PROT; do PS[$f]=$(sha "$A/$f"); done
prot_check(){ local s=yes f; for f in $PROT; do [ -e "$A/$f" ] || continue; [ "$(sha "$A/$f")" = "${PS[$f]}" ] || s=NO; done; echo "$s"; }

# 6. backup (whole wakhan_games folder)
mkdir -p "$BK" && cp -a "$G" "$BK/wakhan_games" || { say "STOP: backup failed (nothing changed)"; finish 1; }
for f in common.py ludo.py service.py; do cmp -s "$G/$f" "$BK/wakhan_games/$f" || { say "STOP: backup check failed (nothing changed)"; finish 1; }; done
say "backup: $BK/wakhan_games   (health before: $BEFORE)"
# 6b. read-only snapshot of the database (sqlite online backup from a read-only connection), taken before the first write
SNAP="${BK}-music.db"; DBFAULT=0
NEED=$(( $(stat -c %s "$DB") * 12 / 10 / 1024 + 1 )); AVAIL=$(df -Pk "$(dirname "$BK")" | awk 'NR==2{print $4}')
[ "${AVAIL:-0}" -gt "$NEED" ] || { say "STOP: not enough disk space for the database snapshot (nothing changed)"; finish 1; }
MAXOP=$("$PY" -I - "$DB" "$SNAP" <<'PYEOF'
import sqlite3, sys
src = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
assert dst.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
print(dst.execute('SELECT COALESCE(MAX(id),0) FROM wm_coin_ops').fetchone()[0])
dst.close(); src.close()
PYEOF
) || { rm -f "$SNAP"; say "STOP: database snapshot failed (nothing changed)"; finish 1; }
chmod 600 "$SNAP"
say "نسخهٔ فقط‌خواندنیِ دیتابیس: $SNAP"

rollback(){
  trap - ERR
  trap '' INT TERM HUP      # a second Ctrl-C must not stop a rollback half-way
  set +e
  if [ "$BASHPID" != "$MAINPID" ]; then exit 1; fi        # inside a $( ) subshell: let the main shell roll back
  BL=$(blood_live)
  local hc0; hc0=$(code "http://127.0.0.1:$PORT/health")
  # refuse ONLY when the new code is running fine AND a blood match is live (old code would break it); a broken service is always rolled back
  if [ "$hc0" = 200 ] && [ "${BL:-99}" != 0 ]; then
    say "${R}ROLLBACK REFUSED: $1${N}"
    say "بازگشت به نسخهٔ قدیمی انجام نشد چون بازی زنده‌ای با «سیستم خون» هست و کد قدیمی آن را خراب می‌کند؛ برنامه سالم کار می‌کند و فایل‌های جدید ماندند. چیزی را پاک نکن و متن بین ▼▼▼ و ▲▲▲ را کامل برای من بفرست"
    [ -f "$SNAP" ] && say "نسخهٔ پشتیبانِ دیتابیس (نگه داشته شد): $SNAP"
    say "پشتیبان فایل‌ها: $BK/wakhan_games"
    finish 1
  fi
  if [ "${BL:-99}" != 0 ]; then
    say "هشدار: بازی زندهٔ «سیستم خون» پیدا شد ولی برنامه سالم نبود، پس به نسخهٔ قدیمی برگشتم؛ متن بین ▼▼▼ و ▲▲▲ را کامل برای من بفرست"
  fi
  say "${R}ROLLBACK: $1${N}"
  local f
  for f in $CHANGED; do
    rm -f "$G/.$f.new"
    if [ -f "$BK/wakhan_games/$f" ]; then cp -a "$BK/wakhan_games/$f" "$G/.$f.rb" && mv -f "$G/.$f.rb" "$G/$f" || say "هشدار: فایل $f از پشتیبان برنگشت ($BK)"
    else rm -f "$G/$f"; fi
  done
  rm -rf "$G/__pycache__" 2>/dev/null
  # database snapshot: NEVER restored automatically (a full restore would also discard newer users, chat and coin rows; the new tables are additive and harmless). It is only kept.
  if [ -f "$SNAP" ]; then
    say "نسخهٔ پشتیبانِ دیتابیس دست‌نخورده نگه داشته شد (خودکار برنگشت، دیتابیس سالم است): $SNAP"
  fi
  systemctl restart "$SVC"; sleep 6
  local act hc back=yes; act=$(systemctl is-active "$SVC" 2>/dev/null); hc=$(code "http://127.0.0.1:$PORT/health")
  for f in $CHANGED; do
    if [ -f "$BK/wakhan_games/$f" ]; then cmp -s "$G/$f" "$BK/wakhan_games/$f" || back=NO; else [ ! -e "$G/$f" ] || back=NO; fi
  done
  say "after rollback: service ${act:-unknown}, health $hc, games files restored: $back, protected files unchanged: $(prot_check)"
  # new tables stay (harmless, additive). NOTE for the developer: a match that already has an executed pawn (token -3) must not be continued by the older ludo.py. If a coin match is still holding escrow, tell the developer instead of guessing.
  local pend; pend=$("$PY" -I - "$DB" <<'PYEOF' 2>/dev/null || true
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=3)
print(c.execute("SELECT COUNT(DISTINCT a.match_id) FROM wkg_stakes a WHERE a.kind='in' AND NOT EXISTS(SELECT 1 FROM wkg_stakes b WHERE b.match_id=a.match_id AND b.kind='settled')").fetchone()[0])
PYEOF
)
  if [ -n "$pend" ] && [ "$pend" != 0 ]; then say "هشدار: $pend بازی سکه‌ای هنوز سکهٔ نگه‌داشته‌شده دارد؛ چیزی را پاک نکن و این گزارش را برای برنامه‌نویس بفرست"; fi
  if [ "$act" != active ]; then say "ری‌استارت ناموفق بود؛ اجرا کن: systemctl status wakhan-app"; fi
  finish 1; }
trap 'rollback "error line $LINENO"' ERR
trap 'rollback "interrupted"' INT TERM HUP

# 7. install the 5 files
OWNER=$(stat -c '%U:%G' "$G/service.py")
# write all 5 next to the targets first (same filesystem), verify, then rename them back to back
for f in $CHANGED; do
  install -m 644 -o "${OWNER%%:*}" -g "${OWNER##*:}" "$TMP/$f" "$G/.$f.new" || rollback "stage $f"
  [ "$(full "$G/.$f.new")" = "${NEWSHA[$f]}" ] || rollback "staged $f sha mismatch"
done
for f in $CHANGED; do mv -f "$G/.$f.new" "$G/$f" || rollback "rename $f"; done
rm -rf "$G/__pycache__" 2>/dev/null || true
"$PY" -m py_compile "$G/common.py" "$G/ludo.py" "$G/service.py" "$G/coins.py" "$G/social.py" || rollback "compile"
( cd "$A" && "$PY" -c "import wakhan_games.service, wakhan_games.ludo, wakhan_games.coins, wakhan_games.social" ) >/dev/null 2>&1 || rollback "import"

# 8. restart + health check (port $PORT)
systemctl restart "$SVC" || rollback "restart failed"
ok=0
for i in $(seq 1 25); do sleep 1; if [ "$(code "http://127.0.0.1:$PORT/health")" = 200 ]; then ok=1; break; fi; done
[ "$(systemctl is-active "$SVC" || true)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "health did not come back"
sleep 4
# Every games route is registered as self.n['auth'](endpoint) (service.py routes()), so auth answers 401/403 BEFORE the id is parsed or dispatch runs.
# 401/403 = route registered and protected; 404/405 = route missing (new code not loaded); 5xx/000 = broken.
M0=00000000000000000000000000000000
C1=$(code "http://127.0.0.1:$PORT/api/app/games/catalog")
C2=$(code "http://127.0.0.1:$PORT/api/app/games/home")
C3=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/games/$M0/rematch")
C4=$(code "http://127.0.0.1:$PORT/api/app/games/$M0/chat?since=0")
C5=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/games/$M0/chat")
C6=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/games/quick")
C7=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/games/join_link")
C8=$(code -X POST -H "Content-Type: application/json" -d '{}' "http://127.0.0.1:$PORT/api/app/games/$M0/link")
C9=$(code "http://127.0.0.1:$PORT/api/app/games/graves")
for c in "$C1" "$C2" "$C3" "$C4" "$C5" "$C6" "$C7" "$C8" "$C9"; do case "$c" in 401|403) ;; *) rollback "games route answers $c (expected 401/403 without sign-in)";; esac; done
SAME=$(prot_check)
[ "$SAME" = yes ] || rollback "a protected file changed"
ERR=$(journalctl -u "$SVC" --since "-40 sec" --no-pager 2>/dev/null | grep -c -i "traceback" || true)
[ "${ERR:-0}" = 0 ] || rollback "traceback in the service log after restart"
# read-only after-check: the new tables exist; report how many game coin operations / how much escrow exist (players may already be playing)
AFTER=$("$PY" -I - "$DB" <<'PYEOF'
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=5)
for t in ('wkg_chat', 'wkg_stakes', 'wkg_keys', 'wkg_graves'):
    assert c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone(), t
esc = c.execute('SELECT balance FROM wm_coin_accounts WHERE uid=-9001').fetchone()
print('game coin operations=%d, escrow units=%d' % (c.execute("SELECT COUNT(*) FROM wm_coin_ops WHERE kind LIKE 'games_%'").fetchone()[0], esc[0] if esc else 0))
PYEOF
) || { DBFAULT=1; rollback "after-check: new tables missing"; }
trap - ERR INT TERM HUP
say "service active · health $(code "http://127.0.0.1:$PORT/health") · 9 games routes need sign-in (catalog $C1 · home $C2 · rematch $C3 · chat $C4/$C5 · quick $C6 · join_link $C7 · link $C8 · graves $C9)"
say "protected files unchanged: $SAME · tracebacks in last 40 s: $ERR · $AFTER"
say "backup kept at: $BK"
say "نسخهٔ پشتیبانِ دیتابیس (نگه داشته شد): $SNAP"
say "${GR}DONE — بسته 1 و 2 و 3 بازی‌ها نصب شد: لدو با «سیستم خون» (مرحله‌های زخم، دروازهٔ خون، اعدام در ضربهٔ ششم و قبر، انتقام، پوسیدگی تخته و «قبرستان من») و قیمت خون 8 سکه فقط در بازی سکه‌ای و فقط از داخل همان بانک. بازی دوستانه هیچ سکه‌ای جابه‌جا نمی‌کند. «لعل» لمس نشد.${N}"
finish 0
