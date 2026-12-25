# usage: RIG_APP=/home/claude/rig/real24|real25 /home/claude/rig/venv/bin/python /home/claude/rig/prove.py
import asyncio
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
async def _run():
    await main()
    import wmini; rev = wmini.MINI_REV; bad = 0
    def ck(ok, *n):
        nonlocal bad; bad += not ok; print("OK  " if ok else "FAIL", *n)
    U = "http://127.0.0.1:8798"; H = {"X-Init-Data": signed(OWN)}
    async with aiohttp.ClientSession() as s:
        async def get(p, h=H):
            async with s.get(U+p, headers=h) as r: return r.status, await r.text()
        st, t = await get("/wk/api/s/me"); n = len(json.loads(t).get("groups") or []) if st == 200 else 0; ck(st == 200 and n > 0, "me", st, "groups=%d" % n)
        st, t = await get("/wk/api/s/profile"); ck(st == 200, "profile", st)
        st, t = await get("/wk/api/s/me", {}); ck(st == 401, "me without login", st)
        if rev >= 25:
            st, t = await get("/wk/api/s/pc"); ck(st == 200 and "rooms" in t, "pc", st, t[:60])
        st, t = await get("/wk/"); ck("Wakhan Panel" in t, "/wk/ new panel", st, len(t))
        st, t = await get("/wk/?old=1"); ck(st == 200 and len(t) > 50000 and "Wakhan Panel" not in t, "/wk/?old=1 old page", st, len(t))
    print("rev", rev, "stubbed:", STUBBED, "RESULT", "PASS" if not bad else "%d FAIL" % bad)
    return bad
raise SystemExit(asyncio.run(_run()))
