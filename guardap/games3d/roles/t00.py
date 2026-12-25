"""baseline: what do the existing pieces look like standing, in film light, large"""
import sys, time
sys.path.insert(0, "/home/claude/d3")
from scene import *
from cast import C, suitw
t=time.time(); clear()
q=dict(C["don"]); 
def stand(b, lean=0, turn=0, head=(0,0,0)):
    b.Q["spine_01"]=rot((1,0,0),lean*.5); b.Q["spine_02"]=rot((0,0,1),turn*.4)@rot((1,0,0),lean*.3); b.Q["spine_03"]=rot((0,0,1),turn*.6)@rot((1,0,0),lean*.2)
    b.Q["neck_01"]=rot((0,0,1),head[0]*.4)@rot((1,0,0),head[1]*.4-lean*.4); b.Q["head"]=rot((0,0,1),head[0]*.6)@rot((1,0,0),head[1]*.6-lean*.3)@rot((0,1,0),head[2]); b.solve()
import scene as S, human as H
S.sit=lambda b,**k: stand(b,**{a:x for a,x in k.items() if a in("lean","turn","head")})
v=shape(**{k:q[k] for k in ("sex","old","race","muscle","weight","height","seed") if k in q}); b=Body(v)
print({n: np.round(b.P[n],3).tolist() for n in ("pelvis","spine_03","neck_01","head","upperarm_r","lowerarm_r","hand_r","upperarm_l")}, "top", b.vz[:,2].max(), "min", b.vz[:,2].min())
top=b.vz[:,2].max(); foot=b.vz[:,2].min()
sh=b.P["upperarm_r"]
q["sit"]=dict(lean=0,head=(0,0,0)); 
z0=b.P["neck_01"][2]
q["arms"]=dict(r=dict(wrist=(-.16,-.38,z0-.12),pole=(-.6,.0,z0-.6),palm=(.5,.4,.4),fingers=(.25,-.35,.85),curl=[20,30,40,50]), l=dict(wrist=(.14,-.26,z0-.42),pole=(.7,.1,z0-.5),palm=(0,.8,-.3),fingers=(-.9,-.2,.05),curl=20))
q["skinbright"]=.8
person(q,(0,0,0),28,"p")
cz=z0-.12
light("AREA",(-1.2,-1.5,z0+.9),(0,0,z0),60,(1,.80,.58),.5); light("AREA",(1.1,.9,z0+.5),(0,0,z0),110,(1,.10,.08),.6); light("AREA",(-1.1,.9,z0+.4),(0,0,z0),60,(1,.10,.08),.6); light("AREA",(1.5,-1.5,z0-.3),(0,0,z0-.2),6,(.5,.6,.9),1.2)
camera((0,-3.2,cz+.12),(0,0,cz),85)
bpy.context.scene.camera.data.sensor_fit="VERTICAL"; bpy.context.scene.camera.data.sensor_height=24
print("build",round(time.time()-t,1)); t=time.time()
render("/home/claude/agents/mfroles/t/t00.png",720,900,32,film=True,world=(.02,.02,.025),look="AgX - High Contrast",threads=1)
print("render",round(time.time()-t,1))
