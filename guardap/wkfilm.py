"""WAKHAN Guard — films, rev 1 (31.12.2026). Before, a film was judged by a few pictures spread over its whole length: two bad seconds in five minutes were never seen.
Now up to 96 pictures are taken, the fast models look at them small, and the most suspicious ones (with their neighbours) are handed on, first of all, to the real check.
Everything stays on this server; the pictures live in a temporary folder and are gone afterwards. Whatever fails here: the old way is used."""
import json, logging, math, os, shutil, subprocess, tempfile, threading, time

REV = 1
log = logging.getLogger("wakhan.film")
MIN_SECS = 12            # shorter films: the old way already sees every second or so
LOOKS = 96               # pictures taken from the whole film
HV_LOOKS = 32            # of them shown to Hyper Vision's first model (it is slower)
TOP = 6                  # most suspicious ones per question (nudity / Hyper Vision)
OUT = 24                 # pictures handed on (nsfw.py takes at most 32)
NEAR = .7                # seconds before and after a suspicious moment
SUSPECT = .50
BUDGET = 75              # seconds for all of it; then what was found so far is handed on
STATS = {"films": 0, "suspicious": 0, "old_way": 0, "secs": 0.0}
_ONE = threading.Lock()  # one film at a time: photos of other groups are not kept waiting


def _run(cmd, t):
    return subprocess.run(cmd, capture_output=True, timeout=max(2, t), check=True)


def length(src):
    p = _run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0", "-show_entries", "format=duration:stream=duration,codec_name:stream_tags=alpha_mode", "-of", "json", src], 15)
    m = json.loads(p.stdout); s = (m.get("streams") or [{}])[0]
    if not s or str((s.get("tags") or {}).get("alpha_mode") or (s.get("tags") or {}).get("ALPHA_MODE") or "") == "1":
        return 0.0
    for v in ((m.get("format") or {}).get("duration"), s.get("duration")):
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v) and v > 0:
            return v
    return 0.0


FF = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-protocol_whitelist", "file,pipe"]
SCALE = "scale='min(640,iw)':-2"


def takes(src, secs, folder, left):
    """[(second, file)] over the whole film; a long one by its key pictures only, so that an hour takes seconds"""
    n = min(LOOKS, max(24, int(secs))); step = secs / n; pat = os.path.join(folder, "a%04d.jpg")
    for key in ((True, False) if secs > 150 else (False,)):
        try:
            _run(FF + (["-skip_frame", "nokey"] if key else []) + ["-i", src, "-an", "-sn", "-vf", "fps=%.9f:round=near,%s" % (n / secs, SCALE), "-frames:v", str(n), "-q:v", "3", pat], min(45, left))
        except Exception as e:  # noqa: BLE001
            log.info("film takes: %s", type(e).__name__)
        L = sorted(x for x in os.listdir(folder) if x.startswith("a"))
        if len(L) >= 8:
            return [((i + .5) * step, os.path.join(folder, x)) for i, x in enumerate(L)]
    return []


def one(src, t, folder, name):
    f = os.path.join(folder, name + ".jpg")
    try:
        _run(FF + ["-ss", "%.3f" % max(0.0, t), "-i", src, "-an", "-sn", "-frames:v", "1", "-vf", SCALE, "-q:v", "3", f], 12)
        return f if os.path.getsize(f) else None
    except Exception:  # noqa: BLE001
        return None


def _tiny(f):
    import numpy as np
    from PIL import Image
    with Image.open(f) as im:
        return np.asarray(im.convert("L").resize((16, 16)), np.float32)


def differ(L):
    """without pictures that are almost the same as the one before"""
    import numpy as np
    out, last = [], None
    for t, f in L:
        x = _tiny(f)
        if last is None or float(np.abs(x - last).mean()) >= 4:
            out.append((t, f)); last = x
    return out


def spread(L, n):
    return L if len(L) <= n else [L[round((len(L) - 1) * i / (n - 1))] for i in range(n)]


def nudity(f):
    import wkvision as V
    im = V._rgb(f)
    return float(V._softmax(V._S["marqo"].run(None, {"x": V._prep_marqo(im)})[0])[0, 0])


def harm(f):
    import wkhyper as H
    d = H.analyse(f)
    p = max([d.get("p_" + c, 0.0) for c in H.HEADED if not (c == "drugs" and d["tobacco"] >= H.TOBACCO_MAX)] or [0.0])
    return max(p, sum(d[c] for c in H.GROUP), max(d[c] for c in H.ORDER if not (c == "drugs" and d["tobacco"] >= H.TOBACCO_MAX)))


def pick(src, secs, folder):
    """the files to hand on, the most suspicious first"""
    import wkvision as V, wkhyper as H
    end = time.monotonic() + BUDGET; left = lambda: end - time.monotonic()
    all_ = takes(src, secs, folder, left()); L = differ(all_)
    if len(L) < 2:
        return []
    A = []
    if V.ready():
        for t, f in L:
            if left() < 25:
                break
            A.append((nudity(f), t, f))
    B = []
    if H.ready():
        for t, f in spread(L, HV_LOOKS):
            if left() < 12:
                break
            B.append((harm(f), t, f))
    first, seen, k = [], set(), 0
    def put(f):
        if f and f not in seen:
            seen.add(f); first.append(f)
    # the surest moments of both questions in turn, each with a neighbour: one picture of a film is never enough for a removal
    X, Y = sorted(A, reverse=True)[:TOP], sorted(B, reverse=True)[:TOP]
    hot = 0
    for i in range(TOP):
        for q in (X, Y):
            if i < len(q):
                s, t, f = q[i]; put(f)
                if s >= SUSPECT:
                    hot += 1
                    if i < 2 and left() > 4:
                        for d in (-NEAR, NEAR):
                            k += 1; put(one(src, min(secs - .05, t + d), folder, "n%02d" % k))
    if hot:
        STATS["suspicious"] += 1
    for t, f in spread(L, OUT):
        if len(first) >= OUT:
            break
        put(f)
    return first[:OUT]


def frames_for(src, old, kind, level):
    import nsfw
    t0 = time.monotonic(); secs = length(src)
    if secs < MIN_SECS:
        return None
    folder = tempfile.mkdtemp(prefix="wk_film_")
    try:
        with _ONE:
            L = pick(src, secs, folder)
        if len(L) < 2:
            return None
        order = list(nsfw.scan_order(len(L))); out = [b""] * len(L)          # the check goes through them in this order: the first of ours has to be its first
        for i, f in zip(order, L):
            with open(f, "rb") as s:
                out[i] = s.read()
        STATS["films"] += 1; STATS["secs"] = round(time.monotonic() - t0, 1)
        log.info("film: %d s long, %d pictures, %.1f s of work", secs, len(L), STATS["secs"])
        return out if all(out) and sum(map(len, out)) < 30 * 1024 * 1024 else None
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def install():
    """in front of wmedia_review.frames (nsfw.read_images asks for it by name at every film)"""
    import wmedia_review as R
    old = R.frames
    if getattr(old, "_wk_film", False):
        return
    import asyncio, nsfw
    nsfw.SEM, nsfw.READ_SEM = asyncio.Semaphore(4), asyncio.Semaphore(4)      # were 2: two films at once would have kept every photo waiting
    def frames(path, kind, *a, **k):
        if kind in ("video", "gif"):
            try:
                r = frames_for(path, old, kind, a[0] if a else 3)
                if r:
                    return r
            except Exception as e:  # noqa: BLE001
                log.warning("film: %s", type(e).__name__)
            STATS["old_way"] += 1
        return old(path, kind, *a, **k)
    frames._wk_film = True
    R.frames = frames
    log.info("films ready (rev %d)", REV)
