import sys; sys.path.insert(0,"code")
from probe1 import *; from sklearn.model_selection import GroupKFold; from scipy.sparse.csgraph import connected_components
SB=[H._score(x,B2) for x in Xb]; SS=[H._score(x,S2) for x in Xs]
rule6=np.array([E.now(b,s,{c:0 for c in H.CATS})[1]>=2 or (sum(b[c] for c in("weapon","violence","gore","child_abuse"))>=.5 and sum(s[c] for c in("weapon","violence","gore","child_abuse"))>=.85 and b["weapon"]+s["weapon"]>=.2) for b,s in zip(SB,SS)])
sim=Xb@Xb.T; grp=connected_components(sim>.90)[1]; print("pictures",len(K),"groups",len(set(grp)))
weed=(d=="n_tobacco")&np.array([s["drugs"]>=.5 for s in SS]); print("tobacco pictures that show weed:",weed.sum()); ok=~weed
T={"weapon":["w_photo","w_turki","w_imnet","w_cctvknife"],"violence":["v_fight","v_more"],"drugs":["d_weed","d_coke","d_bud","d_xtc"]}
AMB={"weapon":["w_knife","v_fight","v_more","v_god"],"violence":["w_photo","w_turki","w_imnet","w_cctvknife","w_knife","n_god","v_god"],"drugs":[]}
PB,PS={},{}
for nm,pos in T.items():
    y=np.isin(d,pos); m=ok&~np.isin(d,AMB[nm]); I=np.where(m)[0]; pb,ps=np.zeros(len(K)),np.zeros(len(K)); w=np.zeros(len(K))
    for a,b in GroupKFold(5).split(I,y[I],grp[I]):
        cb,cs=fit(Xb[I[a]],y[I[a]],5),fit(Xs[I[a]],y[I[a]],5); t=I[b]; pb[t]=cb.predict_proba(Xb[t])[:,1]; ps[t]=cs.predict_proba(Xs[t])[:,1]
    o=np.where(~m)[0]; cb,cs=fit(Xb[I],y[I],5),fit(Xs[I],y[I],5); pb[o]=cb.predict_proba(Xb[o])[:,1]; ps[o]=cs.predict_proba(Xs[o])[:,1]
    PB[nm],PS[nm]=pb,ps
if __name__=="__main__":
    np.savez("cv.npz",**{"b_"+k:v for k,v in PB.items()},**{"s_"+k:v for k,v in PS.items()})
    TH={"weapon":.8,"violence":.85,"drugs":.8}
    def rep(R,t): print("--",t,"\n  "+"  ".join("%s %d/%d"%(a,R[(d==a)&ok].sum(),((d==a)&ok).sum()) for a in sorted(set(d)))); n=np.array([a[0]=="n" for a in d])&ok&(d!="n_god"); print("   harmless wrong: %d of %d"%(R[n].sum(),n.sum()),[K[i] for i in np.where(R&n)[0]][:14])
    rep(rule6,"hyper 6"); 
    for f in (.7,.8,.9): rep(np.any([ (PB[c]>=f)&(PS[c]>=f) for c in T],axis=0),"trained heads both >= %.1f"%f)
    rep(rule6|np.any([(PB[c]>=.8)&(PS[c]>=.8) for c in T],axis=0),"together .8")
