"""Anatomy shared by the Blender heroes: torso, arms, hands, head and legs as blended volumes. Original sculpts."""
from sculpt import *

A, E, W, H = (.202, .010, 1.488), (.372, .015, 1.255), (.530, -.015, 1.045), (.625, -.030, .915)   # arm joints of the hero's left side
TH, KN, AN = (.095, 0, .98), (.115, -.012, .54), (.125, .020, .10)
lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
off = lambda p, x=0, y=0, z=0: (p[0] + x, p[1] + y, p[2] + z)


def torso(g):
    """Lean, athletic torso with collarbones, chest, back and neck. The grid is mirrored: |x|."""
    d = g.ell((0, .014, 1.335), (.146, .098, .175))
    d = smin(d, g.cone((0, .004, 1.24), (0, .002, 1.04), .108, .118, .74), .05)
    d = smin(d, g.ell((0, .008, .965), (.142, .103, .105)), .05)
    d = smin(d, g.ell((.060, .062, .925), (.074, .062, .078)), .04)                   # glutes
    d = smin(d, g.cone((.035, .026, 1.470), (.178, .014, 1.474), .046, .048), .05)
    d = smin(d, g.cone((.098, .046, 1.44), (.092, .034, 1.17), .048, .030), .05)      # lats
    d = smin(d, g.ell((.072, -.060, 1.392), (.074, .036, .050), (.25, -.4, 1)), .026) # chest
    d = smin(d, g.cone((0, .034, 1.585), (.130, .026, 1.500), .030, .028), .035)       # trapezius
    d = smin(d, g.cone((0, .018, 1.47), (0, -.002, 1.69), .050, .047), .032)          # neck
    d = smin(d, g.cone((.010, -.040, 1.496), (.048, .010, 1.645), .008, .012), .014)  # neck muscle to behind the ear
    d = smin(d, g.cone((.016, -.052, 1.490), (.172, -.020, 1.512), .007, .009), .016) # collarbone
    d = smax(d, -g.ell((0, -.062, 1.500), (.012, .012, .014)), .014)
    d = smax(d, -g.cone((0, -.098, 1.42), (0, -.100, 1.30), .006, .004), .020)        # breastbone line
    for z in (1.255, 1.205, 1.155): d = smin(d, g.ell((.030, -.076, z), (.028, .012, .021)), .014)
    return d


def arm(g):
    d = g.cone(off(A, -.008, 0, -.004), lerp(A, E, .92), .046, .036)
    d = smin(d, g.ell(off(A, .010, .000, -.022), (.051, .054, .072), V(E) - V(A)), .025)          # deltoid
    d = smin(d, g.ell(off(lerp(A, E, .56), -.006, -.020, .002), (.029, .028, .068), V(E) - V(A)), .018)   # biceps
    d = smin(d, g.ell(off(lerp(A, E, .50), .010, .022, .006), (.028, .027, .078), V(E) - V(A)), .018)     # triceps
    d = smin(d, g.cone(lerp(A, E, .92), lerp(E, W, .22), .036, .041), .02)
    d = smin(d, g.cone(lerp(E, W, .22), lerp(E, W, .97), .041, .0265, .86), .02)
    d = smin(d, g.ell(off(lerp(E, W, .26), .010, -.012, .008), (.026, .028, .072), V(W) - V(E)), .016)
    return smin(d, g.ell(off(W, .006, .012, .006), (.012, .012, .012)), .012)


def hand_frame():
    h, t = V(W), V(H); d = (t - h).normalized(); f = V((0, -1, 0)); f = (f - d * f.dot(d)).normalized(); o = d.cross(f).normalized()
    if o.x < 0: o = -o
    return h, d, f, o


def hand(g):
    """Hand closed around a grip: four fingers with knuckles, thumb wrapped over them."""
    h, d, f, o = hand_frame()
    at = lambda a, b, c: tuple(h + d * a + f * b + o * c)
    q = g.cone(at(-.030, 0, 0), at(.022, .001, .002), .0265, .026, .80, tuple(o))
    for i in range(4):                                                                # palm bones
        b = .030 - i * .0195
        q = smin(q, g.cone(at(.012, b * .62, .001), at(.082 - abs(i - 1.2) * .004, b, .008 - abs(i - 1.3) * .0015), .0150, .0118), .014)
    q = smin(q, g.ell(at(.040, .022, -.012), (.018, .016, .026), tuple(d)), .012)      # ball of the thumb
    for i in range(4):
        b = .030 - i * .0195; k = (.92, 1.0, .95, .80)[i]; r = (.0104, .0106, .0101, .0090)[i]
        p0 = at(.083 - abs(i - 1.2) * .004, b, .007); p1 = at(.083 + .036 * k, b * .98, -.012); p2 = at(.083 + .024 * k, b * .97, -.040 * k - .002); p3 = at(.080 - .002, b * .96, -.044)
        fi = smin(smin(g.cone(p0, p1, r * 1.10, r), g.cone(p1, p2, r * 1.03, r * .94), .004), g.cone(p2, p3, r * .94, r * .80), .004)
        fi = smin(fi, g.ell(p0, (r * 1.18,) * 3), .006)
        q = smin(q, fi, .0045)
    t0, t1, t2, t3 = at(.020, .026, -.008), at(.050, .050, -.018), at(.078, .050, -.034), at(.098, .036, -.044)
    return smin(q, g.path([t0, t1, t2, t3], [.0155, .0128, .0118, .0090], k=.006), .008)


def head(g, kind="young"):
    """Head with brow, cheekbones, nose, lips and ears; the eyeballs are part of the surface. young: soft and narrow, hero: firmer, old: hollow and craggy."""
    old, firm = kind == "old", kind != "young"
    d = g.ell((0, .016, 1.846), (.092, .117, .099))
    d = smin(d, g.ell((0, -.030, 1.768), (.0655 + .004 * firm, .080, .100)), .040)
    d = smin(d, g.ell((0, -.055, 1.722), (.040, .050, .050)), .030)                                       # the mouth sits on a rounded muzzle
    jaw = .056 if firm else .049
    d = smin(d, g.cone((jaw, .006, 1.733 if firm else 1.738), (.016, -.084, 1.675), .0155, .015), .034)
    d = smin(d, g.ell((0, -.094, 1.673), (.020 if firm else .0160, .016, .015)), .022)                    # chin
    d = smin(d, g.ell((.033, -.057, 1.728), (.035 - .005 * old, .043 - .004 * old, .046)), .030)            # cheek
    d = smin(d, g.ell((.049, -.069, 1.768 + .003 * old), (.024 + .001 * old, .024 + .002 * old, .016)), .020)   # cheekbone
    d = smin(d, g.cone((.012, -.0985 - .003 * firm - .002 * old, 1.8165), (.060, -.072, 1.823), .0095 + .001 * firm, .0085), .020)     # brow
    d = smax(d, -g.ell((.036, -.1225, 1.792), (.0255, .0255, .0150)), .015)                                # eye socket
    d = smin(d, g.ell((.0355, -.0840, 1.792), (.0210, .0205, .0190)), .004)                                # eyeball under the lids
    d = smin(d, g.cone((.0165, -.1010, 1.8035), (.056, -.0820, 1.8025), .0030, .0026), .004)               # crease of the upper lid
    w = 1.35 if old else 1.0
    d = smin(d, g.cone((0, -.1035, 1.809), (0, -.1315 - .006 * old, 1.760), .0056 * w, .0080 * w), .013)   # nose
    d = smin(d, g.ell((0, -.1080, 1.7690), (.0095 * w, .0220 + .003 * old, .0200)), .010)                    # sides of the nose
    d = smin(d, g.ell((0, -.1320 - .006 * old, 1.7575), (.0088 * w, .0095, .0080)), .006)
    d = smin(d, g.ell((.0100 * w, -.1185 - .002 * old, 1.7540), (.0062 * w, .0092, .0060)), .005)
    d = smax(d, -g.ell((.0058 * w, -.1260 - .004 * old, 1.7470), (.0026, .0046, .0032)), .002)              # nostrils
    d = smax(d, -g.ell((0, -.1170, 1.7365), (.0036, .0044, .0090)), .006)                                  # philtrum
    m = 1.7135
    d = smin(d, g.cone((.0030, -.1085, m + .0048), (.0175, -.1020, m + .0016), .0056, .0026), .0042)        # upper lip with its bow
    d = smin(d, g.ell((.0045, -.1060, m - .0060), (.0135, .0098, .0066)), .0045)                            # lower lip
    d = smax(d, -g.cone((0, -.1185, m), (.0215, -.1060, m - .0008), .0017, .0010), .0026)
    d = smax(d, -g.ell((0, -.1150, m - .0175), (.0130, .0060, .0046)), .009)                               # under the lip
    if old:
        d = smax(d, -g.cone((.0165, -.1190, 1.752), (.031, -.1010, 1.712), .0018, .0012), .006)             # furrows beside the nose
        d = smax(d, -g.ell((.058, -.088, 1.728), (.010, .012, .020)), .018)                                # hollow cheeks
        for z in (1.846, 1.862): d = smax(d, -g.cone((0, -.1140 + (z - 1.846) * .45, z), (.045, -.0930 + (z - 1.846) * .45, z + .002), .0014, .0010), .005)
        d = smax(d, -g.cone((.018, -.113, 1.776), (.046, -.096, 1.770), .0016, .0012), .006)               # bags under the eyes
    e = smax(g.ell((.090, .016, 1.786), (.011, .021, .032), (.25, .15, 1)), -g.ell((.103, .010, 1.790), (.0095, .012, .020)), .005)
    e = smin(e, g.ell((.0935, .004, 1.783), (.0040, .0050, .0070)), .004)
    return smin(d, e, .008)


SYM = lambda g: setattr(g, "X", np.abs(g.X)) or g


@memo
def body_mesh():
    g = SYM(Vol((-.62, -.19, .80), (.62, .19, 1.72), .0120))
    return tidy(*g.mesh(smin(torso(g), arm(g), .034)), None, 2)


@memo
def hand_mesh():
    g = Vol((.46, -.13, .86), (.68, .06, 1.10), .0034)
    d = smin(hand(g), smax(arm(g), g.Z - 1.082, .002), .010)
    return g.mesh(d, 2900, 1)


@memo
def head_mesh(kind="young"):
    g = SYM(Vol((-.115, -.160, 1.60), (.115, .150, 1.96), .0027))
    d = smin(head(g, kind), g.cone((0, .018, 1.47), (0, -.002, 1.69), .050, .047), .030)
    return g.mesh(d, 13000, 2)


def legs(g, puff=0.0):
    d = g.cone(TH, KN, .080 + puff, .052 + puff)
    d = smin(d, g.cone(KN, lerp(KN, AN, .30), .050 + puff, .053 + puff), .02)
    return smin(d, g.cone(lerp(KN, AN, .30), AN, .053 + puff, .036 + puff), .02)


@memo
def dummy():
    """What the clothes rest on."""
    g = SYM(Vol((-.62, -.19, .06), (.62, .19, 1.62), .013))
    return tidy(*g.mesh(smin(smin(torso(g), arm(g), .034), legs(g), .02)), None, 1)


def _curve(P, n):
    P = np.array(P, float); out = []; m = len(P)
    for i in range(n):
        u = i / (n - 1) * (m - 1); k = min(int(u), m - 2); t = u - k
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, m - 1)]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def fit(B):
    """Moves the shared skeleton to these joints (shoulders a little wider)."""
    for s, sg in (("L", 1), ("R", -1)):
        f = lambda p: V((p[0] * sg, p[1], p[2]))
        B["Clavicle." + s] = (B["Clavicle." + s][0], f(off(A, -.010, 0, .004)), "Chest")
        B["UpperArm." + s] = (f(A), f(E), "Clavicle." + s); B["Forearm." + s] = (f(E), f(W), "UpperArm." + s)
    return B


body_mesh.uses, hand_mesh.uses, head_mesh.uses, dummy.uses = [torso, arm], [hand, arm, hand_frame], [head], [torso, arm, legs]
