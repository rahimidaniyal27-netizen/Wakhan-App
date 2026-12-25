"""table, chairs, room, light for the mafia scene"""
from scene import *; from cast import *
import bmesh, random


def sup(a, b, n=2.7, N=160):
    t = np.linspace(0, 2 * np.pi, N, endpoint=False); c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)], 1)


def inset(p, d):
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); return p + n * d


def loft(name, outline, prof, m, cap=True):
    N = len(outline); v, f = [], []
    for d, h in prof: v += [(x, y, h) for x, y in inset(outline, d)]
    for k in range(len(prof) - 1):
        for i in range(N): j = (i + 1) % N; f.append((k * N + i, k * N + j, (k + 1) * N + j, (k + 1) * N + i))
    if cap: f.append(tuple((len(prof) - 1) * N + i for i in range(N)))
    return mesh(name, v, f, mat=m)


def wood(name, c1, c2, scale=3., rough=.28, coat=.5, stretch=(1, 8, 1)):
    m = mat(name, c1, rough, coat=coat); n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Coat Roughness"].default_value = .12
    co = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 8; no.inputs["Distortion"].default_value = 1.2
    r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .72; r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    l.new(co.outputs["Object"], mp.inputs["Vector"]); l.new(mp.outputs["Vector"], no.inputs["Vector"]); l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); return m


def cloth(name, c, bump=.15, scale=900, rough=.95, sheen=.3):
    m = mat(name, c, rough, sheen=sheen, spec=.15); n, l = m.node_tree.nodes, m.node_tree.links
    no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .002; l.new(no.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], n["Principled BSDF"].inputs["Normal"]); return m


def leather(name, c):
    m = mat(name, c, .36, coat=.18, spec=.45); n, l = m.node_tree.nodes, m.node_tree.links
    no = n.new("ShaderNodeTexVoronoi"); no.inputs["Scale"].default_value = 160; bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .12; bp.inputs["Distance"].default_value = .002; l.new(no.outputs["Distance"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], n["Principled BSDF"].inputs["Normal"]); return m


def rbox(name, size, at, m, r=.03, seg=4, rx=0., taper=0., parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = 1 - taper * (.5 - v.co.z); v.co.x *= size[0] * k; v.co.y *= size[1]; v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=min(r, min(size) * .49), segments=seg, profile=.6, affect="EDGES"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (rx, 0, 0); me.materials.append(m)
    if parent: o.parent = parent
    return o


def chair(at, yaw, lea, wd, brass, scale=1.):
    e = bpy.data.objects.new("chair", None); bpy.context.scene.collection.objects.link(e)
    rbox("seat", (.56, .54, .13), (0, .02, .405), lea, .045, parent=e)
    rbox("frame", (.58, .56, .06), (0, .02, .325), wd, .015, parent=e)
    tilt = -.14
    rbox("back", (.58, .085, .74), (0, .335, .80), wd, .06, rx=tilt, parent=e)
    for i in range(5):  # upright rolls
        x = (i - 2) * .103; h = .66 - .012 * abs(i - 2) ** 2
        rbox("roll", (.106, .10, h), (x, .292, .80 - (.66 - h) / 2), lea, .05, 5, rx=tilt, parent=e)
    for s in (-1, 1):
        rbox("arm", (.075, .46, .07), (s * .305, .06, .635), lea, .033, parent=e); rbox("post", (.045, .05, .24), (s * .305, -.12, .50), wd, .015, parent=e); rbox("post2", (.045, .05, .24), (s * .305, .24, .50), wd, .015, parent=e)
        for y in (-.2, .24): rbox("leg", (.045, .045, .30), (s * .235, y, .15), wd, .012, taper=.35, parent=e)
    e.location = at; e.rotation_euler = (0, 0, math.radians(yaw)); e.scale = (scale,) * 3; return e


def text(s, size, at, m, rot_=(0, 0, 0), extrude=.002, font="/home/claude/d3/tex/vz-b.ttf", align="CENTER", parent=None):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size; c.extrude = extrude; c.align_x = align; c.align_y = "CENTER"; c.font = bpy.data.fonts.load(font, check_existing=True); c.materials.append(m)
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = rot_; o.parent = parent; return o


def card(at, yaw, back, edge, w=.09, h=.135, t=.003, tilt=0.):
    o = rbox("card", (w, h, t), at, back, .0014, 1); o.rotation_euler = (tilt, 0, math.radians(yaw)); return o
