"""own cloth colours on the free suit cut: jacket colour, shirt, tie, pinstripe, fine weave"""
from PIL import Image, ImageFilter
import numpy as np
S = "/home/claude/d3/mhd/public/data/proxies/clothes/male_elegantsuit01/textures/male_elegantsuit01_diffuse.png"
def suit(name, col, shirt=(236, 232, 226), tie=(120, 18, 28), pin=0, tie2=None, N=1024):
    a = np.asarray(Image.open(S).convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float32); y, x = np.mgrid[0:N, 0:N] / N * 640
    L = a.mean(2); col, shirt, tie = [np.array(c, np.float32) for c in (col, shirt, tie)]
    white = np.clip((L - 95) / 60, 0, 1); intie = (x > 224) & (x < 272) & (y > 48) & (y < 119) & ~((L > 150) & (a.max(2) - a.min(2) < 24) & ((x < 233) | (x > 262)))
    k = np.clip(L / 41., .0, 1.7)[..., None]; r = np.random.RandomState(1)
    weave = 1 + .10 * (np.sin(x * 7.1 + y * 7.1) * .5 + np.sin(x * 7.1 - y * 7.1) * .5)[..., None] + r.normal(0, .035, (N, N, 1))
    out = col * k * weave
    if pin: ln = np.abs(((x + 2.5) % 11) - 5.5) < .42; out = np.where(ln[..., None] & (L > 26)[..., None], out + pin * (200 - out), out)
    out = out * (1 - white[..., None]) + shirt * np.clip(L / 215., .35, 1.05)[..., None] * white[..., None]
    st = (np.sin((x * .8 + y) * 1.15) > .55)[..., None]; t = np.where(st, np.array(tie2 if tie2 is not None else tie * 1.55 + 14, np.float32), tie) * np.clip(L / 130., .55, 1.15)[..., None]
    out = np.where(intie[..., None], t, out)
    shoes = (x > 465) & (y > 297) & (y < 448); out = np.where(shoes[..., None], a * .8, out)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save("/home/claude/d3/tex/suit_%s.png" % name)
suit("don", (30, 30, 33), pin=.16, tie=(128, 14, 26))
suit("navy", (24, 38, 70), tie=(150, 118, 44), shirt=(226, 232, 240))
suit("wine", (92, 20, 32), shirt=(24, 22, 24), tie=(20, 18, 20))
suit("char", (58, 60, 66), tie=(26, 74, 70), shirt=(240, 238, 234))
suit("cream", (196, 180, 154), shirt=(40, 36, 36), tie=(36, 32, 32))
suit("brown", (88, 60, 40), pin=.07, tie=(34, 58, 44), shirt=(232, 220, 200))
suit("olive", (58, 68, 48), tie=(140, 70, 24), shirt=(236, 230, 214))
suit("plum", (66, 34, 70), shirt=(238, 232, 236), tie=(230, 224, 228), tie2=(214, 204, 212))
suit("teal", (18, 74, 78), shirt=(238, 238, 236), tie=(18, 46, 52))
suit("grey", (118, 120, 126), shirt=(30, 32, 38), tie=(132, 22, 32))


def grow():
    """the picture is black between the cut pieces; that black showed as a slit at the shoulder seam: continue every piece over its edge"""
    import json, glob, cv2
    from scipy import ndimage as nd
    j = json.load(open("/home/claude/d3/mhd/public/data/proxies/clothes/male_elegantsuit01/male_elegantsuit01.json")); uv = np.array(j["uvs"][0]).reshape(-1, 2); a = j["faces"]; i = 0; N = 1024; m = np.zeros((N, N), np.uint8)
    while i < len(a):
        t = a[i]; i += 1; n = 4 if t & 1 else 3; i += n + (1 if t & 2 else 0); ui = a[i:i + n]; i += n
        p = uv[ui] * N; p[:, 1] = N - p[:, 1]; cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, shift=4)
    o_ = np.asarray(Image.open(S).convert("RGB").resize((N, N), Image.BOX)).max(2); y_, x_ = np.mgrid[0:N, 0:N]; bad = (o_ < 22) & (x_ > 740) & (y_ > 520) & (y_ < 760); m[cv2.dilate(bad.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 0      # one strip of a sleeve lies on the black
    m = cv2.erode(m, np.ones((5, 5), np.uint8)); ix = nd.distance_transform_edt(m == 0, return_distances=False, return_indices=True); print("covered", (m > 0).mean())
    for f in glob.glob("/home/claude/d3/tex/suit_*.png"): im = np.asarray(Image.open(f).convert("RGB")); Image.fromarray(im[ix[0], ix[1]]).save(f)
grow()
