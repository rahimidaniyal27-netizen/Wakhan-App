/* somebody without a plan: what the bot does, what it costs, how it goes on (his own list of plans follows below) */
function salesTop(g) {
  const old = g && g.until, f = [["antiporn", "sl_1", "sl_1s"], ["shield", "sl_2", "sl_2s"], ["lock", "sl_3", "sl_3s"], ["game", "sl_4", "sl_4s"]];
  return '<section class="hr sl"><div class="hx"><div class="ht"><b style="margin-top:0">' + h(T(old ? "sl_back" : "sl_h")) + '</b><p>' + h(T(old ? "sl_back_s" : "sl_s")) + '</p></div><div class="drg">' + (ART("dragon") ? '<img src="' + ART("dragon") + '" alt="" decoding="async" onerror="artBad(this,\'shield\')">' : pic("dragon", "shield")) + '</div></div>' +
    '<div class="sl4">' + f.map(k => '<div>' + pic(k[0]) + '<div class="tx"><b>' + h(T(k[1])) + '</b><small>' + h(T(k[2])) + '</small></div></div>').join("") + '</div></section>';
}
function salesPrices() {
  const d = SH.d; if (!d.cur.length) return "";
  if (!d.cur.includes(SH.cur)) { const c = LS.get(CUR0); SH.cur = d.cur.includes(c) ? c : d.cur[0]; }
  const tb = d.table[SH.cur];
  return '<div class="h2">' + h(T("sl_price")) + '</div><div class="card" style="padding-bottom:6px"><div class="cur" style="padding-top:10px">' + d.cur.map(c => '<span class="' + (c === SH.cur ? "on" : "") + '" onclick="shopSet({cur:\'' + c + '\'})">' + h(T("cu_" + c)) + '</span>').join("") + '</div>' +
    [1, 3, 6, 12].filter(m => m <= d.max).map(m => { const r = tb[m - 1]; return '<div class="pl st"><b>' + h(mon(m)) + '</b><span class="pr">' + (r[3] > r[0] ? '<s>' + Number(r[3]).toLocaleString("en-US") + '</s>' : '') + '<b>' + h(money(r[0], SH.cur)) + '</b></span></div>'; }).join("") + '</div>';
}
function salesHow() {
  const s = (n, a, b) => '<div class="stp2"><em>' + n + '</em><div><b>' + h(T(a)) + '</b><small>' + h(T(b)) + '</small></div></div>';
  return '<div class="h2">' + h(T("sl_how")) + '</div><section class="mcd">' + s(1, "sl_h1", "sl_h1s") + s(2, "sl_h2", "sl_h2s") + s(3, "sl_h3", "sl_h3s") + '</section>';
}
const salesAsk = () => SH.d.help ? '<div class="ls" style="margin-top:12px">' + rw(pic("headset"), h(T("sl_ask")), "@" + h(SH.d.help), CV, "tgLink('https://t.me/" + h(SH.d.help) + "')") + '</div>' : "";
