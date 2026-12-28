"""Texture layout for a finished hero: garments are cut along seams and flattened, straps and tubes become strips, hair clumps share narrow
columns and small metal parts get little tiles, so almost all of the texture goes to what is seen."""
import math
import bpy
import numpy as np

SMALL = .055                                                                          # parts below this size are projected onto a tile


def charts(co, faces, cen, nor, mat):
    """Which piece of cloth a face belongs to (front / back, left / right ...); pieces are separated by seams."""
    x, y, z = cen[:, 0], cen[:, 1], cen[:, 2]; side = (x > 0).astype(int)
    if mat in ("pants", "pocket"): c = side * 2 + (y > np.interp(z, [.1, .36, .54, .98], [.016, .004, -.012, .010]))
    elif mat in ("jacket", "lining"):
        a, b, w = np.array((.202, .010, 1.488)), np.array((.372, .015, 1.255)), np.array((.530, -.015, 1.045)); p = np.stack([np.abs(x), y, z], 1); d = (w - b) / np.linalg.norm(w - b)
        t = np.clip((p - b) @ d, 0, 9)[:, None]; low = p[:, 1] > (b + d * t)[:, 1]
        c = np.where(np.abs(x) > .236 + .10 * (z - 1.2), 4 + side * 2 + low, np.where(y > .04, 0, 1 + side))
    elif mat in ("tank",): c = (y > .012).astype(int)
    elif mat in ("skin",): c = side * 2 + (y > .010)
    elif mat in ("skinf",): c = np.where(np.abs(x) > .0915, 2 + side, (y > .020).astype(int))
    elif mat in ("glove",): c = side * 2 + (nor[:, 1] > 0)
    elif mat in ("boot",): c = side * 2 + (np.abs(x) > .129)
    else:
        k = np.abs(nor).argmax(1); c = k * 2 + (np.take_along_axis(nor, k[:, None], 1)[:, 0] > 0)
    return c


def shelf(rects, width, gap):
    """Packs rectangles (w, h) into rows; returns positions and the used height."""
    order = sorted(range(len(rects)), key=lambda i: -rects[i][1]); pos = [None] * len(rects); x = y = row = 0
    for i in order:
        w, h = rects[i]
        if x + w + gap > width: x, y, row = 0, y + row + gap, 0
        pos[i] = (x + gap / 2, y + gap / 2); x += w + gap; row = max(row, h)
    return pos, y + row + gap


def layout(ob, parts, size=2048, dens=760, weight={}):
    """parts: [(material, vertex count, hint)] in mesh order. hint: ("tube", sides), ("sheet", columns), ("hair", clump) or None."""
    me = ob.data; nl = len(me.loops); lv = np.empty(nl, int); me.loops.foreach_get("vertex_index", lv); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    np_ = len(me.polygons); ls, lt = np.empty(np_, int), np.empty(np_, int); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt)
    nor, cen = np.empty(np_ * 3), np.empty(np_ * 3); me.polygons.foreach_get("normal", nor); me.polygons.foreach_get("center", cen); nor, cen = nor.reshape(-1, 3), cen.reshape(-1, 3)
    start = np.concatenate([[0], np.cumsum([p[1] for p in parts])]); fp = np.searchsorted(start, lv[ls], "right") - 1; lf = np.repeat(np.arange(np_), lt); lp = fp[lf]
    order = np.argsort(lp, kind="stable"); cut = np.searchsorted(lp[order], np.arange(len(parts) + 1)); uv = np.zeros((nl, 2)); done = np.zeros(np_, bool)
    rects, jobs, hair = [], [], {}
    for i, (mat, n, hint) in enumerate(parts):
        L = order[cut[i]:cut[i + 1]]
        if not len(L): continue
        P = co[start[i]:start[i + 1]]; v = lv[L] - start[i]; ext = P.max(0) - P.min(0); w = weight.get(mat, 1.0); kind = hint[0] if hint else None
        if kind == "hair":                                                            # all strands of a clump lie on top of each other
            m = n // 3; q = np.stack([(v % 3) / 2, (v // 3) / (m - 1)], 1); hair.setdefault(hint[1], []).append((L, q)); continue
        if kind in ("tube", "sheet"):
            c = hint[1]; r = (n // c) if kind == "tube" else n // 2 // c; b = v >= r * c; vv = np.where(b & (kind == "sheet"), v - r * c, np.minimum(v, r * c - 1)); k, j = (vv % c).astype(float), vv // c
            G = P[:r * c].reshape(r, c, 3); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G.mean(1) if kind == "tube" else G[:, c // 2], axis=0), axis=1))])
            R = G[r // 2]; wd = np.linalg.norm(np.diff(np.vstack([R, R[:1]]) if kind == "tube" else R, axis=0), axis=1).sum(); ln = max(run[-1], 1e-4)
            if kind == "tube":
                f = lf[L]; hi = np.zeros(np_, bool); lo = np.zeros(np_, bool); hi[f[k >= c - 1.5]] = 1; lo[f[k < .5]] = 1; k = np.where((k < .5) & hi[f] & lo[f] & (c > 3), c, k); q = np.stack([k / c, run[j] / ln], 1); groups = [(np.ones(len(L), bool), 1.0)]
            else:
                f = lf[L]; bf = np.ones(np_, bool); bf[f[~b]] = False; low = bf[f]; q = np.stack([k / max(c - 1, 1), run[j] / ln], 1); groups = [(~low, 1.0), (low, .4)]
            for g, s in groups:
                a, h = max(3, wd * dens * w * s), max(3, ln * dens * w * s); a, h = min(a, size - 8), min(h, size - 8); t = q[g]
                if h > a: a, h, t = h, a, t[:, ::-1]                                   # long side lies flat
                rects.append((a, h)); jobs.append((L[g], t))
            continue
        nf = cut[i + 1] - cut[i]
        if ext.max() < SMALL or nf < 700:
            A = np.argsort(-ext)[:2]; t = (P[v][:, A] - P.min(0)[A]) / max(ext.max(), 1e-6); s = float(np.clip(ext.max() * dens * w * (.75 if ext.max() < SMALL else .6), 6, 190)); h = max(4, s * ext[A[1]] / max(ext[A[0]], 1e-6)); t = t * [1, ext[A[0]] / max(ext[A[1]], 1e-6)]
            rects.append((s, h)); jobs.append((L, np.clip(t, 0, 1))); continue
        done[np.unique(lf[L])] = True
    for c in hair.values(): rects.append((8, 120)); jobs.append((np.concatenate([a for a, b in c]), np.concatenate([b for a, b in c])))
    pos, used = shelf(rects, size, 4); frac = used / size
    for (L, t), (x, y), (w, h) in zip(jobs, pos, rects): uv[L] = (np.array([x, y]) + .5 + t * [w - 1, h - 1]) / size
    # ---- garments: seams between the charts, flattening, equal scale, packing into the rest
    names = [m.name for m in me.materials]; mi = np.empty(np_, int); me.polygons.foreach_get("material_index", mi); lab = np.full(np_, -1); idx = np.nonzero(done)[0]; ne = len(me.edges)
    le = np.empty(nl, int); me.loops.foreach_get("edge_index", le); o = np.argsort(le, kind="stable"); es, fs = le[o], lf[o]; same = np.nonzero(es[1:] == es[:-1])[0]; ea, fa, fb = es[same], fs[same], fs[same + 1]; ok = done[fa] & done[fb]; ea, fa, fb = ea[ok], fa[ok], fb[ok]
    sn = nor.copy()
    for _ in range(6): a = sn.copy(); np.add.at(a, fa, sn[fb]); np.add.at(a, fb, sn[fa]); sn = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    for p in np.unique(fp[idx]):
        f = idx[fp[idx] == p]; lab[f] = p * 64 + charts(co, f, cen[f], sn[f], names[mi[f[0]]])
    for _ in range(14):                                                               # smooth the borders between the pieces
        for a, b in ((fa, fb), (fb, fa)): pass
        cnt = np.zeros(np_); A2 = np.concatenate([fa, fb]); B2 = np.concatenate([fb, fa]); diff = lab[A2] != lab[B2]; np.add.at(cnt, A2, diff); deg = np.bincount(A2, minlength=np_); flip = np.nonzero((cnt * 2 > deg) & (deg > 0))[0]
        if not len(flip): break
        to = lab.copy(); d = np.nonzero(diff)[0]; to[A2[d]] = lab[B2[d]]; pick = np.zeros(np_, bool); pick[flip] = True; lab = np.where(pick, to, lab)
    def comps():
        par = np.arange(np_); e = lab[fa] == lab[fb]; a, b = fa[e], fb[e]
        while True:
            m = np.minimum(par[a], par[b]); q = par.copy(); np.minimum.at(q, a, m); np.minimum.at(q, b, m); q = q[q]
            if (q == par).all(): return par
            par = q
    for _ in range(4):                                                                # tiny islands join their neighbour
        k = comps(); sizes = np.bincount(k, minlength=np_); d = lab[fa] != lab[fb]; small = sizes[k] < 160
        A2, B2 = np.concatenate([fa[d], fb[d]]), np.concatenate([fb[d], fa[d]]); s = small[A2] & (sizes[k[B2]] > sizes[k[A2]])
        if not s.any(): break
        to = {}; [to.__setitem__(r, l) for r, l in zip(k[A2[s]], lab[B2[s]])]; hit = np.isin(k, list(to)); lab[hit] = [to[r] for r in k[hit]]
    seam = np.zeros(ne, bool); seam[ea[lab[fa] != lab[fb]]] = True; me.edges.foreach_set("use_seam", seam)
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    me.uv_layers.active.data.foreach_set("uv", uv.astype(np.float32).ravel()); me.polygons.foreach_set("select", done); me.update()
    for q in bpy.data.objects: q.select_set(q == ob)
    bpy.context.view_layer.objects.active = ob; ts = bpy.context.scene.tool_settings; ts.use_uv_select_sync = True; ts.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(nl * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", q); q = q.reshape(-1, 2).astype(float); k = comps(); ck = k[lf]; sel = done[lf]; ids = np.unique(k[idx]); area = np.empty(np_); me.polygons.foreach_get("area", area)
    x2, y2 = np.roll(q[:, 0], -1), np.roll(q[:, 1], -1); end = ls + lt - 1; x2[end], y2[end] = q[ls, 0], q[ls, 1]; ua = np.abs(np.add.reduceat(q[:, 0] * y2 - x2 * q[:, 1], ls)) / 2
    A3, AU = np.bincount(k, area, np_), np.bincount(k, ua, np_); rot = np.zeros((np_, 2, 2)); boxes = []
    for i in ids:                                                                     # true size times the weight of the material, narrowest box
        L = np.nonzero((ck == i) & sel)[0]; p = q[L]; s = math.sqrt(A3[i] / max(AU[i], 1e-12)) * weight.get(names[mi[i]], 1.0) * (.35 if names[mi[i]] == "skinf" and cen[L.size and lf[L[0]]][1] > .020 else 1); best = None
        for t in np.radians(np.arange(0, 90, 5)): R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]); r = p @ R.T; e = r.max(0) - r.min(0); best = min(best or (9e9,), (e[0] * e[1], t, 0))
        R = np.array([[math.cos(best[1]), -math.sin(best[1])], [math.sin(best[1]), math.cos(best[1])]]); r = (p @ R.T); r = (r - r.min(0)) * s
        if r[:, 1].max() > r[:, 0].max(): r = np.stack([r[:, 1], r[:, 0].max() - r[:, 0]], 1)
        q[L] = r; boxes.append((i, L, r.max(0)))
    lo, hi = 50.0, 4000.0                                                              # largest density that still fits
    for _ in range(22):
        d = (lo + hi) / 2; ok = max(b[2][0] for b in boxes) * d + 6 < size and shelf([tuple(b[2] * d) for b in boxes], size, 6)[1] <= size * (1 - frac); lo, hi = (d, hi) if ok else (lo, d)
    pos, h = shelf([tuple(b[2] * lo) for b in boxes], size, 6)
    for (i, L, e), (x, y) in zip(boxes, pos): uv[L] = (q[L] * lo + [x, y + used]) / size
    me.uv_layers.active.data.foreach_set("uv", uv.astype(np.float32).ravel()); me.update()
    print("UV strips %.0f%%, %d charts at %d px per unit, filled %.0f%%" % (frac * 100, len(boxes), lo, 100 * (used + h) / size))
