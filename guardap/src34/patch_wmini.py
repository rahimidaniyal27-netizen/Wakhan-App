# Makes wmini.py rev 34 out of rev 33 (the file as committed) and adds the new interface texts to wmini.py and wmini_tr.py.
# Every replacement must fit exactly once; otherwise nothing is written.
import subprocess, sys, json, ast
REPO = '/home/claude/new36/repo'
BASE = '97dbc94bc4b37ede5582e23f4602aef49b1adb16'
src = subprocess.check_output(['git', '-C', REPO, 'show', BASE + ':guardap/wmini.py']).decode()
tr = subprocess.check_output(['git', '-C', REPO, 'show', BASE + ':guardap/wmini_tr.py']).decode()
def rep(a, b, s=None):
    global src
    t = src if s is None else s
    assert t.count(a) == 1, (a[:70], t.count(a))
    t = t.replace(a, b)
    if s is None: src = t
    return t
rep('MINI_REV = 33\n', 'MINI_REV = 37\n')
# the page travels packed (a quarter of the size) and is not sent again while the phone still has the same one
a = src.index('async def page(req):'); b = src.index('\n\n\n', a)
src = src[:a] + '''_PAGE = {}


async def page(req):
    try:
        st = os.stat(HTML)
        key = (st.st_mtime_ns, st.st_size)
        if _PAGE.get("key") != key:
            import gzip
            import hashlib
            body = open(HTML, "rb").read()
            _PAGE.update(key=key, body=body, gz=gzip.compress(body, 9), tag='"%s"' % hashlib.sha256(body).hexdigest()[:20])
    except Exception:
        return web.Response(text="not ready", status=503)
    h = {"Cache-Control": "no-cache, max-age=0", "ETag": _PAGE["tag"], "Vary": "Accept-Encoding"}
    if _PAGE["tag"].strip('"') in (req.headers.get("If-None-Match") or ""):
        return web.Response(status=304, headers=h)
    if "gzip" in (req.headers.get("Accept-Encoding") or "").lower():
        return web.Response(body=_PAGE["gz"], content_type="text/html", charset="utf-8", headers={**h, "Content-Encoding": "gzip"})
    return web.Response(body=_PAGE["body"], content_type="text/html", charset="utf-8", headers=h)''' + src[b:]
rep('GAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkgames")\n', 'GAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkgames")\nART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wkart")      # the pictures of the page itself (rev 34): beside the games, so an update of the games leaves them alone\n')
rep('        with open(os.path.join(GAMES_DIR, k, "VERSION")) as f:\n', '        with open(os.path.join(ART_DIR if k == "art" else os.path.join(GAMES_DIR, k), "VERSION")) as f:\n')
rep('    root = os.path.join(GAMES_DIR, k)\n', '    root = ART_DIR if k == "art" else os.path.join(GAMES_DIR, k)\n')
rep('    GAMES_V["ui"] = _game_version("ui")\n', '    GAMES_V["ui"] = _game_version("ui")\n    GAMES_V["art"] = _game_version("art")      # the pictures of the page itself (rev 34)\n')
# ---- queue: one count per kind
a = src.index('def _queue_n(cid):'); b = src.index('\n\n\n', a)
src = src[:a] + '''def _queue_counts(cid):
    """what waits for a decision, per kind (the home page shows one row for each)"""
    now = int(time.time())
    out = {"joins": 0, "reports": 0, "vision": 0, "cases": 0}
    with B.db() as c:
        for key, q, args in (("joins", "select count(*) from wk_join where chat_id=? and state in ('manual','open') and ts>=?", (cid, now - 2 * 86400)),
                             ("reports", "select count(*) from wk_report where chat_id=? and status='open'", (cid,)),
                             ("vision", "select count(*) from wk_review where chat_id=? and status='gray' and action like 'hv:%' and ts>=?", (cid, now - 7 * 86400)),
                             ("cases", "select state from wk_abm_case where chat_id=? and ts>=?", (cid, now - 86400))):
            try:
                if key == "cases":
                    for r in c.execute(q, args).fetchall():
                        try:
                            st = json.loads(r[0]) if r[0] else {}
                        except Exception:
                            st = {}
                        if "ok" not in st and "dm" not in st:
                            out[key] += 1
                else:
                    out[key] += c.execute(q, args).fetchone()[0]
            except Exception:
                pass
    return out


def _queue_n(cid):
    return sum(_queue_counts(cid).values())


_MCNT = {}


async def _member_count(cid):
    """how many people are in the group: asked from Telegram at most every 10 minutes, and the page never waits longer than 3 seconds for it"""
    v = _MCNT.get(cid)
    if v and v[0] > time.time():
        return v[1]
    try:
        n = int(await asyncio.wait_for(_bot().get_chat_member_count(cid), 3))
    except Exception as e:
        _log("member count: %s" % type(e).__name__)
        n = v[1] if v else 0
    if len(_MCNT) > 500:
        _MCNT.clear()
    _MCNT[cid] = (time.time() + (600 if n else 60), n)
    return n


def _is_vip(cid, uid):
    """«ویژه»: free from the locks. Kept by the bot's own module; unknown = no"""
    try:
        import wexceptions as we
        return bool(we.special(cid, uid))
    except Exception:
        return False


async def _adm_roles(cid):
    """{user id: (owner | senior | admin, name)} without asking Telegram again when the list is younger than 5 minutes"""
    v = P._ADMS.get(cid)
    mp = v[1] if v and time.time() - v[0] < 300 else await _fresh_admins(cid)
    sen = set(P.APP["group"](cid)["s"].get("seniors") or [])
    out = {}
    for a in (mp or {}).values():
        if a.user.is_bot:
            continue
        st = getattr(a.status, "value", a.status)
        out[a.user.id] = ("owner" if st == "creator" else "senior" if a.user.id in sen else "admin", ((a.user.first_name or "") + " " + (a.user.last_name or "")).strip()[:40], a.user.username or "")
    return out


def _warn_map(c, cid):
    for q in ("select user_id, n from wakhan_manual_warns where chat_id=? and n>0", "select user_id, n from warns where chat_id=? and n>0"):
        try:
            return {int(r[0]): int(r[1]) for r in c.execute(q, (cid,))}
        except Exception:
            continue
    return {}


async def api_members(req):
    """the members page: the three busiest people of the last 7 days and a list (all = last seen first / admins / warned), 30 at a time.
    Names and counts are the bot's own records; nobody is asked from Telegram one by one."""
    u = await _user(req)
    g, cid = await _group(req, u)
    f = req.query.get("f") or "all"
    q = (req.query.get("q") or "").strip().lstrip("@")[:40].lower()
    try:
        off = max(0, min(5000, int(req.query.get("off") or 0)))
    except Exception:
        off = 0
    now = int(time.time())
    day7 = time.strftime("%Y-%m-%d", time.gmtime(now - 7 * 86400 + 16200))
    got = await _gather([_adm_roles(cid), _member_count(cid)])
    roles, count = got[0] or {}, got[1] or 0
    try:
        import wstats
        wstats.flush()
    except Exception:
        pass
    rows, top, more = [], [], False
    with B.db() as c:
        try:
            top = [(int(r[0]), int(r[1] or 0), r[2] or "") for r in c.execute("select user_id, sum(n) s, max(name) from wk_stat_user where chat_id=? and day>=? group by user_id order by s desc limit 3", (cid, day7)) if r[1]]
        except Exception:
            top = []
        warns = _warn_map(c, cid)

        def seen(ids):
            out = {}
            ids = list(ids)
            for i in range(0, len(ids), 400):
                part = ids[i:i + 400]
                try:
                    for r in c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and user_id in (%s)" % ",".join("?" * len(part)), [cid] + part):
                        out[int(r[0])] = (r[1] or "", r[2] or "", int(r[3] or 0))
                except Exception:
                    break
            return out
        if f in ("admins", "warned"):
            ids = list(roles) if f == "admins" else sorted(warns, key=lambda x: -warns[x])[:300]
            sn = seen(ids)
            for i in ids:
                nm, un, ts = sn.get(i, ("", "", 0))
                if i in roles:
                    nm, un = roles[i][1] or nm, roles[i][2] or un
                rows.append([i, nm, un, ts])
            if q:
                rows = [r for r in rows if q in (r[1] or "").lower() or q in (r[2] or "").lower() or q == str(r[0])]
            if f == "admins":
                rows.sort(key=lambda r: ({"owner": 0, "senior": 1}.get(roles[r[0]][0], 2), r[1]))
            more = len(rows) > off + 30
            rows = rows[off:off + 30]
        else:
            try:
                if q and q.isdigit() and len(q) >= 5:
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and user_id=?", (cid, int(q)))
                elif q:
                    like = "%" + q.replace("\\\\", "\\\\\\\\").replace("%", "\\\\%").replace("_", "\\\\_") + "%"      # a name may hold % or _ : they are looked for as they stand
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? and (name like ? escape '\\\\' or username like ? escape '\\\\') order by ts desc limit 31 offset ?", (cid, like, like, off))
                else:
                    cur = c.execute("select user_id, name, username, ts from wk_seen where chat_id=? order by ts desc limit 31 offset ?", (cid, off))
                rows = [[int(r[0]), r[1] or "", r[2] or "", int(r[3] or 0)] for r in cur]
            except Exception as e:
                _log("members: %s" % type(e).__name__)
                rows = []
            more = len(rows) > 30
            rows = rows[:30]
        m7 = {}
        ids = [r[0] for r in rows]
        if ids:
            try:
                for r in c.execute("select user_id, sum(n) from wk_stat_user where chat_id=? and day>=? and user_id in (%s) group by user_id" % ",".join("?" * len(ids)), [cid, day7] + ids):
                    m7[int(r[0])] = int(r[1] or 0)
            except Exception:
                pass
        tn = seen([t[0] for t in top])
    import wlog
    out = [{"uid": i, "name": nm or (("@" + un) if un else "") or wlog._name(cid, i) or str(i), "username": un, "m7": m7.get(i, 0), "warns": warns.get(i, 0),
            "role": roles[i][0] if i in roles else "member", "vip": _is_vip(cid, i)} for i, nm, un, _ts in rows]
    return J({"count": count, "admins": len(roles), "warned": len(warns), "warn_max": int(g["s"].get("warn_max", 3)), "more": more, "off": off, "f": f,
              "top": [{"uid": i, "n": n, "name": (tn.get(i) or ("",))[0] or nm or str(i), "pic": _user_pic(i)} for i, n, nm in top], "rows": out})

''' + src[b + 3:]
rep('    got = await _gather([_admins(cid), _listed(cid, "mute"), _listed(cid, "ban"), P._me(_bot(), cid)])\n',
    '    got = await _gather([_admins(cid), _listed(cid, "mute"), _listed(cid, "ban"), P._me(_bot(), cid), _member_count(cid)])\n    _qc = _queue_counts(cid)\n')
rep('"queue_n": _queue_n(cid),', '"queue_n": sum(_qc.values()), "queue": _qc, "members": got[4] or 0,')
rep('d["locks"] = [{"k": lk, "label": await _t(fa, lang), "v": P.lock_state(s, lk)} for lk, fa, _ic, _pg in P.LK]',
    'd["locks"] = [{"k": lk, "label": await _t(fa, lang), "v": P.lock_state(s, lk), "ic": _ic} for lk, fa, _ic, _pg in P.LK]')
# ---- member card: last seen, title, vip, picture
rep('''    can = {"mute": "mute" in rights or boss, "ban": "ban" in rights or boss, "warn": "warn" in rights or boss, "kick": "ban" in rights or boss}
''', '''    can = {"mute": "mute" in rights or boss, "ban": "ban" in rights or boss, "warn": "warn" in rights or boss, "kick": "ban" in rights or boss}
    lang_ = _pref_lang(u["id"]) or _lang(cid)
    last = ""
    if seen and seen["ts"]:
        _hm, _d, _iso = _when(cid, int(seen["ts"]), now)
        last = (_d if lang_ == "fa" else await _t(_d, lang_)) + " " + _hm
    lvl = {}
    if xp is not None:
        try:
            cur_, nxt_ = B.title_of(lang_ if lang_ in ("ps", "en") else "fa", xp)
            lvl = {"title": cur_[1], "next": nxt_[1] if nxt_ else "", "left": max(0, nxt_[0] - xp) if nxt_ else 0,
                   "pct": 100 if not nxt_ else max(2, min(99, int((xp - cur_[0]) * 100 / max(1, nxt_[0] - cur_[0]))))}
        except Exception:
            lvl = {}
''')
rep('''"viol": cats_, "can": {k: (v and not protected) for k, v in can.items()}, "protected": protected,''',
    '''"viol": cats_, "can": {k: (v and not protected) for k, v in can.items()}, "protected": protected, "last": last, "lvl": lvl, "vip": _is_vip(cid, uid), "pic": _user_pic(uid),''')
rep('"gv": GAMES_V,', '"gv": GAMES_V, "help": getattr(B, "OWNER_USER", "") or "",')
rep('    app.router.add_get("/wk/api/s/g/{cid}/member", api_member)\n', '    app.router.add_get("/wk/api/s/g/{cid}/member", api_member)\n    app.router.add_get("/wk/api/s/g/{cid}/members", api_members)\n')
# ---- rev 37: groups first; live admins; the people of the bot for the staff; pictures in the lists
S37 = {}
for part in open('/home/claude/new36/m34/srv37.py', encoding='utf-8').read().split('#@@ ')[1:]:
    k, body = part.split('\n', 1); S37[k] = body
rep('def _tables():\n    with B.db() as c:\n', S37['people'])
rep('async def _menu_for_chat(bot, chat_id):\n', S37['start'])
rep('        asyncio.get_running_loop().create_task(_menu_for_chat(bot, chat_id))\n', '        asyncio.get_running_loop().create_task(_menu_for_chat(bot, chat_id))\n        _spawn(("st", chat_id), _start_seen(bot, chat_id))\n')
rep('    uid = u["id"]\n    gs = []\n    sub_of = W["sub_of"]\n', '    uid = u["id"]\n    _seen_person(uid, ((u.get("first_name") or "") + " " + (u.get("last_name") or "")).strip(), u.get("username") or "", "app")\n    gs = []\n    sub_of = W["sub_of"]\n')
rep('"role": role, "lang": g["lang"], "photo": _photo_url(cid)})\n', '"role": role, "lang": g["lang"], "photo": _photo_url(cid), "queue": _queue_counts(cid) if len(gs) < 40 else {}, "members": (_MCNT.get(cid) or (0, 0))[1]})\n'
    '        if len(gs) <= 20 and not (_MCNT.get(cid) or (0, 0))[0] > time.time():\n            _spawn(("mc", cid), _member_count(cid))            # the number of members is there at the next look; nobody waits for it\n')
rep('# ---------------- api: admins (rights / senior / demote) ----------------\n', S37['admins'])
rep('    if act == "senior":\n', S37['tg'])
rep('    app.router.add_post("/wk/api/s/g/{cid}/admin", api_admin)\n', '    app.router.add_post("/wk/api/s/g/{cid}/admin", api_admin)\n    app.router.add_get("/wk/api/s/g/{cid}/admins", api_admins)\n    app.router.add_get("/wk/api/s/staff/people", api_staff_people)\n')
rep('"role": roles[i][0] if i in roles else "member", "vip": _is_vip(cid, i)} for i, nm, un, _ts in rows]', '"role": roles[i][0] if i in roles else "member", "vip": _is_vip(cid, i), "pic": _pic_v(i)} for i, nm, un, _ts in rows]')
rep('joins.append({"uid": r["user_id"], "name": info["name"],', 'joins.append({"pic": _pic_v(r["user_id"]), "uid": r["user_id"], "name": info["name"],')
# ---- new interface texts: fa in wmini.UI, ps / en in wmini_tr._UI
NEW = json.load(open('/home/claude/new36/m34/texts.json', encoding='utf-8'))      # {key: [fa, ps, en]}
old_ui = None
for n in ast.walk(ast.parse(src)):
    if isinstance(n, ast.Assign) and any(getattr(x, 'id', '') == 'UI' for x in n.targets): old_ui = ast.literal_eval(n.value)
clash = [k for k in NEW if k in old_ui]; assert not clash, clash
for k, v in NEW.items(): assert len(v) == 3 and all(isinstance(x, str) and x and '|' not in x and '\n' not in x for x in v), k
rep('UI = {"d_today": "امروز",', 'UI = {' + ', '.join('%s: %s' % (json.dumps(k), json.dumps(v[0], ensure_ascii=False)) for k, v in NEW.items()) + ',\n      "d_today": "امروز",')
for line in ("امروز|نن|Today", "دیروز|پرون|Yesterday"):
    assert ("\n" + line.split("|")[0] + "|") not in tr
la = tr.index('_LAB = """\n'); lb = tr.index('\n"""', la)
tr = tr[:lb] + "\nامروز|نن|Today\nدیروز|پرون|Yesterday" + tr[lb:]
a = tr.index('_UI = """\n'); b = tr.index('\n"""', a)
tr = tr[:b] + '\n' + '\n'.join('%s|%s|%s' % (k, v[1], v[2]) for k, v in NEW.items()) + tr[b:]
compile(src, 'wmini.py', 'exec'); compile(tr, 'wmini_tr.py', 'exec')
open(REPO + '/guardap/wmini.py', 'w', encoding='utf-8').write(src); open(REPO + '/guardap/wmini_tr.py', 'w', encoding='utf-8').write(tr)
print('wmini.py rev 36 written,', len(NEW), 'new texts')
