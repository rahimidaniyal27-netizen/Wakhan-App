"""anti-porn: the severity model looks at EVERY picture (not only where the first look had a doubt), at the parts of a picture, and at more frames of a film.
python3 patch_vision.py (once)"""
import os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
s = open(D + "wkvision.py", encoding="utf-8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a)); s = s.replace(a, b)
r("STAGE2_PER_MEDIA = 4 ", '''VISION_REV = 2
EVERY_PER_MEDIA = 12        # rev 2: the fast severity model looks at this many frames even when the first look saw nothing
PARTS_PER_MEDIA = 1         # rev 2: in one picture (first frame) also the five parts: a small bad picture inside a harmless one
PART_WHOLE = .80            # a part this suspicious is shown to the severity model
PART_HIGH = .85             # and only this sure an answer counts
STAGE2_PER_MEDIA = 8 ''')
r("    _TL.left = STAGE2_PER_MEDIA\n", "    _TL.left = STAGE2_PER_MEDIA; _TL.every = EVERY_PER_MEDIA; _TL.parts = PARTS_PER_MEDIA\n")
r('''        if whole >= GRAY_WHOLE or any(small.get(c, 0) >= GRAY_PART for c in EXPOSED):
''', '''        gate = whole >= GRAY_WHOLE or any(small.get(c, 0) >= GRAY_PART for c in EXPOSED)
        if not gate and getattr(_TL, "every", EVERY_PER_MEDIA) > 0:
            _TL.every = getattr(_TL, "every", EVERY_PER_MEDIA) - 1
            low_, med_, high_ = _quick(im)
            if high_ >= CLEAR_NEUTRAL["high"] or med_ >= CLEAR_NEUTRAL["medium"]:
                gate = True; STATS["gate_missed"] = STATS.get("gate_missed", 0) + 1
        if not gate and getattr(_TL, "parts", PARTS_PER_MEDIA) > 0 and min(im.size) >= 300:
            _TL.parts = getattr(_TL, "parts", PARTS_PER_MEDIA) - 1
            _look_at_parts(im, out)
        if gate:
''')
r("def _parts(dets):", '''def _quick(im):
    with _EVA_LOCK:
        return _sev_of(_S["eva8"].run(None, {"x": _prep_eva(im)})[0])


def _look_at_parts(im, out):
    """four corners and the middle: the first model picks the most suspicious part, the severity model (full size) decides"""
    w, h = im.size; ox, oy = int(w * .1), int(h * .1)
    boxes = [(0, 0, w // 2 + ox, h // 2 + oy), (w // 2 - ox, 0, w, h // 2 + oy), (0, h // 2 - oy, w // 2 + ox, h), (w // 2 - ox, h // 2 - oy, w, h), (int(w * .2), int(h * .2), int(w * .8), int(h * .8))]
    best, crop = 0.0, None
    for b in boxes:
        c = im.crop(b); p = float(_softmax(_S["marqo"].run(None, {"x": _prep_marqo(c)})[0])[0, 0])
        if p > best:
            best, crop = p, c
    if best >= PART_WHOLE:
        STATS["parts"] = STATS.get("parts", 0) + 1
        sev = _severity(crop)
        if sev[2] >= PART_HIGH:
            out["__PART_HIGH__"] = sev[2]


def _parts(dets):''')
r('''    hits = []
    whole = d.get("__WHOLE__")
''', '''    hits = []
    if d.get("__PART_HIGH__", 0.0) >= PART_HIGH and level >= 2:
        hits.append("PART_EXPLICIT")
    whole = d.get("__WHOLE__")
''')
open(D + "wkvision.py", "w", encoding="utf-8").write(s)
