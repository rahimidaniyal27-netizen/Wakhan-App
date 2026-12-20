"""Security fixes 2. Usage: patch_sec2.py APP_DIR EDITS_JSON -> SEC2_OK / SEC2_OK already / SEC2_FAIL
raid lock kept in the database (restart-safe, restores the group's own permissions); supergroup upgrade keeps
settings, subscription and history; ambiguous drug words need a sale/contact sign; faster sqlite writes"""
import json, os, sys
APP, EJ = sys.argv[1], sys.argv[2]
E = json.load(open(EJ, encoding="utf-8"))
files = {"bot": "bot.py", "nsfw": "nsfw.py"}
src = {k: open(os.path.join(APP, f), encoding="utf-8").read() for k, f in files.items()}
if "WK_SEC_V2" in src["bot"]:
    print("SEC2_OK already"); raise SystemExit
for k, pairs in E.items():
    s = src[k]
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print("SEC2_FAIL %s: before-text found %d times: %r" % (files[k], n, a[:60])); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, files[k], "exec")
    src[k] = s
for k, s in src.items():
    p = os.path.join(APP, files[k])
    open(p + ".new", "w", encoding="utf-8").write(s)
    os.replace(p + ".new", p)
print("SEC2_OK")
