"""Wire wtabchi.py into the guard bot. Usage: patch_tabchi.py APP_DIR -> TB_OK / TB_OK already / TB_FAIL"""
import os, sys
APP = sys.argv[1]
E = {
 "bot.py": [
  ('GCACHE = {}\n',
   'GCACHE = {}\nimport wtabchi as _wtb  # WK_TABCHI_V1\n\n\nasync def _wtb_call(coro, default=None):\n    try:\n        return await coro\n'
   '    except Exception as e:\n        log.warning("tabchi: %s", e)\n        return default\n'),
  ('        for u in m.new_chat_members:\n            if u.id == ME["id"]:\n                continue\n',
   '        tb_out = await _wtb_call(_wtb.on_new_members(m, g, adder_admin), set()) or set()\n'
   '        for u in m.new_chat_members:\n            if u.id == ME["id"]:\n                continue\n            if u.id in tb_out:\n                continue\n'),
  ('    if m.left_chat_member or m.new_chat_title',
   '    if m.left_chat_member:\n        await _wtb_call(_wtb.left(bot, g, m.left_chat_member))\n    if m.left_chat_member or m.new_chat_title'),
  ('        if await _wpg.admin(m, g, globals()):',
   '        if m.text and await _wtb_call(_wtb.admin(m, g), False):\n            return\n        if await _wpg.admin(m, g, globals()):'),
  ('    if (m.chat.id, u.id) in CAP:',
   '    if await _wtb_call(_wtb.on_message(m, g), False):\n        return\n    if (m.chat.id, u.id) in CAP:'),
  ('    try:\n        await abm_check(u)\n',
   '    await _wtb_call(_wtb.on_member(u))\n    try:\n        await abm_check(u)\n'),
  ('    dp.include_router(_mig_router)\n',
   '    dp.include_router(_mig_router)\n    _wtb.install(dp, globals())\n'),
 ],
 "wprofile_guard.py": [
  ('        if member.status == "restricted" and not member.is_member:\n            return\n    except Exception:\n        return\n    ev = result["evidence"]\n',
   '        if member.status == "restricted" and not member.is_member:\n            return\n    except Exception:\n        return\n'
   '    if not result.get("report_only"):\n        try:\n            import wtabchi  # WK_TABCHI_V1: a bio ad now counts in the tabchi score\n'
   '            if await wtabchi.bio_signal(bot, cid, user, message_id, result["evidence"]):\n                return\n'
   '        except Exception as exc:\n            LOG.warning("tabchi bio: %s", type(exc).__name__)\n    ev = result["evidence"]\n'),
 ],
}
src = {f: open(os.path.join(APP, f), encoding="utf-8").read() for f in E}
if "WK_TABCHI_V1" in src["bot.py"]:
    print("TB_OK already"); raise SystemExit
for f, pairs in E.items():
    s = src[f]
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print("TB_FAIL %s: before-text found %d times: %r" % (f, n, a[:50])); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, f, "exec")
    src[f] = s
for f, s in src.items():
    p = os.path.join(APP, f)
    open(p + ".new", "w", encoding="utf-8").write(s)
    os.replace(p + ".new", p)
print("TB_OK")
