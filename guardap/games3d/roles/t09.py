from stuff import *
for f in ({}, {"head/head-scale-vert-incr":1.}, {"head/head-scale-horiz-incr":1.}, {"head/head-scale-depth-incr":1.}):
    b=Body(shape("female",.22,"african",.5,.46,.5,f,52)); F=Face(b); V=b.vz; hd=np.zeros(len(V),bool); hd[b.B[4]["body"]]=True; H=V[hd&(b.B[7][:,b.order.index("head")]>.5)]
    print(f, "height",round(H[:,2].max()-F.chin,4),"width",round(np.ptp(H[:,0]),4),"depth",round(np.ptp(H[:,1]),4),"eye h",round(F.h,4),"shoulder",round(abs(b.j["upperarm_l"][0]),3))
