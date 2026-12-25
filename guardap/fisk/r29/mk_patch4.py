"""patch_fix3.py (rev 28) + the units «fisk» and «oldfisk» = patch_fix4.py. The new texts stand before the ones of the mafia, so its unit stays whole"""
s = open('/home/claude/agents/r28/new/patch_fix3.py', encoding='utf-8').read()
W = [("commands", 'MAFIA_RX = re.compile(r"', 'FISK_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(ف[یيى]س[ \\u200c]?کو[تټ]|fiskot)(?:@\\w+)?[.!]?$", re.I)\nMAFIA_RX = re.compile(r"'),
 ("fisk_card", "MCARD = {}      # cid", '''FCARD = {}      # cid -> message id of the last invitation to the group's fiskot


def fisk_url(cid):
    """the group's button into the mini app; None while the new fiskot is not installed"""
    import sys
    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("fisk", "0") != "0"
    me = (APP.get("ME") or {}).get("username")
    return "https://t.me/%s?startapp=fiskg_m%d" % (me, abs(int(cid))) if on and me else None


async def fisk_card(bot, cid, u, url):
    old = FCARD.pop(cid, 0)
    if old:
        await delete(bot, cid, old)
    mid = await send(bot, cid, "🃏 <b>فیسکوت</b>\\n\\n%s شما را به بازی فیسکوت دعوت می‌کند.\\n4 نفر · 2 تیم · جای خالی را ربات پر می‌کند" % _ment(u.id, _name(u)), P.KB([[P.B("ورود به بازی", url=url, style="success")]]))
    if mid:
        FCARD[cid] = mid


MCARD = {}      # cid'''),
 ("menu row", "    url = mafia_url(cid)\n    if url:\n", '''    url = fisk_url(cid)
    if url:
        rows.insert(0, [P.B("فیسکوت · 4 نفر", url=url, style="success")])
    url = mafia_url(cid)
    if url:
'''),
 ("handle_text", '    if MAFIA_RX.match(tx) and tx.partition("@")', '''    if FISK_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):
        url = fisk_url(cid)
        if not enabled(g) or not url:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if _rate(cid, 0, "fisk", 30):
            await fisk_card(bot, cid, u, url)
        return True
    if MAFIA_RX.match(tx) and tx.partition("@")''')]
J = [("old card tile", '"#7a3e05","gameHome(\'court\')",ax("court"))', '"#7a3e05","location.replace(\'/wk/?p=games\'+location.hash)",ax("court"))')]
units = ''.join(' "%s": [\n%s ],\n' % (u, ''.join('  ("%s", %r,\n   %r,\n   %r),\n' % (f, n, a, b) for n, a, b in ps)) for u, f, ps in (("fisk", "wgames.py", W), ("oldfisk", "games.js", J)))
i = s.index('\n}\n', s.index('UNITS = {')); s = s[:i + 1] + units + s[i + 1:]; s = s.replace('patch_fix3.py', 'patch_fix4.py').replace('FIX3_', 'FIX4_').replace('.fix3"', '.fix4"').replace('comes with mini app rev 28.', 'comes with mini app rev 28; the card game fiskot: rev 29.')
assert 'fix3' not in s.lower(); open('new/patch_fix4.py', 'w', encoding='utf-8').write(s); compile(s, 'p', 'exec'); print('ok', len(s))
