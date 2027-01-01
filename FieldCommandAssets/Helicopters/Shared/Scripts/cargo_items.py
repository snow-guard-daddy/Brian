"""The things that make up the loads. Every item stands on z = 0 at its own centre, with its length along X, unless it says otherwise."""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from cargo_kit import (Item, R, T, blob, chain, cord, jitter, label, lib, link, loop_round, merge, region, ribbon, set_verts, tag, text, verts)
from fc import kit as K
from fc.model import BARE, DARK, RUBBER, SCREEN, SEAL, WEB, WOOD, YELLOW, RED, GREEN, REDPAINT, COPPER

V = Vector
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY = (-1, 0, 0), (0, -1, 0)


def rng(seed):
    return random.Random(seed * 7919 + 13)


def extrude(profile, L, mat=0, x0=None, taper=None):
    """Solid bar: (y, z) profile along X."""
    x0 = -L / 2 if x0 is None else x0
    return K.loft([[(x0 + L * t, y, z) for y, z in profile] for t in (0, 1)], mat)


def hollow(outer, inner, L, mat=0, depth=.16):
    """Tube along X with real wall thickness, bored `depth` deep from both ends (nobody can see farther in), right through when it is short."""
    n = len(outer)
    ring = lambda x, lp: [(x, *p) for p in lp]
    thru = depth * 2 >= L * .9
    vs = ring(-L / 2, outer) + ring(L / 2, outer) + ring(-L / 2, inner) + ring(L / 2, inner) + ([] if thru else ring(-L / 2 + depth, inner) + ring(L / 2 - depth, inner))
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [(i, j, n + j, n + i), (j, i, 2 * n + i, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i)]
        fs += [(2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j)] if thru else [(2 * n + j, 2 * n + i, 4 * n + i, 4 * n + j), (3 * n + i, 3 * n + j, 5 * n + j, 5 * n + i)]
    if not thru:
        fs += [tuple(range(4 * n, 5 * n)), tuple(range(5 * n, 6 * n))[::-1]]
    return K.new_obj("tube", vs, fs, mat)


def circle(r, n, cy=0.0, cz=0.0, ph=0.0):
    return [(cy + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(0, math.tau, n, endpoint=False) + ph]


def rect(w, h, r=0.0, seg=1, z0=0.0):
    p = [(-w / 2, z0), (w / 2, z0), (w / 2, z0 + h), (-w / 2, z0 + h)]
    return K.round_poly(p, r, seg) if r else p


# ---------------------------------------------------------------- timber
def board(L, W, H, seed=0, ch=.0025, look="board", warp=.0012, set="cargo_a", secs=2, nails=(), stain=0.0, **p):
    """Sawn board with softened edges, a little warp and uneven ends."""
    q = rng(seed)
    prof = [(-W / 2 + ch, 0), (W / 2 - ch, 0), (W / 2, ch), (W / 2, H - ch), (W / 2 - ch, H), (-W / 2 + ch, H), (-W / 2, H - ch), (-W / 2, ch)]
    xs = np.linspace(-L / 2, L / 2, secs)
    loops = []
    for i, x in enumerate(xs):
        e = i in (0, secs - 1)
        dy, dz, sk = (q.uniform(-warp, warp), q.uniform(-warp, warp) if not e else 0, q.uniform(-.004, .004) if e else 0)
        loops.append([(x + sk * y / W + (q.uniform(-.0015, .0015) if e else 0), y + dy, z + dz) for y, z in prof])
    return Item(K.loft(loops, 0), "wood", look, set, seed, nails=[list(n) for n in nails], stain=stain, **p)


def pallet_wood(v=0):
    """1200 x 1000 x 144 mm four-way block pallet: seven deck boards on three stringers, nine blocks, three skids."""
    q, it = rng(40 + v), []
    ys = [-.4275, -.285, -.1425, 0, .1425, .285, .4275]
    bl = (-.525, 0, .525)
    for i, y in enumerate(ys):
        w = .145 if i in (0, 6) else .118
        nails = [(x + dx, dy) for x in bl for dx in (-.03, .03) for dy in ((-.035, .035) if x else (-.035, .035))]
        it.append((board(1.2 - q.uniform(0, .004), w, .022, 100 + v * 50 + i, set="cargo_equip", nails=nails, stain=q.uniform(0, .5)), T((q.uniform(-.002, .002), y, .122)) @ R(q.uniform(-.25, .25))))
    for i, x in enumerate(bl):
        it.append((board(1.0, .145, .022, 120 + v * 50 + i, set="cargo_equip", stain=.3), T((x, 0, .0998)) @ R(90)))
        for j, y in enumerate((-.4275, 0, .4275)):
            it.append((board(.145 if x else .145, .145 if y else .12, .078, 130 + v * 50 + i * 3 + j, .003, "block", set="cargo_equip", stain=.4), T((x, y, .0219))))
    for j, y in enumerate((-.4275, 0, .4275)):
        it.append((board(1.2, .145 if y else .12, .022, 145 + v * 50 + j, set="cargo_equip", nails=[(x + dx, dy) for x in bl for dx in (-.035, .035) for dy in (-.03, .03)], stain=.8), T((0, y, 0))))
    a = merge(it, main="wood", set="cargo_equip", fixed=True)
    for y, s in ((.5005, 1), (-.5005, -1)):                      # stamps on the corner blocks
        a.regions.append(region("none", (-9,) * 3, (-9,) * 3, decals=[text("IPPC", (-.525 * s, y, .072), (-s, 0, 0), Z, .017, "3a2414"), text("HT 4417", (-.525 * s, y, .045), (-s, 0, 0), Z, .013, "3a2414")]))
    return a


def dunnage(L=1.1, s=.09, seed=0, set="cargo_equip"):
    return board(L, s, s, 300 + seed, .004, "board", .001, set, stain=.5)


def plywood(L=1.18, W=.98, th=.018, seed=0):
    q = rng(seed + 60)
    a = K.box((0, 0, th / 2), (L + q.uniform(-.003, .003), W + q.uniform(-.003, .003), th))
    dec = [text(["CDX 18MM", "EXTERIOR"], (q.uniform(-.2, .2), q.uniform(-.2, .2), th), X, Y, .05, "5b2a1c", .55)] if seed % 5 == 0 else []
    return Item(a, "wood", "ply", "cargo_a", seed, dec, th=th)


# ---------------------------------------------------------------- construction
def sack(seed=0, L=.580, W=.392, H=.112):
    """Pasted valve sack of cement: pillow with block bottoms, settled under its neighbours."""
    q = rng(seed + 200)
    n, m = 7, 5
    vs, fs = [], []
    f = lambda t, e: math.copysign(abs(t) ** e, t)
    seg = 16
    a = K.superbox((0, 0, H / 2), (L, W, H), 5.2, 0, seg=seg)
    p = verts(a)
    from mathutils import noise
    for i, c in enumerate(p):
        u, w, h = c[0] / (L / 2), c[1] / (W / 2), (c[2] - H / 2) / (H / 2)
        edge = max(abs(u), abs(w))
        c[2] += .007 * noise.noise(V((c[0] * 9 + seed, c[1] * 9, seed * 3.1))) * (1 if h > 0 else .25) - .006 * (h > 0) * (edge > .8)
        c[0] = math.copysign(min(abs(c[0]), L * .478), c[0]) * (1 + .012 * abs(w) * (1 - h * h)) * 1.03 + .005 * noise.noise(V((seed * 2.3, c[1] * 12, c[2] * 14)))   # flat glued ends
        c[1] += .006 * noise.noise(V((c[0] * 10, seed * 1.7, c[2] * 14)))
        p[i] = c
    p[:, 2] = np.maximum(p[:, 2], 0)
    set_verts(a, p)
    top = H + .001
    return Item([a], "cardboard", "sack", "cargo_a", seed, [label("cement", (0, 0, top), X, Y, .46, .28, tol=.02), label("cement_end", (L / 2 + .001, 0, H * .5), Y, Z, .27, .05, tol=.012), label("cement_end", (-L / 2 - .001, 0, H * .5), NY, Z, .27, .05, tol=.012),
                                                                       label("cement_side", (0, W / 2, H * .5), NX, Z, .40, .05, tol=.02), label("cement_side", (0, -W / 2, H * .5), X, Z, .40, .05, tol=.02)])


def sack_layers(layers, start=0, W=.40):
    """Interlocked layers of five sacks on 1.2 (X) x 1.0 (Y). Yields (item, matrix) with z from 0."""
    out = []
    for k in range(layers):
        q, f = rng(start + k), -1 if k % 2 else 1
        for i in range(3):
            out.append(((k * 5 + i), T((-.40 + .40 * i + q.uniform(-.006, .006), f * (.20) + q.uniform(-.008, .008), k * .106)) @ R(90 + q.uniform(-2, 2))))
        for i in range(2):
            out.append(((k * 5 + 3 + i), T((-.30 + .60 * i + q.uniform(-.006, .006), f * -.30 + q.uniform(-.006, .006), k * .106)) @ R(q.uniform(-1.5, 1.5) + 180 * (k % 2))))
    return out


def hexpack(n, d):
    """Centres of n round bars in a bundle, as (y, z) with the lowest bar's underside at 0."""
    pts = []
    for r in range(-6, 7):
        for c in range(-6, 7):
            pts.append((c * d + (r % 2) * d / 2, r * d * .872))
    pts.sort(key=lambda p: (round(math.hypot(*p), 4), math.atan2(p[1], p[0])))
    pts = pts[:n]
    z = min(p[1] for p in pts) - d / 2
    return [(y, w - z) for y, w in pts]


def rebar_bundle(L=1.98, n=19, d=.016, seed=0, set="cargo_a"):
    q, o, pts = rng(seed + 500), [], hexpack(n, .0172)
    it = []
    for i, (y, z) in enumerate(pts):
        dl = q.uniform(-.018, .018)
        xs = np.linspace(-L / 2 + dl, L / 2 + dl * .3, 4)
        b = K.pipe([(x, y + (q.uniform(-.0012, .0012) if 0 < k < 3 else 0), z + (q.uniform(-.001, .001) if 0 < k < 3 else 0)) for k, x in enumerate(xs)], d / 2, 6, 0)
        it.append((Item(b, "steel", "rebar", set, seed * 40 + i, axis=[y, z]), Matrix()))
    a = merge(it)
    return tie(a, (-L * .36, -L * .02, L * .34), .0022, set)


def tie(item, xs, r, set, mat=BARE):
    """Twisted wire ties round a bundle that runs along X."""
    from cargo_kit import tris_of
    t, extra = tris_of(item.ob), []
    for x in xs:
        lp = loop_round(t, "x", x, r, r + .0004, 60, .004)
        o = K.pipe([p for p, _ in lp] + [lp[0][0]], r, 4, mat)
        top = max(lp, key=lambda q: q[0].z + abs(q[0].y) * .1)[0]
        extra += [o, K.pipe([top, top + V((.004, .010, .012)), top + V((.010, .020, .014)), top + V((.012, .030, .010))], r * 1.3, 4, mat)]
    return merge([(item, Matrix()), (Item(extra, item.main, "wire", set), Matrix())])


def conduit(L=1.96, r=.025, th=.003, seed=0, bell=True):
    """Electrical conduit with a belled socket at one end."""
    a = [hollow(circle(r, 14, 0, r), circle(r - th, 14, 0, r), L)]
    if bell:
        b = hollow(circle(r + .0035, 14, 0, r), circle(r - .0003, 14, 0, r), .075)
        a.append(K.transform(b, T((L / 2 - .02, 0, 0))))
    return Item(a, "plastic", "conduit", "cargo_a", seed, [text("HEAVY DUTY 50MM  EN 61386  LOT %d" % (4100 + seed), (0, 0, 2 * r), X, Y, .012, "3a2a18", .8, tol=.01)], r=r)


def conduit_bundle(n=10, r=.025, L=1.96, seed=0):
    q = rng(seed + 90)
    it = [(conduit(L, r, .003, seed * 20 + i, i % 2 == 0), T((q.uniform(-.012, .012), y, z - r)) @ R(180 * (i % 2)) ) for i, (y, z) in enumerate(hexpack(n, 2 * r + .0005 + .003))]
    return merge(it)


# ---------------------------------------------------------------- steel
def ibeam(L, h=.20, b=.10, tw=.0056, tf=.0085, rf=.010, seed=0, set="cargo_b", mark=None):
    """Rolled I-section with root fillets, standing on its flange."""
    half = [(b / 2, 0), (b / 2, tf), (tw / 2 + rf, tf), (tw / 2 + rf * .3, tf + rf * .3), (tw / 2, tf + rf), (tw / 2, h - tf - rf), (tw / 2 + rf * .3, h - tf - rf * .3), (tw / 2 + rf, h - tf), (b / 2, h - tf), (b / 2, h)]
    prof = half + [(-y, z) for y, z in reversed(half)]
    o = extrude(prof, L)
    dec = [text(mark or "IPE %d  S355" % round(h * 1000), (L * .12, -tw / 2 - .0002, h / 2), X, Z, .034, "d8d4c6", .85, tol=.006), text(mark or "IPE %d  S355" % round(h * 1000), (-L * .12, tw / 2 + .0002, h / 2), NX, Z, .034, "d8d4c6", .85, tol=.006)]
    return Item(o, "steel", "mill", set, seed, dec, tone=0)


def plate(L, W, th, seed=0, mark="S355  12X1150X980"):
    q = rng(seed + 700)
    o = K.box((0, 0, th / 2), (L, W, th), .0012, 0, seg=1)
    return Item(o, "steel", "mill", "cargo_b", seed, [text([mark, "HT %d" % (40218 + seed * 7)], (q.uniform(-.1, .1), q.uniform(-.1, .1), th), X, Y, .045, "d8d4c6", .8)], tone=1)


def coil(ro=.42, ri=.25, w=.28, seed=0):
    """Strip coil, eye to the sky, with telescoped wraps and a loose tail held by the bands."""
    prof = [(ri, .004), (ri + .004, 0)]
    q = rng(seed + 3)
    steps = np.linspace(ri + .025, ro - .015, 3)
    for r in steps:
        prof.append((r, q.uniform(0, .004)))
    prof += [(ro - .003, 0), (ro, .003), (ro, w - .003), (ro - .003, w)] + [(r, w + q.uniform(-.004, .003)) for r in steps[::-1]] + [(ri + .004, w), (ri, w - .004)]
    o = [K.lathe(prof, (0, 0, 0), Z, 52, 0)]
    tail = [((ro + .0018) * math.cos(a), (ro + .0018) * math.sin(a), w / 2) for a in np.linspace(.35, 1.35, 9)]
    o.append(K.sweep([(-.0012, -w / 2 + .003), (.0012, -w / 2 + .003), (.0012, w / 2 - .003), (-.0012, w / 2 - .003)], tail, 0))
    it = [(Item(o, "steel", "coil", "cargo_b", seed, [label("steeltag", (0, -ro - .001, w * .5), X, Z, .20, .14, tol=.05)], ri=ri, ro=ro), Matrix())]
    for k in range(4):                                             # bands through the eye
        a = math.radians(20 + 90 * k)
        d = V((math.cos(a), math.sin(a), 0))
        e, c = .0009, .006
        z0, z1 = -.0006, w + .0045
        prof2 = K.round_poly([(ri - e, z0), (ro + e + .001, z0), (ro + e + .001, z1), (ri - e, z1)], c * .5, 1)
        n = len(prof2)
        pn = []
        for i, (r, z) in enumerate(prof2):
            g = V((prof2[(i + 1) % n][0] - prof2[i - 1][0], prof2[(i + 1) % n][1] - prof2[i - 1][1]))
            pn.append((d * r + V((0, 0, z)), (d * g.y + V((0, 0, -g.x))).normalized()))
        ob, reg = ribbon(pn, d.cross(V(Z)), .032, .0012, "band_c", look="band", step=.12)
        it.append((Item(ob, "steel", set="cargo_b", regions=reg), Matrix()))
        s = d * (ro + .003) + V((0, 0, w * .62))
        it.append((Item(K.box(s, (.005, .040, .050), .001, 0, R(math.degrees(a)).to_3x3(), 1), "steel", "seal", "cargo_b", k), Matrix()))
    return merge(it)


def billets(L=1.14, ny=4, nz=3, s=.06, seed=0):
    q, it = rng(seed + 20), []
    prof = K.round_poly([(-s / 2, 0), (s / 2, 0), (s / 2, s), (-s / 2, s)], .007, 1)
    for j in range(nz):
        for i in range(ny):
            o = extrude(prof, L + q.uniform(-.012, .012))
            it.append((Item(o, "steel", "billet", "cargo_b", seed * 30 + j * ny + i, end="2f6ea8"), T((q.uniform(-.008, .008), (i - (ny - 1) / 2) * (s + .0008), j * (s + .0006)))))
    return merge(it)


# ---------------------------------------------------------------- aluminium
def ingot(seed=0, L=.70):
    """Remelt ingot: trapezoid with stepped ends that key into the next layer, brand cast into the top."""
    def sec(w0, w1, h, z=0):
        c = .010
        return [(-w0 / 2 + c, z), (w0 / 2 - c, z), (w0 / 2, z + c), (w1 / 2, h - c * .8), (w1 / 2 - c, h), (-w1 / 2 + c, h), (-w1 / 2, h - c * .8), (-w0 / 2, z + c)]
    rows = [(-L / 2, .090, .070, .062, .012), (-L / 2 + .014, .110, .088, .0765, 0), (L / 2 - .014, .110, .088, .0765, 0), (L / 2, .090, .070, .062, .012)]
    o = K.loft([[(x, y, z) for y, z in sec(a, b, h, zz)] for x, a, b, h, zz in rows], 0)
    return Item(o, "aluminum", "ingot", "cargo_b", seed, L=L)


def ingot_layers(layers, start=0, pitch=.0772):
    """Square 0.70 m layers of six, each turned against the one below, every second ingot upside down as cast bundles are."""
    out = []
    for k in range(layers):
        q = rng(start * 31 + k)
        for i in range(6):
            m = T((q.uniform(-.004, .004), (i - 2.5) * .1168 + q.uniform(-.0015, .0015), 0)) @ R(q.uniform(-.5, .5))
            if i % 2 and k:
                m = m @ T((0, 0, .0766)) @ R(180, "X")
            out.append((start * 100 + k * 6 + i, T((0, 0, k * pitch)) @ R(90 * (k % 2)) @ m))
    return out


def extrusion(kind, L, seed=0):
    if kind == "box":
        o = hollow(K.round_poly(rect(.05, .05), .002, 1), K.round_poly([(-.022, .003), (.022, .003), (.022, .047), (-.022, .047)], .001, 1), L)
    elif kind == "tube":
        o = hollow(circle(.025, 14, 0, .025), circle(.022, 14, 0, .025), L)
    elif kind == "channel":
        w, h, t = .06, .032, .0035
        o = extrude([(-w / 2, 0), (w / 2, 0), (w / 2, h), (w / 2 - t, h), (w / 2 - t, t), (-w / 2 + t, t), (-w / 2 + t, h), (-w / 2, h)], L)
    elif kind == "angle":
        w, t = .045, .004
        o = extrude([(-w / 2, 0), (w / 2, 0), (w / 2, t), (-w / 2 + t, t), (-w / 2 + t, w), (-w / 2, w)], L)
    else:                                                          # T-slot profile, 40 x 40
        a, s, g, d, c = .020, .0041, .0085, .0125, .0065
        q = [(a, -a), (a, -s), (a - .0045, -s), (a - .0045, -g), (a - d, -c * .6), (a - d, c * .6), (a - .0045, g), (a - .0045, s), (a, s)]
        out = []
        for k in range(4):
            cs, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
            out += [(y * cs - z * sn, y * sn + z * cs + a) for y, z in q]
        o = extrude(out, L)
    return Item(o, "aluminum", "extrusion", "cargo_b", seed)


EXTR = {"box": (.0508, .0504), "tube": (.0505, .0502), "tslot": (.0405, .0402)}


def extrusion_stack(kind, ny, nz, L, seed=0):
    q, (dy, dz), it = rng(seed + 11), EXTR[kind], []
    for j in range(nz):
        for i in range(ny):
            it.append((extrusion(kind, L + q.uniform(-.006, .006), seed * 50 + j * ny + i), T((q.uniform(-.010, .010), (i - (ny - 1) / 2) * dy, j * dz))))
    return merge(it)


def channel_stack(n, L, seed=0):
    """Nested U-channels, open side down."""
    q = rng(seed + 12)
    return merge([(extrusion("channel", L + q.uniform(-.006, .006), seed * 50 + i), T((q.uniform(-.01, .01), 0, .032 + i * .0041)) @ R(180, "X")) for i in range(n)])


# ---------------------------------------------------------------- food
def carton(L, W, H, seed=0, kind="ration", bulge=.0022, set="cargo_a", main="cardboard", **p):
    """Glued shipping carton with bulged sides, taped flaps and knocked corners."""
    q = rng(seed + 900)
    n = 3
    bm_pts = lambda u, v: (1 - u * u) * (1 - v * v) * bulge
    a = K.box((0, 0, H / 2), (L, W, H), .0035, 0, seg=1)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(a.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > min(W, H) * .75], cuts=1, use_grid_fill=True)
    bm.to_mesh(a.data)
    bm.free()
    p_ = verts(a)
    for i, c in enumerate(p_):
        u, w, h = c[0] / (L / 2), c[1] / (W / 2), (c[2] - H / 2) / (H / 2)
        c[0] += (1 if u > 0 else -1) * (abs(u) > .95) * bm_pts(w, h)
        c[1] += (1 if w > 0 else -1) * (abs(w) > .95) * bm_pts(u, h)
        if h > .9:
            c[2] -= .0025 * (abs(w) < .3)
        if abs(u) > .95 and abs(w) > .9 and abs(h) > .9 and q.random() < .35:
            c *= np.array([1 - .010, 1 - .012, 1 - .010 * (h > 0)])
        p_[i] = c
    set_verts(a, p_)
    dec = []
    for s in (1, -1):
        dec.append(label(kind, (s * (L / 2 + bulge), 0, H * .52), (0, s, 0), Z, W * .86, H * .80, tol=.008, seed=seed))
        dec.append(label(kind + "_side", (0, s * (W / 2 + bulge), H * .52), (-s, 0, 0), Z, L * .88, H * .80, tol=.008, seed=seed))
    return Item(a, main, "carton", set, seed, dec, L=L, W=W, H=H, kind=kind, **p)


def food_crate(seed=0, L=.592, W=.394, H=.30):
    """Slatted produce crate with corner posts; the goods inside are covered by a lid."""
    q, it = rng(seed + 77), []
    n = 0
    def b(l, w, h, m, **k):
        nonlocal n
        n += 1
        it.append((board(l, w, h, seed * 60 + n + 2000, .0018, stain=q.uniform(0, .25), warp=.0008, **k), m))
    for i in range(3):
        z = .012 + i * (H - .024 - .085) / 2
        for s in (1, -1):
            b(L, .085, .010, T((0, s * (W / 2 - .005), z + .0425)) @ R(90 * s, "X") @ T((0, 0, -.005)), nails=[(e * (L / 2 - .02), d) for e in (1, -1) for d in (-.02, .02)])
            b(W - .021, .085, .010, T((s * (L / 2 - .008), 0, z + .0425)) @ R(90) @ R(90 * -s, "X") @ T((0, 0, -.005)))
    for sx in (1, -1):
        for sy in (1, -1):
            b(H - .03, .028, .028, T((sx * (L / 2 - .029), sy * (W / 2 - .026), H / 2)) @ R(90, "Y") @ T((0, 0, -.014)))
    for i in range(4):
        b(L + .004, .088, .011, T((0, (i - 1.5) * .100, H - .012)), nails=[(e * (L / 2 - .02), d) for e in (1, -1) for d in (-.025, .025)])
        if i in (0, 1, 2, 3):
            b(L, .090, .010, T((0, (i - 1.5) * .100, 0)))
    a = merge(it)
    a.regions.append(region("none", (-9,) * 3, (-9,) * 3, decals=[text("RATIONS", (0, W / 2, .155), NX, Z, .042, "1f4a2a", .85), text("RATIONS", (0, -W / 2, .155), X, Z, .042, "1f4a2a", .85),
                                                                 text("LOT %d" % (7100 + seed * 13), (L / 2 - .003, 0, .155), Y, Z, .030, "1f4a2a", .85, tol=.006), text("THIS SIDE UP", (0, 0, H - .001), X, Y, .030, "1f4a2a", .7)]))
    return a


def water_can(seed=0):
    """20 L plastic water can, 0.35 x 0.17 x 0.47."""
    L, W = .345, .168
    def lp(z, sx, sy, r):
        return [(x * 1.0, y, z) for x, y in K.round_poly([(-L / 2 * sx, -W / 2 * sy), (L / 2 * sx, -W / 2 * sy), (L / 2 * sx, W / 2 * sy), (-L / 2 * sx, W / 2 * sy)], r, 2)]
    rows = [(0, .93, .88, .030), (.008, .985, .97, .034), (.05, 1, 1, .036), (.055, .985, .97, .036), (.075, .985, .97, .036), (.080, 1, 1, .036), (.335, 1, 1, .036), (.375, .97, .95, .036), (.395, .88, .82, .034)]
    o = [K.loft([lp(*r) for r in rows], 0)]
    o += [K.pipe([(-.115, y, .388), (-.105, y, .432), (-.085, y, .446), (.040, y, .446), (.058, y, .432), (.065, y, .388)], .0125, 6, 0) for y in (-.050, .0, .050)]
    o += [K.cyl((.125, 0, .383), (.125, 0, .415), .040, .038, 14, 0, 0), K.lathe([(0, 0), (.042, 0), (.044, .004), (.044, .032), (.040, .036), (0, .036)], (.125, 0, .412), Z, 16, SEAL)]
    o += [K.cyl((-.140, .045, .385), (-.140, .045, .405), .013, seg=10, bev=.002, mat=SEAL)]
    s = [(1, X), (-1, NX)]
    dec = [text("WATER", (0, -e * W / 2, .215), r, Z, .062, "dfe6ea", .75, tol=.006) for e, r in s] + [text("20 L POTABLE ONLY", (0, -e * W / 2, .150), r, Z, .018, "dfe6ea", .7, tol=.006) for e, r in s]
    return Item(o, "blue", "plastic", "cargo_a", seed, dec, col="2f6d9e")


# ---------------------------------------------------------------- oil
def drum(seed=0, R_=.286, H=.880, col="20262b", lid="b98c1f", labels="oil", seg=32, hoop=.011):
    """Steel drum: double-seamed chimes, two rolled hoops, recessed head with two bungs, a dent or two."""
    r = R_
    prof = [(0, .016), (r - .013, .003), (r - .009, 0), (r + .001, .002), (r + .002, .009), (r, .018)]
    for z in (H * .335, H * .665):
        prof += [(r, z - .024), (r + hoop, z - .007), (r + hoop, z + .007), (r, z + .024)]
    prof += [(r, H - .018), (r + .002, H - .009), (r + .001, H - .002), (r - .005, H), (r - .012, H - .003), (r - .015, H - .018), (0, H - .017)]
    o = K.lathe(prof, (0, 0, 0), Z, seg, 0)
    q, a = rng(seed + 31), verts(o)
    for _ in range(2):                                             # shallow dents
        ang, z, s, d = q.uniform(0, math.tau), q.choice([H * .17, H * .5, H * .82]), q.uniform(.05, .10), q.uniform(.004, .010)
        c = np.array([math.cos(ang) * r, math.sin(ang) * r, z])
        w = np.exp(-((a - c) ** 2).sum(1) / s / s)[:, None]
        a -= w * d * np.array([math.cos(ang), math.sin(ang), 0])
    set_verts(o, a)
    zb = H - .017
    ex = [o, K.lathe([(0, 0), (.034, 0), (.034, .010), (.030, .014), (0, .014)], (r * .70, 0, zb), Z, 12, DARK), K.box((r * .70, 0, zb + .016), (.030, .009, .009), 0, DARK),
          K.lathe([(0, 0), (.019, 0), (.019, .007), (.016, .010), (0, .010)], (-r * .70, 0, zb), Z, 10, DARK), K.box((-r * .70, 0, zb + .011), (.016, .006, .006), 0, DARK)]
    dec = [{**label(labels, (0, 0, H * .5), (0, 0, 1), Z, .30, .20), "cyl": r, "ang": 0.0}, {**label(labels, (0, 0, H * .5), (0, 0, 1), Z, .30, .20), "cyl": r, "ang": math.pi},
           {**text("SAE 15W-40", (0, 0, H * .835), Z, Z, .042, "d8d4c6", .85), "cyl": r, "ang": math.pi / 2}, {**text("208 L", (0, 0, H * .17), Z, Z, .05, "d8d4c6", .85), "cyl": r, "ang": -math.pi / 2},
           text(["OIL ENGINE", "LOT %d" % (2200 + seed * 3)], (0, r * .35, zb), X, Y, .026, "2a2620", .8)]
    return Item(ex, "crate", "drum", "cargo_b", seed, dec, col=col, lid=lid, r=r, H=H)


def pail(seed=0, r=.142, H=.36, col="20262b", lid="b98c1f"):
    """20 L steel pail with a lugged cover and a bail handle lying against the side."""
    rb = r * .93
    prof = [(0, .008), (rb - .008, .008), (rb - .003, 0), (rb, .005), (r - .002, H - .078), (r + .006, H - .070), (r + .006, H - .058), (r - .001, H - .050), (r, H - .020), (r + .008, H - .014), (r + .007, H - .001), (r - .008, H), (r - .012, H - .010), (0, H - .009)]
    o = [K.lathe(prof, (0, 0, 0), Z, 22, 0)]
    q = rng(seed)
    a0 = q.uniform(0, 1)
    pts = [V(((r + .012) * math.cos(t), (r + .012) * math.sin(t), H - .065 - .095 * math.sin(t))) for t in np.linspace(0, math.pi, 11)]
    o += [K.pipe(pts, .0024, 4, BARE), K.pipe(pts[4:7], .0075, 6, SEAL)]
    o += [K.box(((r + .008) * e, 0, H - .065), (.012, .022, .026), 0, DARK) for e in (1, -1)]
    o += [K.lathe([(0, 0), (.026, 0), (.026, .012), (.022, .016), (0, .016)], (0, r * .45, H - .010), Z, 12, SEAL)]
    dec = [{**label("oil", (0, 0, H * .42), Z, Z, .20, .14), "cyl": r * .97, "ang": -math.pi / 2, "tol": .02}, text("GEAR 80W-90", (0, -r * .25, H - .009), X, Y, .018, "2a2620", .8)]
    return Item(o, "crate", "drum", "cargo_b", seed, dec, col=col, lid=lid, r=r, H=H)


# ---------------------------------------------------------------- fuel
def jerrycan(seed=0, col="6b1c14", grade="DIESEL"):
    """20 L steel can: two pressings joined on the centreline, three-bar handle, cam-lock spout. Long side X, .345 x .165 x .465."""
    L, W, H = .345, .160, .405
    side = K.round_poly([(-L / 2, 0), (L / 2, 0), (L / 2, H - .055), (L / 2 - .075, H), (-L / 2, H)], [.028, .028, .030, .030, .040], 2)
    def ring(y, d):
        p = K.offset_poly(side, -d) if d else side
        return [(x, y, z) for x, z in p]
    rows = [(-W / 2, .015), (-W / 2 + .005, .004), (-W / 2 + .016, 0), (-.004, 0), (-.003, -.0055), (.003, -.0055), (.004, 0), (W / 2 - .016, 0), (W / 2 - .005, .004), (W / 2, .015)]
    o = [K.loft([ring(*q) for q in rows], 0)]
    for s in (1, -1):                                              # pressed stiffening cross, standing proud of a shallow field
        c = (-.004, H * .46)
        for a in (47, -47):
            m = T((c[0], s * (W / 2 - .0012), c[1])) @ R(a, "Y")
            o.append(K.transform(K.loft([[(x, s * h, z) for x, z in ((-.135 + g, -.012 + g), (.135 - g, -.012 + g), (.135 - g, .012 - g), (-.135 + g, .012 - g))][::s] for h, g in ((0, 0), (.0042, .004))], 0), m))
    zt = H - .002
    o += [K.pipe([(-.128, y, zt - .01), (-.122, y, zt + .030), (-.108, y, zt + .044), (.012, y, zt + .044), (.026, y, zt + .030), (.032, y, zt - .01)], .0085, 6, 0) for y in (-.044, 0, .044)]
    d = V((.80, 0, .60)).normalized()
    p = V((L / 2 - .052, 0, H - .034))
    o += [K.cyl(p, p + d * .044, .027, seg=12, bev=0, mat=0), K.cyl(p + d * .040, p + d * .058, .031, .029, 12, .003, DARK)]
    o += [K.sweep([(-.012, -.002), (.012, -.002), (.012, .002), (-.012, .002)], [p + d * .058 + V((-.02, 0, .026)), p + d * .066, p + d * .058 + V((.028, 0, -.020)), p + d * .02 + V((.035, 0, -.028))], DARK, d)]
    dec = [text(grade, (-.004, -s * W / 2, H * .80), X if s > 0 else NX, Z, .030, "dad5c4", .85, tol=.014) for s in (1, -1)] + [text("20 L", (-.004, -s * W / 2, H * .13), X if s > 0 else NX, Z, .026, "dad5c4", .85, tol=.014) for s in (1, -1)] + [
        label("un1202" if grade == "DIESEL" else "un1203", (-.004 + s * .106, -s * W / 2, H * .46), X if s > 0 else NX, Z, .076, .076, tol=.004, rot=0) for s in (1, -1)]
    return Item(o, "crate", "can", "cargo_c", seed, dec, col=col)


def can_rack(nx=6, L=1.12, D_=.74, H=.56):
    """Welded angle-iron rack for two rows of cans, open above, with stacking cups. Cans stand with their long side across."""
    a, t, o = .040, .004, []
    ang = lambda p0, p1, s1, s2: K.sweep([(0, 0), (a * s1, 0), (a * s1, t * s2), (t * s1, t * s2), (t * s1, a * s2), (0, a * s2)], [p0, p1], 0, (0, 0, 1) if abs((V(p1) - V(p0)).z) < .01 else (0, 1, 0))
    hx, hy = L / 2, D_ / 2
    for x in (1, -1):
        for y in (1, -1):
            o.append(K.box((x * (hx - .02), y * (hy - .02), H / 2), (.040, .040, H), .003, 0, seg=1))
            o.append(K.box((x * (hx - .02), y * (hy - .02), H + .010), (.028, .028, .020), .005, 0, seg=1))
    rail = lambda x0, y0, x1, y1, z, w=.030, h=.030: K.box(((x0 + x1) / 2, (y0 + y1) / 2, z), (abs(x1 - x0) or w, abs(y1 - y0) or w, h), 0, 0)
    for y in (1, -1):
        for z in (.045, .26, H - .06):
            o.append(rail(-hx + .04, y * (hy - .016), hx - .04, y * (hy - .016), z, .020, .032))
    for x in (1, -1):
        for z in (.045, .26, H - .06):
            o.append(rail(x * (hx - .016), -hy + .04, x * (hx - .016), hy - .04, z, .020, .032))
    o.append(rail(-hx + .03, 0, hx - .03, 0, .045, .030, .030))
    for x in np.linspace(-hx + .19, hx - .19, 4):
        o.append(rail(x, -hy + .03, x, hy - .03, .060, .040, .006))
    for x in (1, -1):
        o.append(K.box((x * (hx + .004), 0, .37), (.004, .20, .12), .001, 0, seg=1))
    it = Item(o, "crate", "painted", "cargo_c", 5, [label("rackplate", (x * (hx + .0062), 0, .37), (0, x, 0), Z, .19, .11, tol=.004) for x in (1, -1)], col="4c4f3a")
    return it


def fuel_drum(ro=.66, L=1.52, seed=0):
    """500 US gal collapsible drum: rubber-coated fabric cylinder, dished ends with closing plates and tow shackles, settled on its underside. Axis X, bottom at z = 0."""
    half = L / 2
    prof = [(half - .045, .115), (half - .030, .20), (half - .015, .33), (half - .024, .43), (half - .048, .52), (half - .092, .588), (half - .150, .632), (half - .225, .656), (half - .34, .667), (0, .668)]
    prof = [(x, r * ro / .668) for x, r in prof]
    xs = [(-x, r) for x, r in prof] + [(x, r) for x, r in prof[:-1][::-1]]
    seg, loops = 52, []
    for x, r in xs:
        e = max(0, (abs(x) - half + .33) / .33)
        lp = []
        for a in np.linspace(0, math.tau, seg, endpoint=False):
            f = 1 + .012 * e * math.sin(a * 20) * (r / ro) + .004 * math.sin(a * 3 + x * 5)     # gathered folds at the shoulders
            y, z = math.cos(a) * r * f, math.sin(a) * r * f
            fl = -ro * .90
            if z < fl:
                z = fl + (z - fl) * .10
            y *= 1 + .03 * max(0, -z / ro)
            lp.append((x, y, z + ro * .91))
        loops.append(lp)
    o = [K.loft(loops, 0)]
    zc = ro * .91
    for s in (1, -1):
        x = s * (half - .046)
        o.append(K.lathe([(0, .030), (.055, .030), (.062, .022), (.105, .020), (.128, .012), (.130, 0), (.10, -.01), (0, -.01)], (x, 0, zc), (s, 0, 0), 28, DARK))
        o += K.bolts(K.ring_points((x + s * .016, 0, zc), X, .110, 10), (s, 0, 0), .009, .009, BARE)
        o.append(K.cyl((x + s * .025, 0, zc), (x + s * .062, 0, zc), .024, seg=14, bev=.003, mat=DARK))
        # swivel clevis and lifting shackle
        o.append(K.sweep([(-.022, -.006), (.022, -.006), (.022, .006), (-.022, .006)], [(x + s * .050, -.060, zc), (x + s * .062, -.040, zc), (x + s * .062, .040, zc), (x + s * .050, .060, zc)], DARK, X))
        o.append(K.pipe([(x + s * .050, .056, zc + .01), (x + s * .055, .060, zc + .07), (x + s * .050, .040, zc + .125), (x + s * .048, 0, zc + .142), (x + s * .050, -.040, zc + .125), (x + s * .055, -.060, zc + .07), (x + s * .050, -.056, zc + .01)], .011, 8, DARK))
    o += [K.cyl((half - .02, .085, zc - .05), (half + .045, .085, zc - .05), .020, seg=12, mat=BARE), K.cyl((half + .043, .085, zc - .05), (half + .064, .085, zc - .05), .027, seg=8, bev=.002, mat=BARE), K.box((half + .010, .085, zc - .018), (.026, .020, .036), .004, REDPAINT, seg=1)]
    dec = []
    for s in (1, -1):
        dec += [{**text("DIESEL 500 GAL", (0, 0, 0), Z, Z, .060, "b9b4a2", .85), "axis": [0, zc], "cyl": ro, "ang": s * .80, "at": 0.0}, {**label("un1202", (0, 0, 0), Z, Z, .20, .20), "axis": [0, zc], "cyl": ro, "ang": s * 1.02, "at": .548 * s},
                {**text(["NO SMOKING WITHIN 15 M", "MAX PRESSURE 0.28 BAR"], (0, 0, 0), Z, Z, .026, "b9b4a2", .8), "axis": [0, zc], "cyl": ro, "ang": s * .56, "at": 0.0}]
    return Item(o, "rubber", "bladder", "cargo_c", seed, dec, ro=ro, zc=zc)


def chocks(ro=.66, w=1.0):
    """Timber cradle for a fuel drum: two bearers across with wedges."""
    it = []
    for i, x in enumerate((-.40, .40)):
        for s in (1, -1):
            y0 = s * .30
            prof = [(0, 0), (s * .26, 0), (s * .26, .115), (s * .20, .115)]
            o = K.loft([[(x + e * .05, y0 + y, z) for y, z in prof] for e in (-1, 1)], 0)
            it.append((Item(o, "wood", "block", "cargo_equip", 900 + i * 2 + (s > 0), stain=.4), Matrix()))
    return merge(it)


def pump(seed=0):
    """Portable engine-driven transfer pump in a tube frame, .62 x .46 x .50."""
    o, F = [], .0125
    for y in (.215, -.215):
        o.append(K.pipe(K.spline([(-.29, y, F), (-.10, y, F), (.10, y, F), (.27, y, F), (.300, y, .05), (.300, y, .40), (.27, y, .460), (0, y, .475), (-.27, y, .460), (-.300, y, .40), (-.300, y, .05), (-.29, y, F)], 26), F, 6, 0))
    for x, z in ((-.17, F), (.17, F), (.300, .25), (-.300, .25), (.17, .468), (-.17, .468)):
        o.append(K.cyl((x, -.215, z), (x, .215, z), F * .9, seg=6, bev=0, mat=0))
    o.append(K.box((-.02, 0, .032), (.44, .30, .010), .002, DARK, seg=1))
    # engine: crankcase, finned cylinder, recoil starter, tank, muffler, air cleaner
    o += [K.box((-.10, 0, .115), (.19, .20, .155), .018, DARK), K.lathe([(0, .055), (.040, .055), (.070, .045), (.095, .012), (.097, 0), (0, 0)], (-.195, 0, .150), NX, 26, YELLOW)]
    o += [K.box((-.10, .075 + i * .0135, .235), (.115, .006, .105), 0, BARE) for i in range(7)] + [K.box((-.10, .118, .235), (.085, .10, .080), .008, BARE, seg=1)]
    o += [K.superbox((-.10, -.045, .345), (.260, .215, .130), 5, YELLOW, seg=12), K.cyl((-.10, -.045, .405), (-.10, -.045, .428), .026, seg=16, bev=.003, mat=SEAL), K.superbox((.035, .125, .305), (.115, .105, .085), 5, DARK, seg=10), K.superbox((-.02, -.135, .24), (.10, .055, .10), 4, SEAL, seg=8)]
    # centrifugal pump, suction to the front, discharge upwards
    o += [K.lathe([(0, .050), (.060, .050), (.098, .030), (.108, 0), (.108, -.035), (.092, -.052), (0, -.052)], (.110, 0, .140), X, 28, REDPAINT), K.cyl((.150, 0, .140), (.215, 0, .140), .036, seg=18, mat=REDPAINT), K.cyl((.212, 0, .140), (.262, 0, .140), .042, seg=16, bev=.004, mat=BARE)]
    o += [K.cyl((.110, 0, .225), (.110, 0, .335), .033, seg=18, mat=REDPAINT), K.cyl((.110, 0, .330), (.110, 0, .375), .042, seg=16, bev=.004, mat=BARE)]
    o += [K.box((.262, e * .046, .140), (.030, .016, .022), .003, BARE, seg=1) for e in (1, -1)] + [K.box((.110, e * .046, .372), (.022, .016, .030), .003, BARE, seg=1) for e in (1, -1)]
    o += K.bolts(K.ring_points((.140, 0, .140), X, .090, 6), X, .007, .007, BARE)
    dec = [label("pumpplate", (-.10, -.1525, .345), X, Z, .13, .07, tol=.012)]
    return Item(o, "crate", "painted", "cargo_c", seed, dec, col="33362b")


def hose(coils=3, r=.019, R_=.17, seed=0):
    """Coil of suction hose lying flat, with cam couplings at both ends."""
    q = rng(seed)
    n = 16
    pts = []
    for i in range(coils * n + 1):
        a = math.tau * i / n
        pts.append(((R_ + .010 * math.sin(a * .37)) * math.cos(a), (R_ + .008 * math.cos(a * .61)) * math.sin(a), r + (i / n) * 2 * r * .96))
    d = V((0, 1, 0))
    pts.append((pts[-1][0] + .004, .05, pts[-1][2]))
    e, s = V(pts[-1]), V(pts[0])
    o = [K.pipe(pts, r, 7, 0), K.cyl(e, e + d * .055, r * 1.2, seg=12, mat=BARE), K.cyl(e + d * .05, e + d * .085, r * 1.45, seg=12, mat=BARE), K.cyl(s, s - d * .055, r * 1.2, seg=12, mat=BARE), K.cyl(s - d * .05, s - d * .085, r * 1.45, seg=12, mat=BARE)]
    return Item(o, "rubber", "hose", "cargo_c", seed)


# ---------------------------------------------------------------- electronics
def latch(p, out, up, w=.030):
    """Butterfly latch on a case seam."""
    n, u = V(out), V(up)
    r = n.cross(u)
    m = Matrix((r, n, u)).transposed().to_4x4()
    m.translation = V(p)
    o = [K.box((0, .003, -.018), (w * 1.35, .005, .046), 0, BARE), K.box((0, .003, .024), (w * 1.1, .005, .020), 0, BARE), K.box((0, .009, .010), (w * .60, .007, .040), .002, BARE, seg=1), K.box((0, .012, -.022), (w * .95, .006, .012), 0, BARE)]
    return [K.transform(x, m) for x in o]


def grip(p, out, w=.11, mat=SEAL):
    """Folding handle in a dished plate."""
    n, u = V(out), V(Z)
    r = n.cross(u)
    m = Matrix((r, n, u)).transposed().to_4x4()
    m.translation = V(p)
    o = [K.box((0, .002, 0), (w + .05, .004, .085), 0, BARE), K.pipe([(-w / 2, .004, .018), (-w / 2, .014, .008), (-w / 2, .017, -.022), (w / 2, .017, -.022), (w / 2, .014, .008), (w / 2, .004, .018)], .0055, 5, mat), K.cyl((-w * .36, .017, -.022), (w * .36, .017, -.022), .009, seg=7, bev=0, mat=mat)]
    return [K.transform(x, m) for x in o]


def case(L=.80, W=.58, H=.40, seed=0, col="33383d", lid=.30, name="RADIO SET", ribs=4):
    """Moulded transit case: ribbed body and lid, gasket line, butterfly latches, folding handles, stacking lands."""
    zs = H * (1 - lid)
    def lp(z, d, r=.030):
        return [(x, y, z) for x, y in K.round_poly([(-L / 2 + d, -W / 2 + d), (L / 2 - d, -W / 2 + d), (L / 2 - d, W / 2 - d), (-L / 2 + d, W / 2 - d)], r, 2)]
    o = [K.loft([lp(0, .016), lp(.004, .008), lp(.016, .004), lp(zs - .016, 0), lp(zs - .014, -.006), lp(zs - .003, -.006), lp(zs - .002, .003)], 0),
         K.loft([lp(zs - .002, .003), lp(zs + .001, .003)], SEAL, cap=False),
         K.loft([lp(zs + .001, .003), lp(zs + .002, -.006), lp(zs + .013, -.006), lp(zs + .015, 0), lp(H - .022, .004), lp(H - .010, .009), lp(H - .006, .018)], 0)]
    for i in range(ribs):                                          # moulded ribs run up the long sides and over the lid
        x = (i - (ribs - 1) / 2) * (L - .16) / max(1, ribs - 1)
        for s in (1, -1):
            o.append(K.box((x, s * (W / 2 + .001), (zs - .02) / 2 + .010), (.030, .014, zs - .050), 0, 0))
            o.append(K.box((x, s * (W / 2 - .002), (zs + H) / 2 + .002), (.030, .014, H - zs - .040), 0, 0))
        o.append(K.box((x, 0, H - .005), (.030, W - .10, .010), 0, 0))
    for s in (1, -1):
        for x in ((-L * .30, L * .30) if L > .5 else (0,)):
            o += latch((x + .001, s * (W / 2 + .006), zs), (0, s, 0), Z)
        o += grip((s * (L / 2 + .001), 0, zs * .52), (s, 0, 0))
        o += latch((s * (L / 2 + .006), 0, zs), (s, 0, 0), Z)
    for x in (1, -1):                                              # bumpers on the corners
        for y in (1, -1):
            o.append(K.box((x * (L / 2 - .024), y * (W / 2 - .024), .020), (.062, .062, .040), .012, SEAL, seg=1))
    o.append(K.cyl((L * .12, -W / 2 - .001, zs * .42), (L * .12, -W / 2 - .011, zs * .42), .013, seg=12, bev=.002, mat=BARE))
    dec = [label("casetag", (0, -s * (W / 2 + .0002), zs * .50), X if s > 0 else NX, Z, min(.15, L * .3), min(.10, zs * .4), tol=.006, name2=name, seed=seed) for s in (1, -1)]
    dec += [text(name, (0, s * W * .22, H - .006), X if s < 0 else NX, Y if s < 0 else NY, .030, "cfd3d2", .8, tol=.005) for s in (1, -1)]
    dec += [text("%s-%02d" % (name.split()[0][:3], seed + 1), (0, s * (W / 2 - .004), (zs + H) / 2 + .002), NX if s > 0 else X, Z, .030, "cfd3d2", .8, tol=.008) for s in (1, -1)]
    return Item(o, "plastic", "plastic", "cargo_c", seed, dec, scale=1.25, col=col)


def rack_case(seed=0, L=.76, W=.62, H=.70, col="33383d"):
    """Shock-mounted 19-inch rack case. The front cover is off: servers, a switch and a power unit face +X."""
    x1 = L / 2
    def ring(x, d, r):
        return [(x, y, z) for y, z in K.round_poly([(-W / 2 + d, d), (W / 2 - d, d), (W / 2 - d, H - d), (-W / 2 + d, H - d)], r, 3)]
    o = [K.loft([ring(-x1, .020, .03), ring(-x1 + .006, .008, .035), ring(-x1 + .10, .002, .035), ring(-x1 + .102, -.005, .035), ring(-x1 + .116, -.005, .035), ring(-x1 + .118, .002, .035), ring(x1 - .02, 0, .035), ring(x1 - .018, -.005, .035), ring(x1 - .002, -.005, .035), ring(x1, 0, .035), ring(x1, .030, .02), ring(x1 - .060, .034, .02)], 0, cap=False)]
    o.append(K.loft([ring(-x1, .020, .03), ring(-x1 - .002, .040, .03)], 0))
    o.append(K.box((x1 - .066, 0, H / 2), (.010, W - .05, H - .05), 0, SEAL))
    for i in range(3):
        x = -.17 + i * .19
        for s in (1, -1):
            o.append(K.box((x, s * (W / 2 + .001), H / 2), (.034, .012, H - .10), .005, 0, seg=1))
        o.append(K.box((x, 0, H - .0005), (.034, W - .12, .012), .005, 0, seg=1))
    for s in (1, -1):
        o += grip((.09, s * (W / 2 + .001), H * .62), (0, s, 0), .10)
        o += [K.box((x1 - .045, s * .238, H / 2), (.018, .016, H - .13), .001, BARE, seg=1)]
        o += latch((-x1 + .109, s * (W / 2 + .005), H * .30), (0, s, 0), NX)
        o += latch((-x1 + .109, s * (W / 2 + .005), H * .74), (0, s, 0), NX)
    z, face, reg = .078, x1 - .036, []
    screens = []
    for k, u in (("server", 2), ("server", 2), ("switch", 1), ("disk", 3), ("power", 2)):
        h = u * .0520 - .003
        zc = z + h / 2
        o.append(K.box((face - .018, 0, zc), (.036, .482, h), .0015, DARK, seg=1))
        for s in (1, -1):
            o.append(K.pipe([(face, s * .222, zc - h * .30), (face + .018, s * .222, zc - h * .26), (face + .018, s * .222, zc + h * .26), (face, s * .222, zc + h * .30)], .0032, 5, BARE))
        screens.append(label("rk_" + k, (face + .0002, 0, zc), Y, Z, .410, h * .92, tol=.003, seed=seed))
        z += u * .0520 + .001
    for x in (1, -1):
        for y in (1, -1):
            o.append(K.box((x * (L / 2 - .05), y * (W / 2 - .05), -.010), (.055, .055, .022), .006, SEAL, seg=1))
    for ob in o:
        K.transform(ob, T((0, 0, .021)))
    screens = [{**d, "o": [d["o"][0], d["o"][1], d["o"][2] + .021]} for d in screens]
    dec = screens + [label("casetag", (-.075, -s * (W / 2 + .0001), H * .30), X if s > 0 else NX, Z, .13, .09, tol=.006, name2="SERVER RACK", seed=seed) for s in (1, -1)] + [text(["SERVER RACK", "HANDLE WITH CARE"], (0, s * .16, H + .021), X if s < 0 else NX, Y if s < 0 else NY, .026, "cfd3d2", .8, tol=.006) for s in (1, -1)]
    return Item(o, "plastic", "plastic", "cargo_c", seed, dec, scale=1.25, col=col)


# ---------------------------------------------------------------- crates and container
def crate(L, W, H, seed=0, set="cargo_c", frame=.022, stencil=("SPARE PARTS", "GROSS 180 KG"), rope=True):
    """Plywood box in a nailed timber frame on skids."""
    q, it, n = rng(seed + 5), [], 0
    sk = .070
    def b(l, w, h, m, **k):
        nonlocal n
        n += 1
        it.append((board(l, w, h, seed * 80 + n + 5000, .0025, stain=q.uniform(0, .3), warp=.0008, set=set, **k), m))
    core = K.box((0, 0, sk + (H - sk) / 2), (L - 2 * frame, W - 2 * frame, H - sk - 2 * frame + .002), .001, 0, seg=1)
    dec = []
    f0 = .080 if H > .7 else .060
    bay, bx = ((L / 2 - 1.5 * f0) * .92, L / 4 - f0 / 4) if L > .9 else ((L - 2 * f0) * .80, 0)      # stencils sit between the stiles, never across one
    for s in (1, -1):
        dec += [text([*stencil], (-bx * s, -s * (W / 2 - frame), sk + (H - sk) * .55), X if s > 0 else NX, Z, min(.05, L / 14, bay / (.92 * max(len(t) for t in stencil))), "23231f", .8, tol=.004), label("handling", ((bx if L > .9 else L * .33) * s, -s * (W / 2 - frame), sk + (H - sk) * (.33 if H > .7 else .5)), X if s > 0 else NX, Z, .20 if H > .7 else .10, .08 if H > .7 else .04, tol=.004),
                text(["LOT %d" % (3300 + seed * 17), "%.2f M3" % (L * W * H)], (s * (L / 2 - frame), 0, sk + (H - sk) * (.33 if H > .7 else .30)), (0, s, 0), Z, min(.04, W / 16), "23231f", .8, tol=.004)]
    it.append((Item(core, "wood", "ply", set, seed + 40, dec, th=.012, whole=1), Matrix()))
    fw = .080 if H > .7 else .060
    for s in (1, -1):                                              # long sides, short sides, lid and base frames
        for z in (sk + fw / 2, H - fw / 2):
            b(L, fw, frame, T((0, s * (W / 2 - frame), z)) @ R(-90 * s, "X"), nails=[(x * L, d) for x in (-.47, -.2, .2, .47) for d in (-.018, .018)])
            b(W - 2 * frame - .001, fw, frame, T((s * (L / 2 - frame), 0, z)) @ R(90) @ R(90 * s, "X"), nails=[(x * W, d) for x in (-.4, 0, .4) for d in (-.018, .018)])
        up = H - sk - 2 * fw - .001
        for x in ((-1, 0, 1) if L > .9 else (-1, 1)):              # stiles: length down, face outward
            b(up, fw, frame, T((x * (L / 2 - fw / 2), s * (W / 2 - frame), (sk + H) / 2)) @ Matrix(((0, -s, 0, 0), (0, 0, s, 0), (-1, 0, 0, 0), (0, 0, 0, 1))), nails=[(d * up * .44, e) for d in (-1, 1) for e in (-.018, .018)])
        for y in (-1, 1):
            b(up, fw, frame, T((s * (L / 2 - frame), y * (W / 2 - frame - fw / 2 - .001), (sk + H) / 2)) @ Matrix(((0, 0, s, 0), (0, s, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))))
        if rope:                                                   # cleat the rope handle is spliced through
            b(W - 2 * frame - 2 * fw - .004, .070, frame, T((s * (L / 2 - frame), 0, sk + (H - sk) * .70)) @ R(90) @ R(90 * s, "X"), nails=[(d, e) for d in (-.15, .15) for e in (-.018, .018)])
        b(L - .002, fw, frame, T((0, s * (W / 2 - fw / 2 - .001), H - frame)), nails=[(x * L, d) for x in (-.46, 0, .46) for d in (-.018, .018)])
    k = max(2, round((L - .1) / .45))
    for i in range(k):
        x = -L / 2 + fw / 2 + .002 + i * (L - fw - .004) / (k - 1)
        b(W - 2 * fw - .004, fw, frame, T((x, 0, H - frame)) @ R(90))
    for y in ((-1, 1) if W < .7 else (-1, 0, 1)):
        b(L - .01, .085, sk - .001, T((0, y * (W / 2 - .06), 0)))
    a = merge(it, scale=1.0)
    if rope:                                                       # rope handles through end cleats
        for s in (1, -1):
            x = s * (L / 2 + .002)
            pts = K.spline([(x - s * .010, .105, sk + (H - sk) * .72), (x + s * .012, .098, sk + (H - sk) * .70), (x + s * .024, .050, sk + (H - sk) * .59), (x + s * .026, 0, sk + (H - sk) * .565), (x + s * .024, -.050, sk + (H - sk) * .59), (x + s * .012, -.098, sk + (H - sk) * .70), (x - s * .010, -.105, sk + (H - sk) * .72)], 15)
            a = merge([(a, Matrix()), (Item([K.pipe(pts, .0085, 7, 0)], "wood", "ropehandle", set, 3), Matrix())])
    return a


def container():
    """Small steel shipping container (tricon), 2.44 x 1.97 x 2.44 ft-inch family trimmed to 2.40 x 1.90 x 2.00 m: corrugated walls, corner castings, end doors at +X, fork pockets."""
    L, W, H, o = 2.40, 1.90, 2.00, []
    c, ch, cw = .178, .118, .162                                   # corner casting
    post = .10
    B = lambda x, y, z, a, b, h, bev=.004, mat=0: K.box((x, y, z), (a, b, h), bev, mat, seg=1)
    for x in (1, -1):
        for y in (1, -1):
            for z in (0, 1):
                a = K.box((x * (L / 2 - c / 2), y * (W / 2 - cw / 2), ch / 2 + z * (H - ch)), (c, cw, ch), .008, 0, seg=2)
                hole = K.prism(K.round_poly([(-.052, -.030), (.052, -.030), (.052, .030), (-.052, .030)], .029, 5), "xy", -.03, .03, SEAL)
                a = K.boolean(a, K.transform(hole, T((x * (L / 2 - c / 2), y * (W / 2 - cw / 2), H if z else 0))))
                for ax in ("x", "y"):
                    hole = K.prism(K.round_poly([(-.034, -.026), (.034, -.026), (.034, .026), (-.034, .026)], .025, 5), "xz" if ax == "y" else "yz", -.03, .03, SEAL)
                    a = K.boolean(a, K.transform(hole, T((x * (L / 2 if ax == "x" else L / 2 - c / 2), y * (W / 2 if ax == "y" else W / 2 - cw / 2), ch / 2 + z * (H - ch)))))
                o.append(a)
            o.append(B(x * (L / 2 - post / 2 - .002), y * (W / 2 - post / 2 - .002), H / 2, post, post, H - 2 * ch + .004))
    for y in (1, -1):                                              # side rails; the lower ones carry fork pockets
        o.append(B(0, y * (W / 2 - .035), H - .040, L - 2 * c + .004, .062, .062))
        r = K.box((0, y * (W / 2 - .035), .075), (L - 2 * c + .004, .062, .130), .004, 0, seg=1)
        for x in (.45, -.45):
            r = K.boolean(r, K.box((x, y * (W / 2 - .035), .070), (.34, .2, .092), 0, SEAL))
        o.append(r)
    for x in (.45, -.45):
        o.append(hollow([(-.172, .021), (.172, .021), (.172, .119), (-.172, .119)], [(-.166, .027), (.166, .027), (.166, .113), (-.166, .113)], W - .14, 0))
        o[-1] = K.transform(o[-1], T((x, 0, 0)) @ R(90))
    for x in (1, -1):
        o += [B(x * (L / 2 - .035), 0, H - .040, .062, W - 2 * cw + .004, .062), B(x * (L / 2 - .035), 0, .075, .062, W - 2 * cw + .004, .110)]
    def corr(n, w, h, d):
        """Trapezoid corrugation: polyline (u, depth)."""
        p, out = w / n, []
        for i in range(n):
            u = -w / 2 + i * p
            out += [(u, 0), (u + p * .32, 0), (u + p * .50, -d), (u + p * .82, -d)]
        return out + [(w / 2, 0)]
    def wall(poly, h, m, t=.003):
        k = len(poly)
        vs = [(u, d - s * t, z) for s in (0, 1) for z in (0, h) for u, d in poly]
        fs = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)] + [(2 * k + i + 1, 2 * k + i, 3 * k + i, 3 * k + i + 1) for i in range(k - 1)] + [(i, k + i, 3 * k + i, 2 * k + i) for i in (0, k - 1)]
        fs += [(i, 2 * k + i, 2 * k + i + 1, i + 1) for i in range(k - 1)] + [(k + i + 1, 3 * k + i + 1, 3 * k + i, k + i) for i in range(k - 1)]
        return K.transform(K.new_obj("wall", vs, fs, 0), m)
    hw = H - .185
    for y in (1, -1):
        o.append(wall(corr(9, L - 2 * post, 0, .032), hw, T((0, y * (W / 2 - .012), .125)) @ R(0 if y > 0 else 180)))
    o.append(wall(corr(7, W - 2 * post, 0, .032), hw, T((-L / 2 + .012, 0, .125)) @ R(90)))
    o.append(wall(corr(9, W - .13, 0, .016), L - .12, T((-L / 2 + .06, 0, H - .012)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))))
    o.append(B(0, 0, .135, L - .13, W - .13, .020))
    # doors at +X: two leaves, seals, hinges, lock rods with cams and handles
    dx, dw = L / 2 - .030, (W - 2 * post) / 2
    for s in (1, -1):
        yc = s * dw / 2
        o.append(B(dx - .012, yc, H / 2 + .028, .010, dw - .008, H - .235, .001))
        for z in (.150, H - .100):
            o.append(B(dx - .002, yc, z, .034, dw - .010, .062))
        for y in (s * .036, s * (dw - .034)):
            o.append(B(dx - .002, y, H / 2 + .026, .034, .056, H - .310))
        for z in np.linspace(.42, H - .40, 3):
            o.append(B(dx + .000, yc, z, .024, dw - .124, .050, .006))
        o.append(B(dx - .006, s * .003, H / 2 + .028, .030, .005, H - .24, .001, SEAL))
        for z in (.28, H / 2 - .1, H / 2 + .35, H - .24):          # hinges on the posts
            o += [B(dx + .018, s * (dw - .010), z, .012, .085, .060, .003), K.cyl((dx + .024, s * (dw + .022), z - .045), (dx + .024, s * (dw + .022), z + .045), .011, seg=10, mat=0)]
        for y in (s * .135, s * (dw - .165)):                      # lock rods
            o.append(K.cyl((dx + .040, y, .070), (dx + .040, y, H - .032), .0135, seg=10, mat=BARE))
            for z in (.082, H - .048):
                o += [B(dx + .036, y, z, .046, .048, .022, .004), B(dx + .030, y, z + (.026 if z < 1 else -.026), .030, .075, .012, .003)]
            for z in (.36, H / 2, H - .36):
                o.append(B(dx + .026, y, z, .034, .058, .040, .005))
            zz = .92 if abs(y) < .3 else .80
            o += [B(dx + .056, y + s * .10, zz, .010, .235, .030, .004, BARE), B(dx + .036, y + s * .185, zz, .040, .034, .060, .004), B(dx + .062, y + s * .185, zz + .016, .010, .040, .050, .003, BARE)]
    dec = []
    for y in (1, -1):
        r = NX if y > 0 else X
        dec += [text(list("FCLU 230417 6"), (.650 if y > 0 else .8166, y * (W / 2 - .012), H - .80), r, Z, .066, "d9d8d0", .85, tol=.004)]      # stacked on one flat rib
    for s in (1, -1):
        dec.append(text(["FCLU 230417", "22G1"] if s < 0 else ["MAX GR 6350 KG", "TARE 1180 KG"], (dx + .010, s * dw * .50, H - .275), Y, Z, .040, "d9d8d0", .85, tol=.02))
    dec += [label("csc", (dx + .010, -dw * .55, .62), Y, Z, .20, .14, tol=.012), text(["SLING HERE", "^"], (0, W / 2 - .003, H - .040), NX, Z, .018, "d9d8d0", .85, tol=.006)]
    return Item(o, "crate", "painted", "cargo_c", 1, dec, scale=.75, col="4b5340", cont=1)


def pallet_463l():
    """463L-style half pallet, 2.24 x 1.37 x .057: aluminium skins on a balsa core, slotted edge rail with flip-up tie-down rings."""
    L, W, H, o = 2.235, 1.372, .057, []
    rail = .052
    o.append(K.box((0, 0, H / 2), (L - 2 * rail + .004, W - 2 * rail + .004, H - .002), .001, 0, seg=1))
    prof = [(0, .001), (.040, .001), (.052, .011), (.052, .019), (.034, .019), (.034, .034), (.052, .034), (.052, .045), (.046, .0545), (0, .0545)]
    path = [(-L / 2 + rail, -W / 2 + rail, 0), (L / 2 - rail, -W / 2 + rail, 0), (L / 2 - rail, W / 2 - rail, 0), (-L / 2 + rail, W / 2 - rail, 0)]
    for i in range(4):                                             # rails mitred at the corners
        a, b = V(path[i]), V(path[(i + 1) % 4])
        d = (b - a).normalized()
        out = d.cross(V(Z))
        lo = [[a + out * y - d * y + V((0, 0, z)) for y, z in prof], [b + out * y + d * y + V((0, 0, z)) for y, z in prof]]
        o.append(K.loft(lo, 0))
    spots = [(x, s) for s in (1, -1) for x in (-.96, -.48, 0, .48, .96)]
    rings = []
    for x, s in spots:
        rings.append((V((x, s * (W / 2 - .020), H - .0015)), V((0, s, 0))))
    for s in (1, -1):
        for y in (-.42, 0, .42):
            rings.append((V((s * (L / 2 - .020), y, H - .0015)), V((s, 0, 0))))
    for i, (p, n) in enumerate(rings):
        t = n.cross(V(Z))
        tilt = [6, 6, 38, 6, 72, 6, 6, 55, 6][i % 9]
        m = Matrix((t, n, V(Z))).transposed().to_4x4()
        m.translation = p
        ringp = K.round_poly([(-.030, 0), (.030, 0), (.034, .052), (-.034, .052)], .016, 3)
        rg = K.sweep([(math.cos(q) * .0052, math.sin(q) * .0052) for q in np.linspace(0, math.tau, 6, endpoint=False)], [(u, -w, 0) for u, w in ringp], BARE, Z, closed=True)
        o.append(K.transform(rg, m @ T((0, 0, .0068)) @ R(-tilt, "X")))
        o.append(K.transform(K.box((0, 0, .0045), (.036, .024, .013), .003, 0, seg=1), m))
    dec = [text(["HALF PALLET HCU", "MAX LOAD 2270 KG"], (.55 * s, .30 * s, H - .001), (0, -1, 0), X, .036, "3a3c3c", .55, tol=.003) for s in (1, -1)]
    return Item(o, "aluminum", "pallet463", "cargo_equip", 2, dec, fixed=True, L=L, W=W)


# ---------------------------------------------------------------- strap and sling hardware
def ratchet(width=.05, mat=0):
    """Ratchet buckle lying on XY with its strap along X, thickness up. About .15 long."""
    w = width + .010
    o = []
    for s in (1, -1):
        p = [(-.050, .001), (.050, .001), (.058, .010), (.050, .024), (.016, .030), (-.050, .022)]
        o.append(K.prism(p, "xz", s * w / 2 - .0015, s * w / 2 + .0015, 0))
        h = [(-.006, .012), (.018, .012), (.030, .024), (-.060, .036), (-.092, .036), (-.092, .030), (-.030, .024)]
        o.append(K.prism(h, "xz", s * (w / 2 + .0045) - .0014, s * (w / 2 + .0045) + .0014, 0))
        a = np.linspace(0, math.tau, 16, endpoint=False)
        o.append(K.prism([(.004 + (.0205 if i % 2 else .0165) * math.cos(t), .016 + (.0205 if i % 2 else .0165) * math.sin(t)) for i, t in enumerate(a)], "xz", s * (w / 2 - .0055) - .0015, s * (w / 2 - .0055) + .0015, 0))
    o += [K.cyl((.004, -w / 2 - .009, .016), (.004, w / 2 + .009, .016), .0075, seg=8, bev=.0015, mat=0), K.cyl((-.045, -w / 2 - .003, .009), (-.045, w / 2 + .003, .009), .0045, seg=6, bev=0, mat=BARE), K.cyl((.046, -w / 2 - .003, .009), (.046, w / 2 + .003, .009), .0045, seg=6, bev=0, mat=BARE),
          K.box((-.088, 0, .033), (.016, w + .012, .009), .0035, SEAL, seg=1), K.box((-.030, 0, .012), (.022, w - .012, .003), 0, BARE), K.cyl((.004, -width / 2, .016), (.004, width / 2, .016), .0125, seg=10, bev=0, mat=WEB)]
    return Item(o, "steel", "zinc", "cargo_equip", 1, scale=1.4)


def seal_clip(w=.022):
    """Crimped seal on a steel band."""
    return Item([K.box((0, 0, .0018), (.032, w + .003, .0032), .0008, 0, seg=1), K.box((-.008, 0, .0036), (.003, w + .001, .0012), .0004, 0, seg=1), K.box((.008, 0, .0036), (.003, w + .001, .0012), .0004, 0, seg=1)], "steel", "zinc", "cargo_equip", 2, scale=1.4)


def flat_hook(width=.05):
    """Twin wire claw hook. Strap leaves along +X; the claws curl down at -X."""
    o = []
    for s in (1, -1):
        o.append(K.pipe(K.spline([(.012, s * width * .56, 0), (-.030, s * .010, 0), (-.070, s * .009, .001), (-.086, s * .009, -.010), (-.084, s * .009, -.026), (-.066, s * .009, -.030)], 11), .0045, 7, 0))
    o.append(K.cyl((.012, -width * .60, 0), (.012, width * .60, 0), .0045, seg=8, bev=.001, mat=0))
    return Item(o, "steel", "zinc", "cargo_equip", 3, scale=1.4)


def tiedown_ring():
    """Flush floor fitting: dished pan with a hinged D-ring standing up."""
    prof = [(0, .001), (.040, .001), (.046, .004), (.058, .011), (.066, .012), (.070, .008), (.070, 0), (0, 0)]
    o = [K.lathe(prof, (0, 0, 0), Z, 32, 0), K.cyl((0, -.030, .012), (0, .030, .012), .0075, seg=12, mat=DARK)]
    o += [K.box((0, s * .034, .010), (.024, .010, .018), .003, 0, seg=1) for s in (1, -1)]
    ring = K.round_poly([(-.024, 0), (.024, 0), (.036, .040), (.030, .066), (-.030, .066), (-.036, .040)], .014, 4)
    a = math.radians(66)
    o.append(K.sweep([(math.cos(q) * .0062, math.sin(q) * .0062) for q in np.linspace(0, math.tau, 8, endpoint=False)], [(z * math.cos(a) * -1, y, .012 + z * math.sin(a)) for y, z in ring], BARE, (1, 0, .4), closed=True))
    o += K.bolts([V((math.cos(t) * .054, math.sin(t) * .054, .009)) for t in (.6, 2.54, 3.74, 5.68)], Z, .0055, .003, BARE)
    return Item(o, "steel", "zinc", "cargo_equip", 4, [text("4500 KG", (.022, 0, .0012), Y, NX, .008, "2a2a28", .7, tol=.002)], scale=1.6)


def sling_hook():
    """Swivel load hook with a spring latch: eye up, hook down. Origin at the inside top of the eye."""
    o = []
    circ = lambda r, n=10: [(math.cos(q) * r, math.sin(q) * r) for q in np.linspace(0, math.tau, n, endpoint=False)]
    eye = [(.030 * math.cos(t) * (1.0), .0, -.034 + .034 * math.sin(t)) for t in np.linspace(0, math.tau, 22, endpoint=False)]
    e = [V((x, 0, z)) for x, _, z in eye]
    o.append(K.sweep(circ(.0095), e, 0, Y, closed=True))
    o += [K.lathe([(0, 0), (.0145, 0), (.017, -.004), (.017, -.020), (.0145, -.024), (0, -.024)], (0, 0, -.071), Z, 18, 0), K.lathe([(0, 0), (.021, 0), (.025, -.005), (.025, -.028), (.019, -.038), (0, -.038)], (0, 0, -.0955), Z, 20, 0)]
    pts = K.spline([(0, 0, -.125), (.004, 0, -.150), (.030, 0, -.176), (.052, 0, -.208), (.050, 0, -.244), (.022, 0, -.268), (-.014, 0, -.264), (-.036, 0, -.238), (-.041, 0, -.212)], 26)
    sc = K.pchip([0, .15, .45, .7, .9, 1], [.72, .74, 1.05, 1.12, .72, .42], np.linspace(0, 1, 26))
    prof = [(math.cos(q) * .0125, math.sin(q) * .0165) for q in np.linspace(0, math.tau, 12, endpoint=False)]
    o.append(K.sweep(prof, pts, 0, Y, scale=list(sc)))
    o += [K.sweep([(-.009, -.0014), (.009, -.0014), (.009, .0014), (-.009, .0014)], [(.012, 0, -.158), (-.008, 0, -.176), (-.030, 0, -.206), (-.036, 0, -.213)], BARE, X), K.cyl((.010, -.014, -.158), (.010, .014, -.158), .0055, seg=10, mat=BARE)]
    return Item(o, "steel", "forged", "cargo_equip", 5, [text("WLL 3T", (.044, -.0135, -.226), X, Z, .009, "b7b2a4", .6, tol=.006)], col="8c2f1e", scale=1.5)
