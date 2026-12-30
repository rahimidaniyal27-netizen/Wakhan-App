#!/usr/bin/env bash
# WAKHAN Guard — anon 1: «ادمین ناشناس» (reply) makes that person an unnamed admin, «عزل ناشناس» takes him out; and, where it is not there yet, short 1: short names of the long commands; and, where it is not there yet, everything of trust 1: what a treacherous act of an admin leads to (off / warn / remove, only the owners change it) and safe admins in one go; and, where
# it is not there yet, everything of cmds 1: new commands (bio, joke, poem, story, asl, birthday, points, rates, fonts, stickers; cleaning by time / by person / every day, deleted
# accounts, bots; timed group lock, message limit, daily numbers, new link, unnamed admins, forced add for some days, five new locks), «پیکربندی» with every
# name, «راهنما» with every command in the group, in the private chat and in the mini app (rev 40). Includes owners 1 («تنظیم مالک» / «مالک+»).
# Touches only: wkhyper.py, wmini.py, wmini_tr.py, mini.html, one line of wprivate_menu.py, and the files wkowners wkx wfun wfun_data wtools wtrust whelp.
# New tables only; nothing that is in the database is changed. Works on teach 1, owners 1, cmds 1, trust 1 or short 1, with mini app rev 37 to 40.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines of every part, the
# page and a signed login must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=063f9954a310160d6a2ffe713df012dfca3a53a2
declare -A NEW=([wkhyper.py]=de8bfab16ec777748004dd0b2197fa1f0b41ec3c826ce7deac18313775a54995 [wkowners.py]=851875ba5ae9c95ff84da23c0d0cffe9ff2eef70ba618193ead34b26d344b5ed [wkx.py]=f3b7dedbafa5142d8a985cbd49942c0a3a89f4b8e46ebbde480ff69e603515dd [wfun.py]=43e1612cd8483226a9beb1c8d70d0eb3374a83b3f6462ccfc25a69a7e663281c [wfun_data.py]=498899a6623fcb0baab6f7adaf0ccf13567d937635aac03a7fa52a9b15f66ca2 [wtools.py]=1515fb06d6e5e0a1daf03ba0a35a729378694f335fa0d52c43f726217803be8f [wtrust.py]=44a452cb9c0041a6cc1565a6f3a6e41a918f6dd7f36a788e5dad140362f527e3 [whelp.py]=b074d786908f4c1fa3725bfae651165690e3b30e68b95ce620c1fab799bf5dfc [wmini.py]=e51cbaf19e97c8e5f988b8188928304c17b3caac605f750baad7d630ba2b675e [wmini_tr.py]=d6dcecb1700a88c6b3d4569592093a41d099e9be4928dd995cfaac09640cdf4f [mini.html]=5a4f8da1b9f30e6fa3d6093096a5ebb93981289ac3cb9380aee1cede1fbef917 [patch_help.py]=42753a75d41648dc7529f90049717cc78e6d30d8999c9bc46c16ae93fbaa4574)
declare -A OLD=([wkhyper.py]="de8bfab16ec777748004dd0b2197fa1f0b41ec3c826ce7deac18313775a54995 de8bfab16ec777748004dd0b2197fa1f0b41ec3c826ce7deac18313775a54995 75afdf61fbbdeaf9a94ef6c74e8f711b2a422ba187f140f4500c37035feb8d1f 7c8c3cf9888e38bbbb3e2be670e1e086cca5ce3fb45d5c3c9d662ed9aebbee03 de8bfab16ec777748004dd0b2197fa1f0b41ec3c826ce7deac18313775a54995" [wmini.py]="e51cbaf19e97c8e5f988b8188928304c17b3caac605f750baad7d630ba2b675e 79ef93ddac12246c98e43ff97fc8cea4dc50aa396955e288d41a6040d236d3a6 ad1db6749ab399c396f8abb87cce8dfbb3f93736b22d43586b005eb6dc55871b 7b8cf56465dd9eef0f0323dfeb1aaeb8b816cd6339db129247b82114ac4be47a" [wmini_tr.py]="d6dcecb1700a88c6b3d4569592093a41d099e9be4928dd995cfaac09640cdf4f d6dcecb1700a88c6b3d4569592093a41d099e9be4928dd995cfaac09640cdf4f bfddb7570fd9fa331bf97d6cbd59be9a2c2b43e4a5a4a2b94331d84ffc7ed78f 137768dce0507bfb888da23715be6183e418f84e7dc8ea624c18405ba9d7bb4b" [mini.html]="5a4f8da1b9f30e6fa3d6093096a5ebb93981289ac3cb9380aee1cede1fbef917 5a4f8da1b9f30e6fa3d6093096a5ebb93981289ac3cb9380aee1cede1fbef917 a4b1a6d8617f94e42ec31d75b5a20bb504fd20ae0c8f7c60ee8aca9da44227d0 a45287c3b58c01de7517719e55cbf29ced1afe91c251b503832cf82afb1af03e" [wkx.py]="f3b7dedbafa5142d8a985cbd49942c0a3a89f4b8e46ebbde480ff69e603515dd 8b12c32fdb0065e076e2e15e70be2e45d0bc04004c98c4565a024291f12a1a40 13491f957fdbad326074c9c4b7a7135f32dbd2993c7ac7ccfe2e516c582562bc" [wfun.py]="43e1612cd8483226a9beb1c8d70d0eb3374a83b3f6462ccfc25a69a7e663281c 43e1612cd8483226a9beb1c8d70d0eb3374a83b3f6462ccfc25a69a7e663281c 43e1612cd8483226a9beb1c8d70d0eb3374a83b3f6462ccfc25a69a7e663281c" [wfun_data.py]="498899a6623fcb0baab6f7adaf0ccf13567d937635aac03a7fa52a9b15f66ca2 498899a6623fcb0baab6f7adaf0ccf13567d937635aac03a7fa52a9b15f66ca2 498899a6623fcb0baab6f7adaf0ccf13567d937635aac03a7fa52a9b15f66ca2" [wtools.py]="0f8d0545128ae5e34f611f313ff43e97a4008c3d48c1a460f1d8a49e203c5936 99738c6cd91eb09c73f00faad9ec2ce0417dd743d1271e66ed738f1262473c61 1f6036ceb34171a4253aa3a43ae8735615a1c3de83bee73c7722f31a7ef9798b" [whelp.py]="3778889432698ea9ff7b84605b0cb1f33d8a246d1c9ba4dbac1c1e46e8991596 17021c3587d00232fac61f6edc32d11a89c6b0ad7e243172b21ab0e6493f35ff e2f64561e1dac1325674d5aaa03663004af44d471ec413190c8feca9c64bddd0" [wtrust.py]="17ea90b356c23df69ac4b04bf98e9501dba409bd9b7155130dcb157977588b34 3c0f2bd2464e072d69e513856ff2ff16d31a0f37ea010e02b27bfab11e83ea43")
CODE="wkowners.py wfun_data.py wfun.py wtools.py wtrust.py whelp.py wkx.py wmini_tr.py mini.html wmini.py wprivate_menu.py wkhyper.py"
FRESH="wkowners.py wfun_data.py wfun.py wtools.py wtrust.py whelp.py wkx.py"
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
for f in bot.py web.py wkhyper.py wteach.py wmini.py mini.html wmini_tr.py wprivate_menu.py wowners.py wupgrade.py wstaff.py wpanel.py wbetray.py wrank.py data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
[ -x "$PY" ] || { say "${R}FAIL no python of the bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
all=1; for f in $CODE; do [ "$f" = wprivate_menu.py ] && continue; [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done
if [ $all = 1 ]; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}ANON1_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in wkhyper.py wmini.py wmini_tr.py mini.html; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
for f in $FRESH; do [ -e "$APP/$f" ] || continue; c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]:-} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done; [ $known = 1 ] || { say "${R}FAIL there is another $f; nothing changed${N}"; exit 1; }; done
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 150 ] || { say "${R}FAIL less than 150 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-anon1
rm -rf /var/tmp/wk-anon1; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
for f in "${!NEW[@]}"; do [ "$f" = patch_help.py ] || cp "$WORK/dl/$f" "$WORK/stage/$f" || { say "FAIL staging copy; nothing changed"; exit 1; }; done
HB=$("$PY" -I "$WORK/dl/patch_help.py" "$WORK/stage" 2>&1 | tail -1 | cut -c1-80)
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, asyncio, inspect, sqlite3, types
for f in ("wkhyper.py", "wkowners.py", "wkx.py", "wfun.py", "wfun_data.py", "wtools.py", "wtrust.py", "whelp.py", "wmini.py", "wmini_tr.py", "wprivate_menu.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper as H, wkowners, wkx as X, wowners, wupgrade, wstaff, wpanel as P, wstats, wnewbie, wowner, wrank, wreply, wmini
print("PF rev=" + ("OK" if H.HYPER_REV == 5 and X.REV == 3 and wmini.MINI_REV == 40 and "wkx.install(APP, panel)" in open("wkhyper.py", encoding="utf-8").read() else "FAIL"))
import wbetray as BB
co = [BB.alert, BB._evaluate, BB._hard, BB._admin_change, BB.on_my_member, BB.on_message, wrank.on_member, wrank._demote, wrank._bot_ok, wrank._refresh, P._purge_n, P.on_callback, P.handle_text, P.page_help, P._configure, P.show, P.toast, P.role_of, P.rights_of, P.admin_map, P._me, P._member, P._bot_warnings, P._deny, P.api, wnewbie.check, wowner.handle_private, H.on_callback, wowners.member]
fn = [P.help_lines, P._apply, P._record, P._forget, P.extra_hit, P._whisper_bots, P._bot_cmd, P._norm, P.can_grant, P.lock_state, P.set_lock, P._emoji_err, P._plain_text, P._plain_kb, P.B, P.KB, P.E, P._c, wstats.observe, wstats.flush, wstats.now_local, wrank._editable, wreply.rows, wreply.norm_key, wowners.current]
bad = [x.__name__ for x in co if not inspect.iscoroutinefunction(x)] + [x.__name__ for x in fn if not callable(x)] + [n for n in ("LK", "LK_FA", "LK_ICON", "LK_PAGE", "LOCK_WORDS", "ST_WORD", "ST_FA", "LOCK_RX", "DELN_RX", "_ADMS", "SESS") if not hasattr(P, n)]
print("PF hooks=" + ("OK" if not bad and isinstance(P.LK, list) and len(P.LK[0]) == 4 else "FAIL %s" % bad))
c = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % os.environ["WK_APP"], uri=True, timeout=20)
need = {"groups": {"chat_id"}, "daily": {"chat_id", "day", "joins"}, "wk_seen": {"chat_id", "user_id", "ts"}, "wk_stat_user": {"chat_id", "user_id", "day", "n", "name"}}
miss = ["%s.%s" % (t, x) for t, xs in need.items() for x in xs - {r[1] for r in c.execute("pragma table_info(%s)" % t)}]
new = [t for t in ("wk_msgidx", "wk_asl", "wk_karma", "wk_birth", "wk_timer", "wk_fun_used", "wk_stat_kind", "wk_botseen", "wk_x_done") if c.execute("select 1 from sqlite_master where name=?", (t,)).fetchone()]
print("PF tables=" + ("OK (there already: %d)" % len(new) if not miss else "FAIL %s" % miss))
# everything is hooked in once, on empty tables in memory
mem = sqlite3.connect(":memory:", check_same_thread=False); mem.row_factory = sqlite3.Row
class Ctx:
    def __enter__(s): return mem
    def __exit__(s, *a): mem.commit(); return False
for t, xs in need.items(): mem.execute("create table %s(%s)" % (t, ",".join(sorted(xs))))
G = {"id": -5, "s": {}}
warn = []
app = {"db": lambda: Ctx(), "group": lambda i: G, "active": lambda g: True, "save": lambda g: None, "logit": lambda *a: None, "OWNER": 1, "ME": {"id": 2}, "BOT": None, "ADM": {}, "log": types.SimpleNamespace(info=lambda *a: None, warning=lambda *a: warn.append(a))}
P.APP.update(app); wstats.APP.update(app)
wkowners.APP.update(app); wkowners.tables()
X.start = lambda: None
X.install(app, P)
import wfun, wtools, wtrust, whelp, wbetray
ok = X.READY == ["wfun", "wtools", "wtrust", "whelp"] and "text" in P.LK_FA and P._configure is whelp._configure and wbetray._wk_trust and callable(wtrust.hide) and "is_anonymous" in wrank.ALL_RIGHTS and wtrust.rule(G, "ab_kick") == "remove" and wfun.pick(-5, "bio")[1] and wfun.pick(-5, "joke")[1] and len(whelp.pages(True)) >= 1
print("PF parts=" + ("OK" if ok and not warn else "FAIL %s %s" % (X.READY, [str(w)[:120] for w in warn[:3]])))
wmini.P = P
ts = wmini._help_items()
import wpurge; print("PFI old cleaner: " + ("moved" if wpurge.COMMAND.match("پاکسازی قدیمی") else "not moved"))
print("PF help=" + ("OK topics=%d commands=%d" % (len(ts), sum(len(t["items"]) for t in ts)) if any(i.get("c") == "بیو" for t in ts for i in t["items"]) else "FAIL"))
src = open("bot.py", encoding="utf-8").read()
print("PFI words the bot had before: " + (" · ".join(w for w in ("بیو", "جوک", "فکاهی", "شعر", "داستان", "دیالوگ", "ارز", "تاریخ", "فونت", "استیکر", "اصل", "تولد", "بگو", "لینک جدید", "امتیاز") if '"%s":' % w in src) or "none"))
async def net():
    r = await wfun.rates(); print("PFI rates: " + (" ".join("%s=%s" % (k, round(r[k], 2)) for k in ("EUR", "AFN", "TMN") if k in r) or "not reachable"))
asyncio.run(net())
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev hooks tables parts help; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK $(grep -oE 'topics=[0-9]+ commands=[0-9]+' <<< "$PF") start_button=${HB:-FAIL}"
while IFS= read -r l; do say "$l"; done < <(grep '^PFI' <<< "$PF" | cut -c5-200)

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-anon1-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ -e "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  mkdir -p "$BK/taken-out"
  for f in wkhyper.py wprivate_menu.py wmini.py mini.html wmini_tr.py $FRESH; do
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
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, [0-9]* prompts, rev 5)" <<< "$J")
TE=$(grep -c "teach rev 1 ready" <<< "$J"); OW=$(grep -c "owners rev 1 ready" <<< "$J")
CM=$(grep -c "commands rev 3 ready: wfun wtools wtrust whelp clock=" <<< "$J")
ER=$(grep -cE "hyper (install|teach|owners|commands|tables|wrap)|hyper: missing|(wfun|wtools|wtrust|whelp) (install|tick|text|pre|seen)|help topics" <<< "$J")
MR=$(grep -c "mini app rev 40 at /wk/s" <<< "$J")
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
a, me = get("/wk/api/s/me"); b, hp = get("/wk/api/s/help")
n = sum(len(t.get("items") or []) for t in hp.get("topics") or []); has = any(i.get("c") == "بیو" for t in hp.get("topics") or [] for i in t.get("items") or [])
print("LG login=%s me=%s help=%s commands=%d groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, n, len(me.get("groups") or [])))
PYL
)
say "journal: polling=$ok tracebacks=$TB hyper5=$HV teach=$TE owners=$OW commands=$CM module_errors=$ER mini40=$MR page=$H1 $(grep -o "clock=[a-z]*" <<< "$J" | head -1)"
say "${LG:-LG login=FAIL (no answer)}"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$HV" = 1 ] && [ "$TE" = 1 ] && [ "$OW" = 1 ] && [ "$CM" = 1 ] && [ "$ER" = 0 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}ANON1_LIVE${N} backup=$BK"
  say "${Y}بعدی: در گروپ روی پیام یک نفر ریپلای کن و بنویس: ادمین ناشناس${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|hyper|teach|owners|commands|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do if [ -s "$BK/$f" ]; then [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; else [ ! -e "$APP/$f" ] || good=0; fi; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
