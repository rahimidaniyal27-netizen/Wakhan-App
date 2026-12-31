"""Hyper Vision rev 7: heads trained on pictures beside the descriptions, for both models. python3 patch.py (once, on rev 6)"""
import os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
s = open(D + "wkhyper.py", encoding="utf-8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a)); s = s.replace(a, b)
def cut(a, b, new):
    global s
    assert s.count(a) == 1, a[:80]; i = s.index(a); j = s.index(b, i + len(a)); s = s[:i] + new + s[j:]
r("HYPER_REV = 6\n", "HYPER_REV = 7\n")
r('LOOK = .25 ', '''HEADS = os.path.join(DIR, "hv_heads7.npz")      # rev 7: weapon / violence / drugs, trained on about 2,900 pictures from 15 sources, one head for each model
HEAD, HEAD_OK, HEAD_FILM = .80, .50, .50        # sure · enough to stand behind the descriptions · what a second frame of a film needs
HEADED = ("weapon", "violence", "drugs")
LOOK = .25 ''')
r('def ready():\n', '''def _heads():
    """the trained heads; without the file everything works as in rev 6"""
    if "heads" not in _S:
        try:
            z = np.load(HEADS)
            _S["heads"] = {k: (z[k][:-1].astype(np.float32), float(z[k][-1])) for k in z.files}
            assert all(_S["heads"][t + "_" + c][0].shape == (n,) for t, n in (("b", 768), ("s", 1152)) for c in HEADED)
            log.info("hyper heads ready")
        except Exception as exc:  # noqa: BLE001
            _S["heads"] = {}
            log.warning("hyper heads unavailable: %s", type(exc).__name__)
    return _S["heads"]


def _p(e, t):
    """-> {"p_weapon": ...} of one normalised picture vector; t = "b" first model, "s" big model"""
    h = _heads(); out = {}
    for c in HEADED:
        if t + "_" + c in h:
            w, b = h[t + "_" + c]
            out["p_" + c] = float(1 / (1 + np.exp(-max(-40.0, min(40.0, float(w @ e) + b)))))
    return out


def ready():
''')
r('    out = _score(e, _S["txt"])\n', '    out = _score(e, _S["txt"]); out.update(_p(e, "b"))\n')
r('    out = {c: float(p[pos[c]].sum()) for c in CATS}\n    out["tobacco"] = float(p[tob].sum())\n    STATS["so_runs"]', '    out = {c: float(p[pos[c]].sum()) for c in CATS}\n    out["tobacco"] = float(p[tob].sum()); out.update(_p(e, "s"))\n    STATS["so_runs"]')
# ---- when the big model is asked
r('max(_gsum(f, s) for f in frames)] if live', 'max(_gsum(f, s) for f in frames), max(_head(f, s)[1] for f in frames)] if live')
r('def _gsum(f, s, pre="__HV_"):', '''def _head(f, s, c=None):
    """(part, score) of the first model's surest trained head among the parts that are switched on"""
    L = [(x, float(f.get("__HV_p_%s__" % x, 0.0))) for x in HEADED if setting(s, x) != "off" and c in (None, x)]
    return max(L, key=lambda x: x[1]) if L else ("", 0.0)


def _behind(f, d, c):
    """do the trained heads stand behind what the descriptions say? (parts without a head: yes)"""
    m = lambda x: (float(f.get("__HV_p_%s__" % x, 1.0)) + float(d.get("p_" + x, 1.0))) / 2
    return m("drugs") >= HEAD_OK if c == "drugs" else max(m("weapon"), m("violence")) >= HEAD_OK if c in ("weapon", "violence", "child_abuse") else True


def _gsum(f, s, pre="__HV_"):''')
# ---- the big model
cut('async def big_look(', '\n\nasync def second_opinion(', '''async def big_look(bot, med, scores, s, lead=""):
    """both models together, on the frames with the strongest hints. -> (part, score, votes): 2 = both agree, 1 = one of them is sure, 0 = nobody is. None when it could not run.
    lead = the part the first model is already sure of. Two votes come from: the trained heads of both models · the descriptions of both models with the heads behind
    them · the summed scores of what people do to people, with a weapon in it and the heads behind them"""
    if not ready_so():
        return None
    try:
        import nsfw
        images = await nsfw.read_images(bot, med[0], med[1], med[2])
    except Exception as exc:  # noqa: BLE001
        log.info("hyper second opinion: media unreadable (%s)", type(exc).__name__)
        return None
    frames = _frames(scores); order = _so_order(scores, len(images)); live = [c for c in ORDER if setting(s, c) != "off"]; film = len(frames) > 1
    hint = lambda f: max([max(float(f.get("__HV_%s__" % c, 0.0)), float(f.get("__HV_t_%s__" % c, 0.0))) for c in live] + [_gsum(f, s), _head(f, s)[1]])
    second = lambda L: sorted(L, reverse=True)[1 if film else 0]                    # one frame of a film is never enough
    base_ok = second([_gsum(f, s) for f in frames]) >= G_BASE
    best = (lead, 0.0, 1 if lead else 0)
    for i in sorted(range(len(frames)), key=lambda i: -hint(frames[i]))[:SO_FRAMES]:
        if i >= len(order) or order[i] >= len(images):
            continue
        try:
            d = await asyncio.to_thread(analyse_so, images[order[i]], None)
        except Exception as exc:  # noqa: BLE001
            log.warning("hyper second opinion failed: %s", type(exc).__name__)
            return None
        f = frames[i]
        smoke = float(d.get("tobacco", 0.0)) >= TOBACCO_MAX or float(f.get("__HV_tobacco__", 0.0)) >= TOBACCO_MAX
        if smoke:                                          # cigarettes, hookah, naswar stay, whatever else is seen
            d["drugs"] = 0.0; d["p_drugs"] = 0.0
        if max(float(d.get("child", 0.0)), float(f.get("__HV_child__", 0.0))) < .20:          # nobody small in it: then it is violence between grown-ups
            d["violence"] = float(d.get("violence", 0.0)) + float(d.get("child_abuse", 0.0)); d["child_abuse"] = 0.0
        for c in sorted((c for c in HEADED if c in live), key=lambda c: -float(d.get("p_" + c, 0.0))):
            a, b = float(f.get("__HV_p_%s__" % c, 0.0)), float(d.get("p_" + c, 0.0))
            if c == "drugs" and smoke:
                continue
            if a >= HEAD and b >= HEAD and second([float(x.get("__HV_p_%s__" % c, 0.0)) for x in frames]) >= HEAD_FILM:
                return c, (a + b) / 2, 2
            if b >= HEAD and best[2] == 0:
                best = (c, b, 1)
        for c in live:
            v = float(d.get(c, 0.0))
            if v >= T_SO[c]:
                if c == lead and _behind(f, d, c):
                    return c, v, 2
                if best[2] == 0:
                    best = (c, v, 1)
            elif best[2] == 0 and v > best[1]:
                best = (c, v, 0)
        g = _gsum(d, s, "")
        if g >= G_SO and float(d.get("weapon", 0.0)) + float(f.get("__HV_weapon__", 0.0)) >= G_WEAPON:
            c = max((c for c in GROUP if setting(s, c) != "off"), key=lambda c: float(d.get(c, 0.0)) + float(f.get("__HV_%s__" % c, 0.0)))
            if base_ok and _gsum(f, s) >= G_BASE and _behind(f, d, c):
                return c, g, 2
            if best[2] == 0:
                best = (c, g, 1)
        if best[0] == lead and lead:
            best = (lead, max(best[1], float(d.get(lead, 0.0))), 1)
    return best''')
cut('    if s is not None and not v.get("strong"):', '    so_ok, so_sc = await second_opinion', '''    if s is not None:                                  # both models, then the online ones
        r = await big_look(bot, med, scores, s, cat if v.get("strong") else "")
        if r is not None:
            cat2, sc, n = r
            info = {"so": sc, "so_ok": n >= 2 or (n == 1 and not v.get("strong")), "votes": n, "seen": cat2 if n and cat2 != cat else ""}
            STATS["looked"] = STATS.get("looked", 0) + 1
            if n >= 2:
                return True, info
            if not n:
                return False, info
            g_ok, g_conf, g_why = await gemini_vote(bot, med, scores, cat2)
            info.update(gem=g_conf, gem_ok=g_ok, gem_why=g_why)
            if g_ok is None:
                se_ok, se_sc, se_why = await sightengine_vote(bot, med, scores, cat2)
                info.update(se=se_sc, se_ok=se_ok, se_why=se_why)
                g_ok = se_ok
            if g_ok is True:
                info["votes"] = 2; STATS["confirmed_3"] += 1
                return True, info
            return False, info
    votes = 1 if v.get("strong") else 0
''')
r('''    threading.Thread(target=_warm''', '''    _heads()
    threading.Thread(target=_warm''')
open(D + "wkhyper.py", "w", encoding="utf-8").write(s)
