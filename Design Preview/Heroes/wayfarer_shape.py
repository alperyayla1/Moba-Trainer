"""Clothes of the Wayfarer, draped by cloth simulation. Original design."""
from anatomy import *
from anatomy import _curve

CUFF = .36                                                                            # the coat sleeves end here, as a fraction of the forearm


def along(p, a, b):
    a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); q = p * [1, 1, 1] - 0.0; q = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1)
    return (q - a) @ d


@memo
def shirt():
    """Loose linen shirt: only the open chest and the left sleeve show."""
    g = SYM(Vol((-.24, -.18, 1.20), (.24, .20, 1.66), .0105))
    d = smin(torso(g), arm(g), .034) - .0085
    v, f = trim(*g.mesh(d, None, 2), lambda p: np.maximum(np.maximum(np.maximum(1.22 - p[:, 2], p[:, 2] - (1.590 - .115 * np.exp(-(p[:, 0] / .038) ** 2) * ramp(-p[:, 1], -.02, .03))), np.abs(p[:, 0]) - .19), p[:, 1] - .10))
    pin = np.maximum(ramp(np.abs(v[:, 0]), .13, .17), np.maximum(ramp(v[:, 2], 1.50, 1.54), 1 - ramp(v[:, 2], 1.24, 1.28)))
    return cloth(v, f, dummy(), pin, frames=20, grow=.13, stiff=10, bend=.3, gravity=.6, gap=.004, relax=2)


def vest_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    return np.maximum(np.maximum(1.030 - z - .030 * np.exp(-(x / .03) ** 2) * ramp(-y, 0, .05), z - (1.340 + 1.15 * x)), np.maximum(y - .05, x - .165))


@memo
def vest():
    g = SYM(Vol((-.22, -.18, .96), (.22, .12, 1.60), .0095))
    d = smin(torso(g) - .014, g.cone((0, .004, 1.10), (0, .004, .98), .128, .150, .76), .03)
    v, f = trim(*g.mesh(d, None, 3), vest_cut)
    v[:, 1] += .0035 * np.sin(v[:, 2] * 95) * np.exp(-(v[:, 0] / .05) ** 2) * (v[:, 1] < 0)       # pulls slightly at the buttons
    return v, f


def coat_cut(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    open_ = np.interp(z, [.40, .70, 1.04, 1.12, 1.30, 1.46, 1.56], [.215, .165, .100, .088, .092, .086, .070])
    front = np.where(y < .04, open_ - x, -1)
    slit = np.where((y > .02) & (z < .93), .010 + .05 * (.93 - z) - x, -1)
    hem = np.where(x < .40, .430 + .10 * ramp(-y, -.10, .12) + .035 * np.sin(x * 14) - z, -1)
    neck = np.where(z > 1.48, .082 - np.sqrt(x ** 2 + (y - .012) ** 2), -1); sleeve = np.where((x > .30) & (z > .95), along(p, E, W) - .295 * CUFF, -1)
    return np.maximum(np.maximum(np.maximum(front, slit), hem), np.maximum(neck, sleeve))


@memo
def coat():
    """Long coat: fitted shoulders, full sleeves, waist held by the belt, two swinging tails."""
    g = SYM(Vol((-.52, -.32, .38), (.52, .40, 1.60), .0132))
    d = smin(torso(g), g.cone(off(A, -.01, 0, 0), E, .056, .052), .040) - .021
    d = smin(d, g.cone((0, .012, 1.36), (0, .012, 1.08), .176, .152, .76), .03)
    d = smin(d, g.path([off(lerp(A, E, .35), 0, .004, 0), off(E, .004, .004, 0), lerp(E, W, .5)], [.070, .072, .070], k=.02), .03)
    a = np.arctan2(g.X, g.Y - .03); t = np.clip((1.08 - g.Z) / .64, 0, 1)
    r = np.sqrt(g.X ** 2 + ((g.Y - .015 - .055 * t) / .84) ** 2)
    sk = (r - (.172 + .150 * t ** .9 + .017 * t * np.sin(a * 6 + .6))) * .80
    sk = smax(sk, g.Z - 1.10, .02)
    v, f = largest(*trim(*g.mesh(smin(d, sk, .02), None, 2), coat_cut))
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    pin = np.maximum(ramp(z, 1.455, 1.50) * (x < .24), 1 - np.clip(np.abs(z - 1.075) / .030, 0, 1))
    pin = np.maximum(pin, np.where((x > .30) & (z > .95), 1 - ramp(.295 * CUFF - along(v, E, W), .006, .030), 0))
    pin = np.maximum(pin, .10 * (z < .52))
    return cloth(v, f, dummy(), np.clip(pin, 0, 1), frames=26, grow=.075, stiff=15, bend=2.0, gravity=.55, gap=.007, relax=2)


def cape_cut(p):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    low = 1.235 + .05 * ramp(-y, .02, .14) - .02 * ramp(x, .15, .33) + .95 * np.maximum(-(x - .02), 0) - z
    return np.maximum(np.maximum(low, .088 - np.sqrt(x ** 2 + (y - .010) ** 2) - np.maximum(1.50 - z, 0)), np.where(y < .0, .020 - x, -.085 - x))


@memo
def cape():
    """Short cape over the left shoulder."""
    g = SYM(Vol((-.40, -.24, 1.14), (.46, .28, 1.60), .0115))
    d = smin(torso(g), g.cone(off(A, -.01, 0, 0), E, .058, .056), .050) - .040
    a = np.arctan2(g.X - .1, g.Y); d = d + .008 * np.sin(a * 9) * ramp(1.46 - g.Z, 0, .15)
    v, f = largest(*trim(*g.mesh(d, None, 2), cape_cut))
    pin = 1 - ramp(np.sqrt(v[:, 0] ** 2 + (v[:, 1] - .01) ** 2) + np.maximum(1.50 - v[:, 2], 0), .110, .150)
    c = coat(); b = dummy(); o = len(c[0])
    rest = (np.vstack([c[0], b[0]]).astype(np.float32), list(c[1]) + [tuple(i + o for i in q) for q in b[1]])
    return cloth(v, f, rest, pin, frames=24, grow=.08, stiff=13, bend=1.0, gravity=1.0, gap=.008, relax=2)


def slim_cut(p): return np.maximum(p[:, 2] - 1.052, .415 - p[:, 2])


@memo
def breeches():
    g = SYM(Vol((-.28, -.20, .36), (.28, .20, 1.12), .0118))
    d = g.cone((0, .006, 1.10), (0, .006, .98), .130, .146, .76)
    d = smin(d, g.ell((.052, .044, .93), (.084, .074, .090)), .05)
    d = smin(d, g.path([off(TH, .012, .004, -.03), (.118, -.002, .74), off(KN, .004, 0, 0), (.120, .002, .40)], [.086, .074, .062, .060], k=.03), .030)
    v, f = trim(*g.mesh(d, None, 2), slim_cut); z = v[:, 2]
    return cloth(v, f, dummy(), np.maximum(ramp(z, .985, 1.045), 1 - ramp(z, .43, .46)), frames=24, grow=.06, stiff=13, bend=5.0, gravity=.4, gap=.005, relax=5)


def rider(g):
    """Tall travelling boot with creased ankle and stacked heel; returns leather, turned-down cuff and sole."""
    d = g.path([(.125, .036, .070), (.127, -.045, .066), (.132, -.118, .056), (.135, -.172, .050)], [.044, .043, .044, .033], k=.03)
    d = smin(d, g.path([(.125, .024, .085), (.123, .010, .24), (.119, .000, .36), (.116, -.006, .490)], [.049, .062, .069, .076], k=.02), .028)
    d = smin(d, g.ell((.128, -.045, .108), (.026, .056, .024), (0, -.55, 1)), .022)
    d = d + .0030 * np.sin(g.Z * 170 + 1.8 * np.sin(np.arctan2(g.X - .125, -g.Y) * 2)) * np.exp(-((g.Z - .155) / .055) ** 2)
    d = smax(d, .030 - g.Z, .004); up = smax(d, g.Z - .465, .004)
    c = g.path([(.119, .001, .375), (.116, -.006, .480)], [.079, .088], k=.01)
    low = .392 + .022 * np.cos(np.arctan2(g.X - .118, -g.Y))
    cuff = smax(smax(smax(c, -(c + .012), .002), g.Z - .474, .004), low - g.Z, .003)
    px = [(.125, .044), (.126, -.050), (.132, -.124), (.135, -.182)]; flat = None
    for (a, b, r0, r1) in zip(px, px[1:], (.046, .041, .050), (.041, .050, .036)):
        ab = np.array(b) - a; t = np.clip(((g.X - a[0]) * ab[0] + (g.Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        q = np.sqrt((g.X - a[0] - ab[0] * t) ** 2 + (g.Y - a[1] - ab[1] * t) ** 2) - (r0 + (r1 - r0) * t); flat = q if flat is None else smin(flat, q, .02)
    lift = .012 * ramp(-g.Y, .14, .22)
    return up, cuff, smax(flat, np.maximum(g.Z - .036 - lift * .8, np.where(g.Y > .000, 0, .016 + lift * .9) - g.Z), .004)


@memo
def rider_mesh():
    g = Vol((.02, -.23, -.01), (.22, .11, .52), .0043); return tidy(*g.mesh(rider(g)[0], None, 1), 5200)
@memo
def ridercuff_mesh():
    g = Vol((.01, -.12, .34), (.23, .12, .50), .0040); return tidy(*g.mesh(rider(g)[1], None, 1), 2600)
@memo
def ridersole_mesh():
    g = Vol((.06, -.25, -.01), (.20, .12, .07), .0036); return tidy(*g.mesh(rider(g)[2], None, 0), 1400)


def plates(g):
    """Arcane gauntlet and pauldron on the hero's left side (mirrored later): overlapping plates with rolled edges."""
    w, e, a = np.array(W), np.array(E), np.array(A); d = (w - e) / np.linalg.norm(w - e); L = np.linalg.norm(w - e)
    u = ((g.X - e[0]) * d[0] + (g.Y - e[1]) * d[1] + (g.Z - e[2]) * d[2]) / L
    arm_ = g.cone(lerp(E, W, .02), lerp(E, W, 1.06), .062, .041); out = None
    for i, (u0, u1, r) in enumerate(((.70, 1.05, .0065), (.40, .76, .0095), (.10, .46, .0125))):
        flare = .010 * ramp(u, u1 - .13, u1) if i else .008 * ramp(u, 1.0, 1.06)
        o = arm_ - r - flare; roll = .0028 * np.exp(-((u - u1 + .028) / .018) ** 2)
        q = smax(smax(o - roll, -(o + .007), .0015), np.maximum(u0 - u, u - u1) * L, .003); out = q if out is None else smin(out, q, .0015)
    el = g.ell(off(E, .014, .034, .012), (.036, .034, .044), tuple(d)); return smin(out, el, .006)


@memo
def gauntlet_mesh():
    g = Vol((.30, -.12, .98), (.62, .12, 1.32), .0044); return tidy(*g.mesh(plates(g), None, 1), 6500)


def sleeve_top(g):
    d = smin(torso(g), g.cone(off(A, -.01, 0, 0), E, .056, .052), .040) - .021
    return smin(d, g.path([off(lerp(A, E, .35), 0, .004, 0), off(E, .004, .004, 0)], [.070, .072], k=.02), .03)


@memo
def pauldron_mesh():
    """Three lames over the shoulder; they follow the sleeve below them."""
    g = Vol((.06, -.17, 1.24), (.40, .19, 1.64), .0048); ax = np.array(E) - np.array(A); ax /= np.linalg.norm(ax); out = None
    s = (g.X - A[0]) * ax[0] + (g.Y - A[1]) * ax[1] + (g.Z - A[2]) * ax[2]; side = (g.X - A[0]) * -ax[2] + (g.Z - A[2]) * ax[0]
    body = sleeve_top(g)
    for i, (s0, s1, r, w) in enumerate(((.090, .160, .0125, .020), (.036, .118, .0165, .012), (-.066, .066, .0205, .004))):
        o = body - r - .009 * ramp(s, s1 - .032, s1); roll = .0026 * np.exp(-((s - s1 + .009) / .006) ** 2)
        q = smax(smax(o - roll, -(o + .0075), .002), np.maximum(np.maximum(s0 - s, s - s1), .020 + w - side + .42 * np.abs(g.Y - A[1])), .004); out = q if out is None else smin(out, q, .0015)
    return tidy(*g.mesh(out, None, 1), 5600)


def loop(g, c, rx, ry, tilt, r, flat, turn, seed):
    """Fabric loop around the neck; tilt = (x, y) slope, so the front hangs lower."""
    rs = np.random.RandomState(seed); w = rs.rand(3) * 7; P, R = [], []; n = 30
    for i in range(n + 1):
        a = 2 * np.pi * i / n + turn; q = 1 + .05 * np.sin(2 * a + w[0]) + .035 * np.sin(3 * a + w[1])
        x, y = rx * q * np.cos(a), ry * q * np.sin(a)
        P.append((c[0] + x, c[1] + y, c[2] + x * tilt[0] + y * tilt[1])); R.append(r * (1 + .20 * np.sin(2 * a + w[2])))
    return g.path(P, R, flat, (0, 0, 1), k=.006)


@memo
def scarf_mesh():
    """Bulky scarf: two crossing turns with broad folds that sag towards the front."""
    g = Vol((-.19, -.20, 1.43), (.19, .19, 1.73), .0056)
    a = np.arctan2(g.X, -g.Y)                                                         # 0 = front
    d = loop(g, (.004, -.002, 1.545), .092, .092, (.16, .30), .046, 1, .4, 3)
    d = smin(d, loop(g, (-.002, -.002, 1.606), .080, .088, (-.24, .24), .038, 1, 1.7, 8), .007)
    n = noise(g.X, g.Y, g.Z, 15, 11, 2)
    ph = (g.Z + .034 * np.cos(a) + .016 * np.sin(a * 2 + 1)) * 172 + 1.7 * n
    folds = 1 - np.abs(np.sin(ph * .5)) ** .75                                        # soft ridges, creased valleys
    d = d + .0085 * folds * (.45 + .55 * ramp(noise(g.X, g.Y, g.Z, 19, 5, 1), -.6, .5)) - .003 + .0022 * n
    d = np.maximum(d, -(np.sqrt((g.X / .062) ** 2 + ((g.Y + .004) / .070) ** 2) - 1) * .064)
    return tidy(*g.mesh(d, None, 1), 5600)


pauldron_mesh.uses = [sleeve_top, torso]
shirt.uses, vest.uses, coat.uses = [torso, arm, legs, dummy.__wrapped__, cloth, trim], [torso, vest_cut, trim], [coat_cut, along, torso, arm, legs, dummy.__wrapped__, cloth, trim]
cape.uses, breeches.uses = [cape_cut, coat.__wrapped__, coat_cut, along, torso, arm, legs, dummy.__wrapped__, cloth, trim], [slim_cut, torso, arm, legs, dummy.__wrapped__, cloth, trim]
rider_mesh.uses, ridercuff_mesh.uses, ridersole_mesh.uses, gauntlet_mesh.uses, scarf_mesh.uses = [rider], [rider], [rider], [plates], [loop]
