"""Armorer: night-street gunslinger. Messy black hair, pale face, choker, black tank top, a black jacket slipped down to the elbows,
wide war cargos over heavy boots and a stepped cleaver on the back. Original design.
blender -b --factory-startup -P build_armorer.py -- <output folder> [look|clips|export]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfit import *
import armorer_shape as S, paint
import random

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
OUT, MODE = os.path.abspath(args[0]), (args[1] if len(args) > 1 else "look")
reset_scene()
random.seed(7)
C = lambda hex, dark, light, rough=.75, metal=0, glow=0, **k: dict(hex=hex, dark=dark, light=light, rough=rough, metal=metal, glow=glow, **k)
STEEL = C("A9AFBD", "474B5A", "F6F8FF", .28, .9, brush=.2, fold=.4)
M = paint.palette({
    "skinf": C("E9D3CB", "8E6470", "FFF4EE", .55, flush="E2B0A8", brush=.10, grain=.03, fold=.16, ao=.55, kind="face", lips="B8787A", lipd="6E3440", lipl="E8B4B0", shade="A35A64", shadek=.62, cheek="DDA09C", cheekk=.30, moles=((-.0235, -.0615, .0016),)),
    "skin": C("E6CFC6", "8A606C", "FFF1EA", .55, flush="DDA79E", brush=.14, grain=.04, fold=.24),
    "white": C("EDEBEC", "A08E98", "FFFFFF", .35, brush=0, grain=0), "iris": C("6E2A30", "2A0C12", "B4525A", .3, 0, .12, brush=0, grain=0), "pupil": C("14090C", "080406", "2A1418", .3, brush=0), "spark": C("FFFFFF", "E8F0FF", "FFFFFF", .3, 0, .6, brush=0),
    "brow": C("1C171B", "0C0A0C", "3C343A", .7), "lash": C("120C10", "080608", "2A1E24", .6),
    "hair": C("0F0F14", "030305", "454A5E", .42, kind="hair", fold=.16, ao=.55, sky=.16, brush=.12, alt=("170E11", "060304", "4E383E"), mid=.80, soft=.22),
    "hairb": C("0C0C10", "030304", "2E313D", .48, kind="hair", fold=.16, ao=.55, sky=.12, brush=.12), "scalp": C("0B0B0E", "050506", "15151A", .8),
    "tank": C("151519", "060607", "3C3C46", .9, kind="knit", ribs=64, row=0, ribk=.13, fold=.22, sky=.18, brush=.2),
    "jacket": C("1A1A20", "08080B", "4C4D5A", .55, kind="seam", fold=.28, sky=.20, brush=.24, alt=("121216", "050506", "3A3A45")),
    "collar": C("1C1C22", "08080B", "565764", .5, kind="seam", fold=.32, sky=.22, brush=.24, alt=("6E717E", "2A2B33", "B8BCC8")),
    "lining": C("2C0C11", "0E0406", "5E1E27", .7, fold=.30), "rib": C("121215", "050506", "34343E", .9, kind="knit", ribs=70), "cuff": C("121215", "050506", "36363F", .9, kind="knit", ribs=26),
    "strap": C("141418", "050507", "50505C", .55, brush=.2), "leather": C("0F0F12", "040405", "484852", .32, brush=.2, fold=.36), "red": C("A31D28", "4A0A14", "E85A5E", .7, fold=.3),
    "hazard": C("18181D", "070709", "464652", .6, kind="hazard", pitch=.062, fold=.2, alt=("5E101A", "24060B", "96303A")),
    "pants": C("17171B", "070708", "42424C", .85, kind="seam", fold=.22, sky=.18, brush=.24, alt=("202025", "09090B", "50505A")), "pocket": C("1E1E23", "09090B", "54545F", .85, kind="seam", fold=.30, sky=.20, brush=.24, alt=("141418", "060607", "3E3E48")),
    "steel": STEEL, "dsteel": C("4A4D5A", "1A1B22", "98A0B4", .38, .75, brush=.25, fold=.4), "silver": C("C4C8D2", "5A5E6C", "FFFFFF", .25, .9, brush=.25, fold=.5),
    "glove": C("E6CFC6", "8A606C", "FFF1EA", .6, kind="seam", brush=.14, grain=.04, fold=.24, alt=("18181D", "060608", "5C5C6A")), "nail": C("141418", "060608", "5A5A66", .25),
    "boot": C("121215", "050506", "4E4E5A", .34, fold=.36, sky=.20, brush=.2), "sole": C("18181B", "08080A", "3E3E46", .8), "lace": C("2C2C33", "0E0E12", "7E7E8C", .7), "stitch": C("9A9AA6", "4A4A54", "DADAE2", .7),
    "blade": C("1E2029", "0A0B10", "6A7084", .34, .5, kind="grad", brush=.50, fold=.5, alt=("4E0C18", "1E040A", "A8303E"), mid=.52, soft=.42),
    "edge": C("8D94A6", "383C4A", "E6ECF8", .25, .65, kind="grad", brush=.30, alt=("B02634", "4E0A14", "FF8A90"), mid=.5, soft=.45), "grip": C("1A1A1F", "070709", "50505C", .8),
    "cyan": C("FF3B4A", "8E0E1C", "FFB0B4", .3, 0, 1.3, brush=0), "pink": C("FF2F42", "8E0E1C", "FFA0A8", .4, 0, 1.0, brush=0), "phoned": C("16161B", "060608", "44444E", .5),
})
B = anatomy.fit(human_bones())
for s, sg in (("L", 1), ("R", -1)):                                                   # palm sockets for the weapons
    h, t, _ = B["Hand." + s]
    d = (t - h).normalized(); out = V((sg, 0, 0)); out = (out - d * out.dot(d)).normalized()
    p = h + d * .085 - out * .020
    B["Socket." + s] = (p, p + d * .10, "Hand." + s)
STRAPS = {"StrapA": ((.196, -.062, 1.062), (.262, -.090, .52)), "StrapB": ((.205, .085, 1.060), (.262, .130, .68))}
for n, (a, b) in STRAPS.items():
    a, b = V(a), V(b)
    for i in range(3):
        B[f"{n}{i + 1}.L"] = (a.lerp(b, i / 3), a.lerp(b, (i + 1) / 3), f"{n}{i}.L" if i else "Spine")
        f = lambda v: V((-v.x, v.y, v.z))
        B[f"{n}{i + 1}.R"] = (f(a.lerp(b, i / 3)), f(a.lerp(b, (i + 1) / 3)), f"{n}{i}.R" if i else "Spine")
CH = [V((.186, -.075, 1.030)), V((.222, -.040, .900)), V((.200, .075, 1.020))]        # the chain swings below the belt
B["Chain1"] = (V((.193, 0, 1.030)), V((.222, -.010, .905)), "Hips")
B["Blade"] = (V((-.10, .235, 1.06)), V((-.05, .235, 1.20)), "Chest")

m = Outfit(B, M)
# ---- skin: only what the clothes leave bare
TORSO, ARMS = ["Hips", "Spine", "Chest", "Neck"], SIDES("Clavicle", "UpperArm", "Forearm")
tank, jack, pants = S.tank(), S.jacket(), S.trousers()
def bare(v):
    x, z = np.abs(v[:, 0]), v[:, 2]
    return ((S.top_cut(v) > -.022) & (z > 1.36) & (z < 1.66) & (x < .26)) | ((x > .19) & (z > 1.25))
m.put("skin", keep(S.body_mesh(), bare), TORSO[1:] + SIDES("Clavicle", "UpperArm"), power=6)
hf = S.hand_frame()
def glove(v):                                                                         # fingerless
    q = v - arr(hf[0]); a = q @ arr(hf[1])
    return np.stack([.094 - a - .006 * np.sin(q @ arr(hf[2]) * 90), q @ arr(hf[2])], 1)
m.put("glove", S.hand_mesh(), ["Hand.L", "Forearm.L"], glove, mirror=True, power=8)
# ---- ribbed tank top, choker with a ring, thin necklace
m.put("tank", tank, TORSO + SIDES("Clavicle"), lambda v: np.stack([np.arctan2(v[:, 0], -v[:, 1]) / 6.2832, v[:, 2]], 1), .005)
m.trim_line("rib", tank, lambda v: v[:, 2] > 1.20, .0042, TORSO + SIDES("Clavicle"))
bt, tt, pt = tree(S.body_mesh()), tree(tank), tree(pants)
NK = lambda u: V((0, .0165 - .0165 * u, 1.490 + .185 * u))                            # neck axis
nt = tree(S.head_mesh("young"), S.body_mesh())
g = m.limb_band("leather", nt, NK(0), NK(1), .72, .021, .0030, .0045, ["Neck"], up=(0, -1, 0), slant=.006, n=44, reach=.09)
front = g[0][1]
for i in range(0, 44, 4):
    if i: q = g[i][1]; n = (q - NK(.72)).normalized(); m.prim("cyl", "silver", q + n * .0055, (.0075, .0075, .0110), "Neck", axis=n, seg=8, top=.15)    # spikes
m.ring("silver", front + V((0, -.006, -.011)), .0105, (.0020, .0020), "Neck", axis=(0, 1, .1), sides=20, wall=8)
P = [spot(bt, x, 1.462 + .088 * (abs(x) / .066) ** 1.5, .0028) for x in np.linspace(-.066, .066, 35)]
m.tube("silver", P, [.0016] * len(P), ["Chest", "Neck"], sides=6)
low = min(P, key=lambda q: q.z); m.prim("box", "silver", low + V((0, -.003, -.014)), (.010, .003, .024), "Chest", bevel=.001)
# ---- war cargos: side pockets with flaps, knee darts, webbing, chain
def leg_seam(v):
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    a = np.arctan2(x - .150, -(y - .004))
    return np.stack([np.minimum((.62 - np.abs(a - 1.75)) * .09, 1.0) * np.where(z > .30, 1, 1), z], 1)
LEG = ["Hips"] + SIDES("Thigh", "Shin")
m.put("pants", pants, LEG, leg_seam, .006, power=6)
def box(cy, cz, hy, hz, sg, x0=.12):                                                  # a rectangle on the outside of a leg
    return lambda p: np.maximum(np.maximum(np.abs(p[:, 1] - cy) - hy, np.abs(p[:, 2] - cz) - hz), x0 - sg * p[:, 0])
for s, sg in (("L", 1), ("R", -1)):
    bn = ["Thigh." + s, "Shin." + s]
    m.patch(pants, "pocket", box(-.004, .665, .070, .078, sg), .010, bn, lambda v: np.stack([.060 - np.abs(v[:, 1] + .004), v[:, 2]], 1), .012, puff=.014)
    m.patch(pants, "pocket", box(-.004, .742, .075, .026, sg), .026, bn, lambda v: np.stack([v[:, 2] - .724, v[:, 1]], 1), .010)
    m.patch(pants, "pocket", box(-.012, .405, .050, .052, sg, .15), .008, bn, lambda v: np.stack([.041 - np.abs(v[:, 1] + .012), v[:, 2]], 1), .009, puff=.008)
    m.patch(pants, "pocket", box(-.012, .454, .054, .018, sg, .15), .017, bn, lambda v: np.stack([v[:, 2] - .443, v[:, 1]], 1), .008)
    lt = tree(keep(pants, lambda v: v[:, 0] * sg > .004))
    for y in (-.040, .032):                                                           # snaps on the flaps
        h = lt.ray_cast(V((sg * .5, y, .735)), V((-sg, 0, 0)))
        if h[0] is not None: m.prim("cyl", "silver", h[0] + V((sg * .037, 0, 0)), (.013, .013, .004), "Thigh." + s, axis=(sg, 0, 0), bevel=.001, seg=12)
    a, b = V((sg * .135, .002, .92)), V((sg * .152, -.012, .56))
    for u in ((.36,) if sg > 0 else (.30, .97)):
        g = m.limb_band("strap", lt, a, b, u, .024, .007, .006, ["Thigh." + s, "Shin." + s], slant=.012 * sg, n=40, reach=.2)
        q = g[4 if sg > 0 else 36][1]; n = (q - a.lerp(b, u)).normalized(); m.prim("box", "steel", q + n * .004, (.030, .034, .008), ["Thigh." + s], axis=n, bevel=.003)
m.band("leather", pt, lambda t: (360 * t, 1.030), .042, .010, ["Hips"], n=60, off=.007)
b = m.on(pt, 0, 1.030, .017)
m.prim("box", "silver", b, (.064, .010, .050), "Hips", bevel=.004); m.prim("box", "leather", b + V((0, -.004, 0)), (.044, .010, .030), "Hips", bevel=.003); m.prim("box", "silver", b + V((.004, -.008, 0)), (.040, .005, .006), "Hips", bevel=.001)
for a in list(range(24, 170, 18)) + list(range(-160, -20, 18)):                       # eyelets
    q = m.on(pt, a, 1.030, .013); n = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); m.ring("silver", q, .0058, (.0016, .0016), "Hips", axis=n, sides=10, wall=5)
cv = S._curve([tuple(q) for q in CH], 27)
for i, q in enumerate(cv):
    t = V(cv[min(i + 1, 26)] - cv[max(i - 1, 0)]).normalized(); o = t.cross(V((1, 0, 0))).normalized()
    m.ring("silver", V(q), .0088, (.0023, .0023), ["Chain1"] if 3 < i < 23 else ["Hips", "Chain1"], axis=(o if i % 2 else t.cross(o)), sides=10, wall=5, squash=1.0)
# ---- jacket: dark lining, gathered sleeves, ribbed hem and cuffs
e, w = arr(S.E), arr(S.W); ax = (w - e) / np.linalg.norm(w - e)
def sleeve_seam(v):
    q = np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); u = (q - e) @ ax
    return np.stack([np.where(q[:, 0] > .26, u + .055 + .018 * np.sin(np.arctan2(q[:, 1], .1) * 2), -.05 + (1.20 - q[:, 2]) * .9), q[:, 1]], 1)
m.put("jacket", jack, ["Spine", "Chest"] + ARMS, sleeve_seam, .010, "lining", power=4, deep=6)
jt = tree(jack)
hem = []
for i in range(49):
    a = -118 + 236 * i / 48; d = V((math.sin(math.radians(a)), math.cos(math.radians(a)), 0)); best = None
    for z in np.arange(1.040, 1.13, .006):
        h = jt.ray_cast(V((0, .02, z)), d, .30)
        if h[0] is not None and abs(h[0].x) < .25: best = h[0]; break
    if best is not None: hem.append((best, d))
m.sheet("rib", [[p + d * (.004 + .010 * math.sin(math.pi * (j + .5) / 5)) + V((0, 0, -.034 + .012 * j)) for p, d in hem] for j in range(5)], .010, ["Spine", "Chest"], power=4)
for s, sg in (("L", 1), ("R", -1)):
    E_, W_ = B["Forearm." + s][0], B["Hand." + s][0]
    m.tube("cuff", [E_.lerp(W_, u) for u in (.885, .925, .985, 1.035)], [(.048, .048), (.045, .046), (.040, .041), (.036, .037)], ["Forearm." + s], steps=9, sides=26, hollow=.008)
    m.tube("leather", [E_.lerp(W_, u) for u in (1.02, 1.12)], [(.032, .030), (.030, .027)], ["Forearm." + s, "Hand." + s], steps=4, sides=20, hollow=.004)
    g = m.limb_band("strap", jt, E_, W_, .34, .022, .005, .006, ["Forearm." + s], slant=.008, n=36, reach=.2)
    q = g[33 if sg > 0 else 3][1]; n = (q - E_.lerp(W_, .34)).normalized(); m.prim("box", "steel", q + n * .004, (.028, .030, .007), ["Forearm." + s], axis=n, bevel=.003)
# ---- fold-over collar with a zip edge, buckled straps, silver star and red patch
N_ = S.COLLAR; cv = [V(p) for p in S.collar()[0].tolist()]; rows = [cv[i:i + N_] for i in range(0, len(cv), N_)]; R_ = len(rows)
arm_c = {1: V((.255, .020, 1.24)), -1: V((-.255, .020, 1.24))}
if ((rows[3][19 + 1] - rows[3][19]).cross(rows[4][19] - rows[3][19])).dot(rows[3][19] - arm_c[1 if rows[3][19].x > 0 else -1]) < 0: rows = [r[::-1] for r in rows]
cb = ["Chest"] + SIDES("Clavicle", "UpperArm")
m.sheet("collar", rows, .011, cb, power=4)
last = m.parts[-1]; top = []; under = []
for j in range(R_):
    for i in range(N_):
        s_ = abs(2 * i / (N_ - 1) - 1); dd = min((R_ - 1 - j) * .0105, (1 - s_) * .62)
        top.append((.0065 - dd, i / (N_ - 1) * 1.5)); under.append((.03, 0))
m.parts[-1] = last[:6] + (top + under,)
for i0, wd in ((24, 4), (36, 2)):
    for lo in (1, 0):
        idx = [i0 + k if lo else N_ - 1 - i0 - k for k in range(wd + 1)]; idx = idx if lo else idx[::-1]
        sg = 1 if rows[4][idx[0]].x > 0 else -1; ab = ["UpperArm." + ("L" if sg > 0 else "R"), "Clavicle." + ("L" if sg > 0 else "R"), "Chest"]
        nrm = lambda j, i: ((rows[j][i + 1] - rows[j][i - 1]).cross(rows[min(j + 1, R_ - 1)][i] - rows[max(j - 1, 0)][i])).normalized()
        sgn = 1 if nrm(5, idx[1]).dot(rows[5][idx[1]] - arm_c[sg]) > 0 else -1
        m.sheet("strap", [[rows[j][i] + nrm(j, i) * sgn * .0095 for i in idx] for j in range(1, R_)], .006, cb, power=4)
        q = rows[7][idx[wd // 2]]; n = nrm(7, idx[wd // 2]) * sgn
        m.prim("box", "steel", q + n * .014, (.030 + .004 * wd, .030, .008), ab, axis=n, bevel=.003)
        if wd == 2: q = rows[9][idx[0] + (5 if lo else -5)]; n = nrm(9, idx[0] + (5 if lo else -5)) * sgn; m.prim("box", "red", q + n * .007, (.036, .010, .004), ab, axis=n, bevel=.001)
ct = tree(([tuple(p) for r in rows for p in r], [(j * N_ + i, j * N_ + i + 1, (j + 1) * N_ + i + 1, (j + 1) * N_ + i) for j in range(R_ - 1) for i in range(N_ - 1)]), jack)
def star(n, r0, r1, turn=0):                                                          # star with hollow sides
    return [((r1 if i % 2 else r0) * math.sin(math.pi * i / n + turn), (r1 if i % 2 else r0) * math.cos(math.pi * i / n + turn)) for i in range(2 * n)]
def face_of(x, z, y=-1):
    h = ct.ray_cast(V((x, y, z)), V((0, 1, 0))); n = h[1] if h[1].y < 0 else -h[1]; return h[0], V((n.x * .6, n.y, n.z * .6)).normalized()
def flat_spot(sg, r=.030):                                                            # the smoothest place on this side that looks forward
    best = None
    for x in np.arange(.205, .345, .010):
        for z in np.arange(1.290, 1.372, .009):
            H = [ct.ray_cast(V((sg * x + a, -1, z + b)), V((0, 1, 0))) for a, b in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7), (r * .7, -r * .7), (-r * .7, -r * .7))]
            if any(h[0] is None for h in H): continue
            Y = np.array([h[0].y for h in H]); A_ = np.array([(1, h[0].x, h[0].z) for h in H]); k, *_ = np.linalg.lstsq(A_, Y, rcond=None)
            q = np.abs(A_ @ k - Y).max() * 6 + abs(k[1]) * .02 + abs(k[2]) * .02
            if best is None or q < best[0]: best = (q, x, z)
    return face_of(sg * best[1], best[2])
c, n = flat_spot(1)
m.badge("silver", ct, c, n, star(4, .040, .009), .010, SIDES("UpperArm", "Clavicle") + ["Chest"], rows=4, thick=.003); m.badge("silver", ct, c, n, star(4, .022, .006, math.pi / 4), .011, SIDES("UpperArm", "Clavicle") + ["Chest"], thick=.002)
m.ring("silver", c + n * .014,   .014, (.0020, .0020), SIDES("UpperArm", "Clavicle") + ["Chest"], axis=n, sides=22, wall=6)
c, n = flat_spot(-1)
for k in range(3):                                                                    # patch with three bars
    m.badge("red", ct, c + V((0, 0, .020 - .020 * k)), n, [(-.024, -.0075), (0, -.0075), (.024 - .010 * (k == 1), -.0075), (.024 - .010 * (k == 1), .0075), (0, .0075), (-.024, .0075)], .010, SIDES("UpperArm", "Clavicle") + ["Chest"], rows=2, thick=.001)
# ---- back harness for the cleaver
for face, x0, x1 in ((-1, -.118, .128), (1, -.118, .128)):
    g = []
    for i in range(29):
        t = i / 28; c = V((x0 + (x1 - x0) * t, 0, 1.500 - .40 * t)); row = []
        for k in (-1, 0, 1):
            o = c + V((.014 * k * .85, 0, .014 * k * .52)); h = tt.ray_cast(V((o.x, face, o.z)), V((0, -face, 0)))
            row.append((h[0] if h[0] is not None else V((o.x, face * .09, o.z))) + V((0, face * .006, 0)))
        g.append(row if face < 0 else row[::-1])
    m.sheet("leather", g, .006, ["Spine", "Chest"], power=4)
    if face < 0: q = g[10][1]; m.prim("box", "silver", q + V((0, -.004, 0)), (.040, .008, .034), ["Spine", "Chest"], rot=(0, 58, 0), bevel=.003); m.prim("box", "leather", q + V((0, -.007, 0)), (.026, .007, .020), ["Spine", "Chest"], rot=(0, 58, 0), bevel=.002)
# ---- face: tired red-brown eyes under a heavy fringe
m.face("young", "skinf", x=.0362, z=-.0082, w=.0200, h=.0092, tilt=.10, brow_z=.0225, brow_tilt=.14, brow_w=.0215, brow_t=.0030)
rnd = random.uniform
L = m.lock
m.scalp("scalp", 74, 124, 4)
R = lambda az, z=-.2, turn=0: (math.sin(math.radians(az + turn)), -math.cos(math.radians(az + turn)), z)                      # combed away from the crown
for i in range(12): L("hairb", 122 + i * 116 / 11, 86 + (i % 2) * 9, (rnd(-.3, .3), .4, -1), .108 + .024 * (i % 3), .021, .010, .12, .9, .006, flick=.42)        # nape, tips turn out
for i in range(12): L("hairb", 112 + i * 136 / 11, 62 + (i % 2) * 9, (rnd(-.4, .4), .5, -1), .128 + .022 * (i % 3), .022, .012, .20, 1.1, .012, flick=.24)
for sg in (1, -1):
    for i in range(6): L("hairb", sg * (62 + i * 12), 70 + (i % 2) * 7, (sg * .10, .15 + .1 * i, -1), .100 + .020 * ((i * 2) % 3), .019, .010, .18, 1.1, .009, flick=.26)      # over the ears
    for i in range(6): L("hair", sg * (54 + i * 15), 50 + (i % 2) * 9, (sg * .45, .05 + .12 * i, -1), .134 + .020 * (i % 3), .022, .012, .26, 1.25, .016, flick=.18)
for i in range(16): L("hair", 60 + i * 240 / 15, 34 + (i * 5) % 13, R(60 + i * 16, -.45, rnd(-28, 28)), .142 + .022 * (i % 3), .023, .013, .36, 1.35, .021, flick=.16)
for i in range(15): L("hair", i * 24 + 7, 14 + (i * 7) % 11, R(i * 24 + 7, -.15, rnd(-30, 30)), .128 + .022 * (i % 3), .024, .013, .34, 1.35, .027, flick=.10)          # crown, closes over the scalp
for i in range(7): L("hair", i * 51.4, 3 + (i % 2) * 4, R(i * 51.4, .1, 20), .092 + .018 * (i % 3), .022, .013, .55, 1.5, .030, flick=.12)
F = [(-60, .118, -.30), (-47, .130, -.10), (-35, .122, .18), (-23, .134, .30), (-12, .120, .10), (-2, .142, .34), (8, .124, -.16), (18, .138, -.34), (30, .122, -.12), (42, .134, .16), (56, .120, .34)]
for i, (az, ln, sw) in enumerate(F): L("hair", az, 50 + (i * 5) % 9, (sw, -.75, -.55), ln, (.0175, .0150)[i % 2], .0095, .50, 1.45, .013, n=11, curl=(-.08, .07)[i % 2])            # fringe down to the eyes
for i, (az, sw) in enumerate(((-52, -.8), (-30, -.35), (-10, .30), (12, -.45), (34, .35), (54, .8))): L("hair", az, 30 + (i * 7) % 9, (sw, -.8, -.05), .138 + .012 * (i % 3), .0205, .011, .62, 1.15, .024, curl=(.10, -.10)[i % 2], flick=.06)
for i in range(9): L("hair", i * 137.5 + 20, 10 + (i * 7) % 26, R(i * 137.5 + 20, .5, rnd(-50, 50)), .072 + .016 * (i % 3), .0150, .009, .85, 1.1, .030, flick=.20)       # loose ends on top
L("hair", -14, 56, (.35, -.8, -.6), .182, .0095, .0065, .50, 1.55, .017, n=12, curl=-.05); L("hair", 24, 56, (-.30, -.8, -.6), .172, .0090, .0065, .50, 1.5, .017, n=12, curl=.05)      # two strands across the eyes
for sg in (1, -1): L("hair", sg * 70, 66, (sg * .1, -.35, -1), .165, .0125, .008, .28, 1.2, .012, n=11, flick=.10)
for sg, k in ((1, 0), (1, 1), (-1, 0)): m.ring("silver", V((sg * .1005, .012 + k * .008, 1.760 + k * .014)), .0075, (.0016, .0016), "Head", axis=(.35 * sg, 1, 0), sides=14, wall=6)
for k in range(5): m.ring("silver", V((-.1010, .012, 1.746 - .0085 * k)), .0046, (.0011, .0011), "Head", axis=(1, .2, 0) if k % 2 else (0, 1, 0), sides=8, wall=5)
m.prim("box", "silver", V((-.1010, .012, 1.700)), (.0045, .0035, .018), "Head", bevel=.001)
# ---- loose webbing from the jacket hem, steel loops at the ends
for n, (a, b2) in STRAPS.items():
    a, b2 = V(a), V(b2); L = (b2 - a).length; N_ = 26 if n == "StrapA" else 18; wd = .027 if n == "StrapA" else .021
    for s, sg in (("L", 1), ("R", -1)):
        g = []
        for i in range(N_ + 1):
            t = i / N_; c = a.lerp(b2, t) + V((.012 * math.sin(math.pi * t), .008 * math.sin(5 * t), 0))
            g.append([V((sg * (c.x - .003 * abs(k)), c.y + k * wd, c.z)) for k in (-1, -.5, 0, .5, 1)])
        m.sheet("hazard", g, .007, [f"{n}{q}.{s}" for q in (1, 2, 3)], power=4)
        e2 = V((sg * b2.x, b2.y, b2.z - .012))
        m.ring("steel", e2, wd * 1.12, (.0042, .0050), f"{n}3.{s}", axis=(1, 0, 0), sides=18, wall=8, p=2.6)
        m.prim("box", "dsteel", (sg * a.x, a.y, a.z + .004), (.014, wd * 2.3, .034), "Spine", bevel=.005); m.prim("box", "steel", (sg * (a.x + .006), a.y, a.z + .004), (.008, wd * 1.3, .016), "Spine", bevel=.003)
# ---- heavy boots
bm_, bs = S.boot_mesh(), S.bootsole_mesh()
m.put("boot", bm_, ["Foot.L", "Shin.L"], mirror=True, power=8); m.put("sole", bs, "Foot.L", mirror=True)
ft = tree(bm_); lace = lambda x, y, z, d: (lambda h: h[0] + h[1] * (.0025 if h[1].dot(d) < 0 else -.0025) if h[0] is not None else None)(ft.ray_cast(V((x, y, z)) - d * .2, d))
for i in range(6):                                                                    # laces up the instep
    t = i / 5; c = V((.128 - .003 * t, -.104 + .072 * t, .115 + .075 * t)); d = V((0, .45 + .35 * t, -.8 + .35 * t)).normalized()
    row = [q for q in (lace(c.x + x, c.y + abs(x) * .35, c.z, d) for x in np.linspace(-.023, .023, 9)) if q]
    m.tube("lace", row, [(.0040, .0026)] * len(row), ["Foot.L", "Shin.L"], sides=6, mirror=True)
    for q in (row[0], row[-1]): m.prim("ball", "silver", q, (.0085, .0085, .0085), ["Foot.L", "Shin.L"], seg=8, mirror=True)
for u, w_ in ((.20, .020), (.42, .020)):
    g = m.limb_band("leather", ft, (.125, .024, .100), (.125, .021, .320), u, w_, .004, .006, ["Shin.L", "Foot.L"], n=30, reach=.12, up=(0, -1, 0)); m.parts.append(([V((-v.x, v.y, v.z)) for v in m.parts[-1][0]], [q[::-1] for q in m.parts[-1][1]], "leather", ["Shin.R", "Foot.R"]) + m.parts[-1][4:])
    q = g[7][1] if g[7][1].x > .13 else g[23][1]; n = (q - V((.125, .022, q.z))).normalized(); m.prim("box", "silver", q + n * .004, (.022, .026, .007), ["Shin.L", "Foot.L"], axis=n, bevel=.002, mirror=True)
# ---- cleaver on the back: stepped tip, three holes, wrapped grip
O, D = V((-.150, .245, .965)), V((.355, .030, 1.0)).normalized(); Wd = D.cross(V((0, 1, 0))).normalized(); Nn = Wd.cross(D).normalized()
at = lambda l, w, n=0: O + D * l + Wd * w + Nn * n
line = [(.30, -.050), (.30, .058), (.44, .066), (.95, .078), (1.02, .078), (1.055, .046), (1.21, .050), (1.355, -.030), (1.30, -.050), (.80, -.056)]
def inner(k):
    P = [V((a, b)) for a, b in line]; n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; e1, e2 = (b - a).normalized(), (c - b).normalized()
        nv = V((-(e1 + e2).y, (e1 + e2).x)); nv = nv.normalized(); s = 1 / max(.45, nv.dot(V((-e1.y, e1.x))))
        out.append(b + nv * k * s)
    cen2 = sum(P, V((0, 0))) / n
    if sum((q - cen2).length for q in out) > sum((q - cen2).length for q in P): out = [2 * b - q for b, q in zip(P, out)]
    return out
I1, I2 = inner(.012), inner(.018); T = .0125; n = len(line); g01 = lambda l: (l - .30) / 1.05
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
    for l in np.linspace(.328, 1.31, 40):                                             # flat of the blade as a clean grid
        ys = []
        for i in range(N_):
            p, q = i2[i], i2[(i + 1) % N_]
            if (p.x - l) * (q.x - l) <= 0 and abs(p.x - q.x) > 1e-6: ys.append(p.y + (q.y - p.y) * (l - p.x) / (q.x - p.x))
        if len(ys) >= 2: rowz.append((l, min(ys), max(ys)))
    vs = [at(l, a + (b - a) * k / 8, sd * T * .86) for l, a, b in rowz for k in range(9)]; fs = [(i * 9 + k, i * 9 + k + 1, i * 9 + k + 10, i * 9 + k + 9) for i in range(len(rowz) - 1) for k in range(8)]
    if (V(vs[1]) - V(vs[0])).cross(V(vs[9]) - V(vs[0])).dot(Nn * sd) < 0: fs = [q[::-1] for q in fs]
    m.trust = True; m.add(vs, fs, "blade", "Blade", pat=[(k / 8, g01(l)) for l, a, b in rowz for k in range(9)]); m.trust = False
    for l in (.86, .94, 1.02):
        c = at(l, .018, sd * T * .84); m.prim("cyl", "phoned", c, (.030, .030, .006), "Blade", axis=Nn, seg=6); m.ring("dsteel", c + Nn * sd * .002, .0165, (.0032, .0032), "Blade", axis=Nn, sides=12, wall=6)
    m.tube("pink", [at(l, -.020 + .004 * math.sin(l * 9), sd * (T * .86 + .0006)) for l in np.linspace(.36, .80, 14)], [(.0030, .0014)] * 14, "Blade", sides=6)
m.tube("grip", [at(l, 0) for l in np.linspace(.03, .27, 25)], [(.0175 + .0022 * (i % 2), .0145 + .0022 * (i % 2)) for i in range(25)], "Blade", sides=14)
m.prim("box", "dsteel", at(.285, .004), (.030, .140, .036), "Blade", bevel=.007) if False else m.tube("dsteel", [at(.268, 0), at(.285, 0), at(.312, 0)], [(.030, .020), (.064, .021), (.058, .017)], "Blade", steps=6, sides=20, p=4)
m.ring("steel", at(.008, 0), .024, (.0055, .0055), "Blade", axis=Nn, sides=22, wall=8)
m.tube("red", [at(.012, -.024), at(-.02, -.040, .010), at(-.075, -.046, .014), at(-.12, -.034, .010)], [(.004, .010), (.003, .013), (.003, .012), (.002, .006)], "Blade", steps=12, sides=8)
m.prim("box", "dsteel", at(.52, .006, -.034), (.075, .040, .110), ["Chest"], axis=D, bevel=.010); m.prim("box", "cyan", at(.52, .046, -.030), (.010, .012, .050), ["Chest"], axis=D, bevel=.002)

arm = make_armature(B, "ArmorerRig")
body = m.build("Armorer", "Body", arm)
paint.cavity(body)
from collections import Counter
cnt = Counter()
for p in body.data.polygons: cnt[body.data.materials[p.material_index].name] += len(p.vertices) - 2
print("PARTS", cnt.most_common(16))
print("TRIS", sum(len(p.vertices) - 2 for p in body.data.polygons), "VERTS", len(body.data.vertices))

# ================================================================ clips
READY = {  # weapons low and ready, weight on the back leg
    "hips": (.018, .015, -.035), "hips_r": (2, 1.5, 14), "spine": (2, -1, -3), "chest": (3, -1, -4), "neck": (2, 0, -3), "head": (1, 0, -4),
    "hand.R": (-.30, -.19, 1.115), "elbow.R": (-.7, 1, -.2), "aim.R": (.16, -.80, -.55), "top.R": (0, -.4, 1),
    "hand.L": (.31, -.10, 1.075), "elbow.L": (.8, 1, -.2), "aim.L": (-.05, -.62, -.78), "top.L": (0, -1, .5),
    "foot.L": (.150, -.10, .10), "foot_r.L": (0, 0, 10), "foot.R": (-.150, .12, .10), "foot_r.R": (0, 0, -28), "knee.R": (-.45, -1, 0), "knee.L": (.2, -1, 0),
}
BASE.update(READY)
AIM_R = {"hand.R": (-.09, -.50, 1.435), "aim.R": (.01, -1, .015), "top.R": (0, 0, 1), "elbow.R": (-1, .25, -.75), "fix.R": (1, 0, 0),
         "hips": (.01, -.03, -.05), "hips_r": (3, 0, 24), "spine": (1, 0, 8), "chest": (0, 0, 10), "neck": (0, 0, -18), "head": (0, 3, -20)}
AIM_L = {"hand.L": (.13, -.48, 1.40), "aim.L": (-.02, -1, .01), "top.L": (0, 0, 1), "elbow.L": (1, .25, -.75), "fix.L": (1, 0, 0)}
A = Animator(arm, B, [dict(parent="Hips", bones=[f"{n}{i}.{s}" for i in (1, 2, 3)], stiff=46, damp=7.5, gravity=7, follow=("Thigh." + s, .35)) for n in STRAPS for s in "LR"] +
             [dict(parent="Hips", bones=["Chain1"], stiff=30, damp=5, gravity=9)])
up = lambda *ds: {k: v for d in ds for k, v in d.items()}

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
print("WALKSPEED", round(speed, 4))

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

import weapons
if MODE in ("look", "clips"):
    guns = weapons.build_all(M)
    for sock, g in (("Socket.R", "Longsight"), ("Socket.L", "Leech")): weapons.hold(guns[g], arm, B, sock, 1 if sock.endswith("R") else .8)
    for n, o in guns.items(): o.hide_render = n not in ("Longsight", "Leech")
if MODE == "look":
    arm.animation_data.action = bpy.data.actions["Idle"]
    cam, tg = stage()
    P = []
    for i, t in enumerate((0, 35, 90, 180)):
        P.append(f"{OUT}/_a{i}.png"); shoot(cam, tg, P[-1], t, frame=0)
    contact(P, f"{OUT}/armorer_look.png", 4)
    P = []
    for i, t in enumerate((0, 32, -40)):
        P.append(f"{OUT}/_b{i}.png"); shoot(cam, tg, P[-1], t, 6, scale=.95, at=(0, 0, 1.62), frame=0)
    contact(P, f"{OUT}/armorer_face.png", 3)
elif MODE == "clips":
    cam, tg = stage()
    names = list(A.clips)
    film(cam, tg, arm, {k: A.clips[k] for k in names[:6]}, OUT, "armorer_clips1")
    film(cam, tg, arm, {k: A.clips[k] for k in names[6:]}, OUT, "armorer_clips2")
elif MODE == "export":
    bake([body], OUT, "Armorer", 2048, {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in M.items()})
    export(f"{OUT}/Armorer.fbx", [arm, body])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/Armorer.blend", compress=True)
