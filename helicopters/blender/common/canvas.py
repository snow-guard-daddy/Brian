"""Paint PBR channels per texel. All sizes are metres on the aircraft, so detail is continuous across UV seams."""
import fnmatch
import math

import numpy as np

from common import lettering

RNG = np.random.default_rng(60)
VOL = RNG.random((64, 64, 64), np.float32)


def lin(hexa):
    c = np.array([int(hexa[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _value(p):
    i = np.floor(p).astype(np.int32)
    f = p - i
    f = f * f * (3 - 2 * f)
    i &= 63
    j = (i + 1) & 63
    v, flat = 0, VOL.ravel()
    for a in (0, 1):
        x, wx = (j, f)[0][:, 0] if a else i[:, 0], f[:, 0] if a else 1 - f[:, 0]
        for b in (0, 1):
            y, wy = j[:, 1] if b else i[:, 1], f[:, 1] if b else 1 - f[:, 1]
            for c in (0, 1):
                z, wz = j[:, 2] if c else i[:, 2], f[:, 2] if c else 1 - f[:, 2]
                v = v + flat[(x * 64 + y) * 64 + z] * wx * wy * wz
    return v


def fbm(p, scale, octaves=4, seed=0):
    """Fractal noise, roughly 0 to 1 centred on 0.5. scale is cycles per metre, one number or one per axis."""
    q = p * np.asarray(scale, np.float32) + np.float32(seed * 7.31)
    out, amp, tot = np.zeros(len(p), np.float32), 1.0, 0.0
    for _ in range(octaves):
        out += amp * _value(q)
        tot, amp, q = tot + amp, amp * .5, q * 2.03 + 11.7
    return np.clip((out / tot - .5) * 1.6 + .5, 0, 1).astype(np.float32)


# material: colour, metallic, roughness, how it wears
BASE = {
    "paint_olive": (lin("3e4136"), 0, .60, "paint"), "paint_green": (lin("3e4136"), 0, .60, "paint"), "metal_dark": (lin("2c2d2c"), 0, .50, "black"), "metal_bare": (lin("a5a29b"), 1, .36, "metal"),
    "rotor_blade": (lin("262725"), 0, .56, "blade"), "rubber": (lin("1c1c1b"), 0, .84, "rubber"), "exhaust_metal": (lin("48463d"), .35, .64, "exhaust"), "interior_dark": (lin("333536"), 0, .74, "none"),
    "crew": (lin("5f5d47"), 0, .90, "none"), "seal_black": (lin("161616"), 0, .66, "none"), "glass_cockpit": (lin("20262a"), 0, .06, "none"), "glass_cabin": (lin("1b2022"), 0, .06, "none"),
    "glass_sensor": (lin("0c1216"), 0, .05, "none"), "rotor_blur": (lin("202120"), 0, .6, "none"), "lens_red": (lin("b01208"), 0, .14, "lens"), "lens_green": (lin("1f9a4a"), 0, .14, "lens"), "lens_white": (lin("d8d8d0"), 0, .12, "lens")}
GLOW = {"lens_red": (1, .05, .02), "lens_green": (.10, 1, .28), "lens_white": (1, .96, .86)}
PRIMER, ALU, DUST, BLACK = lin("7c7f5e"), lin("b4b2ac"), lin("7d7364"), lin("141413")


class Canvas:
    def __init__(self, ac, g, ao):
        self.ac, self.g, self.P, self.N, self.n = ac, g, g["P"], g["N"], g["n"]
        self.count = len(self.P)
        self.ao = ao
        look = [BASE[m] for m in g["mats"]]
        self.col = np.array([l[0] for l in look], np.float32)[g["mat"]]
        self.metal = np.array([l[1] for l in look], np.float32)[g["mat"]]
        self.rough = np.array([l[2] for l in look], np.float32)[g["mat"]]
        self.kind = np.array([l[3] for l in look])
        self.emis = np.array([GLOW.get(m, (0, 0, 0)) for m in g["mats"]], np.float32)[g["mat"]]
        self.h, self.heat = np.zeros(self.count, np.float32), np.full(self.count, .5, np.float32)
        self.line, self.rivet = np.full(self.count, 9, np.float32), np.full(self.count, 9, np.float32)
        self.tone = np.zeros(self.count, np.float32)
        pre = ac.raw["part_prefix"]
        self.names = [n[len(pre):] for n in g["names"]]

    # ---- selection
    def at(self, *patterns, mat=None, where=None):
        ids = [i for i, n in enumerate(self.names) if any(fnmatch.fnmatch(n, p) for p in patterns)]
        if not ids:
            return np.empty(0, np.int64)
        m = np.isin(self.g["part"], ids)
        if mat:
            ms = [i for i, x in enumerate(self.g["mats"]) if any(fnmatch.fnmatch(x, p) for p in ([mat] if isinstance(mat, str) else mat))]
            m &= np.isin(self.g["mat"], ms)
        i = np.flatnonzero(m)
        if where is not None and len(i):
            i = i[where(self.P[i], self.N[i])]
        return i

    def of_kind(self, kind):
        return np.flatnonzero((self.kind == kind)[self.g["mat"]]) if (self.kind == kind).any() else np.empty(0, np.int64)

    # ---- colour
    def blend(self, i, colour, a, rough=None, metal=None):
        if not len(i):
            return
        a = np.broadcast_to(np.asarray(a, np.float32), (len(i),))
        self.col[i] += (np.asarray(colour, np.float32) - self.col[i]) * a[:, None]
        if rough is not None:
            self.rough[i] += (rough - self.rough[i]) * a
        if metal is not None:
            self.metal[i] += (metal - self.metal[i]) * a

    # ---- panel lines and rivets
    def plane(self, i, axis, values, rivets=.042, inset=.016, both=True, seam=True):
        """Joints where the skin meets the planes axis = value, with a rivet row on each side. seam=False gives one row of rivets over a hidden frame."""
        inset = inset if seam else 0
        ax = "xyz".index(axis)
        i = i[np.abs(self.N[i, ax]) < .92]
        for v in values:
            j = i[np.abs(self.P[i, ax] - v) < .05]
            if not len(j):
                continue
            n, s = self.N[j], self.P[j, ax] - v
            d = s / np.sqrt(np.maximum(1 - n[:, ax] ** 2, .05))
            if seam:
                self.line[j] = np.minimum(self.line[j], np.abs(d))
            if rivets:
                b, c = [x for x in range(3) if x != ax]
                ln = np.maximum(np.hypot(n[:, b], n[:, c]), 1e-4)
                tb, tc = np.abs(n[:, c]) / ln, np.abs(n[:, b]) / ln            # share of the joint's direction along b and c
                use_b = tb >= tc
                t = np.where(use_b, self.P[j, b] / rivets, self.P[j, c] / rivets)
                along = (t - np.floor(t) - .5) * rivets / np.where(use_b, tb, tc)
                r = np.abs(d) if both else np.where(d > 0, d, 9)
                self.rivet[j] = np.minimum(self.rivet[j], np.hypot(r - inset, along))

    def outline(self, i, poly, view="side", rivets=.05, inset=.016, closed=True, tone=True, corner=0):
        """Panel outline drawn in side view (x, z) or top view (x, y)."""
        if not len(i):
            return
        q = self.P[i][:, (0, 2) if view == "side" else (0, 1)]
        pts = np.array(poly, np.float32)
        lo, hi = pts.min(0) - .06, pts.max(0) + .06
        k = np.flatnonzero(((q > lo) & (q < hi)).all(1))
        i, q = i[k], q[k]
        if not len(i):
            return
        best, along, sign = np.full(len(i), 9, np.float32), np.zeros(len(i), np.float32), np.zeros(len(i), bool)
        m = len(pts) if closed else len(pts) - 1
        for e in range(m):
            a, b = pts[e], pts[(e + 1) % len(pts)]
            L = np.linalg.norm(b - a)
            t = ((q - a) @ (b - a)) / L
            d = np.hypot(*(q - a - np.clip(t, 0, L)[:, None] * (b - a) / L).T)
            near = d < best
            best, along = np.where(near, d, best), np.where(near, t, along)
            if closed:
                sign ^= ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        self.line[i] = np.minimum(self.line[i], best)
        if rivets:
            u = along / rivets
            r = np.hypot(best - inset, (u - np.floor(u) - .5) * rivets)
            self.rivet[i] = np.minimum(self.rivet[i], np.where(sign | (not closed), r, 9))
        if tone and closed:
            self.tone[i[sign]] = RNG.uniform(-1, 1)

    def cells(self, i, axis, values, amount=1.0):
        """Give each bay between frames a slightly different shade, as separately painted panels have."""
        if len(i):
            c = np.digitize(self.P[i, "xyz".index(axis)], sorted(values))
            self.tone[i] += (RNG.uniform(-1, 1, len(values) + 1).astype(np.float32) * amount)[c]

    # ---- markings
    def text(self, i, lines, at, height, view="left", colour=BLACK, alpha=.92, width=None, glow=None, rough=.62, angle=0):
        """Stencil text centred on `at`: (x, z) for left/right views, (x, y) for top, (y, z) for aft (seen from behind)."""
        height = max(height, .026)             # anything smaller is unreadable at about 390 texels per metre
        m, w, h = lettering.render(lines)
        k = height if width is None else width / w
        self.image(i, m, at, (w * k, h * k if width is None else h * height), view, colour, alpha, rough, angle, glow)

    def image(self, i, mask, at, size, view, colour=BLACK, alpha=1.0, rough=None, angle=0, glow=None):
        if not len(i):
            return
        P, N = self.P[i], self.N[i]
        if view in ("left", "right"):
            s = 1 if view == "left" else -1
            ok, u, v = N[:, 1] * s > .25, -s * (P[:, 0] - at[0]), P[:, 2] - at[1]
        elif view == "aft":
            ok, u, v = N[:, 0] < -.6, at[0] - P[:, 0 + 1], P[:, 2] - at[1]
        else:
            ok, u, v = N[:, 2] > .3, -(P[:, 1] - at[1]), P[:, 0] - at[0]      # top: letters stand upright looking forward
        if angle:
            c, s_ = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            u, v = u * c + v * s_, -u * s_ + v * c
        W, H = size
        k = np.flatnonzero(ok & (np.abs(u) < W / 2) & (np.abs(v) < H / 2))
        if not len(k):
            return
        rows, cols = mask.shape[:2]
        fx, fy = (u[k] / W + .5) * (cols - 1), (.5 - v[k] / H) * (rows - 1)
        x0, y0 = np.clip(fx.astype(int), 0, cols - 2), np.clip(fy.astype(int), 0, rows - 2)
        tx, ty = fx - x0, fy - y0
        if mask.ndim == 3:
            tx, ty = tx[:, None], ty[:, None]
        a = (mask[y0, x0] * (1 - tx) + mask[y0, x0 + 1] * tx) * (1 - ty) + (mask[y0 + 1, x0] * (1 - tx) + mask[y0 + 1, x0 + 1] * tx) * ty
        j = i[k]
        if mask.ndim == 3:            # full-colour screen
            self.col[j], self.rough[j] = a * .25, .12
            self.emis[j] = a * (glow or 0)
            return
        chip = smooth(.22, .34, fbm(self.P[j], 34, 3, 5))          # stencils wear through a little
        self.blend(j, colour, a * alpha * (.80 + .20 * chip), rough)

    # ---- finishing
    def joints(self):
        d, r = self.line, self.rivet
        i = np.flatnonzero(d < .06)
        groove, near = 1 - smooth(.0010, .0036, d[i]), 1 - smooth(.002, .035, d[i])
        self.h[i] -= .0017 * groove
        self.col[i] *= (1 - .62 * groove - .10 * near * fbm(self.P[i], 30, 3, 2))[:, None]
        self.rough[i] += .12 * groove
        i = np.flatnonzero(r < .011)
        dome = 1 - smooth(.0024, .0074, r[i])
        rim = np.exp(-((r[i] - .0078) / .0016) ** 2)
        self.h[i] += .0011 * dome
        self.col[i] *= (1 - .22 * rim + .10 * dome)[:, None]

    def weather(self):
        P, N = self.P, self.N
        big, fine = fbm(P, 1.6, 4, 1), fbm(P, 46, 3, 3)
        cav = 1 - self.ao
        for kind in ("paint", "black", "metal", "exhaust", "blade", "rubber"):
            i = self.of_kind(kind)
            if not len(i):
                continue
            p, nz, b, f, c, e = P[i], N[i, 2], big[i], fine[i], cav[i], self.g["edge"][i]
            if kind == "paint":
                self.col[i] *= (1 + .16 * (b - .5) + .06 * self.tone[i] + .05 * (f - .5))[:, None]
                self.blend(i, lin("6a6b5c"), .20 * np.clip(nz, 0, 1) * smooth(.3, .8, b))                    # sun-faded upper surfaces
                run = fbm(p, (13, 13, .9), 3, 8)
                self.col[i] *= (1 - .20 * smooth(.52, .80, run) * (1 - np.abs(nz)) * smooth(.25, .7, b))[:, None]   # rain streaks
                self.blend(i, DUST, .26 * smooth(1.35, .35, p[:, 2]) * smooth(.35, .75, fbm(p, 5, 4, 9)))       # dust from landings
                scuff = smooth(.60, .74, fbm(p, (9, 9, 9), 5, 12))
                self.blend(i, lin("5c5e50"), .16 * scuff)
            worn = e * smooth(.46, .62, fbm(p, 21, 4, 4))
            if kind == "paint":
                self.blend(i, lin("626455"), .45 * worn, .52)
                self.blend(i, PRIMER, smooth(.66, .76, fbm(p, 60, 3, 14)) * worn * .6)
                self.blend(i, ALU, smooth(.77, .84, fbm(p, 60, 3, 14)) * worn, .38, 1)
            elif kind == "black":
                self.col[i] *= (1 + .30 * (b - .5) + .20 * (f - .5))[:, None]
                self.blend(i, lin("8d8b86"), .7 * worn * smooth(.55, .72, fbm(p, 55, 3, 15)), .36, 1)
            elif kind == "metal":
                self.col[i] *= (1 + .25 * (f - .5))[:, None]
                self.blend(i, lin("3a342b"), np.clip(1.2 * c, 0, .85) * smooth(.3, .7, fbm(p, 18, 3, 6)), .66, 0)             # grease in the corners
            elif kind == "exhaust":
                self.blend(i, lin("564f42"), .40 * smooth(.45, .75, fbm(p, 7, 4, 6)), .74)
                self.blend(i, lin("39363a"), .5 * smooth(.5, .8, fbm(p, 4, 3, 16)))
            elif kind == "blade":
                self.col[i] *= (1 + .35 * (b - .5) + .15 * (f - .5))[:, None]
            elif kind == "rubber":
                self.blend(i, DUST, .20 * smooth(.35, .75, fbm(p, 9, 4, 6)) * (1 - .6 * c))
            self.col[i] *= (1 - np.clip(.75 * c ** 1.5, 0, .55))[:, None]
            self.rough[i] += .14 * (f - .5) + .10 * (b - .5) + .10 * c
        self.rough = np.clip(self.rough, .04, 1)
        self.col = np.clip(self.col, .002, .95)

    def soot(self, i, exit_, length, spread, amount=.85, colour=lin("17130f")):
        """Exhaust staining carried aft (-x) from a point."""
        if len(i):
            d = self.P[i] - np.array(exit_, np.float32)
            aft = np.clip(-d[:, 0], 0, None)
            s = spread * (.55 + .9 * aft / length)
            a = np.exp(-(d[:, 1] ** 2 + d[:, 2] ** 2) / (2 * s * s)) * np.exp(-(aft / length) ** 2) * smooth(-.25, .10, -d[:, 0])
            a = np.clip(a * (.55 + .9 * fbm(self.P[i], (1.6, 7, 7), 4, 21)), 0, 1) * amount
            self.blend(i, colour, a, .82)
            self.heat[i] = np.clip(self.heat[i] + .35 * a, 0, 1)

    def blade(self, name, hub, axis, shaft, strip=(.18, .97), cover=.07, tip=None):
        """Metal erosion strip, tip wear and span marks. Leading edge is found from the texels themselves."""
        i = self.at(name)
        if not len(i):
            return
        axis, shaft = np.array(axis, np.float32), np.array(shaft, np.float32)
        d = self.P[i] - np.array(hub, np.float32)
        r, y = d @ axis, d @ np.cross(shaft, axis)
        R = r.max()
        b = np.clip((r / .02).astype(int), 0, None)
        le, te = np.full(b.max() + 1, -9., np.float32), np.full(b.max() + 1, 9., np.float32)
        np.maximum.at(le, b, y)
        np.minimum.at(te, b, y)
        chord = (le[b] - y) / np.maximum(le[b] - te[b], .02)
        on = np.flatnonzero((self.kind == "blade")[self.g["mat"][i]] & (r > strip[0] * R) & (r < strip[1] * R))
        j, c, s = i[on], chord[on], r[on] / R
        n = fbm(self.P[j], 26, 4, 31)
        a = 1 - smooth(cover - .004, cover + .004, c)
        self.blend(j, lin("6f6e6b"), a * .9, .40, .85)
        self.blend(j, lin("a9a7a1"), a * smooth(.35, .75, n) * smooth(.45, .95, s), .30, 1)      # polished by sand towards the tip
        self.line[j] = np.minimum(self.line[j], np.abs(c - cover) * .5)
        self.blend(j, lin("4a4b48"), .35 * (1 - smooth(cover, cover + .28, c)) * smooth(.4, .7, n) * smooth(.5, 1, s))
        if tip:
            self.blend(i[(r > tip[0] * R) & (r < tip[1] * R)], tip[2], .85)
        return i, r, chord

    # ---- output
    def normal(self):
        """Tangent-space normals from the height field, OpenGL convention (+Y up)."""
        n, H = self.n, np.full(self.n * self.n, np.nan, np.float32)
        H[self.g["idx"]] = self.h
        H = H.reshape(n, n)
        for _ in range(2):                      # extend past island borders so differences never see the background
            for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
                H = np.where(np.isnan(H), np.roll(H, sh, ax), H)
        H = np.nan_to_num(H)
        k = self.g["density"] / 2
        dx, dy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * k, (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * k
        i = self.g["idx"]
        v = np.stack([-dx.ravel()[i], -dy.ravel()[i], np.ones(len(i), np.float32)], -1)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


def fill(idx, n, values, empty):
    """Scatter to an image and bleed colours into the gaps (pull-push), so mip levels never pick up the background."""
    ch = values.shape[1]
    im, w = np.zeros((n * n, ch), np.float32), np.zeros((n * n, 1), np.float32)
    im[idx], w[idx] = values, 1
    levels = [(im.reshape(n, n, ch), w.reshape(n, n, 1))]
    while levels[-1][0].shape[0] > 4:
        a, b = levels[-1]
        s = a.shape[0] // 2
        a, b = (a * b).reshape(s, 2, s, 2, ch).sum((1, 3)), b.reshape(s, 2, s, 2, 1).sum((1, 3))
        levels.append((a / np.maximum(b, 1e-6), np.minimum(b, 1)))
    a, b = levels[-1]
    low = a * b + np.array(empty, np.float32) * (1 - b)
    for a, b in reversed(levels[:-1]):
        low = np.repeat(np.repeat(low, 2, 0), 2, 1)
        low = a * b + low * (1 - b)
    return low
