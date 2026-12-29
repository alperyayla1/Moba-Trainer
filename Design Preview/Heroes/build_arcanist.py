"""Arcanist: old rune scholar. Craggy face, long white hair and beard, deep indigo robe with gold bands over a violet under-robe,
star-stitched mantle with a folded cowl, gnarled crystal staff, two floating rune stones. Original design.
blender -b --factory-startup -P build_arcanist.py -- <output folder> [look|clips|export]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfit import *
import arcanist_shape as S, paint
import random

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
OUT, MODE = os.path.abspath(args[0]), (args[1] if len(args) > 1 else "look")
reset_scene()
random.seed(5)
C = lambda hex, dark, light, rough=.75, metal=0, glow=0, **k: dict(hex=hex, dark=dark, light=light, rough=rough, metal=metal, glow=glow, **k)
GOLD = ("CF9C42", "66381A", "FFE39A")
M = paint.palette({
    "skinf": C("D9A586", "74403E", "F8D2B4", .6, flush="CF7A68", brush=.16, grain=.05, fold=.34, ao=.62, kind="face", lips="A8685C", lipd="5A2A2C", lipl="CC8C7A", shade="8E5048", shadek=.50, cheek="CE7C66", cheekk=.45),
    "skin": C("D6A282", "74403E", "F4CCAC", .6, flush="C97462", brush=.20, grain=.06, fold=.34),
    "white": C("EEF0F0", "A0A2AE", "FFFFFF", .35, brush=0, grain=0), "iris": C("35C9BE", "0E5A66", "A6FFF2", .3, 0, .9, brush=0, grain=0), "pupil": C("0A2A2E", "04120F", "1E5A5A", .3, brush=0), "spark": C("FFFFFF", "E8F0FF", "FFFFFF", .3, 0, .6, brush=0),
    "lash": C("3A2622", "1A100E", "6A4A40", .7), "brow": C("D8D6D4", "8A889A", "FFFFFF", .7),
    "hair": C("CFCED6", "6C6A84", "FFFFFF", .55, kind="hair", fold=.22, ao=.6, sky=.16, brush=.14), "hairb": C("A9A9B8", "504E68", "E0E0EA", .6, kind="hair", fold=.22, ao=.6, sky=.12, brush=.14), "scalp": C("9A9AAA", "56546A", "C4C4D0", .8),
    "robe": C("292768", "0C0A2C", "5B5CB0", .85, kind="seam", fold=.26, sky=.18, brush=.26, alt=GOLD), "lining": C("5A2C74", "220C38", "9A62B8", .85, fold=.30, brush=.22),
    "under": C("5A4C86", "221848", "9284BC", .9, kind="seam", fold=.36, sky=.16, brush=.24, alt=GOLD), "mantle": C("141A42", "06081E", "37427C", .85, kind="seam", fold=.36, sky=.22, brush=.24, alt=GOLD), "cowl": C("1A2050", "070A24", "424E90", .9, fold=.40, sky=.24, ao=.75, brush=.24),
    "hose": C("201C34", "0A0814", "46405E", .9, fold=.34, brush=.24), "gold": C(*GOLD, .32, .75, brush=.22, fold=.45), "thread": C("D8B05A", "8A5A24", "FFE8AA", .6), "sash": C("8A3048", "38101E", "CC6A78", .85, fold=.36, brush=.26), "stole": C("7E2A44", "340E20", "BE5A6E", .85, kind="seam", fold=.30, brush=.24, alt=GOLD),
    "leather": C("5E3A24", "24100C", "A0704A", .5, fold=.42, brush=.32), "leatherd": C("3C2216", "160A08", "704A30", .5, fold=.42, brush=.30), "sole": C("241814", "0E0808", "4E3A32", .8),
    "wood": C("5E4030", "20100E", "A47A58", .75, fold=.55, brush=.36, ao=.8), "stone": C("5A6480", "22263E", "9EAAC6", .8, fold=.5, brush=.40, grain=.24), "paper": C("E8D8B0", "96784E", "FFF6DC", .9), "phial": C("1F9A98", "0A3E4A", "9AF2EA", .15, 0, .35, brush=.1), "glow": C("43DCCF", "148A9A", "CFFFF8", .25, 0, 1.6, brush=0),
})
B = anatomy.fit(human_bones())
hR, tR, _ = B["Hand.R"]
d = (tR - hR).normalized(); out = V((-1, 0, 0)); out = (out - d * out.dot(d)).normalized()
GR = hR + d * .072 - out * .024
B["Staff"] = (GR, GR + V((0, 0, .3)), "Hand.R")
SK = [22, 67, 112, 157]                                                               # robe skirt: 8 chains around the hips
for i, ang in enumerate(SK):
    r = V((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0))
    a, b = V((r.x * .16, r.y * .13 + .01, 1.00)), V((r.x * .285, r.y * .26 + .03, .16))
    for j in range(3):
        for s, sg in (("L", 1), ("R", -1)):
            f = lambda v: V((v.x * sg, v.y, v.z))
            B[f"Skirt{'ABCD'[i]}{j + 1}.{s}"] = (f(a.lerp(b, j / 3)), f(a.lerp(b, (j + 1) / 3)), f"Skirt{'ABCD'[i]}{j}.{s}" if j else "Hips")
for s, sg in (("L", 1), ("R", -1)):                                                  # wide sleeve ends hang from the forearm
    w = B["Forearm." + s][0].lerp(B["Hand." + s][0], .62)
    B["Sleeve." + s] = (w, w + V((sg * .015, .02, -.20)), "Forearm." + s)
B["Beard1"] = (V((0, -.105, 1.69)), V((0, -.150, 1.55)), "Head"); B["Beard2"] = (V((0, -.150, 1.55)), V((0, -.165, 1.38)), "Beard1")
B["Hair1"] = (V((0, .115, 1.70)), V((0, .175, 1.54)), "Head"); B["Hair2"] = (V((0, .175, 1.54)), V((0, .205, 1.34)), "Hair1")
B["FloatA"] = (V((.36, .16, 1.80)), V((.36, .16, 1.90)), "Root"); B["FloatB"] = (V((-.36, .16, 1.88)), V((-.36, .16, 1.98)), "Root")

m = Outfit(B, M)
TORSO, ARMS = ["Hips", "Spine", "Chest"], SIDES("Clavicle", "UpperArm", "Forearm")
ALL = [f"Skirt{c}{j}.{s}" for c in "ABCD" for j in (1, 2, 3) for s in "LR"]
band = lambda d, w: lambda v: np.stack([w - d, (v[:, 0] + v[:, 2] + v[:, 1]) * .7], 1)
robe, under, mantle = S.robe(), S.under(), S.mantle()
def split(vf, d, ok):
    v, f = arr(vf[0]), vf[1]; f = [q for q in f if ok(np.mean([v[i][2] for i in q]), np.mean([abs(v[i][0]) for i in q]))]; u = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(u)}
    return (v[u], [tuple(new[i] for i in q) for q in f]), d[u]
# ---- under-robe with a gold hem and a neck piece
m.put("under", under, ["Hips"] + ALL, lambda v: np.stack([np.maximum(.030 - np.abs(v[:, 2] - .150), .012 - np.abs(v[:, 2] - .205) * 1.0), v[:, 0]], 1), .006, power=6, deep=2)
chest = keep((arr(S.body_mesh()[0]) + sculpt.normals(*S.body_mesh()) * .010, S.body_mesh()[1]), lambda v: (np.abs(v[:, 0]) < .085) & (v[:, 1] < -.02) & (v[:, 2] > 1.05) & (v[:, 2] < 1.60))
m.put("under", chest, TORSO + ["Neck"], lambda v: np.stack([.006 - np.abs(v[:, 0]), v[:, 2]], 1), power=6)
# ---- outer robe: the upper part follows the body, the skirt its own bones, gold bands on every edge
rd = rim(robe)
upper, ru = split(robe, rd, lambda z, x: z > 1.075 or x > .26 + .11 * (1.06 - z)); skirt, rs = split(robe, rd, lambda z, x: z <= 1.085 and x <= .26 + .11 * (1.06 - z))
m.put("robe", upper, ["Spine", "Chest"] + ARMS + ["Sleeve.L", "Sleeve.R"], band(ru, .0170), .010, "lining", power=5, deep=14)
m.put("robe", skirt, ["Hips"] + ALL, lambda v: np.stack([np.maximum(.020 - rs, .0045 - np.abs(rs - .034)), (v[:, 0] + v[:, 2]) * .7], 1), .009, "lining", power=6, deep=8)
for s in "LR":                                                                        # fitted violet sleeves below the bells
    e, w = B["Forearm." + s][0], B["Hand." + s][0]
    m.tube("under", [e.lerp(w, u) for u in (.05, .45, .80, 1.02)], [(.046, .048), (.044, .046), (.038, .039), (.034, .035)], "Forearm." + s, steps=14, sides=20)
    m.tube("gold", [e.lerp(w, u) for u in (.93, 1.04)], [(.0385, .0395), (.0370, .0380)], "Forearm." + s, steps=4, sides=22, hollow=.005)
m.put("skin", S.hand_mesh(), ["Hand.L", "Forearm.L"], mirror=True, power=8)
# ---- mantle with stitched stars, cowl, clasp
rm = rim(mantle); MB = ["Chest", "Clavicle.L", "Clavicle.R", "UpperArm.L", "UpperArm.R"]
m.put("mantle", mantle, MB, lambda v: np.stack([np.maximum(.0165 - rm, .0040 - np.abs(rm - .030)), (v[:, 0] + v[:, 2]) * .7], 1), .011, "lining", power=3, deep=6)
mt = tree(mantle)
def star(n, r0, r1, turn=0): return [((r1 if i % 2 else r0) * math.sin(math.pi * i / n + turn), (r1 if i % 2 else r0) * math.cos(math.pi * i / n + turn)) for i in range(2 * n)]
for ang, z, k in [(q, 1.385 + .030 * ((i * 2) % 3 - 1), (1, .62, .8)[i % 3]) for i, q in enumerate(range(28, 335, 23)) if abs(q - 180) > 26]:
    dv = V((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), .35)).normalized(); h = mt.ray_cast(V((0, .01, z - .10)) + dv * .6, -dv)
    if h[0] is not None: n = h[1] if h[1].dot(dv) > 0 else -h[1]; m.badge("thread", mt, h[0], n, star(4, .020 * k, .0045 * k), .0022, MB, rows=2, thick=.0008)
m.put("cowl", S.cowl(), ["Chest", "Neck"], power=3)
c = V((0, -.148, 1.470)); m.prim("cyl", "gold", c, (.074, .074, .014), "Chest", axis=(0, -1, .28), bevel=.004, seg=30); m.ring("gold", c + V((0, -.009, .003)), .027, (.0035, .0035), "Chest", axis=(0, -1, .28), sides=26, wall=6); m.prim("ball", "glow", c + V((0, -.008, .002)), (.036, .018, .036), "Chest", seg=16)
for sg in (1, -1):                                                                    # chains from the clasp to two studs
    P = [spot(mt, sg * x, 1.470 - .050 * math.sin(math.pi * (x - .034) / .096), .0045) for x in np.linspace(.034, .130, 13)]
    m.tube("gold", P, [.0030] * 13, ["Chest"], sides=6); m.prim("ball", "gold", P[-1], (.016, .016, .016), ["Chest"], seg=12)
# ---- sash, belt, stole with runes
bt = tree(keep(robe, lambda v: (np.abs(v[:, 0]) < .26) & (v[:, 2] > .92) & (v[:, 2] < 1.24)), under)
def around(z, off, w, mat, th, dip=0.0, ph=0.0, n=60, cols=3, wave=0.0):
    rows_ = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n; dv = V((math.sin(a), -math.cos(a), 0)); zc = z + dip * math.cos(a - ph)
        rows_.append((a, zc, [(lambda h: (h[0] - V((0, .012, h[0].z))).length if h[0] is not None else .13)(bt.ray_cast(V((0, .012, zc + (k / (cols - 1) - .5) * w)) + dv * .34, -dv)) for k in range(cols)]))
    R_ = np.array([q[2] for q in rows_]); R_[-1] = R_[0]
    for _ in range(4): R_[1:-1] = np.maximum(R_[1:-1], (R_[:-2] + R_[2:]) / 2) * .6 + (R_[:-2] + R_[2:]) * .2; R_[0] = R_[-1] = (R_[1] + R_[-2]) / 2
    G = []
    for i, (a, zc, _) in enumerate(rows_):
        G.append([V((math.sin(a) * q, -math.cos(a) * q + .012, zc + (k / (cols - 1) - .5) * w)) for k in range(cols) for q in [R_[i].max() * .5 + R_[i][k] * .5 + off + wave * math.sin(k * 2.1 + 1.6 * math.sin(a * 2 + 1))]])
    m.sheet(mat, G, th, ["Hips", "Spine"], power=5); return G
sash = around(1.080, .007, .096, "sash", .011, cols=13, wave=.0032); b1 = around(1.074, .015, .026, "leatherd", .007)
q = b1[0][1] + V((0, -.008, 0)); m.prim("cyl", "gold", q, (.082, .082, .014), "Hips", axis=(0, -1, 0), bevel=.004, seg=30); m.badge("thread", tree(([q + V((x, -.0072, z)) for x, z in ((-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05))], [(0, 1, 2, 3)])), q, (0, -1, 0), star(6, .034, .013), .001, "Hips", rows=2); m.prim("ball", "glow", q + V((0, -.008, 0)), (.030, .016, .030), "Hips", seg=14)
F = [f"SkirtA{j}.{s}" for j in (1, 2, 3) for s in "LR"]
ut = tree(keep(under, lambda v: v[:, 1] < 0)); g = []
for j in range(31):
    z = 1.050 - .86 * j / 30; wd = .050 + .022 * j / 30; row = []
    for x in np.linspace(-1, 1, 9):
        h = ut.ray_cast(V((x * wd, -1, z)), V((0, 1, 0))); row.append((x * wd, h[0].y if h[0] is not None else -.15, z))
    y0 = min(r_[1] for r_ in row); g.append([V((x, y0 * .6 + y * .4 - .014 - .003 * math.sin(x * 60 + j * .25), z - (.030 * (1 - abs(x) / wd) if j == 30 else 0))) for x, y, z in row])
m.sheet("stole", g, .008, ["Hips"] + F, power=3); l = m.parts[-1]
m.parts[-1] = l[:6] + ([(max(.0085 - (.050 + .022 * j / 30) * (1 - abs(k / 4 - 1)), .010 - .0287 * (30 - j)), .0287 * j) for q_ in range(2) for j in range(31) for k in range(9)],) + l[7:]
st_ = tree(([p for r_ in g for p in r_], [(j * 9 + k, j * 9 + k + 1, j * 9 + k + 10, j * 9 + k + 9) for j in range(30) for k in range(8)]))
def rune(mat, t, c, n, lines, size, lift, bones, r=.0022):                             # strokes laid onto a surface
    n = V(n).normalized(); u = (V((0, 0, 1)) - n * n.z).normalized(); rt = u.cross(n)
    for ln in lines:
        P = []
        for (a, b), (a2, b2) in zip(ln, ln[1:]):
            for k in np.linspace(0, 1, 5)[(1 if P else 0):]:
                o = V(c) + rt * (a + (a2 - a) * k) * size + u * (b + (b2 - b) * k) * size; h = t.ray_cast(o + n * .06, -n, .2); P.append((h[0] if h[0] is not None else o) + n * lift)
        m.tube(mat, P, [(r, r * .6)] * len(P), bones, sides=6)
RUNES = [[[(-.5, -1), (0, 1), (.5, -1)], [(-.3, -.2), (.3, -.2)]], [[(0, -1), (0, 1)], [(-.6, .5), (0, 0), (.6, .5)]], [[(-.5, 1), (-.5, -1)], [(-.5, .7), (.5, .1), (-.5, -.4)]], [[(-.5, -1), (.5, 1)], [(.5, -1), (-.5, 1)], [(0, 1), (0, .5)]]]
for i, z in enumerate((.900, .720, .540, .360)): rune("glow", st_, (0, -.2, z), (0, -1, 0), RUNES[i], .024, .0078, F, .0030); m.badge("thread", st_, V((0, -.2, z - .088)), (0, -1, 0), star(4, .012, .003), .0070, F, rows=2, thick=.0006)
q = b1[12][1]; n = V((q.x, q.y - .012, 0)).normalized(); c = q + n * .046 + V((0, 0, -.115)); tw = math.degrees(math.atan2(n.x, -n.y))     # book on the left hip
m.prim("box", "leather", c, (.135, .052, .180), "Hips", rot=(0, 0, tw), bevel=.009); m.prim("box", "paper", c + V((.004, 0, 0)), (.130, .038, .170), "Hips", rot=(0, 0, tw), bevel=.004)
for x in (-.052, .052):
    for z in (-.074, .074): m.prim("box", "gold", c + n * .024 + V((-n.y * x, n.x * x, z)), (.026, .010, .026), "Hips", rot=(0, 0, tw), bevel=.003)
fc = tree(([c + n * .0262 + V((-n.y * x, n.x * x, z)) for x, z in ((-.07, -.09), (.07, -.09), (.07, .09), (-.07, .09))], [(0, 1, 2, 3)]))
m.badge("gold", fc, c, n, star(8, .036, .016), .0004, "Hips", rows=2, thick=.0016); m.prim("ball", "glow", c + n * .028, (.018, .018, .018), "Hips", seg=12)
for x in (-.034, .034): m.tube("leatherd", [q + n * .010 + V((-n.y * x, n.x * x, .012)), q + n * .040 + V((-n.y * x, n.x * x, -.006)), c + n * .029 + V((-n.y * x, n.x * x, .060))], [(.009, .0035)] * 3, "Hips", steps=8, sides=8, up=n)
for i, k in ((49, 1.0), (45, .85)):                                                    # flasks on the right hip
    q = b1[i][1]; n = V((q.x, q.y - .012, 0)).normalized(); c = q + n * .034 + V((0, 0, -.060))
    m.tube("phial", [c + V((0, 0, z * k)) for z in (-.040, -.030, 0, .022, .036)], [.018 * k, .026 * k, .028 * k, .018 * k, .010 * k], "Hips", steps=14, sides=16, up=(0, -1, 0)); m.prim("cyl", "leather", c + V((0, 0, .044 * k)), (.022 * k, .022 * k, .022), "Hips", bevel=.004, seg=12)
    for z in (-.026, .012): m.ring("gold", c + V((0, 0, z * k)), (.0285 if z < 0 else .0245) * k, (.0025, .0035), "Hips", sides=18, wall=6)
bm_ = keep(S.rider_mesh(), lambda v: v[:, 2] < .235); m.put("leather", bm_, ["Foot.L", "Shin.L"], mirror=True, power=8); m.put("sole", S.ridersole_mesh(), "Foot.L", mirror=True)
for s in "LR":                                                                        # dark hose below the robes
    m.tube("hose", [B["Thigh." + s][0], B["Shin." + s][0], B["Shin." + s][0].lerp(B["Foot." + s][0], .5), B["Foot." + s][0] + V((0, 0, .06))], [(.062, .066), (.050, .054), (.050, .052), (.044, .046)], ["Hips", "Thigh." + s, "Shin." + s], steps=16, sides=16)
# ---- old face, bushy brows
hm = m.face("old", "skinf", x=.0362, z=-.0085, w=.0185, h=.0080, tilt=.02, brow_z=.0225, brow_tilt=.10, brow_w=.0235, brow_t=.0030)
rnd = random.uniform; L = m.lock
def on_face(x, z, lift=0): return spot(m.face_tree, x, z, lift)
for sg in (1, -1):
    for i in range(8):
        u = i / 7; x = .013 + .045 * u; p = on_face(sg * x, 1.8215 + .0040 * math.sin(u * 2.6), .0005); e_ = p + V((sg * (.012 + .012 * u), -.006 + .004 * u, .007 - .010 * u))
        P = [p, p.lerp(e_, .5) + V((0, -.004, .003)), e_, e_ + V((sg * .007, .003, -.005 - .004 * u))]; m.strand_from("hair", S._curve([tuple(q) for q in P], 6), [(0, -1, .2)] * 6, .0052, .0042, "Head", i * .1)
# ---- hair combed back and down, long beard and moustache
m.scalp("scalp", 66, 122, 2)
R = lambda az, z=-.2, turn=0: (math.sin(math.radians(az + turn)), -math.cos(math.radians(az + turn)), z)
for sg in (1, -1):
    for i in range(7): L("hair", sg * (8 + i * 11), 56 + (i % 2) * 5, (sg * (.45 + .03 * i), .95, .10 - .09 * i), .158 + .012 * (i % 3), .0210, .010, .16, .95, .013)      # swept back from the forehead
    for i in range(6): L("hair", sg * (12 + i * 15), 34 + (i % 2) * 7, (sg * .45, .95, 0), .168 + .012 * (i % 3), .0230, .011, .18, 1.0, .019)
for i in range(10): L("hair", i * 36, 8 + (i % 3) * 6, (.35 * math.sin(math.radians(i * 36)), .9, 0), .130 + .015 * (i % 3), .023, .012, .30, 1.0, .026, flick=.05)
HB = ["Head", "Hair1", "Hair2"]
def fall(mat, x0, y0, z0, x1, y1, z1, w, k, bones, bulge=.0):                         # long lock from the skull down over the cowl
    P = [(x0, y0, z0), (x0 * 1.12 + (x1 - x0) * .2, y0 + .028 + bulge, z0 - .07), (x0 * .3 + x1 * .8, y1 * .78 + y0 * .22 + .010, z0 * .45 + z1 * .55), (x1, y1, z1 + .06), (x1 * .96, y1 + rnd(-.006, .016), z1)]
    C_ = S._curve(P, 13); N = [(p[0] * .9, p[1] - .01, .15) for p in C_]; m.strand_from(mat, C_, N, w, .012, bones, k)
for r_, (n_, w) in enumerate(((13, .024), (12, .026), (11, .024))):
    for i in range(n_):
        u = (i + .5 * (r_ % 2)) / (n_ - 1) * 2 - 1; u = max(-1, min(1, u)); a = math.radians(180 - u * 88); hx, hy = math.sin(a) * (.098 - .004 * r_), -math.cos(a) * (.120 - .004 * r_) + .014
        fall("hairb" if r_ == 0 else "hair", hx, hy, (1.755, 1.795, 1.835)[r_] + .012 * (i % 2), hx * 1.36 + rnd(-.012, .012), .208 - .075 * u * u + .008 * r_, 1.335 + .070 * abs(u) + rnd(-.03, .035) + .035 * r_, w, u, HB)
BB = ["Head", "Beard1", "Beard2"]
for r_, (n_, z0, wd, ln) in enumerate(((13, 1.742, .078, 1.0), (12, 1.716, .066, .92), (11, 1.692, .050, .80))):      # three layers of beard
    for i in range(n_):
        u = i / (n_ - 1) * 2 - 1; x0 = u * wd; root = on_face(x0, z0 + .030 * u * u - .010 * (1 - u * u) * (r_ == 0), -.002); tipz = 1.350 + .215 * abs(u) ** 1.5 + .055 * r_ + rnd(-.02, .02)
        tip = V((x0 * .42 + rnd(-.008, .008), -.168 - .004 * r_ + .030 * abs(u), tipz)); mid = V((x0 * 1.10, root.y * .45 - .068 - .012 * r_ + .026 * abs(u), root.z * .62 + tipz * .38)); low = V((x0 * .82, -.166 - .008 * r_ + .032 * abs(u), root.z * .30 + tipz * .70))
        C_ = S._curve([tuple(root), tuple(root + V((u * .006, -.014, -.024))), tuple(mid), tuple(low), tuple(tip)], 12); m.strand_from("hairb" if r_ == 0 else "hair", C_, [(p[0] * 2.2, -1, .15) for p in C_], (.0175, .0165, .0150)[r_], .010, BB, u)
for sg in (1, -1):
    for i in range(5):                                                                # moustache
        x = .004 + .0062 * i; p = on_face(sg * x, 1.7395 - .0010 * i, 0); P = [p, p + V((sg * .012, -.010, -.004)), p + V((sg * (.030 + .003 * i), -.008 + .003 * i, -.024 - .004 * i)), V((sg * (.046 + .005 * i), -.118 + .004 * i, 1.655 - .012 * (4 - i))), V((sg * (.050 + .004 * i), -.124 + .004 * i, 1.610 - .014 * (4 - i)))]
        C_ = S._curve([tuple(q) for q in P], 11); m.strand_from("hair", C_, [(sg * .4, -1, .3)] * 11, .0105, .0085, ["Head", "Beard1"], i * .13)
for i in range(5): u = i / 4 * 2 - 1; p = on_face(u * .010, 1.6945, 0); m.strand_from("hair", S._curve([tuple(p), tuple(p + V((u * .004, -.008, -.014))), tuple(p + V((u * .003, -.012, -.040)))], 7), [(0, -1, .2)] * 7, .0070, .0060, "Head", i * .2)   # tuft under the lip
P = [V((math.sin(a) * .1080, .014 - math.cos(a) * .1385, 1.872 - .012 * (1 - math.cos(a)))) for a in np.radians(np.linspace(-98, 98, 33))]
m.tube("gold", P, [(.0066, .0030)] * 33, "Head", sides=8, up=(0, 0, 1))                # circlet, its ends vanish under the hair
q = V((0, -.1270, 1.873)); m.prim("cyl", "gold", q, (.030, .034, .007), "Head", axis=(0, -1, .18), bevel=.002, seg=18); m.prim("ball", "glow", q + V((0, -.004, .001)), (.018, .010, .022), "Head", seg=12)
# ---- staff and stones
sm = S.staff_mesh(); m.put("wood", (arr(sm[0]) + arr(GR), sm[1]), "Staff"); cm = S.crystal_mesh(); m.add((arr(cm[0]) + arr(GR)).tolist(), cm[1], "glow", "Staff")
at = lambda z, x=0, y=0: GR + V((x, y, z))
for z, r_ in ((-.795, .0165), (-.115, .0195), (.105, .0195), (.640, .0265)): m.ring("gold", at(z), r_, (.0042, .0095), "Staff", sides=20, wall=8, p=3)
for i in range(9): m.ring("leather", at(-.090 + i * .0215), .0172, (.0036, .0090), "Staff", axis=(.12, .05, 1), sides=16, wall=6)
for i in range(3):                                                                    # charms on cords
    a = 2.1 * i + .5; p = at(.615, .024 * math.cos(a), .024 * math.sin(a)); e_ = p + V((.020 * math.cos(a), .020 * math.sin(a), -.080 - .022 * i)); m.tube("leatherd", [p, p.lerp(e_, .5) + V((.006 * math.cos(a), .006 * math.sin(a), 0)), e_], [.0018] * 3, "Staff", steps=7, sides=5)
    if i: m.prim("ball", "glow" if i == 1 else "gold", e_, (.014, .014, .020), "Staff", seg=10)
    else: m.ring("gold", e_ + V((0, 0, -.010)), .011, (.0020, .0020), "Staff", axis=(math.sin(a), math.cos(a), 0), sides=14, wall=6)
for k, n in enumerate(("FloatA", "FloatB")):
    c = B[n][0]; v, f = S.stone_mesh(k + 1); v = arr(v); m.put("stone", (v + arr(c), f), n); t = tree((v + arr(c), f))
    rune("glow", t, c, (0, -1, 0), RUNES[k], .034, .0012, n, .0034); rune("glow", t, c, (0, 1, 0), RUNES[k + 2], .034, .0012, n, .0034)
    m.ring("gold", c, .0640, (.0028, .0048), n, axis=(.10, .25, 1), sides=30, wall=6, squash=.62)

arm = make_armature(B, "ArcanistRig")
body = m.build("Arcanist", "Body", arm)
paint.cavity(body)
print("TRIS", sum(len(p.vertices) - 2 for p in body.data.polygons))

# ================================================================ clips
BASE.update({"hips": (0, .008, -.020), "hips_r": (1, 0, 6), "spine": (2, 0, -2), "chest": (3, 0, -2), "neck": (2, 0, 0), "head": (0, 0, -2),
    "hand.R": (-.33, -.27, 1.22), "elbow.R": (-.8, 1, -.3), "aim.R": (-.05, -1, .02), "top.R": (0, 0, 1), "staff": (-.03, -.03, 1), "hand.L": (.24, -.20, 1.12), "elbow.L": (.8, 1, -.2), "aim.L": (-.35, -.8, -.35), "top.L": (0, -.3, 1),
    "foot.L": (.120, -.05, .10), "foot_r.L": (0, 0, 8), "foot.R": (-.120, .05, .10), "foot_r.R": (0, 0, -16), "knee.R": (-.2, -1, 0), "knee.L": (.15, -1, 0), "extra": (0, 0, 0)})
up = lambda *ds: {k: v for d in ds for k, v in d.items()}
A = Animator(arm, B, [dict(parent="Hips", bones=[f"Skirt{c}{i}.{s}" for i in (1, 2, 3)], stiff=60, damp=9, gravity=4, wind=.34, hang=.55, side={"A": 0, "D": .3}.get(c, 1), reach=2.6 if c == "A" else 1.9, collide=[(f"{l}.{q}", w) for q in "LR" for l, w in (("Thigh", .112), ("Shin", .105))], follow=("Thigh." + s, {"A": .62, "B": .45, "C": .30, "D": .35}[c])) for c in "ABCD" for s in "LR"] +
             [dict(parent="Forearm." + s, bones=["Sleeve." + s], stiff=0, damp=5, gravity=26) for s in "LR"] + [dict(parent="Head", bones=["Beard1", "Beard2"], stiff=90, damp=9, gravity=8), dict(parent="Head", bones=["Hair1", "Hair2"], stiff=70, damp=8, gravity=9)])
_solve = A.solve
def solve(p):                                                                        # the rune stones orbit slowly and gather on casts: extra = (phase, pull, lift)
    D = _solve(p); ph, pull, lift = p["extra"]
    H = D["Chest"] @ V((0, .02, 1.62))
    for n, o in (("FloatA", 0), ("FloatB", math.pi)):
        a = ph + o
        at = H + V((math.cos(a) * (.37 - .12 * pull), .16 + math.sin(a) * .10 - .10 * pull, .20 + .035 * math.sin(2 * a + o) + lift))
        D[n] = Matrix.Translation(at) @ Matrix.Rotation(.25 * math.sin(a), 4, "Z") @ Matrix.Rotation(.18 * math.cos(a), 4, "Y") @ Matrix.Translation(-B[n][0])
    return D
A.solve = solve
def idle(f):
    a = 2 * math.pi * f / 90
    p = dict(BASE); q = lambda k, *d: p.__setitem__(k, tuple(x + y for x, y in zip(p[k], d)))
    q("hips", .005 * math.sin(a), 0, -.007 * math.sin(2 * a)); q("chest", 1.8 * math.sin(2 * a + .6), -1 * math.sin(a), 0); q("head", -1.5 * math.sin(2 * a + .4), 0, 5 * math.sin(a + .8))
    q("hand.L", 0, .006 * math.sin(2 * a), .014 * math.sin(2 * a + .3)); q("hand.R", 0, 0, .006 * math.sin(2 * a + .3)); q("staff", .02 * math.sin(a), .015 * math.sin(2 * a), 0); q("extra", .45 * math.sin(a), 0, .02 * math.sin(2 * a))
    return p
A.clip("Idle", 90, idle, loop=True, wind=(2, 3, 0))
def arms(u, s, c):                                                                   # c = 1: left leg in front, right hand in front; the staff swings less
    return {"hand.R": (-.31, -.27 - .07 * c, 1.23 + .018 * c), "aim.R": (0, -1, -.05), "top.R": (0, 0, 1), "elbow.R": (-.7, 1, -.2), "staff": (-.06, -.40 - .07 * c, 1), "fix.S": (.6, 0, 0),
            "hand.L": (.27 - .03 * max(0.0, -c), -.10 + .16 * c, 1.14 - .03 * c), "aim.L": (-.15, -.8, -.4 - .2 * c), "top.L": (-.2, 0, 1), "elbow.L": (.6, 1, -.2), "extra": (.25 * s, 0, -.015 * c)}
walk, speed = run_cycle(21, front=.25, back=.39, stance=.35, lift=.10, lean=10, bounce=.022, sink=.045, twist=6, sway=.014, drop=2.5, width=.075, arms=arms)
A.clip("Walk", 21, walk, loop=True, wind=(0, 16, 1))
A.clip("Stop", 11, brake())
print("WALKSPEED", round(speed, 4))
POINT = {"hand.R": (-.16, -.44, 1.36), "aim.R": (.05, -1, .05), "top.R": (0, .45, .9), "elbow.R": (-1, .2, -.6), "staff": (.10, -.92, .42), "fix.S": (1, 0, 0), "fix.R": (1, 0, 0), "hips": (0, -.05, -.05), "hips_r": (3, 0, 18), "spine": (3, 0, 6), "chest": (4, 0, 8), "neck": (0, 0, -12), "head": (-4, 0, -18), "extra": (0, .6, 0)}
BACK = {"hand.R": (-.34, -.06, 1.42), "aim.R": (-.1, -.9, .4), "top.R": (0, .3, 1), "elbow.R": (-1, .4, -.2), "staff": (-.25, .45, .9), "chest": (-6, 0, -16), "spine": (-2, 0, -6), "hips": (0, .04, -.03), "head": (2, 0, 16), "extra": (0, -.2, .03)}
A.clip("Attack", 20, keyed([(0, {}, "io"), (4, BACK, "out"), (7, POINT, "snap"), (11, up(POINT, {"hand.R": (-.17, -.41, 1.38), "staff": (.08, -.86, .55)}), "io"), (20, {}, "io")], BASE))
def charge(f):                                                                       # staff held level overhead in both hands, power building up
    a = 2 * math.pi * f / 30; j = .004 * math.sin(3 * a)
    p = {**BASE, "hips": (0, .05 + .004 * math.sin(a), -.09), "hips_r": (-3, 0, -10), "spine": (-4, 0, -4), "chest": (-6 + 1.2 * math.sin(a), 0, -10), "neck": (4, 0, 8), "head": (4, 0, 12),
         "hand.R": (-.30, -.15 + j, 1.86 + .008 * math.sin(a)), "aim.R": (.25, -.8, .5), "top.R": (.9, 0, .1), "elbow.R": (-1, .4, -.4), "staff": (.94, -.26, .24 + .03 * math.sin(a)), "fix.S": (.3, 0, 0),
         "hand.L": (.20, -.23 - j, 1.93 + .008 * math.sin(a)), "aim.L": (-.1, -.8, .55), "top.L": (-.9, 0, .1), "elbow.L": (1, .4, -.4), "foot.L": (.14, -.16, .10), "foot.R": (-.14, .16, .10), "extra": (a, .75, .10)}
    return p
A.clip("Charge", 30, charge, loop=True, wind=(0, 6, 9))
CH = charge(0)
SLAM = up(POINT, {"hips": (0, -.11, -.14), "hips_r": (6, 0, 22), "chest": (10, 0, 12), "spine": (6, 0, 8), "head": (-12, 0, -24), "hand.R": (-.13, -.50, 1.34), "staff": (.06, -1, .16), "hand.L": (.05, -.52, 1.33), "fix.L": (1, 0, 0), "aim.L": (-.4, -.8, .2), "top.L": (0, .3, 1), "elbow.L": (1, .2, -.6),
    "foot.L": (.13, -.28, .10), "foot.R": (-.14, .22, .12), "foot_r.R": (22, 0, -16), "extra": (0, 1, .05)})
A.clip("Beam", 24, keyed([(0, CH, "io"), (4, {**CH, "hips": (0, .09, -.13), "chest": (-14, 0, -16), "hand.R": (-.31, -.04, 1.86), "hand.L": (.18, -.12, 1.94)}, "out"), (13, {**CH, "hips": (0, .10, -.15), "chest": (-17, 0, -18), "hand.R": (-.31, .00, 1.86), "hand.L": (.18, -.08, 1.95), "extra": (0, 1, .16)}, "io"),
    (16, SLAM, "snap"), (19, SLAM, "io"), (24, {}, "io")], BASE), wind=(0, 8, 0))
A.clip("RuneBlast", 24, keyed([(0, {}, "io"),                                         # lifts the staff, then plants it: the runes answer
    (5, {"hand.R": (-.27, -.30, 1.56), "aim.R": (0, -.9, .4), "staff": (-.05, .10, 1), "elbow.R": (-1, .3, -.4), "hand.L": (.32, -.18, 1.50), "aim.L": (.3, -.5, .85), "top.L": (0, 1, .3), "elbow.L": (1, .4, -.3), "chest": (-10, 0, -6), "spine": (-4, 0, 0), "hips": (0, .02, .0), "head": (-4, 0, 4), "extra": (0, -.3, .12)}, "out"),
    (8, {"hand.R": (-.27, -.36, 1.13), "aim.R": (0, -1, -.1), "staff": (0, -.06, 1), "elbow.R": (-1, .5, -.2), "hand.L": (.20, -.46, 1.34), "aim.L": (0, -.8, -.6), "top.L": (0, -.5, .8), "elbow.L": (1, .3, -.4), "chest": (12, 0, 4), "spine": (8, 0, 2), "hips": (0, -.03, -.15), "head": (-12, 0, -4), "extra": (0, .8, -.05)}, "snap"),
    (14, {"hand.R": (-.27, -.36, 1.14), "aim.R": (0, -1, -.1), "staff": (0, -.06, 1), "elbow.R": (-1, .5, -.2), "hand.L": (.20, -.45, 1.36), "aim.L": (0, -.8, -.5), "top.L": (0, -.5, .8), "elbow.L": (1, .3, -.4), "chest": (10, 0, 4), "spine": (8, 0, 2), "hips": (0, -.03, -.14), "head": (-12, 0, -4), "extra": (0, .7, -.04)}, "io"), (24, {}, "io")], BASE))
A.clip("ShockOrb", 22, keyed([(0, {}, "io"),                                          # hurls the orb from the free hand
    (5, {"hand.L": (.33, .10, 1.42), "aim.L": (.2, .1, 1), "top.L": (0, 1, 0), "elbow.L": (1, .6, -.3), "chest": (-6, 0, 24), "spine": (-2, 0, 10), "hips": (0, .05, -.06), "head": (2, 0, -24), "hand.R": (-.30, -.34, 1.26), "extra": (0, .3, 0)}, "out"),
    (8, {"hand.L": (.06, -.54, 1.42), "fix.L": (1, 0, 0), "aim.L": (-.05, -1, .15), "top.L": (-.4, 0, 1), "elbow.L": (1, .2, -.6), "chest": (8, 0, -22), "spine": (4, 0, -10), "hips": (0, -.08, -.10), "head": (-8, 0, 24), "hand.R": (-.36, -.10, 1.24), "staff": (-.12, .10, 1), "foot.L": (.13, -.20, .10), "extra": (0, .7, 0)}, "snap"),
    (12, {"hand.L": (.08, -.50, 1.46), "fix.L": (1, 0, 0), "aim.L": (-.05, -1, .4), "top.L": (-.4, .2, 1), "elbow.L": (1, .2, -.6), "chest": (6, 0, -18), "spine": (4, 0, -9), "hips": (0, -.07, -.09), "head": (-8, 0, 20), "hand.R": (-.36, -.12, 1.24), "staff": (-.10, .08, 1), "foot.L": (.13, -.20, .10), "extra": (0, .5, 0)}, "io"), (22, {}, "io")], BASE))
A.clip("Blink", 14, keyed([(0, {"hips": (0, -.06, -.26), "hips_r": (18, 0, 6), "chest": (14, 0, 0), "head": (-20, 0, 0), "hand.R": (-.34, -.16, 1.26), "staff": (-.10, .55, .8), "hand.L": (.32, .16, 1.24), "aim.L": (.2, .7, -.3), "foot.L": (.13, -.20, .10), "foot.R": (-.13, .26, .14), "foot_r.R": (34, 0, -10), "extra": (0, 1, -.1)}, "io"),
    (5, {"hips": (0, -.02, -.12), "hips_r": (4, 0, 8), "hand.L": (.34, -.02, 1.24), "extra": (0, -.3, .05)}, "out"), (14, {}, "io")], BASE), wind=(0, 30, 6))
A.clip("Hit", 10, keyed([(0, {}, "io"), (2, {"hips": (.01, .05, -.05), "chest": (-12, 5, -8), "spine": (-6, 0, 0), "head": (12, -8, 6), "hand.L": (.32, -.22, 1.24), "staff": (-.10, .10, 1)}, "snap"), (10, {}, "io")], BASE))
KN = {"hips": (0, .04, -.50), "hips_r": (4, 0, 8), "chest": (20, 0, 4), "spine": (14, 0, 0), "head": (16, 0, 0), "foot.R": (-.13, .28, .15), "foot_r.R": (50, 0, -8), "foot.L": (.13, -.14, .10), "hand.L": (.24, -.30, 1.10), "hand.R": (-.26, -.36, 1.30), "staff": (.05, .12, 1), "extra": (.4, .2, -.25)}
SIDE = {"hips": (.06, .02, -.80), "hips_r": (-10, 78, 24), "spine": (8, 4, 0), "chest": (8, 4, 0), "head": (14, 6, 0), "foot.R": (-.30, .24, .16), "foot_r.R": (40, 60, -10), "knee.R": (-.4, -1, .1), "foot.L": (-.52, .02, .12), "foot_r.L": (20, 70, 0), "knee.L": (-.4, -1, 0), "hand.L": (.20, -.34, 1.30), "hand.R": (-.36, -.30, 1.34), "staff": (.15, .5, .8), "extra": (.8, 0, -.55)}
A.clip("Death", 38, keyed([(0, {}, "io"), (5, {"hips": (0, .04, -.10), "chest": (-12, 4, -8), "head": (14, -6, 6)}, "snap"), (16, KN, "in"), (28, SIDE, "in"), (38, SIDE, "io")], BASE))
finish(A, arm, [body], OUT, MODE, "Arcanist", {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in M.items()})
