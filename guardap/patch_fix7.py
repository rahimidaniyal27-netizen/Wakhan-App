"""WAKHAN Guard: the checked repairs of web.py, bot.py, wmedia_review.py and wexceptions.py (rev 26), the ludo's entrance in the group
(wgames.py) and in the old games page (games.js) (rev 27), and the same for the mafia, with 16 instead of 15 people in the texts (wmenu.py too);
comes with mini app rev 28; the card game fiskot: rev 29; chess: rev 30; quiz and word game: rev 31.
Usage: patch_fix7.py APPDIR      (only the standard library; run it on a staging copy, it writes into APPDIR)
Every repair is a named unit made of before/after texts. A unit is put in only when each of its «before» texts is found exactly once; when all
its «after» texts are there already, nothing is done; otherwise this unit is left out and named, with the first text that does not fit.
«chat» is needed by the new mini app: without it nothing is written and the exit code is 1. Changed files must compile before anything is written.
Last line: FIX7_OK applied=... already=... skipped=...   or   FIX7_FAIL reason"""
import os, sys

REQUIRED = ("chat",)
LATER = {"group": ("party",)}      # a later unit rewrote lines of this one: where the later one is in, this one is in
NOT_NEEDED = {"bigmedia": ("bot.py", "400*1024*1024", "not-needed:400MB-live")}      # patch_bigmedia.py: the bot reads such files itself
UNITS = {
 "chat": [
  ("web.py", "v_args",
   ('    if re.fullmatch(r"p:[0-9a-f]{12}", raw):\n'
    '        return u, d, raw\n'),
   ('    if re.fullmatch(r"p:[0-9a-f]{12}", raw):\n'
    '        if not B.pc_is(raw[2:], u["id"]):\n'
    '            raise web.HTTPForbidden()\n'
    '        return u, d, raw\n')),
  ("web.py", "voice_poll",
   ('async def voice_poll(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    r = v_room(cid)\n'),
   ('async def voice_poll(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    if cid not in VROOMS:\n'
    '        return J({"ok": False, "error": "gone"})\n'
    '    r = v_room(cid)\n')),
  ("web.py", "voice_signal",
   ('async def voice_signal(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    r = v_room(cid)\n'),
   ('async def voice_signal(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    if cid not in VROOMS:\n'
    '        return J({"ok": True})\n'
    '    if len(json.dumps(d.get("data"))) > 65536:\n'
    '        return J({"ok": False}, 413)\n'
    '    r = v_room(cid)\n')),
  ("web.py", "voice_leave",
   ('async def voice_leave(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    r = v_room(cid)\n'),
   ('async def voice_leave(req):\n'
    '    u, d, cid = await v_args(req)\n'
    '    if u["id"] not in VROOMS.get(cid, {}).get("peers", {}):\n'
    '        return J({"ok": True})\n'
    '    r = v_room(cid)\n')),
  ("web.py", "pc_get",
   ('        for x in c.execute("select text from pcmsg where id=? and ts<? and text like ?", (rid, old, "\\x01img:%")).fetchall():\n'
    '            try:\n'
    '                os.remove(os.path.join(PC_DIR, rid, x[0][5:]))\n'
    '            except Exception:\n'
    '                pass\n'
    '        c.execute("delete from pcmsg where id=? and ts<?", (rid, old))\n'),
   ('        for x in c.execute("select text from pcmsg where id=? and ts<? and text like ?", (rid, old, "\\x01img:%")).fetchall():\n'
    '            _pc_rmfile(rid, x[0])\n'
    '        c.execute("delete from pcmsg where id=? and ts<?", (rid, old))\n')),
  ("web.py", "pc_send",
   ('    d = await req.json()\n'
    '    txt = str(d.get("text") or "").strip()[:1000]\n'
    '    if not txt:\n'),
   ('    d = await req.json()\n'
    '    _pc_check(rid, u["id"])              # again: left / ended while the body was on the way\n'
    '    txt = re.sub(r"[\\x00-\\x08\\x0b-\\x1f\\x7f]", "", str(d.get("text") or "")).strip()[:1000]\n'
    '    if not txt:\n')),
  ("web.py", "pc_leave",
   ('    nm = next((x["name"] for x in r["mem"] if x["uid"] == who), "")\n'
    '    with B.db() as c:\n'),
   ('    nm = next((x["name"] for x in r["mem"] if x["uid"] == who), "")\n'
    '    vr = VROOMS.get("p:" + rid)\n'
    '    if vr:\n'
    '        vr["peers"].pop(who, None)\n'
    '        vr["q"].pop(who, None)\n'
    '    with B.db() as c:\n')),
  ("web.py", "pc_sweep",
   ('        pass\n'
    '\n'
    '\n'
    'async def pc_photo(req):\n'
    '    u = await user_of(req)\n'),
   ('        pass\n'
    '\n'
    '\n'
    'PC_DAY, PC_ROOM_BYTES, PC_ALL_BYTES = 100, 200 * 1024 * 1024, 2 * 1024 * 1024 * 1024\n'
    '\n'
    '\n'
    'def _pc_bytes(path):\n'
    '    n = 0\n'
    '    for base, _d, files in os.walk(path):\n'
    '        for f in files:\n'
    '            try:\n'
    '                n += os.path.getsize(os.path.join(base, f))\n'
    '            except OSError:\n'
    '                pass\n'
    '    return n\n'
    '\n'
    '\n'
    'def pc_full(rid, uid, size):\n'
    '    """100 pictures a day per person, 200 MB per chat, 2 GB for all chats"""\n'
    '    with B.db() as c:\n'
    '        n = c.execute("select count(*) from pcmsg where uid=? and ts>? and text like ?", (uid, int(time.time()) - 86400, "\\x01img:%")).fetchone()[0]\n'
    '    return n >= PC_DAY or _pc_bytes(os.path.join(PC_DIR, rid)) + size > PC_ROOM_BYTES or _pc_bytes(PC_DIR) + size > PC_ALL_BYTES\n'
    '\n'
    '\n'
    'def _pc_rmfile(rid, text):\n'
    '    name = (text or "")[5:]\n'
    '    if re.fullmatch(r"[0-9a-f]{20}\\.jpg", name):\n'
    '        try:\n'
    '            os.remove(os.path.join(PC_DIR, rid, name))\n'
    '        except OSError:\n'
    '            pass\n'
    '\n'
    '\n'
    'def pc_sweep():\n'
    '    """7 days, also for chats nobody opens again; folders of ended chats and files without a message go too"""\n'
    '    old = int(time.time()) - 7 * 86400\n'
    '    with B.db() as c:\n'
    '        gone = c.execute("select id, text from pcmsg where ts<? and uid<>0 and text like ?", (old, "\\x01img:%")).fetchall()\n'
    '        c.execute("delete from pcmsg where ts<?", (old,))\n'
    '        live = {x[0] for x in c.execute("select id from pchats where closed=0")}\n'
    '        kept = {(x[0], x[1][5:]) for x in c.execute("select id, text from pcmsg where text like ?", ("\\x01img:%",))}\n'
    '    for x in gone:\n'
    '        _pc_rmfile(x[0], x[1])\n'
    '    for rid in os.listdir(PC_DIR) if os.path.isdir(PC_DIR) else []:\n'
    '        if not re.fullmatch(r"[0-9a-f]{12}", rid):\n'
    '            continue\n'
    '        if rid not in live:\n'
    '            _pc_rmdir(rid)\n'
    '            continue\n'
    '        for f in os.listdir(os.path.join(PC_DIR, rid)):\n'
    '            p = os.path.join(PC_DIR, rid, f)\n'
    '            if (rid, f) not in kept and time.time() - os.path.getmtime(p) > 3600:\n'
    '                _pc_rmfile(rid, "\\x01img:" + f)\n'
    '\n'
    '\n'
    'async def _pc_sweeper():\n'
    '    await asyncio.sleep(900)             # not in the first minutes: a new version that is taken back by its installer has deleted nothing\n'
    '    while True:\n'
    '        try:\n'
    '            pc_sweep()\n'
    '        except Exception as e:\n'
    '            log.warning("pc sweep: %s", type(e).__name__)\n'
    '        await asyncio.sleep(3600)\n'
    '\n'
    '\n'
    'async def pc_photo(req):\n'
    '    u = await user_of(req)\n')),
  ("web.py", "pc_photo",
   ('    d = await req.json()\n'
    '    raw = str(d.get("image") or "")\n'),
   ('    d = await req.json()\n'
    '    _pc_check(rid, u["id"])              # again: left / ended while the picture was on the way\n'
    '    k, now = (rid, u["id"], "s"), time.time()\n'
    '    q = [t for t in B.PCSEEN.get(k, []) if now - t < 10]\n'
    '    if len(q) >= 12:\n'
    '        return J({"ok": False, "error": "slow"}, 429)\n'
    '    B.PCSEEN[k] = q + [now]\n'
    '    raw = str(d.get("image") or "")\n')),
  ("web.py", "pc_photo#2",
   ('        return J({"ok": False, "error": "bad"}, 400)\n'
    '    os.makedirs(os.path.join(PC_DIR, rid), exist_ok=True)\n'),
   ('        return J({"ok": False, "error": "bad"}, 400)\n'
    '    if pc_full(rid, u["id"], len(data)):\n'
    '        return J({"ok": False, "error": "quota"}, 429)\n'
    '    os.makedirs(os.path.join(PC_DIR, rid), exist_ok=True)\n')),
  ("web.py", "pc_end",
   ('    _pc_check(rid, u["id"])\n'
    '    with B.db() as c:\n'),
   ('    _pc_check(rid, u["id"])\n'
    '    if B.pc_room(rid)["owner"] != u["id"]:\n'
    '        raise web.HTTPForbidden()\n'
    '    with B.db() as c:\n')),
  ("web.py", "start",
   ('    await web.TCPSite(runner, "127.0.0.1", 10003).start()\n'
    '    log.info("mini app api on 127.0.0.1:10003")\n'),
   ('    await web.TCPSite(runner, "127.0.0.1", 10003).start()\n'
    '    start.sweeper = asyncio.ensure_future(_pc_sweeper())\n'
    '    log.info("mini app api on 127.0.0.1:10003")\n')),
 ],
 "stars": [
  ("bot.py", "paid_stars",
   ('    with db() as c:\n'
    '        o0 = c.execute("select amount, cur from orders where oid=?", (oid,)).fetchone()\n'
    '        dup = c.execute("select 1 from orders where method=?", ("stars:" + p.telegram_payment_charge_id,)).fetchone()\n'
    '    if not o0 or dup or p.currency != "XTR" or o0["cur"] != "XTR" or int(p.total_amount) != int(round(float(o0["amount"]))):\n'
    '        log.warning("stars payment does not match order %s", oid)\n'),
   ('    with db() as c:\n'
    '        o0 = c.execute("select amount, cur, status from orders where oid=?", (oid,)).fetchone()\n'
    '        dup = c.execute("select status from orders where method=?", ("stars:" + p.telegram_payment_charge_id,)).fetchone()\n'
    '    if dup and dup["status"] != "new":          # the same payment delivered again; "new" = stopped before the days were added\n'
    '        return\n'
    '    if not o0 or o0["status"] != "new" or p.currency != "XTR" or o0["cur"] != "XTR" or int(p.total_amount) != int(round(float(o0["amount"]))):\n'
    '        log.warning("stars payment does not match order %s", oid)\n')),
  ("bot.py", "paid_stars#2",
   ('        try:\n'
    '            await m.bot.send_message(OWNER, "⚠️ Stars payment needs a manual check: order #%s, paid %s %s" % (oid, p.total_amount, p.currency))\n'
    '        except Exception:\n'),
   ('        try:\n'
    '            await m.bot.send_message(OWNER, "⚠️ Stars payment needs a manual check: order #%s, paid %s %s, buyer %s, charge %s" % (oid, p.total_amount, p.currency, m.from_user.id, p.telegram_payment_charge_id))\n'
    '        except Exception:\n'
    '            pass\n'
    '        try:\n'
    '            await m.bot.send_message(m.chat.id, "⚠️ پرداخت ستاره\u200cها رسید، مگر روز اضافه نشد (سفارش #%s).\\nتیم واخان بررسی می\u200cکنه؛ به @%s پیام بدین." % (re.sub(r"[^0-9]", "", oid), OWNER_USER or "admin"))\n'
    '        except Exception:\n')),
 ],
 "promo": [
  ("web.py", "_promo_for",
   ('    with B.db() as c0:\n'
    '        pend = c0.execute("select count(*) from orders where promo=? and status=\'new\' and ts>?", (pr["code"], int(time.time()) - 3600)).fetchone()[0]\n'
    '        mine = c0.execute("select count(*) from orders where promo=? and uid=? and status=\'done\'", (pr["code"], uid)).fetchone()[0]\n'
    '        row = c0.execute("select used, max from promos where code=?", (pr["code"],)).fetchone()\n'),
   ('    with B.db() as c0:\n'
    '        pend = c0.execute("select count(*) from orders where promo=? and (status=\'review\' or status=\'new\' and ts>? and uid<>?)", (pr["code"], int(time.time()) - 3600, uid)).fetchone()[0]\n'
    '        mine = c0.execute("select count(*) from orders where promo=? and uid=? and status in (\'done\',\'review\')", (pr["code"], uid)).fetchone()[0]\n'
    '        row = c0.execute("select used, max from promos where code=?", (pr["code"],)).fetchone()\n')),
  ("web.py", "order",
   ('    with B.db() as c:\n'
    '        c.execute("insert into orders(oid,uid,cid,plan,days,cur,amount,method,status,ts,porn,months,promo) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",\n'),
   ('    with B.db() as c:\n'
    '        if pr:          # one open discounted order per person: the older unsent one can no longer be paid\n'
    '            c.execute("delete from orders where uid=? and promo=? and status=\'new\'", (u["id"], pr["code"]))\n'
    '        c.execute("insert into orders(oid,uid,cid,plan,days,cur,amount,method,status,ts,porn,months,promo) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",\n')),
  ("bot.py", "pre_checkout",
   ('    with db() as c:\n'
    '        o = c.execute("select status, amount, cur, ts from orders where oid=?", (oid,)).fetchone()\n'
    '    good = bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:") and pq.currency == "XTR"\n'),
   ('    with db() as c:\n'
    '        o = c.execute("select status, amount, cur, ts, promo from orders where oid=?", (oid,)).fetchone()\n'
    '        full = bool(o and o["promo"] and c.execute("select 1 from promos where code=? and used>=max", (o["promo"],)).fetchone())\n'
    '    good = bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:") and pq.currency == "XTR"\n')),
  ("bot.py", "pre_checkout#2",
   ('    good = bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:") and pq.currency == "XTR"\n'
    '                and o["cur"] == "XTR" and int(pq.total_amount) == int(round(float(o["amount"]))) and time.time() - int(o["ts"]) < 86400)\n'
    '    await pq.answer(ok=good,\n'),
   ('    good = bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:") and pq.currency == "XTR"\n'
    '                and o["cur"] == "XTR" and int(pq.total_amount) == int(round(float(o["amount"]))) and time.time() - int(o["ts"]) < 86400 and not full)\n'
    '    await pq.answer(ok=good,\n')),
 ],
 "receipt": [
  ("web.py", "receipt",
   ('        o = c.execute("select * from orders where oid=? and uid=?", (oid, u["id"])).fetchone()\n'
    '    if not o or o["status"] != "new":\n'
    '        return J({"ok": False, "error": "bad_order"}, 400)\n'),
   ('        o = c.execute("select * from orders where oid=? and uid=?", (oid, u["id"])).fetchone()\n'
    '    if not o or o["status"] != "new" or o["method"] == "stars":          # Stars are booked by Telegram only\n'
    '        return J({"ok": False, "error": "bad_order"}, 400)\n')),
 ],
 "channel": [
  ("bot.py", "notice",
   ('async def notice(bot, cid, text, after=20):\n'
    '    try:\n'),
   ('async def notice(bot, cid, text, after=20):\n'
    '    if \'user?id=136817688"\' in text:  # "send as channel": one id for all channels, no person to tell\n'
    '        return\n'
    '    try:\n')),
  ("bot.py", "punish",
   ('    try:\n'
    '        if action == "delete" or (action == "warn" and s.get("warn_action") == "delete"):\n'),
   ('    try:\n'
    '        if user.id == 136817688:  # "send as channel": delete only, no person to punish\n'
    '            return ""\n'
    '        if action == "delete" or (action == "warn" and s.get("warn_action") == "delete"):\n')),
  ("wmedia_review.py", "own_channel",
   (" return bool(g['s'].get('ai',1)) and wai.media_ready() and (not APP or APP['active'](g))\n"
    '\n'
    'def schedule(m,g=None,med=None):\n'),
   (" return bool(g['s'].get('ai',1)) and wai.media_ready() and (not APP or APP['active'](g))\n"
    '\n'
    'OWN_CHANNEL={}\n'
    'async def own_channel(bot,cid):\n'
    ' """id of the channel that is linked to this group: its owner writes as this channel, so it is never checked (asked once an hour; no answer: again after a minute)"""\n'
    ' until,lid=OWN_CHANNEL.get(cid,(None,None))\n'
    ' if until is None or time.monotonic()>until:\n'
    '  wait=3600\n'
    "  try:lid=getattr(await asyncio.wait_for(bot.get_chat(cid),10),'linked_chat_id',None)\n"
    '  except Exception:wait=60\n'
    '  OWN_CHANNEL[cid]=(time.monotonic()+wait,lid)\n'
    ' return lid\n'
    '\n'
    'def schedule(m,g=None,med=None):\n')),
  ("wmedia_review.py", "schedule",
   ("   if not APP['active'](fresh):reason='group_inactive'\n"
    "   elif not getattr(m,'from_user',None) or m.from_user.is_bot:reason='bot_or_missing_sender'\n"
    "   elif getattr(m,'is_automatic_forward',False) or getattr(m,'sender_chat',None):reason='channel_sender'\n"
    "   elif not (APP['porn_on'](fresh) or fresh['s'].get('graphic_violence',1)):reason='media_filters_disabled'\n"),
   ("   if not APP['active'](fresh):reason='group_inactive'\n"
    "   elif not getattr(m,'from_user',None) or m.from_user.is_bot and not getattr(m,'sender_chat',None):reason='bot_or_missing_sender'\n"
    "   elif getattr(m,'is_automatic_forward',False) or getattr(m,'sender_chat',None) and (m.sender_chat.id==m.chat.id or m.sender_chat.id==await own_channel(m.bot,m.chat.id)):reason='channel_sender'\n"
    "   elif not (APP['porn_on'](fresh) or fresh['s'].get('graphic_violence',1)):reason='media_filters_disabled'\n")),
  ("wexceptions.py", "may_enforce",
   (" if clean_keys(g['id'],keys):skipped('exact_clean_exception');return None\n"
    " if await APP['is_admin'](bot,g['id'],m.from_user.id):skipped('authority_exempt');return None\n"),
   (" if clean_keys(g['id'],keys):skipped('exact_clean_exception');return None\n"
    " sc=getattr(m,'sender_chat',None)\n"
    " if sc and sc.id!=m.chat.id and not getattr(m,'is_automatic_forward',False):\n"
    '  import wmedia_review\n'
    "  if sc.id==await wmedia_review.own_channel(bot,g['id']):skipped('own_channel');return None\n"
    '  return g if current(m) else None\n'
    " if await APP['is_admin'](bot,g['id'],m.from_user.id):skipped('authority_exempt');return None\n")),
  ("wexceptions.py", "_enforce_media",
   ("  with APP['db']() as c:c.execute('insert or ignore into bad_media values(?,?)',(med[1],int(time.time())))\n"
    " APP['logit'](g['id'],m.from_user.id,('violence:' if category=='violence' else 'word:' if category=='insult' else 'porn:')+med[2],','.join(hits))\n"
    " if category=='insult':\n"),
   ("  with APP['db']() as c:c.execute('insert or ignore into bad_media values(?,?)',(med[1],int(time.time())))\n"
    ' # "send as channel": all channels share one id; a «porn» row on it would enter the shared shield (wshield.harvest), so it is logged without a person\n'
    " APP['logit'](g['id'],0 if category=='sexual' and m.from_user.id==136817688 else m.from_user.id,('violence:' if category=='violence' else 'word:' if category=='insult' else 'porn:')+med[2],','.join(hits))\n"
    " if category=='insult':\n")),
 ],
 "leftmember": [
  ("bot.py", "punish",
   ('            hours = max(1,min(720,int(mute_hours if mute_hours is not None else s.get("warn_mute_hours",24))))\n'
    '            await restrict(bot, cid, user.id, hours*3600)\n'),
   ('            hours = max(1,min(720,int(mute_hours if mute_hours is not None else s.get("warn_mute_hours",24))))\n'
    '            try:\n'
    '                banned = (await asyncio.wait_for(bot.get_chat_member(cid, user.id), 10)).status == "kicked"\n'
    '            except Exception:\n'
    '                banned = False  # no answer from Telegram: mute as before\n'
    '            if banned:\n'
    '                return ""  # restricting a banned user would lift the ban\n'
    '            await restrict(bot, cid, user.id, hours*3600)\n')),
  ("wexceptions.py", "may_enforce",
   (" cm=await O.member(bot,g['id'],m.from_user.id)\n"
    " if not O.present(cm):skipped('membership_unverified');return None\n"
    " if cm.status in {'creator','administrator'}:skipped('telegram_admin_exempt');return None\n"),
   (" cm=await O.member(bot,g['id'],m.from_user.id)\n"
    " if cm is None:skipped('membership_unverified');return None\n"
    " if cm.status in {'creator','administrator'}:skipped('telegram_admin_exempt');return None\n")),
 ],
 "queue": [
  ("wmedia_review.py", "BACKLOG",
   ('AUTO_PER_CHAT=32\n'
    "PREVIOUS_POLICY_HASH='d5b326efd082063c36f5fda5b826ac502d6316c9aa3c7ae9ff8dc8bc4a85a2bd'\n"),
   ('AUTO_PER_CHAT=32\n'
    'BACKLOG=deque(maxlen=2000)\n'
    "PREVIOUS_POLICY_HASH='d5b326efd082063c36f5fda5b826ac502d6316c9aa3c7ae9ff8dc8bc4a85a2bd'\n")),
  ("wmedia_review.py", "schedule",
   (' if len(AUTO_TASKS)>=AUTO_MAX or sum(k[0]==m.chat.id for k in AUTO_TASKS)>=AUTO_PER_CHAT:\n'
    "  trace(m,g,'automatic_queue_full');return False\n"),
   (' if len(AUTO_TASKS)>=AUTO_MAX or sum(k[0]==m.chat.id for k in AUTO_TASKS)>=AUTO_PER_CHAT:\n'
    '  if all(item[0]!=key for item in BACKLOG):BACKLOG.append((key,m,med))      # asked twice for every picture (middleware and guard)\n'
    "  trace(m,g,'automatic_queue_full');return False\n")),
  ("wmedia_review.py", "schedule#2",
   ('  while len(AUTO_SEEN)>10000:AUTO_SEEN.popitem(last=False)\n'
    ' task.add_done_callback(completed)\n'),
   ('  while len(AUTO_SEEN)>10000:AUTO_SEEN.popitem(last=False)\n'
    '  for item in list(BACKLOG):\n'
    '   if len(AUTO_TASKS)>=AUTO_MAX:break\n'
    '   if sum(k[0]==item[0][0] for k in AUTO_TASKS)<AUTO_PER_CHAT:\n'
    '    BACKLOG.remove(item);schedule(item[1],None,item[2])\n'
    ' task.add_done_callback(completed)\n')),
 ],
 "pfp": [
  ("bot.py", "pfp_check",
   ('    try:\n'
    '        ph = await bot.get_user_profile_photos(user.id, limit=1)\n'),
   ('    try:\n'
    '        if user.id in (g["s"].get("exempt") or []) or await is_admin(bot, g["id"], user.id):\n'
    '            return False\n'
    '        ph = await bot.get_user_profile_photos(user.id, limit=1)\n')),
  ("bot.py", "pfp_check#2",
   ('        bad, hits = await nsfw.check(bot, p.file_id, p.file_unique_id, "photo", g["s"]["porn_level"])\n'
    '        if bad:\n'),
   ('        bad, hits = await nsfw.check(bot, p.file_id, p.file_unique_id, "photo", g["s"]["porn_level"])\n'
    '        if bad and not (await nsfw.check(bot, p.file_id, p.file_unique_id, "photo", 1))[0]:\n'
    '            log.info("pfp unsure: chat %s %s", g["id"], ",".join(hits))  # doubtful: no ban and no «porn» row (those count as removals and enter the shared shield)\n'
    '            return False\n'
    '        if bad:\n')),
 ],
 "tobacco": [
  ("wmedia_review.py", "PROMPT",
   ('ably visible illegal drug sale/use imagery, not medication. confidence is 0..1. Uncertaint'),
   ('ably visible illegal drug sale/use imagery, not medication. Cigarettes, tobacco, hookah/shisha/water pipe, vapes and naswar are NEVER drugs: drugs=false for them. Hashish/cannabis IS a drug. confidence is 0..1. Uncertaint')),
 ],
 "bigmedia": [
  ("bot.py", "media_of",
   ('        if v.file_size and v.file_size > 20 * 1024 * 1024:\n'
    '            return None\n'
    '        return v.file_id, v.file_unique_id, "video"\n'),
   ('        if v.file_size and v.file_size > 20 * 1024 * 1024:\n'
    '            th = v.thumbnail  # Telegram does not give a bot such a big file: look at its cover\n'
    '            return (th.file_id, th.file_unique_id, "photo") if th else None\n'
    '        return v.file_id, v.file_unique_id, "video"\n')),
  ("bot.py", "media_of#2",
   ('                th=m.document.thumbnail\n'
    '                return None\n'
    '            return m.document.file_id,m.document.file_unique_id,"video"\n'),
   ('                th=m.document.thumbnail\n'
    '                return (th.file_id,th.file_unique_id,"photo") if th else None\n'
    '            return m.document.file_id,m.document.file_unique_id,"video"\n')),
 ],
 "group": [
  ("wgames.py", 'commands',
   'STOP_RX = re.compile(',
   'LUDO_RX = re.compile(r"^[/!]?(لدو|لودو|لیدو|ludo)(?:@\\w+)?$", re.I)\nSTOP_RX = re.compile('),
  ("wgames.py", 'menu_page',
   'def menu_page(cid, uid):\n',
   'LCARD = {}      # cid -> message id of the last invitation to the group\'s ludo\n\n\ndef ludo_url(cid):\n    """the group\'s button into the mini app; None while the ludo is not installed"""\n    import sys\n    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("ludo", "0") != "0"\n    me = (APP.get("ME") or {}).get("username")\n    return "https://t.me/%s?startapp=ludog_m%d" % (me, abs(int(cid))) if on and me else None\n\n\nasync def ludo_card(bot, cid, u, url):\n    old = LCARD.pop(cid, 0)\n    if old:\n        await delete(bot, cid, old)\n    mid = await send(bot, cid, "%s <b>لدو</b>\\n\\n%s شما را به لدو دعوت می\u200cکند.\\n2 تا 4 نفر · با صدا و چت" % (P.E("game", "🎲"), _ment(u.id, _name(u))), P.KB([[P.B("ورود به بازی", url=url, style="success", icon="game")]]))\n    if mid:\n        LCARD[cid] = mid\n\n\ndef menu_page(cid, uid):\n'),
  ("wgames.py", 'menu rows',
   '    rows = []\n    for i in range(0, len(MENU), 2):\n',
   '    rows = []\n    url = ludo_url(cid)\n    if url:\n        rows.append([P.B("لدو · 2 تا 4 نفر", url=url, style="success", icon="game")])\n    for i in range(0, len(MENU), 2):\n'),
  ("wgames.py", 'handle_text',
   '    mt = DICE_RX.match(tx)\n    hit = mt or',
   '    if LUDO_RX.match(tx):\n        url = ludo_url(cid)\n        if not enabled(g) or not url:\n            return False\n        await APP["_del"](bot, cid, m.message_id)\n        if _rate(cid, 0, "ludo", 30):\n            await ludo_card(bot, cid, u, url)\n        return True\n    mt = DICE_RX.match(tx)\n    hit = mt or'),
 ],
 "oldgames": [
  ("games.js", 'renderArena',
   'renderArena=function(){if(tg&&tg.BackButton)tg.BackButton.hide();stopPoll();rmStop();QS=null;WS=null;CH=null;RM=null;\n const grid=a=>',
   '/* WK_ONE_GAME rev 27: opened from a tile of the red page this page starts that one game (the page draws itself several times while it loads: only the first\n   time starts it), and every way back, by a tap or by Telegram\'s button, leads to the red page */\nconst ONEG={mafia:()=>gameHome("mafia"),court:()=>gameHome("court"),chess:()=>chessLobby(),quiz:()=>quizStart(),word:()=>wordStart(),voice:()=>voiceView()}[new URLSearchParams(location.search).get("g")],ONEX=()=>location.replace("/wk/?p=games"+location.hash);\nlet ONES=0,ONEU=0;if(ONEG){addEventListener("click",()=>{ONEU=1;setTimeout(()=>{ONEU=0},0)},true);try{tg.BackButton.onClick(()=>{if(PAGE==="arena")ONEX()})}catch(e){}}\nrenderArena=function(){if(ONEG){if(ONES&&ONEU){stopPoll();rmStop();return ONEX()}if(!ONES){ONES=1;ONEG()}return}if(tg&&tg.BackButton)tg.BackButton.hide();stopPoll();rmStop();QS=null;WS=null;CH=null;RM=null;\n const grid=a=>'),
  ("games.js", 'old ludo tile',
   '"#7a1426","gameHome(\'ludo\')",ax("ludo"))',
   '"#7a1426","location.replace(\'/wk/?p=games\'+location.hash)",ax("ludo"))'),
 ],
 "mafia": [
  ("wgames.py", 'commands',
   'MENU_RX = re.compile(',
   'MAFIA_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(ماف[یيى]ا|mafia)(?:@\\w+)?[.!]?$", re.I)\nMENU_RX = re.compile('),
  ("wgames.py", 'mafia_card',
   '# ---------------- one menu for everything ----------------\n',
   'MCARD = {}      # cid -> message id of the last invitation to the group\'s mafia\n\n\ndef mafia_url(cid):\n    """the group\'s button into the mini app; None while the new mafia is not installed"""\n    import sys\n    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("mafia", "0") != "0"\n    me = (APP.get("ME") or {}).get("username")\n    return "https://t.me/%s?startapp=mafiag_m%d" % (me, abs(int(cid))) if on and me else None\n\n\nasync def mafia_card(bot, cid, u, url):\n    old = MCARD.pop(cid, 0)\n    if old:\n        await delete(bot, cid, old)\n    mid = await send(bot, cid, "%s <b>مافیا</b>\\n\\n%s شما را به بازی مافیا دعوت می\u200cکند.\\n4 تا 16 نفر · با صدا و چت" % (P.E("mafia", "🕵️"), _ment(u.id, _name(u))), P.KB([[P.B("ورود به بازی", url=url, style="success", icon="mafia")]]))\n    if mid:\n        MCARD[cid] = mid\n\n\n# ---------------- one menu for everything ----------------\n'),
  ("wgames.py", 'menu row',
   '    rows.append([P.B("برترین\u200cهای بازی", "wp:G:m:lb", None, "stats")])\n',
   '    url = mafia_url(cid)\n    if url:\n        rows.insert(0, [P.B("مافیا · 4 تا 16 نفر", url=url, style="success", icon="mafia")])\n    rows.append([P.B("برترین\u200cهای بازی", "wp:G:m:lb", None, "stats")])\n'),
  ("wgames.py", 'handle_text',
   '    if MENU_RX.match(tx):\n        if not enabled(g):\n',
   '    if MAFIA_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):      # /mafia@somebody_else is not for us\n        url = mafia_url(cid)\n        if not enabled(g) or not url:\n            return False\n        await APP["_del"](bot, cid, m.message_id)\n        if _rate(cid, 0, "mafia", 30):\n            await mafia_card(bot, cid, u, url)\n        return True\n    if MENU_RX.match(tx):\n        if not enabled(g):\n'),
 ],
 "oldmafia": [
  ("games.js", 'old mafia tile',
   '"#2a1670","gameHome(\'mafia\')",ax("mafia"))',
   '"#2a1670","location.replace(\'/wk/?p=games\'+location.hash)",ax("mafia"))'),
  ("games.js", 'people fa',
   'mafia:"4 تا 15 نفر",',
   'mafia:"4 تا 16 نفر",'),
  ("games.js", 'people ps',
   'mafia:"4 تر 15 کسان",',
   'mafia:"4 تر 16 کسان",'),
  ("games.js", 'people en',
   'mafia:"4–15 players",',
   'mafia:"4–16 players",'),
 ],
 "menu16": [
  ("wmenu.py", 'people fa',
   '<b>مافیا</b> 4 تا 15 نفر، نقش مخفی',
   '<b>مافیا</b> 4 تا 16 نفر، نقش مخفی'),
  ("wmenu.py", 'people ps',
   '<b>مافیا</b> 4 تر 15 کسان، پټ رول',
   '<b>مافیا</b> 4 تر 16 کسان، پټ رول'),
  ("wmenu.py", 'people en',
   '<b>Mafia</b> 4–15 players, secret roles',
   '<b>Mafia</b> 4–16 players, secret roles'),
 ],
 "fisk": [
  ("wgames.py", 'commands',
   'MAFIA_RX = re.compile(r"',
   'FISK_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(ف[یيى]س[ \\u200c]?کو[تټ]|fiskot)(?:@\\w+)?[.!]?$", re.I)\nMAFIA_RX = re.compile(r"'),
  ("wgames.py", 'fisk_card',
   'MCARD = {}      # cid',
   'FCARD = {}      # cid -> message id of the last invitation to the group\'s fiskot\n\n\ndef fisk_url(cid):\n    """the group\'s button into the mini app; None while the new fiskot is not installed"""\n    import sys\n    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("fisk", "0") != "0"\n    me = (APP.get("ME") or {}).get("username")\n    return "https://t.me/%s?startapp=fiskg_m%d" % (me, abs(int(cid))) if on and me else None\n\n\nasync def fisk_card(bot, cid, u, url):\n    old = FCARD.pop(cid, 0)\n    if old:\n        await delete(bot, cid, old)\n    mid = await send(bot, cid, "🃏 <b>فیسکوت</b>\\n\\n%s شما را به بازی فیسکوت دعوت می\u200cکند.\\n4 نفر · 2 تیم · جای خالی را ربات پر می\u200cکند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))\n    if mid:\n        FCARD[cid] = mid\n\n\nMCARD = {}      # cid'),
  ("wgames.py", 'menu row',
   '    url = mafia_url(cid)\n    if url:\n',
   '    url = fisk_url(cid)\n    if url:\n        rows.insert(0, [P.B("فیسکوت · 4 نفر", url=url, style="success")])\n    url = mafia_url(cid)\n    if url:\n'),
  ("wgames.py", 'handle_text',
   '    if MAFIA_RX.match(tx) and tx.partition("@")',
   '    if FISK_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):\n        url = fisk_url(cid)\n        if not enabled(g) or not url:\n            return False\n        await APP["_del"](bot, cid, m.message_id)\n        if _rate(cid, 0, "fisk", 30):\n            await fisk_card(bot, cid, u, url)\n        return True\n    if MAFIA_RX.match(tx) and tx.partition("@")'),
 ],
 "oldfisk": [
  ("games.js", 'old card tile',
   '"#7a3e05","gameHome(\'court\')",ax("court"))',
   '"#7a3e05","location.replace(\'/wk/?p=games\'+location.hash)",ax("court"))'),
 ],
 "chess": [
  ("wgames.py", 'commands',
   'FISK_RX = re.compile(r"',
   'CHESS_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(شطرنج|chess)(?:@\\w+)?[.!]?$", re.I)\nFISK_RX = re.compile(r"'),
  ("wgames.py", 'chess_card',
   'FCARD = {}      # cid',
   'CCARD = {}      # cid -> message id of the last invitation to the group\'s chess\n\n\ndef chess_url(cid):\n    """the group\'s button into the mini app; None while the new chess is not installed"""\n    import sys\n    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("chess", "0") != "0"\n    me = (APP.get("ME") or {}).get("username")\n    return "https://t.me/%s?startapp=chessg_m%d" % (me, abs(int(cid))) if on and me else None\n\n\nasync def chess_card(bot, cid, u, url):\n    old = CCARD.pop(cid, 0)\n    if old:\n        await delete(bot, cid, old)\n    mid = await send(bot, cid, "♟ <b>شطرنج</b>\\n\\n%s شما را به بازی شطرنج دعوت می\u200cکند.\\n2 نفر · دیگران تماشا می\u200cکنند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))\n    if mid:\n        CCARD[cid] = mid\n\n\nFCARD = {}      # cid'),
  ("wgames.py", 'menu row',
   '    url = fisk_url(cid)\n    if url:\n        rows',
   '    url = chess_url(cid)\n    if url:\n        rows.insert(0, [P.B("شطرنج · 2 نفر", url=url, style="success")])\n    url = fisk_url(cid)\n    if url:\n        rows'),
  ("wgames.py", 'handle_text',
   '    if FISK_RX.match(tx) and tx.partition("@")',
   '    if CHESS_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):\n        url = chess_url(cid)\n        if not enabled(g) or not url:\n            return False\n        await APP["_del"](bot, cid, m.message_id)\n        if _rate(cid, 0, "chess", 30):\n            await chess_card(bot, cid, u, url)\n        return True\n    if FISK_RX.match(tx) and tx.partition("@")'),
 ],
 "oldchess": [
  ("games.js", 'old chess tile',
   '"#142e7a","chessLobby()",ax("chess"))',
   '"#142e7a","location.replace(\'/wk/?p=games\'+location.hash)",ax("chess"))'),
 ],
 "party": [
  ("wgames.py", 'word command',
   'CHESS_RX = re.compile(r"',
   'PWORD_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?کلمه[ \\u200c]?یابی(?:@\\w+)?[.!]?$")\nCHESS_RX = re.compile(r"'),
  ("wgames.py", 'party_url',
   'CCARD = {}      # cid',
   'PCARD = {}      # cid -> message id of the last invitation to the group\'s word game\n\n\ndef party_url(kind, cid):\n    """the group\'s button into the quiz or the word game of the mini app; None while that game is not installed"""\n    import sys\n    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get(kind, "0") != "0"\n    me = (APP.get("ME") or {}).get("username")\n    return "https://t.me/%s?startapp=%sg_m%d" % (me, kind, abs(int(cid))) if on and me else None\n\n\nasync def word_card(bot, cid, u, url):\n    old = PCARD.pop(cid, 0)\n    if old:\n        await delete(bot, cid, old)\n    mid = await send(bot, cid, "🔤 <b>کلمه\u200cیابی</b>\\n\\n%s شما را به بازی کلمه\u200cیابی دعوت می\u200cکند.\\nتا 6 نفر · همه یک کلمه، هر کس زودتر پیدا کند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))\n    if mid:\n        PCARD[cid] = mid\n\n\nCCARD = {}      # cid'),
  ("wgames.py", 'menu row',
   'icon="game")])\n    for i in range(0, len(MENU), 2):',
   'icon="game")])\n    two = [P.B(fa, url=party_url(k, cid), style="success") for k, fa in (("quiz", "مسابقه · تا 8 نفر"), ("word", "کلمه\u200cیابی · تا 6 نفر")) if party_url(k, cid)]\n    if two:\n        rows.append(two)\n    for i in range(0, len(MENU), 2):'),
  ("wgames.py", 'handle_text',
   '    if CHESS_RX.match(tx) and tx.partition("@")',
   '    if PWORD_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):\n        url = party_url("word", cid)\n        if not enabled(g) or not url:\n            return False\n        await APP["_del"](bot, cid, m.message_id)\n        if _rate(cid, 0, "pword", 30):\n            await word_card(bot, cid, u, url)\n        return True\n    if CHESS_RX.match(tx) and tx.partition("@")'),
 ],
 "oldquiz": [
  ("games.js", 'old quiz tile',
   '"#08502f","quizStart()",ax("quiz"))',
   '"#08502f","location.replace(\'/wk/?p=games\'+location.hash)",ax("quiz"))'),
 ],
 "oldword": [
  ("games.js", 'old word tile',
   '"#6e1446","wordStart()",ax("word"))',
   '"#6e1446","location.replace(\'/wk/?p=games\'+location.hash)",ax("word"))'),
 ],
}


def end(code, text):
    print(text[:300])
    raise SystemExit(code)


def main(app):
    src = {}
    for f in sorted({p[0] for ps in UNITS.values() for p in ps}):
        try:
            with open(os.path.join(app, f), "rb") as fh:
                src[f] = fh.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            end(1, "FIX7_FAIL %s cannot be read (%s), nothing written" % (f, type(e).__name__))
    new = dict(src)
    res = {"applied": [], "already": [], "skipped": []}
    for unit, pairs in UNITS.items():
        if all(new[f].count(b) == 1 for f, _n, _a, b in pairs) or any(all(new[f].count(b) == 1 for f, _n, _a, b in UNITS[u]) for u in LATER.get(unit, ())):
            res["already"].append(unit)
            print("  %s: already there" % unit)
            continue
        miss = next((n for f, n, a, b in pairs if new[f].count(a) != 1 or new[f].count(b)), None)
        if miss is None:
            trial = dict(new)
            for f, _n, a, b in pairs:
                trial[f] = trial[f].replace(a, b)
            try:
                if not all(trial[f].count(b) == 1 for f, _n, _a, b in pairs):
                    miss = "result"
                for f in {p[0] for p in pairs if p[0].endswith(".py")}:
                    compile(trial[f], f, "exec")
            except (SyntaxError, ValueError):
                miss = "compile"
        if miss is None:
            new = trial
            res["applied"].append(unit)
            print("  %s: put in (%d places)" % (unit, len(pairs)))
            continue
        if unit in REQUIRED:
            end(1, "FIX7_FAIL %s: the text at «%s» is different on this server, nothing written" % (unit, miss))
        why = NOT_NEEDED.get(unit)
        note = why[2] if why and why[1] in src[why[0]] else miss
        res["skipped"].append("%s(%s)" % (unit, note))
        print("  %s: left out (%s)" % (unit, note))
    todo = [f for f in src if new[f] != src[f]]
    tmp = []
    try:
        for f in todo:
            if f.endswith(".py"):
                compile(new[f], f, "exec")
        for f in todo:
            p = os.path.join(app, f)
            st = os.stat(p)
            tmp.append((p + ".fix7", p))
            with open(p + ".fix7", "wb") as fh:
                fh.write(new[f].encode("utf-8"))
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(p + ".fix7", st.st_mode & 0o7777)
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                os.chown(p + ".fix7", st.st_uid, st.st_gid)
        for a, b in tmp:
            os.replace(a, b)
    except Exception as e:
        for a, _b in tmp:
            if os.path.exists(a):
                os.remove(a)
        end(1, "FIX7_FAIL writing: %s" % type(e).__name__)
    end(0, "FIX7_OK " + " ".join("%s=%s" % (k, ",".join(v) or "-") for k, v in res.items()))


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        end(1, "FIX7_FAIL usage: patch_fix7.py APPDIR")
    main(sys.argv[1])
