import sys, asyncio, json
sys.dont_write_bytecode = True; sys.path.insert(0, "/home/claude/agents/base")
from mock import *
D = "/home/claude/agents/games2/"
S = {"1-khana": "", "2-mafia-roz": "gxMafia()", "3-mafia-shab": "gxMafia(1)", "4-shatranj": "gxChess()", "5-ludo": "gxLudo()", "6-fiskot": "gxCourt()"}
async def main(w, h, only):
    async with async_playwright() as p:
        b = await launch(p); M = Mock(html=D + "mini_games2.html")
        for n, js in S.items():
            if only and not any(o in n for o in only): continue
            pg = await M.open(b, w, h); await pg.evaluate("go('games')"); await pg.wait_for_timeout(150)
            if js: await pg.evaluate(js)
            await pg.wait_for_timeout(700); await pg.screenshot(path=D + "namuna-%s%s.png" % (n, "" if w == 390 else "-%d" % w)); print(n, pg.errs, await pg.evaluate("document.documentElement.scrollWidth")); await pg.context.close()
        await b.close()
asyncio.run(main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]))
