# keeps the rig server (8799 + proxy 8798) running until killed
import asyncio
exec(open("/home/claude/rig/head.py", encoding="utf-8").read())
async def _run():
    await main(); print("rig up, app =", APPDIR, flush=True); await asyncio.Event().wait()
asyncio.run(_run())
