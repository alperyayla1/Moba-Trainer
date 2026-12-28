"""Clothes of the Armorer, draped by cloth simulation. Original design."""
from anatomy import *
from anatomy import _curve


def trouser_cut(p):
    x, z = np.abs(p[:, 0]), p[:, 2]
    return np.maximum(z - (1.050 - .010 * (p[:, 1] < 0) * np.cos(x * 10)), .200 + .012 * np.sin(p[:, 1] * 40 + 1) - z)


@memo
def rest():
    """Body with boot shafts, for the trousers to lie on."""
    g = SYM(Vol((-.30, -.22, .06), (.30, .22, 1.20), .0125))
    d = smin(smin(torso(g), legs(g), .02), g.cone((.125, .022, .12), (.125, .018, .335), .060, .066), .015)
    return tidy(*g.mesh(d, None, 1), None, 1)


@memo
def trousers():
    """War cargos: dropped crotch, very wide legs that pile up on the boots."""
    g = SYM(Vol((-.36, -.24, .12), (.36, .26, 1.10), .0122))
    d = g.cone((0, .006, 1.09), (0, .006, .98), .134, .154, .76)
    d = smin(d, g.ell((.056, .040, .925), (.108, .098, .110)), .05)
    leg = g.path([off(TH, .026, .004, -.04), (.150, -.012, .74), (.156, -.014, .54), (.158, .000, .36), (.146, .014, .235), (.138, .018, .150)], [.106, .112, .108, .110, .098, .074], k=.03)
    d = smin(d, leg, .030)
    a = np.arctan2(np.abs(g.X) - .15, -g.Y)
    d = d + .0050 * np.sin(a * 5 + g.Z * 16) * ramp(g.Z, .30, .50) * (1 - ramp(g.Z, .80, .95)) + .0060 * np.sin(g.Z * 105 + 1.6 * np.sin(a * 2)) * (1 - ramp(g.Z, .30, .46))
    v, f = trim(*g.mesh(d, None, 1), trouser_cut)
    z = v[:, 2]
    pin = np.maximum(ramp(z, .975, 1.035), .85 * (1 - ramp(z, .205, .240)))
    return cloth(v, f, rest(), pin, frames=30, grow=.13, stiff=13, bend=3.0, gravity=.75, gap=.006, relax=2)


def top_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    hem = 1.030 + .012 * np.cos(x * 22) - z
    neck = z - (1.548 - .092 * np.exp(-(x / .068) ** 2) * ramp(-y, -.03, .03) - .030 * np.exp(-(x / .070) ** 2) * ramp(y, .0, .05))   # low scoop, bare collarbones
    hole = .078 - np.sqrt((x - .207) ** 2 + ((z - 1.450) * .62) ** 2 + (y * .15) ** 2)
    return np.maximum(np.maximum(hem, neck), np.maximum(hole, x - .19))


@memo
def tank():
    """Sleeveless top, loose at the waist."""
    g = SYM(Vol((-.24, -.18, .95), (.24, .20, 1.62), .0108))
    d = smin(torso(g) - .009 - .010 * (1 - ramp(g.Z, 1.05, 1.30)), g.cone((0, .006, 1.09), (0, .006, .96), .140, .164, .76), .03)
    v, f = trim(*g.mesh(d, None, 2), top_cut)
    pin = np.maximum(ramp(v[:, 2], 1.36, 1.46), .8 * (1 - ramp(-top_cut(v), .004, .022)))
    return cloth(v, f, dummy(), pin, frames=26, grow=.09, stiff=14, bend=.5, gravity=.6, gap=.004, relax=3)


def jacket_top(p):
    """Height of the slipped-down edge: low across the back, below the shoulder caps at the sides."""
    x, y = np.abs(p[:, 0]), p[:, 1]
    return 1.372 + .012 * ramp(x, .10, .26) - .055 * ramp(x, .30, .42) + .03 * ramp(-y, .02, .12)


def jacket_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    w, e = np.array(W), np.array(E); ax = (w - e) / np.linalg.norm(w - e)
    cuff = (p * [1, 1, 1] - 0)[:, 0] * 0 + (x - w[0]) * ax[0] + (y - w[1]) * ax[1] + (z - w[2]) * ax[2] + .022
    body = 1 - ramp(x, .215, .255)
    hem = np.where(x < .27, 1.075 - .035 * ramp(-y, 0, .12) - z, -1)
    front = np.where(y < .02, (.126 + .024 * ramp(1.30 - z, 0, .25)) - x, -1)          # wide open at the front
    return np.maximum(np.maximum(z - jacket_top(p), cuff), np.maximum(hem, front))


@memo
def jacket():
    """Cropped jacket that has slipped to the elbows: one surface with sleeves that stay close to the arms."""
    g = SYM(Vol((-.66, -.24, .94), (.66, .26, 1.52), .0114))
    b = g.cone((0, .020, 1.50), (0, .020, 1.00), .176, .172, .78)
    s = g.cone(off(lerp(A, E, .10), .006, 0, .005), off(lerp(A, E, .75), .006, .003, 0), .058, .062)
    s = smin(s, g.cone(off(lerp(A, E, .75), .006, .003, 0), lerp(E, W, .42), .062, .056), .025)
    s = smin(s, g.cone(lerp(E, W, .42), lerp(E, W, 1.05), .056, .041), .025)
    b = smin(b, g.cone((.110, .062, 1.318), (.300, .026, 1.322), .078, .066), .035)       # cloth across the back joins body and sleeves
    v, f = largest(*trim(*g.mesh(smin(b, s, .035), None, 2), jacket_cut))
    x, z = np.abs(v[:, 0]), v[:, 2]
    top = 1 - ramp(jacket_top(v) - z, .004, .030)
    w, e = np.array(W), np.array(E); ax = (w - e) / np.linalg.norm(w - e)
    cuff = 1 - ramp(-((x - w[0]) * ax[0] + (v[:, 1] - w[1]) * ax[1] + (z - w[2]) * ax[2] + .022), .004, .028)
    hem = .9 * (1 - ramp(z - 1.075, .0, .03)) * (x < .26)
    return cloth(v, f, dummy(), np.clip(np.maximum(np.maximum(top, cuff), hem), 0, 1), frames=28, grow=.065, stiff=13, bend=.7, gravity=.45, gap=.005, relax=3)


trousers.uses, tank.uses, jacket.uses = [trouser_cut, rest.__wrapped__, legs, torso, cloth, trim], [top_cut, torso, dummy, arm, legs, cloth, trim], [jacket_cut, jacket_top, dummy, torso, arm, legs, cloth, trim]


def boot(g):
    """Heavy laced boot: padded shaft, reinforced toe; returns upper and lugged sole."""
    d = g.path([(.125, .036, .078), (.127, -.045, .074), (.132, -.118, .066), (.134, -.164, .062)], [.047, .046, .049, .042], k=.03)
    d = smin(d, g.cone((.125, .026, .090), (.125, .020, .330), .050, .060), .030)
    d = smin(d, g.ell((.127, -.040, .128), (.028, .056, .026), (0, -.55, 1)), .022)   # tongue
    d = smin(d, g.ell((.1335, -.166, .066), (.0485, .0470, .0360)), .005)             # toe cap stands proud
    d = smin(d, g.ell((.125, .046, .105), (.044, .040, .052)), .006)                  # heel counter
    d = smin(d, g.ell((.125, .021, .312), (.068, .070, .022)), .012)                  # padded collar
    d = smax(d, .034 - g.Z, .004); d = smax(d, g.Z - .330, .006)
    px = [(.125, .046), (.126, -.050), (.133, -.128), (.135, -.176)]; flat = None
    for (a, b, r0, r1) in zip(px, px[1:], (.050, .046, .056), (.046, .056, .047)):
        ab = np.array(b) - a; t = np.clip(((g.X - a[0]) * ab[0] + (g.Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        q = np.sqrt((g.X - a[0] - ab[0] * t) ** 2 + (g.Y - a[1] - ab[1] * t) ** 2) - (r0 + (r1 - r0) * t)
        flat = q if flat is None else smin(flat, q, .02)
    lift = .014 * ramp(-g.Y, .14, .23)
    lug = np.where(np.sin(g.Y * 190 + .6) > .25, .0075, 0) * (1 - ramp(g.Z - lift, .017, .021)) + .0035 * np.exp(-((g.Z - lift - .030) / .0030) ** 2)    # cleats and a welt line
    arch = np.where((g.Y > -.052) & (g.Y < -.004), .014, 0)
    sole = smax(flat + lug - .001, np.maximum(g.Z - .046 - lift * .8, lift * .9 + arch - g.Z), .004)
    return d, sole


@memo
def boot_mesh():
    g = Vol((.06, -.24, .02), (.21, .11, .35), .0040)
    return tidy(*g.mesh(boot(g)[0], None, 2), 4200)


@memo
def bootsole_mesh():
    g = Vol((.06, -.25, -.01), (.21, .12, .07), .0032)
    return tidy(*g.mesh(boot(g)[1], None, 0), 4200)


COLLAR = 121


@memo
def collar():
    """Fold-over collar along the slipped edge: a grid of 14 rows that rolls outward and settles on the sleeves."""
    P = [(.160, -.080), (.196, -.092), (.255, -.080), (.312, -.046), (.336, .012), (.312, .070), (.254, .112), (.180, .138), (.092, .157), (0, .163)]
    P = P + [(-x, y) for x, y in P[::-1][1:]]
    P = _curve([(x, y, 0) for x, y in P], COLLAR)
    prof = [(-.010, -.026), (-.006, -.004), (.000, .016), (.008, .031), (.020, .038), (.034, .034), (.047, .023), (.059, .009), (.070, -.006), (.080, -.022), (.089, -.038), (.097, -.054), (.104, -.070), (.110, -.086)]
    v, R = [], len(prof)
    for j, (o, z) in enumerate(prof):
        for i, p in enumerate(P):
            t = i / (COLLAR - 1); d = P[min(i + 1, COLLAR - 1)] - P[max(i - 1, 0)]; n = np.array([-d[1], d[0], 0]); n /= np.linalg.norm(n)
            if n[:2] @ (p[:2] - np.array([np.sign(p[0]) * .16, .03])) < 0: n = -n
            side = abs(2 * t - 1); down = j / (R - 1)
            k = .70 + .06 * ramp(side, .34, .60) - .10 * ramp(side, .80, .98)
            zt = float(jacket_top(np.array([[p[0], p[1], 0]]))[0]) + .006
            fold = (.006 * np.sin(t * 47 + 1) + .003 * np.sin(t * 101)) * down
            lap = .035 * ramp(side, .84, 1.0) * max(0, down - .35)                    # pointed lapels
            v.append((p[0] + n[0] * (o * k * .55 + fold), p[1] + n[1] * (o * k * .55 + fold), zt + z * k - lap))
    f = [(j * COLLAR + i, j * COLLAR + i + 1, (j + 1) * COLLAR + i + 1, (j + 1) * COLLAR + i) for j in range(R - 1) for i in range(COLLAR - 1)]
    pin = np.array([(1, 1, .9, .5, .2)[j] if j < 5 else 0 for j in range(R) for i in range(COLLAR)])
    a, b = jacket(), dummy(); o = len(a[0])
    rest = (np.vstack([a[0], b[0]]).astype(np.float32), list(a[1]) + [tuple(i + o for i in q) for q in b[1]])
    return cloth(v, f, rest, pin, frames=26, grow=.05, stiff=13, bend=.9, gravity=1.3, gap=.007, relax=1)


boot_mesh.uses, bootsole_mesh.uses, rest.uses = [boot], [boot], [torso, arm, legs]
collar.uses = [_curve, cloth, jacket_top, jacket_cut, jacket.__wrapped__, dummy.__wrapped__]
