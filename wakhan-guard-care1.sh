#!/usr/bin/env bash
# WAKHAN Guard — care 1 (mini app rev 42): a purchase page for people without a plan, closing and cleaning the group by button, what the guard removed with
# its reason and a way back (words and voice only, 24 hours), pictures in reports and stats, and the people of the old bot in the list of the staff.
# Touches only: wkx.py, wmini.py, wmini_tr.py, mini.html, and new: wcare.py. New table wk_undo; people are only added to wk_people, nothing is changed or deleted.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines, the page and a signed
# login must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=be2b80ee28da56297777e69e5a3fc0d165ba3911
declare -A NEW=([wcare.py]=e3eb9fedb32abc5f1c45d2bdd8a563155878bdbb5b267df38b0452dd4218cdea [wkx.py]=e4f9886f30f3f074a4c7b63ff4076a1e01476d6a4cdced70e5f77f0039780b0e [wmini_tr.py]=c580660aec8dd4d7417e8164114bcfc70d5d50fa94cfbde1226d6d20e26996ae [mini.html]=c192898fbf964797f015370b18b27c0407a920faddb2afaee0c6ab5a31ccfbb6 [wmini.py]=241bcf39dc7309e6a7cbbe2186a804efcd6ea21defb2b33116614810581e7fe5)
declare -A OLD=([wkx.py]="f3b7dedbafa5142d8a985cbd49942c0a3a89f4b8e46ebbde480ff69e603515dd" [wmini_tr.py]="240a0c6a8971e08b288fb407ce059e3ec4389ad96b5b06bc2ede6825b0d9b033" [mini.html]="02b5c9ffe806cb27743c80b94736826ee3bbb2b9bd664f2437da22fa385b3f82" [wmini.py]="3b31c8016d0e0e40b13cc780113f65b78c06320becb2083629c82d0861d4a81a")
CODE="wcare.py wkx.py wmini_tr.py mini.html wmini.py"
FRESH="wcare.py"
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
for f in bot.py web.py wmini.py mini.html wmini_tr.py wpanel.py wkx.py wtools.py wtrust.py whelp.py wlog.py wstats.py wnewbie.py data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
[ -x "$PY" ] || { say "${R}FAIL no python of the bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done
if [ $all = 1 ]; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}CARE1_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in wkx.py wmini.py wmini_tr.py mini.html; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
for f in $FRESH; do [ -e "$APP/$f" ] || continue; c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]:-} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done; [ $known = 1 ] || { say "${R}FAIL there is another $f; nothing changed${N}"; exit 1; }; done
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 150 ] || { say "${R}FAIL less than 150 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-care1
rm -rf /var/tmp/wk-care1; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
for f in "${!NEW[@]}"; do cp "$WORK/dl/$f" "$WORK/stage/$f" || { say "FAIL staging copy; nothing changed"; exit 1; }; done
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, asyncio, sqlite3, types, inspect
for f in ("wcare.py", "wkx.py", "wmini.py", "wmini_tr.py"): py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wmini_tr, wkx as X, wcare as C, wtools as T, wtrust, wlog, wstats, wnewbie, wpanel as P
print("PF rev=" + ("OK" if wmini.MINI_REV == 42 and X.REV == 4 and "wcare" in X.PARTS and "cl_t" in wmini.UI and "cl_t" in wmini_tr.UI["ps"] else "FAIL"))
co = [T.wipe, T.people, T.kick, T.close_for, wtrust.purged, X.send, X.call, P.rights_of, P.show]; fn = [T.find, T.chosen, T.timer, T.timer_get, T.clock, T.span, T.flush, P.can_grant, P._whisper_bots, P._apply, wlog.line, wlog._name, X.once]
bad = [f.__name__ for f in co if not inspect.iscoroutinefunction(f)] + [str(f) for f in fn if not callable(f)] + ([] if len(T.PK) == 9 and "can_send_messages" in T.OPEN else ["PK"])
print("PF hooks=" + ("OK" if not bad else "FAIL %s" % bad))
c = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % os.environ["WK_APP"], uri=True, timeout=20)
cols = {t: {r[1] for r in c.execute("pragma table_info(%s)" % t)} for t in ("logs", "wk_people", "wk_msgidx", "wk_timer")}
need = {"logs": {"id", "chat_id", "user_id", "kind", "detail", "ts"}, "wk_people": {"user_id", "name", "username", "first", "last", "how"}, "wk_msgidx": {"chat_id", "mid", "ts", "kind", "keep"}, "wk_timer": {"chat_id", "what", "due"}}
miss = ["%s.%s" % (t, x) for t in need for x in need[t] - cols[t]]
print("PF tables=" + ("OK" if not miss else "FAIL %s" % miss))
print("PFI people of the old bot that will be added: %d" % C.old_people(c, write=False))
src = open("bot.py", encoding="utf-8").read(); m = re.search(r"async def _del\(.*?(?=\n(?:async )?def |\n@)", src, re.S); b = m.group(0) if m else ""
print("PFI removing goes through: %s" % ("the bot object" if "delete_message" in b else "a direct call" if "deleteMessage" in b else "unknown"))
mem = sqlite3.connect(":memory:"); mem.executescript("create table logs(id integer primary key, chat_id, user_id, kind, detail, ts); create table wk_x_done(chat_id integer, k text, ts integer)")
class Ctx:
    def __enter__(s): return mem
    def __exit__(s, *a): mem.commit(); return False
import time
C.P = P; C.APP.update(db=lambda: Ctx()); X.P = P; C.tables(); real = asyncio.sleep
async def play():
    asyncio.sleep = lambda s: real(0)
    for i, k in enumerate(("lock:link", "porn:photo", "hv:gore")):
        mem.execute("insert into logs(chat_id, user_id, kind, detail, ts) values(-1,?,?,'',?)", (i + 1, k, int(time.time()))); await C._store(-1, {"uid": i + 1, "name": "x", "what": "text", "html": "y", "fid": ""}, int(time.time()))
    return [r[0] for r in mem.execute("select user_id from wk_undo")]
from aiogram import Bot
bt = Bot("123456:" + "A" * 35); C._hook(bt); L = asyncio.run(play())
print("PF undo=" + ("OK" if L == [1] and len(C._S["mw"]) == 1 else "FAIL %s" % L))
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev hooks tables undo; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK"
while IFS= read -r l; do say "$l"; done < <(grep '^PFI' <<< "$PF" | cut -c5-200)

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-care1-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ -e "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  mkdir -p "$BK/taken-out"
  for f in wkx.py wmini.py mini.html wmini_tr.py $FRESH; do
    if [ -s "$BK/$f" ]; then cp -a "$BK/$f" "$APP/.$f.oldc1" && mv -f "$APP/.$f.oldc1" "$APP/$f"
    elif [ -f "$APP/$f" ]; then mv -f "$APP/$f" "$BK/taken-out/$f"; fi
  done
  return 0
}
put(){ local t="$APP/.$1.newc1"; cp "$WORK/stage/$1" "$t" && chown "$OWN" "$t" && chmod --reference="$APP/bot.py" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "$(sha "$WORK/stage/$1")" ]; }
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
sleep 25; J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
ER=$(grep -cE "panel: ((wfun|wtools|wtrust|whelp|wcare) (install|tick|text|pre|seen)|undo: |care |old people)" <<< "$J"); GK=$(grep -c "commands rev 4 ready: wfun wtools wtrust whelp wcare" <<< "$J")
MR=$(grep -c "mini app rev 42 at /wk/s" <<< "$J")
H1=$(curl -s --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null | grep -c 'id="hrow"')
LG=$(cd "$APP" && sudo -u "$U" timeout 60 "$PY" - "$PORT" <<'PYL' 2>/dev/null | grep '^LG'
import re, json, time, hmac, hashlib, sys, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": int(env.get("OWNER_ID") or 0), "first_name": "check"})}
k = hmac.new(b"WebAppData", env.get("BOT_TOKEN", "").encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
def get(p):
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%s%s" % (sys.argv[1], p), headers={"X-Init-Data": urllib.parse.urlencode(d)}), timeout=20) as r: return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception: return 0, {}
a, me = get("/wk/api/s/me"); b, hp = get("/wk/api/s/shop")
has = isinstance(hp.get("groups"), list) and isinstance(hp.get("table"), dict)
print("LG login=%s me=%s shop=%s my_groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, len(hp.get("groups") or [])))
PYL
)
say "journal: polling=$ok tracebacks=$TB commands=$GK module_errors=$ER mini42=$MR page=$H1"
say "${LG:-LG login=FAIL (no answer)}"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$GK" -ge 1 ] && [ "$ER" = 0 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}CARE1_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را ببند و باز کن؛ گروپ ← قفل و پاکسازی${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|commands|care|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do if [ -s "$BK/$f" ]; then [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; else [ ! -e "$APP/$f" ] || good=0; fi; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
