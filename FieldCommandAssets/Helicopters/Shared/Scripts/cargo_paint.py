"""Paint for the cargo set. Every region written by the build says what a surface is; here each kind gets colour, relief, print and wear in the item's own frame."""
import json
import math

import bpy
import numpy as np
from PIL import Image

import cargo_labels
from fc import lettering
from fc.canvas import DUST, fbm, lin, smooth

CELL = .16
OWN = ("wood", "cloth")                                            # wear for these is done here, in item space
SHARED = {"strap", "band", "cord", "knot", "sleeve", "chain", "seal"}
NOAUTO = {"rubber", "plastic", "blue", "white", "webbing"}


class Reg:
    __slots__ = ("i", "L", "n", "p", "rg", "lo", "hi", "seed", "q", "edge", "cav")


def _index(P):
    k = np.floor(P / CELL).astype(np.int64) + 4096
    k = (k[:, 0] << 26) | (k[:, 1] << 13) | k[:, 2]
    o = np.argsort(k, kind="stable")
    u, s = np.unique(k[o], return_index=True)
    e = np.append(s[1:], len(o))
    return o, {int(a): (int(b), int(c)) for a, b, c in zip(u, s, e)}


def _near(index, lo, hi):
    o, cells = index
    a, b = np.floor(lo / CELL).astype(int) + 4096, np.floor(hi / CELL).astype(int) + 4096
    out = [o[slice(*cells[k])] for x in range(a[0], b[0] + 1) for y in range(a[1], b[1] + 1) for z in range(a[2], b[2] + 1) if (k := (x << 26) | (y << 13) | z) in cells]
    return np.concatenate(out) if out else np.empty(0, np.int64)


def _corners(r, M, grow):
    lo, hi = np.array(r["lo"]) - grow, np.array(r["hi"]) + grow
    c = np.array([[(lo, hi)[(k >> b) & 1][b] for b in range(3)] for k in range(8)])
    w = c @ M[:3, :3].T + M[:3, 3]
    return w.min(0), w.max(0)


def paint(c):
    kinds = np.array([("none" if k in OWN or m in NOAUTO else k) for k, m in zip(c.kind, c.g["mats"])])
    c.kind = kinds
    for name in c.names:
        ob = bpy.data.objects.get(c.m.prefix + name)
        if ob is None or not ob.get("regions"):
            continue
        regs = json.loads(ob["regions"])
        i = c.at(name)
        if not len(i):
            continue
        P, N = c.P[i], c.N[i]
        index, best, own = _index(P), np.full(len(i), .006, np.float32), np.full(len(i), -1, np.int32)
        loose = []
        for r_i, r in enumerate(regs):
            M = np.array(r["m"], np.float32)
            if r["look"] == "none":
                loose.append((r, M))
                continue
            j = _near(index, *_corners(r, M, .005))
            if not len(j):
                continue
            L = (P[j] - M[:3, 3]) @ M[:3, :3]
            lo, hi = np.array(r["lo"], np.float32), np.array(r["hi"], np.float32)
            d = np.abs(L - (lo + hi) / 2) - (hi - lo) / 2
            d = np.maximum(np.max(d, 1), -.004)                     # deep inside counts the same as well inside
            ok = d < best[j] - 1e-6
            best[j[ok]], own[j[ok]] = d[ok], r_i
        o = np.argsort(own, kind="stable")
        u, s = np.unique(own[o], return_index=True)
        for a, b, e in zip(u, s, np.append(s[1:], len(o))):
            if a < 0:
                continue
            r, j = regs[a], o[b:e]
            M = np.array(r["m"], np.float32)
            g = Reg()
            g.i, g.L, g.n, g.p, g.seed = i[j], (P[j] - M[:3, 3]) @ M[:3, :3], N[j] @ M[:3, :3], r["p"], r["seed"]
            g.rg, g.lo, g.hi = np.random.default_rng(r["seed"] * 31 + 7), np.array(r["lo"]), np.array(r["hi"])
            g.q = g.L + np.float32([(r["seed"] * 1.37) % 9, (r["seed"] * 2.11) % 7, (r["seed"] * .77) % 5])      # noise space, different for every item
            if r["look"] in SHARED:                                 # every load uses these texels, so they must not keep the shadow of one place
                c.ao[g.i] = .72 + .28 * c.ao[g.i]
            g.edge, g.cav = c.g["edge"][g.i], 1 - c.ao[g.i]
            LOOKS[r["look"]](c, g)
            for d in r["decals"]:
                stamp(c, d, g.i, g.L, g.n, r)
        for r, M in loose:
            for d in r["decals"]:
                w = np.array(d["o"], np.float32) @ M[:3, :3].T + M[:3, 3]
                j = _near(index, w - .35, w + .35)
                if len(j):
                    stamp(c, d, i[j], (P[j] - M[:3, 3]) @ M[:3, :3], N[j] @ M[:3, :3], r)


def late(c):
    """Dust that settles on everything lying flat, whatever it is made of."""
    P, N = c.P, c.N
    i = np.flatnonzero(N[:, 2] > .55)
    a = .20 * smooth(.42, .78, fbm(P[i], 5, 4, 91)) * smooth(.55, .9, N[i, 2])
    c.blend(i, DUST, a, .88, 0)


# ---------------------------------------------------------------- decals
_cache = {}


def _resized(img, w, h, dens):
    W, H = max(3, int(w * dens * 1.6)), max(3, int(h * dens * 1.6))
    if W >= img.shape[1]:
        return img
    if img.ndim == 2:
        return np.asarray(Image.fromarray(img).resize((W, H), Image.LANCZOS))
    return np.clip(np.stack([np.asarray(Image.fromarray(img[..., k]).resize((W, H), Image.HAMMING)) for k in range(4)], -1), 0, 1)


def stamp(c, d, i, L, n, r):
    """Print a decal on the texels it covers; flat (o, r, u) or wrapped round an upright ("cyl") or lying ("axis") cylinder."""
    dens = c.g["density"]
    tol = d.get("tol", .03)
    if "cyl" in d:
        R = d["cyl"]
        if "axis" in d:
            y, z = L[:, 1] - d["axis"][0], L[:, 2] - d["axis"][1]
            a, s = np.arctan2(y, z), math.copysign(1, d["ang"])
            u, v = -s * (L[:, 0] - d.get("at", 0)), (abs(d["ang"]) - s * a) * R
            ok = (np.hypot(y, z) > R * .90) & (n[:, 1] * np.sin(a) + n[:, 2] * np.cos(a) > .8)
        else:
            a = np.arctan2(L[:, 1], L[:, 0]) - d["ang"]
            a = (a + math.pi) % math.tau - math.pi
            rad = np.hypot(L[:, 0], L[:, 1])
            u, v = a * R, L[:, 2] - d["o"][2]
            ok = (rad > R * .93) & (np.abs(n[:, 2]) < .6) & (np.abs(a) < 1.4)
    else:
        o, rr, uu = (np.array(d[k], np.float32) for k in ("o", "r", "u"))
        out, q = np.cross(rr, uu), L - o
        ok = (n @ out > d.get("thr", .6)) & (np.abs(q @ out) < tol)
        u, v = q @ rr, q @ uu
    if d["t"] == "text":
        m, w, h = lettering.render(d["lines"])
        W, H = w * d["h"], h * d["h"]
        img = m
    else:
        W, H = d["w"], d["h"]
        key = json.dumps([d.get(k) for k in ("name", "w", "h", "seed", "name2")])
        if key not in _cache:
            a = cargo_labels.make(d["name"], W, H, d)
            _cache[key] = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)          # colour already multiplied by coverage
        img = _cache[key]
    k = np.flatnonzero(ok & (np.abs(u) < W / 2) & (np.abs(v) < H / 2))
    if not len(k):
        return
    img = _resized(img, W, H, dens)
    rows, cols = img.shape[:2]
    fx, fy = (u[k] / W + .5) * (cols - 1), (.5 - v[k] / H) * (rows - 1)
    x0, y0 = np.clip(fx.astype(int), 0, cols - 2), np.clip(fy.astype(int), 0, rows - 2)
    tx, ty = fx - x0, fy - y0
    if img.ndim == 3:
        tx, ty = tx[:, None], ty[:, None]
    a = (img[y0, x0] * (1 - tx) + img[y0, x0 + 1] * tx) * (1 - ty) + (img[y0 + 1, x0] * (1 - tx) + img[y0 + 1, x0 + 1] * tx) * ty
    j = i[k]
    wear = .78 + .22 * smooth(.26, .40, fbm(L[k] + r["seed"], 30, 3, 5))
    if img.ndim == 2:
        c.blend(j, lin(d["c"]), np.clip(a, 0, 1) * d["a"] * wear, .62, 0 if d.get("name") else None)
    else:
        paper = 1 if d.get("name", "") not in ("cement", "cement_end", "cement_side", "handling") and "_side" not in d["name"] and d["name"] not in ("ration", "beans", "rice", "esd") else .88
        w = np.clip(a[:, 3], 0, 1) * wear * paper
        c.col[j] *= 1 - w[:, None]
        c.col[j, :3] += a[:, :3] * (wear * paper)[:, None]
        c.rough[j] += ((.45 if paper == 1 else .75) - c.rough[j]) * w
        c.metal[j] *= 1 - w


# ---------------------------------------------------------------- helpers
def mul(c, i, a):
    c.col[i] *= a[:, None]


def fill(c, g, colour, rough, metal=0, only=None):
    i = g.i if only is None else g.i[only]
    c.blend(i, lin(colour) if isinstance(colour, str) else colour, 1, rough, metal)


def mains(c, g):
    """Texels of the item's own main material (face index 0), not its fittings."""
    ms = c.g["mats"]
    return ~np.isin(c.g["mat"][g.i], [k for k, m in enumerate(ms) if m in ("metal_dark", "metal_bare", "seal", "rubber", "yellow", "red", "screen", "webbing", "copper")])


def shade(c, g, amount=.55):
    mul(c, g.i, 1 - np.clip(amount * g.cav ** 1.4, 0, .6))


def scuffs(c, g, colour, a=.35, metal=None, rough=None):
    w = np.clip(g.edge * smooth(.40, .62, fbm(g.q, 19, 4, 4)) + .55 * smooth(.71, .77, fbm(g.q, (4, 31, 31), 4, 44)), 0, 1)
    c.blend(g.i, lin(colour), a * w, rough, metal)


# ---------------------------------------------------------------- looks
def board(c, g, grain=1.0):
    L, q, rg = g.L, g.q, g.rg
    fresh, tan, grey = lin("c79f68"), lin("a97e4c"), lin("83776a")
    t, st = rg.random(), g.p.get("stain", 0)
    base = fresh * (1 - t) + tan * t
    base = base * (1 - .75 * st) + grey * .75 * st
    fill(c, g, base * (.90 + .22 * rg.random()), .84)
    W = g.hi[1] - g.lo[1]
    y0, z0 = rg.uniform(-.6, 1.6) * W, -rg.uniform(.01, .10)
    wob = (fbm(q, (1.6, 9, 9), 3, 3) - .5) * .034
    ring = np.hypot(L[:, 1] - g.lo[1] - y0 - rg.uniform(-.02, .02) * L[:, 0], L[:, 2] - z0 - rg.uniform(-.02, .02) * L[:, 0]) + wob
    f = ring / rg.uniform(.0085, .0125)
    f = f - np.floor(f)
    late_ = smooth(.45, .95, f) * (1 - smooth(.95, 1, f))
    end = smooth(.6, .85, np.abs(g.n[:, 0]))
    fib = fbm(q, (4, 150, 150), 2, 8)
    mul(c, g.i, (1 - .26 * grain * late_) * (.86 + .28 * fib * (1 - end) + .14 * end))
    for _ in range(rg.integers(0, 3) + int((g.hi[0] - g.lo[0]) > 1)):          # knots
        kx, ky, kr = rg.uniform(g.lo[0], g.hi[0]), rg.uniform(g.lo[1], g.hi[1]), rg.uniform(.006, .012)
        d = np.hypot((L[:, 0] - kx) / 1.5, L[:, 1] - ky) / kr
        a = (1 - end)
        c.blend(g.i, lin("5b3a20"), (1 - smooth(.7, 1.25, d)) * .75 * a), c.blend(g.i, lin("83603a"), np.exp(-((d - 1.5) / .5) ** 2) * .45 * a)
    c.h[g.i] -= .00045 * late_ * (1 - end) + .0009 * end * smooth(.55, .75, fbm(q, 220, 2, 6))
    c.blend(g.i, lin("6d4d2e"), .45 * end)
    for x, y in g.p.get("nails", []):
        d = np.hypot(L[:, 0] - x, L[:, 1] - y)
        k = (np.abs(g.n[:, 2]) > .7) & (d < .022)
        if k.any():
            j, dd = g.i[k], d[k]
            c.blend(j, lin("4a2c1a"), .5 * (1 - smooth(.004, .017, dd)) * (.4 + .6 * (np.abs(L[k, 1] - y) < .004)))
            c.blend(j, lin("6a6660"), 1 - smooth(.0036, .0050, dd), .5, .8)
            c.h[j] -= .0010 * np.exp(-((dd - .0056) / .0014) ** 2)
    c.blend(g.i, lin("5a5147"), .42 * smooth(.45, .78, fbm(q, (2.5, 8, 8), 4, 12)) * (.35 + .65 * st))
    c.blend(g.i, lin("d6b88a"), .40 * g.edge * smooth(.5, .65, fbm(q, 24, 3, 14)))
    c.blend(g.i, lin("3a332b"), np.clip(1.2 * g.cav, 0, .55))


def ply(c, g):
    L, q, rg, th = g.L, g.q, g.rg, g.p.get("th", .018)
    fill(c, g, lin("bd9560") * (.88 + .24 * rg.random()), .80)
    side = smooth(.5, .8, 1 - np.abs(g.n[:, 2])) if not g.p.get("whole") else np.zeros(len(g.i), np.float32)
    wob = fbm(q, (1.2, 5, 5), 4, 3)
    f = np.abs(np.sin((L[:, 1] + (L[:, 2] if g.p.get("whole") else 0) * .8 + wob * .16) * 74 + 4 * wob))
    mul(c, g.i, 1 - (.17 * smooth(.6, 1, f) + .10 * (1 - fbm(q, (3, 90, 90), 3, 8))) * (1 - side))
    for _ in range(3):                                             # football patches
        k = np.hypot((L[:, 0] - rg.uniform(g.lo[0], g.hi[0])) / .045, (L[:, 1] - rg.uniform(g.lo[1], g.hi[1])) / .020) + (g.n[:, 2] < .7) * 9
        c.blend(g.i, lin("a57d4b"), .55 * (1 - smooth(.94, 1, k))), c.blend(g.i, lin("6a4b2b"), .6 * np.exp(-((k - 1) / .05) ** 2))
    lam = np.floor((L[:, 2] - g.lo[2]) / th * 7).astype(int) % 2
    c.blend(g.i, lin("7d5733"), side * (.30 + .45 * lam)), c.blend(g.i, lin("cfa974"), side * .45 * (1 - lam))
    c.h[g.i] -= .0004 * side * lam
    c.blend(g.i, lin("5a5147"), .32 * smooth(.5, .8, fbm(q, 4, 4, 12)))
    c.blend(g.i, lin("d9bd90"), .35 * g.edge * smooth(.45, .6, fbm(q, 22, 3, 14)))
    c.blend(g.i, lin("3a332b"), np.clip(1.2 * g.cav, 0, .5))


def sack(c, g):
    q, L = g.q, g.L
    fill(c, g, lin("b7ab93") * (.92 + .16 * g.rg.random()), .86)
    cr = np.abs(fbm(q, (14, 14, 22), 4, 2) - .5) * 2
    crease = 1 - smooth(.0, .16, cr)
    edge = np.maximum(np.abs(L[:, 0]) / g.hi[0], np.abs(L[:, 1]) / g.hi[1])
    crease *= smooth(.45, .95, edge) * .8 + .2
    c.h[g.i] -= .0016 * crease - .0015 * fbm(q, (9, 9, 15), 3, 7)
    mul(c, g.i, 1 - .22 * crease + .10 * (fbm(q, 40, 3, 5) - .5))
    end = np.abs(L[:, 0]) > g.hi[0] - .035
    f = (np.abs(L[:, 2] - (g.hi[2] + g.lo[2]) / 2) < .034) & end & (np.abs(L[:, 1]) < g.hi[1] * .84)      # pasted end flap
    d = np.minimum(.034 - np.abs(L[:, 2] - (g.hi[2] + g.lo[2]) / 2), g.hi[1] * .84 - np.abs(L[:, 1]))
    c.h[g.i] += .0012 * smooth(0, .003, d) * end
    mul(c, g.i, 1 - .30 * np.exp(-(d / .0022) ** 2) * end), mul(c, g.i, np.where(f, 1.05, 1).astype(np.float32))
    c.blend(g.i, lin("8f8f8a"), .55 * smooth(.50, .80, fbm(q, 6, 4, 9)), .95)                                  # cement dust
    c.blend(g.i, lin("dcd2bd"), .5 * g.edge)
    shade(c, g, .75)


def rebar(c, g):
    y, z = g.L[:, 1] - g.p["axis"][0], g.L[:, 2] - g.p["axis"][1]
    a = np.arctan2(z, y) + g.seed * 1.7
    fill(c, g, "4c4a4a", .58, .65)
    s = np.sin(g.L[:, 0] / .0125 * math.tau + 1.5 * np.sign(np.sin(a)) * np.abs(np.cos(a)) * 2)
    rib = smooth(.35, .75, s) * smooth(.12, .35, np.abs(np.sin(a)))
    rib = np.maximum(rib, smooth(.985, .997, np.abs(np.cos(a))))
    c.h[g.i] += .0009 * rib
    mul(c, g.i, .72 + .48 * rib)
    c.blend(g.i, lin("7a4a2e"), .55 * smooth(.46, .70, fbm(g.q, (3, 40, 40), 4, 3)), .84, .15)
    c.blend(g.i, lin("9a6a45"), .5 * smooth(.6, .9, np.abs(g.n[:, 0])), .8, .3)


def wire(c, g):
    fill(c, g, "5f5b55", .5, .8)


def conduit(c, g):
    m = mains(c, g)
    fill(c, g, "b9581a", .42, 0, m)
    mul(c, g.i, .93 + .14 * fbm(g.q, (3, 30, 30), 3, 3))
    c.blend(g.i, lin("e09a62"), .35 * smooth(.66, .74, fbm(g.q, (3, 60, 60), 4, 9)) + .4 * g.edge, .6)
    c.blend(g.i, lin("7a7468"), .22 * smooth(.45, .8, fbm(g.q, 5, 4, 8)), .8)
    shade(c, g, .7)


def mill(c, g):
    q, plate = g.q, g.p.get("tone")
    fill(c, g, lin("50555c") * (.86 + .28 * g.rg.random()), .50, .82)
    b = fbm(q, (1.5, 5, 5), 4, 2)
    mul(c, g.i, .80 + .42 * b)
    c.rough[g.i] += .16 * (fbm(q, 9, 4, 5) - .5)
    flake = smooth(.60, .68, fbm(q, (5, 14, 14), 5, 7))
    c.blend(g.i, lin("7d8288"), .40 * flake, .40, .95)
    c.blend(g.i, lin("6f4128"), .50 * smooth(.56, .74, fbm(q, (3, 9, 9), 5, 11)) * (.35 + .65 * smooth(.3, .6, b)), .85, .1)
    c.blend(g.i, lin("8d5636"), .45 * g.edge * smooth(.4, .6, fbm(q, 18, 3, 13)), .8, .2)
    c.blend(g.i, lin("8b8f94"), .55 * smooth(.7, .95, np.abs(g.n[:, 0])) * smooth(.35, .6, fbm(q, (60, 60, 8), 3, 15)), .42, .95)       # sawn ends


def billet(c, g):
    mill(c, g)
    c.blend(g.i, lin(g.p["end"]), .85 * smooth(.7, .95, np.abs(g.n[:, 0])), .6, 0)


def coil(c, g):
    r = np.hypot(g.L[:, 0], g.L[:, 1])
    flat = np.abs(g.n[:, 2]) > .6
    fill(c, g, "8f959c", .30, 1)
    f = r / .0052
    f = np.abs(f - np.floor(f) - .5) * 2
    k = smooth(.55, 1, f) * flat
    c.h[g.i] -= .0012 * k
    mul(c, g.i, 1 - .50 * k), c.rough.__setitem__(g.i, c.rough[g.i] + .18 * flat)
    a = np.arctan2(g.L[:, 1], g.L[:, 0])
    s = np.stack([a * 1.2 + g.seed, g.L[:, 2] * 40, r * 0], 1).astype(np.float32)
    mul(c, g.i, .84 + .26 * fbm(s, 1.0, 4, 5))
    c.blend(g.i, lin("6d6a5a"), .35 * smooth(.55, .8, fbm(g.q, 7, 4, 6)), .22)                                  # oil film
    c.blend(g.i, lin("80512f"), .40 * smooth(.62, .78, fbm(g.q, 11, 5, 8)) * flat, .8, .2)


def zinc(c, g):
    m = mains(c, g)
    fill(c, g, "a39d86", .40, 1, m)
    mul(c, g.i, .84 + .3 * fbm(g.q, 30, 3, 3))
    c.blend(g.i, lin("5b4a34"), .35 * smooth(.58, .75, fbm(g.q, 40, 4, 6)), .75, .3)


def ingot(c, g):
    q, L = g.q, g.L
    fill(c, g, lin("b9bdc1") * (.90 + .16 * g.rg.random()), .44, 1)
    top = g.n[:, 2] > .8
    rip = fbm(q, (9, 26, 26), 4, 3)
    c.h[g.i] += .0016 * (rip - .5) * np.where(top, 1.2, .5) - .0006 * smooth(.66, .78, fbm(q, 70, 3, 9))
    mul(c, g.i, .86 + .22 * rip)
    c.blend(g.i, lin("8b8f93"), .5 * smooth(.55, .8, fbm(q, (5, 12, 12), 4, 5)), .62)
    d = np.minimum(g.p["L"] / 2 - .13 - np.abs(L[:, 0]), .030 - np.abs(L[:, 1]))                                # cast-in panel with raised lettering
    c.h[g.i] -= np.where(top, .0022 * smooth(-.002, .002, d), 0).astype(np.float32)
    mul(c, g.i, 1 - np.where(top, .30 * np.exp(-(d / .003) ** 2), 0).astype(np.float32))
    m, w, h = lettering.render(["AL 99.7  %d" % (301 + g.seed // 12)])
    H = .030
    u, v = L[:, 0] / (w * H) + .5, .5 - L[:, 1] / (h * H)
    k = np.flatnonzero(top & (u > 0) & (u < 1) & (v > 0) & (v < 1))
    if len(k):
        a = m[(v[k] * (m.shape[0] - 1)).astype(int), (u[k] * (m.shape[1] - 1)).astype(int)]
        c.h[g.i[k]] += .0024 * a
        mul(c, g.i[k], 1 + .25 * a)
    shade(c, g, .6)


def extrusion(c, g):
    fill(c, g, lin("c3c7ca") * (.90 + .14 * g.rg.random()), .30, 1)
    line = fbm(g.q, (.8, 320, 320), 3, 3)
    mul(c, g.i, .84 + .30 * line)
    c.rough[g.i] += .16 * (line - .5)
    end = smooth(.7, .95, np.abs(g.n[:, 0]))
    c.blend(g.i, lin("e2e4e6"), .7 * end, .24, 1)
    c.blend(g.i, lin("8d9296"), .40 * smooth(.62, .74, fbm(g.q, (3, 30, 30), 4, 6)), .5)
    c.blend(g.i, lin("3d4247"), np.clip(1.1 * g.cav, 0, .75), .6, .5)


def carton(c, g):
    q, L, p, rg = g.q, g.L, g.p, g.rg
    base = lin(p["col"]) if "col" in p else lin({"ration": "a98456", "beans": "9d7446", "rice": "b99a6c"}[p["kind"]])
    fill(c, g, base * (.92 + .16 * rg.random()), .88)
    fl = fbm(q, (2, 60, 60), 3, 2)
    mul(c, g.i, .93 + .14 * fl)
    x, y, z = L[:, 0], L[:, 1], L[:, 2] - g.p["H"] / 2
    top = np.abs(g.n[:, 2]) > .7
    c.h[g.i] += .00016 * np.sin(z * 900) * ~top                                                                # flutes telegraph through the liner
    seam = np.exp(-(y / .0018) ** 2) * top
    c.h[g.i] -= .0022 * seam
    tape = (np.abs(y) < .026) & (top | ((np.abs(g.n[:, 0]) > .7) & (np.abs(z) > g.p["H"] / 2 - .055)))
    c.h[g.i] += .0003 * tape
    esd = p["kind"] == "esd"
    c.blend(g.i, lin("a8556e") if esd else lin("8c6236"), (.80 if esd else .55) * tape, .28)
    mul(c, g.i, 1 - .55 * seam)
    e = g.edge
    c.blend(g.i, base * 1.45, .55 * e * smooth(.42, .6, fbm(q, 26, 3, 14)), .95)                                # fibres raised on the corners
    c.blend(g.i, lin("6c5234") if not esd else lin("6f6c72"), .35 * smooth(.55, .82, fbm(q, 5, 4, 6)) * smooth(.05, -.12, z))
    ding = smooth(.70, .76, fbm(q, 9, 3, 21))
    c.h[g.i] -= .0014 * ding
    mul(c, g.i, 1 - .12 * ding)
    shade(c, g, .75)


def plastic(c, g):
    m = mains(c, g)
    fill(c, g, lin(g.p.get("col", "33383d")) * (.92 + .16 * g.rg.random()), .52, 0, m)
    c.h[g.i] += .00020 * (fbm(g.q, 420, 2, 4) - .5) * m
    mul(c, g.i, .90 + .2 * fbm(g.q, 3, 4, 2))
    light = np.minimum(lin(g.p.get("col", "33383d")) * 2.0 + .07, .8)
    w = np.clip(g.edge * smooth(.40, .62, fbm(g.q, 19, 4, 4)) + .55 * smooth(.71, .77, fbm(g.q, (5, 24, 24), 4, 44)), 0, 1) * m
    c.blend(g.i, light, .55 * w, .68)
    c.blend(g.i, DUST, .20 * smooth(.48, .8, fbm(g.q, 6, 4, 8)) * m, .85)
    c.blend(g.i, lin("171512"), np.clip(1.0 * g.cav, 0, .5))


def painted(c, g):
    m = mains(c, g)
    q, col = g.q, lin(g.p.get("col", "4b5340"))
    fill(c, g, col, .58, 0, m)
    mul(c, g.i, .90 + .2 * fbm(q, 2.2, 4, 2))
    if g.p.get("cont"):
        L = g.L
        run = fbm(q, (17, 17, .9), 3, 8) * (np.abs(g.n[:, 2]) < .6)
        c.blend(g.i, lin("6b4a30"), .40 * smooth(.62, .80, run) * smooth(1.4, .2, L[:, 2]) * m, .8)
        c.blend(g.i, col * .55, .5 * smooth(.55, .8, run) * m)
        c.blend(g.i, lin("7a4527"), .75 * smooth(.62, .72, fbm(q, 9, 5, 13)) * smooth(.30, .05, np.minimum(L[:, 2], 2.0 - L[:, 2] + .12)) * (1 - .8 * np.clip(g.n[:, 2], 0, 1)) * m, .86, 0)
        c.blend(g.i, lin("7c8070"), .22 * smooth(.35, .8, fbm(q, 1.4, 3, 19)) * np.clip(g.n[:, 2], 0, 1) * m)
        c.blend(g.i, lin("5a6250"), .5 * smooth(.70, .76, fbm(q, (4, 4, 22), 4, 31)) * m, .7)                   # long scrapes from handling


def _coat(c, g, col, m, lid=None):
    q = g.q
    fill(c, g, col, .44, 0, m)
    mul(c, g.i, .92 + .16 * fbm(q, 3, 4, 2))


def drum(c, g):
    L, q, p = g.L, g.q, g.p
    m = mains(c, g)
    a = np.arctan2(L[:, 1], L[:, 0])
    _coat(c, g, lin(p["col"]), m)
    H, r = p["H"], p["r"]
    e = .9 / c.g["density"]                                        # painted edges are as soft as one texel, or they show as stairs
    ge, le = lambda z: smooth(z - e, z + e, L[:, 2]), lambda z: smooth(z + e, z - e, L[:, 2])
    lid = np.maximum(ge(H - .036), ge(H * .755) * le(H * .905) * (H > .6))
    c.blend(g.i, lin(p["lid"]) * (.9 + .2 * g.rg.random()), lid * m, .46)
    scr = smooth(.72, .77, fbm(q, (22, 22, 5), 4, 41)) * m
    c.blend(g.i, lin("8b8c88"), .55 * scr, .4, .6)
    chime = ((L[:, 2] > H - .013) & (np.hypot(L[:, 0], L[:, 1]) > r - .012)) | (L[:, 2] < .012)
    c.blend(g.i, lin("77787a"), .75 * (chime & m) * smooth(.40, .60, fbm(q, 26, 4, 5)), .42, .9)
    c.blend(g.i, lin("6e4024"), .55 * smooth(.64, .74, fbm(q, 24, 5, 15)) * np.clip(chime + .5 * smooth(.08, .0, L[:, 2]), 0, 1) * m, .85, 0)
    hoop = sum(np.exp(-((L[:, 2] - H * h) / .008) ** 2) for h in (.335, .665)) if H > .6 else 0
    c.blend(g.i, lin("8f9090"), .60 * hoop * smooth(.45, .62, fbm(q, 17, 4, 25)) * m, .4, .8)
    for _ in range(3):                                             # oil that ran from the bungs, dark and glossy
        a0, ln, w = g.rg.uniform(-3, 3), g.rg.uniform(.12, .5) * H, g.rg.uniform(.012, .028)
        d = np.abs((a - a0 + .10 * fbm(L, (2, 2, 5), 2, 6) + math.pi) % math.tau - math.pi) * r
        s = np.exp(-(d / w) ** 2) * smooth(H - ln, H - .6 * ln, L[:, 2]) * (np.abs(g.n[:, 2]) < .6)
        c.blend(g.i, lin("0d0b08"), .70 * s * m, .16)
    bx = r * .70
    d = np.hypot(L[:, 0] - bx, L[:, 1])
    c.blend(g.i, lin("0f0c08"), .75 * smooth(.13, .05, d + .05 * fbm(q, 22, 3, 7)) * (g.n[:, 2] > .7), .14)
    c.blend(g.i, DUST, .16 * smooth(.45, .75, fbm(q, 6, 4, 9)) * m, .8)


def can(c, g):
    m = mains(c, g)
    q = g.q
    _coat(c, g, lin(g.p["col"]) * (.88 + .24 * g.rg.random()), m)
    w = g.edge * smooth(.44, .62, fbm(q, 25, 4, 4))
    c.blend(g.i, lin("8d8c86"), .8 * w * m, .40, .9)
    c.blend(g.i, lin("8b8c88"), .55 * smooth(.71, .76, fbm(q, (9, 26, 26), 4, 41)) * m, .45, .7)
    c.blend(g.i, lin("6e4024"), .5 * smooth(.68, .76, fbm(q, 24, 5, 15)) * smooth(.12, 0, g.L[:, 2]) * m, .85)
    c.blend(g.i, lin("120d08"), .45 * smooth(.16, .03, np.hypot(g.L[:, 0] - .15, g.L[:, 1] * 1.3)) * smooth(.12, .40, g.L[:, 2]) * m, .2)
    c.blend(g.i, DUST, .22 * smooth(.45, .75, fbm(q, 6, 4, 9)) * m, .8)


def bladder(c, g):
    m = mains(c, g) | True
    q, L = g.q, g.L
    rub = c.g["mat"][g.i] == (c.g["mats"].index("rubber") if "rubber" in c.g["mats"] else -1)
    i = g.i[rub]
    c.blend(i, lin("24272a"), 1, .74)
    x = L[rub, 0]
    a = np.arctan2(L[rub, 1], L[rub, 2] - g.p["zc"])
    for s in (-.36, 0, .36):                                       # overlapped fabric splices round the body and one along it
        d = np.abs(x - s) - .030
        c.h[i] += .0016 * (1 - smooth(-.002, .002, d))
        mul(c, i, 1 - .35 * np.exp(-(d / .004) ** 2) + .10 * (d < 0))
    d = np.abs((a - 2.2 + math.pi) % math.tau - math.pi) * g.p["ro"] - .030
    c.h[i] += .0016 * (1 - smooth(-.002, .002, d))
    mul(c, i, 1 - .35 * np.exp(-(d / .004) ** 2))
    c.h[i] += .00030 * np.sin(x * 640) * np.sin(a * g.p["ro"] * 640)
    c.blend(i, lin("5a574f"), .18 * smooth(.42, .78, fbm(q[rub], 2.6, 5, 3)) * (.45 + .55 * np.clip(-g.n[rub, 2] + .6, 0, 1)), .9)
    c.blend(i, lin("55534d"), .28 * smooth(.68, .75, fbm(q[rub], (4, 15, 15), 4, 9)), .85)
    c.blend(i, lin("8a2418"), .9 * smooth(.022 + 1 / c.g["density"], .022 - 1 / c.g["density"], np.abs(np.abs(x) - .60)), .7)                                        # red class band near each shoulder


def hose(c, g):
    rub = c.g["mat"][g.i] == (c.g["mats"].index("rubber") if "rubber" in c.g["mats"] else -1)
    i = g.i[rub]
    a = np.arctan2(g.L[rub, 1], g.L[rub, 0])
    s = np.sin(a * 58)
    c.h[i] += .0011 * smooth(-.2, .6, s)
    mul(c, i, .78 + .40 * smooth(-.4, .6, s))


def pallet463(c, g):
    m, q, L = mains(c, g), g.q, g.L
    fill(c, g, "a7abae", .46, .85, m)
    mul(c, g.i, .84 + .3 * fbm(q, (1.2, 3, 3), 4, 2))
    top = g.n[:, 2] > .8
    inner = np.minimum(g.p["L"] / 2 - .052 - np.abs(L[:, 0]), g.p["W"] / 2 - .052 - np.abs(L[:, 1]))
    c.blend(g.i, lin("6f7375"), .55 * (inner < 0) * m, .5, .9)
    for k in range(3):                                             # scratches from sliding on roller conveyors: along, across and skewed
        r_ = q @ np.array([[math.cos(k * .5), -math.sin(k * .5), 0], [math.sin(k * .5), math.cos(k * .5), 0], [0, 0, 1]], np.float32)
        c.blend(g.i, lin("d8dadb"), .55 * smooth(.70, .76, fbm(r_, (1.6, 110, 10) if k else (110, 1.6, 10), 3, 40 + k)) * top * m, .34, 1)
    c.blend(g.i, lin("6a655c"), .30 * smooth(.50, .80, fbm(q, 3.5, 5, 9)) * m, .8, .2)
    c.blend(g.i, lin("3c3a36"), .45 * np.exp(-(np.abs(inner) / .006) ** 2) * top, .8, 0)
    rx = np.minimum(np.abs(((L[:, 0] + .96 + .06) % .12) - .06), 9)
    d = np.hypot(rx, np.abs(inner - .016))
    c.h[g.i] += .0008 * (1 - smooth(.0025, .0055, d)) * top * m
    mul(c, g.i, 1 - .3 * np.exp(-((d - .006) / .0014) ** 2) * top)


def strap(c, g):
    col, L = lin(g.p["col"]), g.L
    w = g.p["w"]
    s, y = L[:, 0] + g.p["s0"], L[:, 1]
    fill(c, g, col, .88)
    k = np.sin(s * math.tau / .0068 + np.sign(np.sin(y * math.tau / .012)) * 1.57)                               # twill
    c.h[g.i] += .00034 * k
    mul(c, g.i, .92 + .12 * k)
    e = np.abs(np.abs(y) - w * .40)
    c.blend(g.i, np.minimum(col * 2.2 + .05, .85), .55 * (e < .0022), .85)
    c.h[g.i] -= .0004 * (np.abs(np.abs(y) - w * .46) < .0016)
    c.blend(g.i, lin("4c4436"), .40 * smooth(.45, .75, fbm(np.stack([s, y, y * 0], 1) + g.seed * 3.1, (5, 22, 1), 4, 5)), .92)
    c.blend(g.i, np.minimum(col * 1.6 + .04, .8), .35 * g.edge * smooth(.4, .6, fbm(g.q, 60, 3, 9)))
    shade(c, g, .6)


def band(c, g):
    fill(c, g, "8b8f93", .34, 1)
    mul(c, g.i, .80 + .34 * fbm(np.stack([g.L[:, 0] + g.seed, g.L[:, 1], g.L[:, 2]], 1), (3, 200, 200), 3, 3))
    c.blend(g.i, lin("6d4a30"), .35 * smooth(.6, .78, fbm(g.q, 24, 4, 6)), .8, .2)


def seal(c, g):
    zinc(c, g)


def cord(c, g, col=None):
    base = lin(col or g.p.get("col") or "756b49")
    L, r = g.L, g.p["r"]
    s = L[:, 0] + g.p.get("s0", 0)
    a = np.arctan2(L[:, 2], L[:, 1])
    t = a * 3 + s * math.tau / (r * 7.5)                            # three-strand lay
    v = np.abs(np.sin(t / 2))
    y = np.sin(t * 4 + s * 900)
    fill(c, g, base, .90)
    c.h[g.i] += r * .13 * v + r * .02 * y
    mul(c, g.i, (.52 + .56 * v) * (.94 + .10 * y))
    c.blend(g.i, lin("40382b"), .40 * smooth(.45, .78, fbm(np.stack([s, a * r, a * 0], 1) + g.seed * 1.9, (6, 30, 1), 4, 5)))
    shade(c, g, .5)


def knot(c, g):
    fill(c, g, "6c6243", .92)
    t = np.sin(np.arctan2(g.L[:, 2], g.L[:, 1]) * 1.0 + g.L[:, 0] / g.p["r"] * 5.2)
    c.h[g.i] += .0011 * np.abs(t)
    mul(c, g.i, .58 + .52 * np.abs(t))
    shade(c, g, .6)


def sleeve(c, g):
    fill(c, g, g.p["col"], .90)
    k = np.sin((g.L[:, 0]) * math.tau / .010)
    c.h[g.i] += .0005 * k
    mul(c, g.i, .88 + .16 * k)
    c.blend(g.i, lin("75705f"), .35 * smooth(.5, .75, fbm(g.q, 24, 4, 5)))


def chain(c, g):
    fill(c, g, "85806c", .42, 1)
    x = np.abs(g.L[:, 0])
    mul(c, g.i, .72 + .3 * fbm(g.q, 60, 3, 2))
    c.blend(g.i, lin("c0bdb2"), .6 * smooth(.014, .026, x), .28, 1)                                               # polished where links bear
    c.blend(g.i, lin("51361f"), .45 * smooth(.55, .75, fbm(g.q, 70, 3, 6)), .8, .2)


def forged(c, g):
    m = mains(c, g)
    fill(c, g, g.p["col"], .52, 0, m)
    c.h[g.i] += .0004 * (fbm(g.q, 180, 3, 3) - .5)
    mul(c, g.i, .86 + .26 * fbm(g.q, 26, 3, 2))
    c.blend(g.i, lin("8a8780"), .80 * np.clip(.30 * g.edge * smooth(.45, .60, fbm(g.q, 50, 3, 3)) + smooth(.60, .68, fbm(g.q, 38, 4, 7)), 0, 1) * m, .38, .95)
    c.blend(g.i, lin("55351f"), .4 * smooth(.62, .76, fbm(g.q, 55, 4, 9)) * m, .82, .1)


def rope(c, g):
    fill(c, g, "a48a5c", .92)
    t = np.sin((g.L[:, 1] * 1.0 + g.L[:, 2]) * 420)
    c.h[g.i] += .0008 * t
    mul(c, g.i, .78 + .24 * t)


def plain(c, g):
    pass


LOOKS = {"board": board, "block": board, "ply": ply, "sack": sack, "rebar": rebar, "wire": wire, "conduit": conduit, "mill": mill, "billet": billet, "coil": coil, "zinc": zinc, "seal": seal, "ingot": ingot, "extrusion": extrusion,
         "carton": carton, "plastic": plastic, "painted": painted, "drum": drum, "can": can, "bladder": bladder, "hose": hose, "pallet463": pallet463, "strap": strap, "band": band, "cord": cord, "knot": knot, "sleeve": sleeve,
         "chain": chain, "forged": forged, "ropehandle": rope, "plain": plain}
