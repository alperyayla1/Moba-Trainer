"""Armorer: the owner's Tripo Studio character (tripo/Armorer_Tripo.glb) made playable: arms cut free from a slimmer jacket, real hands in
fingerless gloves instead of hands in the pockets, blue hair with two small purple strands, pale skin, a black tank top that closes high around the neck, a choker above it, black jacket with two small belts on its hem,
plum trousers, headphones, chest strap, striped side straps, a stepped cleaver on the back, the shared skeleton and all clips.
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
SKIN = ("B8A2AA", "F2E1DC", "FDEEE8")                                                    # shadow, skin, light: pale, with a little warmth (chalk white until v58)
SHIRT_END, SHIRT_WAS = 1.2520, 1.2840                                                    # where the tank top ends above the belt, and where the picture ended it
M = paint.palette({
    "phone": C("2E313B", "0D0E13", "7B8294", .42, .3, fold=.3, sky=.2, ao=.6, brush=.1), "strap": C("33353F", "101116", "6C7080", .6, wear=.2, fold=.25, sky=.2, ao=.7, brush=.25),
    "web": C("2B2E3B", "0C0D13", "656A7E", .7, kind="hazard", pitch=.062, fold=.2, alt=("5D5B78", "1F1E2C", "9794B2"), sky=.2, ao=.6, brush=.16),
    "glove": C(SKIN[1], SKIN[0], SKIN[2], .66, kind="seam", brush=.05, grain=0, fold=.24, alt=("131317", "040405", "50515C"), bump=dict(seam=0, grain=.3)),
    "trim": C("1B1C22", "060608", "565A68", .8, kind="knit", ribs=70, bump=dict(rib=1.0), **BLK),
    "shirt": C("040405", "010102", "14151A", .96, brush=.22, fold=.35, sky=.06, ao=.7, grain=.04, bump=dict(grain=.4)),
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
BELT = {"L": (V((.128, -.150, 1.178)), V((.133, -.178, .925))), "R": (V((-.136, -.146, 1.182)), V((-.140, -.168, .985)))}      # two small belts hang from the hem of the jacket, the left one is longer
for s, (a, b) in BELT.items(): B["Belt1." + s] = (a, a.lerp(b, .5), "Hips"); B["Belt2." + s] = (a.lerp(b, .5), b, "Belt1." + s)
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
# ---- choker with a steel ring, the high collar of the tank top, headphones on the collar, chest strap with a small pouch
skin_ = tree((BODY["P"].tolist(), BODY["F"])); top_ = tree((BODY["P"].tolist(), BODY["F"][BODY["WEAR"] == 1].tolist())); hip_ = tree((BODY["P"].tolist(), BODY["F"][(BODY["WEAR"] == 2) | (BODY["WEAR"] == 3)].tolist()))
def round_neck(n=72):
    """Distance of the neck from its middle line all around, without the drawn buckle."""
    a = np.arange(n) / n * 2 * np.pi; R = []
    for z in (1.700, 1.712, 1.724, 1.736):
        r = np.array([(skin_.ray_cast(V((0, .045, z)), V((math.sin(q), -math.cos(q), 0)))[3] or .06) for q in a]); r = np.minimum(r, np.median(np.stack([np.roll(r, k) for k in range(-9, 10)]), 0) + .001)
        for _ in range(6): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
        R.append(r)
    return a, np.max(R, 0)
na, nr = round_neck(); ring_ = lambda k, o, dz: V((math.sin(na[k % 72]) * (nr[k % 72] + o), .045 - math.cos(na[k % 72]) * (nr[k % 72] + o), 1.7275 - .010 * math.cos(na[k % 72]) + dz))      # lower in front
g = [[ring_(k, o, dz) for dz, o in ((-.0105, .0010), (-.0095, .0040), (0, .0048), (.0095, .0040), (.0105, .0010))] for k in range(73)]
m.sheet("leather", g, .003, ["Neck"], power=3)
for dz in (-.0080, .0080): m.tube("silver", [ring_(k, .0056, dz) for k in range(73)], [(.0011, .0011)] * 73, ["Neck"], sides=6)
q = ring_(0, .0105, 0); m.ring("silver", q + V((0, 0, -.012)), .0125, (.0021, .0021), ["Neck"], axis=(0, -1, .12), sides=26, wall=8); m.prim("box", "silver", q + V((0, .003, .002)), (.010, .006, .012), ["Neck"], bevel=.002)
g = [[ring_(k, o, dz - .0275) for dz, o in ((-.0190, .0120), (-.0120, .0062), (-.0040, .0036), (.0040, .0034), (.0098, .0042), (.0118, .0026), (.0100, .0002))] for k in range(73)]
m.sheet("trim", g, .0024, ["Neck", "Chest"], power=3)                                    # ribbed collar, a finger of white neck between it and the choker
for s, sg in (("L", 1), ("R", -1)):
    c = V((sg * .124, -.076, 1.628)); ax = V((sg * .62, -.76, .16)).normalized(); HP = ["Chest"]
    m.prim("cyl", "phone", c, (.078, .078, .030), HP, axis=ax, bevel=.007, seg=28); m.prim("cyl", "leather", c - ax * .020, (.070, .070, .018), HP, axis=ax, bevel=.007, seg=28)
    m.ring("steel", c + ax * .0145, .0285, (.0024, .0024), HP, axis=ax, sides=28, wall=8); m.prim("cyl", "phone", c + ax * .016, (.036, .036, .006), HP, axis=ax, bevel=.002, seg=24)
    m.tube("phone", [c + V((0, .010, .036)), c + V((sg * .016, .060, .062)), V((sg * .096, .090, 1.722)), V((0, .128, 1.742))], [(.0085, .0060)] * 4, HP, steps=16, sides=10, up=(0, 0, 1))
# ---- the lower end of the tank top: cloth from the drawn seam down over half of the belly, under the jacket on both sides
def shirt_front(n=33, top=1.3430, end=SHIRT_END):
    xs = np.linspace(-.114, .114, n); seam = end + .0165; zs = np.array(sorted({*np.linspace(top, end, 15).tolist(), seam - .0011, seam, seam + .0011}, reverse=True)); mid = n // 2; D = np.zeros((len(zs), n))
    for i, z in enumerate(zs):
        hit = lambda k: (skin_.ray_cast(V((xs[k], -1, z)), V((0, 1, 0)))[0] or V((0, 0, 0))).y
        for way in (range(mid, n), range(mid, -1, -1)):
            row = []
            for k in way:
                y = hit(k); guess = row[-1] + max(0, (row[-1] - row[-2]) * 1.15 if len(row) > 1 else 0) if row else y
                row.append(guess if row and (y < guess - .012 or y > guess + .030) else y); D[i, k] = row[-1]          # the jacket is in front there: go on under it
    u = (top - zs) / (top - end); D -= (.0005 + .0045 * u)[:, None]; T = D.copy()
    for a in range(len(zs)):
        for b in range(a + 1, len(zs)):
            for i in range(a, b + 1): T[i] = np.minimum(T[i], D[a] + (D[b] - D[a]) * (u[i] - u[a]) / (u[b] - u[a]))                       # pulled tight over whatever stands out
    for _ in range(2): T[:, 1:-1] = np.minimum(T[:, 1:-1], (T[:, :-2] + 2 * T[:, 1:-1] + T[:, 2:]) / 4)
    fold = np.array([[.0011 * math.sin(x * 62 + z * 95) * math.sin(math.pi * q) for x in xs] for z, q in zip(zs, u)]); T += fold - .0011 * np.sin(np.pi * u)[:, None]
    T[0] += .0050; T[1] += .0012; T[np.abs(zs - seam) < 1e-5] += .0009       # the upper edge disappears in the shirt; a sewn groove above the lower one
    for i, z in enumerate(zs):                                                            # the sides stay hidden under the jacket
        for k, x in enumerate(xs):
            if abs(x) < .080: continue
            for _ in range(24):
                c, nn, f, _d = skin_.find_nearest(V((x, T[i, k] - .0015, z)))
                if BODY["WEAR"][f] == 1 or (V((x, T[i, k] - .0015, z)) - c).dot(nn) < -.0025: break
                T[i, k] += .002
    return [[V((x, T[i, k], z)) for k, x in enumerate(xs)] for i, z in enumerate(zs)]
sf = shirt_front(); m.sheet("shirt", sf, .003, ["Hips", "Spine", "Chest"])
c_ = len(sf[0]); top_ = tree((BODY["P"].tolist(), BODY["F"][BODY["WEAR"] == 1].tolist()), ([tuple(q + V((0, -.0015, 0))) for r in sf for q in r], [(i * c_ + k, i * c_ + k + 1, i * c_ + k + c_ + 1, i * c_ + k + c_) for i in range(len(sf) - 1) for k in range(c_ - 1)]))
g = []
for i in range(41):
    t = i / 40; cx, cz = -.098 + .205 * t, 1.565 - .345 * t; row = []
    for k in (-1, 0, 1):
        o = V((cx + k * .0155 * .86, -1, cz + k * .0155 * .51)); h = top_.ray_cast(o, V((0, 1, 0))); row.append((h[0] if h[0] is not None else V((o.x, -.05, o.z))) + V((0, -.006, 0)))
    g.append(row)
for _ in range(3): g = [g[0]] + [[(g[i - 1][k] + g[i][k] * 2 + g[i + 1][k]) / 4 for k in range(3)] for i in range(1, 40)] + [g[40]]
m.sheet("strap", g, .007, ["Spine", "Chest"], power=4)
q = buckle = g[15][1]; m.prim("box", "silver", q + V((0, -.006, 0)), (.042, .009, .034), ["Spine", "Chest"], rot=(0, 59, 0), bevel=.003); m.prim("box", "strap", q + V((0, -.009, 0)), (.027, .008, .021), ["Spine", "Chest"], rot=(0, 59, 0), bevel=.002)
# ---- striped webbing with steel loops
for s, sg in (("L", 1), ("R", -1)):
    f = lambda q: V((q.x * sg, q.y, q.z)); g = []
    for i in range(27):
        t = i / 26; c = STRAP[0].lerp(STRAP[1], t) + V((.010 * math.sin(math.pi * t), .006 * math.sin(5 * t), 0)); g.append([f(c + V((k * .023 * .80, k * .023 * .60, 0))) for k in (-1, -.5, 0, .5, 1)])
    m.sheet("web", g, .007, [f"Strap{i}.{s}" for i in (1, 2, 3)], power=4); L_ = (STRAP[1] - STRAP[0]).length
    last = m.parts[-1]; m.parts[-1] = last[:6] + ([((k + 1) / 2, i / 26 * L_) for i in range(27) for k in (-1, -.5, 0, .5, 1)] * 2,) + last[7:]
    m.ring("silver", f(STRAP[1] + V((0, 0, -.014))), .026, (.0040, .0048), f"Strap3.{s}", axis=f(V((.60, -.80, 0))), sides=22, wall=8, p=2.6); m.prim("box", "dsteel", f(STRAP[0]), (.050, .014, .032), "Hips", bevel=.005, rot=(0, 0, sg * 37))
# ---- two small belts on the hem of the jacket: a sewn tab with a ring, the belt with its buckle, holes and a steel tip
for s, (a, b) in BELT.items():
    d = (b - a).normalized(); n = V((a.x * .75, -.14, 0)).normalized(); n = (n - d * n.dot(d)).normalized(); w = d.cross(n).normalized(); L_ = (b - a).length; HW = .0125; hem = ["Hips", "Spine"]; two = ["Belt1." + s, "Belt2." + s]
    p = lambda l, x=0, o=0: a + d * l + w * x + n * o
    m.sheet("leather", [[p(l, k * HW, o) for k in (-1, 0, 1)] for l, o in ((-.058, -.016), (-.040, -.010), (-.022, -.004), (-.006, .001))], .005, hem, power=3)
    m.prim("cyl", "silver", p(-.040, 0, -.006), (.009, .009, .005), hem, axis=n, seg=12); m.ring("silver", p(.004, 0, .003), .0135, (.0022, .0026), "Belt1." + s, axis=n, sides=20, wall=8)
    rows = [(l, HW if l < L_ - .020 else HW * max(.25, (L_ - l) / .020)) for l in np.linspace(.008, L_, 17)]
    m.sheet("leather", [[p(l, k * h, .003 + .003 * math.sin(l / L_ * math.pi)) for k in (-1, -.5, 0, .5, 1)] for l, h in rows], .0045, two, power=4)
    c = L_ * .34; bk = [p(c + y, x, .0095) for x, y in ((-.0175, -.013), (.0175, -.013), (.0175, .013), (-.0175, .013), (-.0175, -.013))]
    for k in range(4): m.tube("silver", [bk[k].lerp(bk[k + 1], -.04), bk[k].lerp(bk[k + 1], 1.04)], [(.0024, .0028)] * 2, two, sides=8)
    m.tube("silver", [p(c - .012, 0, .0095), p(c + .015, 0, .0125)], [(.0017, .0017)] * 2, two, sides=8)
    for k in range(3): m.prim("cyl", "phoned", p(c + .034 + .022 * k, 0, .0085), (.0052, .0052, .003), two, axis=n, seg=10)
    m.sheet("silver", [[p(l, k * h * 1.06, .0045) for k in (-1, 0, 1)] for l, h in ((L_ - .026, HW), (L_ - .018, HW * .96), (L_ - .006, HW * .5), (L_ + .001, HW * .2))], .007, two, power=4)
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
def follow_body(ob, mat, stiff=None):
    """These parts lie on the body: they bend exactly like the skin below them. stiff = a small hard piece around this point moves as one."""
    k = [q.name for q in ob.data.materials].index(mat); ids = sorted({v for q in ob.data.polygons if q.material_index == k for v in q.vertices if stiff is None or (ob.data.vertices[v].co - stiff).length < .035}); names = [str(n) for n in BODY["names"]]; on = tree((BODY["P"].tolist(), BODY["F"][BODY["WEAR"] == 1].tolist())); fb = BODY["F"][BODY["WEAR"] == 1]
    for vg in ob.vertex_groups: vg.remove(ids)
    for v in ids:
        h = on.find_nearest(stiff or ob.data.vertices[v].co); f = fb[h[2]]; d = np.linalg.norm(BODY["P"][f] - np.array(h[0]), axis=1) + 1e-6; w = (BODY["W"][f] * (1 / d)[:, None]).sum(0) / (1 / d).sum()
        for n, x in zip(names, w / w.sum()):
            if x > .004: (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([v], float(x), "REPLACE")
follow_body(gear, "shirt"); follow_body(gear, "strap"); follow_body(gear, "silver", buckle)
paint.cavity(gear)

# ================================================================ the Tripo body: its own picture, cleaned up
PIC = {k: bpy.data.images.load(p) for k, p in zip(("base", "mr", "normal"), (os.path.join(WORK, "tex", os.path.basename(str(q))) for q in BODY["tex"]))}
for k in ("mr", "normal"): PIC[k].colorspace_settings.name = "Non-Color"
def picture(nt, k):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = PIC[k]; u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = "pic"; nt.links.new(u.outputs[0], n.inputs[0]); return n.outputs[0]
TONES = [("07080B", "1B1D24", "5C616E"), ("050507", "14151A", "3E414D"), ("2B243A", "6B5E80", "A89ABC"), ("151316", "3A3439", "7D757A"), ("16161B", "3C3E47", "80838F"), ("070B1A", "233F86", "86A3DC")]
PURPLE = ("150A22", "64359A", "BE98E6")                                                   # two small strands in the blue hair
STRANDS = [(34, 8.5, 1.800, 1.955), (-72, 7.0, 1.760, 1.880)]                             # direction seen from above (0 = forehead, + = his left), half width in degrees, lowest and highest point
#      # shadow, cloth, light: jacket, tank top, trousers, belt, boots, hair
def pic_color(nt, kind, glow=False):
    """The picture gives light, folds and drawn details; every garment brings its own calm colour (WEAR). Skin, steel and the red patches stay."""
    g = paint.G(nt); c = picture(nt, "base")
    def ramp(v):
        at = lambda n: g.new("Attribute", attribute_name=n).outputs[0]
        return g.mix(g.m("MULTIPLY", v, 2, clamp=True), at("tone0"), g.mix(g.m("MULTIPLY_ADD", v, 2, -1, clamp=True), at("tone1"), at("tone2")))
    bw = g.new("RGBToBW"); g.link(c, bw.inputs[0]); lum = g.m("POWER", bw.outputs[0], .4545)
    if kind == 1: return ramp(g.m("MULTIPLY_ADD", g.m("MINIMUM", lum, .22), 3.4, -.16, clamp=True))                   # new sides of sleeves and jacket: the same cloth without patches
    if kind == 0:
        fac = lambda n: g.new("Attribute", attribute_name=n).outputs["Fac"]; AND = g.mul; NOT = lambda q: g.sub(1, q); OR = lambda *q: q[0] if len(q) == 1 else g.m("MAXIMUM", q[0], OR(*q[1:]))
        sep = g.new("SeparateColor"); g.link(c, sep.inputs[0]); r_, g_, b_ = (g.m("POWER", sep.outputs[i], .4545) for i in range(3)); red = g.step(g.sub(r_, g_), .15, .05); pale = g.step(lum, .45, .08)
        v = g.m("MULTIPLY_ADD", lum, 4.0, -.26, clamp=True); tone = ramp(v)
        both = [g.mix(g.m("MULTIPLY", v, 2, clamp=True), rgb(t[0]), g.mix(g.m("MULTIPLY_ADD", v, 2, -1, clamp=True), rgb(t[1]), rgb(t[2]))) for t in TONES[:2]]; tone = g.mix(fac("edge"), tone, g.mix(g.step(fac("shirt"), .5, .06), *both))
        legs = g.mix(g.m("MULTIPLY", v, 2, clamp=True), rgb(TONES[2][0]), g.mix(g.m("MULTIPLY_ADD", v, 2, -1, clamp=True), rgb(TONES[2][1]), rgb(TONES[2][2]))); tone = g.mix(fac("side"), tone, g.mix(g.step(fac("hem"), 0, .0012), legs, both[0]))
        xyz = g.new("SeparateXYZ"); g.link(g.new("Attribute", attribute_name="rest").outputs["Vector"], xyz.inputs[0]); X_, Y_, Z_ = xyz.outputs                                                        # netting over the front of the left thigh
        tri = lambda q: g.m("ABSOLUTE", g.sub(g.m("FRACT", g.mul(q, 1 / .030)), .5)); lines = g.m("MAXIMUM", g.step(tri(g.add(X_, g.mul(Z_, .8))), .40, .05), g.step(tri(g.sub(X_, g.mul(Z_, .8))), .40, .05))
        area = g.mul(g.mul(g.step(X_, .055, .004), g.sub(1, g.step(Y_, -.035, .01))), g.mul(g.step(Z_, .84, .004), g.sub(1, g.step(Z_, 1.055, .004))))
        tone = g.mix(g.mul(area, g.sub(1, g.mul(lines, .85))), tone, g.mix(.55, tone, rgb("6E6474")))
        turn = g.m("ADD", g.mul(g.m("ARCTAN2", g.add(X_, .020), g.sub(.055, Y_)), 180 / math.pi), g.add(g.mul(g.m("SINE", g.mul(Z_, 38)), 4.0), g.mul(g.sub(lum, .15), 14)))      # the edges follow the drawn strands
        purple = OR(*(AND(g.sub(1, g.step(g.m("ABSOLUTE", g.sub(turn, a)), w, 1.2)), AND(g.step(Z_, z0, .010), g.sub(1, g.step(Z_, z1, .012)))) for a, w, z0, z1 in STRANDS))
        tone = g.mix(AND(fac("head"), purple), tone, g.mix(g.m("MULTIPLY", v, 2, clamp=True), rgb(PURPLE[0]), g.mix(g.m("MULTIPLY_ADD", v, 2, -1, clamp=True), rgb(PURPLE[1]), rgb(PURPLE[2]))))
        # skin: face, neck, belly and shoulders. Yellowish bright bits are hair tips, grey ones metal.
        head, inner = fac("head"), fac("inner"); ax = g.m("ABSOLUTE", X_); was = neck_open(g); column = AND(AND(head, NOT(g.step(Z_, 1.752, .008))), NOT(g.step(Y_, .078, .01)))
        top = g.step(g.sub(Z_, g.m("MULTIPLY_ADD", Y_, .10, 1.6990)), 0, .0015); hole = AND(AND(NOT(head), g.step(g.sub(Z_, 1.50), 0, .004)), AND(g.step(ax, .100, .004), AND(NOT(red), g.step(g.sub(g.add(r_, g_), g.mul(b_, 2)), -.045, .012)))); cover = AND(OR(was, column), NOT(top)); open_ = AND(was, top); column = AND(column, top)      # the tank top now covers what the picture left open, up to its collar
        rosy = AND(AND(pale, NOT(red)), g.step(g.sub(b_, g_), -.004, .012)); own = AND(AND(rosy, g.m("MAXIMUM", head, g.step(g.sub(r_, g_), .026, .010))), NOT(cover)); bare = OR(open_, column)
        sl = g.m("MULTIPLY_ADD", lum, 2.5, -1.02, clamp=True); white = g.mix(sl, rgb(SKIN[0]), rgb(SKIN[2]))
        bone = lambda x0, z0, x1, z1, w: g.m("EXPONENT", g.mul(g.m("POWER", g.m("DIVIDE", g.sub(Z_, g.m("MULTIPLY_ADD", g.sub(ax, x0), (z1 - z0) / (x1 - x0), z0)), w), 2), -1))                       # collarbones and the hollow between them
        span = AND(g.step(ax, .010, .010), NOT(g.step(ax, .072, .02))); shade = g.m("MULTIPLY", AND(span, bone(.012, 1.6395, .072, 1.6560, .0055)), .55); lift = g.m("MULTIPLY", AND(span, bone(.012, 1.6500, .072, 1.6665, .0060)), 1.0)
        pit = g.m("EXPONENT", g.mul(g.add(g.m("POWER", g.m("DIVIDE", X_, .011), 2), g.m("POWER", g.m("DIVIDE", g.sub(Z_, 1.6530), .012), 2)), -1)); mid = g.mul(g.m("EXPONENT", g.mul(g.m("POWER", g.m("DIVIDE", X_, .007), 2), -1)), .30)
        chest = g.mix(g.m("MAXIMUM", g.m("MAXIMUM", shade, g.mul(pit, .5)), mid), rgb(SKIN[1]), rgb(SKIN[0])); chest = g.mix(g.mul(lift, .8), chest, rgb(SKIN[2])); chest = g.mix(g.mul(g.step(Z_, 1.700, .03), .35), chest, rgb(SKIN[0]))
        keep = AND(AND(OR(red, pale), NOT(AND(head, NOT(OR(red, rosy))))), NOT(hole)); own = AND(own, NOT(hole)); tone = g.mix(hole, tone, g.mix(lum, rgb("0B0C10"), rgb("23252D")))
        out = g.mix(keep, tone, c); out = g.mix(own, out, white); out = g.mix(bare, out, g.mix(AND(column, NOT(open_)), chest, g.mix(.5, white, rgb(SKIN[1]))))
        under = AND(NOT(head), AND(g.step(g.sub(Z_, 1.10), 0, .004), NOT(g.step(Z_, SHIRT_WAS + .02, .002)))); near_end = AND(under, g.m("MULTIPLY_ADD", Z_, 1 / .014, -(SHIRT_END - .013) / .014, clamp=True))
        out = g.mix(AND(own, g.mul(near_end, .45)), out, rgb(SKIN[0])); out = g.mix(AND(own, AND(under, g.step(Z_, SHIRT_END + .003, .001))), out, rgb("0A0B0E"))      # a soft shadow below the edge of the cloth, black behind it
        cloth = g.mix(g.m("MAXIMUM", shade, g.mul(pit, .6)), rgb("0A0B0E"), rgb(TONES[1][0])); cloth = g.mix(g.mul(lift, .35), cloth, rgb("23252D")); out = g.mix(cover, out, cloth)
        return g.mix(g.mul(OR(own, bare), SKIN_GLOW), rgb("000000"), out) if glow else out
    if kind == 2: return g.mix(g.new("TexNoise").outputs[0], rgb("1B1E2A"), rgb("2A2E3E"))                         # where a hand was in the pocket
SHIRT_DULL = .96                                                                         # roughness of the tank top
SKIN_GLOW = .16                                                                          # the pale skin stays light on the side away from the sun
def neck_open(g):                                                                         # where the picture shows skin between the edges of the jacket
    xyz = g.new("SeparateXYZ"); g.link(g.new("Attribute", attribute_name="rest").outputs["Vector"], xyz.inputs[0]); line = g.m("MULTIPLY_ADD", g.m("POWER", g.m("DIVIDE", g.m("ABSOLUTE", xyz.outputs[0]), .072), 2.5), .125, 1.566)
    return g.mul(g.new("Attribute", attribute_name="inner").outputs["Fac"], g.step(g.sub(xyz.outputs[2], line), 0, .0015))
def pic_part(nt, i):                                                                      # 1 roughness, 2 metal; bare skin is neither polished nor metal, the cloth over it as dull as the rest of the tank top
    g = paint.G(nt); s = g.new("SeparateColor"); g.link(picture(nt, "mr"), s.inputs[0]); o = neck_open(g); xyz = g.new("SeparateXYZ"); g.link(g.new("Attribute", attribute_name="rest").outputs["Vector"], xyz.inputs[0])
    skin = g.step(g.sub(xyz.outputs[2], g.m("MULTIPLY_ADD", xyz.outputs[1], .10, 1.6990)), 0, .0015); return g.add(g.mul(s.outputs[i], g.sub(1, o)), g.mul(o, g.m("MULTIPLY_ADD", skin, .62 - SHIRT_DULL, SHIRT_DULL) if i == 1 else 0))
def pic_normal(nt): n = nt.nodes.new("ShaderNodeNormalMap"); n.uv_map = "pic"; nt.links.new(picture(nt, "normal"), n.inputs[1]); return n.outputs[0]
me = bpy.data.meshes.new("Armorer"); me.from_pydata(BODY["P"].tolist(), [], BODY["F"].tolist()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
me.uv_layers.new(name="UVMap"); me.uv_layers.new(name="pic").data.foreach_set("uv", BODY["UV"].astype(np.float32).ravel()); KIND = np.where(BODY["KIND"] == 3, 2, BODY["KIND"])
for k in range(3):
    mt = bpy.data.materials.new("pic%d" % k); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes["Principled BSDF"]; me.materials.append(mt)
    nt.links.new(pic_color(nt, k), bs.inputs["Base Color"]); nt.links.new(pic_part(nt, 1), bs.inputs["Roughness"]); nt.links.new(pic_part(nt, 2), bs.inputs["Metallic"]); nt.links.new(pic_normal(nt), bs.inputs["Normal"])
ct = BODY["P"][BODY["F"]].mean(1); lo = [1.54, 1.56, 1.60, 1.63, 1.655, 1.675, 1.69, 1.70]                             # the shirt between the jacket edges, up to the choker
inner = (BODY["REG"] == 0) & (BODY["KIND"] == 0) & (ct[:, 2] > 1.545) & (ct[:, 2] < 1.752) & np.where(ct[:, 2] < 1.695, (ct[:, 0] > np.interp(ct[:, 2], lo, [-.100, -.101, -.103, -.098, -.093, -.078, -.068, -.064])) & (ct[:, 0] < np.interp(ct[:, 2], lo, [.066, .070, .078, .087, .091, .085, .072, .064])) & (ct[:, 1] < np.interp(ct[:, 2], lo, [-.045, -.040, -.022, .008, .040, .064, .080, .085])), np.hypot(ct[:, 0] / .066, (ct[:, 1] - .045) / .068) < 1.15)
WEAR = np.where(inner & (BODY["WEAR"] == 0), 1, BODY["WEAR"])
def tidy_edge(w, k, rounds=8):
    """A clean line between the shirt and the jacket: every triangle takes the side most of its neighbours are on."""
    f = BODY["F"]; q = (w == k).astype(float); free = np.isin(w, (0, 1)) & (BODY["REG"] == 0) & (ct[:, 2] > 1.25)
    for _ in range(rounds): v = np.zeros(len(BODY["P"])); c = v.copy(); np.add.at(v, f.ravel(), np.repeat(q, 3)); np.add.at(c, f.ravel(), 1); q = np.where(free, (v / np.maximum(c, 1))[f].mean(1), q)
    return np.where(free, np.where(q > .5, k, 0), w)
hem = np.interp(np.abs(np.degrees(np.arctan2(ct[:, 0], -(ct[:, 1] - .02)))), [0, 50, 66, 88, 104, 120, 180], [1.180, 1.178, 1.188, 1.206, 1.204, 1.186, 1.186])       # the jacket ends here, all around
side = (BODY["REG"] == 0) & np.isin(WEAR, (0, 2)) & (ct[:, 2] > 1.14) & (ct[:, 2] < 1.27); WEAR = np.where(side, np.where(ct[:, 2] > hem, 0, 2), WEAR)
hv_ = BODY["P"][:, 2] - np.interp(np.abs(np.degrees(np.arctan2(BODY["P"][:, 0], -(BODY["P"][:, 1] - .02)))), [0, 50, 66, 88, 104, 120, 180], [1.180, 1.178, 1.188, 1.206, 1.204, 1.186, 1.186])
WEAR = tidy_edge(WEAR, 1); near = (BODY["REG"] == 0) & np.isin(WEAR, (0, 1)) & (ct[:, 2] > 1.25); sv = np.zeros(len(BODY["P"])); sc = sv.copy(); np.add.at(sv, BODY["F"].ravel(), np.repeat((WEAR == 1).astype(float), 3)); np.add.at(sc, BODY["F"].ravel(), 1); sv /= np.maximum(sc, 1)
for _ in range(3): a_ = sv[BODY["F"]].mean(1); sv = np.zeros(len(sv)); np.add.at(sv, BODY["F"].ravel(), np.repeat(a_, 3)); sv /= np.maximum(sc, 1)
me.attributes.new("shirt", "FLOAT", "POINT").data.foreach_set("value", sv.astype(np.float32)); me.attributes.new("edge", "FLOAT", "FACE").data.foreach_set("value", near.astype(np.float32)); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", BODY["P"].astype(np.float32).ravel())
me.attributes.new("hem", "FLOAT", "POINT").data.foreach_set("value", hv_.astype(np.float32))
for n, q in (("head", WEAR == 5), ("inner", inner), ("side", side)): me.attributes.new(n, "FLOAT", "FACE").data.foreach_set("value", q.astype(np.float32))
for k in range(3): me.attributes.new("tone%d" % k, "FLOAT_COLOR", "FACE").data.foreach_set("color", np.array([rgb(t[k]) for t in TONES], np.float32)[WEAR].ravel())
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
    up = B["UpperArm.L"][0].z - OLD["UpperArm.L"][0].z; ankle = B["Shin.L"][1].z - .10; leg = B["Thigh.L"][0].z / OLD["Thigh.L"][0].z; back = B["Shin.L"][1].y - .02
    def solve(self, p):
        p = dict(p)
        for s in "LR":
            x, y, z = p["hand." + s]; p["hand." + s] = (x, y, z + self.up); x, y, z = p["foot." + s]; p["foot." + s] = (x, y * self.leg + B["Shin." + s][1].y - .02, z + self.ankle)
        x, y, z = p["hips"]; p["hips"] = (x, y, z * self.leg)
        D = super().solve(p)
        for s in "LR":                                                                       # the weapon turns in the fingers, the hand stays: (over the side, around the barrel) in degrees
            a = p.get("twirl." + s, (0, 0)); h, t = B["Hand." + s][0], B["Hand." + s][1]; k = B["Socket." + s][0]
            if a[0] or a[1]:
                d = (t - h).normalized(); side = d.cross(V((0, -1, 0))).normalized()
                D["Socket." + s] = D["Hand." + s] @ Matrix.Translation(k) @ Matrix.Rotation(math.radians(a[0]), 4, side) @ Matrix.Rotation(math.radians(a[1]), 4, d) @ Matrix.Translation(-k)
        return D
    def clip(self, name, length, pose, **k):
        self.poses = {**getattr(self, "poses", {}), name: pose}; return super().clip(name, length, pose, **k)
READY = {  # tall and side-on, left shoulder towards the enemy, weight on the right leg, eyes over the collar: right gun low beside the hip, left one held loosely in front
    "hips": (-.040, .030, -.034), "hips_r": (1, 4, -28), "spine": (-1, -3, 6), "chest": (-1, -3, 4), "neck": (1, 0, 9), "head": (2, 2, 12),
    "hand.R": (-.365, -.045, 1.085), "elbow.R": (-1, .75, .1), "aim.R": (.16, -.82, -.52), "top.R": (-.12, -.45, .88),
    "hand.L": (.250, -.350, 1.225), "elbow.L": (1, .35, -.25), "aim.L": (-.22, -.90, .12), "top.L": (.10, -.2, 1),
    "clav.L": (0, -3, -5), "clav.R": (0, 4, 6),
    "foot.L": (.115, -.150, .10), "foot_r.L": (0, 0, 10), "foot.R": (-.115, .110, .10), "foot_r.R": (0, 0, -50), "knee.R": (-.70, -.85, 0), "knee.L": (.22, -1, 0),
}
BASE.update(READY)
AIM_R = {"hand.R": (-.09, -.50, 1.435), "aim.R": (.01, -1, .015), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "fix.R": (1, 0, 0),
         "hips": (.01, -.03, -.05), "hips_r": (3, 0, 24), "spine": (1, 0, 8), "chest": (0, 0, 10), "neck": (0, 0, -18), "head": (0, 3, -20)}
AIM_L = {"hand.L": (.13, -.48, 1.40), "aim.L": (-.02, -1, .01), "top.L": (0, 0, 1), "elbow.L": (1, .25, -.75), "fix.L": (1, 0, 0)}
A = Fitted(arm, B, [dict(parent="Hips", bones=[f"Strap{i}.{s}" for i in (1, 2, 3)], stiff=30, damp=7.5, gravity=15, wind=.45, follow=("Thigh." + s, .25)) for s in "LR"]
            + [dict(parent="Hips", bones=["Belt1." + s, "Belt2." + s], stiff=14, damp=5.5, gravity=17, wind=.25, follow=("Thigh." + s, .12), collide=(("Thigh." + s, .117),), reach=1.2, probe=(1.0,)) for s in "LR"])
up = lambda *ds: {k: v for d in ds for k, v in d.items()}
if MODE == "look": _clip = A.clip; A.clip = lambda n, *q, **k: _clip(n, *q, **k) if n == "Idle" else None          # the still pictures need one clip only
print("STAGE model %.1fs" % (time.time() - T0))

# Movement comes from recordings of real people (mocap/): how the weight shifts and the head looks around while standing, and the whole walk.
MOCAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mocap"); sys.path.insert(0, MOCAP)
import retarget
STEPS, REST = retarget.Walk(os.path.join(MOCAP, "walk.json"), B, stride=.80), retarget.Rest(os.path.join(MOCAP, "stand.json"), Fitted.leg)

def alive(p, f, start=0.0, side=1, calm=1.0, look=1.0):
    """Lets a still pose live: recorded shifts of weight and glances, breathing on top. start: where in the recording it begins (0..1); side -1: mirrored."""
    n = REST.n; f = f + start * n; h, pel, che, hd = REST.at(f, side); a = 2 * math.pi * 2 * f / n; q = lambda k, *d: p.__setitem__(k, tuple(x + y for x, y in zip(p[k], d)))       # two breaths in one loop
    q("hips", h[0] * .9 * calm, h[1] * .9 * calm, min(0.0, h[2]) * .5 - .003 + .003 * math.sin(a)); q("hips_r", *(pel * .8 * calm))
    d = che * (.45, .55, .32) * calm - pel * .8 * calm; q("spine", *(d * .5)); q("chest", *(d * .5 + np.array((-1.5 * math.sin(a - .3), 0, 0))))
    e = hd * (.35, .25, .20) * look - che * (.45, .55, .32) * calm; q("neck", *(e * .4 + np.array((.6 * math.sin(a - .7), 0, 0)))); q("head", *(e * .6 + np.array((.7 * math.sin(a - 1.0), 0, 0))))
    for s, sg, lag in (("L", 1, .5), ("R", -1, .8)): q("clav." + s, 0, -sg * .9 * math.sin(a - .4), 0); q("hand." + s, sg * .003 * math.sin(a - lag), 0, .007 * math.sin(a - lag)); q("aim." + s, .02 * math.sin(a / 2 - lag), .022 * math.sin(a - lag - .4), 0)
    return p
A.clip("Idle", REST.n, lambda f: alive(dict(BASE), f, calm=.7, look=.5), loop=True)                                 # ready

# Nobody around: an own way to stand for every weapon in the right hand, always with a long, straight back.
STAND = {**BASE, "hips": (-.045, .015, -.012), "hips_r": (0, 4, -26), "spine": (-1, -4, 5), "chest": (-1, -2, 5), "neck": (1, 0, 8), "head": (2, -2, 11), "clav.L": (0, 2, -3), "clav.R": (0, -2, 3),
    "hand.L": (.340, -.060, 1.000), "elbow.L": (1, .8, 0), "aim.L": (.12, -.55, -.85), "top.L": (.15, -.85, .5),
    "foot.L": (.135, -.120, .10), "foot_r.L": (0, 0, 14), "foot.R": (-.105, .050, .10), "foot_r.R": (0, 0, -38), "knee.R": (-.45, -1, 0), "knee.L": (.28, -1, 0)}
STANCES = {
    "Longsight": {"hand.R": (-.300, -.200, 1.120), "elbow.R": (-1, .7, -.3), "aim.R": (-.10, .10, 1), "top.R": (-.2, -1, .1)},                              # the rifle upright against the shoulder
    "Leech": {"hips_r": (0, -4, 18), "spine": (-1, 4, -4), "chest": (0, 3, -4), "neck": (1, 0, -6), "head": (1, 5, -8), "hips": (.040, .010, -.012),    # weight on the left leg, the blade raised beside the chest
        "hand.R": (-.300, -.300, 1.330), "elbow.R": (-1, .3, -.8), "aim.R": (.10, -.55, .85), "top.R": (.1, .85, .5),
        "foot.R": (-.150, -.130, .10), "foot_r.R": (0, 0, -20), "foot.L": (.095, .040, .10), "foot_r.L": (0, 0, 26)},
    "Anchor": {"hips": (0, .010, -.030), "hips_r": (0, 0, -8), "spine": (-1, -4, 2), "chest": (-1, -4, 2), "neck": (2, 0, 2), "head": (3, 2, 3),            # feet apart, the heavy cannon hangs down, the back holds against it
        "hand.R": (-.355, -.060, 1.000), "elbow.R": (-1, .8, 0), "aim.R": (.02, -.45, -.9), "top.R": (0, -.9, .45),
        "hand.L": (.290, -.040, 1.120), "elbow.L": (1, .35, .1), "aim.L": (.25, .50, -.85), "top.L": (.3, .7, .5),
        "foot.L": (.200, -.060, .10), "foot_r.L": (0, 0, 20), "foot.R": (-.200, .030, .10), "foot_r.R": (0, 0, -26)},
    "Cinder": {"hips": (-.030, .020, -.035), "hips_r": (0, 3, -34), "spine": (-1, -3, 8), "chest": (-1, -2, 8), "neck": (1, 0, 10), "head": (0, -4, 12),    # wide and side-on, the burner lies over the shoulder
        "hand.R": (-.235, -.250, 1.400), "elbow.R": (-1, -.1, -.9), "aim.R": (-.22, .85, .50), "top.R": (0, -.5, .85),
        "foot.L": (.190, -.170, .10), "foot_r.L": (0, 0, 10), "foot.R": (-.165, .090, .10), "foot_r.R": (0, 0, -48)},
    "Halo": {"hips": (-.020, .005, -.006), "hips_r": (0, 2, 10), "spine": (-1, -2, -2), "chest": (-1, -2, -2), "neck": (1, 0, -3), "head": (4, 2, -6),      # feet close together, the disc floats on the raised hand
        "hand.R": (-.330, -.330, 1.360), "elbow.R": (-1, .4, -.8), "aim.R": (-.15, -.95, .25), "top.R": (0, .25, 1),
        "foot.L": (.075, -.060, .10), "foot_r.L": (0, 0, 12), "foot.R": (-.080, .030, .10), "foot_r.R": (0, 0, -16)},
}
STANCE_AT = {"Longsight": (0, 1, 1), "Leech": (.35, -1, 1.1), "Anchor": (.6, 1, .8), "Cinder": (.2, -1, 1), "Halo": (.8, 1, 1.15)}                # start in the recording, mirrored, how much
def stand(weapon):                                                                   # every weapon at another moment of the recording, so no two look alike
    start, side, calm = STANCE_AT[weapon]
    def pose(f):
        p = alive({**STAND, **STANCES[weapon]}, f, start, side, calm)
        if weapon == "Halo": x, y, z = p["hand.R"]; p["hand.R"] = (x, y, z + .014 * math.sin(2 * math.pi * 3 * f / REST.n))
        return p
    return REST.n, pose
for w_ in STANCES: A.clip("Stand" + w_, *stand(w_), loop=True)

# After a while of standing: small things people do while they wait. Three for every weapon, all of them begin and end in its stance.
def glance(side, off):                                                                # weight to the other leg, a look over the shoulder, then down at the weapon in the left hand
    t = lambda x, y, z: (x, y * side, z * side)
    return 112, [(16, {"hips": (.034 * side, .012, -.014), "hips_r": t(0, -4, -6), "spine": t(-1, 4, 7), "chest": t(-2, 3, 9), "neck": t(0, 0, 16), "head": t(-2, -3, 26)}, "io"),
        (40, {"hips": (.036 * side, .012, -.014), "hips_r": t(0, -4, -8), "spine": t(-1, 4, 8), "chest": t(-2, 3, 10), "neck": t(-2, 0, 18), "head": t(-4, -4, 30)}, "io"),
        (60, {"spine": (0, 0, 4), "chest": (2, 0, 4), "neck": (7, 0, 8), "head": (10, 4, 14), "hand.L": (.235, -.350, 1.165), "elbow.L": (1, .5, -.4), **off[0]}, "io"),
        (84, {"spine": (0, 0, 4), "chest": (2, 0, 4), "neck": (7, 0, 9), "head": (11, 6, 15), "hand.L": (.225, -.360, 1.185), "elbow.L": (1, .5, -.4), **off[1]}, "io")], None
OFF = ({"aim.L": (-.25, -.90, .25), "top.L": (.25, .2, 1)}, {"aim.L": (-.40, -.75, .50), "top.L": (-.55, .1, .8)})
def turns(a, b, deg, k=0):                                                            # the weapon goes round between two frames; k = 0 over the side, 1 around the barrel
    def f(p, x): u = min(1, max(0, (x - a) / (b - a))); v = deg * u * u * (3 - 2 * u); p["twirl.R"] = (0, v) if k else (v, 0)
    return f
WAIT = {
    "Longsight": [
        (108, [(12, {"hand.R": (-.215, -.330, 1.270), "aim.R": (-.05, -.35, .95), "top.R": (-.9, -.35, 0), "head": (4, 0, 2)}, "io"),                              # takes aim, follows something, lowers the rifle again
            (26, {"hand.R": (-.110, -.465, 1.425), "aim.R": (.01, -1, .02), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "hips_r": (2, 2, -10), "spine": (1, -1, 4), "chest": (1, 0, 4), "neck": (0, 0, -8), "head": (1, 7, -14)}, "io"),
            (46, {"hand.R": (-.110, -.465, 1.430), "aim.R": (.01, -1, .03), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "hips_r": (2, 2, -4), "spine": (1, -1, 10), "chest": (1, 0, 11), "neck": (0, 0, -8), "head": (1, 7, -14)}, "io"),
            (72, {"hand.R": (-.110, -.465, 1.420), "aim.R": (.01, -1, .01), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "hips_r": (2, 2, -14), "spine": (1, -1, -4), "chest": (1, 0, -6), "neck": (0, 0, -8), "head": (1, 7, -14)}, "io"),
            (88, {"hand.R": (-.225, -.330, 1.260), "aim.R": (-.05, -.40, .92), "top.R": (-.9, -.35, 0), "head": (6, 0, 6)}, "io")], None),
        (116, [(12, {"hand.R": (-.260, -.310, 1.260), "aim.R": (-.15, .05, 1), "chest": (-3, -2, 0)}, "io"),                                                       # lays the rifle over the shoulder, weight on the other leg
            (24, {"hand.R": (-.235, -.265, 1.265), "aim.R": (-.18, .84, .52), "top.R": (0, -.52, .84), "elbow.R": (-.5, .15, -1), "hips": (.034, .012, -.014), "hips_r": (0, -4, -8), "spine": (-1, 4, 2), "chest": (-2, 3, 2), "neck": (0, 0, 10), "head": (0, 0, 16)}, "io"),
            (56, {"hand.R": (-.235, -.265, 1.258), "aim.R": (-.18, .86, .50), "top.R": (0, -.50, .86), "elbow.R": (-.5, .15, -1), "hips": (.038, .012, -.015), "hips_r": (0, -4, -10), "spine": (-1, 4, 3), "chest": (-2, 3, 4), "neck": (-3, 0, 16), "head": (-5, -4, 26)}, "io"),
            (84, {"hand.R": (-.235, -.265, 1.262), "aim.R": (-.18, .84, .52), "top.R": (0, -.52, .84), "elbow.R": (-.5, .15, -1), "hips": (.034, .012, -.014), "hips_r": (0, -4, -12), "spine": (-1, 4, 0), "chest": (-2, 3, -4), "neck": (0, 0, -4), "head": (0, 0, -8)}, "io"),
            (100, {"hand.R": (-.280, -.280, 1.220), "aim.R": (-.12, .10, 1)}, "io")], None), glance(1, OFF)],
    "Leech": [
        (76, [(10, {"hand.R": (-.300, -.375, 1.235), "aim.R": (.05, -.95, .30), "top.R": (0, .30, .95), "neck": (4, 0, -10), "head": (8, 0, -14)}, "io"),           # twirls the blade around the finger, twice
            (24, {"hand.R": (-.290, -.390, 1.270), "aim.R": (.05, -.95, .30), "top.R": (0, .30, .95), "neck": (4, 0, -10), "head": (8, 0, -14)}, "io"),
            (38, {"hand.R": (-.300, -.375, 1.235), "aim.R": (.05, -.95, .30), "top.R": (0, .30, .95), "neck": (4, 0, -10), "head": (8, 0, -14)}, "io"),
            (52, {"hand.R": (-.290, -.310, 1.420), "aim.R": (.10, -.35, .95), "top.R": (.1, .95, .35), "neck": (0, 0, -4), "head": (-2, 6, -4)}, "io")], turns(8, 42, 720)),
        (100, [(20, {"hand.R": (-.120, -.400, 1.420), "elbow.R": (-1, .2, -.9), "aim.R": (.70, -.40, .60), "top.R": (.30, .85, .20), "chest": (1, 0, 2), "neck": (3, 0, -4), "head": (7, -4, -6)}, "io"),   # looks along the edge
            (44, {"hand.R": (-.130, -.390, 1.440), "elbow.R": (-1, .2, -.9), "aim.R": (.35, -.25, .90), "top.R": (.70, .60, .10), "chest": (1, 0, 0), "neck": (2, 0, -4), "head": (4, 5, -8)}, "io"),
            (68, {"hand.R": (-.130, -.410, 1.400), "elbow.R": (-1, .2, -.9), "aim.R": (.85, -.45, .25), "top.R": (.10, .60, .80), "chest": (2, 0, 3), "neck": (4, 0, -4), "head": (9, -3, -4)}, "io")], None), glance(-1, OFF)],
    "Anchor": [
        (122, [(10, {"hips": (-.010, .020, -.075), "chest": (6, -2, 0), "spine": (3, -3, 1), "head": (6, 0, 0), "hand.R": (-.350, -.100, .990)}, "io"),              # heaves the cannon onto the shoulder and lets it down again
            (25, {"hips": (.010, .015, -.018), "hips_r": (0, -2, -4), "chest": (-6, 2, 4), "spine": (-3, 2, 2), "hand.R": (-.290, -.250, 1.420), "elbow.R": (-1, .1, -.8), "aim.R": (-.10, -.05, 1), "top.R": (0, -1, 0), "clav.R": (0, 8, 0)}, "io"),
            (34, {"hips": (.016, .015, -.034), "hips_r": (0, -2, -4), "chest": (-1, 3, 3), "spine": (-1, 3, 2), "hand.R": (-.245, -.245, 1.330), "elbow.R": (-1, .1, -.9), "aim.R": (-.12, .80, .60), "top.R": (0, -.60, .80), "clav.R": (0, -3, 0), "neck": (0, 0, 6), "head": (0, 0, 10)}, "io"),
            (62, {"hips": (.018, .015, -.030), "hips_r": (0, -2, -5), "chest": (-2, 3, 5), "spine": (-1, 3, 3), "hand.R": (-.245, -.245, 1.338), "elbow.R": (-1, .1, -.9), "aim.R": (-.12, .80, .60), "top.R": (0, -.60, .80), "neck": (-2, 0, 14), "head": (-3, -4, 24)}, "io"),
            (82, {"hips": (.010, .015, -.028), "chest": (-3, 0, 0), "hand.R": (-.320, -.330, 1.330), "aim.R": (-.05, -.45, .90), "top.R": (0, -.90, -.45), "elbow.R": (-1, .3, -.7), "head": (4, 0, -4)}, "io"),
            (96, {"hips": (-.012, .030, -.078), "chest": (7, -3, -2), "spine": (3, -3, 0), "hand.R": (-.350, -.130, .985), "aim.R": (.02, -.60, -.80), "top.R": (0, -.80, .60), "head": (5, 2, 0)}, "io")], None),
        (104, [(20, {"hand.R": (-.225, -.360, 1.200), "elbow.R": (-1, .6, -.5), "aim.R": (.30, -.85, .40), "top.R": (.05, .40, .90), "hand.L": (.090, -.360, 1.300), "elbow.L": (1, .2, -.6), "aim.L": (-.70, -.55, .45), "top.L": (.2, .3, .9), "chest": (4, 0, 2), "neck": (6, 0, 0), "head": (10, 0, -6)}, "io"),   # lifts it and looks the coil over
            (46, {"hand.R": (-.215, -.375, 1.225), "elbow.R": (-1, .6, -.5), "aim.R": (.45, -.80, .45), "top.R": (-.50, .20, .80), "hand.L": (.080, -.365, 1.310), "elbow.L": (1, .2, -.6), "aim.L": (-.70, -.55, .45), "top.L": (.2, .3, .9), "chest": (4, 0, 4), "neck": (6, 0, -2), "head": (10, 7, -8)}, "io"),
            (70, {"hand.R": (-.235, -.350, 1.190), "elbow.R": (-1, .6, -.5), "aim.R": (.15, -.92, .30), "top.R": (.45, .20, .85), "hand.L": (.100, -.350, 1.290), "elbow.L": (1, .2, -.6), "aim.L": (-.70, -.55, .45), "top.L": (.2, .3, .9), "chest": (4, 0, 0), "neck": (6, 0, 2), "head": (9, -5, -2)}, "io")], None), glance(1, OFF)],
    "Cinder": [
        (84, [(12, {"hand.R": (-.280, -.360, 1.400), "aim.R": (-.05, -.10, 1), "top.R": (0, -1, -.1), "chest": (-3, 0, 2)}, "io"),                                  # off the shoulder, once around the hand and back
            (22, {"hand.R": (-.285, -.420, 1.210), "aim.R": (.05, -.98, .05), "top.R": (0, .05, 1), "elbow.R": (-1, .4, -.6), "chest": (3, 0, 4), "hips": (-.020, .005, -.050), "head": (7, 0, 4)}, "io"),
            (42, {"hand.R": (-.285, -.420, 1.220), "aim.R": (.05, -.98, .05), "top.R": (0, .05, 1), "elbow.R": (-1, .4, -.6), "chest": (2, 0, 3), "hips": (-.022, .006, -.046), "head": (6, 0, 3)}, "io"),
            (60, {"hand.R": (-.275, -.350, 1.420), "aim.R": (-.08, -.05, 1), "top.R": (0, -1, -.05), "chest": (-4, 0, 5), "head": (-2, 0, 10)}, "io")], turns(20, 46, 360)),
        (102, [(20, {"hand.R": (-.170, -.420, 1.300), "elbow.R": (-1, .4, -.7), "aim.R": (.30, -.60, .75), "top.R": (-.2, .75, .60), "chest": (2, 0, 2), "neck": (5, 0, 0), "head": (8, 5, 0)}, "io"),      # checks the pilot flame
            (48, {"hand.R": (-.160, -.430, 1.330), "elbow.R": (-1, .4, -.7), "aim.R": (.45, -.45, .78), "top.R": (.25, .85, .40), "chest": (1, 0, 4), "neck": (4, 0, 0), "head": (5, -5, -2)}, "io"),
            (72, {"hand.R": (-.190, -.410, 1.290), "elbow.R": (-1, .4, -.7), "aim.R": (.15, -.70, .70), "top.R": (-.4, .60, .70), "chest": (2, 0, 1), "neck": (5, 0, 2), "head": (8, 3, 2)}, "io")], None), glance(1, OFF)],
    "Halo": [
        (110, [(16, {"hand.R": (-.280, -.400, 1.420), "aim.R": (-.05, -.98, .15), "top.R": (0, .15, 1), "neck": (0, 0, -6), "head": (2, 0, -10)}, "io"),             # lets the disc spin on the hand
            (36, {"hand.R": (-.240, -.410, 1.480), "aim.R": (.05, -.96, .25), "top.R": (0, .25, 1), "neck": (-2, 0, -6), "head": (-3, 3, -10)}, "io"),
            (56, {"hand.R": (-.270, -.420, 1.440), "aim.R": (-.05, -.98, .10), "top.R": (0, .10, 1), "neck": (0, 0, -6), "head": (1, -3, -10)}, "io"),
            (78, {"hand.R": (-.300, -.390, 1.400), "aim.R": (-.10, -.97, .18), "top.R": (0, .18, 1), "neck": (0, 0, -5), "head": (2, 0, -8)}, "io")], turns(6, 96, 1440, 1)),
        (92, [(18, {"hand.R": (-.440, -.110, 1.300), "elbow.R": (-.9, .7, -.3), "aim.R": (-.90, -.40, .10), "top.R": (0, .1, 1), "hips": (-.030, .010, -.030), "spine": (0, -3, -10), "chest": (0, -3, -14), "neck": (0, 0, 8), "head": (2, 0, 14)}, "io"),   # a slow throw into the air
            (36, {"hand.R": (.040, -.460, 1.340), "elbow.R": (-1, .1, -.6), "aim.R": (.45, -.90, .10), "top.R": (0, .1, 1), "hips": (.010, -.010, -.036), "hips_r": (2, 0, 14), "spine": (2, 2, 7), "chest": (3, 2, 11), "neck": (0, 0, -8), "head": (2, 0, -14)}, "io"),
            (50, {"hand.R": (.050, -.440, 1.370), "elbow.R": (-1, .1, -.6), "aim.R": (.52, -.85, .15), "top.R": (0, .15, 1), "hips": (.008, -.006, -.030), "hips_r": (2, 0, 14), "spine": (1, 2, 7), "chest": (2, 2, 12), "neck": (0, 0, -8), "head": (0, 0, -14)}, "io"),
            (70, {"hand.R": (-.260, -.390, 1.390), "aim.R": (-.05, -.97, .20), "top.R": (0, .2, 1)}, "io")], turns(10, 60, 720, 1)), glance(-1, OFF)],
}
def wait(weapon, i):
    n, keys, extra = WAIT[weapon][i]; _, still = stand(weapon); base = {**STAND, **STANCES[weapon]}; go = keyed([(0, {}, "io")] + keys + [(n, {}, "io")], base); side = -1 if weapon in ("Leech", "Cinder") else 1
    def pose(f):
        p = alive(dict(go(f)), f, STANCE_AT[weapon][0], side, STANCE_AT[weapon][2] * .6, .25)
        if extra: extra(p, f)
        return p
    return n, pose
for w_ in WAIT:
    for i_ in range(3): A.clip("Idle%s%d" % (w_, i_ + 1), *wait(w_, i_))

# ---- the walk: a real one (recorded, see mocap/), the same steps for every weapon and an own way to carry each of them.
# He walks fast: the whole body leans forward from the ankles with a straight back, the hips are ahead of the feet and the head is always ahead of the hips.
MIDDLE = int(STEPS.ground["L"][0]) + 5                                                # frame 0 of the clip: the left foot stands under the body, the right one passes it; so he can set off from standing
print("WALK", STEPS.info, "speed %.4f" % STEPS.speed)
SHOULDER = {s: B["UpperArm." + s][0] - V((0, 0, Fitted.up)) for s in "LR"}
# hand: seen from the shoulder; swing: how much of the recorded arm swing is left; the weapon follows the hand a moment later
HANG = dict(hand=(.135, -.215, -.400), elbow=(.8, .8, -.1), aim=(.22, -.82, -.52), top=(.05, -.52, .82), swing=.46, sway=16)                       # the free hand floats in front of the body
CARRY = {
    "Longsight": dict(hand=(.050, -.265, -.185), elbow=(.55, .15, -1), aim=(.20, .82, .54), top=(0, -.54, .82), swing=.12, sway=6, turn=-5),       # over the shoulder
    "Leech": dict(hand=(.165, .060, -.480), elbow=(.6, 1, 0), aim=(.16, .22, -.96), top=(.05, -.96, -.22), swing=.44, sway=20, turn=-5),             # low beside the hip, the blade trails behind
    "Anchor": dict(hand=(.170, .050, -.490), elbow=(.6, 1, 0), aim=(.06, -.30, -.95), top=(0, -.95, .30), swing=.24, sway=8, tilt=5, turn=-7, low=.012),        # heavy: the arm stays long and trails, the back holds against it
    "Cinder": dict(hand=(.185, -.030, -.440), elbow=(1, .9, 0), aim=(-.04, -.93, -.37), top=(-.05, -.37, .93), swing=.28, sway=9, turn=-9),           # beside the hip, the pilot flame to the front
    "Halo": dict(hand=(.200, -.170, -.350), elbow=(1, .7, -.3), aim=(.34, -.93, .08), top=(0, .08, 1), swing=.28, sway=9),                              # the disc floats on the open hand
}
def spin(v, a): c, s = math.cos(a), math.sin(a); return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)                              # around the shoulder line
def carry(p, f, s, c):
    sg = 1 if s == "L" else -1; w = STEPS.wave("wrist." + s, f, 1); k = c["swing"] * STEPS.leg; late = STEPS.wave("wrist." + s, f, 2.6)[1]; m = lambda v: (sg * v[0], v[1], v[2])
    h = V(c["hand"]); h = V((h.x + sg * w[0] * k * .5, h.y + w[1] * k, h.z + w[2] * k * .5)); L = .545
    if h.length > L: h = h * (L / h.length)
    p["hand." + s] = tuple(SHOULDER[s] + V((sg * h.x, h.y, h.z))); p["elbow." + s] = m(c["elbow"])
    a = -math.radians(c["sway"]) * late / .22; p["aim." + s] = m(spin(c["aim"], a)); p["top." + s] = m(spin(c["top"], a))
    p["clav." + s] = (0, sg * (-1.5 + 5 * w[2]), 13 * sg * -w[1] * min(1.0, c["swing"]))
def walk(weapon):
    c = CARRY[weapon]; tilt, turn = c.get("tilt", 0), c.get("turn", 0)
    def pose(f):
        f += MIDDLE; p = dict(BASE); p.update(STEPS.legs(f, Fitted, low=.010 + c.get("low", 0), bounce=.95, sway=.75, ahead=.045, reach=.990)); pel, che, hd = STEPS.wave("pelvis", f), STEPS.wave("chest", f), STEPS.wave("head", f)
        hips = np.array((8, 0, turn * .4)) + pel * (.5, .42, .95); chest = np.array((17, tilt * -.8, turn)) + che * (.45, .55, .85); head = np.array((7, 0, turn * .2)) + hd * (.30, .30, .30)
        p["hips_r"] = tuple(hips); p["spine"] = tuple((chest - hips) * .5); p["chest"] = tuple((chest - hips) * .5); p["neck"] = tuple((head - chest) * .45); p["head"] = tuple((head - chest) * .55)
        carry(p, f, "R", c); carry(p, f, "L", HANG); return p
    return pose
for w_ in CARRY: A.clip("Walk" + w_, STEPS.n, walk(w_), loop=True, wind=(0, 11, 0))
A.clip("Walk", STEPS.n, walk("Leech"), loop=True, wind=(0, 11, 0))
print("WALKSPEED", round(STEPS.speed, 4))
A.clip("Stop", 11, keyed([                                                              # the last step: the lean runs out, the chest straightens, the hands swing on and settle
    (0, {"hips": (-.020, .015, -.056), "hips_r": (4, 2, -18), "spine": (1, -1, 3), "chest": (2, -2, 1), "neck": (2, 0, 6), "head": (-2, 3, 10), "hand.R": (-.375, -.060, 1.100), "hand.L": (.240, -.350, 1.165), "aim.L": (-.36, -.86, -.08), "foot.L": (.100, -.215, .102), "foot_r.L": (-5, 0, 6)}, "io"),
    (4, {"hips": (-.034, .036, -.048), "hips_r": (-1, 4, -27), "spine": (-2, -3, 6), "chest": (-2, -3, 4), "head": (3, 2, 12), "hand.R": (-.365, -.066, 1.094), "hand.L": (.250, -.372, 1.215), "foot.L": (.112, -.165, .10)}, "io"), (11, {}, "io")], BASE))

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
    (4, {"hand.R": (-.27, .02, 1.80), "aim.R": (-.05, .25, 1), "top.R": (0, 1, 0), "elbow.R": (-.55, 1, -.2), "hand.L": (.27, -.36, 1.32), "aim.L": (0, -1, .1), "top.L": (0, 0, 1), "chest": (-12, 0, -16), "hips": (0, .05, -.01), "head": (6, 0, 10)}, "io"),
    (7, {"hand.R": (-.06, -.47, 1.10), "aim.R": (.05, -.75, -.7), "top.R": (0, -.6, .7), "elbow.R": (-1, .3, -.2), "hand.L": (.32, .02, 1.12), "chest": (22, 0, 18), "spine": (10, 0, 6), "hips": (0, -.09, -.17), "head": (-14, 0, -10)}, "io"),                         # three frames down, so the eye can follow the slam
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

# From a shot or a skill straight into the walk, for every weapon. The clip begins at the moment of the shot, on top of the walking legs: the recoil
# plays out while chest, arm and weapon leave the aim one after the other and swing round into the way this weapon is carried. The last frame is the
# walk itself at the same step, so nothing has to be blended there. One clip for every foot the walk can begin with (the barrage, fired on the move: four).
SKILL = {"Longsight": ("LongShot", 10), "Leech": ("Barrage", 0), "Anchor": ("Shackle", 7), "Cinder": ("FanFire", 6), "Halo": ("Sentry", 8)}
ROUND = {  # on the way: (hand, muzzle) pushed outwards, so the weapon swings round the body and not through it
    "Longsight": ((-.10, -.02, .05), (-.35, -.15, 1.1)), "Leech": ((-.12, 0, -.06), (-.55, 0, -.35)), "Anchor": ((-.13, -.04, .02), (-.45, -.20, -.15)),
    "Cinder": ((-.11, 0, -.03), (-.50, 0, .30)), "Halo": ((-.14, .02, .06), (-.80, .10, .15))}
def to_run(weapon, name, hit, n, begin, late=0):
    go, last = walk(weapon), 13 if name == "Barrage" else None; push, swing = ROUND[weapon]; heavy = 2 if weapon == "Anchor" else 0
    ease = lambda f, a, b: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(1.0, max(0.0, (f - a) / (b - a))))
    def pose(f):
        src = A.poses[name]; a = src((hit + f) % 14) if last else src(min(hit + f, A.clips[name][0] if name in A.clips else hit + f)); b = go((begin + f) % STEPS.n); p = dict(b)
        w = {"body": ease(f, late, n * .62 + late), "head": ease(f, late, n * .50 + late), "hand": ease(f, late + 1, n * .84), "aim": ease(f, late + 2 + heavy, n)}
        turn = [(x - y) * .5 for x, y in zip(a["hips_r"], b["hips_r"])]                # the hips belong to the walk already: what they turned before is left to the spine
        for k in ("spine", "chest"): p[k] = tuple((x + t) * (1 - w["body"]) + y * w["body"] for x, t, y in zip(a[k], turn, b[k]))
        mix_ = lambda k, u: tuple(x * (1 - u) + y * u for x, y in zip(a[k], b[k]))
        for k in ("neck", "head"): p[k] = mix_(k, w["head"])
        for s in "LR":
            p["clav." + s] = mix_("clav." + s, w["body"])
            for k in ("hand.", "elbow.", "fix."): p[k + s] = mix_(k + s, w["hand"])
            for k in ("aim.", "top."): p[k + s] = mix_(k + s, w["aim"])
        up_, ar = math.sin(math.pi * w["hand"]), math.sin(math.pi * w["aim"]); add = lambda k, d, u: p.__setitem__(k, tuple(x + y * u for x, y in zip(p[k], d)))
        add("hand.R", push, up_); add("aim.R", swing, ar); add("chest", (3, 0, -7), math.sin(math.pi * w["body"]))
        return p
    return n, pose
for w_ in CARRY:
    for i_ in range(2): A.clip("AttackToRun%s%d" % (w_, i_), *to_run(w_, "Attack", 6, 17, i_ * STEPS.n // 2))
    c_, h_ = SKILL[w_]; k_ = 4 if c_ == "Barrage" else 2
    for i_ in range(k_): A.clip("SkillToRun%s%d" % (w_, i_), *to_run(w_, c_, h_, 22, i_ * STEPS.n // k_, late={"Barrage": 0, "FanFire": 6}.get(c_, 3)))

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
    bake([body], OUT, "Armorer", 2048, col, bmp, layout, {n: (lambda nt, what, k=k: (pic_color(nt, 0, True) if k == 0 else None) if what == "glow" else pic_part(nt, 2 if what == "metal" else 1)) for n, k in pics.items()})
    body.data.uv_layers.remove(body.data.uv_layers["pic"])
    export(f"{OUT}/Armorer.fbx", [arm, body])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/Armorer.blend", compress=True)
