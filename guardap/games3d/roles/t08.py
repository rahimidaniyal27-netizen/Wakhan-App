from stuff import *
b=Body(shape("male",.5,"caucasian",.5,.5,.5,{},131)); F=Face(b); b2=b
down=lambda q_: np.stack([0*q_[:,0],0*q_[:,0],-np.ones(len(q_))],1); back=lambda q: np.stack([q[:,0]*2,np.ones(len(q)),-.35*np.ones(len(q))],1)
for n,fl in (("short01",back),("short02",back),("short03",back),("short04",back),("bob01",down),("bob02",down),("long01",down),("ponytail01",back)):
    p=part("hair",n,b.v); V=z(p["v"]); fx=V[:,0]/F.h; fz=(V[:,2]-F.eye[2])/F.h; fr=V[:,1]<F.eye[1]+.03
    r=[]
    for x in (-1.6,-1.2,-.8,-.4,0,.4,.8,1.2,1.6): k=fr&(np.abs(fx-x)<.22); r.append(round(float(fz[k].min()),2) if k.any() else None)
    print(n,"lowest front point by fx -1.6..1.6:",r)
