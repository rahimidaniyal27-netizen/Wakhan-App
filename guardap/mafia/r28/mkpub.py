"""pub/: the files of rev 28 and the installer made from the one of rev 27 (before/after pairs only).
usage: mkpub.py            step 1: files + installer with a dummy commit, for the rehearsals (reh.sh)
       mkpub.py COMMIT     step 2: the same files, the installer pinned to the commit that holds them in guardap/ (compared with the clone when it is there)"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile
H = '/home/claude/agents/r28/'; P = H + 'pub/'; A = H + 'app28/'; REPO = '/home/claude/mb/repo'; COMMIT = sys.argv[1] if len(sys.argv) > 1 else '28' + '0' * 36 + '28'; assert re.fullmatch('[0-9a-f]{40}', COMMIT), 'the full commit, 40 characters'
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest(); os.makedirs(P, exist_ok=True); CODE = ('wmini.py', 'mini.html', 'wmini_tr.py')
for f in CODE + ('patch_fix3.py',): shutil.copy(H + 'new/' + f, P + f)
assert all(sha(P + f) == sha(A + f) for f in CODE), 'app28 is older than new/: run mk28.sh'
STUB = os.path.exists(A + 'wkgames/mafia/stub.js')
if STUB and len(sys.argv) > 1: sys.exit('STOP: app28 holds the stub page. First: mk28.sh ENGINE/wmafia.py FOLDER_OF_THE_PAGE')
files = ['wludo.py', 'wmafia.py'] + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
sums = ''.join('%s  %s\n' % (sha(A + f), f) for f in files); open(A + 'wkgames/SUMS', 'w').write(sums); files.append('wkgames/SUMS')
def clean(t): t.uid = t.gid = 0; t.uname = t.gname = 'root'; t.mtime = 1766620800; t.mode = 0o755 if t.isdir() else 0o644; return t
raw = io.BytesIO()
with tarfile.open(fileobj=raw, mode='w', format=tarfile.USTAR_FORMAT) as t:
    ds = sorted({os.path.dirname(f) for f in files if '/' in f}); ds = sorted({'/'.join(d.split('/')[:i]) for d in ds for i in range(1, d.count('/') + 2)})
    for d in ds: t.add(A + d, d, recursive=False, filter=clean)
    for f in files: t.add(A + f, f, filter=clean)
with open(P + 'wkgames-r28.tgz', 'wb') as fh:
    with gzip.GzipFile(filename='', fileobj=fh, mode='wb', mtime=0, compresslevel=9) as g: g.write(raw.getvalue())
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'mafia', 'ui')}
s = open(REPO + '/wakhan-guard-mini27.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:110], s.count(a), n); s = s.replace(a, b)
a, b = s.index('# WAKHAN Guard — mini app rev 27'), s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 28 (on top of rev 25, 26 or 27): our own mafia game inside the red mini app, the word «مافیا» in groups; contains everything of
# rev 26 and 27 too (the repairs, the ludo). New: wmafia.py, wkgames/mafia/ (and wludo.py, wkludo/, wkgames/ where rev 27 is missing). Replaced: wmini.py,
# mini.html, wmini_tr.py. Changed in place by patch_fix3.py (named units with before/after texts: what does not fit this server is left out and named; only
# the unit «chat» is needed): web.py, bot.py, wmedia_review.py, wexceptions.py, wgames.py, games.js, wmenu.py. Everything is tried in a staging copy first
# (invented people play ludo and mafia there); all files are saved before anything changes; automatic rollback on a failure or an interrupt; afterwards a real
# signed login over the public address must work and five invented people must get a mafia table (logins built on this server from the bot's own key, which is
# never printed; nothing is written into any chat; the table is taken away again). The games keep their own data/wkludo.db and data/wmafia.json.
''' + s[b:]
# ---- sums and names
old = {n: re.search(r'^declare -A %s=.*$' % n, s, re.M)[0] for n in ('NEW', 'OLD', 'O26')}; d = {n: dict(re.findall(r'\[([\w.-]+)\]=([0-9a-f]{64})', t)) for n, t in old.items()}; m = lambda d, k: ' '.join('[%s]=%s' % (f, d[f]) for f in k)
new = {f: sha(P + f) for f in CODE + ('patch_fix3.py', 'wkgames-r28.tgz')}
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT); rep(old['NEW'], 'declare -A NEW=(%s)' % m(new, new)); rep(old['O26'], old['O26'] + '\ndeclare -A O27=(%s)      # rev 27' % m(d['NEW'], CODE))
rep(re.search(r'^SUMS=[0-9a-f]{64}', s, re.M)[0], 'SUMS=' + sha(A + 'wkgames/SUMS')); rep(re.search(r'^VLUDO=.*$', s, re.M)[0], 'VLUDO=%s; VMAFIA=%s; VUI=%s' % (V['ludo'], V['mafia'], V['ui']))
rep('PATCHED="web.py bot.py wmedia_review.py wexceptions.py wgames.py games.js"', 'PATCHED="web.py bot.py wmedia_review.py wexceptions.py wgames.py games.js wmenu.py"')
rep('GAMES="wludo.py wkludo wkgames"      # new here: they stand beside the bot, only wmini.py calls them', 'GAMES="wludo.py wmafia.py wkludo wkgames"      # they stand beside the bot, only wmini.py calls them')
rep('''[ "$c" = "${O26[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 25 or 26) version''', '''[ "$c" = "${O26[$f]}" ] || [ "$c" = "${O27[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 25, 26 or 27) version''')
rep('MINI27_LIVE already installed', 'MINI28_LIVE already installed')
for x, y in (('/tmp/wkg27.', '/tmp/wkg28.'), ('wkgames-r27.tgz', 'wkgames-r28.tgz'), ('backup-mini27-', 'backup-mini28-'), ('.new27', '.new28'), ('.old27', '.old28'), ('.mini27.', '.mini28.'), ('patch_fix2.py', 'patch_fix3.py'), ('FIX2_OK', 'FIX3_OK')): assert x in s, x; s = s.replace(x, y)
rep('= "wkgames wkludo wludo.py " ]', '= "wkgames wkludo wludo.py wmafia.py " ]')
# ---- a full disk: the way back needs no space (a second name for the saved file instead of a copy), and no half copies stay
rep('[ -s "$BK/$f" ] && cp -a "$BK/$f" "$APP/.$f.old28" && mv -f "$APP/.$f.old28" "$APP/$f"; done; }', '[ -s "$BK/$f" ] && { cp -a "$BK/$f" "$APP/.$f.old28" 2>/dev/null || { rm -f "$APP/.$f.old28"; ln "$BK/$f" "$APP/.$f.old28"; }; } && mv -f "$APP/.$f.old28" "$APP/$f"; rm -f "$APP/.$f.old28"; done; for f in $ORDER; do [ "$APP/$f" -ef "$BK/$f" ] && { cp -a "$BK/$f" "$APP/.$f.old28" 2>/dev/null && mv -f "$APP/.$f.old28" "$APP/$f" || rm -f "$APP/.$f.old28"; }; done; true; }')
rep('&& mkdir -p "$BK/was" ||', '&& mkdir -p "$BK/was" "$BK/taken-out" ||')
# ---- the staging copy
rep('chown -R "$OWN" "$WKT"\nPF=$(', '''cat > "$WKT/table.py" <<'PYT'
def table():
    """a little mafia table with invented people, asked for step by step (person, path, body) -> (status, answer): one opens the room, four come in by its code
    and sit down, the game starts, everybody looks at the own card; then all leave and the room has to be gone. The result: "" or what went wrong"""
    who, bad, seat = range(5), "", lambda a: (a.get("v") or {}).get("me")
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    for k in who[1:]:
        st, a = yield k, "join", {"code": code}
        if a.get("ok") and seat(a) != k:
            st, a = yield k, "act", {"code": code, "a": {"do": "seat", "t": k}}
        if not a.get("ok") or seat(a) != k:
            bad = bad or "seat %d: %s %s" % (k, st, a.get("err"))
    if not bad:
        st, a = yield 0, "act", {"code": code, "a": {"do": "start"}}
        bad = "" if a.get("ok") else "start: %s %s" % (st, a.get("err"))
    for k in who if not bad else ():
        st, a = yield k, "state?code=%s&v=0" % code, None
        v = a.get("v") or {}; role = (v.get("mine") or {}).get("role")
        if v.get("phase") in (None, "lobby") or bool(role) != (v.get("me") is not None):
            bad = bad or "view of %d: %s %s %s role=%s" % (k, st, a.get("err"), v.get("phase"), bool(role))
    for k in who:
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
PYT
chown -R "$OWN" "$WKT"
PF=$(''')
rep('"wgames.py", "wludo.py"):\n    py_compile', '"wgames.py", "wludo.py", "wmafia.py"):\n    py_compile'); rep('wmini.MINI_REV == 27 and', 'wmini.MINI_REV == 28 and')
rep('else {"id": 8, "first_name": "U"} if raw == "ok8" else None,', 'else {"id": 8, "first_name": "U"} if raw == "ok8" else {"id": 20 + int(raw[1]), "first_name": raw} if raw in ("m0", "m1", "m2", "m3", "m4") else None,')
rep('and not w(MD(tgWebAppStartParam="ludog_m1001234567"))', 'and not w(MD(tgWebAppStartParam="ludog_m1001234567")) and not w(MD(tgWebAppStartParam="mafia_ABC234")) and not w(MD(tgWebAppStartParam="mafiag_m1001234567")) and w(MD(tgWebAppStartParam="mafia_abc")) and not w(MD(p="games", tgWebAppStartParam="mafia_abc"))')
rep('if wmini.GAMES_V != {"ludo": os.environ["WK_LUDO"], "ui": os.environ["WK_UI"]}: return "versions %s" % wmini.GAMES_V', 'if wmini.GAMES_V != {"ludo": os.environ["WK_LUDO"], "mafia": os.environ["WK_MAFIA"], "ui": os.environ["WK_UI"]}: return "versions %s" % wmini.GAMES_V')
rep('small.router.add_get("/wk/gs/{k:[a-z]{2,12}}/{v}/{p:.+}", wludo.static); wludo.G.routes(small)', 'small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wludo.G.routes(small)')
rep('print("PF ludo=" + ("OK" if not _l else "FAIL " + _l))\n', '''print("PF ludo=" + ("OK" if not _l else "FAIL " + _l))
# the mafia: every file of its page is given out, and five invented people get a table (own file in this staging copy, the bot's own login check and helpers)
exec(open("../table.py", encoding="utf-8").read())
def mafia():
    import wmafia, wgames, web as wk
    if "mafia" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.mafia_url(-1005) != "https://t.me/x?startapp=mafiag_m1005" or not wgames.MAFIA_RX.match("بازی مافیا"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wmafia.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[14:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/mafia/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/mafia/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/mafia/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/mafia/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/mf/rooms")).status != 401: return "without login"
            t = table(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/mf/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = mafia()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF mafia=" + ("OK" if not _l else "FAIL " + _l))
''')
rep('WK_LUDO="$VLUDO" WK_UI="$VUI" timeout 260', 'WK_LUDO="$VLUDO" WK_MAFIA="$VMAFIA" WK_UI="$VUI" timeout 300'); rep('chats session fixes ludo html tables; do', 'chats session fixes ludo mafia html tables; do')
# ---- backup and rollback: files in data/ that only the new version makes do not stay behind
rep('cp -a "$APP/data/wkludo.db" "$BK/" 2>/dev/null\n', '''for f in wkludo.db wmafia.json; do cp -a "$APP/data/$f" "$BK/" 2>/dev/null; done
FRESH=""      # data files that the version before does not know at all: after a rollback, when it runs again, they are put aside too
[ -e "$APP/wludo.py" ] || [ -e "$APP/data/wkludo.db" ] || FRESH="wkludo.db wkludo.db-wal wkludo.db-shm"
[ -e "$APP/wmafia.py" ] || [ -e "$APP/data/wmafia.json" ] || FRESH="$FRESH wmafia.json"
stray(){ local f; for f in $FRESH; do [ ! -e "$APP/data/$f" ] || { mkdir -p "$BK/taken-out/data" && mv "$APP/data/$f" "$BK/taken-out/data/$f"; }; done; }
''')
rep('done; GIN=""; for f in $ORDER; do rm -f', 'done; GIN=""; case "${NG:-}" in "$APP"/.mini28.??????) rm -rf -- "$NG";; esac; for f in $ORDER; do rm -f')
rep("""trap 'rollback; systemctl restart "$SVC"; say""", """trap 'rollback; systemctl restart "$SVC"; stray; say""", 2)
rep('rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8\n', 'rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8; stray\n')
# ---- after the restart
rep('grep -c "mini app rev 27 at /wk/s"', 'grep -c "mini app rev 28 at /wk/s"'); rep('"games ready: ludo=$VLUDO ui=$VUI"', '"games ready: ludo=$VLUDO mafia=$VMAFIA ui=$VUI"'); rep('mini27=$MR', 'mini28=$MR')
rep('LG=$(cd "$APP" && sudo -u "$U" timeout 180 "$PY"', 'LG=$(cd "$APP" && sudo -u "$U" env WK_TABLE="$WKT/table.py" timeout 280 "$PY"'); rep('import re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error\nenv = {}', 'import os, re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error\nenv = {}')
rep('def signed(age=20):\n    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": own, "first_name": "check"})}', 'def signed(age=20, who=None):\n    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": who or own, "first_name": "check"})}')
rep('sh, sd = get("/wk/api/s/shop", i)', '''# the mafia: its page, its server, and a table with five invented people (Telegram's own numbers end below 2 to the power of 40, so nobody is meant)
five = [signed(who=(1 << 41) + k) for k in range(5)]
def ask(k, path, body):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk/wk/api/s/mf/" + path, data=None if body is None else json.dumps(body).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "X-Init-Data": five[k]}), timeout=25) as x: return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception: return 0, {}
exec(open(os.environ["WK_TABLE"], encoding="utf-8").read())
m1 = raw("/wk/gs/mafia/%s/index.html" % gv.get("mafia")); mr, mrd = get("/wk/api/s/mf/rooms", i); mn = get("/wk/api/s/mf/rooms")[0]; t0, t = time.time(), table(); q = next(t)
while True:
    try: q = t.send(ask(*q))
    except StopIteration as e: mt = e.value; break
mt = (mt or "OK").replace("\\n", " ")[:80]; ms = time.time() - t0; mok = m1[0] == 200 and b"<html" in m1[1].lower() and mr == 200 and mrd.get("ok") and mn == 401 and mt == "OK"
sh, sd = get("/wk/api/s/shop", i)''')
rep('ok = gok and (pf, pn, pa, po)', 'ok = gok and mok and (pf, pn, pa, po)')
rep('print("LG private_chats=%s', 'print("LG mafia=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if mok else "FAIL", m1[0], len(m1[1]), mr, mn, mt, ms))\nprint("LG private_chats=%s')
rep('MINI27_LIVE${N} backup=$BK', 'MINI28_LIVE${N} backup=$BK'); rep('بخش «بازی» ← «لدو». در گروپ هم بنویس: لدو${N}', 'بخش «بازی» ← «مافیا». در گروپ هم بنویس: مافیا${N}')
rep('grep -E "Error|Traceback|hyper|wmini|mini app|games|tabchi"', 'grep -E "Error|Traceback|hyper|wmini|mini app|games|mafia|tabchi"')
left = [l for l in s.split('\n') if re.search(r'(?<!rev )(?<!O)27(?!\d)', l) and not re.search(r'[0-9a-f]{64}', l)]
open(P + 'wakhan-guard-mini28.sh', 'w', encoding='utf-8').write(s); print('archive', os.path.getsize(P + 'wkgames-r28.tgz') // 1024, 'kB', len(files), 'files', V, '-- with the STUB page, only for rehearsals' if STUB else ''); print('\n'.join('27 left: ' + x[:200] for x in left))
if len(sys.argv) > 1:
    if subprocess.run(['git', '-C', REPO, 'cat-file', '-e', COMMIT + '^{commit}'], capture_output=True).returncode: print('WARN the clone does not know this commit: compare the sums by hand (tools/check_installer.py does it)')
    else:
        off = [f for f in new if hashlib.sha256(subprocess.run(['git', '-C', REPO, 'show', '%s:guardap/%s' % (COMMIT, f)], capture_output=True).stdout).hexdigest() != new[f]]; print('commit holds exactly these files' if not off else 'FAIL the commit holds other files: %s' % off); sys.exit(bool(off))
