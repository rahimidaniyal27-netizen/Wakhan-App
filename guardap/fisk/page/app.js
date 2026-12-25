/* Fiskot: what the server says -> what one person sees and may do.  The page has no rules of its own: what can be tapped comes from `mine.can`. */
import {$, h, rich, ic, IC, A, SU, RED, CROWN, card, put, pic, tint, letter, crowd} from "./ui.js";
import {t, setLang, lang, has} from "./tr.js";

const H = (parent !== window && parent.mafiaHost) || window.mafiaHost, API = "/wk/api/s/fk/", ME = Number(H.me.uid), wait = ms => new Promise(z => setTimeout(z, ms));
let V = null, C = null, run = 0, W = 20, off = null, CAN = {}, shown = false;
const U = {at: 0, fresh: true, unread: 0, sheet: null, bub: [], mutes: new Set(), sec: -1, sent: null, turn: ""};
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
  if (!C) return null; const code = C, r = await Promise.race([ask("act", {code, a, t: U.at}), wait(9000).then(() => ({ok: false, err: "net"}))]); if (C !== code) return r; if (!r.ok) U.sent = null; if (r.v) take(r.v); else if (!r.ok && V) draw();
  if (!r.ok) { const e = r.err; if (["no_room", "not_in_room"].includes(e)) gone(e); else if (e === "net" || e === "rate") toast(t("e_" + e)); else if (a.do === "seat") toast(t("e_seat")); else if (e === "few") toast(t("e_few")); else if (["target", "phase", "no"].includes(e)) toast(t("e_late")); }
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
function enter(r) { C = r.v.code; V = null; Object.assign(U, {at: 0, fresh: true, unread: 0, bub: [], sent: null, turn: ""}); wipe(); $("#home").hidden = true; shut(); take(r.v); loop(++run); stayAwake(true); }
let busy = false; const once = async f => { if (busy) return null; busy = true; try { return await f(); } finally { busy = false; } };
const came = r => { if (!r) return; if (r.ok && r.v) return enter(r); if (r.err === "in_room" && r.code) return ingame(r.code); toast(t(has("e_" + r.err) ? "e_" + r.err : "e_net")); if (!C) home(); };
const join = async code => came(await once(() => ask("join", {code}))), create = async chat => came(await once(() => ask("new", chat ? {chat} : {})));
async function resume(code) { const r = await ask("state?code=" + code + "&v=0"); if (r.ok && r.v) return enter(r); home(); }
function quit() { stayAwake(false); run++; C = null; V = null; shut(); banner(); }
function gone(err) { if (!C) return; quit(); toast(t(has("e_" + err) ? "e_" + err : "e_no_room")); home(); }
const ingame = code => { if (!C) home(); return sheet('<div class="ask"><b>' + h(t("e_in_room")) + '</b><div class="row"><button class="bt q" data-a="shut">' + h(t("no")) + '</button><button class="bt main" data-a="resume" data-v="' + h(code) + '">' + h(t("back")) + "</button></div></div>"); };

/* ---------------- sounds: cards, the end of a round, a message, the last seconds. Sitting down makes none ---------------- */
let AC = null, snd = true; const BUF = {}; try { snd = localStorage.getItem("fk_snd") !== "0"; } catch (e) {}
function sounds() {
  if (AC) { if (AC.state === "suspended" || AC.state === "interrupted") AC.resume().catch(() => {}); return; } const K = window.AudioContext || window.webkitAudioContext; if (!K) return; try { AC = new K(); } catch (e) { return; }
  for (const n of ["card", "msg", "win", "lose", "tick"]) fetch(A + "s/" + n + ".mp3").then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => AC.decodeAudioData(b, ok, no))).then(b => { BUF[n] = b; }).catch(() => {});
}
function play(n, v = 1) { if (!snd || !AC || !BUF[n] || document.hidden || AC.state !== "running") return; try { const s = AC.createBufferSource(), g = AC.createGain(); s.buffer = BUF[n]; g.gain.value = .6 * v; s.connect(g); g.connect(AC.destination); s.start(); if (window.mfPlayed) window.mfPlayed.push(n); } catch (e) {} }

/* ---------------- a new view ---------------- */
function take(v) {
  if (!v || C !== v.code || V && v.ver < V.ver) return; const o = V; V = v; const got = new Set(v.say.map(m => m.at + "/" + m.uid)), news = v.say; v.say = (o ? o.say : []).filter(m => !got.has(m.at + "/" + m.uid)).concat(news).sort((a, b) => a.at - b.at).slice(-80);
  const d = v.now - Date.now() / 1000; off = off == null ? d : Math.max(off, d); CAN = {}; for (const c of v.mine.can || []) CAN[c.do] = c;
  if (U.sent && (!(v.mine.hand || []).includes(U.sent) || v.phase !== "play" || v.turn !== v.me)) U.sent = null; const mine = v.turn != null && v.turn === v.me && !!(CAN.play || CAN.pick), k = [v.round, v.phase, v.turn, (v.trick || []).length].join();
  if (mine && U.turn !== k) { buzz("success"); if (U.sheet && U.sheet !== "chat") shut(); } U.turn = mine ? k : "";
  if (o && ["end", "over"].includes(v.phase) && o.phase !== v.phase && v.res && v.win !== "draw") { const us = v.me == null || v.res.team === v.me % 2; play(us ? "win" : "lose", v.phase === "over" ? 1 : .6); buzz(us ? "success" : "light"); }
  if (o && o.phase !== v.phase && U.sheet && U.sheet !== "chat" && (v.phase === "lobby" || o.phase === "lobby")) shut(); texts(news); draw();
}
function texts(l) {
  const was = U.at, first = U.fresh; U.fresh = false; for (const m of l) U.at = Math.max(U.at, m.at); if (first) return;
  for (const m of l) if (m.at > was && !U.mutes.has(Number(m.uid))) { const p = V.seats.findIndex(q => q && !q.bot && q.uid === m.uid), end = Date.now() + 3500 + m.x.length * 70; if (p >= 0) U.bub = U.bub.filter(b => b.s !== p).slice(-2).concat({s: p, x: m.x, end}); else toast(N(m) + ": " + m.x); if (Number(m.uid) !== ME) { if (U.sheet !== "chat") U.unread++; play("msg"); } }
}

/* ---------------- the table. Place 0 is at the lower end; while cards are played everybody sees the own place there ---------------- */
const POS = [{k: "B", x: 0, y: 150}, {k: "R", x: 161, y: 0}, {k: "T", x: 0, y: -150}, {k: "L", x: -161, y: 0}], LIE = [{x: 0, y: 48, r: 3}, {x: 69, y: -4, r: 5}, {x: 0, y: -62, r: -3}, {x: -69, y: -4, r: -6}];
const turned = () => V.phase !== "lobby" && V.me != null ? V.me : 0, at = s => (s - turned() + 4) % 4, live = () => V.phase !== "lobby", RL = 2 * Math.PI * 21;
const inPlay = () => V.phase === "pick" || V.phase === "play" || V.phase === "take", team = s => s % 2 === (V.me == null ? 0 : V.me % 2) ? "us" : "th", tname = k => V.me == null ? t(k === 0 ? "gold" : "blue") : t(k === V.me % 2 ? "us" : "them");
const bt = (cls, i, txt, a, x = "") => '<button class="bt ' + cls + '" data-a="' + a + '"' + x + ">" + (i ? ic(IC[i]) : "") + (txt ? "<span>" + h(txt) + "</span>" : "") + "</button>";
function seatsIn() {
  const v = V, box = $("#seats"); if (!box.children.length) box.innerHTML = [0, 1, 2, 3].map(i => '<div class="seat" data-i="' + i + '"><div class="gl"></div><div class="pt"><div class="fc"></div><div class="rg"></div><svg class="tm" viewBox="0 0 46 46"><circle cx="23" cy="23" r="21"/><circle class="p" cx="23" cy="23" r="21" stroke-dasharray="' + RL.toFixed(1) + '"/></svg><div class="ex"></div><b class="nm"><span dir="auto"></span></b></div><button class="ht" data-a="seat"></button></div>').join("");
  for (let s = 0; s < 4; s++) {
    const i = at(s), e = box.children[i], p = v.seats[s], q = POS[i], on = v.turn === s && inPlay(), free = !p || p.bot;
    e.className = "seat " + q.k + " " + (s % 2 === (live() && v.me != null ? v.me % 2 : 0) ? "us" : "th") + (on ? " on" : "") + (s === v.me ? " me" : "") + (p ? p.on === false && !p.bot ? " off" : "" : " empty") + (p && p.bot ? " rob" : "") + (!p && CAN.seat ? " can" : ""); e.dataset.s = s; e.style.cssText = "--x:" + q.x + "px;--y:" + q.y + "px;--z:" + (on ? 12 : 5) + ";--ps:1.3;--d:1";
    put($(".fc", e), p ? pic(p) : '<div class="pf">' + ic(IC.plus) + "</div>"); $(".nm span", e).textContent = p ? p.bot ? t("robot") : p.name : t("sit"); $(".nm", e).hidden = !p && !CAN.seat;
    put($(".ex", e), (live() && v.caller === s ? '<div class="cr">' + CROWN + "</div>" : "") + (v.n && inPlay() && s !== v.me && v.n[s] ? '<div class="hc">' + v.n[s] + "</div>" : "") + (p && p.auto ? '<div class="rb2">' + ic(IC.bot) + "</div>" : "") + (!live() && p && p.uid === v.host ? '<div class="cr">' + ic(IC.crown) + "</div>" : ""));
  }
}
/* cards on the table: they come from their player and go to the winner */
let round = 0; const flat = l => (l || []).map(x => x[1]).join();
function wipe() { $("#tb").innerHTML = ""; $("#hand").innerHTML = ""; }
const setc = (e, p, s = 1) => { e.style.setProperty("--x", p.x + "px"); e.style.setProperty("--y", p.y + "px"); e.style.setProperty("--r", (p.r || 0) + "deg"); e.style.setProperty("--s", s); };
function trickIn() {
  const tb = $("#tb"), l = [...(live() && inPlay() ? V.trick || [] : [])]; if (U.sent && V.phase === "play" && !l.some(x => x[1] === U.sent)) l.push([V.me, U.sent]); const now = new Set(l.map(x => x[1]));
  for (const e of [...tb.children]) if (!now.has(e.dataset.c) && !e.classList.contains("go")) { const w = V.prev && V.prev.some(x => x[1] === e.dataset.c) ? U.won : null; if (w == null) { e.remove(); continue; } const q = POS[at(w)]; e.classList.add("go"); setc(e, {x: q.x * .92, y: q.y * .92, r: 0}, .35); setTimeout(() => e.remove(), 460); }
  l.forEach(([s, c], i) => { let e = [...tb.children].find(x => x.dataset.c === c); const p = LIE[at(s)]; if (!e) { e = card(c); const q = POS[at(s)]; setc(e, s === V.me && U.from ? U.from : {x: q.x * .9, y: q.y * .9, r: p.r}, s === V.me ? 1 : .5); e.style.zIndex = i + 1; tb.append(e); e.getBoundingClientRect(); play("card", .5); if (s === V.me) U.from = null; } setc(e, p); e.classList.toggle("led", V.lead === s && l.length === (V.trick || []).length); });
  if (V.phase === "take") U.won = V.lead;
}
/* my hand: the trump first, then the colours take turns; up to 7 cards lie in one row, more in two */
const RK = "23456789TJQKA"; function sorted(l) { const o = V.trump || "", by = {}; for (const c of l) (by[c[1]] = by[c[1]] || []).push(c); const s = ["s", "h", "c", "d"].filter(x => by[x]), out = o && by[o] ? [o] : s.slice(0, 1); let rest = s.filter(x => !out.includes(x)); while (rest.length) { const p = out[out.length - 1], n = rest.find(x => RED(x) !== RED(p)) || rest[0]; out.push(n); rest = rest.filter(x => x !== n); } return out.flatMap(x => by[x].sort((a, b) => RK.indexOf(b[0]) - RK.indexOf(a[0]))); }
function place() {      /* where the table, the note and the hand lie on this screen */
  const g = $("#stage"), w = g.clientWidth, H_ = g.clientHeight, sb = parseFloat(getComputedStyle($("#ctl")).paddingBottom) - 10 || 0, two = live() && V.me != null && !CAN.back, small = H_ < 560, step = small ? 58 : 96, hh = two ? 90 + step + 14 : 0, hy = H_ - Math.max(sb, 8) - hh + 2, noteY = two ? hy - 34 : H_ - 34, top = 64;
  const free = noteY - top - 6, k = Math.min(1.12, free / 392, w / 386), cy = top + 24 * k + 176 * k + Math.max(0, free - 392 * k) / 2 - 4 * k; return {w, H_, step, hy, noteY, k, cy};
}
function handIn(L) {
  const box = $("#hand"), me = V.me != null && live() ? sorted((V.mine.hand || []).filter(c => c !== U.sent)) : [], n = me.length, two = n > 7, a = two ? n > 8 ? Math.ceil(n / 2) : 5 : n, ok = CAN.play && !U.sent ? new Set(CAN.play.t) : null, IW = L.w; const have = new Map([...box.children].map(e => [e.dataset.c, e])); let i = 0;
  for (const c of me) {
    const r = i < a ? 0 : 1, m = r ? n - a : a, j = r ? i - a : i, st = Math.min(m > 5 ? 51 : 66, (IW - 74) / Math.max(1, m - 1)), x = (IW - 62 - (m - 1) * st) / 2 + j * st, go = ok && ok.has(c), y = L.hy + (two ? r * L.step : L.step * .5) - (go && ok.size < n ? 9 : 0); let e = have.get(c); have.delete(c);
    if (!e) { e = card(c); e.classList.add("new"); e.dataset.a = "play"; e.dataset.v = c; e.style.setProperty("--x", IW / 2 - 31 + "px"); e.style.setProperty("--y", L.cy - 44 + "px"); box.append(e); e.getBoundingClientRect(); const z = e; setTimeout(() => z.classList.remove("new"), U.deal ? i * 28 : 0); }
    const f = e; f.style.zIndex = i + 1; const mv = () => { f.style.setProperty("--x", x.toFixed(1) + "px"); f.style.setProperty("--y", y.toFixed(1) + "px"); }; mv(); e.classList.toggle("ok", !!go && ok.size < n); e.classList.toggle("no", !!ok && !go); i++;
  }
  for (const e of have.values()) e.remove();
}
const pips = (n, k) => '<div class="pp">' + "<s class=f></s>".repeat(Math.min(7, n)) + "<s></s>".repeat(Math.max(0, 7 - n)) + "</div>";
function scoreIn() {
  if (!live()) return put($("#sc"), ""); const v = V, me = v.me == null ? 0 : v.me % 2, g = v.opts.goal, one = k => '<div class="tm2 ' + (k === me ? "" : "th") + '"><p><span>' + h(tname(k)) + "</span><em>" + "<i class=f></i>".repeat(Math.min(g, v.score[k])) + "<i></i>".repeat(Math.max(0, g - v.score[k])) + "</em><b>" + v.tricks[k] + "</b></p>" + pips(v.tricks[k]) + "</div>";
  put($("#sc"), one(me) + '<div class="tr ' + (v.trump ? RED(v.trump) ? "r" : "" : "q") + '">' + (v.trump ? SU[v.trump] : "<b>؟</b>") + "<span>" + h(t("rang")) + "</span></div>" + one(1 - me));
}
function model() {
  const v = V, host = v.host === ME, boss = [...v.seats, ...v.watch].find(p => p && !p.bot && p.uid === v.host), n = v.seats.filter(Boolean).length, X = {t: t("title"), sub: "", mid: "", hint: "", top: "", row: []}, cr = v.caller != null ? P(v.caller) : null;
  if (v.phase === "lobby") {
    X.t = t("l_t"); X.sub = t("l_sub", {n, g: v.opts.goal}); X.top = crowd(v.watch, ME, t("aud")); X.mid = '<div class="lb">' + rich(v.me == null && n < 4 ? t("l_hint") : v.me == null && !host ? t("l_full") : host ? t("l_go") : t("l_wait", {x: N(boss)})) + '<br><button class="cd" data-a="code">' + h(t("l_code")) + " <b>" + v.code + "</b>" + ic(IC.copy) + "</button></div>";
    X.row = [CAN.start && host ? bt("main", "", t("b_start"), "start") : "", bt("iv" + (CAN.start ? " s" : ""), "inv", t(CAN.start ? "b_inv" : "b_invite"), "invite"), CAN.stand ? bt("q s", "stand", t("b_stand"), "stand") : "", CAN.start ? "" : bt("rc", "book", t("b_rules"), "guide")]; return X;
  }
  X.sub = t("sub", {r: v.round, g: v.opts.goal}); const led = v.trick && v.trick.length ? v.trick[0][1][1] : null, w = v.res && v.res.team, us = v.me != null && w === v.me % 2;
  if (v.phase === "pick") { if (CAN.pick) { const five = v.mine.hand; X.mid = '<div class="pks">' + ["s", "h", "d", "c"].map(x => '<button class="' + (RED(x) ? "r" : "") + '" data-a="pick" data-v="' + x + '">' + SU[x] + "<small>" + five.filter(c => c[1] === x).length + "</small></button>").join("") + "</div>"; X.hint = t("pk_me"); } else X.hint = t("pk", {x: N(cr)}); }
  else if (v.phase === "play") X.hint = CAN.play && !U.sent ? led ? t(v.mine.hand.some(c => c[1] === led) ? "me_suit" : "me_free", {q: led}) : t("me_any") : t("turn", {x: N(P(U.sent ? (v.turn + 1) % 4 : v.turn))});
  else if (v.phase === "take") X.hint = v.lead === v.me ? t("took_me") : t("took", {x: N(P(v.lead))});
  else if (v.phase === "end" || v.phase === "over") {
    const over = v.phase === "over", me = v.me == null ? 0 : v.me % 2, r = v.res, head = v.win === "draw" ? t("w_draw") : v.me == null ? t(over ? "w_t" : "r_t", {x: tname(w)}) : t(over ? us ? "w_us" : "w_them" : us ? "r_us" : "r_them"), a = over ? v.score : r ? r.tricks : [0, 0];
    X.mid = '<div class="pl"><b>' + h(head) + "</b>" + (v.win === "draw" ? "" : '<div class="big"><span class="u">' + a[me] + "</span><i>–</i><span class=\"t\">" + a[1 - me] + "</span></div><span>" + h(over ? t("sub", {r: v.round, g: v.opts.goal}) : t("r_" + r.n)) + "</span>") + "</div>"; X.hint = over ? CAN.again ? "" : t("again_w") : t("next"); if (over) X.row = [CAN.again ? bt("main grow", "again", t("again"), "again") : "", bt("q" + (CAN.again ? " s" : ""), "out", t("leave"), "back")];
  }
  if (CAN.back) { X.hint = ""; X.row = [bt("main", "play", t("auto_b"), "wake")]; X.over = t("auto"); } else if (v.me == null && inPlay()) { X.hint = ""; X.over = t("watch"); X.row = CAN.seat ? [bt("main", "bot", t("take"), "take")] : [bt("q", "chat", t("chat"), "chat")]; }
  return X;
}
function draw() {
  for (const q of [$("#app"), $("#stage")]) if (q.scrollLeft || q.scrollTop) q.scrollLeft = q.scrollTop = 0;
  if (!V) return; const v = V, X = model(), app = $("#app"); if (v.round !== round || v.phase === "lobby") { round = v.round; $("#hand").innerHTML = ""; } U.deal = v.phase === "pick" || v.phase === "play" && !(v.trick || []).length && !(v.tricks || [0, 0]).some(Boolean); app.className = live() ? "play" : "lob";
  $("#bar .t b").textContent = X.t; $("#bar .t small span").textContent = X.sub; $("#bset").hidden = !CAN.opts; const vw = $("#bview"); vw.hidden = !live() || !v.watch.length; put(vw, ic(IC.eye) + v.watch.length); $("#bchat").classList.toggle("dot", U.unread > 0);
  const row = X.row.filter(Boolean).join(""); $("#ctl").hidden = !row; put($("#top"), X.top || (X.over ? '<div class="tip">' + h(X.over) + "</div>" : "")); put($("#row"), row); const hand = !(CAN.back || v.me == null || !inPlay()); $("#hand").hidden = !hand; const L = place(), cf = live() && (V.me == null || CAN.back) ? 104 + (parseFloat(getComputedStyle($("#ctl")).paddingBottom) || 10) - 10 : 0; if (cf) { const d = (L.H_ - cf - 34) - L.noteY; L.noteY += d; L.k = Math.min(L.k, (L.noteY - 70) / 392); L.cy = 64 + 200 * L.k + Math.max(0, L.noteY - 70 - 392 * L.k) / 2; }
  if (!live()) { L.k = Math.min(1.12, (L.H_ - 20) / 400, L.w / 386); L.cy = L.H_ / 2; } const c = $("#cam").style; c.setProperty("--k", L.k.toFixed(4)); c.setProperty("--cy", L.cy.toFixed(1) + "px"); U.L = L;
  scoreIn(); seatsIn(); trickIn(); if (hand) handIn(L); put($("#mid"), X.mid); const hi = $("#hint"); put(hi, rich(X.hint)); hi.style.top = L.noteY + "px";
  if (U.sheet === "chat") chatIn(); if (U.sheet === "set") setIn(); if (U.sheet === "aud") audIn(); bubbles(); tick(); if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); }
}
function bubbles() { put($("#say"), U.bub.map(b => { const q = POS[at(b.s)], x = q.k === "L" ? -96 : q.k === "R" ? 96 : 0; return '<div class="sp" dir="auto" style="left:' + x + "px;top:" + (q.k === "B" ? 84 : q.k === "T" ? -92 : 44) + 'px">' + h(b.x) + "</div>"; }).join("")); }
function tick() {
  if (!V) return; const now = Date.now(), n = U.bub.length; U.bub = U.bub.filter(b => b.end > now); if (n !== U.bub.length) bubbles(); if (!inPlay() || V.turn == null) return;
  const l = left(V.until), tot = V.phase === "pick" ? 25 : V.opts.secs, e = $('.seat[data-s="' + V.turn + '"] .tm .p'); if (e) e.style.strokeDashoffset = (RL * (1 - Math.max(0, Math.min(1, l / tot)))).toFixed(1); const c = Math.ceil(l); if (c !== U.sec) { U.sec = c; if (c > 0 && c <= 5 && V.turn === V.me && (CAN.play || CAN.pick) && !U.sent) play("tick"); }
}
setInterval(tick, 200);

/* ---------------- taps ---------------- */
const DO = {
  back, shut, chat: () => chat(), set: () => { if (CAN.opts) { sheet("<h3>" + h(t("s_t")) + '</h3><div class="sc" id="si"></div>', "set"); setIn(); } }, aud: () => { if (V) { sheet("<h3>" + h(t("aud")) + '</h3><div class="sc ul" id="ai"></div>', "aud"); audIn(); } }, guide: () => sheet("<h3>" + h(t("b_rules")) + '</h3><div class="sc gd"><ol>' + [1, 2, 3, 4, 5, 6].map(i => "<li>" + h(t("g" + i)) + "</li>").join("") + "</ol></div>", "guide"),
  play: b => { const c = b.dataset.v; if (!CAN.play || U.sent) return; if (!CAN.play.t.includes(c)) { buzz("error"); return toast(t("must", {q: V.trick[0][1][1]})); } const L = U.L, r = b.getBoundingClientRect(), g = $("#stage").getBoundingClientRect(); U.from = {x: (r.left - g.left + 31 - L.w / 2) / L.k, y: (r.top - g.top + 45 - L.cy) / L.k, r: 0}; U.sent = c; buzz("light"); draw(); act({do: "play", t: c}); },
  pick: b => { if (!CAN.pick) return; buzz("light"); const c = CAN.pick; delete CAN.pick; act({do: "pick", t: b.dataset.v}).then(r => { if (r && !r.ok && V && V.phase === "pick" && V.turn === V.me) { CAN.pick = c; draw(); } }); }, wake: () => act({do: "back"}), take: () => { const c = CAN.seat; if (c) act({do: "seat", t: c.t[0]}); },
  seat: b => { const s = Number(b.parentNode.dataset.s), p = P(s); if ((!p || p.bot) && CAN.seat && CAN.seat.t.includes(s)) { buzz("light"); return act({do: "seat", t: s}); } if (p && !p.bot) player(p, s); },
  code: async () => { try { await navigator.clipboard.writeText(V.code); } catch (e) { const i = document.createElement("input"); i.value = V.code; document.body.appendChild(i); i.select(); try { document.execCommand("copy"); } catch (x) {} i.remove(); } toast(t("copied")); },
  invite: () => H.share && H.share(t("share", {c: V.code}), "https://t.me/" + H.bot + "?startapp=fisk_" + V.code), start: () => act({do: "start"}), stand: () => act({do: "stand"}), again: () => act({do: "again"}),
  resume: b => { shut(); resume(b.dataset.v); }, make: () => { buzz("light"); create(Number(H.start && H.start.g) || 0); }, join: () => { const c = $("#hc").value.toUpperCase().replace(/[^A-Z0-9]/g, ""); if (c.length !== 6) return toast(t("e_code")); $("#hc").blur(); join(c); }, room: b => join(b.dataset.v),
  snd: b => { snd = !snd; try { localStorage.setItem("fk_snd", snd ? "1" : "0"); } catch (e) {} b.innerHTML = ic(IC[snd ? "loud" : "still"]); toast(t(snd ? "snd_1" : "snd_0")); },
  leave: async () => { const c = C; shut(); const p = ask("act", {code: c, a: {do: "leave"}}); quit(); home(); await p; }, send: () => sendText(), opt: b => { const [k, x] = b.dataset.v.split("="); act({do: "opts", opts: {[k]: Number(x)}}); },
  mute: b => { const u = Number(b.dataset.v); U.mutes.has(u) ? U.mutes.delete(u) : U.mutes.add(u); shut(); }, kick: b => { shut(); act({do: "kick", u: Number(b.dataset.v)}); }, boss: b => { shut(); act({do: "host", u: Number(b.dataset.v)}); }
};
document.addEventListener("click", e => { sounds(); const b = e.target.closest("[data-a]"); if (b) { const f = DO[b.dataset.a]; if (f) f(b); } }, true);
document.addEventListener("pointerdown", e => { if (e.target.closest("#cs")) e.preventDefault(); });      /* sending keeps the keyboard */
function back() { if (U.sheet) return shut(); if (!V) return H.close && H.close(); if (live() && V.phase !== "over" && V.me != null) return sheet('<div class="ask"><b>' + h(t("lv_t")) + "</b><p>" + h(t("lv_s")) + '</p><div class="row"><button class="bt q" data-a="leave">' + h(t("lv_y")) + '</button><button class="bt main" data-a="shut">' + h(t("lv_n")) + "</button></div></div>"); DO.leave(); }

/* ---------------- sheets ---------------- */
function sheet(html, name) { U.sheet = name || "x"; const s = $("#sheet"); $(".sh", s).className = "sh " + (name || ""); $(".sh", s).innerHTML = '<i class="gr"></i>' + html; s.hidden = false; }
function shut() { if (U.sheet === "chat") U.unread = 0; U.sheet = null; const s = $("#sheet"); if (s.contains(document.activeElement)) document.activeElement.blur(); s.hidden = true; if (V) $("#bchat").classList.toggle("dot", U.unread > 0); }
(() => { let y = null, d = 0; const s = $("#sheet .sh"); s.addEventListener("touchstart", e => { const l = e.target.closest(".sc"); y = l && l.scrollTop > 0 || e.target.closest("input") ? null : e.touches[0].clientY; d = 0; }, {passive: true}); s.addEventListener("touchmove", e => { if (y == null) return; d = Math.max(0, e.touches[0].clientY - y); s.style.transform = d > 4 ? "translateY(" + d + "px)" : ""; }, {passive: true}); s.addEventListener("touchend", () => { s.style.transform = ""; if (y != null && d > 90) shut(); y = null; }); })();
function chat() { if (!V) return; U.unread = 0; sheet('<div class="ct"><button class="on">' + h(t("chat")) + '</button><button class="sn" data-a="snd">' + ic(IC[snd ? "loud" : "still"]) + '</button></div><div class="cl2 sc" id="cl"></div><div class="ci"><input id="ci" maxlength="160" autocomplete="off" enterkeyhint="send" dir="auto" placeholder="' + h(t("w_all")) + '"><button id="cs" data-a="send" aria-label="' + h(t("send")) + '">' + ic('<path d="M12 20V5M5.500 11.500L12 5l6.500 6.500"/>') + "</button></div>", "chat"); $("#ci").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); sendText(); } }); chatIn(true); }
function chatIn(end) {
  const l = $("#cl"); if (!l) return; const near = end || l.scrollHeight - l.scrollTop - l.clientHeight < 60; if (put(l, V.say.filter(m => !U.mutes.has(Number(m.uid))).map(m => { const p = [...V.seats, ...V.watch].find(q => q && !q.bot && q.uid === m.uid); return '<div class="ms' + (Number(m.uid) === ME ? " me" : "") + '">' + pic(p || {uid: m.uid, name: m.name}) + '<div><small dir="auto">' + h(m.name) + '</small><p dir="auto">' + h(m.x) + "</p></div></div>"; }).join("") || '<p class="mt">' + h(t("c_none")) + "</p>") && near || end) l.scrollTop = 1e6;
}
async function sendText() { const i = $("#ci"), x = i && i.value.trim(); if (!x) return; i.value = ""; const r = await act({do: "say", text: x}); if (r && !r.ok && $("#ci") && !$("#ci").value) $("#ci").value = x; if ($("#cl")) $("#cl").scrollTop = 1e6; }
const seg = (k, cur, l) => '<div class="sg3">' + l.map(x => '<button class="' + (x === cur ? "on" : "") + '" data-a="opt" data-v="' + k + "=" + x + '">' + x + "</button>").join("") + "</div>";
function setIn() { const o = CAN.opts; if (!o) return shut(); put($("#si"), "<label>" + h(t("s_goal")) + "</label>" + seg("goal", o.cur.goal, o.goal) + "<label>" + h(t("s_secs")) + "</label>" + seg("secs", o.cur.secs, o.secs) + '<div class="row">' + bt("q", "book", t("b_rules"), "guide") + "</div>"); }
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
