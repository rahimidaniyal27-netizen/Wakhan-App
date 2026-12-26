import hashlib, os, shutil
from PIL import Image, ImageFilter, ImageEnhance
S, O = '/home/claude/agents/r29/app29/wkgames/ui/', 'ui/'; shutil.rmtree('ui', ignore_errors=True); os.makedirs(O); W, H = 660, 470
for f in os.listdir(S):
    if f.endswith('.webp'): shutil.copy(S + f, O + f)
# the board with a few pieces, turned a little; the logo of the tile on it
b = Image.open('/home/claude/chessg/web/a/table.webp').convert('RGB'); k = b.width / 430; P = '/home/claude/d3/chess/'
for q, c in (('c5', 'bp'), ('e5', 'bp'), ('d6', 'bn'), ('g6', 'bb'), ('f5', 'wn'), ('g4', 'wq'), ('e4', 'wp'), ('d4', 'wp'), ('f3', 'wr'), ('h5', 'bk')):
    i = Image.open(P + c + '.png').convert('RGBA'); n = round(54 * k); i = i.resize((n, n), Image.LANCZOS); x = round((215 - 176 + 'abcdefgh'.index(q[0]) * 44 - 5) * k); y = round((430 - 176 + (8 - int(q[1])) * 44 - 9) * k); sh = Image.new('L', b.size, 0); sh.paste(i.getchannel('A'), (x + 3, y + 7)); b.paste((10, 4, 2), (0, 0), sh.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .7))); b.paste(i, (x, y), i)
t = b.rotate(-14, resample=Image.BICUBIC, expand=True); cx, cy = round(t.width * .60), round(t.height * .47); p = ImageEnhance.Brightness(t.crop((cx - W // 2, cy - H // 2, cx + W // 2, cy + H // 2))).enhance(1.16)
m = Image.open(S + 'logo_chess.webp').convert('RGBA'); m = m.crop(m.getbbox()); w = 230; m = m.resize((w, round(m.height * w / m.width)), Image.LANCZOS); m.thumbnail((260, 330)); x, y = 34, (H - m.height) // 2; sh = Image.new('L', (W, H), 0); sh.paste(m.getchannel('A'), (x + 6, y + 14)); p.paste(Image.new('RGB', (W, H), (5, 2, 2)), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .8))); p.paste(m, (x, y), m); p.save(O + 'run_chess.webp', quality=84, method=6)
h = hashlib.sha256(); [h.update(f.encode() + open(O + f, 'rb').read()) for f in sorted(os.listdir(O))]; open(O + 'VERSION', 'w').write('u' + h.hexdigest()[:9]); print('ui', open(O + 'VERSION').read())
