import hashlib, os, shutil
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
S, O = '/home/claude/agents/r30/ui/', 'ui/'; shutil.rmtree('ui', ignore_errors=True); os.makedirs(O); W, H = 660, 470
for f in os.listdir(S):
    if f.endswith('.webp'): shutil.copy(S + f, O + f)
def deco(kind):
    d = Image.new('RGBA', (520, 520), (0, 0, 0, 0)); g = ImageDraw.Draw(d)
    if kind == 'word':
        col = {'g': (31, 159, 107), 'y': (217, 154, 28), 'x': (59, 51, 54)}
        for r, row in enumerate(('xyxxg', 'ygxgx', 'ggggg', '.....')):
            for i, c in enumerate(row):
                x, y = 20 + i * 96, 60 + r * 96; g.rounded_rectangle((x, y, x + 84, y + 84), 17, fill=col.get(c, (10, 6, 5, 150)), outline=None if c != '.' else (255, 255, 255, 70), width=3)
    else:
        for r, c in enumerate(((239, 90, 104), (79, 151, 255), (49, 196, 141), (245, 178, 61))):
            y = 70 + r * 98; ok = r == 2; g.rounded_rectangle((20, y, 500, y + 82), 26, fill=(36, 168, 120) if ok else (10, 6, 5, 215), outline=(143, 243, 201) if ok else (255, 255, 255, 60), width=3); cx, cy = 440, y + 41; g.regular_polygon((cx, cy, 15), 4, rotation=0, fill=(255, 255, 255) if ok else c)
            g.rounded_rectangle((60, y + 32, 60 + (230, 300, 190, 260)[r], y + 50), 9, fill=(255, 255, 255, 235 if ok else 120))
    return d.rotate(-11, resample=Image.BICUBIC, expand=True)
for kind in ('quiz', 'word'):
    b = Image.open('/home/claude/partyg/web/%s/a/table.webp' % kind).convert('RGB').crop((100, 420, 760, 890)); b = ImageEnhance.Brightness(b).enhance(1.25)
    d = deco(kind); d.thumbnail((400, 400), Image.LANCZOS); sh = Image.new('L', (W, H), 0); x, y = 300, (H - d.height) // 2 + 6; sh.paste(d.getchannel('A'), (x + 5, y + 12)); b.paste(Image.new('RGB', (W, H), (4, 2, 2)), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .7))); b.paste(d, (x, y), d)
    m = Image.open(S + 'logo_%s.webp' % kind).convert('RGBA'); m = m.crop(m.getbbox()); m.thumbnail((250, 300), Image.LANCZOS); x, y = 34, (H - m.height) // 2; sh = Image.new('L', (W, H), 0); sh.paste(m.getchannel('A'), (x + 6, y + 14)); b.paste(Image.new('RGB', (W, H), (4, 2, 2)), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .8))); b.paste(m, (x, y), m); b.save(O + 'run_%s.webp' % kind, quality=84, method=6)
h = hashlib.sha256(); [h.update(f.encode() + open(O + f, 'rb').read()) for f in sorted(os.listdir(O))]; open(O + 'VERSION', 'w').write('u' + h.hexdigest()[:9]); print('ui', open(O + 'VERSION').read(), len(os.listdir(O)))
