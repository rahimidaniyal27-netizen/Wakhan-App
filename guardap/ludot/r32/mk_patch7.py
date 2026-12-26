"""patch_fix6.py (rev 31) -> patch_fix7.py: the same units; only the report is right again on a server that has rev 31. There the unit «party» has changed lines of the unit «group»
once more (a row of the games menu), so the old «after» text of «group» is not found any more and it was reported as left out although it is in. Nothing else changes."""
s = open('/home/claude/agents/r31/new/patch_fix6.py', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
rep('REQUIRED = ("chat",)\n', 'REQUIRED = ("chat",)\nLATER = {"group": ("party",)}      # a later unit rewrote lines of this one: where the later one is in, this one is in\n')
rep('''        if all(new[f].count(b) == 1 for f, _n, _a, b in pairs):
            res["already"].append(unit)''', '''        if all(new[f].count(b) == 1 for f, _n, _a, b in pairs) or any(all(new[f].count(b) == 1 for f, _n, _a, b in UNITS[u]) for u in LATER.get(unit, ())):
            res["already"].append(unit)''')
s = s.replace('FIX6_', 'FIX7_').replace('patch_fix6', 'patch_fix7').replace('.fix6', '.fix7'); assert 'FIX6' not in s and 'fix6' not in s
open('new/patch_fix7.py', 'w', encoding='utf-8').write(s); compile(s, 'patch_fix7.py', 'exec'); print('patch_fix7 written', len(s))
