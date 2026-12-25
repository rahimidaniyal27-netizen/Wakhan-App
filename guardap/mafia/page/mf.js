/* Mafia table seen from above: a fine round place for everybody, with the own Telegram picture.
   Everything on the screen is painted from one model (app.js makes it out of the server's view); this file knows nothing of the rules. */
export const $ = (q, p = document) => p.querySelector(q);
export const h = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
export const rich = s => h(s).replace(/\*([^*]+)\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
/* without a picture: the first letter on the person's own colour */
const TINT = [["#ff885e", "#ff516a"], ["#ffcd6a", "#ffa85c"], ["#82b1ff", "#665fff"], ["#a0de7e", "#54cb68"], ["#53edd6", "#28c9b7"], ["#72d5fd", "#2a9ef1"], ["#e0a2f3", "#d669ed"], ["#f7a8c4", "#e0558c"]];
export const tint = u => TINT[Math.abs(Number(u) || 0) % TINT.length];
export const letter = n => ([...String(n || "").normalize("NFKC").replace(/[\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, "").trim()][0] || "؟").toUpperCase();
export const A = new URL("a/", import.meta.url).href;
export const ic = d => '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">' + d + "</svg>";
export const IC = {
  back: '<path d="M15 18l-6-6 6-6"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>', ok: '<path d="M5 12.500l4.500 4.500L19 7.500"/>', chat: '<path d="M21 12a8 8 0 01-11.6 7.1L4 20l1-4.4A8 8 0 1121 12z"/>', eye: '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.600 6.500-10 6.500S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  set: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.200"/><circle cx="9" cy="17" r="2.200"/>', inv: '<circle cx="9" cy="8" r="3.500"/><path d="M2.500 20c.5-3.500 3-5.500 6.500-5.500s6 2 6.500 5.500M19 8v6M16 11h6"/>',
  stand: '<path d="M7 3.500v17M7 13h9.500v7.500"/><path d="M12 9V4M9.800 6L12 3.800 14.200 6" stroke-width="1.700"/>', mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.500 11a6.500 6.500 0 0013 0M12 17.500V21"/>', nomic: '<path d="M9 6a3 3 0 016 0v5m-.6 2.700A3 3 0 019 11V9M5.500 11a6.500 6.500 0 0010.500 5.100M18.500 11a6.500 6.500 0 01-.4 2.200M12 17.500V21M4 4l16 16"/>',
  up: '<path d="M7 11v9H4a1 1 0 01-1-1v-7a1 1 0 011-1zM7 11l4-8a2.400 2.400 0 012.400 2.400V9H19a2 2 0 012 2.300l-1.200 7A2 2 0 0117.800 20H7"/>', dn: '<path d="M17 13V4h3a1 1 0 011 1v7a1 1 0 01-1 1zM17 13l-4 8a2.400 2.400 0 01-2.400-2.400V15H5a2 2 0 01-2-2.300l1.200-7A2 2 0 016.200 4H17"/>',
  hd: '<path d="M8 13V5.500a1.500 1.500 0 013 0V11m0-6.500V4a1.500 1.500 0 013 0v7m0-5.500a1.500 1.500 0 013 0V13m0-3.500a1.500 1.500 0 013 0V15a6 6 0 01-6 6h-1.500a6 6 0 01-4.700-2.300L4.300 14.200a1.500 1.500 0 012.200-2L8 13.500"/>',
  loud: '<path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500zM15.500 9a4.200 4.200 0 010 6M18 6.500a8 8 0 010 11"/>', still: '<path d="M4 9.500v5h3.500L12 18.500v-13L7.500 9.500zM16 9.500l5 5M21 9.500l-5 5"/>',
  pen: '<path d="M4 20l1-4L16.500 4.500a2.100 2.100 0 013 3L8 19z"/>', book: '<path d="M12 6.500C10 4.800 6.500 4.500 3.500 5v13.500c3-.5 6.500-.2 8.500 1.500 2-1.700 5.500-2 8.500-1.500V5c-3-.5-6.500-.2-8.500 1.500zM12 6.500V20"/>', again: '<path d="M20 11a8 8 0 10-2.300 6.300M20 5v6h-6"/>', out: '<path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9"/>', plus: '<path d="M12 5v14M5 12h14"/>', copy: '<rect x="9" y="9" width="11" height="11" rx="2.500"/><path d="M5 15V6.500A2.500 2.500 0 017.500 4H15"/>',
  shot: '<circle cx="12" cy="12" r="7"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>', block: '<rect x="5" y="11" width="14" height="9" rx="2.500"/><path d="M8 11V8a4 4 0 018 0v3"/>', bomb: '<circle cx="10" cy="14.500" r="6.500"/><path d="M6.700 14.200a3.400 3.400 0 013-3M14.600 9.900l1.700-1.700M15 7l2.300 2.300M17.300 7.200c.6-2.300 2.300-2.800 3.600-1.700M19.700 2.500l.2 1M22.700 4.200l-.8.5M22 8l-.7-.6"/>', save: '<path d="M12 21s-8-4.700-8-10.500A4.500 4.500 0 0112 8a4.500 4.500 0 018 2.500C20 16.300 12 21 12 21zM12 11v5M9.500 13.500h5"/>', check: '<circle cx="10.500" cy="10.500" r="6"/><path d="M15 15l5.500 5.500"/>',
  gun: '<path d="M3 8h17v4h-7l-1 3H9l-1.500 6H4l1.500-9H3zM12 12v2"/>', blank: '<circle cx="12" cy="12" r="8" stroke-dasharray="3 3"/>', ocean: '<path d="M10 14a4 4 0 005.700 0l3-3A4 4 0 0013 5.300l-1.200 1.200M14 10a4 4 0 00-5.700 0l-3 3a4 4 0 005.700 5.700l1.200-1.200"/>', skull: '<path d="M8 19v-2.500A7.500 7.500 0 0112 3a7.500 7.500 0 014 13.500V19a1.500 1.500 0 01-1.500 1.500h-5A1.500 1.500 0 018 19z"/><circle cx="9.300" cy="11.500" r="1.300"/><circle cx="14.700" cy="11.500" r="1.300"/>', star: '<path d="M12 3l1.900 7.100L21 12l-7.100 1.900L12 21l-1.900-7.100L3 12l7.100-1.900z"/>',
  hat: '<path d="M2.500 16.500c3 2 16 2 19 0M6 16l1-8.500C7.300 5 9 5 12 6.300 15 5 16.700 5 17 7.500l1 8.500M6.400 13c3 1.200 8.200 1.200 11.200 0"/>', moon: '<path d="M20 14.500A8.500 8.500 0 119.500 4a7 7 0 0010.500 10.500z"/>', user: '<circle cx="12" cy="8" r="4"/><path d="M4.500 20.500c.6-4 3.500-6 7.500-6s6.900 2 7.500 6"/>', shield: '<path d="M12 3l7.500 2.500V11c0 5-3.200 8.300-7.500 10-4.300-1.700-7.500-5-7.500-10V5.500z"/>', wand: '<path d="M4 20L15 9M17.500 2.500l.8 2.200 2.200.8-2.200.8-.8 2.200-.8-2.200-2.200-.8 2.200-.8zM8 4v3M6.500 5.500h3M19 13v3M17.500 14.500h3"/>', med: '<rect x="3.500" y="7" width="17" height="13" rx="3"/><path d="M9 7V4.500h6V7M12 10.500v6M9 13.500h6"/>', crown: '<path d="M4 18h16l1-10-5 3.500L12 5 8 11.500 3 8z"/>'};

/* place 1 at the lower end, the others follow clockwise; the same picture for everybody, because people choose where they sit */
export function places(n) {
  const side = n - 2, L = Math.ceil(side / 2), R = side - L, k = Math.max(L, R), pitch = Math.min(94, k > 1 ? 384 / (k - 1) : 94), ps = Math.max(1, Math.min(1.2, pitch / 64)), out = [];
  for (let s = 0; s < n; s++) {
    if (s === 0) out.push({side: "B", x: 0, y: 256, d: 1}); else if (s === L + 1) out.push({side: "T", x: 0, y: -256, d: 1});
    else { const l = s <= L, c = l ? L : R, i = l ? L - s : s - L - 2; out.push({side: l ? "L" : "R", x: (l ? -1 : 1) * 121, y: (i - (c - 1) / 2) * pitch, d: l ? 1 : -1}); }
  }
  return out.map((o, s) => ({...o, s, z: 12 - Math.round((o.y + 256) / 64), ps: o.side === "T" || o.side === "B" ? Math.min(ps, 1.1) : ps}));
}
export const st = {n: 0, P: [], k: 1};
const RL = 2 * Math.PI * 29, last = new WeakMap();
export const put = (e, html) => { if (e && last.get(e) !== html) { last.set(e, html); e.innerHTML = html; return true; } return false; };      /* touches the page only where something changed */
function build(n) {
  st.n = n; st.P = places(n);
  $("#cam").innerHTML = '<img class="rm" src="' + A + 'base_day.webp" alt=""><img class="rm nt" src="' + A + 'base_night.webp" alt=""><svg id="lin" width="390" height="620" viewBox="-195 -310 390 620"></svg><div id="seats">' + st.P.map(p => '<div class="seat ' + p.side + '" data-s="' + p.s + '" style="--x:' + p.x + "px;--y:" + p.y.toFixed(1) + "px;--z:" + p.z + ";--d:" + p.d + ";--ps:" + p.ps.toFixed(3) + '"><div class="gl"></div><div class="pt"><div class="pf"><span></span><img alt=""></div><div class="rg"></div><svg class="tm" viewBox="0 0 64 64"><circle cx="32" cy="32" r="29"/><circle class="p" cx="32" cy="32" r="29" stroke-dasharray="' + RL.toFixed(1) + '"/></svg><div class="wv"><s></s><s></s><s></s></div><div class="aim"></div><b class="nm"><i class="no"></i><span dir="auto"></span></b><small class="tg"></small></div><div class="sg"></div><button class="ht"></button></div>').join("") + '</div><div id="mid"></div><div id="say"></div>';
  fit();
}
export const seatEl = s => $('.seat[data-s="' + s + '"]');
export function fit() { const g = $("#stage"); if (!g) return; const k = Math.min(g.clientWidth / 390, g.clientHeight / 604, 1.5); $("#cam").style.setProperty("--k", k.toFixed(4)); st.k = k; }
addEventListener("resize", fit); if (window.ResizeObserver) new ResizeObserver(fit).observe($("#stage"));      /* also when the lower bar gets higher or lower */

function face(e, x, no) {      /* the picture comes in when it is there; no picture (or a hidden one): the letter stays */
  const f = $(".pf", e), im = $("img", f), src = x && x.pic || "", c = tint(x && x.uid); f.style.setProperty("--c1", c[0]); f.style.setProperty("--c2", c[1]); $("span", f).textContent = x ? letter(x.name) : no;
  if (im.dataset.f === src) return; im.dataset.f = src; im.classList.remove("ok"); im.onload = () => { if (im.naturalWidth > 1) im.classList.add("ok"); }; im.onerror = () => im.classList.remove("ok"); if (src) im.src = src; else im.removeAttribute("src");
}
export const pic = (x, cls = "") => { const c = tint(x.uid); return '<div class="pf ' + cls + '" style="--c1:' + c[0] + ";--c2:" + c[1] + '"><span>' + h(letter(x.name)) + "</span>" + (x.pic ? '<img src="' + h(x.pic) + '" alt="" onload="this.naturalWidth>1&&this.classList.add(\'ok\')">' : "") + "</div>"; };

/* M: {n, lobby, night, seats:[null | {uid,name,pic,out,off,me,cls,tag:[text,side],chip:[kind,label]}], on:{s,acc}|null, mid, say:[{s,x}], lines:[{a,b,k}], strip:[people]|null} */
let now = {}, on = null;
export function paint(M) {
  const app = $("#app"), from = M.lobby && now.lobby ? spots() : null; if (from) for (const x of from.values()) { x.c = x.f.cloneNode(true); const i = $("img", x.c); if (i) i.style.transition = "none"; }      /* the picture as it is now, loaded, is what will fly */
  if (st.n !== M.n || !$("#seats")) build(M.n);
  for (const k of ["lobby", "night"]) app.classList.toggle(k === "lobby" ? "lob" : k, !!M[k]); app.classList.toggle("turn", !!(M.on && !M.on.acc)); on = M.on;
  for (const p of st.P) {
    const x = M.seats[p.s], e = seatEl(p.s), key = JSON.stringify([x, M.on && M.on.s === p.s ? M.on.acc ? 2 : 1 : 0]); if (e._k === key) continue; e._k = key;
    e.className = "seat " + p.side + (x ? "" : " empty") + (M.on && M.on.s === p.s ? M.on.acc ? " on acc" : " on" : "") + (x ? (x.out ? " out" : "") + (x.off ? " off" : "") + (x.me ? " me" : "") + (x.cls ? " " + x.cls : "") : "") + (e.classList.contains("spk") ? " spk" : "");
    face(e, x, p.s + 1); if (x) e.dataset.u = x.uid; else delete e.dataset.u; $(".no", e).textContent = p.s + 1; $(".nm span", e).textContent = x ? x.name : ""; $(".ht", e).setAttribute("aria-label", p.s + 1 + (x ? " · " + x.name : ""));
    const g = $(".tg", e), T = x && x.tag; g.textContent = T ? T[0] : ""; g.className = "tg" + (T ? " s " + (T[1] || "") : "");
    const S = $(".sg", e), c = x && x.chip; S.className = "sg" + (c ? " s " + c[0] : ""); if (c) put(S, (c[2] != null ? "<b>" + h(c[2]) + "</b>" : ic(IC[CHIP[c[0]] || c[0]])) + (c[1] ? "<u>" + h(c[1]) + "</u>" : ""));
  }
  put($("#mid"), M.mid || ""); if (put($("#say"), (M.say || []).map(bubble).join(""))) for (const e of $("#say").children) { const r = document.createRange(); r.selectNodeContents(e); const w = r.getBoundingClientRect().width * e.offsetWidth / (e.getBoundingClientRect().width || 1); if (w > 20) e.style.width = Math.ceil(w + 23) + "px"; }      /* the bubble is as wide as its longest line */
  put($("#lin"), (M.lines || []).map(line).join(""));
  if (from) fly(from); now = M;
}
const CHIP = {vt: "hd", zod: "shot", pro: "shot", real: "gun"};
function bubble(b) {      /* never reaches the sign of the person opposite */
  const p = st.P[b.s]; if (!p) return ""; const r = p.side === "R", v = p.side === "T" ? "t" : p.side === "B" ? "b" : r ? "r" : "l", w = v === "t" || v === "b" ? 170 : Math.min(150, 223 - 71 * p.ps);
  const x = v === "l" ? p.x + 36 * p.ps : v === "r" ? p.x - 36 * p.ps : 0, y = v === "t" ? p.y + 46 : v === "b" ? p.y - 32 : p.y - 2;
  return '<div class="sp ' + v + '" style="left:' + x.toFixed(0) + "px;top:" + y.toFixed(0) + "px;max-width:" + w.toFixed(0) + 'px" dir="auto">' + h(b.x) + "</div>";
}
function line(l) {      /* a bow over the table, never through the people between the two */
  const a = st.P[l.a], b = st.P[l.b]; if (!a || !b) return ""; const c = {x: (a.x + b.x) * .5 * (a.side === b.side ? .28 : .6), y: (a.y + b.y) * .5}, d = Math.hypot(b.x - a.x, b.y - a.y) || 1, u = Math.min(.45, 25 * a.ps / d), w = l.k === "hand" ? .56 : 1 - Math.min(.45, 28 * b.ps / d);
  const mix = (p, q, k) => ({x: p.x + (q.x - p.x) * k, y: p.y + (q.y - p.y) * k}), at = k => mix(mix(a, c, k), mix(c, b, k), k), f = p => p.x.toFixed(1) + " " + p.y.toFixed(1), e = at(w);
  return '<path class="' + l.k + '" pathLength="100" d="M' + f(at(u)) + "Q" + f(mix(mix(a, c, u), mix(c, b, u), w)) + " " + f(e) + '"/>' + (l.k === "hand" ? '<circle class="hand" r="4.5" cx="' + e.x.toFixed(1) + '" cy="' + e.y.toFixed(1) + '"/>' : "");
}
export function votes(n, need, txt) { const N = Math.max(need, 1), g = N > 1 ? .12 : 0, r = 46; let q = ""; for (let i = 0; i < N; i++) { const a = 2 * Math.PI * i / N + g / 2, b = 2 * Math.PI * (i + 1) / N - g / 2, p = x => (52 + r * Math.cos(x)).toFixed(1) + " " + (52 + r * Math.sin(x)).toFixed(1); q += '<path class="' + (i < n ? "f" : "") + '" d="M' + p(a) + "A" + r + " " + r + " 0 " + (b - a > Math.PI ? 1 : 0) + " 1 " + p(b) + '"/>'; } return '<div class="vt0' + (n >= need ? " full" : "") + '"><svg viewBox="0 0 104 104">' + q + "</svg><b>" + n + "</b><small>" + h(txt) + "</small></div>"; }

/* the audience: everybody comes in here first, the viewer in front */
export function crowd(list, me, label) {
  const l = [...list].sort((a, b) => (b.uid === me) - (a.uid === me));
  return '<div class="aud"><button class="ah" data-a="aud">' + ic(IC.eye) + "<b>" + l.length + "</b><small>" + h(label) + '</small></button><div class="al">' + l.map(x => '<div class="aw' + (x.uid === me ? " me" : "") + (x.on === false ? " off" : "") + '" data-u="' + x.uid + '">' + pic(x) + '<small dir="auto">' + h(x.name) + "</small></div>").join("") + "</div></div>";
}
/* sitting down, standing up and changing the place: the picture travels there */
const spots = () => { const m = new Map(); for (const e of document.querySelectorAll(".seat[data-u],.aw[data-u]")) { const f = $(".pf", e), r = f.getBoundingClientRect(); m.set(e.dataset.u, {r, w: e.dataset.s || "a", f}); } return m; };
let calm = false; try { calm = matchMedia("(prefers-reduced-motion:reduce)").matches; } catch (e) {}
export let later = null;
function fly(from) { later = () => { later = null; if (calm) return; for (const [u, b] of spots()) { const a = from.get(u); if (!a || a.w === b.w) continue; const e = $((b.w === "a" ? ".aw" : ".seat") + '[data-u="' + u + '"]'), f = b.f, g = a.c, k = a.r.width / b.r.width; g.className = "pf fl"; g.style.cssText += ";left:" + b.r.left + "px;top:" + b.r.top + "px;width:" + b.r.width + "px;height:" + b.r.height + "px"; document.body.appendChild(g); f.style.visibility = "hidden";
  const x = a.r.left + a.r.width / 2 - b.r.left - b.r.width / 2, y = a.r.top + a.r.height / 2 - b.r.top - b.r.height / 2, end = () => { g.remove(); f.style.visibility = ""; }; const an = g.animate([{transform: "translate(" + x + "px," + y + "px) scale(" + k + ")"}, {transform: "translate(" + x * .4 + "px," + (y * .4 - 14) + "px) scale(1.18)", offset: .6}, {transform: "none"}], {duration: 430, easing: "cubic-bezier(.23,1,.32,1)"}); an.onfinish = end; an.oncancel = end; } }; }

/* the clock above and the ring around the speaker */
const CL = 2 * Math.PI * 19;
export function clock(left, total, hot) {
  const c = $("#clk"); if (left == null) { c.hidden = true; return; } const f = Math.max(0, Math.min(1, left / (total || 1))); c.hidden = false; c.classList.toggle("hot", !!hot); $(".p", c).style.strokeDashoffset = (CL * (1 - f)).toFixed(1); const b = $("b", c), n = String(Math.max(0, Math.ceil(left))); if (b.textContent !== n) b.textContent = n;
}
export function ring(left, total) { if (!on || on.acc) return; const e = seatEl(on.s); if (e) $(".tm .p", e).style.strokeDashoffset = (RL * (1 - Math.max(0, Math.min(1, left / (total || 1))))).toFixed(1); }
/* little bars follow the voice (0 … 1) */
export function level(u, l) { for (const e of document.querySelectorAll('[data-u="' + u + '"]')) { if (l > .05) { e.classList.add("spk"); e._t = Date.now(); } else if (Date.now() - (e._t || 0) > 450) e.classList.remove("spk"); e.style.setProperty("--lv", Math.max(.12, Math.min(1, l * 1.6)).toFixed(2)); } }
export function quiet() { const n = Date.now(); for (const e of document.querySelectorAll(".spk")) if (n - (e._t || 0) > 700) e.classList.remove("spk"); }      /* who stopped sending is silent, even if nobody says so */
