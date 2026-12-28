"""Robes, staff and stones of the Arcanist, draped by cloth simulation. Original design."""
from anatomy import *
from anatomy import _curve
from wayfarer_shape import along, rider, rider_mesh, ridersole_mesh


def folds(g, a, t, n, amp, seed):
    """Hanging folds: grow towards the hem, uneven in width."""
    r = np.random.RandomState(seed).rand(4) * 7
    return amp * t ** .8 * (np.sin(a * n + r[0] + 1.1 * np.sin(a * 3 + r[1])) + .45 * np.sin(a * (2 * n + 1) + r[2] + 1.5 * t))


@memo
def under():
    """Closed under-robe down to the feet."""
    g = Vol((-.34, -.32, .05), (.34, .36, 1.10), .0125)
    a = np.arctan2(g.X, -g.Y); t = np.clip((1.05 - g.Z) / .95, 0, 1)
    r = np.sqrt(g.X ** 2 + ((g.Y - .010) / .86) ** 2)
    d = (r - (.146 + .092 * t ** .9 + folds(g, a, t, 9, .0120, 4))) * .8
    v, f = trim(*g.mesh(d, None, 2), lambda p: np.maximum(p[:, 2] - 1.075, .095 + .008 * np.sin(p[:, 0] * 30) - p[:, 2]))
    return v, f


SL = .93                                                                              # the bell sleeves end here


def robe_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    open_ = np.interp(z, [.14, .60, 1.02, 1.10, 1.35, 1.58], [.165, .110, .060, .026, .030, .040])
    front = np.where((y < .04) & (x < .30), open_ - x, -1)
    hem = np.where(x < .38, .165 + .012 * np.sin(p[:, 0] * 25) - z, -1)
    neck = np.where(z > 1.48, .084 - np.sqrt(x ** 2 + (y - .012) ** 2), -1)
    sleeve = np.where((x > .36) & (z > .80), along(p, E, W) - .29 * SL - .10 * (z - 1.05), -1)
    return np.maximum(np.maximum(front, hem), np.maximum(neck, sleeve))


@memo
def robe():
    """Outer robe with bell sleeves, held by the sash, open below it."""
    g = SYM(Vol((-.70, -.36, .10), (.70, .42, 1.60), .0142))
    d = smin(torso(g), g.cone(off(A, -.01, 0, 0), E, .056, .052), .040) - .020
    d = smin(d, g.cone((0, .012, 1.36), (0, .012, 1.08), .172, .154, .78), .03)
    sl = smin(g.cone(off(lerp(A, E, .25), 0, .004, 0), off(E, .004, .010, -.006), .070, .086), g.cone(off(E, .004, .010, -.006), off(lerp(E, W, 1.05), .002, .020, -.050), .086, .148, .80), .03)
    d = smin(d, sl, .03)
    a = np.arctan2(g.X, -(g.Y - .02)); t = np.clip((1.06 - g.Z) / .90, 0, 1)
    r = np.sqrt(g.X ** 2 + ((g.Y - .012 - .030 * t) / .90) ** 2)
    sk = smax((r - (.166 + .125 * t ** .9 + folds(g, a, t, 8, .0185, 9))) * .8, g.Z - 1.09, .02)
    v, f = largest(*trim(*g.mesh(smin(d, sk, .02), None, 2), robe_cut))
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    pin = np.maximum(ramp(z, 1.44, 1.49) * (x < .24), 1 - np.clip(np.abs(z - 1.075) / .034, 0, 1) * 1.0)
    pin = np.maximum(pin, np.where(x < .32, np.where(z < 1.0, .30, 0), 0))
    pin = np.maximum(pin, np.where((x > .36) & (z > .80), .45 * (1 - ramp(.29 * SL + .10 * (z - 1.05) - along(v, E, W), .0, .05)), 0))
    return cloth(v, f, dummy(), np.clip(pin, 0, 1), frames=16, grow=.016, stiff=16, bend=6.0, gravity=.35, gap=.007, relax=7)


def mantle_cut(p):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]; a = np.arctan2(x, -(y - .01))
    low = 1.262 + .045 * np.abs(np.sin(a * 2.5)) + .040 * ramp(np.abs(x), .20, .34) - z   # scalloped
    return np.maximum(np.maximum(low, np.where(z > 1.48, .088 - np.sqrt(x ** 2 + (y - .012) ** 2), -1)), np.where(y < 0, .034 + .10 * np.maximum(1.50 - z, 0) - np.abs(x), -1))


@memo
def mantle():
    """Heavy shoulder mantle."""
    g = SYM(Vol((-.42, -.26, 1.18), (.42, .30, 1.62), .0118))
    d = smin(torso(g), g.cone(off(A, -.01, 0, 0), E, .060, .064), .070) - .046
    a = np.arctan2(g.X, g.Y); d = d + .007 * np.sin(a * 10 + .5) * ramp(1.46 - g.Z, 0, .16)
    v, f = largest(*trim(*g.mesh(d, None, 2), mantle_cut))
    q = np.sqrt(v[:, 0] ** 2 + (v[:, 1] - .01) ** 2) + np.maximum(1.50 - v[:, 2], 0)
    c, b = robe(), dummy(); o = len(c[0])
    rest = (np.vstack([c[0], b[0]]).astype(np.float32), list(c[1]) + [tuple(i + o for i in k) for k in b[1]])
    return cloth(v, f, rest, 1 - ramp(q, .112, .150), frames=22, grow=.06, stiff=15, bend=2.0, gravity=1.0, gap=.009, relax=2)


@memo
def cowl():
    """Folded cowl around the neck, deeper at the back like a lowered hood."""
    g = Vol((-.20, -.18, 1.36), (.20, .26, 1.70), .0058)
    a = np.arctan2(g.X, -g.Y); P, Q, R1, R2 = [], [], [], []
    for i in range(33):
        k = 2 * np.pi * i / 32; b = (1 - np.cos(k)) / 2                                   # 0 front, 1 back
        P.append((.116 * np.sin(k), -.106 * np.cos(k) + .014, 1.528 + .014 * b)); R1.append(.036 + .020 * b)
        Q.append((.096 * np.sin(k), -.090 * np.cos(k) + .018 + .034 * b, 1.578 + .022 * b)); R2.append(.026 + .020 * b)
    d = smin(g.path(P, R1, k=.006), g.path(Q, R2, k=.006), .008)
    d = smin(d, g.ell((0, .150, 1.490), (.105, .050, .095), (0, .3, 1)), .024)
    n = noise(g.X, g.Y, g.Z, 14, 6, 2); ph = (g.Z + .030 * np.cos(a * 2) - .02 * np.cos(a)) * 150 + 1.6 * n
    d = d + .0070 * (1 - np.abs(np.sin(ph * .5)) ** .75) - .002 + .002 * n
    d = np.maximum(d, -(np.sqrt((g.X / .062) ** 2 + ((g.Y - .002) / .068) ** 2) - 1) * .064)
    return tidy(*g.mesh(d, None, 1), 5200)


def wood(g):
    """Gnarled staff grown around a crystal; centred on the grip, upright."""
    P = [(.004, 0, -.80), (-.006, .004, -.52), (.006, -.003, -.26), (0, 0, 0), (-.004, .003, .24), (.006, -.004, .46), (-.002, 0, .66), (0, 0, .74)]
    d = g.path(P, [.0125, .0150, .0165, .0165, .0168, .0185, .0235, .0300], k=.02)
    for z, a, s in ((.52, .6, .015), (.30, 3.4, .011), (-.34, 2.0, .012), (-.58, 5.0, .010)): d = smin(d, g.ell((.014 * np.cos(a), .014 * np.sin(a), z), (s, s, s * 1.5)), .012)   # knots
    for i in range(5):                                                                # roots that close over the crystal
        a = 1.2566 * i + .3; h = (1.02, 1.09, .98, 1.12, 1.04)[i]; p = []
        for t, r, tw in ((.70, .014, 0), (.76, .050, .1), (.84, .074, .3), (.92, .070, .55), (.70 + (h - .70) * .85, .046, .85), (h, .028 + .02 * (i % 2), 1.2)): p.append((r * np.cos(a + tw), r * np.sin(a + tw), t))
        d = smin(d, g.path(p, [.0175, .0165, .0135, .0110, .0080, .0030], k=.012), .010)
    b = np.arctan2(g.Y, g.X)
    return d + .0016 * np.sin(b * 5 + g.Z * 34 + 2.0 * np.sin(g.Z * 9)) + .0010 * noise(g.X, g.Y, g.Z, 60, 3, 2)


@memo
def staff_mesh():
    g = Vol((-.105, -.105, -.84), (.105, .105, 1.16), .0046); return tidy(*g.mesh(wood(g), None, 1), 9000)


@memo
def crystal_mesh():
    """Cut crystal: a prism with uneven facets."""
    r = np.random.RandomState(4); v, f = [(.004, 0, .755), (-.004, .003, 1.030)], []
    for k, (z, q) in enumerate(((.805, .030), (.880, .047), (.950, .036))):
        for i in range(7): a = 2 * np.pi * (i + .5 * (k % 2)) / 7; s = q * (1 + .16 * (r.rand() - .5)); v.append((s * np.cos(a), s * np.sin(a), z + .014 * (r.rand() - .5)))
    ring = lambda k, i: 2 + 7 * k + i % 7
    for i in range(7):
        f += [(0, ring(0, i + 1), ring(0, i)), (1, ring(2, i), ring(2, i + 1))]
        f += [(ring(0, i), ring(0, i + 1), ring(1, i)), (ring(0, i + 1), ring(1, i + 1), ring(1, i)), (ring(1, i), ring(1, i + 1), ring(2, i + 1)), (ring(1, i), ring(2, i + 1), ring(2, i))]
    return np.array(v), f


@memo
def stone_mesh(seed=1):
    """Chipped standing stone, about 9 x 5 x 14 cm, centred on the origin."""
    g = Vol((-.075, -.055, -.095), (.075, .055, .095), .0038); r = np.random.RandomState(seed)
    d = g.box((0, 0, 0), (.044, .023, .068), .008)
    for _ in range(9):
        n = r.normal(size=3) * [1, .5, 1.3]; n /= np.linalg.norm(n); s = np.abs(n) @ np.array([.044, .023, .068]) - .004 - .007 * r.rand()
        d = smax(d, g.X * n[0] + g.Y * n[1] + g.Z * n[2] - s, .002)
    return tidy(*g.mesh(d + .0012 * noise(g.X, g.Y, g.Z, 70, seed, 2), None, 0), 900)


under.uses, robe.uses = [folds, trim], [robe_cut, along, folds, torso, arm, legs, dummy.__wrapped__, cloth, trim]
mantle.uses, staff_mesh.uses = [mantle_cut, robe.__wrapped__, robe_cut, along, folds, torso, arm, legs, dummy.__wrapped__, cloth, trim], [wood]
