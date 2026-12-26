"""app31/ -> pub/: the files, the archive of the games and the installer (made from the one of rev 30). It installs on top of rev 29 or rev 30.
usage: mkpub31.py [COMMIT that already holds these files]"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile
A, R30 = 'app31/', '/home/claude/agents/r30/pub/'; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); COMMIT = sys.argv[1] if len(sys.argv) > 1 else '28' + '0' * 36 + '28'
V = {k: open(A + 'wkgames/%s/VERSION' % k).read().strip() for k in ('ludo', 'mafia', 'fisk', 'chess', 'quiz', 'word', 'ui')}
PYS = ['wchess.py', 'wfisk.py', 'wludo.py', 'wmafia.py', 'wparty.py', 'wparty_data.py', 'wquiz.py', 'wword.py']
files = PYS + sorted('wkludo/' + f for f in os.listdir(A + 'wkludo') if f.endswith('.py')) + sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A + 'wkgames') for f in fs if f != 'SUMS')
open(A + 'wkgames/SUMS', 'w').write(''.join('%s  %s\n' % (sha(A + f), f) for f in files)); shutil.rmtree('pub', ignore_errors=True); os.makedirs('pub')
raw = io.BytesIO(); t = tarfile.open(fileobj=raw, mode='w')
for f in files + ['wkgames/SUMS']: i = tarfile.TarInfo(f); b = open(A + f, 'rb').read(); i.size, i.mode, i.mtime = len(b), 0o644, 1766700000; t.addfile(i, io.BytesIO(b))
t.close(); g = open('pub/wkgames-r31.tgz', 'wb'); z = gzip.GzipFile('', 'wb', 9, g, mtime=0); z.write(raw.getvalue()); z.close(); g.close()
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): shutil.copy(A + f, 'pub/' + f)
shutil.copy('new/patch_fix6.py', 'pub/')
s = open(R30 + 'wakhan-guard-mini30.sh', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a)); s = s.replace(a, b)
def turn(x, l):
    for a, b in l: assert a in x, a; x = x.replace(a, b)
    return x
rev30 = dict(re.findall(r'\[([\w.-]+)\]=([0-9a-f]{64})', re.search(r'^declare -A NEW=.*$', s, re.M)[0])); old = re.search(r'^declare -A OLD=.*$', s, re.M)[0]
for f in ('wmini.py', 'mini.html', 'wmini_tr.py'): assert rev30[f] == sha('/home/claude/agents/r30/app30/' + f), f
a = s.index('# WAKHAN Guard'); b = s.index('set -uo pipefail')
s = s[:a] + '''# WAKHAN Guard — mini app rev 31, on top of rev 29 or rev 30: every game of the red mini app is now our own page. Chess (all rules on the server), a quiz
# for up to 8 people and a word game for up to 6; the word «شطرنج» and «کلمه‌یابی» in groups. New: wchess.py, wparty.py, wparty_data.py, wquiz.py, wword.py,
# wkgames/{chess,quiz,word}/. Replaced: wmini.py, mini.html, wmini_tr.py. Changed in place by patch_fix6.py (named units with before/after texts: what does
# not fit this server is left out and named): wgames.py, games.js. Everything is tried in a staging copy first (invented people play there); all files are
# saved before anything changes; automatic rollback on a failure or an interrupt; afterwards a real signed login over the public address must work and
# invented people must get a table of each game (logins built on this server from the bot's own key, which is never printed; nothing is written into any
# chat; the tables are taken away again). The games keep their own data/wkludo.db and data/w{mafia,fisk,chess,quiz,word}.json.
''' + s[b:]
rep(re.search(r'^CODE_COMMIT=.*$', s, re.M)[0], 'CODE_COMMIT=' + COMMIT)
for x, y in (('patch_fix5', 'patch_fix6'), ('FIX5_', 'FIX6_'), ('wkgames-r30', 'wkgames-r31'), ('MINI30', 'MINI31'), ('mini30', 'mini31'), ('wkg30', 'wkg31'), ('.new30', '.new31'), ('.old30', '.old31'), ('MINI_REV == 30', 'MINI_REV == 31'), ('mini app rev 30 at', 'mini app rev 31 at')): assert x in s, x; s = s.replace(x, y)
rep(re.search(r'^declare -A NEW=.*$', s, re.M)[0], 'declare -A NEW=(' + ' '.join('[%s]=%s' % (f, sha('pub/' + f)) for f in ('wmini.py', 'mini.html', 'wmini_tr.py', 'patch_fix6.py', 'wkgames-r31.tgz')) + ')')
rep(old, old + '\ndeclare -A OLD2=(' + ' '.join('[%s]=%s' % (f, rev30[f]) for f in ('wmini.py', 'mini.html', 'wmini_tr.py')) + ')      # rev 30')
rep('[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] ||', '[ "$c" = "${OLD[$f]}" ] || [ "$c" = "${OLD2[$f]}" ] || [ "$c" = "${NEW[$f]}" ] ||'); rep('expected (mini 29) version', 'expected (mini 29 or 30) version')
rep(re.search(r'^SUMS=[0-9a-f]{64}', s, re.M)[0], 'SUMS=' + sha(A + 'wkgames/SUMS')); rep(re.search(r'^VLUDO=.*$', s, re.M)[0], 'VLUDO=%(ludo)s; VMAFIA=%(mafia)s; VFISK=%(fisk)s; VCHESS=%(chess)s; VQUIZ=%(quiz)s; VWORD=%(word)s; VUI=%(ui)s' % V)
rep('GAMES="wludo.py wmafia.py wfisk.py wchess.py wkludo wkgames"', 'GAMES="wludo.py wmafia.py wfisk.py wchess.py wparty.py wparty_data.py wquiz.py wword.py wkludo wkgames"'); rep('= "wchess.py wfisk.py wkgames wkludo wludo.py wmafia.py " ]', '= "wchess.py wfisk.py wkgames wkludo wludo.py wmafia.py wparty.py wparty_data.py wquiz.py wword.py " ]')
T = '''def _party(kind, opts, play):
    """the same for the quiz and the word game: one opens, a second one comes in by the code, both sit down, the game starts by itself after the count"""
    bad = ""
    st, a = yield 0, "new", {"opts": opts}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k, do in ((0, {"do": "seat", "t": 0}), (1, {"do": "seat", "t": 1}), (0, {"do": "start"})):
        st, a = yield k, "act", {"code": code, "a": do}
        if not a.get("ok"):
            bad = bad or "%s: %s %s" % (do["do"], st, a.get("err"))
    v = a.get("v") or {}
    for n in range(6 if not bad else 0):
        if (v.get("g") or {}).get("stage") != "ready":
            break
        st, a = yield 0, "state?code=%s&v=%s&w=5" % (code, v.get("ver", 0)), None
        v = a.get("v") or v
    if not bad:
        bad = yield from play(code, v)
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
def table_quiz():
    def play(code, v):
        g = v.get("g") or {}
        if g.get("stage") != "ask" or len((g.get("q") or {}).get("o") or ()) != 4 or "right" in g or "pick" in g:
            return "no question (%s)" % g.get("stage")
        st, a = yield 0, "act", {"code": code, "a": {"do": "ans", "t": 0, "q": 0}}
        if not a.get("ok") or "right" in ((a.get("v") or {}).get("g") or {}):
            return "answer: %s %s" % (st, a.get("err"))
        st, a = yield 0, "act", {"code": code, "a": {"do": "ans", "t": 1, "q": 0}}
        if a.get("ok"):
            return "two answers"
        st, a = yield 1, "act", {"code": code, "a": {"do": "ans", "t": 1, "q": 0}}
        g = (a.get("v") or {}).get("g") or {}
        if not a.get("ok") or g.get("stage") != "show" or g.get("right") not in (0, 1, 2, 3):
            return "no result: %s %s %s" % (st, a.get("err"), g.get("stage"))
        if [x > 0 for x in g["score"][:2]] != [g["right"] == 0, g["right"] == 1] or g.get("pick", [])[:2] != [0, 1]:
            return "points %s for %s" % (g["score"][:2], g["right"])
        return ""
    return (yield from _party("quiz", {"n": 5, "secs": 10}, play))
def table_word():
    def play(code, v):
        g = v.get("g") or {}
        if g.get("stage") != "go" or g.get("lang") != "en" or "word" in g:
            return "no start (%s)" % g.get("stage")
        st, a = yield 0, "act", {"code": code, "a": {"do": "guess", "w": "ab"}}
        if a.get("ok"):
            return "a short word counts"
        st, a = yield 0, "act", {"code": code, "a": {"do": "guess", "w": "qqqqq", "n": 0}}
        v = a.get("v") or {}
        rows = (v.get("my") or {}).get("rows") or []
        if not a.get("ok") or len(rows) != 1 or rows[0][0] != "QQQQQ" or len(rows[0][1]) != 5 or set(rows[0][1]) - set("gyx") or "word" in (v.get("g") or {}):
            return "try: %s %s %s" % (st, a.get("err"), rows)
        st, a = yield 1, "state?code=%s&v=0" % code, None
        v = a.get("v") or {}
        if ((v.get("g") or {}).get("grid") or [[]])[0] != [rows[0][1]] or "QQQQQ" in str(v):
            return "the other one sees %s" % str((v.get("g") or {}).get("grid"))[:40]
        return ""
    return (yield from _party("word", {"lang": "en", "mins": 2}, play))
'''
rep('    return bad\nPYT\n', '    return bad\n' + T + 'PYT\n'); rep('WK_CHESS="$VCHESS" WK_UI="$VUI" timeout 340', 'WK_CHESS="$VCHESS" WK_QUIZ="$VQUIZ" WK_WORD="$VWORD" WK_UI="$VUI" timeout 380')
rep('"wfisk.py", "wchess.py"):\n    py_compile', '"wfisk.py", "wchess.py", "wparty.py", "wparty_data.py", "wquiz.py", "wword.py"):\n    py_compile'); rep('"chess": os.environ["WK_CHESS"], "ui"', '"chess": os.environ["WK_CHESS"], "quiz": os.environ["WK_QUIZ"], "word": os.environ["WK_WORD"], "ui"')
rep('and not w(MD(tgWebAppStartParam="chessg_m1001234567"))', 'and not w(MD(tgWebAppStartParam="chessg_m1001234567")) and not w(MD(tgWebAppStartParam="quiz_ABC234")) and not w(MD(tgWebAppStartParam="quizg_m1001234567")) and not w(MD(tgWebAppStartParam="word_ABC234")) and not w(MD(tgWebAppStartParam="wordg_m1001234567")) and w(MD(tgWebAppStartParam="quizx_ABC234"))')
i = s.index('def chess():\n'); j = s.index('try: _l = chess()'); k = s.index('import sqlite3 as _sq\n', j); m, call = s[i:j], s[j:k]; add = ''
for kind, api, n in (('quiz', 'qz', 4), ('word', 'wd', 5)):
    f1 = turn(m, [('table_chess()', 'table_%s()' % kind), ('def chess', 'def ' + kind), ('import wchess,', 'import w%s,' % kind), ('wchess.install', 'w%s.install' % kind), ('"chess" in _in', '"party" in _in'), ('wgames.chess_url(-1005)', 'wgames.party_url("%s", -1005)' % kind), ('chessg_m', kind + 'g_m'),
                  ('CHESS_RX.match("بازی شطرنج")', 'PWORD_RX.match("بازی کلمه‌یابی")'), ('[14:]', '[13:]'), ('wkgames/chess/', 'wkgames/%s/' % kind), ('/wk/gs/chess/', '/wk/gs/%s/' % kind), ('/wk/api/s/ch/', '/wk/api/s/%s/' % api), ('data/try3.json', 'data/try%d.json' % n)]); assert 'chess' not in f1, re.findall('.{40}chess.{20}', f1)
    add += '# %s: the same\n' % kind + f1 + call.replace('chess', kind)
s = s[:k] + add + s[k:]
rep('fixes ludo mafia fisk chess html tables; do', 'fixes ludo mafia fisk chess quiz word html tables; do'); rep('for f in wkludo.db wmafia.json wfisk.json wchess.json; do', 'for f in wkludo.db wmafia.json wfisk.json wchess.json wquiz.json wword.json; do')
rep('|| FRESH="$FRESH wchess.json"\n', '|| FRESH="$FRESH wchess.json"\n[ -e "$APP/wquiz.py" ] || [ -e "$APP/data/wquiz.json" ] || FRESH="$FRESH wquiz.json"\n[ -e "$APP/wword.py" ] || [ -e "$APP/data/wword.json" ] || FRESH="$FRESH wword.json"\n')
rep('games ready: chess=$VCHESS fisk=$VFISK ludo=$VLUDO mafia=$VMAFIA ui=$VUI', 'games ready: chess=$VCHESS fisk=$VFISK ludo=$VLUDO mafia=$VMAFIA quiz=$VQUIZ ui=$VUI word=$VWORD')
i = s.index('c1 = raw("/wk/gs/chess/'); j = s.index('sh, sd = get("/wk/api/s/shop", i)'); L = s[i:j]; add = ''
for kind, api, p in (('quiz', 'qz', 'zq'), ('word', 'wd', 'zw')):
    x = turn(L, [('/wk/gs/chess/', '/wk/gs/%s/' % kind), ('gv.get("chess")', 'gv.get("%s")' % kind), ('/s/ch/', '/s/%s/' % api), ('table_chess()', 'table_%s()' % kind), ('g="ch"', 'g="%s"' % api)])
    for a_, b_ in (('cok', p + 'ok'), ('c1', p + '1'), ('crd', p + 'd'), ('cr_', p + 'r'), ('cn', p + 'n'), ('ct', p + 't'), ('cs_', p + 's')): x, n = re.subn(r'\b%s\b' % a_, b_, x); assert n, a_
    add += x
s = s[:j] + add + s[j:]
rep('ok = gok and mok and fok and cok and', 'ok = gok and mok and fok and cok and zqok and zwok and'); i = s.index('print("LG chess='); l = s[i:s.index('\n', i) + 1]; add = ''
for kind, p in (('quiz', 'zq'), ('word', 'zw')):
    x = l.replace('LG chess', 'LG ' + kind)
    for a_, b_ in (('cok', p + 'ok'), ('c1', p + '1'), ('cr_', p + 'r'), ('cn', p + 'n'), ('ct', p + 't'), ('cs_', p + 's')): x, n = re.subn(r'\b%s\b' % a_, b_, x); assert n, a_
    add += x
s = s[:i + len(l)] + add + s[i + len(l):]
rep('|games|mafia|fisk|chess|tabchi"', '|games|mafia|fisk|chess|quiz|word|tabchi"'); rep('بخش «بازی» ← «شطرنج». در گروپ هم بنویس: شطرنج', 'بخش «بازی» ← «شطرنج»، «مسابقه» و «کلمه‌یابی». در گروپ هم بنویس: شطرنج یا کلمه‌یابی')
left = [l[:150] for l in s.split('\n') if re.search(r'(?<![0-9a-f])30(?![0-9a-f])', l) and not re.search(r'[0-9a-f]{40}', l)]; print('30 left in:', left)
open('pub/wakhan-guard-mini31.sh', 'w', encoding='utf-8').write(s); subprocess.run(['bash', '-n', 'pub/wakhan-guard-mini31.sh'], check=True)
if len(sys.argv) > 1:
    for f in os.listdir('pub'):
        if not f.endswith('.sh'): assert subprocess.run(['git', '-C', '/home/claude/mb/repo', 'show', '%s:guardap/%s' % (COMMIT, f)], capture_output=True, check=True).stdout == open('pub/' + f, 'rb').read(), f
    print('commit holds exactly these files')
print('archive', os.path.getsize('pub/wkgames-r31.tgz') // 1024, 'kB', len(files), 'files', V)
