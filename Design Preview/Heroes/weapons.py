"""The Armorer's five weapons and the sentry. Barrel points to -Y, top is +Z, the origin is the grip in the palm.
blender -b --factory-startup -P weapons.py -- <output folder> [look|export]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import *
import paint

NAMES = ["Longsight", "Leech", "Anchor", "Cinder", "Halo"]
SPEC = {"w_body": ("343741", .40, .55, 0), "w_dark": ("17181E", .5, .4, 0), "w_steel": ("9299A8", .3, .85, 0), "w_blue": ("22232B", .5, .3, 0), "w_coral": ("4A121B", .5, .1, 0), "w_grip": ("151418", .8, 0, 0),
        "w_Longsight": ("C9983A", .3, 0, .9), "w_Leech": ("C23A5E", .3, 0, .9), "w_Anchor": ("23968C", .3, 0, .9), "w_Cinder": ("D9661C", .3, 0, .9), "w_Halo": ("9DB8E0", .3, 0, .9)}


class Gun(Model):
    def __init__(self, mats):
        super().__init__({}, mats)
        self.faces_only = True

    def rod(self, mat, y0, y1, r0, r1=None, x=0, z=0, sides=16, **k): self.tube(mat, [(x, y0, z), (x, (y0 + y1) / 2, z), (x, y1, z)], [r0, (r0 + (r1 or r0)) / 2, r1 or r0], "W", sides=sides, up=(0, 0, 1), caps=(2, 2), **k)
    def box(self, mat, c, size, rot=(0, 0, 0), b=.006): self.prim("box", mat, c, size, "W", rot=rot, bevel=b)
    def grip(self, z=-.045): self.box("w_grip", (0, .006, z), (.030, .042, .115), (10, 0, 0), .010)


def make(name, mats):
    g = Gun(mats); c = "w_" + name if name != "Sentry" else "w_Halo"
    if name == "Longsight":
        g.grip()
        g.box("w_body", (0, -.05, .035), (.052, .30, .075), b=.012); g.box("w_blue", (0, -.10, .012), (.056, .15, .034), b=.008)
        g.box("w_dark", (0, .20, .015), (.040, .26, .060), (6, 0, 0), .012); g.box("w_coral", (0, .325, -.002), (.044, .024, .105), (6, 0, 0), .008)
        g.rod("w_dark", -.18, -.70, .0165, .0145, z=.045); g.rod("w_steel", -.66, -.78, .024, .024, z=.045); g.rod(c, -.775, -.787, .015, .015, z=.045)
        for i in range(4): g.ring("w_coral" if i == 0 else "w_steel", (0, -.26 - i * .09, .045), .021, (.004, .008), "W", axis=(0, 1, 0), sides=18, wall=6)
        g.rod("w_dark", .04, -.18, .023, .023, z=.112); g.rod("w_body", -.16, -.20, .031, .031, z=.112); g.rod(c, -.196, -.206, .024, .024, z=.112); g.rod("w_body", .03, .06, .027, .027, z=.112)
        for y in (-.02, -.12): g.box("w_steel", (0, y, .083), (.018, .024, .030), b=.004)
        g.box(c, (.028, -.06, .042), (.004, .16, .010), b=.001); g.box(c, (-.028, -.06, .042), (.004, .16, .010), b=.001)
    elif name == "Leech":
        g.grip()
        g.box("w_body", (0, -.06, .030), (.060, .20, .062), b=.014); g.box("w_dark", (0, -.17, .026), (.074, .05, .054), b=.010)
        for x in (-.022, .022): g.rod("w_steel", -.19, -.40, .010, .004, x=x, z=.028); g.rod(c, -.195, -.225, .0135, .0135, x=x, z=.028)
        g.tube(c, [(0, .02, .085), (0, -.04, .087), (0, -.12, .085)], [.015, .018, .015], "W", steps=7, sides=16, up=(0, 0, 1))
        for y in (.03, -.13): g.ring("w_steel", (0, y, .086), .024, (.006, .007), "W", axis=(0, 1, 0), sides=18, wall=6)
        g.tube("w_coral", [(.020, .03, .080), (.046, .01, .050), (.034, -.05, .010)], [.006] * 3, "W", steps=9, sides=8)
        g.box("w_blue", (0, .050, .022), (.050, .035, .055), b=.010)
    elif name == "Anchor":
        g.grip(-.060)
        g.rod("w_body", .14, -.26, .058, .062, z=.030, sides=24); g.rod("w_dark", .12, .20, .050, .040, z=.030, sides=24)
        for y, m in ((-.25, "w_dark"), (-.03, "w_blue"), (.10, "w_coral")): g.ring(m, (0, y, .030), .064, (.012, .020), "W", axis=(0, 1, 0), sides=26, wall=8, p=3)
        g.prim("ball", c, (0, -.285, .030), (.105, .105, .105), "W")
        g.ring(c, (0, -.14, .030), .064, (.004, .006), "W", axis=(0, 1, 0), sides=26, wall=6)
        for i in range(3):
            a = math.radians(90 + i * 120); d = V((math.cos(a), 0, math.sin(a)))
            g.tube("w_steel", [V((0, -.24, .030)) + d * .066, V((0, -.33, .030)) + d * .092, V((0, -.395, .030)) + d * .050], [.013, .013, .006], "W", steps=8, sides=8)
    elif name == "Cinder":
        g.grip()
        g.prim("ball", "w_blue", (0, .015, .050), (.125, .150, .125), "W"); g.ring("w_steel", (0, .015, .050), .063, (.007, .010), "W", axis=(0, 1, 0), sides=24, wall=8)
        g.rod("w_dark", -.05, -.22, .027, .027, z=.040); g.ring("w_coral", (0, -.12, .040), .031, (.006, .012), "W", axis=(0, 1, 0), sides=20, wall=8)
        rg = g.rings([(0, -.21, .040), (0, -.27, .040), (0, -.34, .040)], [(.030, .028), (.078, .032), (.112, .040)], 8, 28, 2.4, up=(0, 0, 1))
        g.sheet("w_body", [r + r[:1] for r in rg], .010, "W")
        g.tube(c, [(0, -.25, .040), (0, -.33, .040)], [(.050, .018), (.098, .028)], "W", steps=5, sides=24, p=2.4, up=(0, 0, 1))
        for x in (-.03, .03): g.rod(c, .07, .095, .012, .012, x=x, z=.070)
        g.tube("w_steel", [(.045, 0, .015), (.062, -.09, .012), (.026, -.17, .030)], [.007] * 3, "W", steps=9, sides=8)
    elif name == "Halo":
        g.grip()
        C = (0, -.215, .030)
        g.box("w_body", (0, -.045, .030), (.046, .15, .056), b=.012)
        g.ring("w_body", C, .165, (.014, .015), "W", axis=(1, 0, 0), sides=44, wall=8, p=3); g.ring(c, C, .184, (.007, .005), "W", axis=(1, 0, 0), sides=44, wall=6)
        g.ring("w_blue", C, .090, (.012, .017), "W", axis=(1, 0, 0), sides=32, wall=8, p=3); g.prim("cyl", c, C, (.075, .075, .050), "W", axis=(1, 0, 0), bevel=.010, seg=24)
        for i in range(6):
            a = math.radians(i * 60 + 30); d = V((0, math.cos(a), math.sin(a)))
            g.tube("w_coral" if i % 2 else "w_steel", [V(C) + d * .095, V(C) + d * .158], [.010, .007], "W", steps=3, sides=8)
    else:                                                                            # sentry: tripod with a turning lamp head
        for i in range(3):
            a = math.radians(i * 120 + 90); d = V((math.cos(a), math.sin(a), 0))
            g.tube("w_body", [d * .05 + V((0, 0, .42)), d * .15 + V((0, 0, .27)), d * .24 + V((0, 0, .03))], [.022, .020, .014], "W", steps=7, sides=10)
            g.prim("ball", "w_coral", d * .245 + V((0, 0, .022)), (.060, .060, .040), "W"); g.prim("ball", "w_dark", d * .15 + V((0, 0, .27)), (.055, .055, .055), "W")
        g.prim("cyl", "w_dark", (0, 0, .44), (.16, .16, .07), "W", bevel=.014, seg=24); g.ring(c, (0, 0, .49), .062, (.006, .006), "W", sides=24, wall=6)
        C = (0, 0, .63)
        g.prim("ball", "w_body", C, (.20, .20, .19), "W", seg=24); g.ring("w_blue", C, .118, (.010, .018), "W", axis=(1, 0, 0), sides=32, wall=8, p=3)
        g.rod("w_dark", -.07, -.21, .036, .032, z=.63); g.rod(c, -.205, -.215, .023, .023, z=.63)
        g.ring(c, C, .165, (.006, .009), "W", axis=(0, .25, 1), sides=40, wall=6); g.prim("ball", c, (0, .03, .74), (.045, .045, .045), "W")
    return g


def build_all(mats, names=NAMES):
    mats.update(paint.palette({k: paint.derive(*v, sky=.24, fold=.38, brush=.0 if v[3] else .36, ao=.7) for k, v in SPEC.items() if k not in mats}))
    out = {}
    for n in names:
        g = make(n, mats)
        vs, fs, mi, used = [], [], [], []
        for v, f, m, *_ in g.parts:
            o = len(vs); vs += v; fs += [tuple(i + o for i in q) for q in f]
            if m not in used: used.append(m)
            mi += [used.index(m)] * len(f)
        me = bpy.data.meshes.new(n); me.from_pydata(vs, [], fs)
        for m in used: me.materials.append(mats[m]["mat"])
        me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", [True] * len(fs))
        me.validate(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.set_sharp_from_angle(angle=math.radians(42))
        o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o); out[n] = o; paint.cavity(o)
    return out


def hold(o, arm, bones, socket, scale=1.0):
    """Preview: weapon in the hand, barrel along the socket, top towards the thumb (front in the rest pose)."""
    h, t = bones[socket][0], bones[socket][1]
    f = frame_of(t - h, (0, -1, 0))
    R = Matrix((f.col[2] * -1, f.col[0] * -1, f.col[1])).transposed()                 # weapon x, y, z axes in rest space
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = socket
    W = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Scale(scale, 4)
    b = arm.data.bones[socket]
    o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    o.matrix_basis = W


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    out, mode = os.path.abspath(args[0]), args[1]
    reset_scene()
    MT = {}
    ob = build_all(MT, NAMES + ["Sentry"])
    print("TRIS", {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in ob.items()})
    if mode == "look":
        for i, o in enumerate(ob.values()): o.location = (0, 0, 0)
        cam, _ = stage((420, 300), 1.2, 0); P = []
        for n, o in ob.items():
            for q in ob.values(): q.hide_render = q is not o
            P.append(f"{out}/_w{len(P)}.png"); shoot(cam, 0, P[-1], -68, 16, at=(0, -.2, .03) if n != "Sentry" else (0, 0, .4))
        contact(P, f"{out}/weapons_look.png", 3)
    else:
        # One spread-out copy of all guns is baked: at the same spot they would shade each other, and one by one the edge
        # padding of each gun would be painted over its neighbours' pieces of the texture.
        for o in bpy.data.objects: o.select_set(o in ob.values())
        bpy.context.view_layer.objects.active = next(iter(ob.values()))
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0025, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
        copies = []
        for i, o in enumerate(ob.values()):
            q = o.copy(); q.data = o.data.copy(); q.location.x = i * 3; bpy.context.collection.objects.link(q); copies.append(q); o.hide_render = True
        for o in bpy.data.objects: o.select_set(o in copies)
        bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); sheet = copies[0]
        bake([sheet], out, "ArmorerWeapons", 2048, {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in MT.items()}, layout=lambda: None)
        for o in ob.values():
            o.hide_render = False; o.data.materials.clear(); o.data.materials.append(sheet.data.materials[0]); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        bpy.data.objects.remove(sheet)
        export(f"{out}/ArmorerWeapons.fbx", list(ob.values()), anim=False)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=f"{out}/ArmorerWeapons.blend", compress=True)
