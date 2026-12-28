"""Armorer: the owner's Tripo Studio character (tripo/Armorer_Tripo.glb) made playable: arms cut free from a slimmer jacket, real hands in
fingerless gloves instead of hands in the pockets, calm colours per garment instead of all black, scarf, headphones, chest strap,
striped side straps, a stepped cleaver on the back, the shared skeleton and all clips.
First:  python tripo/prepare.py tripo/Armorer_Tripo.glb <work folder>          (needs numpy, scipy, Pillow; writes body.npz)
Then:   blender -b --factory-startup -P build_armorer.py -- <output folder> [look|clips|export] <work folder>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfit import *
import anatomy, paint, random, time
T0 = time.time()

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
OUT, MODE = os.path.abspath(args[0]), (args[1] if len(args) > 1 else "look")
WORK = os.path.abspath(args[2]) if len(args) > 2 else OUT
reset_scene()
random.seed(7)
C = lambda hex, dark, light, rough=.75, metal=0, glow=0, **k: dict(hex=hex, dark=dark, light=light, rough=rough, metal=metal, glow=glow, **k)
STEEL = C("A9AFBD", "474B5A", "F6F8FF", .28, .9, brush=.2, fold=.4)
BLK = dict(fold=.17, sky=.24, ao=.75, brush=.16, grain=.05)
BLK = dict(fold=.17, sky=.24, ao=.75, brush=.16, grain=.05)
M = paint.palette({
    "scarf": C("3A6E4E", "15301F", "7DA887", .92, fold=.38, sky=.24, ao=.75, brush=.24), "phone": C("2E313B", "0D0E13", "7B8294", .42, .3, fold=.3, sky=.2, ao=.6, brush=.1), "strap": C("6E5628", "251B0C", "A68B52", .7, wear=.2, fold=.25, sky=.2, ao=.7, brush=.25),
    "web": C("2B2E3B", "0C0D13", "656A7E", .7, kind="hazard", pitch=.062, fold=.2, alt=("5D5B78", "1F1E2C", "9794B2"), sky=.2, ao=.6, brush=.16),
    "glove": C("DDCBC7", "93717B", "EFE2DE", .66, kind="seam", brush=.05, grain=0, fold=.24, alt=("131317", "040405", "50515C"), bump=dict(seam=0, grain=.3)),
    "leather": C("0D0D10", "030304", "3E3F48", .42, wear=.12, bump=dict(brush=.5, grain=.6), **BLK),
    "silver": C("C2C5CE", "4C4F5B", "FFFFFF", .28, .8, brush=.35, fold=.6, bump=dict(brush=.8)),
    "steel": C("9CA2B0", "3A3D49", "F4F6FF", .30, .85, brush=.3, fold=.5, bump=dict(brush=.8)),
    "dsteel": C("3C3F4A", "121318", "8E96A8", .36, .7, brush=.3, fold=.5, bump=dict(brush=.8)),
    "blade": C("20222B", "08090D", "7C849A", .32, .5, kind="grad", brush=.55, fold=.5, alt=("4A0A1A", "180208", "A02C44"), mid=.62, soft=.40, bump=dict(brush=1.2)),
    "edge": C("7E8598", "2C303C", "DCE2F0", .22, .65, kind="grad", brush=.30, alt=("8E1428", "36040C", "E0506A"), mid=.5, soft=.45),
    "grip": C("151519", "050506", "50505C", .8, bump=dict(brush=1.5)),
    "pink": C("FF2F42", "8E0E1C", "FFA0A8", .4, 0, 1.0, brush=0),
    "phoned": C("16161B", "060608", "44444E", .5),
    "red": C("C4121F", "5A050C", "FF4A50", .60, wear=.15, fold=.3, brush=.45, grain=.25, bump=dict(grain=1)),
    "cuff": C("131317", "040405", "3C3D47", .9, kind="knit", ribs=30, bump=dict(rib=1.6), **BLK)})

BODY = np.load(WORK + "/body.npz")                                                       # the prepared Tripo body

# ================================================================ skeleton: the shared bones on this body's joints
OLD = anatomy.fit(human_bones()); j = lambda k: V(BODY["J_" + k].tolist())
B = {"Root": OLD["Root"], "Hips": (V((0, -.030, 1.085)), V((0, -.015, 1.20)), "Root"), "Spine": (V((0, -.015, 1.20)), V((0, .010, 1.39)), "Hips"), "Chest": (V((0, .010, 1.39)), V((0, .030, 1.65)), "Spine"),
     "Neck": (V((0, .036, 1.665)), V((0, .022, 1.76)), "Chest"), "Head": (V((0, .022, 1.76)), V((0, .0, 2.0)), "Neck")}
for s, sg in (("L", 1), ("R", -1)):
    wr, el = j("Wrist." + s), j("Elbow." + s); d = (wr - el).normalized(); wr = wr - d * .012
    B["Clavicle." + s] = (V((sg * .045, .03, 1.62)), j("Shoulder." + s), "Chest"); B["UpperArm." + s] = (j("Shoulder." + s), el, "Clavicle." + s); B["Forearm." + s] = (el, wr, "UpperArm." + s)
    B["Hand." + s] = (wr, wr + d * .163, "Forearm." + s)
    B["Thigh." + s] = (j("Hip." + s), j("Knee." + s), "Hips"); B["Shin." + s] = (j("Knee." + s), j("Ankle." + s), "Thigh." + s); B["Foot." + s] = (j("Ankle." + s), j("Toe." + s), "Shin." + s)
    out = V((sg, 0, 0)); out = (out - d * out.dot(d)).normalized(); p = wr + d * .085 - out * .020
    B["Socket." + s] = (p, p + d * .10, "Hand." + s)                                  # palm sockets for the weapons
STRAP = (V((.178, -.030, 1.135)), V((.235, -.075, .60)))                                # striped webbing on both hips, three bones each
for s, sg in (("L", 1), ("R", -1)):
    f = lambda t: (lambda q: V((q.x * sg, q.y, q.z)))(STRAP[0].lerp(STRAP[1], t))
    for i in range(3): B[f"Strap{i + 1}.{s}"] = (f(i / 3), f((i + 1) / 3), f"Strap{i}.{s}" if i else "Hips")
B["Blade"] = (V((-.10, .235, 1.18)), V((-.05, .235, 1.32)), "Chest")

m = Outfit(B, M)
# ---- hands in fingerless gloves, ribbed cuff over the wrist
hv, hf = anatomy.hand_mesh(); hv = arr(hv); fr = anatomy.hand_frame(); q = hv - arr(fr[0]); seam = np.stack([.094 - q @ arr(fr[1]) - .006 * np.sin(q @ arr(fr[2]) * 90), q @ arr(fr[2])], 1)
for s, sg in (("L", 1), ("R", -1)):
    h0, t0, _ = OLD["Hand.L"]; h1, t1, _ = B["Hand." + s]; mir = Matrix.Diagonal((sg, 1, 1)); d1 = (t1 - h1).normalized(); d1m = mir @ d1
    R = mir @ frame_of(d1m, (0, -1, 0)) @ frame_of(t0 - h0, (0, -1, 0)).transposed(); pts = [h1 + R @ (V(v) - h0) * 1.06 for v in hv.tolist()]
    m.add(pts, [tuple(f) if sg > 0 else tuple(reversed(f)) for f in hf], "glove", ["Hand." + s, "Forearm." + s], power=8, pat=[tuple(x) for x in seam.tolist()])
    mo = BODY["MOUTH_" + s]; c = V(mo.mean(0).tolist()); a = c - d1 * .034; b = c + d1 * .010
    m.tube("cuff", [a, a.lerp(b, .5), b, b + d1 * .003, b - d1 * .012], [(.040, .044), (.040, .043), (.036, .039), (.030, .033), (.024, .027)], ["Forearm." + s, "Hand." + s], steps=14, sides=40, caps=(0, 0), power=6)
# ---- scarf, headphones resting on it, chest strap with a small pouch
skin_ = (BODY["P"], BODY["F"]); top_ = tree((BODY["P"].tolist(), BODY["F"][BODY["WEAR"] == 1].tolist())); hip_ = tree((BODY["P"].tolist(), BODY["F"][(BODY["WEAR"] == 2) | (BODY["WEAR"] == 3)].tolist()))
import tripo_scarf as X
m.put("scarf", X.scarf(), ["Neck", "Chest"], power=3)
for s, sg in (("L", 1), ("R", -1)):
    c = V((sg * .098, -.088, 1.668)); ax = V((sg * .80, -.58, .10)).normalized(); HP = ["Chest", "Neck"]
    m.prim("cyl", "phone", c, (.078, .078, .030), HP, axis=ax, bevel=.007, seg=28); m.prim("cyl", "leather", c - ax * .020, (.070, .070, .018), HP, axis=ax, bevel=.007, seg=28)
    m.ring("steel", c + ax * .0145, .0285, (.0024, .0024), HP, axis=ax, sides=28, wall=8); m.prim("cyl", "phone", c + ax * .016, (.036, .036, .006), HP, axis=ax, bevel=.002, seg=24)
    m.tube("phone", [c + V((0, .010, .036)), c + V((sg * .014, .055, .040)), V((sg * .085, .085, 1.722)), V((0, .118, 1.735))], [(.0085, .0060)] * 4, HP, steps=16, sides=10, up=(0, 0, 1))
g = []
for i in range(41):
    t = i / 40; cx, cz = -.098 + .205 * t, 1.565 - .345 * t; row = []
    for k in (-1, 0, 1):
        o = V((cx + k * .0155 * .86, -1, cz + k * .0155 * .51)); h = top_.ray_cast(o, V((0, 1, 0))); row.append((h[0] if h[0] is not None else V((o.x, -.05, o.z))) + V((0, -.006, 0)))
    g.append(row)
for _ in range(3): g = [g[0]] + [[(g[i - 1][k] + g[i][k] * 2 + g[i + 1][k]) / 4 for k in range(3)] for i in range(1, 40)] + [g[40]]
m.sheet("strap", g, .007, ["Spine", "Chest"], power=4)
q = g[15][1]; m.prim("box", "silver", q + V((0, -.006, 0)), (.042, .009, .034), ["Spine", "Chest"], rot=(0, 59, 0), bevel=.003); m.prim("box", "strap", q + V((0, -.009, 0)), (.027, .008, .021), ["Spine", "Chest"], rot=(0, 59, 0), bevel=.002)
# ---- striped webbing with steel loops
for s, sg in (("L", 1), ("R", -1)):
    f = lambda q: V((q.x * sg, q.y, q.z)); g = []
    for i in range(27):
        t = i / 26; c = STRAP[0].lerp(STRAP[1], t) + V((.010 * math.sin(math.pi * t), .006 * math.sin(5 * t), 0)); g.append([f(c + V((k * .023 * .80, k * .023 * .60, 0))) for k in (-1, -.5, 0, .5, 1)])
    m.sheet("web", g, .007, [f"Strap{i}.{s}" for i in (1, 2, 3)], power=4); L_ = (STRAP[1] - STRAP[0]).length
    last = m.parts[-1]; m.parts[-1] = last[:6] + ([((k + 1) / 2, i / 26 * L_) for i in range(27) for k in (-1, -.5, 0, .5, 1)] * 2,) + last[7:]
    m.ring("silver", f(STRAP[1] + V((0, 0, -.014))), .026, (.0040, .0048), f"Strap3.{s}", axis=f(V((.60, -.80, 0))), sides=22, wall=8, p=2.6); m.prim("box", "dsteel", f(STRAP[0]), (.050, .014, .032), "Hips", bevel=.005, rot=(0, 0, sg * 37))
# ---- cleaver on the back: stepped tip, three holes, wrapped grip
O, D = V((-.150, .250, 1.085)), V((.355, .030, 1.0)).normalized(); Wd = D.cross(V((0, 1, 0))).normalized(); Nn = Wd.cross(D).normalized()
at = lambda l, w, n=0: O + D * l + Wd * w + Nn * n
line = [(.30, -.036), (.30, .040), (.44, .046), (.93, .056), (.985, .056), (1.010, .032), (1.22, .036), (1.400, -.026), (1.33, -.040), (.80, -.042)]
def inner(k):
    P = [V((a, b)) for a, b in line]; n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; e1, e2 = (b - a).normalized(), (c - b).normalized()
        nv = V((-(e1 + e2).y, (e1 + e2).x)); nv = nv.normalized(); s = 1 / max(.45, nv.dot(V((-e1.y, e1.x))))
        out.append(b + nv * k * s)
    cen2 = sum(P, V((0, 0))) / n
    if sum((q - cen2).length for q in out) > sum((q - cen2).length for q in P): out = [2 * b - q for b, q in zip(P, out)]
    return out
I1, I2 = inner(.009), inner(.014); T = .0125; n = len(line); g01 = lambda l: (l - .30) / 1.10
def fine(P, k=6): return [P[i].lerp(P[(i + 1) % len(P)], j / k) for i in range(len(P)) for j in range(k)]
o0, i1, i2 = fine([V(q) for q in line]), fine(I1), fine(I2); N_ = len(o0)
for sd in (1, -1):
    vs = [at(q.x, q.y, 0) for q in o0] + [at(q.x, q.y, sd * T) for q in i1]; fs = [(i, (i + 1) % N_, N_ + (i + 1) % N_, N_ + i) for i in range(N_)]
    if (V(vs[fs[0][1]]) - V(vs[fs[0][0]])).cross(V(vs[fs[0][2]]) - V(vs[fs[0][0]])).dot(Nn * sd) < 0: fs = [q[::-1] for q in fs]
    m.trust = True
    m.add(vs, fs, "edge", "Blade", pat=[(0, g01(q.x)) for q in o0 + i1])
    vs = [at(q.x, q.y, sd * T) for q in i1] + [at(q.x, q.y, sd * T * .86) for q in i2]
    m.add(vs, fs, "dsteel", "Blade"); m.trust = False
    rowz = []
    for l in np.linspace(.322, 1.36, 42):                                             # flat of the blade as a clean grid
        ys = []
        for i in range(N_):
            p, q = i2[i], i2[(i + 1) % N_]
            if (p.x - l) * (q.x - l) <= 0 and abs(p.x - q.x) > 1e-6: ys.append(p.y + (q.y - p.y) * (l - p.x) / (q.x - p.x))
        if len(ys) >= 2: rowz.append((l, min(ys), max(ys)))
    vs = [at(l, a + (b - a) * k / 8, sd * T * .86) for l, a, b in rowz for k in range(9)]; fs = [(i * 9 + k, i * 9 + k + 1, i * 9 + k + 10, i * 9 + k + 9) for i in range(len(rowz) - 1) for k in range(8)]
    if (V(vs[1]) - V(vs[0])).cross(V(vs[9]) - V(vs[0])).dot(Nn * sd) < 0: fs = [q[::-1] for q in fs]
    m.trust = True; m.add(vs, fs, "blade", "Blade", pat=[(k / 8, g01(l)) for l, a, b in rowz for k in range(9)]); m.trust = False
    for l in (1.03, 1.10, 1.17):
        c = at(l, -.004, sd * T * .84); m.prim("cyl", "phoned", c, (.022, .022, .006), "Blade", axis=Nn, seg=6); m.ring("dsteel", c + Nn * sd * .002, .0125, (.0024, .0024), "Blade", axis=Nn, sides=12, wall=6)
    m.tube("pink", [at(l, -.020 + .004 * math.sin(l * 9), sd * (T * .86 + .0006)) for l in np.linspace(.36, .80, 14)], [(.0030, .0014)] * 14, "Blade", sides=6)
m.tube("grip", [at(l, 0) for l in np.linspace(.03, .27, 25)], [(.0175 + .0022 * (i % 2), .0145 + .0022 * (i % 2)) for i in range(25)], "Blade", sides=14)
m.prim("box", "dsteel", at(.285, .004), (.030, .140, .036), "Blade", bevel=.007) if False else m.tube("dsteel", [at(.268, 0), at(.285, 0), at(.312, 0)], [(.030, .020), (.064, .021), (.058, .017)], "Blade", steps=6, sides=20, p=4)
m.ring("steel", at(.008, 0), .024, (.0055, .0055), "Blade", axis=Nn, sides=22, wall=8)
m.tube("red", [at(.012, -.024), at(-.02, -.040, .010), at(-.075, -.046, .014), at(-.12, -.034, .010)], [(.004, .010), (.003, .013), (.003, .012), (.002, .006)], "Blade", steps=12, sides=8)
m.prim("box", "dsteel", at(.52, .006, -.034), (.075, .040, .110), ["Chest"], axis=D, bevel=.010); m.prim("box", "pink", at(.52, .046, -.030), (.010, .012, .050), ["Chest"], axis=D, bevel=.002)

arm = make_armature(B, "ArmorerRig")
gear = m.build("Gear", "Body", arm)
paint.cavity(gear)

# ================================================================ the Tripo body: its own picture, cleaned up
PIC = {k: bpy.data.images.load(p) for k, p in zip(("base", "mr", "normal"), (os.path.join(WORK, "tex", os.path.basename(str(q))) for q in BODY["tex"]))}
for k in ("mr", "normal"): PIC[k].colorspace_settings.name = "Non-Color"
def picture(nt, k):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = PIC[k]; u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = "pic"; nt.links.new(u.outputs[0], n.inputs[0]); return n.outputs[0]
def pic_color(nt, kind):
    """The picture gives light, folds and drawn details; every garment brings its own calm colour (WEAR). Skin, steel and the red patches stay."""
    g = paint.G(nt); c = picture(nt, "base")
    def ramp(v):
        at = lambda n: g.new("Attribute", attribute_name=n).outputs[0]
        return g.mix(g.m("MULTIPLY", v, 2, clamp=True), at("tone0"), g.mix(g.m("MULTIPLY_ADD", v, 2, -1, clamp=True), at("tone1"), at("tone2")))
    bw = g.new("RGBToBW"); g.link(c, bw.inputs[0]); lum = g.m("POWER", bw.outputs[0], .4545)
    if kind == 1: return ramp(g.m("MULTIPLY_ADD", g.m("MINIMUM", lum, .22), 3.4, -.16, clamp=True))                   # new sides of sleeves and jacket: the same cloth without patches
    if kind == 0:
        sep = g.new("SeparateColor"); g.link(c, sep.inputs[0]); red = g.step(g.sub(g.m("POWER", sep.outputs[0], .4545), g.m("POWER", sep.outputs[1], .4545)), .15, .05); keep = g.m("MAXIMUM", red, g.step(lum, .45, .08))
        v = g.m("MULTIPLY_ADD", lum, 4.0, -.26, clamp=True); tone = ramp(v)
        co = g.new("NewGeometry"); xyz = g.new("SeparateXYZ"); g.link(co.outputs["Position"], xyz.inputs[0]); X_, Z_ = xyz.outputs[0], xyz.outputs[2]                                    # netting over the front of the left thigh
        tri = lambda q: g.m("ABSOLUTE", g.sub(g.m("FRACT", g.mul(q, 1 / .030)), .5)); lines = g.m("MAXIMUM", g.step(tri(g.add(X_, g.mul(Z_, .8))), .40, .05), g.step(tri(g.sub(X_, g.mul(Z_, .8))), .40, .05))
        area = g.mul(g.mul(g.step(X_, .055, .004), g.sub(1, g.step(xyz.outputs[1], -.035, .01))), g.mul(g.step(Z_, .84, .004), g.sub(1, g.step(Z_, 1.055, .004))))
        tone = g.mix(g.mul(area, g.sub(1, g.mul(lines, .85))), tone, g.mix(.55, tone, rgb("6E6474"))); vm = g.new("VectorMath", operation="MULTIPLY"); g.link(c, vm.inputs[0]); vm.inputs[1].default_value = (1.06, .97, .90); warm = g.mix(g.new("Attribute", attribute_name="skin").outputs["Fac"], c, vm.outputs[0])      # a little life in the pale skin
        return g.mix(keep, tone, warm)
    if kind == 2: return g.mix(g.new("TexNoise").outputs[0], rgb("1B1E2A"), rgb("2A2E3E"))                         # where a hand was in the pocket
def pic_part(nt, i): s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(picture(nt, "mr"), s.inputs[0]); return s.outputs[i]
def pic_normal(nt): n = nt.nodes.new("ShaderNodeNormalMap"); n.uv_map = "pic"; nt.links.new(picture(nt, "normal"), n.inputs[1]); return n.outputs[0]
me = bpy.data.meshes.new("Armorer"); me.from_pydata(BODY["P"].tolist(), [], BODY["F"].tolist()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
me.uv_layers.new(name="UVMap"); me.uv_layers.new(name="pic").data.foreach_set("uv", BODY["UV"].astype(np.float32).ravel()); KIND = np.where(BODY["KIND"] == 3, 2, BODY["KIND"])
for k in range(3):
    mt = bpy.data.materials.new("pic%d" % k); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes["Principled BSDF"]; me.materials.append(mt)
    nt.links.new(pic_color(nt, k), bs.inputs["Base Color"]); nt.links.new(pic_part(nt, 1), bs.inputs["Roughness"]); nt.links.new(pic_part(nt, 2), bs.inputs["Metallic"]); nt.links.new(pic_normal(nt), bs.inputs["Normal"])
TONES = [("2B323F", "748097", "BAC5D4"), ("33212A", "835F69", "B8949C"), ("2B243A", "6B5E80", "A89ABC"), ("151316", "3A3439", "7D757A"), ("16161B", "3C3E47", "80838F"), ("0E2A35", "2E7186", "82CBD1")]      # shadow, cloth, light: jacket, top, trousers, belt, boots, hair
me.attributes.new("skin", "FLOAT", "FACE").data.foreach_set("value", ((BODY["WEAR"] == 5) | (BODY["WEAR"] == 1)).astype(np.float32))
for k in range(3): me.attributes.new("tone%d" % k, "FLOAT_COLOR", "FACE").data.foreach_set("color", np.array([rgb(t[k]) for t in TONES], np.float32)[BODY["WEAR"]].ravel())
me.polygons.foreach_set("material_index", KIND.astype(int).tolist()); me.attributes.new("chart", "INT", "FACE").data.foreach_set("value", BODY["CHART"].astype(int).tolist()); gear.data.attributes.new("chart", "INT", "FACE").data.foreach_set("value", [-1] * len(gear.data.polygons))
body = bpy.data.objects.new("Armorer", me); bpy.context.collection.objects.link(body)
for i, n in enumerate(BODY["names"]):
    vg = body.vertex_groups.new(name=str(n)); w = BODY["W"][:, i]
    for v in np.where(w > 0)[0]: vg.add([int(v)], float(w[v]), "REPLACE")
body.parent = arm; body.modifiers.new("Armature", "ARMATURE").object = arm
for o in bpy.data.objects: o.select_set(o in (body, gear))
bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
print("TRIS", sum(len(p.vertices) - 2 for p in body.data.polygons), "VERTS", len(body.data.vertices))

# ================================================================ clips
# The clips were posed on the shared skeleton. This body has longer legs and higher shoulders, so hand and foot targets move with them.
class Fitted(Animator):
    up = B["UpperArm.L"][0].z - OLD["UpperArm.L"][0].z; ankle = B["Shin.L"][1].z - .10; leg = B["Thigh.L"][0].z / OLD["Thigh.L"][0].z
    def solve(self, p):
        p = dict(p)
        for s in "LR":
            x, y, z = p["hand." + s]; p["hand." + s] = (x, y, z + self.up); x, y, z = p["foot." + s]; p["foot." + s] = (x, y * self.leg + B["Shin." + s][1].y - .02, z + self.ankle)
        x, y, z = p["hips"]; p["hips"] = (x, y, z * self.leg)
        return super().solve(p)
READY = {  # weapons low and ready, weight on the back leg
    "hips": (.030, .010, -.060), "hips_r": (2, 4, 16), "spine": (2, -3, -4), "chest": (3, -4, -6), "neck": (3, 1, -3), "head": (4, 3, -4),
    "hand.R": (-.30, -.19, 1.115), "elbow.R": (-.7, 1, -.2), "aim.R": (.16, -.80, -.55), "top.R": (0, -.4, 1),
    "hand.L": (.31, -.10, 1.075), "elbow.L": (.8, 1, -.2), "aim.L": (-.05, -.62, -.78), "top.L": (0, -1, .5),
    "foot.L": (.215, -.10, .10), "foot_r.L": (0, 0, 20), "foot.R": (-.185, .13, .10), "foot_r.R": (0, 0, -34), "knee.R": (-.50, -1, 0), "knee.L": (.38, -1, 0),
}
BASE.update(READY)
AIM_R = {"hand.R": (-.09, -.50, 1.435), "aim.R": (.01, -1, .015), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "fix.R": (1, 0, 0),
         "hips": (.01, -.03, -.05), "hips_r": (3, 0, 24), "spine": (1, 0, 8), "chest": (0, 0, 10), "neck": (0, 0, -18), "head": (0, 3, -20)}
AIM_L = {"hand.L": (.13, -.48, 1.40), "aim.L": (-.02, -1, .01), "top.L": (0, 0, 1), "elbow.L": (1, .25, -.75), "fix.L": (1, 0, 0)}
A = Fitted(arm, B, [dict(parent="Hips", bones=[f"Strap{i}.{s}" for i in (1, 2, 3)], stiff=46, damp=7.5, gravity=7, follow=("Thigh." + s, .35)) for s in "LR"])
up = lambda *ds: {k: v for d in ds for k, v in d.items()}
if MODE == "look": _clip = A.clip; A.clip = lambda n, *q, **k: _clip(n, *q, **k) if n == "Idle" else None          # the still pictures need one clip only
print("STAGE model %.1fs" % (time.time() - T0))

def idle(f):                                                                         # breathing, weight shift, a slow nod
    a = 2 * math.pi * f / 80; beat = abs(math.sin(4 * a / 2))
    p = dict(BASE); q = lambda k, *d: p.__setitem__(k, tuple(x + y for x, y in zip(p[k], d)))
    q("hips", .010 * math.sin(a), 0, -.006 * math.sin(2 * a) - .004 * beat); q("hips_r", 0, 1.2 * math.sin(a), 1.5 * math.sin(a))
    q("chest", 1.6 * math.sin(2 * a + .6), -1.4 * math.sin(a), 0); q("neck", 2.4 * beat, 0, 0); q("head", 2.6 * beat, 2.5 * math.sin(a), 5 * math.sin(a + .8))
    for s in "LR": q("hand." + s, 0, .004 * math.sin(2 * a), .010 * math.sin(2 * a + .3)); q("aim." + s, 0, 0, .04 * math.sin(2 * a + 1)); q("clav." + s, 0, 0, 0)
    return p
A.clip("Idle", 80, idle, loop=True)

def arms(u, s, c):
    return {"hand.R": (-.285, -.14 + .10 * c, 1.12 - .03 * c), "aim.R": (.18, -.85, -.42 + .16 * c), "top.R": (0, -.3, 1), "elbow.R": (-.6, 1, -.1),
            "hand.L": (.30, -.08 - .13 * c, 1.11 + .04 * c), "aim.L": (-.12, -.80, -.55 - .20 * c), "top.L": (0, -.4, 1), "elbow.L": (.6, 1, -.1)}
walk, speed = run_cycle(20, stride=.37, lift=.24, lean=13, arms=arms)
A.clip("Walk", 20, walk, loop=True, wind=(0, 11, 0))
print("WALKSPEED", round(speed * Fitted.leg, 4))

A.clip("Attack", 18, keyed([(0, {}, "io"), (4, up(AIM_R, {"hand.R": (-.09, -.46, 1.42), "chest": (2, 0, 8)}), "out"), (6, AIM_R, "io"),
    (8, up(AIM_R, {"hand.R": (-.11, -.33, 1.50), "aim.R": (.02, -1, .34), "chest": (-6, 0, 3), "hips": (.01, .01, -.045), "clav.R": (0, 6, 0)}), "snap"), (11, up(AIM_R, {"hand.R": (-.10, -.44, 1.44), "aim.R": (.01, -1, .05)}), "io"), (18, {}, "io")], BASE))
KNEEL = up(AIM_R, {"hips": (.0, .05, -.20), "hips_r": (8, 0, 34), "foot.R": (-.17, .27, .15), "foot_r.R": (34, 0, -30), "foot.L": (.13, -.20, .10), "foot_r.L": (0, 0, 6),
    "hand.R": (-.12, -.33, 1.29), "elbow.R": (-1, .4, -.35), "aim.R": (.015, -1, .01), "hand.L": (.02, -.52, 1.245), "aim.L": (-.55, -.75, .1), "top.L": (0, -.2, 1), "elbow.L": (.6, -.1, -1), "fix.L": (1, 0, 0),
    "chest": (6, 0, 10), "head": (2, 10, -24)})
A.clip("LongShot", 28, keyed([(0, {}, "io"), (7, KNEEL, "out"), (10, up(KNEEL, {"hand.R": (-.12, -.31, 1.285)}), "io"),
    (12, up(KNEEL, {"hand.R": (-.15, -.16, 1.37), "aim.R": (.03, -1, .28), "hand.L": (.02, -.38, 1.36), "chest": (-8, 0, 0), "hips": (0, .11, -.16)}), "snap"), (17, up(KNEEL, {"hand.R": (-.13, -.28, 1.31), "aim.R": (.02, -1, .06)}), "io"), (28, {}, "io")], BASE))

def barrage(f):                                                                      # both barrels, recoil hand over hand
    a = 2 * math.pi * f / 14
    kr, kl = max(0, math.sin(a)) ** 2, max(0, math.sin(a + math.pi)) ** 2
    p = {**BASE, **AIM_R, **AIM_L}
    p.update({"hips_r": (3, 0, 2), "spine": (3, 0, 3 * (kr - kl)), "chest": (4, 0, 7 * (kl - kr)), "neck": (0, 0, 0), "head": (2, 0, 0)})
    p["hand.R"] = (-.155, -.47 + .11 * kr, 1.40 + .03 * kr); p["aim.R"] = (.09, -1, .02 + .16 * kr)
    p["hand.L"] = (.155, -.47 + .11 * kl, 1.40 + .03 * kl); p["aim.L"] = (-.09, -1, .02 + .16 * kl)
    return p
A.clip("Barrage", 14, barrage, loop=True)

A.clip("Shackle", 22, keyed([(0, {}, "io"),
    (5, {"hand.R": (-.27, .02, 1.80), "aim.R": (-.05, .25, 1), "top.R": (0, 1, 0), "elbow.R": (-1, .2, 0), "hand.L": (.27, -.36, 1.32), "aim.L": (0, -1, .1), "top.L": (0, 0, 1), "chest": (-12, 0, -16), "hips": (0, .05, -.01), "head": (6, 0, 10)}, "out"),
    (7, {"hand.R": (-.06, -.47, 1.10), "aim.R": (.05, -.75, -.7), "top.R": (0, -.6, .7), "elbow.R": (-1, .3, -.2), "hand.L": (.32, .02, 1.12), "chest": (22, 0, 18), "spine": (10, 0, 6), "hips": (0, -.09, -.17), "head": (-14, 0, -10)}, "snap"),
    (12, {"hand.R": (-.07, -.45, 1.08), "aim.R": (.05, -.7, -.75), "top.R": (0, -.6, .7), "elbow.R": (-1, .3, -.2), "hand.L": (.32, .02, 1.12), "chest": (20, 0, 15), "spine": (10, 0, 6), "hips": (0, -.08, -.16), "head": (-14, 0, -10)}, "io"), (22, {}, "io")], BASE))
FAN = {"fix.R": (.5, 0, 0), "top.R": (0, 0, 1), "elbow.R": (-1, .3, -.6)}
A.clip("FanFire", 22, keyed([(0, {}, "io"),
    (5, up(FAN, {"hand.R": (-.44, -.24, 1.30), "aim.R": (-.8, -.7, 0), "chest": (2, 0, -34), "spine": (2, 0, -14), "hips": (-.02, .02, -.08), "hips_r": (3, 0, 0), "head": (0, 0, 26), "neck": (0, 0, 10)}), "out"),
    (10, up(FAN, {"hand.R": (.10, -.46, 1.32), "aim.R": (.75, -.8, 0), "chest": (4, 0, 34), "spine": (3, 0, 14), "hips": (.03, -.03, -.10), "hips_r": (3, 0, 22), "head": (0, 0, -30), "neck": (0, 0, -12)}), "io"),
    (13, up(FAN, {"hand.R": (.11, -.44, 1.33), "aim.R": (.8, -.75, .05), "chest": (3, 0, 36), "spine": (3, 0, 14), "hips": (.03, -.02, -.09), "hips_r": (3, 0, 22), "head": (0, 0, -30), "neck": (0, 0, -12)}), "io"), (22, {}, "io")], BASE))
A.clip("Sentry", 24, keyed([(0, {}, "io"),
    (4, {"hand.L": (.33, .16, 1.22), "aim.L": (.2, .5, -.6), "top.L": (0, -1, 0), "chest": (-4, 0, 22), "hips": (0, .03, -.05)}, "out"),
    (8, {"hand.L": (.10, -.50, 1.16), "aim.L": (-.1, -.9, -.35), "top.L": (0, -.3, 1), "elbow.L": (1, .2, -.3), "chest": (20, 0, -18), "spine": (12, 0, -8), "hips": (0, -.10, -.22), "head": (-18, 0, 12), "foot.L": (.14, -.24, .10)}, "snap"),
    (13, {"hand.L": (.12, -.49, 1.14), "aim.L": (-.1, -.95, -.2), "top.L": (0, -.3, 1), "elbow.L": (1, .2, -.3), "chest": (19, 0, -16), "spine": (12, 0, -8), "hips": (0, -.09, -.20), "head": (-20, 0, 10), "foot.L": (.14, -.24, .10)}, "io"), (24, {}, "io")], BASE))
A.clip("Swap", 14, keyed([(0, {}, "io"),
    (4, {"hand.R": (-.16, -.33, 1.38), "aim.R": (.55, -.35, .85), "top.R": (-.8, 0, .3), "elbow.R": (-1, .3, -.5), "hand.L": (.16, -.34, 1.36), "aim.L": (-.55, -.35, .85), "top.L": (.8, 0, .3), "elbow.L": (1, .3, -.5), "head": (8, 0, 0), "chest": (0, 0, 0)}, "out"),
    (8, {"hand.R": (.07, -.36, 1.28), "aim.R": (.85, -.4, .2), "top.R": (0, -.3, 1), "elbow.R": (-1, .2, -.6), "hand.L": (-.07, -.30, 1.36), "aim.L": (-.85, -.4, .2), "top.L": (0, -.3, 1), "elbow.L": (1, .2, -.6), "head": (6, 0, 0), "chest": (4, 0, 0)}, "io"), (14, {}, "io")], BASE))
A.clip("Blink", 14, keyed([(0, {"hips": (0, -.10, -.30), "hips_r": (22, 0, 10), "chest": (16, 0, -8), "head": (-24, 0, 0), "hand.R": (-.36, .20, 1.14), "aim.R": (-.1, .8, -.5), "top.R": (0, .5, 1), "hand.L": (.36, .18, 1.14), "aim.L": (.1, .8, -.5), "top.L": (0, .5, 1), "foot.L": (.15, -.26, .10), "foot.R": (-.15, .34, .17), "foot_r.R": (45, 0, -10)}, "io"),
    (5, {"hips": (0, -.03, -.16), "hips_r": (6, 0, 14), "hand.R": (-.38, .02, 1.16), "aim.R": (-.1, -.3, -.9), "hand.L": (.38, .02, 1.14), "aim.L": (.1, -.2, -.95), "foot.L": (.15, -.18, .10), "foot.R": (-.15, .22, .12), "foot_r.R": (14, 0, -20)}, "out"), (14, {}, "io")], BASE))
A.clip("Hit", 10, keyed([(0, {}, "io"), (2, {"hips": (.02, .06, -.06), "chest": (-14, 5, -10), "spine": (-6, 0, 0), "head": (14, -8, 6), "hand.R": (-.34, -.10, 1.18), "hand.L": (.34, -.12, 1.16)}, "snap"), (10, {}, "io")], BASE))
DOWN = {"hips": (0, .10, -.80), "hips_r": (-82, 0, 10), "spine": (-4, 0, 4), "chest": (-3, 0, 6), "neck": (4, 0, 10), "head": (2, 0, 22), "hand.R": (-.55, .10, 1.42), "aim.R": (-.9, .1, .2), "elbow.R": (-.3, 1, -.4), "hand.L": (.44, .10, 1.10), "aim.L": (.6, 0, -.7), "elbow.L": (.6, 1, 0),
        "foot.L": (.17, -.82, .13), "foot_r.L": (-62, 0, 22), "knee.L": (.25, -.2, 1), "foot.R": (-.19, -.70, .11), "foot_r.R": (-40, 0, -24), "knee.R": (-.3, -.3, 1)}
A.clip("Death", 34, keyed([(0, {}, "io"), (6, {"hips": (0, .06, -.12), "chest": (-14, 6, -12), "head": (16, -8, 8)}, "snap"),
    (15, {"hips": (0, .05, -.46), "hips_r": (-6, 0, 12), "chest": (18, 0, 6), "spine": (12, 0, 0), "head": (20, 0, 0), "foot.R": (-.16, .24, .14), "foot_r.R": (45, 0, -10), "foot.L": (.15, -.20, .10), "hand.R": (-.32, -.16, 1.06), "hand.L": (.32, -.16, 1.04)}, "in"),
    (25, DOWN, "in"), (28, up(DOWN, {"hips": (0, .10, -.775)}), "out"), (34, DOWN, "io")], BASE))

def layout(size=2048):
    """Large clean pieces instead of thousands of splinters, so the picture stays sharp from far away. The face gets the most room."""
    for o in bpy.data.objects: o.select_set(o == body)
    bpy.context.view_layer.objects.active = body; me = body.data; me.uv_layers.active = me.uv_layers["UVMap"]; me.uv_layers["UVMap"].active_render = True
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(80), island_margin=0, area_weight=.2); bpy.ops.object.mode_set(mode="OBJECT")
    bm = bmesh.new(); bm.from_mesh(me); ly = bm.faces.layers.int["chart"]                 # the body along its pattern pieces, only the gear stays with the automatic cut
    for e in bm.edges: e.seam = len({f[ly] for f in e.link_faces}) != 1 or len(e.link_faces) != 2
    for f in bm.faces: f.select_set(f[ly] >= 0)
    bm.to_mesh(me); bm.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0); bpy.ops.uv.minimize_stretch(iterations=40); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    n = len(me.loops); uv = np.empty(n * 2, np.float32); lay = me.uv_layers["UVMap"].data; lay.foreach_get("uv", uv); uv = uv.reshape(-1, 2); vi = np.empty(n, int); me.loops.foreach_get("vertex_index", vi)
    key = np.unique(np.column_stack([vi, (uv * 1e5).round()]), axis=0, return_inverse=True)[1].ravel(); st = np.array([p.loop_start for p in me.polygons]); cnt = np.array([p.loop_total for p in me.polygons]); par = np.arange(key.max() + 1)
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for s, c in zip(st, cnt):
        r = root(key[s])
        for i in range(1, c): par[root(key[s + i])] = r
    isl = np.array([root(k) for k in key]); isl = np.unique(isl, return_inverse=True)[1].ravel(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[vi]
    mats = [q.name for q in me.materials]; mi = np.repeat([p.material_index for p in me.polygons], cnt); w = np.ones(n); face = (co[:, 2] > 1.74) & (co[:, 1] < -.03) & (np.abs(co[:, 0]) < .10); w[co[:, 2] > 1.74] = 1.5; w[face] = 2.6
    w[mi == mats.index("pic1")] = .55; w[mi == mats.index("pic2")] = .3; w[[mats[k] not in ("pic0", "pic1", "pic2") for k in mi]] = .8; k = isl.max() + 1; num = np.bincount(isl, minlength=k); f = np.bincount(isl, w, k) / num; c = np.stack([np.bincount(isl, uv[:, i], k) / num for i in (0, 1)], 1)
    lay.foreach_set("uv", ((uv - c[isl]) * f[isl, None] + c[isl]).astype(np.float32).ravel()); print("UV islands", k)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=2.5 / size, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT")
    me = body.data; lay = me.uv_layers["UVMap"].data; lay.foreach_get("uv", U := np.empty(n * 2, np.float32)); U = U.reshape(-1, 2); V3 = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V3); V3 = V3.reshape(-1, 3); tri = np.array([[p.loop_start, p.loop_start + 1, p.loop_start + 2] for p in me.polygons]); X = V3[vi][tri]; a3 = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1); Y = U[tri]; e1, e2 = Y[:, 1] - Y[:, 0], Y[:, 2] - Y[:, 0]; a2 = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; den = np.sqrt(np.abs(a2) / (a3 + 1e-12)) * size
    fa = face[st]; print("UV used %.0f%%" % (np.abs(a2).sum() * 50), "flipped %.1f%%" % (100 * (a2 < 0).mean()), "px per unit: body", np.percentile(den[~fa], [5, 50, 95]).round(), "face", np.percentile(den[fa], [5, 50, 95]).round())

import weapons
if MODE in ("look", "clips"):
    guns = weapons.build_all(M)
    for sock, g in (("Socket.R", "Longsight"), ("Socket.L", "Leech")): weapons.hold(guns[g], arm, B, sock, 1 if sock.endswith("R") else .8)
    for n, o in guns.items(): o.hide_render = n not in ("Longsight", "Leech")
if MODE == "look":
    arm.animation_data.action = bpy.data.actions["Idle"]
    cam, tg = stage(); P = []
    for i, t in enumerate((0, 35, 90, 180)):
        P.append(f"{OUT}/_a{i}.png"); shoot(cam, tg, P[-1], t, frame=0)
    contact(P, f"{OUT}/armorer_look.png", 4); P = []
    for i, (t, u, sc, at) in enumerate(((0, 4, .95, (0, 0, 1.62)), (32, 4, .55, (0, 0, 1.80)), (25, 10, .75, (0, -.05, 1.25)), (-40, 10, .75, (0, -.05, 1.25)), (170, 6, 1.0, (0, 0, 1.45)))):
        P.append(f"{OUT}/_b{i}.png"); shoot(cam, tg, P[-1], t, u, scale=sc, at=at, frame=0)
    contact(P, f"{OUT}/armorer_face.png", 5)
elif MODE == "clips":
    cam, tg = stage(); names = list(A.clips)
    P = []
    for i, (c, f, t, u, sc, at) in enumerate((("Attack", 6, 25, 10, 1.2, (0, -.1, 1.35)), ("Attack", 6, -60, 10, 1.2, (0, -.1, 1.35)), ("Barrage", 4, 150, 10, 1.2, (0, -.1, 1.35)), ("Shackle", 5, 20, 5, 1.4, (0, 0, 1.4)), ("Walk", 5, 60, 8, 2.2, (0, 0, 1.0)))):
        arm.animation_data.action = bpy.data.actions[c]; P.append(f"{OUT}/_c{i}.png"); shoot(cam, tg, P[-1], t, u, scale=sc, at=at, frame=f)
    contact(P, f"{OUT}/armorer_poses.png", 5)
    film(cam, tg, arm, {k: A.clips[k] for k in names[:6]}, OUT, "armorer_clips1"); film(cam, tg, arm, {k: A.clips[k] for k in names[6:]}, OUT, "armorer_clips2")
elif MODE == "export":
    pics = {"pic%d" % k: k for k in range(3)}; col = {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in M.items()}; bmp = {k: (lambda nt, q=q["paint"]: paint.bump(nt, q)) for k, q in M.items()}
    col.update({n: (lambda nt, k=k: pic_color(nt, k)) for n, k in pics.items()}); bmp.update({n: pic_normal for n in pics})
    bake([body], OUT, "Armorer", 2048, col, bmp, layout, {n: (lambda nt, what: pic_part(nt, 2 if what == "metal" else 1)) for n in pics})
    body.data.uv_layers.remove(body.data.uv_layers["pic"])
    export(f"{OUT}/Armorer.fbx", [arm, body])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/Armorer.blend", compress=True)
