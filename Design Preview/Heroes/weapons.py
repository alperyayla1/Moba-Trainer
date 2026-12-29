"""The Armorer's five weapons and the sentry. Barrel points to -Y, top is +Z, the origin is the grip in the palm.
blender -b --factory-startup -P weapons.py -- <output folder> [look|export]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import *
import paint

NAMES = ["Longsight", "Leech", "Anchor", "Cinder", "Halo"]
# One family: polished moonstone blades around a slim slate core, dark leather on the grips, one quiet colour per weapon.
STONE = dict(hex="D9D6DE", dark="6F6C82", light="FAF9FC", rough=.34, metal=0, glow=0, sky=.22, fold=.34, brush=.16, grain=.06, ao=.75)
SPEC = {"w_dark": ("20222C", .45, .5, 0), "w_steel": ("8D91A0", .35, .7, 0), "w_grip": ("1C1A21", .85, 0, 0),
        "w_Longsight": ("2F8674", .32, 0, .20), "w_Leech": ("8E1E30", .32, 0, .20), "w_Anchor": ("4E3A86", .30, 0, .25), "w_Cinder": ("4F8DB8", .32, 0, .25), "w_Halo": ("3E8D80", .32, 0, .20)}


class Gun(Model):
    """Weapons are traced: every shape is given by points in a side drawing (pixels), seen with the barrel to the left."""
    def __init__(self, mats, origin=(0, 0), sy=.00125, sz=None, flip=False):
        super().__init__({}, mats)
        self.faces_only = True; self.o, self.sy, self.sz, self.flip = origin, sy, sz or sy, -1 if flip else 1

    def at(self, q, x=0): return V((x, (q[0] - self.o[0]) * self.sy * self.flip, -(q[1] - self.o[1]) * self.sz))

    def loft(self, mat, rg):
        n, m = len(rg[0]), len(rg); vs = [v for r in rg for v in r]
        fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
        run = [0.0]
        for a, b in zip(rg, rg[1:]): run.append(run[-1] + (sum(a, V()) / n - sum(b, V()) / n).length)
        for ring in (range(n), range((m - 1) * n, m * n)):
            vs.append(sum((vs[i] for i in ring), V()) / n); ring = list(ring)
            fs += [(len(vs) - 1, ring[k], ring[(k + 1) % n]) for k in range(n)]
        self.add(vs, fs, mat, "W", False, 5, [(k / n, run[i]) for i in range(m) for k in range(n)] + [(0.0, 0.0)] * 2)

    def plate(self, mat, a, b, thick, p=1.5, steps=26, sides=20, x=0, full=None):
        """Between two edges a and b (same number of points, drawn from base to tip); half as thick as `thick`, thinner where it is narrow."""
        A, B = (self._resample([list(self.at(q)) for q in e], steps) for e in (a, b))
        T = [thick] * len(A) if not isinstance(thick, (list, tuple)) else [r[0] for r in self._resample([[t] for t in thick], steps)]
        w = [(V(i) - V(j)).length / 2 for i, j in zip(A, B)]; full = full or max(w) * .55; rg = []
        for i, j, h, t in zip(A, B, w, T):
            c, d, t = (V(i) + V(j)) / 2, (V(i) - V(j)) / 2, max(t * min(1, (h / full) ** .7), .0006); ring = []
            for k in range(sides):
                cx, sx = math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides); m = (abs(cx) ** p + abs(sx) ** p) ** (-1 / p)
                ring.append(c + d * (cx * m) + V((sx * m * t + x, 0, 0)))
            rg.append(ring)
        self.loft(mat, rg)

    def bar(self, mat, pts, r, **k): self.tube(mat, [self.at(q) for q in pts], [r] * len(pts) if not isinstance(r, list) else r, "W", steps=k.pop("steps", 12), sides=k.pop("sides", 12), up=(1, 0, 0), **k)
    def hoop(self, mat, c, r, wall, sides=24, **k): self.ring(mat, self.at(c), r, wall, "W", axis=(1, 0, 0), sides=sides, wall=10, **k)
    def knob(self, mat, c, r, w): self.prim("cyl", mat, self.at(c), (r * 2, r * 2, w * 2), "W", axis=(1, 0, 0), bevel=.003, seg=20)

    def grip(self, top, bottom, hook, bow=6):
        """Handle wound with leather (every turn overlaps the next) and the little crescent hook below it."""
        a, b = self.at(top), self.at(bottom); d = (b - a).normalized(); n = V((0, -d.z, d.y)); rg = []; turns = 7
        for i in range(turns * 3 + 1):
            t = i / (turns * 3); f = (i % 3) / 2 if i < turns * 3 else 1
            c = a.lerp(b, t) + n * (math.sin(t * math.pi) * bow * self.sy * -self.flip) + d * (.0025 if i % 3 == 0 and i else 0)
            w, h = .0165 + .0022 * f + .002 * t, .0215 + .0024 * f + .004 * (2 * t - 1) ** 2
            rg.append([c + V((math.cos(q) * w, 0, 0)) + (n + d * .25).normalized() * (math.sin(q) * h) for q in (2 * math.pi * k / 18 for k in range(18))])
        self.loft("w_grip", rg)
        self.plate("stone", *hook, .013, p=1.7, steps=18, full=.010)

    def guard(self, c, r=17):
        self.hoop("w_dark", c, r * self.sy, (.0035, .006)); self.bar("w_steel", [(c[0] + 2, c[1] - r * .9), (c[0] - 3, c[1] - 2), (c[0] + 3, c[1] + r * .5)], [.0035, .0032, .0022], sides=8)

    def chakram(self, C, R, e1, e2, thick):
        """Four hooked blades around an open ring, all swept the same way; every blade ends in a point."""
        C, e1, e2 = V(C), V(e1), V(e2); nn = e1.cross(e2); q = lambda r, a: C + (e1 * math.cos(math.radians(a)) + e2 * math.sin(math.radians(a))) * (r * R)
        def lens(mat, outer, inner, t, turn, steps=22, sides=16):
            A, B = (self._resample([list(q(r, a + turn)) for r, a in e], steps) for e in (outer, inner)); w = [(V(i) - V(j)).length / 2 for i, j in zip(A, B)]; rg = []
            for i, j, h in zip(A, B, w):
                c, d, th = (V(i) + V(j)) / 2, (V(i) - V(j)) / 2, max(t * min(1, (h / (max(w) * .7)) ** .8), .0006)
                rg.append([c + d * (math.cos(z) * m) + nn * (math.sin(z) * m * th) for z, m in ((2 * math.pi * k / sides, (abs(math.cos(2 * math.pi * k / sides)) ** 1.4 + abs(math.sin(2 * math.pi * k / sides)) ** 1.4) ** (-1 / 1.4)) for k in range(sides))])
            self.loft(mat, rg)
        self.ring("w_dark", C, R * .30, (R * .085, thick * .85), "W", axis=nn, sides=36, wall=10, p=3)
        for i in range(4):
            lens("stone", [(.30, -34), (.55, -40), (.84, -26), (.99, 0), (1.00, 26), (.98, 50)], [(.36, 14), (.50, 4), (.60, 8), (.70, 20), (.83, 34), (.98, 50)], thick, i * 90)
            lens("w_Halo", [(.90, -18), (.995, 2), (1.012, 20), (1.008, 37), (.99, 51)], [(.90, -18), (.93, 4), (.925, 21), (.94, 37), (.99, 51)], thick * .62, i * 90)
            self.prim("cyl", "w_steel", q(.42, i * 90 - 12), (R * .13, R * .13, thick * 2.5), "W", axis=nn, bevel=.002, seg=18)


def make(name, mats):
    c = "w_" + name
    if name == "Longsight":                                                          # long slit needle of a rifle with a curved stock
        g = Gun(mats, (873, 182), .00104, .00128)
        g.plate(c, [(125, 128), (70, 131), (18, 139)], [(125, 152), (70, 148), (18, 140)], .0125, p=1.6)
        g.plate("stone", [(250, 131), (190, 129), (108, 130)], [(250, 153), (190, 152), (108, 150)], .0150, p=1.8, full=.010)
        g.plate("w_dark", [(720, 134), (450, 135), (236, 136)], [(720, 160), (450, 151), (236, 149)], .0085, p=2.4, full=.004)
        g.plate("stone", [(705, 121), (650, 116), (560, 123), (420, 128), (240, 130)], [(690, 139), (640, 138), (560, 138), (420, 138), (240, 138)], [.020, .021, .017, .013, .011], p=1.9, full=.004)
        g.plate("stone2", [(1022, 146), (960, 146), (905, 144), (868, 153), (825, 148), (780, 137), (700, 137), (560, 142), (405, 142)],
                [(1024, 256), (965, 224), (908, 190), (868, 180), (825, 168), (770, 172), (720, 184), (560, 175), (412, 158)], [.017, .019, .018, .018, .021, .026, .027, .022, .012], p=1.9, steps=44, full=.010)
        g.plate("w_dark", [(1046, 144), (1034, 147), (1018, 143)], [(1040, 264), (1030, 260), (1018, 252)], .0195, p=2.6, steps=8, full=.01)
        g.plate("w_dark", [(815, 146), (770, 128), (735, 116), (688, 119)], [(815, 152), (770, 142), (735, 140), (688, 138)], .0165, p=2.4, full=.006); g.bar("w_dark", [(722, 122), (732, 106)], [.005, .003], steps=3)
        g.plate("w_dark", [(850, 172), (800, 168), (728, 172)], [(850, 186), (800, 176), (728, 180)], .017, p=2.6, full=.004)
        g.guard((803, 186)); g.grip((868, 176), (893, 262), ([(910, 260), (880, 266), (850, 268), (822, 258)], [(906, 276), (880, 285), (848, 283), (822, 260)]))
    elif name == "Leech":                                                            # scythe pistol: one long and one short crescent, red along the cutting edges
        g = Gun(mats, (404, 634))
        g.plate("stone", [(300, 566), (262, 560), (200, 552), (152, 520), (117, 480), (98, 440), (92, 400)], [(300, 616), (232, 616), (170, 602), (126, 564), (97, 522), (80, 474), (91, 401)], [.024, .023, .019, .0165, .014, .012, .008], p=1.45, steps=36, full=.012)
        g.plate(c, [(172, 606), (138, 562), (111, 521), (93, 476), (87, 438), (92, 398)], [(166, 610), (118, 565), (88, 522), (72, 472), (74, 434), (91, 396)], .0088, p=1.5, steps=32, full=.006)
        g.plate("stone", [(275, 678), (244, 640), (212, 628), (172, 624), (131, 604), (94, 572)], [(276, 679), (240, 673), (200, 668), (152, 647), (114, 610), (93, 573)], .0165, p=1.45, steps=32, full=.012)
        g.plate(c, [(278, 678), (240, 662), (203, 658), (160, 640), (124, 609), (93, 571)], [(279, 680), (238, 680), (197, 676), (147, 653), (108, 613), (92, 572)], .0084, p=1.5, steps=32, full=.006)
        g.plate("stone2", [(428, 597), (400, 583), (350, 571), (285, 569), (240, 566)], [(424, 606), (392, 616), (330, 621), (262, 632), (222, 626)], [.019, .024, .0265, .0265, .021], p=2.1, full=.012)
        g.plate("w_dark", [(384, 571), (330, 566), (268, 562)], [(384, 580), (330, 576), (268, 572)], .0120, p=2.6, full=.003); g.bar("w_dark", [(368, 570), (380, 556)], [.005, .003], steps=3)
        g.plate("w_dark", [(424, 602), (380, 610), (318, 616)], [(420, 622), (380, 626), (318, 624)], .0185, p=2.6, full=.004); g.hoop("w_steel", (420, 579), .0095, (.003, .004), 16)
        g.knob("w_dark", (232, 609), .0155, .0285); g.knob(c, (232, 609), .0085, .0305)
        g.guard((350, 634)); g.grip((400, 618), (432, 712), ([(454, 709), (425, 716), (396, 722), (368, 710)], [(450, 726), (425, 737), (394, 738), (368, 712)]))
    elif name == "Anchor":                                                           # heavy ring cannon: a violet orb hangs in a thick ring with two horns
        g = Gun(mats, (612, 636), flip=True)
        g.plate("stone2", [(582, 574), (598, 553), (650, 538), (700, 531), (738, 506)], [(582, 592), (598, 606), (645, 613), (695, 634), (732, 668)], [.024, .036, .042, .044, .046], p=2.2, full=.030)
        g.hoop("stone", (796, 588), 84 * g.sy, (14 * g.sy, .046), 48, p=2.6); g.hoop("w_dark", (796, 588), 71 * g.sy, (.004, .036), 48, p=3)
        for x in (-.0425, .0425): g.plate("w_dark", [(646, 576), (690, 576), (728, 576)], [(646, 590), (690, 590), (728, 590)], .005, p=3, x=x, full=.003, steps=6)
        for q in ((796, 516), (727, 586), (842, 640)): g.bar("w_dark", [(796, 587), q], .0065, steps=3)
        g.prim("ball", c, g.at((796, 587)), (.092, .092, .092), "W"); g.hoop("w_steel", (796, 587), .047, (.003, .007), 28)
        g.plate(c, [(806, 477), (850, 478), (890, 505), (912, 553)], [(807, 479), (842, 500), (873, 524), (910, 554)], .026, p=1.45, full=.010); g.plate(c, [(830, 694), (882, 684), (914, 648), (922, 600)], [(832, 692), (864, 668), (886, 640), (920, 601)], .026, p=1.45, full=.010)
        g.plate("w_dark", [(612, 606), (660, 610), (705, 632)], [(612, 622), (660, 622), (705, 650)], .024, p=2.6, full=.004); g.guard((672, 635)); g.grip((624, 616), (596, 712), ([(571, 709), (600, 717), (630, 724), (657, 712)], [(575, 727), (602, 738), (632, 741), (657, 714)]), -6)
    elif name == "Cinder":                                                           # pistol that opens into a wide crescent mouth
        g = Gun(mats, (1050, 636), flip=True)
        g.plate("stone", [(1036, 602), (1090, 568), (1136, 548), (1205, 555), (1290, 550), (1372, 521), (1449, 475)], [(1038, 606), (1100, 594), (1150, 584), (1230, 582), (1310, 574), (1385, 556), (1448, 478)], [.012, .021, .025, .026, .031, .042, .050], p=1.7, steps=36, full=.012)
        g.plate("stone", [(1100, 594), (1165, 590), (1240, 590), (1315, 594), (1388, 616), (1443, 684)], [(1100, 606), (1170, 620), (1240, 620), (1310, 630), (1376, 652), (1443, 686)], [.018, .024, .025, .030, .042, .048], p=1.7, steps=34, full=.012)
        g.plate("w_dark", [(1130, 578), (1250, 576), (1340, 566), (1396, 552)], [(1130, 596), (1250, 597), (1340, 602), (1396, 616)], [.017, .019, .024, .030], p=2.4, full=.006)
        g.plate(c, [(1449, 474), (1428, 512), (1418, 560), (1417, 604), (1426, 648), (1444, 688)], [(1447, 477), (1402, 522), (1386, 562), (1385, 602), (1400, 642), (1442, 686)], .034, p=1.5, steps=32, full=.012)
        g.plate("w_dark", [(1050, 604), (1110, 606), (1172, 604)], [(1056, 622), (1110, 622), (1166, 628)], .019, p=2.6, full=.004); g.plate("w_dark", [(1174, 612), (1142, 628), (1128, 655), (1139, 694)], [(1166, 628), (1148, 640), (1139, 660), (1140, 695)], .008, p=1.8, full=.006)
        g.plate("w_dark", [(1062, 582), (1095, 562), (1134, 546)], [(1066, 592), (1098, 574), (1134, 558)], .012, p=2.4, full=.004); g.bar("w_dark", [(1112, 562), (1098, 548)], [.005, .003], steps=3); g.hoop("w_steel", (1043, 578), .0095, (.003, .004), 16)
        g.guard((1109, 632)); g.grip((1064, 616), (1036, 710), ([(1011, 707), (1040, 715), (1070, 722), (1097, 710)], [(1015, 725), (1042, 737), (1072, 739), (1097, 712)]), -6)
    elif name == "Halo":                                                             # throwing star: four sharp crescents, held by a short handle at the back
        g = Gun(mats, (0, 0), .001)
        g.chakram((0, -.245, .025), .205, (0, 1, 0), (0, 0, 1), .0135)
        g.plate("w_dark", [(18, -22), (-60, -46), (-130, -52), (-186, -40)], [(18, 6), (-60, -4), (-130, -6), (-186, -10)], .0150, p=2.4, full=.010)
        g.grip((2, -12), (20, 96), ([(44, 92), (12, 102), (-18, 106), (-46, 94)], [(40, 110), (12, 122), (-20, 122), (-46, 96)]))
    else:                                                                            # sentry: the throwing star turns on three curved blades
        g = Gun(mats)
        for i in range(3):
            a = math.radians(i * 120 + 90); d = V((math.cos(a), math.sin(a), 0)); side = V((-d.y, d.x, 0)); rows = []
            A = g._resample([list(d * r + V((0, 0, z))) for r, z in ((.030, .50), (.150, .47), (.235, .30), (.270, .0))], 24); B = g._resample([list(d * r + V((0, 0, z))) for r, z in ((.030, .38), (.115, .37), (.180, .24), (.268, .0))], 24)
            for p0, p1 in zip(A, B):
                m, h = (V(p0) + V(p1)) / 2, (V(p0) - V(p1)) / 2; t = max(.026 * min(1, (h.length / .035) ** .7), .001)
                rows.append([m + h * math.cos(q) + side * (math.sin(q) * t) for q in (2 * math.pi * k / 16 for k in range(16))])
            g.loft("stone", rows)
            g.prim("ball", "w_dark", d * .115 + V((0, 0, .425)), (.066, .066, .066), "W")
        g.prim("cyl", "w_dark", (0, 0, .47), (.125, .125, .20), "W", bevel=.016, seg=28); g.ring("w_steel", (0, 0, .535), .064, (.006, .008), "W", sides=32, wall=8)
        g.chakram((0, 0, .60), .275, (1, 0, 0), (0, 1, 0), .019); g.prim("ball", "w_Halo", (0, 0, .605), (.100, .100, .085), "W")
    return g


def build_all(mats, names=NAMES):
    if "stone" not in mats:
        mats.update(paint.palette({k: paint.derive(*v, sky=.24, fold=.38, brush=.12 if v[3] else .30, ao=.7) for k, v in SPEC.items()}))
        mats.update(paint.palette({"stone": dict(STONE, kind="stone", lines=[.42]), "stone2": dict(STONE, kind="stone", lines=[.50, -.46])}))
    out = {}
    for n in names:
        g = make(n, mats)
        vs, fs, mi, used, pat = [], [], [], [], []
        for v, f, m, *rest in g.parts:
            o = len(vs); vs += v; pat += rest[3] or [(0.0, 0.0)] * len(v); fs += [tuple(i + o for i in q) for q in f]
            if m not in used: used.append(m)
            mi += [used.index(m)] * len(f)
        me = bpy.data.meshes.new(n); me.from_pydata(vs, [], fs)
        for m in used: me.materials.append(mats[m]["mat"])
        me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", [True] * len(fs))
        at = me.attributes.new("pat", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [q for p in pat for q in (p[0], p[1], 0.0)])
        me.validate(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ends = np.cumsum([len(p[0]) for p in g.parts]); islands = [[] for _ in ends]                                  # Blender can guess wrong on parts that end in a needle point:
        for f in bm.faces: islands[int(np.searchsorted(ends, f.verts[0].index, "right"))].append(f)                 # a part whose volume comes out negative is inside out
        turn = [f for q in islands if sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in q for i in range(1, len(f.verts) - 1)) < 0 for f in q]
        print("TURNED", n, len(turn)); bmesh.ops.reverse_faces(bm, faces=turn); bm.to_mesh(me); bm.free()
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
            P.append(f"{out}/_w{len(P)}.png"); shoot(cam, 0, P[-1], -90 if n != "Sentry" else -60, 3 if n != "Sentry" else 30, at=(0, {"Longsight": -.36, "Halo": -.18}.get(n, -.17), .0) if n != "Sentry" else (0, 0, .3))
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
