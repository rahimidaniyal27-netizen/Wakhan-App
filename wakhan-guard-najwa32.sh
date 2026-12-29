#!/usr/bin/env bash
# WAKHAN Guard + ZemZema — نجوا rev 32 (on top of rev 27 to 31): people can be taken out of the own list, «شما …، یک نجوا از طرف … دریافت کردید 💬», no reactions; one whisper for up to three people (their ids side by side), a plain list (every person once, the last one first,
# names and photos of today), nothing but the text in the window. Replaces wnajwa.py and zemzema.py, nothing else.
# Tried in a copy first (with a copy of the database), files saved before anything changes, automatic rollback on a failure or an interrupt.
# The database only gets new columns and three new tables; the version before works with them. No token, name or text of a whisper is printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
ZSV=wakhan-zemzema
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=bdccf06b08cf27538f4818484d828219a5d987d4
OLD_MOD="f48360e9a417112676b4940a7d7233a4dbd11bca13f4f6f28d9be50729f4a37a 8ca2bcf03d0da0d2bf8b5f29da5a8f74ffffd603e10a9b35644561794c6139a6 9481189318e54f3a2c00a94ffef1cd456cae91b02ef69af15dd6d2e6f760134f 9ebb799addab0101c125c8790599ec3bc777bce36acf47c35a8d1d0d6dad68da 232e19ce368de4648dd03de68c6a2ad86354b1a82b13aaf24ac35e2bb8362a9d"
OLD_ZZ="c850d1e2da85b18efed39abdf5b5b7ed736f1fff7dded61014624bd0995fa00d c29b4c06b57d464c491ec4b8dcb0a25fc1529ec38d1d233659318affc0ba50eb ddebaff9af642758d2f2547aed5ec9c169db2969931e8e24dd64c7571dd05b03"
NEW_MOD=fbf148fbe597be5591f0ce422d5d3a1e3668a3a9dce8fd25de462add28e13d7c
NEW_ZZ=e4bfea40bc9cc4bd51759db6e78439d7234ef4eab32ec88c4293e1388999e38d
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
sha(){ sha256sum < "$1" 2>/dev/null | cut -c1-64; }
say "host=$(hostname) guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active $ZSV)"
if [ "$(sha "$APP/wnajwa.py")" = "$NEW_MOD" ] && [ "$(sha "$APP/zemzema.py")" = "$NEW_ZZ" ]; then say "${G}NAJWA32_LIVE${N} already installed; nothing to do"; exit 0; fi
[[ " $OLD_MOD " == *" $(sha "$APP/wnajwa.py") "* ]] || { say "${R}FAIL wnajwa.py is not rev 27 to 31 ($(sha "$APP/wnajwa.py" | cut -c1-12)) — nothing changed${N}"; exit 1; }
[[ " $OLD_ZZ " == *" $(sha "$APP/zemzema.py") "* ]] || { say "${R}FAIL zemzema.py is not rev 27 to 31 ($(sha "$APP/zemzema.py" | cut -c1-12)) — nothing changed${N}"; exit 1; }
grep -q WK_ZZ_UP "$APP/web.py" && grep -q WK_UP_SIGNED3 "$APP/web.py" && [ -s "$APP/data/up.key" ] || { say "${R}FAIL the picture address of the whispers is missing in web.py — nothing changed${N}"; exit 1; }
WKN=$(mktemp -d /tmp/wknj32.XXXXXX) && [ -d "$WKN" ] || { say "FAIL temp folder"; exit 1; }
clean(){ case "$WKN" in /tmp/wknj32.??????) rm -rf -- "$WKN";; esac; }
trap 'clean; finish' EXIT
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/wnajwa.py "$WKN/wnajwa.py" "$NEW_MOD" && get guardap/zemzema.py "$WKN/zemzema.py" "$NEW_ZZ" || { say "${R}FAIL download/sha — nothing changed${N}"; exit 1; }
mkdir -p "$WKN/stage/data/zz_up" && cp -a "$APP"/*.py "$WKN/stage/" && cp "$WKN/wnajwa.py" "$WKN/zemzema.py" "$WKN/stage/" && cp -a "$APP/wkid_fonts" "$WKN/stage/" 2>/dev/null
chmod 700 "$WKN"; chown -R "$OWN" "$WKN"
# ---- the new version on a copy of the database: invented people, nothing is sent
cat > "$WKN/try.py" <<'PYT'
import asyncio, os, py_compile, re, sqlite3, sys, time, types
app = sys.argv[1]
for f in ("bot.py", "wnajwa.py", "zemzema.py"): py_compile.compile(f, doraise=True)
print("PF compile=OK")
a = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % app, uri=True, timeout=20); b = sqlite3.connect("data/try.db")
a.execute("pragma busy_timeout=20000"); have = {r[0] for r in a.execute("select name from sqlite_master where type='table'")}
for t in ("najwa", "najwa_people", "najwa_nosy", "najwa_pend", "wk_seen"):      # only what the whispers need
    if t in have:
        b.execute(a.execute("select sql from sqlite_master where name=?", (t,)).fetchone()[0]); n = len(a.execute("pragma table_info(%s)" % t).fetchall())
        b.executemany("insert into %s values(%s)" % (t, ",".join("?" * n)), a.execute("select * from %s" % t))
b.commit(); b.close(); a.close()
sys.path.insert(0, "."); import wnajwa as N
def db():
    c = sqlite3.connect("data/try.db", timeout=15); c.row_factory = sqlite3.Row; return c
D = os.getcwd(); NS = types.SimpleNamespace; edits = []
class Bot:
    async def get_user_profile_photos(s, uid, limit=1): return NS(photos=[])
    async def get_chat(s, uid): return NS(photo=None)
    async def edit_message_text(s, t, **k): edits.append(t)
async def api(*a, **k): return True, True
N.api = N.zz_api = api; me = NS(id=(1 << 41), first_name="A", last_name=None, username="wk_try_aa", is_bot=False)
N.APP.update(db=db, btn=None, ME={"id": 1}, _dir=D, updir=D + "/data/zz_up", zz={"token": "x", "id": 2}, is_zz=True); N._tables()
class Q:
    def __init__(s, **k): s.__dict__.update(k, bot=Bot(), inline_message_id="i", message=None, r=None)
    async def answer(s, r=None, **k): s.r = r
async def go():
    q = Q(from_user=me, query="@wk_try_bb @wk_try_cc@wk_try_dd test"); await N.on_inline(q); r = q.r[0]
    ok = "wk_try_bb" in r.title and "wk_try_dd" in r.title and bool(r.thumbnail_url) and os.path.exists("data/zz_up/" + re.search(r"(\d+)\.jpg", r.thumbnail_url).group(0))
    await N.on_chosen(NS(from_user=me, result_id=r.id, inline_message_id="i", bot=Bot()))
    for i, n in enumerate("bcd"):
        t = Q(from_user=NS(id=(1 << 41) + 1 + i, first_name=n, last_name=None, username="wk_try_" + n * 2, is_bot=False), data="nj:~w" + r.id); await N.on_callback(t); ok = ok and t.r == "test"
    x = Q(from_user=NS(id=(1 << 41) + 9, first_name="x", last_name=None, username="wk_try_xx", is_bot=False), data="nj:~w" + r.id); await N.on_callback(x); ok = ok and "test" not in x.r and "3" in edits[-1]
    print("PF three=" + ("OK" if ok else "FAIL"))
    q = Q(from_user=me, query="again"); await N.on_inline(q); print("PF last_first=" + ("OK" if "wk_try_dd" in q.r[0].title or "d" in q.r[0].title else "FAIL"))
    k = N._cards(me); N._hide(me.id, k[0]); print("PF take_out=" + ("OK" if k and len(N._cards(me)) < len(k) and N.edit_view(me)[1] else "FAIL"))
    with db() as c: ids = [r[0] for r in c.execute("select from_id from najwa where from_id<? group by from_id order by max(ts) desc limit 30", (1 << 41,))]
    bad = 0; n = 0; t0 = time.time()
    for i in ids:      # the lists of the real people: each one once (only numbers are printed)
        q = Q(from_user=NS(id=i, first_name="A", last_name=None, username=None, is_bot=False), query="test"); await N.on_inline(q); k = [(r.title, r.description) for r in q.r or []]; n += len(k)
        bad += len({r.id for r in q.r or []}) != len(k)
    print("PF real_lists=%s people=%d cards=%d %.0fms" % ("FAIL" if bad else "OK", len(ids), n, (time.time() - t0) * 1000 / max(1, len(ids))))
asyncio.run(go())
PYT
PF=$(cd "$WKN/stage" && sudo -u "$U" timeout 180 "$PY" "$WKN/try.py" "$APP" 2> "$WKN/pf.err" | grep -E '^PF')
while IFS= read -r l; do [ -n "$l" ] && say "$l"; done <<< "$PF"
for k in compile three last_first take_out real_lists; do grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL $k — nothing changed${N}"; tail -2 "$WKN/pf.err" | sed -E "$RED" | cut -c1-160 | while IFS= read -r l; do echo "  $l"; done; exit 1; }; done
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-najwa32-$TS"; mkdir -p "$BK" && cp -a "$APP/wnajwa.py" "$APP/zemzema.py" "$BK/" && cmp -s "$APP/wnajwa.py" "$BK/wnajwa.py" && cmp -s "$APP/zemzema.py" "$BK/zemzema.py" || { say "${R}FAIL backup — nothing changed${N}"; exit 1; }
back(){ trap '' INT TERM; systemctl stop $ZSV; systemctl stop $SVC; cp -a "$BK/wnajwa.py" "$APP/wnajwa.py"; cp -a "$BK/zemzema.py" "$APP/zemzema.py"; systemctl start $SVC; systemctl start $ZSV; sleep 8; say "rollback: guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active $ZSV) (the version before is back)"; }
trap 'say "${R}INTERRUPTED -> ROLLBACK${N}"; back; exit 1' INT TERM
systemctl stop $ZSV; systemctl stop $SVC
install -o "$U" -g "${OWN##*:}" -m 644 "$WKN/wnajwa.py" "$APP/wnajwa.py"
install -o "$U" -g "${OWN##*:}" -m 644 "$WKN/zemzema.py" "$APP/zemzema.py"
sleep 1; SINCE=$(date '+%Y-%m-%d %H:%M:%S')      # after the old version has stopped: its lines do not count
systemctl start $SVC; systemctl start $ZSV
jl(){ journalctl -u "$1" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
g=0; z=0
for i in $(seq 1 60); do
  sleep 2; J=$(jl $SVC); grep -q "Run polling for bot" <<< "$J" && g=1
  J=$(jl $ZSV); grep -q "zemzema up as" <<< "$J" && z=1
  [ $g$z = 11 ] && break
done
sleep 6
TB=$(( $(jl $SVC | grep -c Traceback) + $(jl $ZSV | grep -c Traceback) )); NW=$(jl $SVC | grep -cE "najwa inline:|najwa-info: face loop"); NZ=$(jl $ZSV | grep -cE "WARNING inline:|WARNING callback:")
# ---- a picture over the public address, the way Telegram fetches it
PIC=$(cd "$APP" && sudo -u "$U" timeout 60 "$PY" - <<'PYP' 2>/dev/null
import os, sys, urllib.request
sys.path.insert(0, "."); import wnajwa as N
D = os.getcwd(); N.APP.update(_dir=D, updir=D + "/data/zz_up"); p = N._num("check", "28")
ok = N._put(p, N._letter_avatar(1, "W")); u = N._up_url("https://sub.kabulcafe.uk/wk/", p)
try:
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "TelegramBot (like TwitterBot)"}), timeout=20) as r: b = r.read(); print("OK" if ok and b[:2] == b"\xff\xd8" else "FAIL"), print("%dB" % len(b))
except Exception as e: print("FAIL %s" % str(e)[:60])
try: os.remove(D + "/data/zz_up/%d.jpg" % p)
except OSError: pass
PYP
)
PIC=$(tr '\n' ' ' <<< "$PIC")
COL=$(cd "$APP" && sudo -u "$U" "$PY" -c 'import sqlite3
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True); print(c.execute("select count(*) from pragma_table_info(\"najwa\") where name in (\"many\",\"to_hint\")").fetchone()[0] + c.execute("select count(*) from sqlite_master where name in (\"najwa_to\",\"najwa_face\",\"najwa_hide\")").fetchone()[0])' 2>/dev/null)
say "start: guard=$g zemzema=$z tracebacks=$TB list_errors=$((NW + NZ)) picture=${PIC:-FAIL} tables=$COL/5"
if [ $g$z = 11 ] && [ "$TB" = 0 ] && [ $((NW + NZ)) = 0 ] && [ "$COL" = 5 ] && [[ "$PIC" == OK* ]] && systemctl is-active --quiet $SVC && systemctl is-active --quiet $ZSV; then
  trap - INT TERM; say "${G}NAJWA32_LIVE${N} backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done <<< "$({ jl $SVC; jl $ZSV; } | grep -E "Error|Traceback|najwa|inline:" | tail -5 | sed -E "$RED" | cut -c1-160)"
  back; exit 1
fi
