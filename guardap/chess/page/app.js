/* Chess: what the server says -> what one person sees and may do.  The page has no rules of its own: what can be tapped comes from `mine.can`. */
import {$, h, rich, ic, IC, A, put, pic, crowd} from "./ui.js";
import {t, setLang, lang, has} from "./tr.js";

const H = (parent !== window && parent.mafiaHost) || window.mafiaHost, API = "/wk/api/s/ch/", ME = Number(H.me.uid), wait = ms => new Promise(z => setTimeout(z, ms));
let V = null, C = null, run = 0, W = 20, off = null, CAN = {}, shown = false;
const U = {at: 0, fresh: true, unread: 0, sheet: null, bub: [], mutes: new Set(), sec: -1, sent: null, turn: "", sel: null, promo: null, hide: false, ended: false};
setLang(H.lang); document.documentElement.lang = {fa: "fa-AF", ps: "ps", en: "en"}[lang()]; document.documentElement.dir = lang() === "en" ? "ltr" : "rtl";
const srv = () => Date.now() / 1000 + (off || 0), left = u => u == null ? null : Math.max(0, u - srv()), buzz = k => { try { H.haptic && H.haptic(k); } catch (e) {} };
const P = s => V && V.seats[s], N = p => "\u2068" + (p && p.bot ? t("robot") : String(p ? p.name : "?").replace(/[*{}]/g, "")) + "\u2069";

/* the frame does not know the notch and the home bar itself: the red page tells them; above an open keyboard there is no home bar */
let tall = 0; const room = () => { const w = document.documentElement.style, s = H.safe || {}; tall = Math.max(tall, innerHeight); w.setProperty("--st", "max(env(safe-area-inset-top,0px)," + (s.top || 0) + "px)"); w.setProperty("--sb", innerHeight < tall - 120 ? "0px" : "max(env(safe-area-inset-bottom,0px)," + (s.bottom || 0) + "px)"); };
room(); addEventListener("resize", () => { room(); if (V) draw(); }); addEventListener("orientationchange", () => { tall = 0; setTimeout(() => { room(); if (V) draw(); }, 300); });
let awake = null; async function stayAwake(on) { try { if (on && !awake && navigator.wakeLock) { awake = await navigator.wakeLock.request("screen"); awake.addEventListener("release", () => { awake = null; }); } if (!on && awake) { awake.release(); awake = null; } } catch (e) { awake = null; } }

/* ---------------- server ---------------- */
async function ask(name, body) { try { return await H.request(API + name, body) || {ok: false, err: "net"}; } catch (e) { return {ok: false, err: "net"}; } }
async function act(a) {
  if (!C) return null; const code = C, r = await Promise.race([ask("act", {code, a, t: U.at}), wait(9000).then(() => ({ok: false, err: "net"}))]); if (C !== code) return r; if (!r.ok && a.do === "move") U.sent = null; if (r.v) take(r.v); else if (!r.ok && V) draw();
  if (!r.ok) { const e = r.err; if (["no_room", "not_in_room"].includes(e)) gone(e); else if (e === "net" || e === "rate") toast(t("e_" + e)); else if (a.do === "seat") toast(t("e_seat")); else if (e === "few") toast(t("e_few")); else if (["target", "phase", "no"].includes(e) && !(a.do === "move" && r.v && r.v.ply > a.n)) toast(t("e_late")); }
  return r;
}
async function loop(g) {      /* one open question at a time; the answer comes when something is new */
  let bad = 0, lost = false; off = null;
  while (g === run) {
    const at = Date.now(); let r = null; try { r = await Promise.race([H.request(API + "state?code=" + C + "&v=" + (V ? V.ver : 0) + "&w=" + W + "&t=" + U.at), wait((W + 8) * 1000).then(() => { throw 0; })]); } catch (e) { const s = (Date.now() - at) / 1000; if (s >= 3 && s < W) W = Math.max(3, Math.floor(s) - 2); }      /* a proxy that cuts long answers: ask for shorter ones */
    if (g !== run) return; if (!r) { if (++bad > 1) banner(true); await wait(Math.min(4000, 250 * bad * bad)); continue; }
    if (bad) { bad = 0; banner(); } if (!r.ok) {
      if (r.err === "rate" || r.err === "server") { await wait(2500); continue; } if (r.err !== "not_in_room" || lost) return gone(r.err);
      lost = true; const q = await ask("join", {code: C}); if (g !== run) return; if (!q.ok || !q.v) return gone(q.err === "net" ? r.err : q.err); take(q.v); continue;      /* the phone slept too long: come in again, once */
    } lost = false; if (r.v) take(r.v); else if (Date.now() - at < 700) await wait(1200);
  }
}
const banner = on => { const e = $("#net"); e.hidden = !on; if (on) e.textContent = t("recon"); };
function enter(r) { C = r.v.code; V = null; Object.assign(U, {at: 0, fresh: true, unread: 0, bub: [], sent: null, turn: "", sel: null, promo: null, hide: false, ended: false}); wipe(); $("#home").hidden = true; shut(); take(r.v); loop(++run); stayAwake(true); }
let busy = false; const once = async f => { if (busy) return null; busy = true; try { return await f(); } finally { busy = false; } };
const came = r => { if (!r) return; if (r.ok && r.v) return enter(r); if (r.err === "in_room" && r.code) return ingame(r.code); toast(t(has("e_" + r.err) ? "e_" + r.err : "e_net")); if (!C) home(); };
const join = async code => came(await once(() => ask("join", {code}))), create = async chat => came(await once(() => ask("new", chat ? {chat} : {})));
async function resume(code) { const r = await ask("state?code=" + code + "&v=0"); if (r.ok && r.v) return enter(r); home(); }
function quit() { stayAwake(false); run++; C = null; V = null; shut(); banner(); }
function gone(err) { if (!C) return; quit(); toast(t(has("e_" + err) ? "e_" + err : "e_no_room")); home(); }
const ingame = code => { if (!C) home(); return sheet('<div class="ask"><b>' + h(t("e_in_room")) + '</b><div class="row"><button class="bt q" data-a="shut">' + h(t("no")) + '</button><button class="bt main" data-a="resume" data-v="' + h(code) + '">' + h(t("back")) + "</button></div></div>"); };

/* ---------------- sounds: wood on wood, check, the end, a message, the last seconds. Sitting down makes none ---------------- */
let AC = null, snd = true; const BUF = {}; try { snd = localStorage.getItem("ch_snd") !== "0"; } catch (e) {}
function sounds() {
  if (AC) { if (AC.state === "suspended" || AC.state === "interrupted") AC.resume().catch(() => {}); return; } const K = window.AudioContext || window.webkitAudioContext; if (!K) return; try { AC = new K(); } catch (e) { return; }
  for (const n of ["move", "take", "check", "msg", "win", "lose", "tick"]) fetch(A + "s/" + n + ".mp3").then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => AC.decodeAudioData(b, ok, no))).then(b => { BUF[n] = b; }).catch(() => {});
}
function play(n, v = 1) { if (!snd || !AC || !BUF[n] || document.hidden || AC.state !== "running") return; try { const s = AC.createBufferSource(), g = AC.createGain(); s.buffer = BUF[n]; g.gain.value = .6 * v; s.connect(g); g.connect(AC.destination); s.start(); if (window.mfPlayed) window.mfPlayed.push(n); } catch (e) {} }
/* ---------------- a new view ---------------- */
function take(v) {
  if (!v || C !== v.code || V && v.ver < V.ver) return; const o = V; V = v; const got = new Set(v.say.map(m => m.at + "/" + m.uid)), news = v.say; v.say = (o ? o.say : []).filter(m => !got.has(m.at + "/" + m.uid)).concat(news).sort((a, b) => a.at - b.at).slice(-80);
  const d = v.now - Date.now() / 1000; off = off == null ? d : Math.max(off, d); CAN = {}; for (const c of v.mine.can || []) CAN[c.do] = c; const heard = U.sent && v.last === U.sent.mv && v.ply === U.sent.ply + 1;
  if (U.sent && (v.ply !== U.sent.ply || v.phase !== "play")) U.sent = null; if (!CAN.move || o && o.ply !== v.ply) { if (!CAN.move || U.sel && !(CAN.move.t.some(m => m.startsWith(U.sel)))) U.sel = null; U.promo = null; }
  if (o && v.ply != null && v.ply === o.ply + 1 && !heard) play(v.check ? "check" : v.hit ? "take" : "move"); else if (heard && v.check) play("check");
  const mine = !!CAN.move, k = String(v.ply); if (mine && U.turn !== k) { if (o) buzz(v.check ? "warning" : "success"); if (U.sheet && !["chat", "x"].includes(U.sheet)) shut(); } U.turn = mine ? k : "";
  if (o && v.phase === "over" && o.phase === "play") { const w = v.win === "draw" ? null : v.me == null ? true : v.win === v.me; setTimeout(() => play(w === false ? "lose" : "win", w == null ? .5 : 1), 350); buzz(w === false ? "error" : "success"); U.hide = false; U.ended = true; if (U.sheet && U.sheet !== "chat") shut(); setTimeout(() => { U.ended = false; if (V === v || V && V.phase === "over") draw(); }, 900); }
  if (o && o.phase !== v.phase && U.sheet && U.sheet !== "chat" && (v.phase === "lobby" || o.phase === "lobby")) shut(); texts(news); draw();
}
function texts(l) {
  const was = U.at, first = U.fresh; U.fresh = false; for (const m of l) U.at = Math.max(U.at, m.at); if (first) return;
  for (const m of l) if (m.at > was && !U.mutes.has(Number(m.uid))) { const p = V.seats.findIndex(q => q && !q.bot && q.uid === m.uid), end = Date.now() + 3500 + m.x.length * 70; if (p >= 0) U.bub = U.bub.filter(b => b.s !== p).concat({s: p, x: m.x, end}); else toast(N(m) + ": " + m.x); if (Number(m.uid) !== ME) { if (U.sheet !== "chat") U.unread++; play("msg"); } }
}

/* ---------------- the board. The own pieces are at the lower end; whoever watches sees white there ---------------- */
const START = "rnbqkbnrpppppppp" + ".".repeat(32) + "PPPPPPPPRNBQKBNR", FL = "abcdefgh", live = () => V.phase !== "lobby", low = () => V && V.me === 1 ? 1 : 0, flip = () => low() === 1;
const ix = q => FL.indexOf(q[0]) + 8 * (8 - q[1]), nm = i => FL[i % 8] + (8 - (i >> 3)), at = i => flip() ? 63 - i : i, white = c => c < "a", side = c => c === "." ? -1 : white(c) ? 0 : 1, img = c => A + "p/" + (white(c) ? "w" : "b") + c.toLowerCase() + ".webp";
const pos = i => "--f:" + at(i) % 8 + ";--r:" + (at(i) >> 3), bt = (cls, i, txt, a, x = "") => '<button class="bt ' + cls + '" data-a="' + a + '"' + x + ">" + (i ? ic(IC[i]) : "") + (txt ? "<span>" + h(txt) + "</span>" : "") + "</button>";
/* how the board looks after a move the server has already called legal: the answer replaces it a moment later */
function after(b, mv) { const a = [...b], f = ix(mv), z = ix(mv.slice(2)), p = a[f]; if (p.toLowerCase() === "p" && f % 8 !== z % 8 && a[z] === ".") a[(f >> 3) * 8 + z % 8] = "."; if (p.toLowerCase() === "k" && Math.abs(f - z) === 2) { const r = z > f ? z + 1 : z - 2; a[(f + z) / 2] = a[r]; a[r] = "."; } a[z] = mv[4] ? (white(p) ? mv[4].toUpperCase() : mv[4]) : p; a[f] = "."; return a.join(""); }
let PS = [], drag = null; function wipe() { $("#pcs").innerHTML = ""; PS = []; $("#mid").innerHTML = ""; }
function setPc(p, i, c) { if (p.c !== c) { p.c = c; p.e.className = "pc " + (white(c) ? "w" : "b") + " zz-" + c.toLowerCase(); $("img", p.e).src = img(c); } p.i = i; p.e.style.setProperty("--f", at(i) % 8); p.e.style.setProperty("--r", at(i) >> 3); }
function pieces(b, last) {
  const free = PS.filter(p => b[p.i] !== p.c), miss = []; const kept = new Set(PS.filter(p => b[p.i] === p.c).map(p => p.i)); for (let i = 0; i < 64; i++) if (b[i] !== "." && !kept.has(i)) miss.push(i); const f = last ? ix(last) : -1, z = last ? ix(last.slice(2)) : -1;
  miss.sort((a, c) => (c === z) - (a === z)); for (const i of miss) { let k = i === z ? free.findIndex(p => p.i === f && side(p.c) === side(b[i])) : -1; if (k < 0) k = free.findIndex(p => p.c === b[i]); let p; if (k >= 0) { p = free.splice(k, 1)[0]; const e = p.e; e.classList.add("mv"); clearTimeout(p.t); p.t = setTimeout(() => e.classList.remove("mv"), 260); } else { p = {e: document.createElement("div"), c: "", i: -1}; p.e.innerHTML = '<img alt="" draggable="false">'; $("#pcs").append(p.e); PS.push(p); } setPc(p, i, b[i]); if (k >= 0) p.e.classList.add("mv"); }
  for (const p of free) { PS.splice(PS.indexOf(p), 1); p.e.classList.add("gone"); setTimeout(() => p.e.remove(), 200); } for (const p of PS) setPc(p, p.i, p.c);
}
const dest = f => CAN.move && !U.sent ? CAN.move.t.filter(m => m.startsWith(f)) : [];
function boardIn() {
  const v = V, S = U.sent, b = S ? S.b : live() ? v.b : START, last = S ? S.mv : live() ? v.last : null; pieces(b, last); let q = "", d = ""; const hl = (i, c) => '<i class="' + c + '" style="' + pos(i) + '"></i>'; if (last) q += hl(ix(last), "lm") + hl(ix(last.slice(2)), "lm");
  if (live() && v.check && !S) q += hl(b.indexOf(v.stm ? "k" : "K"), "ck"); if (U.sel) { q += hl(ix(U.sel), "se"); const seen = new Set(); for (const m of dest(U.sel)) { const z = m.slice(2, 4); if (seen.has(z)) continue; seen.add(z); const i = ix(z), pawn = b[ix(U.sel)].toLowerCase() === "p" && z[0] !== U.sel[0]; if (b[i] !== "." || pawn) q += hl(i, "hit"); else d += hl(i, "dt"); } }
  for (let i = 0; i < 8; i++) { const f = flip() ? 7 - i : i; q += '<u class="' + (i % 2 ? "d" : "l") + '" style="left:' + (i * 44 + 36) + 'px;top:341px">' + FL[f] + '</u><u class="' + (i % 2 ? "l" : "d") + '" style="left:2.500px;top:' + (i * 44 + 2) + 'px">' + (flip() ? i + 1 : 8 - i) + "</u>"; }
  put($("#sq"), q); put($("#dots"), d); for (const p of PS) { const on = U.sel && p.i === ix(U.sel); p.e.classList.toggle("up", !!on); p.e.classList.toggle("ch", !!(on && b[p.i] !== p.c)); }
  const m = U.promo; put($("#pm"), m ? '<div class="pm" style="left:' + Math.max(0, Math.min(156, at(ix(m.t)) % 8 * 44 + 22 - 98)) + 'px;top:50px"><small>' + "</small><div>" + ["q", "r", "b", "n"].map(x => '<button data-a="promo" data-v="' + x + '"><img alt="" src="' + img(V.me ? x : x.toUpperCase()) + '"></button>').join("") + "</div></div>" : "");
}
function send(mv) { if (!CAN.move || U.sent || !CAN.move.t.includes(mv)) return; const b = after(V.b, mv), i = ix(mv.slice(2)), hit = V.b[i] !== "." || V.b[ix(mv)].toLowerCase() === "p" && mv[0] !== mv[2]; U.sent = {mv, b, ply: V.ply, at: srv()}; U.sel = null; buzz("light"); play(hit ? "take" : "move"); draw(); act({do: "move", t: mv, n: V.ply}); }
function go(f, z) { const l = dest(f).filter(m => m.slice(2, 4) === z); if (!l.length) return false; if (l.length > 1) { U.promo = {f, t: z}; buzz("light"); draw(); } else send(l[0]); return true; }
/* tap and tap, or pull a piece with the finger; a pulled piece is larger and stands above the finger */
const spot = e => { const r = $("#bd").getBoundingClientRect(), k = r.width / 352, x = (e.clientX - r.left) / k, y = (e.clientY - r.top) / k; return {x, y, q: x < 0 || y < 0 || x >= 352 || y >= 352 ? null : nm(at(Math.floor(x / 44) + 8 * Math.floor(y / 44)))}; };
(() => {
  const B = $("#bd"), over = z => { const o = $("#ov"); if (!z) { if (o) o.remove(); return; } const e = o || document.createElement("i"); e.id = "ov"; e.style.cssText = pos(ix(z)); if (!o) $("#sq").after(e); };
  B.addEventListener("pointerdown", e => {
    sounds(); if (!e.isPrimary || !V || !live() || e.target.closest("#pm")) return; const s = spot(e); if (U.promo) { U.promo = null; draw(); return; } if (!CAN.move || U.sent || !s.q) return; e.preventDefault(); const was = U.sel; if (was && s.q !== was && go(was, s.q)) return;
    if (side(V.b[ix(s.q)]) !== V.me) { if (was) { U.sel = null; draw(); } return; } U.sel = s.q; const p = PS.find(p => p.i === ix(s.q)); drag = {id: e.pointerId, f: s.q, x: e.clientX, y: e.clientY, p, on: false, was}; try { B.setPointerCapture(e.pointerId); } catch (x) {} if (was !== s.q) { buzz("light"); draw(); }
  });
  B.addEventListener("pointermove", e => { const d = drag; if (!d || e.pointerId !== d.id) return; if (!d.on && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 7) return; const s = spot(e); d.on = true; d.p.e.classList.add("dr"); d.p.e.style.transform = "translate(" + (s.x - 25).toFixed(1) + "px," + (s.y - 25 - (e.pointerType === "touch" ? 34 : 0)).toFixed(1) + "px)"; over(s.q && s.q !== d.f && dest(d.f).some(m => m.slice(2, 4) === s.q) ? s.q : null); });
  const end = e => { const d = drag; if (!d || e.pointerId !== d.id) return; drag = null; over(null); const s = spot(e); d.p.e.classList.remove("dr"); d.p.e.style.transform = ""; if (e.type === "pointercancel") return draw(); if (d.on) { if (s.q && s.q !== d.f && go(d.f, s.q)) { d.p.e.classList.add("now"); setTimeout(() => d.p.e.classList.remove("now"), 60); } return; } if (d.was === d.f) { U.sel = null; draw(); } };
  B.addEventListener("pointerup", end); B.addEventListener("pointercancel", end); B.addEventListener("contextmenu", e => e.preventDefault());
})();

/* the two players above and below the board */
const RANK = "qrbnp", sorted = l => [...l].sort((a, b) => RANK.indexOf(a.toLowerCase()) - RANK.indexOf(b.toLowerCase())), mmss = x => { const s = Math.max(0, Math.ceil(x - .05)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
const going = () => V.phase === "play" ? U.sent ? 1 - V.me : V.turn : null, clock = s => V.clock ? V.clock[s] - (V.turn === s && V.phase === "play" ? Math.max(0, (U.sent ? U.sent.at : srv()) - V.since) : 0) : V.opts.mins * 60;
function rowIn(e, s) {
  const v = V, p = v.seats[s], on = going() === s, open = !p && CAN.seat && CAN.seat.t.includes(s); e.className = "pr" + (on ? " on" : "") + (!p ? " empty" : "") + (open ? " can" : "") + (p && p.on === false && !p.bot && live() ? " off" : "") + (p && p.bot ? " rob" : "") + (v.phase === "over" && v.win === s ? " won" : ""); e.dataset.s = s;
  const cap = live() ? sorted(v.cap[s]) : []; put(e, '<button class="hb2" data-a="seat" data-s="' + s + '"><div class="av">' + (p ? pic(p) : '<div class="pf">' + ic(IC.plus) + "</div>") + '<div class="rg"></div>' + (!live() && p && p.uid === v.host ? '<div class="cr">' + ic(IC.crown) + "</div>" : "") + '</div><div class="tx"><b><span dir="auto">' + h(p ? p.bot ? t("robot") + (v.opts.lvl ? " · " + t("lv" + v.opts.lvl) : "") : p.name : t("sit")) + '</span><i class="' + (s ? "k" : "w") + '"></i></b>' + (live() ? p && p.lost ? '<em class="lo"></em>' : '<div class="cap' + (cap.length > 9 ? " th" : "") + '">' + cap.map(c => '<img alt=""' + (white(c) ? "" : ' class="k"') + ' src="' + img(c) + '">').join("") + "</div>" : "<small>" + h(t(s ? "black" : "white")) + "</small>") + '</div></button><div class="ck2"></div>');
}
function model() {
  const v = V, host = v.host === ME, boss = [...v.seats, ...v.watch].find(p => p && !p.bot && p.uid === v.host), n = v.seats.filter(Boolean).length, X = {t: t("title"), sub: "", mid: "", top: "", row: []};
  if (v.phase === "lobby") {
    X.t = t("l_t"); X.sub = t("l_sub", {n, m: v.opts.mins}); X.top = crowd(v.watch, ME, t("aud")); X.mid = '<div class="lb">' + rich(v.me == null && n < 2 ? t("l_hint") : v.me == null && !host ? t("l_full") : host ? t(n > 1 ? "l_go" : "l_bot") : t("l_wait", {x: N(boss)})) + '<br><button class="cd" data-a="code">' + h(t("l_code")) + " <b>" + v.code + "</b>" + ic(IC.copy) + "</button></div>";
    const inv = n < 2 && v.me != null; X.row = [CAN.start ? bt(inv ? "q" : "main", "", t(n < 2 ? "b_bot" : "b_start"), "start") : "", bt("iv" + (CAN.start && !inv ? " s" : ""), "inv", t(CAN.start && (!inv || innerWidth < 350) ? "b_inv" : "b_invite"), "invite"), CAN.stand ? bt("q s", "stand", t("b_stand"), "stand") : "", CAN.start ? "" : bt("q s", "book", t("b_rules"), "guide")]; return X;
  }
  const move = t("mv", {n: v.n}); if (v.phase === "play") {
    const g = going(); X.sub = (v.check && !U.sent ? t("check") : g === v.me ? t("mine") : t("turn", {x: N(P(g))})) + " · " + move; if (v.me == null) { X.sub = t("watch") + " · " + t("turn", {x: N(P(g))}); X.row = [bt("q", "chat", t("chat"), "chat")]; } else if (CAN.yes) { X.sub = t("d_ask", {x: N(P(1 - v.me))}); X.row = [bt("q s", "flag", t("resign"), "resign"), bt("q", "", t("d_no"), "no"), bt("ng", "", t("d_yes"), "yes")]; } else X.row = [bt("q", "flag", t("resign"), "resign"), bt("q" + (CAN.draw ? "" : " dim"), "half", t(v.offer === v.me ? "d_wait" : "draw"), "draw")]; return X;
  }
  const w = v.win, me = v.me, y = v.why, head = w === "draw" ? t("w_d") : me == null ? t("w_x", {x: N(P(w))}) : t(w === me ? "w_me" : "w_lo"), far = ["resign", "left", "away", "time"].includes(y) && w !== "draw", X_ = {x: far ? N(P(1 - w)) : ""}, why = y === "time" && w === "draw" ? "y_time0" : far ? "y_" + y + (me == null ? "_x" : w === me ? "_w" : "_l") : "y_" + y; X.sub = (w === "draw" ? t("w_d") : t("w_x", {x: N(P(w))})) + " · " + move;
  if (!U.hide && !U.ended) X.mid = '<div class="pl ' + (w === "draw" ? "eq" : me == null || w === me ? "yes" : "nop") + '"><b>' + h(head) + "</b><span>" + h(t(why, X_)) + '</span><button data-a="hide">' + h(t("close")) + "</button></div>";
  X.row = [CAN.again ? bt("main grow", "again", t("again"), "again") : "", bt("q" + (CAN.again ? " s" : ""), "out", t("leave"), "back")]; if (!CAN.again) X.row.unshift(bt("q", "chat", t("chat"), "chat")); return X;
}
function draw() {
  for (const q of [$("#app"), $("#stage")]) if (q.scrollLeft || q.scrollTop) q.scrollLeft = q.scrollTop = 0; if (!V) return; const v = V, X = model(), app = $("#app"); app.className = v.phase === "play" ? "play" : v.phase === "over" ? "over" : "lob";
  $("#bar .t b").textContent = X.t; $("#bar .t small span").textContent = X.sub; $("#bar .t small").classList.toggle("hot", v.phase === "play" && v.check && !U.sent); $("#bset").hidden = !CAN.opts; const vw = $("#bview"); vw.hidden = !live() || !v.watch.length; put(vw, ic(IC.eye) + v.watch.length); $("#bchat").classList.toggle("dot", U.unread > 0);
  const row = X.row.filter(Boolean).join(""); put($("#top"), X.top); put($("#row"), row);
  const g = $("#stage"), w = g.clientWidth, H_ = Math.max(300, g.clientHeight), k = Math.min(1.25, w / 388, (H_ - 140) / 384), cy = H_ / 2 + 2, c = $("#cam").style; c.setProperty("--k", k.toFixed(4)); c.setProperty("--cy", cy.toFixed(1) + "px"); const a = $("#p1"), b = $("#p2"), in_ = Math.max(10, (w - 384 * k) / 2 + 2); for (const [e, y] of [[a, cy - 192 * k - 66], [b, cy + 192 * k + 8]]) { e.style.top = y.toFixed(1) + "px"; e.style.left = e.style.right = in_ + "px"; }
  U.y = [cy - 192 * k - 60, cy + 192 * k + 14]; $("#say").style.setProperty("--in", in_ + "px"); rowIn(a, 1 - low()); rowIn(b, low()); boardIn(); put($("#mid"), X.mid);
  if (U.sheet === "chat") chatIn(); if (U.sheet === "set") setIn(); if (U.sheet === "aud") audIn(); bubbles(); tick(); if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); }
}
function bubbles() { put($("#say"), U.bub.map(b => { const up = b.s !== low(); return '<div class="sp" style="top:' + U.y[up ? 0 : 1].toFixed(0) + 'px"><span dir="auto">' + h(b.x) + "</span></div>"; }).join("")); }
function tick() {
  if (!V) return; const now = Date.now(), n = U.bub.length; U.bub = U.bub.filter(b => b.end > now); if (n !== U.bub.length) bubbles();
  for (const e of [$("#p1"), $("#p2")]) { const s = Number(e.dataset.s), c = $(".ck2", e); if (!c) continue; const l = clock(s), x = mmss(l), p = P(s), o = $(".lo", e); if (c.textContent !== x) c.textContent = x; const hot = live() && l < 20 && V.phase === "play"; if (c.classList.contains("hot") !== hot) c.classList.toggle("hot", hot); if (o && p && p.lost) o.textContent = t("lost", {s: mmss(p.lost - srv())}); }
  if (V.phase === "play" && V.me != null && going() === V.me && CAN.move) { const c = Math.ceil(clock(V.me)); if (c !== U.sec) { U.sec = c; if (c > 0 && c <= 10) play("tick"); } }
}
setInterval(tick, 200);

/* ---------------- taps ---------------- */
const DO = {
  back, shut, chat: () => chat(), set: () => { if (CAN.opts) { sheet("<h3>" + h(t("s_t")) + '</h3><div class="sc" id="si"></div>', "set"); setIn(); } }, aud: () => { if (V) { sheet("<h3>" + h(t("aud")) + '</h3><div class="sc ul" id="ai"></div>', "aud"); audIn(); } }, guide: () => sheet("<h3>" + h(t("b_rules")) + '</h3><div class="sc gd"><ol>' + [1, 2, 3, 4, 5, 6, 7].map(i => "<li>" + h(t("g" + i)) + "</li>").join("") + '</ol><p class="cr2" dir="ltr">Chess pieces: “A Beautiful Game” © 2020 ASWF, © 2022 Ed Mackey, CC BY 4.0, changed: colours and proportions.</p></div>', "guide"),
  seat: b => { const s = Number(b.dataset.s), p = P(s); if (!p && CAN.seat && CAN.seat.t.includes(s)) { buzz("light"); return act({do: "seat", t: s}); } if (p && !p.bot) player(p, s); },
  promo: b => { const p = U.promo; U.promo = null; if (p) send(p.f + p.t + b.dataset.v); }, hide: () => { U.hide = true; draw(); },
  draw: () => { if (!CAN.draw) return toast(t(V.offer === V.me ? "d_sent" : "d_not")); buzz("light"); act({do: "draw"}).then(r => { if (r && r.ok && r.v && r.v.phase === "play" && r.v.offer == null) toast(t("d_bot")); }); }, yes: () => act({do: "yes"}), no: () => act({do: "no"}),
  resign: () => { if (CAN.resign) sheet('<div class="ask"><b>' + h(t("rs_t")) + "</b><p>" + h(t("rs_s")) + '</p><div class="row"><button class="bt q" data-a="resign2">' + h(t("resign")) + '</button><button class="bt main" data-a="shut">' + h(t("rs_n")) + "</button></div></div>"); }, resign2: () => { shut(); act({do: "resign"}); },
  code: async () => { try { await navigator.clipboard.writeText(V.code); } catch (e) { const i = document.createElement("input"); i.value = V.code; document.body.appendChild(i); i.select(); try { document.execCommand("copy"); } catch (x) {} i.remove(); } toast(t("copied")); },
  invite: () => H.share && H.share(t("share", {c: V.code}), "https://t.me/" + H.bot + "?startapp=chess_" + V.code), start: () => act({do: "start"}), stand: () => act({do: "stand"}), again: () => act({do: "again"}),
  resume: b => { shut(); resume(b.dataset.v); }, make: () => { buzz("light"); create(Number(H.start && H.start.g) || 0); }, join: () => { const c = $("#hc").value.toUpperCase().replace(/[^A-Z0-9]/g, ""); if (c.length !== 6) return toast(t("e_code")); $("#hc").blur(); join(c); }, room: b => join(b.dataset.v),
  snd: b => { snd = !snd; try { localStorage.setItem("ch_snd", snd ? "1" : "0"); } catch (e) {} b.innerHTML = ic(IC[snd ? "loud" : "still"]); toast(t(snd ? "snd_1" : "snd_0")); },
  leave: async () => { const c = C; shut(); const p = ask("act", {code: c, a: {do: "leave"}}); quit(); home(); await p; }, send: () => sendText(), opt: b => { const [k, x] = b.dataset.v.split("="); act({do: "opts", opts: {[k]: Number(x)}}); },
  mute: b => { const u = Number(b.dataset.v); U.mutes.has(u) ? U.mutes.delete(u) : U.mutes.add(u); shut(); }, kick: b => { shut(); act({do: "kick", u: Number(b.dataset.v)}); }, boss: b => { shut(); act({do: "host", u: Number(b.dataset.v)}); }
};
document.addEventListener("click", e => { sounds(); const b = e.target.closest("[data-a]"); if (b) { const f = DO[b.dataset.a]; if (f) f(b); } }, true);
document.addEventListener("pointerdown", e => { if (e.target.closest("#cs")) e.preventDefault(); });      /* sending keeps the keyboard */
function back() { if (U.sheet) return shut(); if (!V) return H.close && H.close(); if (live() && V.phase !== "over" && V.me != null) return sheet('<div class="ask"><b>' + h(t("lv_t")) + "</b><p>" + h(t(P(1 - V.me) && P(1 - V.me).bot ? "lv_r" : "lv_s")) + '</p><div class="row"><button class="bt q" data-a="leave">' + h(t("lv_y")) + '</button><button class="bt main" data-a="shut">' + h(t("lv_n")) + "</button></div></div>"); DO.leave(); }

/* ---------------- sheets ---------------- */
function sheet(html, name) { U.sheet = name || "x"; const s = $("#sheet"); $(".sh", s).className = "sh " + (name || ""); $(".sh", s).innerHTML = '<i class="gr"></i>' + html; s.hidden = false; }
function shut() { if (U.sheet === "chat") U.unread = 0; U.sheet = null; const s = $("#sheet"); if (s.contains(document.activeElement)) document.activeElement.blur(); s.hidden = true; if (V) $("#bchat").classList.toggle("dot", U.unread > 0); }
(() => { let y = null, d = 0; const s = $("#sheet .sh"); s.addEventListener("touchstart", e => { const l = e.target.closest(".sc"); y = l && l.scrollTop > 0 || e.target.closest("input") ? null : e.touches[0].clientY; d = 0; }, {passive: true}); s.addEventListener("touchmove", e => { if (y == null) return; d = Math.max(0, e.touches[0].clientY - y); s.style.transform = d > 4 ? "translateY(" + d + "px)" : ""; }, {passive: true}); s.addEventListener("touchend", () => { s.style.transform = ""; if (y != null && d > 90) shut(); y = null; }); })();
function chat() { if (!V) return; U.unread = 0; sheet('<div class="ct"><button class="on">' + h(t("chat")) + '</button><button class="sn" data-a="snd">' + ic(IC[snd ? "loud" : "still"]) + '</button></div><div class="cl2 sc" id="cl"></div><div class="ci"><input id="ci" maxlength="160" autocomplete="off" enterkeyhint="send" dir="auto" placeholder="' + h(t("w_all")) + '"><button id="cs" data-a="send" aria-label="' + h(t("send")) + '">' + ic('<path d="M12 20V5M5.500 11.500L12 5l6.500 6.500"/>') + "</button></div>", "chat"); $("#ci").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); sendText(); } }); chatIn(true); }
function chatIn(end) {
  const l = $("#cl"); if (!l) return; const near = end || l.scrollHeight - l.scrollTop - l.clientHeight < 60; if (put(l, V.say.filter(m => !U.mutes.has(Number(m.uid))).map(m => { const p = [...V.seats, ...V.watch].find(q => q && !q.bot && q.uid === m.uid); return '<div class="ms' + (Number(m.uid) === ME ? " me" : "") + '">' + pic(p || {uid: m.uid, name: m.name}) + '<div><small dir="auto">' + h(m.name) + '</small><p dir="auto">' + h(m.x) + "</p></div></div>"; }).join("") || '<p class="mt">' + h(t("c_none")) + "</p>") && near || end) l.scrollTop = 1e6;
}
async function sendText() { const i = $("#ci"), x = i && i.value.trim(); if (!x) return; i.value = ""; const r = await act({do: "say", text: x}); if (r && !r.ok && $("#ci") && !$("#ci").value) $("#ci").value = x; if ($("#cl")) $("#cl").scrollTop = 1e6; }
const seg = (k, cur, l, f = x => x) => '<div class="sg3">' + l.map(x => '<button class="' + (x === cur ? "on" : "") + '" data-a="opt" data-v="' + k + "=" + x + '">' + h(f(x)) + "</button>").join("") + "</div>";
function setIn() { const o = CAN.opts; if (!o) return shut(); put($("#si"), "<label>" + h(t("s_mins")) + "</label>" + seg("mins", o.cur.mins, o.mins) + "<label>" + h(t("s_lvl")) + "</label>" + seg("lvl", o.cur.lvl, o.lvl, x => t("lv" + x)) + '<div class="row">' + bt("q", "book", t("b_rules"), "guide") + "</div>"); }
function audIn() { const host = V.host === ME && CAN.kick; put($("#ai"), V.watch.map(p => '<div class="ur">' + pic(p) + '<b dir="auto">' + h(p.name) + (p.uid === V.host ? " · " + h(t("ishost")) : "") + "</b>" + (host && p.uid !== ME ? '<button data-a="kick" data-v="' + p.uid + '">' + h(t("kick")) + "</button>" : "") + "</div>").join("") || '<p class="mt">0</p>'); }
function player(p, s) { const me = s === V.me, k = CAN.kick && !me, m = U.mutes.has(p.uid); if (me && !CAN.stand) return; sheet('<div class="pu">' + pic(p) + '<h3 dir="auto">' + h(p.name) + "</h3><small>" + h(t(p.on ? "here" : "off")) + (p.uid === V.host ? " · " + h(t("ishost")) : "") + '</small></div><div class="row">' + (me ? bt("q", "stand", t("b_stand"), "stand") : bt("q", m ? "chat" : "mute", t(m ? "unmute" : "mute"), "mute", ' data-v="' + p.uid + '"')) + "</div>" + (k ? '<div class="row">' + bt("q", "crown", t("host"), "boss", ' data-v="' + p.uid + '"') + bt("dn", "out", t("kick"), "kick", ' data-v="' + p.uid + '"') + "</div>" : "")); }
let tt = 0; function toast(x) { const e = $("#toast"); e.innerHTML = rich(x); e.className = "on"; clearTimeout(tt); tt = setTimeout(() => { e.className = ""; }, 2600); }

/* ---------------- first page ---------------- */
async function home() {
  const g = Number(H.start && H.start.g) || 0, e = $("#home"); e.innerHTML = '<button class="ib hx" data-a="back" aria-label="' + h(t("back")) + '">' + ic(IC.back) + '</button><div class="hb"><img class="lg" src="' + A + 'logo.webp" alt=""><h1>' + h(t("title")) + "</h1><p>" + h(t("h_sub")) + '</p><button class="bt main" data-a="make">' + ic(IC.plus) + "<span>" + h(t(g ? "h_newg" : "h_new")) + '</span></button><div class="hj"><input id="hc" maxlength="6" autocomplete="off" autocapitalize="characters" spellcheck="false" dir="ltr" placeholder="' + h(t("h_code")) + '"><button data-a="join">' + h(t("h_join")) + '</button></div><div id="hl"></div><button class="hg" data-a="guide">' + ic(IC.book) + h(t("b_rules")) + "</button></div>"; e.hidden = false; $("#hc").addEventListener("keydown", q => { if (q.key === "Enter") DO.join(); });
  if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); } if (!g) return; const r = await ask("rooms?chat=" + g); if (r.ok && r.rooms && r.rooms.length && $("#hl")) $("#hl").innerHTML = "<label>" + h(t("h_open")) + "</label>" + r.rooms.map(x => '<button class="hr" data-a="room" data-v="' + x.code + '"><b dir="auto">' + h(x.name) + "</b><small>" + h(t("h_n", {n: x.n, w: x.w || 0})) + "</small><i>" + h(t(x.started ? "h_watch" : "h_join")) + "</i></button>").join("");
}
async function boot() {
  $("#bchat").innerHTML = ic(IC.chat); $("#bset").innerHTML = ic(IC.set); $("#bback").innerHTML = ic(IC.back); for (const [q, k] of [["#bchat", "chat"], ["#bset", "s_t"], ["#bback", "back"], ["#bview", "aud"]]) $(q).setAttribute("aria-label", t(k)); if (H.back) H.back(back);
  const s = H.start || {}; if (s.c) return join(String(s.c)); const g = Number(s.g) || 0, r = await ask("rooms" + (g ? "?chat=" + g : "")); if (r.ok && r.mine && (!g || r.mine.chat === g || r.mine.phase !== "lobby")) return resume(r.mine.code);
  if (g && r.ok) { const o = r.rooms.find(x => !x.started); if (o) return join(o.code); if (!r.rooms.length) return create(g); } if (!r.ok && r.err === "not_member") toast(t("e_not_member")); home();
}
document.addEventListener("visibilitychange", () => { if (document.hidden) return; if (C) { loop(++run); stayAwake(true); } }); boot();
