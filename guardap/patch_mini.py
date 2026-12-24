"""WK_MINI_V1: web.py serves the new mini app (wmini.py: /wk/s, /wk/api/s/*, /wk/font/*).
Usage: patch_mini.py APP_DIR -> MINI_OK / already / FAIL"""
import os, re, sys
P = os.path.join(sys.argv[1], "web.py")
s = open(P, encoding="utf-8").read()
if "WK_MINI_V1" in s:
    print("MINI_OK already"); raise SystemExit
lines = s.split("\n")
hits = [i for i, l in enumerate(lines) if re.search(r'add_get\(\s*["\']/wk/api/me["\']', l)]
if len(hits) != 1:
    print("MINI_FAIL /wk/api/me route found %d times" % len(hits)); raise SystemExit(1)
i = hits[0]
ind = re.match(r"\s*", lines[i]).group(0)
block = [ind + "try:  # WK_MINI_V1",
         ind + "    import wmini as _wm",
         ind + "    _wm.install(app, globals())",
         ind + "except Exception as _e:",
         ind + "    import logging as _lg; _lg.getLogger('wk.web').warning('wmini: %s', _e)"]
lines[i:i] = block
out = "\n".join(lines)
compile(out, "web.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(out)
os.replace(P + ".new", P)
print("MINI_OK")
