"""Draws the shapes of the settings screen (white, tinted in code): brush strip, stained paper panel, tick, dash, ring, magnifier.
Run:  python settings_ui.py <folder for the PNGs>          (needs numpy, scipy, Pillow)"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as blur, gaussian_filter1d as blur1

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = np.random.default_rng(11)
def noise(shape, *sizes):
    n = sum(w * (lambda q: (q - q.mean()) / q.std())(blur(rng.standard_normal(shape), s, mode="wrap")) for s, w in sizes); return n / n.std()
def wobble(n, size, amount): q = blur1(rng.standard_normal(n), size, mode="wrap"); return q / q.std() * amount
def save(name, light, alpha):
    a = np.clip(alpha, 0, 1); l = np.clip(np.broadcast_to(light, a.shape), 0, 1)
    Image.fromarray((np.dstack([l, l, l, a]) * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)

def strip(w=640, h=104):
    """One dry stroke of a flat brush: straight above and below, torn at both ends."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    top = 9 + wobble(w, 40, 2.2) + wobble(w, 5, .8) + np.linspace(3, 0, w); low = h - 9 + wobble(w, 46, 2.2) + wobble(w, 5, .8) - np.linspace(0, 3, w)
    hairs = wobble(h, 1.3, 1.0); left = 12 + 5 * hairs + wobble(h, 14, 3); right = w - 16 - np.linspace(0, 12, h) + 7 * wobble(h, 1.3, 1.0) + wobble(h, 12, 4)
    e = lambda d, s=1.6: np.clip(d / s + .5, 0, 1); a = e(y - top) * e(low - y) * e(x - left[:, None]) * e(right[:, None] - x)
    streak = blur(rng.standard_normal((h, w)), (.8, 60)); streak /= streak.std(); dry = np.clip((x - w * .80) / (w * .20), 0, 1) ** 2 + np.clip((w * .05 - x) / (w * .05), 0, 1) ** 2
    a *= 1 - np.clip(dry * (streak - .75) * 1.1, 0, .85); save("torn_strip", .95 + .035 * streak + .02 * noise((h, w), (1.2, 1)), a)

def paper(w=1024, h=512):
    """A sheet of stained paper with slightly uneven edges, cut into nine by Unity (40 px borders)."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    top, low = 7 + wobble(w, 60, 1.6) + wobble(w, 6, .7), h - 7 + wobble(w, 60, 1.6) + wobble(w, 6, .7); left, right = 7 + wobble(h, 40, 1.4) + wobble(h, 5, .6), w - 7 + wobble(h, 40, 1.4) + wobble(h, 5, .6)
    e = lambda d: np.clip(d / 1.5 + .5, 0, 1); a = e(y - top) * e(low - y) * e(x - left[:, None]) * e(right[:, None] - x)
    n = noise((h, w), (70, 1.0), (24, .5), (7, .18)); stain = np.clip(noise((h, w), (34, 1.0), (10, .35)) - 1.15, 0, 1) * .10; rim = np.minimum.reduce([y - top, low - y, x - left[:, None], right[:, None] - x])
    save("torn_panel", .88 + .040 * n - stain + .012 * noise((h, w), (.8, 1)) + .07 * np.exp(-np.maximum(rim, 0) / 5), a)

def line(name, draw, size=64, up=8):
    im = Image.new("L", (size * up, size * up), 0); draw(ImageDraw.Draw(im), up); a = np.asarray(im.resize((size, size), Image.LANCZOS), float) / 255; save(name, 1.0, a)
def rounded(d, pts, w, k):
    pts = [(x * k, y * k) for x, y in pts]; d.line(pts, fill=255, width=int(w * k), joint="curve")
    for x, y in pts: d.ellipse([x - w * k / 2, y - w * k / 2, x + w * k / 2, y + w * k / 2], fill=255)
def tick(d, k): d.ellipse([2 * k, 2 * k, 62 * k, 62 * k], fill=255); q = Image; pts = [(19, 33), (28.5, 42.5), (46, 22.5)]; p = [(x * k, y * k) for x, y in pts]; d.line(p, fill=0, width=int(7.5 * k), joint="curve"); [d.ellipse([x - 3.75 * k, y - 3.75 * k, x + 3.75 * k, y + 3.75 * k], fill=0) for x, y in p]
def dash(d, k): d.ellipse([2 * k, 2 * k, 62 * k, 62 * k], fill=255); d.rounded_rectangle([18 * k, 28.5 * k, 46 * k, 35.5 * k], 3.5 * k, fill=0)
def ring(d, k): d.ellipse([2 * k, 2 * k, 62 * k, 62 * k], fill=255); d.ellipse([7.5 * k, 7.5 * k, 56.5 * k, 56.5 * k], fill=0)
def bold(d, k): d.ellipse([2 * k, 2 * k, 62 * k, 62 * k], fill=255); d.ellipse([15 * k, 15 * k, 49 * k, 49 * k], fill=0)
def lens(d, k): d.ellipse([8 * k, 8 * k, 42 * k, 42 * k], fill=255); d.ellipse([14 * k, 14 * k, 36 * k, 36 * k], fill=0); rounded(d, [(39, 39), (54, 54)], 7, k)

strip(); paper(); line("dot_on", tick); line("dot_off", ring); line("knob_off", dash); line("knob_ring", bold); line("lens", lens)
