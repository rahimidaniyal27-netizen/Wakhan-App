"""the page of the ludo table = the tested shell of the other games (server loop, chat, sheets, first page) + body.js.  usage: mk_web.py
The board in it is the Wakhan app's own drawing (art/board4.svg, written by art/getboard.py from the app's renderer); only the four pawn places of each yard are left
out, because a person sits there. The rules are the app's own sentences with the app's own translations."""
import json, os, re, shutil
from PIL import Image
Q = '/home/claude/partyg/web/quiz/'; P = '/home/claude/ludot/'; W = P + 'web/'; APP = '/home/claude/agents/r31/app31/wkgames/ludo/games-ui/'; UI = '/home/claude/agents/r31/app31/wkgames/ui/'
def rep(s, pairs):
    for a, b in pairs: assert s.count(a) == 1, (a[:90], s.count(a)); s = s.replace(a, b)
    return s
os.makedirs(W + 'a/s', exist_ok=True)
L = open(Q + 'app.js', encoding='utf-8').read().split('\n'); ix = lambda t: next(i for i, l in enumerate(L) if t in l)
head = '\n'.join(L[:ix('- a new view -')]); taps = '\n'.join(L[ix('---- taps ----'):ix('---- sheets ----')]); sheets = '\n'.join(L[ix('---- sheets ----'):])
svg = open(P + 'art/board4.svg', encoding='utf-8').read(); n = len(re.findall(r'<circle[^>]*/>', svg)); assert n == 16 and "'" not in svg and '\n' not in svg, n; svg = re.sub(r'<circle[^>]*/>', '', svg)
head = rep(head, [
    (L[0], '/* Ludo table: what the server says -> what one person sees and may do.  The page has no rules of its own: what can be tapped comes from `mine.can`. The game itself runs in the app\'s own page, which the red page lays over this one. */'),
    ('API = "/wk/api/s/qz/", KIND = "quiz"', 'API = "/wk/api/s/ld/", KIND = "ludo", BOARD = \'' + svg + "'"),
    ('sent: null, turn: "", cur: [], hide: false, ended: false, flip: -1, sub: null};', 'hide: false, mid: null, min: false, wait: false, bt: 0};'),
    ('sent: null, turn: "", cur: [], hide: false, ended: false, flip: -1, sub: null}); wipe();', 'hide: false, min: false, wait: false}); wipe();'),
    ('ask("new", Object.assign(chat ? {chat} : {}, KIND === "word" && lang() === "en" ? {opts: {lang: "en"}} : {}))', 'ask("new", chat ? {chat} : {})'),
    ('function quit() { stayAwake(false); run++; C = null; V = null; shut(); banner(); }', 'function quit() { stayAwake(false); run++; C = null; V = null; U.mid = null; board(null); shut(); banner(); }'),
    ('/* ---------------- sounds: right, wrong, a tap, the end, a message, the last seconds. Sitting down makes none', '/* ---------------- sounds: the end and a message. Sitting down makes none'),
    ('if (!r.ok && (a.do === "guess" || a.do === "ans" && V && V.g && a.q === V.g.i)) U.sent = null; ', ''),
    ('else if (e === "secret") toast(t("e_secret"));', 'else if (e === "busy" || e === "nomatch") toast(t("e_" + e));'),
    ('localStorage.getItem("qz_snd")', 'localStorage.getItem("ld_snd")'), ('["ok", "no", "pop", "msg", "win", "lose", "tick"]', '["msg", "win", "lose"]'),
])
i = taps.index('  ans: b => {'); j = taps.index('  code: async ()', i)
taps = taps[:i] + '  board: () => { buzz("light"); if (U.mid) board(U.mid, true); }, hide: () => { U.hide = true; draw(); },\n' + taps[j:]
taps = rep(taps, [('startapp=quiz_', 'startapp=ludo_'), ('"qz_snd"', '"ld_snd"'), ('[1, 2, 3, 4, 5].map(i =>', '[1, 2, 3, 4, 5, 6, 7].map(i =>'),
                  ('if (live() && V.phase !== "over" && V.me != null) return sheet(', 'if (live() && V.phase !== "over" && V.me != null && V.g.live.includes(V.me)) return sheet(')])
i = sheets.index('function setIn()'); j = sheets.index('function audIn()')
sheets = sheets[:i] + 'function setIn() { const o = CAN.opts; if (!o) return shut(); put($("#si"), "<label>" + h(t("s_turn")) + "</label>" + seg("turn", o.cur.turn, o.turn) + \'<div class="row">\' + bt("q", "book", t("b_rules"), "guide") + "</div>"); }\n' + sheets[j:]
js = head + '\n' + open(P + 'body.js', encoding='utf-8').read() + taps + '\n' + sheets
assert 'QUIZ' not in js and 'wordIn' not in js and 'U.sent' not in js and 'U.cur' not in js, [k for k in ('QUIZ', 'wordIn', 'U.sent', 'U.cur') if k in js]
open(W + 'app.js', 'w', encoding='utf-8').write(js)
shutil.copy(Q + 'ui.js', W + 'ui.js'); shutil.copy(Q + 'base.css', W + 'base.css'); shutil.copy(P + 'ludo.css', W + 'ludo.css')
# texts: the shell's own, then ours; the rules from the app
R = open(Q + 'tr.js', encoding='utf-8').read(); i = R.index('`\n') + 2; j = R.index('`;'); D = {}
for l in R[i:j].strip().split('\n'): D[l.split('|')[0]] = l
for k in list(D):
    if re.match(r'(q_|r_|c_|la_|g\d|s_n$|s_secs|s_cat|s_lang|s_mins|w_try|w_five|w_found|w_fail|w_others|the_word|w_none|w_watch|e_secret|again_w)', k) and k != 'c_none': D.pop(k)
exec(open(P + 'texts.py', encoding='utf-8').read())
for l in TR.strip().split('\n'):
    a = l.split('|'); assert len(a) == 4 and all(x.strip() == x and x for x in a), l; D[a[0]] = l
app = open(APP + 'app.js', encoding='utf-8').read(); rules = json.loads(re.search(r"LUDO_RULES=(\[.*?\])", app)[1].replace("'", '"')); info = re.search(r"ludo:'([^']*)'", app[app.index('const info='):])[1]
tr = {l: {' '.join(k.split()): v for k, v in json.load(open(APP + 'tr-%s.json' % l, encoding='utf-8'))['d'].items()} for l in ('ps', 'en')}
for n, s in enumerate([info] + rules[:6], 1):
    k = ' '.join(s.split()); assert k in tr['ps'] and k in tr['en'], s; D['g%d' % n] = 'g%d|%s|%s|%s' % (n, s, tr['ps'][k], tr['en'][k]); assert '|' not in s + tr['ps'][k] + tr['en'][k]
bad = [l for l in D.values() if re.search('[۰-۹٠-٩]|فارسی|\u06a9\u06cc\u0631\u0645|گروه|گپ', l)]; assert not bad, bad
s = R[:i] + '\n'.join(D.values()) + '\n' + R[j:]; open(W + 'tr.js', 'w', encoding='utf-8').write(s)
used = set(re.findall(r'\bt\("([a-z_0-9]+)"', js)); miss = sorted(k for k in used if k not in D and not k.endswith('_') and k not in ('g', 'c_')); assert not miss, miss
open(W + 'index.html', 'w', encoding='utf-8').write(rep(open(Q + 'index.html', encoding='utf-8').read(), [('<title>Quiz<', '<title>Ludo<'), ('party.css', 'ludo.css'), ('<img class="rm" src="a/table.webp" alt=""><div id="strip"></div><div id="mid"></div><div id="kb"></div><div id="res"></div><div id="say"></div>', '<div id="mid"></div><div id="res"></div><div id="say"></div>')]))
# pictures and sounds
t = Image.open('/home/claude/d3/rnd/ludot.png').convert('RGB'); assert t.size == (860, 1720), t.size; t.save(W + 'a/table.webp', quality=86, method=6)
Image.open(UI + 'logo_ludo.webp').save(W + 'a/logo.webp', quality=88)
for f in ('r.woff2', 'b.woff2', 's/msg.mp3', 's/win.mp3', 's/lose.mp3'): shutil.copy(Q + 'a/' + f, W + 'a/' + f)
print('ludo table page', sum(os.path.getsize(W + f) for f in ('app.js', 'ui.js', 'tr.js', 'ludo.css', 'base.css')) // 1024, 'kB', 'pictures', sum(os.path.getsize(W + 'a/' + f) for f in ('table.webp', 'logo.webp')) // 1024, 'kB', len(D), 'texts')
