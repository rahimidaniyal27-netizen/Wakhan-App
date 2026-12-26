"""the table page against the real table server (the match service is the stand-in, the board a stub that the test answers for): what the glass shows and what it asks the red page for"""
import sys
from ldev import *
BAD = []
def ck(x, m, *d): print('ok  ' if x else 'FAIL', m, *([] if x else d)); (None if x else BAD.append(m))
BRD = "[(window._boards||[]).length,window._board||null]"
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9; S = None
        a = await Page.new(b, d, 0, 390, 745); S = a.p.wait_for_timeout; await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lt.lobby'); r = d.room()
        ck(await a.p.locator('.yd.empty.can').count() == 4 and 'روی یک رنگ' in await a.text('.lh') and await a.p.locator('[data-a=start]').count() == 0, 'empty table: four colours to tap, no start')
        await a.tap('.yd.y3'); await S(300); ck(r['seats'][3]['uid'] == a.uid and 'دست‌کم 2' in await a.text('.lh'), 'I sit on yellow; one alone is told that two are needed', await a.text('.lh')); await a.tap('.yd.y0'); await S(300); ck(r['seats'][0]['uid'] == a.uid and r['seats'][3] is None, 'a tap on another free colour moves me')
        o = await Page.new(b, d, 4, 320, 568, start={'c': r['code']}, lang='en'); w = await Page.new(b, d, 6, 430, 932, start={'c': r['code']}, lang='ps', name='Zarghona Ahmadzai Wardak Long Name'); await o.tap('.yd.y2'); d.add(r, 2, 1); await S(500)
        ck(await o.p.locator('[data-a=start]').count() == 0 and 'Waiting for' in await o.text('.lh') and await w.text('.lh') == 'پر یوه رنګ ټک وکړه او کېنه', 'each phone in its language; only the host starts', await o.text('.lh'), await w.text('.lh'))
        for x in (a, o, w): ck(await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') == 0 and await x.p.evaluate("(()=>{const b=document.querySelector('.bd').getBoundingClientRect(),s=document.querySelector('#stage').getBoundingClientRect();return b.left>=s.left+20&&b.right<=s.right-20&&b.top>=s.top+60&&b.bottom<=s.bottom-40})()"), 'the board lies inside the stage with room around it (%d px wide)' % x.p.viewport_size['width'])
        await o.shot('t-lob-en'); await w.shot('t-lob-ps'); d.link.fail = 'busy'; await a.tap('[data-a=start]'); await S(500); ck('مشغول' in await a.text('#toast') and r['phase'] == 'lobby', 'a busy game server: told, nothing changes', await a.text('#toast')); d.link.fail = None
        await a.tap('[data-a=start]'); await a.p.wait_for_selector('.rdy'); await S(300); mid = r['g']['mid']; ba, bo, bw = [await x.p.evaluate(BRD) for x in (a, o, w)]; ck(ba == [1, mid] and bo == [1, mid] and bw == [0, None], 'who plays asks the red page for the board at once; who watches does not', ba, bo, bw)
        ck(await a.text('.lh') == '' and await a.p.locator('.rdy #cnt').count() == 1 and int(await a.text('.rdy #cnt')) in (3, 4), 'get ready with the seconds, once'); m = d.link.m[mid]; m.update(status='active', turn=2); await a.p.evaluate("window._bf('live')"); await o.p.evaluate("window._bf('live')"); await S(1300)
        ck(await a.p.locator('.rdy').count() == 0 and await w.p.locator('.yd.y2.tn').count() == 1 and 'وار' in await w.text('.lh') and await w.p.locator('.lw').count() == 1 and len(await w.text('.lw')) > 20, 'the watcher sees whose turn it is', await w.text('.lh')); await w.shot('t-watch-ps')
        m['home'] = [1, 0, 3, 0]; await S(1300); ck(await w.p.evaluate("[...document.querySelectorAll('.yd.y2 .pw i.on')].length") == 3 and await w.p.evaluate("[...document.querySelectorAll('.yd.y0 .pw i.on')].length") == 1, 'and how many pawns are home')
        await a.p.evaluate("window._bf('min')"); await S(300); ck(await a.p.locator('[data-a=board]').count() == 1, 'board put away: the way back is offered'); n = (await a.p.evaluate(BRD))[0]; await a.tap('[data-a=board]'); await S(200); ck((await a.p.evaluate(BRD)) == [n + 1, mid], 'a tap asks for the board again')
        # the service removes the English phone (missed turns): its board closes, it stays at the table
        d.link.out(m, 2); await S(1400); bo = await o.p.evaluate(BRD); ck(bo[1] is None and await o.p.locator('.yd.y2.gone').count() == 1 and 'out' in await o.text('.yd.y2 small') and await o.p.locator('[data-a=board]').count() == 0, 'removed by the game: the board is closed, the place says so', bo, await o.text('.yd.y2 small')); await o.shot('t-out-en')
        # the end while my board is open: the result waits until the last move was seen; for the others it comes at once
        await a.p.evaluate("window._bf('live')"); await S(16500); await a.p.evaluate("window._bf('over')"); await S(150)      # a long game (the 15 s of "it never came" are long over), and the board says "over" before the table knows
        m.update(status='finished', turn=None, home=[4, 2, 3, 0], rank=[0, 1, 2], win=[0], why='normal'); t0 = time.time(); await w.p.wait_for_selector('#res .rs', timeout=4000); tw = time.time() - t0; await a.p.wait_for_selector('#res .rs', timeout=8000); ta = time.time() - t0
        ck(tw < 2.2 and 2.3 < ta < 5, 'result: at once for the watcher (%.1f s), after the last move for the player (%.1f s)' % (tw, ta)); ck((await a.p.evaluate(BRD))[1] is None, 'then the board is closed'); ra = (await a.text('#res .rs')).replace('\n', ' '); ck('بردی' in ra and ra.index(NAMES[0]) < ra.index(NAMES[2]), 'I won, in the order of the places', ra)
        ro = (await o.text('#res .rs')).replace('\n', ' '); ck('won' in ro and 'left' in ro, 'the English phone reads who won and that it left', ro); await a.shot('t-over'); await o.shot('t-over-en'); await w.shot('t-over-ps')
        for x in (a, o, w): ck(await x.p.evaluate("(()=>{const c=document.querySelector('#res .rs').getBoundingClientRect();return c.left>=0&&c.right<=innerWidth&&c.bottom<=innerHeight})()"), 'the result card fits')
        ck(await o.p.locator('[data-a=again]').count() == 1 and await w.p.locator('[data-a=again]').count() == 0, 'who sat may ask for the next game, who watched may not'); await a.tap('[data-a=hide]'); await S(200); ck(await a.p.locator('#res .rs').count() == 0, 'the card can be put away to see the table'); await a.tap('[data-a=again]'); await a.p.wait_for_selector('.lt.lobby'); await S(400)
        ck(r['phase'] == 'lobby' and [x and x['uid'] for x in r['seats']] == [a.uid, d.uid(2), o.uid, None], 'next game: everybody still on the colour', [x and x['uid'] for x in r['seats']])
        # chat over the table, and leaving a running game
        d.do(d.uid(2), do='say', text='سلام به همه'); await S(900); ck('سلام به همه' in await a.text('#say'), 'a message shows over the table'); await a.tap('[data-a=start]'); await a.p.wait_for_selector('.rdy'); mid2 = r['g']['mid']; d.link.m[mid2].update(status='active', turn=0); await S(1200)
        await a.p.evaluate("window._bf('exit')"); await S(1900); ck('تخته باز نشد' in await a.text('#toast'), 'a board that did not open is said', await a.text('#toast'))
        await a.p.evaluate("window._back()"); await S(300); ck(await a.p.locator('#sheet [data-a=leave]').count() == 1 and 'مهره‌هایت' in await a.text('#sheet'), 'leaving a running game asks first, and says what it means'); await a.tap('#sheet [data-a=leave]'); await S(700)
        ck((await a.p.evaluate(BRD))[1] is None and await a.p.evaluate("!document.querySelector('#home').hidden") and 0 in d.link.m[mid2]['left'], 'left: board closed, first page, the game was told'); await w.p.evaluate("window._back()"); await S(500); ck(await w.p.evaluate("!document.querySelector('#home').hidden"), 'a watcher leaves without being asked')
        for x in (a, o, w): ck(not [e for e in x.er if 'ERR_FAILED' not in e], 'no errors', x.er[:3]); ck(await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') == 0, 'nothing sideways')
        await d.stop(); await b.close(); print('BAD', BAD)
import time
asyncio.run(main())
