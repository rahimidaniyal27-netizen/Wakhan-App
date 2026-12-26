"""the app's own board as a still picture for the table: asks the app's renderer for its SVG (nothing is redrawn here)"""
import asyncio, json, subprocess, sys, time
from playwright.async_api import async_playwright
ROOT = '/home/claude/agents/r31/app31/wkgames/ludo'
async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8791', '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = await b.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)[:200]))
            await pg.goto('http://127.0.0.1:8791/games-ui/index.html')
            svg = await pg.evaluate("""async () => { const m = await import('./renderers/ludo-v54.js'); const g = await (await fetch('./assets/ludo-geometry.json')).json(); return [m.boardSVG(new Set([0,1,2,3]), m.mapGeometry(g)), m.boardSVG(new Set([0,2]), m.mapGeometry(g)), Object.keys(g)]; }""")
            print(er, svg[2], len(svg[0]), len(svg[1])); open('board4.svg', 'w').write(svg[0]); open('board2.svg', 'w').write(svg[1])
            await pg.set_viewport_size({'width': 640, 'height': 640}); await pg.set_content('<body style="margin:0;background:#123"><div style="width:600px;height:600px;margin:20px">' + svg[0] + '</div><style>svg{width:100%;height:100%}</style>'); await pg.screenshot(path='board4.png'); await b.close()
    finally: srv.terminate()
asyncio.run(main())
