"""patch_fix1.py (rev 26) + the units «group» and «oldgames» = patch_fix2.py, the in-place part of rev 27"""
s = open('/home/claude/mb/repo/guardap/patch_fix1.py', encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
W = [("commands", 'STOP_RX = re.compile(', 'LUDO_RX = re.compile(r"^[/!]?(لدو|لودو|لیدو|ludo)(?:@\\w+)?$", re.I)\nSTOP_RX = re.compile('),
 ("menu_page", "def menu_page(cid, uid):\n", '''LCARD = {}      # cid -> message id of the last invitation to the group's ludo


def ludo_url(cid):
    """the group's button into the mini app; None while the ludo is not installed"""
    import sys
    on = getattr(sys.modules.get("wmini"), "GAMES_V", {}).get("ludo", "0") != "0"
    me = (APP.get("ME") or {}).get("username")
    return "https://t.me/%s?startapp=ludog_m%d" % (me, abs(int(cid))) if on and me else None


async def ludo_card(bot, cid, u, url):
    old = LCARD.pop(cid, 0)
    if old:
        await delete(bot, cid, old)
    mid = await send(bot, cid, "%s <b>لدو</b>\\n\\n%s شما را به لدو دعوت می‌کند.\\n2 تا 4 نفر · با صدا و چت" % (P.E("game", "🎲"), _ment(u.id, _name(u))), P.KB([[P.B("ورود به بازی", url=url, style="success", icon="game")]]))
    if mid:
        LCARD[cid] = mid


def menu_page(cid, uid):
'''),
 ("menu rows", "    rows = []\n    for i in range(0, len(MENU), 2):\n", "    rows = []\n    url = ludo_url(cid)\n    if url:\n        rows.append([P.B(\"لدو · 2 تا 4 نفر\", url=url, style=\"success\", icon=\"game\")])\n    for i in range(0, len(MENU), 2):\n"),
 ("handle_text", "    mt = DICE_RX.match(tx)\n    hit = mt or", '''    if LUDO_RX.match(tx):
        url = ludo_url(cid)
        if not enabled(g) or not url:
            return False
        await APP["_del"](bot, cid, m.message_id)
        if _rate(cid, 0, "ludo", 30):
            await ludo_card(bot, cid, u, url)
        return True
    mt = DICE_RX.match(tx)
    hit = mt or''')]
O = 'renderArena=function(){if(tg&&tg.BackButton)tg.BackButton.hide();stopPoll();rmStop();QS=null;WS=null;CH=null;RM=null;\n const grid=a=>'      # the last of the three definitions is the one in force
J = [("renderArena", O, """/* WK_ONE_GAME rev 27: opened from a tile of the red page this page starts that one game (the page draws itself several times while it loads: only the first
   time starts it), and every way back, by a tap or by Telegram's button, leads to the red page */
const ONEG={mafia:()=>gameHome("mafia"),court:()=>gameHome("court"),chess:()=>chessLobby(),quiz:()=>quizStart(),word:()=>wordStart(),voice:()=>voiceView()}[new URLSearchParams(location.search).get("g")],ONEX=()=>location.replace("/wk/?p=games"+location.hash);
let ONES=0,ONEU=0;if(ONEG){addEventListener("click",()=>{ONEU=1;setTimeout(()=>{ONEU=0},0)},true);try{tg.BackButton.onClick(()=>{if(PAGE==="arena")ONEX()})}catch(e){}}
""" + O.replace('{if(tg', '{if(ONEG){if(ONES&&ONEU){stopPoll();rmStop();return ONEX()}if(!ONES){ONES=1;ONEG()}return}if(tg', 1)),
     ("old ludo tile", """"#7a1426","gameHome('ludo')",ax("ludo"))""", """"#7a1426","location.replace('/wk/?p=games'+location.hash)",ax("ludo"))""")]
units = ' "group": [\n' + ''.join('  ("wgames.py", %r,\n   %r,\n   %r),\n' % (n, a, b) for n, a, b in W) + ' ],\n "oldgames": [\n' + ''.join('  ("games.js", %r,\n   %r,\n   %r),\n' % (n, a, b) for n, a, b in J) + ' ],\n}\n'
i = s.index('\n}\n', s.index('UNITS = {')); s = s[:i + 1] + units + s[i + 3:]
rep('                for f in {p[0] for p in pairs}:\n                    compile(trial[f], f, "exec")', '                for f in {p[0] for p in pairs if p[0].endswith(".py")}:\n                    compile(trial[f], f, "exec")')
rep('        for f in todo:\n            compile(new[f], f, "exec")', '        for f in todo:\n            if f.endswith(".py"):\n                compile(new[f], f, "exec")')
s = s.replace('patch_fix1.py APPDIR', 'patch_fix2.py APPDIR').replace('FIX1_', 'FIX2_').replace('.fix1"', '.fix2"')
rep('"""WAKHAN Guard: the checked repairs of web.py, bot.py, wmedia_review.py and wexceptions.py (comes with mini app rev 26).', '"""WAKHAN Guard: the checked repairs of web.py, bot.py, wmedia_review.py and wexceptions.py (rev 26), and the ludo\'s entrance in the group\n(wgames.py) and in the old games page (games.js); comes with mini app rev 27.')
open('new/patch_fix2.py', 'w', encoding='utf-8').write(s); compile(s, 'patch_fix2.py', 'exec'); print('ok', len(s))
