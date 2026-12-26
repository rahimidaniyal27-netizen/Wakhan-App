"""/home/claude/gdata/{quiz.json,words_fa.txt,words_en.txt} -> engine/wparty_data.py, with every check again.  usage: mk_data.py [stand-in]"""
import json, re, sys, pprint
sys.path.insert(0, '/home/claude/partyg/engine'); FA = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"; CATS = ("af", "geo", "sci", "sport", "gen")
if len(sys.argv) > 1:      # until the real lists are there: the few of the old page
    src = open('/home/claude/agents/r30/app30/games.js', encoding='utf-8').read(); qz = json.loads(src[src.index('const QZ=') + 9:src.index(';\nconst LI')])
    Q = [(CATS[i % 5], tuple(q), tuple(tuple(o[j]) for j in [a] + [k for k in range(4) if k != a])) for i, (q, o, a) in enumerate(qz)]
    W = {"fa": json.loads(re.search(r'const WF=(\[.*?\]);', src)[1]), "en": json.loads(re.search(r'const WE=(\[.*?\]);', src)[1])}
else:
    G = '/home/claude/gdata/'; Q = [(x["c"], tuple(x["q"]), tuple(tuple(o) for o in x["o"])) for x in json.load(open(G + 'quiz.json', encoding='utf-8'))]
    W = {"fa": open(G + 'words_fa.txt', encoding='utf-8').read().split(), "en": open(G + 'words_en.txt', encoding='utf-8').read().split()}
# our own corrections after reading every line
DROP = set("چادری دختری سرباز غنیمت فرشته هدایت پرتقل بلبلک چراغک تنورک سبوسه لیمون چپلکی بستنی مغازه اتاقک".split())
W["fa"] = [w for w in W["fa"] if w not in DROP]
bad = []
for c, q, o in Q:
    if c not in CATS or len(q) != 3 or len(o) != 4 or any(len(x) != 3 for x in o) or not all(isinstance(s, str) and s.strip() == s and s for s in q + sum(o, ())): bad.append(('shape', q[:1]))
    if any(len({x[l] for x in o}) != 4 for l in range(3)): bad.append(('same options', q[0]))
    if re.search('[۰-۹٠-٩<>]|فارسی|\u06a9\u06cc\u0631\u0645|گروه', ' '.join(q + sum(o, ()))): bad.append(('digits/words', q[0]))      # wordings the owner does not want (the escaped one sounds vulgar in Dari)
    if max(map(len, q)) > 80 or max(len(s) for s in sum(o, ())) > 30: bad.append(('long', q[0], max(map(len, q)), max(len(s) for s in sum(o, ()))))
if len({q[0] for _, q, _ in Q}) != len(Q): bad.append('double question')
import wparty_data as _old  # noqa (only so that the import below sees the new file)
fold = lambda w: w.replace('آ', 'ا')
for l, abc in (("fa", FA), ("en", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")):
    seen = set(); keep = []
    for w in W[l]:
        f = fold(w)
        if len(f) != 5 or any(ch not in abc for ch in f) or ('آ' in w[1:]): bad.append(('word', w)); continue
        if f in seen: continue
        seen.add(f); keep.append(w)
    W[l] = keep
print('questions', len(Q), {c: sum(q[0] == c for q in Q) for c in CATS}, 'words', {k: len(v) for k, v in W.items()}, 'bad', bad[:12], len(bad))
if bad and len(sys.argv) == 1: sys.exit(1)
open('/home/claude/partyg/engine/wparty_data.py', 'w', encoding='utf-8').write('"""questions and words of the quiz and the word game (wparty.py). QUIZ: (category, question in fa/ps/en, 4 answers in fa/ps/en; the first one is right)"""\nCATS = %r\nQUIZ = %s\nWORDS = %s\n' % (CATS, pprint.pformat(Q, width=250), pprint.pformat(W, width=250, compact=True)))
