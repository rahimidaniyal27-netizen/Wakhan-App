"""crops of the heads (or any place) of all pictures as one sheet:  python3 heads.py out suffix size zoom role:x,y ..."""
import sys
from PIL import Image
import numpy as np
SIDE = dict(capone=(58,14,22), magician=(58,14,22), bomber=(58,14,22), mafia=(58,14,22), zodiac=(40,32,78))
def crops(items, out, suf, S, Z, cols=4):
    n=len(items); s=Image.new('RGB',(cols*S*Z,((n+cols-1)//cols)*S*Z))
    for i,(w,x,y) in enumerate(items):
        im=Image.open('t/%s_%s.png'%(w,suf)).convert('RGBA'); bg=Image.new('RGBA',im.size,tuple(int(c*.8) for c in SIDE.get(w,(10,52,54)))+(255,)); bg.alpha_composite(im); c=bg.convert('RGB').crop((x-S//2,y-S//2,x+S//2,y+S//2)).resize((S*Z,S*Z),Image.LANCZOS); s.paste(c,((i%cols)*S*Z,(i//cols)*S*Z))
    s.save(out); print(s.size)
if __name__=="__main__": crops([(a.split(':')[0],*map(int,a.split(':')[1].split(','))) for a in sys.argv[5:]],sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
