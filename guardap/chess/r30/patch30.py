"""rev 29 -> rev 30: our own chess in the red page, in the same frame as the mafia and the card game.  usage: patch30.py SRCDIR DSTDIR"""
import os, sys
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs):
    s = open(os.path.join(S, f), encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, a[:110], s.count(a)); s = s.replace(a, b)
    open(os.path.join(D, f), 'w', encoding='utf-8').write(s)
edit('mini.html', [
    ('/* -- mafia and fiskot: our own pages in a frame over this one.', '/* -- mafia, fiskot and chess: our own pages in a frame over this one.'),
    ('let MAF = null, MRES = null, FRES = null;\nconst openFisk = start => openMafia(start, "fisk");\n', 'let MAF = null, MRES = null, FRES = null, CRES = null;\nconst openFisk = start => openMafia(start, "fisk"), openChess = start => openMafia(start, "chess");\n'),
    ('h(T(k === "fisk" ? "gm_court" : "gm_mafia"))', 'h(T(k === "fisk" ? "gm_court" : "gm_" + k))'),
    ('FRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n', 'FRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n  if (GV("chess") !== "0" && !MAF) gfetch("/wk/api/s/ch/rooms").then(d => { const m = d && d.mine; CRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n'),
    ('const r = LRES, m = MRES, f = FRES;', 'const r = LRES, m = MRES, f = FRES, c = CRES;'),
    ("    (r ? runCard(\"lud\",", "    (c ? runCard(\"maf\", \"openChess({c:'\" + c.code + \"'})\", gimg(\"run_chess\"), T(c.started ? \"gm_crun\" : \"gm_cwait\"), ppl((c.n || 0) + (c.w || 0) || 1)) : \"\") +\n    (r ? runCard(\"lud\","),
    ('if (k === "court" && GV("fisk") !== "0") return openFisk(); haptic();', 'if (k === "court" && GV("fisk") !== "0") return openFisk(); if (k === "chess" && GV("chess") !== "0") return openChess(); haptic();'),
    ('if (q.fisk) { if (GV("fisk") !== "0") openFisk(q.fisk); return; }\n', 'if (q.fisk) { if (GV("fisk") !== "0") openFisk(q.fisk); return; } if (q.chess) { if (GV("chess") !== "0") openChess(q.chess); return; }\n'),
    ('  if (sp && !p) { location.replace("/wk/?old=1', '  const cs = /^chess(?:_([A-HJ-KM-NP-Z2-9]{6})|g_m(\\d{5,20}))$/.exec(sp); if (!p && cs) { PLAY = {chess: cs[1] ? {c: cs[1]} : {g: -Number(cs[2])}}; return "games"; }\n  if (sp && !p) { location.replace("/wk/?old=1'),
])
FA = {"gm_crun": "بازی شطرنج جریان دارد", "gm_cwait": "میز شطرنج منتظر است"}
PS = {"gm_crun": "د شطرنج لوبه روانه ده", "gm_cwait": "د شطرنج مېز په تمه دی"}
EN = {"gm_crun": "A chess game is running", "gm_cwait": "The chess table is waiting"}
edit('wmini.py', [
    ('MINI_REV = 29', 'MINI_REV = 30'), ('for k in ("ludo", "mafia", "fisk"):', 'for k in ("ludo", "mafia", "fisk", "chess"):'),
    (r'|fiskg_m\d{5,20}", sp)', r'|fiskg_m\d{5,20}|chess_[A-HJ-KM-NP-Z2-9]{6}|chessg_m\d{5,20}", sp)'),
    ('"gm_frun": ', ', '.join('"%s": "%s"' % x for x in FA.items()) + ', "gm_frun": '),
])
edit('wmini_tr.py', [('gm_frun|', ''.join('%s|%s|%s\n' % (k, PS[k], EN[k]) for k in FA) + 'gm_frun|')])
sys.path.insert(0, D); sys.dont_write_bytecode = True; import wmini_tr as T; assert all(T.UI['ps'].get(k) == PS[k] and T.UI['en'].get(k) == EN[k] for k in FA)
print('PATCH30_OK')
