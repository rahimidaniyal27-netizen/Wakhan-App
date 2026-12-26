import sys
from PIL import Image
names = sys.argv[2:]; ims = [Image.open('/home/claude/ludot/out/%s.png' % n).convert('RGB') for n in names]; h = int(sys.argv[1]); ims = [i.resize((int(i.width * h / i.height), h), Image.LANCZOS) for i in ims]
W = sum(i.width for i in ims) + 12 * (len(ims) - 1); s = Image.new('RGB', (W, h), (38, 38, 42)); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width + 12
s.save('/home/claude/ludot/out/_sheet.png'); print(s.size)
