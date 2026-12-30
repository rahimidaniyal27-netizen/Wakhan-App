"""rev 42: purchase page for people without a plan, closing and cleaning by button, reason of every removal + put back, pictures in reports and stats. python3 patch.py (once, on rev 41)"""
import os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
def edit(f, L):
    s = open(D + f, encoding="utf-8").read()
    for a, b in L:
        assert s.count(a) == 1, (f, a[:90], s.count(a)); s = s.replace(a, b)
    open(D + f, "w", encoding="utf-8").write(s)
edit("wcare.py", [('    k = k or ""\n    return k.startswith(("lock:"', '    k = k or ""\n    if "porn" in k:\n        return False\n    return k.startswith(("lock:"'),
 ("    X.SEEN.append(seen)\n", '    try:\n        import wlog\n        wlog.CMD_FA.setdefault("clean", ("trash", "بیرون کردن اضافی‌ها"))\n    except Exception:\n        pass\n    X.SEEN.append(seen)\n'),
 ('LOCKS = {k: True for k in ("text", "voice")}\n', '')])
edit("wkx.py", [('PARTS = ("wfun", "wtools", "wtrust", "whelp")', 'PARTS = ("wfun", "wtools", "wtrust", "whelp", "wcare")'), ("REV = 3\n", "REV = 4\n")])
edit("wmini.py", [
 ("MINI_REV = 41", "MINI_REV = 42"),
 ('            if cat and c_ != cat:\n                continue\n', '            if cat and (not _is_removed(k) if cat == "del" else c_ != cat):\n                continue\n'),
 ('"html": body, "uid": r["user_id"], "undo": und})', '"html": body, "uid": r["user_id"], "undo": und,\n                        "pic": _pic_v(r["user_id"]) if r["user_id"] and r["user_id"] > 0 else "", "nm": wlog._name(cid, r["user_id"]) if cat == "del" else "",\n                        "why": re.sub(r"<[^>]+>", "", body.split(" — ")[0]).strip() if cat == "del" else ""})'),
 ('"uid": e["victim"],\n                            "undo"', '"uid": e["victim"], "pic": _pic_v(e["victim"]) if e["victim"] else "",\n                            "undo"'),
 ('    out.sort(key=lambda x: -x["ts"])\n    out = out[:40]\n', '    out.sort(key=lambda x: -x["ts"])\n    out = out[:40]\n    try:\n        import wcare\n        wcare.attach(cid, out, "purge" in rights or role in ("developer", "owner", "assistant"))\n    except Exception as e:\n        _log("undo list: %s" % type(e).__name__)\n'),
 ('            it["html"] = await _t(it["html"], lang)\n', '            it["html"] = await _t(it["html"], lang)\n            if it.get("why"):\n                it["why"] = await _t(it["why"], lang)\n'),
 ('            reports.append({"id": r["id"],', '            reports.append({"pic": _pic_v(r["target_id"]) if (r["target_id"] or 0) > 0 else "", "id": r["id"],'),
 ('            cases.append({"id": r["id"],', '            cases.append({"pic": _pic_v(r["actor"]) if (r["actor"] or 0) > 0 else "", "id": r["id"],'),
 ('            it.update(t=hm, day=day, can=', '            it.update(pic=_pic_v(it["uid"]) if (it["uid"] or 0) > 0 else "", t=hm, day=day, can='),
 ('                top.append({"uid": r["user_id"],', '                top.append({"pic": _pic_v(r["user_id"]) if r["user_id"] > 0 else "", "uid": r["user_id"],'),
 ('        out.append({"uid": int(i), "name": nm or', '        if not last:\n            when = "پیش از فهرست"                        # known from the bot of before: nobody wrote down when\n        out.append({"uid": int(i), "name": nm or'),
 ('# ---------------- api: review queue ----------------\n', '''async def api_clean(req):
    """close / open the group and clean it (wcare): GET what there is, POST one action"""
    u = await _user(req)
    g, cid = await _group(req, u)
    import wcare
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if req.method == "GET":
        return J(await wcare.page(_bot(), cid, u["id"], rights, role))
    try:
        d = await req.json()
        assert isinstance(d, dict)
    except Exception:
        raise web.HTTPBadRequest()
    if not (W["sub_of"](g) or {}).get("active") and str(d.get("action")) not in ("open", "auto_del"):
        return J({"ok": False, "error": "no_plan"}, 403)
    from aiogram.types import User
    a, st = await wcare.act(_bot(), cid, User(id=u["id"], is_bot=False, first_name=str(u.get("first_name") or u["id"])), rights, role, d)
    return J(a, st)


async def api_msgback(req):
    """puts a message back that the guard removed by mistake"""
    u = await _user(req)
    g, cid = await _group(req, u)
    import wcare
    rights, role = await P.rights_of(_bot(), cid, u["id"])
    if "purge" not in rights and role not in ("developer", "owner", "assistant"):
        raise web.HTTPForbidden()
    try:
        i = int((await req.json()).get("id"))
    except Exception:
        raise web.HTTPBadRequest()
    bad = await wcare.put_back(_bot(), cid, u["id"], i)
    return J({"ok": not bad, "error": bad or ""}, 200 if not bad else 409)


# ---------------- api: review queue ----------------
'''),
 ('    app.router.add_get("/wk/api/s/g/{cid}/queue", api_queue)\n', '    app.router.add_get("/wk/api/s/g/{cid}/clean", api_clean)\n    app.router.add_post("/wk/api/s/g/{cid}/clean", api_clean)\n    app.router.add_post("/wk/api/s/g/{cid}/msgback", api_msgback)\n    app.router.add_get("/wk/api/s/g/{cid}/queue", api_queue)\n'),
])
edit("mini.html", [
 # pictures
 ("avc(r.name, r.id)", "avc(r.name, r.uid || r.id, r.pic)"), ("avc(v.name, v.id)", "avc(v.name, v.uid || v.id, v.pic)"), ("avc(c.actor_name, c.id)", "avc(c.actor_name, c.actor || c.id, c.pic)"),
 ("+ '</span>' + avc(t.name, t.uid), '<span dir=\"auto\">'", "+ '</span>' + avc(t.name, t.uid, t.pic), '<span dir=\"auto\">'"),
 ("<div class=\"hi\">' + I(it.ic || \"log\") + '</div><div class=\"tx\">' + it.html + '</div>'", "<div class=\"hi\">' + I(it.ic || \"log\") + (it.pic ? '<img src=\"' + h(it.pic) + '\" alt=\"\" onerror=\"this.remove()\">' : '') + '</div><div class=\"tx\">' + it.html + '</div>'"),
 # the ways in
 ("  const rows = QK.filter(k => q[k[0]]).map(", "  x += '<div class=\"ls\">' + rw(pic(\"lock\"), h(T(\"cl_t\")), h(T(\"cl_s\")), CV, \"openClean()\") + rw(pic(\"trash\"), h(T(\"dl_t\")), h(T(\"dl_s\")), CV, \"openDeleted()\") + '</div>';\n  const rows = QK.filter(k => q[k[0]]).map("),
 # purchase page
 ("  if (!g) {\n    x += '<div class=\"card\"><div class=\"row gpick\"", "  if (!g) {\n    x += salesTop(null) + salesPrices() + '<div class=\"bts c1\"><span class=\"bt s\" style=\"padding:12px\" onclick=\"addGroup()\">' + h(T(\"sh_new\")) + '</span></div>';\n    if (d.groups.length) x += '<div class=\"card\"><div class=\"row gpick\""),
 ("+ '</small></div><span class=\"chev\">›</span></div></div><div class=\"shint\">' + h(T(\"sh_hint\")) + '</div>';\n    box.innerHTML = x; payBar(); return;", "+ '</small></div><span class=\"chev\">›</span></div></div>';\n    box.innerHTML = x + salesHow() + salesAsk(); payBar(); return;"),
 ("  x += groupCard(g, subLine(g), \"sh_this\"", "  const buy = !(g.sub || {}).active && !(g.sub || {}).wait; if (buy) x += salesTop(g);\n  x += groupCard(g, subLine(g), \"sh_this\""),
 ("+ h(T(\"sh_apply\")) + '</span></div>' : '') + '</div>';\n  box.innerHTML = x; payBar();", "+ h(T(\"sh_apply\")) + '</span></div>' : '') + '</div>';\n  if (buy) x += salesHow() + salesAsk();\n  box.innerHTML = x; payBar();"),
 ("const iso = t => jdate(t);\n", open(D + "care42/sales.js", encoding="utf-8").read() + "const iso = t => jdate(t);\n"),
 ("function tlCat(c) {", open(D + "care42/clean.js", encoding="utf-8").read() + "function tlCat(c) {"),
 ("</style>", open(D + "care42/care.css", encoding="utf-8").read() + "</style>"),
])
TX = [l.split("|") for l in open(D + "care42/texts.txt", encoding="utf-8").read().strip().split("\n")]
assert all(len(t) == 4 for t in TX), [t for t in TX if len(t) != 4]
s = open(D + "wmini.py", encoding="utf-8").read(); a = 'UI = {"vc_t"'; assert s.count(a) == 1
import json
s = s.replace(a, "UI = {" + ", ".join("%s: %s" % (json.dumps(k), json.dumps(f, ensure_ascii=False)) for k, f, _, _ in TX) + ',\n      "vc_t"'); open(D + "wmini.py", "w", encoding="utf-8").write(s)
edit("wmini_tr.py", [("sh_own|", "\n".join("%s|%s|%s" % (k, p, e) for k, _, p, e in TX) + "\nsh_own|")])
