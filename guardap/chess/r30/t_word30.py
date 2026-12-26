"""the word «شطرنج» in a group and the button in the games menu"""
import sys, os
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
exec(open("/home/claude/agents/r28/tl.py", encoding="utf-8").read())
ACTIVE0 = B.active
async def go():
    await main()
    import wgames, wpanel, wmini
    wgames.P = wpanel; wgames.APP.update(vars(B)); OUTM = []; NS = types.SimpleNamespace
    async def api(bot, m, **k): OUTM.append((m, k)); return True, {"message_id": 70 + len(OUTM)}
    async def dele(*a): OUTM.append(("_del", a))
    old, wpanel.api = wpanel.api, api; wgames.APP["_del"] = wpanel.APP["_del"] = dele; wgames.APP["ME"] = B.ME
    def msg(cid, tx): return NS(bot=B.BOT, chat=NS(id=cid, type="supergroup"), from_user=NS(id=5, first_name="ارشاد <b>", last_name=None, is_bot=False), message_id=9, text=tx, reply_to_message=None, sender_chat=None, photo=None, sticker=None, entities=None)
    async def say(tx, cid=CID, n0=0): n = len(OUTM); r = await wpanel.handle_text(msg(cid, tx)); return r, [(a, k) for a, k in OUTM[n:]]
    r, o = await say("شطرنج"); k = [x for x in o if x[0] == "sendMessage"]; ck(r is True and [x[0] for x in o] == ["_del", "sendMessage"], "the word goes, one card comes", r, o); t, b = k[0][1]["text"], k[0][1]["reply_markup"]["inline_keyboard"]; print(t, b); ck("&lt;" not in t and "<b>" not in t.split("شما")[0].split("</b>", 1)[1], "the name is clean"); ck(b[0][0]["url"] == "https://t.me/WakhanGuardBot?startapp=chessg_m%d" % abs(CID), "its button", b)
    r, o = await say("بازی شطرنج"); ck(r is True and [x[0] for x in o] == ["_del"], "again within 30 s: no second card", o)
    for w in ("/chess", "Chess", "/chess@WakhanGuardBot", "!شطرنج", " بازی\u200c شطرنج"): wgames.RATE.clear(); r, o = await say(w); ck(r is True and "sendMessage" in [x[0] for x in o], "also: " + w, r, o)
    for w in ("شطرنج بلدی", "بیا شطرنج بازی کنیم", "بازی شطرنج؟", "/chess@otherbot"): wgames.RATE.clear(); r, o = await say(w); ck(not r and not o, "only talk: " + w, r, o)
    for w, g_ in (("مافیا", "mafiag"), ("فیسکوت", "fiskg")): wgames.RATE.clear(); r, o = await say(w); ck(g_ in str(o), "still: " + w)
    rows = wgames.menu_page(CID, 5)[1]["inline_keyboard"]; ck([x[0]["text"] for x in rows[:4]] == ["مافیا · 4 تا 16 نفر", "فیسکوت · 4 نفر", "شطرنج · 2 نفر", "لدو · 2 تا 4 نفر"], "the games menu", [[y["text"] for y in x] for x in rows])
    g = B.group(CID); g["s"]["games"] = 0; B.save(g); wgames.RATE.clear(); r, o = await say("شطرنج"); ck(not r and not o, "games switched off: nothing", r, o); g = B.group(CID); g["s"]["games"] = 1; B.save(g)
    v = wmini.GAMES_V.pop("chess"); wgames.RATE.clear(); r, o = await say("شطرنج"); ck(not r and not o and "chessg" not in str(wgames.menu_page(CID, 5)[1]), "without the new chess: no word, no button"); wmini.GAMES_V["chess"] = v
    print("DONE", BAD or "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
