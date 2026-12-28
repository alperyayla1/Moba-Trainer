"""The Armorer's scarf: two loose turns with broad folds, low enough to leave the face free."""
from wayfarer_shape import *


@memo
def scarf():
    g = Vol((-.20, -.21, 1.52), (.20, .20, 1.80), .0058)
    a = np.arctan2(g.X, -g.Y)                                                         # 0 = front
    d = loop(g, (.004, -.006, 1.622), .096, .098, (.12, .30), .036, 1, .4, 3)
    d = smin(d, loop(g, (-.002, -.002, 1.676), .082, .088, (-.20, .22), .029, 1, 1.7, 8), .007)
    n = noise(g.X, g.Y, g.Z, 15, 11, 2); ph = (g.Z + .030 * np.cos(a) + .016 * np.sin(a * 2 + 1)) * 185 + 1.7 * n
    d = d + .0075 * (1 - np.abs(np.sin(ph * .5)) ** .75) * (.45 + .55 * ramp(noise(g.X, g.Y, g.Z, 19, 5, 1), -.6, .5)) - .003 + .0022 * n
    return tidy(*g.mesh(np.maximum(d, -(np.sqrt((g.X / .058) ** 2 + ((g.Y - .010) / .064) ** 2) - 1) * .060), None, 1), 6000)


scarf.uses = [loop]
