import os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
s = open(D + "wkhyper.py", encoding="utf-8").read()
for a, b in [("HYPER_REV = 7\n", "HYPER_REV = 8\n"), ("    _heads()\n    threading.Thread(target=_warm", '''    _heads()
    try:
        import wkfilm
        wkfilm.install()
    except Exception as e:
        log.warning("hyper films install: %s", type(e).__name__)
    threading.Thread(target=_warm'''),
  ("-hint(frames[i]))[:SO_FRAMES]:\n        if i >= len(order) or order[i] >= len(images):\n            continue\n        try:\n            d = await", "-hint(frames[i]))[:SO_FILM if film else SO_FRAMES]:\n        if i >= len(order) or order[i] >= len(images):\n            continue\n        try:\n            d = await"),
  ("SO_FRAMES = 2 ", "SO_FILM = 6                           # of a film the big model sees up to six\nSO_FRAMES = 2 "),
  ("            if n >= 2:\n                return True, info\n", '''            if n >= 2 and len(_frames(scores)) < 2:
                return True, info
            if n >= 2:                                     # a film: its most suspicious pictures were searched for, so a third one has to agree
                g_ok, g_conf, g_why = await gemini_vote(bot, med, scores, cat2)
                info.update(gem=g_conf, gem_ok=g_ok, gem_why=g_why)
                if g_ok is None:
                    se_ok, se_sc, se_why = await sightengine_vote(bot, med, scores, cat2)
                    info.update(se=se_sc, se_ok=se_ok, se_why=se_why); g_ok = se_ok
                return g_ok is True, info
'''),
]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(D + "wkhyper.py", "w", encoding="utf-8").write(s)
s = open(D + "wkvision.py", encoding="utf-8").read()
for a, b in [("VISION_REV = 2\n", "VISION_REV = 3\n"), ("""        for h in set(frame_hits(f, level)):
            count[h] = count.get(h, 0) + 1
    hits = sorted(h for h, n in count.items() if n >= need)
""", """        for h in set(frame_hits(f, level)):
            if h == "WHOLE_EXPLICIT" and f.get("__SEV_HIGH__", 0.0) < SOFT_HIGH:
                h = "WHOLE_SOFT"                    # swimwear and the like: in a film only when it is most of it, not two moments
            count[h] = count.get(h, 0) + 1
    hits = sorted(h for h, n in count.items() if n >= (min(SOFT_NEED, total) if h == "WHOLE_SOFT" else need))
"""), ("""    need = min(2, len(frames))                 # one doubtful video frame never punishes on its own
""", """    total = max(len(frames), getattr(_TL, "prog", 0) or 0)      # nsfw.py asks after every single picture: the first one alone used to count as the whole film
    need = min(2, total)                       # one doubtful video frame never punishes on its own
"""), ("""        scores = orig(images, kind, level)
""", """        _TL.prog = len(images) if kind != "pdf" else 0
        try:
            scores = orig(images, kind, level)
        finally:
            _TL.prog = 0
"""), ("PART_WHOLE = .80 ", "SOFT_HIGH, SOFT_NEED = .55, 5\nPART_WHOLE = .80 ")]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(D + "wkvision.py", "w", encoding="utf-8").write(s)
