"""Design sample: the voice call inside the red app (mini.html). Adds one <style> and one <script> before </body>; nothing else in the page changes.
Usage: patch_call.py SRC DST -> CALL_OK / CALL_FAIL
In the page: drawCall(state), made-up data only (no microphone, no WebRTC, no server).
  state = {view: 'live' | 'small' | 'join' | 'mic' | 'full', group: 'PULSAR', t: seconds, tap: false, still: false,
           me: {uid, name, muted, lvl}, people: [{uid, name, pic, muted, conn: 'ok' | 'wait' | 'fail', lvl: 0..1}]}      people = the others, in the order they came
  Later: vcHandle -> drawCall(state), vcLevels -> clLevel(uid, 0..1)."""
import sys

CSS = r"""
.cl-root{position:fixed;inset:0;z-index:20;display:flex;flex-direction:column;overflow:hidden;overscroll-behavior:none;touch-action:manipulation;-webkit-user-select:none;user-select:none;background:radial-gradient(130% 55% at 50% -8%,#3a0f15 0%,#130b0d 48%,#0c090a 100%);transform-origin:50% 84px;transition:transform .26s cubic-bezier(.32,.72,0,1),opacity .2s,visibility 0s}
.cl-root.cl-hid{transform:scale(.94) translateY(-10px);opacity:0;visibility:hidden;pointer-events:none;transition:transform .2s cubic-bezier(.32,.72,0,1),opacity .16s,visibility 0s .2s}
.cl-root button,.cl-bar button{font:inherit;color:inherit;border:0;background:none;cursor:pointer;-webkit-appearance:none;appearance:none}
.cl-root :focus-visible,.cl-bar:focus-visible,.cl-bar :focus-visible{outline:2px solid #ffd166;outline-offset:2px}
/* head: the same line as in the chat; the clock stands where the phone button was */
.cl-tm{display:flex;align-items:center;gap:7px;height:38px;padding:0 12px;border-radius:12px;background:#2fbf7124;color:#7ee2a8;font-size:13.5px;font-weight:700;font-variant-numeric:tabular-nums;direction:ltr;flex:none}
.cl-tm i{width:7px;height:7px;border-radius:50%;background:#2fbf71;box-shadow:0 0 8px #2fbf71}
.cl-root .rhd .ib{width:38px;height:38px;position:relative}.cl-root .rhd .ib::after{content:"";position:absolute;inset:-5px}
#call .rhd{position:relative;z-index:4}
/* stage */
.cl-stage{flex:1;min-height:0;position:relative;display:flex;flex-direction:column}
.cl-ppl{flex:1 0 auto;position:relative;z-index:2;display:flex;flex-wrap:wrap;justify-content:center;align-content:center;padding:15px 14px 4px;row-gap:clamp(10px,2.7vh,26px)}
.cl-stage::after{content:"";position:absolute;left:0;right:0;bottom:0;height:min(74%,470px);background:radial-gradient(78% 92% at 50% 100%,#e3323f52 0%,#b3243238 34%,#6e18222b 62%,#6e182200 100%);pointer-events:none}
.cl-cv{flex:0 1 var(--m,clamp(104px,28vh,240px));min-height:44px;width:100%;display:block;position:relative;z-index:1}
.cl-one{--m:clamp(110px,34vh,292px)}
.cl-p{--a:clamp(58px,10.6vh,92px);width:50%;min-width:0;padding:0 6px;display:flex;flex-direction:column;align-items:center;text-align:center}
.cl-n3 .cl-p{--a:clamp(54px,9.2vh,78px);width:33.33%;padding:0 4px}
.cl-n1 .cl-p{--a:clamp(92px,15.4vh,130px);width:100%}
.cl-av{position:relative;width:var(--a);height:var(--a);margin-bottom:clamp(7px,1.4vh,12px)}
.cl-av .av{width:100%;height:100%;font-size:calc(var(--a)*.4);transition:box-shadow .18s,opacity .18s}
.cl-av::before{content:"";position:absolute;inset:-62%;border-radius:50%;background:radial-gradient(closest-side,rgb(var(--c)/.5),rgb(var(--c)/.16) 55%,rgb(var(--c)/0));opacity:0;transition:opacity .25s;pointer-events:none}
.cl-p b,.cl-p small{position:relative;z-index:1}.cl-p b{display:block;max-width:100%;font-size:14.5px;line-height:1.45;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cl-p small{display:block;font-size:12px;line-height:1.5;color:#b5a9ab;white-space:nowrap}
.cl-n3 .cl-p b{font-size:13.5px}.cl-n3 .cl-p small{font-size:11.5px}
.cl-n1 .cl-p b{font-size:22px;line-height:1.4;white-space:normal;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow-wrap:anywhere;padding:0 12px}.cl-n1 .cl-p small{font-size:14px;margin-top:2px}
.cl-sp .cl-av::before{opacity:1}.cl-sp .av{box-shadow:0 0 0 3px #130b0d,0 0 0 5.5px var(--n)}.cl-sp small{color:var(--n);font-weight:700}
.cl-co .av,.cl-fl .av{opacity:.42}.cl-co small{color:#ffd166}.cl-fl small{color:#ff9a9a}
.cl-co .cl-av::after{content:"";position:absolute;inset:-5px;border-radius:50%;border:2px dashed #ffd166a8;animation:cl-t 7s linear infinite}@keyframes cl-t{to{transform:rotate(1turn)}}
.cl-bd{position:absolute;left:-3px;bottom:-3px;width:28px;height:28px;border-radius:50%;background:#2b1d20;border:2.5px solid #130b0d;display:grid;place-items:center;color:#ffd166}.cl-bd svg{width:14px;height:14px;stroke-width:2.1}
[dir=ltr] .cl-bd{left:auto;right:-3px}
/* alone, no microphone, full */
.cl-root .cl-big{color:var(--red2)}.cl-root .cl-big.cl-am{color:#ffd166}
.cl-big{width:var(--a);height:var(--a);border-radius:50%;display:grid;place-items:center;color:var(--red2);background:#e3323f14;border:1.5px dashed #ffffff4d!important}.cl-big svg{width:36%;height:36%}
.cl-big.cl-am{color:#ffd166;background:#f2b1341f;border:1px solid #f2b13457!important}
.cl-p p{font-size:13.5px;line-height:1.7;color:#cfc5c6;max-width:300px;margin-top:3px}
.cl-steps{width:100%;max-width:360px;margin:14px auto 0;background:linear-gradient(180deg,#1b1416,#140f11);border:1px solid var(--line);border-radius:18px;padding:3px 14px;text-align:start}
.cl-steps div{display:flex;align-items:center;gap:11px;min-height:48px;font-size:14px}.cl-steps div+div{border-top:1px solid var(--line)}.cl-steps span{flex:1;min-width:0}.cl-steps svg.i{width:18px;height:18px;color:#b5a9ab;flex:none}.cl-steps .tg.on{background:#2fbf71;pointer-events:none}
.cl-tap{align-self:center;position:relative;z-index:3;margin:0 14px 10px;display:flex;align-items:center;gap:8px;min-height:44px;border-radius:13px;background:#2b1d20!important;border:1px solid #ffffff24!important;padding:0 15px!important;font-size:13.5px!important;font-weight:700!important}.cl-tap svg{width:18px;height:18px;color:#7ee2a8}
/* the lower part: my microphone, then the three buttons */
.cl-dk{flex:none;position:relative;z-index:3;display:flex;flex-direction:column;gap:10px;padding:12px 14px calc(4px + max(10px,env(safe-area-inset-bottom,0px),var(--tg-safe-area-inset-bottom,0px)));background:#120b0d;border-top:1px solid #ffffff12}
.cl-mic{position:relative;overflow:hidden;display:flex;align-items:center;gap:11px;width:100%;min-height:58px;padding:7px 12px!important;border-radius:16px;text-align:start;background:#2fbf711f!important;border:1px solid #2fbf7147!important;transition:background .18s,border-color .18s}
.cl-mic>*{position:relative}.cl-mic canvas{position:absolute;left:0;bottom:0;width:100%;height:100%;opacity:.5}
.cl-mi{width:40px;height:40px;border-radius:13px;display:grid;place-items:center;flex:none;background:#2fbf71;color:#06281a}.cl-mi svg{width:21px;height:21px;stroke-width:2}
.cl-mic .gt b{font-size:14.5px;line-height:1.5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cl-mic .gt small{display:block;font-size:12px;line-height:1.5;color:#a8efc7;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cl-mic .tg{pointer-events:none}.cl-mic .tg.on{background:#2fbf71}
.cl-mic.cl-off{background:#f2b1341f!important;border-color:#f2b13457!important}.cl-off .cl-mi{background:#ffd166;color:#33230a}.cl-mic.cl-off .gt small{color:#ffd166}
.cl-mic.cl-tk{border-color:#ffd166!important}
.cl-acts{display:flex;gap:9px}.cl-b{flex:1;min-width:0;display:flex;align-items:center;justify-content:center;gap:7px;min-height:48px;border-radius:14px;background:#ffffff12!important;font-size:13.5px!important;font-weight:700!important;white-space:nowrap;padding:0 6px!important}.cl-b svg{width:19px;height:19px;flex:none;color:#e9dcdd}
.cl-b.cl-r{background:linear-gradient(150deg,#d42f3c,#97202b)!important;color:#fff!important;margin-inline-start:9px}.cl-b.cl-r svg{color:#fff}.cl-b.cl-w{flex:1.5}
.cl-mic:active,.cl-b:active,.cl-tap:active,.cl-big:active,.cl-root .ib:active{opacity:.7}
/* the call made small: a green bar in the chat, where the strip with «join» stood */
#room.cl-in #rlive,#room.cl-in .rhd .ib.g{display:none}
.cl-bar{position:relative;overflow:hidden;flex:none;display:flex;align-items:center;gap:9px;margin:8px 12px 0;min-height:50px;padding:3px 12px;border-radius:13px;background:linear-gradient(100deg,#17693f,#0d4529);border:1px solid #2fbf7170;color:#fff;cursor:pointer;-webkit-user-select:none;user-select:none}
.cl-bar>*{position:relative}.cl-bar canvas{position:absolute;left:0;bottom:0;width:100%;height:100%;opacity:.55}
.cl-bar>svg.i{width:17px;height:17px;color:#a8efc7;flex:none}.cl-bar .gt b{font-size:13px;line-height:1.5;font-variant-numeric:tabular-nums}.cl-bar .gt small{display:block;font-size:12px;line-height:1.5;color:#d3f7e2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cl-bm{width:44px;height:44px;display:grid;place-items:center;flex:none;margin:0 -2px}.cl-bm span{width:36px;height:36px;border-radius:12px;display:grid;place-items:center;background:#ffffff26}.cl-bm svg{width:19px;height:19px;stroke-width:2}.cl-bm.cl-off span{background:#ffd166;color:#33230a}
.cl-bar .chev{color:#d3f7e2}.cl-bar:active{opacity:.85}
.room.low .cl-bar{min-height:44px;margin-top:5px;padding-top:0;padding-bottom:0}.room.tiny .cl-bar{display:none}
@media (max-width:350px){.cl-b{font-size:12.5px!important;gap:5px}.cl-b svg{width:18px;height:18px}.cl-acts{gap:7px}.cl-b.cl-r{margin-inline-start:5px}}
@media (max-height:520px){.cl-mic{min-height:50px}.cl-b{min-height:44px}.cl-dk{gap:8px;padding-top:8px}}
@media (prefers-reduced-motion:reduce){.cl-co .cl-av::after{animation:none}.cl-root,.cl-root *{transition:none!important}}
"""

JS = r"""
/* ---- voice call: design sample. Every voice is a mountain: it rises under the person who speaks, in the colour of this person ---- */
(() => {
  Object.assign(ICONS, {
    mic: '<rect x="9" y="2.500" width="6" height="12" rx="3"/><path d="M5 11.500a7 7 0 0014 0M12 18.500V22"/>',
    micoff: '<path d="M9.300 4.200A3 3 0 0115 5.500V9M9 9.500v2a3 3 0 004.900 2.300M5 11.500a7 7 0 0011.600 5.300M19 11.500c0 .8-.1 1.500-.4 2.200M12 18.500V22M3 3l18 18"/>',
    hang: '<g transform="rotate(135 12 12)">' + ICONS.phone + '</g>',
    uplus: '<circle cx="10" cy="8" r="4"/><path d="M2.500 20.500a7.500 7.500 0 0115 0M19 8v6M16 11h6"/>',
    cog: '<circle cx="12" cy="12" r="3"/><path d="M' + [0, 45, 90, 135, 180, 225, 270, 315].map(a => [[-15, 7], [-9, 9.600], [9, 9.600], [15, 7]].map(([o, q]) => (12 + q * Math.sin((a + o) * Math.PI / 180)).toFixed(2) + " " + (12 - q * Math.cos((a + o) * Math.PI / 180)).toFixed(2)).join("L")).join("L") + 'z"/>'
  });
  const TX = {
    fa: {t: "تماس صوتی", n: "{n} نفر", sp: "حرف می‌زند", spb: "حرف می‌زند", li: "می‌شنود", mu: "میکروفون خاموش", co: "وصل می‌شود…", fl: "وصل نشد", on: "میکروفون تو روشن است", onh: "دیگران صدایت را می‌شنوند", on1: "{n} صدایت را می‌شنود", off: "میکروفون تو خاموش است", offh: "کسی صدایت را نمی‌شنود", off1: "{n} صدایت را نمی‌شنود", tkh: "حرف می‌زنی، ولی کسی نمی‌شنود", chat: "چت", inv: "دعوت", end: "قطع", out: "بیرون شدن", alone: "فعلاً تنها هستی", aloneh: "یکی از اعضای چت را به تماس دعوت کن", solo: "هنوز کسی وصل نیست", mic: "اجازهٔ میکروفون داده نشد", mich: "برای تماس، میکروفون را برای Telegram روشن کن", s1: "«تنظیمات» آیفون را باز کن", s1a: "«تنظیمات» گوشی را باز کن", s2: "در لیست، Telegram را بزن", s3: "«میکروفون» را روشن کن", again: "دوباره امتحان کن", back: "برگشت به چت", full: "تماس پر است", fullh: "{n} نفر داخل هستند و جای خالی نیست. کمی بعد دوباره امتحان کن.", join: "وصل می‌شوی…", tap: "برای شنیدن صدا یک بار بزن", quiet: "{n} نفر در تماس", bar: "در تماس"},
    ps: {t: "غږیز زنګ", n: "{n} کسان", sp: "خبرې کوي", spb: "خبرې کوي", li: "اوري", mu: "مایک بند", co: "نښلېږي…", fl: "ونه نښلېد", on: "ستا مایک روښانه دی", onh: "نور ستا غږ اوري", on1: "{n} ستا غږ اوري", off: "ستا مایک بند دی", offh: "هېڅوک ستا غږ نه اوري", off1: "{n} ستا غږ نه اوري", tkh: "خبرې کوې، خو څوک یې نه اوري", chat: "چټ", inv: "بلنه", end: "بندول", out: "وتل", alone: "اوس یوازې یې", aloneh: "د چټ یو غړی زنګ ته راوبله", solo: "لا څوک نه دی نښلېدلی", mic: "مایکروفون اجازه نه لري", mich: "د زنګ لپاره مایکروفون د Telegram لپاره روښانه کړه", s1: "د آیفون تنظیمات پرانیزه", s1a: "د موبایل تنظیمات پرانیزه", s2: "په لېست کې Telegram ټک کړه", s3: "مایکروفون روښانه کړه", again: "بیا هڅه وکړه", back: "چټ ته ستنېدل", full: "زنګ ډک دی", fullh: "{n} کسان دننه دي. لږ وروسته بیا هڅه وکړه.", join: "نښلېږې…", tap: "د غږ لپاره یو ځل ټک وکړه", quiet: "{n} کسان په زنګ کې", bar: "په زنګ کې"},
    en: {t: "Voice call", n: "{n} people", sp: "Speaking", spb: "is speaking", li: "Listening", mu: "Mic off", co: "Connecting…", fl: "Not connected", on: "Your mic is on", onh: "The others can hear you", on1: "{n} can hear you", off: "Your mic is off", offh: "Nobody can hear you", off1: "{n} cannot hear you", tkh: "Nobody hears you speaking", chat: "Chat", inv: "Invite", end: "Hang up", out: "Leave", alone: "You are alone for now", aloneh: "Invite a member of the chat to the call", solo: "Nobody is connected yet", mic: "The microphone is not allowed", mich: "For calls, turn on the microphone for Telegram", s1: "Open the iPhone Settings", s1a: "Open the phone settings", s2: "Tap Telegram in the list", s3: "Turn on Microphone", again: "Try again", back: "Back to chat", full: "The call is full", fullh: "{n} people are in and there is no free place. Try again a little later.", join: "Connecting…", tap: "Tap once to hear the sound", quiet: "{n} people in the call", bar: "In a call"}
  };
  const c = (k, kw) => { let s = (TX[LANG] || TX.fa)[k]; if (kw) for (const x in kw) s = s.replace("{" + x + "}", kw[x]); return LANG === "en" ? s.replace(/^1 people/, "1 person") : s; };
  const CALM = matchMedia("(prefers-reduced-motion:reduce)"), LOUD = .06, tint = u => NCOL[Math.abs(u) % 6], rgb = u => HUE[Math.abs(u) % 6];
  const clock = s => (s >= 3600 ? Math.floor(s / 3600) + ":" + String(Math.floor(s / 60) % 60).padStart(2, "0") : String(Math.floor(s / 60)).padStart(2, "0")) + ":" + String(Math.floor(s) % 60).padStart(2, "0");
  let S = null, V = {}, RAF = 0, T0 = 0, last = 0, tick = 0;
  /* -- the mountains -- */
  const PK = [[-1, 0], [-.88, .17], [-.78, .1], [-.63, .37], [-.53, .25], [-.38, .6], [-.28, .45], [-.17, .68], [0, 1], [.12, .63], [.22, .76], [.36, .36], [.5, .52], [.62, .24], [.76, .33], [.88, .1], [1, 0]];
  const mix = (a, b, k) => a.map((v, i) => Math.round(v + (b[i] - v) * k)), col = (a, o) => "rgba(" + a.join(",") + "," + o + ")", at = (p, q, k) => [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k];
  function shape(g, p, fill) { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); g.fillStyle = fill; g.fill(); }
  /* o: x = summit (0..1), w = half width (0..1 of W), a = height 0..1, c = colour, al = opacity, snow, line, t = time, wob = how much single peaks move */
  function hill(g, W, H, o) {
    const p = PK.map(([x, y], i) => [(o.x + x * o.w) * W, H - H * o.a * y * (1 - (o.wob || 0) * (y === 1 ? .22 : 1) * (.5 + .5 * Math.sin(o.t * (2.1 + (i * 7 % 5) * .55) + i * 1.9)))]), top = Math.min(...p.map(q => q[1]));
    const f = g.createLinearGradient(0, top, 0, H); f.addColorStop(0, col(mix(o.c, [255, 255, 255], o.hi === 0 ? 0 : .14), o.al)); f.addColorStop(.5, col(mix(o.c, [18, 11, 13], .42), o.al)); f.addColorStop(1, col(mix(o.c, [18, 11, 13], .9), o.al)); shape(g, p, f);
    for (let i = 1; i < p.length - 1; i++) {
      const q = p[i], l = p[i - 1], r = p[i + 1]; if (q[1] >= l[1] || q[1] >= r[1]) continue; const d = r[0] - q[0], hh = H - q[1];
      shape(g, [q, r, [r[0] - d * .3, r[1] + (H - r[1]) * .45], [r[0] - d * .12, H], [q[0] + d * .02, H], [q[0] + d * .2, q[1] + hh * .62], [q[0] - d * .14, q[1] + hh * .33]], "rgba(8,3,5," + (o.sh || .32) * o.al + ")");
      if (o.snow && PK[i][1] > .5) { const k = PK[i][1] > .9 ? .42 : .36, L = at(q, l, k), R = at(q, r, k), y = Math.max(L[1], R[1]), u = y - q[1];
        shape(g, [q, L, at(L, [q[0], y], .4).map((v, j) => j ? v - u * .2 : v), [q[0] - d * .06, y + u * .16], [q[0] + d * .02, q[1] + u * .55]], "rgba(255,250,249," + .92 * o.snow + ")");
        shape(g, [q, [q[0] + d * .02, q[1] + u * .55], [q[0] - d * .06, y + u * .16], at([q[0], y], R, .5).map((v, j) => j ? v - u * .22 : v), R], "rgba(255,240,238," + .52 * o.snow + ")"); }
    }
    if (o.line) { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.lineWidth = 1.6; g.lineJoin = "round"; g.strokeStyle = o.line; g.stroke(); }
  }
  function sheetOf(e) { if (!e) return null; const W = e.clientWidth, H = e.clientHeight, d = Math.min(3, devicePixelRatio || 1); if (!W || !H) return null; if (e.width !== Math.round(W * d) || e.height !== Math.round(H * d)) { e.width = Math.round(W * d); e.height = Math.round(H * d); } const g = e.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H); return [g, W, H]; }
  const rest = [92, 28, 38], rest2 = [66, 22, 30];
  function paint(t) {
    if (!S) return; const alive = Object.keys(V).map(u => V[u]).sort((a, b) => a.v - b.v), others = alive.filter(q => q.u !== S.me.uid), mine = V[S.me.uid];
    let k = sheetOf($("clcv")); if (k) {
      const [g, W, H] = k, one = S.people.length < 2, box = $("clcv").getBoundingClientRect();
      hill(g, W, H, {x: .2, w: .95, a: .54, c: rest2, al: 1, t: 0, hi: 0, sh: .4}); hill(g, W, H, {x: .84, w: .8, a: .44, c: rest, al: .9, t: 0, hi: 0, sh: .4});
      for (const q of others) { if (q.v < .02) continue; const e = document.querySelector('#clppl [data-u="' + q.u + '"]'); if (!e) continue; const r = e.getBoundingClientRect(), x = (r.left + r.width / 2 - box.left) / (box.width || 1);
        hill(g, W, H, {x: x, w: one ? .66 : .5, a: .1 + .86 * q.v, c: rgb(q.u), al: Math.min(1, q.v * 4), snow: Math.min(1, q.v * 2.4), t: t, wob: CALM.matches ? 0 : .34, line: col(mix(rgb(q.u), [255, 255, 255], .55), .55 * Math.min(1, q.v * 3))}); }
      hill(g, W, H, {x: .5, w: 1.1, a: .13, c: [30, 14, 18], al: 1, t: 0, hi: 0}); const f = g.createLinearGradient(0, H * .7, 0, H); f.addColorStop(0, "rgba(18,11,13,0)"); f.addColorStop(1, "rgba(18,11,13,.95)"); g.fillStyle = f; g.fillRect(0, H * .7, W, H * .3);
    }
    if ((k = sheetOf($("clme")))) { const [g, W, H] = k, v = mine && !S.me.muted ? mine.v : 0; if (v > .02) hill(g, W, H, {x: .36, w: .62, a: .9 * v, c: [47, 191, 113], al: .8, t: t, wob: .4}); }
    if ((k = sheetOf($("clbv")))) { const [g, W, H] = k, v = alive.length ? alive[alive.length - 1].v : 0; if (v > .02) hill(g, W, H, {x: .42, w: .6, a: .95 * v, c: [58, 214, 129], al: .8, t: t, wob: .4}); }
  }
  const goal = p => p.muted || p.conn && p.conn !== "ok" ? 0 : p.lvl || 0;
  function step(now) {
    RAF = 0; if (!S || document.hidden) return; if (now - last < 30) { RAF = requestAnimationFrame(step); return; }
    const dt = Math.min(.1, (now - last) / 1000); last = now; let move = false;
    for (const p of [S.me, ...S.people]) { const q = V[p.uid] || (V[p.uid] = {u: p.uid, v: 0}), z = goal(p), w = z && !CALM.matches ? z * (.8 + .2 * Math.sin(now / 190 + p.uid) * Math.sin(now / 610)) : z; q.v = CALM.matches ? w : q.v + (w - q.v) * Math.min(1, dt * (w > q.v ? 11 : 5)); if (q.v < .004 && !z) q.v = 0; if (q.v) move = true; }
    paint((now - T0) / 1000); if (move && !CALM.matches) RAF = requestAnimationFrame(step);      /* nobody speaks: nothing runs */
  }
  const wake = () => { if (!RAF && S && !S.still) { last = performance.now() - 40; RAF = requestAnimationFrame(step); } };
  /* -- the parts of the screen -- */
  const how = p => p.conn === "wait" ? "co" : p.conn === "fail" ? "fl" : p.muted ? "mu" : (p.lvl || 0) > LOUD ? "sp" : "li";
  const person = p => { const s = how(p); return '<div class="cl-p cl-' + s + '" data-u="' + p.uid + '" style="--c:' + rgb(p.uid).join(" ") + ';--n:' + tint(p.uid) + '"><div class="cl-av">' + uav(p) + (s === "mu" ? '<span class="cl-bd">' + I("micoff") + '</span>' : '') + '</div><b dir="auto">' + h(p.name) + '</b><small>' + h(c(s)) + '</small></div>'; };
  const btn = (f, i, t, k) => '<button type="button" class="cl-b' + (k ? " " + k : "") + '" onclick="' + f + '">' + (i ? I(i) : "") + '<span>' + h(t) + '</span></button>';
  const chevB = '<svg class="i" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>';
  const hint = (talk, off) => { const o = S.view === "join" ? [] : S.people.filter(p => !p.conn || p.conn === "ok"); return h(talk ? c("tkh") : !o.length ? c("solo") : S.people.length > 1 ? c(off ? "offh" : "onh") : c(off ? "off1" : "on1", {n: "\u2068" + cut(String(o[0].name).trim().split(/\s+/)[0], 13) + "\u2069"})); };
  function micBar() { const m = S.me, off = m.muted, talk = off && S.talk; return '<button type="button" class="cl-mic' + (off ? " cl-off" : "") + (talk ? " cl-tk" : "") + '" role="switch" aria-checked="' + !off + '" onclick="clMic()"><canvas id="clme"></canvas><span class="cl-mi">' + I(off ? "micoff" : "mic") + '</span><span class="gt"><b>' + h(c(off ? "off" : "on")) + '</b><small>' + hint(talk, off) + '</small></span><span class="tg' + (off ? "" : " on") + '"></span></button>'; }
  function drawCall(st) {
    if (st) { S = Object.assign({view: "live", t: 0, group: "", people: [], me: {uid: UID0, name: "", muted: true}}, st); S.at = Date.now() - S.t * 1000; if (!T0) T0 = performance.now(); }
    let e = $("call"); if (!S) { if (e) e.classList.add("cl-hid"); smallBar(); return; }
    if (!e) { e = document.createElement("div"); e.id = "call"; e.className = "cl-root cl-hid"; e.setAttribute("role", "dialog"); e.innerHTML = '<div class="rhd" id="clhd"></div><div class="cl-stage" id="clst"><div class="cl-ppl" id="clppl"></div><div id="cltap" style="display:contents"></div><canvas class="cl-cv" id="clcv"></canvas></div><div class="cl-dk" id="cldk"></div>'; document.body.appendChild(e); e.offsetWidth; if (window.ResizeObserver) new ResizeObserver(() => S && (S.still ? paint(S.still) : (paint((performance.now() - T0) / 1000), wake()))).observe($("clst")); }
    const n = S.people.length, note = S.view === "mic" || S.view === "full", all = n + (note ? 0 : 1);
    paintTo($("clhd"), '<div class="gt"><b>' + h(c("t")) + '</b><small>' + h(c(note ? "quiet" : "n", {n: all}) + (S.group ? " · " + S.group : "")) + '</small></div>' + (S.view === "live" || S.view === "small" ? '<div class="cl-tm"><i></i><span class="clt">' + clock((Date.now() - S.at) / 1000) + '</span></div>' : '') + '<div class="ib" role="button" tabindex="0" aria-label="' + h(c("back")) + '" onclick="' + (note ? "clOut()" : "clSmall()") + '">' + chevB + '</div>');
    const ios = !/^android/.test((TG && TG.platform) || "ios"), b = $("clppl"), cols = note || n < 2 ? 1 : n < 5 ? 2 : 3; b.className = "cl-ppl cl-n" + cols; $("clst").classList.toggle("cl-one", cols === 1 && !note);
    paintTo(b, note ? '<div class="cl-p"><div class="cl-av"><div class="cl-big cl-am">' + I(S.view === "mic" ? "micoff" : "group") + '</div></div><b>' + h(c(S.view)) + '</b><p>' + h(c(S.view + "h", {n: n})) + '</p>' + (S.view === "mic" ? '<div class="cl-steps">' + [["s1" + (ios ? "" : "a"), I("cog")], ["s2", I("send2")], ["s3", '<i class="tg on"></i>']].map((x, i) => '<div><i class="stp" style="font-style:normal">' + (i + 1) + '</i><span>' + h(c(x[0])) + '</span>' + x[1] + '</div>').join("") + '</div>' : '') + '</div>'
      : !n ? '<div class="cl-p"><div class="cl-av"><button type="button" class="cl-big" aria-label="' + h(c("inv")) + '" onclick="clInvite()">' + I("uplus") + '</button></div><b>' + h(c("alone")) + '</b><p>' + h(c("aloneh")) + '</p></div>'
      : S.people.map(p => S.view === "join" ? person(Object.assign({}, p, {conn: "wait"})) : person(p)).join(""));
    paintTo($("cltap"), S.tap ? '<button type="button" class="cl-tap" onclick="clSound()">' + I("unmute") + '<span>' + h(c("tap")) + '</span></button>' : '');
    paintTo($("cldk"), note ? '<div class="cl-acts">' + btn("clRetry()", "refresh", c("again"), "cl-r cl-w").replace("cl-r cl-w", 'cl-r cl-w" style="margin:0') + btn("clOut()", "chat", c("back")) + '</div>' : micBar() + '<div class="cl-acts">' + btn("clSmall()", "chat", c("chat")) + btn("clInvite()", "uplus", c("inv")) + btn("clLeave()", "hang", c(n > 1 ? "out" : "end"), "cl-r") + '</div>');
    e.classList.toggle("cl-hid", S.view === "small"); smallBar(); stay(!note);
    if (S.still) { for (const p of [S.me, ...S.people]) V[p.uid] = {u: p.uid, v: goal(p)}; paint(S.still); } else wake();
    clearInterval(tick); if (S.view === "live" || S.view === "small") tick = setInterval(() => { const v = clock((Date.now() - S.at) / 1000); for (const x of document.querySelectorAll(".clt")) if (x.textContent !== v) x.textContent = v; }, 500);
  }
  /* the green bar in the open chat */
  function smallBar() {
    const r = $("room"), on = !!S && S.view === "small" && !!$("rlive"); r.classList.toggle("cl-in", on); let e = $("clbar"); if (!on) { if (e) e.remove(); return; }
    if (!e) { e = document.createElement("div"); e.id = "clbar"; e.className = "cl-bar"; e.setAttribute("role", "button"); e.tabIndex = 0; e.onclick = () => clBig(); $("rlive").after(e); }
    const s = S.people.filter(p => how(p) === "sp").sort((a, b) => b.lvl - a.lvl)[0], off = S.me.muted; e.setAttribute("aria-label", c("t"));
    paintTo(e, '<canvas id="clbv"></canvas>' + I("phone") + '<div class="gt"><b>' + h(c("bar")) + ' · <span class="clt">' + clock((Date.now() - S.at) / 1000) + '</span></b><small>' + (s ? '<bdi>' + h(cut(s.name, 22)) + '</bdi> ' + h(c("spb")) : h(c("quiet", {n: S.people.length + 1}))) + '</small></div><button type="button" class="cl-bm' + (off ? " cl-off" : "") + '" role="switch" aria-checked="' + !off + '" aria-label="' + h(c(off ? "off" : "on")) + '" onclick="event.stopPropagation();clMic()"><span>' + I(off ? "micoff" : "mic") + '</span></button><span class="chev">›</span>');
  }
  /* -- what the buttons do in the sample -- */
  const stay = on => { try { on ? TG.enableClosingConfirmation() : TG.disableClosingConfirmation(); } catch (e) {} };      /* Telegram asks before it closes the page during a call */
  Object.assign(window, {
    drawCall,
    clLevel: (u, v) => { if (!S) return; const p = u === S.me.uid ? S.me : S.people.find(x => x.uid === u); if (!p) return; const a = how(p); p.lvl = v; if (how(p) !== a) drawCall(); else wake(); },
    clMic: () => { haptic("medium"); S.me.muted = !S.me.muted; S.talk = false; drawCall(); },
    clSmall: () => { haptic(); S.view = "small"; drawCall(); tgBack(RM ? roomBack : null); },
    clBig: () => { haptic(); const a = document.activeElement; if (a && a.blur) a.blur(); S.view = "live"; drawCall(); tgBack(() => clSmall()); },
    clInvite: () => { if (RM) inviteSheet(); }, clSound: () => { S.tap = false; drawCall(); }, clRetry: () => { haptic(); S.view = "join"; drawCall(); },
    clLeave: () => { haptic("medium"); clOut(); }, clOut: () => { clearInterval(tick); S = null; V = {}; stay(false); drawCall(); tgBack(RM ? roomBack : null); }
  });
  Object.assign(ICONS, {send2: '<path d="M21 4L3 11.200l6 2.300M21 4l-3.500 15.500L9 13.500M21 4L9 13.500V20l3.300-4"/>'});
  new MutationObserver(() => { if (S && S.view === "small" && $("rlive") && !$("clbar")) { smallBar(); wake(); } }).observe($("room"), {childList: true});
  const shut = window.closeSheet; window.closeSheet = function () { shut(); if (S && S.view === "live") tgBack(clSmall); };
  document.addEventListener("visibilitychange", wake);
})();
"""


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if "WK_CALL_V1" in s:
        print("CALL_FAIL already in the page"); return 1
    need = ("const uav = ", "const HUE = ", "const NCOL = ", "function paintTo(", "function tgBack(", 'id="rlive"', "</body></html>")
    miss = [k for k in need if k not in s]
    if miss or s.count("</body></html>") != 1:
        print("CALL_FAIL not found:", miss); return 1
    a, b = s.rsplit("</body></html>", 1)
    open(dst, "w", encoding="utf-8").write(a + "<!-- WK_CALL_V1 --><style>" + CSS + "</style><script>" + JS + "</script></body></html>" + b)
    print("CALL_OK"); return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
