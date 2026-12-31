"""Turns a stretch of recorded walking or standing (BVH) into one clean loop for our skeleton: python convert.py <file.bvh> <first frame> <last frame> <frames per loop> <out.json> [stand]
The recordings come from the free motion library of Carnegie Mellon University (mocap.cs.cmu.edu, created with funding from NSF EIA-0196217).
Everything is written relative to a body that moves forward at an even speed, lengths in leg lengths, angles in degrees
(+x leans forward, +y tilts to the right, +z turns left; the hero looks along -y, its left is +x)."""
import sys, json, numpy as np

def load(path):
    names, parent, off, chans, stack = [], [], [], [], []
    lines = open(path, errors="ignore").read().replace("\r", "").split("\n"); i = 0
    while i < len(lines):
        w = lines[i].split(); i += 1
        if not w: continue
        if w[0] in ("ROOT", "JOINT"): names.append(w[1]); parent.append(stack[-1] if stack else -1); off.append(None); chans.append([]); cur = len(names) - 1
        elif w[0] == "End": names.append(names[stack[-1]] + "_End"); parent.append(stack[-1]); off.append(None); chans.append([]); cur = len(names) - 1
        elif w[0] == "{": stack.append(cur)
        elif w[0] == "}": stack.pop()
        elif w[0] == "OFFSET": off[cur] = [float(x) for x in w[1:4]]
        elif w[0] == "CHANNELS": chans[cur] = w[2:]
        elif w[0] == "Frames:": n = int(w[1])
        elif w[0] == "Frame": dt = float(w[2]); break
    D = np.array([l.split() for l in lines[i:i + n] if l.strip()], float); n = len(D)
    off = np.array(off); J = len(names); P = np.zeros((n, J, 3)); R = np.zeros((n, J, 3, 3)); c = 0; o, z = np.ones(n), np.zeros(n)
    def rot(ax, a):
        a = np.radians(a); s, k = np.sin(a), np.cos(a)
        return np.moveaxis(np.array({"X": [[o, z, z], [z, k, -s], [z, s, k]], "Y": [[k, z, s], [z, o, z], [-s, z, k]], "Z": [[k, -s, z], [s, k, z], [z, z, o]]}[ax]), 2, 0)
    for j in range(J):
        L, t = np.broadcast_to(np.eye(3), (n, 3, 3)), np.broadcast_to(off[j], (n, 3)).copy()
        for ch in chans[j]:
            v = D[:, c]; c += 1
            if ch.endswith("position"): t[:, "XYZ".index(ch[0])] = v
            else: L = L @ rot(ch[0], v)
        q = parent[j]
        R[:, j], P[:, j] = (L, t) if q < 0 else (R[:, q] @ L, P[:, q] + np.einsum("nij,nj->ni", R[:, q], t))
    return names, off, P, R, dt

def euler(R):                                                                        # R = Rz Ry Rx, degrees (x, y, z)
    return np.degrees(np.stack([np.arctan2(R[..., 2, 1], R[..., 2, 2]), -np.arcsin(np.clip(R[..., 2, 0], -1, 1)), np.arctan2(R[..., 1, 0], R[..., 0, 0])], -1))

def convert(path, a, b, n, stand=False):
    N, off, P, R, dt = load(path); ix = N.index; T = b - a
    M = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])                                # y up, looking along +z -> z up, looking along -y
    leg = np.linalg.norm(off[ix("LeftLeg")]) + np.linalg.norm(off[ix("LeftFoot")])
    P = np.einsum("ij,naj->nai", M, P) / leg; R = M @ R @ M.T
    go = P[b, 0] - P[a, 0]; go[2] = 0; dist = 0.0 if stand else np.linalg.norm(go)
    if stand: go = np.cross([0, 0, 1.0], (P[a:b, ix("LeftUpLeg")] - P[a:b, ix("RightUpLeg")]).mean(0)); go = -go      # looks away from its back
    h = np.arctan2(go[0], -go[1]); c, s = np.cos(-h), np.sin(-h)
    Z = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); P = np.einsum("ij,naj->nai", Z, P); R = Z @ R
    t = np.arange(len(P)); base = P[a, 0].copy(); base[2] = 0
    P = P - base; P[:, :, 1] += ((t - a) * dist / T)[:, None]                        # stands on an even moving floor
    mid = lambda j: (R[:, ix(j)])
    inv = lambda q: np.swapaxes(q, -1, -2)
    ch = {}
    pel, chest, head = mid("Hips"), mid("Spine1"), mid("Head")
    ch["pelvis"], ch["chest"], ch["head"] = euler(pel), euler(chest), euler(head)      # how each is turned in the world
    ch["hips"] = (P[:, ix("LeftUpLeg")] + P[:, ix("RightUpLeg")]) / 2
    for s_, S in (("L", "Left"), ("R", "Right")):
        hip, knee, ank, toe = (P[:, ix(S + k)] for k in ("UpLeg", "Leg", "Foot", "ToeBase"))
        ch["toe." + s_] = toe; ch["ankle." + s_] = ank
        ax = ank - hip; ax /= np.linalg.norm(ax, axis=1, keepdims=True); k = knee - hip; k = k - ax * (k * ax).sum(1, keepdims=True) + np.array([0, -.03, 0]); ch["knee." + s_] = k / np.linalg.norm(k, axis=1, keepdims=True)
        sh, el, wr = (P[:, ix(S + k)] for k in ("Arm", "ForeArm", "Hand")); cR = inv(chest)
        ch["wrist." + s_] = np.einsum("nij,nj->ni", cR, wr - sh)                       # seen from the shoulder
    for k in ("pelvis", "chest", "head"): ch[k] = np.degrees(np.unwrap(np.radians(ch[k]), axis=0)); ch[k] -= 360 * np.round(ch[k][a:b].mean(0) / 360)
    # one loop: the last quarter flows into what came just before the first frame, what is left of the difference is spread evenly
    u = np.arange(n + 1) / n; out = {}
    for k, v in ch.items():
        v = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 4, "edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid"), 0, v)
        at = lambda f: np.stack([np.interp(f, t, v[:, i]) for i in range(v.shape[1])], 1)
        w = np.clip((u - .75) / .25, 0, 1); w = (w * w * (3 - 2 * w))[:, None]
        x = at(a + u * T) * (1 - w) + at(a + u * T - T) * w; x = x - (x[-1] - x[0]) * (u[:, None] - .5); out[k] = np.round(x[:-1], 5).tolist()
    return {"source": path.replace("\\", "/").split("/")[-1], "frames": n, "seconds": round(T * dt, 4), "distance": round(float(dist), 5), "curves": out}

if __name__ == "__main__":
    r = convert(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), "stand" in sys.argv); json.dump(r, open(sys.argv[5], "w"), separators=(",", ":"))
    c = {k: np.array(v) for k, v in r["curves"].items()}; print(r["source"], r["seconds"], "s", r["distance"], "leg lengths")
    for k in c: print("  %-9s mean %s  range %s" % (k, np.round(c[k].mean(0), 3), np.round(np.ptp(c[k], 0), 3)))
