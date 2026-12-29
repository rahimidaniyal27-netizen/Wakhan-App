"""WAKHAN Guard — teach the bot (owner, 29.12.2026): reply to a gif / sticker / picture / video that the bot did not recognise and say what it is.

  «پورنه»  (also «مواده», «خشونته», «اسلحه است», «نفرته»)  the message goes and the file is remembered as bad
  «خرابه»  asks which kind first: the word is also said in ordinary talk, so nothing is deleted before a button is pressed
  «سالمه»  the file is remembered as fine and is left alone from now on

Who and where: the bot's maker and his assistants teach every group (scope 0), the owner of a group and the admins who may delete or ban teach their own
group only. In the bot's private chat the maker and the assistants can do the same with a file they send there.
What is remembered: the exact file (wk_teach) and how it looks (wk_hv_mem, the memory of Hyper Vision), so a copy that was sent anew is found too. Flat frames
(all black, all white) are never remembered: every video has them. «برگردان» takes a lesson back completely.
No picture is kept, sent or copied by this module."""
import asyncio, io, json, re, time
import numpy as np

TEACH_REV = 1
APP = {}
P = H = None
LOOK = .94                              # look-alikes of a taught file: stricter than MEM_SIM, nobody else checks them
SAME = .985                             # an older, opposite lesson about the same picture
FRAMES = 3
CATS = ("porn", "violence", "drugs", "weapon", "hate")
FA = {"porn": "پورن", "violence": "خشونت", "drugs": "مواد مخدر", "weapon": "اسلحه", "hate": "نفرت"}
SAY = {"پورنه": "porn", "پورن است": "porn", "پورن هست": "porn", "خشونته": "violence", "خشونت است": "violence", "مواده": "drugs", "مواد است": "drugs",
       "اسلحه است": "weapon", "اسلحه هست": "weapon", "نفرته": "hate", "نفرت است": "hate", "porn": "porn", "پورن دی": "porn"}
ASK = {"خرابه", "خراب است", "خراب هست", "خراب دی", "mark bad"}
FINE = {"سالمه", "سالم است", "سالم هست", "روغ دی", "mark ok"}


def tables():
    with APP["db"]() as c:
        c.execute("create table if not exists wk_teach(scope integer, k text, cat text, actor integer, ts integer, primary key(scope, k))")
        c.execute("create table if not exists wk_teach_log(id integer primary key autoincrement, scope integer, chat_id integer, mid integer, actor integer, "
                  "cat text, state text, data text, ts integer)")


def word(t):
    """-> ("bad", cat) / ("ask", "") / ("clean", "") / None; the whole message has to be the word"""
    t = P._norm(t or "").rstrip("!.؟? ").lower()
    if t in SAY:
        return "bad", SAY[t]
    return ("ask", "") if t in ASK else ("clean", "") if t in FINE else None


def _staff(uid):
    if uid == APP.get("OWNER"):
        return True
    try:
        import wstaff
        return bool(wstaff.is_staff(uid))
    except Exception:
        return False


async def allowed(bot, chat_id, uid):
    """-> scope this person teaches (0 = every group), None = may not"""
    if _staff(uid):
        return 0
    if chat_id > 0:
        return None
    rights, role = await P.rights_of(bot, chat_id, uid)
    return chat_id if role in ("owner", "senior") or (role and {"ban", "purge"} & set(rights or ())) else None


# ---------------- what is known ----------------
def known(cid, keys, pack=None):
    """-> (cat, scope) of a taught file or pack; the group's own lesson comes before the general one"""
    ks = [k + ":" + a for k, a in keys] + (["pack:" + pack] if pack else [])
    if not ks:
        return None
    with APP["db"]() as c:
        r = c.execute("select cat, scope from wk_teach where scope in (0, ?) and k in (%s) order by scope limit 1" % ",".join("?" * len(ks)), (cid, *ks)).fetchone()
    return (r[0], int(r[1])) if r else None


async def check(bot, m, g, med):
    """first step of wkhyper.branch. True = it was a taught file and it is gone"""
    import wexceptions as E
    st = getattr(m, "sticker", None)
    hit = known(g["id"], E.media_keys(m), getattr(st, "set_name", None) if st else None)
    if not hit or not wanted(g, *hit):
        return False
    return await H.act(bot, m, g, med, {"cat": hit[0], "action": "delete", "score": 1.0, "top": "taught", "child": 0.0, "sure": True})


def wanted(g, cat, scope):
    """a general lesson does not overrule a group that switched this kind off"""
    if scope != 0:
        return True
    if cat == "porn":
        return bool(APP["porn_on"](g))
    return cat not in H.KEY or (H.enabled(g["s"]) and H.setting(g["s"], cat) != "off")


# ---------------- lessons ----------------
def _flat(im):
    return float(np.asarray(im.convert("L").resize((64, 64)), np.float32).std()) < 12


async def _looks(bot, med):
    """embeddings of up to FRAMES different, not flat frames"""
    if not med or not H.ready():
        return []
    import nsfw
    from PIL import Image
    try:
        images = await asyncio.wait_for(nsfw.read_images(bot, med[0], med[1], med[2]), 60)
    except Exception as e:  # noqa: BLE001
        P._log("teach: media unreadable (%s)" % type(e).__name__)
        return []

    def work():
        n = len(images); out = []
        for i in dict.fromkeys(int(round(x)) for x in np.linspace(0, n - 1, min(n, 8))) if n else ():
            d = images[i]
            im = H._rgb(Image.open(io.BytesIO(d) if isinstance(d, (bytes, bytearray)) else d))
            if _flat(im):
                continue
            e = np.asarray(H._embed_arr(H._arr(im)), np.float32)
            if all(float(e @ x) < SAME for x in out):
                out.append(e)
            if len(out) >= FRAMES:
                break
        return out
    try:
        return await asyncio.to_thread(work)
    except Exception as e:  # noqa: BLE001
        P._log("teach: picture not read (%s)" % type(e).__name__)
        return []


def _new(scope, chat, mid, actor, cat, state, data):
    with APP["db"]() as c:
        c.execute("delete from wk_teach_log where state='ask' and ts<?", (int(time.time()) - 3600,))
        return c.execute("insert into wk_teach_log(scope, chat_id, mid, actor, cat, state, data, ts) values(?,?,?,?,?,?,?,?)",
                         (scope, chat, mid, actor, cat, state, json.dumps(data), int(time.time()))).lastrowid


def _get(i):
    with APP["db"]() as c:
        r = c.execute("select id, scope, chat_id, mid, actor, cat, state, data from wk_teach_log where id=?", (i,)).fetchone()
    return dict(zip(("id", "scope", "chat", "mid", "actor", "cat", "state", "data"), (*tuple(r)[:7], json.loads(r[7] or "{}")))) if r else None


def _put(d):
    with APP["db"]() as c:
        c.execute("update wk_teach_log set cat=?, state=?, data=? where id=?", (d["cat"], d["state"], json.dumps(d["data"]), d["id"]))


def _scopes(d):
    """where the opposite lesson is taken away: a general lesson also counts in the group it was given in"""
    return sorted({d["scope"]} | ({d["chat"]} if d["chat"] < 0 else set()))


def learn_file(d):
    """the exact file, at once"""
    now = int(time.time()); keys = [tuple(k) for k in d["data"]["keys"]]
    was = {"clean": [], "labels": [], "teach": []}
    with APP["db"]() as c:
        for sc in _scopes(d):
            for kind, asset in keys:
                k = kind + ":" + asset
                was["clean"] += [list(r) for r in c.execute("select scope, kind, asset, actor, ts from wakhan_clean_media where scope=? and kind=? and asset=?", (sc, kind, asset)).fetchall()]
                was["labels"] += [list(r) for r in c.execute("select scope, k, label, actor, ts from wakhan_moderation_labels where scope=? and k=?", (sc, k)).fetchall()]
                was["teach"] += [list(r) for r in c.execute("select scope, k, cat, actor, ts from wk_teach where scope=? and k=?", (sc, k)).fetchall()]
                c.execute("delete from wakhan_clean_media where scope=? and kind=? and asset=?", (sc, kind, asset))
                c.execute("delete from wakhan_moderation_labels where scope=? and k=?", (sc, k))
                c.execute("delete from wk_teach where scope=? and k=?", (sc, k))
        for kind, asset in keys:
            if d["state"] == "bad":
                c.execute("insert or replace into wk_teach values(?,?,?,?,?)", (d["scope"], kind + ":" + asset, d["cat"], d["actor"], now))
            else:
                c.execute("insert or replace into wakhan_clean_media(scope, kind, asset, actor, ts) values(?,?,?,?,?)", (d["scope"], kind, asset, d["actor"], now))
    d["data"]["was"] = was
    _put(d)


async def learn_look(bot, d):
    """how it looks, a moment later (the file has to be fetched)"""
    embs = await _looks(bot, d["data"].get("med"))
    d = _get(d["id"])
    if not d or d["state"] not in ("bad", "clean") or not embs:                 # taken back in the meantime
        return 0
    label = d["state"]; parked = []
    with APP["db"]() as c:
        for sc in _scopes(d):
            for i, emb in c.execute("select id, emb from wk_hv_mem where scope=? and label=?", (sc, "clean" if label == "bad" else "bad")).fetchall():
                x = np.frombuffer(emb, np.float16).astype(np.float32)
                if x.shape == (768,) and max(float(x @ e) for e in embs) >= SAME:
                    parked.append([int(i), int(sc)])
        for i, _sc in parked:
            c.execute("update wk_hv_mem set scope=1 where id=?", (i,))
    if parked:
        H.mem_reset()
    ids = [H.mem_add(d["scope"], label, ("t:" + d["cat"]) if label == "bad" else "", e, d["actor"]) for e in embs]
    d["data"].update(mem=[int(i) for i in ids if i], parked=parked)
    _put(d)
    return len(d["data"]["mem"])


def forget(d):
    """«برگردان»: everything of this lesson goes, what it had replaced comes back"""
    x = d["data"]; was = x.get("was") or {}
    with APP["db"]() as c:
        for kind, asset in x["keys"]:
            c.execute("delete from wk_teach where scope=? and k=?", (d["scope"], kind + ":" + asset))
            if d["state"] == "clean":
                c.execute("delete from wakhan_clean_media where scope=? and kind=? and asset=?", (d["scope"], kind, asset))
        if x.get("pack_on"):
            c.execute("delete from wk_teach where scope=? and k=?", (d["scope"], "pack:" + x["pack"]))
        for r in was.get("clean") or []:
            c.execute("insert or replace into wakhan_clean_media(scope, kind, asset, actor, ts) values(?,?,?,?,?)", r)
        for r in was.get("labels") or []:
            c.execute("insert or replace into wakhan_moderation_labels(scope, k, label, actor, ts) values(?,?,?,?,?)", r)
        for r in was.get("teach") or []:
            c.execute("insert or replace into wk_teach values(?,?,?,?,?)", r)
        for i in x.get("mem") or []:
            c.execute("delete from wk_hv_mem where id=?", (i,))
        for i, sc in x.get("parked") or []:
            c.execute("update wk_hv_mem set scope=? where id=?", (sc, i))
    H.mem_reset()
    d["state"] = "undone"
    _put(d)


# ---------------- talking ----------------
def _where(d):
    return "در همهٔ گروپ‌ها" if d["scope"] == 0 else "در همین گروپ"


def view(d):
    b = lambda t, op, style="primary": P.B(t, "wp:Y:%s:%d" % (op, d["id"]), style)
    if d["state"] == "ask":
        rows = [[b(FA["porn"], "tk0", "danger"), b(FA["violence"], "tk1"), b(FA["drugs"], "tk2")], [b(FA["weapon"], "tk3"), b(FA["hate"], "tk4"), b("هیچ‌کدام", "tx")]]
        return "%s <b>این چی است؟</b>" % P.E("antiporn", "🛡"), P.KB(rows)
    if d["state"] == "bad":
        t = "%s <b>یاد گرفتم: %s</b>\nاین و شبیه‌هایش %s پاک می‌شود." % (P.E("ok", "✅"), FA.get(d["cat"], d["cat"]), _where(d))
        row = [b("برگردان", "tu")]
        if d["data"].get("pack"):
            if d["data"].get("pack_on"):
                t += "\nتمام پک هم بسته شد."
            else:
                row.append(b("تمام پک", "tp", "danger"))
        return t, P.KB([row])
    if d["state"] == "clean":
        return "%s <b>یاد گرفتم: سالم است</b>\n%s دیگر پاکش نمی‌کنم." % (P.E("ok", "✅"), _where(d)), P.KB([[b("برگردان", "tu")]])
    return "%s <b>برگشت.</b> این درس را فراموش کردم." % P.E("undo", "↩️"), {"inline_keyboard": []}


async def _say(bot, chat, d, mid=None):
    t, k = view(d)
    kw = dict(chat_id=chat, parse_mode="HTML")
    meth = "editMessageText" if mid else "sendMessage"
    if mid:
        kw["message_id"] = mid
    else:
        kw["disable_notification"] = True
    ok, res = await P.api(bot, meth, text=t, reply_markup=k, **kw)
    if not ok and P._emoji_err(res):
        ok, res = await P.api(bot, meth, text=P._plain_text(t), reply_markup=P._plain_kb(k), **kw)
    return res.get("message_id") if ok and isinstance(res, dict) else mid


_LATER = {}


def _bye(bot, chat, mid, after):
    """the answer goes by itself; a press starts the time anew. In the private chat it stays"""
    if chat > 0 or not mid:
        return
    old = _LATER.pop((chat, mid), None)
    if old:
        old.cancel()

    async def go():
        await asyncio.sleep(after)
        _LATER.pop((chat, mid), None)
        await P.api(bot, "deleteMessage", chat_id=chat, message_id=mid)
    _LATER[(chat, mid)] = asyncio.get_running_loop().create_task(go())


async def _bad(bot, d, user):
    """remember, delete, close an open card about the same message; the look is learned in the background"""
    d["state"] = "bad"
    learn_file(d)
    if d["chat"] < 0:
        try:
            await bot.delete_message(d["chat"], d["mid"])
        except Exception as e:  # noqa: BLE001
            P._log("teach delete: %s" % type(e).__name__)
        APP["logit"](d["chat"], user.id, "hv:" + d["cat"], "manual:taught")
        await _cards(bot, d, user, "del")
    _bg(learn_look(bot, d))


_TASKS = set()


def _bg(co):
    async def run():
        try:
            await co
        except Exception as e:  # noqa: BLE001
            P._log("teach look: %s" % type(e).__name__)
    t = asyncio.get_running_loop().create_task(run())
    _TASKS.add(t)
    t.add_done_callback(_TASKS.discard)


async def _cards(bot, d, user, st):
    """a waiting Hyper Vision card about this very message is answered by the lesson"""
    try:
        with APP["db"]() as c:
            rows = c.execute("select id, keys from wk_review where chat_id=? and status='gray' and action like 'hv:%' order by id desc limit 60", (d["chat"],)).fetchall()
        for rid, keys in [tuple(r) for r in rows]:
            if int((json.loads(keys or "{}") or {}).get("mid") or 0) == d["mid"]:
                actor = re.sub(r"[<>&]", "", user.first_name or "")[:28] or str(user.id)
                with APP["db"]() as c:
                    c.execute("update wk_review set status=?, actor=? where id=?", (st, actor, rid))
                await H._redraw(bot, H._row(rid))
    except Exception as e:  # noqa: BLE001
        P._log("teach card: %s" % type(e).__name__)


async def on_text(m):
    """a reply with one of the words. True = it was ours"""
    r = getattr(m, "reply_to_message", None)
    w = word(m.text) if r is not None and m.text and len(m.text) < 30 else None
    if not w or m.from_user is None:
        return False
    import wexceptions as E
    keys, med = E.media_keys(r), APP["media_of"](r)
    if not keys:
        return False
    bot, chat = m.bot, m.chat.id
    if chat < 0 and not APP["active"](APP["group"](chat)):
        return False
    scope = await allowed(bot, chat, m.from_user.id)
    if scope is None:
        return False                                                           # ordinary talk of a member
    st = getattr(r, "sticker", None)
    data = {"keys": [list(k) for k in keys], "med": list(med) if med else None, "pack": (getattr(st, "set_name", None) or "") if st else ""}
    state, cat = w
    d = _get(_new(scope, chat, r.message_id, m.from_user.id, cat, state, data))
    if state == "bad":
        await _bad(bot, d, m.from_user)
    elif state == "clean":
        learn_file(d)
        if chat < 0:
            await _cards(bot, d, m.from_user, "ok")
        _bg(learn_look(bot, d))
    if chat < 0:
        try:
            await bot.delete_message(chat, m.message_id)
        except Exception:
            pass
    mid = await _say(bot, chat, _get(d["id"]))
    _bye(bot, chat, mid, 20)
    return True


async def on_callback(q):
    """wp:Y:t…:<lesson>  tk0-4 = kind · tx = none · tp = whole pack · tu = take back"""
    parts = (q.data or "").split(":")
    op, d = parts[2], _get(int(parts[3])) if len(parts) > 3 and parts[3].isdigit() else None
    msg = getattr(q, "message", None)
    if not d or msg is None or msg.chat.id != d["chat"]:
        return await q.answer("پیدا نشد.")
    scope = await allowed(q.bot, d["chat"], q.from_user.id)
    if scope is None or (d["scope"] == 0 and scope != 0):
        return await q.answer("این دکمه برای شما نیست.", show_alert=True)
    bot, mid = q.bot, msg.message_id
    if op.startswith("tk") and op[2:].isdigit() and int(op[2:]) < len(CATS) and d["state"] == "ask":
        d.update(cat=CATS[int(op[2:])], actor=q.from_user.id)
        await q.answer("یاد گرفتم")
        await _bad(bot, d, q.from_user)
    elif op == "tx" and d["state"] == "ask":
        d["state"] = "none"
        _put(d)
        await q.answer("باشد")
        return await P.api(bot, "deleteMessage", chat_id=d["chat"], message_id=mid)
    elif op == "tp" and d["state"] == "bad" and d["data"].get("pack"):
        with APP["db"]() as c:
            c.execute("insert or replace into wk_teach values(?,?,?,?,?)", (d["scope"], "pack:" + d["data"]["pack"], d["cat"], q.from_user.id, int(time.time())))
        d["data"]["pack_on"] = 1
        _put(d)
        await q.answer("تمام پک بسته شد")
    elif op == "tu" and d["state"] in ("bad", "clean"):
        forget(d)
        await q.answer("برگشت")
    else:
        return await q.answer("این دکمه دیگر کار نمی‌کند.")
    await _say(bot, d["chat"], _get(d["id"]), mid)
    _bye(bot, d["chat"], mid, 20)


def install(app, panel, hyper):
    """the two places where the bot reads text: the group hook of wpanel and the private hook of wowner"""
    global P, H
    P, H = panel, hyper
    APP.update(app)
    tables()
    H.FA.setdefault("porn", "پورن"); H.ICON.setdefault("porn", ("antiporn", "🔞"))
    for mod, name in ((panel, "handle_text"), (__import__("wowner"), "handle_private")):
        old = getattr(mod, name)
        if getattr(old, "_wk_teach", False):
            continue

        def wrap(old_):
            async def f(m):
                try:
                    if await on_text(m):
                        return True
                except Exception as e:  # noqa: BLE001
                    P._log("teach: %s %s" % (type(e).__name__, str(e)[:80]))
                return await old_(m)
            f._wk_teach = True
            return f
        setattr(mod, name, wrap(old))
    try:
        app["log"].info("teach rev %d ready", TEACH_REV)
    except Exception:
        pass
