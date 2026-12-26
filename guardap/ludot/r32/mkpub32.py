"""app32/ -> pub/: the files, the archive of the games and the installer (made from the one of rev 31). It installs on top of rev 31.
usage: mkpub32.py [COMMIT that already holds these files]"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile
A, R31 = 'app32/', '/home/claude/agents/r31/pub/'; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); COMMIT = sys.argv[1] if len(sys.argv) > 1 else '28' + '0' * 36 + '28'
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'mafia', 'fisk', 'chess', 'quiz', 'word', 'ui')}
PYS = ['wchess.py', 'wfisk.py', 'wludo.py', 'wludot.py', 'wmafia.py', 'wparty.py', 'wparty_data.py', 'wquiz.py', 'wword.py']
files = PYS + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
open(A + 'wkgames/SUMS', 'w').write(''.join('%s  %s\n' % (sha(A + f), f) for f in files)); shutil.rmtree('pub', ignore_errors=True); os.makedirs('pub')
raw = io.BytesIO(); t = tarfile.open(fileobj=raw, mode='w')
for f in files + ['wkgames/SUMS']: i = tarfile.TarInfo(f); b = open(A + f, 'rb').read(); i.size, i.mode, i.mtime = len(b), 0o644, 1766700000; t.addfile(i, io.BytesIO(b))
t.close(); g = open('pub/wkgames-r32.tgz', 'wb'); z = gzip.GzipFile('', 'wb', 9, g, mtime=0); z.write(raw.getvalue()); z.close(); g.close()
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): shutil.copy(A + f, 'pub/' + f)
shutil.copy('new/patch_fix7.py', 'pub/')
s = open(R31 + 'wakhan-guard-mini31.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a)); s = s.replace(a, b)
rev31 = dict(re.findall(r'\[([\w.-]+)\]=([0-9a-f]{64})', re.search(r'^declare -A NEW=.*$', s, re.M)[0]))
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): assert rev31[f] == sha('/home/claude/agents/r31/app31/' + f), f
assert rev31['wmini_tr.py'] == sha('pub/wmini_tr.py')
a = s.index('# WAKHAN Guard'); b = s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 32, on top of rev 31: the ludo starts at a table of our own like the other games (first page, sitting on a colour, the host
# starts); of the Wakhan app only the game itself is left (board, dice, pawns) — its own start, lobby and result pages are not shown any more. New:
# wludot.py (the table), the table's page in wkgames/ludo/. Replaced: wmini.py, mini.html, wludo.py, wkgames/ludo/{host.js,games-ui/app.js}. wgames.py and
# games.js stay as they are (the patch file finds every unit already there; it is the one of rev 31 with a report that is right on rev 31). The quiz and
# word pages (party.css, two lines of app.js): on a narrow phone a long name no longer pushes the waiting room, the watchers' boards or the result card
# out of the screen, and Latin names keep their beginning in the result list. Everything is tried in a staging copy first (invented people play there); all
# files are saved before anything changes; automatic rollback on a failure or an interrupt; afterwards a real signed login over the public address must
# work and invented people must get a table of each game (logins built on this server from the bot's own key, which is never printed; nothing is written
# into any chat; the tables are taken away again). The games keep their own data/wkludo.db and data/w{mafia,fisk,chess,quiz,word,ludot}.json.
''' + s[b:]
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT)
for x, y in (('patch_fix6', 'patch_fix7'), ('FIX6_', 'FIX7_'), ('wkgames-r31', 'wkgames-r32'), ('MINI31', 'MINI32'), ('mini31', 'mini32'), ('wkg31', 'wkg32'), ('.new31', '.new32'), ('.old31', '.old32'), ('MINI_REV == 31', 'MINI_REV == 32'), ('mini app rev 31 at', 'mini app rev 32 at')): assert x in s, x; s = s.replace(x, y)
rep(re.search(r'^declare -A NEW=.*$', s, re.M)[0], 'declare -A NEW=(' + ' '.join('[%s]=%s' % (f, sha('pub/' + f)) for f in ('wmini.py', 'mini.html', 'wmini_tr.py', 'patch_fix7.py', 'wkgames-r32.tgz')) + ')')
rep(re.search(r'^declare -A OLD=.*\n', s, re.M)[0] + re.search(r'^declare -A OLD2=.*\n', s, re.M)[0], 'declare -A OLD=(' + ' '.join('[%s]=%s' % (f, rev31[f]) for f in ('wmini.py', 'mini.html', 'wmini_tr.py')) + ')      # rev 31\n')
rep('[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${OLD2[$f]}" ] || [ "$c" = "${NEW[$f]}" ] ||', '[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] ||'); rep('expected (mini 29 or 30) version', 'expected (mini 31) version')
rep('[ -f "$APP/wmini.py" ] && [ -f "$APP/wfisk.py" ] && [ -f "$APP/wpanel.py" ]', '[ -f "$APP/wmini.py" ] && [ -f "$APP/wfisk.py" ] && [ -f "$APP/wchess.py" ] && [ -f "$APP/wquiz.py" ] && [ -f "$APP/wword.py" ] && [ -f "$APP/wpanel.py" ]'); rep('FAIL mini 29 is not installed — run mini29 first', 'FAIL mini 31 is not installed — run mini31 first')
rep(re.search(r'^SUMS=[0-9a-f]{64}', s, re.M)[0], 'SUMS=' + sha(A + 'wkgames/SUMS')); rep(re.search(r'^VLUDO=.*$', s, re.M)[0], 'VLUDO=%(ludo)s; VMAFIA=%(mafia)s; VFISK=%(fisk)s; VCHESS=%(chess)s; VQUIZ=%(quiz)s; VWORD=%(word)s; VUI=%(ui)s' % V)
rep('GAMES="wludo.py wmafia.py wfisk.py wchess.py wparty.py wparty_data.py wquiz.py wword.py wkludo wkgames"', 'GAMES="wludo.py wludot.py wmafia.py wfisk.py wchess.py wparty.py wparty_data.py wquiz.py wword.py wkludo wkgames"')
rep('= "wchess.py wfisk.py wkgames wkludo wludo.py wmafia.py wparty.py wparty_data.py wquiz.py wword.py " ]', '= "wchess.py wfisk.py wkgames wkludo wludo.py wludot.py wmafia.py wparty.py wparty_data.py wquiz.py wword.py " ]')
T = '''def table_ludo():
    """the table of the ludo: one opens it, a second one comes in by the code, both sit on a colour, the host starts. The match that appears is the app's own, of exactly these
    two with their colours; both phones take their places over, a roll is accepted; then both leave and the table is gone. Yields (who, path, body, "ld" table or "lg" match)"""
    bad = ""
    st, a = yield 0, "new", {}, "ld"
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}, "ld"
    for k, do in ((0, {"do": "seat", "t": 1}), (1, {"do": "seat", "t": 2}), (1, {"do": "start"}), (0, {"do": "start"})):
        st, a = yield k, "act", {"code": code, "a": do}, "ld"
        if bool(a.get("ok")) != (do != {"do": "start"} or k == 0):
            bad = bad or "%s %d: %s %s" % (do["do"], k, st, a.get("err"))
    v = a.get("v") or {}
    mid = (v.get("my") or {}).get("mid")
    if not bad and not (isinstance(mid, str) and len(mid) == 32 and (v.get("g") or {}).get("sat") == [1, 2]):
        bad = "no match (%s)" % str(v.get("g"))[:40]
    inst, n = ["%031x9" % (41 + k) for k in (0, 1)], 0
    for k in (0, 1) if not bad else ():
        n += 1
        st, a = yield k, "%s/action" % mid, {"instance": inst[k], "action_id": "%032x" % (7000 + n), "action": {"type": "resume"}}, "lg"
        if not a.get("ok"):
            bad = bad or "place %d: %s %s" % (k, st, a.get("err"))
    for i in range(6 if not bad else 0):                                # the table says when the match runs
        if (v.get("g") or {}).get("stage") != "ready":
            break
        st, a = yield 0, "state?code=%s&v=%s&w=5" % (code, v.get("ver", 0)), None, "ld"
        v = a.get("v") or v
    if not bad and (v.get("g") or {}).get("stage") != "go":
        bad = "the match does not begin (%s)" % (v.get("g") or {}).get("stage")
    done = False
    for i in range(12 if not bad else 0):
        for k in (0, 1):
            st, a = yield k, "%s?instance=%s" % (mid, inst[k]), None, "lg"
            s = a.get("state") or {}
            if a.get("status") != "active" or s.get("colors") != [1, 2]:
                bad = bad or "match: %s %s %s" % (st, a.get("status") or a.get("err"), s.get("colors"))
            elif s.get("turn") == a.get("seat") and s.get("phase") == "roll":
                n += 1
                st, r = yield k, "%s/action" % mid, {"instance": inst[k], "action_id": "%032x" % (7000 + n), "expected_version": a["version"], "action": {"type": "roll"}}, "lg"
                done = done or bool(r.get("ok"))
        if bad or done:
            break
        st, a = yield 0, "state?code=%s&v=%s&w=2" % (code, v.get("ver", 0)), None, "ld"
        v = a.get("v") or v
    if not bad and not done:
        bad = "nobody could roll"
    st, a = yield 1, "act", {"code": code, "a": {"do": "leave"}}, "ld"
    st, a = yield 0, "state?code=%s&v=0" % code, None, "ld"
    g = (a.get("v") or {}).get("g") or {}
    if not bad and ((a.get("v") or {}).get("phase") != "over" or g.get("win") != [1]):
        bad = "the one who stays does not win (%s %s)" % ((a.get("v") or {}).get("phase"), g.get("win"))
    yield 0, "act", {"code": code, "a": {"do": "leave"}}, "ld"
    st, a = yield 0, "join", {"code": code}, "ld"
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}, "ld"
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
'''
rep('    return (yield from _party("word", {"lang": "en", "mins": 2}, play))\nPYT\n', '    return (yield from _party("word", {"lang": "en", "mins": 2}, play))\n' + T + 'PYT\n')
rep('WK_QUIZ="$VQUIZ" WK_WORD="$VWORD" WK_UI="$VUI" timeout 380', 'WK_QUIZ="$VQUIZ" WK_WORD="$VWORD" WK_UI="$VUI" timeout 420')
rep('"wgames.py", "wludo.py", "wmafia.py"', '"wgames.py", "wludo.py", "wludot.py", "wmafia.py"')
rep('and not w(MD(tgWebAppStartParam="ludog_m1001234567"))', 'and not w(MD(tgWebAppStartParam="ludog_m1001234567")) and not w(MD(tgWebAppStartParam="ludo_ABC234")) and w(MD(tgWebAppStartParam="ludo_abc234"))')
# the ludo in the staging copy: the table of our own, and the app's match behind it
rep('exec(open("../table.py", encoding="utf-8").read())\ndef mafia():', 'def mafia():')
rep('# the ludo: installed, served, and two invented people really play (own little database in this staging copy)\ndef ludo():\n    import json, wludo, wgames\n',
    '# the ludo: installed, served, and two invented people sit down at a table of our own and play the app\'s match (own little database and own file in this staging copy)\nexec(open("../table.py", encoding="utf-8").read())\ndef ludo():\n    import json, wludo, wludot, wgames, web as wk\n    if wludot.LINK is not wludo.G: return "the table is not joined to the game"\n')
i = s.index('    from aiohttp.test_utils import TestServer, TestClient\n', s.index('def ludo():\n')); j = s.index('try: _l = ludo()')
s = s[:i] + '''    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wludo.G.routes(small); wludot.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try6.json"), link=wludo.G); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            for p, n in (("/wk/gs/ludo/v/index.html", 500), ("/wk/gs/ludo/v/app.js", 20000), ("/wk/gs/ludo/v/a/table.webp", 10000), ("/wk/gs/ludo/v/games-ui/index.html", 500), ("/wk/gs/ludo/v/host.js", 9000), ("/wk/gs/ui/v/logo_ludo.webp", 3000)):
                r = await c.get(p); b = await r.read()
                if r.status != 200 or len(b) < n: return "file %s %s/%d" % (p, r.status, len(b))
            for p in ("/wk/gs/ludo/v/..%2f..%2f..%2f.env", "/wk/gs/ludo/v/%2e%2e/%2e%2e/%2e%2e/bot.py"):
                if (await c.get(p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/lg/home")).status != 401 or (await c.get("/wk/api/s/ld/rooms")).status != 401: return "without login"
            if b"table:tableMode" not in await (await c.get("/wk/gs/ludo/v/host.js")).read() or b"tsend('over')" not in await (await c.get("/wk/gs/ludo/v/games-ui/app.js")).read(): return "the app's page does not know the table"
            t = table_ludo(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/%s/%s" % (q[3], q[1]), json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 90))
''' + s[j:]
rep('for f in wkludo.db wmafia.json wfisk.json wchess.json wquiz.json wword.json; do', 'for f in wkludo.db wmafia.json wfisk.json wchess.json wquiz.json wword.json wludot.json; do')
rep('|| FRESH="$FRESH wword.json"\n', '|| FRESH="$FRESH wword.json"\n[ -e "$APP/wludot.py" ] || [ -e "$APP/data/wludot.json" ] || FRESH="$FRESH wludot.json"\n')
# over the public address: the same table with two invented people
rep('sh, sd = get("/wk/api/s/shop", i); sn = get("/wk/api/s/shop")[0]', '''lt1 = raw("/wk/gs/ludo/%s/index.html" % gv.get("ludo")); ltr, ltd = get("/wk/api/s/ld/rooms", i); ltn = get("/wk/api/s/ld/rooms")[0]; t0, t = time.time(), table_ludo(); q = next(t)
while True:
    try: q = t.send(ask(*q))
    except StopIteration as e: ltt = e.value; break
ltt = (ltt or "OK").replace("\\n", " ")[:80]; lts = time.time() - t0; ltok = lt1[0] == 200 and b"<html" in lt1[1].lower() and b"ludo.css" in lt1[1] and ltr == 200 and ltd.get("ok") and ltn == 401 and ltt == "OK"
sh, sd = get("/wk/api/s/shop", i); sn = get("/wk/api/s/shop")[0]''')
rep('ok = gok and mok and fok and cok and zqok and zwok and', 'ok = gok and ltok and mok and fok and cok and zqok and zwok and')
i = s.index('print("LG ludo='); i = s.index('\n', i) + 1
s = s[:i] + 'print("LG ludo_table=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if ltok else "FAIL", lt1[0], len(lt1[1]), ltr, ltn, ltt, lts))\n' + s[i:]
rep('بخش «بازی» ← «شطرنج»، «مسابقه» و «کلمه‌یابی». در گروپ هم بنویس: شطرنج یا کلمه‌یابی', 'بخش «بازی» ← «لدو». در گروپ هم بنویس: لدو')
left = [l[:130] for l in s.split('\n') if re.search(r'(?<![0-9a-f])31(?![0-9a-f])', l) and not re.search(r'[0-9a-f]{40}', l)]; print('31 left in:', left)
open('pub/wakhan-guard-mini32.sh', 'w', encoding='utf-8').write(s); subprocess.run(['bash', '-n', 'pub/wakhan-guard-mini32.sh'], check=True)
if len(sys.argv) > 1:
    for f in os.listdir('pub'):
        if not f.endswith('.sh'): assert subprocess.run(['git', '-C', '/home/claude/mb/repo', 'show', '%s:guardap/%s' % (COMMIT, f)], capture_output=True, check=True).stdout == open('pub/' + f, 'rb').read(), f
    print('commit holds exactly these files')
print('archive', os.path.getsize('pub/wkgames-r32.tgz') // 1024, 'kB', len(files), 'files', V)
