"""Paint PBR channels per texel. All sizes are metres on the aircraft, so detail is continuous across UV seams."""
import fnmatch
import math

import numpy as np

from fc import lettering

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


PAINT, MARK = "PAINT", "MARK"
# material: colour, metallic, roughness, how it wears. PAINT is whatever colour the aircraft is painted.
BASE = {
    "paint": (PAINT, 0, .62, "paint"), "paint_dark": (lin("252624"), 0, .60, "paint"), "interior": (lin("595c59"), 0, .68, "inside"), "seal": (lin("151515"), 0, .66, "none"),
    "metal_dark": (lin("2d2e2e"), .0, .50, "black"), "metal_bare": (lin("a8a59e"), 1, .36, "metal"), "webbing": (lin("4d4a38"), 0, .92, "cloth"), "screen": (lin("0b0d0f"), 0, .10, "none"),
    "yellow": (lin("b98a16"), 0, .55, "black"), "rubber": (lin("1d1d1c"), 0, .86, "rubber"), "wood": (lin("a07b4f"), 0, .82, "wood"), "cushion": (lin("272825"), 0, .92, "cloth"),
    "red": (lin("8e1d14"), 0, .50, "black"), "copper": (lin("a86f3c"), 1, .42, "metal"), "blade": (lin("272826"), 0, .56, "blade"), "exhaust": (lin("57524a"), .75, .56, "exhaust"),
    "floor": (lin("55575a"), .25, .55, "floor"), "steel": (lin("77787a"), 1, .42, "metal"), "aluminum": (lin("c9cacb"), 1, .30, "metal"), "tarp": (lin("4a4d39"), 0, .86, "cloth"),
    "cardboard": (lin("9b7a52"), 0, .92, "wood"), "plastic": (lin("2a2c2d"), 0, .46, "black"), "liner": (lin("73756d"), 0, .93, "cloth"), "mannequin": (lin("9a9690"), 0, .8, "none"),
    "crate": (lin("42452f"), 0, .66, "black"), "blue": (lin("2c4f78"), 0, .45, "black"), "white": (lin("d2d2cc"), 0, .5, "black"),
    "lens_red": (lin("9c1409"), 0, .12, "lens"), "lens_green": (lin("158a3e"), 0, .12, "lens"), "lens_white": (lin("dcdcd4"), 0, .10, "lens")}
GLOW = {"lens_red": (1, .05, .02), "lens_green": (.08, 1, .30), "lens_white": (1, .96, .86)}
# Paint schemes: paint colour, marking colour. Any other pair works too, through the _tint and _mask textures.
SCHEMES = {"Black": (lin("2a2b2b"), lin("55585a")), "OliveDrab": (lin("454836"), lin("191a17")), "DesertTan": (lin("a18e6c"), lin("3a3329"))}
PRIMER, ALU, DUST, BLACK, WHITE_INK, YELLOW_INK, RED_INK = lin("7c7f5e"), lin("b4b2ac"), lin("85796a"), lin("141413"), lin("c9c9c2"), lin("b5891c"), lin("8a2116")


def tone(c):
    """A colour as five weights: fixed red, green, blue, then how much paint and how much marking colour. Every edit is linear in these,
    so one painting pass gives every paint scheme."""
    if isinstance(c, str):
        return np.array([0, 0, 0, c == PAINT, c == MARK], np.float32)
    return np.array([*np.asarray(c, np.float32)[:3], 0, 0], np.float32)


class Canvas:
    def __init__(self, m, g, ao):
        self.m, self.g, self.P, self.N, self.n = m, g, g["P"], g["N"], g["n"]
        self.count, self.ao = len(self.P), ao
        look = [BASE[x] for x in g["mats"]]
        self.col = np.array([tone(l[0]) for l in look], np.float32)[g["mat"]]
        self.metal = np.array([l[1] for l in look], np.float32)[g["mat"]]
        self.rough = np.array([l[2] for l in look], np.float32)[g["mat"]]
        self.kind = np.array([l[3] for l in look])
        self.emis = np.array([GLOW.get(x, (0, 0, 0)) for x in g["mats"]], np.float32)[g["mat"]]
        self.h, self.heat, self.dirt = np.zeros(self.count, np.float32), np.full(self.count, .5, np.float32), np.zeros(self.count, np.float32)
        self.line, self.rivet = np.full(self.count, 9, np.float32), np.full(self.count, 9, np.float32)
        self.tone = np.zeros(self.count, np.float32)
        self.names = [n[len(m.prefix):] for n in g["names"]]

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
        self.col[i] += (tone(colour) - self.col[i]) * a[:, None]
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
    def text(self, i, lines, at, height, view="left", colour=MARK, alpha=.92, width=None, glow=None, rough=.62, angle=0):
        """Stencil text centred on `at`: (x, z) for left/right views, (x, y) for top, (y, z) for aft (seen from behind)."""
        m, w, h = lettering.render(lines)
        k = height if width is None else width / w
        self.image(i, m, at, (w * k, h * k if width is None else h * height), view, colour, alpha, rough, angle, glow)

    def image(self, i, mask, at, size, view, colour=MARK, alpha=1.0, rough=None, angle=0, glow=None):
        if not len(i):
            return
        P, N = self.P[i], self.N[i]
        if view in ("left", "right"):
            s = 1 if view == "left" else -1
            ok, u, v = N[:, 1] * s > .25, -s * (P[:, 0] - at[0]), P[:, 2] - at[1]
        elif view == "aft":
            ok, u, v = N[:, 0] < -.6, at[0] - P[:, 1], P[:, 2] - at[1]
        elif view == "fwd":
            ok, u, v = N[:, 0] > .6, P[:, 1] - at[0], P[:, 2] - at[1]
        elif view == "top":
            ok, u, v = N[:, 2] > .3, -(P[:, 1] - at[1]), P[:, 0] - at[0]      # letters stand upright looking forward
        else:                                                                 # (origin, right, up): any flat face, seen from outside
            o, r_, up_ = (np.asarray(q, np.float32) for q in view)
            r_, up_ = r_ / np.linalg.norm(r_), up_ / np.linalg.norm(up_)
            out, d = np.cross(r_, up_), P - o
            ok, u, v = (N @ out > .6) & (np.abs(d @ out) < .03), d @ r_ - at[0], d @ up_ - at[1]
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
            if a.shape[1] == 4:
                w = a[:, 3:]
                self.col[j] = self.col[j] * (1 - w) + np.concatenate([a[:, :3], np.zeros((len(j), 2), np.float32)], 1) * w
                self.rough[j] += ((.12 if rough is None else rough) - self.rough[j]) * w[:, 0]
                self.metal[j] *= 1 - w[:, 0]
                self.emis[j] = self.emis[j] * (1 - w) + a[:, :3] * w * (glow or 0)
            else:
                self.col[j] = np.concatenate([a[:, :3], np.zeros((len(j), 2), np.float32)], 1) * (.25 if glow else 1)
                self.rough[j], self.emis[j] = .12 if rough is None else rough, a[:, :3] * (glow or 0)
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

    def weather(self, dust_top=1.0, wear=1.0, grime=1.0):
        """Service wear on a maintained aircraft: fading, streaks, scuffed edges, dust low down, grease in corners. dust_top: metres."""
        P, N = self.P, self.N
        big, fine = fbm(P, 1.6, 4, 1), fbm(P, 46, 3, 3)
        cav = 1 - self.ao
        for kind in ("paint", "inside", "floor", "black", "metal", "exhaust", "blade", "rubber", "cloth", "wood"):
            i = self.of_kind(kind)
            if not len(i):
                continue
            p, nz, b, f, c, e = P[i], N[i, 2], big[i], fine[i], cav[i], self.g["edge"][i] * wear
            mul = lambda a: self.col.__setitem__(i, self.col[i] * a[:, None])
            worn = e * smooth(.46, .62, fbm(p, 21, 4, 4))
            chip = fbm(p, 60, 3, 14)
            if kind == "paint":
                mul(1 + .15 * (b - .5) + .07 * self.tone[i] + .05 * (f - .5))
                self.blend(i, lin("7a7a70"), .13 * np.clip(nz, 0, 1) * smooth(.3, .8, b))                          # sun-faded upper surfaces
                run = fbm(p, (13, 13, .9), 3, 8)
                mul(1 - .18 * grime * smooth(.52, .80, run) * (1 - np.abs(nz)) * smooth(.25, .7, b))                 # rain streaks
                d = np.clip(grime * smooth(1.35 * dust_top, .25 * dust_top, p[:, 2]) * smooth(.35, .75, fbm(p, 5, 4, 9)), 0, 1)
                self.dirt[i] = np.maximum(self.dirt[i], d)
                self.blend(i, DUST, .26 * d, .80)
                self.blend(i, lin("6c6c62"), .10 * smooth(.60, .74, fbm(p, (9, 9, 9), 5, 12)))
                self.blend(i, lin("6d6d63"), .40 * worn, .52)
                self.blend(i, PRIMER, smooth(.66, .76, chip) * worn * .55)
                self.blend(i, ALU, smooth(.78, .85, chip) * worn, .38, 1)
            elif kind == "inside":
                mul(1 + .10 * (b - .5) + .06 * (f - .5) + .05 * self.tone[i])
                self.blend(i, lin("3c3a35"), np.clip(.9 * c, 0, .55) * smooth(.3, .7, fbm(p, 12, 3, 6)))
                self.blend(i, lin("8b8d88"), .5 * worn, .5)
                self.blend(i, ALU, smooth(.72, .80, chip) * worn, .4, 1)
            elif kind == "floor":
                walk = smooth(.42, .66, fbm(p, (2.2, 5, 5), 4, 17))
                mul(1 + .16 * (b - .5) + .12 * (f - .5))
                self.blend(i, lin("8b8c8c"), .45 * walk * np.clip(nz, 0, 1), .44, .7)                               # traffic polishes the coating off
                self.blend(i, DUST, .30 * smooth(.45, .8, fbm(p, 7, 4, 19)) * np.clip(nz, 0, 1) * grime, .86, 0)
                scr = smooth(.70, .78, fbm(p, (3, 60, 60), 3, 23))
                self.blend(i, ALU, .6 * scr * np.clip(nz, 0, 1), .36, 1)
                self.blend(i, lin("2f2d2a"), np.clip(1.1 * c, 0, .7), .8, 0)
            elif kind == "black":
                mul(1 + .24 * (b - .5) + .16 * (f - .5))
                self.blend(i, lin("8d8b86"), .7 * worn * smooth(.55, .72, fbm(p, 55, 3, 15)), .36, 1)
            elif kind == "metal":
                mul(1 + .22 * (f - .5))
                self.blend(i, lin("3a342b"), np.clip(1.2 * c, 0, .8) * smooth(.3, .7, fbm(p, 18, 3, 6)) * grime, .66, 0)
            elif kind == "exhaust":
                self.blend(i, lin("6b5a48"), .45 * smooth(.45, .75, fbm(p, 7, 4, 6)), .62)                         # heat tint, straw to blue-grey
                self.blend(i, lin("46454f"), .5 * smooth(.5, .8, fbm(p, 4, 3, 16)), .5)
                self.blend(i, lin("1d1a17"), np.clip(1.2 * c, 0, .8), .85, 0)
            elif kind == "blade":
                mul(1 + .30 * (b - .5) + .15 * (f - .5))
            elif kind == "rubber":
                self.blend(i, DUST, .20 * smooth(.35, .75, fbm(p, 9, 4, 6)) * (1 - .6 * c) * grime)
                self.blend(i, lin("3a3936"), .35 * smooth(.62, .74, fbm(p, 30, 4, 27)))                             # chalky ageing
            elif kind == "cloth":
                mul(1 + .20 * (b - .5) + .16 * (f - .5))
                self.blend(i, DUST, .16 * smooth(.45, .8, fbm(p, 8, 4, 28)) * grime)
                q = p * 520
                self.h[i] += .00022 * (np.sin(q[:, 0] + q[:, 2]) * np.sin(q[:, 1] - q[:, 2]))                        # weave
            elif kind == "wood":
                grain = fbm(p, (3, 42, 42), 4, 29)
                mul(.78 + .5 * grain)
                self.h[i] -= .0005 * smooth(.55, .75, grain)
                self.blend(i, lin("5b5245"), .30 * smooth(.45, .8, b))
            mul(1 - np.clip(.72 * c ** 1.5, 0, .55))
            self.rough[i] += .14 * (f - .5) + .10 * (b - .5) + .10 * c
        self.rough = np.clip(self.rough, .04, 1)
        self.col = np.clip(self.col, 0, 1)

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
        name = None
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

    def footwear(self, i, paths, width=.22, amount=.7):
        """Scuffs along the lines people walk or step: [(x, y), ...] in metres."""
        if len(i):
            q, best = self.P[i][:, :2], np.full(len(i), 9, np.float32)
            for a, b in zip(paths[:-1], paths[1:]):
                a, b = np.array(a, np.float32), np.array(b, np.float32)
                d = b - a
                t = np.clip(((q - a) @ d) / max(d @ d, 1e-6), 0, 1)
                best = np.minimum(best, np.linalg.norm(q - a - t[:, None] * d, axis=1))
            a = smooth(width, width * .3, best) * smooth(.35, .7, fbm(self.P[i], (6, 14, 14), 4, 33)) * amount * np.clip(self.N[i, 2], 0, 1)
            self.blend(i, lin("8f8d86"), a, .5, .5)

    def colours(self, scheme):
        """Final linear RGB for one paint scheme."""
        p, k = SCHEMES[scheme]
        return np.clip(self.col[:, :3] + self.col[:, 3:4] * p + self.col[:, 4:5] * k, 0, 1)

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
