import ast, re, sys
src = open(sys.argv[1], encoding="utf-8").read()
lines = src.splitlines()
tree = ast.parse(src)
want = []
for n in ast.walk(tree):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        body = "\n".join(lines[n.lineno - 1:n.end_lineno])
        if "abm" in n.name or re.search(r"\babm\b|abm_check|new_chat_title|new_chat_photo|delete_chat_photo|pinned_message", body):
            want.append((n.lineno, n.end_lineno, n.name))
want.sort()
print("py_lines=%d" % len(lines))
for a, b, name in want:
    print("=== %s (%d-%d)" % (name, a, b))
    seg = lines[a - 1:b]
    if len(seg) > 90:
        seg = seg[:60] + ["   ... (%d more lines)" % (len(seg) - 70)] + seg[-10:]
    for i, l in enumerate(seg):
        print(re.sub(r"[0-9]{6,12}:[A-Za-z0-9_-]{30,}", "<redacted>", l)[:150])
calls = [i + 1 for i, l in enumerate(lines) if "abm_check(" in l or "abm" in l and "logit" in l]
print("=== abm references at lines:", calls[:20])
for k in ("abm_on", "abm_off", "abm_hit", "abm_caught", "raid_on", "raid_off"):
    for i, l in enumerate(lines):
        if ('"%s"' % k) in l or ("'%s'" % k) in l:
            print("--- %s: %s" % (k, l.strip()[:140])); break
