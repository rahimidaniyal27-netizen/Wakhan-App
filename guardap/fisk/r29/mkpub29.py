"""app29/ -> pub/: the files, the archive of the games and the installer (made from the one of rev 28).  usage: mkpub29.py [COMMIT that already holds these files]"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile
A, R28 = 'app29/', '/home/claude/agents/r28/pub/'; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); COMMIT = sys.argv[1] if len(sys.argv) > 1 else '28' + '0' * 36 + '28'
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'mafia', 'fisk', 'ui')}; TOP = ['wfisk.py', 'wkgames', 'wkludo', 'wludo.py', 'wmafia.py']
files = ['wfisk.py', 'wludo.py', 'wmafia.py'] + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
open(A + 'wkgames/SUMS', 'w').write(''.join('%s  %s\n' % (sha(A + f), f) for f in files)); shutil.rmtree('pub', ignore_errors=True); os.makedirs('pub')
raw = io.BytesIO(); t = tarfile.open(fileobj=raw, mode='w')
for f in files + ['wkgames/SUMS']: i = tarfile.TarInfo(f); b = open(A + f, 'rb').read(); i.size, i.mode, i.mtime = len(b), 0o644, 1766600000; t.addfile(i, io.BytesIO(b))
t.close(); g = open('pub/wkgames-r29.tgz', 'wb'); z = gzip.GzipFile('', 'wb', 9, g, mtime=0); z.write(raw.getvalue()); z.close(); g.close()
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): shutil.copy(A + f, 'pub/' + f)
shutil.copy('new/patch_fix4.py', 'pub/')
s = open(R28 + 'wakhan-guard-mini28.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a)); s = s.replace(a, b)
was = dict(re.findall(r'\[([\w.-]+)\]=([0-9a-f]{64})', re.search(r'^declare -A NEW=.*$', s, re.M)[0]))
a = s.index('# WAKHAN Guard'); b = s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 29 (on top of rev 28): our own card game fiskot inside the red mini app, the word «فیسکوت» in groups. New: wfisk.py,
# wkgames/fisk/. Replaced: wmini.py, mini.html, wmini_tr.py. Changed in place by patch_fix4.py (named units with before/after texts: what does not fit this
# server is left out and named): wgames.py, games.js. Everything is tried in a staging copy first (invented people play there); all files are saved before
# anything changes; automatic rollback on a failure or an interrupt; afterwards a real signed login over the public address must work and invented people must
# get a mafia and a fiskot table (logins built on this server from the bot's own key, which is never printed; nothing is written into any chat; the tables are
# taken away again). The games keep their own data/wkludo.db, data/wmafia.json and data/wfisk.json.
''' + s[b:]
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT)
for x, y in (('patch_fix3', 'patch_fix4'), ('FIX3_', 'FIX4_'), ('wkgames-r28', 'wkgames-r29'), ('MINI28', 'MINI29'), ('mini28', 'mini29'), ('wkg28', 'wkg29'), ('.new28', '.new29'), ('.old28', '.old29'), ('MINI_REV == 28', 'MINI_REV == 29'), ('mini app rev 28 at', 'mini app rev 29 at')): assert x in s, x; s = s.replace(x, y)
rep(re.search(r'^declare -A NEW=.*$', s, re.M)[0], 'declare -A NEW=(' + ' '.join('[%s]=%s' % (f, sha('pub/' + f)) for f in ('wmini.py', 'mini.html', 'wmini_tr.py', 'patch_fix4.py', 'wkgames-r29.tgz')) + ')')
rep(re.search(r'^declare -A OLD=.*$', s, re.M)[0], 'declare -A OLD=(' + ' '.join('[%s]=%s' % (f, was[f]) for f in ('wmini.py', 'mini.html', 'wmini_tr.py')) + ')      # rev 28')
for o in ('O26', 'O27'): rep(re.search(r'^declare -A %s=.*\n' % o, s, re.M)[0], ''); rep(' || [ "$c" = "${%s[$f]}" ]' % o, '')
rep('expected (mini 25, 26 or 27) version', 'expected (mini 28) version'); rep('[ -f "$APP/wmini.py" ] && [ -f "$APP/wpanel.py" ]', '[ -f "$APP/wmini.py" ] && [ -f "$APP/wmafia.py" ] && [ -f "$APP/wpanel.py" ]'); rep('FAIL mini 25 is not installed — run mini25 first', 'FAIL mini 28 is not installed — run mini28 first')
rep(re.search(r'^SUMS=[0-9a-f]{64}', s, re.M)[0], 'SUMS=' + sha(A + 'wkgames/SUMS')); rep(re.search(r'^VLUDO=.*$', s, re.M)[0], 'VLUDO=%(ludo)s; VMAFIA=%(mafia)s; VFISK=%(fisk)s; VUI=%(ui)s' % V)
rep('GAMES="wludo.py wmafia.py wkludo wkgames"', 'GAMES="wludo.py wmafia.py wfisk.py wkludo wkgames"'); rep('= "wkgames wkludo wludo.py wmafia.py " ]', '= "wfisk.py wkgames wkludo wludo.py wmafia.py " ]')
T2 = '''def table_fisk():
    """the same for the card game: one opens, a second one comes in by the code, two robots; the caller names the trump, one card is played"""
    bad = ""
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k in (0, 1):
        st, a = yield k, "act", {"code": code, "a": {"do": "seat", "t": k}}
        if not a.get("ok"):
            bad = bad or "seat %d: %s %s" % (k, st, a.get("err"))
    if not bad:
        st, a = yield 0, "act", {"code": code, "a": {"do": "start"}}
        bad = "" if a.get("ok") else "start: %s %s" % (st, a.get("err"))
    done = set()
    for n in range(40 if not bad else 0):      # only 0 and 1 can be the first caller
        for k in (0, 1):
            st, a = yield k, "state?code=%s&v=0" % code, None
            c = next((c for c in ((a.get("v") or {}).get("mine") or {}).get("can", ()) if c["do"] in ("pick", "play")), None)
            if c and c["do"] not in done:
                st, a = yield k, "act", {"code": code, "a": {"do": c["do"], "t": c["t"][0]}}
                if a.get("ok"):
                    done.add(c["do"])
                else:
                    bad = bad or "%s: %s %s" % (c["do"], st, a.get("err"))
        if bad or len(done) == 2:
            break
    if not bad and len(done) < 2:
        bad = "nobody could play %s" % sorted(done)
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
'''
rep('    return bad\nPYT\n', '    return bad\n' + T2 + 'PYT\n'); rep('WK_MAFIA="$VMAFIA" WK_UI="$VUI" timeout 300', 'WK_MAFIA="$VMAFIA" WK_FISK="$VFISK" WK_UI="$VUI" timeout 320')
rep('"wludo.py", "wmafia.py"):\n    py_compile', '"wludo.py", "wmafia.py", "wfisk.py"):\n    py_compile'); rep('"mafia": os.environ["WK_MAFIA"], "ui"', '"mafia": os.environ["WK_MAFIA"], "fisk": os.environ["WK_FISK"], "ui"')
rep('and not w(MD(tgWebAppStartParam="mafia_ABC234"))', 'and not w(MD(tgWebAppStartParam="mafia_ABC234")) and not w(MD(tgWebAppStartParam="fisk_ABC234")) and not w(MD(tgWebAppStartParam="fiskg_m1001234567")) and w(MD(tgWebAppStartParam="fisk_abc"))')
i = s.index('def mafia():\n'); j = s.index('try: _l = mafia()'); k = s.index('import sqlite3 as _sq\n', j); m, call = s[i:j], s[j:k]
def turn(x, l):
    for a, b in l: assert a in x, a; x = x.replace(a, b)
    return x
f1 = turn(m, [('def mafia', 'def fisk'), ('import wmafia,', 'import wfisk,'), ('wmafia.install', 'wfisk.install'), ('"mafia" in _in', '"fisk" in _in'), ('mafia_url', 'fisk_url'), ('mafiag_m', 'fiskg_m'), ('MAFIA_RX.match("بازی مافیا")', 'FISK_RX.match("بازی فیسکوت")'), ('[14:]', '[13:]'), ('wkgames/mafia/', 'wkgames/fisk/'), ('/wk/gs/mafia/', '/wk/gs/fisk/'), ('/wk/api/s/mf/', '/wk/api/s/fk/'), ('data/try.json', 'data/try2.json'), ('t = table()', 't = table_fisk()')]); assert 'mafia' not in f1, re.findall('.{40}mafia.{20}', f1)
s = s[:k] + '# the card game: the same\n' + f1 + call.replace('mafia', 'fisk') + s[k:]
rep('fixes ludo mafia html tables; do', 'fixes ludo mafia fisk html tables; do'); rep('for f in wkludo.db wmafia.json; do', 'for f in wkludo.db wmafia.json wfisk.json; do'); rep('|| FRESH="$FRESH wmafia.json"\n', '|| FRESH="$FRESH wmafia.json"\n[ -e "$APP/wfisk.py" ] || [ -e "$APP/data/wfisk.json" ] || FRESH="$FRESH wfisk.json"\n')
rep('games ready: ludo=$VLUDO', 'games ready: fisk=$VFISK ludo=$VLUDO'); rep('def ask(k, path, body):', 'def ask(k, path, body, g="mf"):'); rep('"https://sub.kabulcafe.uk/wk/api/s/mf/" + path', '"https://sub.kabulcafe.uk/wk/api/s/%s/" % g + path')
rep('sh, sd = get("/wk/api/s/shop", i)', '''f1 = raw("/wk/gs/fisk/%s/index.html" % gv.get("fisk")); fr, frd = get("/wk/api/s/fk/rooms", i); fn = get("/wk/api/s/fk/rooms")[0]; t0, t = time.time(), table_fisk(); q = next(t)
while True:
    try: q = t.send(ask(*q, g="fk"))
    except StopIteration as e: ft = e.value; break
ft = (ft or "OK").replace("\\n", " ")[:80]; fs = time.time() - t0; fok = f1[0] == 200 and b"<html" in f1[1].lower() and fr == 200 and frd.get("ok") and fn == 401 and ft == "OK"
sh, sd = get("/wk/api/s/shop", i)'''); rep('ok = gok and mok and', 'ok = gok and mok and fok and'); rep('print("LG private_chats=%s', 'print("LG fisk=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if fok else "FAIL", f1[0], len(f1[1]), fr, fn, ft, fs))\nprint("LG private_chats=%s')
rep('|games|mafia|tabchi"', '|games|mafia|fisk|tabchi"'); rep('بخش «بازی» ← «مافیا». در گروپ هم بنویس: مافیا', 'بخش «بازی» ← «فیسکوت». در گروپ هم بنویس: فیسکوت')
left = [l[:140] for l in s.split('\n') if re.search(r'28', l) and not re.search(r'[0-9a-f]{40}', l)]; print('28 left in:', left)
open('pub/wakhan-guard-mini29.sh', 'w', encoding='utf-8').write(s); subprocess.run(['bash', '-n', 'pub/wakhan-guard-mini29.sh'], check=True)
if len(sys.argv) > 1:
    for f in os.listdir('pub'):
        if not f.endswith('.sh'): assert subprocess.run(['git', '-C', '/home/claude/mb/repo', 'show', '%s:guardap/%s' % (COMMIT, f)], capture_output=True, check=True).stdout == open('pub/' + f, 'rb').read(), f
    print('commit holds exactly these files')
print('archive', os.path.getsize('pub/wkgames-r29.tgz') // 1024, 'kB', len(files), 'files', V)
