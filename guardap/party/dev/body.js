/* ---------------- a new view ---------------- */
const QUIZ = KIND === "quiz", LI = {fa: 0, ps: 1, en: 2}[lang()] || 0, live = () => V.phase !== "lobby", L5 = [0, 1, 2, 3, 4], mmss = x => { const s = Math.max(0, Math.ceil(x - .05)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
const wipe = () => { for (const q of ["#strip", "#mid", "#kb", "#res", "#say"]) put($(q), ""); };
function take(v) {
  if (!v || C !== v.code || V && v.ver < V.ver) return; const o = V; V = v; const got = new Set(v.say.map(m => m.at + "/" + m.uid)), news = v.say; v.say = (o ? o.say : []).filter(m => !got.has(m.at + "/" + m.uid)).concat(news).sort((a, b) => a.at - b.at).slice(-80);
  const d = v.now - Date.now() / 1000; off = off == null ? d : Math.max(off, d); CAN = {}; for (const c of v.mine.can || []) CAN[c.do] = c; const g = v.g, og = o && o.g, me = v.me;
  if (!g || !og || o.phase !== v.phase) { U.cur = []; U.sent = null; U.hide = false; U.flip = -1; }
  if (QUIZ && g && (!og || og.i !== g.i || og.stage !== g.stage)) { if (g.stage === "ask") { U.sent = null; if (og) buzz("light"); } if (g.stage === "show" && og && og.stage === "ask" && me != null) { const ok = g.pick[me] === g.right; play(ok ? "ok" : "no"); buzz(ok ? "success" : "error"); } }
  if (!QUIZ && g && me != null && v.my) { const n = v.my.rows.length, was = o && o.my ? o.my.rows.length : og ? 0 : n; if (n !== was) { U.cur = []; U.sent = null; if (n > was) { const c = v.my.rows[n - 1][1]; U.flip = n - 1; play(c === "ggggg" ? "ok" : "pop"); buzz(c === "ggggg" ? "success" : "light"); } } }
  if (o && v.phase === "over" && o.phase === "play") { const w = (g.win || []).includes(me); setTimeout(() => play(me == null || w ? "win" : "lose", me == null ? .5 : 1), 500); if (U.sheet && U.sheet !== "chat") shut(); if (!QUIZ) { U.ended = true; setTimeout(() => { U.ended = false; if (V && V.phase === "over") draw(); }, 1400); } }
  if (o && o.phase !== v.phase && U.sheet && U.sheet !== "chat" && (v.phase === "lobby" || o.phase === "lobby")) shut(); texts(news); draw();
}
function texts(l) {
  const was = U.at, first = U.fresh; U.fresh = false; for (const m of l) U.at = Math.max(U.at, m.at); if (first) return;
  for (const m of l) if (m.at > was && !U.mutes.has(Number(m.uid)) && Number(m.uid) !== ME) { if (U.sheet !== "chat") { U.unread++; U.bub = [{n: m.name, x: m.x, end: Date.now() + 3200 + m.x.length * 60}]; } play("msg"); }
}
const bt = (cls, i, txt, a, x = "") => '<button class="bt ' + cls + '" data-a="' + a + '"' + x + ">" + (i ? ic(IC[i]) : "") + (txt ? "<span>" + h(txt) + "</span>" : "") + "</button>";
const sayIn = () => { const e = $("#say"), s = $("#strip"); e.style.top = (s.offsetHeight + 8) + "px"; put(e, U.bub.map(b => '<div class="sy"><b dir="auto">' + h(b.n) + '</b><span dir="auto">' + h(b.x) + "</span></div>").join("")); };

/* ---------------- the room before the game: everybody picks a place ---------------- */
function lobbyIn() {
  const v = V; put($("#strip"), ""); put($("#kb"), ""); put($("#res"), ""); const host = v.host === ME, n = v.seats.filter(Boolean).length, boss = [...v.seats, ...v.watch].find(p => p && p.uid === v.host);
  put($("#mid"), '<div class="lb"><div class="sts n' + v.seats.length + '">' + v.seats.map((p, s) => '<button class="st' + (p ? "" : " empty") + (!p && CAN.seat && CAN.seat.t.includes(s) ? " can" : "") + (s === v.me ? " me" : "") + (p && p.on === false ? " off" : "") + '" data-a="seat" data-s="' + s + '"><div class="av">' + (p ? pic(p) : '<div class="pf">' + ic(IC.plus) + "</div>") + '<div class="rg"></div>' + (p && p.uid === v.host ? '<div class="cr">' + ic(IC.crown) + "</div>" : "") + '</div><small dir="auto">' + h(p ? p.name : t("sit")) + "</small></button>").join("") +
    "</div><p>" + rich(v.me == null && n < v.seats.length ? t("l_hint") : v.me == null && !host ? t("l_full") : host ? t("l_go") : t("l_wait", {x: N(boss)})) + '</p><button class="rcode" data-a="code">' + h(t("l_code")) + " <b>" + v.code + "</b>" + ic(IC.copy) + "</button></div>");
  return [CAN.start ? bt("main", "", t("b_start"), "start") : "", bt("iv" + (CAN.start ? " s" : ""), "inv", t(CAN.start || innerWidth < 350 ? "b_inv" : "b_invite"), "invite"), CAN.stand ? bt("q s", "stand", t("b_stand"), "stand") : "", CAN.start ? "" : bt("q s", "book", t("b_rules"), "guide")];
}

/* ---------------- quiz ---------------- */
function quizIn() {
  const v = V, g = v.g, me = v.me, st = g.stage, q = g.q, over = v.phase === "over", ord = v.seats.map((p, s) => s).filter(s => v.seats[s]).sort((a, b) => g.score[b] - g.score[a] || a - b), top = Math.max(0, ...ord.map(s => g.score[s]));
  put($("#kb"), ""); put($("#strip"), over ? "" : ord.map(s => { const p = v.seats[s], pk = st === "show" ? g.pick[s] : null; return '<div class="pc' + (s === me ? " me" : "") + (p.left || p.on === false ? " off" : "") + (top > 0 && g.score[s] === top ? " top" : "") + '"><div class="av">' + pic(p) + '<div class="rg"></div>' + (st === "ask" && g.done[s] ? '<i class="ok">' + ic(IC.tick) + "</i>" : st === "show" && g.gain[s] ? '<i class="gn" dir="ltr">+' + g.gain[s] + "</i>" : st === "show" && pk != null ? '<i class="nx">' + ic(IC.x) + "</i>" : "") + "</div><b>" + g.score[s] + "</b></div>"; }).join(""));
  if (over) {
    const place = s => 1 + ord.filter(x => g.score[x] > g.score[s]).length, head = !g.win.length ? t("r_none") : g.win.length > 1 ? t("r_tie") : g.win[0] === me ? t("w_me") : t("w_x", {x: N(P(g.win[0]))});
    put($("#res"), ""); put($("#mid"), '<div class="rs"><h2>' + h(head.replace(/[\u2068\u2069]/g, "")) + '</h2><div class="rl">' + ord.map(s => '<div class="rr' + (s === me ? " me" : "") + '"><i class="md m' + (g.score[s] ? place(s) : 9) + '">' + place(s) + "</i>" + pic(v.seats[s]) + '<b><span dir="auto">' + h(v.seats[s].name) + "</span></b><small>" + h(t("r_ok", {n: g.ok[s], m: g.n})) + "</small><em>" + g.score[s] + "</em></div>").join("") + "</div></div>"); return head;
  }
  if (st === "ready") { put($("#mid"), ""); put($("#res"), '<div class="rdy"><b>' + h(t("ready")) + '</b><i id="cnt"></i><small>' + h(t("q_info", {n: g.n, s: g.secs})) + "</small></div>"); return t("ready"); }
  const mine = me == null ? null : st === "ask" ? (v.my && v.my.pick != null ? v.my.pick : U.sent) : g.pick[me], can = !!CAN.ans && U.sent == null, show = st !== "ask";
  const fb = me == null ? "" : !show ? (mine != null ? t("q_sent") : "") : mine == null ? t("q_none") : mine === g.right ? t("q_ok", {n: "\u2066+" + g.gain[me] + "\u2069"}) : t("q_bad");
  put($("#res"), ""); put($("#mid"), '<div class="qz"><div class="qc"><div class="qh"><span>' + h(t("c_" + q.c)) + "</span><b>" + (g.i + 1) + " / " + g.n + '</b></div><div class="qtm"><i id="tm"></i></div><h2 dir="auto">' + h(q.t[LI] || q.t[0]) + '</h2></div><div class="ans">' + q.o.map((o, k) => { const who = show ? v.seats.filter((p, s) => p && g.pick[s] === k) : []; return '<button class="an k' + k + (show ? (k === g.right ? " ok" : k === mine ? " bad" : " dim") : mine != null ? (k === mine ? " sel" : " dim") : "") + '" data-a="ans" data-v="' + k + '"' + (can ? "" : " disabled") + '><i class="gm"></i><span dir="auto">' + h(o[LI] || o[0]) + '</span><div class="who">' + who.slice(0, 4).map(p => pic(p)).join("") + (who.length > 4 ? "<em>+" + (who.length - 4) + "</em>" : "") + "</div></button>"; }).join("") +
    '</div><p class="fb' + (show && me != null ? (mine === g.right ? " ok" : " bad") : "") + '">' + h(fb) + "</p></div>");
  return (me == null ? t("watch") + " · " : "") + t("q_n", {i: g.i + 1, n: g.n});
}

/* ---------------- word ---------------- */
const KB = {fa: ["ضصثقفغعهخحجچ", "شسیبلاتنمکگ", "ظطزژرذدپو"], en: ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]}, RANK = {g: 3, y: 2, x: 1};
function wordIn() {
  const v = V, g = v.g, me = v.me, over = v.phase === "over", rows = me != null && v.my ? v.my.rows : [], fin = me != null ? g.fin[me] : null, sat = v.seats.map((p, s) => s).filter(s => v.seats[s]), go = g.stage === "go";
  const mini = (s, big) => { const p = v.seats[s], f = g.fin[s]; return '<div class="op ' + g.lang + (p.left || p.on === false ? " off" : "") + (f ? f.ok ? " won" : " lost" : "") + (big ? " big" : "") + (s === me ? " me" : "") + '"><div class="av">' + pic(p) + '<div class="rg"></div>' + (f ? '<i class="' + (f.ok ? "rk" : "nx") + '">' + (f.ok ? g.rank.indexOf(s) + 1 : ic(IC.x)) + "</i>" : "") + '</div><div class="mg">' + [0, 1, 2, 3, 4, 5].map(r => "<p>" + L5.map(i => '<i class="' + ((g.grid[s][r] || "")[i] || "") + '"></i>').join("") + "</p>").join("") + "</div>" + (big ? '<small dir="auto">' + h(p.name) + "</small>" : "") + "</div>"; };
  put($("#strip"), me == null ? "" : sat.filter(s => s !== me).map(s => mini(s)).join(""));
  if (me == null) put($("#mid"), '<div class="wa"><div class="wl">' + sat.map(s => mini(s, true)).join("") + "</div><p>" + h(t("w_watch")) + "</p></div>");
  else {
    if (put($("#mid"), '<div class="wg ' + g.lang + '" id="wg">' + [0, 1, 2, 3, 4, 5].map(r => '<div class="wr" id="wr' + r + '"></div>').join("") + "</div>")) U.rows = {};
    for (let r = 0; r < 6; r++) { const done = rows[r], cur = r === rows.length && !fin && !over ? U.cur : null, e = $("#wr" + r), cl = "wr" + (done && r === U.flip ? " new" : "") + (cur ? " cur" : ""); if (e.className.replace(" shk", "") !== cl) e.className = cl; put(e, L5.map(i => { const ch = done ? done[0][i] : cur ? cur[i] || "" : ""; return '<i class="tl ' + (done ? done[1][i] : ch ? "in" : "") + '" style="--d:' + i * 110 + 'ms">' + h(ch) + "</i>"; }).join("")); }
  }
  const st = {}; for (const [w, c] of rows) for (const i of L5) if (!st[w[i]] || RANK[c[i]] > RANK[st[w[i]]]) st[w[i]] = c[i];
  put($("#kb"), me == null || over ? "" : fin ? '<div class="fin ' + (fin.ok ? "ok" : "bad") + '"><b>' + h(t(fin.ok ? "w_found" : "w_fail", {n: fin.n})) + "</b><small>" + h(t("w_others")) + "</small></div>" :
    '<div class="kbd ' + g.lang + (go && !U.sent ? "" : " wait") + '">' + KB[g.lang].map((r, j) => "<p>" + (j === 2 ? '<button class="k w ent" data-a="key" data-v="enter" aria-label="Enter">' + ic(IC.tick) + "</button>" : "") + [...r].map(k => '<button class="k ' + (st[k] || "") + '" data-a="key" data-v="' + k + '">' + k + "</button>").join("") + (j === 2 ? '<button class="k w" data-a="key" data-v="del" aria-label="Delete">' + ic(IC.del) + "</button>" : "") + "</p>").join("") + "</div>");
  if (g.stage === "ready") { put($("#res"), '<div class="rdy"><b>' + h(t("ready")) + '</b><i id="cnt"></i><small>' + h(t("h_sub")) + "</small></div>"); return t("ready"); }
  if (!over || U.hide || U.ended) { put($("#res"), ""); return over ? t("the_word") + ": " + g.word : null; }
  const ord = g.rank.concat(sat.filter(s => !g.rank.includes(s))), head = !g.win.length ? t("w_none") : g.win[0] === me ? t("w_me") : t("w_x", {x: N(P(g.win[0]))});
  put($("#res"), '<div class="rs wd"><small>' + h(t("the_word")) + '</small><div class="wr ' + g.lang + '">' + [...g.word].map(c => '<i class="tl g">' + h(c) + "</i>").join("") + "</div><h2>" + h(head.replace(/[\u2068\u2069]/g, "")) + '</h2><div class="rl">' + ord.map(s => { const f = g.fin[s], k = g.rank.indexOf(s); return '<div class="rr' + (s === me ? " me" : "") + '"><i class="md m' + (k < 0 ? 9 : k + 1) + '">' + (k < 0 ? "–" : k + 1) + "</i>" + pic(v.seats[s]) + '<b><span dir="auto">' + h(v.seats[s].name) + "</span></b><small>" + h(f && f.ok ? t("r_in", {n: f.n, s: mmss(f.sec)}) : t("r_no")) + "</small></div>"; }).join("") + '</div><button class="hd" data-a="hide">' + h(t("close")) + "</button></div>");
  return head;
}
function key(k) {
  const g = V && V.g; if (!g || QUIZ || !CAN.guess || U.sent || U.sheet) return;
  if (k === "del") { if (!U.cur.length) return; U.cur.pop(); } else if (k === "enter") {
    if (U.cur.length < 5) { buzz("error"); toast(t("w_five")); const e = $("#wr" + CAN.guess.n); if (e) { e.classList.remove("shk"); void e.offsetWidth; e.classList.add("shk"); } return; }
    U.sent = true; draw(); act({do: "guess", w: U.cur.join(""), n: CAN.guess.n}); return;
  } else { if (U.cur.length >= 5) return; U.cur.push(k); }
  buzz("light"); draw();
}
document.addEventListener("keydown", e => { if (QUIZ || !V || !V.g || U.sheet || !CAN.guess || e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key, c = V.g.lang === "en" ? k.toUpperCase() : ({"آ": "ا", "ي": "ی", "ك": "ک"}[k] || k); if (k === "Enter") key("enter"); else if (k === "Backspace") key("del"); else if (c.length === 1 && KB[V.g.lang].join("").includes(c)) key(c); else return; e.preventDefault(); });

/* ---------------- everything on the glass ---------------- */
function draw() {
  for (const q of [$("#app"), $("#stage")]) if (q.scrollLeft || q.scrollTop) q.scrollLeft = q.scrollTop = 0; if (!V) return; const v = V, g = v.g, n = v.seats.filter(Boolean).length; $("#app").className = (v.phase === "play" ? "play" : v.phase === "over" ? "over" : "lob") + " " + KIND + (v.me == null ? " wat" : "");
  let title = t("title"), sub = "", row = [], top = "";
  if (v.phase === "lobby") { title = t("l_t"); sub = t("l_sub", {n, m: QUIZ ? v.opts.n : v.opts.mins}); top = crowd(v.watch, ME, t("aud")); row = lobbyIn(); U.sub = null; }
  else { sub = QUIZ ? quizIn() : wordIn(); const me = v.me, k = me != null && v.my && !QUIZ ? v.my.rows.length : 0, fin = !QUIZ && me != null && g.fin[me]; U.sub = QUIZ || sub != null ? null : () => (me == null ? t("watch") : fin ? t("w_others") : t("w_try", {n: Math.min(6, k + 1)})) + " · " + mmss(left(V.until)); if (U.sub) sub = U.sub(); }
  if (v.phase === "over") row = [CAN.again ? bt("main grow", "again", t("again"), "again") : bt("q", "chat", t("chat"), "chat"), bt("q" + (CAN.again ? " s" : ""), "out", t("leave"), "back")];
  $("#bar .t b").textContent = title; $("#bar .t small span").textContent = String(sub).replace(/[\u2068\u2069]/g, ""); $("#bset").hidden = !CAN.opts; const vw = $("#bview"); vw.hidden = !live() || !v.watch.length; put(vw, ic(IC.eye) + v.watch.length); $("#bchat").classList.toggle("dot", U.unread > 0);
  put($("#top"), top); put($("#row"), row.filter(Boolean).join("")); const m = $("#mid"), wg = $("#wg"); if (wg) { const ts = Math.max(26, Math.min(58, Math.floor((m.clientHeight - 38) / 6), Math.floor((m.clientWidth - 52) / 5))); wg.style.setProperty("--ts", ts + "px"); }
  if (U.sheet === "chat") chatIn(); if (U.sheet === "set") setIn(); if (U.sheet === "aud") audIn(); sayIn(); tick(); if (!shown) { shown = true; requestAnimationFrame(() => H.ready && H.ready()); }
}
function tick() {
  if (!V) return; const now = Date.now(), g = V.g; if (U.bub.length && U.bub[0].end < now) { U.bub = []; sayIn(); }
  if (U.sub) { const s = U.sub(), e = $("#bar .t small span"); if (e.textContent !== s) e.textContent = s; } if (!g || V.phase !== "play") return; const l = left(V.until), c = $("#cnt"); if (c) { const x = String(Math.max(1, Math.ceil(l))); if (c.textContent !== x) c.textContent = x; }
  if (QUIZ) { const m = $("#tm"); if (m) { m.style.setProperty("--f", (g.stage === "ask" ? Math.max(0, Math.min(1, l / g.secs)) : 0).toFixed(3)); m.classList.toggle("hot", g.stage === "ask" && l <= 5); } }
  if (QUIZ ? g.stage === "ask" && CAN.ans && U.sent == null : g.stage === "go" && CAN.guess) { const s = Math.ceil(l); if (s !== U.sec) { U.sec = s; if (s > 0 && s <= (QUIZ ? 3 : 10)) play("tick"); } }
}
setInterval(tick, 200);

