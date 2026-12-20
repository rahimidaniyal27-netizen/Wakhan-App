"""WAKHAN ID card image (1280x720). Shapes with cairo (antialiased), Dari text with Pillow + raqm (or a
reshaper fallback). render(data) -> PNG bytes."""
import io, math, os, random
try:
    import cairo
except ImportError:  # the server uses cairocffi (same API)
    import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

BASE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(BASE, "wkid_fonts") if os.path.isdir(os.path.join(BASE, "wkid_fonts")) else os.path.join(BASE, "fonts")
W, H = 1280, 720
RAQM = features.check("raqm")
_FC = {}

ROLE_COLORS = {  # pill gradient (start, end) and text colour
    "boss": ((0.99, 0.80, 0.30), (0.93, 0.55, 0.12), (0.18, 0.09, 0.02)),
    "owner": ((0.99, 0.80, 0.30), (0.93, 0.55, 0.12), (0.18, 0.09, 0.02)),
    "staff": ((0.66, 0.50, 1.00), (0.42, 0.28, 0.92), (1, 1, 1)),
    "senior": ((1.00, 0.45, 0.55), (0.85, 0.15, 0.32), (1, 1, 1)),
    "admin": ((1.00, 0.36, 0.42), (0.78, 0.08, 0.22), (1, 1, 1)),
    "member": ((0.30, 0.86, 0.80), (0.10, 0.62, 0.70), (0.02, 0.14, 0.16)),
    "left": ((0.62, 0.66, 0.74), (0.42, 0.46, 0.56), (1, 1, 1)),
    "bot": ((0.45, 0.75, 1.00), (0.20, 0.48, 0.95), (1, 1, 1)),
}


def font(weight, size):
    k = (weight, size)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(os.path.join(FONTS, "Vazirmatn-%s.ttf" % weight), size,
                                    layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
    return _FC[k]


def shape(text):
    """text ready for drawing: fancy Unicode letters (𝘈𝘳𝘢𝘣𝘪, 𝐁𝐨𝐥𝐝 ...) become plain letters the font has;
    raqm shapes by itself; otherwise reshape + bidi"""
    import unicodedata
    text = unicodedata.normalize("NFKC", text or "")
    if RAQM:
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _kw(text):
    return {"direction": "rtl", "language": "fa"} if RAQM and any("\u0600" <= ch <= "\u06ff" for ch in text) else {}


def tsize(text, f):
    b = f.getbbox(shape(text), **_kw(text))
    return b[2] - b[0], b[3] - b[1]


def draw_text(d, xy, text, f, fill, anchor="ra"):
    d.text(xy, shape(text), font=f, fill=fill, anchor=anchor, **_kw(text))


def fit(text, weight, size, maxw, minsize=26):
    while size > minsize and tsize(text, font(weight, size))[0] > maxw:
        size -= 2
    f = font(weight, size)
    if tsize(text, f)[0] > maxw:
        while text and tsize(text + "…", f)[0] > maxw:
            text = text[:-1]
        text += "…"
    return text, f


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def background(cr, seed):
    g = cairo.LinearGradient(0, 0, W, H)
    g.add_color_stop_rgb(0, 0.05, 0.08, 0.20)
    g.add_color_stop_rgb(0.55, 0.16, 0.05, 0.20)
    g.add_color_stop_rgb(1, 0.36, 0.05, 0.12)
    cr.set_source(g)
    cr.paint()
    # soft light orbs
    for cx, cy, r, col, a in ((1060, 120, 420, (1.0, 0.30, 0.38), 0.30), (160, 640, 460, (0.25, 0.45, 1.0), 0.22),
                              (640, 360, 520, (1.0, 0.70, 0.30), 0.07)):
        rg = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        rg.add_color_stop_rgba(0, *col, a)
        rg.add_color_stop_rgba(1, *col, 0)
        cr.set_source(rg)
        cr.paint()
    # Pamir / Wakhan mountain ridges
    rnd = random.Random(seed)
    for layer, (base, amp, col, a) in enumerate(((560, 120, (0.55, 0.10, 0.22), 0.35), (610, 90, (0.30, 0.05, 0.14), 0.55),
                                                  (660, 60, (0.08, 0.04, 0.12), 0.75))):
        cr.move_to(0, H)
        x = 0
        y = base - rnd.random() * amp
        cr.line_to(0, y)
        while x < W:
            x += rnd.randint(60, 140)
            peak = base - amp * (0.35 + rnd.random() * 0.65)
            cr.line_to(x, peak)
            x += rnd.randint(40, 110)
            cr.line_to(x, base - amp * rnd.random() * 0.35)
        cr.line_to(W, H)
        cr.close_path()
        cr.set_source_rgba(*col, a)
        cr.fill()
        if layer == 0:  # snow caps glint
            pass
    # thin top light line
    lg = cairo.LinearGradient(0, 0, W, 0)
    lg.add_color_stop_rgba(0, 1, 1, 1, 0)
    lg.add_color_stop_rgba(0.5, 1, 0.85, 0.5, 0.55)
    lg.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(lg)
    cr.rectangle(0, 0, W, 3)
    cr.fill()


def glass(cr, x, y, w, h, r=22, a=0.09):
    rrect(cr, x, y, w, h, r)
    cr.set_source_rgba(1, 1, 1, a)
    cr.fill_preserve()
    cr.set_line_width(1.5)
    cr.set_source_rgba(1, 1, 1, 0.20)
    cr.stroke()


def icon(cr, kind, cx, cy, s, rgb):
    cr.save()
    cr.set_source_rgb(*rgb)
    cr.set_line_width(s * 0.11)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind == "msg":
        rrect(cr, cx - s / 2, cy - s * 0.42, s, s * 0.7, s * 0.2)
        cr.move_to(cx - s * 0.18, cy + s * 0.28)
        cr.line_to(cx - s * 0.32, cy + s * 0.45)
        cr.line_to(cx - s * 0.02, cy + s * 0.28)
        cr.stroke()
    elif kind == "trophy":
        cr.move_to(cx - s * 0.32, cy - s * 0.42)
        cr.line_to(cx + s * 0.32, cy - s * 0.42)
        cr.curve_to(cx + s * 0.32, cy + s * 0.05, cx + s * 0.12, cy + s * 0.12, cx, cy + s * 0.14)
        cr.curve_to(cx - s * 0.12, cy + s * 0.12, cx - s * 0.32, cy + s * 0.05, cx - s * 0.32, cy - s * 0.42)
        cr.stroke()
        cr.move_to(cx, cy + s * 0.14); cr.line_to(cx, cy + s * 0.34); cr.stroke()
        cr.move_to(cx - s * 0.22, cy + s * 0.42); cr.line_to(cx + s * 0.22, cy + s * 0.42); cr.stroke()
        cr.arc(cx - s * 0.36, cy - s * 0.2, s * 0.14, math.pi / 2, 3 * math.pi / 2); cr.stroke()
        cr.arc(cx + s * 0.36, cy - s * 0.2, s * 0.14, -math.pi / 2, math.pi / 2); cr.stroke()
    elif kind == "warn":
        cr.move_to(cx, cy - s * 0.45)
        cr.line_to(cx + s * 0.48, cy + s * 0.38)
        cr.line_to(cx - s * 0.48, cy + s * 0.38)
        cr.close_path(); cr.stroke()
        cr.move_to(cx, cy - s * 0.12); cr.line_to(cx, cy + s * 0.1); cr.stroke()
        cr.arc(cx, cy + s * 0.24, s * 0.03, 0, 2 * math.pi); cr.fill()
    elif kind == "shield":
        cr.move_to(cx, cy - s * 0.48)
        cr.curve_to(cx + s * 0.2, cy - s * 0.36, cx + s * 0.38, cy - s * 0.36, cx + s * 0.42, cy - s * 0.34)
        cr.curve_to(cx + s * 0.42, cy + s * 0.1, cx + s * 0.25, cy + s * 0.36, cx, cy + s * 0.48)
        cr.curve_to(cx - s * 0.25, cy + s * 0.36, cx - s * 0.42, cy + s * 0.1, cx - s * 0.42, cy - s * 0.34)
        cr.curve_to(cx - s * 0.38, cy - s * 0.36, cx - s * 0.2, cy - s * 0.36, cx, cy - s * 0.48)
        cr.close_path(); cr.fill()
    elif kind == "star":
        for i in range(10):
            r = s * (0.5 if i % 2 == 0 else 0.22)
            a = -math.pi / 2 + i * math.pi / 5
            (cr.move_to if i == 0 else cr.line_to)(cx + r * math.cos(a), cy + r * math.sin(a))
        cr.close_path(); cr.fill()
    elif kind == "check":
        cr.move_to(cx - s * 0.3, cy); cr.line_to(cx - s * 0.08, cy + s * 0.24); cr.line_to(cx + s * 0.34, cy - s * 0.24); cr.stroke()
    elif kind == "calendar":
        rrect(cr, cx - s * 0.42, cy - s * 0.34, s * 0.84, s * 0.76, s * 0.12); cr.stroke()
        cr.move_to(cx - s * 0.42, cy - s * 0.1); cr.line_to(cx + s * 0.42, cy - s * 0.1); cr.stroke()
        for dx in (-0.2, 0.2):
            cr.move_to(cx + s * dx, cy - s * 0.46); cr.line_to(cx + s * dx, cy - s * 0.24); cr.stroke()
    cr.restore()


def avatar_img(data, size):
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
        side = min(im.size)
        im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2))
        return im.resize((size, size), Image.LANCZOS)
    except Exception:
        return None


ZOOM = 1.08
PH = 400                       # height of the description panel under the card
ICONS = os.path.join(BASE, "wkid_icons")
_SPR = {}


def sprite(name, size):
    k = (name, size)
    if k not in _SPR:
        sp = Image.open(os.path.join(ICONS, name + ".png")).convert("RGBA")
        n = sp.width // sp.height
        _SPR[k] = [sp.crop((i * sp.height, 0, (i + 1) * sp.height, sp.height)).resize((size, size), Image.LANCZOS) for i in range(n)]
    return _SPR[k]


def panel_layer(d):
    """the description panel under the card: name+username, numeric id, join date, messages"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, PH)
    cr = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, W, PH)
    g.add_color_stop_rgb(0, 0.06, 0.05, 0.15)
    g.add_color_stop_rgb(1, 0.13, 0.04, 0.11)
    cr.set_source(g); cr.paint()
    rg = cairo.RadialGradient(W * 0.9, 0, 0, W * 0.9, 0, W * 0.55)
    rg.add_color_stop_rgba(0, 0.85, 0.15, 0.30, 0.20); rg.add_color_stop_rgba(1, 0.85, 0.15, 0.30, 0)
    cr.set_source(rg); cr.paint()
    lg = cairo.LinearGradient(0, 0, W, 0)
    lg.add_color_stop_rgba(0, 1, 0.8, 0.45, 0); lg.add_color_stop_rgba(0.5, 1, 0.8, 0.45, 0.75); lg.add_color_stop_rgba(1, 1, 0.8, 0.45, 0)
    cr.set_source(lg); cr.rectangle(0, 0, W, 3); cr.fill()
    top, rh = 22, 79
    for i in range(1, 4):
        y = top + i * rh
        cr.set_source_rgba(1, 1, 1, 0.08); cr.rectangle(60, y, W - 120, 1.5); cr.fill()
    surf.flush()
    img = Image.frombuffer("RGBA", (W, PH), bytes(surf.get_data()), "raw", "BGRa", 0, 1).copy()
    dr = ImageDraw.Draw(img)
    rows = [("contact", "نام و یوزرنیم"), ("id", "آیدی عددی"), ("calendar", "تاریخ عضویت"), ("chat", "تعداد پیام")]
    slots = []
    lab_f, val_f = font("Medium", 27), font("Bold", 32)
    for i, (ic, label) in enumerate(rows):
        cy = top + i * rh + rh / 2
        slots.append((ic, W - 60 - 58, int(cy - 29), 58))
        draw_text(dr, (W - 60 - 58 - 18, cy + 1), label, lab_f, (200, 195, 222), anchor="rm")
        x = 60
        if i == 0:
            un = ("@" + d["username"]) if d.get("username") else ""
            if un:
                dr.text((x, cy + 1), un, font=font("Medium", 30), fill=(120, 185, 255), anchor="lm")
                x += font("Medium", 30).getlength(un) + 16
                dr.ellipse((x, cy - 3, x + 7, cy + 4), fill=(170, 165, 195))
                x += 23
            nm, nf = fit(d.get("name") or "-", "Bold", 32, W - 60 - 58 - 18 - tsize(label, lab_f)[0] - 50 - x, 22)
            draw_text(dr, (x, cy + 1), nm, nf, (255, 255, 255), anchor="lm")
        elif i == 1:
            dr.text((x, cy + 1), "%d" % d.get("uid", 0), font=font("Black", 34), fill=(255, 214, 140), anchor="lm")
        elif i == 2:
            if d.get("since"):
                dr.text((x, cy + 1), d["since"], font=val_f, fill=(255, 255, 255), anchor="lm")
                if d.get("since_ago"):
                    x2 = x + val_f.getlength(d["since"]) + 18
                    draw_text(dr, (x2, cy + 2), "(" + d["since_ago"] + ")", font("Medium", 26), (190, 185, 215), anchor="lm")
            else:
                draw_text(dr, (x, cy + 1), "ثبت نشده", font("Medium", 28), (170, 165, 195), anchor="lm")
        else:
            val = "{:,}".format(d.get("msgs") or 0)
            dr.text((x, cy + 1), val, font=val_f, fill=(255, 255, 255), anchor="lm")
            draw_text(dr, (x + val_f.getlength(val) + 12, cy + 2), "پیام", font("Medium", 27), (200, 195, 222), anchor="lm")
    return img, slots


def compose_panel(panel, slots, t, out_w, cache):
    sc = out_w / W
    if "panel" not in cache:
        cache["panel"] = panel if sc == 1 else panel.resize((out_w, round(PH * sc)), Image.LANCZOS)
    fr = cache["panel"].copy()
    for name, x, y, size in slots:
        try:
            frames = sprite(name, max(8, round(size * sc)))
        except Exception:
            continue
        f = frames[int(t * len(frames)) % len(frames)]
        fr.alpha_composite(f, (round(x * sc), round(y * sc)))
    return fr


def photo_bg(data, seed):
    """the full profile photo on the left part of the card, fading into the Wakhan background on the right"""
    base = plain_bg(seed)
    bw, bh = base.size
    pw = int(bw * 0.54)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    sc = max(pw / im.width, bh / im.height)
    im = im.resize((max(pw, round(im.width * sc)), max(bh, round(im.height * sc))), Image.LANCZOS)
    top = int((im.height - bh) * 0.30)
    left = (im.width - pw) // 2
    im = im.crop((left, top, left + pw, top + bh))
    from PIL import ImageEnhance
    im = ImageEnhance.Color(im).enhance(1.12)
    import numpy as np
    x = np.linspace(0, 1, pw, dtype=np.float32)
    fade = np.clip((1 - x) / 0.45, 0, 1) ** 1.3          # solid on the left, soft fade towards the text side
    mask = Image.fromarray((np.repeat(fade[None, :], bh, 0) * 255).astype(np.uint8), "L")
    base.paste(im, (0, 0), mask)
    return base


def plain_bg(seed):
    bw, bh = int(W * ZOOM), int(H * ZOOM)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
    cr = cairo.Context(surf)
    cr.translate((bw - W) / 2, (bh - H) / 2)
    cr.save(); cr.translate(-(bw - W) / 2, -(bh - H) / 2); cr.scale(bw / W, bh / H); background(cr, seed); cr.restore()
    surf.flush()
    return Image.frombuffer("RGBA", (bw, bh), bytes(surf.get_data()), "raw", "BGRa", 0, 1).convert("RGB")


def layers(d):
    """(background RGB a little larger than the card, UI RGBA, geometry for the animation)"""
    seed = int(d.get("uid") or 0)
    has_photo = bool(d.get("avatar"))
    bgimg = None
    if has_photo:
        try:
            bgimg = photo_bg(d["avatar"], seed)
        except Exception:
            bgimg, has_photo = None, False
    if bgimg is None:
        bgimg = plain_bg(seed)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    if has_photo:   # darken / tint so the text stays readable, the photo still shows at the top-left
        g1 = cairo.LinearGradient(0, 0, W, 0)
        g1.add_color_stop_rgba(0, 0.04, 0.03, 0.12, 0.10)
        g1.add_color_stop_rgba(0.30, 0.05, 0.03, 0.12, 0.18)
        g1.add_color_stop_rgba(0.55, 0.06, 0.02, 0.10, 0.55)
        g1.add_color_stop_rgba(1, 0.06, 0.02, 0.10, 0.70)
        cr.set_source(g1); cr.paint()
        g2 = cairo.LinearGradient(0, H * 0.45, 0, H)
        g2.add_color_stop_rgba(0, 0.05, 0.02, 0.10, 0)
        g2.add_color_stop_rgba(0.45, 0.05, 0.02, 0.10, 0.60)
        g2.add_color_stop_rgba(1, 0.05, 0.02, 0.10, 0.90)
        cr.set_source(g2); cr.paint()
        tint = cairo.RadialGradient(W * 0.85, H * 0.1, 0, W * 0.85, H * 0.1, W * 0.6)
        tint.add_color_stop_rgba(0, 0.75, 0.10, 0.25, 0.28)
        tint.add_color_stop_rgba(1, 0.75, 0.10, 0.25, 0)
        cr.set_source(tint); cr.paint()
        lg = cairo.LinearGradient(0, 0, W, 0)
        lg.add_color_stop_rgba(0, 1, 1, 1, 0); lg.add_color_stop_rgba(0.5, 1, 0.85, 0.5, 0.55); lg.add_color_stop_rgba(1, 1, 1, 1, 0)
        cr.set_source(lg); cr.rectangle(0, 0, W, 3); cr.fill()
    else:
        cr.push_group()
        icon(cr, "shield", 230, 200, 300, (1, 0.85, 0.6))
        cr.pop_group_to_source()
        cr.paint_with_alpha(0.06)
    AV, AX, AY = 232, 1010, 56            # avatar box (right side, RTL)
    cx, cy = AX + AV / 2, AY + AV / 2
    # avatar glow + gradient ring
    rg = cairo.RadialGradient(cx, cy, AV * 0.3, cx, cy, AV * 0.85)
    rg.add_color_stop_rgba(0, 1, 0.55, 0.3, 0.45)
    rg.add_color_stop_rgba(1, 1, 0.3, 0.4, 0)
    cr.set_source(rg); cr.arc(cx, cy, AV * 0.85, 0, 2 * math.pi); cr.fill()
    ring = cairo.LinearGradient(AX, AY, AX + AV, AY + AV)
    ring.add_color_stop_rgb(0, 1.0, 0.86, 0.42)
    ring.add_color_stop_rgb(0.5, 0.98, 0.45, 0.20)
    ring.add_color_stop_rgb(1, 0.86, 0.10, 0.32)
    cr.set_source_rgba(1, 1, 1, 0.16); cr.set_line_width(7); cr.arc(cx, cy, AV / 2 + 5.5, 0, 2 * math.pi); cr.stroke()
    cr.set_source_rgb(0.07, 0.06, 0.14); cr.arc(cx, cy, AV / 2 + 2, 0, 2 * math.pi); cr.fill()
    av = avatar_img(d["avatar"], AV) if d.get("avatar") else None
    if av is None:  # initial letter on gradient
        ag = cairo.LinearGradient(AX, AY, AX + AV, AY + AV)
        h = (seed % 360) / 360
        import colorsys
        ag.add_color_stop_rgb(0, *colorsys.hsv_to_rgb(h, 0.55, 0.95))
        ag.add_color_stop_rgb(1, *colorsys.hsv_to_rgb((h + 0.12) % 1, 0.75, 0.55))
        cr.set_source(ag); cr.arc(cx, cy, AV / 2 - 2, 0, 2 * math.pi); cr.fill()
    # role pill under the avatar
    role = d.get("role") or ""
    c1, c2, tc = ROLE_COLORS.get(d.get("role_kind") or "member", ROLE_COLORS["member"])
    role, role_f = fit(role, "Bold", 30, 380, 20)
    rw = max(150, min(430, tsize(role, role_f)[0] + 64))
    px, py, ph = min(cx - rw / 2, W - 24 - rw), AY + AV + 22, 50       # a long title never runs off the card
    pg = cairo.LinearGradient(px, py, px + rw, py + ph)
    pg.add_color_stop_rgb(0, *c1); pg.add_color_stop_rgb(1, *c2)
    rrect(cr, px, py + 4, rw, ph, ph / 2); cr.set_source_rgba(0, 0, 0, 0.30); cr.fill()
    rrect(cr, px, py, rw, ph, ph / 2); cr.set_source(pg); cr.fill()
    hl = cairo.LinearGradient(0, py, 0, py + ph)
    hl.add_color_stop_rgba(0, 1, 1, 1, 0.45); hl.add_color_stop_rgba(0.5, 1, 1, 1, 0)
    rrect(cr, px + 3, py + 3, rw - 6, ph / 2, ph / 4); cr.set_source(hl); cr.fill()
    # stat tiles (glass) — right to left: messages, rank, warns
    TY, TH, TW, GAP = 412, 124, 300, 24
    tiles = [("msg", "پیام‌ها", "{:,}".format(d.get("msgs") or 0)),
             ("trophy", "رتبه در گروپ", ("%d" % d["rank"]) if d.get("rank") else "-"),
             ("warn", "اخطار", "%d/%d" % (d.get("warns") or 0, d.get("warn_max") or 3))]
    x = W - 60
    boxes = []
    for kind, label, val in tiles:
        glass(cr, x - TW, TY, TW, TH)
        icon(cr, kind, x - 46, TY + 46, 40, (1.0, 0.80, 0.42) if kind != "warn" or not d.get("warns") else (1.0, 0.45, 0.45))
        boxes.append((x, label, val))
        x -= TW + GAP
    # level box (glass) on the left
    LX = 60
    LW = x + GAP - LX - GAP
    glass(cr, LX, TY, LW, TH)
    # XP bar across the bottom
    BY, BH = 582, 24
    bx, bw = 60, W - 120
    rrect(cr, bx, BY, bw, BH, BH / 2); cr.set_source_rgba(1, 1, 1, 0.12); cr.fill()
    lo, hi, xp = d.get("level_from") or 0, d.get("level_to"), d.get("xp") or 0
    frac = 1.0 if not hi else max(0.0, min(1.0, (xp - lo) / max(1, hi - lo)))
    fw = max(BH, bw * frac)
    bgr = cairo.LinearGradient(bx + bw - fw, 0, bx + bw, 0)     # fills from the right (RTL)
    bgr.add_color_stop_rgb(0, 1.0, 0.45, 0.25); bgr.add_color_stop_rgb(1, 1.0, 0.84, 0.40)
    rrect(cr, bx + bw - fw, BY, fw, BH, BH / 2); cr.set_source(bgr); cr.fill()
    sh = cairo.LinearGradient(0, BY, 0, BY + BH)
    sh.add_color_stop_rgba(0, 1, 1, 1, 0.5); sh.add_color_stop_rgba(0.55, 1, 1, 1, 0)
    rrect(cr, bx + bw - fw + 4, BY + 3, max(0, fw - 8), BH / 2 - 2, BH / 4); cr.set_source(sh); cr.fill()
    # footer brand shield
    icon(cr, "shield", 86, 670, 34, (1.0, 0.80, 0.42))
    # chips (right side of footer)
    chips = []
    if d.get("premium"):
        chips.append(("star", "پریمیوم", (1.0, 0.80, 0.42)))
    if d.get("since"):
        chips.append(("calendar", "عضو از " + d["since"], (0.75, 0.85, 1.0)))
    chips.append(("check" if not d.get("black") else "warn",
                  "پرونده پاک" if not d.get("black") else "در لیست سیاه",
                  (0.45, 0.95, 0.70) if not d.get("black") else (1.0, 0.45, 0.45)))
    chip_pos = []
    x = W - 60
    for kind, text, col in chips:
        tw = tsize(text, font("Medium", 24))[0]
        cw = tw + (64 if kind else 36)
        glass(cr, x - cw, 646, cw, 48, 24, 0.10)
        if kind:
            icon(cr, kind, x - 28, 670, 22, col)
        chip_pos.append((x - (44 if kind else 18), text, col))
        x -= cw + 12
    chips_left = x
    surf.flush()
    img = Image.frombuffer("RGBA", (W, H), bytes(surf.get_data()), "raw", "BGRa", 0, 1).copy()
    if av is not None:
        mask = Image.new("L", (AV * 3, AV * 3), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, AV * 3 - 1, AV * 3 - 1), fill=255)
        mask = mask.resize((AV - 4, AV - 4), Image.LANCZOS)
        img.paste(av.resize((AV - 4, AV - 4), Image.LANCZOS), (AX + 2, AY + 2), mask)
    dr = ImageDraw.Draw(img)
    if av is None:
        ini = (d.get("name") or "?").strip()[:1] or "?"
        draw_text(dr, (cx, cy + 6), ini, font("Black", 120), (255, 255, 255), anchor="mm")
    # role text
    draw_text(dr, (px + rw / 2, py + ph / 2 + 2), role, role_f, tuple(int(v * 255) for v in tc), anchor="mm")
    # name, username, id (to the left of the avatar, right aligned)
    RX = AX - 44
    name, fn = fit(d.get("name") or "-", "Black", 66, RX - 80)
    draw_text(dr, (RX, 80), name, fn, (255, 255, 255), anchor="ra")
    un = ("@" + d["username"]) if d.get("username") else "بدون یوزرنیم"
    draw_text(dr, (RX, 176), un, font("Medium", 34), (255, 196, 140) if d.get("username") else (190, 190, 210), anchor="ra")
    # id chip
    idt = "ID  %d" % d.get("uid", 0)
    iw = tsize(idt, font("Bold", 32))[0] + 48
    chip = Image.new("RGBA", (iw, 58), (0, 0, 0, 0))
    ImageDraw.Draw(chip).rounded_rectangle((0, 0, iw - 1, 57), radius=18, fill=(255, 255, 255, 30), outline=(255, 255, 255, 70), width=2)
    img.alpha_composite(chip, (int(RX - iw), 236))
    dr.text((RX - iw / 2, 265), idt, font=font("Bold", 32), fill=(255, 255, 255), anchor="mm")
    # tiles text
    for (xr, label, val) in boxes:
        draw_text(dr, (xr - 82, TY + 26), label, font("Medium", 26), (215, 210, 235), anchor="ra")
        draw_text(dr, (xr - 26, TY + 112), val, font("Black", 50), (255, 222, 160), anchor="rs")
    # level box text
    lvl = d.get("level") or ""
    draw_text(dr, (LX + LW - 26, TY + 26), "سطح", font("Medium", 26), (215, 210, 235), anchor="ra")
    lv, lf = fit(lvl, "Black", 44, LW - 52, 28)
    draw_text(dr, (LX + LW - 26, TY + 108), lv, lf, (255, 255, 255), anchor="rs")
    # XP texts above the bar
    nl = d.get("next_level")
    left = ("تا «%s»" % nl) if nl else "بالاترین سطح"
    draw_text(dr, (W - 60, BY - 14), "امتیاز {:,}".format(xp) + ("" if not hi else "  /  {:,}".format(hi)), font("Bold", 26), (255, 230, 190), anchor="rs")
    draw_text(dr, (60, BY - 14), left + ("  %d٪" % round(frac * 100) if nl else ""), font("Medium", 24), (210, 205, 230), anchor="ls")
    # footer texts
    draw_text(dr, (112, 670), "WAKHAN GUARD", font("Black", 26), (255, 214, 150), anchor="lm")
    gx = 112 + tsize("WAKHAN GUARD", font("Black", 26))[0] + 18
    room = chips_left - gx - 40
    if d.get("group") and room > 90:
        gt, gf = fit(d.get("group") or "", "Medium", 22, room, 18)
        dr.ellipse((gx, 667, gx + 6, 673), fill=(200, 195, 220))
        draw_text(dr, (gx + 16, 671), gt, gf, (200, 195, 220), anchor="lm")
    for (xr, text, col) in chip_pos:
        draw_text(dr, (xr, 669), text, font("Medium", 24), tuple(int(v * 255) for v in col), anchor="rm")
    geo = {"ring": (cx, cy, AV / 2 + 5.5), "bar": (bx, BY, bw, BH, fw)}
    return bgimg, img, geo


def ring_img(r, scale):
    """rotating gold-ruby comet ring"""
    import numpy as np
    size = int((r + 8) * 2 * scale) + 2
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dist = np.hypot(xx - c, yy - c)
    ang = (np.arctan2(yy - c, xx - c) / (2 * np.pi)) % 1.0
    w = 5.5 * scale
    band = np.clip(1 - np.abs(dist - r * scale) / w, 0, 1) ** 0.8
    gold, orange, ruby = np.array([255, 220, 110]), np.array([250, 120, 50]), np.array([220, 30, 80])
    t = ang[..., None]
    col = np.where(t < 0.5, gold + (orange - gold) * (t / 0.5), orange + (ruby - orange) * ((t - 0.5) / 0.5))
    tail = 0.35 + 0.65 * ang                    # bright head, fading tail
    head = np.exp(-((1 - ang) * 40) ** 2) * 0.9  # white-hot comet head
    col = col * (1 - head[..., None]) + 255 * head[..., None]
    a = (band * tail * 255).clip(0, 255)
    rgba = np.dstack([col.clip(0, 255), a]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def sweep_img(w, h):
    import numpy as np
    xx = np.arange(w, dtype=np.float32)
    a = np.exp(-((xx - w / 2) / (w / 5)) ** 2) * 46
    band = np.zeros((h, w, 4), np.uint8)
    band[..., :3] = 255
    band[..., 3] = a.astype(np.uint8)[None, :]
    return Image.fromarray(band, "RGBA").rotate(-18, resample=Image.BICUBIC, expand=True)


def compose(bgimg, ui, geo, t, out_w=W, cache=None):
    """one frame at time t (0..1, loops); cache keeps the scaled layers between frames"""
    sc = out_w / W
    oh = round(H * sc)
    if cache is None:
        cache = {}
    if "ui" not in cache:
        cache["ui"] = ui if sc == 1 else ui.resize((out_w, oh), Image.LANCZOS)
        cache["bg"] = bgimg if sc == 1 else bgimg.resize((round(bgimg.width * sc), round(bgimg.height * sc)), Image.LANCZOS)
        cache["ring"] = ring_img(geo["ring"][2], sc)
        cache["sweep"] = sweep_img(int(260 * sc), int(H * 1.5 * sc))
    bg = cache["bg"]
    z = 1.015 + (ZOOM - 1.015) * (0.5 - 0.5 * math.cos(2 * math.pi * t))   # breathing zoom, seamless loop
    cw, ch = bg.width / z, bg.height / z
    mx = (bg.width - cw) / 2
    ox = mx + math.sin(2 * math.pi * t) * min(mx, 6 * sc)              # slight drift
    oy = (bg.height - ch) / 2
    ox, oy = max(0.0, min(ox, bg.width - cw)), max(0.0, min(oy, bg.height - ch))
    frame = bg.resize((out_w, oh), Image.BILINEAR, box=(ox, oy, ox + cw, oy + ch)).convert("RGBA")
    frame.alpha_composite(cache["ui"])
    cx, cy, r = geo["ring"]
    ring = cache["ring"].rotate(-360 * t, resample=Image.BICUBIC)
    frame.alpha_composite(ring, (round(cx * sc - ring.width / 2), round(cy * sc - ring.height / 2)))
    # light sweep across the card in the first half of the loop
    if 0.08 < t < 0.58:
        sw = cache["sweep"]
        p = (t - 0.08) / 0.5
        x = round(-sw.width + (out_w + sw.width) * p)
        frame.alpha_composite(sw, (x, round(-0.25 * oh)) if x >= 0 else (0, round(-0.25 * oh)), (0 if x >= 0 else -x, 0))
    # shimmer running along the level bar (right to left)
    bx, by, bw, bh, fw = geo["bar"]
    if fw > bh * 2:
        hx = bx + bw - ((t * 1.25) % 1.0) * (fw + 60) + 30
        if bx + bw - fw <= hx <= bx + bw:
            if "spark" not in cache:
                sp = Image.new("L", (int(70 * sc) or 1, int(bh * sc) or 1), 0)
                ImageDraw.Draw(sp).ellipse((0, 0, sp.width - 1, sp.height - 1), fill=150)
                sp = sp.filter(ImageFilter.GaussianBlur(4 * sc))
                cache["spark"] = Image.merge("RGBA", (Image.new("L", sp.size, 255),) * 3 + (sp,))
            spk = cache["spark"]
            frame.alpha_composite(spk, (round(hx * sc - spk.width / 2), round(by * sc)))
    return frame.convert("RGB")


def full_frame(parts, t, out_w, cache):
    bgimg, ui, geo, panel, slots = parts
    top = compose(bgimg, ui, geo, t, out_w, cache)
    if panel is None:
        return top
    bottom = compose_panel(panel, slots, t, out_w, cache).convert("RGB")
    fr = Image.new("RGB", (top.width, top.height + bottom.height))
    fr.paste(top, (0, 0)); fr.paste(bottom, (0, top.height))
    return fr


def all_layers(d, with_panel=True):
    bgimg, ui, geo = layers(d)
    panel, slots = panel_layer(d) if with_panel else (None, [])
    return bgimg, ui, geo, panel, slots


def render(d, with_panel=True):
    """still PNG (first frame)"""
    out = io.BytesIO()
    full_frame(all_layers(d, with_panel), 0.0, W, {}).save(out, "PNG")
    return out.getvalue()


def render_video(d, out_w=960, fps=25, secs=3.0, with_panel=True):
    """looping silent MP4 (Telegram shows it like a GIF); returns (mp4 bytes, width, height)"""
    import subprocess, tempfile
    parts = all_layers(d, with_panel)
    n = int(fps * secs)
    cache = {}
    probe = full_frame(parts, 0.0, out_w, cache)
    oh = probe.height // 2 * 2
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "card.mp4")
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", "%dx%d" % (out_w, oh), "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                              "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", out], stdin=subprocess.PIPE)
        try:
            for i in range(n):
                fr = full_frame(parts, i / n, out_w, cache)
                if fr.size != (out_w, oh):
                    fr = fr.crop((0, 0, out_w, oh))
                p.stdin.write(fr.tobytes())
            p.stdin.close()
            if p.wait(60) != 0:
                raise RuntimeError("ffmpeg failed")
        finally:
            if p.poll() is None:
                p.kill()
        return open(out, "rb").read(), out_w, oh


if __name__ == "__main__":
    import sys, time
    t = time.time()
    demo = dict(name="محمد ارشاد رحیمی", username="ershad_af", uid=7481203395, role="سلطان گروپ", role_kind="owner",
                premium=True, dc=4, msgs=12480, xp=1240, level="نگهبان", next_level="قهرمان پامیر", level_from=500,
                level_to=1500, rank=1, total=342, warns=0, warn_max=3, black=False, since="1403/08/12",
                group="واخان | گپ و گفت", avatar=open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else None)
    open("/home/claude/idcard/sample1.png", "wb").write(render(demo))
    demo2 = dict(demo, name="Sara", username=None, uid=6123456789, role="عضو عادی", role_kind="member", premium=False,
                 msgs=86, xp=86, level="عضو فعال", next_level="سرباز واخان", level_from=50, level_to=200, rank=57,
                 warns=1, since="1404/09/30", avatar=None, dc=2)
    open("/home/claude/idcard/sample2.png", "wb").write(render(demo2))
    print("ms", (time.time() - t) * 1000 / 2)
