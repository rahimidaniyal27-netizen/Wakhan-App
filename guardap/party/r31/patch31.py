"""rev 30 -> rev 31: our own quiz and word game in the red page, in the same frame as the other games.  usage: patch31.py SRCDIR DSTDIR"""
import os, sys
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs):
    s = open(os.path.join(S, f), encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, a[:110], s.count(a)); s = s.replace(a, b)
    open(os.path.join(D, f), 'w', encoding='utf-8').write(s)
ROOMS = '  if (GV("%s") !== "0" && !MAF) gfetch("/wk/api/s/%s/rooms").then(d => { const m = d && d.mine; %s = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});\n'
CARD = '    (%s ? runCard("maf", "open%s({c:\'" + %s.code + "\'})", gimg("run_%s"), T(%s.started ? "gm_%srun" : "gm_%swait"), ppl((%s.n || 0) + (%s.w || 0) || 1)) : "") +\n'
edit('mini.html', [
    ('/* -- mafia, fiskot and chess: our own pages in a frame over this one.', '/* -- mafia, fiskot, chess, quiz and word game: our own pages in a frame over this one.'),
    ('let MAF = null, MRES = null, FRES = null, CRES = null;\nconst openFisk = start => openMafia(start, "fisk"), openChess = start => openMafia(start, "chess");\n',
     'let MAF = null, MRES = null, FRES = null, CRES = null, QRES = null, WRES = null;\nconst openFisk = start => openMafia(start, "fisk"), openChess = start => openMafia(start, "chess"), openQuiz = start => openMafia(start, "quiz"), openWord = start => openMafia(start, "word");\n'),
    (ROOMS % ('chess', 'ch', 'CRES'), ROOMS % ('chess', 'ch', 'CRES') + ROOMS % ('quiz', 'qz', 'QRES') + ROOMS % ('word', 'wd', 'WRES')),
    ('const r = LRES, m = MRES, f = FRES, c = CRES;', 'const r = LRES, m = MRES, f = FRES, c = CRES, qz = QRES, wd = WRES;'),
    ("    (r ? runCard(\"lud\",", CARD % ('qz', 'Quiz', 'qz', 'quiz', 'qz', 'q', 'q', 'qz', 'qz') + CARD % ('wd', 'Word', 'wd', 'word', 'wd', 'w', 'w', 'wd', 'wd') + "    (r ? runCard(\"lud\","),
    ('if (k === "chess" && GV("chess") !== "0") return openChess(); haptic();', 'if (k === "chess" && GV("chess") !== "0") return openChess(); if (k === "quiz" && GV("quiz") !== "0") return openQuiz(); if (k === "word" && GV("word") !== "0") return openWord(); haptic();'),
    ('if (q.chess) { if (GV("chess") !== "0") openChess(q.chess); return; }\n', 'if (q.chess) { if (GV("chess") !== "0") openChess(q.chess); return; } if (q.quiz) { if (GV("quiz") !== "0") openQuiz(q.quiz); return; } if (q.word) { if (GV("word") !== "0") openWord(q.word); return; }\n'),
    ('  if (sp && !p) { location.replace("/wk/?old=1', '  const pw = /^(quiz|word)(?:_([A-HJ-KM-NP-Z2-9]{6})|g_m(\\d{5,20}))$/.exec(sp); if (!p && pw) { PLAY = {[pw[1]]: pw[2] ? {c: pw[2]} : {g: -Number(pw[3])}}; return "games"; }\n  if (sp && !p) { location.replace("/wk/?old=1'),
])
FA = {"gm_qrun": "مسابقه جریان دارد", "gm_qwait": "میز مسابقه منتظر است", "gm_wrun": "بازی کلمه‌یابی جریان دارد", "gm_wwait": "میز کلمه‌یابی منتظر است"}
PS = {"gm_qrun": "سیالي روانه ده", "gm_qwait": "د سیالۍ مېز په تمه دی", "gm_wrun": "د کلمې لوبه روانه ده", "gm_wwait": "د کلمې مېز په تمه دی"}
EN = {"gm_qrun": "A quiz is running", "gm_qwait": "The quiz table is waiting", "gm_wrun": "A word game is running", "gm_wwait": "The word table is waiting"}
edit('wmini.py', [
    ('MINI_REV = 30', 'MINI_REV = 31'), ('for k in ("ludo", "mafia", "fisk", "chess"):', 'for k in ("ludo", "mafia", "fisk", "chess", "quiz", "word"):'),
    (r'|chess_[A-HJ-KM-NP-Z2-9]{6}|chessg_m\d{5,20}", sp)', r'|chess_[A-HJ-KM-NP-Z2-9]{6}|chessg_m\d{5,20}|(?:quiz|word)_[A-HJ-KM-NP-Z2-9]{6}|(?:quiz|word)g_m\d{5,20}", sp)'),
    ('"gm_crun": ', ', '.join('"%s": "%s"' % x for x in FA.items()) + ', "gm_crun": '),
    ('"gp_quiz": "10 سوال", "gp_word": "6 فرصت"', '"gp_quiz": "1 تا 8 نفر", "gp_word": "1 تا 6 نفر"'),
])
edit('wmini_tr.py', [('gm_crun|', ''.join('%s|%s|%s\n' % (k, PS[k], EN[k]) for k in FA) + 'gm_crun|'), ('gp_quiz|10 پوښتنې|10 questions', 'gp_quiz|1 تر 8 کسان|1–8 players'), ('gp_word|6 چانسونه|6 tries', 'gp_word|1 تر 6 کسان|1–6 players')])
sys.path.insert(0, D); sys.dont_write_bytecode = True; import wmini_tr as T; assert all(T.UI['ps'].get(k) == PS[k] and T.UI['en'].get(k) == EN[k] for k in FA) and T.UI['en']['gp_word'] == '1–6 players'
print('PATCH31_OK')
