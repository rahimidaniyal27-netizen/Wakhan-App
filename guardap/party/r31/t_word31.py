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
    r, o = await say("کلمه‌یابی"); k = [x for x in o if x[0] == "sendMessage"]; ck(r is True and [x[0] for x in o] == ["_del", "sendMessage"], "the word goes, one card comes", r, o); t, b = k[0][1]["text"], k[0][1]["reply_markup"]["inline_keyboard"]; print(t, b); ck(b[0][0]["url"] == "https://t.me/WakhanGuardBot?startapp=wordg_m%d" % abs(CID) and "&lt;" not in t, "its button", b)
    r, o = await say("بازی کلمه‌یابی"); ck(r is True and [x[0] for x in o] == ["_del"], "again within 30 s: no second card", o)
    for w in ("کلمه یابی", "کلمهیابی", "/کلمه‌یابی", "بازی کلمه یابی.", "کلمه‌یابی@WakhanGuardBot"): wgames.RATE.clear(); r, o = await say(w); ck(r is True and "wordg_m" in str(o), "also: " + w, r, o)
    for w in ("کلمه‌یابی چیست", "بیا کلمه‌یابی کنیم", "کلمه", "کلمه‌یابی@otherbot"): wgames.RATE.clear(); r, o = await say(w); ck(not r and not o, "only talk: " + w, r, o)
    for w, g_ in (("مافیا", "mafiag"), ("فیسکوت", "fiskg"), ("شطرنج", "chessg"), ("لدو", "ludog")): wgames.RATE.clear(); r, o = await say(w); ck(g_ in str(o), "still: " + w)
    for w in ("مسابقه", "حدس کلمه"): wgames.RATE.clear(); wgames.GAME.pop(CID, None); r, o = await say(w); ck(r and "quizg" not in str(o) and "wordg" not in str(o) and o, "the group's own text game «%s» is still the one in the chat" % w, r, str(o)[:300])
    wgames.GAME.pop(CID, None); rows = wgames.menu_page(CID, 5)[1]["inline_keyboard"]; ck([[y["text"] for y in x] for x in rows[:5]] == [["مافیا · 4 تا 16 نفر"], ["فیسکوت · 4 نفر"], ["شطرنج · 2 نفر"], ["لدو · 2 تا 4 نفر"], ["کلمه‌یابی · تا 6 نفر", "مسابقه · تا 8 نفر"]] and "quizg_m" in rows[4][1]["url"] and "wordg_m" in rows[4][0]["url"], "the games menu", [[y["text"] for y in x] for x in rows[:6]])
    g = B.group(CID); g["s"]["games"] = 0; B.save(g); wgames.RATE.clear(); r, o = await say("کلمه‌یابی"); ck(not r and not o, "games switched off: nothing", r, o); g = B.group(CID); g["s"]["games"] = 1; B.save(g)
    v = wmini.GAMES_V.pop("word"); wgames.RATE.clear(); r, o = await say("کلمه‌یابی"); rows = wgames.menu_page(CID, 5)[1]["inline_keyboard"]; ck(not r and not o and [y["text"] for y in rows[4]] == ["مسابقه · تا 8 نفر"], "without the word game: no word, only the quiz button", r, o, rows[4]); wmini.GAMES_V["word"] = v
    print("DONE", BAD or "all green", flush=True); os._exit(bool(BAD))
asyncio.run(go())
