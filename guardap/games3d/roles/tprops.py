import sys; from props12 import *
def scene_(name):
    clear(); d=.6
    if name=="tophat": fit=dict(a=.080,b=.100); o=tophat(fit,silkplush(),ribbonmat("b",(.09,.006,.012))); L=(0,0,.06); s=.34; v=(-.5,-1,.35)
    if name=="flatcap": fit=dict(a=.080,b=.100); o=flatcap(fit,tweedmat("tw")); L=(0,-.02,.02); s=.34; v=(-.6,-1,.35)
    if name=="beret": fit=dict(a=.080,b=.100); o=beret(fit,felt("bf",(.010,.075,.075)),bandm=leather2("bl",(.02,.012,.01))); L=(.01,0,.02); s=.36; v=(-.5,-1,.35)
    if name=="card": o=playcard(); L=(0,0,0); s=.12; v=(.1,.0,1)
    if name=="chip": o=chip(); L=(0,0,0); s=.06; v=(.4,-.3,1)
    if name=="bomb": o,_=bomb(); L=(0,0,.06); s=.17; v=(.35,-1,.35)
    if name=="magnifier": o=magnifier(); L=(0,-.055,0); s=.24; v=(.3,.1,1)
    if name=="lantern": o,q,_=lantern(); L=(0,0,-.10); s=.24; v=(.3,-1,.15); l=light("POINT",tuple(q),(0,0,0),.6,(1,.55,.2),.008); l.visible_camera=False
    if name=="shield": o,_=shield(); L=(0,0,0); s=.60; v=(.35,.1,1)
    if name=="rifle": o=rifle(); L=(0,0,.15); s=1.06; v=(.35,1,.0)
    if name=="revolver": o=revolver(); L=(.045,0,-.035); s=.25; v=(-.25,-1,.25)
    v=unit(np.array(v,float)); L=np.array(L,float); up=(0,1,0) if name in("card","chip","magnifier","shield") else (0,0,1); r=unit(np.cross(up,v)) ; u=np.cross(v,r)
    A=lambda x,y,z_: tuple(L+(r*x+v*y+u*z_)*s*3)
    k=(s*3)**2
    lamp("AREA",A(-.7,1,.8),tuple(L),13*k,(1,.88,.74),s*.9,gloss=True); lamp("AREA",A(.9,-.7,.5),tuple(L),26*k,(1,.1,.07) if name in("tophat","card","bomb") else (.05,.72,.66),s*1.1,gloss=True); lamp("AREA",A(-1,.3,-.1),tuple(L),3*k,(1,.95,.9),s*3,gloss=True); lamp("AREA",A(0,-.1,1.2),tuple(L),6*k,(1,.95,.9),s*1.4,gloss=True)
    c=camera(A(0,2.2,0),tuple(L),50); from mathutils import Matrix as Mx
    c.matrix_world=Mx((tuple(r)+(0,),tuple(u)+(0,),tuple(v)+(0,),(0,0,0,1))).transposed(); c.location=A(0,2.2,0); c.data.sensor_fit="VERTICAL"; c.data.sensor_height=24; c.data.lens=12/((s/2)/(s*3*2.2)); c.data.clip_start=.01
for n in sys.argv[2:]:
    t=time.time(); scene_(n); shoot(HERE+"t/p_%s.png"%n,360,360,int(sys.argv[1]),world=(.03,.03,.035),exposure=.2); print(n,round(time.time()-t,1),flush=True)
