"""Hyper Vision rev 6 (stronger, measured): python3 patch.py (once, on rev 5 / mini app 42)"""
import os, shutil
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
def edit(f, L):
    s = open(D + f, encoding="utf-8").read()
    for a, b in L:
        assert s.count(a) == 1, (f, a[:90], s.count(a)); s = s.replace(a, b)
    open(D + f, "w", encoding="utf-8").write(s)
edit("wkhyper.py", [
 ("HYPER_REV = 5\n", "HYPER_REV = 6\n"),
 ('TEXT = os.path.join(DIR, "models", "hv_text.npz")', 'TEXT = os.path.join(DIR, "hv_text6.npz")'), ('TEXT_SO = os.path.join(DIR, "models", "hv_text_so400m.npz")', 'TEXT_SO = os.path.join(DIR, "hv_text6_so.npz")'),
 ('"hv_animal": "review"', '"hv_animal": "delete"'), ('"hv_weapon": "review"', '"hv_weapon": "delete"'),
 ("HV_PER_MEDIA = 6 ", "HV_PER_MEDIA = 12"),
 ("CATS = (\"gore\"", '''LOOK = .25                            # rev 6: from this hint (full frame or crop) the big model looks as well; before, it was only asked from T_REVIEW on
GROUP = ("weapon", "violence", "gore", "child_abuse")      # a man who threatens somebody with a gun splits his score over these: summed, with a weapon in it
G_BASE, G_SO, G_WEAPON = .50, .85, .20
SO_CARD = .50                         # below this in the big model, a hint that only a crop gave makes no card
STEP_CATS = ("gore", "violence", "child_abuse", "animal_abuse")      # «بن پله‌ای»: 1st removed, 2nd within 7 days silent for a day, 3rd out
CATS = ("gore"'''),
 # ---- decision
 ('''        if hi >= T_REVIEW[cat] and best_review is None:
            best_review = {"cat": cat, "action": "review", "score": hi, "top": top, "child": child, "sure": False}
    return best_gray or best_review
''', '''        if hi >= T_REVIEW[cat] and best_review is None:
            best_review = {"cat": cat, "action": "review", "score": hi, "top": top, "child": child, "sure": False}
    if best_gray:
        return best_gray
    # rev 6: no part is sure alone → the big model looks too, whenever there is a hint; it may then name another part (branch → confirm)
    live = [c for c in ORDER if setting(s, c) != "off"]
    hint = max([max(_agg(frames, c)[0] for c in live), max(_gsum(f, s) for f in frames)] if live else [0.0])
    if hint >= LOOK and ready_so():
        full = max([max(_frame_score(f, c) - T_REVIEW[c] for f in frames) for c in live] or [-1.0]) >= 0
        cat = best_review["cat"] if best_review else max(live, key=lambda c: _agg(frames, c)[0])
        return {"cat": cat, "action": setting(s, cat), "score": hint, "top": top, "child": child, "sure": False, "strong": False, "look": True, "card": bool(best_review) and full}
    return best_review


def _gsum(f, s, pre="__HV_"):
    """the summed score of what people do to people (only the parts that are switched on)"""
    get = (lambda c: float(f.get("__HV_%s__" % c, 0.0))) if pre else (lambda c: float(f.get(c, 0.0)))
    return sum(get(c) for c in GROUP if setting(s, c) != "off")
'''),
 # ---- the big model
 ('async def second_opinion(bot, med, scores, cat):', '''async def big_look(bot, med, scores, s):
    """the big model on the frames with the strongest hints, asked openly. -> (cat, score, two): cat = the part it is sure of (or its best guess), two = both models
    agree on the summed group with a weapon in it, which counts as two votes. None when it could not run"""
    if not ready_so():
        return None
    try:
        import nsfw
        images = await nsfw.read_images(bot, med[0], med[1], med[2])
    except Exception as exc:  # noqa: BLE001
        log.info("hyper second opinion: media unreadable (%s)", type(exc).__name__)
        return None
    frames = _frames(scores); order = _so_order(scores, len(images)); live = [c for c in ORDER if setting(s, c) != "off"]
    hint = lambda f: max([max(float(f.get("__HV_%s__" % c, 0.0)), float(f.get("__HV_t_%s__" % c, 0.0))) for c in live] + [_gsum(f, s)])
    best = ("", 0.0, False); sure = False
    need = sorted((_gsum(f, s) for f in frames), reverse=True); base_ok = bool(need) and (need[1] if len(need) > 1 else need[0]) >= G_BASE      # a film: two frames
    for i in sorted(range(len(frames)), key=lambda i: -hint(frames[i]))[:SO_FRAMES]:
        if i >= len(order) or order[i] >= len(images):
            continue
        try:
            d = await asyncio.to_thread(analyse_so, images[order[i]], None)
        except Exception as exc:  # noqa: BLE001
            log.warning("hyper second opinion failed: %s", type(exc).__name__)
            return None
        f = frames[i]
        if float(d.get("tobacco", 0.0)) >= TOBACCO_MAX or float(f.get("__HV_tobacco__", 0.0)) >= TOBACCO_MAX:
            d["drugs"] = 0.0
        if max(float(d.get("child", 0.0)), float(f.get("__HV_child__", 0.0))) < .20:          # nobody small in it: then it is violence between grown-ups
            d["violence"] = float(d.get("violence", 0.0)) + float(d.get("child_abuse", 0.0)); d["child_abuse"] = 0.0
        g = _gsum(d, s, ""); arm = float(d.get("weapon", 0.0)) + float(f.get("__HV_weapon__", 0.0)) >= G_WEAPON
        if g >= G_SO and arm:
            c = max((c for c in GROUP if setting(s, c) != "off"), key=lambda c: float(d.get(c, 0.0)) + float(f.get("__HV_%s__" % c, 0.0)))
            two = base_ok and _gsum(f, s) >= G_BASE
            if two:
                return c, g, True
            if not sure:
                best, sure = (c, g, False), True
        for c in live:
            v = float(d.get(c, 0.0))
            if v >= T_SO[c] and (not sure or v > best[1]):
                best, sure = (c, v, False), True
            elif not sure and v > best[1]:
                best = (c, v, False)
    return best


async def second_opinion(bot, med, scores, cat):'''),
 ('''    cat = v["cat"]
    votes = 1 if v.get("strong") else 0
''', '''    cat = v["cat"]
    if s is not None and not v.get("strong"):          # rev 6: ask the big model what IT sees
        r = await big_look(bot, med, scores, s)
        if r is not None:
            cat2, sc, two = r
            ok_ = bool(cat2) and (two or sc >= T_SO.get(cat2, 1.0) or (cat2 in GROUP and sc >= G_SO))
            info = {"so": sc, "so_ok": ok_, "votes": 2 if two else 1 if ok_ else 0, "seen": cat2 if ok_ else ""}
            STATS["looked"] = STATS.get("looked", 0) + 1
            if two:
                return True, info
            if not ok_:
                return False, info
            g_ok, g_conf, g_why = await gemini_vote(bot, med, scores, cat2)
            info.update(gem=g_conf, gem_ok=g_ok, gem_why=g_why)
            if g_ok is None:
                se_ok, se_sc, se_why = await sightengine_vote(bot, med, scores, cat2)
                info.update(se=se_sc, se_ok=se_ok, se_why=se_why)
                g_ok = se_ok
            if g_ok is True:
                info["votes"] = 2
                return True, info
            return False, info
    votes = 1 if v.get("strong") else 0
    if votes and cat in GROUP and s is not None and ready_so():      # the big model may split the same scene over the related parts
        r = await big_look(bot, med, scores, s)
        if r is not None and r[2]:
            return True, {"so": r[1], "so_ok": True, "votes": 2}
'''),
 ('async def confirm(bot, med, scores, v):', 'async def confirm(bot, med, scores, v, s=None):'),
 ('confirm(bot, med, item[1], v)', 'confirm(bot, med, item[1], v, s)'),
 ('''            if not confirmed:                              # no automatic removal without two voters agreeing
''', '''            seen = info.pop("seen", "")
            if seen and seen in KEY and setting(s, seen) != "off":
                v = dict(v, cat=seen, action=setting(s, seen), score=info.get("so") or v["score"])
                if v["action"] == "review":                # the group wants to decide itself about this part
                    confirmed = False
            elif not confirmed and v.get("look") and not v.get("card") and float(info.get("so") or 0) < SO_CARD:
                STATS["cleared"] = STATS.get("cleared", 0) + 1
                return False                               # only a weak hint, and the big model sees nothing: no card, nobody is bothered
            if not confirmed:                              # no automatic removal without two voters agreeing
'''),
 ('if v and v["action"] != "review" and not v.get("sure") and v["cat"] != "child_sexual":', 'if v and (v["action"] != "review" or v.get("look")) and not v.get("sure") and v["cat"] != "child_sexual":'),
 # ---- step by step
 ('''    if cat == "child_sexual":
        real = "ban"
    if real in''', '''    if cat == "child_sexual":
        real = "ban"
    elif cat in STEP_CATS and int(s.get("hv_step", 1) or 0) and v.get("top") != "taught":
        real = step(fresh["id"], m.from_user.id, real)
    if real in'''),
 ('async def act(bot, m, g, med, v):\n    import wexceptions', '''def step(cid, uid, real):
    """blood, violence and cruelty: the 2nd time in 7 days a day of silence, the 3rd time out. What a person called a mistake does not count"""
    try:
        with APP["db"]() as c:
            T = [r[0] for r in c.execute("select ts from wk_review where chat_id=? and user_id=? and ts>=? and status!='no' and action not like '%:review' and (" +
                          " or ".join("action like 'hv:%s:%%'" % x for x in STEP_CATS) + ") order by ts", (cid, uid, int(time.time()) - 7 * 86400)).fetchall()]
        if T and time.time() - T[-1] < 600:                # an album or a row of pictures is one deed: it was answered a moment ago
            return real
        n = sum(1 for i, t in enumerate(T) if i == 0 or t - T[i - 1] >= 600)
    except Exception:
        return real
    want = "ban" if n >= 2 else "mute" if n == 1 else real
    rank = {"delete": 0, "warn": 1, "mute": 2, "ban": 3}
    return want if rank.get(want, 0) > rank.get(real, 0) else real


async def act(bot, m, g, med, v):
    import wexceptions'''),
 # ---- media that never reached the models
 ('''    threading.Thread(target=_warm''', '''    try:
        _wrap_media_of()
    except Exception as e:
        panel._log("hyper media_of: %s" % e)
    threading.Thread(target=_warm'''),
 ('NEEDED = ("db"', '''EXT = {"jpg": "photo", "jpeg": "photo", "png": "photo", "webp": "photo", "bmp": "photo", "gif": "gif", "mp4": "video", "mkv": "video", "mov": "video", "avi": "video", "webm": "video", "m4v": "video", "3gp": "video", "pdf": "pdf"}


def more_media(m, old):
    """(file_id, unique id, kind) also for what bot.media_of leaves out: a picture or film sent as a nameless file, films over the limit and other files by their
    preview picture, the cover of a song, paid media, and the picture of a message quoted from another chat"""
    r = old(m)
    if r:
        return r
    th = lambda o: (o.thumbnail.file_id, o.thumbnail.file_unique_id, "photo") if o is not None and getattr(o, "thumbnail", None) else None
    d = getattr(m, "document", None)
    if d is not None:
        k = EXT.get((getattr(d, "file_name", None) or "").rsplit(".", 1)[-1].lower())
        if k and (getattr(d, "file_size", 0) or 0) <= (400 if k == "video" else 20) * 1024 * 1024:
            return d.file_id, d.file_unique_id, k
        return th(d)
    for a in ("video", "audio"):
        r = th(getattr(m, a, None))
        if r:
            return r
    for x in getattr(getattr(m, "paid_media", None), "paid_media", None) or []:
        if getattr(x, "photo", None):
            return x.photo[-1].file_id, x.photo[-1].file_unique_id, "photo"
        if getattr(x, "video", None):
            return x.video.file_id, x.video.file_unique_id, "video"
    e = getattr(m, "external_reply", None)
    if e is not None:
        if getattr(e, "photo", None):
            return e.photo[-1].file_id, e.photo[-1].file_unique_id, "photo"
        for a, k in (("animation", "gif"), ("video", "video"), ("video_note", "video")):
            o = getattr(e, a, None)
            if o is not None:
                return (o.file_id, o.file_unique_id, k) if (getattr(o, "file_size", 0) or 0) <= 400 * 1024 * 1024 else th(o)
        st = getattr(e, "sticker", None)
        if st is not None:
            return st.file_id, st.file_unique_id, "tgs" if st.is_animated else "webm" if st.is_video else "photo"
    return None


def _wrap_media_of():
    import sys
    old = APP["media_of"]
    if getattr(old, "_wk_more", False):
        return
    def media_of(m):
        return more_media(m, old)
    media_of._wk_more = True
    n = 0
    for name in ("__main__", "bot"):
        mod = sys.modules.get(name)
        if mod is not None and getattr(mod, "media_of", None) is old:
            mod.media_of = media_of; n += 1
    APP["media_of"] = media_of
    log.info("hyper media: %d", n)


NEEDED = ("db"'''),
])
edit("wmini.py", [("MINI_REV = 42", "MINI_REV = 43"),
 ('"اول «بررسی» بماند تا دقتش روی گروپ تو معلوم شود", "review"', '"زدن و شکنجهٔ حیوان، سگ‌جنگی؛ نه قربانی و شکار", "delete"'),
 ('"گروپ‌های شکار و نظامی: «بررسی» یا «خاموش»", "review"', '"تفنگ، تفنگچه، مرمی. گروپ‌های شکار و نظامی: «بررسی» یا «خاموش»", "delete"'),
 ('        ("hv_gore", "c", "خون و جسد"', '        ("hv_step", "t", "بن پله‌ای", "خون، خشونت و آزار در 7 روز: بار 1 پاک، بار 2 سکوت 1 روز، بار 3 بن", 1),\n        ("hv_gore", "c", "خون و جسد"')])
shutil.copy(D + "hyper6/hv_text.npz", D + "hv_text6.npz"); shutil.copy(D + "hyper6/hv_text_so400m.npz", D + "hv_text6_so.npz")
