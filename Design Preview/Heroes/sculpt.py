"""Organic modelling for the Blender heroes: bodies as smooth blended volumes (signed distance fields) and garments
wrinkled by Blender's cloth simulation. Results are cached, so only changed garments are simulated again."""
import hashlib, os, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Vector
import openvdb

V = Vector
CACHE = os.path.join(tempfile.gettempdir(), "hero_cloth_cache")


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(X, Y, Z, scale, seed=0, octaves=3):
    """Smooth pseudo noise from random sine waves, about -1..1."""
    r = np.random.RandomState(seed)
    out = 0
    for o in range(octaves):
        f = scale * 1.9 ** o
        for _ in range(3):
            d = r.normal(size=3); d /= np.linalg.norm(d)
            q = r.normal(size=3); q /= np.linalg.norm(q)
            out = out + np.sin((X * d[0] + Y * d[1] + Z * d[2]) * f + r.rand() * 7 + 1.3 * np.sin((X * q[0] + Y * q[1] + Z * q[2]) * f * .7 + r.rand() * 7)) / (3 * 1.7 ** o)
    return out / 1.4


class Vol:
    """Grid on which shapes are blended; negative = inside."""
    def __init__(self, lo, hi, h=.005):
        self.lo, self.h = np.array(lo, float), h
        n = [int(round((b - a) / h)) + 1 for a, b in zip(lo, hi)]
        ax = [np.float32(a + np.arange(m) * h) for a, m in zip(lo, n)]
        self.X, self.Y, self.Z = np.meshgrid(*ax, indexing="ij", sparse=False)

    def cone(self, a, b, ra, rb, flat=1.0, side=(0, 1, 0)):
        """Rounded limb from a to b; flat < 1 thins it along side."""
        a, b, s = np.array(a, float), np.array(b, float), np.array(side, float)
        ab = b - a; L = ab @ ab
        px, py, pz = self.X - a[0], self.Y - a[1], self.Z - a[2]
        t = np.clip((px * ab[0] + py * ab[1] + pz * ab[2]) / L, 0, 1)
        px, py, pz = px - ab[0] * t, py - ab[1] * t, pz - ab[2] * t
        if flat != 1:
            s -= ab * (s @ ab) / L; s /= np.linalg.norm(s)
            q = (px * s[0] + py * s[1] + pz * s[2]) * (1 / flat - 1)
            px, py, pz = px + s[0] * q, py + s[1] * q, pz + s[2] * q
        d = np.sqrt(px * px + py * py + pz * pz) - (ra + (rb - ra) * t)
        return d * min(1, flat) if flat != 1 else d

    def ell(self, c, r, axis=None):
        """Ellipsoid; axis turns its z axis."""
        p = np.stack([self.X - c[0], self.Y - c[1], self.Z - c[2]])
        if axis is not None:
            R = np.array(V(axis).to_track_quat("Z", "Y").to_matrix()).T
            p = np.tensordot(R, p, 1)
        r = np.array(r, float)[:, None, None, None]
        k0 = np.sqrt(((p / r) ** 2).sum(0)); k1 = np.sqrt(((p / r ** 2) ** 2).sum(0))
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

    def box(self, c, half, r=.01, axis=None):
        p = np.stack([self.X - c[0], self.Y - c[1], self.Z - c[2]])
        if axis is not None: p = np.tensordot(np.array(V(axis).to_track_quat("Z", "Y").to_matrix()).T, p, 1)
        q = np.abs(p) - (np.array(half, float) - r)[:, None, None, None]
        return np.sqrt((np.maximum(q, 0) ** 2).sum(0)) + np.minimum(q.max(0), 0) - r

    def path(self, pts, rad, flat=1.0, side=(0, 1, 0), k=.01):
        d = None
        for a, b, ra, rb in zip(pts, pts[1:], rad, rad[1:]):
            q = self.cone(a, b, ra, rb, flat, side)
            d = q if d is None else smin(d, q, k)
        return d

    def mesh(self, d, tris=None, relax=0):
        """Surface as (verts, faces); tris = target triangle count."""
        g = openvdb.FloatGrid(); g.background = 1.0
        g.copyFromArray(np.ascontiguousarray(d.astype(np.float32)))
        v, q = g.convertToQuads(0.0)
        v = v * self.h + self.lo
        return tidy(v, q, tris, relax)


def tidy(v, f, tris=None, relax=0, flip=False):
    me = bpy.data.meshes.new("tmp"); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in (q[::-1] if flip else q)) for q in f]); me.update()
    ob = bpy.data.objects.new("tmp", me); bpy.context.collection.objects.link(ob)
    if relax:
        m = ob.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = relax
    if tris:
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        if n > tris:
            m = ob.modifiers.new("d", "DECIMATE"); m.ratio = tris / n
    return bake_mesh(ob)


def bake_mesh(ob, keep=False):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    e = ob.evaluated_get(dg); me = e.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    f = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    if not keep: d = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(d)
    return v.reshape(-1, 3), f


def cloth(v, f, body, pin, frames=36, grow=.10, pressure=0, stiff=14, bend=.6, gravity=1.0, mass=.25, gap=.004, relax=2, own=0):
    """Lets a garment wrinkle on the body. pin: 0..1 per vertex, grow: extra cloth that has to fold somewhere."""
    v = np.asarray(v, np.float32); pin = np.asarray(pin, np.float32)
    key = hashlib.md5(b"".join([v.tobytes(), repr(f).encode(), body[0].tobytes(), pin.tobytes(), repr((frames, grow, pressure, stiff, bend, gravity, mass, gap, relax, own)).encode()])).hexdigest()
    os.makedirs(CACHE, exist_ok=True); path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path): return np.load(path), f
    s = bpy.context.scene
    def obj(name, v, f):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); me.update()
        o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return o
    col = obj("col", *body); col.modifiers.new("c", "COLLISION"); col.collision.thickness_outer = gap; col.collision.cloth_friction = 12
    ob = obj("cloth", v, f)
    g = ob.vertex_groups.new(name="pin")
    for i in np.nonzero(pin > .001)[0]: g.add([int(i)], float(pin[i]), "REPLACE")
    m = ob.modifiers.new("cloth", "CLOTH"); c = m.settings
    c.quality = 7; c.mass = mass; c.air_damping = 2; c.time_scale = 1
    c.tension_stiffness = c.compression_stiffness = stiff; c.shear_stiffness = stiff * .5; c.bending_stiffness = bend
    c.vertex_group_mass = "pin"; c.pin_stiffness = 1.0; c.shrink_min = -grow; c.effector_weights.gravity = gravity
    if pressure: c.use_pressure = True; c.uniform_pressure_force = pressure
    m.collision_settings.distance_min = gap; m.collision_settings.collision_quality = 3
    if own: m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = own; m.collision_settings.self_friction = 8
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    s.frame_start, s.frame_end = 1, frames
    for i in range(1, frames + 1): s.frame_set(i)
    if relax: q = ob.modifiers.new("s", "SMOOTH"); q.factor = .5; q.iterations = relax
    out, _ = bake_mesh(ob)
    d = col.data; bpy.data.objects.remove(col); bpy.data.meshes.remove(d); s.frame_set(1)
    np.save(path, out)
    return out, f


def open_ends(v, f, *cuts):
    """Removes the faces of closed ends: cuts are functions(points) -> True where the cap is."""
    v = np.asarray(v); bad = np.zeros(len(v), bool)
    for c in cuts: bad |= c(v)
    f = [q for q in f if not all(bad[i] for i in q)]
    used = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(used)}
    return v[used], [tuple(new[i] for i in q) for q in f]


def normals(v, f):
    v = np.asarray(v, float); n = np.zeros_like(v)
    for q in f:
        a, b, c = v[q[0]], v[q[1]], v[q[2]]; k = np.cross(b - a, c - a)
        if len(q) == 4: k += np.cross(c - a, v[q[3]] - a)
        for i in q: n[i] += k
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def shell(v, f, t):
    """Gives cloth a visible thickness at its open edges."""
    n = normals(v, f); o = len(v); edge = {}
    for q in f:
        for a, b in zip(q, q[1:] + q[:1]): edge[(a, b)] = 1
    rim = [(a, b) for a, b in edge if (b, a) not in edge]
    return np.vstack([v, v - n * t]), list(f) + [tuple(i + o for i in q[::-1]) for q in f] + [(b, a, a + o, b + o) for a, b in rim]


def memo(fn):
    """Remembers meshes on disk, keyed by the source code of the function and its helpers (fn.uses)."""
    import inspect, functools
    @functools.wraps(fn)
    def run(*a):
        src = inspect.getsource(fn) + "".join(inspect.getsource(u) for u in run.uses) + repr(a)
        os.makedirs(CACHE, exist_ok=True); path = os.path.join(CACHE, fn.__name__ + "_" + hashlib.md5(src.encode()).hexdigest() + ".npz")
        if os.path.exists(path):
            z = np.load(path); f, n = z["f"], z["n"]; o = np.concatenate([[0], np.cumsum(n)])
            return z["v"], [tuple(int(i) for i in f[p:q]) for p, q in zip(o, o[1:])]
        v, f = fn(*a)
        np.savez(path, v=np.asarray(v, np.float32), f=np.array([i for q in f for i in q], np.int32), n=np.array([len(q) for q in f], np.int32))
        return np.asarray(v, np.float32), f
    run.uses = []
    return run


def trim(v, f, cut, rounds=6):
    """Cuts a surface where cut(points) > 0 and pulls the new edge onto the cut line, so hems are smooth."""
    v = np.array(v, float); c = cut(v)
    f = [q for q in f if sum(c[i] for i in q) / len(q) < 0]
    for _ in range(2):                                                                # drop teeth: faces hanging on by one edge
        cnt = {}
        for q in f:
            for a, b in zip(q, q[1:] + q[:1]): k = (min(a, b), max(a, b)); cnt[k] = cnt.get(k, 0) + 1
        f = [q for q in f if sum(cnt[(min(a, b), max(a, b))] == 1 for a, b in zip(q, q[1:] + q[:1])) < 3]
    cnt = {}
    for q in f:
        for a, b in zip(q, q[1:] + q[:1]): k = (min(a, b), max(a, b)); cnt[k] = cnt.get(k, 0) + 1
    nb = {}
    for (a, b), n in cnt.items():
        if n == 1: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    idx = np.array([i for i in nb if len(nb[i]) == 2]); e = .002
    if len(idx):
        A = np.array([nb[i] for i in idx])
        for _ in range(rounds):
            p = v[idx]; c = cut(p)
            g = np.stack([(cut(p + e * np.eye(3)[k]) - cut(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)], 1)
            step = -(c / np.maximum((g * g).sum(1), 1e-3))[:, None] * g
            L = np.linalg.norm(step, axis=1, keepdims=True); step *= np.minimum(1, .012 / np.maximum(L, 1e-9))
            v[idx] = p + step
            v[idx] = v[idx] * .5 + .25 * (v[A[:, 0]] + v[A[:, 1]])
    used = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(used)}
    return v[used], [tuple(new[i] for i in q) for q in f]


def largest(v, f):
    """Keeps the biggest connected piece."""
    par = list(range(len(v)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for q in f:
        for i in q[1:]: par[root(q[0])] = root(i)
    cnt = {}
    for q in f: r = root(q[0]); cnt[r] = cnt.get(r, 0) + 1
    best = max(cnt, key=cnt.get); f = [q for q in f if root(q[0]) == best]
    used = sorted({i for q in f for i in q}); new = {o: n for n, o in enumerate(used)}
    return np.asarray(v)[used], [tuple(new[i] for i in q) for q in f]
