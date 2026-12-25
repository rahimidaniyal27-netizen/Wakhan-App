"""contact sheet: pictures on dark cards.   python3 sheet.py out.png cardwidth columns name=path ..."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
SIDE = dict(capone="m", magician="m", bomber="m", mafia="m", zodiac="z"); COL = dict(m=((58, 14, 22), (14, 5, 8), (150, 40, 44)), c=((10, 52, 54), (4, 14, 17), (40, 140, 130)), z=((40, 32, 78), (9, 7, 20), (110, 96, 210)))


def card(path, who, W):
    H = int(W * 1.25); a, b, e = COL[SIDE.get(who, "c")]; y, x = np.mgrid[0:H, 0:W]; d = np.hypot((x / W - .5) * 1.05, (y / H - .36) * 1.0); g = np.clip(1.08 - d * 1.55, 0, 1)[..., None] ** 1.25; im = Image.fromarray((np.array(b) + (np.array(a) - np.array(b)) * g).astype(np.uint8)).convert("RGBA"); p = Image.open(path).convert("RGBA").resize((W, H), Image.LANCZOS); im.alpha_composite(p); m = Image.new("L", (W * 2, H * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W * 2 - 1, H * 2 - 1), int(W * .13), fill=255); m = m.resize((W, H), Image.LANCZOS); f = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); ImageDraw.Draw(f).rounded_rectangle((3, 3, W * 2 - 4, H * 2 - 4), int(W * .125), outline=(196, 146, 74, 255), width=max(3, W // 90)); im.alpha_composite(f.resize((W, H), Image.LANCZOS)); im.putalpha(m); return im


def sheet(items, out, W=320, cols=6, gap=18, names=False):
    H = int(W * 1.25); R = (len(items) + cols - 1) // cols; s = Image.new("RGB", (cols * W + (cols + 1) * gap, R * H + (R + 1) * gap), (15, 10, 12))
    for i, (w, p) in enumerate(items): c = card(p, w, W); s.paste(c, (gap + (i % cols) * (W + gap), gap + (i // cols) * (H + gap)), c)
    s.save(out); return s.size


if __name__ == "__main__": print(sheet([x.split("=") for x in sys.argv[4:]], sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
