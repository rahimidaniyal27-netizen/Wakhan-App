"""patch_fix5.py (rev 30) + the units «party», «oldquiz» and «oldword» = patch_fix6.py"""
s = open('/home/claude/agents/r30/new/patch_fix5.py', encoding='utf-8').read()
W = [("word command", 'CHESS_RX = re.compile(r"', 'PWORD_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?کلمه[ \\u200c]?یابی(?:@\\w+)?[.!]?$")\nCHESS_RX = re.compile(r"'),
 ("party_url", "CCARD = {}      # cid", '''PCARD = {}      # cid -> message id of the last invitation to the group's word game


def party_url(kind, cid):
    """the group's button into the quiz or the word game of the mini app; None while that game is not installed"""
    import sys
    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get(kind, "0") != "0"
    me = (APP.get("ME") or {}).get("username")
    return "https://t.me/%s?startapp=%sg_m%d" % (me, kind, abs(int(cid))) if on and me else None


async def word_card(bot, cid, u, url):
    old = PCARD.pop(cid, 0)
    if old:
        await delete(bot, cid, old)
    mid = await send(bot, cid, "🔤 <b>کلمه‌یابی</b>\\n\\n%s شما را به بازی کلمه‌یابی دعوت می‌کند.\\nتا 6 نفر · همه یک کلمه، هر کس زودتر پیدا کند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))
    if mid:
        PCARD[cid] = mid


CCARD = {}      # cid'''),
 ("menu row", 'icon="game")])\n    for i in range(0, len(MENU), 2):', '''icon="game")])
    two = [P.B(fa, url=party_url(k, cid), style="success") for k, fa in (("quiz", "مسابقه · تا 8 نفر"), ("word", "کلمه‌یابی · تا 6 نفر")) if party_url(k, cid)]
    if two:
        rows.append(two)
    for i in range(0, len(MENU), 2):'''),
 ("handle_text", '    if CHESS_RX.match(tx) and tx.partition("@")', '''    if PWORD_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):
        url = party_url("word", cid)
        if not enabled(g) or not url:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if _rate(cid, 0, "pword", 30):
            await word_card(bot, cid, u, url)
        return True
    if CHESS_RX.match(tx) and tx.partition("@")''')]
J = {"oldquiz": [("old quiz tile", '"#08502f","quizStart()",ax("quiz"))', '"#08502f","location.replace(\'/wk/?p=games\'+location.hash)",ax("quiz"))')],
     "oldword": [("old word tile", '"#6e1446","wordStart()",ax("word"))', '"#6e1446","location.replace(\'/wk/?p=games\'+location.hash)",ax("word"))')]}
units = ''.join(' "%s": [\n%s ],\n' % (u, ''.join('  ("%s", %r,\n   %r,\n   %r),\n' % (f, n, a, b) for n, a, b in ps)) for u, f, ps in [("party", "wgames.py", W)] + [(u, "games.js", ps) for u, ps in J.items()])
i = s.index('\n}\n', s.index('UNITS = {')); s = s[:i + 1] + units + s[i + 1:]; s = s.replace('patch_fix5.py', 'patch_fix6.py').replace('FIX5_', 'FIX6_').replace('.fix5"', '.fix6"').replace('chess: rev 30.', 'chess: rev 30; quiz and word game: rev 31.')
assert 'fix5' not in s.lower(); open('new/patch_fix6.py', 'w', encoding='utf-8').write(s); compile(s, 'p', 'exec'); print('ok', len(s))
