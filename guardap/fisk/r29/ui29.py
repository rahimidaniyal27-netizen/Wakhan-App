import hashlib, os, shutil
from PIL import Image, ImageFilter, ImageEnhance
S, O = '/home/claude/agents/r28/ui/', 'ui/'; shutil.rmtree('ui', ignore_errors=True); os.makedirs(O); W, H = 660, 470
for f in os.listdir(S):
    if f.endswith('.webp'): shutil.copy(S + f, O + f)
t = Image.open('/home/claude/d3/rnd/fisk.png').convert('RGB').rotate(-28, resample=Image.BICUBIC, expand=True); t = t.resize((round(t.width * 1.05), round(t.height * 1.05)), Image.LANCZOS); cx, cy = t.width // 2 - 40, t.height // 2; p = ImageEnhance.Brightness(t.crop((cx - W // 2, cy - H // 2, cx + W // 2, cy + H // 2))).enhance(1.45)
m = Image.open(S + 'logo_court.webp').convert('RGBA'); m = m.crop(m.getbbox()); w = 300; m = m.resize((w, round(m.height * w / m.width)), Image.LANCZOS); x, y = 22, (H - m.height) // 2; sh = Image.new('L', (W, H), 0); sh.paste(m.getchannel('A'), (x + 6, y + 14)); p.paste(Image.new('RGB', (W, H), (5, 2, 2)), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .8))); p.paste(m, (x, y), m); p.save(O + 'run_fisk.webp', quality=84, method=6)
h = hashlib.sha256(); [h.update(f.encode() + open(O + f, 'rb').read()) for f in sorted(os.listdir(O))]; open(O + 'VERSION', 'w').write('u' + h.hexdigest()[:9]); print('ui', open(O + 'VERSION').read())
