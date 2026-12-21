"""Lets the guard's web page serve ZemZema's pictures (data/zz_up/<uid>.jpg) at /wk/up/<uid>.jpg.
Usage: patch_zzweb.py APP_DIR -> ZZWEB_OK / ZZWEB_OK already / ZZWEB_SKIP <why>"""
import os, sys
P = os.path.join(sys.argv[1], "web.py")
s = open(P, encoding="utf-8").read()
if "WK_ZZ_UP" in s:
    print("ZZWEB_OK already"); raise SystemExit
A = "    c = UPHOTO.get(uid)\n    if not c or time.time() - c[0] > 21600:\n"
if s.count(A) != 1:
    print("ZZWEB_SKIP anchor found %d times" % s.count(A)); raise SystemExit
ADD = ("    try:  # WK_ZZ_UP: pictures written by @ZemZemaBot\n"
       "        import os as _zo\n"
       "        _zf = _zo.path.join(_zo.path.dirname(_zo.path.abspath(__file__)), \"data\", \"zz_up\", \"%d.jpg\" % uid)\n"
       "        if _zo.path.exists(_zf) and time.time() - _zo.path.getmtime(_zf) < 86400:\n"
       "            with open(_zf, \"rb\") as _fh:\n"
       "                return web.Response(body=_fh.read(), content_type=\"image/jpeg\", headers={\"Cache-Control\": \"max-age=3600\"})\n"
       "    except Exception:\n"
       "        pass\n")
s = s.replace(A, ADD + A)
compile(s, "web.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("ZZWEB_OK")
