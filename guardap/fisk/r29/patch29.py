"""rev 28 -> rev 29: our card game (fiskot) in the red page, in the same kind of frame as the mafia.  usage: patch29.py SRCDIR DSTDIR"""
import os, sys
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs):
    s = open(os.path.join(S, f), encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, a[:110], s.count(a)); s = s.replace(a, b)
    open(os.path.join(D, f), 'w', encoding='utf-8').write(s)
edit('mini.html', [
    ('/* -- mafia: our own page in a frame over this one.', '/* -- mafia and fiskot: our own pages in a frame over this one.'),
    ('let MAF = null, MRES = null;\nfunction openMafia(start) {', 'let MAF = null, MRES = null, FRES = null;\nconst openFisk = start => openMafia(start, "fisk");\nfunction openMafia(start, k = "mafia") {'),
    ('<iframe title="\' + h(T("gm_mafia")) + \'" allow="microphone; autoplay" src="/wk/gs/mafia/\' + h(GV("mafia")) + \'/index.html"></iframe>\'', '<iframe title="\' + h(T(k === "fisk" ? "gm_court" : "gm_mafia")) + \'" allow="microphone; autoplay" src="/wk/gs/\' + k + \'/\' + h(GV(k)) + \'/index.html"></iframe>\''),
    ('MRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n', 'MRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n  if (GV("fisk") !== "0" && !MAF) gfetch("/wk/api/s/fk/rooms").then(d => { const m = d && d.mine; FRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n'),
    ('const r = LRES, m = MRES;', 'const r = LRES, m = MRES, f = FRES;'),
    ("    (r ? runCard(\"lud\",", "    (f ? runCard(\"maf\", \"openFisk({c:'\" + f.code + \"'})\", gimg(\"run_fisk\"), T(f.started ? \"gm_frun\" : \"gm_fwait\"), ppl((f.n || 0) + (f.w || 0) || 1)) : \"\") +\n    (r ? runCard(\"lud\","),
    ('if (k === "mafia" && GV("mafia") !== "0") return openMafia(); haptic();', 'if (k === "mafia" && GV("mafia") !== "0") return openMafia(); if (k === "court" && GV("fisk") !== "0") return openFisk(); haptic();'),
    ('  if (q.mafia) { if (GV("mafia") !== "0") openMafia(q.mafia); return; }\n', '  if (q.mafia) { if (GV("mafia") !== "0") openMafia(q.mafia); return; } if (q.fisk) { if (GV("fisk") !== "0") openFisk(q.fisk); return; }\n'),
    ('  if (sp && !p) { location.replace("/wk/?old=1', '  const fk = /^fisk(?:_([A-HJ-KM-NP-Z2-9]{6})|g_m(\\d{5,20}))$/.exec(sp); if (!p && fk) { PLAY = {fisk: fk[1] ? {c: fk[1]} : {g: -Number(fk[2])}}; return "games"; }\n  if (sp && !p) { location.replace("/wk/?old=1'),
])
FA = {"gm_frun": "بازی فیسکوت جریان دارد", "gm_fwait": "میز فیسکوت منتظر است"}
PS = {"gm_frun": "د فیسکوټ لوبه روانه ده", "gm_fwait": "د فیسکوټ مېز په تمه دی"}
EN = {"gm_frun": "Fiskot is running", "gm_fwait": "The fiskot table is waiting"}
edit('wmini.py', [
    ('MINI_REV = 28', 'MINI_REV = 29'), ('for k in ("ludo", "mafia"):', 'for k in ("ludo", "mafia", "fisk"):'),
    (r'|mafiag_m\d{5,20}", sp)', r'|mafiag_m\d{5,20}|fisk_[A-HJ-KM-NP-Z2-9]{6}|fiskg_m\d{5,20}", sp)'),
    ('"gm_mrun": ', ', '.join('"%s": "%s"' % x for x in FA.items()) + ', "gm_mrun": '),
])
edit('wmini_tr.py', [('gm_court|فیس‌کوټ|Hokm\n', 'gm_court|فیسکوټ|Fiskot\n'), ('gm_mrun|', ''.join('%s|%s|%s\n' % (k, PS[k], EN[k]) for k in FA) + 'gm_mrun|')])
sys.path.insert(0, D); sys.dont_write_bytecode = True; import wmini_tr as T; assert all(T.UI['ps'].get(k) == PS[k] and T.UI['en'].get(k) == EN[k] for k in FA)
print('PATCH29_OK')
