"""page() of wmini.py with the real aiohttp: packed for those who ask, plain for others, 304 for the same page, new content after a change of the file"""
import ast, asyncio, gzip, os, tempfile
from aiohttp import web, ClientSession
from aiohttp.test_utils import TestServer
S = open(os.path.dirname(os.path.abspath(__file__)) + "/wmini.py", encoding="utf-8").read()
f = tempfile.NamedTemporaryFile("wb", suffix=".html", delete=False); f.write(b"<p>one</p>" * 500); f.close()
ns = dict(os=os, web=web, HTML=f.name, _PAGE={}); exec(next(ast.get_source_segment(S, n) for n in ast.parse(S).body if getattr(n, "name", "") == "page"), ns)
async def main():
    app = web.Application(); app.router.add_get("/wk/", ns["page"]); s = TestServer(app); await s.start_server()
    async with ClientSession(auto_decompress=False) as c:
        u = s.make_url("/wk/")
        async with c.get(u, headers={"Accept-Encoding": "gzip, br"}) as r: b = await r.read(); assert r.headers["Content-Encoding"] == "gzip" and gzip.decompress(b) == b"<p>one</p>" * 500 and r.headers["Content-Type"].startswith("text/html"); tag = r.headers["ETag"]
        async with c.get(u, headers={"Accept-Encoding": "identity"}) as r: assert await r.read() == b"<p>one</p>" * 500 and "Content-Encoding" not in r.headers
        for t in (tag, "W/" + tag):
            async with c.get(u, headers={"If-None-Match": t}) as r: assert r.status == 304
        open(f.name, "wb").write(b"two" * 9)
        async with c.get(u, headers={"If-None-Match": tag, "Accept-Encoding": "identity"}) as r: assert r.status == 200 and await r.read() == b"two" * 9
    await s.close(); os.unlink(f.name); print("RESULT page: OK")
asyncio.run(main())
