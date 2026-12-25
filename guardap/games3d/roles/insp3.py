import sys; from kit import *
from insp2 import comps
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
def islands(p):
    n=len(p["uv"]); e=np.array([(x[i],x[(i+1)%len(x)]) for x in p["ft"] for i in range(len(x))]); q,inv=np.unique(np.round(p["uv"],5),axis=0,return_inverse=True); inv=inv.ravel(); e=inv[e]
    k,l=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(q),)*2)); return k,l[inv]
if __name__=="__main__":
    v=shape("male",.4,"caucasian",.5,.5,.5,None,seed=11)
    for name in sys.argv[1:]:
        p=part("clothes",name,v); k,l=islands(p); fl=np.array([l[t[0]] for t in p["ft"]]); vz=z(p["v"]); tx=p["tex"]+[x for x in sorted(os.listdir(p["tex"])) if "diffuse" in x][0]; im=cv2.imread(tx)[:,:,::-1]
        print("==",name,k,im.shape)
        for c in np.argsort(-np.bincount(fl)):
            fs=np.where(fl==c)[0]
            if len(fs)==0: continue
            uv=p["uv"][[i for f in fs for i in p["ft"][f]]]; w=vz[[i for f in fs for i in p["f"][f]]]; px=im[np.clip(((1-uv[:,1])*im.shape[0]).astype(int),0,im.shape[0]-1),np.clip((uv[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1)].mean(0)
            print("isl %3d faces %4d uv(%.2f %.2f)-(%.2f %.2f) xyz %s %s rgb %s"%(c,len(fs),uv[:,0].min(),1-uv[:,1].max(),uv[:,0].max(),1-uv[:,1].min(),np.round(w.min(0),2),np.round(w.max(0),2),np.round(px)))
