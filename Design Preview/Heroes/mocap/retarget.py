"""Puts a recorded walk (JSON from convert.py) on a hero: legs, hips and the rhythm of the upper body come from the recording,
posture and the way the weapons are carried are our own. The feet are rebuilt from heel to toe, so they never slide or sink in."""
import json, math
import numpy as np

EVEN = np.array([-1, 1, 1.0]); TURN = np.array([1, -1, -1.0])                            # left and right swapped: positions / angles


class Walk:
    def __init__(self, path, B, stride=1.0, heel=.112, ball=-.150, tip=-.232, spring=.022, pitch=(24, 58), width=.052, side=.35, out=6):
        """stride: length of the steps against the recording."""
        d = json.load(open(path)); c = {k: np.array(v) for k, v in d["curves"].items()}; n = self.n = d["frames"]; half = n // 2
        # both steps alike: every curve is averaged with its mirror image half a loop later (recordings limp a little, a loop would show it)
        flip = lambda a, k: np.roll(a, -half, 0) * k; self.c = {}
        for k, v in c.items():
            if k[-2:] in (".L", ".R"): self.c[k] = (v + flip(c[k[:-1] + ("R" if k[-1] == "L" else "L")], EVEN)) / 2
            else: self.c[k] = (v + flip(v, TURN if k in ("pelvis", "chest", "head") else EVEN)) / 2
        c = self.c; J = lambda b, i=0: np.array(B[b][i], float); hip, knee, ank = J("Thigh.L"), J("Shin.L"), J("Shin.L", 1)
        self.leg = leg = np.linalg.norm(knee - hip) + np.linalg.norm(ank - knee); self.step = d["distance"] * leg * stride   # ground covered by one loop
        sole = np.array([(heel, -ank[2]), (ball, -ank[2]), (tip, spring - ank[2])])      # (y, z) seen from the ankle
        mid = c["hips"][:, 1].mean(); g = self.step / n; self.foot, self.ground, self.known, self.info = {}, {}, {}, ""
        for s, sg in (("L", 1), ("R", -1)):
            a, t = c["ankle." + s], c["toe." + s]; v = t - a; ang = np.degrees(np.arctan2(-v[:, 2], np.hypot(v[:, 0], v[:, 1])))
            low = np.argsort(a[:, 2] + t[:, 2])[:5]; th = ang - np.median(ang[low])
            th = np.where(th < 0, th * min(1, pitch[0] / -th.min()), th * min(1, pitch[1] / th.max())); r = np.radians(th)
            y, z, x = (a[:, 1] - mid) * leg * stride, a[:, 2] * leg, sg * width + (a[:, 0] - a[:, 0].mean()) * leg * side
            P = np.stack([np.outer(np.cos(r), sole[:, 0]) - np.outer(np.sin(r), sole[:, 1]), np.outer(np.sin(r), sole[:, 0]) + np.outer(np.cos(r), sole[:, 1])], -1)    # heel, ball and tip around the ankle
            up = -P[..., 1].min(1); first = (int(y.argmin()) + 1) % n; size = (int(y.argmax()) - first) % n; seq = [(first + k) % n for k in range(size)]
            Y, Z, on, spot = y.copy(), z.copy(), None, 0
            for k, i in enumerate(seq):                                                  # rolls over heel, ball, tip: whatever is lowest rests on the moving floor
                q = int(P[i, :, 1].argmin()); j = seq[k - 1]
                if on is None: spot = y[i] + P[i, q, 0]
                else: spot += g + P[j, q, 0] - P[j, on, 0]
                on = q; Y[i], Z[i] = spot - P[i, q, 0], up[i]
            Y[seq] += np.mean(y[seq] - Y[seq]); air = [(first + size + k) % n for k in range(n - size)]; e, b = seq[-1], seq[0]
            for k, i in enumerate(air):                                                  # in the air: the recording, bent softly to where the foot left and where it lands
                t_ = (k + 1) / (len(air) + 1); w = t_ * t_ * (3 - 2 * t_); bend = lambda new, old: old[i] + (new[e] - old[e]) * (1 - w) + (new[b] - old[b]) * w
                Y[i], Z[i] = bend(Y, y), max(bend(Z, z), up[i] + .014 * math.sin(math.pi * t_))
            self.ground[s] = np.array(seq); self.foot[s] = np.stack([x, Y, Z], 1), np.stack([th, 0 * th, np.full(n, sg * out)], 1)
            self.info += "%s lands %d, %d of %d frames on the ground; " % (s, first, size, n)
        h = c["hips"]; self.hips = np.stack([h[:, 0] - h[:, 0].mean(), h[:, 1] - mid, h[:, 2] - h[:, 2].mean()], 1) * leg; self.joint = hip; self.speed = self.step / (n / 30); self.hipy = hip[1]

    def wave(self, name, f, lag=0.0):
        """How far a curve is from its average at a frame, lag frames later."""
        a = self.c[name]; f = (f - lag) % self.n; i = int(f); t = f - i; return (a[i] * (1 - t) + a[(i + 1) % self.n] * t) - a.mean(0)

    def tall(self, ahead, bounce, reach):
        """Height of the hip joints for every frame: as tall as the legs on the ground allow, a part of the natural rise over the standing leg."""
        n = self.n; a = np.full(n, 9.0)
        for s in "LR":
            F, on = self.foot[s][0], self.ground[s]; a[on] = np.minimum(a[on], np.sqrt((reach * self.leg) ** 2 - (F[on, 1] - self.hips[on, 1] + ahead) ** 2) + F[on, 2])
        q = a.copy()
        for _ in range(2): q = (np.roll(q, 1) + 2 * q + np.roll(q, -1)) / 4
        q = q.mean() + (q - q.mean()) * bounce; return q - max(0.0, (q - a).max())

    def legs(self, f, fit, low=0.0, bounce=.6, sway=1.0, ahead=0.0, reach=.985):
        """Hips and feet of a pose. fit = the Fitted animator class (its own scaling is taken out again); low: how much deeper the body walks; bounce: how much of the rise over the standing leg is left; ahead: hips in front of the feet; reach: how straight the longest leg gets."""
        i = int(f) % self.n; h = self.hips; p = {}
        if (ahead, bounce, reach) not in self.known: self.known[ahead, bounce, reach] = self.tall(ahead, bounce, reach)
        up = self.known[ahead, bounce, reach][i] - self.joint[2] - low
        p["hips"] = (h[i, 0] * sway, h[i, 1] - ahead, up / fit.leg)
        for s in "LR":
            (x, y, z), r = self.foot[s][0][i], self.foot[s][1][i]; y += self.hipy
            p["foot." + s] = (x, (y - fit.back) / fit.leg, z - fit.ankle); p["foot_r." + s] = tuple(r); k = self.c["knee." + s][i]; p["knee." + s] = ((.10 if s == "L" else -.10) + .4 * k[0], k[1], min(k[2], .3))
        return p


class Rest:
    """Somebody standing: only how far hips, chest and head move away from their average."""
    def __init__(self, path, leg):
        d = json.load(open(path)); self.n = d["frames"]; self.a = [np.array(d["curves"][k]) for k in ("hips", "pelvis", "chest", "head")]; self.a = [a - a.mean(0) for a in self.a]; self.a[0] *= leg

    def at(self, f, side=1):
        f = f % self.n; i = int(f); t = f - i; q = [a[i] * (1 - t) + a[(i + 1) % self.n] * t for a in self.a]
        return q if side > 0 else [q[0] * EVEN] + [x * TURN for x in q[1:]]
