/* ---- close the group and clean it ---- */
const CL = {d: null, secs: 3600, mask: 0, hrs: 47, t: 0};
const clErr = r => toast(T("cl_e_" + r.error) === "cl_e_" + r.error ? T("fail") : T("cl_e_" + r.error));
async function openClean() {
  SUB = "clean"; CL.d = null; CL.mask = 0; subHead(T("cl_t"), G.title); subBox().innerHTML = '<div id="clb"><div class="note">' + h(T("loading")) + '</div></div>'; await clLoad();
}
async function clLoad() {
  const cid = CID; clearTimeout(CL.t); let d; try { d = await api(gurl("clean")); if (!d || !d.can) throw new Error("bad"); } catch (e) { if (SUB === "clean" && cid === CID) { if (CL.d) CL.t = setTimeout(clLoad, 5000); else $("clb").innerHTML = '<div class="center">' + h(T("err")) + '<br><br><span class="btn3" onclick="openClean()">' + h(T("retry")) + '</span></div>'; } return; }
  if (SUB !== "clean" || cid !== CID || !$("clb")) return; CL.d = d; clDraw(); if (d.job && /^(run|look)$/.test(d.job.st)) CL.t = setTimeout(clLoad, 1500);
}
const clN = () => { const d = CL.d, n = d.n[CL.hrs] || {}, all = CL.mask === (1 << d.kinds.length) - 1; return Object.keys(n).reduce((a, k) => a + (all || d.kinds.some((x, i) => x[0] === k && CL.mask >> i & 1) ? n[k] : 0), 0); };
function clSet(o) { haptic(); Object.assign(CL, o); clDraw(); }
function clJob(j) {
  const m = j.kind === "msgs"; if (j.st === "look") return '<div class="calm"><i class="spn"></i>' + h(T("cl_look")) + '</div>'; if (j.st === "run") return '<div class="calm"><i class="spn"></i>' + h(T(m ? "cl_run" : "cl_run2", {n: fmt(j.tot)})) + '</div>';
  if (j.st === "found") return j.tot ? '<div class="calm">' + pic("warn", "warn", "s") + '<span style="flex:1">' + h(T(j.kind === "bots" ? "cl_f_bots" : "cl_f_dead", {n: fmt(j.tot)})) + (j.full ? "" : '<br><small>' + h(T("cl_part")) + '</small>') + '</span><span class="bt s sm" onclick="clAsk(\'kick\')">' + h(T("cl_kick")) + '</span></div>' : '<div class="calm">' + pic("ok", "ok", "s") + h(T("cl_f_none")) + '</div>';
  return j.st === "ok" ? '<div class="calm">' + pic("ok", "ok", "s") + h(T(m ? "cl_done" : "cl_done2", {n: fmt(j.n)})) + '</div>' : '<div class="calm">' + pic("warn", "warn", "s") + h(T("fail")) + '</div>';
}
function clDraw() {
  const d = CL.d, c = d.can, y = scrollY, j = d.job, jm = j && j.kind === "msgs" ? '<div class="ls">' + clJob(j) + '</div>' : "", jp = j && j.kind !== "msgs" ? clJob(j) : "", busy = j && /^(run|look)$/.test(j.st), chips = (L, on, f) => '<div class="chips">' + L.map(l => '<span class="chip' + (l[0] === on ? " on" : "") + '" onclick="' + f + l[0] + '})">' + h(T(l[1])) + '</span>').join("") + '</div>';
  let x = '<section class="mcd clk' + (d.closed ? " off" : "") + '"><div class="id">' + pic(d.closed ? "lock" : "chat") + '<div class="tx"><b>' + h(T(d.closed ? "cl_closed" : "cl_open")) + '</b><small>' + h(d.closed ? (d.until ? T("cl_until", {t: d.until}) : T("cl_hand")) : T("cl_open_s")) + '</small></div></div>' +
    (!c.lock ? '<div class="note">' + h(T("cl_no")) + '</div>' : d.closed ? '<div class="bts c1" style="margin:12px 0 0"><span class="bt t" onclick="clGo(this,{action:\'open\'})">' + h(T("cl_do_open")) + '</span></div>' :
      chips([[1800, "cl_30"], [3600, "cl_1h"], [7200, "cl_2h"], [28800, "cl_8h"], [0, "cl_me"]], CL.secs, "clSet({secs:") + '<div class="bts c1" style="margin:8px 0 0"><span class="bt s" onclick="clAsk(\'lock\')">' + h(T("cl_do_lock")) + '</span></div>') + '</section>';
  if (c.purge) {
    const n = d.n[CL.hrs] || {}, tot = clN(), all = (1 << d.kinds.length) - 1;
    x += '<div class="h2">' + h(T("cl_msgs")) + '<span onclick="clSet({mask:' + (CL.mask === all ? 0 : all) + '})">' + h(T(CL.mask === all ? "cl_none" : "cl_all")) + '</span></div>' + chips([[1, "cl_1h"], [6, "cl_6h"], [24, "cl_24"], [47, "cl_47"]], CL.hrs, "clSet({hrs:") + '<div class="ck9">' +
      d.kinds.map((k, i) => '<div class="' + (CL.mask >> i & 1 ? "on" : "") + '" role="button" onclick="clSet({mask:CL.mask^' + (1 << i) + '})"><b>' + h(T("ck_" + k[0])) + '</b><small>' + fmt(n[k[0]]) + '</small></div>').join("") + '</div>' + jm +
      '<div class="bts c1"><span class="bt s' + (tot && !busy ? "" : " dis") + '" onclick="' + (tot && !busy ? "clAsk('purge')" : "") + '">' + h(tot ? T("cl_do_purge", {n: fmt(tot)}) : T("cl_pick")) + '</span></div><div class="note" style="padding-top:0">' + h(T("cl_safe")) + '</div>';
  }
  if (c.ban) x += '<div class="h2">' + h(T("cl_ppl")) + '</div><div class="ls">' + rw(pic("ban"), h(T("cl_dead")), h(T("cl_dead_s")), '<span class="bt sm' + (busy ? " dis" : "") + '" onclick="clGo(this,{action:\'look\',bots:0})">' + h(T("cl_find")) + '</span>') + rw(pic("bot"), h(T("cl_bots")), h(T("cl_bots_s")), '<span class="bt sm' + (busy ? " dis" : "") + '" onclick="clGo(this,{action:\'look\',bots:1})">' + h(T("cl_find")) + '</span>') + jp + '</div>';
  if (c.auto) x += '<div class="h2">' + h(T("cl_auto")) + '<i>' + d.auto.length + '/5</i></div><div class="ls">' + d.auto.map(a => rw(pic("time"), '<bdi dir="ltr">' + h(a[0]) + '</bdi>', h(T(a[1] === "media" ? "cl_a_media" : "cl_a_all")), '<span class="bt sm" onclick="clGo(this,{action:\'auto_del\',t:\'' + h(a[0]) + '\'})">' + h(T("cl_del")) + '</span>')).join("") +
    (d.auto.length < 5 ? rw(pic("calendar"), h(T("cl_add")), h(T("cl_add_s")), CV, "clAuto()") : "") + '</div>';
  $("clb").innerHTML = x; scrollTo(0, y);
}
function clAsk(a) {
  haptic(); const n = fmt(clN()), dur = {0: "cl_me", 1800: "cl_30", 3600: "cl_1h", 7200: "cl_2h", 28800: "cl_8h"}[CL.secs], q = a === "lock" ? [T("cl_q_lock"), T(dur), T("cl_do_lock"), "{action:'lock',secs:CL.secs}"] : a === "purge" ? [T("cl_q_purge", {n: n}), T("cl_q_purge_s"), T("cl_yes"), "{action:'purge',mask:CL.mask,hrs:CL.hrs}"] : [T("cl_q_kick", {n: fmt(CL.d.job.tot)}), T("cl_q_kick_s"), T("cl_kick"), "{action:'kick'}"];
  openSheet(q[0], '<div class="note" style="padding:0 0 12px">' + h(q[1]) + '</div><div class="bts"><span class="bt" onclick="closeSheet()">' + h(T("cl_nope")) + '</span><span class="bt s" onclick="clGo(this,' + q[3] + ')">' + h(q[2]) + '</span></div>');
}
function clAuto() {
  haptic(); openSheet(T("cl_add"), '<div class="note" style="padding:0 0 8px">' + h(T("cl_add_h")) + '</div><div class="row"><div class="lbl">' + h(T("cl_time")) + '</div><div class="tm2"><select id="cl-h" aria-label="HH">' + nums(24, 1, 3) + '</select><b>:</b><select id="cl-m" aria-label="MM">' + nums(60, 5, 0) + '</select></div></div>' +
    '<div class="row"><div class="lbl">' + h(T("cl_a_media")) + '</div><div class="tg" id="cl-k" onclick="haptic();this.classList.toggle(\'on\')"></div></div><div class="bts c1" style="margin:10px 0 0"><span class="bt s" onclick="clGo(this,{action:\'auto_add\',t:$(\'cl-h\').value+\':\'+$(\'cl-m\').value,media:$(\'cl-k\').classList.contains(\'on\')?1:0})">' + h(T("cl_save")) + '</span></div>');
}
async function clGo(el, body) {
  if (el.classList.contains("busy")) return; haptic("medium"); el.classList.add("busy");
  try { const r = await api(gurl("clean"), body); if (r.ok) { closeSheet(); if (body.action === "purge") CL.mask = 0; else if (!/look|kick/.test(body.action)) toast(T(body.action === "lock" ? "cl_closed" : body.action === "open" ? "cl_open" : "saved")); await clLoad(); return; } clErr(r); } catch (e) { toast(T("fail")); }
  el.classList.remove("busy");
}
/* ---- what the guard removed, why, and the way back ---- */
const DL = {items: [], next: 0};
async function openDeleted() { SUB = "del"; subHead(T("dl_t"), G.title); subBox().innerHTML = '<div id="dlb"><div class="note">' + h(T("loading")) + '</div></div>'; await dlLoad(true); }
async function dlLoad(reset) {
  const cid = CID; if (reset) { DL.items = []; DL.next = 0; } let r; try { r = await api(gurl("timeline?cat=del" + (DL.next ? "&before=" + DL.next : ""))); if (!r.items) throw new Error("bad"); } catch (e) { toast(T("fail")); return; }
  if (SUB !== "del" || cid !== CID) return; DL.items = DL.items.concat(r.items); DL.next = r.next; dlDraw();
}
function dlDraw() {
  let x = '<section class="mcd"><div class="id">' + pic("trash") + '<div class="tx" style="font-size:12.5px;line-height:1.8;color:var(--mut)">' + h(T("dl_h")) + '</div></div></section>', day = null, L = [];
  const put = () => { if (L.length) x += '<div class="h2">' + h(day) + '</div><div class="ls">' + L.join("") + '</div>'; L = []; };
  DL.items.forEach((it, i) => { if (it.day !== day) { put(); day = it.day; } const m = it.msg; L.push(rw(avc(it.nm || "?", it.uid, it.pic), '<span dir="auto">' + h(it.nm || "") + '</span>', h(it.why) + ' · ' + h(it.t), (m ? '<span class="pill ' + (m.done ? "ok" : "y") + '">' + h(T(m.done ? "dl_done" : "dl_can")) + '</span>' : "") + CV, "dlOpen(" + i + ")")); }); put();
  if (!DL.items.length) x = '<div class="emp">' + pic("ok", "ok") + h(T("dl_none")) + '</div>'; if (DL.next) x += '<div class="chips" style="justify-content:center;padding:6px 0"><span class="btn3" onclick="dlLoad(false)">' + h(T("tl_more")) + '</span></div>';
  $("dlb").innerHTML = x;
}
function dlOpen(i) {
  const it = DL.items[i], m = it.msg; haptic();
  openSheet(T("dl_one"), '<div class="mcd" style="box-shadow:none;padding:0"><div class="id">' + avc(it.nm || "?", it.uid, it.pic) + '<div class="tx"><b dir="auto">' + h(it.nm || "") + '</b><small>' + h(it.day) + ' · ' + h(it.t) + '</small></div></div></div><div class="ls" style="margin-top:10px">' + rw(pic("info", "help"), h(T("dl_why")), h(it.why), "", "", "dlw") + '</div>' +
    (m && m.tx ? '<div class="dlt" dir="auto">' + h(m.tx) + '</div>' : m ? '<div class="dlt">' + h(T("dl_voice")) + '</div>' : '<div class="note" style="padding:0 0 10px">' + h(T("dl_not")) + '</div>') +
    '<div class="bts' + (m && m.can && !m.done ? "" : " c1") + '"><span class="bt" onclick="closeSheet();openMember(' + it.uid + ')">' + h(T("dl_who")) + '</span>' + (m && m.can && !m.done ? '<span class="bt s" onclick="dlBack(' + i + ',this)">' + h(T("dl_back")) + '</span>' : "") + '</div>');
}
async function dlBack(i, el) {
  if (el.classList.contains("busy")) return; haptic("medium"); el.classList.add("busy"); const it = DL.items[i];
  try { const r = await api(gurl("msgback"), {id: it.id}); if (r.ok || r.error === "done") { it.msg.done = true; closeSheet(); toast(T("dl_ok")); if (SUB === "del") { const y = scrollY; dlDraw(); scrollTo(0, y); } return; } toast(T(r.error === "gone" ? "dl_gone" : "fail")); } catch (e) { toast(T("fail")); }
  el.classList.remove("busy");
}
