/* ---------------- a new view ---------------- */
const live = () => V.phase !== "lobby", COL = ["#ff2e55", "#2b7bff", "#10c46a", "#ffbb12"], DARK = ["#c8103a", "#1450d6", "#078a49", "#b96d00"];
const wipe = () => { for (const q of ["#mid", "#res", "#say"]) put($(q), ""); };
/* the app's own board over this page: the red page opens it with the number of the match and says what becomes of it. Without that (an old red page) the table stays */
function unboard() { clearTimeout(U.bt); U.b0 = 0; U.seen = false; if (H.board) H.board(null); }      /* the board is taken away; the next one is a fresh one */
function board(mid, tap) { clearTimeout(U.bt); if (!H.board) return; if (!mid) return unboard();
  if (tap && U.b0 && !U.seen && Date.now() - U.b0 > 15000) unboard();      /* asked for again after it never showed the game: a page that did not load whole would stay dead, so a fresh one */
  if (!U.b0) U.b0 = Date.now(); U.min = false; H.board(mid, ev => {
  if (ev === "live") { U.seen = true; U.min = false; clearTimeout(U.bt); } else if (ev !== "over" && U.mid) U.min = true;      /* "over": the board stays until the table has waited for the last move */
  if (ev === "exit") setTimeout(() => { if (U.mid && U.min && V && V.phase === "play") toast(t("e_board")); }, 1500);      /* it did not open (no network, another phone has the game): said, unless the table knows a reason by then */
  if (V) draw(); });
  U.bt = setTimeout(() => { if (U.mid && !U.min && V) { U.min = true; if (!U.seen && V.phase === "play") toast(t("e_board")); draw(); } }, 15000);      /* never came: the way back is offered */
}
function take(v) {
  if (!v || C !== v.code || V && v.ver < V.ver) return; const o = V; V = v; const got = new Set(v.say.map(m => m.at + "/" + m.uid)), news = v.say; v.say = (o ? o.say : []).filter(m => !got.has(m.at + "/" + m.uid)).concat(news).sort((a, b) => a.at - b.at).slice(-80);
  const d = v.now - Date.now() / 1000; off = off == null ? d : Math.max(off, d); CAN = {}; for (const c of v.mine.can || []) CAN[c.do] = c; const g = v.g, me = v.me;
  if (!o || o.phase !== v.phase) U.hide = false;
  const mid = v.my && v.my.mid || null, was = U.mid;
  if (mid !== was) { U.mid = mid; if (mid) { if (U.wait) { U.wait = false; unboard(); } board(mid); } else { const end = v.phase === "over" && was && !U.min; U.wait = end; setTimeout(() => { if (!U.mid) unboard(); U.wait = false; if (V) draw(); }, end ? 2600 : 0); } }      /* the last move is seen to its end before the result comes */
  if (o && v.phase === "over" && o.phase === "play") { const w = (g.win || []).includes(me); setTimeout(() => play(me == null || w ? "win" : "lose", me == null ? .5 : 1), U.wait ? 2700 : 400); buzz(w ? "success" : "light"); if (U.sheet && U.sheet !== "chat") shut(); }
  if (o && o.phase !== v.phase && U.sheet && U.sheet !== "chat" && (v.phase === "lobby" || o.phase === "lobby")) shut(); texts(news); draw();
}
function texts(l) {
  const was = U.at, first = U.fresh; U.fresh = false; for (const m of l) U.at = Math.max(U.at, m.at); if (first) return;
  for (const m of l) if (m.at > was && !U.mutes.has(Number(m.uid)) && Number(m.uid) !== ME) { if (U.sheet !== "chat") { U.unread++; U.bub = [{n: m.name, x: m.x, end: Date.now() + 3200 + m.x.length * 60}]; } play("msg"); }
}
const bt = (cls, i, txt, a, x = "") => '<button class="bt ' + cls + '" data-a="' + a + '"' + x + ">" + (i ? ic(IC[i]) : "") + (txt ? "<span>" + h(txt) + "</span>" : "") + "</button>";
const sayIn = () => put($("#say"), U.bub.map(b => '<div class="sy"><b dir="auto">' + h(b.n) + '</b><span dir="auto">' + h(b.x) + "</span></div>").join(""));

/* ---------------- the table: the app's board, and on each colour the one who plays it ---------------- */
function yard(s) {
  const v = V, g = v.g, p = v.seats[s], lob = v.phase === "lobby", can = lob && !p && CAN.seat && CAN.seat.t.includes(s), out = g && g.out.includes(s), plays = g && g.sat.includes(s);
  if (!p && !lob && !plays) return "";      /* a colour nobody took: the board shows it as it is */
  return '<button class="yd y' + s + (p ? "" : " empty") + (can ? " can" : "") + (s === v.me ? " me" : "") + (p && p.on === false ? " off" : "") + (out || p && p.left ? " gone" : "") + (g && g.turn === s ? " tn" : "") + (g && g.win.includes(s) ? " won" : "") +
    '" data-a="seat" data-s="' + s + '" style="--c:' + COL[s] + ";--d:" + DARK[s] + '"' + (p ? "" : ' aria-label="' + h(t("sit") + " · " + t("c_" + s)) + '"') + '><div class="av">' + (p ? pic(p) : '<div class="pf yp">' + ic(IC.plus) + "</div>") + '<div class="rg"></div>' + (p && p.uid === v.host && lob ? '<div class="cr">' + ic(IC.crown) + "</div>" : "") + "</div>" +
    '<small dir="auto">' + h(p ? (out || p.left ? t("p_out") : p.name) : t("sit")) + "</small>" + (g && plays && !out ? '<span class="pw">' + [0, 1, 2, 3].map(i => "<i" + (i < g.home[s] ? ' class="on"' : "") + "></i>").join("") + "</span>" : "") + "</button>";
}
function tableIn() {
  const v = V, g = v.g, lob = v.phase === "lobby", host = v.host === ME, n = v.seats.filter(Boolean).length, boss = [...v.seats, ...v.watch].find(p => p && p.uid === v.host), me = v.me, mine = g && me != null && g.live.includes(me); let hint, row;
  if (lob) {
    hint = me == null && n < 4 ? t("l_hint") : me == null && !host ? t("l_full") : host ? t(n < 2 ? "l_two" : "l_go") : t("l_wait", {x: N(boss)});
    row = [CAN.start ? bt("main", "", t("b_start"), "start") : "", bt("iv" + (CAN.start ? " s" : ""), "inv", t(CAN.start || innerWidth < 350 ? "b_inv" : "b_invite"), "invite"), CAN.stand ? bt("q s", "stand", t("b_stand"), "stand") : "", CAN.start ? "" : bt("q s", "book", t("b_rules"), "guide")];
  } else if (v.phase === "play") {
    hint = g.stage === "ready" ? "" : g.turn === me && mine ? t("p_me") : g.turn != null && v.seats[g.turn] ? t("p_turn", {x: N(v.seats[g.turn])}) : t("p_run");
    row = [mine ? bt("main grow", "play", t("p_open"), "board") : bt("q", "chat", t("chat"), "chat"), bt("q s", "out", t("leave"), "back")];
  } else { hint = ""; row = [CAN.again ? bt("main grow", "again", t("again"), "again") : bt("q", "chat", t("chat"), "chat"), bt("q" + (CAN.again ? " s" : ""), "out", t("leave"), "back")]; }
  const rdy = v.phase === "play" && g.stage === "ready" ? '<div class="rdy"><b>' + h(t("ready")) + '</b><i id="cnt">' + Math.max(1, Math.ceil(left(v.until) || 1)) + "</i><small>" + h(t("ready_s")) + "</small></div>" : "";
  put($("#mid"), '<div class="lt ' + v.phase + '"><p class="lh">' + rich(hint) + '</p><div class="bd" id="bd">' + BOARD + [0, 1, 2, 3].map(yard).join("") + rdy + "</div>" +
    (lob ? '<button class="rcode" data-a="code">' + h(t("l_code")) + " <b>" + v.code + "</b>" + ic(IC.copy) + "</button>" : v.phase === "play" && me == null ? '<p class="lw">' + h(t("p_watch")) + "</p>" : '<p class="lw"></p>') + "</div>");
  return row;
}
function resIn() {
  const v = V, g = v.g; if (v.phase !== "over" || U.hide || U.wait) return put($("#res"), ""); const me = v.me, cut = !g.rank.length || g.why === "incomplete" || g.why === "cut", w = g.win[0], wp = w != null && v.seats[w];
  const order = cut ? g.sat : g.rank.concat(g.sat.filter(s => !g.rank.includes(s)));
  put($("#res"), '<div class="rs"><h2>' + rich(cut || !wp ? t("w_cut") : g.win.includes(me) ? t("w_me") : t("w_x", {x: N(wp)})) + '</h2><div class="rl">' + order.map((s, i) => { const p = v.seats[s], out = g.out.includes(s); return p ? '<div class="rr' + (s === me ? " me" : "") + '">' + (cut ? "" : '<i class="md m' + (i + 1) + '">' + (i + 1) + "</i>") + '<span class="dot" style="background:' + COL[s] + '"></span>' + pic(p) + '<b dir="auto">' + h(p.name) + "</b>" + (out ? "<small>" + h(t("r_out")) + "</small>" : '<span class="pw" style="--c:' + COL[s] + '" aria-label="' + h(t("r_home", {n: g.home[s]})) + '">' + [0, 1, 2, 3].map(i => "<i" + (i < g.home[s] ? ' class="on"' : "") + "></i>").join("") + "</span>") + "</div>" : ""; }).join("") +
    '</div><button class="hd" data-a="hide">' + h(t("close")) + "</button></div>");
}
function draw() {
  for (const q of [$("#app"), $("#stage")]) if (q.scrollLeft || q.scrollTop) q.scrollLeft = q.scrollTop = 0; if (!V) return; const v = V, n = v.seats.filter(Boolean).length; $("#app").className = (v.phase === "play" ? "play" : v.phase === "over" ? "over" : "lob") + " ludo" + (v.me == null ? " wat" : "");
  const st = $("#stage"), bd = Math.max(190, Math.min(340, Math.floor(st.clientWidth * .73), st.clientHeight - 150)); st.style.setProperty("--bd", bd + "px");
  const row = tableIn(); resIn(); $("#bar .t b").textContent = t(v.phase === "lobby" ? "l_t" : "p_t"); $("#bar .t small span").textContent = (v.phase === "lobby" ? t("l_sub", {n, m: v.opts.turn}) : v.phase === "play" ? t("p_run") : "").replace(/[\u2068\u2069]/g, "");
  $("#bset").hidden = !CAN.opts; const vw = $("#bview"); vw.hidden = !live() || !v.watch.length; put(vw, ic(IC.eye) + v.watch.length); $("#bchat").classList.toggle("dot", U.unread > 0);
  put($("#top"), v.phase === "lobby" ? crowd(v.watch, ME, t("aud")) : ""); put($("#row"), row.filter(Boolean).join(""));
  if (U.sheet === "chat") chatIn(); if (U.sheet === "set") setIn(); if (U.sheet === "aud") audIn(); sayIn(); tick(); if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); }
}
function tick() {
  if (!V) return; const now = Date.now(); if (U.bub.length && U.bub[0].end < now) { U.bub = []; sayIn(); }
  const c = $("#cnt"); if (c && V.until) { const x = String(Math.max(1, Math.ceil(left(V.until)))); if (c.textContent !== x) c.textContent = x; }
}
setInterval(tick, 200);

