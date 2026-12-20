"""WAKHAN Guard — stronger local anti-porn (runs on this server only; nothing is uploaded or stored).

Stage 1, every image/frame:  NudeNet 320n (body parts, fast) + Marqo ViT-tiny 384 (whole image NSFW/SFW).
Stage 2, only when stage 1 sees anything doubtful:  NudeNet 640m (bigger, sharper body-part detector)
          + Freepik EVA-02 448 (whole image severity: neutral / low / medium / high).
Extra keys put into the score dict (next to NudeNet's own classes):
  __WHOLE__  Marqo NSFW probability      __SEV_LOW__ / __SEV_MED__ / __SEV_HIGH__  EVA "at least" probabilities
  __BIG__    1.0 when the 640m detector replaced the 320n part scores
Models live in ./models; if any file is missing or broken, the bot simply keeps the old single-model check."""
import logging
import os
import threading

import numpy as np

log = logging.getLogger("wakhan.vision")
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
FILES = {"big": "640m.onnx", "marqo": "marqo384.onnx", "eva": "eva448.onnx", "eva8": "eva448_int8.onnx"}
EXPOSED = ("FEMALE_GENITALIA_EXPOSED", "MALE_GENITALIA_EXPOSED", "ANUS_EXPOSED", "FEMALE_BREAST_EXPOSED",
           "BUTTOCKS_EXPOSED")
GRAY_PART = 0.15            # any exposed class at least this sure -> second opinion
GRAY_WHOLE = 0.20           # whole-image NSFW at least this -> second opinion
STAGE2_PER_MEDIA = 4        # an album/video/sticker gets at most 4 deep checks (its most doubtful frames come first)
_LOCK = threading.Lock()
_EVA_LOCK = threading.Lock()   # one EVA run at a time, on all 4 cores (faster than two runs fighting for them)
_TL = threading.local()
_S = {"ready": None, "marqo": None, "eva": None, "eva8": None, "big": None}
STATS = {"images": 0, "stage2": 0, "fast_int8": 0, "full_fp32": 0, "big_skipped": 0, "skipped_budget": 0, "errors": 0}
# EVA int8 (about 2-3x faster) decides alone only when it is far from every limit; otherwise the full model decides.
CLEAR_NEUTRAL = {"high": .15, "medium": .25}
CLEAR_HIGH = .92


def begin():
    """Called by nsfw.classify_images at the start of every media: resets the deep-check budget for this thread."""
    _TL.left = STAGE2_PER_MEDIA

MARQO_MEAN = np.array([.5, .5, .5], np.float32)
MARQO_STD = np.array([.5, .5, .5], np.float32)
EVA_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], np.float32)
EVA_STD = np.array([0.26862954, 0.26130258, 0.27577711], np.float32)


def _rgb(path):
    from PIL import Image
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        rgba = im.convert("RGBA"); bg = Image.new("RGBA", rgba.size, "white"); bg.alpha_composite(rgba); im = bg
    return im.convert("RGB")


def _prep_marqo(im):
    """= timm: Resize(384, bicubic) on the shorter side, CenterCrop(384), normalise 0.5/0.5 (verified identical)."""
    from PIL import Image
    w, h = im.size
    nw, nh = (384, int(h * 384 / w)) if w <= h else (int(w * 384 / h), 384)
    im = im.resize((nw, nh), Image.BICUBIC)
    l, t = int(round((nw - 384) / 2.0)), int(round((nh - 384) / 2.0))
    a = (np.asarray(im.crop((l, t, l + 384, t + 384)), np.float32) / 255 - MARQO_MEAN) / MARQO_STD
    return a.transpose(2, 0, 1)[None]


def _prep_eva(im):
    """= timm 'squash': Resize((448, 448), bicubic), CLIP mean/std (verified identical)."""
    from PIL import Image
    a = (np.asarray(im.resize((448, 448), Image.BICUBIC), np.float32) / 255 - EVA_MEAN) / EVA_STD
    return a.transpose(2, 0, 1)[None]


def _softmax(z):
    z = z - z.max(-1, keepdims=True); e = np.exp(z); return e / e.sum(-1, keepdims=True)


def ready():
    """Load the three models once (thread-safe). False -> callers keep the old behaviour."""
    if _S["ready"] is not None:
        return _S["ready"]
    with _LOCK:
        if _S["ready"] is not None:
            return _S["ready"]
        try:
            import onnxruntime as ort
            paths = {k: os.path.join(DIR, f) for k, f in FILES.items()}
            missing = [f for f in paths.values() if not os.path.isfile(f)]
            if missing:
                raise FileNotFoundError(",".join(os.path.basename(m) for m in missing))
            o = ort.SessionOptions(); o.intra_op_num_threads = 2; o.inter_op_num_threads = 1
            o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            _S["marqo"] = ort.InferenceSession(paths["marqo"], o, providers=["CPUExecutionProvider"])
            oe = ort.SessionOptions(); oe.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1)); oe.inter_op_num_threads = 1
            oe.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            _S["eva"] = ort.InferenceSession(paths["eva"], oe, providers=["CPUExecutionProvider"])
            _S["eva8"] = ort.InferenceSession(paths["eva8"], oe, providers=["CPUExecutionProvider"])
            from nudenet import NudeDetector
            _S["big"] = NudeDetector(model_path=paths["big"], inference_resolution=640)
            # warm every model once, so the first real photo in a group is not slow
            _S["marqo"].run(None, {"x": np.zeros((1, 3, 384, 384), np.float32)})
            for k in ("eva8", "eva"):
                _S[k].run(None, {"x": np.zeros((1, 3, 448, 448), np.float32)})
            _S["big"].onnx_session.run(None, {_S["big"].input_name: np.zeros((1, 3, 640, 640), np.float32)})
            _S["ready"] = True
            log.info("vision models ready (640m + marqo384 + eva448)")
        except Exception as exc:  # noqa: BLE001
            _S["ready"] = False
            log.warning("vision models unavailable, single-model check stays: %s", type(exc).__name__ + " " + str(exc)[:80])
    return _S["ready"]


def _sev_of(logits):
    p = _softmax(logits)[0]
    return float(p[1] + p[2] + p[3]), float(p[2] + p[3]), float(p[3])     # at least low / medium / high


def _severity(im):
    """EVA-02 severity: the int8 model first; the full model whenever the int8 answer is not clear-cut."""
    x = _prep_eva(im)
    with _EVA_LOCK:
        q = _sev_of(_S["eva8"].run(None, {"x": x})[0])
        if (q[2] < CLEAR_NEUTRAL["high"] and q[1] < CLEAR_NEUTRAL["medium"]) or q[2] >= CLEAR_HIGH:
            STATS["fast_int8"] += 1
            return q
        STATS["full_fp32"] += 1
        return _sev_of(_S["eva"].run(None, {"x": x})[0])


def _parts(dets):
    out = {}
    for d in dets or []:
        c = d.get("class"); s = float(d.get("score", 0))
        if c and np.isfinite(s) and 0 <= s <= 1 and s > out.get(c, 0):
            out[c] = s
    return out


def enrich(path, small):
    """small = NudeNet 320n part scores for this image. Returns the merged score dict (never raises)."""
    if not ready():
        return small
    try:
        STATS["images"] += 1
        im = _rgb(path)
        whole = float(_softmax(_S["marqo"].run(None, {"x": _prep_marqo(im)})[0])[0, 0])   # labels: NSFW, SFW
        out = dict(small); out["__WHOLE__"] = whole
        if whole >= GRAY_WHOLE or any(small.get(c, 0) >= GRAY_PART for c in EXPOSED):
            left = getattr(_TL, "left", STAGE2_PER_MEDIA)
            if left <= 0:
                STATS["skipped_budget"] += 1
                return out
            _TL.left = left - 1
            STATS["stage2"] += 1
            sev = _severity(im)
            out["__SEV_LOW__"], out["__SEV_MED__"], out["__SEV_HIGH__"] = sev
            # the big detector only matters when something is still open: skip it when the whole image is clearly clean
            clean = (sev[2] < CLEAR_NEUTRAL["high"] and sev[1] < CLEAR_NEUTRAL["medium"] and whole < .5
                     and all(small.get(c, 0) < .4 for c in EXPOSED))
            if clean:
                STATS["big_skipped"] += 1
                return out
            big = _parts(_S["big"].detect(path))
            for c in list(out):
                if not c.startswith("__"):
                    out.pop(c)
            out.update(big); out["__BIG__"] = 1.0
        return out
    except Exception as exc:  # noqa: BLE001
        STATS["errors"] += 1
        log.warning("vision enrich failed: %s", type(exc).__name__)
        return small


# ---------------- decision -------------------------------------------------------------------------
# level 1 = calm, 2 = normal, 3 = strict (same meaning as the group's «حساسیت»)
PART = {
    1: {"FEMALE_GENITALIA_EXPOSED": .90, "MALE_GENITALIA_EXPOSED": .90, "ANUS_EXPOSED": .90, "FEMALE_BREAST_EXPOSED": .92},
    2: {"FEMALE_GENITALIA_EXPOSED": .75, "MALE_GENITALIA_EXPOSED": .75, "ANUS_EXPOSED": .75, "FEMALE_BREAST_EXPOSED": .82},
    3: {"FEMALE_GENITALIA_EXPOSED": .55, "MALE_GENITALIA_EXPOSED": .55, "ANUS_EXPOSED": .55, "FEMALE_BREAST_EXPOSED": .65,
        "BUTTOCKS_EXPOSED": .80},
}
CORROBORATE = {1: .50, 2: .35, 3: .25}    # a body part alone needs this much whole-image NSFW (or a very sure part)
SURE_PART = .90


def frame_hits(d, level):
    """Hit names for one image's score dict."""
    level = int(level or 2) if int(level or 2) in PART else 2
    hits = []
    whole = d.get("__WHOLE__")
    med, high = d.get("__SEV_MED__", 0.0), d.get("__SEV_HIGH__", 0.0)
    for c, thr in PART[level].items():
        s = d.get(c, 0.0)
        if s < thr:
            continue
        if whole is None or s >= SURE_PART or whole >= CORROBORATE[level] or med >= .5:
            hits.append(c)
    if whole is not None and "__SEV_HIGH__" in d:
        if level == 1 and high >= .85 and whole >= .60:
            hits.append("WHOLE_EXPLICIT")
        elif level == 2 and (high >= .70 or (med >= .85 and whole >= .70)):
            hits.append("WHOLE_EXPLICIT")
        elif level == 3 and (high >= .55 or (med >= .75 and whole >= .50)):
            hits.append("WHOLE_EXPLICIT")
    return hits


def verdict(scores, level):
    frames = scores.get("__frames__")
    if not frames:
        hits = frame_hits(scores, level)
        return bool(hits), hits
    need = min(2, len(frames))                 # one doubtful video frame never punishes on its own
    count = {}
    for f in frames:
        for h in set(frame_hits(f, level)):
            count[h] = count.get(h, 0) + 1
    hits = sorted(h for h, n in count.items() if n >= need)
    return bool(hits), hits
