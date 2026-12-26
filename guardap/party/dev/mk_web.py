"""the pages of the quiz and the word game = the tested shell of the card game (server, chat, sheets, first page) + body.js.  usage: mk_web.py"""
import re, shutil, os
F = '/home/claude/fisk/web/'; P = '/home/claude/partyg/'
def rep(s, pairs):
    for a, b in pairs: assert s.count(a) == 1, (a[:90], s.count(a)); s = s.replace(a, b)
    return s
TR = {}
exec(open(P + 'texts.py', encoding='utf-8').read())
for kind, api, gn, snd in (('quiz', 'qz', 5, 'qz_snd'), ('word', 'wd', 6, 'wd_snd')):
    W = P + 'web/%s/' % kind; L = open(F + 'app.js', encoding='utf-8').read().split('\n'); ix = lambda t: next(i for i, l in enumerate(L) if t in l)
    head = '\n'.join(L[:ix('- a new view -')]); sheets = '\n'.join(L[ix('---- sheets ----'):]); taps = '\n'.join(L[ix('---- taps ----'):ix('---- sheets ----')])
    head = rep(head, [
        (L[0], '/* %s: what the server says -> what one person sees and may do.  The page has no rules of its own: what can be tapped comes from `mine.can`. */' % ('Quiz' if kind == 'quiz' else 'Word game')),
        ('import {$, h, rich, ic, IC, A, SU, RED, CROWN, card, put, pic, tint, letter, crowd} from "./ui.js";', 'import {$, h, rich, ic, IC, A, put, pic, crowd} from "./ui.js";'),
        ('API = "/wk/api/s/fk/"', 'API = "/wk/api/s/%s/", KIND = "%s"' % (api, kind)),
        ('sent: null, turn: ""};', 'sent: null, turn: "", cur: [], hide: false, ended: false, flip: -1, sub: null};'),
        ('sent: null, turn: ""}); wipe();', 'sent: null, turn: "", cur: [], hide: false, ended: false, flip: -1, sub: null}); wipe();'),
        ('ask("new", chat ? {chat} : {})', 'ask("new", Object.assign(chat ? {chat} : {}, KIND === "word" && lang() === "en" ? {opts: {lang: "en"}} : {}))'),
        ('/* ---------------- sounds: cards, the end of a round, a message, the last seconds. Sitting down makes none', '/* ---------------- sounds: right, wrong, a tap, the end, a message, the last seconds. Sitting down makes none'),
        # only a refused try or a refused answer to the question that is on gives the buttons back: a chat line that fails, or the late
        # timeout of the question before, must not open them while an answer is on its way
        ('if (!r.ok) U.sent = null;', 'if (!r.ok && (a.do === "guess" || a.do === "ans" && V && V.g && a.q === V.g.i)) U.sent = null;'),
        ('else if (e === "few") toast(t("e_few"));', 'else if (e === "few") toast(t("e_few")); else if (e === "secret") toast(t("e_secret"));'),
        ('localStorage.getItem("fk_snd")', 'localStorage.getItem("%s")' % snd), ('["card", "msg", "win", "lose", "tick"]', '["ok", "no", "pop", "msg", "win", "lose", "tick"]'),
    ])
    i = taps.index('  play: b => {'); j = taps.index('code: async ()', i)
    taps = taps[:i] + '''  seat: b => { const s = Number(b.dataset.s), p = P(s); if (!p && CAN.seat && CAN.seat.t.includes(s)) { buzz("light"); return act({do: "seat", t: s}); } if (p) player(p, s); },
  ans: b => { const k = Number(b.dataset.v); if (!CAN.ans || U.sent != null) return; U.sent = k; buzz("medium"); play("pop"); draw(); act({do: "ans", t: k, q: V.g.i}); }, key: b => key(b.dataset.v), hide: () => { U.hide = true; draw(); },
  ''' + taps[j:]
    taps = rep(taps, [('startapp=fisk_', 'startapp=%s_' % kind), ('"fk_snd"', '"%s"' % snd), ('[1, 2, 3, 4, 5, 6].map(i =>', '[%s].map(i =>' % ', '.join(map(str, range(1, gn + 1)))),
                      ('act({do: "opts", opts: {[k]: Number(x)}})', 'act({do: "opts", opts: {[k]: isNaN(Number(x)) ? x : Number(x)}})')])
    i = sheets.index('function setIn()'); j = sheets.index('function audIn()')
    setin = ('"<label>" + h(t("s_n")) + "</label>" + seg("n", o.cur.n, o.n) + "<label>" + h(t("s_secs")) + "</label>" + seg("secs", o.cur.secs, o.secs) + "<label>" + h(t("s_cat")) + "</label>" + seg("cat", o.cur.cat, o.cat, x => t("c_" + x), " wrap")' if kind == 'quiz' else
             '"<label>" + h(t("s_lang")) + "</label>" + seg("lang", o.cur.lang, o.lang, x => t("la_" + x)) + "<label>" + h(t("s_mins")) + "</label>" + seg("mins", o.cur.mins, o.mins)')
    sheets = sheets[:i] + 'function setIn() { const o = CAN.opts; if (!o) return shut(); put($("#si"), ' + setin + ' + \'<div class="row">\' + bt("q", "book", t("b_rules"), "guide") + "</div>"); }\n' + sheets[j:]
    sheets = rep(sheets, [('const seg = (k, cur, l) =>', 'const seg = (k, cur, l, f = x => x, c = "") =>'), ('\'<div class="sg3">\'', '\'<div class="sg3\' + c + \'">\''), ('+ "=" + x + \'">\' + x + "</button>"', '+ "=" + x + \'">\' + h(f(x)) + "</button>"')])
    open(W + 'app.js', 'w', encoding='utf-8').write(head + open(P + 'body.js', encoding='utf-8').read() + taps + '\n' + sheets)
    u = open(F + 'ui.js', encoding='utf-8').read(); u = '\n'.join(l for l in u.split('\n') if not l.startswith(('export const SU', 'export const RED', 'export function card', 'export const CROWN')))
    u = re.sub(r'\.replace\(/\\\{\(\[shcd\]\).*?</em>"\)', '', u); assert 'SU[' not in u and 'RED(' not in u
    u = rep(u, [('/* small helpers and the cards */', '/* small helpers */'), ('export const IC = {', 'export const IC = {tick: \'<path d="M5 12.500l4.500 4.500L19 7.500"/>\', x: \'<path d="M6.500 6.500l11 11M17.500 6.500l-11 11"/>\', del: \'<path d="M9 5.500h10.500a1.500 1.500 0 011.500 1.500v10a1.500 1.500 0 01-1.500 1.500H9L3 12zM12 9.500l5 5M17 9.500l-5 5"/>\', ')])
    open(W + 'ui.js', 'w', encoding='utf-8').write(u); shutil.copy(F + 'base.css', W + 'base.css'); shutil.copy(P + 'party.css', W + 'party.css')
    R = open(F + 'tr.js', encoding='utf-8').read(); i = R.index('`\n') + 2; j = R.index('`;'); D = {}
    for l in R[i:j].strip().split('\n'): D[l.split('|')[0]] = l
    for k in 's_goal s_secs us them gold blue rang sub pk_me pk me_any me_suit me_free turn took_me took must r_us r_them r_t r_1 r_2 next w_us w_them w_t w_draw take auto auto_b g1 g2 g3 g4 g5 g6'.split(): D.pop(k)
    for l in (TR['all'] + TR['word' if kind == 'quiz' else 'quiz'] + TR[kind]).strip().split('\n'):
        a = l.split('|'); assert len(a) == 4 and all(x.strip() == x and x for x in a), l; D[a[0]] = l
    s = R[:i] + '\n'.join(D.values()) + '\n' + R[j:]; s = s.replace(', {{s}} is a suit', ''); open(W + 'tr.js', 'w', encoding='utf-8').write(s)
    js = open(W + 'app.js', encoding='utf-8').read(); used = set(re.findall(r'\bt\("([a-z_0-9]+)"', js)); miss = sorted(k for k in used if k not in D and not k.endswith('_') and k != 'g'); assert not miss, miss
    open(W + 'index.html', 'w', encoding='utf-8').write('''<!doctype html><html lang="fa-AF" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover"><title>%s</title><link rel="stylesheet" href="base.css"><link rel="stylesheet" href="party.css"></head><body>
<div id="app" class="lob"><header id="bar"><button class="ib" id="bchat" data-a="chat"></button><div class="t"><b></b><small><span></span><button class="vw" id="bview" data-a="aud" hidden></button></small></div><button class="ib" id="bset" data-a="set" hidden></button><button class="ib" id="bback" data-a="back"></button></header>
<main id="stage"><img class="rm" src="a/table.webp" alt=""><div id="strip"></div><div id="mid"></div><div id="kb"></div><div id="res"></div><div id="say"></div></main><footer id="ctl"><div id="top"></div><div id="row" class="row"></div></footer><div id="fade"></div></div>
<div id="home" hidden></div><div id="sheet" hidden><div class="bk" data-a="shut"></div><div class="sh" role="dialog"></div></div><div id="toast" role="status"></div><div id="net" hidden></div>
<script type="module" src="app.js"></script></body></html>
''' % ('Quiz' if kind == 'quiz' else 'Word game'))
    print(kind, 'page', sum(os.path.getsize(W + f) for f in ('app.js', 'ui.js', 'tr.js', 'party.css')) // 1024, 'kB')
