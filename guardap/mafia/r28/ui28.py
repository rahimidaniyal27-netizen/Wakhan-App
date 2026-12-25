"""the pictures of the games page (folder ui of rev 27) + the picture of the running mafia card, put together from our own renders: the table by night and the man of
the logo; then the version of the folder.  usage: ui28.py UI_OF_REV27 OUTDIR"""
import hashlib, os, shutil, sys
from PIL import Image, ImageEnhance, ImageFilter
SRC, O = sys.argv[1], sys.argv[2]; W, H = 660, 470
shutil.rmtree(O, ignore_errors=True); os.makedirs(O)
for f in sorted(os.listdir(SRC)):
    if f.endswith('.webp'): shutil.copy(os.path.join(SRC, f), os.path.join(O, f))
t = Image.open('/home/claude/mafia/web3/a/base_night.webp').convert('RGB'); t = t.rotate(-62, resample=Image.BICUBIC, expand=True); k = .74; t = t.resize((round(t.width * k), round(t.height * k)), Image.LANCZOS)
cx, cy = t.width // 2 + 20, t.height // 2 + 6; pic = t.crop((cx - W // 2, cy - H // 2, cx - W // 2 + W, cy - H // 2 + H)); pic = ImageEnhance.Brightness(ImageEnhance.Color(pic).enhance(1.15)).enhance(1.22)
m = Image.open('/home/claude/d3/out/logo_mafia_512.png').convert('RGBA'); m = m.crop(m.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()); h = 372; m = m.resize((round(m.width * h / m.height), h), Image.LANCZOS)
x, y = -34, H - h - 34      # the card shows the middle of the picture: the man stands a little above its lower edge, his chest goes on below
glow = Image.new('L', (W, H), 0); glow.paste(m.getchannel('A'), (x, y)); g = glow.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .62)); pic.paste(Image.new('RGB', (W, H), (226, 42, 54)), (0, 0), g)
d = glow.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .75)); pic.paste(Image.new('RGB', (W, H), (8, 3, 6)), (0, 0), d)
body = m.crop((0, m.height - 6, m.width, m.height)).resize((m.width, 6 + 34), Image.BICUBIC); pic.paste(body, (x, y + h - 6), body); pic.paste(m, (x, y), m)
pic.save(os.path.join(O, 'run_mafia.webp'), quality=84, method=6)
S = hashlib.sha256()
for f in sorted(os.listdir(O)): S.update(f.encode() + open(os.path.join(O, f), 'rb').read())
open(os.path.join(O, 'VERSION'), 'w').write('u' + S.hexdigest()[:9]); print('ui', open(os.path.join(O, 'VERSION')).read(), os.path.getsize(os.path.join(O, 'run_mafia.webp')) // 1024, 'kB')
