"""Wayfarer: travelling arcane marksman. Wind-swept chestnut hair, golden scarf, long teal coat with gold edging, a short cape over one
shoulder, plated focus gauntlet and pauldron on the right arm, tall creased boots. Original design.
blender -b --factory-startup -P build_wayfarer.py -- <output folder> [look|clips|export|blue]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfit import *
import wayfarer_shape as S, paint
import random

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
OUT, MODE = os.path.abspath(args[0]), (args[1] if len(args) > 1 else "look")
reset_scene()
random.seed(3)
C = lambda hex, dark, light, rough=.75, metal=0, glow=0, **k: dict(hex=hex, dark=dark, light=light, rough=rough, metal=metal, glow=glow, **k)
GOLD = ("D9A441", "6E3E14", "FFE79A")
COAT = (("2D5AA6", "141F52", "7FAEEA"), ("1C3468", "0C1238", "4F74B8"), ("35508E", "161C48", "7E9AD6")) if MODE == "blue" else (("1F7480", "0B2C44", "62C3BE"), ("124652", "07182C", "3C8A92"), ("B98A4A", "553016", "EBC98C"))   # "blue": texture for the classic colours
M = paint.palette({
    "skinf": C("E8B793", "8C4A4A", "FFE0C2", .55, flush="E28A74", brush=.12, grain=.03, fold=.18, ao=.55, kind="face", lips="C4796A", lipd="6E3030", lipl="E8A690", shade="B46A54", shadek=.40, cheek="E08A70", cheekk=.42),
    "skin": C("E5B28E", "8A4A48", "FBDABC", .55, flush="DD8670", brush=.16, grain=.04, fold=.24),
    "white": C("F1F1EE", "A9A4AE", "FFFFFF", .35, brush=0, grain=0), "iris": C("D08A2A", "6A3410", "FFD27A", .3, 0, .22, brush=0, grain=0), "pupil": C("24120A", "0E0604", "4A2A18", .3, brush=0), "spark": C("FFFFFF", "E8F0FF", "FFFFFF", .3, 0, .6, brush=0),
    "brow": C("4A2A18", "221008", "7A4A2A", .7), "lash": C("24120E", "100806", "4A2C20", .6),
    "hair": C("3B2117", "150809", "7A4A2A", .5, kind="hair", fold=.18, ao=.55, sky=.14, brush=.14, alt=("54301C", "220E0A", "9C683C"), mid=.84, soft=.24), "hairb": C("33190F", "120608", "693C22", .5, kind="hair", fold=.18, ao=.55, sky=.14, brush=.14), "scalp": C("28140D", "110706", "402316", .8),
    "coat": C(*COAT[0], .8, kind="seam", fold=.32, sky=.20, brush=.26, alt=GOLD), "coatd": C(*COAT[1], .8, kind="seam", fold=.34, sky=.22, brush=.24, alt=GOLD), "lining": C(*COAT[2], .8, fold=.32, brush=.22),
    "gold": C(*GOLD, .32, .75, brush=.22, fold=.45), "scarf": C("B87823", "54200F", "E9B552", .9, fold=.38, sky=.24, ao=.75, brush=.24),
    "shirt": C("E6DCC8", "8E7A80", "FFFAEC", .9, fold=.36, brush=.18), "vest": C("3A3140", "17101E", "766880", .7, kind="weave", fold=.34), "pants": C("3C384A", "181426", "726C84", .9, kind="seam", fold=.24, sky=.18, alt=("5A4A44", "261A1C", "94807A")),
    "leather": C("56301C", "200C0A", "96613A", .5, fold=.42, sky=.22, brush=.34), "leatherd": C("341C12", "140706", "6A4029", .5, fold=.42, sky=.22, brush=.30), "sole": C("2A1C18", "100A0A", "5A4238", .8),
    "steel": C("8894A6", "343C54", "CAD6E6", .36, .8, brush=.26, fold=.55), "dsteel": C("4C5568", "1C2032", "98A6BE", .36, .7, brush=.26, fold=.5), "glow": C("4FE6FF", "189ACC", "D6FFFF", .3, 0, 1.6, brush=0), "paper": C("E8D8B0", "96784E", "FFF6DC", .9),
})
B = anatomy.fit(human_bones())
TAILS = {"TailA": ((.070, .150, 1.03), (.120, .235, .42)), "TailB": ((.165, .040, 1.03), (.275, .070, .44))}
for n, (a, b) in TAILS.items():
    a, b = V(a), V(b)
    for i in range(3):
        f = lambda v: V((-v.x, v.y, v.z))
        B[f"{n}{i + 1}.L"] = (a.lerp(b, i / 3), a.lerp(b, (i + 1) / 3), f"{n}{i}.L" if i else "Hips")
        B[f"{n}{i + 1}.R"] = (f(a.lerp(b, i / 3)), f(a.lerp(b, (i + 1) / 3)), f"{n}{i}.R" if i else "Hips")
SC = [V((-.050, .105, 1.560)), V((-.080, .200, 1.440)), V((-.100, .235, 1.290)), V((-.110, .245, 1.130))]     # loose ends of the scarf, on the side without the cape
for i in range(3): B[f"Scarf{i + 1}"] = (SC[i], SC[i + 1], f"Scarf{i}" if i else "Chest")

m = Outfit(B, M)
TORSO, ARMS = ["Hips", "Spine", "Chest"], SIDES("Clavicle", "UpperArm", "Forearm")
coat, vest, legs, cape = S.coat(), S.vest(), S.breeches(), S.cape()
# ---- skin, shirt, waistcoat
m.put("skin", keep(S.body_mesh(), lambda v: (np.abs(v[:, 0]) < .08) & (v[:, 1] < .06) & (v[:, 2] > 1.42) & (v[:, 2] < 1.66)), ["Chest", "Neck"], power=6)
m.put("shirt", sculpt.trim(*S.shirt(), lambda p: np.maximum(np.maximum(np.maximum(np.abs(p[:, 0]) - .060, 1.335 - p[:, 2]), p[:, 1] + .010), np.maximum(-S.vest_cut(p) - .020, np.where(p[:, 2] < 1.47, p[:, 0] - .022, -1)))), ["Chest", "Neck", "Spine"] + SIDES("Clavicle"), None, .004)
m.trim_line("shirt", S.shirt(), lambda v: (v[:, 2] > 1.44) & (np.abs(v[:, 0]) < .10), .0045, ["Chest", "Neck"])
vest = keep(vest, lambda v: (np.abs(v[:, 0]) < .112) & (v[:, 1] < -.03))
m.put("vest", vest, TORSO, None, .005)
vt = tree(vest); m.trim_line("gold", vest, lambda v: (v[:, 1] < -.03) & (np.abs(v[:, 0]) < .13) & (v[:, 2] > 1.2), .0026, TORSO)
for i in range(6): m.prim("cyl", "gold", spot(vt, .012, 1.075 + i * .046, .003), (.014, .014, .007), TORSO, axis=(0, -1, 0), bevel=.002, seg=12)
# ---- coat: gold bands along every edge; the skirt follows its own bones
rd = rim(coat, lambda v: ~((np.abs(v[:, 0]) > .30) & (v[:, 2] > .95)))
band = lambda d, w: lambda v: np.stack([w - d, (v[:, 0] + v[:, 2]) * .7], 1)
cv, cf = arr(coat[0]), coat[1]
def part(ok):
    f = [q for q in cf if ok(np.mean([cv[i][2] for i in q]), np.mean([abs(cv[i][0]) for i in q]))]; u = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(u)}
    return (cv[u], [tuple(new[i] for i in q) for q in f]), rd[u]
upper, ru = part(lambda z, x: z > 1.075 or x > .34); skirt, rs = part(lambda z, x: z <= 1.085 and x <= .34)
m.put("coat", upper, ["Spine", "Chest"] + ARMS, band(ru, .0125), .010, "lining", power=5, deep=4)
TB = [f"{n}{i}.{s}" for n in TAILS for i in (1, 2, 3) for s in "LR"]
m.put("coat", skirt, ["Hips"] + TB, band(rs, .0135), .009, "lining", power=5, deep=40)
ct = tree(coat)
nk = lambda a, z, r: V((math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r + .012, z))
m.sheet("coatd", [[nk(a, 1.525 + .062 * t + .020 * t * math.cos(math.radians(a - 180)), .088 + .026 * t + .004 * math.sin(a * .09)) for a in np.linspace(48, 312, 45)] for t in np.linspace(0, 1, 7)], .010, ["Chest", "Neck"], power=4)   # stand-up collar
m.tube("gold", [nk(a, 1.590 + .020 * math.cos(math.radians(a - 180)), .114 + .004 * math.sin(a * .09)) for a in np.linspace(48, 312, 45)], [.0045] * 45, ["Chest", "Neck"], sides=6, power=4)
for sg in (1, -1):                                                                    # turned-back lapels
    g = []
    for j in range(15):
        t = j / 14; z = 1.165 + .345 * t; row = []
        for i in range(7):
            x = np.interp(z, [1.12, 1.30, 1.46, 1.56], [.092, .096, .090, .076]) + (.012 + .062 * t ** .8 * (1 - .30 * smooth((t - .82) / .18))) * i / 6
            q = spot(ct, sg * x, z - .02 * i / 6 * t, .007 + .006 * math.sin(math.pi * i / 6)); row.append(q)
        g.append(row if sg < 0 else row[::-1])
    m.sheet("coatd", g, .008, ["Spine", "Chest"] + SIDES("Clavicle"), power=4); last = m.parts[-1]
    m.parts[-1] = last[:6] + ([(.012 - (abs((k % 7) / 6 - (1 if sg < 0 else 0)) * .066), j * .02) for q in range(2) for j in range(15) for k in range(7)],) + last[7:]
# ---- sleeves: turned cuffs, linen and bracer on the left arm, gauntlet and pauldron on the right
for s, sg in (("L", 1), ("R", -1)):
    e, w = B["Forearm." + s][0], B["Hand." + s][0]; fb = ["Forearm." + s, "UpperArm." + s]
    m.tube("coatd", [e.lerp(w, u) for u in (.02, .16, .34, .40)], [(.062, .064), (.073, .075), (.081, .083), (.080, .082)], fb, steps=11, sides=30, hollow=.010, power=7)
    for u, r_ in ((.385, .0835), (.05, .068)): m.ring("gold", e.lerp(w, u), r_, (.0040, .0055), fb, axis=w - e, sides=30, wall=6)
    if s == "L":
        m.tube("shirt", [e.lerp(w, u) for u in (.18, .40, .50, .62)], [(.052, .054), (.057, .060), (.052, .054), (.042, .044)], "Forearm.L", steps=12, sides=22)
        m.tube("leather", [e.lerp(w, u) for u in (.50, .62, .84, 1.03)], [(.050, .051), (.049, .050), (.042, .043), (.036, .037)], "Forearm.L", steps=12, sides=26, hollow=.006)
        for u, r_ in ((.60, .0515), (.76, .0475), (.92, .0425)): m.ring("leatherd", e.lerp(w, u), r_, (.0038, .0090), "Forearm.L", axis=w - e, sides=24, wall=6, p=3); m.prim("box", "gold", e.lerp(w, u) + V((r_ * .72, -r_ * .62, r_ * .30)), (.016, .010, .020), "Forearm.L", bevel=.002)
hf = S.hand_frame()
def glove(v):
    q = v - arr(hf[0]); a = q @ arr(hf[1]); return np.stack([.094 - a - .006 * np.sin(q @ arr(hf[2]) * 90), q @ arr(hf[2])], 1)
m.mats["glove"] = paint.palette({"glove": C("E5B28E", "8A4A48", "FBDABC", .6, kind="seam", brush=.16, grain=.04, fold=.24, alt=("5A3420", "24100C", "A06C44"))})["glove"]
m.put("glove", S.hand_mesh(), ["Hand.L", "Forearm.L"], glove, power=8)
flip = lambda vf: (arr(vf[0]) * [-1, 1, 1], [q[::-1] for q in vf[1]])
m.put("leatherd", flip(S.hand_mesh()), ["Hand.R", "Forearm.R"], power=8)
gm, pm = flip(S.gauntlet_mesh()), flip(S.pauldron_mesh())
m.put("steel", gm, ["Forearm.R"]); m.put("steel", pm, {"UpperArm.R": .62, "Clavicle.R": .38})
E_, W_ = B["Forearm.R"][0], B["Hand.R"][0]; d = (W_ - E_).normalized(); o = V((-.55, -.80, .20)); o = (o - d * o.dot(d)).normalized(); gt = tree(gm)
def on_arm(u, turn=0, lift=0):
    q = Matrix.Rotation(math.radians(turn), 3, d) @ o; c = E_.lerp(W_, u); h = gt.ray_cast(c + q * .2, -q); return (h[0] if h[0] is not None else c + q * .06) + q * lift, q
for u, k in ((.28, 1.0), (.58, .82), (.88, .66)):                                     # focus crystals in gold settings
    c, q = on_arm(u); m.ring("gold", c, .0200 * k, (.0045, .0060), "Forearm.R", axis=q, sides=22, wall=8); m.prim("ball", "glow", c, (.034 * k, .034 * k, .026 * k), "Forearm.R", seg=14)
for tn in (52, -52): m.tube("glow", [on_arm(u, tn, .0008)[0] for u in np.linspace(.16, .98, 22)], [(.0026, .0018)] * 22, "Forearm.R", sides=6)
for u, r_ in ((.115, .078), (.415, .0725), (.715, .0635), (1.035, .0545)): m.ring("gold", E_.lerp(W_, u), r_, (.0032, .0048), "Forearm.R", axis=d, sides=34, wall=6)
hh, tt_, _ = B["Hand.R"]; hd = (tt_ - hh).normalized(); ho = V((-1, 0, 0)); ho = (ho - hd * ho.dot(hd)).normalized(); hd2 = tree(flip(S.hand_mesh()))
for a_, l_, w2 in ((.030, .040, .058), (.064, .034, .066)): m.prim("box", "dsteel", hh + hd * a_ + ho * .021, (.012, w2, l_), "Hand.R", axis=hd, bevel=.005)
m.prim("cyl", "gold", hh + hd * .048 + ho * .028, (.034, .034, .008), "Hand.R", axis=ho, bevel=.002, seg=20); m.prim("ball", "glow", hh + hd * .048 + ho * .032, (.022, .022, .014), "Hand.R", seg=12)
pt = tree(pm); ax = (B["Forearm.R"][0] - B["UpperArm.R"][0]).normalized(); po = V((-.62, -.35, .70)); po = (po - ax * po.dot(ax)).normalized(); c = B["UpperArm.R"][0] + ax * .012
h = pt.ray_cast(c + po * .25, -po); q = h[0] if h[0] is not None else c + po * .09
m.ring("gold", q, .0180, (.0042, .0050), {"UpperArm.R": .62, "Clavicle.R": .38}, axis=po, sides=22, wall=8); m.prim("ball", "glow", q, (.030, .030, .022), {"UpperArm.R": .62, "Clavicle.R": .38}, seg=14)
# ---- cape over the left shoulder with its clasp
rc = rim(cape); m.put("coatd", cape, ["Chest", "Clavicle.L", "UpperArm.L", "Clavicle.R"], band(rc, .0150), .009, "lining", power=3, deep=6)
kt = tree(cape); c = spot(kt, .062, 1.468, .004)
m.prim("cyl", "gold", c, (.050, .050, .010), ["Chest"], axis=(0, -1, .2), bevel=.003, seg=26); m.ring("gold", c + V((0, -.006, .001)), .019, (.0030, .0030), ["Chest"], axis=(0, -1, .2), sides=22, wall=6); m.prim("ball", "glow", c + V((0, -.007, .001)), (.022, .012, .022), ["Chest"], seg=12)
# ---- scarf and its two loose ends
m.put("scarf", S.scarf_mesh(), ["Neck", "Chest"], power=3)
TP = S._curve([tuple(q) for q in SC], 25)
for k, (dx, wd, L_) in enumerate(((0, .050, 1.0), (.062, .040, .80))):
    g = []
    for i in range(25):
        t = i / 24; q = V(TP[int(round(i * L_))]) if L_ < 1 else V(TP[i]); wq = wd * (.62 + .38 * smooth(t * 1.6))
        g.append([q + V((dx + x * wq, .014 * k + .011 * math.cos(x * 5.2 + t * 3 + k) - .006 * x * x, .004 * math.sin(x * 5))) for x in np.linspace(-1, 1, 11)])
    m.sheet("scarf", g, .010, ["Scarf1", "Scarf2", "Scarf3"], power=4)
    for i in range(11): q = g[-1][i]; m.tube("scarf", [q, q + V((.002, .004, -.020)), q + V((.004 * math.sin(i * 2), .006, -.044))], [.0044, .0040, .0018], ["Scarf3"], steps=5, sides=6)
# ---- breeches, belts, pouches, scroll case, boots
m.put("pants", legs, ["Hips"] + SIDES("Thigh", "Shin"), lambda v: np.stack([(.55 - np.abs(np.arctan2(np.abs(v[:, 0]) - .118, -(v[:, 1] - .004)) - 1.75)) * .07, v[:, 2]], 1), .005, power=6)
bt = tree(keep(coat, lambda v: (np.abs(v[:, 0]) < .24) & (v[:, 2] > .90) & (v[:, 2] < 1.25)), vest, legs)
def around(z, off, w, mat, th, dip=0.0, ph=0.0, n=60, rmin=.128):
    G = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n; dv = V((math.sin(a), -math.cos(a), 0)); zc = z + dip * math.cos(a - ph); row = []
        for k in (-1, 0, 1):
            h = bt.ray_cast(V((0, .012, zc + k * w / 2)) + dv * .30, -dv); r_ = max((h[0] - V((0, .012, h[0].z))).length if h[0] is not None else 0, .100 if abs(math.cos(a)) > .8 else rmin); row.append(r_)
        G.append((a, zc, row))
    R_ = np.array([q[2] for q in G]); R_[-1] = R_[0]
    for _ in range(3): R_[1:-1] = np.maximum(R_[1:-1], (R_[:-2] + R_[2:]) / 2) * .6 + (R_[:-2] + R_[2:]) * .2; R_[0] = R_[-1] = (R_[1] + R_[-2]) / 2
    grid = [[V((math.sin(a) * (R_[i].max() * .5 + R_[i][k] * .5 + off), -math.cos(a) * (R_[i].max() * .5 + R_[i][k] * .5 + off) + .012, zc + (k - 1) * w / 2)) for k in range(3)] for i, (a, zc, _) in enumerate(G)]
    m.sheet(mat, grid, th, ["Hips"], power=6); return grid
b1 = around(1.075, .006, .046, "leather", .010); b2 = around(1.030, .012, .026, "leatherd", .008, .034, math.radians(75))
for a in range(20, 341, 20): q = b1[a // 6][1]; n = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); m.prim("cyl", "gold", q + n * .006, (.009, .009, .004), "Hips", axis=n, bevel=.001, seg=10)
q = b1[0][1] + V((0, -.008, 0)); m.ring("gold", q, .027, (.0055, .0050), "Hips", axis=(0, 1, 0), sides=26, wall=8, p=3, squash=.92); m.prim("box", "gold", q + V((0, -.003, 0)), (.006, .006, .050), "Hips", bevel=.002)
for i, sz in ((48, (.062, .034, .066)), (43, (.052, .032, .058))):                    # pouches on the right hip
    q = b2[i][1]; a = math.radians(6 * i); n = V((math.sin(a), -math.cos(a), 0)); c = q + n * (sz[1] * .5 + .004) + V((0, 0, -.034))
    m.prim("box", "leather", c, sz, "Hips", rot=(0, 0, 6 * i), bevel=.011); m.prim("box", "leatherd", c + n * .003 + V((0, 0, sz[2] * .30)), (sz[0] * 1.06, sz[1] * 1.10, sz[2] * .46), "Hips", rot=(0, 0, 6 * i), bevel=.009); m.prim("cyl", "gold", c + n * (sz[1] * .58) + V((0, 0, .008)), (.011, .011, .005), "Hips", axis=n, bevel=.001, seg=12)
q = b2[14][1]; c = q + V((.044, 0, -.030)); ax = V((.10, .55, .55)).normalized()       # scroll case on the left hip
m.prim("cyl", "leather", c, (.060, .060, .170), "Hips", axis=ax, bevel=.006, seg=22); m.prim("cyl", "paper", c + ax * .090, (.046, .046, .022), "Hips", axis=ax, bevel=.003, seg=18)
for k in (-.078, -.020, .070): m.ring("gold" if k != -.020 else "leatherd", c + ax * k, .0315, (.0035, .0070), "Hips", axis=ax, sides=24, wall=6)
bm_, bc, bs = S.rider_mesh(), S.ridercuff_mesh(), S.ridersole_mesh(); fb = ["Foot.L", "Shin.L"]
m.put("leather", bm_, fb, mirror=True, power=8); m.put("leatherd", bc, ["Shin.L", "Thigh.L"], mirror=True, power=8); m.put("sole", bs, "Foot.L", mirror=True)
ft = tree(bm_)
for u, w_ in ((.10, .018), (.34, .018), (.60, .018)):
    m.limb_band("leatherd", ft, (.125, .024, .100), (.119, .000, .380), u, w_, .003, .006, fb, n=30, reach=.14, slant=.006); l = m.parts[-1]
    m.parts.append(([V((-v.x, v.y, v.z)) for v in l[0]], [q[::-1] for q in l[1]], l[2], ["Foot.R", "Shin.R"]) + l[4:])
    z = .100 + .280 * u; h = ft.ray_cast(V((.40, -.012, z)), V((-1, 0, 0))); m.prim("box", "gold", h[0] + V((.007, 0, 0)), (.008, .026, .026), fb, bevel=.002, mirror=True)
# ---- face and wind-swept hair
m.face("hero", "skinf", x=.0362, z=-.0078, w=.0205, h=.0104, tilt=.08, brow_z=.0235, brow_tilt=.12, brow_w=.0225, brow_t=.0036)
rnd = random.uniform
L = m.lock
R = lambda az, z=-.2, turn=0: (math.sin(math.radians(az + turn)), -math.cos(math.radians(az + turn)), z)
m.scalp("scalp", 72, 121, 4)
W_ = (.34, .10, 0)                                                                    # the wind pushes everything to the hero's left
def comb(az, z, turn=0): q = R(az, z, turn); return tuple(a + b for a, b in zip(q, W_))
for i in range(12): L("hairb", 122 + i * 116 / 11, 85 + (i % 2) * 8, (rnd(-.2, .3), .45, -1), .092 + .020 * (i % 3), .021, .010, .12, .9, .006, flick=.36)
for i in range(12): L("hairb", 112 + i * 136 / 11, 60 + (i % 2) * 9, (.2 + rnd(-.3, .3), .5, -1), .120 + .020 * (i % 3), .022, .012, .20, 1.1, .012, flick=.24)
for sg in (1, -1):
    for i in range(7): L("hairb", sg * (52 + i * 12), 70 + (i % 2) * 6, (sg * .10, .20 + .1 * i, -1), .082 + .016 * ((i * 2) % 3), .0185, .010, .18, 1.1, .009, flick=.24)      # over the ears
    for i in range(7): L("hair", sg * (50 + i * 14), 50 + (i % 2) * 9, (sg * .40 + .15, .15 + .12 * i, -1), .112 + .018 * (i % 3), .022, .012, .26, 1.2, .016, flick=.20)
for i in range(16): L("hair", 60 + i * 16, 34 + (i * 5) % 13, comb(60 + i * 16, -.45, rnd(-25, 25)), .132 + .022 * (i % 3), .023, .013, .36, 1.3, .021, flick=.18)
for i in range(15): L("hair", i * 24 + 7, 14 + (i * 7) % 11, comb(i * 24 + 7, -.15, rnd(-25, 25)), .122 + .022 * (i % 3), .024, .013, .36, 1.3, .027, flick=.12)
for i in range(8): L("hair", i * 45, 3 + (i % 2) * 4, comb(i * 45, .1, 20), .092 + .018 * (i % 3), .023, .013, .50, 1.5, .030, flick=.12)
for i, (az, ln, sx) in enumerate(((-60, .112, -.45), (-49, .122, -.40), (-38, .116, -.20), (-28, .106, .15), (-18, .110, .50), (-8, .122, .75), (2, .128, .85), (13, .132, .90), (25, .128, .85), (37, .122, .70), (49, .118, .50), (60, .112, .35))):
    L("hair", az, 51 + (i * 5) % 8, (sx, -.68, -.22), ln, (.0180, .0155)[i % 2], .0100, .60, 1.45, .015, n=11, curl=(.05, -.04)[i % 2])      # fringe swept to the side
for i, (az, sx) in enumerate(((-52, -.6), (-32, -.1), (-12, .6), (10, .8), (32, .8), (54, .7))): L("hair", az, 31 + (i * 7) % 9, (sx, -.68, 0), .130 + .012 * (i % 3), .0215, .012, .62, 1.2, .024, flick=.08)
for i in range(9): L("hair", i * 137.5 + 20, 10 + (i * 7) % 26, comb(i * 137.5 + 20, .4, rnd(-40, 40)), .072 + .016 * (i % 3), .0150, .009, .75, 1.1, .030, flick=.20)
m.ring("gold", V((.1005, .012, 1.760)), .0070, (.0016, .0016), "Head", axis=(.35, 1, 0), sides=14, wall=6)

arm = make_armature(B, "WayfarerRig")
body = m.build("Wayfarer", "Body", arm)
paint.cavity(body)
print("TRIS", sum(len(p.vertices) - 2 for p in body.data.polygons))

# ================================================================ clips
BASE.update({"hips": (.012, .010, -.030), "hips_r": (1, 1, 10), "spine": (1, -1, -2), "chest": (1, -1, -4), "neck": (1, 0, -2), "head": (0, 0, -3),
    "hand.R": (-.30, -.14, 1.085), "elbow.R": (-.6, 1, -.2), "aim.R": (.05, -.50, -.85), "top.R": (.2, -.9, .5), "hand.L": (.315, -.05, 1.055), "elbow.L": (.7, 1, -.2), "aim.L": (0, -.30, -.95), "top.L": (-.2, -1, 0),
    "foot.L": (.140, -.08, .10), "foot_r.L": (0, 0, 10), "foot.R": (-.140, .10, .10), "foot_r.R": (0, 0, -24), "knee.R": (-.4, -1, 0), "knee.L": (.2, -1, 0)})
up = lambda *ds: {k: v for d in ds for k, v in d.items()}
A = Animator(arm, B, [dict(parent="Hips", bones=[f"{n}{i}.{s}" for i in (1, 2, 3)], stiff=52, damp=8, gravity=6, follow=("Thigh." + s, .30 if n == "TailB" else .15)) for n in TAILS for s in "LR"] +
             [dict(parent="Chest", bones=["Scarf1", "Scarf2", "Scarf3"], stiff=42, damp=6, gravity=6, wind=1.3)])
def idle(f):
    a = 2 * math.pi * f / 80
    p = dict(BASE); q = lambda k, *d: p.__setitem__(k, tuple(x + y for x, y in zip(p[k], d)))
    q("hips", .008 * math.sin(a), 0, -.007 * math.sin(2 * a)); q("hips_r", 0, 1.0 * math.sin(a), 1.5 * math.sin(a)); q("chest", 1.8 * math.sin(2 * a + .6), -1.2 * math.sin(a), 0); q("head", -1.2 * math.sin(2 * a + .4), 0, 7 * math.sin(a + .8))
    for s in "LR": q("hand." + s, 0, .004 * math.sin(2 * a), .011 * math.sin(2 * a + .3))
    return p
A.clip("Idle", 80, idle, loop=True, wind=(3, 5, 0))
def arms(u, s, c):                                                                   # c = 1: left leg in front, right hand in front
    f, b = max(0.0, c), max(0.0, -c)
    return {"hand.R": (-.27 + .05 * f, -.12 - .21 * c, 1.15 + .08 * f + .04 * b), "aim.R": (.15, -.9, .05 + .35 * c), "top.R": (.2, 0, 1), "elbow.R": (-.5, 1, -.3),
            "hand.L": (.27 - .05 * b, -.12 + .21 * c, 1.15 + .08 * b + .04 * f), "aim.L": (-.15, -.9, .05 - .35 * c), "top.L": (-.2, 0, 1), "elbow.L": (.5, 1, -.3)}
walk, speed = run_cycle(20, front=.27, back=.42, stance=.32, lift=.29, lean=15, arms=arms)
A.clip("Walk", 20, walk, loop=True, wind=(0, 30, 3))
A.clip("Stop", 11, brake())
print("WALKSPEED", round(speed, 4))
THR = {"hand.R": (-.07, -.53, 1.43), "aim.R": (.02, -1, .10), "top.R": (.1, 0, 1), "elbow.R": (-1, .2, -.7), "fix.R": (1, 0, 0), "hips": (.01, -.05, -.07), "hips_r": (4, 0, 26), "spine": (2, 0, 8), "chest": (2, 0, 12), "neck": (0, 0, -18), "head": (0, 0, -24)}
PULL = {"hand.R": (-.26, -.02, 1.40), "aim.R": (.25, -.75, .75), "top.R": (.4, 0, 1), "elbow.R": (-1, .6, 0), "hand.L": (.18, -.42, 1.36), "aim.L": (-.1, -1, .15), "top.L": (-.3, 0, 1), "elbow.L": (1, .2, -.6), "hips": (0, .04, -.05), "hips_r": (-1, 0, -8), "chest": (-3, 0, -18), "spine": (0, 0, -8), "neck": (0, 0, 10), "head": (2, 0, 16)}
A.clip("Attack", 18, keyed([(0, {}, "io"), (3, PULL, "out"), (6, THR, "snap"), (10, up(THR, {"hand.R": (-.08, -.48, 1.45), "aim.R": (.02, -1, .3)}), "io"), (18, {}, "io")], BASE))
A.clip("Bolt", 22, keyed([(0, {}, "io"), (5, up(PULL, {"hand.R": (-.24, .06, 1.36), "hips": (0, .07, -.10), "chest": (-6, 0, -28), "head": (4, 0, 26)}), "out"),
    (7, up(THR, {"hips": (.02, -.11, -.14), "chest": (8, 0, 18), "spine": (4, 0, 12), "head": (-6, 0, -34), "foot.L": (.14, -.28, .10), "foot.R": (-.15, .20, .13), "foot_r.R": (28, 0, -20), "hand.L": (.36, .10, 1.20), "elbow.L": (.8, 1, 0)}), "snap"),
    (12, up(THR, {"hand.R": (-.08, -.50, 1.45), "aim.R": (.02, -1, .28), "hips": (.02, -.10, -.13), "chest": (6, 0, 16), "spine": (4, 0, 12), "head": (-6, 0, -34), "foot.L": (.14, -.28, .10), "foot.R": (-.15, .20, .13), "foot_r.R": (28, 0, -20), "hand.L": (.36, .10, 1.20)}), "io"), (22, {}, "io")], BASE))
A.clip("Wave", 24, keyed([(0, {}, "io"),
    (5, {"hand.R": (-.20, .02, 1.12), "aim.R": (.3, .4, -.8), "top.R": (0, -1, 0), "hand.L": (.20, .00, 1.12), "aim.L": (-.3, .4, -.8), "top.L": (0, -1, 0), "hips": (0, .05, -.14), "chest": (-4, 0, 0), "spine": (-4, 0, 0), "head": (6, 0, 0)}, "out"),
    (8, {"hand.R": (-.21, -.46, 1.40), "aim.R": (.1, -.6, .9), "top.R": (.3, .6, .6), "elbow.R": (-1, .2, -.6), "hand.L": (.21, -.46, 1.40), "aim.L": (-.1, -.6, .9), "top.L": (-.3, .6, .6), "elbow.L": (1, .2, -.6), "hips": (0, -.09, -.12), "hips_r": (4, 0, 4), "chest": (10, 0, 0), "spine": (6, 0, 0), "head": (-12, 0, 0), "foot.L": (.14, -.24, .10), "foot.R": (-.15, .18, .12), "foot_r.R": (22, 0, -20)}, "snap"),
    (14, {"hand.R": (-.24, -.44, 1.42), "aim.R": (0, -.5, .95), "top.R": (.3, .6, .6), "elbow.R": (-1, .2, -.6), "hand.L": (.24, -.44, 1.42), "aim.L": (0, -.5, .95), "top.L": (-.3, .6, .6), "elbow.L": (1, .2, -.6), "hips": (0, -.08, -.11), "hips_r": (4, 0, 4), "chest": (8, 0, 0), "spine": (6, 0, 0), "head": (-12, 0, 0), "foot.L": (.14, -.24, .10), "foot.R": (-.15, .18, .12), "foot_r.R": (22, 0, -20)}, "io"), (24, {}, "io")], BASE))
A.clip("Shift", 20, keyed([(0, {}, "io"),                                             # winds up low, then bursts forward with the gauntlet out
    (4, {"hips": (0, .02, -.28), "hips_r": (14, 0, -20), "chest": (14, 0, -22), "head": (-18, 0, 26), "hand.R": (-.12, -.20, 1.16), "aim.R": (.8, -.3, -.2), "top.R": (0, 0, 1), "hand.L": (.38, .16, 1.24), "aim.L": (.3, .6, -.4), "foot.L": (.14, -.20, .10), "foot.R": (-.15, .28, .15), "foot_r.R": (38, 0, -14)}, "out"),
    (7, {"hips": (0, -.13, -.12), "hips_r": (18, 0, 24), "chest": (6, 0, 22), "head": (-20, 0, -30), "hand.R": (-.26, -.46, 1.46), "fix.R": (1, 0, 0), "aim.R": (-.2, -1, .2), "top.R": (0, 0, 1), "elbow.R": (-1, .2, -.5), "hand.L": (.36, .22, 1.14), "aim.L": (.3, .7, -.5), "foot.L": (.14, -.30, .10), "foot.R": (-.13, .42, .19), "foot_r.R": (55, 0, -6)}, "snap"),
    (12, {"hips": (0, -.08, -.10), "hips_r": (10, 0, 20), "chest": (4, 0, 16), "head": (-12, 0, -24), "hand.R": (-.26, -.42, 1.42), "fix.R": (1, 0, 0), "aim.R": (-.2, -1, .3), "top.R": (0, 0, 1), "elbow.R": (-1, .2, -.5), "hand.L": (.36, .12, 1.12), "foot.L": (.14, -.22, .10), "foot.R": (-.14, .26, .14), "foot_r.R": (30, 0, -14)}, "io"), (20, {}, "io")], BASE))
A.clip("Blink", 14, keyed([(0, {"hips": (0, -.10, -.30), "hips_r": (24, 0, 8), "chest": (14, 0, -6), "head": (-24, 0, 0), "hand.R": (-.34, .24, 1.18), "aim.R": (-.1, .8, -.4), "top.R": (0, .5, 1), "hand.L": (.34, .22, 1.18), "aim.L": (.1, .8, -.4), "top.L": (0, .5, 1), "foot.L": (.15, -.26, .10), "foot.R": (-.15, .34, .17), "foot_r.R": (45, 0, -10)}, "io"),
    (5, {"hips": (0, -.03, -.16), "hips_r": (6, 0, 12), "hand.R": (-.38, .02, 1.16), "aim.R": (-.3, -.3, -.8), "hand.L": (.38, .02, 1.14), "aim.L": (.3, -.2, -.85), "foot.L": (.15, -.18, .10), "foot.R": (-.15, .22, .12), "foot_r.R": (14, 0, -20)}, "out"), (14, {}, "io")], BASE), wind=(0, 40, 6))
A.clip("Hit", 10, keyed([(0, {}, "io"), (2, {"hips": (.02, .06, -.06), "chest": (-14, 5, -10), "spine": (-6, 0, 0), "head": (14, -8, 6), "hand.R": (-.34, -.18, 1.22), "hand.L": (.34, -.16, 1.20)}, "snap"), (10, {}, "io")], BASE))
DOWN = {"hips": (0, .10, -.80), "hips_r": (-82, 0, 10), "spine": (-4, 0, 4), "chest": (-3, 0, 6), "neck": (4, 0, 10), "head": (2, 0, 22), "hand.R": (-.55, .10, 1.42), "aim.R": (-.9, .1, .2), "elbow.R": (-.3, 1, -.4), "hand.L": (.44, .10, 1.10), "aim.L": (.6, 0, -.7), "elbow.L": (.6, 1, 0),
        "foot.L": (.17, -.82, .13), "foot_r.L": (-62, 0, 22), "knee.L": (.25, -.2, 1), "foot.R": (-.19, -.70, .11), "foot_r.R": (-40, 0, -24), "knee.R": (-.3, -.3, 1)}
A.clip("Death", 34, keyed([(0, {}, "io"), (6, {"hips": (0, .06, -.12), "chest": (-14, 6, -12), "head": (16, -8, 8)}, "snap"),
    (15, {"hips": (0, .05, -.46), "hips_r": (-6, 0, 12), "chest": (18, 0, 6), "spine": (12, 0, 0), "head": (20, 0, 0), "foot.R": (-.16, .24, .14), "foot_r.R": (45, 0, -10), "foot.L": (.15, -.20, .10), "hand.R": (-.32, -.16, 1.06), "hand.L": (.32, -.16, 1.04)}, "in"),
    (25, DOWN, "in"), (28, up(DOWN, {"hips": (0, .10, -.775)}), "out"), (34, DOWN, "io")], BASE))
PAINT = {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in M.items()}
if MODE == "blue":                                                                   # same model and UVs, other coat
    bake([body], OUT, "WayfarerBlue", 2048, PAINT)
    for k in ("MetallicSmoothness", "Emission"): os.remove(f"{OUT}/WayfarerBlue_{k}.png")
else:
    finish(A, arm, [body], OUT, MODE, "Wayfarer", PAINT)
