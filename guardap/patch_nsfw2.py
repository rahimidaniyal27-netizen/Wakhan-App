"""Second small edit to nsfw.py: every media starts a fresh deep-check budget (wkvision.begin)."""
import os, sys
P = sys.argv[1]
s = open(P, encoding="utf-8").read()
if "wkvision.begin()" in s:
    print("PATCH2_OK already"); raise SystemExit
a = """def classify_images(images,kind,level):
    folder=tempfile.mkdtemp(prefix='wk_infer_')"""
b = """def classify_images(images,kind,level):
    try:
        import wkvision
        wkvision.begin()
    except ImportError:
        pass
    folder=tempfile.mkdtemp(prefix='wk_infer_')"""
if s.count(a) != 1:
    print(f"PATCH2_FAIL before-text found {s.count(a)} times"); raise SystemExit(1)
s = s.replace(a, b)
compile(s, P, "exec")
open(P + ".new", "w", encoding="utf-8").write(s); os.replace(P + ".new", P)
print("PATCH2_OK")
