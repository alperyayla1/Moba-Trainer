"""Turns the Tripo Studio character (one closed skin, hands in the pockets) into a body that can be animated.
Needs numpy, scipy and Pillow:  python prepare.py <Armorer_Tripo.glb> <work folder>   ->   <work folder>/body.npz

1. The arms are cut from the jacket along the crease (minimum cut over the triangles, valleys are cheap).
2. Each arm gets its missing inner side, the jacket its missing side panel. The hands in the pockets are dropped (new ones are added in Blender).
3. Rounder outline: every triangle becomes four, bent along the smooth normals.
4. Bone weights: nearest bone inside each region, then spread smoothly over the surface.
Units: total height 2, feet on the ground, the hero faces -Y and its left hand is +X."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, glb
from PIL import Image
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
from scipy.sparse.linalg import splu
SRC, OUT = sys.argv[1], sys.argv[2]
g = glb.load(SRC, OUT + "/tex"); S = 2.0 / np.ptp(g["v"][:, 2]); g["v"] = (g["v"] - [0, 0, g["v"][:, 2].min()]) * S
f = g["f"]; _, first, inv = np.unique((g["v"] * 10000).round().astype(int), axis=0, return_index=True, return_inverse=True); F = inv.ravel()[f]; P = g["v"][first]; UV = g["uv"][f].copy(); UV[:, :, 1] = 1 - UV[:, :, 1]
unit = lambda q: q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-12)
img = np.asarray(Image.open(g["tex"]["base"]).convert("RGB")).astype(float) / 255
def colour(uv): c = uv.mean(1); h, w = img.shape[:2]; return img[((1 - c[:, 1]) * h).astype(int).clip(0, h - 1), (c[:, 0] * w).astype(int).clip(0, w - 1)]
PX = colour(UV)

# ---------------------------------------------------------------- 1. cut the arms free
def adjacency(F):
    n = len(F); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); t = np.tile(np.arange(n), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, t = e[o], t[o]; i = np.where((e[1:] == e[:-1]).all(1))[0]
    return t[i], t[i + 1], e[i]
n = len(F); C = P[F].mean(1); N = unit(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])); a, b, ed = adjacency(F)
d = unit(C[b] - C[a]); valley = ((N[a] * d).sum(1) - (N[b] * d).sum(1)) / 2
cap = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1) / S * np.where(valley > .05, np.exp(-6 * valley), 1.0) * 1e6 + 1
lab = np.zeros(n, int); Cs = C / S; pale = (PX.mean(1) > .42)
for k, sg in ((1, 1), (2, -1)):
    x, y, z = Cs[:, 0] * sg, Cs[:, 1], Cs[:, 2]
    hand = pale & (x > .080) & (z > .515) & (z < .570) & (y < .01)
    src = ((x > .118) & (z > .53) & (z < .745)) | ((x > .105) & (z > .60) & (z < .70)) | hand
    snk = (x < .055) | (z > .782) | (z < .505) | ((y < -.045) & (z > .585) & (x < .072)) | ((x < .062) & (z > .575))
    snk &= ~src; big = int(1e7); s_, t_ = n, n + 1
    r = np.concatenate([a, b, np.full(src.sum(), s_), np.where(snk)[0]]); c = np.concatenate([b, a, np.where(src)[0], np.full(snk.sum(), t_)]); w = np.concatenate([cap, cap, np.full(src.sum() + snk.sum(), big)]).astype(np.int32)
    G = csr_matrix((w, (r, c)), shape=(n + 2, n + 2)); R = G - maximum_flow(G, s_, t_).flow; R.data = np.maximum(R.data, 0); R.eliminate_zeros()
    q = np.zeros(n + 2, bool); q[breadth_first_order(R, s_, return_predecessors=False)] = True; lab[q[:n]] = k
    print("arm", k, q[:n].sum(), "hand faces", (pale & (lab == k) & (z < .575) & (y < .01)).sum())

# ---- which garment is each triangle? 0 jacket, 1 top, 2 trousers, 3 belt, 4 boots, 5 head and neck (skin keeps its own colour, see the material)
def cut(src, snk):
    s_, t_, big = n, n + 1, int(1e7); snk = snk & ~src; r = np.concatenate([a, b, np.full(src.sum(), s_), np.where(snk)[0]]); c = np.concatenate([b, a, np.where(src)[0], np.full(snk.sum(), t_)]); w = np.concatenate([cap, cap, np.full(src.sum() + snk.sum(), big)]).astype(np.int32)
    G = csr_matrix((w, (r, c)), shape=(n + 2, n + 2)); R = G - maximum_flow(G, s_, t_).flow; R.data = np.maximum(R.data, 0); R.eliminate_zeros(); q = np.zeros(n + 2, bool); q[breadth_first_order(R, s_, return_predecessors=False)] = True; return q[:n]
x, y, z = np.abs(Cs[:, 0]), Cs[:, 1], Cs[:, 2]; front = N[:, 1] < -.2
sx = Cs[:, 0]; el = np.interp(z, [.58, .60, .62, .64, .66, .70, .74, .76, .80], [.058, .050, .042, .036, .033, .027, .034, .034, .040]); er = np.interp(z, [.58, .60, .64, .70, .74, .80], [.068, .060, .050, .049, .052, .048])      # where the open jacket begins on both sides
top = cut((z > .575) & front & (y < -.02) & (((z < .80) & (sx < el - .008) & (sx > -er + .008)) | ((x < .030) & (z < .836))), (lab > 0) | ((sx > el + .010) | (sx < -er - .008)) & (z < .80) | (x > .085) | (z > .842) | (z < .555) | (y > .02))
low = cut((z < .540) & (lab == 0), (z > .580) | (lab > 0)); belt = cut((z > .5585) & (z < .572) & (lab == 0) & (x < .085), (z > .588) | (z < .543) | (lab > 0)) ; boots = cut(z < .022, (z > .052) | ((z > .040) & (y > .035)))
CLOTH = np.zeros(n, int); CLOTH[top] = 1; CLOTH[low] = 2; CLOTH[belt] = 3; CLOTH[boots] = 4; CLOTH[(z > .842) & (np.hypot(x, y - .01) < .20)] = 5; print("garments", np.bincount(CLOTH))

# ---------------------------------------------------------------- 2. inner sides
def laplacian(P, F):
    I, J, W = [], [], []; area = np.zeros(len(P))
    for i in range(3):
        o, p, q = F[:, i], F[:, (i + 1) % 3], F[:, (i + 2) % 3]; u, v = P[p] - P[o], P[q] - P[o]; cr = np.linalg.norm(np.cross(u, v), axis=1); w = np.clip((u * v).sum(1) / (cr + 1e-12), .05, 8) / 2
        I += [p, q]; J += [q, p]; W += [w, w]; np.add.at(area, o, cr / 6)
    A = coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(len(P),) * 2).tocsr(); return diags(np.asarray(A.sum(1)).ravel()) - A, area
V_, F_, U_, K_ = [P], [F[lab == 0]], [UV[lab == 0]], [np.zeros((lab == 0).sum(), int)]          # kinds: 0 picture, 1 picture without colour, 2 cuff mouth (dark)
reg = [np.zeros((lab == 0).sum(), int)]; W_ = [CLOTH[lab == 0]]; base = len(P); MOUTH = {}
for k, sg in ((1, 1), (2, -1)):
    sel = lab == k; f_, u_ = F[sel], UV[sel]; ids, loc = np.unique(f_, return_inverse=True); loc = loc.reshape(-1, 3); p = P[ids]
    rim = np.isin(ids, np.unique(F[lab != k])); L, _ = laplacian(p, loc); free = ~rim; m = p.copy(); lu = splu(L[free][:, free].tocsc()); m[free] = np.stack([lu.solve(-(L[free][:, rim] @ p[rim, i])) for i in range(3)], 1)      # a sheet stretched over the cut
    c = p[loc].mean(1) / S; hand = (PX[sel].mean(1) > .30) & (PX[sel].std(1) < .10) & (c[:, 2] < .566) & (c[:, 1] < .005)
    for _ in range(2):                                                                            # clean edge around the wrist
        cnt = np.zeros(len(ids)); np.add.at(cnt, loc[hand].ravel(), 1); tot = np.zeros(len(ids)); np.add.at(tot, loc.ravel(), 1); hand |= (cnt[loc] / tot[loc]).mean(1) > .55
    keep = ~hand; print("dropped hand faces", hand.sum(), "of", len(hand)); mouth = np.intersect1d(loc[keep], loc[hand]); inner = m - (p - m) * (.72 + .28 * np.clip((p[:, 2:] - 1.18) / .16, 0, 1))
    MOUTH[k] = np.concatenate([p[mouth], inner[mouth]])
    # a slimmer sleeve: puffed cloth is drawn towards the line through the middle of the arm, wrinkles stay
    ax = np.array([[.176, .030, 1.60], [.184, .034, 1.44], [.196, .030, 1.30], [.186, -.040, 1.19], [.163, -.098, 1.105]]) * [sg, 1, 1]
    def slim(q):
        best = np.full(len(q), 9.0); near = q.copy(); u_ = np.zeros(len(q))
        for i in range(4):
            h, t = ax[i], ax[i + 1]; u = np.clip(((q - h) @ (t - h)) / ((t - h) @ (t - h)), 0, 1); c_ = h + u[:, None] * (t - h); d_ = np.linalg.norm(q - c_, axis=1); k_ = d_ < best; best[k_] = d_[k_]; near[k_] = c_[k_]; u_[k_] = (i + u[k_]) / 4
        lim = np.interp(u_, [0, .25, .5, .75, 1], [.150, .150, .125, .092, .058]); r2 = np.where(best > lim * .62, lim * .62 + (best - lim * .62) * .42, best); fade = np.clip((1.60 - q[:, 2]) / .12, 0, 1); r2 = best + (r2 - best) * fade
        return near + (q - near) * (r2 / (best + 1e-9))[:, None]
    body_p = p.copy(); inner = slim(inner); p = slim(p)
    open_ = rim & (p[:, 2] < 1.515); V_.append(p); own = np.where(rim & ~open_, ids, base + np.arange(len(ids))); base += len(ids)          # below the armpit the sleeve hangs free, above it stays sewn on
    V_.append(inner); i1 = np.where(rim, own, base + np.arange(len(ids))); base += len(ids)                    # inner half of the sleeve
    V_.append(m + (body_p - m) * .16); i2 = np.where(rim, ids, base + np.arange(len(ids))); base += len(ids)           # side of the jacket and hip
    F_ += [own[loc[keep]], i1[loc[keep]][:, ::-1], i2[loc]]; U_ += [u_[keep], u_[keep][:, ::-1], u_]; plain = (c[:, 2] > .60).astype(int)
    K_ += [np.zeros(keep.sum(), int), plain[keep], np.where(hand, 3, 1)]; reg += [np.full(keep.sum(), k), np.full(keep.sum(), k), np.zeros(len(loc), int)]; W_ += [np.zeros(keep.sum(), int), np.zeros(keep.sum(), int), np.where(c[:, 2] > .578, 0, 2)]
P, F, UV, KIND, REG, WEAR = np.concatenate(V_), np.concatenate(F_), np.concatenate(U_), np.concatenate(K_), np.concatenate(reg), np.concatenate(W_)
c = P[F].mean(1); left = (colour(UV).mean(1) > .30) & (np.abs(c[:, 0]) > .152) & (c[:, 2] > 1.00) & (c[:, 2] < 1.18) & (c[:, 1] < .06); KIND[left & (KIND != 3)] = 2; print("leftover skin at the pockets", left.sum())
used, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); P = P[used]; print("closed body", len(P), len(F))

# ---------------------------------------------------------------- 3. rounder outline
def normals(P, F):
    q = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); r = np.zeros_like(P)
    for i in range(3):
        u, v = unit(P[F[:, (i + 1) % 3]] - P[F[:, i]]), unit(P[F[:, (i + 2) % 3]] - P[F[:, i]]); np.add.at(r, F[:, i], unit(q) * np.arccos(np.clip((u * v).sum(1), -1, 1))[:, None])
    return unit(r)
def finer(P, F, UV, alpha):
    n = normals(P, F); e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), 2).reshape(-1, 2); ue, ix = np.unique(e, axis=0, return_inverse=True); ix = ix.reshape(-1, 3) + len(P)
    a, b = P[ue[:, 0]], P[ue[:, 1]]; na, nb = n[ue[:, 0]], n[ue[:, 1]]; mid = (a + b) / 2; bend = -(((mid - a) * na).sum(1)[:, None] * na + ((mid - b) * nb).sum(1)[:, None] * nb) / 2
    bend *= np.clip((na * nb).sum(1) * 1.4, 0, 1)[:, None] * alpha; o = (F[:, 0], F[:, 1], F[:, 2]); m = (UV + UV[:, [1, 2, 0]]) / 2
    G = np.concatenate([np.stack([o[0], ix[:, 0], ix[:, 2]], 1), np.stack([ix[:, 0], o[1], ix[:, 1]], 1), np.stack([ix[:, 2], ix[:, 1], o[2]], 1), ix]); u = np.concatenate([np.stack([UV[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], UV[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], UV[:, 2]], 1), m])
    return np.concatenate([P, mid + bend]), G, u
P, F, UV = finer(P, F, UV, 1.0); KIND, REG, WEAR = np.tile(KIND, 4), np.tile(REG, 4), np.tile(WEAR, 4)

# ---------------------------------------------------------------- 4. joints and weights
J = {}
arm = np.zeros((len(P), 3), bool)
for k in (1, 2): arm[np.unique(F[REG == k]), k] = True
for k, s, sg in ((1, "L", 1), (2, "R", -1)):
    q = P[arm[:, k]]; mid = lambda z, w=.03: (lambda t: (t.min(0) + t.max(0)) / 2)(q[np.abs(q[:, 2] - z) < w]); up, el = mid(1.50), mid(1.30); wr = MOUTH[k].mean(0); J["Mouth." + s] = wr
    sh = np.array([sg * .182, .030, 1.590]); J.update({"Shoulder." + s: sh, "Elbow." + s: np.array([el[0], el[1], 1.315]), "Wrist." + s: wr}); print(s, "shoulder", sh.round(3), "elbow", J["Elbow." + s].round(3), "wrist", wr.round(3))
for s, sg in (("L", 1), ("R", -1)):
    leg = P[(P[:, 0] * sg > 0) & ~arm.any(1)]; mid = lambda z, w=.03: (lambda t: (t.min(0) + t.max(0)) / 2)(leg[np.abs(leg[:, 2] - z) < w]); J["Hip." + s] = np.array([sg * .100, mid(.94)[1], 1.075]); kn, an = mid(.600), mid(.20); J["Knee." + s] = np.array([kn[0], kn[1] - .012, .600]); J["Ankle." + s] = np.array([an[0], an[1], .135]); toe = leg[leg[:, 2] < .06]; J["Toe." + s] = np.array([(toe[:, 0].min() + toe[:, 0].max()) / 2, toe[:, 1].min() + .03, .035]); print(s, *(k + str(J[k + "." + s].round(3)) for k in ("Hip", "Knee", "Ankle", "Toe")))
bones = {"Hips": ((0, .0, 1.075), (0, 0, 1.19)), "Spine": ((0, 0, 1.19), (0, .015, 1.37)), "Chest": ((0, .015, 1.37), (0, .03, 1.64)), "Neck": ((0, .035, 1.68), (0, .020, 1.755)), "Head": ((0, .020, 1.775), (0, .0, 2.0))}
for s, sg in (("L", 1), ("R", -1)):
    bones.update({"Clavicle." + s: ((sg * .06, .03, 1.625), J["Shoulder." + s]), "UpperArm." + s: (J["Shoulder." + s], J["Elbow." + s]), "Forearm." + s: (J["Elbow." + s], J["Wrist." + s]),
                  "Thigh." + s: (J["Hip." + s] - [0, 0, .05], J["Knee." + s]), "Shin." + s: (J["Knee." + s], J["Ankle." + s]), "Foot." + s: (J["Ankle." + s] - [0, 0, .03], J["Toe." + s])})
names = list(bones); D = np.zeros((len(P), len(names)))
for i, k in enumerate(names):
    h, t = map(np.array, bones[k]); u = np.clip(((P - h) @ (t - h)) / ((t - h) @ (t - h)), 0, 1); D[:, i] = np.linalg.norm(P - h - u[:, None] * (t - h), axis=1)
x, y, z = P.T; ban = lambda k, m: D.__setitem__((m, names.index(k)), 9)
for i, k in enumerate(names):
    sd = k[-1] if k[-2:-1] == "." else ""; sg = 1 if sd == "L" else -1; A = arm[:, 1 if sd == "L" else 2]; b0 = k.split(".")[0]
    if b0 in ("UpperArm", "Forearm"): D[~A, i] = 9
    elif b0 == "Clavicle": D[(x * sg < .05) | (z < 1.55) | (z > 1.74), i] = 9; D[A & (z < 1.50), i] = 9
    elif b0 in ("Thigh", "Shin", "Foot"): D[A | (x * sg < -.004) | (z > 1.06), i] = 9
    else: D[arm.any(1), i] = 9
    if b0 == "Hips": D[z < .90, i] = 9
    if b0 == "Head": D[z < 1.745, i] = 9
    if b0 == "Neck": D[(z < 1.655) | (np.hypot(x, y - .02) > .12), i] = 9
    if b0 in ("Chest", "Spine", "Hips"): D[z > 1.72, i] = 9
    if b0 == "Foot": D[z > .20, i] = 9
    if b0 == "Shin": D[z < .09, i] = 9
near = D.argmin(1); hot = np.zeros_like(D); hot[np.arange(len(P)), near] = 1
L, ar = laplacian(P, F); M = diags(np.maximum(ar, 1e-9))
def spread(w, r): return np.clip(splu((M + r * r * L).tocsc()).solve(M @ w), 0, None)
W = spread(hot, .045); W2 = spread(hot, .022); t = np.clip((z - 1.62) / .08, 0, 1)[:, None]; W = W * (1 - t) + W2 * t                         # tighter around the neck
stiff = (z > 1.79)[:, None]; W = np.where(stiff, hot, W); W[W < .02] = 0
o = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o, 0, 1); W /= W.sum(1, keepdims=True)

# ---------------------------------------------------------------- 5. pattern pieces for the texture: facing direction, tiny pieces join their neighbour
a, b, ed = adjacency(F); same = (KIND[a] == KIND[b]) & (REG[a] == REG[b]); a, b, ed = a[same], b[same], ed[same]; n = len(F); ln = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1); cr = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(cr, axis=1) / 2; nn = unit(cr)
A = coo_matrix((np.concatenate([ln, ln]), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(n, n)).tocsr(); A = diags(1 / (np.asarray(A.sum(1)).ravel() + 1e-9)) @ A; q = nn; hair = P[F].mean(1)[:, 2] > 1.755
for i in range(60): q = np.where((hair & (i > 14))[:, None], q, unit(.5 * q + .5 * (A @ q)))
way = unit(np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1.0], [0, 0, -1.0]])); score = q @ way.T; score[:, 4:] -= .22                    # few pieces facing straight up or down
for _ in range(25): score = .5 * score + .5 * (A @ score)
ch = score.argmax(1)
def pieces(l): k = l[a] == l[b]; return connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(n, n)), directed=False)[1]
ch = pieces(ch)
for lim in (.0002, .0006, .0015, .0030, .0045, .0045, .0045):
    m_ = ch.max() + 1; size = np.bincount(ch, ar, m_); lone = size < np.where(np.bincount(ch, hair, m_) / np.bincount(ch, minlength=m_) > .5, lim * .55, lim); d_ = ch[a] != ch[b]; i, j, w = np.concatenate([ch[a[d_]], ch[b[d_]]]), np.concatenate([ch[b[d_]], ch[a[d_]]]), np.concatenate([ln[d_]] * 2)
    X = coo_matrix((w, (i, j)), shape=(m_, m_)).tocsr(); best = np.asarray(X.argmax(1)).ravel(); go = lone & (np.asarray(X.max(1).todense()).ravel() > 0) & ((size[best] > size) | ~lone[best]); ch = connected_components(coo_matrix((np.ones(go.sum()), (np.where(go)[0], best[go])), shape=(m_, m_)), directed=False)[1][ch]
print("pattern pieces", ch.max() + 1, "hair", len(np.unique(ch[hair])))
np.savez_compressed(OUT + "/body.npz", P=P, F=F, UV=UV, KIND=KIND, REG=REG, CHART=ch, WEAR=WEAR, W=W, names=names, tex=np.array([g["tex"][k] for k in ("base", "mr", "normal")]), **{"J_" + k: v for k, v in J.items()}, MOUTH_L=MOUTH[1], MOUTH_R=MOUTH[2])
print("body", len(P), "verts", len(F), "tris")
