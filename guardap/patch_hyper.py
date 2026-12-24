"""Add the «هایپر ویژن» branch to bot.media_pipeline (WK_HYPER_V1). Usage: python3 patch_hyper.py /path/to/bot.py
Prints PATCH_OK / PATCH_OK already / PATCH_FAIL <reason>; writes only on success (atomic replace)."""
import os, re, sys

P = sys.argv[1]
s = open(P, encoding="utf-8").read()
if "WK_HYPER_V1" in s:
    print("PATCH_OK already"); raise SystemExit
needle = "results=await asyncio.gather(local(),semantic(),specialist(),return_exceptions=True)"
n = s.count(needle)
if n != 1:
    print("PATCH_FAIL gather line found %d times" % n); raise SystemExit(1)
line_start = s.rfind("\n", 0, s.index(needle)) + 1
indent = re.match(r"[ \t]*", s[line_start:]).group(0)
block = (indent + "async def _hyper():  # WK_HYPER_V1\n"
         + indent + "    import wkhyper\n"
         + indent + "    return await wkhyper.branch(bot,m,g,med)\n"
         + indent + "results=await asyncio.gather(local(),semantic(),specialist(),_hyper(),return_exceptions=True)")
s2 = s[:line_start] + block + s[line_start + len(indent) + len(needle):]
compile(s2, P, "exec")
open(P + ".new", "w", encoding="utf-8").write(s2)
os.replace(P + ".new", P)
print("PATCH_OK")
