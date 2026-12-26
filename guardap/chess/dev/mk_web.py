"""the chess page = the tested shell of the card game (server, chat, sheets, first page) + the board. usage: mk_web.py"""
import re, shutil
F='/home/claude/fisk/web/'; W='/home/claude/chessg/web/'
L=open(F+'app.js',encoding='utf-8').read().split('\n'); ix=lambda t:next(i for i,l in enumerate(L) if t in l)
def rep(s,pairs):
    for a,b in pairs: assert s.count(a)==1,(a[:90],s.count(a)); s=s.replace(a,b)
    return s
head='\n'.join(L[:ix('- a new view -')]); sheets='\n'.join(L[ix('---- sheets ----'):])
head=rep(head,[
 (L[0],'/* Chess: what the server says -> what one person sees and may do.  The page has no rules of its own: what can be tapped comes from `mine.can`. */'),
 ('import {$, h, rich, ic, IC, A, SU, RED, CROWN, card, put, pic, tint, letter, crowd} from "./ui.js";','import {$, h, rich, ic, IC, A, put, pic, crowd} from "./ui.js";'),
 ('API = "/wk/api/s/fk/"','API = "/wk/api/s/ch/"'),
 ('sent: null, turn: ""};','sent: null, turn: "", sel: null, promo: null, hide: false, ended: false};'),
 ('(p && p.bot ? t("robot")','(p && p.bot ? t("robot")'),
 ('else if (["target", "phase", "no"].includes(e)) toast(t("e_late")); }','else if (["target", "phase", "no"].includes(e) && !(a.do === "move" && r.v && r.v.ply > a.n)) toast(t("e_late")); }'),
 ('sent: null, turn: ""}); wipe();','sent: null, turn: "", sel: null, promo: null, hide: false, ended: false}); wipe();'),
 ('if (!r.ok) U.sent = null; if (r.v)','if (!r.ok && a.do === "move") U.sent = null; if (r.v)'),
 ('/* ---------------- sounds: cards, the end of a round, a message, the last seconds. Sitting down makes none','/* ---------------- sounds: wood on wood, check, the end, a message, the last seconds. Sitting down makes none'),
 ('localStorage.getItem("fk_snd")','localStorage.getItem("ch_snd")'),('["card", "msg", "win", "lose", "tick"]','["move", "take", "check", "msg", "win", "lose", "tick"]'),
])
a=L[ix('---- taps ----'):ix('---- sheets ----')]; taps='\n'.join(a)
def cut(k,end): i=taps.index(k); j=taps.index(end,i); return i,j
i,j=cut('  play: b => {','code: async ()'); taps=taps[:i]+'''  seat: b => { const s = Number(b.dataset.s), p = P(s); if (!p && CAN.seat && CAN.seat.t.includes(s)) { buzz("light"); return act({do: "seat", t: s}); } if (p && !p.bot) player(p, s); },
  promo: b => { const p = U.promo; U.promo = null; if (p) send(p.f + p.t + b.dataset.v); }, hide: () => { U.hide = true; draw(); },
  draw: () => { if (!CAN.draw) return toast(t(V.offer === V.me ? "d_sent" : "d_not")); buzz("light"); act({do: "draw"}).then(r => { if (r && r.ok && r.v && r.v.phase === "play" && r.v.offer == null) toast(t("d_bot")); }); }, yes: () => act({do: "yes"}), no: () => act({do: "no"}),
  resign: () => { if (CAN.resign) sheet('<div class="ask"><b>' + h(t("rs_t")) + "</b><p>" + h(t("rs_s")) + '</p><div class="row"><button class="bt q" data-a="resign2">' + h(t("resign")) + '</button><button class="bt main" data-a="shut">' + h(t("rs_n")) + "</button></div></div>"); }, resign2: () => { shut(); act({do: "resign"}); },
  '''+taps[j:]
taps=rep(taps,[('startapp=fisk_','startapp=chess_'),('"fk_snd"','"ch_snd"'),('[1, 2, 3, 4, 5, 6].map(i => "<li>" + h(t("g" + i)) + "</li>").join("") + "</ol></div>"','[1, 2, 3, 4, 5, 6, 7].map(i => "<li>" + h(t("g" + i)) + "</li>").join("") + \'</ol><p class="cr2" dir="ltr">Chess pieces: “A Beautiful Game” © 2020 ASWF, © 2022 Ed Mackey, CC BY 4.0, changed: colours and proportions.</p></div>\''),
 ("h(t(\"lv_s\"))","h(t(P(1 - V.me) && P(1 - V.me).bot ? \"lv_r\" : \"lv_s\"))")])
i=sheets.index('function setIn()'); j=sheets.index('function audIn()'); sheets=sheets[:i]+'function setIn() { const o = CAN.opts; if (!o) return shut(); put($("#si"), "<label>" + h(t("s_mins")) + "</label>" + seg("mins", o.cur.mins, o.mins) + "<label>" + h(t("s_lvl")) + "</label>" + seg("lvl", o.cur.lvl, o.lvl, x => t("lv" + x)) + \'<div class="row">\' + bt("q", "book", t("b_rules"), "guide") + "</div>"); }\n'+sheets[j:]
sheets=rep(sheets,[('const seg = (k, cur, l) =>','const seg = (k, cur, l, f = x => x) =>'),('+ "=" + x + \'">\' + x + "</button>"','+ "=" + x + \'">\' + h(f(x)) + "</button>"')])
open(W+'app.js','w',encoding='utf-8').write(head+open('/home/claude/chessg/board.js',encoding='utf-8').read()+taps+'\n'+sheets)
u=open(F+'ui.js',encoding='utf-8').read(); u='\n'.join(l for l in u.split('\n') if not l.startswith(('export const SU','export const RED','export function card','export const CROWN')))
u=re.sub(r'\.replace\(/\\\{\(\[shcd\]\).*?</em>"\)','',u); assert 'SU[' not in u and 'RED(' not in u,u[:900]
u=rep(u,[('/* small helpers and the cards */','/* small helpers */'),('export const IC = {','export const IC = {flag: \'<path d="M6 21V4M6 4.500h11l-2.500 4L17 12.500H6"/>\', half: \'<path d="M4 9.500h16M4 14.500h16"/>\', ')])
open(W+'ui.js','w',encoding='utf-8').write(u); shutil.copy(F+'base.css',W+'base.css')
exec(open('/home/claude/chessg/mk_tr.py',encoding='utf-8').read())
open(W+'index.html','w',encoding='utf-8').write('''<!doctype html><html lang="fa-AF" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover"><title>Chess</title><link rel="stylesheet" href="base.css"><link rel="stylesheet" href="chess.css"></head><body>
<div id="app" class="lob"><header id="bar"><button class="ib" id="bchat" data-a="chat"></button><div class="t"><b></b><small><span></span><button class="vw" id="bview" data-a="aud" hidden></button></small></div><button class="ib" id="bset" data-a="set" hidden></button><button class="ib" id="bback" data-a="back"></button></header>
<main id="stage"><div id="cam"><img class="rm" src="a/table.webp" alt=""><div id="bd"><div id="sq"></div><div id="pcs"></div><div id="dots"></div><div id="pm"></div></div><div id="mid"></div></div><div class="pr" id="p1"></div><div class="pr" id="p2"></div><div id="say"></div></main><footer id="ctl"><div id="top"></div><div id="row" class="row"></div></footer><div id="fade"></div></div>
<div id="home" hidden></div><div id="sheet" hidden><div class="bk" data-a="shut"></div><div class="sh" role="dialog"></div></div><div id="toast" role="status"></div><div id="net" hidden></div>
<script type="module" src="app.js"></script></body></html>
'''); print('page', sum(len(open(W+f,encoding='utf-8').read()) for f in ('app.js','ui.js','tr.js','chess.css'))//1024,'kB')
