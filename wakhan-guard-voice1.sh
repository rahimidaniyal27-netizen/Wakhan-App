#!/usr/bin/env bash
# WAKHAN Guard — voice 1 (mini app rev 41): the voice room of a group (8 numbered seats) and the call inside a private chat, in the light mini app.
# Touches only: wmini.py, wmini_tr.py, mini.html, and new: wvoice.py and the folder wkgames/voice. The database, the games and every rule of the bot stay as they are.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines, the page and a signed
# question to the new part must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=164a77e0f0f4859d7d0fc8e289d49e0d9068686d
declare -A NEW=([wmini.py]=3b31c8016d0e0e40b13cc780113f65b78c06320becb2083629c82d0861d4a81a [wmini_tr.py]=240a0c6a8971e08b288fb407ce059e3ec4389ad96b5b06bc2ede6825b0d9b033 [mini.html]=02b5c9ffe806cb27743c80b94736826ee3bbb2b9bd664f2437da22fa385b3f82 [wvoice.py]=987526ddb81054fd8b5291217918d26175db3bdeeac1edcddd1149d333a9b2ea [voice.js]=36e5f522e31dd2199070a4b0c9a362b261413aaa011eed7f40c9b42cf7566350 [mfvoice.js]=6fab6bde3f7c2da852ace5bbf8dbb681336fcfffddcde162bd92e4da2673e7c6 [VERSION]=3756ee6ee75f1ce606615199c570d2b6fb262438b9548bebb5cc918d09bf6fb8)
declare -A OLD=([wmini.py]="e51cbaf19e97c8e5f988b8188928304c17b3caac605f750baad7d630ba2b675e" [wmini_tr.py]="d6dcecb1700a88c6b3d4569592093a41d099e9be4928dd995cfaac09640cdf4f" [mini.html]="5a4f8da1b9f30e6fa3d6093096a5ebb93981289ac3cb9380aee1cede1fbef917 f7677e5ac1af4d1650d0a7491ff626b405b6fbdfb7238cbd7ee0eb4cc2e7e717")
CODE="wvoice.py wmini_tr.py mini.html wmini.py"
declare -A AT=([voice.js]=voice37/page/ [mfvoice.js]=voice37/page/ [VERSION]=voice37/page/)
VV=vc4c77fb02
VD=wkgames/voice
FRESH="wvoice.py"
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
for f in bot.py web.py wmini.py mini.html wmini_tr.py wpanel.py wkgames/mafia/VERSION data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
[ -x "$PY" ] || { say "${R}FAIL no python of the bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done; for f in voice.js mfvoice.js VERSION; do [ "$(sha "$APP/$VD/$f")" = "${NEW[$f]}" ] || all=0; done
if [ $all = 1 ]; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}VOICE1_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in wmini.py wmini_tr.py mini.html; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
for f in $FRESH; do [ -e "$APP/$f" ] || continue; c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]:-} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done; [ $known = 1 ] || { say "${R}FAIL there is another $f; nothing changed${N}"; exit 1; }; done
[ ! -L "$APP/$VD" ] || { say "${R}FAIL the voice folder is a link; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 150 ] || { say "${R}FAIL less than 150 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-voice1
rm -rf /var/tmp/wk-voice1; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/${AT[$f]:-}$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
mkdir -p "$WORK/stage/$VD"; for f in "${!NEW[@]}"; do t="$WORK/stage/$f"; [ -n "${AT[$f]:-}" ] && t="$WORK/stage/$VD/$f"; cp "$WORK/dl/$f" "$t" || { say "FAIL staging copy; nothing changed"; exit 1; }; done
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, ast, asyncio, sqlite3, types
for f in ("wvoice.py", "wmini.py", "wmini_tr.py"): py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wmini_tr, wvoice, wpanel as P
print("PF rev=" + ("OK" if wmini.MINI_REV == 41 and "vc_t" in wmini.UI and "vc_t" in wmini_tr.UI["ps"] and not wmini._wants_old({"tgWebAppStartParam": "v_m1234567"}) and wmini._game_version("voice") else "FAIL"))
def names(f):
    t = ast.parse(open(f, encoding="utf-8").read()); return t, {n.name: n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}, {x.id for n in t.body if isinstance(n, (ast.Assign, ast.AnnAssign)) for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)} | {a.asname or a.name for n in t.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
bt, bf, bn = names("bot.py"); wt, wf, wn = names("web.py")
miss = [n for n in ("pc_is", "pc_room", "pc_link", "ulang", "btn", "group", "db") if n not in bf and n not in bn] + [n for n in ("KM",) if n not in bn and n not in bf] + [n for n in ("v_member", "ice_servers", "check_init") if n not in wf and n not in wn]
if "v_member" in wf and not isinstance(wf["v_member"], ast.AsyncFunctionDef): miss.append("v_member is not async")
if not asyncio.iscoroutinefunction(P.role_of): miss.append("role_of")
print("PF hooks=" + ("OK" if not miss else "FAIL %s" % miss))
src = ast.unparse(bf["pc_link"]) if "pc_link" in bf else ""
print("PF link=" + ("OK" if "startapp=p" in src and "t.me/" in src else "FAIL %s" % src.replace("\n", " ")[:160]))
c = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % os.environ["WK_APP"], uri=True, timeout=20); c.execute("select chat_id, title from groups limit 1").fetchall()
class Ctx:
    def __enter__(s): return mem
    def __exit__(s, *a): return False
mem = sqlite3.connect(":memory:"); mem.executescript("create table groups(chat_id integer, title text); insert into groups values(-1001234567,'x')")
async def yes(c_, u): return True
async def none(b, c_, u): return None
P.role_of = none
B = types.SimpleNamespace(db=Ctx, PC_MAX=6, pc_is=lambda r, u: False, pc_link=lambda r: "https://t.me/x_bot?startapp=p" + r, ulang=lambda u: "fa", group=lambda i: {"title": "x", "lang": "fa"})
async def play():
    V = wvoice.Voice({"B": B, "v_member": yes, "ice_servers": lambda u: []}); K = "g:-1001234567"
    a = await V.do_join(1, {"first_name": "a"}, {"room": K, "sid": "aaaaaaaa1"}); b = await V.do_join(2, {"first_name": "b"}, {"room": K, "sid": "bbbbbbbb2"})
    await V.do_mic(2, {}, {"room": K, "sid": "bbbbbbbb2", "on": True}); await V.do_sig(1, {}, {"room": K, "sid": "aaaaaaaa1", "to": 2, "type": "offer", "data": {}})
    r = await V.do_state(2, {}, {"room": K, "sid": "bbbbbbbb2", "v": 0, "s": 0}); await V.do_leave(1, {}, {"room": K, "sid": "aaaaaaaa1"}); await V.do_leave(2, {}, {"room": K, "sid": "bbbbbbbb2"})
    return b["view"]["seats"][:2] == [1, 2] and len(r["sig"]) == 1 and not V.rooms and V.link(K) == "https://t.me/x_bot?startapp=v_m1001234567"
print("PF room=" + ("OK" if asyncio.run(play()) else "FAIL"))
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev hooks link room; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK (two invented people sat in a voice room of the copy)"

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-voice1-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ -e "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ ! -e "$APP/$VD" ] || cp -a "$APP/$VD" "$BK/voice" || bk_ok=0
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
VIN=0
restore(){
  trap '' INT TERM
  mkdir -p "$BK/taken-out"
  for f in wmini.py mini.html wmini_tr.py $FRESH; do
    if [ -s "$BK/$f" ]; then cp -a "$BK/$f" "$APP/.$f.oldc1" && mv -f "$APP/.$f.oldc1" "$APP/$f"
    elif [ -f "$APP/$f" ]; then mv -f "$APP/$f" "$BK/taken-out/$f"; fi
  done
  if [ "$VIN" = 1 ]; then [ ! -e "$APP/$VD" ] || mv "$APP/$VD" "$BK/taken-out/voice"; [ ! -e "$BK/voice" ] || cp -a "$BK/voice" "$APP/$VD"; fi
  return 0
}
put(){ local t="$APP/.$1.newc1"; cp "$WORK/stage/$1" "$t" && chown "$OWN" "$t" && chmod --reference="$APP/bot.py" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "$(sha "$WORK/stage/$1")" ]; }
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1; NV="$APP/wkgames/.voice.new"; [ ! -e "$NV" ] || mv "$NV" "$BK/left-over"
cp -a "$WORK/stage/$VD" "$NV" && chown -R "$OWN" "$NV" && VIN=1 && { [ ! -e "$APP/$VD" ] || mv "$APP/$VD" "$BK/was-voice"; } && mv "$NV" "$APP/$VD" || inst_ok=0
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
ER=$(grep -cE "wmini: games:|games: voice" <<< "$J"); GR=$(grep "games ready: " <<< "$J" | tail -1)" "; GK=0; [[ "$GR" == *"voice=$VV "* && "$GR" == *"mafia="* && "$GR" == *"fisk="* ]] && GK=1
MR=$(grep -c "mini app rev 41 at /wk/s" <<< "$J")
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
a, me = get("/wk/api/s/me"); b, hp = get("/wk/api/s/vc/rooms")
has = hp.get("ok") is True and isinstance(hp.get("list"), list)
print("LG login=%s me=%s voice=%s my_groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, len(hp.get("list") or [])))
PYL
)
say "journal: polling=$ok tracebacks=$TB games=$GK module_errors=$ER mini41=$MR page=$H1"
V1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/gs/voice/$VV/voice.js" 2>/dev/null)
say "${LG:-LG login=FAIL (no answer)} file=$V1"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ $GK = 1 ] && [ "$ER" = 0 ] && [ "$V1" = 200 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}VOICE1_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را ببند و باز کن؛ بازی ← اتاق صوتی گروپ${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|voice|games|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do if [ -s "$BK/$f" ]; then [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; else [ ! -e "$APP/$f" ] || good=0; fi; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
