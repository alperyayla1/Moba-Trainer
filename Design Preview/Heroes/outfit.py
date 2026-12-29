"""Dressing a hero: sculpted garments with linings, patches that follow the cloth, painted faces, combed hair, straps and boots."""
from hero_lib import *
import anatomy, sculpt

arr = lambda q: np.asarray(q, float)
SIDES = lambda *b: [f"{x}.{s}" for x in b for s in "LR"]
unit = lambda q: q / max(np.linalg.norm(q), 1e-9)


def keep(vf, fn):
    """Only the faces that touch vertices for which fn(points) is true."""
    v, f = arr(vf[0]), vf[1]; k = fn(v); f = [q for q in f if any(k[i] for i in q)]
    u = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(u)}
    return v[u], [tuple(new[i] for i in q) for q in f]


def tree(*meshes):
    vs, fs = [], []
    for v, f in meshes:
        o = len(vs); vs += [V(p) for p in arr(v).tolist()]; fs += [tuple(i + o for i in q) for q in f]
    return BVHTree.FromPolygons(vs, fs)


def spot(t, x, z, lift, side=-1):
    """Point of a surface seen from the front (side -1) or the back (1)."""
    h = t.ray_cast(V((x, side, z)), V((0, -side, 0)))
    return (h[0] if h[0] is not None else V((x, side * .12, z))) + V((0, side * lift, 0))


def rim(vf, near=None, far=.07):
    """Distance of every vertex to the open edge of a garment (at most far); near(points) limits which edge counts."""
    from mathutils.kdtree import KDTree
    v, f = arr(vf[0]), vf[1]; cnt = {(a, b) for q in f for a, b in zip(q, q[1:] + q[:1])}
    e = [(a, b) for a, b in cnt if (b, a) not in cnt]; ok = near(v) if near else np.ones(len(v), bool)
    P = [v[a] + (v[b] - v[a]) * t for a, b in e if ok[a] and ok[b] for t in (0, .25, .5, .75)]; k = KDTree(len(P))
    for i, p in enumerate(P): k.insert(p, i)
    k.balance()
    return np.array([min(far, k.find(p)[2]) for p in v])


class Outfit(Model):
    def put(self, mat, vf, bones, pat=None, th=0, lining=None, mirror=False, power=5, deep=3):
        """Adds a sculpted mesh; th = cloth thickness, lining = colour of the inside (built only near openings)."""
        v, f = arr(vf[0]), vf[1]; self.trust = True
        pt = [tuple(p) for p in pat(v)] if pat else None
        self.add(v.tolist(), f, mat, bones, mirror, power, pt)
        if th:
            n = sculpt.normals(v, f); w = v - n * th
            cnt = {(a, b) for q in f for a, b in zip(q, q[1:] + q[:1])}
            rim = [(a, b) for a, b in cnt if (b, a) not in cnt]
            near = {i for e in rim for i in e}
            for _ in range(deep): near |= {i for q in f if any(j in near for j in q) for i in q}
            fi = [q[::-1] for q in f if all(i in near for i in q)]; iu = sorted({i for q in fi for i in q}); ni = {o: k for k, o in enumerate(iu)}
            self.add(w[iu].tolist(), [tuple(ni[i] for i in q) for q in fi], lining or mat, bones, mirror, power, [pt[i] for i in iu] if pt and not lining else None)
            ids = sorted({i for e in rim for i in e}); new = {q: k for k, q in enumerate(ids)}; k = len(ids)
            self.add(np.vstack([v[ids], w[ids]]).tolist(), [(new[b], new[a], new[a] + k, new[b] + k) for a, b in rim], mat, bones, mirror, power, [pt[i] for i in ids] * 2 if pt else None)
        self.trust = False

    def patch(self, vf, mat, region, lift, bones, pat=None, th=.003, mirror=False, puff=0.0, power=5):
        """A piece sewn onto a garment: the part of the surface where region(points) < 0, lifted; puff = how much the middle swells."""
        v, f = arr(vf[0]), vf[1]; n = sculpt.normals(v, f); r = region(v)
        v2, f2 = sculpt.trim(v + n * (lift + puff * np.clip(-r / .03, 0, 1)[:, None] ** .5), f, region)
        self.put(mat, (v2, f2), bones, pat, th, mirror=mirror, power=power)
        return v2, f2

    def trim_line(self, mat, vf, near, r, bones, power=5, closed=False, n=None, lift=.0):
        """Piping along an open edge of a mesh: near(points) picks the edge vertices."""
        v, f = arr(vf[0]), vf[1]; cnt = {(a, b) for q in f for a, b in zip(q, q[1:] + q[:1])}
        nxt = {a: b for a, b in cnt if (b, a) not in cnt}; ok = near(v); done = set()
        for s in list(nxt):
            if s in done or not ok[s]: continue
            back = {b: a for a, b in nxt.items()}; a = s                                 # walk back to the start of this run
            while a in back and ok[back[a]] and back[a] != s: a = back[a]
            loop = [a]; done.add(a)
            while loop[-1] in nxt and ok[nxt[loop[-1]]] and nxt[loop[-1]] != a and nxt[loop[-1]] not in done: loop.append(nxt[loop[-1]]); done.add(loop[-1])
            if len(loop) < 5: continue
            P = v[loop]
            for _ in range(2): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
            if loop[-1] in nxt and nxt[loop[-1]] == a: P = np.vstack([P, P[:2]])
            m = n or len(P); P = P[np.linspace(0, len(P) - 1, m).round().astype(int)]
            self.tube(mat, [V(p) for p in P.tolist()], [r] * len(P), bones, sides=6, power=power)

    def badge(self, mat, t, center, normal, outline, lift, bones, up=(0, 0, 1), rows=3, thick=.002):
        """Flat emblem laid onto a surface; outline = [(right, up)] around the centre, seen from outside."""
        n = V(normal).normalized(); u = (V(up) - n * V(up).dot(n)).normalized(); r = u.cross(n)
        def at(a, b, l):
            o = V(center) + r * a + u * b; h = t.ray_cast(o + n * .08, -n, .2)
            return (h[0] if h[0] is not None else o) + n * l
        k = len(outline); vs = [at(a * q / rows, b * q / rows, lift + (thick if q < rows else 0)) for q in range(rows, 0, -1) for a, b in outline] + [at(0, 0, lift + thick * 1.6)]
        fs = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(rows - 1) for i in range(k)] + [((rows - 1) * k + i, (rows - 1) * k + (i + 1) % k, len(vs) - 1) for i in range(k)]
        a = sum(outline[i][0] * outline[(i + 1) % k][1] - outline[(i + 1) % k][0] * outline[i][1] for i in range(k))
        self.trust = True; self.add(vs, fs if a > 0 else [q[::-1] for q in fs], mat, bones); self.trust = False

    def limb_band(self, mat, t, a, b, u, width, off, thick, bones, up=(0, -1, 0), slant=0.0, n=36, reach=.25, power=6):
        """Strap around a limb that runs from a to b, at the fraction u."""
        a, b = V(a), V(b); d = (b - a).normalized(); f = (V(up) - d * V(up).dot(d)).normalized(); s = d.cross(f); g = []
        for i in range(n + 1):
            w = 2 * math.pi * i / n; o = f * math.cos(w) + s * math.sin(w); row = []
            for k in (-1, 0, 1):
                c = a.lerp(b, u) + d * (k * width / 2 + slant * math.sin(w)); h = t.ray_cast(c + o * .001, o, reach)
                row.append((h[0] if h[0] is not None else c + o * .05) + o * off)
            g.append(row)
        self.sheet(mat, g, thick, bones, power=power)
        return g

    # ------------------------------------------------------------ face

    def face(self, kind, skin, lips=True, x=.0362, z=-.0076, w=.0205, h=.0100, tilt=.12, **k):
        """Painted head (materials white, iris, pupil, spark, lash, brow) from anatomy.head_mesh(kind)."""
        hm = anatomy.head_mesh(kind)
        self.put(skin, keep(hm, lambda v: v[:, 2] > 1.625), ["Head", "Neck"], lambda v: np.stack([v[:, 0], np.where(v[:, 1] < -.03, v[:, 2] - 1.8, 1.0)], 1), power=9)
        self.head_center, self.head_size, self.face_tree = V((0, 0, 1.800)), (.097, .120, .145), tree(hm)
        self.eyes("white", "iris", "pupil", "spark", "lash", "brow", x=x, z=z, w=w, h=h, tilt=tilt, **k)
        self.HC, self.HR = np.array([0, .014, 1.838]), np.array([.0985, .1215, .1080])
        return hm

    # ------------------------------------------------------------ hair: locks that grow from the scalp, lie on the skull and fall

    def scalp(self, mat, front=80, back=122, temple=10):
        g = []
        for j in range(15):
            row = []
            for i in range(49):
                a = 2 * math.pi * i / 48; f = math.cos(a)
                lim = front + (back - front) * smooth((1 - f) / 1.25) - temple * math.exp(-((abs(math.degrees(math.atan2(math.sin(a), f))) - 78) / 14) ** 2)
                t = math.radians(lim) * (1 - j / 14); k = 1.012 if j else .97
                row.append(V(self.HC + self.HR * k * np.array([math.sin(t) * math.sin(a), -math.sin(t) * math.cos(a), math.cos(t)])))
            g.append(row)
        self.sheet(mat, g, .003, "Head")

    def strand_from(self, mat, P, N, width, thick, bones="Head", seed=0.0, prof=None, power=5):
        """Clump of hair along a curve: two ridges on top, flat underneath, tapering to a point."""
        P, N, n = arr(P), arr(N), len(P)
        T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); X = np.cross(T, N); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9); N = np.cross(X, T)
        prof = np.interp(np.linspace(0, 1, n), [0, .12, .25, .5, .62, .75, .87, 1], [.62, .92, 1, .95, .84, .66, .42, .05]) if prof is None else prof
        sec = [(-1, -.10), (-.62, .55), (-.22, .80), (.10, .62), (.45, .92), (1, -.05), (.4, -.38), (-.4, -.38)]
        vs, pa = [], []
        for i in range(n):
            for sx, sn in sec:
                vs.append(P[i] + X[i] * sx * width * prof[i] + N[i] * sn * thick * (prof[i] * .6 + .4 * (prof[i] > .1)) - N[i] * abs(sx) ** 2 * width * .22 * prof[i])
                pa.append(((sx + 1) / 2 + seed, i / (n - 1)))
        q = len(sec); fs = [(i * q + k, i * q + (k + 1) % q, (i + 1) * q + (k + 1) % q, (i + 1) * q + k) for i in range(n - 1) for k in range(q)] + [tuple(range(q))[::-1], tuple((n - 1) * q + k for k in range(q))]
        self.add(vs, fs, mat, bones, power=power, pat=pa)

    def lock(self, mat, az, th, flow, length, width, thick, lift=.35, fall=1.0, layer=.012, n=9, curl=0.0, flick=0.0, bones="Head"):
        """az: 0 front, 90 hero's left; th from the crown; flow = direction (x, y, z) the hair is combed to."""
        HC, HR = self.HC, self.HR; a, t = math.radians(az), math.radians(th)
        p = HC + HR * np.array([math.sin(t) * math.sin(a), -math.sin(t) * math.cos(a), math.cos(t)])
        nr = lambda q: unit((q - HC) / HR ** 2)
        n0 = nr(p); d = arr(flow); d = unit(d - n0 * (d @ n0)); d = unit(d + n0 * lift)
        P, N = [p - n0 * .004], [n0]; ds = length / (n - 1)
        for i in range(n - 1):
            u = (i + 1) / (n - 1)
            d = d + np.array([0, 0, -1]) * fall * ds * 9 + np.cross(nr(p), d) * curl * ds * 10
            if flick and u > .6: d = d + nr(p) * flick * ds * 14
            d = unit(d); p = p + d * ds
            R = HR * np.array([1, 1, 1.0 if p[2] > HC[2] else 1.5]); k = (p - HC) / (R + layer * (1 - .5 * u)); r = np.linalg.norm(k)
            if r < 1: p = HC + (p - HC) / r; q = nr(p); d = unit(d - q * min(0, d @ q))
            P.append(p); N.append(nr(p))
        self.strand_from(mat, P, N, width, thick, bones, az * .013)
