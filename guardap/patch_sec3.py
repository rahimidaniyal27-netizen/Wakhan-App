"""Security fixes 3: moderation needs the admin's own Telegram right (ban/mute -> 'restrict members',
delete/purge -> 'delete messages'); anonymous admins can use moderation commands; private alert when the
Sightengine daily budget runs low/out or its service keeps failing. Usage: patch_sec3.py APP_DIR"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
NEED = '"⛔️ برای این کار باید در تلگرام اجازهٔ «%s» را داشته باشی."'
E = [
 ('async def is_admin(bot, cid, uid):\n    if uid == OWNER or uid == 1087968824:  # anonymous admin\n        return True\n    return uid in await admins(bot, cid)\n',
  'async def is_admin(bot, cid, uid):\n    if uid == OWNER or uid == 1087968824:  # anonymous admin\n        return True\n    return uid in await admins(bot, cid)\n'
  '\n\nRIGHTS = {}  # WK_SEC_V3\nRIGHT_NAME = {"can_restrict_members": "محدود کردن اعضا", "can_delete_messages": "حذف پیام"}\n\n\n'
  'async def admin_right(bot, cid, uid, right="can_restrict_members"):\n'
  '    """the admin must hold this right in Telegram himself (the bot must not lend its own rights)"""\n'
  '    if uid in (OWNER, 1087968824):\n        return True\n'
  '    try:\n        if _ws.is_staff(uid):\n            return True\n    except Exception:\n        pass\n'
  '    k = (cid, uid, right)\n    v = RIGHTS.get(k)\n    if v and time.time() - v[0] < 120:\n        return v[1]\n'
  '    try:\n        cm = await bot.get_chat_member(cid, uid)\n'
  '        ok = cm.status == "creator" or (cm.status == "administrator" and bool(getattr(cm, right, False)))\n'
  '    except Exception:\n        ok = False\n'
  '    if len(RIGHTS) > 20000:\n        RIGHTS.clear()\n    RIGHTS[k] = (time.time(), ok)\n    return ok\n'
  '\n\nasync def provider_watch(bot):\n'
  '    """tells the owner privately when the Sightengine budget is low / used up or the service keeps failing"""\n'
  '    sent, last = {}, {}\n    while True:\n        await asyncio.sleep(600)\n        try:\n'
  '            import wspecialist as _sp\n            st = _sp.status()\n            if not st.get("configured"):\n                continue\n'
  '            used, lim = int(st.get("operations_reserved_today") or 0), int(st.get("daily_operations_limit") or 0)\n'
  '            day = time.strftime("%Y%m%d", time.gmtime())\n            msg = None\n'
  '            if lim and used >= lim and sent.get("out") != day:\n                sent["out"] = sent["low"] = day\n'
  '                msg = "⚠️ <b>سهمیه روزانه Sightengine تمام شد</b> (%d/%d)\\nتا فردا فقط هوش مصنوعی خود سرور رسانه‌ها را بررسی می‌کند (ضد پورن روشن است)." % (used, lim)\n'
  '            elif lim and used >= 0.8 * lim and sent.get("low") != day:\n                sent["low"] = day\n'
  '                msg = "🟡 <b>80٪ سهمیه روزانه Sightengine مصرف شد</b> (%d/%d)" % (used, lim)\n'
  '            stats = st.get("statistics") or {}\n'
  '            errs = sum(int(v) for k, v in stats.items() if str(k).startswith("http_") or k == "unusable_response")\n'
  '            if not msg and errs - last.get("errs", errs) >= 5 and time.time() - sent.get("errs", 0) > 6 * 3600:\n'
  '                sent["errs"] = time.time()\n'
  '                msg = "🔴 <b>Sightengine پشت‌سرهم خطا می‌دهد</b> (%d خطای تازه)\\nشاید کلید یا حساب مشکل دارد. ضد پورن خود سرور کار می‌کند." % (errs - last.get("errs", errs))\n'
  '            last["errs"] = errs\n'
  '            if msg and OWNER:\n                await bot.send_message(OWNER, msg)\n'
  '        except Exception as e:\n            log.warning("provider watch: %s", e)\n'),
 ('        ADM.pop(u.chat.id, None)\n',
  '        ADM.pop(u.chat.id, None)\n        for _k in [k for k in RIGHTS if k[0] == u.chat.id]:\n            RIGHTS.pop(_k, None)\n'),
 ('    if not u or m.sender_chat and m.sender_chat.id == m.chat.id:\n',
  '    if u and u.id == 1087968824 and m.sender_chat and m.sender_chat.id == m.chat.id and m.text:\n'
  '        await admin_cmd(m, g)  # anonymous admins may moderate too\n        return\n'
  '    if not u or m.sender_chat and m.sender_chat.id == m.chat.id:\n'),
 ('        await notice(m.bot, m.chat.id, t(lg, "reply_need"), 10)\n        return True\n    if cmd == "del":',
  '        await notice(m.bot, m.chat.id, t(lg, "reply_need"), 10)\n        return True\n'
  '    _need = "can_delete_messages" if cmd == "del" else "can_restrict_members"\n'
  '    if not await admin_right(m.bot, m.chat.id, m.from_user.id, _need):\n'
  '        await notice(m.bot, m.chat.id, ' + NEED + ' % RIGHT_NAME[_need], 12)\n        return True\n'
  '    if cmd == "del":'),
 ('    if cmd in ("warn", "unwarn", "mute", "unmute", "ban", "unban", "kick", "info"):\n        tu, rest = await target_of(m, arg)\n',
  '    if cmd in ("warn", "unwarn", "mute", "unmute", "ban", "unban", "kick", "info"):\n'
  '        if cmd != "info" and not await admin_right(bot, cid, uid):\n'
  '            return await say(' + NEED + ' % RIGHT_NAME["can_restrict_members"], 12)\n'
  '        tu, rest = await target_of(m, arg)\n'),
 ('    if cmd == "del":\n        r = m.reply_to_message\n        if r:\n            await _del(bot, cid, r.message_id)\n        return\n    if cmd == "purge":\n',
  '    if cmd in ("del", "purge") and not await admin_right(bot, cid, uid, "can_delete_messages"):\n'
  '        return await say(' + NEED + ' % RIGHT_NAME["can_delete_messages"], 12)\n'
  '    if cmd == "del":\n        r = m.reply_to_message\n        if r:\n            await _del(bot, cid, r.message_id)\n        return\n    if cmd == "purge":\n'),
 ('    _wtb.install(dp, globals())\n',
  '    _wtb.install(dp, globals())\n    asyncio.create_task(provider_watch(bot))\n'),
]
s = open(P, encoding="utf-8").read()
if "WK_SEC_V3" in s:
    print("SEC3_OK already"); raise SystemExit
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("SEC3_FAIL before-text found %d times: %r" % (n, a[:60])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("SEC3_OK")
