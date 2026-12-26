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

