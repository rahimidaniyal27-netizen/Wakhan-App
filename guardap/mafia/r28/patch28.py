"""rev 27 -> rev 28: our mafia game in the red page (frame, links, running card), every game started for itself.  usage: patch28.py SRCDIR DSTDIR"""
import sys, os
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs):
    s = open(os.path.join(S, f), encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b)
    open(os.path.join(D, f), "w", encoding="utf-8").write(s)
CSS = r'''.gx-run.maf .pic,[dir=ltr] .gx-run.maf .pic{background-size:auto 142%;background-position:0 30%}[dir=ltr] .gx-run.maf .pic{transform:scaleX(-1)}
/* a game of our own in a frame: exactly over the visible part of the page (sizes in frameFit), black until it has drawn itself */
.gfr{position:fixed;left:0;right:0;top:0;height:100%;z-index:950;overflow:hidden;background:#000;opacity:0;transition:opacity .18s ease-out}.gfr.on{opacity:1}
.gfr iframe{position:absolute;inset:0;width:100%;height:100%;border:0;pointer-events:none}.gfr.on iframe{pointer-events:auto}
.gfr s{position:absolute;visibility:hidden;padding-top:calc(max(env(safe-area-inset-top,0px),var(--tg-safe-area-inset-top,0px)) + var(--tg-content-safe-area-inset-top,0px));padding-bottom:calc(max(env(safe-area-inset-bottom,0px),var(--tg-safe-area-inset-bottom,0px)) + var(--tg-content-safe-area-inset-bottom,0px))}
.gfr u{position:absolute;left:50%;top:50%;width:34px;height:34px;margin:-17px;border-radius:50%;border:3px solid #ffffff24;border-top-color:var(--red);animation:gfr .8s linear infinite}.gfr.ok u{display:none}@keyframes gfr{to{transform:rotate(1turn)}}
'''
JS = r'''/* -- mafia: our own page in a frame over this one. All it knows of us is window.mafiaHost: who I am, the way to the server, Telegram's back button, sharing,
      the safe edges. The frame always covers exactly what can be seen, so a field at its lower end sits on the keyboard -- */
let MAF = null, MRES = null;
function openMafia(start) {
  if (MAF || LUDO && (LUDO.busy || LUDO.on)) return; haptic(); if (LUDO) { LUDO.w.disconnect(); LUDO.api.dispose(); LUDO = null; }      /* a ludo that waits in the background: one game at a time */
  const box = document.createElement("div"), M = MAF = {box, back: null, ok: false, on: false, full: false, end: false, kb: false, foc: 0, y: scrollY, stop: new AbortController()};
  box.className = "gfr"; box.innerHTML = '<u></u><s></s><iframe title="' + h(T("gm_mafia")) + '" allow="microphone; autoplay" src="/wk/gs/mafia/' + h(GV("mafia")) + '/index.html"></iframe>'; M.f = box.querySelector("iframe");
  const edge = k => parseFloat(getComputedStyle(box.querySelector("s"))[k]) || 0;
  window.mafiaHost = {
    v: 1, full: true, me: {uid: ME.uid, name: ME.name, pic: ME.pic}, lang: LANG, bot: ME.bot, start: start || {},
    request: (path, body) => gfetch(path, body, body ? undefined : M.stop.signal),      /* a question that still waits ends with the frame; what was sent stays sent */
    ready() { M.ok = true; clearTimeout(M.lost); box.classList.add("ok"); frameHear(M); frameShow(M); }, close() { frameClose(M); }, back(f) { M.back = typeof f === "function" ? f : null; },
    share(text, url) { const u = "https://t.me/share/url?url=" + encodeURIComponent(url) + "&text=" + encodeURIComponent(text); try { TG.openTelegramLink(u); } catch (e) { open(u, "_blank"); } },
    haptic(k) { try { const H = TG.HapticFeedback; if (/^(success|warning|error)$/.test(k)) H.notificationOccurred(k); else if (k === "select") H.selectionChanged(); else H.impactOccurred(k || "light"); } catch (e) {} },
    safe: {get top() { return TG && TG.isFullscreen ? edge("paddingTop") : 0; }, get bottom() { return M.kb ? 0 : edge("paddingBottom"); }}      /* asked when needed: above only in full screen (else Telegram's bar is there), below not while the keyboard is open */
  };
  M.fit = () => frameFit(M); M.soon = () => { for (const t of [0, 60, 160, 320, 380, 520, 820, 1300]) setTimeout(M.fit, t); }; const V = window.visualViewport;
  M.hooks = [[window, "resize", M.fit], [window, "orientationchange", M.soon], ...(V ? [[V, "resize", M.fit], [V, "scroll", M.fit]] : [])];
  M.hooks.forEach(e => e[0].addEventListener(e[1], e[2])); try { TG.onEvent("viewportChanged", M.fit); } catch (e) {}
  const lost = () => { frameClose(M); toast(T("err")); };      /* the page never said that it is there: no black screen without a way out */
  M.f.onload = () => { frameHear(M); if (!M.ok) { clearTimeout(M.lost); M.lost = setTimeout(lost, 12000); } }; M.lost = setTimeout(lost, 45000);
  document.body.append(box); frameFit(M); M.late = setTimeout(() => frameShow(M), 1500);
  try { TG.disableVerticalSwipes(); } catch (e) {} tgBack(() => { if (M.back && M.ok) try { return M.back(); } catch (e) {} frameClose(M); });
}
function frameHear(M) { let d = null; try { d = M.f.contentDocument; } catch (e) {} if (!d || d === M.doc) return; M.doc = d; for (const k of ["focusin", "focusout"]) d.addEventListener(k, () => { M.foc = Date.now(); M.soon(); }); }
function frameShow(M) { if (M.on || M.end) return; M.on = true; clearTimeout(M.late); frameFit(M); M.box.classList.add("on"); setTimeout(() => { if (!M.end) { M.full = true; document.documentElement.classList.add("inr"); frameFit(M); } }, 200); }      /* now nothing is left behind it that could scroll */
function frameFit(M) {
  const v = window.visualViewport; if (M.end || v && v.scale > 1.02) return; let H = seenH(); const F = Math.max(FULL[innerWidth] || 0, H), s = M.box.style, ago = Date.now() - M.foc;
  const typing = inField() || M.kb && ago < 400;      /* from the field to a button and back: the keyboard stays, so nothing jumps */
  if (typing && (M.kb || ago > 350) && F - H < 120 && TG && TG.viewportHeight > 90 && F - TG.viewportHeight > 120) H = TG.viewportHeight;      /* only Telegram knows about the keyboard */
  M.kb = typing && F - H > 120; const top = (v ? Math.max(0, Math.round(v.offsetTop)) : 0) + "px", high = H + "px"; if (s.top !== top) s.top = top; if (s.height !== high) s.height = high; if (M.full && scrollY) scrollTo(0, 0);
}
function frameClose(M) {
  if (M.end) return; M.end = true; clearTimeout(M.late); clearTimeout(M.lost); M.stop.abort(); M.hooks.forEach(e => e[0].removeEventListener(e[1], e[2])); try { TG.offEvent("viewportChanged", M.fit); } catch (e) {}
  try { M.f.contentDocument.activeElement.blur(); } catch (e) {} try { TG.enableVerticalSwipes(); } catch (e) {} tgBack(null);
  document.documentElement.classList.remove("inr"); scrollTo(0, M.y); M.box.classList.remove("on");
  setTimeout(() => { M.box.remove(); delete window.mafiaHost; MAF = null; if (curTab() === "games") renderGames(); }, 180);      /* with the frame go its microphone and its sound */
}
'''
LUDO_CARD = '''(r ? '<div class="gx-run" role="button" onclick="openLudo({m:\\'' + h(r.id) + '\\'})"><div class="pic" style="background-image:url(/wk/gs/ludo/' + h(GV("ludo")) + '/games-ui/assets/flow/gc_ludo.jpg)"></div><div class="sh"></div><div class="tx"><b>' + h(T(r.status === "waiting" ? "gm_wait" : "gm_run")) + '</b><p>' + h(T("gm_ludo")) + " · " + h(T("gm_n", {n: r.count})) + '</p><span class="go">' + h(T("gm_go")) + '</span></div></div>' : "")'''
edit("mini.html", [
    (".gx-g{display:grid;", CSS + ".gx-g{display:grid;"),
    ("a game asks often) */\n  const ask = init => fetch(path, {method: body ? \"POST\" : \"GET\", headers: {\"X-Init-Data\": init, \"Content-Type\": \"application/json\"}, body: body ? JSON.stringify(body) : undefined});",
     "a game asks often) */\n  const ask = init => fetch(path, {method: body ? \"POST\" : \"GET\", headers: {\"X-Init-Data\": init, \"Content-Type\": \"application/json\"}, body: body ? JSON.stringify(body) : undefined, signal: stop});"),
    ("async function gfetch(path, body) {", "async function gfetch(path, body, stop) {"),
    ("six tiles; the ludo is the Wakhan app's own one and runs in its own frame over this page", "six tiles; the ludo is the Wakhan app's own one, the mafia our own: each runs in its own frame over this page"),
    # the running games on top: one card for each
    ("LRES = h && h.resume || null; paintGames(); }).catch(() => {});\n}\n", "LRES = h && h.resume || null; paintGames(); }).catch(() => {});\n"
     "  if (GV(\"mafia\") !== \"0\" && !MAF) gfetch(\"/wk/api/s/mf/rooms\").then(d => { const m = d && d.mine; MRES = m && m.phase !== \"over\" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n}\n"
     "const ppl = n => { const t = T(\"gm_n\", {n: n}); return LANG === \"en\" && n === 1 ? t.replace(\"players\", \"player\") : t; };\n"
     "const runCard = (k, tap, pic, title, sub) => '<div class=\"gx-run ' + k + '\" role=\"button\" onclick=\"' + tap + '\"><div class=\"pic\" style=\"background-image:url(' + pic + ')\"></div><div class=\"sh\"></div><div class=\"tx\"><b>' + h(title) + '</b><p>' + h(sub) + '</p><span class=\"go\">' + h(T(\"gm_go\")) + '</span></div></div>';\n"),
    ("const r = LRES;\n", "const r = LRES, m = MRES;\n"),
    (LUDO_CARD, '''(m ? runCard("maf", "openMafia({c:'" + m.code + "'})", gimg("run_mafia"), T(m.started ? "gm_mrun" : "gm_mwait"), ppl((m.n || 0) + (m.w || 0) || 1)) : "") +
    (r ? runCard("lud", "openLudo({m:'" + h(r.id) + "'})", "/wk/gs/ludo/" + h(GV("ludo")) + "/games-ui/assets/flow/gc_ludo.jpg", T(r.status === "waiting" ? "gm_wait" : "gm_run"), T("gm_ludo") + " · " + ppl(r.count)) : "")'''),
    ("function openGame(k) { if (k === \"ludo\" && GV(\"ludo\") !== \"0\") return openLudo();", "function openGame(k) { if (k === \"ludo\" && GV(\"ludo\") !== \"0\") return openLudo(); if (k === \"mafia\" && GV(\"mafia\") !== \"0\") return openMafia();"),
    ("  o = o || {}; haptic(); if (LUDO && LUDO.busy) return;\n", "  o = o || {}; if (MAF) return; haptic(); if (LUDO && LUDO.busy) return;\n"),
    ("async function playFrom(q) {      /* opened by a link: an invitation, or the button of a group */\n", JS + "async function playFrom(q) {      /* opened by a link: an invitation, or the button of a group */\n  if (q.mafia) { if (GV(\"mafia\") !== \"0\") openMafia(q.mafia); return; }\n"),
    ("  if (sp && !p) { location.replace(\"/wk/?old=1", "  const mf = /^mafia(?:_([A-HJ-KM-NP-Z2-9]{6})|g_m(\\d{5,20}))$/.exec(sp); if (!p && mf) { PLAY = {mafia: mf[1] ? {c: mf[1]} : {g: -Number(mf[2])}}; return \"games\"; }\n  if (sp && !p) { location.replace(\"/wk/?old=1"),
    ("const MEV = 27;", "const MEV = 28;"),
    # a field inside a game's frame is a field too: the keyboard is not taken for a smaller page
    ("const inField = () => { const a = document.activeElement; return", "const inField = () => { let a = document.activeElement; if (a && a.tagName === \"IFRAME\") try { a = a.contentDocument.activeElement; } catch (e) {} return"),
    ("document.addEventListener(\"keydown\", e => { if (e.key === \"Escape\") closeSheet(); });", "document.addEventListener(\"keydown\", e => { if (e.key === \"Escape\" && !MAF) closeSheet(); });"),
])
FA = {"gm_mrun": "بازی مافیا جریان دارد", "gm_mwait": "بازی مافیا منتظر است"}
PS = {"gm_mrun": "د مافیا لوبه روانه ده", "gm_mwait": "د مافیا لوبه په تمه ده"}
EN = {"gm_mrun": "Mafia is running", "gm_mwait": "Mafia is waiting"}
edit("wmini.py", [
    ('    now, v = time.time(), _UPIC.get(uid)\n    if not v or v[0] < now:                       # (good until, picture); no picture or an error: asked again after 10 minutes\n        img = b""\n        try:\n            ph = await asyncio.wait_for(_bot().get_user_profile_photos(uid, limit=1), 8)      # the page never waits long for a picture\n            if ph.photos:\n                sizes, buf = ph.photos[0], io.BytesIO()\n                await asyncio.wait_for(_bot().download(next((z for z in sizes if (getattr(z, "width", 0) or 0) >= 160), sizes[-1]).file_id, destination=buf), 10)\n                img = buf.getvalue()\n        except Exception as e:\n            _log("picture: %s" % type(e).__name__)\n            img = v[1] if v else b""\n        if len(_UPIC) > 800:\n            _UPIC.clear()\n        v = _UPIC[uid] = (now + (21600 if img else 600), img)\n', '    v = _UPIC.get(uid)\n    if not v or v[0] < time.time():               # many phones ask for the same person at once (a table fills up): Telegram is asked once\n        job = _UPIC_JOB.get(uid)\n        if not job:\n            job = _UPIC_JOB[uid] = asyncio.ensure_future(_pic_fetch(uid))\n            job.add_done_callback(lambda _: _UPIC_JOB.pop(uid, None))\n        try:                                      # one phone goes away: the others still get it. Telegram hangs: the letter stays for now\n            v = await asyncio.wait_for(asyncio.shield(job), 10)\n        except asyncio.TimeoutError:\n            v = v or (0, b"")\n'),
    ("_UPIC = {}\n", '_UPIC = {}\n_UPIC_JOB = {}\n_UPIC_GATE = []\n\n\nasync def _pic_fetch(uid):\n    """asks Telegram for one picture; four at a time, so the guard keeps its connections. (good until, picture); no picture or an error: asked again after 10 minutes"""\n    import io\n    if not _UPIC_GATE:\n        _UPIC_GATE.append(asyncio.Semaphore(4))\n    v, img = _UPIC.get(uid), b""\n    async with _UPIC_GATE[0]:\n        try:\n            ph = await asyncio.wait_for(_bot().get_user_profile_photos(uid, limit=1), 8)      # the page never waits long for a picture\n            if ph.photos:\n                sizes, buf = ph.photos[0], io.BytesIO()\n                await asyncio.wait_for(_bot().download(next((z for z in sizes if (getattr(z, "width", 0) or 0) >= 160), sizes[-1]).file_id, destination=buf), 10)\n                img = buf.getvalue()\n        except Exception as e:\n            _log("picture: %s" % type(e).__name__)\n            img = v[1] if v else b""\n    if len(_UPIC) > 800:\n        _UPIC.clear()\n    v = _UPIC[uid] = (time.time() + (21600 if img else 600), img)\n    return v\n'),
    ("made only for that person's own page)\"\"\"\n    import hmac, io\n", "made only for that person's own page)\"\"\"\n    import hmac\n"),
    ("MINI_REV = 27", "MINI_REV = 28"), ("import html\nimport json\n", "import html\nimport importlib\nimport json\n"),
    ('"gp_mafia": "4 تا 15 نفر", ', '"gp_mafia": "4 تا 16 نفر", ' + ", ".join('"%s": "%s"' % x for x in FA.items()) + ", "),
    (r'ludog_m\d{5,20}", sp)', r'ludog_m\d{5,20}|mafia_[A-HJ-KM-NP-Z2-9]{6}|mafiag_m\d{5,20}", sp)'),
    ('''def _games(app):
    """the games of rev 27; a fault in them must never stop the panel"""
    W.update(_mini_user=_user, _mini_pic=_user_pic, _mini_lang=_pref_lang, _mini_cov=covered)
    try:
        import wludo
        wludo.install(app, W)
        GAMES_V.update(ludo=wludo.version("ludo"), ui=wludo.version("ui"))
        B.log.info("games ready: %s", " ".join("%s=%s" % x for x in sorted(GAMES_V.items())))
    except Exception as e:
        GAMES_V.clear()
        _log("games: %s %s" % (type(e).__name__, str(e)[:120]))
''', '''GAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkgames")
GAMES_CT = {"html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json", "svg": "image/svg+xml", "webp": "image/webp",
            "png": "image/png", "jpg": "image/jpeg", "m4a": "audio/mp4", "mp3": "audio/mpeg", "woff2": "font/woff2"}


def _game_version(k):
    """what the file VERSION of a games folder says; "" = the folder is not there"""
    try:
        with open(os.path.join(GAMES_DIR, k, "VERSION")) as f:
            return f.read().strip()[:16]
    except OSError:
        return ""


async def game_file(req):
    """/wk/gs/<folder>/<version>/<file>, for all games: the version is part of the address, so a phone keeps every file until it changes"""
    k = req.match_info["k"]
    root = os.path.join(GAMES_DIR, k)
    p = os.path.normpath(os.path.join(root, req.match_info["p"]))
    ct = GAMES_CT.get(p.rsplit(".", 1)[-1])
    if not ct or not p.startswith(root + os.sep) or not os.path.isfile(p):
        raise web.HTTPNotFound()
    keep = req.match_info["v"] == GAMES_V.get(k)      # a page from before an update still asks with the old version: it gets the file, but not for a month
    return web.FileResponse(p, headers={"Content-Type": ct + ("; charset=utf-8" if ct.startswith(("text/", "application/")) else ""),
                                        "Cache-Control": "public, max-age=2592000, immutable" if keep else "no-store", "X-Content-Type-Options": "nosniff"})


def _games(app):
    """the games, each one for itself: a fault in one of them stops neither the panel nor the other one"""
    W.update(_mini_user=_user, _mini_pic=_user_pic, _mini_lang=_pref_lang, _mini_cov=covered)
    app.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", game_file)

    def fault(k, e):
        GAMES_V.pop(k, None)                          # the page goes the old way then
        _log("games: %s %s %s" % (k, type(e).__name__, str(e)[:120]))

    def apart(k, job):
        async def run(app):
            try:
                await job(app)
            except Exception as e:
                fault(k, e)
        return run
    jobs = (app.on_startup, app.on_shutdown, app.on_cleanup)      # aiohttp stops the whole web server when one of these fails
    for k in ("ludo", "mafia"):
        n = [len(j) for j in jobs]
        try:
            importlib.import_module("w" + k).install(app, W)
            GAMES_V[k] = _game_version(k)
        except Exception as e:
            fault(k, e)
        for j, a in zip(jobs, n):
            for i in range(a, len(j)):
                j[i] = apart(k, j[i])
    GAMES_V["ui"] = _game_version("ui")
    for k in [k for k, v in GAMES_V.items() if not v]:
        del GAMES_V[k]
    B.log.info("games ready: %s", " ".join("%s=%s" % x for x in sorted(GAMES_V.items())))
'''),
])
assert set(PS) == set(EN) == set(FA)
edit("wmini_tr.py", [("gp_mafia|4 تر 15 کسان|4–15 players\n", "gp_mafia|4 تر 16 کسان|4–16 players\n" + "".join("%s|%s|%s\n" % (k, PS[k], EN[k]) for k in FA))])
sys.path.insert(0, D); sys.dont_write_bytecode = True; import importlib; T = importlib.import_module("wmini_tr"); assert all(T.UI["ps"].get(x) == PS[x] and T.UI["en"].get(x) == EN[x] for x in FA), "translations"
print("PATCH28_OK")
