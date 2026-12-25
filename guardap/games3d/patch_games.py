"""Games part of the red app (DESIGN SAMPLE, made-up data): home of the games, half page before a game, quiz.
Only adds: CSS (prefix gm-), JS (prefix gm / GM) and what renderGames() shows. Nothing else of the page is touched, no library.
Usage: patch_games.py SRC DST -> GAMES_OK / GAMES_FAIL
What is real and what is not: GMD below is the only made-up data; every game, rule and way to play comes from old_games.js, games_srv.py, wgames.py."""
import os, sys

CSS = r'''
/* ---- games (WK_GAMES_V1) ---- */
.gm-ic{background:var(--b)!important;color:var(--c)!important}
.gm-run{display:flex;align-items:center;gap:14px;padding:12px 16px 12px 12px;background:linear-gradient(135deg,#c62936 0%,#8f1e28 60%,#4a1016 100%);color:#fff;cursor:pointer}[dir=ltr] .gm-run{padding:12px 12px 12px 16px}
.gm-run>*{position:relative;z-index:1}.gm-run .tx{flex:1;min-width:0}.gm-run b{display:block;font-size:17px;line-height:1.4}.gm-run p{font-size:12.5px;line-height:1.6;color:#ffe6e6;opacity:1;margin-top:2px}.gm-run .btn{margin-top:9px}
.gm-run:active,.gm-t:active,.gm-o:active,.gm-my:active{opacity:.75}
.gm-bd{display:block;width:110px;height:110px;flex:none;border-radius:13px;box-shadow:0 8px 20px #0000004d}
.gm-bd .w{fill:#fff;stroke:#4a1016;stroke-width:.8}.gm-bd .b{fill:#190608;stroke:#ffffff66;stroke-width:.5}
.gm-run+.gm-more{margin-top:-2px}
.gm-top{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-bottom:10px}
.gm-t{position:relative;overflow:hidden;min-width:0;border:1px solid var(--line);border-radius:18px;padding:12px;cursor:pointer;background:radial-gradient(115% 100% at 100% 0,var(--g),transparent 68%),linear-gradient(180deg,#1b1416,#140f11)}[dir=ltr] .gm-t{background:radial-gradient(115% 100% at 0 0,var(--g),transparent 68%),linear-gradient(180deg,#1b1416,#140f11)}
.gm-t .ic{width:36px;height:36px;border-radius:12px;margin-bottom:8px}.gm-t .ic svg{width:21px;height:21px}.gm-t>svg{position:absolute;inset-inline-end:-16px;top:-15px;width:76px;height:76px;color:var(--c);opacity:.14;stroke-width:1.3;transform:rotate(-16deg)}[dir=ltr] .gm-t>svg{transform:rotate(16deg)}.gm-t b{display:block;font-size:14.5px;line-height:1.5}.gm-t small{display:block;font-size:11.5px;color:var(--mut)}
.gm-r .tile{min-width:0;min-height:58px;padding:9px 11px}.gm-r .tile>div:last-child{min-width:0}.gm-r .tile small{font-size:11.5px;display:block;line-height:1.5}
.gm-my{cursor:pointer}.gm-my .row{min-height:52px;padding:8px 0 6px}.gm-my .ic{background:#f2b13422;color:#ffd166}
.gm-st{display:flex;gap:5px}.gm-st i{flex:1;height:7px;border-radius:4px;background:#ffffff14}.gm-st i.on{background:linear-gradient(180deg,#ffd166,#b8862a)}
.gm-sl{display:flex;justify-content:space-between;gap:10px;font-size:11.5px;color:var(--mut);padding:7px 0 11px}.gm-sl span:last-child{color:#ffd166}
/* before a game */
.gm-seats{display:flex;justify-content:center;gap:14px;padding:4px 0 2px}.gm-s{width:50px;text-align:center;cursor:pointer;font-size:11.5px;line-height:1.5;color:var(--mut)}
.gm-s i{display:grid;place-items:center;width:44px;height:44px;margin:0 auto 4px;border-radius:50%;border:2px dashed var(--c);color:var(--c);font:700 16px Vz,sans-serif}.gm-s i svg{width:17px;height:17px}.gm-s:active{opacity:.65}.gm-s.me{color:var(--txt);cursor:default;opacity:1}.gm-s.me i{border-style:solid;background:#ffffff14;color:#fff}
.gm-rule{text-align:center;font-size:12.5px;line-height:1.7;color:#cfc5c6;padding:3px 6px 12px}
.gm-o{display:flex;align-items:center;gap:12px;min-height:58px;padding:8px 12px;border-radius:16px;background:#ffffff0a;border:1px solid var(--line);margin-bottom:8px;cursor:pointer}.gm-o .ic{width:36px;height:36px}.gm-o .lbl{font-weight:700;font-size:14.5px}.gm-o.hot{background:#e3323f1c;border-color:#e3323f57}.gm-o.hot .lbl small{color:#d9b4b8}.gm-o.hot .chev{color:var(--red2)}
.gm-code{display:flex;align-items:center;gap:8px;padding-top:4px}.gm-code .sf{flex:1;min-width:0;margin:0;font-size:16px}.gm-code .sf:not(:placeholder-shown){direction:ltr;text-align:center;letter-spacing:6px;font-weight:700}.gm-code .btn2{height:46px;border-radius:14px;padding:0 20px;font:700 14px Vz,sans-serif;flex:none;background:#ffffff14;color:#cfc5c6;transition:background .16s}.gm-code .btn2.on{background:#d92c3a;color:#fff}
.gm-lb .av{width:38px;height:38px;font-size:15px}.gm-lb .n{width:20px;text-align:center;font-weight:700;font-size:14px;color:var(--mut);flex:none;font-variant-numeric:tabular-nums}.gm-lb .p{font-weight:700;font-size:15px;font-variant-numeric:tabular-nums}.gm-lb.me{background:#f2b13417;border-radius:14px;margin:0 -10px;padding:6px 10px;border-top-color:transparent!important}.gm-lb.me+.gm-lb{border-top-color:transparent}.gm-lb.me .n,.gm-lb.me .p{color:#ffd166}.gm-lb{cursor:default}
/* quiz */
.gm-play{position:fixed;inset:0;z-index:8;display:flex;flex-direction:column;background:radial-gradient(130% 55% at 50% -8%,#3a0f15 0%,#130b0d 48%,#0c090a 100%);touch-action:manipulation}
.gm-play .rhd{border:0;padding-bottom:6px}.gm-play .rhd .who{cursor:default}.gm-play .rhd .who .ic{width:40px;height:40px;border-radius:13px}.gm-play .rhd .who .ic svg{width:22px;height:22px}.gm-play .ib,.gm-code .btn2{position:relative}.gm-play .ib::after{content:"";position:absolute;inset:-5px}
.gm-pts{display:flex;align-items:baseline;gap:4px;padding:5px 11px!important;font-weight:300!important;white-space:nowrap}.gm-pts b{font-size:15px;font-variant-numeric:tabular-nums;line-height:1.3}
.gm-seg{display:flex;gap:4px;padding:6px 14px 0;flex:none}.gm-seg i{flex:1;height:5px;border-radius:3px;background:#ffffff17}.gm-seg i.ok{background:#2fbf71}.gm-seg i.no{background:#e3323f}.gm-seg i.gm-now{background:#f4eeee}
.gm-mid{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;display:flex;flex-direction:column;padding:34px 14px 8px}.gm-mid::before,.gm-mid::after{content:"";flex:1 0 0}.gm-mid::after{flex-grow:1.8}
.gm-q{position:relative;flex:none;display:grid;place-items:center;text-align:center;min-height:clamp(112px,21vh,176px);padding:30px 20px 20px;margin-bottom:14px;border-radius:22px;background:radial-gradient(90% 90% at 50% 0,var(--g),transparent 70%),linear-gradient(180deg,#1d1518,#140f11);--e:#ffd166}
.gm-q h2{font-size:20px;line-height:1.7;font-weight:700;text-wrap:balance;overflow-wrap:anywhere}
.gm-q svg.e{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.gm-q svg.e path{fill:none;stroke-width:3;stroke-linecap:round}.gm-q svg.e .t0{stroke:#ffffff17}.gm-q svg.e .t1{stroke:var(--e);transition:stroke-dashoffset 1s linear,stroke .2s}
.gm-n{position:absolute;top:-22px;left:50%;margin-left:-23px;width:46px;height:46px;border-radius:50%;display:grid;place-items:center;background:#150d0f;border:3px solid var(--e);color:var(--e);font-weight:700;font-size:18px;line-height:1;font-variant-numeric:tabular-nums;transition:border-color .2s,color .2s;z-index:1}
.gm-q.low{--e:#ff7b7b}.gm-q.end .t1{transition:none!important}
.gm-a{display:flex;align-items:center;gap:12px;width:100%;min-height:54px;padding:8px 10px;border-radius:16px;border:1.5px solid #ffffff1a;background:linear-gradient(180deg,#221a1c,#1a1416);color:var(--txt);font:700 15px/1.5 Vz,sans-serif;text-align:start;cursor:pointer;flex:none;transition:background .16s,border-color .16s}.gm-a+.gm-a{margin-top:9px}
.gm-a .m{width:36px;height:36px;border-radius:11px;background:#ffffff12;color:#cfc5c6;display:grid;place-items:center;flex:none;font-size:13px}.gm-a .m svg{width:19px;height:19px;stroke-width:2.6}.gm-a span:nth-child(2){flex:1;min-width:0;overflow-wrap:anywhere}.gm-a small{font-size:11.5px;font-weight:300;flex:none;padding-inline-end:4px}
.gm-a:not([disabled]):active{background:#2f2326;border-color:#ffffff3d}.gm-a[disabled]{cursor:default;color:#a99ea0}.gm-a[disabled] .m{color:#a99ea0}
.gm-a.ok[disabled]{background:#2fbf7124;border-color:#2fbf71;color:#fff}.gm-a.ok .m{background:#2fbf71!important;color:#06281a!important}.gm-a.ok small{color:#a8efc7}
.gm-a.no[disabled]{background:#e3323f24;border-color:#e3323f;color:#fff}.gm-a.no .m{background:#e3323f!important;color:#fff!important}.gm-a.no small{color:#ffb8b8}
.gm-bar{flex:none;display:flex;align-items:center;gap:12px;min-height:calc(74px + max(10px,env(safe-area-inset-bottom,0px)));padding:10px 16px calc(10px + max(10px,env(safe-area-inset-bottom,0px)));border-top:1px solid transparent}.gm-bar.on{background:#151012;border-top-color:#ffffff1c}
.gm-bar .best{flex:1;text-align:center;font-size:12.5px;color:var(--mut)}.gm-bar .best b{color:#ffd166}.gm-bar .ic{width:38px;height:38px;border-radius:12px}.gm-bar .ic svg{stroke-width:2.4}.gm-bar .lbl{font-size:15px;font-weight:700}.gm-bar .lbl small{font-size:12.5px;color:#d9cfd0;margin-top:1px}.gm-bar.ok .ic{background:#2fbf7124;color:#7ee2a8}.gm-bar.no .ic{background:#e3323f26;color:#ff9a9a}
.gm-bar .btn2{position:relative;overflow:hidden;min-height:46px;padding:0 24px;border-radius:14px;font:700 14.5px Vz,sans-serif;flex:none}.gm-bar .btn2{background:#d92c3a;color:#fff}.gm-bar .btn2 i{position:absolute;left:0;right:0;bottom:0;height:3px;background:#ffffffb3;transform:scaleX(0);transform-origin:100% 50%}[dir=ltr] .gm-bar .btn2 i{transform-origin:0 50%}
.gm-end{text-align:center;padding:22px 16px 18px;margin:0;background:linear-gradient(135deg,#b3242f 0%,#8f1e28 55%,#4a1016 100%)}.gm-end .big{font-size:40px;line-height:1.3;color:#fff;position:relative;z-index:1}.gm-end p{position:relative;z-index:1;color:#ffe6e6}
@media(max-width:350px){.gm-t b{font-size:13.5px}.gm-run{gap:11px}.gm-bd{width:96px;height:96px}.gm-seats{gap:8px}.gm-q h2{font-size:18px}.gm-r .tile{padding:9px;gap:8px}}
@media(max-height:600px){.gm-mid{padding-top:30px}.gm-a{min-height:46px;padding:4px 8px}.gm-a+.gm-a{margin-top:7px}.gm-a .m{width:32px;height:32px}.gm-q{margin-bottom:10px;padding:26px 14px 12px}.gm-bar{min-height:calc(74px + env(safe-area-inset-bottom,0px));padding-top:6px;padding-bottom:calc(8px + env(safe-area-inset-bottom,0px))}}
@media(prefers-reduced-motion:no-preference){.gm-land{animation:gmLand .42s cubic-bezier(.23,1,.32,1) .3s both;transform-box:fill-box;transform-origin:50% 60%}@keyframes gmLand{from{transform:translateY(-9px) scale(1.5);opacity:0}}
.gm-bar.on>*{animation:gmUp .2s cubic-bezier(.23,1,.32,1)}.gm-bump{animation:gmBump .34s cubic-bezier(.23,1,.32,1)}@keyframes gmBump{40%{transform:scale(1.14)}}@keyframes gmUp{from{transform:translateY(10px);opacity:0}}.gm-bar .btn2 i{animation:gmFill 3s linear both}@keyframes gmFill{to{transform:scaleX(1)}}
.gm-q.low:not(.end) .gm-n{animation:gmTick 1s ease-in-out infinite}@keyframes gmTick{50%{transform:scale(1.09)}}}
'''

JS = r'''
/* ---- games (WK_GAMES_V1): home of the games, half page before a game, quiz. GMD is made-up: only for the sample ---- */
Object.assign(ICONS, {
 gm_chess:'<path d="M7 20.500h10.500M9 17.500c0-2.600 1.300-4 2.700-5.400-1.700.2-3 .7-4.100 1.800L5.300 12.400c.8-3.200 1.800-5 3.300-6.300l-.2-2.900 2.800 1.700c3.700.3 6 3 6 6.700 0 2.300-.6 3.900-.9 5.900z"/><path d="M10.800 8.300v.01"/>',
 gm_cards:'<path d="M9.500 6.200l7.300-1.900a2 2 0 012.400 1.400l2.300 8.700a2 2 0 01-1.400 2.400l-3.600 1"/><rect x="3" y="7.500" width="10.500" height="13" rx="2"/><path d="M8.250 11.300l2 2.700-2 2.700-2-2.700z"/>',
 gm_dice:'<rect x="3.500" y="3.500" width="17" height="17" rx="4.500"/><path d="M8.500 8.500v.01M15.500 8.500v.01M12 12v.01M8.500 15.500v.01M15.500 15.500v.01" stroke-width="2.600"/>',
 gm_mafia:'<path d="M3 11.500h18M6.200 11.500l1.300-5.700c.2-.9 1.100-1.300 1.900-.9l1.600.8c.6.3 1.400.3 2 0l1.600-.8c.8-.4 1.700 0 1.900.9l1.300 5.700"/><circle cx="7.500" cy="17" r="2.800"/><circle cx="16.500" cy="17" r="2.800"/><path d="M10.300 16.500c1.100-.7 2.300-.7 3.400 0"/>',
 gm_bulb:'<path d="M9.500 18h5M10.500 21h3M12 3a6 6 0 00-3.700 10.700c.7.6 1.200 1.300 1.200 2.300h5c0-1 .5-1.700 1.200-2.300A6 6 0 0012 3z"/>',
 gm_word:'<circle cx="10.500" cy="10.500" r="7.500"/><path d="M16 16l5 5M7 8.600c0 2.300 1.200 2.900 3.500 2.900s3.500-.6 3.500-2.900"/><path d="M10.500 14.600v.01" stroke-width="2.400"/>',
 gm_flame:'<path d="M12 3c.5 3 5 5.200 5 10a5 5 0 01-10 0c0-1.800.8-3 1.800-4 .2 1.300.8 2 1.500 2.200C10 8.500 10.500 5.500 12 3z"/>'
});
const GMT = {fa: {
  court: "فیسکوت", quiz: "مسابقهٔ معلومات", ludo: "لدو", chess: "شطرنج", word: "کلمه‌یابی", mafia: "مافیا",
  n_court: "4 نفر · 2 تیم", n_quiz: "1 نفر · 10 سوال", n_ludo: "2 تا 4 نفر", n_chess: "2 نفر", n_word: "1 نفر · 6 فرصت", n_mafia: "4 تا 15 نفر",
  turn: "نوبت توست", wait: "نوبت {n} است", with: "{g} با {n}", move: "حرکت {n}", go_on: "ادامه بده", most: "بیشتر بازی کرده‌ای", first: "زود شروع کن", rest: "بازی‌های دیگر", mine: "امتیاز من",
  week: "{n} امتیاز این هفته", rank: "رتبهٔ {n} در {g}", streak: "{n} روز پشت‌سرهم", dbl: "{n} روز دیگر تا امتیاز دوبرابر", dbl1: "امتیازت دوبرابر است", top_t: "برترین‌های این هفته",
  you: "تو", s_ludo: "تو,سبز,زرد,آبی", s_chess: "سفید,سیاه", s_court: "تو,حریف,هم‌تیمی,حریف", s_mafia: "تو,,,", r_ludo: "هر کس زودتر 4 مهره‌اش را به خانه برساند، می‌برد", r_chess: "تو سفید هستی و بازی را شروع می‌کنی", r_court: "رنگ را انتخاب کن و با هم‌تیمی‌ات دست‌ها را بگیر", r_mafia: "نقش مخفی، شب و روز، رای‌گیری", r_word: "کلمهٔ 5 حرفی را در 6 فرصت پیدا کن",
  o_fr: "با رفیق‌ها", o_fr1: "با یک رفیق", o_fr_h: "لینک دعوت را در چت یا گروپ بفرست", o_bot: "تنها، با ربات", o_bot_h: "همین حالا شروع می‌شود", o_solo: "شروع", o_code: "کد دعوت 5 رقمی", o_in: "وارد شو", bad: "کد 5 رقم دارد",
  q_n: "سوال {i} از {n}", pts: "امتیاز", ok: "درست بود", no: "غلط بود", late: "وقت تمام شد", ok_h: "10 امتیاز گرفتی", no_h: "جواب درست: {a}", next: "بعدی", yours: "جواب تو", right: "درست", best: "بهترین تو", end: "تمام شد", end_h: "{r} جواب درست از {n}", again: "دوباره", back: "برگشت", marks: "الف,ب,ج,د", sample: "این بخش هنوز نمونه است"},
 en: {
  court: "Court Piece", quiz: "Quiz", ludo: "Ludo", chess: "Chess", word: "Word guess", mafia: "Mafia",
  n_court: "4 players · 2 teams", n_quiz: "1 player · 10 questions", n_ludo: "2–4 players", n_chess: "2 players", n_word: "1 player · 6 tries", n_mafia: "4–15 players",
  turn: "Your turn", wait: "{n} is thinking", with: "{g} with {n}", move: "move {n}", go_on: "Continue", most: "You play these most", first: "Start right away", rest: "Other games", mine: "My points",
  week: "{n} points this week", rank: "Rank {n} in {g}", streak: "{n} days in a row", dbl: "{n} days to double points", dbl1: "Your points count double", top_t: "Top players this week",
  you: "you", s_ludo: "you,green,yellow,blue", s_chess: "white,black", s_court: "you,rival,partner,rival", s_mafia: "you,,,", r_ludo: "First to bring all 4 tokens home wins", r_chess: "You are white and move first", r_court: "Pick the trump and take the tricks with your partner", r_mafia: "Hidden roles, night and day, voting", r_word: "Find the 5-letter word in 6 tries",
  o_fr: "With friends", o_fr1: "With a friend", o_fr_h: "Send the invite link to a chat or group", o_bot: "Alone, with a bot", o_bot_h: "Starts right now", o_solo: "Start", o_code: "5-digit invite code", o_in: "Join", bad: "The code has 5 digits",
  q_n: "Question {i} of {n}", pts: "points", ok: "Correct", no: "Wrong", late: "Time is up", ok_h: "You got 10 points", no_h: "Right answer: {a}", next: "Next", yours: "your answer", right: "right", best: "Your best", end: "Finished", end_h: "{r} of {n} right", again: "Again", back: "Back", marks: "A,B,C,D", sample: "Only a sample for now"}};
const gmT = (k, kw) => { let s = (GMT[LANG] || GMT.fa)[k]; if (s === undefined) s = GMT.fa[k] || k; if (kw) for (const x in kw) s = s.replace("{" + x + "}", kw[x]); return s; };
const gmH = (k, kw) => { const o = {}; for (const x in kw || {}) o[x] = "<bdi>" + h(kw[x]) + "</bdi>"; return h(gmT(k)).replace(/\{(\w+)\}/g, (m, x) => o[x] === undefined ? m : o[x]); };
/* every game: icon, line colour, tint of its tile, glow; ways: f = friends by link or code, b = bots fill the seats; s = colours of the seats (server: ludo 0-3, court = two teams, chess white / black) */
const GMG = {
 court: {i: "gm_cards", c: "#ffd166", b: "#f2b1342b", g: "#f2b13426", w: "fb", s: ["#ffd166", "#ff8f8f", "#ffd166", "#ff8f8f"]},
 quiz: {i: "gm_bulb", c: "#7ee2a8", b: "#2fbf712b", g: "#2fbf7122", w: ""},
 ludo: {i: "gm_dice", c: "#66dccd", b: "#1fb8a52b", g: "#1fb8a522", w: "fb", s: ["#ff6b78", "#3fd98a", "#ffd166", "#7d9dff"]},
 chess: {i: "gm_chess", c: "#a3bbff", b: "#4c7dff2e", g: "#4c7dff26", w: "f", s: ["#f4eeee", "#8b7f81"]},
 word: {i: "gm_word", c: "#ff9ecb", b: "#e14b9a2b", g: "#e14b9a22", w: ""},
 mafia: {i: "gm_mafia", c: "#c6aaff", b: "#7a4cff30", g: "#7a4cff26", w: "f", s: ["#c6aaff", "#c6aaff", "#c6aaff", "#c6aaff"], plus: 11}};
const GMD = {
 run: [{g: "chess", who: "امید", mine: 1, fen: "r4rk1/1pp3pp/p1nppnq1/4p3/3PP3/2P1RN1P/PP3PP1/RN1Q2K1 w - - 1 14", last: "Qg6"}],      /* fen and last move: what chess/state answers */
 often: ["court", "quiz"], best: 80, week: 126, rank: 3, group: "PULSAR", days: 5,
 top: [["نادیه", 214], ["امید", 171], ["Ershad", 126, 1], ["سلیم", 98], ["مریم", 64]]};
const GMB = [      /* from the question bank of old_games.js */
 [["پایتخت افغانستان کدام شهر است؟", "What is the capital of Afghanistan?"], [["کابل", "Kabul"], ["هرات", "Herat"], ["قندهار", "Kandahar"], ["مزار شریف", "Mazar-i-Sharif"]], 0],
 [["بلندترین کوه جهان کدام است؟", "What is the highest mountain in the world?"], [["کی‌2", "K2"], ["نوشاخ", "Noshaq"], ["اورست", "Everest"], ["مون‌بلان", "Mont Blanc"]], 2],
 [["نزدیک‌ترین سیاره به آفتاب کدام است؟", "Which planet is closest to the Sun?"], [["عطارد", "Mercury"], ["زهره", "Venus"], ["مریخ", "Mars"], ["زمین", "Earth"]], 0],
 [["منار جام در کدام ولایت است؟", "The Minaret of Jam is in which province?"], [["هرات", "Herat"], ["غور", "Ghor"], ["بلخ", "Balkh"], ["غزنی", "Ghazni"]], 1],
 [["بزرگ‌ترین اوقیانوس جهان کدام است؟", "What is the largest ocean in the world?"], [["اطلس", "Atlantic"], ["هند", "Indian"], ["آرام", "Pacific"], ["منجمد شمالی", "Arctic"]], 2],
 [["شاهنامه را کی نوشته است؟", "Who wrote the Shahnameh?"], [["حافظ", "Hafez"], ["فردوسی", "Ferdowsi"], ["سعدی", "Saadi"], ["جامی", "Jami"]], 1],
 [["تیزترین حیوان روی زمین کدام است؟", "What is the fastest land animal?"], [["شیر", "Lion"], ["آهو", "Gazelle"], ["یوز", "Cheetah"], ["اسپ", "Horse"]], 2],
 [["بند امیر در کدام ولایت است؟", "Band-e Amir is in which province?"], [["بامیان", "Bamyan"], ["پنجشیر", "Panjshir"], ["غور", "Ghor"], ["بدخشان", "Badakhshan"]], 0],
 [["کدام گاز را نباتات جذب می‌کنند؟", "Which gas do plants absorb?"], [["اکسیجن", "Oxygen"], ["نایتروجن", "Nitrogen"], ["کاربن‌دای‌اکساید", "Carbon dioxide"], ["هیلیوم", "Helium"]], 2],
 [["سرعت نور تقریباً چقدر است؟", "Roughly how fast is light?"], [["300 کیلومتر در ثانیه", "300 km/s"], ["300,000 کیلومتر در ثانیه", "300,000 km/s"], ["3,000 کیلومتر در ثانیه", "3,000 km/s"], ["30 کیلومتر در ثانیه", "30 km/s"]], 1]];
/* the running game is drawn as it stands now: the board from its fen, the last move lit */
const GMP = {p: "M8 2.400a2.600 2.600 0 011.500 4.700c.9.800 1.400 2.100 1.700 4H4.800c.3-1.900.8-3.200 1.700-4A2.600 2.600 0 018 2.400zM3.800 12h8.400v2.200H3.800z", r: "M3.700 2.400h2v1.600h1.200V2.400h2.200V4h1.200V2.400h2v3.500L11 7v4H5V7L3.700 5.900zM3.300 12h9.400v2.200H3.300z",
 n: "M6.200 1.600l1.500 1c3 .5 4.700 2.900 4.700 6 0 .9-.1 1.700-.3 2.500H5.300c.1-1.700 1-2.800 2.100-3.700-1.200.2-2 .6-2.700 1.300L2.900 7.400c.6-2 1.500-3.200 2.700-4zM3.500 12h9.400v2.200H3.500z", b: "M8 1.200a1.100 1.100 0 01.8 1.900c1.800 1 2.900 2.600 2.900 4.400 0 1.400-.6 2.600-1.600 3.600H5.900c-1-1-1.600-2.200-1.600-3.600 0-1.800 1.100-3.400 2.900-4.400A1.100 1.100 0 018 1.200zM3.600 12h8.800v2.200H3.600z",
 q: "M2.300 4.200l2.500 2.700L5.500 2.400 8 6.300l2.500-3.900.7 4.500 2.500-2.700-1.500 6.900H3.800zM3.400 12h9.200v2.200H3.400z", k: "M7.200 1h1.600v1.300h1.400v1.500H8.800v1.400c1.200-.8 4.300-.5 4.300 2.100 0 1.500-.9 2.800-1.800 3.800H4.700C3.800 10.100 2.900 8.800 2.900 7.300c0-2.600 3.100-2.900 4.300-2.100V3.800H5.800V2.300h1.400zM3.400 12h9.200v2.200H3.400z"};
function gmBoard(fen, last, flip) {
  const to = (String(last || "").match(/[a-h][1-8]/g) || []).pop(), at = (c, r) => ((flip ? 7 - c : c) * 16) + " " + ((flip ? 7 - r : r) * 16); let d = "", x = "", lit = "";
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) if ((r + c) % 2) d += "M" + at(c, r) + "h16v16h-16z";
  fen.split(" ")[0].split("/").forEach((row, r) => { let c = 0; for (const z of row) { if (z > "0" && z < "9") { c += +z; continue; } const on = to === "abcdefgh"[c] + (8 - r); if (on) lit = "M" + at(c, r) + "h16v16h-16z";
    x += '<g transform="translate(' + at(c, r) + ')"><path class="' + (z < "a" ? "w" : "b") + (on ? " gm-land" : "") + '" d="' + GMP[z.toLowerCase()] + '"/></g>'; c++; } });
  return '<svg class="gm-bd" viewBox="-7 -7 142 142" aria-hidden="true"><rect x="-7" y="-7" width="142" height="142" rx="16" fill="#5a121b"/><path fill="#e8a7a4" d="M0 0h128v128H0z"/><path fill="#a8323d" d="' + d + '"/>' + (lit ? '<path fill="#ffd166" d="' + lit + '"/>' : '') + x + '</svg>';
}
const gmV = k => ' style="--c:' + GMG[k].c + ';--b:' + GMG[k].b + ';--g:' + GMG[k].g + '"', gmI = k => '<div class="ic gm-ic">' + I(GMG[k].i) + '</div>';
function gmRunLine(z) { return gmH("with", {g: gmT(z.g), n: z.who}) + (z.fen ? ' · <span style="white-space:nowrap">' + h(gmT("move", {n: z.fen.split(" ").pop()})) + '</span>' : ''); }
function gmHome() {
  const D = GMD, all = ["court", "quiz", "ludo", "chess", "word", "mafia"], often = D.often.length ? D.often : ["quiz", "ludo"], run = [...D.run].sort((a, b) => b.mine - a.mine); let x = "";
  if (run.length) { const z = run[0];
    x += '<div class="hero gm-run" role="button" onclick="gmOpen()"><div class="tx"><b>' + (z.mine ? h(gmT("turn")) : gmH("wait", {n: z.who})) + '</b><p>' + gmRunLine(z) + '</p><span class="btn">' + h(gmT("go_on")) + '</span></div>' + (z.fen ? gmBoard(z.fen, z.last, z.black) : gmI(z.g)) + '</div>';
    if (run.length > 1) x += '<div class="card gm-more">' + run.slice(1).map(z => '<div class="row" role="button" onclick="gmOpen()"' + gmV(z.g) + '>' + gmI(z.g) + '<div class="lbl b">' + (z.mine ? h(gmT("turn")) : gmH("wait", {n: z.who})) + '<small>' + gmRunLine(z) + '</small></div><span class="chev">›</span></div>').join("") + '</div>'; }
  x += '<div class="h2">' + h(gmT(D.often.length ? "most" : "first")) + '</div><div class="gm-top">' + often.map(k => '<div class="gm-t" role="button" onclick="gmTap(\'' + k + '\')"' + gmV(k) + '>' + I(GMG[k].i) + gmI(k) + '<b>' + h(gmT(k)) + '</b><small>' + h(gmT("n_" + k)) + '</small></div>').join("") + '</div>';
  x += '<div class="h2">' + h(gmT("rest")) + '</div><div class="grid gm-r">' + all.filter(k => !often.includes(k)).map(k => '<div class="tile" role="button" onclick="gmTap(\'' + k + '\')"' + gmV(k) + '>' + gmI(k) + '<div><b>' + h(gmT(k)) + '</b><small>' + h(gmT("n_" + k)) + '</small></div></div>').join("") + '</div>';
  const left = Math.max(0, 7 - D.days);
  x += '<div class="h2">' + h(gmT("mine")) + '</div><div class="card gm-my" role="button" onclick="gmTop()"><div class="row"><div class="ic">' + I("crown") + '</div><div class="lbl b">' + h(gmT("week", {n: D.week})) + '<small>' + gmH("rank", {n: D.rank, g: D.group}) + '</small></div><span class="chev">›</span></div>' +
    '<div class="gm-st">' + [0, 1, 2, 3, 4, 5, 6].map(i => '<i' + (i < D.days ? ' class="on"' : '') + '></i>').join("") + '</div><div class="gm-sl"><span>' + h(gmT("streak", {n: D.days})) + '</span><span>' + h(left ? gmT("dbl", {n: left}) : gmT("dbl1")) + '</span></div></div>';
  return x;
}
function gmOpen() { haptic("medium"); toast(gmT("sample")); }
function gmTap(k) { if (k === "quiz") gmQuiz(); else gmSheet(k); }
function gmSheet(k) {
  haptic(); const g = GMG[k]; let x = "";
  if (g.s) x += '<div class="gm-seats">' + g.s.map((c, i) => '<div class="gm-s' + (i ? '" role="button" aria-label="' + h(gmT("o_fr")) + '" onclick="closeSheet();gmOpen()' : ' me') + '" style="--c:' + c + '"><i>' + (i ? I("plus") : h(ini(ME.name))) + '</i>' + h(gmT("s_" + k).split(",")[i]) + '</div>').join("") + (g.plus ? '<div class="gm-s" style="--c:#8b7f81;cursor:default"><i style="color:#cfc5c6">+' + g.plus + '</i></div>' : '') + '</div>';
  x += '<div class="gm-rule">' + h(gmT("r_" + k)) + '</div>';
  const o = (ic, a, b, hot) => '<div class="gm-o' + (hot ? " hot" : "") + '" role="button" onclick="closeSheet();gmOpen()"><div class="ic">' + I(ic) + '</div><div class="lbl">' + h(gmT(a)) + (b ? '<small>' + h(gmT(b)) + '</small>' : '') + '</div><span class="chev">›</span></div>';
  if (g.w.includes("f")) x += o("group", k === "chess" ? "o_fr1" : "o_fr", "o_fr_h", 1); if (g.w.includes("b")) x += o("bot", "o_bot", "o_bot_h"); if (!g.w) x += o("game", "o_solo", "", 1);
  if (g.w.includes("f")) x += '<div class="gm-code"><input class="sf" id="gmcode" inputmode="numeric" maxlength="5" autocomplete="off" aria-label="' + h(gmT("o_code")) + '" placeholder="' + h(gmT("o_code")) + '" oninput="gmCode(this)" onfocus="$(\'sheet\').classList.add(\'full\')"><button class="btn2" onclick="gmJoin()">' + h(gmT("o_in")) + '</button></div>';
  openSheet(gmT(k) + " · " + gmT("n_" + k), x);
}
function gmCode(e) { e.value = e.value.replace(/[۰-۹٠-٩]/g, z => z.charCodeAt(0) & 15).replace(/\D/g, ""); e.nextElementSibling.classList.toggle("on", e.value.length === 5); }
function gmJoin() { if (!/^\d{5}$/.test($("gmcode").value.trim())) { toast(gmT("bad")); return; } closeSheet(); gmOpen(); }
function gmTop() { haptic(); openSheet(gmT("top_t"), GMD.top.map((z, i) => '<div class="sr gm-lb' + (z[2] ? " me" : "") + '"><span class="n">' + (i + 1) + '</span>' + av({title: z[0]}) + '<div class="gt"><b dir="auto">' + h(z[0]) + '</b>' + (z[2] ? '<small>' + h(gmT("streak", {n: GMD.days})) + '</small>' : '') + '</div><span class="p">' + z[1] + '</span></div>').join("")); }
/* quiz: 10 questions, 10 points each (old_games.js); 20 seconds per question as in the quiz of the group (wgames.py). The edge of the question card is the clock */
const GMS = 20; let GMQ = null;
function gmQuiz(o) {
  haptic("medium"); gmStop(); GMQ = Object.assign({l: GMB.map(z => [Math.random(), z]).sort((a, b) => a[0] - b[0]).map(z => z[1]), i: 0, pts: 0, res: [], pick: null, left: GMS, iv: 0, nx: 0}, o);
  let e = $("gmp"); if (!e) { e = document.createElement("div"); e.id = "gmp"; e.className = "gm-play"; document.body.insertBefore(e, $("shade")); }
  document.documentElement.classList.add("inr"); tgBack(gmQuit); gmDraw();
}
function gmStop() { if (GMQ) { clearInterval(GMQ.iv); clearTimeout(GMQ.nx); GMQ = null; } }
function gmQuit() { haptic(); gmStop(); const e = $("gmp"); if (e) e.remove(); document.documentElement.classList.remove("inr"); tgBack(null); renderGames(); }
const gmHead = (sub, right) => '<div class="rhd"><div class="who"' + gmV("quiz") + '>' + gmI("quiz") + '<div class="gt"><b>' + h(gmT("quiz")) + '</b><small>' + h(sub) + '</small></div></div>' + right + '<div class="ib" role="button" aria-label="' + h(gmT("back")) + '" onclick="gmQuit()"><svg class="i" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></div></div>';
function gmDraw() {
  const q = GMQ, li = LANG === "en" ? 1 : 0, n = q.l.length; if (q.i >= n) return gmEnd();
  const z = q.l[q.i], done = q.pick !== null, good = done && q.pick === z[2], st = good ? "ok" : "no", mk = gmT("marks").split(",");
  let x = gmHead(gmT("q_n", {i: q.i + 1, n: n}), '<span class="gold gm-pts' + (good ? " gm-bump" : "") + '"><b>' + q.pts + '</b>' + h(gmT("pts")) + '</span>');
  x += '<div class="gm-seg" aria-hidden="true">' + q.l.map((_, i) => '<i class="' + (q.res[i] || (i === q.i ? "gm-now" : "")) + '"></i>').join("") + '</div>';
  x += '<div class="gm-mid"><div class="gm-q' + (q.left <= 5 ? " low" : "") + (done ? " end" : "") + '" id="gmq"' + gmV("quiz") + '><svg class="e" aria-hidden="true"></svg><span class="gm-n" role="timer">' + q.left + '</span><h2>' + h(z[0][li]) + '</h2></div>';
  x += z[1].map((a, k) => { const c = !done ? "" : k === z[2] ? "ok" : k === q.pick ? "no" : ""; return '<button class="gm-a ' + c + '"' + (done ? " disabled" : "") + ' onclick="gmPick(' + k + ')"><span class="m">' + (c ? I(c === "ok" ? "ok" : "close") : mk[k]) + '</span><span>' + h(a[li]) + '</span>' + (done && k === q.pick ? '<small>' + h(gmT("yours")) + '</small>' : '') + '</button>'; }).join("") + '</div>';
  x += done ? '<div class="gm-bar on ' + st + '" role="status"><div class="ic">' + I(good ? "ok" : "close") + '</div><div class="lbl">' + h(gmT(good ? "ok" : q.pick < 0 ? "late" : "no")) + '<small>' + (good ? h(gmT("ok_h")) : gmH("no_h", {a: z[1][z[2]][li]})) + '</small></div><button class="btn2" onclick="gmNext()">' + (q.hold ? '' : '<i></i>') + h(gmT("next")) + '</button></div>'
    : '<div class="gm-bar"><span class="best">' + h(gmT("best")) + ' <b>' + GMD.best + '</b></span></div>';
  $("gmp").innerHTML = x; gmEdge(); if (!done) gmClock();
}
/* the line starts at the number and goes once round the card; what is gone, is gone clockwise */
function gmEdge() {
  const c = $("gmq"), w = c.offsetWidth, H = c.offsetHeight, o = 1.5, r = 20.5, m = w / 2, a = "A" + r + " " + r + " 0 0 0 ", s = c.querySelector("svg.e");
  const d = "M" + m + " " + o + "H" + (o + r) + a + o + " " + (o + r) + "V" + (H - o - r) + a + (o + r) + " " + (H - o) + "H" + (w - o - r) + a + (w - o) + " " + (H - o - r) + "V" + (o + r) + a + (w - o - r) + " " + o + "H" + m;
  s.innerHTML = '<path class="t0" d="' + d + '"/><path class="t1" pathLength="100" stroke-dasharray="100 100" style="stroke-dashoffset:' + (100 - GMQ.left / GMS * 100) + '" d="' + d + '"/>';
}
function gmClock() {
  const q = GMQ, end = Date.now() + q.left * 1000, line = () => $("gmq").querySelector(".t1"); clearInterval(q.iv); requestAnimationFrame(() => requestAnimationFrame(() => { if (GMQ === q && q.pick === null) line().style.strokeDashoffset = 100 - (q.left - 1) / GMS * 100; }));
  q.iv = setInterval(() => { const l = Math.max(0, Math.ceil((end - Date.now()) / 1000)); if (l === q.left) return; q.left = l; if (!l) { gmPick(-1); return; } $("gmq").querySelector(".gm-n").textContent = l; line().style.strokeDashoffset = 100 - (l - 1) / GMS * 100; if (l === 5) { $("gmq").classList.add("low"); haptic(); } }, 200);
}
function gmPick(k) {
  const q = GMQ; if (!q || q.pick !== null) return; clearInterval(q.iv); q.pick = k; const good = k === q.l[q.i][2]; q.res[q.i] = good ? "ok" : "no"; if (good) q.pts += 10;
  try { TG.HapticFeedback.notificationOccurred(good ? "success" : "error"); } catch (e) {} gmDraw(); if (!q.hold) q.nx = setTimeout(gmNext, 3000);
}
function gmNext() { const q = GMQ; if (!q || q.pick === null) return; clearTimeout(q.nx); q.i++; q.pick = null; q.left = GMS; gmDraw(); }
function gmEnd() {
  const q = GMQ, r = q.res.filter(z => z === "ok").length;
  $("gmp").innerHTML = gmHead(gmT("end"), "") + '<div class="gm-seg" aria-hidden="true">' + q.res.map(z => '<i class="' + z + '"></i>').join("") + '</div><div class="gm-mid"><div class="hero gm-end"><div class="big">' + q.pts + '</div><p>' + h(gmT("pts")) + ' · ' + h(gmT("end_h", {r: r, n: q.l.length})) + '</p></div></div><div class="gm-bar on"><span class="best" style="text-align:start">' + h(gmT("best")) + ' <b>' + Math.max(GMD.best, q.pts) + '</b></span><button class="btn2" onclick="gmQuiz()">' + h(gmT("again")) + '</button></div>';
}
'''

OLD = """'<div class="card"><div class="row"><div class="ic">' + I("game") + '</div><div class="lbl">' + h(T("games")) + '</div><span class="btn2" onclick="oldApp(\\'arena\\')">' + h(T("open_games")) + '</span></div></div>';"""


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if "WK_GAMES_V1" in s:
        print("GAMES_OK already"); return 0
    end, fn, body = "</style></head><body>", "function renderGames() {\n", '  $("s-games").innerHTML = ' + OLD
    for name, k in (("end of the styles", end), ("renderGames()", fn), ("what renderGames() shows", body)):
        if s.count(k) != 1:
            print("GAMES_FAIL %s: %s found %d times" % (os.path.basename(src), name, s.count(k))); return 1
    s = s.replace(end, CSS.lstrip("\n") + end).replace(body, '  $("s-games").innerHTML = gmHome();').replace(fn, JS.lstrip("\n") + fn)
    open(dst + ".new", "w", encoding="utf-8").write(s); os.replace(dst + ".new", dst)
    print("GAMES_OK"); return 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or os.path.realpath(sys.argv[1]) == os.path.realpath(sys.argv[2]):
        print("Usage: patch_games.py SRC DST (two different files)"); raise SystemExit(2)
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
