import sys; sys.path.insert(0,"/home/claude/d3")
from human import *
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
def comps(p):
    f=p["f"]; n=len(p["v"]); e=np.array([(x[i],x[(i+1)%len(x)]) for x in f for i in range(len(x))])
    # weld
    q,inv=np.unique(np.round(p["v"],3),axis=0,return_inverse=True); inv=inv.ravel(); e=inv[e]
    k,l=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(q),)*2)); return k,l[inv]
v=shape(sex="male",old=.4,muscle=.5,weight=.6)
for kind,name in [("clothes","male_elegantsuit01"),("clothes","female_elegantsuit01"),("clothes","male_casualsuit05"),("clothes","male_casualsuit03"),("clothes","male_casualsuit01"),("clothes","fedora"),("hair","short04"),("hair","short01"),("hair","short02"),("hair","short03"),("hair","bob02"),("hair","bob01"),("hair","long01"),("hair","ponytail01"),("hair","Braid01"),("hair","afro01"),("eyes","HighPolyEyes"),("eyebrows","eyebrow006"),("eyelashes","eyelashes02")]:
    p=part(kind,name,v); k,l=comps(p); vz=z(p["v"]); print("==",name,len(vz),"faces",len(p["f"]),"comps",k)
    s=np.bincount(l); 
    for c in np.argsort(-s)[:14]:
        m=l==c; uvs=[]
        for f,ft in zip(p["f"],p["ft"]):
            if l[f[0]]==c: uvs+=ft
        uv=p["uv"][np.array(uvs)] if uvs else np.zeros((1,2))
        print("  n=%5d"%s[c],"min",np.round(vz[m].min(0),2),"max",np.round(vz[m].max(0),2),"uv",np.round(uv.min(0),2),np.round(uv.max(0),2))
B=base(); print({k:len(x) for k,x in B[4].items() if not k.startswith("joint")})
