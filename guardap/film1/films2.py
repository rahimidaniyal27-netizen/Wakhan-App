"""end to end: whole films through the real decision (film -> pictures -> both models -> votes). Gemini is silent (worst case) and counted"""
import sys; sys.argv=["x","21"]; src=open("/home/claude/hvlab/code/films.py").read().split("def judge")[0]; exec(src)
import asyncio,collections; T=collections.Counter(); ASK=[]
async def gem(b,m,s,c): ASK.append(c); return None,0,"silent"
async def se(b,m,s,c): return None,0,"off"
H.gemini_vote,H.sightengine_vote=gem,se; H.ready_so()
G+= [p for d in("data2/n_alcohol","data2/n_hard","data2/n_tobacco","data2/n_rlvs2","data2/n_skin","data2/n_sport2") for p in glob.glob(L+d+"/*.jpg")]
def run(v):
    t0=time.time(); im=F.frames_for(v,None,"video",3); IM[0]=im; H.begin(); V.begin(); V._TL.left=V.STAGE2_PER_MEDIA; fr=[]; porn=False; V._TL.prog=len(im)
    for i in n.scan_order(len(im)):
        f="/tmp/q.jpg"; open(f,"wb").write(im[i]); fr.append(V.enrich(f,{}))
        if V.verdict({"__frames__":fr},3)[0]: porn=True; break
    sc={"__frames__":fr}; ASK.clear(); v_=H.verdict(sc,{},cid=0); r="none"
    if v_ and not v_.get("sure"): ok,info=asyncio.run(H.confirm(None,("f","u","video"),sc,v_,{})); r="removed" if ok else "votes %s"%info.get("votes")
    return r,porn,list(ASK),(v_ or {}).get("cat"),round(time.time()-t0)
IM=[None]
async def ri(*a): return IM[0]
n.read_images=ri
V.enrich._wk_hyper=False; H._wrap_vision()
for j in range(4):
    r=run(film("h_%d"%j,(60,120,200)[j%3],None)); T["ok "+("removed" if r[0]=="removed" else "stays")]+=1; T["porn wrong"]+=r[1]; print("harmless",r,flush=True)
for j,(k,d) in enumerate([("weapon","data2/w_imnet"),("fight","data2/v_more"),("drugs","data2/d_coke")]*2):
    c=glob.glob(L+d+"/*.jpg"); R.shuffle(c); b=next(p for p in c if F.harm(p)>=.85); r=run(film("b_%d"%j,(60,240)[j//3],b)); T["bad "+("removed" if r[0]=="removed" else "asks" if r[2] else "missed")]+=1; print(k,r,flush=True)
print(dict(T))
