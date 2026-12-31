"""the final heads, trained on everything; the numbers of the test come from the cross-check (cv3.npz), never from these"""
import sys; sys.path.insert(0,"code")
from probe2 import *
D={}
for nm,pos in T.items():
    y=np.isin(d,pos); m=ok&~np.isin(d,AMB[nm])
    for t,X in (("b",Xb),("s",Xs)):
        c=fit(X[m],y[m],5); D["%s_%s"%(t,nm)]=np.concatenate([c.coef_[0],c.intercept_]).astype(np.float32); print(nm,t,m.sum(),y[m].sum())
np.savez("/home/claude/new36/repo/guardap/hv_heads7.npz",**D)
np.savez("cv_all.npz",K=np.array(K),Xb=Xb,Xs=Xs,ok=ok,**{"b_"+k:v for k,v in PB.items()},**{"s_"+k:v for k,v in PS.items()})
