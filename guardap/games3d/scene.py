"""Blender side: meshes, materials, light, render."""
import sys, os, math
sys.path.insert(0, "/home/claude/d3")
import bpy, numpy as np
from human import *


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh(name, v, f, uv=None, ft=None, mat=None, smooth=True, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(x) for x in f]); 
    if uv is not None:
        l = me.uv_layers.new(name="uv"); idx = [i for x in ft for i in x]; l.data.foreach_set("uv", np.asarray(uv)[idx].astype(np.float32).ravel())
    me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if smooth: me.shade_smooth()
    if mat: me.materials.append(mat)
    if sub: m = ob.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub
    return ob


def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def mat(name, color=(.8, .8, .8), rough=.5, metal=0., tex=None, alpha=False, tint=None, sss=0., spec=.5, coat=0., sheen=0., normal=None, ns=1., bright=1., sat=1., emit=None, trans=0., ior=1.45, flat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec; b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior
    if tex:
        t = n.new("ShaderNodeTexImage"); t.image = img(tex); out = t.outputs["Color"]
        if bright != 1 or sat != 1:
            h = n.new("ShaderNodeHueSaturation"); h.inputs["Value"].default_value = bright; h.inputs["Saturation"].default_value = sat; l.new(out, h.inputs["Color"]); out = h.outputs["Color"]
        if tint:
            x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs["Factor"].default_value = 1; l.new(out, x.inputs["A"]); x.inputs["B"].default_value = (*tint, 1); out = x.outputs["Result"]
        l.new(out, b.inputs["Base Color"])
        if alpha: l.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if normal:
        t = n.new("ShaderNodeTexImage"); t.image = img(normal, True); k = n.new("ShaderNodeNormalMap"); k.inputs["Strength"].default_value = ns; l.new(t.outputs["Color"], k.inputs["Color"]); l.new(k.outputs["Normal"], b.inputs["Normal"])
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1, .35, .2); b.inputs["Subsurface Scale"].default_value = .006
    if emit: b.inputs["Emission Color"].default_value = (*emit[:3], 1); b.inputs["Emission Strength"].default_value = emit[3]
    return m


def person(spec, at=(0, 0, 0), yaw=0., name="p"):
    """spec: sex old race muscle weight height face seed skin hair hairtint outfit suit brow eye hat pose"""
    B = base(); v = shape(**{k: spec[k] for k in ("sex", "old", "race", "muscle", "weight", "height", "face", "seed") if k in spec})
    b = Body(v); sit(b, **spec.get("sit", {}))
    for side, a in spec.get("arms", {}).items(): b.arm(side, **a)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
    place = lambda p: p @ Rz.T + np.array(at)
    hide = np.zeros(len(v), bool); obs = []
    def dress(kind, n, m, sub=0, grow=0.):
        p = part(kind, n, v); pv = b.skin(z(p["v"]), p["w"])
        if len(p["hide"]) == len(v) and kind == "clothes": hide[:] |= p["hide"]
        o = mesh(name + n, place(pv), p["f"], p["uv"], p["ft"], m(p), sub=sub); obs.append(o); return o
    tx = lambda p: p["tex"] + sorted(x for x in os.listdir(p["tex"]) if "diffuse" in x or "texture" in x)[0]
    for o in spec.get("wear", []):
        dress("clothes", o["n"], lambda p, o=o: mat(o["n"], tex=p["tex"] + o["tex"] if o.get("tex") else tx(p), rough=o.get("rough", .82), tint=o.get("tint"), bright=o.get("bright", 1), sat=o.get("sat", 1), sheen=o.get("sheen", .06), spec=.25, alpha=o.get("alpha", False),
                                                    normal=p["tex"] + o["normal"] if o.get("normal") else None), sub=o.get("sub", 1))
    if spec.get("hair"): dress("hair", spec["hair"], lambda p: mat("hair", tex=tx(p), alpha=True, rough=.42, spec=.35, tint=spec.get("hairtint"), bright=spec.get("hairbright", 1), sat=spec.get("hairsat", 1)))
    for x in spec.get("beard", []): dress("hair", x, lambda p: mat("beard", tex=p["tex"] + sorted(os.listdir(p["tex"]))[0], alpha=True, rough=.6, spec=.2, tint=spec.get("hairtint")))
    dress("eyebrows", spec.get("brow", "eyebrow001"), lambda p: mat("brow", tex=p["tex"] + sorted(x for x in os.listdir(p["tex"]))[0], alpha=True, rough=.6, tint=spec.get("browtint"), spec=.1))
    dress("eyelashes", "eyelashes02", lambda p: mat("lash", tex=p["tex"] + sorted(x for x in os.listdir(p["tex"]))[0], alpha=True, rough=.6, spec=.1))
    dress("eyes", "HighPolyEyes", lambda p: mat("eye", tex=p["tex"] + spec.get("eye", "brown_eye.png"), alpha=True, rough=.06, spec=.7))
    if spec.get("teeth"):
        dress("teeth", "Teeth_Base", lambda p: mat("teeth", tex=p["tex"] + "teeth.png", rough=.25, spec=.6)); dress("tongue", "tongue01", lambda p: mat("tongue", tex=p["tex"] + sorted(os.listdir(p["tex"]))[0], rough=.35))
    bv = b.skin(b.vz, B[7]); f = [x for x in B[2]]; ft = B[3]
    keep = [i for i, x in enumerate(f) if not hide[x].any()]
    sk = M + "skins/" + spec["skin"] + "/textures/"; t = sk + sorted(os.listdir(sk))[0]
    o = mesh(name + "body", place(bv), [f[i] for i in keep], B[1], [ft[i] for i in keep], mat("skin", tex=t, rough=.48, sss=.12, spec=.35, bright=spec.get("skinbright", 1), sat=spec.get("skinsat", 1), tint=spec.get("skintint")), sub=1); obs.append(o)
    me = o.data; import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS"); bm.to_mesh(me); bm.free()
    return obs, b


def light(kind, loc, look, energy, color=(1, 1, 1), size=1., spot=60, blend=.6):
    d = bpy.data.lights.new("l", kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    if kind == "SPOT": d.spot_size = math.radians(spot); d.spot_blend = blend; d.shadow_soft_size = size
    o = bpy.data.objects.new("l", d); bpy.context.scene.collection.objects.link(o); aim(o, loc, look); return o


def aim(o, loc, look):
    from mathutils import Vector
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def camera(loc, look, lens=50, ortho=None):
    d = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", d); bpy.context.scene.collection.objects.link(o); d.lens = lens
    if ortho: d.type = "ORTHO"; d.ortho_scale = ortho
    aim(o, loc, look); bpy.context.scene.camera = o; return o


def render(path, w, h, samples=48, film=False, world=(.01, .008, .009), strength=1., look="AgX - Medium High Contrast", exposure=0., bounces=5, threads=2):
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.film_transparent = film; s.render.threads_mode = "FIXED"; s.render.threads = threads
    if os.environ.get("CROP"):
        a = [float(x) for x in os.environ["CROP"].split(",")]; s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = a
    if not s.world: s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True; bg = s.world.node_tree.nodes.get("Background") or s.world.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = strength
    s.view_settings.view_transform = "AgX"
    try: s.view_settings.look = look
    except Exception as e: print("look", e)
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA" if film else "RGB"; s.render.filepath = path; bpy.ops.render.render(write_still=True)
