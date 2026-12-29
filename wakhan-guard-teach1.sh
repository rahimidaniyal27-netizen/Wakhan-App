#!/usr/bin/env bash
# WAKHAN Guard — teach 1: (1) a reply with «پورنه» / «خرابه» / «سالمه» teaches the bot a file it did not know, (2) the Hyper Vision card is two short lines with
# the picture under a spoiler, and the outcome takes its place after a press, (3) the start message has one button into the app and it opens the new app.
# Touches only: wkhyper.py, a NEW file wteach.py, three lines of bot.py and one line of wprivate_menu.py. New tables are added to the database, nothing in it is changed.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines of the bot and the
# page must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=90b9dfce37790733215006608e14abcc24cc3539
declare -A NEW=([wkhyper.py]=75afdf61fbbdeaf9a94ef6c74e8f711b2a422ba187f140f4500c37035feb8d1f [wteach.py]=f82b9c65dfe43da3f2da0ec2b4e4e7c0dad156ff37e7a471409981c0059fd945 [patch_start.py]=8ab127b34ac8d2444ecac547947a5eaf189feea64624821cdf11c2a4135c800f)
OLD_WKHYPER=1e0a4b6fd025243071770152abf6508c6800da753a3ef4c67d8f628bb04f83eb
CODE="wteach.py wkhyper.py wprivate_menu.py bot.py"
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
[ -f "$APP/bot.py" ] && [ -f "$APP/wprivate_menu.py" ] && [ -f "$APP/wkhyper.py" ] && [ -f "$APP/wowner.py" ] && [ -f "$APP/nsfw.py" ] && [ -f "$APP/data/wakhan.db" ] && [ -x "$PY" ] || { say "${R}FAIL this is not the folder of the guard bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
if [ "$(sha "$APP/wkhyper.py")" = "${NEW[wkhyper.py]}" ] && [ "$(sha "$APP/wteach.py")" = "${NEW[wteach.py]}" ] && grep -q '# start1:' "$APP/bot.py" && grep -q '# start1:' "$APP/wprivate_menu.py"; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}TEACH1_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
c=$(sha "$APP/wkhyper.py"); [ "$c" = "$OLD_WKHYPER" ] || [ "$c" = "${NEW[wkhyper.py]}" ] || { say "${R}FAIL wkhyper.py is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
[ ! -e "$APP/wteach.py" ] || [ "$(sha "$APP/wteach.py")" = "${NEW[wteach.py]}" ] || { say "${R}FAIL there is another wteach.py; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 100 ] || { say "${R}FAIL less than 100 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-teach1
rm -rf /var/tmp/wk-teach1; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" && cp "$WORK/dl/wkhyper.py" "$WORK/dl/wteach.py" "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
BOT_WAS=$(sha "$APP/bot.py"); MENU_WAS=$(sha "$APP/wprivate_menu.py")
PS=$("$PY" "$WORK/dl/patch_start.py" "$WORK/stage" 2>&1 | tail -1 | sed -E "$RED" | cut -c1-160)
case "$PS" in START_OK*|START_ALREADY*) ;; *) say "${R}PREFLIGHT_FAIL (start button: $PS) — nothing changed${N}"; exit 1;; esac
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, inspect, sqlite3, types
for f in ("wkhyper.py", "wteach.py", "bot.py", "wprivate_menu.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper as H, wteach as T, wexceptions as E, wowner, wpanel as P, wbetray, wi18n
print("PF rev=" + ("OK" if H.HYPER_REV == 5 and T.TEACH_REV == 1 else "FAIL"))
src = open("nsfw.py", encoding="utf-8").read()
print("PF nsfw=" + ("OK" if "async def read_images(bot,file_id,fuid,kind)" in src.replace(", ", ",") else "FAIL"))
print("PF hooks=" + ("OK" if all(inspect.iscoroutinefunction(x) for x in (P.handle_text, wowner.handle_private, P.rights_of, P.api, E.may_enforce, wbetray._creator)) and all(callable(x) for x in (E.media_keys, E.current, P._norm, P.B, P.KB)) else "FAIL"))
# the lessons, on a small copy of the real tables in memory
real = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % os.environ["WK_APP"], uri=True, timeout=20); mem = sqlite3.connect(":memory:")
for t in ("wakhan_clean_media", "wakhan_moderation_labels", "wk_hv_mem", "wk_review"):
    mem.execute(real.execute("select sql from sqlite_master where type='table' and name=?", (t,)).fetchone()[0])
class Ctx:
    def __enter__(s): return mem
    def __exit__(s, *a): mem.commit(); return False
T.APP.update(db=lambda: Ctx(), OWNER=1); T.P, T.H = P, H; H.APP.update(db=lambda: Ctx()); T.tables()
k = [["file", "x1"]]; mem.execute("insert into wakhan_clean_media(scope,kind,asset,actor,ts) values(-100,'file','x1',1,1)")
d = T._get(T._new(-100, -100, 5, 1, "porn", "bad", {"keys": k})); T.learn_file(d); a = T.known(-100, [("file", "x1")]); a2 = mem.execute("select count(*) from wakhan_clean_media").fetchone()[0]
d = T._get(d["id"]); T.forget(d); b = T.known(-100, [("file", "x1")]); b2 = mem.execute("select count(*) from wakhan_clean_media").fetchone()[0]
print("PF lesson=" + ("OK" if a == ("porn", -100) and a2 == 0 and b is None and b2 == 1 and T.word("پورنه") == ("bad", "porn") and T.word("خرابه!") == ("ask", "") and T.word("سالمه") == ("clean", "") else "FAIL %s %s %s %s" % (a, a2, b, b2)))
c = H.caption({"action": "hv:weapon:review", "status": "gray", "user_id": 5, "name": "a", "keys": '{"score": 0.67}'}, "G") if not setattr(H, "P", P) else ""
print("PF card=" + ("OK" if c.count("\n") == 1 and "67%" in c else "FAIL"))
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev nsfw hooks lesson card; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -4; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
[ "$(sha "$APP/bot.py")" = "$BOT_WAS" ] && [ "$(sha "$APP/wprivate_menu.py")" = "$MENU_WAS" ] || { say "${R}FAIL a file changed while this was running; nothing changed by me${N}"; exit 1; }
say "preflight: OK (start button: ${PS%% *})"

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-teach1-$TS"
HAD=0; [ -e "$APP/wteach.py" ] && HAD=1
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ "$f" = wteach.py ] && [ $HAD = 0 ] && continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  for f in $CODE; do [ -s "$BK/$f" ] && cp -a "$BK/$f" "$APP/.$f.oldt1" && mv -f "$APP/.$f.oldt1" "$APP/$f"; done
  [ $HAD = 0 ] && [ -f "$APP/wteach.py" ] && mv -f "$APP/wteach.py" "$BK/wteach.py.taken-out"
  return 0
}
put(){ local t="$APP/.$1.newt1"; cp "$WORK/stage/$1" "$t" && chown "$OWN" "$t" && chmod --reference="$APP/wkhyper.py" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "$(sha "$WORK/stage/$1")" ]; }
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
TE=$(grep -c "teach rev 1 ready" <<< "$J")
ER=$(grep -c "hyper install\|hyper teach\|hyper tables\|hyper wrap\|hyper: missing" <<< "$J")
MR=$(grep -c "mini app rev [0-9]* at /wk/s" <<< "$J")
H1=$(curl -s --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null | grep -c "wk_g34_")
say "journal: polling=$ok tracebacks=$TB hyper5=$HV teach=$TE module_errors=$ER mini=$MR page=$H1"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$HV" = 1 ] && [ "$TE" = 1 ] && [ "$ER" = 0 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ]; then
  trap - INT TERM
  say "${G}TEACH1_LIVE${N} backup=$BK"
  say "${Y}بعدی: در چت ربات /start بزن؛ بعد در یک گروپ روی یک گیف ریپلای کن و بنویس: خرابه${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|hyper|teach|panel:" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do [ "$f" = wteach.py ] && [ $HAD = 0 ] && { [ ! -e "$APP/wteach.py" ] || good=0; continue; }; [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
