"""Groups the bot has left disappear from the bot's own lists too. Usage: patch_cover.py BOT_PY WOWNER_PY -> COV_OK / COV_FAIL"""
import os, sys
ED = {
    1: [('def my_groups_rows(uid):\n    with db() as c:\n        return c.execute(',
         'def _wk_covered(cid):  # WK_COVER_V1: is the bot still in this group (wmini.covered; an error never hides a group)\n    try:\n        import wmini\n        return wmini.covered(cid)\n    except Exception:\n        return True\n\n\n'
         'def my_groups_rows(uid):\n    with db() as c:\n        rows = c.execute('),
        ('where a.user_id=? order by g.title",\n                         (uid,)).fetchall()\n',
         'where a.user_id=? order by g.title",\n                         (uid,)).fetchall()\n    return [r for r in rows if _wk_covered(r["chat_id"])]\n'),
        ('from groups order by paid_until desc limit 60").fetchall()\n    now = time.time()\n',
         'from groups order by paid_until desc limit 400").fetchall()\n    rows = [r for r in rows if _wk_covered(r["chat_id"])][:60]\n    now = time.time()\n')],
    2: [('    rows = [r for r in rows if r[0] < 0]\n    hid, hname = await helper_user()\n',
         '    try:\n        from wmini import covered as _cov  # WK_COVER_V1\n    except Exception:\n        def _cov(_c): return True\n'
         '    rows = [r for r in rows if r[0] < 0 and _cov(r[0])]\n    hid, hname = await helper_user()\n')]}
res = []
for i, p in ((1, sys.argv[1]), (2, sys.argv[2])):
    s = open(p, encoding="utf-8").read()
    if "WK_COVER_V1" in s:
        continue
    for a, b in ED[i]:
        if s.count(a) != 1:
            print("COV_FAIL %s anchor found %d times: %r" % (os.path.basename(p), s.count(a), a[:50])); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, p, "exec"); res.append((p, s))
for p, s in res:
    open(p + ".new", "w", encoding="utf-8").write(s); os.replace(p + ".new", p)
print("COV_OK" + ("" if res else " already"))
