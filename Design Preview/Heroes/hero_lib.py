"""Shared toolkit for the Blender heroes: soft-weighted parts, faces, hair, rig, pose solver, cloth-like chains, baking, export.

Space: Z up, the hero faces -Y, the hero's left hand is +X. Total height about 2 units.
Run a hero with:  blender -b --factory-startup -P build_armorer.py -- <output folder> [preview]
"""
import math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

V = Vector
FPS = 30


def rgb(h, mul=1.0):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(min(1.0, (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) * mul) for x in c) + (1.0,)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def flip_name(n):
    return n[:-2] + (".R" if n.endswith(".L") else ".L") if n[-2:] in (".L", ".R") else n


# ---------------------------------------------------------------- skeleton

def human_bones():
    b = {
        "Root": (V((0, 0, 0)), V((0, 0, .2)), None),
        "Hips": (V((0, 0, 1.0)), V((0, 0, 1.12)), "Root"),
        "Spine": (V((0, 0, 1.12)), V((0, .01, 1.30)), "Hips"),
        "Chest": (V((0, .01, 1.30)), V((0, .01, 1.55)), "Spine"),
        "Neck": (V((0, .01, 1.55)), V((0, 0, 1.65)), "Chest"),
        "Head": (V((0, 0, 1.65)), V((0, 0, 2.0)), "Neck"),
        "Clavicle.L": (V((.04, .01, 1.50)), V((.175, .01, 1.49)), "Chest"),
        "UpperArm.L": (V((.185, .01, 1.485)), V((.365, .015, 1.255)), "Clavicle.L"),
        "Forearm.L": (V((.365, .015, 1.255)), V((.53, -.015, 1.045)), "UpperArm.L"),
        "Hand.L": (V((.53, -.015, 1.045)), V((.625, -.03, .915)), "Forearm.L"),
        "Thigh.L": (V((.095, 0, .98)), V((.115, -.012, .54)), "Hips"),
        "Shin.L": (V((.115, -.012, .54)), V((.125, .02, .10)), "Thigh.L"),
        "Foot.L": (V((.125, .02, .10)), V((.135, -.17, .03)), "Shin.L"),
    }
    for n in [k for k in b if k.endswith(".L")]:
        h, t, p = b[n]
        b[flip_name(n)] = (V((-h.x, h.y, h.z)), V((-t.x, t.y, t.z)), flip_name(p))
    return b


# ---------------------------------------------------------------- geometry

class Model:
    def __init__(self, bones, mats):
        self.bones, self.mats, self.parts = bones, mats, []
        self.group = "Body"
        self.trust = False                                                            # True: faces already point outward, leave them alone

    # every part: verts, faces, material, allowed bones (weights by distance) or a fixed {bone: weight}
    def add(self, verts, faces, mat, bones, mirror=False, power=5, pat=None):   # pat: (across, along) per vertex, for stripes and seams
        assert mat in self.mats, mat
        self.parts.append(([V(v) for v in verts], [tuple(f) for f in faces], mat, bones, self.group, power, pat, self.trust))
        if mirror:
            mb = {flip_name(k): w for k, w in bones.items()} if isinstance(bones, dict) else [flip_name(x) for x in ([bones] if isinstance(bones, str) else bones)]
            self.parts.append(([V((-v[0], v[1], v[2])) for v in verts], [tuple(reversed(f)) for f in faces], mat, mb, self.group, power, pat, self.trust))

    @staticmethod
    def _resample(rows, steps):
        """Catmull-Rom through rows of numbers."""
        rows = np.array(rows, float)
        n = len(rows)
        if steps is None or n < 3:
            steps = steps or n
        out = []
        for i in range(steps):
            u = i / (steps - 1) * (n - 1)
            k = min(int(u), n - 2)
            t = u - k
            p0, p1, p2, p3 = rows[max(k - 1, 0)], rows[k], rows[k + 1], rows[min(k + 2, n - 1)]
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        return np.array(out)

    def rings(self, pts, rad, steps=None, sides=16, p=2.0, up=(0, -1, 0), arc=None, twist=0.0):
        rad = [(r, r) if not isinstance(r, (tuple, list)) else r for r in rad]
        rows = self._resample([list(a) + list(b) for a, b in zip(pts, rad)], steps or len(pts))
        out = []
        prev_side = None
        for i, row in enumerate(rows):
            a, b = rows[max(i - 1, 0)][:3], rows[min(i + 1, len(rows) - 1)][:3]
            d = V(b - a)
            d = d.normalized() if d.length > 1e-6 else V((0, 0, 1))
            side = V(up).cross(d)
            if side.length < 1e-3: side = prev_side or d.orthogonal()
            side.normalize()
            prev_side = side
            front = d.cross(side).normalized()
            c, ra, rb = V(row[:3]), max(row[3], 1e-4), max(row[4], 1e-4)
            n = sides if arc is None else sides + 1
            ring = []
            for k in range(n):
                an = (2 * math.pi * k / sides if arc is None else math.radians(arc[0] + (arc[1] - arc[0]) * k / sides)) + twist
                x, y = math.cos(an), math.sin(an)
                m = (abs(x) ** p + abs(y) ** p) ** (-1 / p)
                ring.append(c + side * (x * m * ra) + front * (y * m * rb))
            out.append(ring)
        return out

    def tube(self, mat, pts, rad, bones, steps=None, sides=16, p=2.0, up=(0, -1, 0), caps=(1, 1), hollow=0, mirror=False, power=5, closed=False):
        """Lofted tube. radius = r or (side, front). caps: 0 open, 1 rounded, 2 flat. hollow = wall thickness (sleeves, collars)."""
        rg = self.rings(pts, rad, steps, sides, p, up)
        if hollow:
            inner = []
            for ring in rg:
                c = sum(ring, V()) / len(ring)
                inner.append([v + (c - v).normalized() * min(hollow, (c - v).length * .9) for v in ring])
            rg = rg + inner[::-1]
            closed = True
        elif not closed:
            for end in (0, 1):
                if caps[end] != 1: continue
                ring, nxt = (rg[0], rg[1]) if end == 0 else (rg[-1], rg[-2])
                c = sum(ring, V()) / len(ring)
                d = (c - sum(nxt, V()) / len(nxt)).normalized()
                r = min((v - c).length for v in ring)
                extra = [[c + (v - c) * math.cos(a) + d * r * .75 * math.sin(a) for v in ring] for a in (.5, 1.0, 1.35)]
                rg = extra[::-1] + rg if end == 0 else rg + extra
        n = len(rg[0])
        vs = [v for ring in rg for v in ring]
        fs = []
        m = len(rg)
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            for k in range(n):
                l = (k + 1) % n
                fs.append((i * n + k, i * n + l, j * n + l, j * n + k))
        if not closed:
            for end, on in enumerate(caps):
                if not on: continue
                ring = range(0, n) if end == 0 else range((m - 1) * n, m * n)
                vs.append(sum((vs[i] for i in ring), V()) / n)
                c, ring = len(vs) - 1, list(ring)
                for k in range(n):
                    a, b = ring[k], ring[(k + 1) % n]
                    fs.append((c, b, a) if end == 0 else (c, a, b))
        run = [0.0]
        for a, b in zip(rg, rg[1:]): run.append(run[-1] + (sum(a, V()) / n - sum(b, V()) / n).length)
        pat = [(k / n, run[i]) for i in range(m) for k in range(n)] + [(0.0, 0.0)] * (len(vs) - m * n)
        self.add(vs, fs, mat, bones, mirror, power, pat)
        return rg

    def sheet(self, mat, grid, thick, bones, mirror=False, power=5):
        """Cloth panel with thickness from a grid of points [row][column]."""
        r, c = len(grid), len(grid[0])
        g = [[V(p) for p in row] for row in grid]
        nor = [[None] * c for _ in range(r)]
        for i in range(r):
            for k in range(c):
                du = g[i][min(k + 1, c - 1)] - g[i][max(k - 1, 0)]
                dv = g[min(i + 1, r - 1)][k] - g[max(i - 1, 0)][k]
                n = du.cross(dv)
                nor[i][k] = n.normalized() if n.length > 1e-9 else V((0, -1, 0))
        vs = [g[i][k] + nor[i][k] * thick / 2 for i in range(r) for k in range(c)] + [g[i][k] - nor[i][k] * thick / 2 for i in range(r) for k in range(c)]
        o = r * c
        fs = []
        for i in range(r - 1):
            for k in range(c - 1):
                a = i * c + k
                fs.append((a, a + 1, a + c + 1, a + c))
                fs.append((o + a, o + a + c, o + a + c + 1, o + a + 1))
        for k in range(c - 1):
            a = k; fs.append((a + 1, a, o + a, o + a + 1))
            a = (r - 1) * c + k; fs.append((a, a + 1, o + a + 1, o + a))
        for i in range(r - 1):
            a = i * c; fs.append((a, a + c, o + a + c, o + a))
            a = i * c + c - 1; fs.append((a + c, a, o + a, o + a + c))
        run = [0.0]
        for i in range(1, r): run.append(run[-1] + (g[i][c // 2] - g[i - 1][c // 2]).length)
        pat = [(k / (c - 1), run[i]) for i in range(r) for k in range(c)] * 2
        self.add(vs, fs, mat, bones, mirror, power, pat)

    def arc_sheet(self, mat, pts, rad, arc, thick, bones, steps=None, sides=16, p=2.0, up=(0, -1, 0), mirror=False, power=5):
        self.sheet(mat, self.rings(pts, rad, steps, sides, p, up, arc), thick, bones, mirror, power)

    def prim(self, kind, mat, loc, size, bones, rot=(0, 0, 0), bevel=0.0, seg=16, mirror=False, top=1.0, axis=None):
        """box / ball / cyl (along Z) with full sizes; top = top radius factor for cones; axis aims Z somewhere."""
        bm = bmesh.new()
        if kind == "box":
            bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
            if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=.6)
        elif kind == "ball":
            bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2 + 2), radius=.5)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=.5, radius2=.5 * top, depth=1)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
            if bevel:
                es = [e for e in bm.edges if len(e.link_faces) == 2 and any(len(f.verts) > 4 for f in e.link_faces)]
                bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, affect="EDGES", profile=.6)
        m = Matrix.Translation(V(loc)) @ (V(axis).to_track_quat("Z", "Y").to_matrix().to_4x4() if axis is not None else Matrix.Identity(4)) @ \
            Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
        bm.verts.index_update()
        self.add([m @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, bones, mirror)
        bm.free()

    def ring(self, mat, center, r, thick, bones, axis=(0, 0, 1), sides=28, wall=8, mirror=False, squash=1.0, p=2.0, arc=360):
        """Torus (or part of one)."""
        q = V(axis).to_track_quat("Z", "Y")
        full = arc >= 360
        pts = [V(center) + q @ V((math.cos(a) * r, math.sin(a) * r * squash, 0)) for a in (math.radians(arc) * i / (sides if full else sides - 1) - math.radians(arc) / 2 for i in range(sides))]
        t = thick if isinstance(thick, tuple) else (thick, thick)
        ax = V(axis).normalized()
        rg = []
        for i, c in enumerate(pts):
            d = (pts[(i + 1) % sides] - pts[i - 1]) if full or 0 < i < sides - 1 else (pts[min(i + 1, sides - 1)] - pts[max(i - 1, 0)])
            d.normalize()
            out = d.cross(ax).normalized()
            ring = []
            for k in range(wall):
                a = 2 * math.pi * k / wall
                x, y = math.cos(a), math.sin(a)
                m = (abs(x) ** p + abs(y) ** p) ** (-1 / p)
                ring.append(c + out * x * m * t[0] + ax * y * m * t[1])
            rg.append(ring)
        vs = [v for g in rg for v in g]
        fs = [(i * wall + k, i * wall + (k + 1) % wall, ((i + 1) % sides) * wall + (k + 1) % wall, ((i + 1) % sides) * wall + k) for i in range(sides if full else sides - 1) for k in range(wall)]
        if not full: fs += [tuple(reversed(range(wall))), tuple(range((sides - 1) * wall, sides * wall))]
        self.add(vs, fs, mat, bones, mirror)

    def lock(self, mat, pts, width, thick, bones, center=(0, 0, 1.82), steps=8, sides=8, mirror=False, root=.75):
        """Hair clump: flattened, tapered to a point, lying on the head."""
        pts = [V(p) for p in pts]
        out = pts[len(pts) // 2] - V(center)
        n = len(pts)
        prof = [root if i == 0 else (1.0 - (i / (n - 1)) ** 1.8 * .97) for i in range(n)]
        self.tube(mat, pts, [(width * q, thick * q) for q in prof], bones, steps=steps, sides=sides, p=1.7, up=out, caps=(1, 1), mirror=mirror)

    # ------------------------------------------------------------ head and face

    def head(self, skin, center=(0, 0, 1.815), size=(.128, .145, .172), jaw=.40, chin=.012, seg=(56, 40), nose=.020, cheek=0.0):
        c = V(center)
        vs, fs = [], []
        nu, nv = seg
        for j in range(nv + 1):
            th = math.pi * j / nv
            for i in range(nu):
                ph = 2 * math.pi * i / nu
                x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
                low = max(0.0, -z)
                front = max(0.0, -y)
                w = 1 - jaw * smooth(low * 1.02) ** 1.7 - .05 * smooth(low * 3)
                px, py, pz = x * size[0] * w, y * size[1], z * size[2]
                if y > 0: py *= 1 - .45 * smooth(low * 1.3)                              # nape
                else: py *= 1 - .10 * smooth(low * 1.2)
                py -= chin * smooth((low - .55) / .4) * front                            # chin
                py += .010 * front ** 3 * math.exp(-((z - .02) / .22) ** 2) * (1 - math.exp(-(x / .16) ** 2))   # eye area sits back
                nz = (z + .22) / .17
                py -= nose * math.exp(-(x / .085) ** 2 - nz * nz) * (front > .5)
                px += math.copysign(cheek, x) * math.exp(-((z + .25) / .25) ** 2) * front if abs(x) > .2 else 0
                vs.append(c + V((px, py, pz)))
        for j in range(nv):
            for i in range(nu):
                a, b = j * nu + i, j * nu + (i + 1) % nu
                fs.append((a, a + nu, b + nu, b))
        self.add(vs, fs, skin, "Head")
        self.face_tree = BVHTree.FromPolygons(vs, fs)
        self.head_center, self.head_size = c, size

    def decal(self, mat, outline, lift=.0012, rows=4, mirror=False, thick=0.0):
        """Flat shape (x, z relative to the head centre) laid onto the face."""
        cx = sum(p[0] for p in outline) / len(outline)
        cz = sum(p[1] for p in outline) / len(outline)
        n = len(outline)
        vs, fs = [], []
        def put(x, z, l):
            o = V((self.head_center.x + x, -1, self.head_center.z + z))
            hit = self.face_tree.ray_cast(o, V((0, 1, 0)))
            return (hit[0] + hit[1] * l * (1 if hit[1].y < 0 else -1)) if hit[0] is not None else o + V((0, .9, 0))
        for r in range(rows, 0, -1):
            for x, z in outline:
                t = r / rows
                vs.append(put(cx + (x - cx) * t, cz + (z - cz) * t, lift if r < rows else lift * .55))
        vs.append(put(cx, cz, lift))
        area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
        for r in range(rows - 1):
            for k in range(n):
                a, b = r * n + k, r * n + (k + 1) % n
                fs.append((a, b, b + n, a + n) if area > 0 else (a, a + n, b + n, b))
        for k in range(n):
            a, b = (rows - 1) * n + k, (rows - 1) * n + (k + 1) % n
            fs.append((a, b, len(vs) - 1) if area > 0 else (b, a, len(vs) - 1))
        self.add(vs, fs, mat, "Head", mirror)

    def eyes(self, white, iris, pupil, light, lash, brow, x=.050, z=-.008, w=.029, h=.021, tilt=.10, brow_z=.045, brow_tilt=.18, brow_w=.034, brow_t=.0055):
        def oval(cx, cz, a, b, n=20, k=1.0): return [(cx + math.cos(t) * a, cz + math.sin(t) * b * (k if math.sin(t) < 0 else 1)) for t in (2 * math.pi * i / n for i in range(n))]
        sk = lambda pts: [(px, pz + (px - x) * tilt) for px, pz in pts]
        self.decal(white, sk(oval(x, z, w, h, 24, .8)), .0012, mirror=True)
        self.decal(iris, oval(x - .002, z + .001, h * .74, h * .92), .0020, mirror=True)
        self.decal(pupil, oval(x - .002, z + .002, h * .36, h * .50), .0026, rows=3, mirror=True)
        for s in (1, -1): self.decal(light, oval(s * (x - .002) + .006, z + .0085, .0045, .0055, 10), .0032, rows=2)
        up = [(x + math.cos(t) * w * 1.10, z + math.sin(t) * h * 1.04) for t in np.linspace(math.pi * .97, -.02, 14)]
        lo = [(x + math.cos(t) * w * 1.02, z + math.sin(t) * h * .70) for t in np.linspace(0, math.pi * .97, 14)]
        self.decal(lash, sk(up + [(x + w * 1.28, z + .004)] + lo), .0030, rows=2, mirror=True)
        bx = [x - brow_w * .95 + brow_w * 2 * i / 9 for i in range(10)]
        f = lambda q: z + brow_z + (q - x) * brow_tilt - ((q - x) / brow_w) ** 2 * .006
        self.decal(brow, [(q, f(q) + brow_t * (1 - .55 * max(0, (q - x) / brow_w))) for q in bx] + [(q, f(q) - brow_t * (1 - .75 * max(0, (q - x) / brow_w))) for q in bx[::-1]], .0030, rows=2, mirror=True)

    def mouth(self, mat, z=-.088, w=.020, t=.0022, smile=.004):
        xs = [-w + 2 * w * i / 10 for i in range(11)]
        f = lambda q: z + smile * (q / w) ** 2
        self.decal(mat, [(q, f(q) + t * (1 - (q / w) ** 4 * .8)) for q in xs] + [(q, f(q) - t * (1 - (q / w) ** 4 * .8)) for q in xs[::-1]], .0012, rows=2)

    def ears(self, skin, z=-.015):
        c, s = self.head_center, self.head_size
        self.tube(skin, [c + V((s[0] * .93, .016, z - .030)), c + V((s[0] * 1.05, .024, z)), c + V((s[0] * 1.03, .030, z + .032))], [(.010, .012), (.012, .021), (.009, .013)], "Head", steps=7, sides=10, up=(1, 0, 0), mirror=True)

    def hand(self, skin, side="L", curl=1.0, glove=None, tips=None):
        """Loosely closed hand around a grip that runs along the thumb direction."""
        h, t, _ = self.bones["Hand." + side]
        d = (t - h).normalized()
        fwd = V((0, -1, 0)); fwd = (fwd - d * fwd.dot(d)).normalized()            # thumb side
        out = d.cross(fwd).normalized() * (1 if side == "L" else -1)               # back of the hand (away from the body)
        if out.x * (1 if side == "L" else -1) < 0: out = -out
        g = glove or skin
        B = "Hand." + side
        at = lambda a, f, o: h + d * a + fwd * f + out * o
        self.tube(g, [at(-.012, 0, 0), at(.030, .002, .002), at(.075, .002, .006), at(.092, .002, .004)], [(.028, .024), (.038, .022), (.043, .021), (.038, .016)], B, steps=8, sides=14, p=2.6, up=out)
        for i in range(4):
            f = .032 - i * .0215
            L = (.040, .044, .041, .034)[i]
            p0, p1 = at(.086, f, .006), at(.086 + L * .75, f, -.004 - .012 * curl)
            p2, p3 = p1 + d * (.022 * (1 - curl)) - out * (.028 * (.4 + .6 * curl)), at(.092, f, -.040 * curl - .010)
            self.tube(g if tips is None else g, [p0, p1], [.0118, .0112], B, steps=4, sides=8, up=fwd)
            self.tube(tips or g, [p1, p2, p3], [.0112, .0106, .0088], B, steps=6, sides=8, up=fwd)
        self.tube(tips or g, [at(.022, .034, -.004), at(.052, .056, -.014), at(.082, .052, -.028)], [.0145, .0130, .0095], B, steps=6, sides=8, up=out)

    # ------------------------------------------------------------ hair and bands

    def cap(self, mat, line, grow=.012, bones="Head", nu=48, nv=16):
        """Scalp: covers the skull down to line(phi) degrees from the crown (phi: -90 = face, 90 = back)."""
        c, s = self.head_center, self.head_size
        g = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                ph = 360 * i / nu - 270
                th = math.radians(line(ph) * j / nv)
                a = math.radians(ph)
                k = 1 + grow / s[0] * (1 if j < nv else .3)
                low = max(0, -math.cos(th))
                row.append(c + V((math.sin(th) * math.cos(a) * s[0] * k * (1 - .25 * low), math.sin(th) * math.sin(a) * s[1] * k * (1 - .45 * smooth(low * 1.3) * (math.sin(a) > 0)), math.cos(th) * s[2] * k)))
            g.append(row)
        self.sheet(mat, g[::-1], .004, bones)

    def strand(self, mat, az, th0, th1, width, thick=.013, lift=.06, tip=.10, drift=0, base=1.05, n=6, bones="Head", bend=0, center=None):
        """Hair clump along the skull from th0 to th1 degrees below the crown; tip = how far the end stands off."""
        c, s = center or self.head_center, self.head_size
        pts = []
        for i in range(n):
            t = i / (n - 1)
            th, a = math.radians(th0 + (th1 - th0) * t), math.radians(az + drift * t * t)
            k = base + lift * math.sin(math.pi * min(1, t * 1.1)) + tip * t * t
            pts.append(c + V((math.sin(th) * math.cos(a) * s[0] * k, math.sin(th) * math.sin(a) * s[1] * k, math.cos(th) * s[2] * k + bend * t * t)))
        self.lock(mat, pts, width, thick, bones, center=c)

    def surface(self, *names):
        """Ray target made of the parts added so far (all, or those with these materials)."""
        vs, fs = [], []
        for v, f, m, *_ in self.parts:
            if names and m not in names: continue
            o = len(vs); vs += v; fs += [tuple(i + o for i in q) for q in f]
        return BVHTree.FromPolygons(vs, fs)

    @staticmethod
    def on(tree, ang, z, off, axis=(0, 0)):
        """Point on the surface seen from outside at this angle (0 = front, 90 = hero's left) and height."""
        a = math.radians(ang)
        d = V((math.sin(a), -math.cos(a), 0))
        o = V((axis[0], axis[1], z)) + d * .9
        hit = tree.ray_cast(o, -d)
        return (hit[0] if hit[0] is not None else V((axis[0], axis[1], z)) + d * .13) + d * off

    def band(self, mat, tree, path, width, thick, bones, n=40, off=.004, closed=False, power=5):
        """Strap following the body: path(t) -> (angle, height)."""
        mid = [self.on(tree, *path(i / n), off) for i in range(n + 1)]
        nr = [V((math.sin(math.radians(path(i / n)[0])), -math.cos(math.radians(path(i / n)[0])), 0)) for i in range(n + 1)]
        g = []
        for i in range(n + 1):
            d = (mid[min(i + 1, n)] - mid[max(i - 1, 0)]).normalized()
            w = nr[i].cross(d).normalized()
            row = []
            for k in (-1, -.5, 0, .5, 1):
                q = mid[i] + w * width / 2 * k
                a = math.degrees(math.atan2(q.x, -q.y))
                row.append(self.on(tree, a, q.z, off))
            g.append(row)
        self.sheet(mat, g, thick, bones, power=power)

    # ------------------------------------------------------------ weights and objects

    def weights(self, verts, bones, power):
        """Distance weights of many vertices at once, four bones at most."""
        P = np.array([tuple(v) for v in verts])
        W = []
        for b in bones:
            h, t = np.array(self.bones[b][0]), np.array(self.bones[b][1])
            ab = t - h
            u = np.clip((P - h) @ ab / (ab @ ab), 0, 1)[:, None]
            W.append(1 / np.maximum(.004, np.linalg.norm(P - h - ab * u, axis=1)) ** power)
        W = np.array(W).T
        if W.shape[1] > 4: W[W < np.sort(W, axis=1)[:, -4][:, None]] = 0
        W /= W.sum(1, keepdims=True)
        return [{b: float(q) for b, q in zip(bones, row) if q > .01} for row in W]

    def build(self, name, group, arm):
        parts = [p for p in self.parts if p[4] == group]
        vs, fs, mi, wl = [], [], [], []
        used, pats, trusted = [], [], []
        for part in parts:
            verts, faces, mat, bones, _, power, pat = part[:7]
            trusted += [int(len(part) > 7 and part[7])] * len(faces)
            pats += pat if pat is not None else [(0.0, 0.0)] * len(verts)
            o = len(vs)
            vs += verts
            fs += [tuple(i + o for i in f) for f in faces]
            if mat not in used: used.append(mat)
            mi += [used.index(mat)] * len(faces)
            if isinstance(bones, str): bones = [bones]
            if not isinstance(bones, dict) and len(bones) > 1 and len(verts) > 400:
                wl += self.weights(verts, bones, power)
                continue
            for v in verts:
                if isinstance(bones, dict): w = dict(bones)
                elif len(bones) == 1: w = {bones[0]: 1.0}
                else:
                    w = {}
                    for b in bones:
                        h, t = self.bones[b][0], self.bones[b][1]
                        ab = t - h
                        u = max(0.0, min(1.0, (v - h).dot(ab) / ab.length_squared))
                        w[b] = 1.0 / (max(.004, (v - h - ab * u).length) ** power)
                    top = sorted(w.items(), key=lambda q: -q[1])[:4]
                    s = sum(q[1] for q in top)
                    w = {b: q / s for b, q in top if q / s > .01}
                wl.append(w)
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        for m in used: me.materials.append(self.mats[m]["mat"])
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(fs))
        at = me.attributes.new("pat", "FLOAT2", "POINT"); at.data.foreach_set("vector", np.array(pats, np.float32).ravel())
        me.attributes.new("trusted", "INT", "FACE").data.foreach_set("value", trusted)
        me.validate(clean_customdata=False)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        for b in {k for w in wl for k in w}: ob.vertex_groups.new(name=b)
        for i, w in enumerate(wl):
            for b, q in w.items(): ob.vertex_groups[b].add([i], q, "REPLACE")
        bm = bmesh.new(); bm.from_mesh(me); lay = bm.faces.layers.int["trusted"]
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not f[lay]])
        bm.to_mesh(me); bm.free()
        me.set_sharp_from_angle(angle=math.radians(48))
        ob.parent = arm
        md = ob.modifiers.new("Rig", "ARMATURE"); md.object = arm
        return ob


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS


def materials(spec):
    """name: (hex, roughness, metal, glow) -> preview materials; the bake uses the same numbers."""
    out = {}
    for n, (hx, rough, metal, glow) in spec.items():
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = rgb(hx)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        if glow:
            p.inputs["Emission Color"].default_value = rgb(hx)
            p.inputs["Emission Strength"].default_value = glow
        out[n] = dict(mat=m, hex=hx, rough=rough, metal=metal, glow=glow)
    return out


def make_armature(bones, name="Rig"):
    a = bpy.data.armatures.new(name)
    o = bpy.data.objects.new(name, a)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, p) in bones.items():
        e = a.edit_bones.new(n); e.head, e.tail = h, t
    for n, (h, t, p) in bones.items():
        if p: a.edit_bones[n].parent = a.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in o.pose.bones: pb.rotation_mode = "QUATERNION"
    return o


# ---------------------------------------------------------------- poses

def rot(e):
    """Degrees around the model axes. +x leans forward/pitches down, +z turns to the hero's left, +y tilts to the hero's right."""
    return Matrix.Rotation(math.radians(e[2]), 3, "Z") @ Matrix.Rotation(math.radians(e[1]), 3, "Y") @ Matrix.Rotation(math.radians(e[0]), 3, "X")


def frame_of(d, up):
    d = V(d).normalized()
    u = V(up) - d * V(up).dot(d)
    u = u.normalized() if u.length > 1e-5 else d.orthogonal().normalized()
    return Matrix((d, u, d.cross(u))).transposed()


# Hands are targets in chest space (they follow the torso), feet are targets on the ground.
BASE = {
    "hips": (0, 0, 0), "hips_r": (0, 0, 0), "spine": (0, 0, 0), "chest": (0, 0, 0), "neck": (0, 0, 0), "head": (0, 0, 0),
    "hand.L": (.33, -.05, 1.02), "elbow.L": (.35, 1, -.2), "aim.L": (.05, -.25, -1), "top.L": (0, -1, 0),
    "hand.R": (-.33, -.05, 1.02), "elbow.R": (-.35, 1, -.2), "aim.R": (-.05, -.25, -1), "top.R": (0, -1, 0),
    "foot.L": (.14, .0, .10), "foot_r.L": (0, 0, 8), "knee.L": (.18, -1, 0),
    "foot.R": (-.14, .04, .10), "foot_r.R": (0, 0, -14), "knee.R": (-.25, -1, 0),
    "clav.L": (0, 0, 0), "clav.R": (0, 0, 0),
    "staff": (0, 0, 1), "fix.L": (0, 0, 0), "fix.R": (0, 0, 0), "fix.S": (0, 0, 0),   # fix = 1: hand target in model space (steady aim)
}


def mix(a, b, t):
    return {k: tuple(x + (y - x) * t for x, y in zip(a[k], b[k])) for k in a}


EASE = {"io": smooth, "in": lambda t: t * t, "out": lambda t: 1 - (1 - t) ** 2.4, "lin": lambda t: t, "snap": lambda t: 1 - (1 - t) ** 4}


def hand_turn(a, b):
    """Two ways to hold something (aim, top): None if blending the vectors turns the hand evenly, else a function (0..1) that turns it
    the short way. Vectors that pass each other on the way would flip the hand, and the weapon in it, within a single frame."""
    q = [frame_of([x + (y - x) * i / 16 for x, y in zip(a[0], b[0])], [x + (y - x) * i / 16 for x, y in zip(a[1], b[1])]).to_quaternion() for i in range(17)]
    ang = lambda p, r: math.degrees(2 * math.acos(min(1.0, abs(p.dot(r))))); steps = [ang(p, r) for p, r in zip(q, q[1:])]
    if max(steps) < max(12, sum(steps) / 16 * 2.2) and sum(steps) - ang(q[0], q[-1]) < 25: return None
    end = q[-1] if q[0].dot(q[-1]) >= 0 else -q[-1]
    def at(u): m = q[0].slerp(end, u).to_matrix(); return tuple(m.col[0]), tuple(m.col[1])
    return at


def keyed(keys, base):
    """keys: [(frame, changes, ease)] -> function(frame) -> full pose. "io" keys are passed in motion: the body only comes to rest
    where a movement turns round or a sharper ease begins, not at every key (stopping at each one looks like a machine)."""
    ks = [(f, {**base, **c}, e) for f, c, e in keys]; soft = ("io",); slopes = []
    for i, (f, p, e) in enumerate(ks):
        go = 0 < i < len(ks) - 1 and e in soft and ks[i + 1][2] in soft
        def slope(k, j):
            if not go: return 0.0
            h0, h1 = f - ks[i - 1][0], ks[i + 1][0] - f; a, b = (p[k][j] - ks[i - 1][1][k][j]) / h0, (ks[i + 1][1][k][j] - p[k][j]) / h1
            return 0.0 if a * b <= 0 else (3 * (h0 + h1)) / ((2 * h1 + h0) / a + (h1 + 2 * h0) / b)      # never swings past a key
        slopes.append({k: [slope(k, j) for j in range(len(v))] for k, v in p.items()})
    def flow(i, f):
        (f0, a, _), (f1, b, _) = ks[i], ks[i + 1]; h = f1 - f0; t = (f - f0) / h; u = 1 - t
        return {k: tuple(x * (1 + 2 * t) * u * u + m * h * t * u * u + y * t * t * (3 - 2 * t) - w * h * t * t * u for x, y, m, w in zip(a[k], b[k], slopes[i][k], slopes[i + 1][k])) for k in a}
    hands = [("aim." + s, "top." + s) for s in "LR"]; turns = [[hand_turn((a[m], a[t]), (b[m], b[t])) if m in a else None for m, t in hands] for (_, a, _), (_, b, _) in zip(ks, ks[1:])]
    def at(f):
        if f <= ks[0][0]: return ks[0][1]
        for i, ((f0, a, _), (f1, b, e)) in enumerate(zip(ks, ks[1:])):
            if f > f1: continue
            p = flow(i, f) if e in soft else mix(a, b, EASE[e]((f - f0) / (f1 - f0)))
            for (m, t), turn in zip(hands, turns[i]):
                if not turn: continue
                far = lambda q: math.sqrt(sum((x - y) ** 2 for k in (m, t) for x, y in zip(p[k], q[k]))); d = far(a); p[m], p[t] = turn(d / max(1e-9, d + far(b)))
            return p
        return ks[-1][1]
    return at


class Animator:
    def __init__(self, arm, bones, chains=()):
        self.arm, self.bones, self.chains = arm, bones, chains
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.order = [b.name for b in arm.data.bones]
        self.clips = {}
        self.only = ("Idle",) if "look" in sys.argv else None                         # a still needs no other clip

    def limb(self, D, parent, up_b, lo_b, target, pole):
        h, k, e = self.bones[up_b][0], self.bones[lo_b][0], self.bones[lo_b][1]
        l1, l2 = (k - h).length, (e - k).length
        s = D[parent] @ h
        to = target - s
        d = min(max(to.length, abs(l1 - l2) + .01), l1 + l2 - .002)
        n = to.normalized()
        po = pole - n * pole.dot(n)
        po = po.normalized() if po.length > 1e-5 else n.orthogonal().normalized()
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        mid = s + n * a + po * math.sqrt(max(0.0, l1 * l1 - a * a))
        end = s + n * d
        back = V((0, 1, 0)) if "Arm" in up_b else V((0, -1, 0)); hinge = n.cross(po)        # both bones roll about the same hinge: the pole itself as reference would turn the lower one round by 180 degrees in a tight bend
        for b, p0, p1 in ((up_b, s, mid), (lo_b, mid, end)):
            r0 = (self.bones[b][1] - self.bones[b][0])
            R = frame_of(p1 - p0, hinge.cross(p1 - p0)) @ frame_of(r0, back).transposed()
            D[b] = Matrix.Translation(p0) @ R.to_4x4() @ Matrix.Translation(-self.bones[b][0])

    def solve(self, p):
        """Deformation matrix of every bone for a pose."""
        D = {"Root": Matrix.Identity(4)}
        def fk(b, e, off=(0, 0, 0)):
            h, par = self.bones[b][0], self.bones[b][2]
            D[b] = D[par] @ Matrix.Translation(h + V(off)) @ rot(e).to_4x4() @ Matrix.Translation(-h)
        fk("Hips", p["hips_r"], p["hips"]); fk("Spine", p["spine"]); fk("Chest", p["chest"]); fk("Neck", p["neck"]); fk("Head", p["head"])
        C = D["Chest"]
        for s in "LR":
            fk("Clavicle." + s, p["clav." + s])
            k = p["fix." + s][0]
            C3 = C.to_quaternion().slerp(Quaternion(), k).to_matrix()
            self.limb(D, "Clavicle." + s, "UpperArm." + s, "Forearm." + s, (C @ V(p["hand." + s])).lerp(V(p["hand." + s]) + V(p["hips"]), k), C3 @ V(p["elbow." + s]))
            b = "Hand." + s
            h, t = self.bones[b][0], self.bones[b][1]
            R = C3 @ frame_of(p["aim." + s], p["top." + s]) @ frame_of(t - h, (0, -1, 0)).transposed()
            D[b] = Matrix.Translation(D["Forearm." + s] @ h) @ R.to_4x4() @ Matrix.Translation(-h)
            self.limb(D, "Hips", "Thigh." + s, "Shin." + s, V(p["foot." + s]), V(p["knee." + s]))
            b = "Foot." + s
            h = self.bones[b][0]
            D[b] = Matrix.Translation(D["Shin." + s] @ h) @ rot(p["foot_r." + s]).to_4x4() @ Matrix.Translation(-h)
        if "Staff" in self.bones:
            h, t = self.bones["Staff"][0], self.bones["Staff"][1]
            R = C.to_quaternion().slerp(Quaternion(), p["fix.S"][0]).to_matrix() @ frame_of(p["staff"], (0, -1, .02)) @ frame_of(t - h, (0, -1, .02)).transposed()
            D["Staff"] = Matrix.Translation(D["Hand.R"] @ h) @ R.to_4x4() @ Matrix.Translation(-h)
        return D

    def clip(self, name, length, pose, loop=False, wind=(0, 0, 0)):
        """pose(frame) for frame 0..length; chains (straps, coat tails) are simulated on top."""
        if self.only and name not in self.only: return
        frames = list(range(length + 1))
        sol = [self.solve(pose(f)) for f in frames]
        if self.chains:
            state = {}
            rounds = 3 if loop else 1
            pre = [0] * 25 if not loop else []
            seq = [(-1, f) for f in pre] + [(r, f) for r in range(rounds) for f in (frames if r == rounds - 1 else frames[:-1])]
            for r, f in seq:
                D = sol[f]
                gust = 1.0 if loop else max(0.0, 1 - f / (length * .45)) if r >= 0 else 1.0    # a one-shot gust dies down
                keep = r == rounds - 1
                res = {}
                for ch in self.chains:
                    par = ch["parent"]
                    legs = [(D[lb] @ self.bones[lb][0], D[lb] @ self.bones[lb][1], rad) for lb, rad in ch.get("collide", ())]
                    out = None
                    if legs:
                        o = D[par].to_3x3() @ V(self.bones[ch["bones"][0]][1] - self.bones[ch["bones"][0]][0]); out = V((o.x * ch.get("side", 1), o.y, 0)).normalized()
                    for b in ch["bones"]:
                        h, t = self.bones[b][0], self.bones[b][1]
                        L = (t - h).length
                        P = res.get(par) or D[par]
                        head = P @ h
                        goal = P.to_3x3() @ (t - h)
                        if ch.get("follow") and b == ch["bones"][0]:
                            fb, k = ch["follow"]
                            goal = goal.lerp(D[fb].to_3x3() @ (t - h), k)
                        elif ch.get("hang"): goal = goal.lerp(D[ch["parent"]].to_3x3() @ (t - h), ch["hang"])      # lower parts hang down again
                        goal = head + goal
                        pos, vel = state.get(b, (goal.copy(), V()))
                        for _ in range(4):
                            acc = (goal - pos) * ch.get("stiff", 90) + V((0, 0, -ch.get("gravity", 9))) + V(wind) * ch.get("wind", 1) * gust - vel * ch.get("damp", 9)
                            vel = vel + acc / (FPS * 4)
                            pos = pos + vel / (FPS * 4)
                            pos = head + (pos - head).normalized() * L
                            if out is not None:                                       # legs push the cloth outwards, never through it
                                for c0, c1, rad in legs:
                                    ax = c1 - c0; al = ax.length; ax = ax / al
                                    for w in ch.get("probe", (1.0, .5)):
                                        q = head.lerp(pos, w); d = q - c0 - ax * min(al, max(0.0, (q - c0).dot(ax)))
                                        dep = d.dot(out); lat = (d - out * dep).length / (rad * ch.get("reach", 1.75))
                                        if lat < 1 and dep < rad * math.sqrt(1 - lat * lat):
                                            pos = pos + out * (rad * math.sqrt(1 - lat * lat) - dep) / w; vel = vel - out * min(0.0, vel.dot(out))
                                pos = head + (pos - head).normalized() * L
                            if pos.z < .035 and head.z - .035 < L:                    # cloth comes to rest on the ground
                                flat = V((pos.x - head.x, pos.y - head.y, 0)); flat = flat.normalized() if flat.length > 1e-4 else V((0, 1, 0))
                                pos = V((head.x, head.y, .035)) + flat * math.sqrt(max(0.0, L * L - (head.z - .035) ** 2)); vel.z = max(0.0, vel.z)
                        state[b] = (pos, vel)
                        rest_up = ch.get("up", (0, 1, 0))
                        R = frame_of(pos - head, P.to_3x3() @ V(rest_up)) @ frame_of(t - h, rest_up).transposed()
                        res[b] = Matrix.Translation(head) @ R.to_4x4() @ Matrix.Translation(-h)
                        par = b
                if keep: sol[f].update(res)
            if loop: sol[-1] = dict(sol[0])
        act = bpy.data.actions.new(name)
        self.arm.animation_data_create()
        self.arm.animation_data.action = act
        last = {}
        for f, D in zip(frames, sol):
            G = {b: D[b] @ self.rest[b] for b in self.order if b in D}
            for b in self.order:
                pb = self.arm.pose.bones[b]
                par = self.bones[b][2]
                if b not in G: G[b] = (G[par] @ (self.rest[par].inverted() @ self.rest[b])) if par else self.rest[b]
                L = (self.rest[par].inverted() @ self.rest[b]).inverted() @ (G[par].inverted() @ G[b]) if par else self.rest[b].inverted() @ G[b]
                q = L.to_quaternion()
                if b in last and last[b].dot(q) < 0: q.negate()
                last[b] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=f)
                if b in ("Hips",) or b.startswith("Float"):
                    pb.location = L.to_translation()
                    pb.keyframe_insert("location", frame=f)
        act.use_fake_user = True
        self.clips[name] = (length, loop)
        return act


def track(keys):
    """Smooth looping curve through [(phase, value, value, ...)], phase 0..1. Tangents follow the neighbours."""
    ks = [(k[0], k[1:]) for k in keys]; n = len(ks)
    def at(i): t, v = ks[i % n]; return t + i // n, v
    def slope(i): (t0, a), (t1, b) = at(i - 1), at(i + 1); return [(y - x) / (t1 - t0) for x, y in zip(a, b)]
    def f(u):
        u = (u - ks[0][0]) % 1.0 + ks[0][0]; i = max(k for k in range(n) if ks[k][0] <= u + 1e-9); (t0, a), (t1, b) = at(i), at(i + 1); h = t1 - t0; t = (u - t0) / h; ma, mb = slope(i), slope(i + 1)
        return [(2 * t ** 3 - 3 * t * t + 1) * p + (t ** 3 - 2 * t * t + t) * h * m + (3 * t * t - 2 * t ** 3) * q + (t ** 3 - t * t) * h * w for p, q, m, w in zip(a, b, ma, mb)]
    return f


def run_cycle(n, front=.29, back=.43, stance=.37, lift=.30, lean=12, bounce=.032, sink=.060, twist=9, sway=.020, drop=4, width=.080, arms=None, base=BASE):
    """Jog in place. u = 0: the left foot lands in front of the body, it leaves the ground far behind it (planted part at a constant speed).
    The hip goes forward with its leg, the shoulders turn against it a moment later, the head stays calm.
    arms(u, s, c): c = 1 when the LEFT leg is in front, so the RIGHT hand swings forward then. Returns pose(frame) and the ground speed."""
    span = front + back; g = span / stance; st = stance; air = 1 - st
    swing = track([(0, -front, .110, -13), (.06, -front + g * .06, .100, -2), (st * .55, -front + g * st * .55, .100, 3), (st * .82, -front + g * st * .82, .128, 20), (st, back, .190, 44), (st + air * .15, back * 1.10, .19 + lift * .52, 72), (st + air * .36, back * .52, .13 + lift, 66),
                   (st + air * .56, -front * .55, .11 + lift * .80, 30), (st + air * .76, -front * 1.32, .11 + lift * .42, -6), (st + air * .92, -front * 1.24, .11 + lift * .10, -16)])
    def foot(u):
        u %= 1.0; y, z, pitch = swing(u)
        return (-front + g * u if u <= st else y), z, pitch
    wave = lambda u, lag=0.0: math.cos(2 * math.pi * (u - lag))
    def pose(f):
        u = f / n; p = dict(base)
        for side, off, sg in (("L", 0, 1), ("R", .5, -1)):
            y, z, pitch = foot(u + off); p["foot." + side] = (sg * (width + .02 * max(0.0, math.sin(2 * math.pi * (u + off - st))) * (1 if (u + off) % 1 > st else 0)), y - .02, z); p["foot_r." + side] = (pitch, 0, sg * 5); p["knee." + side] = (sg * .13, -1, 0)
        land = st * .36                                                                 # the body is lowest here, over the bent knee
        p["hips"] = (sway * wave(u, land + .02), -.02 - .010 * wave(2 * u, 2 * land + .1), -sink - bounce * wave(2 * u, 2 * land))
        hy, hr = -twist * wave(u, .015), -drop * wave(u, land); cy, cr = twist * 1.25 * wave(u, .065), drop * .75 * wave(u, land + .05); nod = 1.8 * wave(2 * u, 2 * land + .16)
        p["hips_r"] = (lean * .42 + 1.2 * wave(2 * u, 2 * land), hr, hy)
        p["spine"] = (lean * .30 + nod * .4, (cr - hr) * .45, (cy - hy) * .42); p["chest"] = (lean * .28 + nod * .6, (cr - hr) * .55, (cy - hy) * .58)
        p["neck"] = (-lean * .42 - nod * .5, -cr * .5, -cy * .50); p["head"] = (-lean * .34 - nod * .35 + .8 * wave(2 * u, 2 * land + .30), -cr * .45, -cy * .42)
        for side, sg in (("L", 1), ("R", -1)): p["clav." + side] = (0, sg * -1.6 * wave(2 * u, 2 * land + .12), 4.0 * wave(u, .09))
        if arms: p.update(arms(u, math.sin(2 * math.pi * (u - .05)), wave(u, .055)))
        return p
    return pose, g / (n / FPS)


def stride(n, front=.385, back=.636, stance=.56, width=.052, lean=13, sink=.080, bounce=.044, sway=.026, twist=9, drop=5, turn=0, out=7, kick=1.0, toe=60, look=.62, bend=(.30, .34, .36, .10), tilt=(0, 0), hunch=(0, 0), arms=None, base=BASE):
    """A loose walking stride: heel first, the foot rolls over the ball, feet close to one line.
    The body sinks onto the front leg, rises over it and is highest just before the next heel lands; chest, shoulders and arms follow a moment later.
    front, back: how far the foot lands before and leaves behind the hip; out: toes turned out (degrees); kick: how high the heel comes up behind; toe: angle of the foot when it leaves; look: how much the head stays up against the lean.
    bend: how the lean is shared by hips, spine, chest and neck; tilt: head to the side and turned; hunch: shoulders forward and up (degrees).
    u = 0: the left heel lands. arms(u, wave): hands for that moment, wave(k * u, lag) = cosine. Returns pose(frame) and the ground speed."""
    g = (front + back) / stance; st = stance; sw_ = 1 - st; q = sw_ / .44; land_ = -24 * min(1.0, front / .385)
    ball, ang = math.hypot(.150, .070), math.atan2(.070, .150)                           # ankle over the ball of the foot
    roll = track([(0, land_), (st * .0625, land_ * .54), (st * .152, 0), (st * .357, 0), (st * .50, 3), (st * .70, toe * .30), (st * .86, toe * .65), (st, toe), (st + .07 * q, toe * 1.17), (st + .15 * q, toe), (st + .22 * q, toe * .57), (st + .29 * q, 6), (st + .35 * q, land_ * .70)])
    lift = track([(st, 0), (st + .06 * q, .060 * kick), (st + .13 * q, .112 * kick), (st + .20 * q, .080 * kick), (st + .27 * q, .034), (st + .34 * q, .012), (1, 0), (1 + st * .2, 0)])
    def planted(u, pitch):                                                               # where the ankle is while heel, sole or ball is on the ground
        y = -front + g * u; a = math.radians(pitch)
        return (y + .10 * math.sin(-a) * .8, .10 * math.cos(a) + .045 * math.sin(-a)) if pitch < 0 else (y - (ball * math.cos(ang) - ball * math.cos(ang + a)), .030 + ball * math.sin(ang + a))
    y1, z1 = planted(st, toe); y0, z0 = planted(0, land_)
    def foot(u):
        u %= 1.0; pitch = roll(u)[0]
        if u <= st: y, z = planted(u, pitch); return y, z, pitch, 0.0
        t = (u - st) / (1 - st); h = 1 - st; m = g * h                                   # swing: leaves and lands with the speed of the ground, so nothing jerks
        y = (2 * t ** 3 - 3 * t * t + 1) * y1 + (t ** 3 - 2 * t * t + t) * m * .55 / max(1.0, q) + (3 * t * t - 2 * t ** 3) * y0 + (t ** 3 - t * t) * m * .75 / max(1.0, q)
        return y, z1 + (z0 - z1) * smooth(t) + lift(u)[0], pitch, math.sin(math.pi * t)
    wave = lambda x, lag=0.0: math.cos(2 * math.pi * (x - lag))
    def pose(f):
        u = f / n; p = dict(base); low = .10                                             # u of the lowest moment
        for side, off, sg in (("L", 0, 1), ("R", .5, -1)):
            y, z, pitch, sw = foot(u + off); p["foot." + side] = (sg * (width + .0043 * out * sw), y - .02, z); p["foot_r." + side] = (pitch, 0, sg * out * (1 - .43 * sw)); p["knee." + side] = (sg * .0143 * out, -1, 0)
        p["hips"] = (sway * wave(u, .21), -.015 - .012 * wave(2 * u, low + .20), -sink - bounce * (wave(2 * u, 2 * low) + .12 * wave(4 * u, 4 * low)))
        hy, hr = -twist * wave(u, .01), -drop * wave(u, .17); cy, cr = twist * .95 * wave(u, .075) + turn, drop * .55 * wave(u, .235); nod = wave(2 * u, 2 * low + .13)
        p["hips_r"] = (lean * bend[0] + 1.6 * wave(2 * u, 2 * low + .04), hr, hy + turn * .35)
        p["spine"] = (lean * bend[1] + 1.1 * nod, (cr - hr) * .5, (cy - hy - turn * .35) * .45); p["chest"] = (lean * bend[2] + 1.6 * wave(2 * u, 2 * low + .19), (cr - hr) * .5, (cy - hy - turn * .35) * .55)
        p["neck"] = (lean * bend[3] - 1.0 * nod, -cr * .5, -cy * .52); p["head"] = (-lean * look - 1.7 * wave(2 * u, 2 * low + .27), -cr * .3 + 1.4 * wave(u, .30) + tilt[0], -cy * .44 + tilt[1])
        for side, sg in (("L", 1), ("R", -1)): p["clav." + side] = (0, sg * (1.0 + 3.0 * wave(2 * u, 2 * low + .15) - hunch[1]), 4.5 * wave(u, .10) - sg * hunch[0])
        if arms: p.update(arms(u, wave))
        return p
    return pose, g / (n / FPS)


def brake(base=BASE):
    """Coming to a halt out of a run: the weight falls back onto the heels, rocks forward once and settles into the stand."""
    add = lambda k, *d: tuple(a + b for a, b in zip(base[k], d))
    return keyed([(0, {"hips": add("hips", 0, .080, -.050), "hips_r": add("hips_r", -7, 0, 0), "spine": add("spine", -2, 0, 0), "chest": add("chest", -5, 0, 4), "head": add("head", 9, 0, -3), "foot.L": add("foot.L", 0, -.070, .006), "foot_r.L": add("foot_r.L", -9, 0, 0), "foot.R": add("foot.R", 0, .040, .020), "foot_r.R": add("foot_r.R", 12, 0, 0),
                       "hand.R": add("hand.R", -.01, -.090, .050), "hand.L": add("hand.L", .01, -.110, .060)}, "io"),
                  (4, {"hips": add("hips", 0, -.012, -.050), "hips_r": add("hips_r", 3, 0, 0), "spine": add("spine", 3, 0, 0), "chest": add("chest", 6, 0, -2), "head": add("head", -5, 0, 2), "foot.L": add("foot.L", 0, -.020, 0), "hand.R": add("hand.R", 0, .030, -.022), "hand.L": add("hand.L", 0, .030, -.026)}, "io"),
                  (11, {}, "io")], base)


# ---------------------------------------------------------------- bake and export

def bake(objs, out, name, size=1024, paint=None, bump=None, layout=None, parts=None):   # paint / bump: material name -> function(node_tree) giving its colour / normal socket; parts: function(node_tree, "metal", "rough" or "glow")
    """One atlas for the objects: BaseColor (with soft baked shading), MetallicSmoothness, Emission and, with bump, a tangent-space Normal map."""
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if layout: layout()
    else:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0025, area_weight=.3)
        bpy.ops.object.mode_set(mode="OBJECT")
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 12
    s.render.bake.margin = 6
    mats = {m for o in objs for m in o.data.materials}
    info = {}
    for m in mats:
        nt = m.node_tree
        p = nt.nodes["Principled BSDF"]
        info[m.name] = (tuple(p.inputs["Base Color"].default_value), p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value, p.inputs["Emission Strength"].default_value)
    imgs = {}
    for kind in ("BaseColor", "MetallicSmoothness", "Emission"):
        sz = size if kind == "BaseColor" else size // 2
        img = bpy.data.images.new(name + "_" + kind, sz, sz, alpha=False)
        img.colorspace_settings.name = "Non-Color" if kind == "MetallicSmoothness" else "sRGB"
        for m in mats:
            col, rough, metal, glow = info[m.name]
            nt = m.node_tree
            nt.nodes.clear()
            N = nt.nodes.new
            em, ou, ti = N("ShaderNodeEmission"), N("ShaderNodeOutputMaterial"), N("ShaderNodeTexImage")
            ti.image = img
            nt.nodes.active = ti
            nt.links.new(em.outputs[0], ou.inputs[0])
            if kind == "BaseColor" and paint and m.name in paint:
                nt.links.new(paint[m.name](nt), em.inputs[0])
            elif kind == "BaseColor":
                ao = N("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .16; ao.samples = 6
                ge, sp = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ")
                nt.links.new(ge.outputs["Normal"], sp.inputs[0])
                def math_node(op, a, b=None, c=None):
                    q = N("ShaderNodeMath"); q.operation = op
                    for i, x in enumerate((a, b, c)):
                        if x is None: continue
                        if isinstance(x, (int, float)): q.inputs[i].default_value = x
                        else: nt.links.new(x, q.inputs[i])
                    return q.outputs[0]
                sky = math_node("MULTIPLY_ADD", sp.outputs["Z"], .11, .93)                       # tops a little lighter
                edge = math_node("MULTIPLY_ADD", math_node("SUBTRACT", ge.outputs["Pointiness"], .5), 1.6 if metal > .3 or rough < .5 else .8, 1.0)
                shade = math_node("MULTIPLY_ADD", math_node("POWER", ao.outputs["AO"], 1.25), .62, .38)
                tex = N("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 26; tex.inputs["Detail"].default_value = 3
                co = N("ShaderNodeTexCoord"); nt.links.new(co.outputs["Object"], tex.inputs["Vector"])
                grain = math_node("MULTIPLY_ADD", math_node("SUBTRACT", tex.outputs["Fac"], .5), .16 if rough > .6 else .05, 1.0)
                total = math_node("MULTIPLY", math_node("MULTIPLY", sky, math_node("MAXIMUM", edge, .6)), math_node("MULTIPLY", shade, grain))
                if glow: total = math_node("MAXIMUM", total, .95)
                mx = N("ShaderNodeVectorMath"); mx.operation = "SCALE"; mx.inputs[0].default_value = col[:3]
                nt.links.new(total, mx.inputs["Scale"])
                nt.links.new(mx.outputs[0], em.inputs[0])
            elif kind == "MetallicSmoothness" and parts and m.name in parts: nt.links.new(parts[m.name](nt, "metal"), em.inputs[0])
            elif kind == "MetallicSmoothness": em.inputs[0].default_value = (metal, metal, metal, 1)
            elif parts and m.name in parts and parts[m.name](nt, "glow") is not None: nt.links.new(parts[m.name](nt, "glow"), em.inputs[0])
            else:                                                                              # skin glows a little, so faces stay readable in the shade
                k = min(1, glow) if glow else .11 if m.name.startswith("skin") else 0
                em.inputs[0].default_value = tuple(c * k for c in col[:3]) + (1,)
        s.render.bake.use_selected_to_active = False
        for i, o in enumerate(objs):
            for q in bpy.data.objects: q.select_set(q == o)
            bpy.context.view_layer.objects.active = o
            s.cycles.samples = 28 if kind == "BaseColor" and layout else 12 if kind == "BaseColor" else 2
            bpy.ops.object.bake(type="EMIT", use_clear=(i == 0))
        imgs[kind] = img
        if kind == "MetallicSmoothness":                                                       # smoothness goes to alpha
            metal_px = np.array(img.pixels[:]).reshape(-1, 4)
            for m in mats:
                e = next(q for q in m.node_tree.nodes if q.type == "EMISSION")
                v = 1 - info[m.name][1]
                e.inputs[0].default_value = (v, v, v, 1)
                if parts and m.name in parts:
                    inv = m.node_tree.nodes.new("ShaderNodeInvert"); m.node_tree.links.new(parts[m.name](m.node_tree, "rough"), inv.inputs["Color"]); m.node_tree.links.new(inv.outputs[0], e.inputs[0])
            for i, o in enumerate(objs):
                for q in bpy.data.objects: q.select_set(q == o)
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.bake(type="EMIT", use_clear=(i == 0))
            sm = np.array(img.pixels[:]).reshape(-1, 4)
            img2 = bpy.data.images.new(name + "_MS", sz, sz, alpha=True); img2.colorspace_settings.name = "Non-Color"
            metal_px[:, 3] = sm[:, 0]
            img2.alpha_mode = "CHANNEL_PACKED"
            img2.pixels = metal_px.ravel().tolist()
            imgs[kind] = img2
        im = imgs[kind]
        im.filepath_raw = os.path.join(out, f"{name}_{kind}.png"); im.file_format = "PNG"; im.save()
    if bump:                                                                                   # stitches, weave and creases as a normal map
        img = bpy.data.images.new(name + "_Normal", size, size, alpha=False); img.colorspace_settings.name = "Non-Color"
        for m in mats:
            nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
            bs, ou, ti = N("ShaderNodeBsdfDiffuse"), N("ShaderNodeOutputMaterial"), N("ShaderNodeTexImage"); ti.image = img; nt.nodes.active = ti; nt.links.new(bs.outputs[0], ou.inputs[0])
            q = bump[m.name](nt) if m.name in bump else None
            if q is not None: nt.links.new(q, bs.inputs["Normal"])
        s.cycles.samples = 4
        for i, o in enumerate(objs):
            for q in bpy.data.objects: q.select_set(q == o)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_clear=(i == 0))
        px = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4); px[px[:, 2] < .55] = (.5, .5, 1, 1); img.pixels.foreach_set(px.ravel())      # faces seen edge-on have no direction
        img.filepath_raw = os.path.join(out, f"{name}_Normal.png"); img.file_format = "PNG"; img.save(); imgs["Normal"] = img
    # one shared material that shows the result
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeTexImage"); a.image = imgs["BaseColor"]; nt.links.new(a.outputs[0], p.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeTexImage"); b.image = imgs["Emission"]; nt.links.new(b.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 1.6
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = imgs["MetallicSmoothness"]; inv = nt.nodes.new("ShaderNodeInvert")
    nt.links.new(c.outputs[0], p.inputs["Metallic"]); nt.links.new(c.outputs["Alpha"], inv.inputs["Color"]); nt.links.new(inv.outputs[0], p.inputs["Roughness"])
    if bump: d = nt.nodes.new("ShaderNodeTexImage"); d.image = imgs["Normal"]; e = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(d.outputs[0], e.inputs["Color"]); nt.links.new(e.outputs[0], p.inputs["Normal"])
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    return m


def export(path, objs, anim=True):
    for o in bpy.data.objects: o.select_set(o in objs)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=anim,
                             bake_anim_use_all_actions=anim, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             use_armature_deform_only=False, mesh_smooth_type="FACE", use_tspace=False, apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP")


# ---------------------------------------------------------------- previews

def stage(res=(420, 620), scale=2.35, target=1.02):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE_NEXT"
    s.eevee.taa_render_samples = 16
    s.render.resolution_x, s.render.resolution_y = res
    s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.36, .39, .46, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    for e, r in ((3.0, (.75, .15, .55)), (.9, (1.1, 0, -2.2))):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = e; l.rotation_euler = r; bpy.context.collection.objects.link(l)
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(c)
    s.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = scale
    return c, target


def shoot(cam, target, path, turn, up=8, frame=None, scale=None, at=None):
    a, e = math.radians(turn), math.radians(up)
    t = V(at) if at else V((0, 0, target))
    cam.location = t + V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * 6
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    if scale: cam.data.ortho_scale = scale
    if frame is not None: bpy.context.scene.frame_set(frame)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def contact(paths, out, columns):
    ims = [bpy.data.images.load(p) for p in paths]
    w, h = ims[0].size
    rows = (len(ims) + columns - 1) // columns
    big = np.zeros((rows * h, columns * w, 4), np.float32); big[..., 3] = 1
    for i, im in enumerate(ims):
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
        r, c = rows - 1 - i // columns, i % columns
        big[r * h:(r + 1) * h, c * w:(c + 1) * w] = a.reshape(h, w, 4)
    o = bpy.data.images.new("sheet", columns * w, rows * h); o.pixels.foreach_set(big.ravel()); o.filepath_raw = out; o.file_format = "PNG"; o.save()
    for p in paths: os.remove(p)


def film(cam, target, arm, clips, out, name, turn=35, columns=6, res=(230, 280), scale=2.5, at=None, up=14):
    """One row of frames per clip."""
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res
    P = []
    for c, (length, _) in clips.items():
        arm.animation_data.action = bpy.data.actions[c]
        for i in range(columns):
            P.append(f"{out}/_f{len(P):03d}.png")
            shoot(cam, target, P[-1], turn, up, frame=round(length * i / (columns - 1)), scale=scale, at=at)
    contact(P, f"{out}/{name}.png", columns)


def finish(A, arm, objs, out, mode, name, paint=None):
    """look: turnaround and face, clips: film strips, export: bake + FBX + .blend."""
    low = name.lower()
    if mode == "look":
        arm.animation_data.action = bpy.data.actions["Idle"]
        cam, tg = stage(); P = []
        for i, t in enumerate((0, 35, 90, 180)):
            P.append(f"{out}/_{low}a{i}.png"); shoot(cam, tg, P[-1], t, frame=0)
        contact(P, f"{out}/{low}_look.png", 4); P = []
        for i, t in enumerate((0, 32, -40)):
            P.append(f"{out}/_{low}b{i}.png"); shoot(cam, tg, P[-1], t, 6, scale=.95, at=(0, 0, 1.62), frame=0)
        contact(P, f"{out}/{low}_face.png", 3)
    elif mode == "clips":
        cam, tg = stage(); names = list(A.clips)
        os.makedirs(f"{out}/_{low}", exist_ok=True)
        film(cam, tg, arm, {k: A.clips[k] for k in names[:5]}, f"{out}/_{low}", f"{low}_clips1")
        film(cam, tg, arm, {k: A.clips[k] for k in names[5:]}, f"{out}/_{low}", f"{low}_clips2")
    else:
        bake(objs, out, name, 2048, paint)
        export(f"{out}/{name}.fbx", [arm] + objs)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend", compress=True)
