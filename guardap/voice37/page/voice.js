/* The voice room of a group and the call in a private chat, inside the light mini app (approved 30 Dec 2026).
   A module, so the first page stays small; it uses the page's own helpers (T, h, I, $, avc, gfetch, openSheet, tgBack, toast, haptic, ME, RM, MAF, LS).
   The sound: mfvoice.js, the tested engine of the mafia table. Here everybody may talk at any time. */
import {createVoice} from "./mfvoice.js";
const API = "/wk/api/s/vc/", GR = ["linear-gradient(145deg,#E8527A,#C22555)", "linear-gradient(145deg,#7A56E0,#5A3FC0)", "linear-gradient(145deg,#17A890,#0B7A68)", "linear-gradient(145deg,#F2B134,#D98A00)", "linear-gradient(145deg,#3F7BE0,#2A55B5)"];
const S = (p, w = 2) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
const IC = {mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>', off: '<path d="M9 9v2a3 3 0 0 0 4.6 2.5M15 10V6a3 3 0 0 0-5.7-1.3M5.5 11.5a6.5 6.5 0 0 0 10 5.5M18.5 11.5a6.4 6.4 0 0 1-.5 2.5M12 18v3M4 4l16 16"/>', ear: '<path d="M4 10v4h3.5L12 18V6L7.5 10zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"/>',
  deaf: '<path d="M4 10v4h3.5L12 18V6L7.5 10zM16 9.5l5 5M21 9.5l-5 5"/>', add: '<circle cx="10" cy="8" r="3.5"/><path d="M3.5 19.5c.6-3.4 3.2-5.2 6.5-5.2 1.5 0 2.9.4 4 1.1M18 14v6M15 17h6"/>', end: '<path d="M4 14.5c-1.3-1.3-1.3-3 .2-4.2C6.2 8.7 9 8 12 8s5.8.7 7.8 2.3c1.5 1.2 1.5 2.9.2 4.2l-1 1c-.5.5-1.2.5-1.8.1l-2-1.3c-.5-.3-.7-.8-.7-1.3V11.5a11 11 0 0 0-5 0V13c0 .5-.2 1-.7 1.3l-2 1.3c-.6.4-1.3.4-1.8-.1z"/>',
  chat: '<path d="M20 11.5a8 8 0 0 1-11.6 7.1L4 20l1.3-4.2A8 8 0 1 1 20 11.5z"/>', down: '<path d="M6 9l6 6 6-6"/>', plus: '<path d="M12 6v12M6 12h12"/>', out: '<path d="M14 4H6v16h8M11 12h10M17.5 8.5L21 12l-3.5 3.5"/>'};
const css = `.vx{position:fixed;left:0;right:0;top:0;height:100%;z-index:20;background:#FFF5F3;display:flex;flex-direction:column;color:var(--txt);touch-action:manipulation;user-select:none;-webkit-user-select:none;animation:vin .22s cubic-bezier(.23,1,.32,1)}@keyframes vin{from{transform:translateY(24px);opacity:0}}.vx *{box-sizing:border-box}.vx [role=button],.vmin [role=button]{cursor:pointer;-webkit-tap-highlight-color:transparent}
.vt{background:var(--grad);color:#fff;padding:calc(var(--fst) + 12px) 18px 70px;border-radius:0 0 30px 30px;display:flex;align-items:center;gap:12px;flex:none}.vt .av2{position:relative;overflow:hidden;width:44px;height:44px;border-radius:50%;background:#FFE3E0;color:var(--red2);display:grid;place-items:center;font-weight:800;font-size:19px;flex:none}.vx img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:50%}
.vt .tx{flex:1;min-width:0}.vt b,.vt small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vt b{font-size:20px;line-height:1.35}.vt small{font-size:13px;opacity:.92}.vt .ti{font-size:13px;font-weight:700;background:rgba(60,10,30,.24);border-radius:12px;padding:6px 11px;font-variant-numeric:tabular-nums;flex:none}
.vb{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:0 16px 14px;margin-top:-54px;display:flex;flex-direction:column;gap:12px}.vc{background:#fff;border-radius:26px;box-shadow:var(--sh);padding:16px;flex:none}
.vs{display:flex;align-items:center;gap:16px;min-height:134px}.P{position:relative;border-radius:50%;display:grid;place-items:center;color:#fff;font-weight:800;flex:none}.vs .P{width:78px;height:78px;font-size:31px;margin:12px 6px 12px 14px}[dir=rtl] .vs .P{margin:12px 14px 12px 6px}.vs .P.zz{background:#F7E9E6;color:#A58CA0}.vs .P.zz svg{width:32px}
.P.on{box-shadow:0 0 0 3px #fff,0 0 0 6px #17A890}.P.on:before,.P.on:after{content:"";position:absolute;border-radius:50%;border:2px solid #17A890;pointer-events:none}.P.on:before{inset:-12px;opacity:.38}.P.on:after{inset:-19px;opacity:.16}
.vs .tx{flex:1;min-width:0}.vs b{font-size:19px;line-height:1.5;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vs small{color:var(--okt);font-weight:700;font-size:13.5px;line-height:1.6;display:block}.vs .zt small{color:#6E5B74;font-weight:400}
.wv{display:flex;align-items:center;gap:3.5px;height:30px;margin-top:6px}.wv i{width:4px;height:30px;border-radius:3px;background:linear-gradient(#17A890,#0B7A68);transform:scaleY(.14);transition:transform .11s linear}
.gr{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px 4px}.se{text-align:center;font-size:12.5px;line-height:19px;font-weight:700;min-width:0}.se>span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:0 2px}.se .P{width:58px;height:58px;font-size:22px;margin:0 auto 9px}.se .P.on:before{inset:-9px}.se .P.on:after{display:none}
.se.fr{color:#5E4B64;font-weight:800;font-size:15px}.se.fr .P{border:1.5px dashed #DDBFC4;color:#C2566F}.se.fr svg{width:22px}.se.q .P{filter:saturate(.75) brightness(1.08)}.se.cn .P{opacity:.45}.se.me>span{color:var(--red2)}.mk{position:absolute;bottom:-3px;inset-inline-end:-3px;width:22px;height:22px;border-radius:50%;background:#fff;color:#8A7490;display:grid;place-items:center;box-shadow:0 1px 4px rgba(43,21,48,.25)}.mk.h{color:var(--red2)}.mk svg{width:13px}
.vf{margin:0 14px calc(12px + var(--fsb));background:#fff;border-radius:30px;box-shadow:0 12px 30px -10px rgba(160,40,70,.35);padding:14px 12px 12px;flex:none}.st{text-align:center;font-size:13px;line-height:19px;min-height:19px;font-weight:700;margin-bottom:11px;color:var(--okt)}.st.x{color:#6E5B74}.st.bad{color:var(--red2)}
.vr{display:grid;grid-template-columns:1fr 1fr 1.3fr 1fr 1fr;align-items:end}.vk{text-align:center;font-size:11.5px;line-height:17px;color:#5E4B64;font-weight:700;min-width:0}.vk span{width:48px;height:48px;border-radius:17px;margin:0 auto 6px;display:grid;place-items:center;background:#FBEDEA;color:#5E4B64;transition:transform .12s}.vk:active span{transform:scale(.94)}.vk svg{width:23px;height:23px}.vk.w span{background:#FFF1CF;color:var(--wat)}
.vk.m span{width:72px;height:72px;border-radius:50%;margin-top:-8px;background:linear-gradient(145deg,#17A890,#0B7A68);color:#fff;box-shadow:0 10px 20px -8px rgba(11,122,104,.8)}.vk.m svg{width:32px;height:32px}.vk.m.x span{background:#fff;color:var(--red2);box-shadow:inset 0 0 0 2.5px #F0B8C3}.vk.e span{background:var(--grad);color:#fff}
.ca{background:linear-gradient(180deg,#E23D4D,#D42B5C 52%,#A81E52);color:#fff;align-items:center}.ca .mid{flex:1;min-height:0;width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:var(--fst) 20px 0}.ca .P{width:min(138px,24vh);height:min(138px,24vh);font-size:52px;box-shadow:0 0 0 4px #fff}.ca .P.on:before,.ca .P.on:after{border-color:#fff}.ca .P.on:before{inset:-20px;opacity:.45}.ca .P.on:after{inset:-37px;opacity:.22}.ca h2{font-size:26px;line-height:1.4;margin:50px 0 2px;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ca p{margin:0;font-size:15px;opacity:.94;font-variant-numeric:tabular-nums;text-align:center}.ca .vf{width:calc(100% - 28px)}.ca .P.wt{animation:vwt 1.6s ease-in-out infinite}@keyframes vwt{50%{transform:scale(1.045)}}
.vmin{margin:0 14px 8px;background:linear-gradient(145deg,#17A890,#0B7A68);color:#fff;border-radius:20px;box-shadow:0 12px 26px -10px rgba(11,122,104,.75);padding:8px 10px;display:flex;align-items:center;gap:10px}.vmin .P{width:38px;height:38px;font-size:16px;box-shadow:0 0 0 2px #fff}.vmin img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:50%}.vmin .tx{flex:1;min-width:0;font-size:12px;line-height:18px}.vmin b{display:block;font-size:14px;line-height:20px}.vmin b,.vmin small{display:block;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vmin b{font-size:14px}.vmin .k{width:40px;height:40px;border-radius:14px;background:rgba(255,255,255,.2);display:grid;place-items:center;flex:none}.vmin .k svg{width:21px}.vmin .k.r{background:#fff;color:var(--red2)}.vmin .k.x{background:rgba(255,255,255,.94);color:#0B7A68}
.vmin.pill{position:fixed;z-index:960;margin:0;left:50%;transform:translateX(-50%);padding:3px 5px;border-radius:17px;gap:6px;width:auto}.vmin.pill .P,.vmin.pill .tx,.vmin.pill .r{display:none}.vmin.pill .k{width:46px;height:27px;border-radius:13px}.vmin.pill .k svg{width:17px}.vmin.pill .o{display:grid}.vmin .o{display:none}
html.vcon .scr{padding-bottom:84px}
.vpl{display:flex;align-items:center;gap:12px;padding:9px 0;border-top:1px solid var(--line)}.vpl:first-child{border:0}.vpl .tx{flex:1;min-width:0}.vpl b,.vpl small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vpl small{color:var(--mut);font-size:12px}.vpl small.g{color:var(--okt);font-weight:700}
@media (max-height:700px){.vt{padding-top:calc(var(--fst) + 6px)}.vs{min-height:104px;padding:8px 14px}.vs .P,[dir=rtl] .vs .P{width:62px;height:62px;font-size:25px;margin-block:10px}.gr{gap:12px 4px}.se .P{width:50px;height:50px}.vf{padding-top:9px}.st{margin-bottom:9px}.vk.m span{width:62px;height:62px}.ca h2{margin-top:44px}}
@media (max-width:350px){.vk span{width:42px;height:42px}.vk{font-size:10.5px}.vb{padding-inline:12px}.gr{gap:12px 0}}
@media (prefers-reduced-motion:reduce){.vx{animation:none}.ca .P.wt{animation:none}}`;
{ const e = document.createElement("style"); e.textContent = css; document.head.append(e); }

let C = null;      /* the room this phone is in */
const face = (p, uid, c = "", x = "") => `<div class="P ${c}" style="background:${GR[Math.abs(Number(uid)) % 5]}">${h(ini(p.n))}${p.pic ? `<img src="${h(p.pic)}" alt="" onerror="this.remove()">` : ""}${x}</div>`;
const clock = s => { s = Math.max(0, s | 0); const m = s / 60 | 0, z = n => String(n).padStart(2, "0"); return m > 59 ? (m / 60 | 0) + ":" + z(m % 60) + ":" + z(s % 60) : z(m) + ":" + z(s % 60); };
const words = e => { const k = "vc_e_" + e, t = T(k); return t === k ? T("fail") : t; };
const others = () => Object.keys(C.view.p).map(Number).filter(u => u !== C.view.me);
const pair = () => C.key[0] === "p" && (!C.view || C.view.all <= 2);
const send = (name, d) => gfetch(API + name, {room: C.key, sid: C.sid, ...d});

/* ---- going in and out ---- */
async function join(key, o = {}) {
  if (C && C.key === key) return show();
  if (C) await leave();
  haptic("medium");
  const c = C = {key, sid: Math.random().toString(36).slice(2, 10) + Date.now().toString(36), ice: [], view: null, v: 0, s: 0, mic: false, st: {mic: "off", blocked: false, peers: {}}, lv: new Map(), who: 0, deaf: false, mute: new Set(), open: !o.quiet, run: 0, alone: Date.now(), title: o.title || "", names: {}};
  /* the players are made and started inside the tap: a phone only lets a sound begin there. The addresses follow with the answer (the list is read when a connection starts) */
  c.voice = createVoice({me: ME.uid, ice: c.ice, onLevel: (u, v) => level(c, Number(u), v), onState: s => { if (C !== c) return; c.st = s; if (c.mic && (s.mic === "denied" || s.mic === "off" && !c.asked)) { if (s.mic === "denied") { c.mic = false; tell(false); } } c.asked = s.mic === "asking"; foot(); seats(); },
    send: (to, type, data) => { const go2 = i => gfetch(API + "sig", {room: key, sid: c.sid, to: Number(to), type, data}).then(r => { if (r && !r.ok && r.err === "slow") throw 0; }).catch(() => { if (i < 3 && C === c) setTimeout(() => go2(i + 1), 500 * (i + 1)); }); go2(0); }});
  c.voice.unlock();
  if (c.open) draw();
  const r = await enter(c); if (C !== c) return;
  if (!r) return;
  c.tick = setInterval(second, 1000); loop(c, ++c.run); awake(true);
}
async function enter(c, again) {
  let r = null; for (let i = 0; i < 4 && C === c; i++) { try { r = await gfetch(API + "join", {room: c.key, sid: c.sid, mic: c.mic, seat: c.seat}); break; } catch (e) { if (e && e.message === "auth") { r = {ok: false, err: "auth"}; break; } await nap(700 * (i + 1)); } }
  if (C !== c) return null;
  if (!r || !r.ok) { const t = r ? words(r.err) : T("vc_net"); end(); toast(t); return null; }
  c.ice.length = 0; c.ice.push(...(r.ice || [])); c.s = r.s; take(c, r.v, r.view, !again); return r;
}
const nap = ms => new Promise(f => setTimeout(f, ms));
async function loop(c, run) {
  let bad = 0;
  while (C === c && c.run === run) {
    let r; const ab = new AbortController(), to = setTimeout(() => ab.abort(), 32000);
    try { r = await gfetch(API + "state?room=" + encodeURIComponent(c.key) + "&sid=" + c.sid + "&v=" + (bad ? 0 : c.v) + "&s=" + c.s, null, ab.signal); bad = c.bad = 0; } catch (e) { r = null; if (++bad > 1 && c.bad !== bad) { c.bad = bad; foot(); } }
    clearTimeout(to); if (C !== c || c.run !== run) return;
    if (!r) { await nap(Math.min(5000, 600 * bad)); continue; }
    if (!r.ok) {
      if (r.err === "gone") { if (!await enter(c, true)) return; continue; }      /* a restart of the server, or a long time without internet: back to the same seat */
      if (r.err === "slow") { await nap(3000); continue; }
      const t = words(r.err); end(); toast(t); return;
    }
    if (bad === 0) foot(); c.s = r.s; for (const m of r.sig || []) c.voice.onSignal({from: m.from, type: m.type, data: m.data});
    if (r.view) take(c, r.v, r.view);
  }
}
function take(c, v, view, first) {
  const was = c.view; c.v = v; c.view = view; c.seat = view.p[view.me].seat; c.t0 = Date.now() - view.t * 1000;
  const mine = view.p[view.me]; if (mine.h && c.mic) { c.mic = false; toast(T("vc_hushed")); }
  if (was) for (const u in was.p) if (!view.p[u] && Number(u) !== view.me) { c.lv.delete(Number(u)); if (c.who === Number(u)) c.who = 0; c.last = was.p[u]; }
  for (const u in view.p) c.names[u] = view.p[u];
  plan(c); if (!was || was.seats.join() !== view.seats.join()) { if (was && !first) haptic(); }
  if (Object.keys(view.p).length > 1) { c.alone = 0; c.met = true; } else if (!c.alone) c.alone = Date.now();
  if (pair() && c.met && c.alone) { const t = T("vc_over", {n: (c.last || {n: ""}).n}); leave(); toast(t); return; }
  c.open ? draw() : mini();
}
function plan(c) {
  const p = c.view.p, all = Object.keys(p).map(Number); c.voice.plan({talk: all.filter(u => p[u].mic && !p[u].h || u === c.view.me && c.mic && !p[u].h), next: all, all, room: "open"});
  for (const u of all) c.voice.mute(u, c.deaf || c.mute.has(u)); c.voice.mic(c.mic && !p[c.view.me].h);
}
/* one after the other, and the last wish counts: two quick taps never leave the microphone open at the server while it is closed here */
function tell(on) { const c = C; if (!c) return; c.want = on; if (c.telling) return; c.telling = true; (async () => { let last; while (C === c && last !== c.want) { last = c.want; try { const r = await gfetch(API + "mic", {room: c.key, sid: c.sid, on: last}); if (r && r.err === "hush") { c.mic = false; c.want = last = false; plan(c); foot(); toast(T("vc_hushed")); } } catch (e) { last = undefined; await nap(700); } } c.telling = false; })(); }
function mic() {
  const c = C; if (!c || !c.view) return; c.voice.unlock(); if (c.view.p[c.view.me].h) { toast(T("vc_hushed")); return; }
  haptic("medium"); c.mic = !c.mic; c.voice.mic(c.mic); plan(c); tell(c.mic); foot(); seats(); mini();
}
async function leave() { const c = C; if (!c) return; try { fetch(API + "leave", {method: "POST", keepalive: true, headers: {"X-Init-Data": TOK ? "wks:" + TOK : INIT, "Content-Type": "application/json"}, body: JSON.stringify({room: c.key, sid: c.sid})}).catch(() => {}); } catch (e) {} end(); }
function end() { const c = C; if (!c) return; C = null; c.run = -1; clearInterval(c.tick); try { c.voice.close(); } catch (e) {} awake(false); const x = $("vcx"); if (x) x.remove(); mini(); VBK = null; if (!$("sheet").classList.contains("on")) back(); if (c.open && VSH) { VSH = false; closeSheet(); } if (RM) { try { drawHead(RM); } catch (e) {} } if (curTab() === "games") paintGames(); }
let VSH = false, WL = null;
async function awake(on) { try { if (on) WL = await navigator.wakeLock.request("screen"); else if (WL) { WL.release(); WL = null; } } catch (e) {} }

/* ---- who talks ---- */
function level(c, u, v) {
  if (C !== c) return; const o = c.lv.get(u) || {v: 0, t: 0}, now = performance.now(); o.v = v; if (v > .14) o.t = now; c.lv.set(u, o);
  if (u === c.who && c.open) wave(v);
  let best = 0, top = 0; for (const [k, x] of c.lv) if (now - x.t < 900 && c.view && c.view.p[k] && x.v >= top) { top = x.v; best = k; }
  const cur = c.lv.get(c.who); if (best !== c.who && !(cur && now - cur.t < 900 && c.view && c.view.p[c.who] && (!best || c.lv.get(best).v < cur.v * 1.6 || now - (c.sw || 0) < 1200))) { c.who = best; c.sw = now; hero(); seats(); mini(); } else if (c.open && now - (c.rg || 0) > 180) { c.rg = now; rings(); }
}
const talks = u => { const o = C.lv.get(Number(u)); return !!o && performance.now() - o.t < 900 && !!C.view.p[u] && !!C.view.p[u].mic; };
const WV = [.3, .5, .75, .45, .95, .62, 1, .55, .82, .38, .7, .48, .28];
function wave(v) { const e = document.querySelectorAll("#vcx .wv i"), t = performance.now() / 90; for (let i = 0; i < e.length; i++) e[i].style.transform = "scaleY(" + Math.max(.16, Math.min(1, (v > .05 ? .3 + v * 1.3 : 0) * WV[i] * (.72 + .28 * Math.sin(t + i * 1.7)))).toFixed(2) + ")"; }
function rings() { for (const e of document.querySelectorAll("#vcx .se[data-u]")) e.firstElementChild.classList.toggle("on", talks(e.dataset.u)); const o = document.querySelector("#vcx.ca .P"); if (o && o.dataset.u) o.classList.toggle("on", talks(o.dataset.u)); }

/* ---- the page ---- */
function set(id, x) { const e = $(id); if (e && e._h !== x) { e.innerHTML = x; e._h = x; } }
const key = (a, i, t, c = "") => `<div class="vk ${c}" role="button" data-v="${a}" aria-label="${h(t)}"><span>${S(IC[i])}</span>${h(t)}</div>`;
function draw() {
  const c = C; if (!c) return; let x = $("vcx"); const call = pair();
  if (!x || x.classList.contains("ca") !== !!call) { if (x) x.remove(); x = document.createElement("div"); x.id = "vcx"; x.className = "vx" + (call ? " ca" : ""); x.innerHTML = (call ? '<div class="mid" id="vcm"></div>' : '<div class="vt" id="vct"></div><div class="vb"><div class="vc vs" id="vcs"></div><div class="vc"><div class="gr" id="vcg"></div></div></div>') + '<div class="vf" id="vcf"></div>'; document.body.append(x); x.addEventListener("click", tap); }
  VBK = small; back(); try { TG.disableVerticalSwipes(); } catch (e) {} mini(); head(); hero(); seats(); foot();
}
function head() {
  const c = C; if (!c || !c.open || !$("vct")) return; const v = c.view, n = v ? Object.keys(v.p).length : 0, g = c.key[0] === "g", t = v && v.title || c.title;
  set("vct", `<div class="av2">${g ? h(ini(t || "?")) : I("phone")}${v && v.photo ? `<img src="${h(v.photo)}" alt="" onerror="this.remove()">` : ""}</div><div class="tx"><b>${h(T(g ? "vc_t" : "vc_gcall"))}</b><small>${v ? (g ? h(T("vc_in", {n: n})) + ' <bdi>' + h(t) + '</bdi>' : h(T("vc_n", {n: n}))) : h(T("vc_wait"))}</small></div><div class="ti" id="vcc">${v ? clock((Date.now() - c.t0) / 1000) : "…"}</div>`);
}
function hero() {
  const c = C; if (!c || !c.open) return; const v = c.view;
  if ($("vcm")) { const u = v ? others()[0] : 0, o = u ? v.p[u] : null, m = o || c.other || {n: c.title || "…"}, id = u || c.oid || 0; if (o) { c.other = o; c.oid = u; }
    set("vcm", face(m, id, (o ? "" : "wt") + (o && c.st.peers[u] !== "on" ? " wt" : "")) + `<h2 dir="auto">${h(m.n)}</h2><p id="vcc"></p>`); const P = document.querySelector("#vcm .P"); P.dataset.u = u || ""; line(); return; }
  const p = v && c.who && v.p[c.who]; const e = $("vcs"); if (!e) return;
  set("vcs", p ? face(p, c.who, "on") + `<div class="tx"><b dir="auto">${h(p.n)}</b><small>${h(T("vc_now"))}</small><div class="wv">${WV.map(() => "<i></i>").join("")}</div></div>` : `<div class="P zz">${S(IC.ear)}</div><div class="tx zt"><b>${h(T("vc_calm"))}</b><small>${h(T("vc_calm_s"))}</small></div>`);
}
function line() { const c = C, e = $("vcc"); if (!c || !e) return; if (!c.view) { e.textContent = T("vc_wait"); return; } let t; if (!$("vcm")) t = clock((Date.now() - c.t0) / 1000); else { const u = others()[0]; if (!u) t = T("vc_ring"); else if (c.st.peers[u] !== "on" && !c.on1) t = T("vc_link"); else { if (!c.on1) c.on1 = Date.now(); t = clock((Date.now() - c.on1) / 1000); } } if (e.textContent !== t) e.textContent = t; }
function seats() {
  const c = C; if (!c || !c.open || !$("vcg")) return; const v = c.view; if (!v) { set("vcg", Array.from({length: 8}, (_, i) => `<div class="se fr"><div class="P">${S(IC.plus)}</div><span>${i + 1}</span></div>`).join("")); return; }
  set("vcg", v.seats.map((u, i) => { if (!u) return `<div class="se fr" role="button" data-v="seat" data-n="${i}" aria-label="${i + 1}"><div class="P">${S(IC.plus)}</div><span>${i + 1}</span></div>`; const p = v.p[u], me = u === v.me, on = me ? c.mic && !p.h : p.mic, s = me ? "on" : c.st.peers[u];
    return `<div class="se${on ? "" : " q"}${me ? " me" : ""}${s === "on" || s === "failed" ? "" : " cn"}" role="button" data-v="who" data-u="${u}">${face(p, u, "", c.mute.has(u) ? `<i class="mk h">${S(IC.deaf, 2.3)}</i>` : on ? "" : `<i class="mk${p.h ? " h" : ""}">${S(IC.off, 2.3)}</i>`)}<span dir="auto">${h(p.n)}</span></div>`; }).join("")); rings();
}
function foot() {
  const c = C; if (!c) return; mini(); if (!c.open || !$("vcf")) return; const g = c.key[0] === "g", on = c.mic, v = c.view, h1 = v && v.p[v.me].h; let t, k = "";
  if (c.bad > 1) { t = T("vc_net"); k = "bad"; } else if (c.st.blocked) { t = T("vc_touch"); k = "bad"; } else if (h1) { t = T("vc_hushed"); k = "bad"; } else if (c.st.mic === "denied") { t = T("vc_deny"); k = "bad"; } else if (on && c.st.mic === "lost") { t = T("vc_lost"); k = "bad"; } else if (on && c.st.mic !== "on") { t = T("vc_asking"); k = "x"; } else if (c.deaf) { t = T("vc_deaf"); k = "bad"; }
  else if (on) t = v && pair() && others()[0] ? T("vc_on1", {n: v.p[others()[0]].n}) : T("vc_on"); else { t = T("vc_off"); k = "x"; }
  set("vcf", `<div class="st ${k}">${h(t)}</div><div class="vr">${key("deaf", c.deaf ? "deaf" : "ear", T("vc_k_ear"), c.deaf ? "w" : "")}${key("call", "add", T("vc_k_add"))}${on ? key("mic", "mic", T("vc_k_close"), "m") : key("mic", "off", T("vc_k_open"), "m x")}${g ? key("small", "down", T("vc_k_small")) : key("chat", "chat", T("vc_k_chat"))}${key("end", "end", T(g ? "vc_k_out" : "vc_k_end"), "e")}</div>`);
}
/* the green strip above the lower bar; in a chat or over a game only its microphone, small, at the top */
function mini() {
  let e = $("vcmin"); const c = C, on = !!c && !!c.view && !c.open; document.documentElement.classList.toggle("vcon", on); if (!on) { if (e) e.remove(); return; }
  const pill = !!(MAF || RM), v = c.view; if (!e) { e = document.createElement("div"); e.id = "vcmin"; e.addEventListener("click", tap); }
  const home = pill ? document.body : document.querySelector(".dock"); if (e.parentNode !== home) pill ? home.append(e) : home.insertBefore(e, home.querySelector(".tab"));
  e.className = "vmin" + (pill ? " pill" : ""); if (pill) { const f = parseFloat(getComputedStyle($("fsp")).height) || 0; e.style.top = (f > 60 ? f - 40 : MAF ? 6 : 14) + "px"; } else e.style.top = "";
  const n = Object.keys(v.p).length, w = c.who && v.p[c.who], a = w ? c.who : others()[0] || v.me, g = c.key[0] === "g", nm = g ? T("vc_t") + " " + v.title : pair() ? T("vc_with", {n: (v.p[others()[0]] || c.other || {n: c.title}).n}) : T("vc_gcall");
  set("vcmin", face(v.p[a], a) + `<div class="tx" role="button" data-v="open"><b dir="auto">${h(nm)}</b><small dir="auto">${h((w ? T("vc_talks", {n: w.n}) : T("vc_calm")) + (g ? " · " + T("vc_n", {n: n}) : ""))}</small></div><div class="k ${c.mic ? "" : "x"}" role="button" data-v="mic" aria-label="${h(T(c.mic ? "vc_k_close" : "vc_k_open"))}">${S(IC[c.mic ? "mic" : "off"])}</div><div class="k o" role="button" data-v="open" aria-label="${h(nm)}">${S(IC.ear)}</div><div class="k r" role="button" data-v="end" aria-label="${h(T("vc_k_out"))}">${S(IC.end)}</div>`);
}
function small() { const c = C; if (!c) return; if (!c.view) { leave(); return; } c.open = false; const x = $("vcx"); if (x) x.remove(); VBK = null; back(); mini(); }
function show() { const c = C; if (!c) return; if (MAF) { toast(T("vc_game")); return; } if ($("sheet").classList.contains("on")) closeSheet(); c.open = true; draw(); }
const back = () => { tgBack(VBK || (RM ? roomBack : null)); if (!VBK && !RM && !MAF) try { TG.enableVerticalSwipes(); } catch (e) {} };
function second() { const c = C; if (!c) return; if (c.open) line(); if (c.who && !talks(c.who)) { c.who = 0; hero(); mini(); } if (c.open) rings();
  if (pair() && c.alone && !c.met && Date.now() - c.alone > 60000) { leave(); toast(T("vc_noans")); } }

/* ---- taps ---- */
const DO = {
  mic, end: () => { haptic("medium"); leave(); }, small, open: show,
  deaf: () => { const c = C; c.deaf = !c.deaf; haptic(); plan(c); foot(); },
  chat: () => { const c = C, id = c.key.slice(2); small(); if (!RM || RM.id !== id) { go("pc"); openRoom(id); } mini(); },
  seat: async b => { const c = C, n = Number(b.dataset.n); if (c.view.p[c.view.me].seat === n) return; haptic(); try { const r = await send("seat", {n}); if (!r.ok) toast(words(r.err)); } catch (e) { toast(T("vc_net")); } },
  who: b => person(Number(b.dataset.u)), call: invite,
};
function tap(e) { if (!C) return; C.voice.unlock(); const b = e.target.closest("[data-v]"); if (!b || !C.view && b.dataset.v !== "end") return; const f = DO[b.dataset.v]; if (f) f(b); }
const row = (ic, t, act, red) => `<div class="row" role="button" data-w="${act}"><div class="ic"${red ? ' style="background:#FFE6E3;color:var(--red2)"' : ""}>${S(IC[ic])}</div><div class="lbl">${h(t)}</div></div>`;
function person(u) {
  const c = C, p = c.view.p[u]; if (!p) return; haptic(); if (u === c.view.me) { mic(); return; } const m = c.mute.has(u), boss = c.view.boss;
  sheet(p.n, row(m ? "ear" : "deaf", T(m ? "vc_unmute" : "vc_mute"), "mute") + (boss ? row(p.h ? "mic" : "off", T(p.h ? "vc_free" : "vc_hush"), p.h ? "free" : "hush") + row("out", T("vc_kick"), "out", 1) : ""), async w => {
    if (w === "mute") { m ? c.mute.delete(u) : c.mute.add(u); if (C === c) { plan(c); seats(); } return; }
    try { const r = await send("admin", {to: u, do: w}); if (!r.ok) toast(words(r.err)); } catch (e) { toast(T("vc_net")); } });
}
function invite() {
  const c = C, g = c.key[0] === "g"; haptic(); const url = "https://t.me/" + ME.bot + "?startapp=" + (g ? "v_m" + c.key.slice(3) : "p" + c.key.slice(2) + "c");
  const post = async () => { try { const r = await send("call", {}); toast(r.ok ? T(g ? "vc_posted" : "vc_rang") : words(r.err)); } catch (e) { toast(T("vc_net")); } };
  if (!g) { post(); return; }
  sheet(T("vc_k_add"), row("chat", T("vc_post"), "post") + row("add", T("vc_share"), "share"), w => { if (w === "post") return post(); try { TG.openTelegramLink("https://t.me/share/url?url=" + encodeURIComponent(url) + "&text=" + encodeURIComponent(T("vc_t") + " · " + (c.view.title || ""))); } catch (e) {} });
}
function sheet(t, body, f) { openSheet(t, '<div class="card" style="box-shadow:none;margin:0">' + body + "</div>"); VSH = true; $("sheet").querySelector(".bd").onclick = e => { const b = e.target.closest("[data-w]"); if (!b) return; if (C) C.voice.unlock(); VSH = false; closeSheet(); f(b.dataset.w); }; }

/* ---- the list of my groups ---- */
async function pick() {
  if (C) return show(); haptic(); openSheet(T("vc_t"), '<div class="center" id="vcl">…</div>'); let r; try { r = await gfetch(API + "rooms"); } catch (e) { r = null; } const box = $("vcl"); if (!box) return;
  if (!r || !r.ok) { box.textContent = T("vc_net"); return; } if (!r.list.length) { box.textContent = T("vc_none"); return; }
  box.className = ""; box.innerHTML = r.list.map(g => `<div class="vpl" role="button" data-g="${g.id}">${av(g)}<div class="tx"><b dir="auto">${h(g.title)}</b><small class="${g.n ? "g" : ""}">${h(g.n ? T("vc_n", {n: g.n}) : T("vc_empty"))}</small></div>${CV}</div>`).join("");
  box.onclick = e => { const b = e.target.closest("[data-g]"); if (!b) return; const g = r.list.find(x => x.id === Number(b.dataset.g)); closeSheet(); join("g:" + g.id, {title: g.title}); };
}
document.addEventListener("visibilitychange", () => { const c = C; if (!c) return; if (document.hidden) return; c.voice.resume(); awake(true); loop(c, ++c.run); });
addEventListener("pagehide", e => { if (!e.persisted) leave(); });
addEventListener("resize", () => { if (C && !C.open) mini(); });
export const VC = {join, pick, show, leave, mini, get key() { return C ? C.key : ""; }, get busy() { return !!C; }, _: () => C};
