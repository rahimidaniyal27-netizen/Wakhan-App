import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
def comps(p):
    f=p["f"]; e=np.array([(x[i],x[(i+1)%len(x)]) for x in f for i in range(len(x))])
    q,inv=np.unique(np.round(p["v"],3),axis=0,return_inverse=True); inv=inv.ravel(); e=inv[e]
    k,l=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(q),)*2)); return k,l[inv]
