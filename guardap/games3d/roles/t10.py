from stuff import *
b=Body(shape("male",.22,"caucasian",.66,.46,.60,{},92)); g=suit(b); z0=b.j["neck_01"][2]
k=[i for i,q in enumerate(g.piece) if q==14]; uv=np.array([i for f in k for i in g.FT[f]]); vs=np.array([i for f in k for i in g.F[f]]); q=np.stack([g.UV[uv][:,0]*512,(1-g.UV[uv][:,1])*512],1); T_=cKDTree(q)
for n,P in (("tie",TIE_[14]),("knot",KNOT[14])):
    for p in P: d,i=T_.query(p); v=g.V[vs[i]]; print(n,p,"->x %.4f y %.4f z0%+.4f"%(v[0],v[1],v[2]-z0), "d",round(d,2))
V=g.V[np.unique(vs)]; print("piece14 z0",round(V[:,2].min()-z0,3),round(V[:,2].max()-z0,3),"x",V[:,0].min().round(3),V[:,0].max().round(3))
# relief of the tie: y across x at some heights
for dz in (-.03,-.045,-.06,-.08,-.11,-.14,-.18,-.22):
    m=np.abs(V[:,2]-(z0+dz))<.004; a=V[m][np.argsort(V[m][:,0])]; print("dz",dz," ".join("%.3f:%.4f"%(x,y) for x,y,_ in a if abs(x)<.06))
