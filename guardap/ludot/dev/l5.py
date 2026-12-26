"""the table page when things go badly: a board that never shows the game (the next tap asks for a fresh one), a board that was seen (the next tap only shows it again), and a next game
that begins while the last move of the game before is still on the glass"""
import sys, time
from ldev import *
BAD = []
def ck(x, m, *d): print('ok  ' if x else 'FAIL', m, *([] if x else d)); (None if x else BAD.append(m))
ALL = "[...(window._boards||[])]"; TOAST = "[document.querySelector('#toast').className,document.querySelector('#toast').textContent]"
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); M.K.RATE_N = 1e9
        a = await Page.new(b, d, 0, 390, 745); S = a.p.wait_for_timeout; await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lt.lobby'); r = d.room(); await a.tap('.yd.y0'); await S(250)
        o = await Page.new(b, d, 4, 360, 640, start={'c': r['code']}); await o.tap('.yd.y2'); await S(400)
        # ---- the board never comes
        await a.tap('[data-a=start]'); await a.p.wait_for_selector('.rdy'); mid = r['g']['mid']; d.link.m[mid].update(status='active', turn=0); t0 = time.time(); await S(6000)
        ck(await a.p.evaluate(ALL) == [mid] and (await a.p.evaluate(TOAST))[0] == '', 'six seconds without a board: nothing is said yet', await a.p.evaluate(TOAST)); await a.tap('[data-a=board]'); await S(300)
        ck(await a.p.evaluate(ALL) == [mid, mid], 'a tap that early only asks again, the board that is loading is left alone', await a.p.evaluate(ALL)); await S(15300); x = await a.p.evaluate(TOAST)
        ck(x[0] == 'on' and 'تخته باز نشد' in x[1], '15 s after the last asking and still nothing: it is said, with the way out', x); ck(await a.p.locator('[data-a=board]').count() == 1, 'the button is there'); await a.tap('[data-a=board]'); await S(300); x = await a.p.evaluate(ALL)
        ck(x == [mid, mid, None, mid], 'the tap after that takes the dead board away and asks for a fresh one', x); t1 = time.time()
        # ---- it comes now; later it is put away and asked for again: the same board, no fresh one
        await a.p.evaluate("window._bf('live')"); await S(400); await a.p.evaluate("window._bf('min')"); await S(max(0, 15600 - (time.time() - t1) * 1000)); await a.tap('[data-a=board]'); await S(300); x = await a.p.evaluate(ALL)
        ck(x == [mid, mid, None, mid, mid], 'a board that showed the game is only shown again', x); ck((await a.p.evaluate(TOAST))[0] == '', 'and nothing is said')
        # ---- the second phone never got its board and did not tap: after the end it sees the result at once
        await a.p.evaluate("window._bf('live')"); await S(300); m = d.link.m[mid]; m.update(status='finished', turn=None, home=[4, 0, 1, 0], rank=[0, 2], win=[0], why='normal'); await o.p.wait_for_selector('#res .rs', timeout=4000)
        ck(await a.p.locator('#res .rs').count() == 0, 'the one whose board is open still sees the last move'); n = len(await a.p.evaluate(ALL))
        # ---- and the next game begins within that pause
        e1 = d.do(o.uid, do='again'); e2 = d.do(a.uid, do='start'); await S(900); mid2 = r['g'].get('mid'); x = await a.p.evaluate(ALL)
        ck(not e1 and not e2 and r['phase'] == 'play' and mid2 and mid2 != mid, 'the next game began 1 s after the end', e1, e2, r['phase'])
        ck(x[n:] == [None, mid2], 'the board of the game before is taken away first, then the new one is asked for', x[n:]); ck(await a.p.locator('.rdy').count() == 1 and await a.p.locator('#res .rs').count() == 0, 'the table shows «آماده شوید», no result card')
        await S(3000); x2 = await a.p.evaluate(ALL); ck(x2 == x, 'the pause of the game before does not take the new board away', x2[n:]); d.link.m[mid2].update(status='active', turn=0); await a.p.evaluate("window._bf('live')"); await S(1300)
        ck(await a.p.locator('.rdy').count() == 0 and await a.p.locator('.yd.y0.tn').count() == 1, 'and the new game runs')
        for q in (a, o): ck(not [e for e in q.er if 'ERR_FAILED' not in e], 'no errors', q.er[:3])
        await d.stop(); await b.close(); print('BAD', BAD)
asyncio.run(main())
