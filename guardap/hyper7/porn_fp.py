"""the anti-porn rule of the server on harmless pictures only: today's gate, and the deep model on every picture"""
import sys,os,glob,time,json,random
sys.path.insert(0,"/home/claude/new36/repo/guardap"); import types
import wkvision as V; V.DIR="/home/claude/hvlab/m"; V.FP_DB="/home/claude/hvlab/fp.sqlite"
n=types.ModuleType("nsfw"); n.classify_images=lambda *a:{}; sys.modules["nsfw"]=n
from nudenet import NudeDetector
small=NudeDetector(); assert V.ready()
S=[("data2/n_skin",200),("data/n_pet",30),("data/n_food",50),("data/n_sport",60),("data2/n_any",120),("data/n_meme",80),("data2/n_hard",60),("data/n_sticker",50),("data/n_smoke",60),("data2/v_more",60),("data2/n_alcohol",40)]
out=json.load(open("porn.json")) if os.path.exists("porn.json") else {}
t=time.time()
for d,k in S:
    f=sorted(glob.glob(d+"/*.jpg")); random.Random(1).shuffle(f)
    for p in f[:k]:
        if p in out: continue
        V._TL.left=4; s=V._parts(small.detect(p)); e=V.enrich(p,s); g="__SEV_HIGH__" in e
        if not g: e["__SEV_LOW__"],e["__SEV_MED__"],e["__SEV_HIGH__"]=V._severity(V._rgb(p))
        out[p]={"gate":g,**{a:round(float(b),4) for a,b in e.items()}}
    json.dump(out,open("porn.json","w")); print(d,len(out),round(time.time()-t),flush=True)
