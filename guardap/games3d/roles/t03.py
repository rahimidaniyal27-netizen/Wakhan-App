import sys; from kit import *
who=sys.argv[1]; sm=int(sys.argv[2]); t=time.time(); clear()
if who=="cap":
    f={"head/head-fat-incr":.55,"neck/neck-double-incr":.6,"nose/nose-scale-horiz-incr":.35,"nose/nose-hump-incr":.35,"nose/nose-volume-incr":.3,"cheek/l-cheek-volume-incr":.5,"cheek/r-cheek-volume-incr":.5,"eyes/l-eye-bag-incr":.6,"eyes/r-eye-bag-incr":.6,"head/head-age-incr":.5,"eyebrows/eyebrows-trans-down":.4,"chin/chin-width-incr":.4}
    v=shape("male",.85,"caucasian",.5,.8,.5,f,seed=11); b=Body(v); stand(b,0,0,(-14,-2,3))
    maps=paint_skin(b,"cap","old_caucasian_male",.62,1.15,(1,.93,.86),age=1.,red=.55,shadow=.35,seed=3,spots=.5,scalp=1.)
    eyecol=(.10,.06,.03); 
else:
    f={"cheek/l-cheek-bones-incr":.4,"cheek/r-cheek-bones-incr":.4}
    v=shape("female",.18,"african",.5,.5,.5,f,seed=52); b=Body(v); stand(b,0,0,(-14,-2,3)); maps=paint_skin(b,"doc","young_african_female",1.15,1.05,(1,1,1),age=.1,red=.1,seed=4,eyeshade=.2,lips=((.20,.045,.04),.45)); eyecol=(.05,.025,.012)
B=base(); bv=b.skin(b.vz,B[7]); o=mesh("body",bv,B[2],B[1],B[3],skin_mat(maps),sub=2)
eyes(b,lambda p:p,"e",eyecol,look=(6,0)); lashes(b,lambda p:p,"e"); sf=Skinface(b); print("skin",round(time.time()-t,1)); t=time.time()
if who=="cap":
    hm=hairmat("grey",.12,.3,rnd=.6); brows(sf,hairmat("bg",.28,.3,rnd=.5),520,1.25,length=.011,messy=.25)
    cr=lambda p: np.stack([p[:,0]*2,np.ones(len(p))*1.,-(p[:,2]-.86)*0-.35*np.ones(len(p))],1)
    st=trace(b,"short04",cr,6000,length=.05); print("strands",st[0].shape); under(b,"short04",(.08,.075,.07)); strands("hair",style(st,26000,1,12,(.6,1.),.004,clumps=500,clump=.45),hm,.00013,.00006)
    lz,nz=sf.lz,sf.nz; ax=np.abs(sf.fx); q=smooth(1.35,1.1,ax)*smooth(nz-.16,nz-.30,sf.fz)*smooth(lz+.06,lz+.20,sf.fz)*sf.front
    strands("mous",sf.grow(q,2600,lambda fx,fz,p:np.stack([np.sign(fx)*(.35+.9*np.abs(fx)),0*fx,-1+.35*np.abs(fx)],1),.012,.55,.9,7,5,.16),hm,.00013,.00006)
else:
    brows(sf,hairmat("bk",1.,.3),420,.9,arch=.05)
e=b.P["head"]+b.R["head"]@(sf.F.eye-b.j["head"]); cz=e[2]-.02; V=view(28); L=lambda x,y,z_: tuple(np.array([0,e[1]+.06,cz])+V(x,y,z_)); T_=(0,e[1]+.05,cz)
lamp("AREA",L(-1.0,1.5,.8),T_,42,(1,.80,.58),.35,gloss=True); rim=(1,.09,.06) if who=="cap" else (.05,.75,.70); lamp("AREA",L(1.0,-1.0,.45),T_,70,rim,.5); lamp("AREA",L(-1.05,-.95,.35),T_,34,rim,.5); lamp("AREA",L(1.4,1.2,-.2),T_,3.,(.55,.65,1),1.)
cam(28,cz,.34,2); print("hair",round(time.time()-t,1)); t=time.time(); shoot("t/head_%s.png"%who,600,720,sm,exposure=.1); print("render",round(time.time()-t,1))
