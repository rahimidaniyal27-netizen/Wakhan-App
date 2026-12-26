"""patch_fix4.py (rev 29) + the units «chess» and «oldchess» = patch_fix5.py. The new texts stand before the ones of the card game, so its unit stays whole"""
s = open('/home/claude/agents/r29/new/patch_fix4.py', encoding='utf-8').read()
W = [("commands", 'FISK_RX = re.compile(r"', 'CHESS_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(شطرنج|chess)(?:@\\w+)?[.!]?$", re.I)\nFISK_RX = re.compile(r"'),
 ("chess_card", "FCARD = {}      # cid", '''CCARD = {}      # cid -> message id of the last invitation to the group's chess


def chess_url(cid):
    """the group's button into the mini app; None while the new chess is not installed"""
    import sys
    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("chess", "0") != "0"
    me = (APP.get("ME") or {}).get("username")
    return "https://t.me/%s?startapp=chessg_m%d" % (me, abs(int(cid))) if on and me else None


async def chess_card(bot, cid, u, url):
    old = CCARD.pop(cid, 0)
    if old:
        await delete(bot, cid, old)
    mid = await send(bot, cid, "♟ <b>شطرنج</b>\\n\\n%s شما را به بازی شطرنج دعوت می‌کند.\\n2 نفر · دیگران تماشا می‌کنند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))
    if mid:
        CCARD[cid] = mid


FCARD = {}      # cid'''),
 ("menu row", "    url = fisk_url(cid)\n    if url:\n        rows", '''    url = chess_url(cid)
    if url:
        rows.insert(0, [P.B("شطرنج · 2 نفر", url=url, style="success")])
    url = fisk_url(cid)
    if url:
        rows'''),
 ("handle_text", '    if FISK_RX.match(tx) and tx.partition("@")', '''    if CHESS_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):
        url = chess_url(cid)
        if not enabled(g) or not url:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if _rate(cid, 0, "chess", 30):
            await chess_card(bot, cid, u, url)
        return True
    if FISK_RX.match(tx) and tx.partition("@")''')]
J = [("old chess tile", '"#142e7a","chessLobby()",ax("chess"))', '"#142e7a","location.replace(\'/wk/?p=games\'+location.hash)",ax("chess"))')]
units = ''.join(' "%s": [\n%s ],\n' % (u, ''.join('  ("%s", %r,\n   %r,\n   %r),\n' % (f, n, a, b) for n, a, b in ps)) for u, f, ps in (("chess", "wgames.py", W), ("oldchess", "games.js", J)))
i = s.index('\n}\n', s.index('UNITS = {')); s = s[:i + 1] + units + s[i + 1:]; s = s.replace('patch_fix4.py', 'patch_fix5.py').replace('FIX4_', 'FIX5_').replace('.fix4"', '.fix5"').replace('the card game fiskot: rev 29.', 'the card game fiskot: rev 29; chess: rev 30.')
assert 'fix4' not in s.lower(); open('new/patch_fix5.py', 'w', encoding='utf-8').write(s); compile(s, 'p', 'exec'); print('ok', len(s))
