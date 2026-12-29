/* ================= rev 34: the light look. Home, protection, members and "more" are pages of ONE group (the one in the red band of the home page). ================= */
const MAIN = ["home", "group", "mem", "more"], TABOF = {home: "home", group: "group", mem: "mem", games: "games", more: "more", sub: "more", staff: "more", me: "more", pc: "more"};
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
  const g = o.g;
  $("hd2").innerHTML = g ? '<div class="hgs" role="button" onclick="pickProt()">' + av(g) + '<div class="htx"><h1 id="ttl"><span dir="auto">' + h(g.title) + '</span><svg class="i" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg></h1><small id="sub">' + h(o.s || "") + '</small></div></div>'
    : '<div class="htx"><h1 id="ttl">' + h(o.t || "") + '</h1><small id="sub">' + h(o.s || "") + '</small></div>';
  $("hpill").innerHTML = o.pill || "";
}
function headHome() {}
function showStaffTab() {}
function meBtn() { const e = $("t-more"); if (e && ME) e.classList.toggle("unr", !!ME.unread); }
function tabLabels() { const m = {home: T("home"), group: T("protect"), mem: T("t_mem"), games: T("games"), more: T("t_more")}; for (const k in m) $("t-" + k).querySelector("span").textContent = m[k]; }
/* ---- Telegram's own back button stands where its cross was; a sheet, a chat or a game borrows it and gives it back ---- */
let BKF = null, BKO = null, BKP = false, RET = "more", SY = 0;
const HASBB = !!(TG && TG.BackButton && INIT) && (!TG.isVersionAtLeast || TG.isVersionAtLeast("6.1"));
function tgApply() { const want = BKO || (BKP ? topBtn : null); try { if (BKF && BKF !== want) TG.BackButton.offClick(BKF); if (want && BKF !== want) TG.BackButton.onClick(want); BKF = want; if (want) TG.BackButton.show(); else TG.BackButton.hide(); } catch (e) {} }
function tgBack(f) { BKO = f || null; tgApply(); }
function setBack(on) { BKP = !!on; $("topbtn").classList.toggle("on", BKP && !HASBB); tgApply(); }
function topBtn() {
  const t = curTab(); haptic();
  if (t === "pc") { go(PCB); return; } if (t === "sub" && SH.ord) { SH.ord = null; drawShop(); return; } if (SSUB) { loadStaff(); return; } if (HTOPIC) { closeTopic(); return; } if (SUB) { closeSub(); return; }
  if (t === "me" || t === "sub" || t === "staff") { go(RET); return; } go("home");
}
function pickCid() { if (!CID && ME && ME.groups.length) { const last = LS.get("wk_cid_" + UID0); CID = (ME.groups.find(g => g.id === last) || ME.groups[0]).id; } return CID; }
function go(tab) {
  if ($("sheet").classList.contains("on")) closeSheet();
  pickCid(); const was = curTab(); if (tab === "pc" && was !== "pc") PCB = was;
  if ((tab === "group" || tab === "mem") && !CID) { toast(T("none")); return; }
  if (tab === "staff" && !(ME && ME.staff)) return;
  if (tab !== "sub") $("pbar").classList.remove("on");
  if (!MAIN.includes(tab) && tab !== "games" && (MAIN.includes(was) || was === "games")) RET = was;
  document.querySelectorAll(".scr").forEach(e => e.classList.remove("on")); document.querySelectorAll(".tab div").forEach(e => e.classList.remove("on"));
  $("s-" + tab).classList.add("on"); $("t-" + TABOF[tab]).classList.add("on"); meBtn();
  MAIN.forEach(t => { if (t !== tab) $("s-" + t).innerHTML = ""; });      /* one page of the group at a time: no switch stands twice in the document */
  HTOPIC = null; SUB = null; if (tab !== "staff") SSUB = null; setHead({t: ""}); setBack(false);
  if (MAIN.includes(tab)) { if (!G || G.id !== CID) G = (CID && (GC[CID] || savedGroup(CID))) || null; const old = G; loadGroup(); if (old && Date.now() - (GT[CID] || 0) > 15000) freshGroup(CID, old); }
  if (tab === "sub") renderSub(); if (tab === "games") renderGames(); if (tab === "staff") loadStaff(); if (tab === "me") renderMe(); if (tab === "pc") renderPc();
  window.scrollTo(0, 0);
}
function renderHome() { if (curTab() === "home" && !SUB && !HTOPIC) { pickCid(); if (CID && (!G || G.id !== CID)) G = GC[CID] || savedGroup(CID) || null; const old = G; loadGroup(); if (old && Date.now() - (GT[CID] || 0) > 15000) freshGroup(CID, old); } }
function openGroup(cid) { CID = cid; G = null; SUB = null; LS.set("wk_cid_" + UID0, cid); go(MAIN.includes(curTab()) ? curTab() : "home"); }
function protPick(id) { closeSheet(); if (id !== CID) { haptic("medium"); openGroup(id); } }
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
  G = g; const a = document.activeElement; if (!MAIN.includes(curTab()) || curTab() === "mem" || SUB || HTOPIC || (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName))) return;
  const y = scrollY; drawRoot(); scrollTo(0, y);
}
const subBox = () => $("s-" + (MAIN.includes(curTab()) ? curTab() : "group"));
function subHead(title, sub) { if (!BKP) SY = scrollY; setHead({t: title, s: sub || ""}); setBack(true); window.scrollTo(0, 0); }
function closeSub() { SUB = null; SECK = null; setBack(false); drawRoot(); window.scrollTo(0, SY); }
function backRow() { return ""; }
function drawRoot() { const t = curTab(); if (t === "home") drawHome(); else if (t === "group") drawProtect(); else if (t === "mem") drawMembers(); else if (t === "more") drawMore(); }
async function loadGroup() {
  const tab = curTab(); if (!MAIN.includes(tab)) return; const box = $("s-" + tab);
  if (!CID) { G = null; SUB = null; setBack(false); drawRoot(); return; }
  if (!G || G.id !== CID) {
    setHead({t: tab === "home" ? T("app_name") : T({group: "protect", mem: "t_mem", more: "t_more"}[tab])}); box.innerHTML = '<div class="center">' + h(T("loading")) + '</div>'; const want = CID;
    try { const g = await fetchGroup(want); if (want !== CID) return; G = g; }
    catch (e) { if (want !== CID) return; box.innerHTML = '<div class="center">' + h(e.message === "auth" ? T("auth") : T("err")) + ' <br><br><span class="btn3" onclick="G=null;loadGroup()">' + h(T("retry")) + '</span></div>'; return; }
    if (curTab() !== tab) return;
  }
  const want = PENDING_SEC; PENDING_SEC = null; const ps = PENDING_SUB; PENDING_SUB = null;
  if (want && want !== "quick" && G.sections.some(s => s.key === want)) { openSection(want, want === SECK ? SECF : null); return; }
  if (ps === "stats") { openStats(); return; } if (ps === "backup") { openBackup(); return; } if (ps === "queue") { openQueue(); return; }
  SUB = null; setBack(false); drawRoot();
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
function drawHome() {
  const box = $("s-home");
  if (!ME || !ME.groups.length || !G) {
    setHead({t: T("app_name"), s: ME ? T("hello", {n: ME.name, g: 0}) : ""});
    box.innerHTML = '<div class="hr"><div class="hx"><div class="ht"><b style="margin-top:0">' + h(T("my_groups")) + '</b><p>' + h(T("none")) + '</p></div><div class="drg">' + pic("dragon0", "shield") + '</div></div><div class="bts c1" style="margin:12px 0 0"><span class="bt s" onclick="addGroup()">' + h(T("sh_new")) + '</span></div></div>'; return;
  }
  const g = G, t = g.today, q = g.queue || {}, sub = g.sub || {}, bad = (g.health && g.health.bad) || 0, caught = (t.removed || 0) + (t.tabchi || 0);
  setHead({g: g, s: (g.members ? T("h_members", {n: fmt(g.members)}) + " · " : "") + T("role_" + g.role),
        pill: '<span class="hp" role="button" onclick="shopFor(CID)"><i class="' + (sub.active ? "ok" : "") + '"></i>' + h(sub.active ? (sub.days != null ? T("h_sub_d", {n: sub.days}) : T("sub")) : T(sub.wait ? "sub_wait" : "sub_off")) + '</span>'});
  const state = !sub.active ? ["b", "sub_off", "h_off"] : bad ? ["w", "h_care", "h_check"] : ["", "h_awake", "h_safe"];
  let x = '<section class="hr"><div class="hx"><div class="ht"><span class="stt ' + state[0] + '"><i></i>' + h(T(state[1])) + '</span><b>' + h(T(state[2])) + '</b><p>' + h(T("h_today", {n: fmt(caught)})) + '</p></div><div class="drg">' + (ART("dragon") ? '<img src="' + ART("dragon") + '" alt="" decoding="async" onerror="artBad(this,\'shield\')">' : pic("dragon", "shield")) + '</div></div>' +
    '<div class="lvs"><small>' + h(T("h_level")) + '</small>' + levelSeg() + '</div></section>';
  const rows = QK.filter(k => q[k[0]]).map(k => rw(pic(k[2]), h(T(k[1])), h(T("h_wait_n", {n: q[k[0]]})), '<span class="bg">' + q[k[0]] + '</span>' + CV, "openQueue('" + k[0] + "')"));
  if (bad) rows.push(rw(pic("alert"), h(T("health")), h(T("health_bad", {n: bad})), '<span class="bg">' + bad + '</span>' + CV, "openHealth()"));
  x += '<div class="h2">' + h(T("h_wait")) + '</div><div class="ls">' + (rows.length ? rows.join("") : '<div class="calm">' + pic("ok", "ok", "s") + h(T("h_none_wait")) + '</div>') + '</div>';
  const L = lockItem(), ln = L ? L.locks.filter(l => l.v !== "free").length : 0, sc = modelOf("sched"), tl = (k, ic, t1, t2, tap) => '<div class="tl2" role="button" onclick="' + tap + '">' + pic(ic) + '<b>' + h(t1) + '</b><small>' + h(t2) + '</small></div>';
  x += '<div class="h2">' + h(T("h_parts")) + '</div><div class="tls">' + tl("p", "shield", T("protect"), T("h_locks_n", {n: ln}), "go('group')") + tl("m", "group", T("t_mem"), g.members ? fmt(g.members) : "", "go('mem')") + tl("g", "game", T("games"), T("h_games_n", {n: GMS.length}), "go('games')") +
    tl("s", "stats", T("stats30"), T("h_stats_s"), "openStats()") + tl("d", "time", T("h_sched"), T("h_sched_n", {n: sc ? sc.rows.length : 0}), "openSection('join',['sched'])") + tl("b", "premium", T("sub"), sub.active && sub.days != null ? T("h_days_n", {n: sub.days}) : T("sub_off"), "shopFor(CID)") + '</div>';
  x += '<div class="ls">' + chatRow() + '</div>';
  const d7 = g.days || [], mx = Math.max(1, ...d7.map(d => d.removed)), wk = d7.reduce((a, d) => a + d.removed, 0);
  x += '<div class="wk" role="button" onclick="openStats(7)"><div class="n"><b>' + fmt(wk) + '</b><small>' + h(T("h_week")) + '</small></div><div class="bs">' + d7.map(d => '<i style="height:' + Math.max(4, Math.round(44 * d.removed / mx)) + 'px"></i>').join("") + '</div></div>';
  box.innerHTML = x; if (!PT.open) PT.open = performance.now(); fetchAhead();
}
/* ---- protection ---- */
const SHL = [["porn", "antiporn"], ["tabchi", "bot"], ["raid", "shield"], ["captcha", "captcha"], ["night", "night"]];
const SECPIC = {porn: "antiporn", hyper: "photo", admins: "crown", join: "welcome", spam: "spam", warn: "warn", modes: "night", xp: "game", replies: "chat", lists: "ban", report: "report", lang: "lang"};
function drawProtect() {
  const box = $("s-group"), dis = G.can_edit ? "" : ' style="pointer-events:none;opacity:.7"';
  setHead({t: T("protect"), s: G.title + (G.can_edit ? "" : " · " + T("no_edit"))});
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
    for (const j of Q.joins) x += '<div class="qc" id="qj-' + j.uid + '"><div class="r1">' + avc(j.name, j.uid) + '<div class="tx"><b dir="auto">' + h(j.name) + '</b><small>' + (j.username ? '<bdi dir="ltr">@' + h(j.username) + '</bdi>' : h(T("no_user"))) + ' · ' + when(j) + (j.bio ? '<br>' + h(j.bio) : "") + '</small></div></div>' +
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
  setHead({t: T("t_mem"), s: G.title});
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
  $("sub").textContent = (d.count ? T("m_sub", {n: fmt(d.count), a: d.admins}) + " · " : "") + G.title;
  $("mbf").innerHTML = [["all", T("m_all")], ["admins", T("m_adm") + (d.admins ? " · " + d.admins : "")], ["warned", T("m_warned") + (d.warned ? " · " + d.warned : "")]].map(c => '<span class="chip ' + (MB.f === c[0] ? "on" : "") + '" onclick="memFilter(\'' + c[0] + '\')">' + h(c[1]) + '</span>').join("");
  let x = "";
  if (MB.f === "all" && !MB.q && d.top && d.top.length) x += '<div class="h2">' + h(T("m_top")) + '</div><div class="tp3">' + d.top.map((t, i) => '<div role="button" onclick="openMember(' + t.uid + ')"><em>' + (i + 1) + '</em>' + avc(t.name, t.uid, t.pic) + '<b dir="auto">' + h(t.name) + '</b><small>' + h(T("m_msgs", {n: fmt(t.n)})) + '</small></div>').join("") + '</div>';
  x += '<div class="h2">' + h(MB.f === "all" ? T("m_recent") : MB.f === "admins" ? T("m_adm") : T("m_warned")) + '</div>';
  x += MB.rows.length ? '<div class="ls">' + MB.rows.map(m => { const r = ROLEP[m.role]; return rw(avc(m.name, m.uid), '<span dir="auto">' + h(m.name) + '</span>', h(T("m_line", {n: fmt(m.m7), w: m.warns, m: d.warn_max})), (r ? '<span class="pill ' + r[0] + '">' + h(T(r[1])) + '</span>' : m.vip ? '<span class="pill ok">' + h(T("m_vip")) + '</span>' : m.warns ? '<span class="pill w">' + h(T("m_warned")) + '</span>' : "") + CV, "openMember(" + m.uid + ")"); }).join("") + '</div>' : MB.wait ? '<div class="note">' + h(T("loading")) + '</div>' : '<div class="emp">' + pic("search") + h(T("pc_nobody")) + '</div>';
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
  setHead({t: T("t_more"), s: G ? G.title : T("mo_sub")});
  let x = '<div class="ls">' + rw(avc(ME.name, ME.uid, ME.pic), '<span dir="auto">' + h(ME.name) + '</span>', h(T("pf_t")), CV, "go('me')") + chatRow() + '</div>';
  if (G) {
    const sc = modelOf("sched"), rp = modelOf("reply_list"), wl = modelOf("welcome"), sub = G.sub || {}, bad = (G.health && G.health.bad) || 0, has = k => G.sections.some(s => s.key === k), jn = G.sections.find(s => s.key === "join"), lg = G.sections.find(s => s.key === "lang"), r1 = [], r2 = [];
    if (sc) r1.push(rw(pic("time"), h(T("mo_sched")), "", vl2(T("mo_active", {n: sc.rows.length})) + CV, "openSection('join',['sched'])"));
    if (rp) r1.push(rw(pic("chat"), h(T("mo_replies")), "", vl2(T("mo_replies_n", {n: rp.rows.length})) + CV, "openSection('replies')"));
    if (wl) r1.push(rw(pic("welcome"), h(T("mo_welcome")), "", vl2(T(wl.v ? "mo_on" : "mo_off")) + CV, "openSection('join',['welcome','welcome_text','welcome_tools'])"));
    r1.push(rw(pic("log"), h(T("timeline")), h(T("timeline_hint")), CV, "openTimeline()")); r1.push(rw(pic("stats"), h(T("stats30")), h(T("stats_hint")), CV, "openStats()"));
    x += '<div class="ls">' + r1.join("") + '</div><div class="h2">' + h(T("mo_manage")) + '</div>';
    if (has("admins")) r2.push(rw(pic("crown"), h(T("mo_admins")), "", vl2(T("mo_admins_n", {n: (G.safe || 0) + (G.manual || 0)})) + CV, "openSection('admins')"));
    r2.push(rw(pic("copy"), h(T("backup")), "", CV, "openBackup()"));
    if (G.health) r2.push(rw(pic(bad ? "alert" : "ok"), h(T("health")), "", (bad ? '<span class="bg">' + bad + '</span>' : vl2(T("ok"))) + CV, "openHealth()"));
    if (lg) r2.push(rw(pic("lang"), h(lg.title), "", CV, "openSection('lang')"));
    r2.push(rw(pic("premium"), h(T("sub")), "", vl2(sub.active && sub.days != null ? T("h_days_n", {n: sub.days}) : T(sub.wait ? "sub_wait" : "sub_off")) + CV, "shopFor(CID)"));
    x += '<div class="ls">' + r2.join("") + '</div>';
  }
  const r3 = [rw(pic("lang"), h(T("app_lang")), "", vl2((LANGS.find(l => l[0] === LANG) || LANGS[0])[1]) + CV, "langSheet()"), rw(pic("help"), h(T("help")), "", CV, "openHelpHome()")];
  if (ME.staff) r3.push(rw(pic("settings"), h(T("st_title")), "", CV, "go('staff')"));
  if (ME.help) r3.push(rw(pic("headset"), h(T("sh_support")), "", '<bdi dir="ltr" class="vl2">@' + h(ME.help) + '</bdi>' + CV, "tgLink('https://t.me/" + h(ME.help) + "')"));
  x += '<div class="h2">' + h(T("mo_app")) + '</div><div class="ls">' + r3.join("") + '</div><div class="ver">WAKHAN GUARD · 36' + (PT.open ? ' · ' + (PT.open / 1000).toFixed(1) + 's' : '') + (PT.srv ? ' · ' + Math.round(PT.srv) + 'ms' : '') + '</div>';
  $("s-more").innerHTML = x;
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
async function openHelp(sec) { if (!await ensureHelp()) { toast(T("fail")); return; } if (!HELP.topics.some(t => t.key === sec)) return; if (!MAIN.includes(curTab())) go("more"); if (!SUB) SUB = "help"; openTopic(sec); }
/* a fault never leaves an empty page behind: it says so and offers to load again */
function pageFault(m) { const e = document.querySelector(".scr.on"); if (!e || (e.textContent || "").trim().length > 3) return; e.innerHTML = '<div class="center"><div>خطا در باز شدن صفحه</div><small dir="ltr" style="display:block;margin-top:4px">' + h(String(m || "").slice(0, 120)) + '</small><span class="btn2" style="margin-top:12px" onclick="location.reload()">دوباره</span></div>'; }
addEventListener("error", e => setTimeout(() => pageFault(e.message), 50)); addEventListener("unhandledrejection", e => setTimeout(() => pageFault(e.reason && e.reason.message), 50));
