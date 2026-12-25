from roles import *
import roles
clear(); p=zodiac(); b=p.b; z0=p.z0
t=time.time()
c=cape(b); pin=np.zeros(len(c.V)); pin[:c.nu*3]=1
hd=hood(b); 
# preview of resting shapes
g=plain("g",(.25,.25,.3),.7); o1=mesh("c",b.skin(c.V,c.W),c.F,mat=g); o2=mesh("h",b.skin(hd.V,hd.W),hd.F,mat=plain("g2",(.3,.2,.4),.7)); p.body()
stage(24,z0-.045,.875,ZO); shoot(HERE+"t/z0.png",360,450,16)
cam(-60,z0-.045,.95); shoot(HERE+"t/z1.png",360,450,16)
