import ast, re, sys
src = open(sys.argv[1], encoding="utf-8").read(); L = src.splitlines(); tree = ast.parse(src)
want = {"me", "group_info", "group_set", "index", "_auth", "auth", "_user", "check_init"}
for n in ast.walk(tree):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and (n.name in want or "initdata" in n.name.lower() or "init_data" in n.name.lower() or "verify" in n.name.lower()):
        print("=== %s (%d-%d)" % (n.name, n.lineno, n.end_lineno))
        seg = L[n.lineno - 1:n.end_lineno]
        if len(seg) > 110: seg = seg[:95] + ["   ... (%d more)" % (len(seg) - 100)] + seg[-5:]
        for l in seg: print(re.sub(r"[0-9]{6,12}:[A-Za-z0-9_-]{30,}", "<redacted>", l)[:150])
i = src.find("set_chat_menu_button")
