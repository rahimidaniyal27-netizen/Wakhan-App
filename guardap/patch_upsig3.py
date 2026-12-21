"""Signed picture links v3: a separate address /wk/zp/<uid>.jpg?s=<signature>, outside the logged-in area
(/wk/up and /wk/api need login through wmanaged's middleware). Needs v2 (WK_UP_SIGNED2) for the helpers.
Usage: patch_upsig3.py APP_DIR -> UPSIG3_OK / UPSIG3_OK already / UPSIG3_FAIL <why>"""
import os, sys
P = os.path.join(sys.argv[1], "web.py")
s = open(P, encoding="utf-8").read()
if "WK_UP_SIGNED3" in s:
    print("UPSIG3_OK already"); raise SystemExit
if "WK_UP_SIGNED2" not in s:
    print("UPSIG3_FAIL v2 missing"); raise SystemExit(1)
ROUTE = '    app.router.add_get("/wk/up/{uid}.jpg", _up_signed_wrap(user_photo))\n'
if s.count(ROUTE) != 1:
    print("UPSIG3_FAIL route found %d times" % s.count(ROUTE)); raise SystemExit(1)
s = s.replace(ROUTE, ROUTE + '    app.router.add_get("/wk/zp/{uid}.jpg", _up_signed_wrap(_zp_unsigned))  # WK_UP_SIGNED3\n')
A = "def _up_signed_wrap(fallback):\n"
s = s.replace(A, "async def _zp_unsigned(req):  # WK_UP_SIGNED3: the public picture address answers only signed links\n"
                 "    raise web.HTTPNotFound()\n\n\n" + A)
compile(s, "web.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("UPSIG3_OK")
