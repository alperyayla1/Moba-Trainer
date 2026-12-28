"""Armorer's head, built from scratch as a clean loft (rows run around the head, tilted along the jaw): soft pale face, narrow tired
eyes, small mouth, and hair combed from hundreds of fine strands with a fringe over one eye. Original design."""
from outfit import *

HC, HR = np.array([0, .016, 1.836]), np.array([.0905, .1220, .1150])                  # skull the hair is combed over

#        front y, z          side x, y, z              back y, z       corner
ROWS = [(-.046, 1.500,      .064, .010, 1.500,        .070, 1.500,     1.00),        # neck
        (-.048, 1.580,      .0480, .014, 1.580,       .066, 1.580,     1.00),
        (-.050, 1.632,      .0465, .016, 1.648,       .070, 1.640,     1.00),
        (-.066, 1.6480,     .0480, .014, 1.676,       .079, 1.665,     1.05),        # under the chin
        (-.0880, 1.6530,    .0550, .012, 1.688,       .089, 1.688,     1.12),
        (-.1010, 1.6620,    .0605, .012, 1.702,       .098, 1.705,     1.17),        # chin
        (-.1035, 1.6760,    .0646, .012, 1.717,       .106, 1.722,     1.14),
        (-.1035, 1.6930,    .0676, .012, 1.732,       .113, 1.738,     1.08),
        (-.1035, 1.7110,    .0702, .012, 1.746,       .119, 1.755,     1.03),        # mouth
        (-.1045, 1.7320,    .0728, .012, 1.762,       .126, 1.775,     .99),
        (-.1050, 1.7560,    .0756, .013, 1.779,       .132, 1.797,     .97),
        (-.1062, 1.7850,    .0808, .014, 1.800,       .1365, 1.818,    .97),        # eyes
        (-.1075, 1.8130,    .0838, .016, 1.822,       .1380, 1.838,    .96),        # brow
        (-.1080, 1.8420,    .0868, .018, 1.848,       .1360, 1.862,    .95),
        (-.0990, 1.8770,    .0850, .018, 1.880,       .1250, 1.892,    .96),
        (-.0740, 1.9120,    .0680, .016, 1.914,       .0960, 1.921,    1.0),
        (-.0350, 1.9370,    .0350, .014, 1.938,       .0520, 1.940,    1.0),
        (.0105, 1.9455,     .0010, .012, 1.9455,      .0135, 1.9455,   1.0)]
bell = lambda x, c, s: np.exp(-((x - c) / s) ** 2)
lay = lambda x, pts: np.interp(x, [p[0] for p in pts], [p[1] for p in pts])


def relief(x, z):
    """How far the features stand out of the smooth face at this point (seen from the front)."""
    ax = np.abs(x); d = 0 * x
    h = lay(z, [(1.7395, 0), (1.7450, .0040), (1.7495, .0098), (1.7540, .0146), (1.7590, .0162), (1.7650, .0144), (1.7740, .0108), (1.7860, .0062), (1.7980, .0030), (1.8100, 0)])
    w = lay(z, [(1.742, .0098), (1.752, .0092), (1.760, .0084), (1.775, .0076), (1.800, .0090)])
    d += h * np.exp(-(ax / w) ** 2.0)                                                 # slim nose
    d += .0042 * bell(ax, .0095, .0056) * bell(z, 1.7520, .0060)                      # nostril wings
    d -= .0105 * bell(ax, .0325, .0185) * bell(z, 1.7955, .0115)                      # eye sockets
    d += .0062 * bell(ax, .0350, .0150) * bell(z, 1.7880, .0085)                      # lids over the eyeballs
    d += .0018 * bell(ax, .0300, .0230) * bell(z, 1.8130, .0060)
    d += .0022 * bell(ax, .0400, .0240) * bell(z, 1.7560, .0260)                      # cheeks
    d -= .0012 * bell(ax, 0, .0034) * bell(z, 1.7330, .0075)
    bow = 1.7158 + .0012 * bell(ax, .0050, .0040)
    d += .0027 * np.clip(1 - (ax / .0160) ** 2, 0, 1) * bell(z, bow, .0034)           # lips, corners slightly down
    d += .0036 * np.clip(1 - (ax / .0135) ** 2, 0, 1) * bell(z, 1.7074, .0036)
    d -= .0032 * np.clip(1 - (ax / .0185) ** 4, 0, 1) * bell(z, 1.7116 - 3.2 * ax ** 2, .0012)
    d -= .0022 * bell(ax, 0, .0150) * bell(z, 1.6965, .0060)
    return d


def head_loft(nr=86, nc=92):
    """(verts, faces) of head and neck; columns are denser in the face."""
    R = np.array(ROWS); t = np.linspace(0, len(R) - 1, 6000); C = np.stack([sculpt_curve(R[:, k], t) for k in range(R.shape[1])], 1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C[:, [0, 1]], axis=0), axis=1) * np.interp(C[1:, 1], [1.55, 1.64, 1.68, 1.82, 1.86], [.35, 1.0, 1.5, 1.5, .55]))])
    C = np.stack([np.interp(np.linspace(0, L[-1], nr), L, C[:, k]) for k in range(C.shape[1])], 1)
    V_ = []
    for yf, zf, xs, ys, zs, yb, zb, e in C:
        a = np.linspace(0, np.pi, 721); s, c = np.sin(a), np.cos(a); f = c > 0; ex = np.where(f, e, 1.0)
        x = xs * np.abs(s) ** ex; cc = np.abs(c) ** ex
        y = np.where(f, ys + (yf - ys) * cc, ys + (yb - ys) * cc); z = np.where(f, zs + (zf - zs) * cc ** 1.25, zs + (zb - zs) * cc ** 1.4)
        l = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(x) ** 2 + np.diff(y) ** 2 + np.diff(z) ** 2) * np.interp(a[1:], [0, .9, 1.4, np.pi], [1.8, 1.5, .8, .6]))])
        u = np.linspace(0, l[-1], nc // 2 + 1); V_.append(np.stack([np.interp(u, l, q) for q in (x, y, z)], 1))
    H = np.array(V_)
    for _ in range(16): H[1:-1] = H[1:-1] * .5 + (H[:-2] + H[2:]) * .25                 # no trace of the rows it was built from
    front = np.clip((-H[..., 1] - .012) / .045, 0, 1)
    H[..., 1] -= relief(H[..., 0], H[..., 2]) * front
    H[:, 0, 0] = 0; H[:, -1, 0] = 0
    full = np.concatenate([H, H[:, -2:0:-1] * [-1, 1, 1]], 1); n = full.shape[1]      # hero's left side, then the mirrored right
    v = np.vstack([full[:-1].reshape(-1, 3), full[-1].mean(0)[None]]); o = nr - 1
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(o - 1) for i in range(n)] + [((o - 1) * n + i, (o - 1) * n + (i + 1) % n, o * n) for i in range(n)]
    return v, f


def sculpt_curve(p, t):
    """Smooth curve through the rows (monotone where the rows are, so nothing overshoots)."""
    n = len(p); d = np.diff(p); m = np.zeros(n); m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0); m[0], m[-1] = d[0], d[-1]
    i = np.clip(t.astype(int), 0, n - 2); u = t - i
    return p[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * u * (1 - u) ** 2 + p[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * u * u * (u - 1)


@sculpt.memo
def ear():
    g = sculpt.Vol((.060, -.030, 1.735), (.115, .055, 1.845), .0016); ax = (.32, .22, 1)
    d = g.ell((.0865, .016, 1.787), (.0085, .0185, .0300), ax)
    d = sculpt.smax(d, -g.ell((.0960, .0105, 1.7905), (.0085, .0112, .0195), ax), .0035)
    d = sculpt.smin(d, g.path([(.0905, .0060, 1.806), (.0925, .0140, 1.795), (.0905, .0130, 1.778)], [.0022, .0026, .0022], k=.003), .0025)
    d = sculpt.smin(d, g.ell((.0855, .0060, 1.7625), (.0052, .0072, .0078)), .006)
    return g.mesh(d, 1500, 2)


UP = [(.0180, -.0014), (.0230, .0036), (.0300, .0066), (.0378, .0072), (.0458, .0060), (.0518, .0038), (.0548, .0022)]
LO = [(.0180, -.0014), (.0238, -.0040), (.0320, -.0056), (.0405, -.0050), (.0480, -.0024), (.0548, .0022)]


def face(m):
    """Skin, ears and painted eyes on the loft."""
    v, f = head_loft(); m.face_mesh = (v, f); m.face_tree = tree((v, f)); m.head_center, m.head_size, m.HC, m.HR = V((0, 0, 1.800)), (.0905, .120, .145), HC, HR
    m.put("skinf", (v, f), ["Head", "Neck"], lambda p: np.stack([p[:, 0], np.where(p[:, 1] < -.03, p[:, 2] - 1.8, 1.0)], 1), power=9)
    m.put("skin", ear(), "Head", mirror=True)
    Z = 1.7885; xs = np.linspace(.0180, .0548, 25); up = np.interp(xs, *zip(*UP)); lo = np.interp(xs, *zip(*LO))
    k = np.ones(5) / 5; up[2:-2] = np.convolve(up, k, "valid"); lo[2:-2] = np.convolve(lo, k, "valid")
    def lay_on(mat, top, bottom, lift, rows=5):                                       # strip between two lines, pressed onto the face
        n = len(top)
        for sg in (1, -1):
            vs = []
            for j in range(rows + 1):
                for (xa, za), (xb, zb) in zip(top, bottom):
                    q = j / rows; x, z = xa + (xb - xa) * q, za + (zb - za) * q; vs.append(spot(m.face_tree, sg * x, Z + z, lift))
            fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(rows) for i in range(n - 1)]
            m.trust = True; m.add(vs, fs if sg < 0 else [q[::-1] for q in fs], mat, "Head", pat=[(i / (n - 1), j / rows) for j in range(rows + 1) for i in range(n)]); m.trust = False
    U, D = list(zip(xs, up)), list(zip(xs, lo))
    lay_on("white", U, D, .0006)
    c, r = (.0366, .0014), .0094
    def disc(mat, c, r, lift, squash=1.12):                                          # cut off by the lids
        q = np.linspace(-1, 1, 17); X = c[0] + r * q; h = r * squash * np.sqrt(np.maximum(0, 1 - q * q))
        lay_on(mat, list(zip(X, np.minimum(c[1] + h, np.interp(X, xs, up)))), list(zip(X, np.maximum(c[1] - h, np.interp(X, xs, lo)))), lift)
    disc("iris", c, r, .0010); disc("irisd", (c[0], c[1] + .0030), r * .92, .0012, .80); disc("pupil", c, r * .42, .0014)
    lay_on("lid", U, list(zip(xs, up - (.0022 * np.sin(np.linspace(.15, np.pi - .1, 25))))), .0017, 2)                      # shadow of the lid
    for sg in (1, -1):
        for (dx, dz, a) in ((.0026, .0032, .0016), (-.0030, -.0022, .0008)):
            q = [(math.cos(t) * a, math.sin(t) * a * 1.25) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
            pts = [spot(m.face_tree, sg * c[0] + dx + x, Z + c[1] + dz + z, .0021) for x, z in q]; m.trust = True; m.add(pts, [tuple(range(10))], "spark", "Head"); m.trust = False
    t = np.linspace(0, 1, 25); wing = np.clip((t - .72) / .28, 0, 1)
    base = [(x + .0052 * w, z + .0026 * w - .0004) for x, z, w in zip(xs, up, wing)]
    lay_on("lash", [(x, z + .0012 + .0030 * math.sin(min(1, q * 1.25) * math.pi * .5) * (1 - w) ** .8) for (x, z), q, w in zip(base, t, wing)], base, .0022, 2)
    lay_on("lashl", [(x, z + .0001) for x, z in D[7:]], [(x, z - .0008 * math.sin((i + 1) / 19 * math.pi)) for i, (x, z) in enumerate(D[7:])], .0014, 1)
    lay_on("crease", [(x, z + .0058 + .0004) for x, z in U[3:23]], [(x, z + .0058 - .0004 * math.sin(i / 19 * math.pi)) for i, (x, z) in enumerate(U[3:23])], .0006, 1)
    bx = np.linspace(.0150, .0550, 17); bz = .0165 + .0060 * np.sin(np.clip((bx - .015) / .030, 0, 1) * np.pi / 2) - 6.0 * np.maximum(0, bx - .044) ** 1.55
    th = .0022 * np.interp(bx, [.015, .020, .035, .055], [.55, 1, .85, .05]); lay_on("brow", list(zip(bx, bz + th)), list(zip(bx, bz - th)), .0010, 2)
    return v, f


# ------------------------------------------------------------ hair

def guide(az0, s0, az1, s1, vol, tip, n=8, wave=0.0, ph=0.0, tuck=0.0, hook=0.0, rise=1.7, root=.005):
    """Curve over the skull: az = degrees around (0 front, 90 hero's left), s = degrees down from the crown; past 90 it hangs straight.
    vol = height above the skull in the middle, tip = height at the end (flick), hook = sideways turn of the last third."""
    u = np.linspace(0, 1, n); e = u * u * (3 - 2 * u)
    az = np.radians(az0 + (az1 - az0) * e + wave * np.sin(u * 5 + ph) * u + hook * np.clip((u - .55) / .45, 0, 1) ** 1.6); s = s0 + (s1 - s0) * u
    h = root + (vol - root) * np.sin(np.clip(u * rise, 0, 1) * np.pi / 2) + (tip - vol) * np.clip((u - .45) / .55, 0, 1) ** 1.8
    t = np.radians(np.minimum(s, 90)); drop = np.radians(np.maximum(s - 90, 0)) * HR[2]
    d = np.stack([np.sin(t) * np.sin(az), -np.sin(t) * np.cos(az), np.cos(t)], 1); nrm = d / HR; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    p = HC + d * HR * (1 - tuck * np.clip(drop / .14, 0, 1))[:, None] + nrm * h[:, None]; p[:, 2] -= drop
    return p, nrm


def strands(m, mat, P, N, width, count, rnd, spread=.9, close=.90, thick=.42, hw=.0041, bones="Head", fray=.16):
    """One clump: fine strands side by side that close to a tip. P, N = guide points and normals."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, N); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
    n = len(P); u = np.linspace(0, 1, n)
    for k in range(count):
        a = (k + .5) / count * 2 - 1 + rnd.uniform(-.25, .25) / count; b = rnd.uniform(-1, 1); L = 1 - fray * rnd.random() * (.4 + abs(a)); off = rnd.uniform(-1, 1)
        w = np.minimum(u / .18 * .35 + .65, 1) * (1 - close * u ** 1.6)
        q = P + X * (a * width * spread * w + off * width * .16 * u ** 2.2)[:, None] + N * ((b * thick * width + (1 - a * a) * width * .30) * w)[:, None]
        i = np.linspace(0, (n - 1) * L, n); q = np.stack([np.interp(i, np.arange(n), q[:, j]) for j in range(3)], 1); nn = np.stack([np.interp(i, np.arange(n), N[:, j]) for j in range(3)], 1)
        tt = np.gradient(q, axis=0); tt /= np.linalg.norm(tt, axis=1, keepdims=True); xx = np.cross(tt, nn); xx /= np.maximum(np.linalg.norm(xx, axis=1, keepdims=True), 1e-9); nn = np.cross(xx, tt)
        r = hw * rnd.uniform(.75, 1.25) * np.interp(u, [0, .15, .55, .85, 1], [.7, 1, .95, .50, .04]); seed = rnd.random() * 5
        ring = [(-1, -.15), (-.05, .50), (1, -.15)]
        vs = [tuple(q[j] + xx[j] * sx * r[j] + nn[j] * sn * r[j]) for j in range(n) for sx, sn in ring]
        fs = [(j * 3 + i, j * 3 + (i + 1) % 3, (j + 1) * 3 + (i + 1) % 3, (j + 1) * 3 + i) for j in range(n - 1) for i in range(3)]
        m.hint = ("hair", m.clump); m.add(vs, fs, mat, bones, pat=[(seed + (sx + 1) * .12, float(u[j])) for j in range(n) for sx, sn in ring]); m.hint = None
    m.clump += 1


def cap(m, mat, lift=.006, front=66, side=88, back=128):
    """Dark volume under the strands, so no skin shows between them."""
    g = []
    for j in range(13):
        row = []
        for i in range(49):
            a = 2 * math.pi * i / 48; f = math.cos(a); lim = front * max(0, f) ** 2 + back * max(0, -f) ** 2 + side * math.sin(a) ** 2; t = math.radians(lim) * (1 - j / 12); k = lift if j else -.004
            d = np.array([math.sin(t) * math.sin(a), -math.sin(t) * math.cos(a), math.cos(t)]); n = d / HR; row.append(V(HC + d * HR + n / np.linalg.norm(n) * k))
        g.append(row)
    m.sheet(mat, g, .003, "Head")


def hair(m):
    import random
    rnd = random.Random(11); U = rnd.uniform; m.clump = 0
    cap(m, "scalp")
    def clump(mat, g, w, c, **k): m_ = k.pop("hw", .0041); strands(m, mat, g[0], g[1], w, c, rnd, hw=m_, **k)
    # under layer, dark: gives body to the outline
    for i in range(26):
        a = 66 + i * 228 / 25 + U(-3, 3); back = abs(a - 180) < 60
        clump("hairb", guide(a, U(46, 70), a + U(-9, 9), U(146, 168) if back else U(116, 134), U(.017, .024), U(.012, .030) if back else U(.018, .034), wave=U(-6, 6), ph=U(0, 6), tuck=.26 if back else .06), .0150, 5, hw=.0050)
    # sides and back: thick pointed locks from the crown, every other one turns out
    for lay_, (s0, n, v0) in enumerate(((50, 23, .024), (32, 22, .034), (18, 17, .041))):
        for i in range(n):
            a = 60 + i * 240 / (n - 1) + U(-5, 5); back = abs(a - 180) < 58; sg = 1 if a < 180 else -1; out = U(.028, .060) if (i + lay_) % 2 else U(.002, .018)
            clump("hair", guide(a + U(-12, 12), s0 + U(-6, 6), a + U(-8, 8) - sg * (0 if back else 6), (U(134, 164) if back else U(108, 130)) - 15 * lay_, v0 + U(-.003, .004), v0 + out - .008, wave=U(-9, 9), ph=U(0, 6), tuck=.22 if back else .02, hook=U(-16, 16)), U(.013, .019), 5)
    # fringe: one heavy sweep from the hero's left over the right eye, open above the left eye
    for lay_, n in enumerate((13, 13, 10)):
        for i in range(n):
            q = i / (n - 1); a1 = -76 + 146 * q + U(-4, 4)
            low = np.interp(a1, [-76, -52, -30, -12, 4, 18, 32, 48, 70], [132, 135, 129, 116, 95, 78, 74, 90, 118]) + U(-6, 5) - 5 * lay_
            left = a1 > 24
            clump("hair", guide(a1 * .55 + (34 if not left else 14) + U(-7, 7), 20 + 7 * (2 - lay_) + U(-5, 5), a1, low, .025 + .007 * lay_ + U(-.003, .004) - (.008 if left else 0), (.008 if left else .010) + U(-.003, .008), wave=U(-7, 7), ph=U(0, 6), hook=U(6, 20) if left else U(-14, 5)), U(.012, .018), 6, hw=.0036)
    # loose tufts over the crown, combed every way
    for i in range(40):
        a = i * 137.5 % 360; s = U(-38, 16)
        clump("hair", guide(a, s, a + U(-26, 26), s + U(66, 92), U(.034, .046), U(.034, .070), wave=U(-14, 14), ph=U(0, 6), hook=U(-24, 24), rise=1.3, root=U(.026, .034)), U(.010, .014), 4, fray=.3)
    # single flyaway strands
    for i in range(26):
        a = U(0, 360); s = U(20, 80); front = abs((a + 180) % 360 - 180) < 60
        if a < 66 or a > 340: continue                                                 # the open side of the face stays clear
        clump("hair", guide(a, s, a + U(-26, 26), min(s + U(45, 85), 112 if front else 150), U(.024, .036), U(.026, .056), wave=U(-16, 16), ph=U(0, 6), hook=U(-20, 20)), .0050, 2, hw=.0018, fray=.4)


def enlarge(m, k=1.07, z0=1.652):
    """A slightly bigger head reads better from the game camera; the neck keeps its size."""
    f = lambda p: (lambda q, w: V((p[0] * (1 + (k - 1) * w), p[1] * (1 + (k - 1) * w), z0 + (p[2] - z0) * (1 + (k - 1) * w) - .006 * w)))(0, float(sculpt.ramp(p[2], 1.600, 1.665)))
    m.parts[:] = [([f(v) for v in p[0]],) + tuple(p[1:]) for p in m.parts]; v, q = m.face_mesh; m.face_mesh = (np.array([tuple(f(x)) for x in v]), q); m.face_tree = tree(m.face_mesh)


def soft_hair(ob, k=.78):
    """Shades the hair as one soft shape instead of a thousand hard edges, so it stays calm at a distance."""
    me = ob.data; n = len(me.loops); lv = np.empty(n, int); me.loops.foreach_get("vertex_index", lv); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); no = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get("vector", no); no = no.reshape(-1, 3)
    names = [m.name for m in me.materials]; hair_ = np.zeros(n, bool)
    for p in me.polygons:
        if names[p.material_index] in ("hair", "hairb"): hair_[p.loop_start:p.loop_start + p.loop_total] = True
    q = co - (HC + [0, 0, .007]); q[:, 2] *= np.where(q[:, 2] < 0, .30, 1); q /= HR; q /= np.linalg.norm(q, axis=1, keepdims=True); q = q * k + no * (1 - k); q /= np.linalg.norm(q, axis=1, keepdims=True)
    me.normals_split_custom_set(np.where(hair_[:, None], q[lv], 0).tolist())


PAINT = dict(
    skinf=dict(lift=.08, hex="DFCFCC", dark="A07F88", light="EFE3E0", rough=.70, metal=0, glow=0, brush=.02, grain=0, fold=.05, ao=.12, sky=.10, height=0, kind="face", lips="BE908F", lipd="7A464E", lipl="D8B2B0", mouth=-.0884, lipw=.0136, lipk=.55, shade="7E4C58", shadek=.68, cheek="E9C9C6", cheekk=.22),
    skin=dict(hex="ECDFDD", dark="A5848E", light="FFF8F5", rough=.62, metal=0, glow=0, brush=.04, grain=0, fold=.12, ao=.40),
    white=dict(hex="C4BABF", dark="7E707A", light="E0DADD", rough=.4, metal=0, glow=0, brush=0, grain=0), iris=dict(hex="54181D", dark="1E080B", light="8E3439", rough=.3, metal=0, glow=.10, brush=0, grain=0), irisd=dict(hex="3A0E14", dark="180408", light="6A2228", rough=.3, metal=0, glow=0, brush=0, grain=0),
    pupil=dict(hex="0C0507", dark="050203", light="1C0C10", rough=.3, metal=0, glow=0, brush=0, grain=0), spark=dict(hex="FFFFFF", dark="E8E8F0", light="FFFFFF", rough=.3, metal=0, glow=.6, brush=0, grain=0), lid=dict(hex="7E6A74", dark="4A3842", light="A08C96", rough=.6, metal=0, glow=0, brush=0, grain=0),
    lash=dict(hex="0E0A0D", dark="060405", light="221A20", rough=.7, metal=0, glow=0, brush=0, grain=0), lashl=dict(hex="5A4048", dark="38262C", light="7C5E66", rough=.7, metal=0, glow=0, brush=0, grain=0), crease=dict(hex="A8848A", dark="7C5A62", light="C8A6AA", rough=.7, metal=0, glow=0, brush=0, grain=0), brow=dict(hex="2A2226", dark="151013", light="443A40", rough=.8, metal=0, glow=0, brush=0, grain=0),
    hair=dict(hex="0B0A0D", dark="020203", light="34313A", rough=.72, metal=0, glow=0, kind="hair", fold=.10, ao=.18, sky=.20, brush=.10, grain=0, alt=("3E2F2B", "110A0A", "8A7066"), mid=.85, soft=.15),
    hairb=dict(hex="0B0A0D", dark="030304", light="28262C", rough=.78, metal=0, glow=0, kind="hair", fold=.10, ao=.60, sky=.12, brush=.10, grain=0), scalp=dict(hex="060607", dark="030303", light="0E0E10", rough=.9, metal=0, glow=0))
