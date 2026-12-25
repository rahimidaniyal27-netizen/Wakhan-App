"""publish/: the files of rev 27 and the installer made from the one of rev 26 (before/after pairs only). usage: mkpub.py [COMMIT]"""
import hashlib, io, os, re, shutil, subprocess, sys, tarfile
H = '/home/claude/ludo/r27/'; P = H + 'pub/'; A = H + 'app27/'; COMMIT = sys.argv[1] if len(sys.argv) > 1 else '27' + '0' * 36 + '27'; sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
for f in ('wmini.py', 'mini.html', 'wmini_tr.py', 'patch_fix2.py'): shutil.copy(H + 'new/' + f, P + f)
files = ['wludo.py'] + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
sums = ''.join('%s  %s\n' % (sha(A + f), f) for f in files); open(A + 'wkgames/SUMS', 'w').write(sums); files.append('wkgames/SUMS')
def clean(t): t.uid = t.gid = 0; t.uname = t.gname = 'root'; t.mtime = 1766620800; t.mode = 0o755 if t.isdir() else 0o644; return t
raw = io.BytesIO()
with tarfile.open(fileobj=raw, mode='w', format=tarfile.USTAR_FORMAT) as t:
    ds = sorted({os.path.dirname(f) for f in files if '/' in f}); ds = sorted({'/'.join(d.split('/')[:i]) for d in ds for i in range(1, d.count('/') + 2)})
    for d in ds: t.add(A + d, d, recursive=False, filter=clean)
    for f in files: t.add(A + f, f, filter=clean)
import gzip
with open(P + 'wkgames-r27.tgz', 'wb') as fh:
    with gzip.GzipFile(filename='', fileobj=fh, mode='wb', mtime=0, compresslevel=9) as g: g.write(raw.getvalue())
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'ui')}
s = open('/home/claude/mb/repo/wakhan-guard-mini26.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:110], s.count(a), n); s = s.replace(a, b)
a, b = s.index('# WAKHAN Guard — mini app rev 26'), s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 27 (on top of rev 25 or rev 26): the ludo of the Wakhan app inside the red mini app, the new games page, the word «لدو» in
# groups; contains every repair of rev 26 too. New: wludo.py, wkludo/, wkgames/. Replaced: wmini.py, mini.html, wmini_tr.py. Changed in place by
# patch_fix2.py (named units with before/after texts: what does not fit this server is left out and named; only the unit «chat» is needed): web.py,
# bot.py, wmedia_review.py, wexceptions.py, wgames.py, games.js. Everything is tried in a staging copy first (two invented people play ludo there); all
# files are saved before anything changes; automatic rollback on a failure or an interrupt; a real signed login over the public address must work
# (built on this server from the bot's own key, which is never printed; nothing is written into any chat). The ludo keeps its own data/wkludo.db.
''' + s[b:]
old26 = re.search(r'^declare -A NEW=.*$', s, re.M)[0]; o26 = dict(re.findall(r'\[([\w.]+)\]=([0-9a-f]{64})', old26)); old25 = re.search(r'^declare -A OLD=.*$', s, re.M)[0]; o25 = dict(re.findall(r'\[([\w.]+)\]=([0-9a-f]{64})', old25)); CODE = ('wmini.py', 'mini.html', 'wmini_tr.py'); m = lambda d, k: ' '.join('[%s]=%s' % (f, d[f]) for f in k)
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT)
new = {f: sha(P + f) for f in CODE + ('patch_fix2.py', 'wkgames-r27.tgz')}
rep(old26, 'declare -A NEW=(%s)' % m(new, new)); rep(old25, 'declare -A OLD=(%s)      # rev 25\ndeclare -A O26=(%s)      # rev 26\nSUMS=%s      # list of all files of the games, inside the archive\nVLUDO=%s; VUI=%s' % (m(o25, CODE), m(o26, CODE), sha(A + 'wkgames/SUMS'), V['ludo'], V['ui']))
rep('PATCHED="web.py bot.py wmedia_review.py wexceptions.py"\n', 'PATCHED="web.py bot.py wmedia_review.py wexceptions.py wgames.py games.js"\nGAMES="wludo.py wkludo wkgames"      # new here: they stand beside the bot, only wmini.py calls them\n')
rep('for f in pc_full pc_sweep _pc_rmfile; do grep -q "^def $f(" "$APP/web.py" || done_all=0; done\n', 'for f in pc_full pc_sweep _pc_rmfile; do grep -q "^def $f(" "$APP/web.py" || done_all=0; done\ngames_ok(){ [ "$(sha "$1/wkgames/SUMS")" = "$SUMS" ] && (cd "$1" && sha256sum -c --quiet wkgames/SUMS) >/dev/null 2>&1; }\ngames_ok "$APP" || done_all=0\n')
rep('MINI26_LIVE already installed', 'MINI27_LIVE already installed')
rep('''[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 25) version''', '''[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${O26[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 25 or 26) version''')
s = s.replace('/tmp/wkg26.', '/tmp/wkg27.').replace('backup-mini26-', 'backup-mini27-').replace('.new26', '.new27').replace('.old26', '.old27').replace('patch_fix1.py', 'patch_fix2.py').replace('FIX1_OK', 'FIX2_OK')
rep('# ---- preflight in a staging copy (nothing in $APP touched yet)\n', '''mkdir "$WKT/games" && tar -xzf "$WKT/wkgames-r27.tgz" -C "$WKT/games" --no-same-owner && [ -z "$(find "$WKT/games" ! -type f ! -type d -print -quit)" ] && [ "$(ls -A "$WKT/games" | sort | tr '\\n' ' ')" = "wkgames wkludo wludo.py " ] && games_ok "$WKT/games" || { say "${R}FAIL the games archive is not complete; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 200 ] || { say "${R}FAIL less than 200 MB free on the disk; nothing changed${N}"; exit 1; }
for d in $GAMES; do [ ! -L "$APP/$d" ] || { say "${R}FAIL $d is a link; nothing changed${N}"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
''')
rep('cp -a "$APP"/*.py "$APP/mini.html" "$APP/index.html" "$WKT/stage/" && for f in $CODE;', 'cp -a "$APP"/*.py "$APP/mini.html" "$APP/index.html" "$APP/games.js" "$WKT/stage/" && for d in $GAMES; do cp -a "$WKT/games/$d" "$WKT/stage/"; done && for f in $CODE;')
rep('"wkhyper.py", "wtabchi.py"):\n    py_compile', '"wkhyper.py", "wtabchi.py", "wgames.py", "wludo.py"):\n    py_compile'); rep('wmini.MINI_REV == 26 and', 'wmini.MINI_REV == 27 and')
rep('''wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else None,''', '''wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else {"id": 8, "first_name": "U"} if raw == "ok8" else None,''')
rep('and w(MD(p="arena")) and not w(MD(p="plan"))', 'and not w(MD(p="arena")) and not w(MD(p="games")) and w(MD(old="1", p="arena", g="chess")) and not w(MD(tgWebAppStartParam="ludo_" + "a" * 22)) and not w(MD(tgWebAppStartParam="ludog_m1001234567")) and not w(MD(p="plan"))')
rep('''import sqlite3 as _sq
_c = _sq.connect(''', '''# the ludo: installed, served, and two invented people really play (own little database in this staging copy)
def ludo():
    import json, wludo, wgames
    if wmini.GAMES_V != {"ludo": os.environ["WK_LUDO"], "ui": os.environ["WK_UI"]}: return "versions %s" % wmini.GAMES_V
    if not wludo.HERE == os.path.abspath("."): return "folder"
    if "group" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.ludo_url(-1005) != "https://t.me/x?startapp=ludog_m1005": return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]{2,12}}/{v}/{p:.+}", wludo.static); wludo.G.routes(small); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        async def q(who, path, body=None):
            r = await c.request("POST" if body is not None else "GET", "/wk/api/s/lg" + path, json=body, headers={"X-Init-Data": who} if who else {}); return r.status, (await r.json()) if r.content_type == "application/json" else {}
        try:
            for p, n in (("/wk/gs/ludo/v/games-ui/index.html", 500), ("/wk/gs/ludo/v/host.js", 9000), ("/wk/gs/ui/v/logo_ludo.webp", 3000)):
                r = await c.get(p); b = await r.read()
                if r.status != 200 or len(b) < n: return "file %s %s/%d" % (p, r.status, len(b))
            for p in ("/wk/gs/ludo/v/..%2f..%2f..%2f.env", "/wk/gs/ludo/v/%2e%2e/%2e%2e/%2e%2e/bot.py"):
                if (await c.get(p)).status != 404: return "folder guard"
            if (await q(None, "/home"))[0] != 401: return "without login"
            i, a = ("%032x" % 1, "%032x" % 2), lambda n: "%032x" % (100 + n)
            st, m = await q("ok", "/create", dict(instance=i[0], action_id=a(1), game="ludo", public=False))
            if not m.get("ok"): return "create %s" % str(m)[:60]
            st, t = await q("ok", "/%s/link" % m["id"], dict(instance=i[0], action_id=a(2))); st, j = await q("ok8", "/join_link", dict(instance=i[1], action_id=a(3), token=t.get("token")))
            if not j.get("ok"): return "join %s" % str(j)[:60]
            st, v = await q("ok", "/%s?instance=%s" % (m["id"], i[0])); st, v = await q("ok", "/%s/action" % m["id"], dict(instance=i[0], action_id=a(4), expected_version=v["version"], action={"type": "start"}))
            if not v.get("ok"): return "start %s" % str(v)[:60]
            done = 0
            for n in range(120):
                await asyncio.sleep(.1)
                for w_ in (0, 1):
                    st, v = await q(("ok", "ok8")[w_], "/%s?instance=%s" % (m["id"], i[w_])); s_ = v.get("state") or {}
                    if v.get("status") == "active" and s_.get("turn") == v.get("seat") and s_.get("phase") == "roll": st, r = await q(("ok", "ok8")[w_], "/%s/action" % m["id"], dict(instance=i[w_], action_id=a(10 + 2 * n + w_), expected_version=v["version"], action={"type": "roll"})); done += bool(r.get("ok"))
                if done: return ""      # one roll that the server accepts is enough: after a six the same person has to move first
            return "nobody could roll (%s)" % v.get("status")
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = ludo()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF ludo=" + ("OK" if not _l else "FAIL " + _l))
import sqlite3 as _sq
_c = _sq.connect(''')
rep('env WK_APP="$APP" WK_FIX="$CV" timeout 200', 'env WK_APP="$APP" WK_FIX="$CV" WK_LUDO="$VLUDO" WK_UI="$VUI" timeout 260'); rep('chats session fixes html tables; do', 'chats session fixes ludo html tables; do')
# backup, install, rollback of the new folders
rep('rollback(){ for f in $ORDER; do', '''cp -a "$APP/data/wkludo.db" "$BK/" 2>/dev/null
GIN=""      # which of the new files and folders this run has put in place
rollback(){ trap '' INT TERM; for d in $GIN; do mkdir -p "$BK/taken-out" && mv "$APP/$d" "$BK/taken-out/$d"; [ -e "$BK/was/$d" ] && mv "$BK/was/$d" "$APP/$d"; done; GIN=""; for f in $ORDER; do''')
rep('inst_ok=1\nfor f in $ORDER; do', '''inst_ok=1
NG=$(mktemp -d "$APP/.mini27.XXXXXX") && mkdir -p "$BK/was" || inst_ok=0
for d in $GAMES; do [ $inst_ok = 1 ] && cp -a "$WKT/games/$d" "$NG/" || inst_ok=0; done
[ $inst_ok = 1 ] && games_ok "$NG" && chown -R --reference="$APP/bot.py" "$NG" || inst_ok=0
trap '' INT TERM      # the few moves of the folders are not interrupted: a folder is either still old or noted as new
for d in $GAMES; do [ $inst_ok = 1 ] || break; if [ -e "$APP/$d" ]; then mv "$APP/$d" "$BK/was/$d" || { inst_ok=0; break; }; fi; GIN="$GIN $d"; mv "$NG/$d" "$APP/$d" || inst_ok=0; done
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
case "$NG" in "$APP"/.mini27.??????) rm -rf -- "$NG";; esac
for f in $ORDER; do''')
rep('|| inst_ok=0; done\n[ $inst_ok = 1 ] || { rollback;', '|| inst_ok=0; done\ngames_ok "$APP" || inst_ok=0\n[ $inst_ok = 1 ] || { rollback;')
rep('MR=$(grep -c "mini app rev 26 at /wk/s" <<< "$J")', 'MR=$(grep -c "mini app rev 27 at /wk/s" <<< "$J")\nGR=$(grep -c "games ready: ludo=$VLUDO ui=$VUI" <<< "$J")')
rep('PL=$(grep "panel:\\|wmini:\\|', 'PL=$(grep "games: \\|panel:\\|wmini:\\|')
rep('F8=$(kind "$PUB?p=pc")\n', 'F8=$(kind "$PUB?p=pc"); F9=$(kind "$PUB?old=1&p=arena&g=chess")\n')
rep('profile=$F6 chats=$F8 (want new) old=$F3 games=$F4 call=$F7 (want old)', 'profile=$F6 chats=$F8 games=$F4 (want new) old=$F3 chess=$F9 call=$F7 (want old)')
rep('''fc = post("/wk/api/voice/poll", {"cid": "p:000000000000"})\n''', '''fc = post("/wk/api/voice/poll", {"cid": "p:000000000000"})
def pj(path, body):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, data=json.dumps(body).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "X-Init-Data": i}), timeout=25) as x: return json.loads(x.read().decode())
    except Exception: return {}
gv = me.get("gv") or {}; g1 = raw("/wk/gs/ludo/%s/games-ui/index.html" % gv.get("ludo")); g2 = raw("/wk/gs/ui/%s/logo_ludo.webp" % gv.get("ui")); gh, ghd = get("/wk/api/s/lg/home", i); gn = get("/wk/api/s/lg/home")[0]
sid = pj("/wk/api/s/lg/sock", {"ticket": pj("/wk/api/s/lg/socket", {"instance": "0" * 31 + "9"}).get("ticket")}).get("sid") or "-"; at, wait, why = 0, 0, "?"
for _ in range(6):      # the first answers bring what is new; then one has to stay open for 20 seconds: does the proxy allow that?
    t0 = time.time(); st, r = get("/wk/api/s/lg/sock?sid=%s&a=%d" % (sid, at), i); wait = time.time() - t0; why = st
    if st != 200 or not r.get("ok") or not r.get("m"): break
    at = r["m"][-1][0]
pj("/wk/api/s/lg/sock", {"sid": sid, "close": 1})
gok = g1[0] == 200 and b"app.js" in g1[1] and g2[0] == 200 and gh == 200 and ghd.get("ok") and gn == 401 and sid != "-"
''')
rep('ok = (pf, pn, pa, po) == (200, 401, 200, 200) and', 'ok = gok and (pf, pn, pa, po) == (200, 401, 200, 200) and')
rep('print("LG private_chats=%s', 'print("LG ludo=%s page=%s/%dB logo=%s/%dB home=%s without=%s line=%s open_answer=%.1fs/%s (want 20)" % ("OK" if gok else "FAIL", g1[0], len(g1[1]), g2[0], len(g2[1]), gh, gn, "OK" if sid != "-" else "FAIL", wait, why))\nprint("LG private_chats=%s')
rep('sudo -u "$U" timeout 90 "$PY" - <<\'PYL\'', 'sudo -u "$U" timeout 180 "$PY" - <<\'PYL\'')
rep('mini26=$MR panel26=$PR', 'mini27=$MR games=$GR panel26=$PR'); rep('[ "$MR" = 1 ] && [ "$PR" = 1 ]', '[ "$MR" = 1 ] && [ "$GR" = 1 ] && [ "$PR" = 1 ]'); rep('"$F1$F2$F5$F6$F8$F3$F4$F7" = newnewnewnewnewoldoldold', '"$F1$F2$F5$F6$F8$F4$F3$F9$F7" = newnewnewnewnewnewoldoldold')
rep('MINI26_LIVE${N} backup=$BK', 'MINI27_LIVE${N} backup=$BK'); rep('همه چیز مثل پیش است، فقط درست‌تر و امن‌تر${N}', 'بخش «بازی» ← «لدو». در گروپ هم بنویس: لدو${N}')
rep('grep -E "Error|Traceback|hyper|wmini|mini app|tabchi"', 'grep -E "Error|Traceback|hyper|wmini|mini app|games|tabchi"')
left = [l for l in s.split('\n') if re.search(r'(?<!rev )26(?!\d)', l) and not re.search(r'[0-9a-f]{64}', l)]
open(P + 'wakhan-guard-mini27.sh', 'w', encoding='utf-8').write(s); print('archive', os.path.getsize(P + 'wkgames-r27.tgz') // 1024, 'kB', len(files), 'files', V); print('\n'.join(x[:200] for x in left))
