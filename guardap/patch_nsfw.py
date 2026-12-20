"""Apply the anti-porn upgrade to nsfw.py in place (before/after pairs; every 'before' must exist exactly once).
Usage: python3 patch_nsfw.py /path/to/nsfw.py   -> prints PATCH_OK or PATCH_FAIL <reason>; writes only on success."""
import sys
P = sys.argv[1]
s = open(P, encoding="utf-8").read()
if "import wkvision" in s:
    print("PATCH_OK already"); raise SystemExit
PAIRS = [
    ('REVISION = "wakhan-strict-visual-media-v20"',
     'REVISION = "wakhan-ensemble-v21"'),
    ("""            from nudenet import NudeDetector
            _DET = NudeDetector()
    return _DET""",
     """            from nudenet import NudeDetector
            _DET = NudeDetector()
    try:
        import wkvision
        wkvision.ready()
    except ImportError:
        pass
    return _DET"""),
    ("""        if category and math.isfinite(score) and 0<=score<=1 and score>out.get(category,0):out[category]=score
    return out""",
     """        if category and math.isfinite(score) and 0<=score<=1 and score>out.get(category,0):out[category]=score
    try:
        import wkvision
    except ImportError:
        return out
    return wkvision.enrich(path,out)"""),
    ("""def verdict(scores,level):
    thresholds=LEVELS.get(""",
     """def verdict(scores,level):
    try:
        import wkvision
        if wkvision.ready():return wkvision.verdict(scores,level)
    except ImportError:
        pass
    thresholds=LEVELS.get("""),
]
for a, b in PAIRS:
    n = s.count(a)
    if n != 1:
        print(f"PATCH_FAIL before-text found {n} times: {a[:50]!r}"); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, P, "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
import os
os.replace(P + ".new", P)
print("PATCH_OK")
