"""small things on the table: candle (long, half, out), revolver, bomb"""
from top import *


def cyl(name, r, a, b, m, N=32, cap=.0):
    from mathutils import Vector
    a, b = np.array(a, float), np.array(b, float); L = float(np.linalg.norm(b - a)); o = lathe_(name, [(r - cap, 0), (r, cap), (r, L - cap), (r - cap, L)] if cap else [(r, 0), (r, L)], m, N); o.location = tuple(a); o.rotation_euler = Vector(b - a).to_track_quat("Z", "Y").to_euler(); return o


def candle(h, lit=True):
    br = mat("brass", (.80, .50, .18), .28, .95); wx = mat("wax", (.86, .78, .62), .45, sss=.5, emit=(1, .55, .22, .22 if lit else 0)); wk = mat("wick", (.02, .015, .012), .9)
    lathe_("dish", [(.001, .000), (.044, .000), (.056, .006), (.062, .015), (.060, .017), (.052, .009), (.030, .006), (.030, .020), (.027, .022), (.0255, .010), (.001, .010)], br)
    r = .0215; rs = np.random.RandomState(4); lathe_("wax", [(.001, .010), (r, .010), (r * .99, .010 + h * .5), (r * .97, .010 + h * .9), (r * .90, .010 + h), (r * .62, .010 + h - .004), (.001, .010 + h - .005)], wx, 64)
    for i in range(7): a = i * .9 + rs.rand() * .5; l_ = h * rs.uniform(.25, .75); x, y = (r + .0012) * math.cos(a), (r + .0012) * math.sin(a); cyl("drip", .0036, (x * .96, y * .96, .010 + h - .002), (x, y, .010 + h - l_), wx, 16, .002)
    cyl("wick", .0011, (0, 0, .010 + h - .006), (.001, 0, .010 + h + .009), wk, 10)
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False); hd = [(.072 + .016 * math.cos(x), 0, .014 + .013 * math.sin(x)) for x in a]
    c = bpy.data.curves.new("hd", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .0026; sp = c.splines.new("POLY"); sp.points.add(len(hd) - 1); sp.use_cyclic_u = True
    for p, q in zip(sp.points, hd): p.co = (*q, 1)
    c.materials.append(br); o = bpy.data.objects.new("hd", c); bpy.context.scene.collection.objects.link(o)


if __name__ == "__main__":
    t = time.time(); sm = int(sys.argv[1])
    for name, h, lit in (("candle", .066, True), ("candle0", .050, False)):
        clear(); candle(h, lit); L = (.006, 0, .040); lamp("AREA", (-.4, -.6, .7), L, 1.6, (1, .92, .82), .25); lamp("AREA", (.5, .3, .5), L, 1.4, (1, .45, .35), .25); lamp("AREA", (0, 0, 1.2), L, .9, (1, 1, 1), .5)
        if lit: lamp("POINT", (0, 0, .105), L, .16, (1, .62, .28), .01)
        d = 1.2; p = math.radians(40); c = camera((0, -d * math.cos(p), L[2] + d * math.sin(p)), L, 1); c.data.type = "ORTHO"; c.data.ortho_scale = .176; render(O + "p_%s.png" % name, 200, 200, sm, film=True, world=(.10, .09, .09), exposure=.3)
    print("props", round(time.time() - t, 1))
