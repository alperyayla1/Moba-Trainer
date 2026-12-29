"""Hand-painted look: every material has a shadow, base and light colour, chosen by folds, occlusion, height and brush noise,
plus drawn details (seams, stitches, hazard stripes, netting, knit, hair strands). The same nodes feed the preview and the bake."""
import numpy as np
import bpy
from hero_lib import rgb


class G:
    """Tiny helper to write node maths as calls."""
    def __init__(self, nt): self.nt = nt
    def new(self, t, **kw):
        n = self.nt.nodes.new("ShaderNode" + t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def link(self, a, sock):
        if isinstance(a, (int, float)): sock.default_value = a
        else: self.nt.links.new(a, sock)
    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.new("Math", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is not None: self.link(x, n.inputs[i])
        return n.outputs[0]
    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def step(self, a, edge, soft=.0008):                                              # 0 below the edge, 1 above
        n = self.new("MapRange", clamp=True); self.link(a, n.inputs[0]); n.inputs[1].default_value = edge - soft; n.inputs[2].default_value = edge + soft
        return n.outputs[0]
    def mix(self, f, a, b):
        n = self.new("Mix", data_type="RGBA"); self.link(f, n.inputs[0])
        for x, s in ((a, n.inputs[6]), (b, n.inputs[7])):
            if isinstance(x, tuple): s.default_value = x
            else: self.nt.links.new(x, s)
        return n.outputs[2]
    def ramp(self, f, stops):
        n = self.new("ValToRGB"); e = n.color_ramp.elements
        for i, (p, c) in enumerate(stops):
            q = e[i] if i < 2 else e.new(p)
            q.position = p; q.color = c
        self.link(f, n.inputs[0]); return n.outputs[0]


def color(nt, s):
    """Builds the colour of one material; s = spec dict. Returns the output socket."""
    g = G(nt)
    pat = g.new("Attribute", attribute_name="pat"); sp = g.new("SeparateXYZ"); nt.links.new(pat.outputs["Vector"], sp.inputs[0]); u, v = sp.outputs[0], sp.outputs[1]
    cav = g.new("Attribute", attribute_name="cav").outputs["Fac"]
    geo = g.new("NewGeometry"); nz = g.new("SeparateXYZ"); nt.links.new(geo.outputs["Normal"], nz.inputs[0])
    obj = g.new("TexCoord").outputs["Object"]; pos = g.new("SeparateXYZ"); nt.links.new(obj, pos.inputs[0])
    ao = g.new("AmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = .11
    def noise(scale, detail=3, stretch=None):
        n = g.new("TexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        if stretch: q = g.new("Mapping"); q.inputs["Scale"].default_value = stretch; nt.links.new(obj, q.inputs[0]); nt.links.new(q.outputs[0], n.inputs["Vector"])
        else: nt.links.new(obj, n.inputs["Vector"])
        return g.sub(n.outputs["Fac"], .5)
    L = g.add(.50, g.mul(nz.outputs[2], s.get("sky", .17)))
    L = g.add(L, g.mul(cav, s.get("fold", .30)))
    L = g.add(L, g.mul(g.sub(ao.outputs["AO"], .82), s.get("ao", .62)))
    L = g.add(L, g.mul(g.sub(pos.outputs[2], 1.05), s.get("height", .12)))
    L = g.add(L, g.mul(noise(9, 2), s.get("brush", .34)))
    L = g.add(L, g.mul(noise(60, 4), s.get("grain", .14)))
    kind = s.get("kind")
    if kind == "knit":
        rib = g.m("SINE", g.mul(u, s["ribs"] * 6.2832)); L = g.add(L, g.mul(rib, s.get("ribk", .16))); L = g.add(L, g.mul(g.m("SINE", g.mul(v, 900)), s.get("row", .06)))
    if kind == "weave":
        L = g.add(L, g.mul(g.mul(g.m("SINE", g.mul(g.add(pos.outputs[0], pos.outputs[2]), 620)), g.m("SINE", g.mul(g.sub(pos.outputs[2], pos.outputs[0]), 620))), .10))
    if kind == "hair":                                                                # u across, v root to tip
        st = g.new("TexNoise"); st.inputs["Scale"].default_value = 1; c = g.new("CombineXYZ"); g.link(g.mul(u, 46), c.inputs[0]); g.link(g.mul(v, 1.6), c.inputs[1])
        ob = g.new("Mapping"); nt.links.new(c.outputs[0], ob.inputs[0]); nt.links.new(ob.outputs[0], st.inputs["Vector"])
        L = g.add(L, g.mul(g.sub(st.outputs["Fac"], .5), .95))
        L = g.add(L, g.mul(g.sub(.30, g.m("ABSOLUTE", g.sub(v, .42))), .55))
        L = g.sub(L, g.mul(g.m("MAXIMUM", g.sub(.22, v), 0), 1.6))
    def shade(base, dark, light): return g.ramp(L, [(0.10, rgb(dark)), (1.0, rgb(light)), (.50, rgb(base)), (.80, rgb(light, .82) if False else rgb(light))])
    col = shade(s["hex"], s["dark"], s["light"])
    if "alt" in s:
        alt = shade(*s["alt"])
        if kind == "seam":                                                            # u = signed distance to the seam, v = length along it
            col = g.mix(g.step(u, 0), col, alt)
            line = g.sub(1, g.step(g.m("ABSOLUTE", u), .0022, .0012)); col = g.mix(g.mul(line, .75), col, rgb(s["dark"], .45))
            dash = g.mul(g.sub(1, g.step(g.m("ABSOLUTE", g.sub(g.m("ABSOLUTE", u), .0075)), .0010, .0006)), g.step(g.m("FRACT", g.mul(v, 90)), .35, .05))
            col = g.mix(g.mul(dash, .55), col, rgb(s["light"], 1.15))
        elif kind == "hazard":
            q = g.m("FRACT", g.add(g.mul(v, 1 / s["pitch"]), g.mul(u, .75)))
            col = g.mix(g.mul(g.step(q, .06, .02), g.sub(1, g.step(q, .50, .02))), col, alt)
            edge = g.step(g.m("ABSOLUTE", g.sub(u, .5)), .42, .012); col = g.mix(edge, col, rgb(s["dark"], .8))
        elif kind == "net":
            a = lambda q: g.sub(1, g.step(g.m("ABSOLUTE", g.sub(g.m("FRACT", q), .5)), .13, .03))
            col = g.mix(g.m("MAXIMUM", a(g.mul(g.add(u, v), 1 / s["pitch"])), a(g.mul(g.sub(u, v), 1 / s["pitch"]))), col, alt)
        elif kind in ("grad", "hair"):
            col = g.mix(g.step(v, s.get("mid", .7), s.get("soft", .3)), col, alt)
    if kind == "stone":                                                               # polished stone with fine lines cut along the plate, parallel to its edges
        c = g.m("COSINE", g.mul(u, 6.2832))
        for at in s["lines"]: col = g.mix(g.mul(g.sub(1, g.step(g.m("ABSOLUTE", g.sub(c, at)), s.get("linew", .045), .03)), s.get("linek", .55)), col, rgb(s["dark"], .9))
    if s.get("wear"):                                                                 # rubbed ridges and edges
        col = g.mix(g.mul(g.step(g.add(cav, g.mul(noise(34, 3), 1.3)), .62, .30), s["wear"]), col, rgb(s["light"], 1.12))
    if kind == "face":                                                                # u, v = across and up from the middle of the head (v: 0 = 1.80)
        ax = g.m("ABSOLUTE", u); sq = lambda q: g.mul(q, q)
        oval = lambda cx, cz, rx, rz, x=ax: g.m("SQRT", g.add(sq(g.mul(g.sub(x, cx), 1 / rx)), sq(g.mul(g.sub(v, cz), 1 / rz))))
        soft = lambda d, a, b: g.sub(1, g.step(d, (a + b) / 2, (b - a) / 2))
        sh = s.get("shade"); m = s.get("mouth", -.0865)
        if s.get("cheek"): col = g.mix(g.mul(soft(oval(.046, -.040, .026, .018), .2, 1.2), s.get("cheekk", .35)), col, rgb(s["cheek"]))
        if sh: col = g.mix(g.mul(soft(oval(.0370, -.0090, .0300, .0190), .45, 1.05), s.get("shadek", .6)), col, rgb(sh))
        if s.get("lips"):
            lw = s.get("lipw", .0165); up = soft(oval(.0050 * lw / .0165, m + .0040, lw, .0052), .80, 1.0); lo = soft(oval(0, m - .0058, lw, .0068, u), .82, 1.0)
            col = g.mix(g.mul(g.m("MAXIMUM", up, lo), s.get("lipk", .85)), col, g.mix(g.step(v, m - .001, .004), shade(s["lips"], s["lipd"], s["lipl"]), rgb(s["lipd"], 1.6)))
            col = g.mix(g.mul(soft(oval(0, m - .0002, lw * 1.24, .0011, u), .5, 1.0), .85), col, rgb(s["lipd"], .55))
        for mx, mz, mr in s.get("moles", ()): col = g.mix(soft(oval(mx, mz, mr, mr, u), .7, 1.0), col, rgb(s["lipd"], .4))
    if s.get("low"):                                                                  # colour drifts towards the feet
        f = g.new("MapRange", clamp=True); nt.links.new(pos.outputs[2], f.inputs[0]); f.inputs[1].default_value = s.get("low_at", (.95, .15))[0]; f.inputs[2].default_value = s.get("low_at", (.95, .15))[1]
        n = g.new("Mix", data_type="RGBA", blend_type="MULTIPLY"); g.link(g.mul(f.outputs[0], .85), n.inputs[0]); nt.links.new(col, n.inputs[6]); n.inputs[7].default_value = rgb(s["low"]); col = n.outputs[2]
    if s.get("flush"):                                                                # warmer nose, ears, knuckles, elbows
        w = g.m("MAXIMUM", g.mul(noise(14, 1), 1.1), 0); col = g.mix(g.mul(w, .7), col, rgb(s["flush"]))
    return col


def bump(nt, s):
    """Fine relief that is too small for the mesh (stitches, seams, weave, creases, grain) as a normal; None = smooth."""
    b = s.get("bump")
    if not b: return None
    g = G(nt); pat = g.new("Attribute", attribute_name="pat"); sp = g.new("SeparateXYZ"); nt.links.new(pat.outputs["Vector"], sp.inputs[0]); u, v = sp.outputs[0], sp.outputs[1]
    obj = g.new("TexCoord").outputs["Object"]; H = None
    def noise(scale, detail=2, warp=0.0, rough_=.5):
        n = g.new("TexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough_; n.inputs["Distortion"].default_value = warp; nt.links.new(obj, n.inputs["Vector"]); return n.outputs["Fac"]
    def plus(q):
        nonlocal H
        H = q if H is None else g.add(H, q)
    if b.get("crease"):                                                               # sharp little folds: ridges of a warped noise (heights in units)
        plus(g.mul(g.m("ABSOLUTE", g.sub(noise(b.get("size", 17), 2, 1.2), .5)), -.0125 * b["crease"])); plus(g.mul(g.m("ABSOLUTE", g.sub(noise(b.get("size", 17) * 2.3, 2, .8), .5)), -.0045 * b["crease"]))
    if b.get("grain"): plus(g.mul(noise(230, 2), .0009 * b["grain"]))
    if b.get("brush"): plus(g.mul(noise(70, 3, .4), .0016 * b["brush"]))
    if s.get("kind") == "knit": plus(g.mul(g.m("SINE", g.mul(u, s["ribs"] * 6.2832)), .0011 * b.get("rib", 1)))
    if s.get("kind") == "seam" and b.get("seam", 1):
        a = g.m("ABSOLUTE", u); plus(g.mul(g.step(a, .0016, .0016), .0016)); plus(g.mul(g.sub(1, g.step(a, .0135, .0035)), .0012))       # groove between two raised seam allowances
        plus(g.mul(g.mul(g.sub(1, g.step(g.m("ABSOLUTE", g.sub(a, .0075)), .0013, .0008)), g.step(g.m("FRACT", g.mul(v, 90)), .35, .08)), .0009))
        plus(g.mul(g.mul(g.sub(1, g.step(a, .020, .014)), g.m("SINE", g.mul(v, 210))), .0005))                                            # puckered along the thread
    if H is None: return None
    n = g.new("Bump"); n.inputs["Strength"].default_value = b.get("k", 1.0); n.inputs["Distance"].default_value = 1.0; nt.links.new(H, n.inputs["Height"])
    return n.outputs["Normal"]


def material(name, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True   # like the game, so flipped faces show up here
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgb(s["hex"]); p.inputs["Roughness"].default_value = s.get("rough", .7); p.inputs["Metallic"].default_value = s.get("metal", 0); p.inputs["Emission Strength"].default_value = s.get("glow", 0)
    m.node_tree.links.new(color(m.node_tree, s), p.inputs["Base Color"])
    if s.get("glow"): p.inputs["Emission Color"].default_value = rgb(s["hex"])
    if s.get("lift"): p.inputs["Emission Color"].default_value = rgb(s["hex"]); p.inputs["Emission Strength"].default_value = s["lift"]      # stays readable in the shade
    n = bump(m.node_tree, s)
    if n is not None: m.node_tree.links.new(n, p.inputs["Normal"])
    return m


def palette(spec):
    """name: spec -> same dictionary shape as hero_lib.materials, with the painter attached."""
    out = {}
    for n, s in spec.items():
        out[n] = dict(mat=material(n, s), hex=s["hex"], rough=s.get("rough", .7), metal=s.get("metal", 0), glow=s.get("glow", 0), paint=s)
        out[n]["mat"]["painted"] = 1
    return out


def cavity(ob):
    """Folds and ridges of the finished mesh as a point attribute: + ridge, - valley (fine and broad together)."""
    me = ob.data; n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    no = np.empty(n * 3); me.vertex_normals.foreach_get("vector", no); no = no.reshape(-1, 3)
    deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]
    def avg(x):
        o = np.zeros_like(x)
        for k in range(x.shape[1]): o[:, k] = np.bincount(e[:, 0], x[e[:, 1], k], n) + np.bincount(e[:, 1], x[e[:, 0], k], n)
        return o / deg
    q, out = co, 0
    for i in range(1, 15):
        q = q * .4 + avg(q) * .6
        if i in (2, 14): out = out - ((q - co) * no).sum(1) / (.0011 if i == 2 else .0034)
    out = np.tanh(out * .8)[:, None]
    out = (out * .5 + avg(out) * .5)[:, 0]
    a = me.attributes.new("cav", "FLOAT", "POINT"); a.data.foreach_set("value", out.astype(np.float32))


def derive(hx, rough=.6, metal=0, glow=0, **k):
    """Shadow (towards violet) and light for a plain colour."""
    import colorsys
    c = [int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    q = lambda t, a: "".join("%02X" % int(255 * min(1, max(0, x + (y - x) * a))) for x, y in zip(c, t))
    d = colorsys.rgb_to_hsv(*c); dk = colorsys.hsv_to_rgb(d[0], min(1, d[1] * 1.15), d[2] * .34)
    dark = "".join("%02X" % int(255 * min(1, x * .7 + y * .3)) for x, y in zip(dk, (.12, .08, .26)))
    return dict(hex=hx, dark=dark, light=q((1, 1, 1), .48), rough=rough, metal=metal, glow=glow, **k)
