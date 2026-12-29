/* ================= rev 34: the light look. Home, protection, members and "more" are pages of ONE group (the one in the red band of the home page). ================= */
const MAIN = ["gsum", "group", "adm", "mem", "more"], TABOF = {home: "home", gsum: "home", group: "home", adm: "home", mem: "home", more: "home", sub: "home", games: "games", staff: "staff", me: "me", pc: "pc"};
const GNV = [["gsum", "g_sum"], ["group", "protect"], ["adm", "g_adm"], ["mem", "t_mem"], ["more", "t_more"]];
const fmt = n => Number(n || 0).toLocaleString("en-US");
const CV = '<svg class="i cv" viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6"/></svg>';
const ART = n => { const v = GV("art"); return v === "0" ? "" : "/wk/gs/art/" + v + "/" + n + ".webp"; };
function artBad(e, ic, c) { const s = document.createElement("span"); s.className = "pcf" + (c ? " " + c : ""); s.innerHTML = I(ic); e.replaceWith(s); }
const pic = (n, ic, c) => { const u = ART(n); return u ? '<img class="pc' + (c ? " " + c : "") + '" src="' + u + '" alt="" decoding="async" onerror="artBad(this,\'' + (ic || n) + '\',\'' + (c || "") + '\')">' : '<span class="pcf' + (c ? " " + c : "") + '">' + I(ic || n) + '</span>'; };
const lic = n => '<span class="pcf s">' + (ICONS[n] ? I(n) : I("lock")) + '</span>';
const rw = (lead, t, s, right, tap, cls) => '<div class="rw' + (tap ? "" : " st") + (cls ? " " + cls : "") + '"' + (tap ? ' role="button" onclick="' + tap + '"' : "") + '>' + lead + '<div class="tx"><b>' + t + '</b>' + (s ? '<small>' + s + '</small>' : "") + '</div>' + (right || "") + '</div>';
const avc = (name, uid, p) => '<div class="av a' + (Math.abs(Number(uid) || 0) % 5) + '">' + h(ini(name)) + (p ? '<img src="' + h(p) + '" alt="" decoding="async" onerror="this.remove()">' : "") + '</div>';
const vl2 = (t, k) => '<span class="vl2' + (k ? " k" : "") + '">' + h(t) + '</span>';
const terr = r => T("e_" + r.error) === "e_" + r.error ? (r.error || T("fail")) : T("e_" + r.error);
/* ---- answers are kept: a page seen before (or fetched ahead) stands there at once, the fresh answer follows and is drawn only when it differs. A change of anything empties the store (api) ---- */
const GT = {}, PT = {open: 0, srv: 0};
async function swr(url, draw, stay) {
  const o = SC[url]; if (o) { draw(o.d, true); if (Date.now() - o.t < 10000) return true; }
  const n = EDITS; let d; try { d = await (SC[url] && SC[url].p || ahead(url)); } catch (e) { if (o) return true; throw e; }
  if (n !== EDITS) { if (o) return true; d = await ahead(url); }
  if (stay && !stay()) return false; if (!o || JSON.stringify(o.d) !== JSON.stringify(d)) draw(d, false); return true;
}
const FL = {};
function ahead(url) { if (FL[url]) return FL[url]; const n = EDITS, p = api(url).then(d => { if (n === EDITS && d && !d.error) SC[url] = {t: Date.now(), d: d}; return d; }).finally(() => { if (FL[url] === p) delete FL[url]; }); return FL[url] = p; }
const gurl = p => "/wk/api/s/g/" + CID + "/" + p, need = d => { if (!d) throw new Error("bad"); return d; };
let AHT = 0;
function fetchAhead() {      /* what is opened most, fetched one after the other while nobody waits */
  clearTimeout(AHT); const cid = CID; AHT = setTimeout(async () => { for (const p of ["members?f=all&off=0", "queue", "stats?days=" + ST.days, "stats?days=7"]) { if (CID !== cid || document.hidden || RM || MAF) return; const u = gurl(p); if (p === "queue" && G && !G.queue_n) continue; if (!SC[u]) try { await ahead(u); } catch (e) { return; } } }, 500);
}
/* ---- the red band. Not called "head": Telegram for iPhone puts global variables css, head and style into every page ---- */
function setHead(o) {
  const g = o.g, tx = '<div class="htx"><h1 id="ttl">' + (g ? '<span dir="auto">' + h(g.title) + '</span>' : h(o.t || "")) + '</h1><small id="sub">' + h(o.s || "") + '</small></div>';
  $("hd2").innerHTML = g ? '<div class="hgs">' + av(g) + tx + '</div>' : o.me && ME ? '<div class="hgs" role="button" onclick="go(\'me\')">' + avc(ME.name, ME.uid, ME.pic) + tx + '</div>' : tx;
  $("hpill").innerHTML = o.pill || "";
  const n = $("gnav"), t = curTab(); n.classList.toggle("on", !!o.nav); n.innerHTML = o.nav ? GNV.map(k => '<span role="tab" class="' + (k[0] === t ? "on" : "") + '" onclick="go(\'' + k[0] + '\')">' + h(T(k[1])) + '</span>').join("") : "";
}
/* the head of every page of a group: its picture and name, how long the plan lasts, and its five pages */
function gHead() {
  const g = G, sub = g.sub || {};
  setHead({g: g, nav: 1, s: (g.members ? T("h_members", {n: fmt(g.members)}) + " · " : "") + T("role_" + g.role) + (g.can_edit ? "" : " · " + T("no_edit")),
    pill: '<span class="hp" role="button" onclick="shopFor(CID)"><i class="' + (sub.active ? "ok" : "") + '"></i>' + h(sub.active ? (sub.days != null ? T("h_days_n", {n: sub.days}) : T("sub")) : T(sub.wait ? "sub_wait" : "sub_off")) + '</span>'});
}
function headHome() {}
function showStaffTab() { $("t-staff").style.display = ME && ME.staff ? "" : "none"; }
function meBtn() { const e = $("t-pc"); if (e && ME) e.classList.toggle("unr", !!ME.unread); }
function tabLabels() { const m = {home: T("t_groups"), pc: T("t_chats"), games: T("games"), staff: T("t_staff"), me: T("t_me")}; for (const k in m) $("t-" + k).querySelector("span").textContent = m[k]; }
/* ---- Telegram's own back button stands where its cross was; a sheet, a chat or a game borrows it and gives it back ---- */
let BKF = null, BKO = null, BKP = false, RET = "more", SY = 0;
const HASBB = !!(TG && TG.BackButton && INIT) && (!TG.isVersionAtLeast || TG.isVersionAtLeast("6.1"));
function tgApply() { const want = BKO || (BKP ? topBtn : null); try { if (BKF && BKF !== want) TG.BackButton.offClick(BKF); if (want && BKF !== want) TG.BackButton.onClick(want); BKF = want; if (want) TG.BackButton.show(); else TG.BackButton.hide(); } catch (e) {} }
function tgBack(f) { BKO = f || null; tgApply(); }
function setBack(on) { BKP = !!on; $("topbtn").classList.toggle("on", BKP && !HASBB); tgApply(); }
function topBtn() {
  const t = curTab(); haptic();
  if (t === "pc") { go(PCB); return; } if (t === "sub" && SH.ord) { SH.ord = null; drawShop(); return; } if (SSUB) { loadStaff(); return; } if (HTOPIC) { closeTopic(); return; } if (SUB) { closeSub(); return; }
  if (t === "sub") { go(CID && MAIN.includes(RET) ? RET : "home"); return; } go("home");
}
function pickCid() { return CID; }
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
/* the group shown last is kept on the phone: the home page is there at once, the fresh one follows */
const GKEY = () => "wk_g34_" + UID0;
function savedGroup(cid) { const o = UID0 ? LS.get(GKEY()) : null; return o && o.g && o.g.id === cid && o.lang === LANG ? o.g : null; }
function fetchGroup(cid) {
  if (GP[cid]) return GP[cid];
  const pre = window.WK0G && WK0G.cid === cid ? WK0G.p : null; window.WK0G = null;
  const p = (pre ? pre.then(g => g && g.sections ? g : api("/wk/api/s/g/" + cid)) : api("/wk/api/s/g/" + cid)).then(g => { if (!g || !g.sections) throw new Error("bad"); GC[cid] = g; GT[cid] = Date.now(); if (UID0 && cid === CID) LS.set(GKEY(), {lang: LANG, g: g}); return g; }).finally(() => { if (GP[cid] === p) delete GP[cid]; });
  return GP[cid] = p;
}
async function freshGroup(cid, old) {
  const n = EDITS; let g; try { g = await fetchGroup(cid); } catch (e) { return; }
  if (CID !== cid || G !== old || n !== EDITS || JSON.stringify(g) === JSON.stringify(old)) return;
  G = g; const a = document.activeElement; if (!MAIN.includes(curTab()) || curTab() === "mem" || curTab() === "adm" || $("sheet").classList.contains("on") || SUB || HTOPIC || (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName))) return;
  const y = scrollY; drawRoot(); scrollTo(0, y);
}
const subBox = () => $("s-" + (MAIN.includes(curTab()) || curTab() === "me" ? curTab() : "gsum"));
function subHead(title, sub) { if (!BKP) SY = scrollY; setHead({t: title, s: sub || ""}); setBack(true); window.scrollTo(0, 0); }
function closeSub() { SUB = null; SECK = null; setBack(MAIN.includes(curTab())); drawRoot(); window.scrollTo(0, SY); }
function backRow() { return ""; }
function drawRoot() { const t = curTab(); if (t === "home") drawGroups(); else if (t === "me") renderMe(); else if (!G) return; else if (t === "gsum") drawSummary(); else if (t === "group") drawProtect(); else if (t === "adm") drawAdmins(); else if (t === "mem") drawMembers(); else if (t === "more") drawMore(); }
async function loadGroup() {
  const tab = curTab(); if (!MAIN.includes(tab)) return; const box = $("s-" + tab);
  if (!CID) { go("home"); return; }
  if (!G || G.id !== CID) {
    setHead({t: ((ME && ME.groups.find(z => z.id === CID)) || {}).title || T("app_name")}); box.innerHTML = '<div class="center">' + h(T("loading")) + '</div>'; const want = CID;
    try { const g = await fetchGroup(want); if (want !== CID) return; G = g; }
    catch (e) { if (want !== CID) return; box.innerHTML = '<div class="center">' + h(e.message === "auth" ? T("auth") : T("err")) + ' <br><br><span class="btn3" onclick="G=null;loadGroup()">' + h(T("retry")) + '</span></div>'; return; }
    if (curTab() !== tab) return;
  }
  const want = PENDING_SEC; PENDING_SEC = null; const ps = PENDING_SUB; PENDING_SUB = null;
  if (want && want !== "quick" && G.sections.some(s => s.key === want)) { openSection(want, want === SECK ? SECF : null); return; }
  if (ps === "stats") { openStats(); return; } if (ps === "backup") { openBackup(); return; } if (ps === "queue") { const k = PQK; PQK = ""; openQueue(k); return; }
  SUB = null; setBack(true); drawRoot();
}
/* ---- the three levels: from free to strict (the bot's "calm" is the strictest one) ---- */
const LVN = {open: "lv_open", normal: "lv_normal", calm: "lv_calm"}, LVO = ["open", "normal", "calm"], lvo = p => p.opts.slice().sort((a, b) => LVO.indexOf(a[0]) - LVO.indexOf(b[0]));
/* ---- the title stays between Telegram's buttons while the page is scrolled (full screen only) ---- */
let STKT = 0;
function stick() { STKT = 0; const e = $("stk"), on = scrollY > 24; if (e._on !== on) { e._on = on; e.classList.toggle("on", on); } if (on) { const t = ($("ttl") || {}).textContent || ""; if (e._t !== t) { e._t = t; e.firstChild.textContent = t; } } }
addEventListener("scroll", () => { if (!STKT) STKT = requestAnimationFrame(stick); }, {passive: true});
/* dates as the group reads them: jalali for dari and pashto */
const JF = (() => { try { return new Intl.DateTimeFormat("en-u-ca-persian-nu-latn", {year: "numeric", month: "2-digit", day: "2-digit", timeZone: "UTC"}); } catch (e) { return null; } })();
function jdate(t, short) { const d = new Date(t), g = d.toISOString().slice(0, 10); if (LANG === "en" || !JF) return short ? g.slice(5) : g; const o = {}; JF.formatToParts(d).forEach(p => o[p.type] = p.value); return (short ? "" : o.year + "/") + o.month + "/" + o.day; }
const jday = s => jdate(s + "T00:00:00Z", true);
/* the same pictures everywhere, also on the older pages */
const IPM = {eyeoff: "antiporn", ban: "ban", chat: "chat", credit: "credit", crown: "crown", group: "group", headset: "headset", megaphone: "megaphone", ok: "ok", premium: "premium", search: "search", star: "star", time: "time", shield: "shield", lock: "lock", warn: "warn", help: "help", night: "night", report: "report", lang: "lang", stats: "stats", link: "link", game: "game", bot: "bot", login: "welcome", bell: "bell", key: "key", text: "text", alert: "alert", copy: "copy", settings: "settings", log: "log", note: "note", trash: "trash", mute: "mute", user: "id", id: "id", rules: "rules", calendar: "calendar", captcha: "captcha", photo: "photo", antiporn: "antiporn"};
const IP = n => { const u = IPM[n] && ART(IPM[n]); return u ? '<img src="' + u + '" alt="" decoding="async" onerror="this.outerHTML=I(\'' + n + '\')">' : I(n); };
const chatRow = () => rw(pic("chat"), h(T("pf_chats")), "", (ME.unread ? '<span class="bg">' + (ME.unread > 99 ? "99+" : ME.unread) + '</span>' : "") + CV, "go('pc')");
/* ---- home ---- */
const QK = [["joins", "q_joins", "welcome", "q_k_joins"], ["reports", "q_reports", "report", "q_k_reports"], ["vision", "q_vision", "antiporn", "q_k_vision"], ["cases", "q_cases", "alert", "q_k_cases"]];
const lockItem = () => { if (!G) return null; for (const s of G.sections) for (const it of s.items) if (it.t === "L") return it; return null; };
function levelSeg(cls) { const p = modelOf("preset"); if (!p || !p.opts) return ""; return '<div class="seg" id="k-preset"' + (G.can_edit ? "" : ' style="pointer-events:none;opacity:.7"') + '>' + lvo(p).map(o => '<span class="' + (String(o[0]) === String(p.v) ? "on" : "") + '" onclick="setv(\'preset\', \'' + o[0] + '\', this.parentNode)">' + h(o[1]) + '</span>').join("") + '</div>'; }
let PQK = "";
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
  let x = '<section class="hr"><div class="hx"><div class="ht"><span class="stt ' + state[0] + '"><i></i>' + h(T(state[1])) + '</span><b>' + h(T(state[2])) + '</b><p>' + h(T("h_today", {n: fmt(caught)})) + '</p></div><div class="drg">' + (ART("dragon") ? '<img src="' + ART("dragon") + '" alt="" decoding="async" onerror="artBad(this,\'shield\')">' : pic("dragon", "shield")) + '</div></div>' +
    '<div class="lvs"><small>' + h(T("h_level")) + '</small>' + levelSeg() + '</div></section>';
  const qk = QKS.filter(k => modelOf(k[0]));
  if (qk.length) x += '<div class="h2">' + h(T("g_quick")) + '</div><div class="tls">' + qk.map(k => '<div class="tl2 qt' + (qOn(k[0]) ? " on" : "") + '" role="button" onclick="quickT(\'' + k[0] + '\',this,1)">' + pic(k[1]) + '<b>' + h(modelOf(k[0]).label) + '</b><small>' + h(T(qOn(k[0]) ? "mo_on" : "mo_off")) + '</small></div>').join("") + '</div>';
  const rows = QK.filter(k => q[k[0]]).map(k => rw(pic(k[2]), h(T(k[1])), h(T("h_wait_n", {n: q[k[0]]})), '<span class="bg">' + q[k[0]] + '</span>' + CV, "openQueue('" + k[0] + "')"));
  if (bad) rows.push(rw(pic("alert"), h(T("health")), h(T("health_bad", {n: bad})), '<span class="bg">' + bad + '</span>' + CV, "openHealth()"));
  x += '<div class="h2">' + h(T("h_wait")) + '</div><div class="ls">' + (rows.length ? rows.join("") : '<div class="calm">' + pic("ok", "ok", "s") + h(T("h_none_wait")) + '</div>') + '</div>';
  const d7 = g.days || [], mx = Math.max(1, ...d7.map(d => d.removed)), wk = d7.reduce((a, d) => a + d.removed, 0);
  x += '<div class="wk" role="button" onclick="openStats(7)"><div class="n"><b>' + fmt(wk) + '</b><small>' + h(T("h_week")) + '</small></div><div class="bs">' + d7.map(d => '<i style="height:' + Math.max(4, Math.round(44 * d.removed / mx)) + 'px"></i>').join("") + '</div></div>';
  x += '<div class="ls">' + rw(pic("stats"), h(T("stats30")), h(T("stats_hint")), CV, "openStats()") + rw(pic("log"), h(T("timeline")), h(T("timeline_hint")), CV, "openTimeline()") + '</div>';
  box.innerHTML = x; if (!PT.open) PT.open = performance.now(); fetchAhead();
}
/* ---- protection ---- */
const SHL = [["porn", "antiporn"], ["tabchi", "bot"], ["raid", "shield"], ["captcha", "captcha"], ["night", "night"]];
const SECPIC = {porn: "antiporn", hyper: "photo", admins: "crown", join: "welcome", spam: "spam", warn: "warn", modes: "night", xp: "game", replies: "chat", lists: "ban", report: "report", lang: "lang"};
function drawProtect() {
  const box = $("s-group"), dis = G.can_edit ? "" : ' style="pointer-events:none;opacity:.7"';
  gHead();
  const p = modelOf("preset"); let x = "";
  if (p && p.opts) x += '<div class="lv3 c' + p.opts.length + '" id="k-preset"' + dis + '>' + lvo(p).map((o, i) => '<div class="' + (String(o[0]) === String(p.v) ? "on" : "") + '" role="button" onclick="setv(\'preset\', \'' + o[0] + '\', this.parentNode)"><u>' + p.opts.map((z, j) => '<i class="' + (j <= i ? "f" : "") + '"></i>').join("") + '</u><b>' + h(o[1]) + '</b>' + (LVN[o[0]] ? '<small>' + h(T(LVN[o[0]])) + '</small>' : "") + '</div>').join("") + '</div><div class="note" style="padding:6px 4px 0">' + h(T("p_sub")) + (p.v ? "" : " · " + h(T("custom"))) + '</div>';
  const sh = SHL.map(k => [modelOf(k[0]), k[1]]).filter(k => k[0] && k[0].t === "t");
  if (sh.length) x += '<div class="h2">' + h(T("p_shields")) + '</div><div class="ls">' + sh.map(([it, ic]) => rw(pic(ic), h(it.label), h(it.hint || ""), '<div class="tg ' + (it.v ? "on" : "") + '" id="k-' + it.k + '" onclick="setv(\'' + it.k + '\', this.classList.contains(\'on\') ? 0 : 1, this)"' + dis + '></div>')).join("") + '</div>';
  const L = lockItem();
  if (L) x += '<div class="h2">' + h(T("locks")) + '<i>' + h(T("p_locks_on", {n: L.locks.filter(l => l.v !== "free").length, m: L.locks.length})) + '</i></div><div class="ls" id="lkl">' + L.locks.map(l => rw(lic(l.ic), h(l.label), "", '<span class="pill st-' + l.v + '">' + h((L.states.find(s => s[0] === l.v) || ["", l.v])[1]) + '</span>' + CV, "lockSheet('" + l.k + "')")).join("") + '</div>';
  x += '<div class="h2">' + h(T("p_all")) + '</div><div class="ls">' + G.sections.filter(s => s.key !== "quick").map(s => rw(pic(SECPIC[s.key] || "settings", s.icon), h(s.title), "", vl2(secState(s)) + CV, "openSection('" + s.key + "')")).join("") + '</div>';
  box.innerHTML = x;
}
function secState(s) {
  const f = k => s.items.find(i => i.k === k), opt = i => { const o = i && i.opts && i.opts.find(o => String(o[0]) === String(i.v)); return o ? o[1] : ""; };
  if (s.key === "warn") return T("p_warns", {n: (f("warn_max") || {}).v || 0});
  if (s.key === "lists") { const n = s.items.reduce((a, i) => a + ((i.rows || []).length), 0); return n ? T("p_people", {n: n}) : T("p_empty"); }
  if (s.key === "admins") return T("mo_admins_n", {n: (G.safe || 0) + (G.manual || 0)});
  if (s.key === "lang") return opt(f("lang")); if (s.key === "report") return opt(f("report")); if (s.key === "join") return opt(f("join_mode"));
  const t = s.items.find(i => i.t === "t"); return t ? T(t.v ? "mo_on" : "mo_off") : "";
}
function lockSheet(k) {
  const L = lockItem(), l = L && L.locks.find(z => z.k === k); if (!l) return; if (!G.can_edit) { toast(T("no_edit")); return; } haptic();
  openSheet(l.label, (L.hint ? '<div class="note" style="padding:0 0 6px">' + h(L.hint) + '</div>' : "") + L.states.map(s => '<div class="sr pk' + (s[0] === l.v ? " on" : "") + '" role="button" onclick="lockSet(\'' + k + '\',\'' + s[0] + '\')"><span class="pill st-' + s[0] + '">' + h(s[1]) + '</span><div class="gt"></div><span class="ck">' + I("ok") + '</span></div>').join(""));
}
async function lockSet(k, v) { closeSheet(); await setv("locks." + k, v, null); if (curTab() === "group" && !SUB) { const y = scrollY; drawProtect(); scrollTo(0, y); } }
/* one part of the settings as a page of its own; "only" shows a few of its rows (a scheduled message, the welcome) */
let SECK = null, SECF = null;
function openSection(key, only) {
  const s = G && G.sections.find(z => z.key === key); if (!s) return; SUB = "sec"; SECK = key; SECF = only || null;
  const its = only ? s.items.filter(it => only.includes(it.k)) : s.items.filter(it => it.t !== "L" && it.k !== "preset");
  subHead(only && its.length ? its[0].label : s.title, G.title + (G.can_edit ? "" : " · " + T("no_edit")));
  const card = l => '<div class="sec card open"><div class="bd">' + l.map(item).join("") + '</div></div>'; let body;
  if (key === "join" && !only) {
    const own = ["sched", "welcome", "welcome_text", "welcome_tools"], parts = [["", []], ["j_tabchi", []], ["j_new", []], ["j_ad", []]];
    for (const it of its) if (!own.includes(it.k)) parts[/^(tabchi|tb_)/.test(it.k) ? 1 : /^(newbie|nb_)/.test(it.k) ? 2 : it.k === "ad" ? 3 : 0][1].push(it);
    body = parts.filter(p => p[1].length).map(p => (p[0] ? '<div class="h2">' + h(T(p[0])) + '</div>' : "") + card(p[1])).join("") +
      '<div class="ls">' + rw(pic("welcome"), h(T("mo_welcome")), "", CV, "openSection('join',['welcome','welcome_text','welcome_tools'])") + rw(pic("time"), h(T("mo_sched")), "", CV, "openSection('join',['sched'])") + '</div>';
  } else body = card(its);
  subBox().innerHTML = body + (HELP_MAP[key] ? '<div class="chips" style="padding:0 2px"><span class="btn3" onclick="openHelp(HELP_MAP[\'' + key + '\'])">' + h(T("p_help")) + '</span></div>' : "");
}
function openSec(k) { PENDING_SEC = k; if (curTab() === "group") loadGroup(); else go("group"); }
/* ---- what waits for a decision ---- */
let QF = "";
async function openQueue(kind) {
  SUB = "q"; QF = kind || ""; subHead(T("h_wait"), G.title);
  subBox().innerHTML = '<div class="chips sc" id="qchips"></div><div id="qbox"><div class="note">' + h(T("loading")) + '</div></div>';
  await loadQueue();
}
async function loadQueue() { try { await swr(gurl("queue"), d => { Q = need(d); if (SUB === "q") drawQueue(); }, () => SUB === "q"); } catch (e) { toast(T("fail")); } }
function drawQueue() {
  const ks = QK.map(k => [k[0], k[3], (Q[k[0]] || []).length]).filter(k => k[2]), n = ks.reduce((a, k) => a + k[2], 0);
  $("sub").textContent = (n ? T("q_sub", {n: n}) + " · " : "") + G.title; if (!ks.some(k => k[0] === QF)) QF = ks.length ? ks[0][0] : "";
  $("qchips").innerHTML = ks.length > 1 ? ks.map(k => '<span class="chip ' + (k[0] === QF ? "on" : "") + '" onclick="QF=\'' + k[0] + '\';drawQueue()">' + h(T(k[1])) + ' · ' + k[2] + '</span>').join("") : "";
  $("qchips").style.display = ks.length > 1 ? "" : "none";
  const when = o => h(o.t) + ' ' + h(o.day), bt = (cls, label, body, row, sure) => '<span class="bt ' + cls + '" onclick="' + (sure ? "if(confirm('" + h(T("sure")) + "'))" : "") + 'qAct(this,' + JSON.stringify(body).replace(/"/g, "'") + ',' + (row ? "'" + row + "'" : "null") + ')">' + h(label) + '</span>';
  let x = "";
  if (QF === "joins") {
    const can = Q.joins.filter(j => j.can);
    for (const j of Q.joins) x += '<div class="qc" id="qj-' + j.uid + '"><div class="r1">' + avc(j.name, j.uid, j.pic) + '<div class="tx"><b dir="auto">' + h(j.name) + '</b><small>' + (j.username ? '<bdi dir="ltr">@' + h(j.username) + '</bdi>' : h(T("no_user"))) + ' · ' + when(j) + (j.bio ? '<br>' + h(j.bio) : "") + '</small></div></div>' +
      (j.can ? '<div class="bts r">' + bt("s w2", T("approve"), {kind: "join", uid: j.uid, action: "approve"}, "qj-" + j.uid) + bt("", T("decline"), {kind: "join", uid: j.uid, action: "decline"}, "qj-" + j.uid) + bt("", T("decline_ban"), {kind: "join", uid: j.uid, action: "ban"}, "qj-" + j.uid, 1) + '</div>' : "") + '</div>';
    if (can.length > 1) x += '<div class="bts c1"><span class="bt t" onclick="qAll(this)">' + h(T("q_all", {n: can.length})) + '</span></div>';
  }
  if (QF === "reports") for (const r of Q.reports) {
    const b = (a, cls, label) => bt(cls + (r.can[a] === false ? " dis" : ""), label, {kind: "report", id: r.id, action: a}, "qr-" + r.id);
    x += '<div class="qc" id="qr-' + r.id + '"><div class="r1">' + avc(r.name, r.id) + '<div class="tx"><b dir="auto">' + h(r.name) + '</b><small>' + h(T("reporters", {n: r.n})) + (r.reason ? ' · ' + h(r.reason) : "") + ' · ' + when(r) + '</small></div>' + (r.link ? '<a class="btn3" href="' + h(r.link) + '" target="_blank" style="text-decoration:none">' + h(T("open_msg")) + '</a>' : "") + '</div>' + (r.body ? '<div class="bd2">' + h(r.body) + '</div>' : "") +
      '<div class="bts w">' + b("del", "s", T("r_del")) + b("warn", "y", T("r_warn")) + b("mute", "p", T("rq_mute")) + b("ban", "", T("r_ban")) + b("ignore", "", T("r_ignore")) + b("false", "", T("r_false")) + '</div></div>';
  }
  if (QF === "vision") for (const v of Q.vision) x += '<div class="qc" id="qv-' + v.id + '"><div class="r1">' + avc(v.name, v.id) + '<div class="tx"><b dir="auto">' + h(v.name) + '</b><small>' + h(v.cat_fa) + ' · ' + h(T("v_conf")) + ' ' + v.score + '% · ' + when(v) + '</small></div>' + (v.link ? '<a class="btn3" href="' + h(v.link) + '" target="_blank" style="text-decoration:none">' + h(T("open_msg")) + '</a>' : "") + '</div>' +
    (v.can ? '<div class="bts r">' + bt("s w2", T("v_del"), {kind: "vision", id: v.id, action: "del"}, "qv-" + v.id) + bt("t", T("v_ok"), {kind: "vision", id: v.id, action: "ok"}, "qv-" + v.id) + '</div>' : "") + '</div>';
  if (QF === "cases") for (const c of Q.cases) {
    const d = a => (c.done.includes(a) ? " dis" : "");
    x += '<div class="qc" id="qc-' + c.id + '"><div class="r1">' + avc(c.actor_name, c.id) + '<div class="tx"><b dir="auto">' + h(c.actor_name) + '</b><small>' + h(T("c_kind_" + c.kind) || c.kind) + ' · ' + c.n + ' · ' + h(T(c.tier === "hard" ? "c_hard" : "c_soft")) + ' · ' + when(c) + '</small></div></div>' +
      (c.can ? '<div class="bts w">' + bt("t" + d("ok"), T("c_ok"), {kind: "case", id: c.id, action: "ok"}, "qc-" + c.id) + bt("s" + d("dm"), T("c_dm"), {kind: "case", id: c.id, action: "dm"}, "qc-" + c.id, 1) + bt(d("un").trim(), c.kind === "mute" ? T("c_un_mute") : T("c_un"), {kind: "case", id: c.id, action: "un"}, null) + '</div>' : "") + '</div>';
  }
  if (!x) x = '<div class="emp">' + pic("ok") + h(T("q_empty")) + '</div>';
  $("qbox").innerHTML = x;
}
function qDrop(body) { const L = {join: ["joins", "uid", body.uid], report: ["reports", "id", body.id], vision: ["vision", "id", body.id], case: ["cases", "id", body.id]}[body.kind]; if (!L || !Q || !Q[L[0]]) return; const n = Q[L[0]].length; Q[L[0]] = Q[L[0]].filter(o => o[L[1]] !== L[2]); if (G && Q[L[0]].length < n) { G.queue_n = Math.max(0, (G.queue_n || 1) - 1); if (G.queue) G.queue[L[0]] = Math.max(0, (G.queue[L[0]] || 1) - 1); } }
async function qAct(el, body, rowId) {
  haptic(); el.classList.add("busy");
  try { const r = await api("/wk/api/s/g/" + CID + "/queue", body); if (r.ok) { toast(r.note || T("done")); if (rowId) { qDrop(body); if (SUB === "q") drawQueue(); } else el.classList.add("dis"); el.classList.remove("busy"); return; } toast(terr(r)); } catch (e) { toast(T("fail")); }
  el.classList.remove("busy");
}
async function qAll(el) {
  const js = Q.joins.filter(j => j.can); if (!js.length || !confirm(T("sure"))) return; haptic("medium"); el.classList.add("busy"); let ok = 0;
  for (const j of js) { const body = {kind: "join", uid: j.uid, action: "approve"}; try { const r = await api("/wk/api/s/g/" + CID + "/queue", body); if (r.ok) { ok++; qDrop(body); } } catch (e) {} }
  toast(ok === js.length ? T("done") : ok + " / " + js.length); if (SUB === "q") drawQueue();
}
/* ---- members ---- */
let PCB = "more", MB = {f: "all", q: "", d: null, rows: [], busy: false, n: 0}, MBT = 0;
function drawMembers() {
  gHead();
  $("s-mem").innerHTML = '<label class="srch">' + I("search") + '<input id="mbq" type="search" enterkeyhint="search" autocomplete="off" placeholder="' + h(T("m_find")) + '" value="' + h(MB.q) + '" oninput="memType(this.value)"></label><div class="chips sc" id="mbf"></div><div id="mbb">' + (MB.d && MB.cid === CID ? "" : '<div class="note">' + h(T("loading")) + '</div>') + '</div>';
  if (MB.d && MB.cid === CID) paintMembers(); memList(true);
}
function memType(v) { MB.q = v.trim(); clearTimeout(MBT); MBT = setTimeout(() => memList(true), 320); }
function memFilter(f) { if (MB.f === f) return; haptic(); MB.f = f; MB.rows = []; MB.wait = 1; paintMembers(); memList(true); }
async function memList(reset) {
  const n = ++MB.n, cid = CID, off = reset ? 0 : MB.rows.length, url = "/wk/api/s/g/" + cid + "/members?f=" + MB.f + "&off=" + off + (MB.q ? "&q=" + encodeURIComponent(MB.q) : ""), same = () => n === MB.n && cid === CID;
  const show = d => { if (!d || !d.rows) throw new Error("bad"); if (!same()) return; MB.cid = cid; MB.wait = 0; MB.rows = reset ? d.rows : MB.rows.slice(0, off).concat(d.rows); MB.d = d; if (curTab() === "mem" && !SUB) paintMembers(); };
  try { await swr(url, show, same); }
  catch (e) { if (!same()) return; MB.wait = 0; if (curTab() === "mem" && !SUB && !MB.d) $("mbb").innerHTML = '<div class="center">' + h(e.message === "auth" ? T("auth") : T("err")) + '<br><br><span class="btn3" onclick="memList(true)">' + h(T("retry")) + '</span></div>'; else toast(T("fail")); }
}
const ROLEP = {owner: ["bad", "role_owner"], senior: ["bad", "role_senior"], admin: ["w", "role_admin"]};
function paintMembers() {
  const d = MB.d; if (!d || !$("mbb")) return;
  $("mbf").innerHTML = [["all", T("m_all")], ["admins", T("m_adm") + (d.admins ? " · " + d.admins : "")], ["warned", T("m_warned") + (d.warned ? " · " + d.warned : "")]].map(c => '<span class="chip ' + (MB.f === c[0] ? "on" : "") + '" onclick="memFilter(\'' + c[0] + '\')">' + h(c[1]) + '</span>').join("");
  let x = "";
  if (MB.f === "all" && !MB.q && d.top && d.top.length) x += '<div class="h2">' + h(T("m_top")) + '</div><div class="tp3">' + d.top.map((t, i) => '<div role="button" onclick="openMember(' + t.uid + ')"><em>' + (i + 1) + '</em>' + avc(t.name, t.uid, t.pic) + '<b dir="auto">' + h(t.name) + '</b><small>' + h(T("m_msgs", {n: fmt(t.n)})) + '</small></div>').join("") + '</div>';
  x += '<div class="h2">' + h(MB.f === "all" ? T("m_recent") : MB.f === "admins" ? T("m_adm") : T("m_warned")) + '</div>';
  x += MB.rows.length ? '<div class="ls">' + MB.rows.map(m => { const r = ROLEP[m.role]; return rw(avc(m.name, m.uid, m.pic), '<span dir="auto">' + h(m.name) + '</span>', h(T("m_line", {n: fmt(m.m7), w: m.warns, m: d.warn_max})), (r ? '<span class="pill ' + r[0] + '">' + h(T(r[1])) + '</span>' : m.vip ? '<span class="pill ok">' + h(T("m_vip")) + '</span>' : m.warns ? '<span class="pill w">' + h(T("m_warned")) + '</span>' : "") + CV, "openMember(" + m.uid + ")"); }).join("") + '</div>' : MB.wait ? '<div class="note">' + h(T("loading")) + '</div>' : '<div class="emp">' + pic("search") + h(T("pc_nobody")) + '</div>';
  if (d.more && !MB.wait) x += '<div class="bts c1"><span class="bt" onclick="this.classList.add(\'busy\');memList(false)">' + h(T("m_more")) + '</span></div>';
  $("mbb").innerHTML = x;
}
function openMember(uid) {
  SUB = "mem"; subHead(T("m_card"), G.title);
  subBox().innerHTML = '<div id="mbox"><div class="note">' + h(T("loading")) + '</div></div>';
  const k = (MB.rows || []).find(m => m.uid === uid) || ((MB.d && MB.d.top) || []).find(m => m.uid === uid);
  if (k && !SC[gurl("member?uid=" + uid)]) $("mbox").innerHTML = '<section class="mcd"><div class="id">' + avc(k.name, uid, k.pic) + '<div class="tx"><b dir="auto">' + h(k.name) + '</b><small><bdi dir="ltr">' + uid + '</bdi></small></div></div><div class="note">' + h(T("loading")) + '</div></section>';
  if (uid) memLoad(uid); else closeSub();
}
async function memSearch() {}
async function memLoad(uid, q) {
  MUID = uid; try { await swr(gurl("member?" + (uid ? "uid=" + uid : "q=" + encodeURIComponent(q || ""))), d => { if (MUID !== uid) return; MEM = need(d); drawMember(); }, () => SUB === "mem" && MUID === uid); } catch (e) { toast(T("fail")); }
}
let MUID = 0;
function drawMember() {
  if (SUB !== "mem" || !$("mbox")) return;
  if (MEM.matches) { $("mbox").innerHTML = MEM.matches.length ? '<div class="ls">' + MEM.matches.map(m => rw(avc(m.name, m.uid), h(m.name), (m.username ? "@" + h(m.username) + " · " : "") + m.uid, CV, "memLoad(" + m.uid + ")")).join("") + '</div>' : '<div class="emp">' + pic("search") + h(T("mem_none")) + '</div>'; return; }
  const m = MEM, r = ROLEP[m.role], good = m.status === "member" || m.status === "administrator" || m.status === "creator", lv = m.lvl || {};
  $("sub").textContent = m.name;
  let x = '<section class="mcd"><div class="id">' + avc(m.name, m.uid, m.pic) + '<div class="tx"><b dir="auto">' + h(m.name) + '</b><small>' + (m.username ? '<bdi dir="ltr">@' + h(m.username) + '</bdi> · ' : "") + '<bdi dir="ltr">' + m.uid + '</bdi></small></div><div class="pls">' +
    '<span class="pill ' + (r ? r[0] : good ? "" : m.status === "restricted" ? "w" : "bad") + '">' + h(r ? T(r[1]) : T("st_" + m.status)) + '</span>' + (m.vip ? '<span class="pill ok">' + h(T("m_vip")) + '</span>' : "") + '</div></div>' +
    '<div class="k3"><div><b>' + fmt(m.m7) + '</b><small>' + h(T("m_m7")) + '</small></div><div><b>' + (m.warns == null ? "—" : m.warns + " / " + m.warn_max) + '</b><small>' + h(T("mem_warns")) + '</small></div><div><b>' + (m.xp == null ? "—" : fmt(m.xp)) + '</b><small>' + h(T("mem_xp")) + '</small></div></div>';
  if (lv.title) x += '<div class="pgl"><span>' + h(lv.title) + '</span><span>' + (lv.next ? h(T("m_next", {t: lv.next})) + ' · ' + h(T("m_left", {n: fmt(lv.left)})) : "") + '</span></div><div class="pg" role="img" aria-label="' + (lv.pct || 0) + '%"><i style="width:' + (lv.pct || 0) + '%"></i></div>';
  x += '</section>';
  const v = m.viol || {}, vs = Object.values(v).reduce((a, b) => a + b, 0), about = [];
  if (m.joined) about.push(rw(pic("calendar"), h(T("mem_joined")), "", vl2(m.joined, 1)));
  if (m.last) about.push(rw(pic("chat"), h(T("m_last")), "", vl2(m.last, 1)));
  about.push(rw(pic("stats"), h(T("m_m30")), "", vl2(fmt(m.m30), 1)));
  if (!r && !good) about.push(rw(pic("shield"), h(T("m_state")), "", '<span class="pill ' + (good ? "ok" : m.status === "restricted" ? "w" : "bad") + '">' + h(T("st_" + m.status)) + '</span>'));
  about.push(rw(pic("report"), h(T("m_viol30")), vs ? ["porn", "lock", "word", "flood", "warn", "mute", "ban"].filter(k => v[k]).map(k => h(T("v_" + k)) + " " + v[k]).join(" · ") : "", vl2(fmt(vs), 1) + CV, "openTimeline(" + m.uid + ")"));
  const aboutHtml = '<div class="h2">' + h(T("m_about")) + '</div><div class="ls">' + about.join("") + '</div>';
  const flags = [], sh = Object.values(m.shield || {}).reduce((a, b) => a + b, 0);
  if (sh) flags.push('<span class="pill w">' + h(T("shield_hits", {n: sh})) + '</span>'); if (m.gban) flags.push('<span class="pill bad">' + h(T("gban_on")) + '</span>');
  if (flags.length) x += '<div class="chips" style="padding:0 2px 8px">' + flags.join("") + '</div>';
  if (m.protected) x += '<div class="note">' + h(T("protected_u")) + '</div>';
  else {
    const c = m.can, muted = m.status === "restricted", banned = m.status === "kicked", b = [];
    if (c.warn) b.push('<span class="bt y" onclick="memAct(this,\'warn\')">' + h(T("act_warn")) + '</span>');
    if (c.mute) b.push(muted ? '<span class="bt t" onclick="memAct(this,\'unmute\')">' + h(T("act_unmute")) + '</span>' : '<span class="bt p" onclick="memMute(this)">' + h(T("act_mute")) + '</span>');
    if (c.warn && m.warns) b.push('<span class="bt" onclick="memAct(this,\'unwarn\')">' + h(T("act_unwarn")) + '</span>');
    if (c.kick && !banned) b.push('<span class="bt" onclick="if(confirm(\'' + h(T("sure")) + '\'))memAct(this,\'kick\')">' + h(T("act_kick")) + '</span>');
    if (c.ban) b.push(banned ? '<span class="bt t" onclick="memAct(this,\'unban\')">' + h(T("act_unban")) + '</span>' : '<span class="bt s" onclick="if(confirm(\'' + h(T("sure")) + '\'))memAct(this,\'ban\')">' + h(T("act_ban")) + '</span>');
    if (b.length) x += '<div class="h2">' + h(T("m_acts")) + '</div><div class="bts' + (b.length === 1 ? " c1" : "") + '">' + b.join("") + '</div><div class="chips" id="mutefor" style="display:none;padding:0 2px 10px"><span class="note" style="padding:4px 0">' + h(T("mute_for")) + ':</span>' + ["1h", "24h", "7d", "0"].map(k => '<span class="chip" onclick="memAct(this,\'mute\',\'' + k + '\')">' + h(T("m_" + k)) + '</span>').join("") + '</div>';
  }
  $("mbox").innerHTML = x + aboutHtml;
}
async function memAct(el, action, dur) {
  haptic(); el.classList.add("busy");
  try { const r = await api("/wk/api/s/g/" + CID + "/member", {uid: MEM.uid, action: action, for: dur || "24h"}); if (r.ok) { toast(r.note || T("done")); MB.d = null; await memLoad(MEM.uid); return; } toast(terr(r)); } catch (e) { toast(T("fail")); }
  el.classList.remove("busy");
}
/* ---- numbers of the group ---- */
async function openStats(days) {
  SUB = "stats"; if (days) ST.days = days; subHead(T("stats30"), G.title);
  subBox().innerHTML = '<div id="stbox"><div class="note">' + h(T("loading")) + '</div></div>';
  const dn = ST.days; try { await swr(gurl("stats?days=" + dn), r => { if (SUB === "stats" && ST.days === dn && $("stbox")) drawStats(need(r)); }, () => SUB === "stats" && ST.days === dn); } catch (e) { toast(T("fail")); }
}
function drawStats(r) {
  const L = r.labels, c = r.cmp, chg = (v, bad) => v.pct == null ? '<i class="c-fl">—</i>' : '<i class="' + (v.pct === 0 ? "c-fl" : ((v.pct > 0) !== !!bad ? "c-up" : "c-dn")) + '">' + (v.pct > 0 ? "▲" : v.pct < 0 ? "▼" : "•") + ' ' + Math.abs(v.pct) + '%</i>';
  let x = '<div class="kp3"><div><b>' + fmt(c.msgs.now) + '</b><small>' + h(L.msgs) + '</small>' + chg(c.msgs) + '</div><div><b>' + fmt(c.joins.now) + '</b><small>' + h(L.joins) + '</small>' + chg(c.joins) + '</div><div><b>' + fmt(c.removed.now) + '</b><small>' + h(L.removed) + '</small>' + chg(c.removed, true) + '</div></div>';
  const mx = Math.max(1, ...r.series.map(d => d.msgs));
  x += '<div class="h2">' + h(L.msgs) + '<div class="chips" style="padding:0">' + [7, 30, 90].map(d => '<span class="chip ' + (ST.days === d ? "on" : "") + '" onclick="openStats(' + d + ')">' + h(T("d" + d)) + '</span>').join("") + '</div></div>';
  x += '<div class="card" style="padding:10px 14px 6px"><div class="bars2">' + r.series.map(d => '<i style="height:' + Math.max(3, Math.round(84 * d.msgs / mx)) + 'px" title="' + d.day + ': ' + d.msgs + '"' + (d.day === r.best_day ? ' class="hi"' : '') + '></i>').join("") + '</div><div class="axis"><span>' + h(jday(r.series[0].day)) + '</span><span>' + h(jday(r.series[r.series.length - 1].day)) + '</span></div>' +
    '<div class="note" style="padding:0 0 6px">' + h(T("vs_prev", {d: r.days})) + ' · ' + h(L.net) + ': <bdi dir="ltr">' + (c.net.now >= 0 ? "+" : "") + c.net.now + '</bdi> · ' + h(L.left) + ': ' + c.left.now + (r.best_day ? ' · ' + h(T("best_day")) + ' <bdi dir="ltr">' + h(jday(r.best_day)) + '</bdi>' : '') + '</div></div>';
  const vk = Object.entries(r.viol).sort((a, b) => b[1] - a[1]);
  if (vk.length) { const vm = vk[0][1] || 1; x += '<div class="h2">' + h(T("s_caught")) + '</div><div class="card" style="padding:2px 14px">' + vk.map(([k, n]) => '<div class="mt"><div class="l"><span>' + h(T("v_" + k)) + '</span><b>' + fmt(n) + '</b></div><div class="t"><i style="width:' + Math.max(3, Math.round(100 * n / vm)) + '%"></i></div></div>').join("") + '</div>'; }
  if (r.top.length) x += '<div class="h2">' + h(T("top")) + '</div><div class="ls">' + r.top.map((t, i) => rw('<span class="vl2" style="width:16px;text-align:center">' + (i + 1) + '</span>' + avc(t.name, t.uid), '<span dir="auto">' + h(t.name) + '</span>', "", vl2(fmt(t.n), 1) + CV, "openMember(" + t.uid + ")")).join("") + '</div>';
  const hx = Math.max(1, ...r.hours);
  x += '<div class="h2">' + h(T("hours")) + (r.best_hour != null ? '<i>' + h(T("best_hour")) + ' ' + String(r.best_hour).padStart(2, "0") + ':00</i>' : '') + '</div><div class="card" style="padding:10px 14px 6px"><div class="bars2" style="height:64px">' + r.hours.map((n, i) => '<i style="height:' + Math.max(3, Math.round(54 * n / hx)) + 'px" title="' + i + ':00 · ' + n + '"' + (i === r.best_hour ? ' class="hi"' : '') + '></i>').join("") + '</div><div class="axis"><span>00</span><span>06</span><span>12</span><span>18</span><span>23</span></div></div>';
  if (!c.msgs.now && !vk.length) x += '<div class="note">' + h(T("no_data")) + '</div>';
  $("stbox").innerHTML = x;
}
/* ---- more ---- */
function drawMore() {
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
function langSheet() { haptic(); openSheet(T("app_lang"), LANGS.map(l => '<div class="sr pk' + (l[0] === LANG ? " on" : "") + '" role="button" onclick="closeSheet();setLang(\'' + l[0] + '\')"><div class="gt"><b>' + l[1] + '</b></div><span class="ck">' + I("ok") + '</span></div>').join("")); }
/* ---- help: a page under "more"; a part of the settings can send here and gets the reader back ---- */
let HFROM = null;
async function openHelpHome() {
  SUB = "help"; HTOPIC = null; subHead(T("help"), ""); subBox().innerHTML = helpCard();
  if (!HELP && await ensureHelp() && SUB === "help" && !HTOPIC && $("help-card")) $("help-card").outerHTML = helpCard();
}
function openTopic(key) {
  const tp = HELP.topics.find(t => t.key === key); if (!tp) return; HTOPIC = key; if (SUB !== "help") HFROM = SUB === "sec" ? [SECK, SECF] : null;
  subHead(tp.title, T("help_cmds", {n: tp.items.filter(i => i.c).length}));
  let x = '<div class="note" style="padding:0 2px 8px">' + h(T("help_hint")) + '</div><div class="card">' + tp.items.map(it => cmdRow(it, null, "")).join("") + '</div><div class="note">' + h(tp.foot) + '</div>';
  if (key === "l" && CID) x += '<div class="chips"><span class="btn3" onclick="HTOPIC=null;go(\'group\')">' + h(T("help_open_locks")) + '</span></div>';
  if (key === "s") x += '<div class="chips"><span class="btn3" onclick="HTOPIC=null;go(\'sub\')">' + h(T("help_sub_tab")) + '</span></div>';
  subBox().innerHTML = x; window.scrollTo(0, 0);
}
function closeTopic() { HTOPIC = null; if (SUB === "help") { openHelpHome(); return; } const f = HFROM; HFROM = null; if (f && G) openSection(f[0], f[1]); else closeSub(); }
async function openHelp(sec) { if (!await ensureHelp()) { toast(T("fail")); return; } if (!HELP.topics.some(t => t.key === sec)) return; if (!MAIN.includes(curTab()) && curTab() !== "me") go("me"); if (!SUB) SUB = "help"; openTopic(sec); }
/* a fault never leaves an empty page behind: it says so and offers to load again */
function pageFault(m) { const e = document.querySelector(".scr.on"); if (!e || (e.textContent || "").trim().length > 3) return; e.innerHTML = '<div class="center"><div>خطا در باز شدن صفحه</div><small dir="ltr" style="display:block;margin-top:4px">' + h(String(m || "").slice(0, 120)) + '</small><span class="btn2" style="margin-top:12px" onclick="location.reload()">دوباره</span></div>'; }
addEventListener("error", e => setTimeout(() => pageFault(e.message), 50)); addEventListener("unhandledrejection", e => setTimeout(() => pageFault(e.reason && e.reason.message), 50));
/* ================= rev 37: the first page is the list of my groups; a group is a space of its own; what is on the screen is read again by itself ================= */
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
