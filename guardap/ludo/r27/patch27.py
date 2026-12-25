"""rev 26 -> rev 27: games page with the 3D logos in the red page, the Wakhan ludo, links and a group button that open it.  usage: patch27.py SRCDIR DSTDIR"""
import sys, os, re
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs):
    s = open(os.path.join(S, f), encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b)
    open(os.path.join(D, f), "w", encoding="utf-8").write(s)
CSS = r'''
/* ---- games ---- */
.gx-run{position:relative;display:flex;align-items:stretch;min-height:122px;border-radius:20px;overflow:hidden;margin-bottom:14px;cursor:pointer;border:1px solid #ffffff1f;background:#1a0d10}
.gx-run .pic{position:absolute;inset:0;background-size:62% auto;background-position:0 42%;background-repeat:no-repeat}[dir=ltr] .gx-run .pic{background-position:100% 42%}
.gx-run .sh{position:absolute;inset:0;background:linear-gradient(270deg,#8f1e28 0%,#831b25 40%,#6b1720e6 52%,#4a101680 70%,#0000 92%)!important;display:block!important;padding:0!important}[dir=ltr] .gx-run .sh{background:linear-gradient(90deg,#8f1e28 0%,#831b25 40%,#6b1720e6 52%,#4a101680 70%,#0000 92%)!important}
.gx-run .tx{position:relative;padding:14px 16px;align-self:center;color:#fff;max-width:64%}.gx-run b{display:block;font-size:17px;line-height:1.4}.gx-run p{font-size:12.5px;color:#ffe3e3;margin:2px 0 10px}.gx-run .go{display:inline-block;background:#fff;color:#8f1e28;font-weight:700;font-size:13px;padding:8px 16px;border-radius:11px}
.gx-g{display:grid;grid-template-columns:1fr 1fr;gap:16px 10px;padding-top:12px;margin-bottom:14px}
.gx-t{position:relative;height:98px;border-radius:20px;cursor:pointer;border:1px solid #ffffff17;box-shadow:inset 0 1px 0 #ffffff1c,0 8px 18px #00000059;background:radial-gradient(95% 130% at 12% 0%,var(--a) 0%,var(--b2) 52%,#130e10 100%)}[dir=ltr] .gx-t{background:radial-gradient(95% 130% at 88% 0%,var(--a) 0%,var(--b2) 52%,#130e10 100%)}
.gx-t img{position:absolute;inset-inline-end:3px;bottom:7px;width:92px;max-width:52%;height:auto;filter:drop-shadow(0 7px 8px #000000a6);transition:transform .16s cubic-bezier(.23,1,.32,1)}.gx-t.chess img{width:80px;inset-inline-end:10px;bottom:9px;filter:drop-shadow(0 7px 8px #000000a6) brightness(1.12)}.gx-t.word img{width:80px;inset-inline-end:9px;bottom:9px}.gx-t.quiz img{width:90px;bottom:12px}.gx-t.court img{width:94px;bottom:16px}.gx-t.ludo img{width:90px;bottom:11px}.gx-t.mafia .cut{position:absolute;inset:-26px 0 0 0;border-radius:0 0 20px 20px;overflow:hidden}.gx-t.mafia img{bottom:0;width:88px;filter:drop-shadow(0 0 12px #e3323f59)}.gx-t:active img{transform:scale(.95)}
.gx-t .tx{position:absolute;inset-inline-start:14px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;max-width:57%}.gx-t b{font-size:15.5px;line-height:1.35;text-shadow:0 1px 3px #0008}.gx-t small{font-size:11.5px;color:#d8cccd;margin-top:3px;line-height:1.5}@media(max-width:350px){.gx-t img,.gx-t.chess img,.gx-t.word img{max-width:43%}.gx-t b{font-size:14px}.gx-t small{font-size:10.5px}.gx-t .tx{inset-inline-start:11px}}
'''
JS = r'''
/* ---------------- games: six tiles; the ludo is the Wakhan app's own one and runs in its own frame over this page ---------------- */
const GMS = [["mafia", "#7d1a24", "#2c1014"], ["court", "#7a5312", "#241a0e"], ["ludo", "#14655f", "#0f2322"], ["chess", "#2c4591", "#121a30"], ["quiz", "#176b41", "#0f2418"], ["word", "#80286b", "#28111f"]];
let LUDO = null, LRES = null, LORG = null, PLAY = null;
const GV = k => (ME && ME.gv && ME.gv[k]) || "0", gimg = f => "/wk/gs/ui/" + GV("ui") + "/" + f + ".webp";
async function gfetch(path, body) {      /* like api(), but the group pages kept in memory stay (a game asks often) */
  const ask = init => fetch(path, {method: body ? "POST" : "GET", headers: {"X-Init-Data": init, "Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined});
  let r = await ask(TOK ? "wks:" + TOK : INIT); if (r.status === 401 && !TOK && UID0) { const t = LS.get("wk_tok_" + UID0); if (t) { r = await ask("wks:" + t); if (r.status !== 401) TOK = t; } }
  if (r.status === 401) throw new Error("auth"); if (r.status >= 500) throw new Error("server"); return r.json();
}
function renderGames() {
  $("ttl").textContent = T("games"); $("sub").textContent = ""; paintGames(); if (GV("ludo") !== "0" && !LUDO) gfetch("/wk/api/s/lg/home").then(h => { LRES = h && h.resume || null; paintGames(); }).catch(() => {});
}
function paintGames() {
  if (curTab() !== "games") return; const r = LRES;
  paintTo($("s-games"), (r ? '<div class="gx-run" role="button" onclick="openLudo({m:\'' + h(r.id) + '\'})"><div class="pic" style="background-image:url(/wk/gs/ludo/' + h(GV("ludo")) + '/games-ui/assets/flow/gc_ludo.jpg)"></div><div class="sh"></div><div class="tx"><b>' + h(T(r.status === "waiting" ? "gm_wait" : "gm_run")) + '</b><p>' + h(T("gm_ludo")) + " · " + h(T("gm_n", {n: r.count})) + '</p><span class="go">' + h(T("gm_go")) + '</span></div></div>' : "") +
    '<div class="gx-g">' + GMS.map(([k, a, b]) => '<div class="gx-t ' + k + '" role="button" style="--a:' + a + ";--b2:" + b + '" onclick="openGame(\'' + k + '\')">' + (k === "mafia" ? '<div class="cut">' : "") + '<img src="' + gimg("logo_" + k) + '" alt="">' + (k === "mafia" ? "</div>" : "") + '<div class="tx"><b>' + h(T("gm_" + k)) + "</b><small>" + h(T("gp_" + k)) + "</small></div></div>").join("") + '</div><div class="card"><div class="row" role="button" onclick="openGame(\'voice\')"><div class="ic">' + I("headset") + '</div><div class="lbl">' + h(T("gm_voice")) + "<small>" + h(T("gp_voice")) + "</small></div></div></div>");
}
function openGame(k) { if (k === "ludo" && GV("ludo") !== "0") return openLudo(); haptic(); location.href = "/wk/?old=1&p=arena&g=" + k + location.hash; }
async function openLudo(o) {
  o = o || {}; haptic(); if (LUDO && LUDO.busy) return;
  if (!LUDO) {
    LUDO = {busy: 1}; const base = "/wk/gs/ludo/" + GV("ludo") + "/";
    try {
      const m = await import(base + "host.js"); let at = "x";
      const A = m.installGames({request: gfetch, fetchBinary: u => fetch(u), origin: location.origin, assetOrigin: new URL(base, location.origin).href, getUid: () => ME.uid, getRoute: () => at, navigate: r => { at = r; },
        linkUrl: t => "https://t.me/" + ME.bot + "?startapp=ludo_" + t, onHomeData: x => { LRES = x && x.resume || null; paintGames(); },
        share: async (text, url) => { const u = "https://t.me/share/url?url=" + encodeURIComponent(url) + "&text=" + encodeURIComponent(text); try { TG.openTelegramLink(u); } catch (e) { open(u, "_blank"); } return "shared"; }});
      const w = new MutationObserver(() => ludoSeen(document.body.classList.contains("wk-games-open"))); w.observe(document.body, {attributes: true, attributeFilter: ["class"]}); LUDO = {api: A, w, on: false};
    } catch (e) { LUDO = null; toast(T("err")); return; }
  }
  const A = LUDO.api, w = {origin: LORG}; if (o.t) A.joinLink(o.t); else if (o.m) A.openMatch(o.m, {join: !!o.join, origin: LORG}); else A.open("ludo", w);
}
const ludoBack = () => { if (LUDO && LUDO.api) LUDO.api.hide(); };
function ludoSeen(on) {      /* the frame came or went: Telegram's own back button, swipe to close, and nothing keeps running without a room */
  if (!LUDO || LUDO.on === on) return; LUDO.on = on;
  try { on ? TG.disableVerticalSwipes() : TG.enableVerticalSwipes(); } catch (e) {} tgBack(on ? ludoBack : null);
  if (on) return; const s = LUDO.api.snapshot, live = s && ["waiting", "starting", "active"].includes(s.status); LORG = null; if (!live) { LUDO.w.disconnect(); LUDO.api.dispose(); LUDO = null; LRES = null; } renderGames();
}
async function playFrom(q) {      /* opened by a link: an invitation, or the button of a group */
  if (GV("ludo") === "0") return; if (q.t) return openLudo({t: q.t});
  let d = null; try { d = await gfetch("/wk/api/s/lg/group?cid=" + q.g); } catch (e) {} if (!d || !d.ok) { toast(T("gm_nogroup")); return openLudo(); }
  LORG = d.origin; openLudo(d.room ? {m: d.room, join: !d.inside} : {});
}
'''
s = open(os.path.join(S, "mini.html"), encoding="utf-8").read()
a = s.index("function renderGames() {"); b = s.index("function startParam() {")
old_games = s[a:b]
edit("mini.html", [
    ("</style>", CSS + "</style>") if s.count("</style>") == 1 else (s[s.index("/* ---- half-page sheet ---- */"):s.index("/* ---- half-page sheet ---- */") + 31], CSS + "/* ---- half-page sheet ---- */"),
    (old_games, JS),
    ("  if (sp && !p) { location.replace(\"/wk/?old=1", "  const lu = /^ludo_([A-Za-z0-9_-]{16,60})$/.exec(sp), lg = /^ludog_m(\\d{5,20})$/.exec(sp); if (!p && (lu || lg)) { PLAY = lu ? {t: lu[1]} : {g: \"-\" + lg[1]}; return \"games\"; }\n  if (sp && !p) { location.replace(\"/wk/?old=1"),
    ("q.get(\"p\") === \"me\" ? \"me\" : \"home\";", "q.get(\"p\") === \"me\" ? \"me\" : q.get(\"p\") === \"games\" || q.get(\"p\") === \"arena\" ? \"games\" : \"home\";"),
    ("if (st === \"pc\" && PSTART) openRoom(PSTART); }", "if (st === \"pc\" && PSTART) openRoom(PSTART); if (PLAY) { const q = PLAY; PLAY = null; playFrom(q); } }"),
    ("if (old && old.v === 26 && old.me", "if (old && old.v === MEV && old.me"), ("async function loadMe() {\n", "const MEV = 27;      /* the shape of the saved first screen: a newer page never draws an older one */\nasync function loadMe() {\n"),
])
FA = {"gm_mafia": "مافیا", "gm_court": "فیسکوت", "gm_ludo": "لدو", "gm_chess": "شطرنج", "gm_quiz": "مسابقه", "gm_word": "کلمه‌یابی", "gm_voice": "اتاق صوتی گروپ", "gp_voice": "تا 8 نفر با صدا، داخل همین برنامه", "gp_mafia": "4 تا 15 نفر", "gp_court": "4 نفر", "gp_ludo": "2 تا 4 نفر", "gp_chess": "2 نفر", "gp_quiz": "10 سوال", "gp_word": "6 فرصت",
      "gm_run": "بازی‌ات ادامه دارد", "gm_wait": "بازی‌ات منتظر است", "gm_go": "برگرد به بازی", "gm_n": "{n} نفر", "gm_nogroup": "تو در آن گروپ عضو نیستی"}
PS = {"gm_mafia": "مافیا", "gm_court": "فیس‌کوټ", "gm_ludo": "لوډو", "gm_chess": "شطرنج", "gm_quiz": "سیالي", "gm_word": "کلمې", "gm_voice": "د ګروپ غږیزه خونه", "gp_voice": "تر 8 کسانو پورې په غږ، په همدې پروګرام کې", "gp_mafia": "4 تر 15 کسان", "gp_court": "4 کسان", "gp_ludo": "2 تر 4 کسان", "gp_chess": "2 کسان", "gp_quiz": "10 پوښتنې", "gp_word": "6 چانسونه",
      "gm_run": "ستاسو لوبه روانه ده", "gm_wait": "ستاسو لوبه په تمه ده", "gm_go": "لوبې ته ستنېدل", "gm_n": "{n} کسان", "gm_nogroup": "تاسو په هغه ګروپ کې غړی نه یاست"}
EN = {"gm_mafia": "Mafia", "gm_court": "Hokm", "gm_ludo": "Ludo", "gm_chess": "Chess", "gm_quiz": "Quiz", "gm_word": "Word hunt", "gm_voice": "Group voice room", "gp_voice": "Up to 8 people, inside this app", "gp_mafia": "4–15 players", "gp_court": "4 players", "gp_ludo": "2–4 players", "gp_chess": "2 players", "gp_quiz": "10 questions", "gp_word": "6 tries",
      "gm_run": "Your game is running", "gm_wait": "Your game is waiting", "gm_go": "Back to the game", "gm_n": "{n} players", "gm_nogroup": "You are not a member of that group"}
row = lambda d: ", ".join('"%s": "%s"' % x for x in d.items()) + ", "
q = open(os.path.join(D, "mini.html"), encoding="utf-8").read(); assert q.count("{v: 26, me: ME}") == 3; q = q.replace("{v: 26, me: ME}", "{v: MEV, me: ME}"); assert "v: 26" not in q and "=== 26" not in q; open(os.path.join(D, "mini.html"), "w", encoding="utf-8").write(q)
edit("wmini.py", [
    ("MINI_REV = 26", "MINI_REV = 27"), ('"open_games": "باز کردن بازی‌ها", ', '"open_games": "باز کردن بازی‌ها", ' + row(FA)),
    ('"bot": (P.APP.get("ME") or {}).get("username", ""),', '"bot": (P.APP.get("ME") or {}).get("username", ""), "gv": GAMES_V,'),
    ('    return bool(sp) and not q.get("p") and not re.fullmatch(r"gm?\\d+|p[0-9a-f]{12}", sp)', '    return bool(sp) and not q.get("p") and not re.fullmatch(r"gm?\\d+|p[0-9a-f]{12}|ludo_[A-Za-z0-9_-]{16,60}|ludog_m\\d{5,20}", sp)'),
    ('    if q.get("p") == "arena":\n        return True\n', ''), ("the old page keeps what only it can do: games, calls and", "the old page keeps what only it can do: calls and"),
    ("def install(app, wglobals):\n", "GAMES_V = {}      # version of every games folder that is in place; the page only offers what is here\n\n\ndef _games(app):\n    \"\"\"the games of rev 27; a fault in them must never stop the panel\"\"\"\n    W.update(_mini_user=_user, _mini_pic=_user_pic, _mini_lang=_pref_lang, _mini_cov=covered)\n    try:\n        import wludo\n        wludo.install(app, W)\n        GAMES_V.update(ludo=wludo.version(\"ludo\"), ui=wludo.version(\"ui\"))\n        B.log.info(\"games ready: %s\", \" \".join(\"%s=%s\" % x for x in sorted(GAMES_V.items())))\n    except Exception as e:\n        GAMES_V.clear()\n        _log(\"games: %s %s\" % (type(e).__name__, str(e)[:120]))\n\n\ndef install(app, wglobals):\n"),
    ('    app.router.add_get("/wk/api/s/me", api_me)\n', '    app.router.add_get("/wk/api/s/me", api_me)\n    _games(app)\n'),
])
assert set(PS) == set(EN) == set(FA) and not any("|" in v for d in (PS, EN) for v in d.values())
edit("wmini_tr.py", [('\n_UI = """\n', '\n_UI = """\n' + "".join("%s|%s|%s\n" % (k, PS[k], EN[k]) for k in FA))])
sys.path.insert(0, D); import importlib; T = importlib.import_module("wmini_tr"); assert all(T.UI["ps"].get(x) == PS[x] and T.UI["en"].get(x) == EN[x] for x in FA), "translations"; print("PATCH27_OK")
