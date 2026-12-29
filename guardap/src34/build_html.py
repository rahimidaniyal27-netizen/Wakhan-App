# Makes mini.html rev 34 out of the committed rev 33 page: the old css in the light colours, skin.css after it, a new shell (red band, floating bar),
# the pages of new.js in place of the old home / protection / queue / member / stats pages. Every step must fit exactly; otherwise nothing is written.
import subprocess, re, sys
REPO = '/home/claude/new36/repo'; BASE = '97dbc94bc4b37ede5582e23f4602aef49b1adb16'; M = '/home/claude/new36/m34/'
s = subprocess.check_output(['git', '-C', REPO, 'show', BASE + ':guardap/mini.html']).decode()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a))
    s = s.replace(a, b)
# ---------------- css: dark -> light ----------------
a = s.index('<style>') + 7; b = s.index('</style>'); css = s[a:b]
css = css.replace(':root{--bg:#0b0809;--card:#17121380;--line:#ffffff14;--red:#e3323f;--red2:#ff6b6b;--txt:#f4eeee;--mut:#9a8f91;--ok:#2fbf71;--warn:#f2b134}', ':root{}')
PRE = [('linear-gradient(180deg,#ff6b6b,#8f1e28)', 'linear-gradient(180deg,#E23D4D,#D42B5C)'), ('linear-gradient(180deg,#ffd166,#b8862a)', 'linear-gradient(180deg,#F2B134,#C98A00)'),
       ('linear-gradient(90deg,#8f1e28,#ff6b6b)', 'linear-gradient(90deg,#D42B5C,#E23D4D)'), ('linear-gradient(90deg,#b8862a,#ffd166)', 'linear-gradient(90deg,#C98A00,#F2B134)'), ('linear-gradient(270deg,#b8862a,#ffd166)', 'linear-gradient(270deg,#C98A00,#F2B134)'),
       ('linear-gradient(135deg,#e3323f,#7a1b24)', 'linear-gradient(135deg,#FFE6E3,#FFE6E3)'), ('linear-gradient(135deg,#e3323f 0%,#8f1e28 60%,#4a1016 100%)', 'linear-gradient(160deg,#E23D4D,#D42B5C 60%,#C42263)'),
       ('linear-gradient(135deg,#2fbf71,#0f5a35)', 'linear-gradient(135deg,#E4F8F4,#E4F8F4)'), ('linear-gradient(135deg,#f2b134,#7a5210)', 'linear-gradient(135deg,#FFF1CF,#FFF1CF)'), ('linear-gradient(135deg,#ffd166,#9a6700)', 'linear-gradient(135deg,#FFE9A8,#FFE9A8)'),
       ('linear-gradient(180deg,#1b1416,#140f11)', '#fff'), ('linear-gradient(150deg,#cb2c39,#8e1c27)', 'linear-gradient(150deg,#E23D4D,#D42B5C)'), ('linear-gradient(150deg,#ef4351,#a8212e)', 'linear-gradient(150deg,#E23D4D,#D42B5C)'),
       ('radial-gradient(120% 50% at 50% -10%,#3a0f15 0%,#120a0c 45%,#0b0809 100%)', 'none'), ('radial-gradient(130% 55% at 50% -8%,#3a0f15 0%,#130b0d 48%,#0c090a 100%)', '#FFF5F2')]
GX = [l for l in css.split('\n') if l.startswith('.gx-')]; assert len(GX) >= 8      # the tiles of the games keep their own colours
for i, l in enumerate(GX): css = css.replace(l, '%%%%%d%%%%' % i)
for i, (x, y) in enumerate(PRE):
    assert x in css, x
    css = css.replace(x, '@@%d@@' % i)
MAP = {'#0b0809': '#FFF5F2', '#120a0c': '#FFF5F2', '#0c090a': '#FFF5F2', '#0f090b': '#FFF5F2', '#130b0d': '#FFF5F2', '#0b0809b8': 'rgba(43,21,48,.4)',
       '#1b1416': '#fff', '#140f11': '#fff', '#17121380': '#fff', '#151012': '#fff', '#1d1416': '#fff', '#191113': '#fff', '#2b1d20': '#fff', '#120b0d': '#fff', '#120b0d00': 'rgba(255,255,255,0)', '#181113': '#fff',
       '#1a0d10': '#fff', '#130e10': '#fff', '#150c0e': '#fff', '#2a1f22': '#fff', '#3a2a2d': '#DCC9CE', '#bfb2b4': '#fff', '#3a0f15': '#FFE3E0', '#5d121b': '#C42263',
       '#f4eeee': '#2B1530', '#9a8f91': '#77637D', '#d9cfd0': '#5E4B64', '#cfc5c6': '#5E4B64', '#c9bdbf': '#77637D', '#e9dcdd': '#5E4B64', '#f0e4e5': '#5E4B64', '#d8cccd': '#77637D', '#8a7f81': '#9A8AA0', '#d9b4b8': '#77637D',
       '#e3323f': '#D42B5C', '#ff6b6b': '#C02350', '#8f1e28': '#C42263', '#7a1b24': '#C42263', '#4a1016': '#B31B5F', '#831b25': '#C42263', '#6b1720e6': '#C42263', '#4a101680': 'rgba(196,34,99,.5)', '#ff3b48': '#E23D4D',
       '#cb2c39': '#E23D4D', '#8e1c27': '#D42B5C', '#ef4351': '#E23D4D', '#a8212e': '#D42B5C',
       '#ff9a9a': '#C02350', '#ff8a8a': '#C02350', '#ff8f8f': '#C02350', '#ffb4b4': '#EFA3B4', '#ffb3b3': '#C02350', '#ffc9c9': '#C02350', '#ffe3e3': '#FFE3E3', '#ffd9d9': '#FFD9D9',
       '#e3323f1c': '#FFE6E3', '#e3323f22': '#FFE6E3', '#e3323f1f': '#FFF1EE', '#e3323f26': '#FFE6E3', '#e3323f2b': '#FFE6E3', '#e3323f33': '#FFE6E3', '#e3323f57': '#F3A9B8', '#e3323f59': 'rgba(212,43,92,.3)', '#e3323f66': '#EFA3B4', '#ff6b6b3d': '#F3C2CB',
       '#2fbf71': '#1FB5A3', '#7ee2a8': '#0B7F73', '#a8efc7': '#0B7F73', '#06281a': '#fff', '#0f5a35': '#0B7F73', '#2fbf7122': '#E4F8F4', '#2fbf7124': '#E4F8F4', '#2fbf7126': '#E4F8F4', '#2fbf711f': '#E4F8F4', '#2fbf7155': '#9ADFD5', '#2fbf7140': '#9ADFD5',
       '#ffd166': '#8A5600', '#b8862a': '#C98A00', '#f2b134': '#C98A00', '#f2b13422': '#FFF1CF', '#f2b13426': '#FFF1CF', '#f2b13444': '#FFE9A8', '#f2b13455': '#E8C873', '#7a5210': '#8A5600', '#9a6700': '#8A5600',
       '#ffffff08': '#FBF1EE', '#ffffff0a': '#FBF1EE', '#ffffff0c': '#FBF1EE', '#ffffff0f': '#FBF1EE', '#ffffff10': '#F4ECF1', '#ffffff12': '#F6E9E6', '#ffffff14': '#F6E4E1', '#ffffff17': '#F3E3E0', '#ffffff1a': '#F1DEDB', '#ffffff1c': '#F1DEDB',
       '#ffffff1f': '#EAD6D5', '#ffffff24': '#EAD6D5', '#ffffff26': '#EAD6D5', '#ffffff2b': '#EAD6D5', '#ffffff3d': '#D9C2C6', '#ffffff40': '#E6D3D6', '#ffffff44': '#D9C2C6', '#ffffff8c': '#9A8AA0', '#ffffff9c': '#9A8AA0',
       '#ffffffc4': 'rgba(255,255,255,.8)', '#ffffffd0': 'rgba(255,255,255,.85)', '#ffffffd6': '#5E4B64', '#ffffffd9': 'rgba(255,255,255,.85)',
       '#000000a6': 'rgba(43,21,48,.3)', '#0008': 'rgba(43,21,48,.3)', '#000a': 'rgba(43,21,48,.45)', '#0006': 'rgba(0,0,0,.2)', '#00000038': 'rgba(60,10,30,.24)', '#00000030': 'rgba(0,0,0,.16)', '#00000085': 'rgba(0,0,0,.5)', '#00000059': 'rgba(160,40,70,.25)',
       '#000': '#000', '#0000': 'rgba(0,0,0,0)', '#fff': '#fff'}
seen = set()
def col(m):
    k = m.group(0).lower(); seen.add(k)
    assert k in MAP, k
    return MAP[k]
css = re.sub(r'#[0-9a-fA-F]{3,8}\b', col, css)
for i, (x, y) in enumerate(PRE): css = css.replace('@@%d@@' % i, y)
for i, l in enumerate(GX): css = css.replace('%%%%%d%%%%' % i, l)
assert '@@' not in css and not re.search('%%[0-9]+%%', css)
skin = open(M + 'skin.css', encoding='utf-8').read()
s = s[:a] + css + skin + s[b:]
# ---------------- shell ----------------
rep('<div class="top"><div class="hd2"><div class="meb" id="meb" role="button" onclick="go(\'me\')"></div><div><h1 id="ttl">Wakhan</h1><small id="sub"></small></div></div><div class="r"><div class="lg" id="lg" onclick="langMenu(event)">',
    '<div class="top" id="top"><div class="hrow"><div class="hd2" id="hd2"><div class="htx"><h1 id="ttl">Wakhan</h1><small id="sub"></small></div></div><div class="r"><span id="hpill"></span><div class="meb" id="meb"></div><div class="lg" id="lg">')
rep('<div class="ib" id="topbtn" onclick="topBtn()"><svg class="i" id="topico" viewBox="0 0 24 24"><path d="M12 3l8 4v6c0 4-3.5 7-8 8-4.5-1-8-4-8-8V7z"/><path d="M9 12l2 2 4-4"/></svg></div></div></div>',
    '<div class="ib" id="topbtn" role="button" aria-label="back" onclick="topBtn()"><svg class="i" id="topico" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></div></div></div><div class="gnav" id="gnav" role="tablist"></div></div>')
rep('<div class="room" id="room"></div>', '<i id="fsp"></i><div class="room" id="room"></div>')
rep('<div class="scr" id="s-group"></div>\n<div class="scr" id="s-staff"></div>', '<div class="scr" id="s-gsum"></div>\n<div class="scr" id="s-group"></div>\n<div class="scr" id="s-adm"></div>\n<div class="scr" id="s-mem"></div>\n<div class="scr" id="s-more"></div>\n<div class="scr" id="s-staff"></div>')
a = s.index('<div class="tab">'); b = s.index('</div>\n</div>\n<div class="shade"', a)
s = s[:a] + '''<div class="tab" role="tablist">
 <div id="t-home" class="on" role="tab" onclick="go('home')"><svg class="i" viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 00-3-3.900M16 3.100a4 4 0 010 7.800"/></svg><span>گروپ‌ها</span></div>
 <div id="t-pc" role="tab" onclick="go('pc')"><svg class="i" viewBox="0 0 24 24"><path d="M7.900 20A9 9 0 104 16.100L2 22z"/></svg><span>چت‌ها</span></div>
 <div id="t-games" role="tab" onclick="go('games')"><svg class="i" viewBox="0 0 24 24"><path d="M6 11h4M8 9v4M15 12h.01M18 10h.01"/><path d="M17.300 5H6.700a4 4 0 00-4 3.600C2.600 9.400 2 14.500 2 16a3 3 0 003 3c1 0 1.500-.5 2-1l1.400-1.400a2 2 0 011.400-.6h4.400a2 2 0 011.400.6L17 18c.5.5 1 1 2 1a3 3 0 003-3c0-1.500-.6-6.600-.7-7.300A4 4 0 0017.300 5z"/></svg><span>بازی</span></div>
 <div id="t-staff" role="tab" style="display:none" onclick="go('staff')"><svg class="i" viewBox="0 0 24 24"><path d="M20 13c0 5-3.500 7.500-7.700 9a1 1 0 01-.6 0C7.500 20.500 4 18 4 13V6a1 1 0 011-1c2 0 4.500-1.200 6.200-2.700a1.200 1.200 0 011.600 0C14.500 3.800 17 5 19 5a1 1 0 011 1z"/><path d="M9 12l2 2 4-4"/></svg><span>ستاد</span></div>
 <div id="t-me" role="tab" onclick="go('me')"><svg class="i" viewBox="0 0 24 24"><path d="M19 21v-2a4 4 0 00-4-4H9a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg><span>من</span></div>
''' + s[b:]
# ---------------- start-up ----------------
rep('''window.WK0 = (function () { try { var d = new URLSearchParams(location.hash.slice(1)).get("tgWebAppData") || ""; if (!d) return null; return {init: d, p: fetch("/wk/api/s/me", {headers: {"X-Init-Data": d}}).then(function (r) { return r.status === 200 ? r.json() : null; }).catch(function () { return null; })}; } catch (e) { return null; } })();''',
    '''window.WK0 = (function () { try { var d = new URLSearchParams(location.hash.slice(1)).get("tgWebAppData") || ""; if (!d) return null; var H = {headers: {"X-Init-Data": d}}, J = function (r) { return r.status === 200 ? r.json() : null; }, N = function () { return null; };
  try { var u = JSON.parse(new URLSearchParams(d).get("user")).id, c = JSON.parse(localStorage.getItem("wk_cid_" + u)); if (c && /^-?\\d+$/.test(String(c))) window.WK0G = {cid: c, p: fetch("/wk/api/s/g/" + c, H).then(J).catch(N)}; } catch (e) {}      /* the group shown last time: asked for at once, too */
  return {init: d, p: fetch("/wk/api/s/me", H).then(J).catch(N)}; } catch (e) { return null; } })();''')
rep('if (TG) { try { TG.ready(); TG.expand(); TG.setHeaderColor("#120a0c"); TG.setBackgroundColor("#0b0809"); } catch (e) {} }',
    '''if (TG) { try { TG.ready(); TG.expand(); TG.setHeaderColor("#E23D4D"); TG.setBackgroundColor("#FFF5F2"); } catch (e) {} try { TG.setBottomBarColor("#FFF5F2"); } catch (e) {}
  /* on a phone the app takes the whole screen: the red band reaches the top and Telegram's own close / back button lies on it */
  try { if (INIT && /^(ios|android)$/.test(TG.platform || "") && TG.isVersionAtLeast && TG.isVersionAtLeast("8.0") && TG.requestFullscreen && !TG.isFullscreen) TG.requestFullscreen(); } catch (e) {} }''')
rep('const MEV = 28;', 'const MEV = 37;')
# ---------------- old pages out ----------------
lines = s.split('\n')
TOP = re.compile(r'^(async function |function |const |let |var |// |/\* |document\.|window\.|addEventListener|\(\(\) =>|loadMe\(\);|</script>)')
def cut(name):
    global lines
    hit = [i for i, l in enumerate(lines) if re.match(r'^(async )?function ' + re.escape(name) + r'\(', l)]
    assert len(hit) == 1, (name, len(hit))
    i = hit[0]; j = i + 1
    while not TOP.match(lines[j]): j += 1
    assert j - i < 60, (name, j - i)
    del lines[i:j]
for n in ('go', 'tabLabels', 'headHome', 'showStaffTab', 'renderHome', 'fetchGroup', 'openGroup', 'freshGroup', 'subHead', 'closeSub', 'backRow', 'openQueue', 'loadQueue', 'qAct', 'openMember', 'memSearch', 'memLoad', 'memAct',
          'openStats', 'openSec', 'loadGroup', 'topBtn', 'setBack', 'openTopic', 'closeTopic', 'openHelp', 'tgBack', 'protPick', 'meBtn', 'langMenu'):
    cut(n)
s = '\n'.join(lines)
rep('let BKF = null;\n', '')
rep('document.addEventListener("click", () => $("lgm").classList.remove("on"));\n', '')
# sub pages draw into the page of the tab they were opened from; Telegram's back button takes the place of the row "back"
rep('$("s-group").innerHTML = backRow() + ', 'subBox().innerHTML = ', 2)      # timeline, backup
rep("let x = backRow() + '<div class=\"card\">' + hb.items.map(", "let x = '<div class=\"card\">' + hb.items.map(")
rep('  $("s-group").innerHTML = x;\n}\nfunction healthFix', '  subBox().innerHTML = x;\n}\nfunction healthFix')
assert '$("s-group")' not in s.replace('$("s-group").innerHTML = ""', ''), [m.start() for m in re.finditer(re.escape('$("s-group")'), s)]
rep('SUB = null; setBack(!!SH.ord); $("ttl").textContent = T("sub"); $("sub").textContent = "";', 'SUB = null; setBack(true); $("ttl").textContent = T("sub"); $("sub").textContent = "";')
rep('setBack(false); const d = SH.d, box = $("s-sub");', 'setBack(true); const d = SH.d, box = $("s-sub");')
rep('SSUB = null; setBack(false); $("ttl").textContent = T("st_title"); $("sub").textContent = "";', 'SSUB = null; setBack(true); $("ttl").textContent = T("st_title"); $("sub").textContent = "";')
rep('$("ttl").textContent = T("games"); $("sub").textContent = ""; paintGames();', '$("ttl").textContent = T("games"); $("sub").textContent = T("g_sub"); paintGames();')
rep('''  else if (el.classList.contains("stepper")) el.querySelector("b").textContent = v;''', '''  else if (el.classList.contains("stepper")) el.querySelector("b").textContent = v;
  else if (el.classList.contains("lv3")) { const t = optLabel(k, v); el.querySelectorAll("div").forEach(d => d.classList.toggle("on", d.querySelector("b").textContent === t)); }''')
# full screen: the part of the chat under Telegram's own buttons does not count as room for messages
rep('e.classList.toggle("kb", kb); let free = H;', 'e.classList.toggle("kb", kb); let free = H - RPAD();')
rep('e.classList.toggle("tiny", free < 210);', 'e.classList.toggle("tiny", free < (RPAD() ? 260 : 210));')
rep('const fieldCap = H => 20 + 24 * Math.max(1, Math.min(4, Math.floor((H * .28 - 20) / 24)));', 'const RPAD = () => { const e = $("fsp"); return (e && e.offsetHeight) || 0; }, fieldCap = H => 20 + 24 * Math.max(1, Math.min(4, Math.floor(((H - RPAD()) * .28 - 20) / 24)));')
rep('if (body) { EDITS++; for (const k in GP) delete GP[k]; }', 'if (body) { EDITS++; for (const k in GP) delete GP[k]; for (const k in SC) delete SC[k]; }')
rep('let TOK = null, EDITS = 0;', 'let TOK = null, EDITS = 0; const SC = {};')
rep('  let r = await ask(TOK ? "wks:" + TOK : INIT);\n  if (r.status === 401 && !TOK && UID0) { const t = LS', '  const t0 = performance.now(); let r = await ask(TOK ? "wks:" + TOK : INIT); if (!body && !stop) PT.srv = PT.srv ? PT.srv * .7 + (performance.now() - t0) * .3 : performance.now() - t0;\n  if (r.status === 401 && !TOK && UID0) { const t = LS')
rep('<i id="fsp"></i>', '<i id="fsp"></i><div id="stk"><b></b></div>')
rep('const iso = t => new Date(t).toISOString().slice(0, 10);', 'const iso = t => jdate(t);')
assert s.count('<div class="ic">\' + I(') >= 15
s = s.replace('<div class="ic">\' + I(', '<div class="ic">\' + IP(')
# a few colours that the scripts write themselves
for x, y, n in (('style="width:28px;height:28px;color:#7ee2a8"', 'style="width:28px;height:28px;color:#0B7F73"', None), ('background:#2fbf7122;color:#7ee2a8', 'background:#E4F8F4;color:#0B7F73', None), ('style="background:#ffffff0c;color:var(--mut)"', 'style="background:#F4ECF1;color:var(--mut)"', None)):
    if x in s: s = s.replace(x, y)
rep('const NCOL = ["#ff9d9d", "#ffd166", "#7ee2a8", "#9cc2ff", "#d9b3ff", "#ffb39c"];', 'const NCOL = ["#C02350", "#8A5600", "#0B7F73", "#2A56B8", "#6B3FC0", "#B4532A"];')      # names in a chat: readable on a white bubble
rep('<span class="tg2" style="background:#ffffff0c;color:var(--mut);margin:0 0 0 6px;cursor:pointer"', '<span class="tg2" style="background:#F4ECF1;color:var(--mut);margin:0 0 0 6px;cursor:pointer"')
rep('async function openGuide() { go("home"); if (await ensureHelp()) { const e = $("help-card"); if (e) e.scrollIntoView({block: "start"}); } }', 'async function openGuide() { openHelpHome(); }')
new = open(M + 'new.js', encoding='utf-8').read()
rep('loadMe();\n</script></body></html>', new + 'loadMe();\n</script></body></html>')
left = sorted(set(re.findall(r'#(?:7ee2a8|ffffff0c|2fbf7122|120a0c|0b0809)\b', s[s.index('</style>'):])))
open(REPO + '/guardap/mini.html', 'w', encoding='utf-8').write(s)
print('mini.html rev 34:', len(s), 'bytes; colours mapped', len(seen), '; dark colours left in scripts:', left)
