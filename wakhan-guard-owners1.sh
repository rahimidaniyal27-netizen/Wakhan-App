#!/usr/bin/env bash
# WAKHAN Guard — owners 1: a group can have several owners in the bot. «تنظیم مالک» / «تنظیم مالک+» (reply or id) names one, «حذف مالک» takes it back,
# «لیست مالکان» shows them. The bot's maker and his assistants may do it in every group; an owner+ may name ordinary owners and seniors.
# Touches only: wkhyper.py (four lines that load the new part) and a NEW file wkowners.py. One new table (wk_owners); nothing else in the database is changed.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines of the bot and the
# page must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=cb1b3e20deab3445c7d48a8a886dc25400b14e61
declare -A NEW=([wkhyper.py]=7c8c3cf9888e38bbbb3e2be670e1e086cca5ce3fb45d5c3c9d662ed9aebbee03 [wkowners.py]=851875ba5ae9c95ff84da23c0d0cffe9ff2eef70ba618193ead34b26d344b5ed)
OLD_WKHYPER=75afdf61fbbdeaf9a94ef6c74e8f711b2a422ba187f140f4500c37035feb8d1f
CODE="wkowners.py wkhyper.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
[ -f "$APP/bot.py" ] && [ -f "$APP/wkhyper.py" ] && [ -f "$APP/wowners.py" ] && [ -f "$APP/wupgrade.py" ] && [ -f "$APP/wstaff.py" ] && [ -f "$APP/wteach.py" ] && [ -f "$APP/data/wakhan.db" ] && [ -x "$PY" ] || { say "${R}FAIL this is not the folder of the guard bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
if [ "$(sha "$APP/wkhyper.py")" = "${NEW[wkhyper.py]}" ] && [ "$(sha "$APP/wkowners.py")" = "${NEW[wkowners.py]}" ]; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}OWNERS1_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
c=$(sha "$APP/wkhyper.py"); [ "$c" = "$OLD_WKHYPER" ] || [ "$c" = "${NEW[wkhyper.py]}" ] || { say "${R}FAIL wkhyper.py is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
[ ! -e "$APP/wkowners.py" ] || [ "$(sha "$APP/wkowners.py")" = "${NEW[wkowners.py]}" ] || { say "${R}FAIL there is another wkowners.py; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 100 ] || { say "${R}FAIL less than 100 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-owners1
rm -rf /var/tmp/wk-owners1; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" && cp "$WORK/dl/wkhyper.py" "$WORK/dl/wkowners.py" "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, inspect, sqlite3
for f in ("wkhyper.py", "wkowners.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper as H, wkowners as K, wowners, wupgrade, wstaff, wpanel as P
print("PF rev=" + ("OK" if H.HYPER_REV == 5 and K.REV == 1 and "wkowners.install(APP, panel)" in open("wkhyper.py", encoding="utf-8").read() else "FAIL"))
print("PF hooks=" + ("OK" if all(inspect.iscoroutinefunction(x) for x in (P.handle_text, P.role_of, wupgrade.authority, wowners.member, wupgrade.target_of)) and all(callable(x) for x in (wowners.is_owner, wowners.present, wowners.current, wstaff.is_staff)) else "FAIL"))
src = open("wowners.py", encoding="utf-8").read()
print("PF wowners=" + ("OK" if "old_role,old_edit,old_admin=app['role'],app['can_edit'],app['is_admin']" in src and "def is_owner(cid,uid):" in src and "app['target_of'] = target_of" in open("wupgrade.py", encoding="utf-8").read() else "FAIL"))
# the roles, on empty tables in memory
mem = sqlite3.connect(":memory:"); mem.row_factory = sqlite3.Row
mem.execute("create table wakhan_group_owners(chat_id integer primary key,user_id integer not null,name text not null,username text not null,changed_by integer not null,changed integer not null,revision integer not null)")
class Ctx:
    def __enter__(s): return mem
    def __exit__(s, *a): mem.commit(); return False
app = {"db": lambda: Ctx(), "role": lambda c, u: None, "can_edit": lambda c, u: False, "OWNER": 1}
wowners.APP = app; K.P = P; K.tables(); K.hook()
mem.execute("insert into wk_owners(chat_id, user_id, plus, name, actor, ts) values(-5, 77, 1, 'x', 1, 1)"); mem.commit()
a = (K.is_co(-5, 77), K.is_plus(-5, 77), wowners.is_owner(-5, 77), app["role"](-5, 77), app["can_edit"](-5, 77), wowners.is_owner(-6, 77), app["role"](-5, 78), wowners.is_owner(-5, 78))
print("PF roles=" + ("OK" if a == (True, True, True, "owner", True, False, None, False) else "FAIL %s" % (a,)))
m = K.RX.fullmatch; print("PF words=" + ("OK" if m("تنظیم مالک+") and m("تنظیم مالک 123") and m("حذف مالک") and m("لیست مالکان") and not m("تنظیم ملکه") else "FAIL"))
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev hooks wowners roles words; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -4; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK"

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-owners1-$TS"
HAD=0; [ -e "$APP/wkowners.py" ] && HAD=1
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ "$f" = wkowners.py ] && [ $HAD = 0 ] && continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  for f in $CODE; do [ -s "$BK/$f" ] && cp -a "$BK/$f" "$APP/.$f.oldo1" && mv -f "$APP/.$f.oldo1" "$APP/$f"; done
  [ $HAD = 0 ] && [ -f "$APP/wkowners.py" ] && mv -f "$APP/wkowners.py" "$BK/wkowners.py.taken-out"
  return 0
}
put(){ local t="$APP/.$1.newo1"; cp "$WORK/stage/$1" "$t" && chown "$OWN" "$t" && chmod --reference="$APP/wkhyper.py" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "$(sha "$WORK/stage/$1")" ]; }
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE; do [ $inst_ok = 1 ] && { put "$f" || inst_ok=0; }; done
[ $inst_ok = 1 ] || { restore; trap - INT TERM; say "${R}FAIL install; the files of before are back (the bot was not restarted)${N}"; exit 1; }
systemctl stop "$SVC"; sleep 2      # the journal counts whole seconds: no line of the version before may be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
ok=0
for i in $(seq 1 60); do sleep 2; J=$(newlog); grep -q "Run polling for bot" <<< "$J" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
for i in $(seq 1 60); do J=$(newlog); grep -qE "hyper vision ready|hyper vision unavailable" <<< "$J" && break; sleep 2; done
sleep 6; J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, [0-9]* prompts, rev 5)" <<< "$J")
TE=$(grep -c "teach rev 1 ready" <<< "$J"); OW=$(grep -c "owners rev 1 ready" <<< "$J")
ER=$(grep -c "hyper install\|hyper teach\|hyper owners\|hyper tables\|hyper wrap\|hyper: missing" <<< "$J")
MR=$(grep -c "mini app rev [0-9]* at /wk/s" <<< "$J")
H1=$(curl -s --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null | grep -c "wk_g34_")
say "journal: polling=$ok tracebacks=$TB hyper5=$HV teach=$TE owners=$OW module_errors=$ER mini=$MR page=$H1"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$HV" = 1 ] && [ "$TE" = 1 ] && [ "$OW" = 1 ] && [ "$ER" = 0 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ]; then
  trap - INT TERM
  say "${G}OWNERS1_LIVE${N} backup=$BK"
  say "${Y}بعدی: در گروپ روی پیام یک عضو ریپلای کن و بنویس: تنظیم مالک${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|hyper|teach|owners|panel:" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do [ "$f" = wkowners.py ] && [ $HAD = 0 ] && { [ ! -e "$APP/wkowners.py" ] || good=0; continue; }; [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
