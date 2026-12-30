import subprocess, re, hashlib
R="/home/claude/new36/repo/"; s=open(R+"wakhan-guard-anon1.sh",encoding="utf-8").read()
C=subprocess.check_output(["git","-C",R,"rev-parse","HEAD"],text=True).strip()
C=__import__("os").environ.get("CC",C)
blob=lambda c,f: subprocess.check_output(["git","-C",R,"show",c+":guardap/"+f]); sh=lambda b: hashlib.sha256(b).hexdigest()
OLDC=["248c8da","ce42f56"]; F={"wmini.py":"wmini.py","wmini_tr.py":"wmini_tr.py","mini.html":"mini.html","wvoice.py":"wvoice.py","voice.js":"voice37/page/voice.js","mfvoice.js":"voice37/page/mfvoice.js","VERSION":"voice37/page/VERSION"}
new=" ".join("[%s]=%s"%(k,sh(blob(C,v))) for k,v in F.items())
b751="b751046"; old=" ".join('[%s]="%s"'%(f," ".join(dict.fromkeys(sh(blob(c,f)) for c in OLDC+[b751]))) for f in ("wmini.py","wmini_tr.py","mini.html"))
def cut(a,b,x,keep=True):
    global s; i=s.index(a); j=s.index(b,i); s=s[:i]+x+s[j:]
def r(a,b,n=1):
    global s; assert s.count(a)==n,(a[:80],s.count(a)); s=s.replace(a,b)
cut("# WAKHAN Guard","set -uo pipefail","""# WAKHAN Guard — voice 1 (mini app rev 41): the voice room of a group (8 numbered seats) and the call inside a private chat, in the light mini app.
# Touches only: wmini.py, wmini_tr.py, mini.html, and new: wvoice.py and the folder wkgames/voice. The database, the games and every rule of the bot stay as they are.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first -> backup -> new files -> start -> the start lines, the page and a signed
# question to the new part must be there -> otherwise the files of before come back by themselves.
""")
s=re.sub(r"(?m)^CODE_COMMIT=.*","CODE_COMMIT="+C,s); s=re.sub(r"(?m)^declare -A NEW=.*",lambda m:"declare -A NEW=("+new+")",s); s=re.sub(r"(?m)^declare -A OLD=.*",lambda m:"declare -A OLD=("+old+")",s)
s=re.sub(r'(?m)^CODE=.*','CODE="wvoice.py wmini_tr.py mini.html wmini.py"\ndeclare -A AT=([voice.js]=voice37/page/ [mfvoice.js]=voice37/page/ [VERSION]=voice37/page/)\nVV='+blob(C,F["VERSION"]).decode().strip()+'\nVD=wkgames/voice',s,count=1); s=re.sub(r'(?m)^FRESH=.*','FRESH="wvoice.py"',s)
r("for f in bot.py web.py wkhyper.py wteach.py wmini.py mini.html wmini_tr.py wprivate_menu.py wowners.py wupgrade.py wstaff.py wpanel.py wbetray.py wrank.py data/wakhan.db;","for f in bot.py web.py wmini.py mini.html wmini_tr.py wpanel.py wkgames/mafia/VERSION data/wakhan.db;")
r('for f in $CODE; do [ "$f" = wprivate_menu.py ] && continue; [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done','for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done; for f in voice.js mfvoice.js VERSION; do [ "$(sha "$APP/$VD/$f")" = "${NEW[$f]}" ] || all=0; done')
r("for f in wkhyper.py wmini.py wmini_tr.py mini.html; do\n  c=","for f in wmini.py wmini_tr.py mini.html; do\n  c="); r('[ "$(df -Pm','[ ! -L "$APP/$VD" ] || { say "${R}FAIL the voice folder is a link; nothing changed${N}"; exit 1; }\n[ "$(df -Pm')
s=s.replace("wk-anon1","wk-voice1").replace("ANON1","VOICE1").replace("backup-anon1","backup-voice1")
r('"$RAW/$CODE_COMMIT/guardap/$f"','"$RAW/$CODE_COMMIT/guardap/${AT[$f]:-}$f"')
r('for f in "${!NEW[@]}"; do [ "$f" = patch_help.py ] || cp "$WORK/dl/$f" "$WORK/stage/$f" || { say "FAIL staging copy; nothing changed"; exit 1; }; done','mkdir -p "$WORK/stage/$VD"; for f in "${!NEW[@]}"; do t="$WORK/stage/$f"; [ -n "${AT[$f]:-}" ] && t="$WORK/stage/$VD/$f"; cp "$WORK/dl/$f" "$t" || { say "FAIL staging copy; nothing changed"; exit 1; }; done')
i=s.index("HB=$("); j=s.index("\n",i); s=s[:i]+s[j+1:]
cut("import py_compile, sys, os, re, asyncio, inspect","PYF\n)",'''import py_compile, sys, os, re, ast, asyncio, sqlite3, types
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
print("PF link=" + ("OK" if "startapp=p" in src and "t.me/" in src else "FAIL %s" % src.replace("\\n", " ")[:160]))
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
''')
r("for k in compile rev hooks tables parts help; do","for k in compile rev hooks link room; do")
r("""say "preflight: OK $(grep -oE 'topics=[0-9]+ commands=[0-9]+' <<< "$PF") start_button=${HB:-FAIL}"\n""",'say "preflight: OK (two invented people sat in a voice room of the copy)"\n')
i=s.index("while IFS= read -r l; do say \"$l\"; done < <(grep '^PFI'"); j=s.index("\n",i); s=s[:i]+s[j+1:]
r('[ $bk_ok = 1 ] || { say "${R}FAIL backup;','[ ! -e "$APP/$VD" ] || cp -a "$APP/$VD" "$BK/voice" || bk_ok=0\n[ $bk_ok = 1 ] || { say "${R}FAIL backup;')
r("for f in wkhyper.py wprivate_menu.py wmini.py mini.html wmini_tr.py $FRESH; do","for f in wmini.py mini.html wmini_tr.py $FRESH; do")
r('elif [ -f "$APP/$f" ]; then mv -f "$APP/$f" "$BK/taken-out/$f"; fi\n  done\n','elif [ -f "$APP/$f" ]; then mv -f "$APP/$f" "$BK/taken-out/$f"; fi\n  done\n  if [ "$VIN" = 1 ]; then [ ! -e "$APP/$VD" ] || mv "$APP/$VD" "$BK/taken-out/voice"; [ ! -e "$BK/voice" ] || cp -a "$BK/voice" "$APP/$VD"; fi\n')
r("restore(){\n","VIN=0\nrestore(){\n")
r('inst_ok=1\nfor f in $CODE;','inst_ok=1; NV="$APP/wkgames/.voice.new"; [ ! -e "$NV" ] || mv "$NV" "$BK/left-over"\ncp -a "$WORK/stage/$VD" "$NV" && chown -R "$OWN" "$NV" && VIN=1 && { [ ! -e "$APP/$VD" ] || mv "$APP/$VD" "$BK/was-voice"; } && mv "$NV" "$APP/$VD" || inst_ok=0\nfor f in $CODE;')
cut("HV=$(grep","MR=$(grep","ER=$(grep -cE \"wmini: games:|games: voice\" <<< \"$J\"); GR=$(grep \"games ready: \" <<< \"$J\" | tail -1)\" \"; GK=0; [[ \"$GR\" == *\"voice=$VV \"* && \"$GR\" == *\"mafia=\"* && \"$GR\" == *\"fisk=\"* ]] && GK=1\n")
r("mini app rev 40 at","mini app rev 41 at")
r('b, hp = get("/wk/api/s/help")','b, hp = get("/wk/api/s/vc/rooms")'); cut("n = sum(len(t.get","print(\"LG","has = hp.get(\"ok\") is True and isinstance(hp.get(\"list\"), list)\n")
r('"LG login=%s me=%s help=%s commands=%d groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, n, len(me.get("groups") or []))','"LG login=%s me=%s voice=%s my_groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, len(hp.get("list") or []))')
r('say "${LG:-LG','V1=$(curl -s -o /dev/null -w \'%{http_code}\' --max-time 10 "http://127.0.0.1:$PORT/wk/gs/voice/$VV/voice.js" 2>/dev/null)\nsay "${LG:-LG')
cut('say "journal:','V1=','say "journal: polling=$ok tracebacks=$TB games=$GK module_errors=$ER mini41=$MR page=$H1"\n'); r('say "${LG:-LG login=FAIL (no answer)}"','say "${LG:-LG login=FAIL (no answer)} file=$V1"')
r('[ "$HV" = 1 ] && [ "$TE" = 1 ] && [ "$OW" = 1 ] && [ "$CM" = 1 ] && [ "$ER" = 0 ]','[ $GK = 1 ] && [ "$ER" = 0 ] && [ "$V1" = 200 ]')
s=re.sub(r"بعدی: [^$]*\$\{N\}","بعدی: مینی‌اپ را ببند و باز کن؛ بازی ← اتاق صوتی گروپ${N}",s)
r('grep -E "Error|Traceback|hyper|teach|owners|commands|panel:|mini"','grep -E "Error|Traceback|voice|games|panel:|mini"')
open(R+"wakhan-guard-voice1.sh","w",encoding="utf-8").write(s); print("written", C)
