/* the page is written in Dari; English and Pashto come from the app's own translation tables (whole sentences first, then patterns, then the pieces between the dots) */
(function () {
  var l = (document.documentElement.lang || 'fa').slice(0, 2); if (l !== 'en' && l !== 'ps') return;
  var t; try { var x = new XMLHttpRequest(); x.open('GET', 'tr-' + l + '.json', false); x.send(); t = JSON.parse(x.responseText); } catch (e) { return; }
  var N = function (s) { return s.replace(/\s+/g, ' ').trim(); }, D = Object.create(null), P = [], M = new Map(), k;
  for (k in t.d) D[N(k)] = t.d[k];
  t.t.forEach(function (q) { var n = [], r = N(q[0]).split(/(\{\w+\})/).map(function (p) { var m = /^\{(\w+)\}$/.exec(p); if (m) { n.push(m[1]); return '(.+?)'; } return p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join(''); P.push([new RegExp('^' + r + '$'), n, q[1]]); });
  function one(s) {
    if (D[s] != null) return D[s];
    for (var i = 0; i < P.length; i++) { var m = P[i][0].exec(s); if (m) { var o = P[i][2]; P[i][1].forEach(function (n, j) { o = o.split('{' + n + '}').join(D[m[j + 1]] != null ? D[m[j + 1]] : m[j + 1]); }); return o; } }
    return null;
  }
  function tr(v) {
    if (!/[\u0600-\u06ff]/.test(v)) return null; if (M.has(v)) return M.get(v); var s = N(v), r = one(s);
    if (r == null && s.indexOf(' · ') > 0) { var any = false; r = s.split(' · ').map(function (p) { var q = one(p); if (q != null) any = true; return q == null ? p : q; }).join(' · '); if (!any) r = null; }
    if (r != null) { r = (/^\s/.test(v) ? ' ' : '') + r + (/\s$/.test(v) ? ' ' : ''); } if (M.size > 3000) M.clear(); M.set(v, r); return r;
  }
  window.wkTr = tr;
  var AT = ['aria-label', 'placeholder', 'title'];
  function text(n) { var p = n.parentNode; if (p && (p.nodeName === 'SCRIPT' || p.nodeName === 'STYLE' || p.nodeName === 'P' && p.parentNode && /lsx-tb/.test(p.parentNode.className) || /q1t/.test(p.className || ''))) return; var r = tr(n.nodeValue); if (r != null && r !== n.nodeValue) n.nodeValue = r; }      /* what people write is never translated */
  function walk(n) { if (n.nodeType === 3) return text(n); if (n.nodeType !== 1) return; AT.forEach(function (a) { var v = n.getAttribute(a), r = v && tr(v); if (r != null && r !== v) n.setAttribute(a, r); }); for (var c = n.firstChild; c; c = c.nextSibling) walk(c); }
  document.addEventListener('DOMContentLoaded', go); if (document.body) go(); var on = false;
  function go() { if (on) return; on = true; walk(document.body); new MutationObserver(function (L) { L.forEach(function (m) { if (m.type === 'characterData') text(m.target); else if (m.type === 'attributes') { var v = m.target.getAttribute(m.attributeName), r = v && tr(v); if (r != null && r !== v) m.target.setAttribute(m.attributeName, r); } else m.addedNodes.forEach(walk); }); }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: AT}); }
})();
