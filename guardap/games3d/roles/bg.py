import sys
from PIL import Image
def comp(ps, out, bg=((46,14,20),(10,40,44)), scale=1.):
    ims=[Image.open(p).convert('RGBA') for p in ps]; h=max(i.size[1] for i in ims); W=sum(i.size[0] for i in ims); s=Image.new('RGB',(W,h),(12,8,10)); x=0
    import numpy as np
    for k,i in enumerate(ims):
        w,hh=i.size; y=np.linspace(0,1,hh)[:,None,None]; xx=np.linspace(-1,1,w)[None,:,None]; c=np.array(bg[k%len(bg)] if len(bg)>1 else bg[0],float); g=np.clip(1.15-.55*(xx**2)-.75*(y-.35)**2*2,0.15,1.3)*c; b=Image.fromarray(np.clip(np.broadcast_to(g,(hh,w,3)),0,255).astype('uint8')).convert('RGBA'); b.alpha_composite(i); s.paste(b.convert('RGB'),(x,0)); x+=w
    if scale!=1: s=s.resize((int(s.size[0]*scale),int(s.size[1]*scale)),Image.LANCZOS)
    s.save(out)
if __name__=="__main__": comp(sys.argv[2:],sys.argv[1])
