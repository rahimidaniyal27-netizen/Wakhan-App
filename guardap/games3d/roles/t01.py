"""geometry of the suit without texture, and the female suit / jackets"""
import sys, time
sys.path.insert(0, "/home/claude/d3")
from scene import *
def show(name, path, sex="male", wire=False):
    clear(); v=shape(sex=sex,old=.3,muscle=.5,weight=.55,seed=11); b=Body(v)
    g=mat("g",(.35,.35,.37),.6)
    if wire:
        n,l=g.node_tree.nodes,g.node_tree.links; w=n.new("ShaderNodeWireframe"); w.use_pixel_size=True; w.inputs[0].default_value=.8; m=n.new("ShaderNodeMix"); m.data_type="RGBA"; m.inputs["A"].default_value=(.35,.35,.37,1); m.inputs["B"].default_value=(.0,.0,.0,1); l.new(w.outputs[0],m.inputs["Factor"]); l.new(m.outputs["Result"],n["Principled BSDF"].inputs["Base Color"])
    p=part("clothes",name,v); mesh("c",z(p["v"]),p["f"],p["uv"],p["ft"],g,sub=0 if wire else 1)
    B=base(); keep=[f for f in B[2] if not (len(p["hide"])==len(v) and p["hide"][f].any())]; mesh("b",b.vz,keep,mat=mat("s",(.6,.42,.33),.5),sub=1)
    z0=b.P["neck_01"][2]
    light("AREA",(-1.4,-1.6,z0+1),(0,0,z0-.2),60,(1,1,1),.5); light("AREA",(1.4,-.6,z0+.3),(0,0,z0-.2),25,(1,1,1),.6)
    camera((-.9,-3,z0),(0,0,z0-.22),75); bpy.context.scene.camera.data.sensor_fit="VERTICAL"; bpy.context.scene.camera.data.sensor_height=24
    render(path,700,760,16,threads=1,world=(.1,.1,.1))
show("male_elegantsuit01","t/s1.png"); show("male_elegantsuit01","t/s1w.png",wire=True); show("female_elegantsuit01","t/s2.png","female"); show("male_casualsuit05","t/s3.png")
