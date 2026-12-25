/* Mafia: what the server says -> what one person sees and may do.  The page keeps no rules of its own: every button comes from `mine.can` of the view. */
import {$, h, rich, ic, IC, A, paint, put, clock, ring, level, quiet, votes, crowd, pic, later} from "./mf.js";
import {t, setLang, lang, has} from "./tr.js";
import {createVoice} from "./mfvoice.js";

const H = (parent !== window && parent.mafiaHost) || window.mafiaHost, API = "/wk/api/s/mf/", ME = Number(H.me.uid), wait = ms => new Promise(z => setTimeout(z, ms));
let V = null, C = null, run = 0, sid = 0, W = 20, off = null, voice = null, CAN = {}, NI = [], vs = {mic: "off", blocked: false, peers: {}};
const U = {mic: false, aim: null, tab: null, bomb: {}, bub: [], line: null, at: 0, fresh: true, unread: 0, sheet: null, sel: null, card: false, flip: false, evs: false, notes: {}, mutes: new Set(), key: "", tot: 1, stage: 0, dealt: ""};
setLang(H.lang); document.documentElement.lang = {fa: "fa-AF", ps: "ps", en: "en"}[lang()]; document.documentElement.dir = lang() === "en" ? "ltr" : "rtl";
const srv = () => Date.now() / 1000 + (off || 0), left = u => u == null ? null : Math.max(0, u - srv()), buzz = k => { try { H.haptic && H.haptic(k); } catch (e) {} };
const P = s => V && V.seats[s], N = s => { const p = typeof s === "object" ? s : P(s); return "\u2068" + String(p ? p.name : "?").replace(/[*{}]/g, "") + "\u2069"; }, names = l => l.map(N).join(lang() === "en" ? ", " : "، ");
const SIDE = {capone: "m", magician: "m", bomber: "m", mafia: "m", zodiac: "z"}, sideOf = r => SIDE[r] || "c", ORDER = ["capone", "magician", "bomber", "mafia", "zodiac", "doctor", "detective", "pro", "gunner", "guard", "ocean", "citizen"];
const RI = {capone: "hat", magician: "wand", bomber: "bomb", mafia: "hat", zodiac: "star", doctor: "med", detective: "check", pro: "shot", gunner: "gun", guard: "shield", ocean: "ocean", citizen: "user"};
/* which cards are dealt to n people (the same table as in the server; only for showing it in the waiting room) */
const DECK = n => { const m = n < 7 ? ["capone"] : n < 11 ? ["capone", "magician"] : n < 15 ? ["capone", "magician", "bomber"] : ["capone", "magician", "bomber", "mafia"], z = n >= 10 ? ["zodiac"] : [], c = ["doctor", "detective"]; if (n >= 6) c.push("pro"); if (n >= 9) c.push("gunner"); if (n >= 10) c.push("guard"); if (n >= 11) c.push("ocean"); while (m.length + z.length + c.length < n) c.push("citizen"); return {m, z, c}; };

/* the frame does not know the notch and the home bar itself: the red page tells them; above an open keyboard there is no home bar */
let tall = 0; const room = () => { const w = document.documentElement.style, s = H.safe || {}; tall = Math.max(tall, innerHeight); w.setProperty("--st", "max(env(safe-area-inset-top,0px)," + (s.top || 0) + "px)"); w.setProperty("--sb", innerHeight < tall - 120 ? "0px" : "max(env(safe-area-inset-bottom,0px)," + (s.bottom || 0) + "px)"); };
room(); addEventListener("resize", room); addEventListener("orientationchange", () => { tall = 0; setTimeout(room, 300); });
let awake = null; async function stayAwake(on) { try { if (on && !awake && navigator.wakeLock) { awake = await navigator.wakeLock.request("screen"); awake.addEventListener("release", () => { awake = null; }); } if (!on && awake) { awake.release(); awake = null; } } catch (e) { awake = null; } }      /* the phone does not go dark in the middle of a game */

/* ---------------- server ---------------- */
async function ask(name, body) { try { return await H.request(API + name, body) || {ok: false, err: "net"}; } catch (e) { return {ok: false, err: "net"}; } }
async function act(a) {
  if (!C) return null; const code = C, r = await ask("act", {code, a, t: U.at}); if (C !== code) return r; if (r.v) take(r.v);
  if (!r.ok) { const e = r.err; if (["no_room", "not_in_room"].includes(e)) gone(e); else if (e === "net" || e === "rate") toast(t("e_" + e)); else if (a.do === "seat") toast(t("e_seat")); else if (["target", "phase", "no", "stock"].includes(e)) toast(t("e_late")); }
  return r;
}
async function loop(g) {      /* one open question at a time; the answer comes when something is new */
  let bad = 0, lost = false; off = null;
  while (g === run) {
    const at = Date.now(); let r = null; try { r = await Promise.race([H.request(API + "state?code=" + C + "&v=" + (V ? V.ver : 0) + "&s=" + sid + "&w=" + W + "&t=" + U.at), wait((W + 8) * 1000).then(() => { throw 0; })]); } catch (e) { const s = (Date.now() - at) / 1000; if (s >= 3 && s < W) W = Math.max(3, Math.floor(s) - 2); }      /* a proxy that cuts long answers: ask for shorter ones */
    if (g !== run) return; if (!r) { if (++bad > 1) banner("recon"); await wait(Math.min(4000, 250 * bad * bad)); continue; }
    if (bad) { bad = 0; banner(); } if (!r.ok) {
      if (r.err === "rate" || r.err === "server") { await wait(2500); continue; } if (r.err !== "not_in_room" || lost) return gone(r.err);
      lost = true; const q = await ask("join", {code: C}); if (g !== run) return; if (!q.ok || !q.v) return gone(q.err === "net" ? r.err : q.err); take(q.v); continue;      /* the phone slept too long and lost its place: come in again as a spectator, once */
    } lost = false;
    if (r.ice && !voice) talkOn(r.ice); for (const m of r.sig || []) if (voice) voice.onSignal({from: m.from, type: m.type, data: m.data}); if (r.s != null) sid = r.s;
    if (r.v) take(r.v); else if (!(r.sig || []).length && Date.now() - at < 700) await wait(1200);
  }
}
function enter(r) { C = r.v.code; sid = 0; V = null; Object.assign(U, {at: 0, fresh: true, unread: 0, bub: [], line: null, aim: null, tab: null, bomb: {}, notes: {}, mic: false, dealt: ""}); $("#home").hidden = true; shut(); if (r.ice) talkOn(r.ice); take(r.v); loop(++run); stayAwake(true); }
let busy = false; const once = async f => { if (busy) return null; busy = true; try { return await f(); } finally { busy = false; } };      /* two quick taps make one table */
async function join(code) { const r = await once(() => ask("join", {code})); if (!r) return; if (r.ok && r.v) return enter(r); if (r.err === "in_room" && r.code) return ingame(r.code); toast(t(has("e_" + r.err) ? "e_" + r.err : "e_net")); if (!C) home(); }
async function create(chat) { const r = await once(() => ask("new", chat ? {chat} : {})); if (!r) return; if (r.ok && r.v) return enter(r); if (r.err === "in_room" && r.code) return ingame(r.code); toast(t(has("e_" + r.err) ? "e_" + r.err : "e_net")); if (!C) home(); }
async function resume(code) { const r = await ask("state?code=" + code + "&v=0"); if (r.ok && r.v) return enter(r); home(); }
function quit() { stayAwake(false); run++; C = null; V = null; if (voice) voice.close(); voice = null; card(false); shut(); $("#net").hidden = true; }
function gone(err) { if (!C) return; quit(); toast(t(has("e_" + err) ? "e_" + err : "e_no_room")); home(); }
const ingame = code => { if (!C) home(); return sheet('<div class="ask"><b>' + h(t("e_in_room")) + '</b><div class="row"><button class="bt q" data-a="shut">' + h(t("no")) + '</button><button class="bt main" data-a="resume" data-v="' + h(code) + '">' + h(t("back")) + "</button></div></div>"); };

/* ---------------- voice ---------------- */
function talkOn(ice) {
  if (voice) return; vs = {mic: "off", blocked: false, peers: {}};
  voice = createVoice({me: ME, ice, send: (to, type, data) => { const go = i => H.request(API + "sig", {code: C, to, type, data}).catch(() => { if (i < 2 && C) setTimeout(() => go(i + 1), 500); }); go(0); }, onLevel: (u, l) => level(u, l),
    onState: s => { const m = vs.mic; vs = s; banner(); if (s.mic === "denied" && m !== "denied") { U.mic = false; toast(t("e_mic")); if (CAN.mic && CAN.mic.cur) act({do: "mic", on: false}); } if (s.mic === "lost" && m !== "lost") toast(t("e_micl")); draw(); }});
  for (const u of U.mutes) voice.mute(u, true);
}
const banner = k => { const e = $("#net"), x = k || (vs.blocked ? "hear" : ""); e.hidden = !x; if (x) e.textContent = t(x); };      /* a line at the top: no connection, or the phone wants a tap before it plays voices */
const onAir = () => !!(V && V.links && (V.links.talk || []).some(u => Number(u) === ME));
const playing = () => !!(V && V.me != null && (V.mine.alive || !!V.out && V.out.seat === V.me) && V.phase !== "lobby" && V.phase !== "over");
function mics() { if (voice) voice.mic(U.mic && onAir(), playing() || U.mic && !!V && (V.phase === "lobby" || V.phase === "over")); }      /* the microphone is only open while the table may hear me; whoever still has a turn to come keeps it ready, for everybody else it is given back to the phone */

/* ---------------- sounds of the game (own ones, short); can be switched off beside the messages ---------------- */
let AC = null, snd = true; const BUF = {}; try { snd = localStorage.getItem("mf_snd") !== "0"; } catch (e) {}
function sounds() {      /* a phone only plays after a tap */
  if (AC) { if (AC.state === "suspended" || AC.state === "interrupted") AC.resume().catch(() => {}); return; } const K = window.AudioContext || window.webkitAudioContext; if (!K) return; try { AC = new K(); } catch (e) { return; }
  for (const n of ["turn", "tick", "vote", "click", "shot", "boom", "bomb", "safe", "night", "morning", "dead", "win", "lose", "card", "msg"]) fetch(A + "s/" + n + ".mp3").then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => AC.decodeAudioData(b, ok, no))).then(b => { BUF[n] = b; }).catch(() => {});
}
function play(n, v = 1) { if (!snd || !AC || !BUF[n] || document.hidden || AC.state !== "running") return; try { const s = AC.createBufferSource(), g = AC.createGain(); s.buffer = BUF[n]; g.gain.value = .6 * v; s.connect(g); g.connect(AC.destination); s.start(); if (window.mfPlayed) window.mfPlayed.push(n); } catch (e) {} }

/* ---------------- a new view ---------------- */
function take(v) {
  if (!v || C !== v.code || V && v.ver < V.ver) return; const o = V; V = v; const old = o && !(v.phase === "deal" && o.phase === "lobby") ? o.say : [], got = new Set(v.say.map(m => m.at + "/" + m.uid)), news = v.say; v.say = old.filter(m => !got.has(m.at + "/" + m.uid)).concat(news).sort((a, b) => a.at - b.at).slice(-80);      /* an answer only brings the texts we do not have yet */
  const d = v.now - Date.now() / 1000; off = off == null ? d : Math.max(off, d);
  CAN = {}; NI = []; for (const c of v.mine.can || []) if (c.do === "night") NI.push(c); else CAN[c.do] = c;
  if (!o || o.phase !== v.phase || o.day !== v.day || o.night !== v.night) changed(o, v); if (U.aim != null && !CAN.shoot) U.aim = null; if (!NI.some(c => c.k === U.tab)) U.tab = NI.length ? NI[0].k : null;
  const mine = x => x && x.turn && x.turn.seat === x.me; if (mine(v) && !(mine(o) && o.turn.kind === v.turn.kind)) { buzz("success"); play("turn"); if (U.card) card(false); if (U.sheet && U.sheet !== "chat") shut(); }
  if (v.vote && o && !(o.vote && o.vote.cand === v.vote.cand)) play("vote", .7); if (v.bomb && v.bomb.step === "end" && o && o.bomb && o.bomb.step !== "end") play(v.bomb.ok ? "safe" : "boom"); if (v.shot && !(o && o.shot)) play("click");
  texts(news); if (voice) { voice.plan({talk: [], next: [], all: [], room: "none", ...v.links}); mics(); } draw();
}
function changed(o, v) {
  U.bomb = {}; U.tab = null; if (v.phase !== "deal") { if (U.card && o && o.phase === "deal") card(false); } else if (v.mine.role && U.dealt !== v.code + v.until) { U.dealt = v.code + v.until; card(true, true); }
  if (o && o.phase !== "over" && v.phase === "lobby") U.notes = {}; if (o && ["night", "morning", "vote", "over"].includes(v.phase)) buzz(v.phase === "over" ? "success" : "light"); if (o) { const w = v.over && v.over.win; play(v.phase === "over" ? v.me == null || w === v.mine.side ? "win" : "lose" : v.phase === "morning" ? (v.died || []).length ? "dead" : "morning" : v.phase === "out" && v.out.seat != null ? "dead" : v.phase === "night" ? "night" : ""); } if (o && U.sheet && U.sheet !== "chat" && (v.phase === "deal" || v.phase === "lobby")) shut();
  if (v.phase === "night") { U.keep = U.mic; U.mic = false; } else if (o && o.phase === "night") { U.mic = !!U.keep; U.keep = false; } if (o && o.phase !== v.phase && (v.phase === "over" || o.phase === "over")) U.mic = false;      /* by night the microphone starts closed, even among the mafia */
}
function texts(l) {
  const was = U.at, first = U.fresh; U.fresh = false; for (const m of l) U.at = Math.max(U.at, m.at); if (first) return;      /* what was written before I came is no news */
  for (const m of l) if (m.at > was && !U.mutes.has(Number(m.uid))) {
    const end = Date.now() + 3500 + m.x.length * 70; if (m.s != null && m.ch !== "dead") U.bub = U.bub.filter(b => b.s !== m.s).slice(-2).concat({s: m.s, x: m.x, end}); else U.line = {name: m.name, x: m.x, end}; if (Number(m.uid) !== ME) { if (U.sheet !== "chat") U.unread++; play("msg"); }
  }
}

/* ---------------- what is on the screen ---------------- */
const bt = (cls, i, txt, a, x = "") => '<button class="bt ' + cls + '" data-a="' + a + '"' + x + ">" + (i ? ic(IC[i]) : "") + (txt ? "<span>" + h(txt) + "</span>" : "") + "</button>";
const role = () => V.mine.role ? bt("rc", "eye", t("b_role"), "card") : bt("rc", "book", t("b_roles"), "guide"), mb = cls => { const on = U.mic && vs.mic === "on"; return bt("mi " + cls + (on ? " on" : "") + (vs.mic === "asking" ? " off" : ""), on ? "mic" : "nomic", t(cls === "s" ? "b_micx" : on ? "b_micon" : "b_mic"), "mic"); };
const talkRoom = () => { const c = CAN.say; return c ? bt("q grow", "chat", t(c.to === "mafia" ? "b_tchat" : c.to === "dead" ? "b_wchat" : "chat"), "chat") : ""; };
const plate = (a, b, cls = "", i = "") => '<div class="pl ' + cls + '">' + (i ? '<i class="pi">' + ic(IC[i]) + "</i>" : "") + (a ? "<b>" + rich(a) + "</b>" : "") + (b ? "<span>" + rich(b) + "</span>" : "") + "</div>";
const living = v => v.seats.filter(p => p && p.alive).length;
function model() {
  const v = V, n = v.opts.size || v.seats.length, g = v.phase, m = v.mine, seats = [];
  for (let s = 0; s < n; s++) { const p = v.seats[s]; seats.push(p ? {uid: p.uid, name: p.name, pic: p.pic, out: !p.alive, off: !p.on && p.alive, me: s === v.me, cls: U.notes[p.uid] ? "n" + U.notes[p.uid] : "", tag: p.side && !p.alive ? [t("was_" + p.side), p.side] : null, chip: null} : null); }
  const X = {n, lobby: g === "lobby", night: g === "night", seats, on: null, mid: "", say: U.bub, lines: [], strip: null, title: "", sub: "", until: v.until, tip: "", tabs: "", row: [role()], total: 0};
  X.cls = (s, c) => { if (seats[s]) seats[s].cls += " " + c; }; X.chip = (s, k, l, b) => { if (seats[s]) seats[s].chip = [k, l || "", b]; }; X.tag = (s, a, b) => { if (seats[s]) seats[s].tag = [a, b]; };
  if (v.bomb && g !== "bomb") X.chip(v.bomb.t, "bomb"); (PH[g] || PH.none)(X, v, m);
  if (g !== "lobby" && g !== "over" && g !== "deal" && !m.alive) { if (!CAN.done) { if (!X.tip) X.tip = v.me == null ? v.links && v.links.deaf ? t("deaf") : t("watch") : t("dead"); X.row = [role(), talkRoom()]; } }
  X.row = X.row.filter(Boolean); if (X.row.length === 1 && g !== "deal") X.row.push(bt("q grow", "chat", t("chat"), "chat"));      /* never a lonely button */
  if (U.line && Date.now() < U.line.end) { const x = "*" + N(U.line) + "* " + U.line.x.replace(/\*/g, ""); if (X.strip) X.mid += '<div class="ln">' + rich(x) + "</div>"; else X.tip = x; } return X;
}
const PH = {
  none() {},
  lobby(X, v) {
    const n = v.seats.filter(Boolean).length, free = X.n - n, host = v.host === ME, sit = v.me != null, d = DECK(Math.max(4, n)), boss = [...v.seats, ...v.watch].find(p => p && p.uid === v.host);
    X.title = t("table"); X.sub = t("l_sub", {n, f: free}); X.strip = v.watch; X.until = null; for (let s = 0; s < X.n; s++) { const p = v.seats[s]; if (p && p.uid === v.host) X.tag(s, t("ishost"), "h"); if (p && p.mic) X.chip(s, "mic"); }
    X.mid = '<div class="hint">' + rich(!sit && free ? t("l_hint") : !sit && !host ? t("l_full") : n < 4 ? t("l_few") : host ? t("l_ready", {n, m: d.m.length, c: d.c.length}) + (d.z.length ? t("l_z") : "") : t("l_wait", {x: boss ? N(boss) : "?"})) + '</div><button class="cd" data-a="code">' + h(t("l_code")) + " <b>" + v.code + "</b>" + ic(IC.copy) + "</button>";
    X.row = CAN.start || host && sit ? [bt("main" + (CAN.start ? "" : " off"), "", t("b_start"), "start"), mb("s"), sit ? bt("q s", "stand", t("b_stand"), "stand") : "", bt("iv s", "inv", t("b_inv"), "invite")] : sit ? [bt("iv", "inv", t("b_invite"), "invite"), mb(""), bt("q s", "stand", t("b_stand"), "stand"), bt("rc", "book", t("b_roles"), "guide")] : [bt("iv", "inv", t("b_invite"), "invite"), mb(""), bt("rc", "book", t("b_roles"), "guide")];
  },
  deal(X, v, m) { X.title = t("deal"); X.sub = t("deal_s"); X.total = 12; if (!m.role) { X.title = t("table"); X.sub = t("deal_w"); X.mid = plate(t("deal_w"), "", "", "book"); X.row = [role(), talkRoom()]; } else X.tip = t("deal_tip"); },
  talk(X, v, m) {
    const T = v.turn; if (!T) return; const s = T.seat, mine = s === v.me, k = T.kind, x = N(s), day = v.day ? t("day", {d: v.day}) : t("intro"); X.on = {s}; X.until = T.until; X.total = k === "talk" ? v.day ? v.opts.talk : 20 : k === "chal" ? v.opts.talk > 30 ? 30 : 20 : k === "def" ? v.opts.talk : 15;
    X.title = mine && k === "talk" ? day + " · " + t("turn_me") : k === "talk" ? day + " · " + t("turn", {x}) : t(k, {x}); X.sub = T.skip ? t("away", {x}) : k === "chal" && T.by != null ? t("chal_by", {x: N(T.by)}) : t("talk_s", {n: s + 1, a: living(v)});
    for (const q in v.signs || {}) X.chip(q, v.signs[q] > 0 ? "up" : "dn"); for (const q of v.hands || []) X.chip(q, "hd", t("hd")); if (v.given != null) { X.chip(v.given, "hd", t("hd")); X.cls(v.given, "giv"); } for (const q of v.def || []) if (q !== s) X.cls(q, "cand");
    if (v.shot) return shot(X, v);
    if (mine) {
      if (U.aim != null) { X.tip = t("aim"); for (let q = 0; q < X.n; q++) if (X.seats[q] && !CAN.shoot.t.includes(q)) X.cls(q, "pale"); if (U.aim >= 0) X.cls(U.aim, "tgt"); X.row = [bt("q", "x", t("no"), "noaim"), bt("main" + (U.aim < 0 ? " off" : ""), "shot", U.aim < 0 ? t("shoot") : t("shoot_x", {x: N(U.aim)}), "fire")]; return; }
      X.tip = CAN.give ? t("tip_give") : v.given != null ? t("tip_given", {x: N(v.given)}) : U.mic && vs.mic === "on" ? t("tip_on") : t("tip_off"); if (CAN.give) for (const q of CAN.give.t) X.cls(q, "wnt");
      X.row = [role(), mb("grow"), CAN.say ? bt("q s", "pen", t("write"), "chat") : "", CAN.shoot ? bt("dn s", "gun", t("shoot"), "aim") : "", CAN.done ? bt("up s", "ok", t("done"), "done") : ""];
    } else if (m.alive) {
      const i = (T.left || []).indexOf(v.me); X.tip = m.gun ? t("tip_gun") : k !== "talk" && i < 0 ? "" : i === 0 ? t("tip_1") : i > 0 ? t("tip_n", {n: i + 1}) : t("tip_0"); const c = CAN.sign && CAN.sign.cur;
      if (CAN.sign) X.row = [role(), bt("up" + (c === 1 ? " sel" : ""), "up", t("up"), "sign", ' data-v="1"'), bt("dn" + (c === -1 ? " sel" : ""), "dn", t("dn"), "sign", ' data-v="-1"')]; if (CAN.hand) X.row.push(bt("hd" + (CAN.hand.cur ? " sel" : ""), "hd", t("hd"), "hand"));
    }
  },
  defence(X, v, m) { PH.talk(X, v, m); }, last(X, v, m) { PH.talk(X, v, m); if (v.out && v.out.seat != null) X.cls(v.out.seat, "bye"); },
  bomb(X, v) {
    const b = v.bomb, x = N(b.t); X.title = t("bomb_t", {x}); X.chip(b.t, b.step === "end" && b.ok ? "save" : "bomb"); X.total = {guard: 10, code: 15, end: 6}[b.step];
    if (b.step === "end") { X.sub = t("bomb_k", {c: b.code}); X.mid = plate(t(b.ok ? "bomb_y" : "bomb_n"), t("bomb_k", {c: b.code}), b.ok ? "c" : "m", b.ok ? "ok" : "bomb"); if (!b.ok) X.cls(b.who, "died"); return; }
    X.on = {s: b.who != null ? b.who : b.t, acc: true}; if (b.step === "guard") { X.sub = t("bomb_g"); X.mid = plate(t("bomb_t", {x}), t("bomb_g"), "beat", "bomb"); if (CAN.shield) X.row.push(bt("main grow", "shield", t("shield"), "shield")); return; }
    X.sub = b.who === v.me ? t("bomb_me") : t("bomb_c", {x: N(b.who)}); X.mid = CAN.code ? '<div class="kp"><b>' + h(t("bomb_me")) + "</b><div>" + CAN.code.codes.map(c => '<button data-a="defuse" data-v="' + c + '">' + c + "</button>").join("") + "</div></div>" : plate(t("bomb_c", {x: N(b.who)}), "", "beat", "bomb");
  },
  vote(X, v) {
    const o = v.vote, x = N(o.cand), me = o.cand === v.me; X.on = {s: o.cand, acc: true}; X.title = me ? t("vote_me") : t("vote_t", {x}); X.sub = t("vote_s"); X.hot = true; X.total = living(v) <= 8 ? 5 : 4; for (const s of o.hands) X.chip(s, "vt"); X.mid = votes(o.hands.length, o.need, t("of", {n: o.need}));
    X.tip = me ? t("vote_y") : t("vote_n", {n: o.need}); if (CAN.vote) X.row.push(bt("main grow" + (CAN.vote.cur ? " sel" : ""), CAN.vote.cur ? "ok" : "hd", CAN.vote.cur ? t("vote_x") : t("vote_b", {x}), "vote"));
  },
  vote2(X, v) {
    const o = v.vote2, c = CAN.vote2; X.hot = true; if (o.nap) { X.total = 12; X.title = t("nap_t"); X.sub = c ? t("nap_s") : t("nap_w"); X.mid = plate(t("nap_t"), c ? t("nap_s") : t("nap_w"), "", "eye"); for (const s of v.def) X.cls(s, "cand"); if (c && c.cur != null) { X.chip(c.cur, "vt"); X.tip = t("nap_y", {x: N(c.cur)}); } return; }
    const d = v.def[0], x = N(d); X.total = 8; X.on = {s: d, acc: true}; X.title = t("fin_t", {x}); X.sub = t("vote_s"); X.tip = d === v.me ? t("vote_y") : t("fin_n", {n: o.need}); for (const s of o.hands || []) X.chip(s, "vt"); X.mid = votes((o.hands || []).length, o.need, t("of", {n: o.need}));
    if (c) X.row.push(bt("main grow" + (c.cur != null ? " sel" : ""), c.cur != null ? "ok" : "hd", c.cur != null ? t("vote_x") : t("vote_b", {x}), "vote2"));
  },
  out(X, v) { const o = v.out, s = o.seat; X.title = t("out_t"); X.total = s == null ? 5 : 8; X.sub = s == null ? t("out_0") : t("out_x", {x: N(s)}); for (const q of o.totals || []) if (q.n) X.chip(q.s, "cnt", "", q.n); const p = P(s); X.mid = plate(X.sub, p && p.side ? t("was_" + p.side) : "", s == null ? "" : p && p.side || "m", s == null ? "ok" : "out"); if (s != null) X.cls(s, "died"); },
  morning(X, v) { const d = v.died || []; X.total = 8; X.title = t("morn", {d: v.day}); X.sub = v.day === 1 && !v.night ? t("morn_a") : !d.length ? t("morn_0") : d.length === 1 ? t("morn_1", {x: N(d[0])}) : t("morn_n", {n: d.length}); for (const s of d) { X.cls(s, "died"); X.chip(s, "skull"); } X.mid = plate(X.sub, d.length > 1 ? names(d) : v.bomb ? t("bomb_t", {x: N(v.bomb.t)}) : "", d.length ? "m" : "c", d.length ? "skull" : "ok"); },
  chaos(X, v) { X.total = 90; X.title = t("ch_t"); const c = CAN.shake, hs = v.chaos.hands; X.sub = c ? t("ch_s") : t("ch_w"); for (const a in hs) if (hs[a] != null) X.lines.push({a: Number(a), b: hs[a], k: "hand"}); for (let s = 0; s < X.n; s++) if (P(s) && P(s).alive) X.cls(s, "cand"); if (c) { X.tip = c.cur != null ? t("ch_y", {x: N(c.cur)}) : ""; if (c.cur != null) X.chip(c.cur, "hd"); X.row = [role(), mb("grow"), CAN.say ? bt("q s", "pen", t("write"), "chat") : ""]; } },
  night(X, v, m) {
    X.total = v.night ? 35 : v.opts.intro ? 25 : 20; const nt = v.night ? t("night", {d: v.night}) : t("night_0"), team = (m.team || []).filter(q => P(q.s) && P(q.s).alive); X.title = nt; X.sub = t("sleep"); if (!m.alive) return;
    if (m.team) { for (const q of m.team) { X.cls(q.s, "maf"); X.tag(q.s, t("R_" + q.role), "m"); } for (let s = 0; s < X.n; s++) if (X.seats[s] && !X.seats[s].out && !m.team.some(q => q.s === s)) X.cls(s, "slp"); X.title = nt + " · " + t("team_a"); const o = team.filter(q => q.s !== v.me).map(q => q.s); X.sub = v.night ? "" : t("team_0"); X.tip = o.length ? t("only_t", {x: names(o)}) : t("only"); const k = m.picks || {}; if (k.shot != null) X.cls(k.shot, "tgt"); if (k.block != null) X.chip(k.block, "block"); if (k.bomb != null) X.chip(k.bomb, "bomb"); }
    for (const s of m.allies || []) { X.cls(s, "ally"); X.tag(s, t("side_c"), "c"); } for (const q of m.checks || []) if (q.r !== "blocked") X.tag(q.t, t(q.r === "mafia" ? "c_y" : "c_n"), q.r === "mafia" ? "m" : "c");
    const c = NI.find(q => q.k === U.tab); if (!c) { if (m.team) X.row = [role(), mb("grow"), talkRoom()]; else X.row = [role(), '<div class="pk zz"><i>' + ic(IC.moon) + "</i><div><b>" + h(t("sleep")) + "</b><small>" + h(t("sleep_t")) + "</small></div></div>", CAN.say ? bt("q s", "chat", t("chat"), "chat") : ""]; if (m.team && !X.sub) X.sub = t("sleep"); return; }
    X.sub = t("k_" + c.k); if (!m.team) { X.title = nt + " · " + t("R_" + m.role); X.tip = t(has("r1_" + c.k) ? "r1_" + c.k : "only"); } if (c.k === "guns") X.tip = t("gun_tip", {n: Math.max(0, c.stock - (c.real || []).filter(Boolean).length)});
    for (let s = 0; s < X.n; s++) if (X.seats[s] && !X.seats[s].out && !c.t.includes(s) && !(m.team || []).some(q => q.s === s)) X.cls(s, "pale"); else if (c.t.includes(s)) X.cls(s, "free");
    const l = c.k === "bomb" ? U.bomb.t != null ? [U.bomb.t] : c.cur != null ? [c.cur] : [] : Array.isArray(c.cur) ? c.cur : c.cur != null ? [c.cur] : []; l.forEach((s, i) => ["shot", "zod", "pro"].includes(c.k) ? X.cls(s, "tgt") : c.k === "guns" ? X.chip(s, c.real[i] ? "real" : "blank", t(c.real[i] ? "g_r" : "g_b")) : X.chip(s, c.k)); l.forEach(s => X.cls(s, "sel"));
    const code = U.bomb.code || c.code; if (c.k === "bomb" && l.length) X.mid = '<div class="kp"><b>' + h(t("y_bomb0")) + "</b><div>" + c.codes.map(q => '<button class="' + (q === code ? "on" : "") + '" data-a="arm" data-v="' + q + '">' + q + "</button>").join("") + "</div></div>";
    const txt = !l.length ? t(c.n > 1 ? "pick2" : "pick") : c.k === "bomb" ? code ? t("y_bomb", {x: N(l[0]), c: code}) : t("y_bomb0") : t("y_" + c.k, {x: names(l)}), done = l.length && (c.k !== "bomb" || code);
    X.row = [role(), m.team && team.length > 1 ? mb("s") : "", '<div class="pk' + (done ? " on" : "") + '"><i>' + ic(IC[done ? "ok" : {zod: "shot", pro: "shot", guns: "gun"}[c.k] || c.k]) + "</i><div><b>" + h(txt) + "</b>" + (l.length ? "<small>" + h(t("change")) + "</small>" : "") + "</div>" + (l.length ? '<button data-a="unpick" aria-label="' + h(t("no")) + '">' + ic(IC.x) + "</button>" : "") + "</div>"];
    if (NI.length > 1) X.tabs = '<div class="tabs">' + NI.map(q => '<button class="' + (q.k === c.k ? "on" : "") + '" data-a="tab" data-v="' + q.k + '">' + h(t("n_" + q.k)) + (q.cur != null && (!Array.isArray(q.cur) || q.cur.length) ? ic(IC.ok) : "") + "</button>").join("") + "</div>";
  },
  over(X, v) {
    const o = v.over, w = o.win, my = v.mine.side; X.until = null; X.title = t("win_" + w); X.sub = t("over_s"); v.seats.forEach((p, s) => { if (p && o.roles[s]) { X.tag(s, t("R_" + o.roles[s]), sideOf(o.roles[s])); if (sideOf(o.roles[s]) === w) X.cls(s, "win"); if (X.seats[s]) { X.seats[s].out = false; X.seats[s].off = !p.on; } if (p.mic) X.chip(s, "mic"); } });
    X.mid = plate(t("win_" + w), v.me != null && w !== "draw" ? t(my === w ? "you_w" : "you_l") : "", w === "draw" ? "" : w, w === "m" ? "hat" : w === "z" ? "star" : "crown"); if (!CAN.again) X.tip = t("again_w"); X.row = [CAN.again ? bt("main grow", "again", t("again"), "again") : "", bt("rc" + (CAN.again ? "" : " grow"), "book", t(CAN.again ? "story_b" : "story"), "story"), CAN.mic ? mb("s") : "", bt("q s", "out", t("leave"), "back")];
  }
};
function shot(X, v) {      /* a moment of suspense, then the truth */
  const o = v.shot, a = N(o.from), b = N(o.t), done = left(v.until) < 4.4; X.until = v.until; X.total = 6; X.title = t("shot_t"); X.sub = t("shot_s", {a, b}); X.lines = [{a: o.from, b: o.t, k: "shot"}]; X.cls(o.t, "tgt" + (done && o.real ? " died" : "")); if (!done && X.seats[o.t]) { X.seats[o.t].out = false; X.seats[o.t].tag = null; }
  X.mid = done ? plate(t(o.real ? "shot_y" : "shot_n", {b}), o.real && o.side ? t("was_" + o.side) : "", o.real ? "m" : "", o.real ? "skull" : "ok") : plate(t("shot_t"), t("shot_s", {a, b}), "beat", "shot"); X.tip = "";
}
let CK = {}, shown = false;
function draw() {
  if (!V) return; const X = model(), k = [V.phase, V.turn && V.turn.seat + V.turn.kind, V.vote && V.vote.cand, V.bomb && V.bomb.step, V.shot ? 1 : 0, Math.round(X.until || 0)].join(); if (U.key !== k) { U.key = k; U.tot = Math.max(X.total || 0, Math.ceil(left(X.until) || 0)); }
  CK = {until: X.until, hot: X.hot, turn: !!V.turn && !V.shot}; paint(X); $("#bar .t b").textContent = X.title; $("#bar .t small span").textContent = X.sub; $("#bset").hidden = !CAN.opts; const vw = $("#bview"), w = V.watch || []; vw.hidden = X.lobby || !w.length; put(vw, ic(IC.eye) + w.length);
  $("#bchat").classList.toggle("dot", U.unread > 0); put($("#top"), X.strip ? crowd(X.strip, ME, t("aud")) : X.tabs || '<div class="tip">' + rich(X.tip) + "</div>"); put($("#row"), X.row.join("")); if (later) later();
  if (U.sheet === "chat") chatIn(); if (U.sheet === "set") setIn(); if (U.sheet === "aud") audIn(); tick(); if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); }
}
function tick() {
  if (!V) return; quiet(); const l = left(CK.until); clock(CK.until == null ? null : l, U.tot, CK.hot || l != null && l <= 5); if (CK.turn && l != null) ring(l, U.tot); const now = Date.now(), n = U.bub.length; U.bub = U.bub.filter(b => b.end > now); const li = U.line && U.line.end <= now, sh = V.shot && left(V.until) < 4.4 ? 1 : 0;
  if (li) U.line = null; if (n !== U.bub.length || li || sh !== U.stage) { if (sh && !U.stage && V.shot) play(V.shot.real ? "shot" : "click"); U.stage = sh; draw(); }
  const c = l == null ? -1 : Math.ceil(l); if (c !== U.sec) { U.sec = c; if (V.phase === "bomb" && V.bomb.step !== "end") play("bomb", .8); else if (c > 0 && c <= 5 && CK.turn && V.turn && V.turn.seat === V.me) { if (vs.mic === "on" && U.mic) buzz("light"); else play("tick"); } }
}
setInterval(tick, 200);

/* ---------------- taps ---------------- */
function tap(s) {
  const p = P(s); if (V.phase === "lobby" && !p) { if (CAN.seat && CAN.seat.t.includes(s)) { buzz("light"); act({do: "seat", t: s}); } return; } if (!p) return;
  if (U.aim != null && CAN.shoot) { if (CAN.shoot.t.includes(s)) { U.aim = U.aim === s ? -1 : s; buzz("light"); draw(); } return; }
  if (CAN.give && CAN.give.t.includes(s)) { buzz("light"); return act({do: "give", t: s}); }
  if (CAN.vote2 && V.vote2.nap && CAN.vote2.t.includes(s)) { const c = CAN.vote2; c.cur = c.cur === s ? null : s; buzz("light"); draw(); return act({do: "vote2", t: c.cur}); }
  if (CAN.shake && CAN.shake.t.includes(s)) { const c = CAN.shake; c.cur = c.cur === s ? null : s; buzz("light"); draw(); return act({do: "shake", t: c.cur}); }
  if (V.phase === "night" && U.tab) return pick(s); player(s);
}
function pick(s) {
  const c = NI.find(q => q.k === U.tab); if (!c || !c.t.includes(s)) return; buzz("light");
  if (c.k === "bomb") { const was = U.bomb.t != null ? U.bomb.t : c.cur, code = U.bomb.code || c.code; if (was === s) return unpick(); U.bomb = {t: s, code}; draw(); return code ? act({do: "night", k: "bomb", t: s, code}) : null; }
  if (c.k === "guns") { const i = c.cur.indexOf(s), used = c.real.filter(Boolean).length; if (i < 0) { if (c.cur.length >= c.n) { c.cur.shift(); c.real.shift(); } c.cur.push(s); c.real.push(false); } else if (!c.real[i] && used < c.stock) c.real[i] = true; else { c.cur.splice(i, 1); c.real.splice(i, 1); } draw(); return act({do: "night", k: "guns", t: c.cur.length ? c.cur : null, real: c.real}); }
  if (Array.isArray(c.cur)) { const i = c.cur.indexOf(s); if (i >= 0) c.cur.splice(i, 1); else { if (c.cur.length >= c.n) c.cur.shift(); c.cur.push(s); } draw(); return act({do: "night", k: c.k, t: c.cur.length ? c.cur : null}); }
  c.cur = c.cur === s ? null : s; if (V.mine.picks && (c.k === "shot" || c.k === "block")) V.mine.picks[c.k] = c.cur; draw(); return act({do: "night", k: c.k, t: c.cur});
}
function unpick() { const c = NI.find(q => q.k === U.tab); if (!c) return; if (Array.isArray(c.cur)) c.cur.length = 0; else c.cur = null; if (c.real) c.real.length = 0; if (V.mine.picks && c.k in V.mine.picks) V.mine.picks[c.k] = null; U.bomb = {}; draw(); return act({do: "night", k: c.k, t: null}); }
const hold = (box, on, me) => { const l = box.hands || (box.hands = []), i = l.indexOf(me); if (on && i < 0) l.push(me); if (!on && i >= 0) l.splice(i, 1); };
const DO = {
  back, shut, chat: () => chat(), set: () => sheetSet(), aud: () => sheetAud(), guide: () => guide(), story: () => story(), card: () => card(!U.card), shutcard: () => { if (V && V.phase === "deal" && !U.flip) { U.flip = true; $("#card .rc3").classList.add("flip"); buzz("light"); play("card"); } else card(false); },
  mic: () => { U.mic = !(U.mic && vs.mic === "on"); buzz("light"); if (!voice) return; if (U.mic && !CAN.mic && (V.phase === "lobby" || V.phase === "over")) { U.mic = false; return toast(t("e_mics")); } voice.unlock(); if (U.mic) voice.mic(true); if (CAN.mic) act({do: "mic", on: U.mic}); else mics(); draw(); },
  code: async () => { try { await navigator.clipboard.writeText(V.code); } catch (e) { const i = document.createElement("input"); i.value = V.code; document.body.appendChild(i); i.select(); try { document.execCommand("copy"); } catch (x) {} i.remove(); } toast(t("copied")); },
  invite: () => H.share && H.share(t("share", {c: V.code}), "https://t.me/" + H.bot + "?startapp=mafia_" + V.code), start: () => { if (CAN.start) act({do: "start"}); else toast(t("l_few").replace("\n", " ")); }, stand: () => act({do: "stand"}), again: () => act({do: "again"}), done: () => act({do: "done"}), shield: () => act({do: "shield"}),
  sign: b => { if (!CAN.sign) return; const x = Number(b.dataset.v), c = CAN.sign; c.cur = c.cur === x ? 0 : x; V.signs = {...V.signs}; if (c.cur) V.signs[V.me] = c.cur; else delete V.signs[V.me]; buzz("light"); draw(); act({do: "sign", v: c.cur}); },
  hand: () => { const c = CAN.hand; if (!c) return; c.cur = !c.cur; hold(V, c.cur, V.me); buzz("light"); draw(); act({do: "hand", on: c.cur}); },
  vote: () => { const c = CAN.vote; if (!c) return; c.cur = !c.cur; hold(V.vote, c.cur, V.me); buzz("light"); draw(); act({do: "vote", t: c.t[0], on: c.cur}); }, vote2: () => { const c = CAN.vote2; if (!c) return; c.cur = c.cur == null ? c.t[0] : null; hold(V.vote2, c.cur != null, V.me); buzz("light"); draw(); act({do: "vote2", t: c.cur}); },
  aim: () => { U.aim = -1; draw(); }, noaim: () => { U.aim = null; draw(); }, fire: () => { if (U.aim >= 0) { const s = U.aim; U.aim = null; buzz("heavy"); act({do: "shoot", t: s}); } }, defuse: b => { buzz("light"); act({do: "code", code: Number(b.dataset.v)}); },
  arm: b => { const c = NI.find(q => q.k === "bomb"); if (!c) return; const s = U.bomb.t != null ? U.bomb.t : c.cur; U.bomb = {t: s, code: Number(b.dataset.v)}; buzz("light"); draw(); act({do: "night", k: "bomb", t: s, code: U.bomb.code}); }, tab: b => { U.tab = b.dataset.v; draw(); }, unpick,
  resume: b => { shut(); resume(b.dataset.v); }, make: () => { buzz("light"); create(Number(H.start && H.start.g) || 0); }, join: () => { const c = $("#hc").value.toUpperCase().replace(/[^A-Z0-9]/g, ""); if (c.length !== 6) return toast(t("e_code")); $("#hc").blur(); join(c); }, room: b => join(b.dataset.v),
  snd: b => { snd = !snd; try { localStorage.setItem("mf_snd", snd ? "1" : "0"); } catch (e) {} b.innerHTML = ic(IC[snd ? "loud" : "still"]); toast(t(snd ? "snd_1" : "snd_0")); play("msg"); },
  leave: async () => { const c = C; shut(); const p = ask("act", {code: c, a: {do: "leave"}}); quit(); home(); await p; }, send: () => sendText(), ev: b => { U.evs = b.dataset.v === "1"; chatIn(true); },
  opt: b => { const [k, x] = b.dataset.v.split("="); act({do: "opts", opts: {[k]: x === "null" ? null : x === "true" ? true : x === "false" ? false : Number(x)}}); }, mute: b => { const u = Number(b.dataset.v), on = !U.mutes.has(u); on ? U.mutes.add(u) : U.mutes.delete(u); if (voice) voice.mute(u, on); shut(); },
  note: b => { const [u, k] = b.dataset.v.split("="); if (U.notes[u] === k) delete U.notes[u]; else U.notes[u] = k; shut(); draw(); }, kick: b => { shut(); act({do: "kick", u: Number(b.dataset.v)}); }, boss: b => { shut(); act({do: "host", u: Number(b.dataset.v)}); }
};
document.addEventListener("click", e => { if (voice) voice.unlock(); sounds(); const b = e.target.closest("[data-a]"); if (b) { const f = DO[b.dataset.a]; if (f) f(b); return; } const s = e.target.closest(".seat"); if (s && V) tap(Number(s.dataset.s)); }, true);
document.addEventListener("pointerdown", e => { if (e.target.closest("#cs")) e.preventDefault(); });      /* sending keeps the keyboard */
function back() { if (U.sheet) return shut(); if (U.card) return card(false); if (U.aim != null) { U.aim = null; return draw(); } if (!V) return H.close && H.close(); if (V.phase !== "lobby" && V.phase !== "over" && V.mine.alive && V.me != null) return sheet('<div class="ask"><b>' + h(t("lv_t")) + "</b><p>" + h(t("lv_s")) + '</p><div class="row"><button class="bt q" data-a="leave">' + h(t("lv_y")) + '</button><button class="bt main" data-a="shut">' + h(t("lv_n")) + "</button></div></div>"); DO.leave(); }

/* ---------------- role card ---------------- */
const art = r => '<img src="' + A + "roles/" + r + '.webp" alt="" onerror="this.remove()">' + ic(IC[RI[r]]);
function card(on, deal) {
  const e = $("#card"); clearTimeout(U.ct); U.card = !!on; if (!on) { e.hidden = true; return; } const m = V.mine, r = m.role; if (!r) { U.card = false; return; } U.flip = !deal; const L = [], tag = (a, l) => L.push("<p><small>" + h(a) + "</small>" + l + "</p>"), who = l => l.map(s => "<b>" + (P(s) ? s + 1 + " " + h(P(s).name) : "?") + "</b>").join("");
  if (m.team && m.team.length > 1) tag(t("r_team"), m.team.filter(q => q.s !== V.me).map(q => "<b>" + (q.s + 1) + " " + h(P(q.s) ? P(q.s).name : "?") + " · " + h(t("R_" + q.role)) + "</b>").join("")); if (m.allies && m.allies.length) tag(t("r_ally"), who(m.allies));
  if (m.checks && m.checks.length) tag(t("r_checks"), m.checks.map(q => '<b class="' + q.r + '">' + (q.t + 1) + " " + h(P(q.t) ? P(q.t).name : "?") + " · " + h(t(q.r === "mafia" ? "c_y" : q.r === "clean" ? "c_n" : "c_0")) + "</b>").join("")); if (m.gun) L.push("<p>" + h(t("r_gun")) + "</p>");
  if (m.bomb) L.push("<p>" + h(t("r_code", {c: m.bomb.code})) + "</p>"); const f = m.left || {}; for (const [k, q] of [["guns", "r_stock"], ["ocean", "r_wakes"], ["self", "r_self"], ["bomb", "r_bomb"]]) if (f[k] != null) L.push("<p>" + h(t(q, {n: f[k]})) + "</p>");
  e.innerHTML = '<div class="bk" data-a="shutcard"></div><div class="rc3 ' + m.side + (deal ? "" : " flip") + '" data-a="shutcard"><div class="rf"><div class="ra">' + art(r) + '</div><div class="rx"><small>' + h(t("side_" + m.side)) + "</small><h2>" + h(t("R_" + r)) + "</h2><p>" + h(t("D_" + r)) + "</p>" + (L.length ? '<div class="ri">' + L.join("") + "</div>" : "") + '</div></div><div class="rb">' + ic(IC.eye) + "</div></div><small class=\"cl\">" + h(t(deal ? "deal_tip" : "r_close")) + "</small>"; e.hidden = false;
  if (deal) U.ct = setTimeout(() => { if (U.card && !U.flip) DO.shutcard(); }, 2600);
}

/* ---------------- sheets ---------------- */
function sheet(html, name) { U.sheet = name || "x"; const s = $("#sheet"); $(".sh", s).className = "sh " + (name || ""); $(".sh", s).innerHTML = '<i class="gr"></i>' + html; s.hidden = false; }
function shut() { if (U.sheet === "chat") U.unread = 0; U.sheet = null; const s = $("#sheet"); if (s.contains(document.activeElement)) document.activeElement.blur(); s.hidden = true; if (V) $("#bchat").classList.toggle("dot", U.unread > 0); }
(() => { let y = null, d = 0; const s = $("#sheet .sh"); s.addEventListener("touchstart", e => { const l = e.target.closest(".sc"); y = l && l.scrollTop > 0 || e.target.closest("input") ? null : e.touches[0].clientY; d = 0; }, {passive: true}); s.addEventListener("touchmove", e => { if (y == null) return; d = Math.max(0, e.touches[0].clientY - y); s.style.transform = d > 4 ? "translateY(" + d + "px)" : ""; }, {passive: true}); s.addEventListener("touchend", () => { s.style.transform = ""; if (y != null && d > 90) shut(); y = null; }); })();
function chat() { if (!V) return; U.evs = false; U.unread = 0; sheet('<div class="ct"><button data-a="ev" data-v="0">' + h(t("chat")) + '</button><button data-a="ev" data-v="1">' + h(t("ev")) + '</button><button class="sn" data-a="snd" aria-label="' + h(t("snd")) + '">' + ic(IC[snd ? "loud" : "still"]) + '</button></div><div class="cl2 sc" id="cl"></div><div class="ci"><input id="ci" maxlength="160" autocomplete="off" enterkeyhint="send" dir="auto"><button id="cs" data-a="send" aria-label="' + h(t("send")) + '">' + ic('<path d="M12 20V5M5.500 11.500L12 5l6.500 6.500"/>') + "</button></div>", "chat"); $("#ci").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); sendText(); } }); chatIn(true); if (CAN.say && V.turn && V.turn.seat === V.me) $("#ci").focus(); }
function chatIn(end) {
  const l = $("#cl"), i = $("#ci"); if (!l) return; const near = end || l.scrollHeight - l.scrollTop - l.clientHeight < 60, chs = new Set(V.say.map(m => m.ch)); $(".ct button:nth-child(1)").className = U.evs ? "" : "on"; $(".ct button:nth-child(2)").className = U.evs ? "on" : "";
  const c = CAN.say; $(".ci").hidden = U.evs; i.disabled = !c; i.placeholder = t(c ? "w_" + c.to : "c_wait");
  if (put(l, U.evs ? (V.log || []).map(x => "<p class=\"ev\"><small>" + h(when(x.at)) + "</small>" + h(logline(x)) + "</p>").join("") || '<p class="mt">' + h(t("morn_a")) + "</p>" : V.say.filter(m => !U.mutes.has(Number(m.uid))).map(m => { const p = [...V.seats, ...V.watch].find(q => q && q.uid === m.uid); return '<div class="ms' + (Number(m.uid) === ME ? " me" : "") + " " + m.ch + '">' + pic(p || {uid: m.uid, name: m.name}) + '<div><small dir="auto">' + (m.s != null ? "<b>" + (m.s + 1) + "</b> " : "") + h(m.name) + (chs.size > 1 ? " · " + h(t("ch_" + m.ch)) : "") + '</small><p dir="auto">' + h(m.x) + "</p></div></div>"; }).join("") || '<p class="mt">' + h(t("c_none")) + "</p>") && near || end) l.scrollTop = 1e6;
}
async function sendText() { const i = $("#ci"), x = i && i.value.trim(); if (!x || !CAN.say) return; i.value = ""; const r = await act({do: "say", text: x}); if (r && !r.ok && $("#ci") && !$("#ci").value) $("#ci").value = x; if ($("#cl")) $("#cl").scrollTop = 1e6; }
const seg = (k, cur, l) => '<div class="sg3">' + l.map(([x, txt]) => '<button class="' + (x === cur ? "on" : "") + '" data-a="opt" data-v="' + k + "=" + x + '">' + h(txt) + "</button>").join("") + "</div>";
function sheetSet() { if (!CAN.opts) return; sheet('<h3>' + h(t("s_t")) + '</h3><div class="sc" id="si"></div>', "set"); setIn(); }
function setIn() {
  const o = CAN.opts, e = $("#si"); if (!o) return shut(); const c = o.cur, n = Math.max(4, V.seats.filter(Boolean).length), d = DECK(n), auto = V.opts.auto !== false && c.intro == null, yes = [[true, t("s_on")], [false, t("s_off")]];
  put(e, "<label>" + h(t("s_size")) + "</label>" + seg("size", c.size, (o.size || [6, 8, 10, 12, 14, 16]).map(x => [x, x])) + "<label>" + h(t("s_talk")) + "</label>" + seg("talk", c.talk, o.talk.map(x => [x, x])) + "<label>" + h(t("s_intro")) + "</label>" + seg("intro", auto ? null : c.intro, [[null, t("s_auto")], ...yes]) + "<label>" + h(t("s_rev")) + "</label>" + seg("reveal", c.reveal, yes) +
    "<label>" + h(t("s_deck", {n})) + '</label><div class="dk">' + ["m", "z", "c"].flatMap(s => [...new Set(d[s])].map(r => '<span class="' + s + '">' + h(t("R_" + r)) + (d[s].filter(q => q === r).length > 1 ? " ×" + d[s].filter(q => q === r).length : "") + "</span>")).join("") + "</div>");
}
function sheetAud() { if (!V) return; sheet('<h3>' + h(t("aud")) + '</h3><div class="sc ul" id="ai"></div>', "aud"); audIn(); }
function audIn() { const host = V.host === ME && CAN.kick; put($("#ai"), V.watch.map(p => '<div class="ur">' + pic(p) + '<b dir="auto">' + h(p.name) + (p.uid === V.host ? " · " + h(t("ishost")) : "") + "</b>" + (host && p.uid !== ME ? '<button data-a="kick" data-v="' + p.uid + '">' + h(t("kick")) + "</button>" : "") + "</div>").join("") || '<p class="mt">0</p>'); }
function player(s) {
  const p = P(s), me = s === V.me, k = CAN.kick && !me, n = U.notes[p.uid], g = V.phase !== "lobby" && V.phase !== "over"; sheet('<div class="pu">' + pic(p) + '<h3 dir="auto">' + h(p.name) + "</h3><small>" + (s + 1) + " · " + h(t(!p.on ? "off" : p.alive ? "alive" : "isout")) + (p.uid === V.host ? " · " + h(t("ishost")) : "") + "</small></div>" +
    (me ? V.phase === "lobby" ? '<div class="row">' + bt("q", "stand", t("b_stand"), "stand") + "</div>" : "" : (g ? "<label>" + h(t("note")) + '</label><div class="row nt"><button class="bt nr' + (n === "r" ? " sel" : "") + '" data-a="note" data-v="' + p.uid + '=r">' + h(t("nt_r")) + '</button><button class="bt ng' + (n === "g" ? " sel" : "") + '" data-a="note" data-v="' + p.uid + '=g">' + h(t("nt_g")) + "</button></div>" : "") +
      '<div class="row"><button class="bt q" data-a="mute" data-v="' + p.uid + '">' + ic(IC[U.mutes.has(p.uid) ? "mic" : "nomic"]) + "<span>" + h(t(U.mutes.has(p.uid) ? "unmute" : "mute")) + "</span></button>" + (k ? '<button class="bt q" data-a="boss" data-v="' + p.uid + '">' + ic(IC.crown) + "<span>" + h(t("host")) + '</span></button><button class="bt dn" data-a="kick" data-v="' + p.uid + '">' + ic(IC.out) + "<span>" + h(t("kick")) + "</span></button>" : "") + "</div>"));
}
function guide() { sheet("<h3>" + h(t("how")) + '</h3><div class="sc gd"><ol>' + [1, 2, 3, 4, 5].map(i => "<li>" + h(t("how" + i)) + "</li>").join("") + "</ol>" + ORDER.map(r => '<div class="gr2 ' + sideOf(r) + '"><i>' + art(r) + "</i><div><b>" + h(t("R_" + r)) + "</b><small>" + h(t("side_" + sideOf(r))) + "</small><p>" + h(t("D_" + r)) + "</p></div></div>").join("") + "</div>", "guide"); }
const when = at => { const d = Number(at.slice(1)); return at[0] === "n" ? d ? t("night", {d}) : t("night_0") : d ? t("day", {d}) : t("intro"); };
function logline(x) {
  const k = x.k, s = x.s != null ? N(x.s) : ""; if (k === "start") return t("v_start", {n: x.n}); if (k === "died") return x.t.length ? t("v_died", {x: names(x.t)}) : t("v_died0"); if (k === "bomb" && !("code" in x)) return t("v_bomb", {x: N(x.t)}); if (k === "fire") return t(x.real ? "v_fire1" : "v_fire0", {a: s, b: N(x.t)}); if (k === "shield") return t("v_shield", {x: s}); if (k === "boom") return t(x.ok ? "v_boom1" : "v_boom0", {x: s});
  if (k === "vote") { const l = x.done.filter(q => q[1]); return l.length ? t("v_vote", {x: l.map(q => N(q[0]) + " " + q[1]).join(lang() === "en" ? ", " : "، ")}) : t("v_vote0"); } if (k === "out") return x.s == null ? t("v_out0") : t("v_out", {x: s}); if (k === "left") return t("v_left", {x: s}); if (k === "chaos") return t("v_chaos"); if (k === "shake") return t("v_shake", {a: N(x.t[0]), b: N(x.t[1])}); if (k === "over") return t("win_" + x.win);
  if (has("y1_" + k)) { const l = Array.isArray(x.t) ? x.t : [x.t], b = l.map((q, i) => N(q) + (x.real && Array.isArray(x.real) ? " (" + t(x.real[i] ? "g_r" : "g_b") + ")" : "")).join(lang() === "en" ? ", " : "، "); return t("y1_" + k, {a: s, b, c: x.code}) + (x.r && has("x_" + x.r) ? " · " + t("x_" + x.r) : ""); } return "";
}
function story() { const l = V.over.story, o = []; let at = ""; for (const x of l) { const s = logline(x); if (!s) continue; if (x.at !== at) { at = x.at; o.push('<h4 class="' + at[0] + '">' + h(when(at)) + "</h4>"); } o.push("<p>" + h(s) + "</p>"); } sheet("<h3>" + h(t("story")) + '</h3><div class="sc st">' + o.join("") + "</div>", "story"); }
let tt = 0; function toast(x) { const e = $("#toast"); e.textContent = x; e.className = "on"; clearTimeout(tt); tt = setTimeout(() => { e.className = ""; }, 2600); }

/* ---------------- first page ---------------- */
async function home() {
  const g = Number(H.start && H.start.g) || 0, e = $("#home"); e.innerHTML = '<button class="ib hx" data-a="back" aria-label="' + h(t("back")) + '">' + ic(IC.back) + '</button><div class="hb"><img class="lg" src="' + A + 'logo.webp" alt=""><h1>' + h(t("title")) + "</h1><p>" + h(t("h_sub")) + '</p><button class="bt main" data-a="make">' + ic(IC.plus) + "<span>" + h(t(g ? "h_newg" : "h_new")) + '</span></button><div class="hj"><input id="hc" maxlength="6" autocomplete="off" autocapitalize="characters" spellcheck="false" dir="ltr" placeholder="' + h(t("h_code")) + '"><button data-a="join">' + h(t("h_join")) + '</button></div><div id="hl"></div><button class="hg" data-a="guide">' + ic(IC.book) + h(t("h_guide")) + "</button></div>"; e.hidden = false; $("#hc").addEventListener("keydown", q => { if (q.key === "Enter") DO.join(); });
  if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); } if (!g) return; const r = await ask("rooms?chat=" + g); if (r.ok && r.rooms && r.rooms.length && $("#hl")) $("#hl").innerHTML = "<label>" + h(t("h_open")) + "</label>" + r.rooms.map(x => '<button class="hr" data-a="room" data-v="' + x.code + '"><b dir="auto">' + h(x.name) + "</b><small>" + h(t("h_n", {n: x.n, w: x.w || 0})) + "</small><i>" + h(t(x.started ? "h_watch" : "h_join")) + "</i></button>").join("");
}
async function boot() {
  $("#bchat").innerHTML = ic(IC.chat); $("#bset").innerHTML = ic(IC.set); $("#bback").innerHTML = ic(IC.back); for (const [q, k] of [["#bchat", "chat"], ["#bset", "s_t"], ["#bback", "back"], ["#bview", "aud"]]) $(q).setAttribute("aria-label", t(k)); if (H.back) H.back(back);
  const s = H.start || {}; if (s.c) return join(String(s.c)); const g = Number(s.g) || 0, r = await ask("rooms" + (g ? "?chat=" + g : "")); if (r.ok && r.mine && (!g || r.mine.chat === g || r.mine.phase !== "lobby")) return resume(r.mine.code);
  if (g && r.ok) { const o = r.rooms.find(x => !x.started); if (o) return join(o.code); if (!r.rooms.length) return create(g); } if (!r.ok && r.err === "not_member") toast(t("e_not_member")); home();
}
document.addEventListener("visibilitychange", () => { if (document.hidden) { if (voice) voice.suspend(); return; } if (voice) voice.resume(); if (C) { loop(++run); stayAwake(true); } });
addEventListener("pagehide", () => { if (voice) voice.close(); }); boot();
