"""patch_fix2.py (rev 27) + the units «mafia», «oldmafia» and «menu16» = patch_fix3.py, the in-place part of rev 28.
The new units never touch a text of the older ones: whether a unit is in place is decided by finding its whole new text, also on a second run."""
s = open('/home/claude/mb/repo/guardap/patch_fix2.py', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
W = [("commands", "MENU_RX = re.compile(", 'MAFIA_RX = re.compile(r"^[/!]?(?:بازی[ \\u200c]+)?(ماف[یيى]ا|mafia)(?:@\\w+)?[.!]?$", re.I)\nMENU_RX = re.compile('),
 ("mafia_card", "# ---------------- one menu for everything ----------------\n", '''MCARD = {}      # cid -> message id of the last invitation to the group's mafia


def mafia_url(cid):
    """the group's button into the mini app; None while the new mafia is not installed"""
    import sys
    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("mafia", "0") != "0"
    me = (APP.get("ME") or {}).get("username")
    return "https://t.me/%s?startapp=mafiag_m%d" % (me, abs(int(cid))) if on and me else None


async def mafia_card(bot, cid, u, url):
    old = MCARD.pop(cid, 0)
    if old:
        await delete(bot, cid, old)
    mid = await send(bot, cid, "%s <b>مافیا</b>\\n\\n%s شما را به بازی مافیا دعوت می‌کند.\\n4 تا 16 نفر · با صدا و چت" % (P.E("mafia", "🕵️"), _ment(u.id, _name(u))), P.KB([[P.B("ورود به بازی", url=url, style="success", icon="mafia")]]))
    if mid:
        MCARD[cid] = mid


# ---------------- one menu for everything ----------------
'''),
 ("menu row", '    rows.append([P.B("برترین‌های بازی", "wp:G:m:lb", None, "stats")])\n', '''    url = mafia_url(cid)
    if url:
        rows.insert(0, [P.B("مافیا · 4 تا 16 نفر", url=url, style="success", icon="mafia")])
    rows.append([P.B("برترین‌های بازی", "wp:G:m:lb", None, "stats")])
'''),
 ("handle_text", "    if MENU_RX.match(tx):\n        if not enabled(g):\n", '''    if MAFIA_RX.match(tx) and tx.partition("@")[2].rstrip(".!").lower() in ("", str((APP.get("ME") or {}).get("username") or "").lower()):      # /mafia@somebody_else is not for us
        url = mafia_url(cid)
        if not enabled(g) or not url:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if _rate(cid, 0, "mafia", 30):
            await mafia_card(bot, cid, u, url)
        return True
    if MENU_RX.match(tx):
        if not enabled(g):
''')]
J = [("old mafia tile", '"#2a1670","gameHome(\'mafia\')",ax("mafia"))', '"#2a1670","location.replace(\'/wk/?p=games\'+location.hash)",ax("mafia"))'),
     ("people fa", 'mafia:"4 تا 15 نفر",', 'mafia:"4 تا 16 نفر",'), ("people ps", 'mafia:"4 تر 15 کسان",', 'mafia:"4 تر 16 کسان",'), ("people en", 'mafia:"4–15 players",', 'mafia:"4–16 players",')]
M = [("people fa", "<b>مافیا</b> 4 تا 15 نفر، نقش مخفی", "<b>مافیا</b> 4 تا 16 نفر، نقش مخفی"), ("people ps", "<b>مافیا</b> 4 تر 15 کسان، پټ رول", "<b>مافیا</b> 4 تر 16 کسان، پټ رول"),
     ("people en", "<b>Mafia</b> 4–15 players, secret roles", "<b>Mafia</b> 4–16 players, secret roles")]
units = ''.join(' "%s": [\n%s ],\n' % (u, ''.join('  ("%s", %r,\n   %r,\n   %r),\n' % (f, n, a, b) for n, a, b in ps)) for u, f, ps in (("mafia", "wgames.py", W), ("oldmafia", "games.js", J), ("menu16", "wmenu.py", M)))
i = s.index('\n}\n', s.index('UNITS = {')); s = s[:i + 1] + units + s[i + 1:]
s = s.replace('patch_fix2.py APPDIR', 'patch_fix3.py APPDIR').replace('FIX2_', 'FIX3_').replace('.fix2"', '.fix3"')
rep('and the ludo\'s entrance in the group\n(wgames.py) and in the old games page (games.js); comes with mini app rev 27.', 'the ludo\'s entrance in the group\n(wgames.py) and in the old games page (games.js) (rev 27), and the same for the mafia, with 16 instead of 15 people in the texts (wmenu.py too);\ncomes with mini app rev 28.')
assert 'fix2' not in s.lower(), [l for l in s.split('\n') if 'fix2' in l.lower()]
open('new/patch_fix3.py', 'w', encoding='utf-8').write(s); compile(s, 'patch_fix3.py', 'exec'); print('ok', len(s))
