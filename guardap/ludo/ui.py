"""the six logos of the games page as webp (cut to their content, about three times the size they are shown at) with a version of their content"""
import hashlib, os
from PIL import Image
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ui'); os.makedirs(O, exist_ok=True); H = hashlib.sha256()
def logo(k):
    a = Image.open('/home/claude/d3/out/logo_%s_512.png' % k).convert('RGBA'); a = a.crop(a.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()); w, h = a.size; m = max(w, h) if k != 'mafia' else w
    s = Image.new('RGBA', (m, max(m, h)), (0, 0, 0, 0)); s.paste(a, ((m - w) // 2, s.size[1] - h)); return s.resize((264, round(264 * s.size[1] / m)), Image.LANCZOS)
for k in ('mafia', 'court', 'ludo', 'chess', 'quiz', 'word'):
    f = O + '/logo_%s.webp' % k; logo(k).save(f, quality=88, method=6); H.update(open(f, 'rb').read()); print(k, os.path.getsize(f))
open(O + '/VERSION', 'w').write('u' + H.hexdigest()[:9]); print(open(O + '/VERSION').read())
