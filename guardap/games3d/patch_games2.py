"""Games part, second sample (made-up data): 3D logos, the mafia table with seated people (day / night), chess, ludo and card table.
Runs on top of ../games/patch_games.py. Usage: patch_games2.py SRC DST"""
import sys, base64, io, json
from PIL import Image
O = "/home/claude/d3/out/"
def uri(im, q=84, fmt="WEBP"): b = io.BytesIO(); im.save(b, fmt, quality=q, method=5); return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()
def logo(k):
    import os
    p = O + "logo_%s_512.png" % k; p = p if os.path.exists(p) else O + "logo_%s_420.png" % k
    a = Image.open(p).convert("RGBA"); bb = a.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox(); a = a.crop(bb); w, h = a.size; m = max(w, h) if k != "mafia" else w; s = Image.new("RGBA", (m, max(m, h)), (0, 0, 0, 0)); s.paste(a, ((m - w) // 2, s.size[1] - h)); return s.resize((264, round(264 * s.size[1] / m)), Image.LANCZOS)
IMG = {k: uri(logo(k), 90) for k in ("court", "ludo", "chess", "mafia", "quiz", "word")}
for k in ("day", "night", "chess_b", "ludo_b", "court_b"):
    f = {"day": "day", "night": "night", "chess_b": "chess", "ludo_b": "ludo", "court_b": "court"}[k]; IMG[k] = uri(Image.open(O + f + ".png").convert("RGB"), 86)
IMG["back"] = uri(Image.open("/home/claude/d3/tex/cardback.png").resize((192, 288)), 90)
c = Image.open(O + "chess.png").convert("RGB"); W, H = c.size; b0 = json.load(open(O + "chess.json")); ys = [q[1] for v in b0.values() for q in v]; t0, t1 = min(ys) - .05, max(ys) + .02; c = c.crop((0, int(H * t0), W, int(H * t1))); IMG["mini"] = uri(c.resize((520, round(520 * c.size[1] / c.size[0])), Image.LANCZOS), 88)
P = json.load(open(O + "day.json")); SQ = json.load(open(O + "chess.json")); CT = json.load(open(O + "court.json")); LD = json.load(open(O + "ludo.json"))

CSS = r'''
/* ---- games 2 ---- */
.gx-run{position:relative;display:flex;align-items:stretch;min-height:128px;border-radius:20px;overflow:hidden;margin-bottom:12px;cursor:pointer;border:1px solid #ffffff1f;background:#1a0d10}
.gx-run .pic{position:absolute;inset:0;background-size:66% auto;background-position:0 38%;background-repeat:no-repeat}[dir=ltr] .gx-run .pic{background-position:100% 38%}
.gx-run .sh{position:absolute;inset:0;background:linear-gradient(270deg,#8f1e28 0%,#831b25 36%,#6b1720e6 46%,#4a101680 62%,#0000 84%)!important;display:block!important;padding:0!important}[dir=ltr] .gx-run .sh{background:linear-gradient(90deg,#8f1e28 0%,#831b25 36%,#6b1720e6 46%,#4a101680 62%,#0000 84%)!important}
.gx-run .tx{position:relative;padding:15px 16px;align-self:center;color:#fff}.gx-run b{display:block;font-size:17.5px;line-height:1.4}.gx-run p{font-size:12.5px;color:#ffe3e3;margin:2px 0 10px}.gx-run .btn{display:inline-block;background:#fff;color:#8f1e28;font-weight:700;font-size:13px;padding:8px 16px;border-radius:11px}
.gx-g{display:grid;grid-template-columns:1fr 1fr;gap:16px 10px;padding-top:12px;margin-bottom:14px}
.gx-t{position:relative;height:98px;border-radius:20px;cursor:pointer;border:1px solid #ffffff17;box-shadow:inset 0 1px 0 #ffffff1c,0 8px 18px #00000059;background:radial-gradient(95% 130% at 12% 0%,var(--a) 0%,var(--b2) 52%,#130e10 100%)}[dir=ltr] .gx-t{background:radial-gradient(95% 130% at 88% 0%,var(--a) 0%,var(--b2) 52%,#130e10 100%)}
.gx-t img{position:absolute;inset-inline-end:3px;bottom:7px;width:92px;height:auto;filter:drop-shadow(0 7px 8px #000000a6);transition:transform .16s cubic-bezier(.23,1,.32,1)}.gx-t.chess img{width:80px;inset-inline-end:10px;bottom:9px;filter:drop-shadow(0 7px 8px #000000a6) brightness(1.12)}.gx-t.word img{width:80px;inset-inline-end:9px;bottom:9px}.gx-t.quiz img{width:90px;bottom:12px}.gx-t.court img{width:94px;bottom:16px}.gx-t.ludo img{width:90px;bottom:11px}.gx-t.mafia{overflow:visible}.gx-t.mafia img{bottom:0;width:88px;filter:drop-shadow(0 0 12px #e3323f59)}.gx-t.mafia .cut{position:absolute;inset:-26px 0 0 0;border-radius:0 0 20px 20px;overflow:hidden}.gx-t:active img{transform:scale(.95)}
.gx-t .tx{position:absolute;inset-inline-start:14px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;max-width:58%}.gx-t b{font-size:15.5px;line-height:1.35;text-shadow:0 1px 3px #0008}.gx-t small{font-size:11.5px;color:#d8cccd;margin-top:3px;line-height:1.5}
/* a table that fills the screen */
.gx{position:fixed;inset:0;z-index:8;background:#0a0607;overflow:hidden;color:#f4eeee}.gx .bg{position:absolute;left:0;right:0;top:0;width:100%;aspect-ratio:390/844;background-size:100% 100%}
.gx .hd{position:absolute;left:0;right:0;top:0;display:flex;align-items:center;gap:10px;padding:12px 14px 34px;background:linear-gradient(180deg,#0a0607f2 0%,#0a0607a6 58%,#0a060700 100%)}.gx .hd img{width:42px;height:42px;object-fit:contain;object-position:50% 0;filter:drop-shadow(0 3px 5px #000a)}.gx .hd .gt{flex:1;min-width:0}.gx .hd b{display:block;font-size:16px;line-height:1.4}.gx .hd small{display:block;font-size:12px;color:#cbbfc0;line-height:1.5}
.gx .ib{width:40px;height:40px;border-radius:13px;flex:none;background:#0a0607a6;border:1px solid #ffffff24;color:#fff;cursor:pointer}
.gx .p{position:absolute;transform:translate(-50%,-100%);display:flex;align-items:center;gap:5px;height:24px;padding:0 9px;border-radius:999px;background:#0e090bd9;border:1px solid #ffffff2b;font-size:12px;font-weight:700;white-space:nowrap;box-shadow:0 3px 10px #0008}.gx .p.l{transform:translate(0,-100%)}.gx .p.r{transform:translate(0,-100%)}
.gx .p.talk{background:#1f9d5b;border-color:#8ff0bb;color:#fff}.gx .p.out{background:#0e090ba6;color:#a99ea0;border-color:#ffffff1a;font-weight:300}.gx .p.out s{text-decoration-thickness:1.5px}.gx .p.pick{background:#c5232f;border-color:#ff9a9a;color:#fff}.gx .p.mate{background:#4a1016e6;border-color:#ff6b6b99;color:#ffc9c9}
.gx .p i.v{min-width:17px;height:17px;padding:0 4px;border-radius:9px;background:#e3323f;color:#fff;font:700 11px/17px Vz,sans-serif;text-align:center;margin-inline-end:-4px}.gx .p.pick i.v{background:#fff;color:#a51a25}
.gx .bars{display:flex;align-items:flex-end;gap:2px;height:11px}.gx .bars i{width:2.5px;border-radius:2px;background:#fff;height:5px}.gx .bars i:nth-child(2){height:11px}.gx .bars i:nth-child(3){height:7px}
.gx .glow{position:absolute;width:150px;height:170px;transform:translate(-50%,-50%);background:radial-gradient(50% 50% at 50% 50%,#ffdf9e59 0%,#ffcf7a1f 55%,#0000 100%);mix-blend-mode:screen;pointer-events:none}.gx .glow.red{background:radial-gradient(50% 50% at 50% 50%,#ff2a3a66 0%,#ff2a3a1f 55%,#0000 100%)}
.gx .clk{position:absolute;left:50%;transform:translate(-50%,-50%);text-align:center;line-height:1.1;text-shadow:0 2px 6px #000a}.gx .clk b{display:block;font-size:25px;font-variant-numeric:tabular-nums;letter-spacing:.5px;color:#fff3dc}.gx .clk small{font-size:11.5px;color:#f1d3b0}
.gx .ft{position:absolute;left:0;right:0;bottom:0;padding:44px 14px calc(16px + env(safe-area-inset-bottom,0px));background:linear-gradient(180deg,#0a060700 0%,#0a0607d9 30%,#0a0607 70%)}
.gx .say{display:flex;align-items:center;justify-content:center;gap:8px;font-size:13px;color:#dccfd0;margin-bottom:12px}.gx .say b{color:#fff}.gx .say .bars i{background:#3fd98a}
.gx .act{display:flex;align-items:center;gap:12px}.gx .rc{position:relative;width:62px;height:92px;border-radius:9px;background-size:cover;flex:none;box-shadow:0 8px 16px #000a,0 0 0 1px #ffffff2e;transform:rotate(-4deg)}.gx .rc.open{background:radial-gradient(90% 70% at 50% 30%,#5c1019,#1c0709 80%);overflow:hidden;transform:none}.gx .rc.open img{position:absolute;left:3px;right:3px;bottom:17px;width:56px}.gx .rc.open span{position:absolute;left:0;right:0;bottom:0;height:18px;background:#e3323f;font:700 11px/18px Vz,sans-serif;text-align:center}
.gx .big{flex:1;min-width:0;border:0;border-radius:18px;min-height:62px;background:linear-gradient(180deg,#ea3f4b,#b81f2b);color:#fff;font:700 16.5px/1.35 Vz,sans-serif;box-shadow:inset 0 1px 0 #ffffff4d,0 8px 18px #b81f2b59;cursor:pointer}.gx .big small{display:block;font-weight:300;font-size:12px;color:#ffe0e0}
.gx .mic{width:62px;height:62px;border-radius:50%;flex:none;display:grid;place-items:center;background:#ffffff17;border:1px solid #ffffff30;color:#fff;cursor:pointer}.gx .mic svg{width:25px;height:25px}
/* boards */
.gx .bd2{position:absolute;left:0;right:0;width:100%}.gx .bd2 img{display:block;width:100%}.gx .bd2 svg{position:absolute;inset:0;width:100%;height:100%}.gx .fade{position:absolute;left:0;right:0;height:70px;pointer-events:none}
.gx .who2{position:absolute;left:14px;right:14px;display:flex;align-items:center;gap:11px;padding:10px 12px;border-radius:18px;background:linear-gradient(180deg,#1f1618,#150f11);border:1px solid #ffffff1a}.gx .who2 .av{width:42px;height:42px;font-size:17px;flex:none}.gx .who2 .gt{flex:1;min-width:0}.gx .who2 b{display:block;font-size:15px;line-height:1.4}.gx .who2 small{font-size:12px;color:var(--mut)}.gx .who2.on{border-color:#ffd16699;box-shadow:0 0 0 3px #ffd16626}.gx .who2 .cap{font-size:12px;color:#cbbfc0;display:flex;gap:3px;align-items:center}
.gx .two{position:absolute;left:14px;right:14px;display:flex;gap:10px}.gx .two div{flex:1;text-align:center;padding:12px 0;border-radius:15px;background:#ffffff12;border:1px solid #ffffff1c;font-weight:700;font-size:14px}
.gx .hand{position:absolute;left:0;right:0;height:170px}.gx .cd{position:absolute;left:50%;bottom:0;width:74px;height:108px;margin-left:-37px;border-radius:9px;background:linear-gradient(180deg,#fffdf8,#f0ebdf);box-shadow:0 5px 12px #0009,0 0 0 1px #0000002e;transform-origin:50% 380px;color:#17141a;font-weight:700}.gx .cd.rd{color:#c3142a}.gx .cd span{position:absolute;left:7px;top:4px;font:700 19px/1.05 Georgia,"DejaVu Serif",serif;text-align:center;direction:ltr}.gx .cd span i{display:block;font:400 17px/1 "DejaVu Sans",sans-serif}.gx .cd em{position:absolute;right:8px;bottom:6px;font:400 34px/1 "DejaVu Sans",sans-serif}.gx .cd.no{filter:brightness(.56)}
.gx .sc{position:absolute;left:50%;top:70px;transform:translateX(-50%);display:flex;align-items:center;gap:10px;padding:6px 8px 6px 8px;border-radius:999px;background:#0e090bd9;border:1px solid #ffffff2b;font-size:13px;white-space:nowrap}.gx .sc b{font-size:15px;font-variant-numeric:tabular-nums}.gx .sc .t{display:flex;align-items:center;gap:6px;padding:0 8px}.gx .sc .r{display:flex;align-items:center;gap:5px;background:#ffffff14;border-radius:999px;padding:3px 11px}.gx .sc .r i{color:#f4eeee;font:400 16px/1 "DejaVu Sans",sans-serif}
.gx .gxd{width:8px;height:8px;border-radius:50%;display:inline-block;background:var(--c)}
'''

JS = r'''
/* ---- games 2: pictures are data for the sample; later they are files of the server ---- */
const GMA = __IMG__, GXP = __P__, GXS = __SQ__, GXC = __CT__, GXL = __LD__;
const GXK = {court: ["#7a4d12", "#2e1c0b"], ludo: ["#0f5a52", "#0b2623"], chess: ["#2a3f82", "#121a35"], mafia: ["#7d1520", "#2c0a0f"], quiz: ["#8a1a26", "#2f0c11"], word: ["#7a1f55", "#2b0e20"]};
GXK.quiz = ["#14603a", "#0b2718"];
gmHome = function () {
  const D = GMD, z = D.run[0]; let x = "";
  x += '<div class="gx-run" role="button" onclick="gxChess()"><div class="pic" style="background-image:url(' + GMA.mini + ')"></div><div class="sh"></div><div class="tx"><b>' + h(gmT("turn")) + '</b><p>' + gmRunLine(z) + '</p><span class="btn">' + h(gmT("go_on")) + '</span></div></div>';
  x += '<div class="gx-g">' + ["mafia", "court", "ludo", "chess", "quiz", "word"].map(k => '<div class="gx-t ' + k + '" role="button" onclick="gmTap(\'' + k + '\')" style="--a:' + GXK[k][0] + ';--b2:' + GXK[k][1] + '">' + (k === "mafia" ? '<div class="cut"><img src="' + GMA[k] + '" alt=""></div>' : '<img src="' + GMA[k] + '" alt="">') + '<div class="tx"><b>' + h(gmT(k)) + '</b><small>' + h(gmT("n_" + k)).replace(" · ", "<br>") + '</small></div></div>').join("") + '</div>';
  const left = Math.max(0, 7 - D.days);
  return x + '<div class="card gm-my" role="button" onclick="gmTop()"><div class="row"><div class="ic">' + I("crown") + '</div><div class="lbl b">' + h(gmT("week", {n: D.week})) + '<small>' + gmH("rank", {n: D.rank, g: D.group}) + '</small></div><span class="chev">›</span></div><div class="gm-st">' + [0, 1, 2, 3, 4, 5, 6].map(i => '<i' + (i < D.days ? ' class="on"' : '') + '></i>').join("") + '</div><div class="gm-sl"><span>' + h(gmT("streak", {n: D.days})) + '</span><span>' + h(gmT("dbl", {n: left})) + '</span></div></div>';
};
const gxBack = '<div class="ib" role="button" aria-label="برگشت" onclick="gxOut()"><svg class="i" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></div>', gxBars = '<span class="bars"><i></i><i></i><i></i></span>';
function gxOut() { const e = $("gxp"); if (e) e.remove(); document.documentElement.classList.remove("inr"); tgBack(null); }
function gxOpen(html) { gxOut(); const e = document.createElement("div"); e.id = "gxp"; e.className = "gx"; e.innerHTML = html; document.body.insertBefore(e, $("shade")); document.documentElement.classList.add("inr"); tgBack(gxOut); }
const gxHd = (k, t, s) => '<div class="hd"><img src="' + GMA[k] + '" alt=""><div class="gt"><b>' + t + '</b><small>' + s + '</small></div>' + gxBack + '</div>';
const GXN = {don: "بهرام", lady: "مریم", omar: "سلیم", kofi: "فرید", mei: "لیلا", sam: "امید", nora: "نادیه", li: "کریم", amara: "زهرا"};
function gxPill(k, cls, inner) { const q = GXP[k].chest, x = q[0], y = "calc(" + (q[1] * 100) + "% + " + (x > .4 && x < .6 ? 40 : x > .2 && x < .8 ? 36 : 33) + "px)"; return '<div class="p ' + cls + (x < .16 ? " l" : x > .84 ? " r" : "") + '" style="top:' + y + ';' + (x < .16 ? "left:6px" : x > .84 ? "right:6px" : "left:" + x * 100 + "%") + '">' + inner + '</div>'; }
function gxMafia(night) {
  const mid = GXP._table[2][1] * 100, votes = {nora: 3, sam: 1, li: 2}; let x = '<div class="bg" style="background-image:url(' + (night ? GMA.night : GMA.day) + ')">';
  const gl = (k, c) => { const q = GXP[k].chest; return '<div class="glow ' + c + '" style="left:' + q[0] * 100 + '%;top:' + q[1] * 100 + '%"></div>'; };
  if (!night) x += gl("amara", "");
  for (const k in GXN) x += k === "omar" ? gxPill(k, "out", '<s>' + GXN[k] + '</s> کشته شد') : night ? gxPill(k, k === "nora" ? "pick" : k === "kofi" ? "mate" : "", GXN[k] + (k === "kofi" ? " · مافیا" : ""))
    : gxPill(k, k === "amara" ? "talk" : k === "nora" ? "pick" : "", (k === "amara" ? gxBars : "") + GXN[k] + (votes[k] ? '<i class="v">' + votes[k] + '</i>' : ""));
  x += '<div class="clk" style="top:' + (mid + .1) + '%"><b>' + (night ? "0:42" : "1:36") + '</b><small>' + (night ? "تا صبح" : "وقت رأی") + '</small></div></div>';
  x += gxHd("mafia", "مافیا", night ? "شب 2 · شهر خواب است" : "روز 2 · 9 نفر زنده");
  x += '<div class="ft"><div class="say">' + (night ? "امشب کی از بازی بیرون شود؟" : gxBars + '<span><b>زهرا</b> حرف می‌زند</span>') + '</div><div class="act">' + (night ? '<div class="rc open"><img src="' + GMA.mafia + '" alt=""><span>مافیا</span></div>' : '<div class="rc" style="background-image:url(' + GMA.back + ')"></div>') +
    '<button class="big">' + (night ? 'نادیه را انتخاب کن<small>فرید هم او را انتخاب کرده</small>' : 'رأی به نادیه<small>3 نفر به او رأی داده‌اند</small>') + '</button><div class="mic">' + (night ? '<svg class="i" viewBox="0 0 24 24"><path d="M9 5a3 3 0 016 0v5M15 13.500A3 3 0 019 12V9M5.500 11a6.500 6.500 0 0010.300 5.300M18.500 11a6.500 6.500 0 01-.6 2.700M12 17.500V21M4 4l16 16"/></svg>' : '<svg class="i" viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.500 11a6.500 6.500 0 0013 0M12 17.500V21"/></svg>') + '</div></div></div>';
  gxOpen(x);
}
const gxAv = (n, c) => '<div class="av" style="background:' + c + '">' + n[0] + '</div>';
function gxChess() {
  const ys = Object.values(GXS).flat().map(q => q[1] * 100), a = Math.min(...ys), b = Math.max(...ys);
  gxOpen('<div class="bg" style="background-image:url(' + GMA.chess_b + ')"></div>' + gxHd("chess", "شطرنج", "حرکت 14") +
    '<div class="who2" style="top:calc(' + a + '% - 152px)">' + gxAv("امید", "#4c6fff") + '<div class="gt"><b>امید</b><small>سیاه</small></div><span class="cap">2 فیل گرفته</span></div>' +
    '<div class="ft" style="padding-top:60px"></div><div class="who2 on" style="top:calc(' + b + '% + 62px)">' + gxAv("Ershad", "#c62936") + '<div class="gt"><b>نوبت توست</b><small>سفید · اسپ را انتخاب کردی</small></div><span class="cap">2 فیل گرفته</span></div><div class="two" style="bottom:26px"><div>پیشنهاد مساوی</div><div>تسلیم</div></div>');
}
function gxLudo() {
  const c = GXL.corners.map(q => [q[0] * 100, q[1] * 100]), tag = (n, col, l, t, on) => '<div class="p" style="left:' + l + '%;top:' + t + ';transform:translate(-50%,-50%);height:28px;font-size:13px;padding:0 12px;' + (on ? "border-color:" + col + ";box-shadow:0 0 0 3px " + col + "33" : "") + '"><span class="gxd" style="--c:' + col + '"></span>' + n + '</div>';
  gxOpen('<div class="bg" style="background-image:url(' + GMA.ludo_b + ')">' + tag("نادیه", "#3fd98a", 25, "calc(" + c[0][1] + "% - 30px)") + tag("فرید", "#ffd166", 75, "calc(" + c[1][1] + "% - 30px)") + tag("امید", "#7d9dff", 78, "calc(" + c[2][1] + "% + 38px)") + tag("تو", "#ff6b78", 22, "calc(" + c[3][1] + "% + 38px)", 1) + '</div>' + gxHd("ludo", "لدو", "نوبت توست") +
    '<div class="ft"><div class="act"><button class="big" style="min-height:60px">تاس بینداز</button></div></div>');
}
function gxCourt() {
  const nm = {nora: ["نادیه", "#ff8f8f"], karim: ["امید", "#ffd166"], li: ["کریم", "#ff8f8f"]}; let x = '<div class="bg" style="background-image:url(' + GMA.court_b + ')">';
  for (const k in nm) { const q = GXC[k].head; x += '<div class="p' + (q[0] < .2 ? " l" : q[0] > .8 ? " r" : "") + '" style="top:calc(' + q[1] * 100 + '% - 6px);' + (q[0] < .2 ? "left:8px" : q[0] > .8 ? "right:8px" : "left:50%") + '"><span class="gxd" style="--c:' + nm[k][1] + '"></span>' + nm[k][0] + '</div>'; }
  x += '</div>' + gxHd("court", "فیسکوت", "نوبت توست") + '<div class="sc"><span class="t"><span class="gxd" style="--c:#ffd166"></span>ما <b>3</b></span><span class="r">رنگ <i>♠</i></span><span class="t"><b>2</b> آن‌ها<span class="gxd" style="--c:#ff8f8f"></span></span></div>';
  const hand = [["A", "♥", 1], ["7", "♥", 1], ["K", "♠"], ["10", "♠"], ["6", "♠"], ["Q", "♦"], ["J", "♣"], ["8", "♣"]], n = hand.length;
  x += '<div class="ft" style="padding-top:120px;background:linear-gradient(180deg,#0a060700 0%,#0a0607b3 45%,#0a0607 100%)"></div><div class="hand" style="bottom:34px">' + hand.map((c, i) => { const a = (i - (n - 1) / 2) * 5.6; return '<div class="cd' + ("♥♦".includes(c[1]) ? " rd" : "") + (c[2] ? "" : " no") + '" style="transform:rotate(' + a + 'deg) translateY(' + (c[2] ? -20 : 0) + 'px)"><span>' + c[0] + '<i>' + c[1] + '</i></span><em>' + c[1] + '</em></div>'; }).join("") + '</div>';
  gxOpen(x);
}
'''
def main(src, dst):
    s = open(src, encoding="utf-8").read(); assert "WK_GAMES_V1" in s and s.count("</style>") >= 1
    j = JS.replace("__IMG__", json.dumps(IMG)).replace("__P__", json.dumps(P)).replace("__SQ__", json.dumps(SQ)).replace("__CT__", json.dumps(CT)).replace("__LD__", json.dumps(LD))
    i = s.index("</style>"); s = s[:i] + CSS + s[i:]; s = s.replace("function gmHome() {", "var gmHome = function () {", 1); a = "\nfunction gmOpen() { haptic"; assert s.count(a) == 1; k = s.rindex("}", 0, s.index(a)); s = s[:k + 1] + ";" + s[k + 1:]
    e = s.rindex("</script>"); s = s[:e] + "\n" + j + "\nif (location.hash.indexOf('x') < 0) {}\n" + s[e:]; open(dst, "w", encoding="utf-8").write(s); print("GAMES2_OK", len(s) // 1024, "KB")
main(sys.argv[1], sys.argv[2])
