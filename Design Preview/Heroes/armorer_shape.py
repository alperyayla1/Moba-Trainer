"""Clothes of the Armorer: high-necked sleeveless top, slipped jacket with a folded collar, war cargos and boots. Cut as fine meshes, then
wrinkled by cloth simulation with a lot of spare fabric. Original design."""
from anatomy import *
from anatomy import _curve
import math

unit = lambda q: np.asarray(q, float) / np.linalg.norm(q)
AX, FX = unit(np.subtract(E, A)), unit(np.subtract(W, E))                             # directions of upper arm and forearm


def rough(v, k, seed=3):
    """Tiny unevenness, so both sides do not fold alike."""
    r = np.random.RandomState(seed); return np.asarray(v, float) + r.normal(size=(len(v), 3)) * k


def calm(v, f, w, rounds=16):
    """Smooths a cloth where w is 1, for example the crumpled end of a trouser leg."""
    e = np.array(sorted({(min(a, b), max(a, b)) for q in f for a, b in zip(q, q[1:] + q[:1])})); v = np.asarray(v, float).copy(); deg = np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1)[:, None]
    for _ in range(rounds):
        s = np.stack([np.bincount(e[:, 0], v[e[:, 1], k], len(v)) + np.bincount(e[:, 1], v[e[:, 0], k], len(v)) for k in range(3)], 1) / deg; v += (s - v) * w[:, None] * .6
    return v


def slim(vf, tris): return tidy(*vf, tris)                                            # fewer triangles where the cloth is flat


def frame_(g):
    """Broad shoulders over a narrow waist: the shared torso with more deltoid, chest and lats."""
    d = smin(torso(g), arm(g), .034)
    d = smin(d, g.ell(off(A, .012, -.002, -.018), (.053, .056, .070), AX), .022)
    d = smin(d, g.ell((.082, -.056, 1.402), (.078, .040, .050), (.35, -.4, 1)), .024)
    d = smin(d, g.cone((.022, .030, 1.590), (.165, .020, 1.520), .033, .032), .035)
    d = smin(d, g.cone((0, .016, 1.50), (0, .000, 1.66), .054, .049), .020); d = smin(d, g.ell((0, -.030, 1.500), (.034, .034, .034)), .020)      # strong neck, covered throat
    d = smin(d, g.cone((.128, .040, 1.43), (.100, .030, 1.22), .044, .024), .045)
    return d


@memo
def body_mesh():
    g = SYM(Vol((-.44, -.17, 1.18), (.44, .17, 1.72), .0074))
    return g.mesh(frame_(g), 13000, 2)


@memo
def dummy():
    g = SYM(Vol((-.62, -.19, .06), (.62, .19, 1.66), .0115))
    return tidy(*g.mesh(smin(frame_(g), legs(g), .02), None, 1), None, 1)


# ------------------------------------------------------------ sleeveless top

def top_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    hem = 1.022 - .030 * np.exp(-(x / .045) ** 2) * ramp(-y, .0, .06) - z            # dips to a point over the belt
    neck = np.where(x < .085, z - (1.588 - .012 * ramp(-y, -.03, .05)), -1)            # stands up to the choker
    hole = .086 - np.sqrt((x - .222) ** 2 + ((z - 1.455) * .60) ** 2 + (y * .12) ** 2)
    return np.maximum(np.maximum(hem, neck), np.maximum(hole, x - .20))


@memo
def tank():
    g = SYM(Vol((-.24, -.18, .94), (.24, .20, 1.64), .0084))
    fit_ = smin(frame_(g) - .0065 + .0040 * ramp(g.Z, 1.540, 1.575) - .007 * (1 - ramp(g.Z, 1.03, 1.16)), g.cone((0, .006, 1.05), (0, .006, .95), .138, .158, .76), .03)
    v, f = trim(*g.mesh(fit_, None, 2), top_cut)
    c = -top_cut(v); pin = np.maximum(ramp(v[:, 2], 1.40, 1.50), np.where(v[:, 2] > 1.2, 1 - ramp(c, .008, .034), .9 * (1 - ramp(c, .004, .020))))
    return slim(cloth(rough(v, .0006), f, dummy(), pin, frames=26, grow=.065, stiff=15, bend=.45, gravity=.8, gap=.0035, relax=2), 10500)


# ------------------------------------------------------------ jacket

def fold_line(n=241):
    """Line along which the collar folds: up the open front edge, round the arm, across the back and down again."""
    P = [(.112, -.119, 1.282), (.113, -.119, 1.296), (.116, -.118, 1.318), (.121, -.116, 1.346), (.132, -.108, 1.374), (.158, -.100, 1.392), (.204, -.090, 1.402), (.254, -.076, 1.408), (.304, -.048, 1.410), (.330, .004, 1.408),
         (.314, .060, 1.400), (.260, .102, 1.388), (.186, .130, 1.376), (.092, .146, 1.370), (0, .150, 1.368)]
    return _curve(P + [(-x, y, z) for x, y, z in P[::-1][1:]], n)


def jacket_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    top = z - (1.368 + .034 * ramp(x, .11, .27) + .018 * ramp(-y, .0, .08))
    cuff = (np.stack([x, y, z], 1) - np.array(W)) @ FX + .030
    hem = np.where(x < .26, 1.062 - .018 * ramp(-y, 0, .12) - z, -1)
    front = np.where((y < 0) & (x < .16), np.interp(z, [1.04, 1.13, 1.24, 1.34, 1.392], [.116, .110, .110, .120, .150]) - x, -1)
    return np.maximum(np.maximum(top, cuff), np.maximum(hem, front))


@memo
def jacket():
    """Bomber jacket slipped to the elbows: boxy body that hangs from the arms, wide gathered sleeves."""
    g = SYM(Vol((-.66, -.23, .95), (.66, .25, 1.50), .0084))
    t = ramp(g.Z, 1.02, 1.14); a, b = .174 + .024 * t, .122 + .014 * t
    q = ((g.X / a) ** 3.4 + (np.abs(g.Y - .016) / b) ** 3.4) ** (1 / 3.4)
    d = np.maximum((q - 1) * b, np.maximum(g.Z - 1.46, 1.00 - g.Z))
    P = [lerp(A, E, .12), lerp(A, E, .55), lerp(A, E, .98), lerp(E, W, .30), lerp(E, W, .66), lerp(E, W, .90), lerp(E, W, 1.06)]
    s = g.path([off(p, .004, .002, 0) for p in P], [.060, .064, .068, .067, .064, .054, .040], k=.022)
    u = (g.X - E[0]) * FX[0] + (g.Y - E[1]) * FX[1] + (g.Z - E[2]) * FX[2]              # rings of pushed-up fabric on the forearm
    s = s + .0042 * np.sin(u * 150 + 1.6 * np.sin(np.arctan2(g.Y, .06) * 1.5)) * ramp(u, .03, .09)
    v, f = largest(*trim(*g.mesh(smin(d, s, .030), None, 2), jacket_cut))
    c = -jacket_cut(v); z = v[:, 2]; x = np.abs(v[:, 0])
    pin = np.where(z > 1.30, 1 - ramp(c, .004, .030), np.where((x < .26), .92 * (1 - ramp(c, .003, .022)), 1 - ramp(c, .003, .022)))
    return slim(cloth(rough(v, .0008), f, dummy(), pin, frames=32, grow=.150, stiff=14, bend=.45, gravity=.55, gap=.005, relax=2), 14500)


def collar(n=201, rows=14):
    """Stiff fold-over collar: rolls over the fold line and lies on the jacket with a sharp lapel point. Returns rows of points and the
    distance of each point to its outer edge."""
    from mathutils.bvhtree import BVHTree
    F = fold_line(n); t = np.linspace(-1, 1, n); s = np.abs(t); sg = np.where(t < 0, 1, -1)       # s: 1 = lower end at the front, 0 = middle of the back
    T = np.gradient(F, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    k = lambda pts: np.stack([np.interp(s, [p[0] for p in pts], [p[1][i] for p in pts]) for i in range(3)], 1)
    D = k([(0, (0, .10, -1)), (.18, (.16, .10, -1)), (.34, (.62, .10, -.80)), (.52, (.62, -.04, -.80)), (.66, (.40, -.06, -.92)), (.745, (.42, -.02, -.90)), (.80, (.74, 0, -.66)), (.88, (1, .02, -.20)), (1, (1, .02, .0))])
    D[:, 0] *= sg; D -= T * (D * T).sum(1, keepdims=True) * .55; D /= np.linalg.norm(D, axis=1, keepdims=True)
    U = np.cross(T, D); U /= np.linalg.norm(U, axis=1, keepdims=True); c = np.stack([sg * np.interp(s, [0, .2, .4, .8, 1], [0, .12, .26, .10, .05]), np.full(n, .02), np.full(n, 1.25)], 1)
    U *= np.sign(((F - c) * [1, 1, 0] * U).sum(1))[:, None]
    w = np.interp(s, [0, .10, .24, .40, .52, .640, .668, .700, .735, .775, .90, 1], [.112, .110, .098, .084, .082, .098, .102, .050, .096, .098, .048, .004])      # back .. side .. collar point, notch, lapel point .. end
    j, jf = jacket(); jt = BVHTree.FromPolygons([V(p) for p in np.asarray(j, float).tolist()], jf)
    prof = [(.022, -.003), (.004, -.002), (-.005, .001), (-.0085, .006), (-.0065, .0110), (.002, .0135)]
    G, edge = [], []
    for d, u in prof: G.append(F + D * d + U * u); edge.append(np.full(n, .05))
    m = rows - len(prof)
    for q in range(1, m + 1):
        q = q / m; G.append(F + D * (.002 + (w - .002) * q)[:, None] + U * (.0135 - .005 * math.sin(q * math.pi) + .002 * q)); edge.append(w * (1 - q))
    G = np.array(G)
    for _ in range(4):                                                                # rests on the jacket instead of cutting into it
        push = np.zeros(G.shape)
        for r in range(len(prof) - 1, rows):
            for i in range(n):
                h = jt.find_nearest(V(G[r, i]), .08)
                if h[0] is None: continue
                nn = np.array(h[1]); nn *= np.sign(nn @ U[i]) or 1; gap = (G[r, i] - np.array(h[0])) @ nn; lift = .0085 - gap
                if lift > 0: push[r, i] = nn * min(lift, .05)
        for _ in range(3): push[:, 1:-1] = np.maximum(np.abs(push[:, 1:-1]), 0) * np.sign(push[:, 1:-1]) * .5 + (push[:, :-2] + push[:, 2:]) * .25
        G = G + push
    H = G.copy()
    for _ in range(3): H[6:-1, 1:-1] = H[6:-1, 1:-1] * .4 + (H[5:-2, 1:-1] + H[7:, 1:-1] + H[6:-1, :-2] + H[6:-1, 2:]) * .15
    return H, np.array(edge), s, U


# ------------------------------------------------------------ war cargos

def trouser_cut(p):
    x, z = np.abs(p[:, 0]), p[:, 2]
    return np.maximum(z - (1.046 - .010 * (p[:, 1] < 0) * np.cos(x * 10)), .158 - z)


@memo
def rest():
    """Body with boot shafts, for the trousers to lie on."""
    g = SYM(Vol((-.30, -.22, .06), (.30, .22, 1.20), .0120))
    return tidy(*g.mesh(smin(smin(torso(g), legs(g), .02), g.cone((.125, .022, .12), (.125, .018, .320), .060, .064), .015), None, 1), None, 1)


@memo
def trousers():
    """Narrow at the hips, very wide from the thigh down, stacked on the boots."""
    g = SYM(Vol((-.36, -.24, .10), (.36, .26, 1.10), .0098))
    d = g.cone((0, .006, 1.09), (0, .006, .97), .130, .148, .76)
    d = smin(d, g.ell((.056, .040, .925), (.106, .096, .110)), .05)
    d = smin(d, g.path([off(TH, .026, .004, -.04), (.146, -.012, .74), (.154, -.014, .54), (.160, .000, .36), (.150, .010, .258), (.131, .018, .192), (.127, .020, .120)], [.102, .108, .110, .118, .112, .071, .069], k=.022), .030)
    a = np.arctan2(np.abs(g.X) - .15, -g.Y)
    d = d + .0050 * np.sin(a * 5 + g.Z * 16) * ramp(g.Z, .30, .50) * (1 - ramp(g.Z, .80, .95)) + .0075 * np.sin(g.Z * 92 + 1.9 * np.sin(a * 2)) * (1 - ramp(g.Z, .32, .50))
    v, f = trim(*g.mesh(d, None, 1), trouser_cut)
    z = v[:, 2]; pin = np.maximum(ramp(z, .985, 1.035), 1 - ramp(z, .170, .198))
    v = cloth(rough(v, .0008), f, rest(), pin, frames=34, grow=.165, stiff=14, bend=1.1, gravity=.80, gap=.006, relax=3)[0]
    return slim((calm(v, f, 1 - ramp(v[:, 2], .185, .260)), f), 18500)


# ------------------------------------------------------------ boots

def boot(g):
    """Combat boot: laced shaft with a padded top, stitched toe cap, heel counter; returns upper and lugged sole."""
    d = g.path([(.125, .034, .080), (.127, -.045, .076), (.131, -.112, .066), (.133, -.162, .056)], [.044, .042, .041, .032], k=.03)
    d = smin(d, g.cone((.125, .026, .090), (.125, .020, .330), .046, .057), .034)
    d = smax(d, -g.box((.126, -.066, .230), (.017, .030, .110), .008, (0, .12, 1)), .008)               # opening behind the laces
    d = smin(d, g.path([(.126, -.030, .310), (.126, -.026, .200), (.127, -.052, .138), (.129, -.098, .108)], [.019, .018, .018, .014], k=.01), .006)      # tongue
    d = smin(d, g.ell((.1325, -.164, .058), (.0415, .0440, .0290)), .004)
    d = smin(d, g.ell((.125, .044, .105), (.041, .037, .055)), .005)
    for z, r in ((.316, .009), (.296, .008)): d = smin(d, g.ell((.125, .020, z), (.0625, .0640, r)), .006)
    d = smax(d, .034 - g.Z, .004); d = smax(d, g.Z - .326, .006)
    px = [(.125, .044), (.126, -.050), (.132, -.122), (.134, -.168)]; flat = None
    for (a, b, r0, r1) in zip(px, px[1:], (.047, .042, .051), (.042, .051, .044)):
        ab = np.array(b) - a; t = np.clip(((g.X - a[0]) * ab[0] + (g.Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        q = np.sqrt((g.X - a[0] - ab[0] * t) ** 2 + (g.Y - a[1] - ab[1] * t) ** 2) - (r0 + (r1 - r0) * t)
        flat = q if flat is None else smin(flat, q, .02)
    lift = .014 * ramp(-g.Y, .13, .22)
    lug = np.where(np.sin(g.Y * 190 + .6) > .25, .0065, 0) * (1 - ramp(g.Z - lift, .015, .019)) + .0032 * np.exp(-((g.Z - lift - .030) / .0030) ** 2)
    arch = np.where((g.Y > -.050) & (g.Y < -.004), .012, 0)
    return d, smax(flat + lug - .001, np.maximum(g.Z - .043 - lift * .8, lift * .9 + arch - g.Z), .004)


@memo
def boot_mesh():
    g = Vol((.06, -.23, .02), (.20, .11, .35), .0034)
    return tidy(*g.mesh(boot(g)[0], None, 2), 4600)


@memo
def bootsole_mesh():
    g = Vol((.06, -.24, -.01), (.20, .12, .07), .0030)
    return tidy(*g.mesh(boot(g)[1], None, 0), 2600)


body_mesh.uses, dummy.uses, tank.uses = [frame_, torso, arm], [frame_, torso, arm, legs], [frame_, torso, arm, legs, top_cut, cloth, trim, rough, slim]
jacket.uses, trousers.uses = [frame_, torso, arm, legs, jacket_cut, cloth, trim, rough, slim], [trouser_cut, rest.__wrapped__, legs, torso, cloth, trim, rough, slim, calm]
boot_mesh.uses, bootsole_mesh.uses, rest.uses = [boot], [boot], [torso, arm, legs]
