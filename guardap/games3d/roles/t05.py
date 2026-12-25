from roles import *
import roles, sys
clear(); p=P("z2","male",.30,"caucasian",.5,.34,.56,{},27,"young_caucasian_male"); b=p.b; z0=p.z0
stand(b,0,4,(12,6,2),shrug=(2,6)); hr,hl=p.hands(); b.arm("r", wrist=(-.055,-.300,z0-.250), pole=(-.60,-.02,z0-.80), palm=(.90,.30,-.10), fingers=(.22,-.80,.42), curl=20); b.arm("l", wrist=(.195,-.07,z0-.56), pole=(.62,.30,z0-.35), palm=(-.80,.30,0), fingers=(-.2,-.35,-.9), curl=22)
hd=hood(b,front=.064,slack=.036); hd.V=push_out(b,hd.V,.012); pin=np.zeros(len(hd.V)); k=np.arange(len(hd.V))%hd.nu; row=np.arange(len(hd.V))//hd.nu; pin=np.interp(row,[0,4,16,40],[.75,.7,.35,.06]); pin[(k<4)|(k>hd.nu-5)]=1; hd=simulate(b,hd,pin,K=6,step=5,settle=26,sub=0,bend=2.,tension=14,shrink=0.,mass=.4,thick=.003,gap=.004,quality=8,gravity=.8,tag="h4",hull=True); print(hd.X.min(0),hd.X.max(0)); g=plain("g",(.10,.10,.16),.7); shell(hd,g,.003,plain("li",(.05,.03,.3),.5),name="hood"); p.body()
stage(24,z0-.045,.875,ZO,key=(.8,.85,1)); shoot(HERE+"t/z0.png",432,540,16)
cam(-60,z0-.045,.95); shoot(HERE+"t/z1.png",432,540,16)
