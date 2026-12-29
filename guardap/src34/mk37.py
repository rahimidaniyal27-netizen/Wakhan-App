# rev 36 -> rev 37 of new.js: groups first, the space of ONE group with its own five pages, live admins, the people of the bot for the staff, a quiet refresh of what is on the screen
s = open('new_v36.js', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:90], s.count(a)); s = s.replace(a, b)
def cut(a, b, new):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a)); i = s.index(a); j = s.index(b, i); s = s[:i] + new + s[j:]
rep('const MAIN = ["home", "group", "mem", "more"], TABOF = {home: "home", group: "group", mem: "mem", games: "games", more: "more", sub: "more", staff: "more", me: "more", pc: "more"};',
    'const MAIN = ["gsum", "group", "adm", "mem", "more"], TABOF = {home: "home", gsum: "home", group: "home", adm: "home", mem: "home", more: "home", sub: "home", games: "games", staff: "staff", me: "me", pc: "pc"};\nconst GNV = [["gsum", "g_sum"], ["group", "protect"], ["adm", "g_adm"], ["mem", "t_mem"], ["more", "t_more"]];')
cut('function setHead(o) {', 'function headHome() {}', '''function setHead(o) {
  const g = o.g, tx = '<div class="htx"><h1 id="ttl">' + (g ? '<span dir="auto">' + h(g.title) + '</span>' : h(o.t || "")) + '</h1><small id="sub">' + h(o.s || "") + '</small></div>';
  $("hd2").innerHTML = g ? '<div class="hgs">' + av(g) + tx + '</div>' : o.me && ME ? '<div class="hgs" role="button" onclick="go(\\'me\\')">' + avc(ME.name, ME.uid, ME.pic) + tx + '</div>' : tx;
  $("hpill").innerHTML = o.pill || "";
  const n = $("gnav"), t = curTab(); n.classList.toggle("on", !!o.nav); n.innerHTML = o.nav ? GNV.map(k => '<span role="tab" class="' + (k[0] === t ? "on" : "") + '" onclick="go(\\'' + k[0] + '\\')">' + h(T(k[1])) + '</span>').join("") : "";
}
/* the head of every page of a group: its picture and name, how long the plan lasts, and its five pages */
function gHead() {
  const g = G, sub = g.sub || {};
  setHead({g: g, nav: 1, s: (g.members ? T("h_members", {n: fmt(g.members)}) + " · " : "") + T("role_" + g.role) + (g.can_edit ? "" : " · " + T("no_edit")),
    pill: '<span class="hp" role="button" onclick="shopFor(CID)"><i class="' + (sub.active ? "ok" : "") + '"></i>' + h(sub.active ? (sub.days != null ? T("h_days_n", {n: sub.days}) : T("sub")) : T(sub.wait ? "sub_wait" : "sub_off")) + '</span>'});
}
''')
rep('function showStaffTab() {}', 'function showStaffTab() { $("t-staff").style.display = ME && ME.staff ? "" : "none"; }')
rep('const e = $("t-more"); if (e && ME) e.classList.toggle("unr", !!ME.unread); }', 'const e = $("t-pc"); if (e && ME) e.classList.toggle("unr", !!ME.unread); }')
rep('const m = {home: T("home"), group: T("protect"), mem: T("t_mem"), games: T("games"), more: T("t_more")};', 'const m = {home: T("t_groups"), pc: T("t_chats"), games: T("games"), staff: T("t_staff"), me: T("t_me")};')
rep('''  if (t === "me" || t === "sub" || t === "staff") { go(RET); return; } go("home");''', '''  if (t === "sub") { go(CID && MAIN.includes(RET) ? RET : "home"); return; } go("home");''')
cut('function pickCid() {', '/* the group shown last', '''function pickCid() { return CID; }
function go(tab) {
  if ($("sheet").classList.contains("on")) closeSheet();
  const was = curTab(); if (tab === "pc" && was !== "pc") PCB = was;
  if (MAIN.includes(tab) && !CID) tab = "home";
  if (tab === "staff" && !(ME && ME.staff)) return;
  if (tab !== "sub") $("pbar").classList.remove("on");
  if (tab === "sub" && was !== "sub") RET = MAIN.includes(was) ? was : "home";
  document.querySelectorAll(".scr").forEach(e => e.classList.remove("on")); document.querySelectorAll(".tab div").forEach(e => e.classList.remove("on"));
  $("s-" + tab).classList.add("on"); $("t-" + TABOF[tab]).classList.add("on"); meBtn(); if (ME) showStaffTab();
  MAIN.concat("home").forEach(t => { if (t !== tab) $("s-" + t).innerHTML = ""; });      /* one page at a time: no switch stands twice in the document */
  HTOPIC = null; SUB = null; if (tab !== "staff") SSUB = null; setHead({t: ""}); setBack(MAIN.includes(tab));
  if (MAIN.includes(tab)) { if (!G || G.id !== CID) G = (CID && (GC[CID] || savedGroup(CID))) || null; const old = G; loadGroup(); if (old && Date.now() - (GT[CID] || 0) > 15000) freshGroup(CID, old); }
  if (tab === "home") drawGroups();
  if (tab === "sub") renderSub(); if (tab === "games") renderGames(); if (tab === "staff") loadStaff(); if (tab === "me") renderMe(); if (tab === "pc") renderPc();
  window.scrollTo(0, 0);
}
function renderHome() { if (curTab() === "home" && !SUB && !HTOPIC) drawGroups(); }
/* a group whose plan has ended opens on its renewal page; "force" (all settings) goes inside all the same */
function openGroup(cid, force) {
  const m = ME.groups.find(g => g.id === cid); closeSheet(); CID = cid; G = null; SUB = null; LS.set("wk_cid_" + UID0, cid);
  if (m && m.sub && !m.sub.active && !force && ["owner", "developer", "assistant"].includes(m.role)) { shopFor(cid); return; }
  go("gsum");
}
function protPick(id) { closeSheet(); if (id !== CID) { haptic("medium"); openGroup(id, true); } }
''')
rep('G = g; const a = document.activeElement; if (!MAIN.includes(curTab()) || curTab() === "mem" || SUB', 'G = g; const a = document.activeElement; if (!MAIN.includes(curTab()) || curTab() === "mem" || curTab() === "adm" || $("sheet").classList.contains("on") || SUB')
rep('const subBox = () => $("s-" + (MAIN.includes(curTab()) ? curTab() : "group"));', 'const subBox = () => $("s-" + (MAIN.includes(curTab()) || curTab() === "me" ? curTab() : "gsum"));')
rep('function closeSub() { SUB = null; SECK = null; setBack(false); drawRoot(); window.scrollTo(0, SY); }', 'function closeSub() { SUB = null; SECK = null; setBack(MAIN.includes(curTab())); drawRoot(); window.scrollTo(0, SY); }')
rep('''function drawRoot() { const t = curTab(); if (t === "home") drawHome(); else if (t === "group") drawProtect(); else if (t === "mem") drawMembers(); else if (t === "more") drawMore(); }''',
    '''function drawRoot() { const t = curTab(); if (t === "home") drawGroups(); else if (t === "me") renderMe(); else if (!G) return; else if (t === "gsum") drawSummary(); else if (t === "group") drawProtect(); else if (t === "adm") drawAdmins(); else if (t === "mem") drawMembers(); else if (t === "more") drawMore(); }''')
rep('''  if (!CID) { G = null; SUB = null; setBack(false); drawRoot(); return; }''', '''  if (!CID) { go("home"); return; }''')
rep('''setHead({t: tab === "home" ? T("app_name") : T({group: "protect", mem: "t_mem", more: "t_more"}[tab])}); box.innerHTML''', '''setHead({t: ((ME && ME.groups.find(z => z.id === CID)) || {}).title || T("app_name")}); box.innerHTML''')
rep('''if (ps === "queue") { openQueue(); return; }
  SUB = null; setBack(false); drawRoot();''', '''if (ps === "queue") { const k = PQK; PQK = ""; openQueue(k); return; }
  SUB = null; setBack(true); drawRoot();''')
# ---- the first page of a group
cut('function drawHome() {', '/* ---- protection ---- */', '''let PQK = "";
const qOn = k => { const m = modelOf(k); return !!m && (k.startsWith("locks.") ? m.v !== "free" : !!m.v); };
async function quickT(k, el, tile) {
  const m = modelOf(k); if (!m) return; if (!G.can_edit) { toast(T("no_edit")); return; } const on = qOn(k); el.classList.toggle("on", !on);
  await setv(k, k.startsWith("locks.") ? (on ? "free" : "delete") : (on ? 0 : 1), null); el.classList.toggle("on", qOn(k));
  if (tile) { const sm = el.querySelector("small"); if (sm) sm.textContent = T(qOn(k) ? "mo_on" : "mo_off"); }
}
const QKS = [["raid", "shield"], ["night", "night"], ["locks.link", "link"]];
function drawSummary() {
  const box = $("s-gsum"), g = G, t = g.today, q = g.queue || {}, sub = g.sub || {}, bad = (g.health && g.health.bad) || 0, caught = (t.removed || 0) + (t.tabchi || 0);
  gHead();
  const state = !sub.active ? ["b", "sub_off", "h_off"] : bad ? ["w", "h_care", "h_check"] : ["", "h_awake", "h_safe"];
  let x = '<section class="hr"><div class="hx"><div class="ht"><span class="stt ' + state[0] + '"><i></i>' + h(T(state[1])) + '</span><b>' + h(T(state[2])) + '</b><p>' + h(T("h_today", {n: fmt(caught)})) + '</p></div><div class="drg">' + (ART("dragon") ? '<img src="' + ART("dragon") + '" alt="" decoding="async" onerror="artBad(this,\\'shield\\')">' : pic("dragon", "shield")) + '</div></div>' +
    '<div class="lvs"><small>' + h(T("h_level")) + '</small>' + levelSeg() + '</div></section>';
  const qk = QKS.filter(k => modelOf(k[0]));
  if (qk.length) x += '<div class="h2">' + h(T("g_quick")) + '</div><div class="tls">' + qk.map(k => '<div class="tl2 qt' + (qOn(k[0]) ? " on" : "") + '" role="button" onclick="quickT(\\'' + k[0] + '\\',this,1)">' + pic(k[1]) + '<b>' + h(modelOf(k[0]).label) + '</b><small>' + h(T(qOn(k[0]) ? "mo_on" : "mo_off")) + '</small></div>').join("") + '</div>';
  const rows = QK.filter(k => q[k[0]]).map(k => rw(pic(k[2]), h(T(k[1])), h(T("h_wait_n", {n: q[k[0]]})), '<span class="bg">' + q[k[0]] + '</span>' + CV, "openQueue('" + k[0] + "')"));
  if (bad) rows.push(rw(pic("alert"), h(T("health")), h(T("health_bad", {n: bad})), '<span class="bg">' + bad + '</span>' + CV, "openHealth()"));
  x += '<div class="h2">' + h(T("h_wait")) + '</div><div class="ls">' + (rows.length ? rows.join("") : '<div class="calm">' + pic("ok", "ok", "s") + h(T("h_none_wait")) + '</div>') + '</div>';
  const d7 = g.days || [], mx = Math.max(1, ...d7.map(d => d.removed)), wk = d7.reduce((a, d) => a + d.removed, 0);
  x += '<div class="wk" role="button" onclick="openStats(7)"><div class="n"><b>' + fmt(wk) + '</b><small>' + h(T("h_week")) + '</small></div><div class="bs">' + d7.map(d => '<i style="height:' + Math.max(4, Math.round(44 * d.removed / mx)) + 'px"></i>').join("") + '</div></div>';
  x += '<div class="ls">' + rw(pic("stats"), h(T("stats30")), h(T("stats_hint")), CV, "openStats()") + rw(pic("log"), h(T("timeline")), h(T("timeline_hint")), CV, "openTimeline()") + '</div>';
  box.innerHTML = x; if (!PT.open) PT.open = performance.now(); fetchAhead();
}
''')
rep('''  setHead({t: T("protect"), s: G.title + (G.can_edit ? "" : " · " + T("no_edit"))});
  const p = modelOf("preset"); let x = "";''', '''  gHead();
  const p = modelOf("preset"); let x = "";''')
rep('''function drawMembers() {
  setHead({t: T("t_mem"), s: G.title});''', '''function drawMembers() {
  gHead();''')
rep('''$("sub").textContent = (d.count ? T("m_sub", {n: fmt(d.count), a: d.admins}) + " · " : "") + G.title;
  $("mbf")''', '''$("mbf")''')
rep('''rw(avc(m.name, m.uid), '<span dir="auto">' + h(m.name) + '</span>', h(T("m_line"''', '''rw(avc(m.name, m.uid, m.pic), '<span dir="auto">' + h(m.name) + '</span>', h(T("m_line"''')
rep('''<div class="r1">' + avc(j.name, j.uid) + ''', '''<div class="r1">' + avc(j.name, j.uid, j.pic) + ''')
rep('''if (curTab() === "group" && !SUB) { const y = scrollY; drawProtect(); scrollTo(0, y); } }''', '''if (curTab() === "group" && !SUB) { const y = scrollY; drawProtect(); scrollTo(0, y); } }''')
# ---- "more" of a group: everything else that belongs to this group, the plan too
cut('function drawMore() {', 'function langSheet() {', '''function drawMore() {
  gHead();
  const sc = modelOf("sched"), rp = modelOf("reply_list"), wl = modelOf("welcome"), sub = G.sub || {}, bad = (G.health && G.health.bad) || 0, has = k => G.sections.some(s => s.key === k), lg = G.sections.find(s => s.key === "lang"), r1 = [], r2 = [];
  if (wl) r1.push(rw(pic("welcome"), h(T("mo_welcome")), "", vl2(T(wl.v ? "mo_on" : "mo_off")) + CV, "openSection('join',['welcome','welcome_text','welcome_tools'])"));
  if (sc) r1.push(rw(pic("time"), h(T("mo_sched")), "", vl2(T("mo_active", {n: sc.rows.length})) + CV, "openSection('join',['sched'])"));
  if (rp) r1.push(rw(pic("chat"), h(T("mo_replies")), "", vl2(T("mo_replies_n", {n: rp.rows.length})) + CV, "openSection('replies')"));
  if (has("xp")) r1.push(rw(pic("game"), h(G.sections.find(s => s.key === "xp").title), "", CV, "openSection('xp')"));
  r2.push(rw(pic("copy"), h(T("backup")), "", CV, "openBackup()"));
  if (G.health) r2.push(rw(pic(bad ? "alert" : "ok"), h(T("health")), "", (bad ? '<span class="bg">' + bad + '</span>' : vl2(T("ok"))) + CV, "openHealth()"));
  if (has("report")) r2.push(rw(pic("report"), h(G.sections.find(s => s.key === "report").title), "", CV, "openSection('report')"));
  if (lg) r2.push(rw(pic("lang"), h(lg.title), "", CV, "openSection('lang')"));
  $("s-more").innerHTML = '<div class="ls">' + rw(pic("premium"), h(T("sub")), h(sub.active && sub.until ? T("sub_until") + " " + sub.until : ""), vl2(sub.active && sub.days != null ? T("h_days_n", {n: sub.days}) : T(sub.wait ? "sub_wait" : "sub_off")) + CV, "shopFor(CID)") + '</div>' +
    (r1.length ? '<div class="h2">' + h(T("mo_tools")) + '</div><div class="ls">' + r1.join("") + '</div>' : "") + '<div class="h2">' + h(T("mo_manage")) + '</div><div class="ls">' + r2.join("") + '</div>';
}
''')
rep('''if (!MAIN.includes(curTab())) go("more"); if (!SUB) SUB = "help"; openTopic(sec); }''', '''if (!MAIN.includes(curTab()) && curTab() !== "me") go("me"); if (!SUB) SUB = "help"; openTopic(sec); }''')
s += r'''/* ================= rev 37: the first page is the list of my groups; a group is a space of its own; what is on the screen is read again by itself ================= */
const DOTS = '<svg class="i" viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="19" cy="12" r="1.4"/></svg>';
let GQ = "";
function drawGroups() {
  const box = $("s-home"); if (!ME) return; showStaffTab();
  const gs = ME.groups, t = ME.today || {};
  setHead({me: 1, t: T("hello_n", {n: ME.name}), s: gs.length ? T("h_today", {n: fmt((t.removed || 0) + (t.tabchi || 0))}) : T("app_name")});
  if (!gs.length) { box.innerHTML = '<div class="hr"><div class="hx"><div class="ht"><b style="margin-top:0">' + h(T("my_groups")) + '</b><p>' + h(T("none")) + '</p></div><div class="drg">' + pic("dragon0", "shield") + '</div></div><div class="bts" style="margin:12px 0 0"><span class="bt s" onclick="addGroup()">' + h(T("sh_new")) + '</span><span class="bt" onclick="go(\'sub\')">' + h(T("sub")) + '</span></div></div>'; return; }
  const sum = {joins: 0, reports: 0, vision: 0}; gs.forEach(g => { const q = g.queue || {}; sum.joins += q.joins || 0; sum.reports += q.reports || 0; sum.vision += (q.vision || 0) + (q.cases || 0); });
  const had = $("gq") && document.activeElement === $("gq");
  let x = '<section class="wt"><div class="wh"><b>' + h(T("h_wait")) + '</b><small>' + h(T("w_all")) + '</small></div>' + (sum.joins + sum.reports + sum.vision ? '<div class="wc">' + [["joins", "q_k_joins", "ok"], ["reports", "q_k_reports", "w"], ["vision", "w_susp", "bad"]].map(k => '<div class="' + k[2] + (sum[k[0]] ? "" : " z") + '" role="button" onclick="waitOpen(\'' + k[0] + '\')"><b>' + sum[k[0]] + '</b><small>' + h(T(k[1])) + '</small></div>').join("") + '</div>' : '<div class="calm">' + pic("ok", "ok", "s") + h(T("h_none_wait")) + '</div>') + '</section>';
  x += '<label class="srch">' + I("search") + '<input id="gq" type="search" enterkeyhint="search" autocomplete="off" placeholder="' + h(T("g_find")) + '" value="' + h(GQ) + '" oninput="GQ=this.value;paintGroups()"></label>';
  x += '<div class="h2">' + h(T("my_groups")) + '<i>' + gs.length + '</i></div><div id="gls"></div><div class="addg" role="button" onclick="addGroup()">' + I("plus") + h(T("sh_new")) + '</div>';
  box.innerHTML = x; paintGroups(); if (had) { const e = $("gq"); e.focus(); e.setSelectionRange(GQ.length, GQ.length); }
  if (!PT.open) PT.open = performance.now();
}
const gWait = g => { const q = g.queue || {}; return (q.joins || 0) + (q.reports || 0) + (q.vision || 0) + (q.cases || 0); };
function paintGroups() {
  const q = GQ.trim().toLowerCase(), gs = ME.groups.filter(g => !q || String(g.title).toLowerCase().includes(q));
  $("gls").innerHTML = gs.length ? gs.map(g => { const n = gWait(g), st = !g.sub.active ? ["w", T(g.sub.wait ? "sub_wait" : "sub_off")] : n ? ["bad", T("w_n", {n: n})] : g.health === "rights" ? ["w", T("h_care")] : ["ok", T("w_safe")];
    return '<div class="gc"><div class="gm" role="button" onclick="haptic();openGroup(' + g.id + ')">' + av(g) + '<div class="tx"><b dir="auto">' + h(g.title) + '</b><small><span class="pill ' + st[0] + '">' + h(st[1]) + '</span>' + (g.members ? '<i>' + h(T("h_members", {n: fmt(g.members)})) + '</i>' : "") + '</small></div></div><span class="qb" role="button" aria-label="' + h(T("g_quick")) + '" onclick="quickSheet(' + g.id + ')">' + DOTS + '</span></div>'; }).join("") : '<div class="emp">' + pic("search") + h(T("pc_nobody")) + '</div>';
}
/* a number of the card "waiting for you": one group has such things -> straight into it; several -> which one? */
function waitOpen(kind) {
  const n = g => { const q = g.queue || {}; return kind === "vision" ? (q.vision || 0) + (q.cases || 0) : q[kind] || 0; }, gs = ME.groups.filter(g => n(g)); if (!gs.length) return; haptic();
  if (gs.length === 1) { jumpQueue(gs[0].id, kind); return; }
  openSheet(T("h_wait"), gs.map(g => '<div class="sr" role="button" onclick="jumpQueue(' + g.id + ',\'' + kind + '\')">' + av(g) + '<div class="gt"><b dir="auto">' + h(g.title) + '</b></div><span class="bg">' + n(g) + '</span></div>').join(""));
}
function jumpQueue(cid, kind) { const g = ME.groups.find(z => z.id === cid), q = (g && g.queue) || {}; closeSheet(); CID = cid; G = null; LS.set("wk_cid_" + UID0, cid); PENDING_SUB = "queue"; PQK = kind === "vision" && !q.vision ? "cases" : kind; go("gsum"); }
/* the three dots of a group: what is switched most, without going inside */
async function quickSheet(cid) {
  const m = ME.groups.find(g => g.id === cid); if (!m) return; haptic(); openSheet(m.title, '<div class="note">' + h(T("loading")) + '</div>');
  let g; try { g = await fetchGroup(cid); } catch (e) { closeSheet(); toast(T("fail")); return; }
  if (!$("sheet").classList.contains("on") || curTab() !== "home") return; CID = cid; G = g;
  const rows = QKS.filter(k => modelOf(k[0])).map(k => { const it = modelOf(k[0]); return rw(pic(k[1]), h(it.label), h(it.hint || ""), '<div class="tg ' + (qOn(k[0]) ? "on" : "") + '" onclick="quickT(\'' + k[0] + '\',this)"' + (g.can_edit ? "" : ' style="pointer-events:none;opacity:.6"') + '></div>'); });
  $("sheet").querySelector(".bd").innerHTML = '<div class="ls">' + rows.join("") + '</div><div class="bts' + (m.sub.active ? " c1" : "") + '">' + (m.sub.active ? "" : '<span class="bt" onclick="closeSheet();shopFor(' + cid + ')">' + h(T("q_renew")) + '</span>') + '<span class="bt s" onclick="openGroup(' + cid + ',true)">' + h(T("q_all_set")) + '</span></div>';
}
/* ---- the admins of this group: read again every 5 seconds ---- */
let AD = null, ADU = 0;
function drawAdmins() { gHead(); if (AD && AD.cid === CID) paintAdmins(); else $("s-adm").innerHTML = '<div class="note">' + h(T("loading")) + '</div>'; admLoad(); }
async function admLoad(quiet) {
  const cid = CID; let d; try { d = await api(gurl("admins")); } catch (e) { if (!quiet && curTab() === "adm" && !(AD && AD.cid === cid)) $("s-adm").innerHTML = '<div class="center">' + h(e.message === "auth" ? T("auth") : T("err")) + '<br><br><span class="btn3" onclick="admLoad()">' + h(T("retry")) + '</span></div>'; return; }
  if (cid !== CID || !d || !d.admins) return; d.cid = cid; const same = AD && JSON.stringify(AD) === JSON.stringify(d); AD = d; if (same || curTab() !== "adm") return;
  if (!SUB) { const y = scrollY; paintAdmins(); scrollTo(0, y); } else if (SUB === "adm1" && !document.querySelector("#s-adm .busy")) paintAdmin();
}
const APILL = a => a.owner ? ["st-ban", "role_owner"] : a.senior ? ["st-mute", "role_senior"] : a.safe ? ["ok", "safe_l"] : ["w", "manual_l"];
function aDid(a) { if (a.owner) return T("a_all_r"); const d = a.did || {}, p = [], b = (d.ban || 0) + (d.kick || 0); if (b) p.push(T("a_ban_n", {n: b})); if (d.mute) p.push(T("a_mute_n", {n: d.mute})); return p.length ? T("a_today", {t: p.join(LANG === "en" ? ", " : "، ")}) : a.title || T("a_idle"); }
function paintAdmins() {
  const L = AD.admins, man = L.filter(a => !a.owner && !a.safe).length; let x = "";
  if (man) x += '<div class="ls">' + rw(pic("shield"), h(T("a_manual_n", {n: man})), h(T("a_manual_s")), '<span class="bt s sm">' + h(T("a_make_safe")) + '</span>', "openSafe()") + '</div>';
  x += '<div class="h2">' + h(T("a_count", {n: L.length})) + '<i class="lv"><u></u>' + h(T("a_live")) + '</i></div><div class="ls">' + L.map(a => { const p = APILL(a); return rw(avc(a.name, a.id, a.pic), '<span dir="auto">' + h(a.name) + '</span>', h(aDid(a)), '<span class="pill ' + p[0] + '">' + h(T(p[1])) + '</span>' + CV, "openAdmin(" + a.id + ")"); }).join("") + '</div>';
  if (G.sections.some(s => s.key === "admins")) x += '<div class="ls">' + rw(pic("alert"), h(T("a_rules")), h(T("a_rules_s")), CV, "openSection('admins',['abm','abm_soft','abm_hard','lock_info'])") + '</div>';
  $("s-adm").innerHTML = x;
}
function openAdmin(id) { haptic(); SUB = "adm1"; ADU = id; subHead(T("a_rights"), G.title); paintAdmin(); }
function paintAdmin() {
  const a = AD && AD.admins.find(z => z.id === ADU); if (!a) { closeSub(); return; } const p = APILL(a), off = ' style="opacity:.45;pointer-events:none"';
  let x = '<section class="mcd"><div class="id">' + avc(a.name, a.id, a.pic) + '<div class="tx"><b dir="auto">' + h(a.name) + '</b><small>' + (a.username ? '<bdi dir="ltr">@' + h(a.username) + '</bdi>' : '<bdi dir="ltr">' + a.id + '</bdi>') + (a.title ? ' · ' + h(a.title) : "") + '</small></div><div class="pls"><span class="pill ' + p[0] + '">' + h(T(p[1])) + '</span></div></div></section>';
  if (a.owner) { $("s-adm").innerHTML = x + '<div class="note">' + h(T("a_owner_all")) + '</div>'; return; }
  const tgc = k => AD.can_grant && a.safe && AD.bot.can_promote_members && (!k[2] || AD.is_owner);
  x += '<div class="h2">' + h(T("a_in_tg")) + '<i>' + h(T(a.safe ? "a_tg_now" : "manual_l")) + '</i></div><div class="ls sw">' + AD.tgr.map(k => rw("", h(k[1]), tgc(k) && !AD.bot[k[0]] && !a.tg[k[0]] ? h(T("a_bot_lacks")) : "", '<div class="tg ' + (a.tg[k[0]] ? "on" : "") + '"' + (tgc(k) && (AD.bot[k[0]] || a.tg[k[0]]) ? ' onclick="admTg(' + a.id + ',\'' + k[0] + '\',this)"' : off) + '></div>')).join("") + '</div>';
  if (!a.safe) x += '<div class="ls">' + rw(pic("shield"), h(T("a_manual_1")), h(T("a_manual_s")), '<span class="bt s sm">' + h(T("a_make_safe")) + '</span>', "openSafe()") + '</div>';
  const bc = AD.can_grant && (!a.senior || AD.is_owner);
  x += '<div class="h2">' + h(T("a_in_bot")) + '</div><div class="ls sw">' + RIGHTS.map(r => rw("", h(T("r_" + r[0])), "", '<div class="tg ' + (a.rights.includes(r[0]) ? "on" : "") + '"' + (bc ? ' onclick="adm(' + a.id + ',\'right\',\'' + r[0] + '\',this)"' : off) + '></div>')).join("") +
    rw("", h(T("senior_l")), h(T("a_senior_s")), '<div class="tg ' + (a.senior ? "on" : "") + '"' + (AD.is_owner ? ' onclick="adm(' + a.id + ',\'senior\',null,this)"' : off) + '></div>') + '</div>';
  x += '<div class="bts' + (a.safe && AD.is_owner ? "" : " c1") + '"><span class="bt p" onclick="openTimeline(' + a.id + ')">' + h(T("a_his")) + '</span>' + (a.safe && AD.is_owner ? '<span class="bt s" onclick="if(confirm(\'' + h(T("demote_q")) + '\'))adm(' + a.id + ',\'demote\',null,this)">' + h(T("demote")) + '</span>' : "") + '</div>';
  $("s-adm").innerHTML = x;
}
async function admTg(uid, k, el) {
  haptic(); el.classList.add("busy"); const on = el.classList.contains("on");
  try { const r = await api(gurl("admin"), {uid: uid, action: "tg", right: k, value: on ? 0 : 1}); if (r.ok) { el.classList.toggle("on", !!r.v); const a = AD && AD.admins.find(z => z.id === uid); if (a) a.tg[k] = !!r.v; toast(T("saved")); } else toast(terr(r)); } catch (e) { toast(T("fail")); }
  el.classList.remove("busy");
}
function openSafe() {
  haptic(); SUB = "safe"; subHead(T("a_safe_t"), G.title); const man = (AD ? AD.admins : []).filter(a => !a.owner && !a.safe), stp = (n, a, b) => '<div class="stp2"><em>' + n + '</em><div><b>' + h(T(a)) + '</b><small>' + h(T(b)) + '</small></div></div>';
  $("s-adm").innerHTML = '<section class="mcd">' + stp(1, "a_s1", "a_s1s") + stp(2, "a_s2", "a_s2s") + stp(3, "a_s3", "a_s3s") + '</section>' + (man.length ? '<div class="h2">' + h(T("a_manual_list")) + '</div><div class="ls">' + man.map(a => rw(avc(a.name, a.id, a.pic), '<span dir="auto">' + h(a.name) + '</span>', h(a.title || ""), '<span class="pill w">' + h(T("manual_l")) + '</span>')).join("") + '</div>' : '<div class="emp">' + pic("ok") + h(T("a_all_safe")) + '</div>');
}
/* ---- staff: everybody who started the bot or opened the app ---- */
let PP = {d: null, q: "", rows: []}, PPT = 0;
const loadStaff0 = loadStaff;
loadStaff = async function () { await loadStaff0(); if (curTab() === "staff" && !SSUB && !$("pprow")) $("s-staff").insertAdjacentHTML("afterbegin", '<div class="ls" id="pprow">' + rw(pic("group"), h(T("pp_t")), h(T("pp_s")), (PP.d ? vl2(fmt(PP.d.total)) : "") + CV, "openPeople()") + '</div>'); };
function openPeople() {
  haptic(); SSUB = "people"; setBack(true); $("ttl").textContent = T("pp_t"); $("sub").textContent = T("pp_s");
  $("s-staff").innerHTML = '<label class="srch">' + I("search") + '<input id="ppq" type="search" enterkeyhint="search" autocomplete="off" placeholder="' + h(T("m_find")) + '" value="' + h(PP.q) + '" oninput="pplType(this.value)"></label><div class="kp3" id="ppk"></div><div id="ppb"><div class="note">' + h(T("loading")) + '</div></div>';
  if (PP.d) paintPeople(); pplLoad(); window.scrollTo(0, 0);
}
function pplType(v) { PP.q = v.trim(); clearTimeout(PPT); PPT = setTimeout(() => pplLoad(), 320); }
async function pplLoad(more) {
  const q = PP.q, off = more ? PP.rows.length : 0; let d; try { d = await api("/wk/api/s/staff/people?off=" + off + (q ? "&q=" + encodeURIComponent(q) : "")); } catch (e) { return; }
  if (!d || !d.rows || q !== PP.q || SSUB !== "people") return; const rows = more ? PP.rows.concat(d.rows) : d.rows, same = PP.d && JSON.stringify([PP.d.total, PP.d.day, PP.d.new, PP.rows]) === JSON.stringify([d.total, d.day, d.new, rows]);
  PP.d = d; PP.rows = rows; if (!same && $("ppb")) { const y = scrollY; paintPeople(); scrollTo(0, y); }
}
function paintPeople() {
  const d = PP.d; $("ppk").innerHTML = '<div><b>' + fmt(d.total) + '</b><small>' + h(T("pp_total")) + '</small></div><div><b>' + fmt(d.day) + '</b><small>' + h(T("pp_day")) + '</small></div><div><b>' + fmt(d.new) + '</b><small>' + h(T("pp_new")) + '</small></div>';
  $("ppb").innerHTML = (PP.rows.length ? '<div class="ls">' + PP.rows.map(p => rw(avc(p.name, p.uid, p.pic), '<span dir="auto">' + h(p.name) + '</span>', (p.username ? '<bdi dir="ltr">@' + h(p.username) + '</bdi> · ' : "") + h(p.when), (p.new ? '<span class="pill ok">' + h(T("pp_new1")) + '</span>' : "") + '<span class="pill' + (p.start ? "" : " w") + '">' + h(T(p.start ? "pp_start" : "pp_app")) + '</span>', p.username ? "tgLink('https://t.me/" + h(p.username) + "')" : "")).join("") + '</div>' : '<div class="emp">' + pic("search") + h(T("pc_nobody")) + '</div>') +
    (d.more ? '<div class="bts c1"><span class="bt" onclick="this.classList.add(\'busy\');pplLoad(true)">' + h(T("m_more")) + '</span></div>' : "");
}
/* ---- my own page: the language of the app sits here now ---- */
const drawMe0 = drawMe;
drawMe = function () { drawMe0(); const v = document.querySelector("#s-me .ver"), x = '<div class="ls">' + rw(pic("lang"), h(T("app_lang")), "", vl2((LANGS.find(l => l[0] === LANG) || LANGS[0])[1]) + CV, "langSheet()") + '</div>'; if (v) v.insertAdjacentHTML("beforebegin", x); else $("s-me").insertAdjacentHTML("beforeend", x); };
/* ---- what is on the screen is read again by itself: lists that move every 5 seconds, the rest every 10. Never while somebody types, a sheet is open or a switch is on its way ---- */
let LVB = false, LVC = 0;
async function liveTick() {
  const a = document.activeElement;
  if (LVB || document.hidden || !ME || RM || MAF || $("sheet").classList.contains("on") || (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName)) || document.querySelector(".busy")) return;
  LVB = true; LVC++; const t = curTab(), n = EDITS;
  try {
    if (t === "adm" && (!SUB || SUB === "adm1")) await admLoad(true);
    else if (t === "staff" && SSUB === "people") { if (PP.rows.length <= 40) await pplLoad(); }
    else if (SUB === "q") { const cid = CID, d = await api(gurl("queue")); if (SUB === "q" && cid === CID && n === EDITS && d && !d.error && JSON.stringify(d) !== JSON.stringify(Q)) { Q = d; const y = scrollY; drawQueue(); scrollTo(0, y); } }
    else if (LVC % 2) {}
    else if (t === "home" && !SUB && !HTOPIC) { const m = await api("/wk/api/s/me"); if (m && m.groups && n === EDITS && curTab() === "home") { delete m.tok; const same = JSON.stringify([m.groups, m.unread, m.today, m.pic, m.name]) === JSON.stringify([ME.groups, ME.unread, ME.today, ME.pic, ME.name]); m.ui = ME.ui; m.lang = ME.lang; ME = m; if (UID0) LS.set("wk_me_" + UID0, {v: MEV, me: ME}); if (!same) { const y = scrollY; drawGroups(); meBtn(); scrollTo(0, y); } } }
    else if (MAIN.includes(t) && t !== "mem" && t !== "adm" && !SUB && !HTOPIC && G) await freshGroup(CID, G);
    else if (t === "mem" && !SUB && !MB.q && MB.rows.length <= 30 && scrollY < 200) { const cid = CID, u = "/wk/api/s/g/" + cid + "/members?f=" + MB.f + "&off=0", d = await api(u); if (d && d.rows && cid === CID && curTab() === "mem" && !SUB && !MB.q && n === EDITS && JSON.stringify(d) !== JSON.stringify(MB.d)) { SC[u] = {t: Date.now(), d: d}; MB.d = d; MB.rows = d.rows; paintMembers(); } }
  } catch (e) {}
  LVB = false;
}
setInterval(liveTick, 5000);
'''
open('new.js', 'w', encoding='utf-8').write(s)
print('new.js', len(s))
