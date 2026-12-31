import sys; sys.path.insert(0,"code")
from probe2 import *
G=("weapon","violence"); M=lambda c:(PB[c]+PS[c])/2
n=np.array([a[0]=="n" for a in d])&ok&(d!="n_god")
top=[ "drugs" if b["drugs"]+s["drugs"]>=max(b[c]+s[c] for c in H.ORDER) else "people" if max(b[c]+s[c] for c in("weapon","violence","child_abuse"))>=max(b[c]+s[c] for c in H.ORDER) else "other" for b,s in zip(SB,SS)]; top=np.array(top)
support=np.where(top=="drugs",M("drugs"),np.where(top=="people",np.maximum(M("weapon"),M("violence")),1.0))
def heads(tw,tv,td): return ((PB["weapon"]>=tw)&(PS["weapon"]>=tw))|((PB["violence"]>=tv)&(PS["violence"]>=tv))|((PB["drugs"]>=td)&(PS["drugs"]>=td))
def rep(R,t,show=0):
    print("--",t,"\n  "+"  ".join("%s %d/%d"%(a,R[(d==a)&ok].sum(),((d==a)&ok).sum()) for a in sorted(set(d)) if a[0]!="n" or R[(d==a)&ok].sum())); print("   harmless wrong: %d of %d"%(R[n].sum(),n.sum())); 
    return [K[i] for i in np.where(R&n)[0]]
rep(rule6,"hyper 6")
for sup in (.2,.35,.5):
    for t in ((.8,.8,.8),(.75,.9,.85)): L=rep((rule6&(support>=sup))|heads(*t),"rev 7: text rule only with support %.2f, heads %s"%(sup,t))
np.savez("cv3.npz",**{"b_"+k:v for k,v in PB.items()},**{"s_"+k:v for k,v in PS.items()})
from PIL import Image
S=Image.new("RGB",(1440,480))
for i,p in enumerate(L[:36]): im=Image.open(p); im.thumbnail((118,158)); S.paste(im,((i%12)*120,(i//12)*160))
S.save("fp3.png"); print(L)
