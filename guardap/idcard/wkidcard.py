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
    """text ready for drawing: raqm shapes by itself; otherwise reshape + bidi"""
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


def render(d):
    """d: name, username, uid, role, role_kind, premium, dc, msgs, xp, level, next_level, level_from, level_to,
    rank, total, warns, warn_max, black, since, group, avatar(bytes|None)"""
    seed = int(d.get("uid") or 0)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    background(cr, seed)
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
    cr.set_source(ring); cr.arc(cx, cy, AV / 2 + 9, 0, 2 * math.pi); cr.fill()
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
    rw = max(150, min(330, tsize(role, font("Bold", 30))[0] + 64))
    px, py, ph = cx - rw / 2, AY + AV + 22, 50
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
    bg = cairo.LinearGradient(bx + bw - fw, 0, bx + bw, 0)     # fills from the right (RTL)
    bg.add_color_stop_rgb(0, 1.0, 0.45, 0.25); bg.add_color_stop_rgb(1, 1.0, 0.84, 0.40)
    rrect(cr, bx + bw - fw, BY, fw, BH, BH / 2); cr.set_source(bg); cr.fill()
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
    if d.get("dc"):
        chips.append((None, "DC%d" % d["dc"], (0.85, 0.85, 0.95)))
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
    surf.flush()
    img = Image.frombuffer("RGBA", (W, H), bytes(surf.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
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
    draw_text(dr, (cx, py + ph / 2 + 2), role, font("Bold", 30), tuple(int(v * 255) for v in tc), anchor="mm")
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
    img.paste(chip, (int(RX - iw), 236), chip)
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
    gt, gf = fit(d.get("group") or "", "Medium", 22, 300, 18)
    gx = 112 + tsize("WAKHAN GUARD", font("Black", 26))[0] + 18
    dr.ellipse((gx, 667, gx + 6, 673), fill=(200, 195, 220))
    draw_text(dr, (gx + 16, 671), gt, gf, (200, 195, 220), anchor="lm")
    for (xr, text, col) in chip_pos:
        draw_text(dr, (xr, 669), text, font("Medium", 24), tuple(int(v * 255) for v in col), anchor="rm")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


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
