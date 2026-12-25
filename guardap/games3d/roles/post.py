"""after the render: smoke of the cigar, glow of dial / lantern / ember, light grading; picture stays transparent"""
import sys, json, os
import numpy as np, cv2
sys.path.insert(0, "/home/claude/agents/mfroles")


def lin(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def post(src, dst, meta=None, size=(720, 900), grain=.006, sat=1.05, contrast=.10, seed=1, gain=1.):
    im = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.; im = im[:, :, [2, 1, 0, 3]]; a = im[..., 3:]; P = im[..., :3] * a                                   # premultiplied, display values
    if im.shape[1] != size[0]: k = cv2.INTER_AREA if im.shape[1] > size[0] else cv2.INTER_CUBIC; P = cv2.resize(P, size, interpolation=k); a = cv2.resize(a, size, interpolation=k)[..., None]
    H, W = P.shape[:2]; a = np.clip(a, 0, 1); P = np.clip(P, 0, None); y, x = np.mgrid[0:H, 0:W].astype(np.float32); C = P / np.maximum(a, 1e-4)
    # a little more depth: soft S curve and colour, on the unmixed colour
    C = np.clip(C * gain, 0, 1); L = (C @ np.array([.2126, .7152, .0722], np.float32))[..., None]; C = np.clip(L + (C - L) * sat, 0, 1); S = C * C * (3 - 2 * C); C = C * (1 - contrast) + S * contrast
    if grain: r = np.random.RandomState(seed); g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * 1.9; C = np.clip(C + (g * grain)[..., None] * (.35 + 1.3 * np.sqrt(np.clip(L, 0, 1)) * (1 - L)), 0, 1)
    P = C * a
    for q in (meta or {}).get("glow", []):                                                                 # light that hangs in the air
        gx, gy = q["x"] * W, q["y"] * H; d = np.hypot(x - gx, y - gy) / (q["r"] * H); g = q["s"] * (np.exp(-(d / .28) ** 2) * .55 + np.exp(-(d / .85) ** 1.35) * .30 + np.exp(-(d / 2.0) ** 1.2) * .06); edge = np.clip(np.minimum(np.minimum(x, W - 1 - x), y) / (W * .09), 0, 1); g = np.clip(g * (edge * edge * (3 - 2 * edge)), 0, .92)[..., None]; col = np.array(q["c"], np.float32); add = col * g; P = 1 - (1 - np.clip(P, 0, 1)) * (1 - add); a = 1 - (1 - a) * (1 - g)
    if (meta or {}).get("smoke"):
        from stuff import smoke
        q = meta["smoke"]; A = smoke(None, W, H, (q["x"], q["y"]), q.get("seed", 3), q.get("steps", 430), 1., q.get("drift", .0), q.get("w", 1.)) * q["s"]; fade = np.clip(y / (H * .20), 0, 1) ** 1.2 * np.clip(np.minimum(x, W - 1 - x) / (W * .10), 0, 1); A = np.clip(A * fade, 0, .8); A = np.clip(cv2.GaussianBlur(A, (0, 0), .8), 0, 1)[..., None]; col = np.array(q.get("c", (.86, .74, .70)), np.float32); P = P * (1 - A) + col * A; a = a + A * (1 - a)
    a = np.clip(a, 0, 1); a = np.where(a < 1 / 255., 0, a); out = np.concatenate([np.clip(P / np.maximum(a, 1e-4), 0, 1), a], 2); out = (np.where(a > 0, out, 0) * 255 + .5).astype(np.uint8); cv2.imwrite(dst, out[:, :, [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9]); return out


if __name__ == "__main__":
    for w in sys.argv[2:]: m = json.load(open("t/%s_%s.json" % (w, sys.argv[1]))) if os.path.exists("t/%s_%s.json" % (w, sys.argv[1])) else {}; post("t/%s_%s.png" % (w, sys.argv[1]), "t/%s_post.png" % w, m); print(w)
