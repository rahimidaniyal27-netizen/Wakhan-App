"""app30/ -> pub/: the files, the archive of the games and the installer (made from the one of rev 29).  usage: mkpub30.py [COMMIT that already holds these files]"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile
A, R29 = 'app30/', '/home/claude/agents/r29/pub/'; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); COMMIT = sys.argv[1] if len(sys.argv) > 1 else '28' + '0' * 36 + '28'
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'mafia', 'fisk', 'chess', 'ui')}
files = ['wchess.py', 'wfisk.py', 'wludo.py', 'wmafia.py'] + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
open(A + 'wkgames/SUMS', 'w').write(''.join('%s  %s\n' % (sha(A + f), f) for f in files)); shutil.rmtree('pub', ignore_errors=True); os.makedirs('pub')
raw = io.BytesIO(); t = tarfile.open(fileobj=raw, mode='w')
for f in files + ['wkgames/SUMS']: i = tarfile.TarInfo(f); b = open(A + f, 'rb').read(); i.size, i.mode, i.mtime = len(b), 0o644, 1766600000; t.addfile(i, io.BytesIO(b))
t.close(); g = open('pub/wkgames-r30.tgz', 'wb'); z = gzip.GzipFile('', 'wb', 9, g, mtime=0); z.write(raw.getvalue()); z.close(); g.close()
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): shutil.copy(A + f, 'pub/' + f)
shutil.copy('new/patch_fix5.py', 'pub/')
s = open(R29 + 'wakhan-guard-mini29.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a)); s = s.replace(a, b)
was = dict(re.findall(r'\[([\w.-]+)\]=([0-9a-f]{64})', re.search(r'^declare -A NEW=.*$', s, re.M)[0]))
a = s.index('# WAKHAN Guard'); b = s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 30 (on top of rev 29): our own chess inside the red mini app (all rules on the server), the word «شطرنج» in groups. New:
# wchess.py, wkgames/chess/. Replaced: wmini.py, mini.html, wmini_tr.py. Changed in place by patch_fix5.py (named units with before/after texts: what does not
# fit this server is left out and named): wgames.py, games.js. Everything is tried in a staging copy first (invented people play there); all files are saved
# before anything changes; automatic rollback on a failure or an interrupt; afterwards a real signed login over the public address must work and invented
# people must get a mafia, a fiskot and a chess table (logins built on this server from the bot's own key, which is never printed; nothing is written into any
# chat; the tables are taken away again). The games keep their own data/wkludo.db, data/wmafia.json, data/wfisk.json and data/wchess.json.
''' + s[b:]
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT)
for x, y in (('patch_fix4', 'patch_fix5'), ('FIX4_', 'FIX5_'), ('wkgames-r29', 'wkgames-r30'), ('MINI29', 'MINI30'), ('mini29', 'mini30'), ('wkg29', 'wkg30'), ('.new29', '.new30'), ('.old29', '.old30'), ('MINI_REV == 29', 'MINI_REV == 30'), ('mini app rev 29 at', 'mini app rev 30 at')): assert x in s, x; s = s.replace(x, y)
rep(re.search(r'^declare -A NEW=.*$', s, re.M)[0], 'declare -A NEW=(' + ' '.join('[%s]=%s' % (f, sha('pub/' + f)) for f in ('wmini.py', 'mini.html', 'wmini_tr.py', 'patch_fix5.py', 'wkgames-r30.tgz')) + ')')
rep(re.search(r'^declare -A OLD=.*$', s, re.M)[0], 'declare -A OLD=(' + ' '.join('[%s]=%s' % (f, was[f]) for f in ('wmini.py', 'mini.html', 'wmini_tr.py')) + ')      # rev 29')
rep('expected (mini 28) version', 'expected (mini 29) version'); rep('[ -f "$APP/wmafia.py" ] && [ -f "$APP/wpanel.py" ]', '[ -f "$APP/wfisk.py" ] && [ -f "$APP/wpanel.py" ]'); rep('FAIL mini 28 is not installed — run mini28 first', 'FAIL mini 29 is not installed — run mini29 first')
rep(re.search(r'^SUMS=[0-9a-f]{64}', s, re.M)[0], 'SUMS=' + sha(A + 'wkgames/SUMS')); rep(re.search(r'^VLUDO=.*$', s, re.M)[0], 'VLUDO=%(ludo)s; VMAFIA=%(mafia)s; VFISK=%(fisk)s; VCHESS=%(chess)s; VUI=%(ui)s' % V)
rep('GAMES="wludo.py wmafia.py wfisk.py wkludo wkgames"', 'GAMES="wludo.py wmafia.py wfisk.py wchess.py wkludo wkgames"'); rep('= "wfisk.py wkgames wkludo wludo.py wmafia.py " ]', '= "wchess.py wfisk.py wkgames wkludo wludo.py wmafia.py " ]')
T3 = '''def table_chess():
    """the same for chess: one opens, a second one comes in by the code; both play one move, a move against the rules is refused, one resigns"""
    bad = ""
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k, do in ((0, {"do": "seat", "t": 0}), (1, {"do": "seat", "t": 1}), (0, {"do": "start"}), (0, {"do": "move", "t": "e2e5"}), (0, {"do": "move", "t": "e2e4", "n": 0}), (0, {"do": "move", "t": "d2d4"}),
                  (1, {"do": "move", "t": "e7e5", "n": 1}), (1, {"do": "resign"})):
        st, a = yield k, "act", {"code": code, "a": do}
        if bool(a.get("ok")) == (do.get("t") in ("e2e5", "d2d4")):
            bad = bad or "%s %s: %s %s" % (do["do"], do.get("t", ""), st, a.get("err"))
    v = a.get("v") or {}
    if not bad and (v.get("phase"), v.get("win"), v.get("ply")) != ("over", 0, 2):
        bad = "end %s %s %s" % (v.get("phase"), v.get("win"), v.get("ply"))
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
'''
rep('    return bad\nPYT\n', '    return bad\n' + T3 + 'PYT\n'); rep('WK_FISK="$VFISK" WK_UI="$VUI" timeout 320', 'WK_FISK="$VFISK" WK_CHESS="$VCHESS" WK_UI="$VUI" timeout 340')
rep('"wmafia.py", "wfisk.py"):\n    py_compile', '"wmafia.py", "wfisk.py", "wchess.py"):\n    py_compile'); rep('"fisk": os.environ["WK_FISK"], "ui"', '"fisk": os.environ["WK_FISK"], "chess": os.environ["WK_CHESS"], "ui"')
rep('and w(MD(tgWebAppStartParam="fisk_abc"))', 'and w(MD(tgWebAppStartParam="fisk_abc")) and not w(MD(tgWebAppStartParam="chess_ABC234")) and not w(MD(tgWebAppStartParam="chessg_m1001234567")) and w(MD(tgWebAppStartParam="c12345"))')
i = s.index('def fisk():\n'); j = s.index('try: _l = fisk()'); k = s.index('import sqlite3 as _sq\n', j); m, call = s[i:j], s[j:k]
def turn(x, l):
    for a, b in l: assert a in x, a; x = x.replace(a, b)
    return x
f1 = turn(m, [('table_fisk()', 'table_chess()'), ('def fisk', 'def chess'), ('import wfisk,', 'import wchess,'), ('wfisk.install', 'wchess.install'), ('"fisk" in _in', '"chess" in _in'), ('fisk_url', 'chess_url'), ('fiskg_m', 'chessg_m'), ('FISK_RX.match("بازی فیسکوت")', 'CHESS_RX.match("بازی شطرنج")'), ('[13:]', '[14:]'), ('wkgames/fisk/', 'wkgames/chess/'), ('/wk/gs/fisk/', '/wk/gs/chess/'), ('/wk/api/s/fk/', '/wk/api/s/ch/'), ('data/try2.json', 'data/try3.json')]); assert 'fisk' not in f1, re.findall('.{40}fisk.{20}', f1)
s = s[:k] + '# chess: the same\n' + f1 + call.replace('fisk', 'chess') + s[k:]
rep('fixes ludo mafia fisk html tables; do', 'fixes ludo mafia fisk chess html tables; do'); rep('for f in wkludo.db wmafia.json wfisk.json; do', 'for f in wkludo.db wmafia.json wfisk.json wchess.json; do'); rep('|| FRESH="$FRESH wfisk.json"\n', '|| FRESH="$FRESH wfisk.json"\n[ -e "$APP/wchess.py" ] || [ -e "$APP/data/wchess.json" ] || FRESH="$FRESH wchess.json"\n')
rep('games ready: fisk=$VFISK ludo=$VLUDO', 'games ready: chess=$VCHESS fisk=$VFISK ludo=$VLUDO')
i = s.index('f1 = raw("/wk/gs/fisk/'); j = s.index('sh, sd = get("/wk/api/s/shop", i)'); L = s[i:j]
L2 = turn(L, [('/wk/gs/fisk/', '/wk/gs/chess/'), ('gv.get("fisk")', 'gv.get("chess")'), ('/s/fk/', '/s/ch/'), ('table_fisk()', 'table_chess()'), ('g="fk"', 'g="ch"'), ('fok', 'cok'), ('f1', 'c1'), ('frd', 'crd'), ('fr,', 'cr_,'), ('fr ==', 'cr_ =='), ('fn', 'cn'), ('ft', 'ct'), ('fs ', 'cs_ ')])
s = s[:j] + L2 + s[j:]
rep('ok = gok and mok and fok and', 'ok = gok and mok and fok and cok and'); i = s.index('print("LG fisk='); l = s[i:s.index('\n', i) + 1]; s = s[:i] + l + turn(l, [('LG fisk', 'LG chess'), ('fok', 'cok'), ('f1', 'c1'), ('fr, fn, ft, fs', 'cr_, cn, ct, cs_')]) + s[i + len(l):]
rep('|games|mafia|fisk|tabchi"', '|games|mafia|fisk|chess|tabchi"'); rep('بخش «بازی» ← «فیسکوت». در گروپ هم بنویس: فیسکوت', 'بخش «بازی» ← «شطرنج». در گروپ هم بنویس: شطرنج')
left = [l[:140] for l in s.split('\n') if re.search(r'29', l) and not re.search(r'[0-9a-f]{40}', l)]; print('29 left in:', left)
open('pub/wakhan-guard-mini30.sh', 'w', encoding='utf-8').write(s); subprocess.run(['bash', '-n', 'pub/wakhan-guard-mini30.sh'], check=True)
if len(sys.argv) > 1:
    for f in os.listdir('pub'):
        if not f.endswith('.sh'): assert subprocess.run(['git', '-C', '/home/claude/mb/repo', 'show', '%s:guardap/%s' % (COMMIT, f)], capture_output=True, check=True).stdout == open('pub/' + f, 'rb').read(), f
    print('commit holds exactly these files')
print('archive', os.path.getsize('pub/wkgames-r30.tgz') // 1024, 'kB', len(files), 'files', V)
