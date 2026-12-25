import sys
from PIL import Image
o, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = [Image.open('/home/claude/fisk/out/%s.png' % f).convert('RGB') for f in sys.argv[4:]]; fs = [f.resize((w, round(f.height * w / f.width)), Image.LANCZOS) for f in fs]; H = max(f.height for f in fs); s = Image.new('RGB', (cols * (w + 8), -(-len(fs) // cols) * (H + 8)), (90, 90, 90))
for i, f in enumerate(fs): s.paste(f, (i % cols * (w + 8), i // cols * (H + 8)))
s.save(o)
