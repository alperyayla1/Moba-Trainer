"""Armorer: night-street gunslinger. Messy black hair, pale face, choker, black tank top, a black jacket slipped down to the elbows,
wide war cargos over heavy boots and a stepped cleaver on the back. Original design.
blender -b --factory-startup -P build_armorer.py -- <output folder> [look|clips|export]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfit import *
import armorer_shape as S, armorer_head as H, paint, unwrap
import random, time
T0 = time.time()

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
OUT, MODE = os.path.abspath(args[0]), (args[1] if len(args) > 1 else "look")
reset_scene()
random.seed(7)
C = lambda hex, dark, light, rough=.75, metal=0, glow=0, **k: dict(hex=hex, dark=dark, light=light, rough=rough, metal=metal, glow=glow, **k)
STEEL = C("A9AFBD", "474B5A", "F6F8FF", .28, .9, brush=.2, fold=.4)
BLK = dict(fold=.17, sky=.24, ao=.75, brush=.16, grain=.05)
M = paint.palette({**H.PAINT,
    "skin": C("DDCBC7", "93717B", "EFE2DE", .70, lift=.08, brush=.05, grain=0, fold=.16, ao=.55, sky=.12),
    "tank": C("101013", "030304", "2F3039", .82, kind="seam", alt=("0D0D10", "030304", "2A2B33"), bump=dict(grain=.6), **BLK),
    "jacket": C("1B1C20", "050506", "50525C", .66, kind="seam", wear=.24, alt=("1A1B20", "050506", "4E505B"), bump=dict(crease=.55, size=13, grain=.7), **BLK),
    "collar": C("1F2024", "060607", "585B66", .60, kind="seam", wear=.30, alt=("2F3138", "0B0B0E", "7E828F"), bump=dict(crease=.30, size=11, grain=.6), **BLK),
    "lining": C("5A5C66", "1E1F25", "A6A9B6", .75, fold=.34, ao=.9, bump=dict(crease=.7, size=15)), "rib": C("131317", "040405", "3C3D47", .9, kind="knit", ribs=92, bump=dict(rib=1.6), **BLK), "cuff": C("131317", "040405", "3C3D47", .9, kind="knit", ribs=30, bump=dict(rib=1.6), **BLK),
    "strap": C("141418", "050507", "5C5D69", .50, wear=.25, bump=dict(brush=1), **BLK), "leather": C("0D0D10", "030304", "3E3F48", .42, wear=.12, bump=dict(brush=.5, grain=.6), **BLK), "red": C("C4121F", "5A050C", "FF4A50", .60, wear=.15, fold=.3, brush=.45, grain=.25, bump=dict(grain=1)),
    "hazard": C("202127", "08080A", "5C5E6A", .6, kind="hazard", pitch=.062, fold=.2, alt=("7E1320", "2E060C", "C4323E"), bump=dict(brush=1)),
    "pants": C("19191C", "050506", "47484F", .88, kind="seam", wear=.10, alt=("202024", "070708", "52535B"), bump=dict(crease=.55, size=12, grain=1), **BLK), "pocket": C("202125", "070709", "5E5F69", .85, kind="seam", wear=.26, alt=("1B1B1F", "060607", "54555E"), bump=dict(crease=.6, size=16, grain=1), **BLK),
    "steel": C("9CA2B0", "3A3D49", "F4F6FF", .30, .85, brush=.3, fold=.5, bump=dict(brush=.8)), "dsteel": C("3C3F4A", "121318", "8E96A8", .36, .7, brush=.3, fold=.5, bump=dict(brush=.8)), "silver": C("C2C5CE", "4C4F5B", "FFFFFF", .28, .8, brush=.35, fold=.6, bump=dict(brush=.8)),
    "emblem": C("9FA1AC", "34353E", "EDEEF4", .45, .35, brush=.9, grain=.5, fold=.7, bump=dict(brush=2.2)),
    "glove": C("DDCBC7", "93717B", "EFE2DE", .66, kind="seam", brush=.05, grain=0, fold=.24, alt=("131317", "040405", "50515C"), bump=dict(seam=0, grain=.3)),
    "boot": C("0F0F12", "030304", "4A4B55", .44, wear=.18, bump=dict(crease=.5, size=20, grain=.7), **BLK), "sole": C("1A1A1D", "070708", "4A4A52", .8), "lace": C("33343B", "0E0E12", "8C8D99", .7),
    "blade": C("20222B", "08090D", "7C849A", .32, .5, kind="grad", brush=.55, fold=.5, alt=("4A0A1A", "180208", "A02C44"), mid=.62, soft=.40, bump=dict(brush=1.2)),
    "edge": C("7E8598", "2C303C", "DCE2F0", .22, .65, kind="grad", brush=.30, alt=("8E1428", "36040C", "E0506A"), mid=.5, soft=.45), "grip": C("151519", "050506", "50505C", .8, bump=dict(brush=1.5)),
    "cyan": C("FF3B4A", "8E0E1C", "FFB0B4", .3, 0, 1.3, brush=0), "pink": C("FF2F42", "8E0E1C", "FFA0A8", .4, 0, 1.0, brush=0), "phoned": C("16161B", "060608", "44444E", .5),
})
ramp_ = sculpt.ramp
B = anatomy.fit(human_bones())
for s, sg in (("L", 1), ("R", -1)):                                                   # palm sockets for the weapons
    h, t, _ = B["Hand." + s]
    d = (t - h).normalized(); out = V((sg, 0, 0)); out = (out - d * out.dot(d)).normalized()
    p = h + d * .085 - out * .020
    B["Socket." + s] = (p, p + d * .10, "Hand." + s)
STRAPS = {"StrapA": ((.212, -.070, 1.058), (.285, -.112, .53)), "StrapB": ((.205, .100, 1.058), (.268, .146, .66))}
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
TORSO, ARMS, LEG = ["Hips", "Spine", "Chest", "Neck"], SIDES("Clavicle", "UpperArm", "Forearm"), ["Hips"] + SIDES("Thigh", "Shin")
# ---- face and hair (armorer_head.py), bare shoulders, fingerless gloves
H.face(m); H.hair(m); H.enlarge(m)
tank, jack, pants = S.tank(), S.jacket(), S.trousers(); bt, tt, pt, jt = tree(S.body_mesh()), tree(tank), tree(pants), tree(jack)
sv, sf = S.body_mesh(); sv = arr(sv) - sculpt.normals(sv, sf) * (.009 * ramp_(-S.top_cut(arr(sv)), .004, .022))[:, None]     # skin stays under the cloth
m.put("skin", keep((sv, sf), lambda v: (np.abs(v[:, 0]) > .108) & (v[:, 2] > 1.24) & ((np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1) - S.A) @ S.AX < .200)), TORSO[1:] + SIDES("Clavicle", "UpperArm"), power=6)
hf = S.hand_frame()
def glove(v):
    q = v - arr(hf[0]); a = q @ arr(hf[1]); return np.stack([.094 - a - .006 * np.sin(q @ arr(hf[2]) * 90), q @ arr(hf[2])], 1)
m.put("glove", S.hand_mesh(), ["Hand.L", "Forearm.L"], glove, mirror=True, power=8)
# ---- top with a standing neck, seams across the chest, choker with a clasp
def top_seam(v):
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; front = z - (1.438 + .072 * np.clip(x / .13, 0, 1.4) ** 2.2); back = z - 1.43; u = np.where(y < 0, front, back); return np.stack([u, v[:, 0]], 1)
m.put("tank", tank, TORSO + SIDES("Clavicle"), top_seam, .005)
m.trim_line("strap", tank, lambda v: v[:, 2] > 1.10, .0036, TORSO + SIDES("Clavicle")); m.trim_line("strap", tank, lambda v: v[:, 2] < 1.10, .0034, ["Hips", "Spine"])
NK = lambda u: V((0, .0165 - .0165 * u, 1.490 + .185 * u)); nt = tree(m.face_mesh)
g = m.limb_band("leather", nt, NK(0), NK(1), .625, .0235, .0030, .0050, ["Neck"], up=(0, -1, 0), slant=.004, n=56, reach=.09)
for i in range(4, 56, 4):
    q = g[i][1]; n = (q - NK(.625)).normalized(); m.prim("box", "silver", q + n * .0045, (.0090, .0090, .0050), "Neck", axis=n, bevel=.0015)
q = g[0][1]; m.prim("box", "silver", q + V((0, -.0050, 0)), (.034, .0050, .0300), "Neck", bevel=.0022); m.prim("box", "leather", q + V((0, -.0072, 0)), (.022, .0040, .0190), "Neck", bevel=.0015); m.prim("box", "silver", q + V((0, -.0092, 0)), (.0055, .0030, .0240), "Neck", bevel=.0010)
for sg in (1, -1): m.ring("silver", q + V((sg * .0215, .001, 0)), .0085, (.0019, .0019), "Neck", axis=(sg * .5, -1, 0), sides=18, wall=6)
# ---- war cargos: panels, big side pockets with flaps, knee patches, webbing, chain
def leg_seam(v):
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; a = np.arctan2(x - .150, -(y - .004)); side = (.62 - np.abs(a - 1.75)) * .09; k1 = z - (.640 + .02 * np.cos(a)); k2 = .440 + .02 * np.cos(a) - z
    knee = np.where(np.abs(k1) < np.abs(k2), k1, k2); u = np.where((np.abs(a) < 1.05) & (np.abs(knee) < np.abs(side)), -knee, side)
    return np.stack([u, np.where(u == side, z, a * .12)], 1)
m.put("pants", pants, LEG, leg_seam, .006, power=6)
def pocket(sg, cy, cz, hy, hz, lift, puff, bones, ny=15, nz=17, slope=0.0):           # clean, padded shape that rests on the folds
    t = tree(keep(pants, lambda v: v[:, 0] * sg > .004)); ys, zs = np.linspace(-1, 1, ny), np.linspace(-1, 1, nz); X = np.zeros((nz, ny))
    for j, z in enumerate(zs):
        for i, y in enumerate(ys):
            h = t.ray_cast(V((sg * .5, cy + y * hy, cz + z * hz)), V((-sg, 0, 0))); X[j, i] = h[0].x * sg if h[0] is not None else np.nan
    X = np.where(np.isnan(X), np.nanmin(X), X); Q = X.copy()
    for _ in range(10): p = np.pad(Q, 1, "edge"); Q = np.maximum(Q * .3, 0) + .7 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
    Q += np.clip((X - Q).max() * .55, 0, .012); vs, pa = [], []
    for j in range(-1, nz + 1):
        for i in range(-1, ny + 1):
            jj, ii = min(max(j, 0), nz - 1), min(max(i, 0), ny - 1); y, z = ys[ii], zs[jj]; edge = i in (-1, ny) or j in (-1, nz); r = max(0, abs(y) + abs(z) - 1.80) * .5       # cut corners
            d = min(1 - abs(y), (1 - abs(z)) * hz / hy); f = np.clip(d / .45, 0, 1); f = f * f * (3 - 2 * f)
            vs.append((sg * (Q[jj, ii] + (-.016 if edge else lift + puff * f)), cy + y * hy * (1 - r * .5), cz + z * hz * (1 - r * .4) + slope * y * hy)); pa.append((min((1 - abs(y)) * hy, (1 - abs(z)) * hz) - .010 if not edge else -.03, y * hy + z * hz))
    n = ny + 2; fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(nz + 1) for i in range(ny + 1)]; m.trust = True; m.add(vs, fs if sg > 0 else [q[::-1] for q in fs], "pocket", bones, pat=pa); m.trust = False
for s, sg in (("L", 1), ("R", -1)):
    bn = ["Thigh." + s, "Shin." + s]
    pocket(sg, -.004, .640, .064, .092, .012, .018, bn); pocket(sg, -.004, .728, .070, .032, .030, .004, bn, nz=9)
    pocket(sg, -.012, .395, .046, .058, .010, .012, bn, 11, 13); pocket(sg, -.012, .450, .051, .021, .021, .003, bn, 11, 7)
    lt = tree(keep(pants, lambda v: v[:, 0] * sg > .004))
    for y in (-.044, .036):
        h = tree(m.parts[-3 if y < 0 else -4][:2]).ray_cast(V((sg * .5, y, .716)), V((-sg, 0, 0)))
        if h[0] is not None: m.prim("cyl", "silver", h[0] + V((sg * .001, 0, 0)), (.015, .015, .005), "Thigh." + s, axis=(sg, 0, 0), bevel=.0015, seg=14)
    a, b = V((sg * .135, .002, .92)), V((sg * .152, -.012, .56))
    for u in ((.34,) if sg > 0 else (.28, .98)):
        g = m.limb_band("strap", lt, a, b, u, .026, .007, .006, ["Thigh." + s, "Shin." + s], slant=.012 * sg, n=48, reach=.2)
        q = g[5 if sg > 0 else 43][1]; n = (q - a.lerp(b, u)).normalized(); m.prim("box", "silver", q + n * .004, (.032, .036, .008), ["Thigh." + s], axis=n, bevel=.003); m.prim("box", "strap", q + n * .007, (.020, .022, .008), ["Thigh." + s], axis=n, bevel=.002)
m.band("leather", pt, lambda t: (360 * t, 1.022), .042, .010, ["Hips"], n=72, off=.007)
b = m.on(pt, 0, 1.020, .018)
m.prim("box", "silver", b, (.068, .010, .052), "Hips", bevel=.004); m.prim("box", "leather", b + V((0, -.004, 0)), (.048, .010, .032), "Hips", bevel=.003); m.prim("box", "silver", b + V((.004, -.008, 0)), (.044, .005, .006), "Hips", bevel=.001)
for a in list(range(24, 170, 15)) + list(range(-160, -20, 15)):
    q = m.on(pt, a, 1.022, .013); n = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); m.ring("silver", q, .0058, (.0016, .0016), "Hips", axis=n, sides=10, wall=5)
cv = S._curve([tuple(q) for q in CH], 27)
for i, q in enumerate(cv):
    t = V(cv[min(i + 1, 26)] - cv[max(i - 1, 0)]).normalized(); o = t.cross(V((1, 0, 0))).normalized()
    m.ring("silver", V(q), .0088, (.0023, .0023), ["Chain1"] if 3 < i < 23 else ["Hips", "Chain1"], axis=(o if i % 2 else t.cross(o)), sides=10, wall=5)
# ---- jacket: panels, ribbed hem and cuffs
e, w = arr(S.E), arr(S.W); ax = (w - e) / np.linalg.norm(w - e)
def jacket_seam(v):
    q = np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); u = (q - e) @ ax; hole = q[:, 0] - (.236 + .10 * (q[:, 2] - 1.2)); elbow = u - .012; side = np.where(q[:, 1] < .03, .172 - q[:, 0], 1)
    c = np.stack([hole, elbow, side], 1); k = np.abs(c).argmin(1); d = np.take_along_axis(c, k[:, None], 1)[:, 0]
    return np.stack([np.where(k == 0, d, np.where(k == 1, -d, -d)), np.where(k == 1, np.arctan2(q[:, 1], .1) * .06, q[:, 2])], 1)
m.put("jacket", jack, ["Spine", "Chest"] + ARMS, jacket_seam, .009, "lining", power=4, deep=7)
hem = []
for i in range(97):
    a = -126 + 252 * i / 96; d = V((math.sin(math.radians(a)), math.cos(math.radians(a)), 0)); best = None
    for z in np.arange(1.040, 1.13, .005):
        h = jt.ray_cast(V((0, .02, z)), d, .30)
        if h[0] is not None and abs(h[0].x) < .25: best = h[0]; break
    if best is not None: hem.append((V((best.x, best.y, 1.062)), d))
m.sheet("rib", [[p + d * (.001 + .011 * math.sin(math.pi * (j + .6) / 8)) + V((0, 0, -.044 + .0075 * j)) for p, d in hem] for j in range(8)], .010, ["Spine", "Chest"], power=4)
top = m.parts[-1]; n_ = len(hem); m.parts[-1] = top[:6] + ([(i / n_ * 1.0, j / 8) for j in range(8) for i in range(n_)] * 2,) + top[7:]
for s, sg in (("L", 1), ("R", -1)):
    E_, W_ = B["Forearm." + s][0], B["Hand." + s][0]
    m.tube("cuff", [E_.lerp(W_, u) for u in (.850, .880, .950, 1.030)], [(.046, .046), (.045, .046), (.041, .042), (.036, .037)], ["Forearm." + s], steps=12, sides=36, hollow=.007)
    m.tube("leather", [E_.lerp(W_, u) for u in (1.015, 1.12)], [(.0325, .0305), (.0305, .0275)], ["Forearm." + s, "Hand." + s], steps=5, sides=24, hollow=.004)
# ---- collar
G, edge, sc, UN = S.collar(); R_, N_ = G.shape[:2]; cb = ["Chest"] + SIDES("Clavicle", "UpperArm"); rows = [[V(p) for p in r] for r in G.tolist()]
flip = ((rows[8][50 + 1] - rows[8][50]).cross(rows[9][50] - rows[8][50])).dot(V(UN[50])) < 0
if flip: rows = [r[::-1] for r in rows]; edge = edge[:, ::-1]; sc = sc[::-1]; UN = UN[::-1]; G = G[:, ::-1]
m.sheet("collar", rows, .0085, cb, power=4)
last = m.parts[-1]; m.parts[-1] = last[:6] + ([(.0125 - float(edge[j, i]) if j > 5 and edge[6, i] > .040 else -.03, i * .0090) for j in range(R_) for i in range(N_)] + [(.03, 0)] * (R_ * N_),) + last[7:]
E_out = G[-1]; ok = sc < .985; ids = np.nonzero(ok)[0]
m.tube("silver", [V(p) for p in (E_out[ids] - np.zeros(3)).tolist()], [.0021] * len(ids), cb, sides=6, power=4)     # piping
nrm = lambda j, i: V(UN[i])
def surf(j, i): a, b = rows[min(j + 1, R_ - 1)][i] - rows[j - 1][i], rows[j][min(i + 1, N_ - 1)] - rows[j][i - 1]; n = a.cross(b).normalized(); return n if n.dot(V(UN[i])) > 0 else -n
for c0, wd in ((.36, 4), (.565, 2)):                                                  # buckled straps across the collar
    for half in (0, 1):
        ids = np.nonzero((np.arange(N_) < N_ // 2) == bool(half))[0]; i0 = ids[np.abs(sc[ids] - c0).argmin()]; idx = [i0 + k - wd // 2 for k in range(wd + 1)]
        m.sheet("strap", [[rows[j][i] + surf(j, i) * .0075 for i in idx] for j in range(1, R_)], .005, cb, power=4)
        for j, mt in ((8, "silver"), (12, "silver")):
            q = rows[j][i0]; n = surf(j, i0)
            if j == 8: m.prim("box", mt, q + n * .010, (.020 + .008 * wd, .026, .007), cb, axis=n, bevel=.0025); m.prim("box", "strap", q + n * .013, (.010 + .007 * wd, .015, .007), cb, axis=n, bevel=.002)
            else: m.prim("cyl", mt, q + n * .009, (.011, .011, .006), cb, axis=n, bevel=.0015, seg=12)
ct = tree(([tuple(p) for r in rows for p in r], [(j * N_ + i, j * N_ + i + 1, (j + 1) * N_ + i + 1, (j + 1) * N_ + i) for j in range(R_ - 1) for i in range(N_ - 1)]), jack)
# ---- zip: teeth along the open front and the edge of the lapels, pull tabs
def front_edge(sg):
    v, f = jack; cnt = {(a, b) for q in f for a, b in zip(q, q[1:] + q[:1])}; e_ = np.array(sorted({i for a, b in cnt if (b, a) not in cnt for i in (a, b)})); P = np.asarray(v, float)[e_]
    P = P[(P[:, 0] * sg > .06) & (P[:, 0] * sg < .135) & (P[:, 1] < -.03) & (P[:, 2] < 1.30)]; z = np.linspace(1.030, 1.250, 27); out = []
    for q in z: d = np.abs(P[:, 2] - q); k = np.argsort(d)[:3]; out.append(P[k].mean(0) * [1, 1, 0] + [0, 0, q])
    return np.array(out)
for sg in (1, -1):
    half = np.nonzero((G[7, :, 0] * sg > 0) & (sc > .765) & (sc < .995))[0]; half = half[np.argsort(-sc[half])]
    P = np.vstack([front_edge(sg), G[-1][half] + UN[half] * .001]); P = S._curve(P[::2], 260); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    P = np.stack([np.interp(np.linspace(0, L[-1], 260), L, P[:, k]) for k in range(3)], 1)
    for _ in range(12): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    zb = ["Spine", "Chest"] + SIDES("Clavicle", "UpperArm")
    m.tube("leather", [V(p) for p in P[::4].tolist()], [(.0050, .0030)] * len(P[::4]), zb, sides=8, power=4)
    step = .0078; cnt_ = int(L[-1] / step)
    for i in range(1, cnt_):
        k = int(i / cnt_ * 258); q, t = V(P[k]), V(P[k + 1] - P[k - 1]).normalized(); m.prim("box", "silver", q + V((-sg * .0015, -.0030, 0)), (.0085, .0062, .0044), zb, axis=t)
    k = 60 if sg > 0 else 90; q = V(P[k]); m.prim("box", "dsteel", q + V((0, -.006, 0)), (.016, .010, .020), zb, bevel=.002); m.prim("box", "silver", q + V((sg * .004, -.010, -.034)), (.0125, .0040, .050), zb, bevel=.0018, rot=(4, sg * -8, 0)); m.ring("silver", q + V((0, -.010, -.010)), .0060, (.0015, .0015), zb, axis=(0, 1, 0), sides=12, wall=5)
def face_of(x, z, y=-1, t=None):
    h = (t or ct).ray_cast(V((x, y, z)), V((0, 1, 0))); n = h[1] if h[1].y < 0 else -h[1]; return h[0], n.normalized()
# ---- silver cross on the hero's left front, red blocks on the right sleeve
def cross(up, side, waist, n=9):                                                      # four long points with hollow sides
    out = []; tips = [(0, up), (side, 0), (0, -up * 1.12), (-side, 0)]
    for i in range(4):
        a, b = np.array(tips[i]), np.array(tips[(i + 1) % 4]); c = np.array([np.sign(a[0] + b[0]), np.sign(a[1] + b[1])]) * waist
        for k in range(n): t = k / n; out.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b))
    return out
jb = ["Spine", "Chest"]
EM = (.154, 1.150)
c, n = face_of(*EM); n = V((n.x * .55, n.y, n.z * .4)).normalized()
flap = tree(keep(jack, lambda v: (np.abs(v[:, 0]) < .232) & (v[:, 1] < .05)))
def emblem(out, lift, thick, mt="emblem", rows_=5):
    m.badge(mt, ct, c, n, out, lift, jb, rows=rows_, thick=thick); vs = m.parts[-1][0]
    for i, q in enumerate(vs):                                                        # tips follow the jacket round the side
        h = flap.find_nearest(q)
        if h[3] > .013: d = (q - h[0]).normalized(); vs[i] = h[0] + d * (lift + thick * .5)
emblem(cross(.104, .047, .012), .0045, .0030, rows_=7); emblem([(x * .60, y * .62) for x, y in cross(.104, .047, .008)], .0085, .0035, "silver", 6)
r2 = [((.034 if i % 2 else .013) * math.sin(math.pi * i / 4 + math.pi / 4), (.034 if i % 2 else .013) * math.cos(math.pi * i / 4 + math.pi / 4)) for i in range(8)]
emblem(r2, .0070, .0020)
def arm_spot(sg, u, a, t=None):                                                       # point on the sleeve: u along the forearm, a around (0 = front, 90 = outside)
    A_, B_ = (B["UpperArm." + ("L" if sg > 0 else "R")][0], B["Forearm." + ("L" if sg > 0 else "R")][0]) if u < 0 else (B["Forearm." + ("L" if sg > 0 else "R")][0], B["Hand." + ("L" if sg > 0 else "R")][0])
    d = (B_ - A_).normalized(); f_ = V((0, -1, 0)); f_ = (f_ - d * f_.dot(d)).normalized(); o = V((sg, 0, 0)); o = (o - d * o.dot(d) - f_ * o.dot(f_)).normalized(); r = f_ * math.cos(math.radians(a)) + o * math.sin(math.radians(a))
    c_ = (B_ + d * (u * (B_ - A_).length)) if u < 0 else A_.lerp(B_, u); h = (t or jt).ray_cast(c_ + r * .16, -r, .16); return h[0] if h[0] is not None else c_ + r * .06, r, d
for i in range(3):
    for k in range(2):
        q, r, d = arm_spot(-1, .075 + .135 * i, 38 + 30 * k); s_ = d.cross(r).normalized(); wd, ht = .0135, .0165
        m.badge("red", jt, q, r, [(-wd, -ht), (0, -ht), (wd, -ht), (wd, 0), (wd, ht), (0, ht), (-wd, ht), (-wd, 0)], .0035, ["UpperArm.R", "Forearm.R"], up=tuple(-d), rows=3, thick=.0022)
# ---- back harness for the cleaver
for face, x0, x1 in ((-1, -.118, .128), (1, -.118, .128)):
    g = []
    for i in range(41):
        t = i / 40; c = V((x0 + (x1 - x0) * t, 0, 1.505 - .40 * t)); row = []
        for k in (-1, 0, 1):
            o = c + V((.0125 * k * .85, 0, .0125 * k * .52)); h = tt.ray_cast(V((o.x, face, o.z)), V((0, -face, 0)))
            row.append((h[0] if h[0] is not None else V((o.x, face * .09, o.z))) + V((0, face * .006, 0)))
        g.append(row if face < 0 else row[::-1])
    m.sheet("leather", g, .006, ["Spine", "Chest"], power=4)
    if face < 0: q = g[14][1]; m.prim("box", "silver", q + V((0, -.004, 0)), (.036, .008, .032), ["Spine", "Chest"], rot=(0, 58, 0), bevel=.003); m.prim("box", "leather", q + V((0, -.007, 0)), (.023, .007, .019), ["Spine", "Chest"], rot=(0, 58, 0), bevel=.002)
# ---- loose webbing from the jacket hem, steel loops at the ends
for n, (a, b2) in STRAPS.items():
    a, b2 = V(a), V(b2); L = (b2 - a).length; N2 = 26 if n == "StrapA" else 18; wd = .025 if n == "StrapA" else .020; wx, wy = (.90, .44) if n == "StrapA" else (.80, -.60)      # broad side to the front and to the back
    for s, sg in (("L", 1), ("R", -1)):
        g = []
        for i in range(N2 + 1):
            t = i / N2; c = a.lerp(b2, t) + V((.012 * math.sin(math.pi * t), .008 * math.sin(5 * t), 0))
            g.append([V((sg * (c.x + k * wd * wx - .002 * abs(k)), c.y + k * wd * wy, c.z)) for k in (-1, -.5, 0, .5, 1)])
        m.sheet("hazard", g, .007, [f"{n}{q}.{s}" for q in (1, 2, 3)], power=4)
        last = m.parts[-1]; m.parts[-1] = last[:6] + ([((k + 1) / 2, i / N2 * L) for i in range(N2 + 1) for k in (-1, -.5, 0, .5, 1)] * 2,) + last[7:]
        e2 = V((sg * b2.x, b2.y, b2.z - .012))
        m.ring("silver", e2, wd * 1.12, (.0040, .0048), f"{n}3.{s}", axis=(sg * wy, -wx, 0), sides=20, wall=8, p=2.6)
        m.prim("box", "dsteel", (sg * a.x, a.y, a.z + .004), (wd * 2.3, .014, .034), "Spine", bevel=.005, rot=(0, 0, sg * math.degrees(math.atan2(wy, wx)))); m.prim("box", "silver", (sg * (a.x + .006 * wy), a.y - .006 * (1 if wy > 0 else -1), a.z + .004), (wd * 1.3, .008, .016), "Spine", bevel=.003, rot=(0, 0, sg * math.degrees(math.atan2(wy, wx))))
# ---- combat boots
bm_, bs = S.boot_mesh(), S.bootsole_mesh()
m.put("boot", bm_, ["Foot.L", "Shin.L"], mirror=True, power=8); m.put("sole", bs, "Foot.L", mirror=True)
ft = tree(bm_); lace = lambda x, y, z, d: (lambda h: h[0] + h[1] * (.0025 if h[1].dot(d) < 0 else -.0025) if h[0] is not None else None)(ft.ray_cast(V((x, y, z)) - d * .2, d))
for i in range(8):
    t = i / 7; c = V((.128 - .003 * t, -.100 + .072 * t, .112 + .100 * t)); d = V((0, .45 + .45 * t, -.8 + .55 * t)).normalized()
    for tilt in (1, -1):
        row = [q for q in (lace(c.x + x, c.y + abs(x) * .3, c.z + tilt * x * .30, d) for x in np.linspace(-.021, .021, 7)) if q]
        m.tube("lace", row, [(.0034, .0024)] * len(row), ["Foot.L", "Shin.L"], sides=5, mirror=True)
    for q in (row[0], row[-1]): m.prim("ball", "silver", q, (.0085, .0085, .0085), ["Foot.L", "Shin.L"], seg=8, mirror=True)
for u, w_ in ((.22, .020),):
    g = m.limb_band("leather", ft, (.125, .024, .100), (.125, .021, .320), u, w_, .004, .006, ["Shin.L", "Foot.L"], n=36, reach=.12, up=(0, -1, 0)); m.parts.append(([V((-v.x, v.y, v.z)) for v in m.parts[-1][0]], [q[::-1] for q in m.parts[-1][1]], "leather", ["Shin.R", "Foot.R"]) + m.parts[-1][4:])
    q = g[9][1] if g[9][1].x > .13 else g[27][1]; n = (q - V((.125, .022, q.z))).normalized(); m.prim("box", "silver", q + n * .004, (.022, .026, .007), ["Shin.L", "Foot.L"], axis=n, bevel=.002, mirror=True)
# ---- cleaver on the back: stepped tip, three holes, wrapped grip
O, D = V((-.150, .245, .965)), V((.355, .030, 1.0)).normalized(); Wd = D.cross(V((0, 1, 0))).normalized(); Nn = Wd.cross(D).normalized()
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
m.prim("box", "dsteel", at(.52, .006, -.034), (.075, .040, .110), ["Chest"], axis=D, bevel=.010); m.prim("box", "cyan", at(.52, .046, -.030), (.010, .012, .050), ["Chest"], axis=D, bevel=.002)

arm = make_armature(B, "ArmorerRig")
body = m.build("Armorer", "Body", arm)
paint.cavity(body)
smooth_ = {i for i, q in enumerate(body.data.materials) if q.name in ("skinf", "skin")}; sharp = body.data.attributes.get("sharp_edge")
if sharp:                                                                             # no hard edges on skin
    ev = {q for p in body.data.polygons if p.material_index in smooth_ for q in p.edge_keys}
    for e_ in body.data.edges:
        if tuple(e_.key) in ev: e_.use_edge_sharp = False
H.soft_hair(body)
from collections import Counter
cnt = Counter()
for p in body.data.polygons: cnt[body.data.materials[p.material_index].name] += len(p.vertices) - 2
print("PARTS", cnt.most_common(16))
print("TRIS", sum(len(p.vertices) - 2 for p in body.data.polygons), "VERTS", len(body.data.vertices))

# ================================================================ clips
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
A = Animator(arm, B, [dict(parent="Hips", bones=[f"{n}{i}.{s}" for i in (1, 2, 3)], stiff=46, damp=7.5, gravity=7, follow=("Thigh." + s, .35)) for n in STRAPS for s in "LR"] +
             [dict(parent="Hips", bones=["Chain1"], stiff=30, damp=5, gravity=9)])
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
    cam, tg = stage(); q = bpy.context.scene.world.node_tree.nodes["Background"]; q.inputs[0].default_value = (.055, .057, .062, 1); q.inputs[1].default_value = 1.0
    P = []
    for i, t in enumerate((0, 35, 90, 180)):
        P.append(f"{OUT}/_a{i}.png"); shoot(cam, tg, P[-1], t, frame=0)
    contact(P, f"{OUT}/armorer_look.png", 4)
    P = []
    for i, (t, sc, at) in enumerate(((0, .95, (0, 0, 1.62)), (32, .62, (0, 0, 1.70)), (12, .85, (.02, 0, 1.18)), (55, .62, (.06, 0, .30)), (170, .9, (0, 0, 1.45)))):
        P.append(f"{OUT}/_b{i}.png"); shoot(cam, tg, P[-1], t, 3, scale=sc, at=at, frame=0)
    contact(P, f"{OUT}/armorer_face.png", 5)
elif MODE == "clips":
    cam, tg = stage()
    names = list(A.clips)
    film(cam, tg, arm, {k: A.clips[k] for k in names[:6]}, OUT, "armorer_clips1")
    film(cam, tg, arm, {k: A.clips[k] for k in names[6:]}, OUT, "armorer_clips2")
elif MODE == "export":
    bake([body], OUT, "Armorer", 2048, {k: (lambda nt, q=q["paint"]: paint.color(nt, q)) for k, q in M.items()}, {k: (lambda nt, q=q["paint"]: paint.bump(nt, q)) for k, q in M.items()},
         lambda: unwrap.layout(body, [(p[2], len(p[0]), p[8]) for p in m.parts], 2048, 640, dict(skinf=2.3, lining=.5, sole=.5, glove=1.3, emblem=1.6, collar=1.1, silver=.8, rib=.8)))
    export(f"{OUT}/Armorer.fbx", [arm, body])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/Armorer.blend", compress=True)
