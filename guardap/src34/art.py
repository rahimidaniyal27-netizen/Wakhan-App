# Pictures of the mini app (rev 34): small still webp files from the approved dragon emoji renders, and one light animated guard dragon for the home page.
import os, glob, hashlib
from PIL import Image
A = '/home/claude/new36/mini/assets/'; F = '/home/claude/new36/work/fin/'; D = '/home/claude/new36/work/dst/'; OUT = '/home/claude/new36/m34/art/'
ready = 'antiporn bell captcha cards chat copy credit crown dice flood game group headset help lang link lock mafia megaphone night note ok pawn photo premium report settings shield spam star stats text time unmute warn welcome'.split()
extra = {'alert': 0, 'bot': 0, 'log': 45, 'search': 0, 'calendar': 0, 'rules': 0, 'key': 0, 'mute': 30, 'ban': 0, 'kick': 0, 'info': 0, 'filter': 0, 'heart': 0, 'check': 45, 'pin': 0, 'id': 0, 'trash': 0, 'refresh': 0}
def still(im, name, px=112):
    im = im.convert('RGBA'); b = im.getbbox(); 
    im.resize((px, px), Image.LANCZOS).save(OUT + name + '.webp', 'WEBP', quality=86, method=6, exact=False)
for k in ready: still(Image.open(A + k + '.png'), k)
for k, fr in extra.items():
    p = F + 'a%s_%03d.png' % (k, fr)
    if os.path.exists(p): still(Image.open(p), k)
    else: print('missing', k)
fr = sorted(glob.glob(F + 'aguard_*.png')); print('guard frames', len(fr))
ims = [Image.open(p).convert('RGBA').resize((168, 168), Image.LANCZOS) for p in fr[::3]]
ims[0].save(OUT + 'dragon.webp', 'WEBP', save_all=True, append_images=ims[1:], duration=100, loop=0, quality=55, method=6, minimize_size=True)
ims[0].save(OUT + 'dragon0.webp', 'WEBP', quality=86, method=6)
tot = 0
for f in sorted(os.listdir(OUT)): tot += os.path.getsize(OUT + f)
print(len(os.listdir(OUT)), 'files', tot // 1024, 'KB; dragon', os.path.getsize(OUT + 'dragon.webp') // 1024, 'KB; biggest still', max(os.path.getsize(OUT + f) for f in os.listdir(OUT) if f != 'dragon.webp'))
# contact sheet of the extra ones
W = Image.new('RGB', (112 * 9 + 20, 112 * 2 + 20), (255, 245, 242))
for i, k in enumerate(list(extra) ): 
    p = OUT + k + '.webp'
    if os.path.exists(p): im = Image.open(p).convert('RGBA'); W.paste(im, (10 + (i % 9) * 112, 10 + (i // 9) * 112), im)
W.save('/home/claude/new36/m34/extra.png')
