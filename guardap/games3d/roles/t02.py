"""test: cloth simulation of the suit while the arms move into the pose"""
import sys, time
sys.path.insert(0, "/home/claude/d3")
from scene import *
from cast import C
from scipy.spatial.transform import Rotation as Ro, Slerp
t0=time.time(); clear()
v=shape(sex="male",old=.8,muscle=.5,weight=.8,height=.55,seed=11); b=Body(v); B=base(); z0=b.P["neck_01"][2]
def pose(b):
    b.Q["head"]=rot((0,0,1),-10); b.solve()
    b.arm("r",wrist=(-.17,-.36,z0-.14),pole=(-.6,.0,z0-.6),palm=(.5,.4,.4),fingers=(.25,-.35,.85),curl=[20,30,40,50]); b.arm("l",wrist=(.10,-.27,z0-.42),pole=(.7,.1,z0-.5),palm=(0,.8,-.3),fingers=(-.9,-.2,.05),curl=20)
pose(b); Q1={n:b.Q[n].copy() for n in b.order}
def at(t):
    for n in b.order:
        rv=Ro.from_matrix(Q1[n]).as_rotvec(); b.Q[n]=Ro.from_rotvec(rv*t).as_matrix()
    b.solve()
K=8; ts=np.linspace(0,1,K+1)
p=part("clothes","male_elegantsuit01",v)
# keep the upper component only (z above hips by component)
from insp2 import comps
k,l=comps(p); up=l==np.argmax(np.bincount(l)); idx=np.where(up)[0]; mp=-np.ones(len(up),int); mp[idx]=np.arange(len(idx)); F=[[mp[i] for i in f] for f in p["f"] if up[f[0]]]; FT=[t for f,t in zip(p["f"],p["ft"]) if up[f[0]]]
V=z(p["v"])[idx]; W=p["w"][idx]
# weld seams for the simulation
q,inv=np.unique(np.round(V,5),axis=0,return_inverse=True); inv=inv.ravel(); first=np.zeros(len(q),int); first[inv]=np.arange(len(inv)); Vw=V[first]; Ww=W[first]; Fw=[list(dict.fromkeys(inv[i] for i in f)) for f in F]; Fw=[f for f in Fw if len(f)>2]
print("welded",len(V),len(Vw))
bv=[];cv=[]
nrm=None
for t in ts: at(t); bv.append(b.skin(b.vz,B[7])); cv.append(b.skin(Vw,Ww))
def animated(name,vs,f,m,frames,sub=0):
    o=mesh(name,vs[0],f,mat=m); o.shape_key_add(name="Basis")
    for i in range(1,len(vs)):
        kb=o.shape_key_add(name="k%d"%i); kb.data.foreach_set("co",np.asarray(vs[i],np.float32).ravel())
        for j,val in ((i-1,0.),(i,1.),(i+1,0.)):
            if 0<=j<len(vs): kb.value=val; kb.keyframe_insert("value",frame=1+j*frames)
    # linear interpolation
    ad=o.data.shape_keys.animation_data; act=ad.action
    try: fcs=act.fcurves
    except AttributeError:
        fcs=[fc for la in act.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation="LINEAR"
    return o
STEP=4
skin=mat("s",(.5,.33,.26),.5); g=mat("g",(.05,.05,.055),.6)
body=animated("body",bv,[x for x in B[2]],skin,STEP)
co=body.modifiers.new("col","COLLISION"); body.collision.thickness_outer=.002; body.collision.thickness_inner=.01; body.collision.cloth_friction=8
suit=animated("suit",cv,Fw,g,STEP)
sd=suit.modifiers.new("sd","SUBSURF"); sd.levels=sd.render_levels=1
# pins: collar, shirt, tie, front edge
x,y,zz=Vw.T; 
pin=np.zeros(len(Vw)); 
nx=np.abs(x); 
pin=np.maximum(pin,np.clip((.10-nx)/.03,0,1)*(y<-.0)*(zz>z0-.42))      # front with collar and lapel
pin=np.maximum(pin,np.clip((zz-(z0-.035))/.02,0,1))
hd=Ww[:,b.order.index("hand_r")]+Ww[:,b.order.index("hand_l")]; pin=np.maximum(pin,np.clip(hd*2,0,1))
vg=suit.vertex_groups.new(name="pin")
for i,w in enumerate(pin):
    if w>0.01: vg.add([i],float(w),"REPLACE")
cl=suit.modifiers.new("cl","CLOTH"); s=cl.settings; s.quality=6; s.mass=.35; s.tension_stiffness=s.compression_stiffness=25; s.shear_stiffness=12; s.bending_stiffness=2.; s.tension_damping=s.compression_damping=10; s.shear_damping=10; s.bending_damping=1.; s.air_damping=2; s.vertex_group_mass="pin"; s.pin_stiffness=1; s.shrink_min=-.05
c=cl.collision_settings; c.collision_quality=3; c.distance_min=.003; c.use_self_collision=False
sc=bpy.context.scene; sc.frame_start=1; END=1+K*STEP+16; sc.frame_end=END; cl.point_cache.frame_start=1; cl.point_cache.frame_end=END
print("build",round(time.time()-t0,1)); t1=time.time()
for f in range(1,END+1): sc.frame_set(f)
print("sim",round(time.time()-t1,1),"frames",END)
dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(suit.evaluated_get(dg)); print("verts",len(me.vertices)); 
a=np.array([w.co[:] for w in me.vertices]); np.save("t/suit_sim.npy",a); print("bbox",a.min(0),a.max(0))
o2=bpy.data.objects.new("done",me); sc.collection.objects.link(o2); suit.hide_render=True; me.materials.clear(); me.materials.append(g); me.shade_smooth(); m=o2.modifiers.new("s","SUBSURF"); m.levels=m.render_levels=1
light("AREA",(-1.4,-1.6,z0+1),(0,0,z0-.2),60,(1,1,1),.4); light("AREA",(1.4,.8,z0+.3),(0,0,z0-.2),45,(1,.3,.2),.6); light("AREA",(-1.2,.9,z0+.3),(0,0,z0-.2),35,(1,.3,.2),.6)
camera((-.9,-3,z0),(0,0,z0-.18),75); sc.camera.data.sensor_fit="VERTICAL"; sc.camera.data.sensor_height=24
render("t/t02.png",720,900,24,threads=1,world=(.06,.06,.065))
