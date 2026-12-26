"""word game: look at every screen"""
import sys
from pdev import *
W, HH, TAG = (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]) if len(sys.argv) > 3 else (390, 745, 'w')
async def typ(pg, w, enter=True):
    for c in w: await pg.p.locator('.k[data-v="%s"]' % c).click()
    if enter: await pg.p.locator('.k[data-v=enter]').click(); await pg.p.wait_for_timeout(250)
async def main():
    async with async_playwright() as p:
        b = await chrome(p); d = await Dev().start(); a = await Page.new(b, d, 0, W, HH); S = a.p.wait_for_timeout; await a.shot(TAG + '-home'); await a.tap('[data-a=make]'); await a.p.wait_for_selector('.lb'); r = d.room()
        await a.tap('.st[data-s="1"]'); [d.add(r, i, s) for i, s in ((1, 0), (2, 2), (4, 4), (5, 5))]; d.add(r, 8); w = await Page.new(b, d, 7, W, HH, start={'c': r['code']}, lang='ps'); await a.shot(TAG + '-lob1'); await a.tap('#bset'); await a.shot(TAG + '-set'); await a.shut()
        r['used'] += [x for x in M.wparty.D.WORDS['fa'] if x != 'آسمان']; await a.tap('[data-a=start]'); await S(600); await a.shot(TAG + '-ready'); await S(2900); g = r['g']; print('word', g['show'], g['word']); await typ(a, 'دوس', False); await a.shot(TAG + '-type')
        await a.p.locator('.k[data-v=enter]').click(); await a.shot(TAG + '-five', .15); await typ(a, 'تی'); d.do(d.uid(1), do='guess', w='باران'); d.do(d.uid(1), do='guess', w='انسان'); d.do(d.uid(2), do='guess', w='مسافر'); d.do(d.uid(4), do='guess', w='استاد'); d.do(d.uid(4), do='guess', w='اسمان'); [d.do(d.uid(5), do='guess', w='کتابی') for i in range(6)]
        await typ(a, 'ستاره'); await S(900); await a.shot(TAG + '-rows'); await w.shot(TAG + '-watch'); d.do(d.uid(8), do='say', text='کی زودتر پیدا می‌کند؟'); await typ(a, 'انسان'); await a.shot(TAG + '-say', .3); await typ(a, 'اسمان'); await S(1100); await a.shot(TAG + '-found')
        d.do(d.uid(1), do='guess', w='اسمان'); [d.do(d.uid(2), do='guess', w='کتابی') for i in range(5)]; await S(1900); await a.shot(TAG + '-over'); await w.shot(TAG + '-overw'); await a.tap('[data-a=hide]'); await a.shot(TAG + '-hid')
        print('errors', a.er, w.er, 'wide', [await x.p.evaluate('document.documentElement.scrollWidth-innerWidth') for x in (a, w)], 'sounds', await a.p.evaluate('mfPlayed')); await d.stop(); await b.close()
asyncio.run(main())
