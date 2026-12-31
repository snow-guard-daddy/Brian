"""Paint of the CH-47 hold. Works in the level body frame: `level(c)` swaps the canvas positions for the duration of a call."""
from contextlib import contextmanager

from PIL import Image, ImageDraw

from ch47_cabin_base import *                                                # noqa: F401,F403
from ch47_cabin_ramp import FLOOR_HALF, TOE_L
from ch47_cabin_seats import SEATS, Y_FRONT, Y_REAR, Z_PAN
from ch47_cabin_shell import CELL, FX0, HATCH, LOW, NX, RAIL_S, bays, blanket_specs, quilt_cells
from fc import lettering
from fc.canvas import fbm, lin, smooth

SETS = ("cabin", "liner", "cabin_gear", "ramp")
GREY, PRIMER, FABRIC, WEBBING = lin("666a66"), lin("5c6146"), lin("7d1a14"), lin("45453a")
INK, PALE, YEL, REDI = lin("131312"), lin("cfcfc6"), lin("c39a1f"), lin("8f1d13")


@contextmanager
def level(c):
    a = math.radians(D.STANCE)
    P, N = c.P, c.N
    S = np.array([[math.cos(-a), 0, math.sin(-a)], [0, 1, 0], [-math.sin(-a), 0, math.cos(-a)]], np.float32)       # level -> ground
    c.P, c.N = P @ S, N @ S
    try:
        yield
    finally:
        c.P, c.N = P, N


def groove(c, i, d, w=.003, depth=.0016, dark=.5):
    """Narrow line at distance d."""
    g = np.exp(-(d / w) ** 2)
    c.h[i] -= depth * g
    c.col[i] *= (1 - dark * g)[:, None]


def thread(c, i, d, along, colour, pitch=.0085, w=.0011, a=.8):
    """Stitches along the line d = 0. Where the texels are too coarse for single stitches they melt into a faint line instead of flickering."""
    px = 1 / c.g["density"]
    line = np.clip((w + px * .5 - d) / px, 0, 1) * min(1, 2 * w / px)
    on = np.clip((.31 * pitch - np.abs(along / pitch - np.floor(along / pitch) - .5) * pitch) / px + .5, 0, 1)
    k = float(smooth(1.6, 3.2, np.float32(pitch / px)))
    c.blend(i, colour, line * (on * k + .55 * (1 - k)) * a, .8)
    c.h[i] += .0004 * line * on * k


def rivets(c, i, u, v, us, pitch, tone=1.0):
    """Rows of rivets along v at each u."""
    d = np.min([np.abs(u - q) for q in us], 0)
    t = v / pitch
    c.rivet[i] = np.minimum(c.rivet[i], np.hypot(d, (t - np.floor(t) - .5) * pitch))


def placard(lines, size, bg=PALE, fg=INK, border=True, px=1400):
    """Printed label as an RGBA image."""
    w, h = size
    W, H = int(px * w), int(px * h)
    m, lw, lh = lettering.render(lines, 64)
    k = min(W * .86 / m.shape[1], H * .74 / m.shape[0])
    t = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, int(m.shape[1] * k)), max(1, int(m.shape[0] * k))), Image.LANCZOS), np.float32) / 255
    a = np.zeros((H, W), np.float32)
    y, x = (H - t.shape[0]) // 2, (W - t.shape[1]) // 2
    a[y:y + t.shape[0], x:x + t.shape[1]] = t
    if border:
        im = Image.new("L", (W, H))
        ImageDraw.Draw(im).rectangle([W * .02 + 2, H * .03 + 2, W * .98 - 2, H * .97 - 2], outline=255, width=max(2, H // 40))
        a = np.maximum(a, np.asarray(im, np.float32) / 255)
    return np.concatenate([(np.asarray(bg) * (1 - a[..., None]) + np.asarray(fg) * a[..., None]), np.ones((H, W, 1), np.float32)], 2).astype(np.float32)


def wall_label(c, i, x, z, side, size, lines, bg=PALE, fg=INK, **k):
    """Label on the lining, facing into the hold."""
    c.image(i, placard(lines, size, bg, fg, **k), (x, z), size, "right" if side > 0 else "left", rough=.55)


def stripes(w, h, n=8):
    """Hazard stripes as RGBA."""
    u, v = np.meshgrid(np.linspace(0, w, 512), np.linspace(0, h, max(16, int(512 * h / w))))
    a = ((u + v) / (w / n)) % 1 > .5
    return np.concatenate([np.where(a[..., None], YEL, INK), np.full((*a.shape, 1), .94, np.float32)], 2).astype(np.float32)


# ------------------------------------------------------------ liner
def liner(c):
    for side, tag in ((1, "L"), (-1, "R")):
        i = c.at(f"Cab_Blankets_{tag}")
        P = c.P[i]
        x, s = P[:, 0], s_of(P[:, 1], P[:, 2])
        c.blend(i, lin("6f7266"), 1)
        c.h[i] += .0022 * (fbm(P, (9, 9, 9), 3, 41) - .5) + .0010 * (fbm(P, (30, 30, 14), 3, 42) - .5)              # cloth never lies quite flat
        for x0, x1, s0, s1, seed, puff, kind in blanket_specs(side):
            lo, hi, nx, ns = quilt_cells(x0, x1, s0, s1)
            k = np.flatnonzero((x > lo - .01) & (x < hi + .01) & (s > s0 - .008) & (s < s1 + .008))
            if not len(k):
                continue
            j, u, v = i[k], (x[k] - lo) / (hi - lo) * nx, (s[k] - s0) / (s1 - s0) * ns
            cu, cv = (hi - lo) / nx, (s1 - s0) / ns
            r = np.random.default_rng(seed)
            shade = lin("7a7c70") if seed % 5 == 1 else lin("66695c") if seed % 5 == 3 else lin("6f7266")
            c.blend(j, shade, .8)
            c.tone[j] += r.uniform(-1, 1)
            du, dv = np.abs(u - np.round(u)) * cu, np.abs(v - np.round(v)) * cv
            inner_u, inner_v = (np.round(u) > 0) & (np.round(u) < nx), (np.round(v) > 0) & (np.round(v) < ns)
            d = np.minimum(np.where(inner_u, du, 9), np.where(inner_v, dv, 9))
            groove(c, j, d, .0042, .0034, .42)
            c.h[j] -= .0016 * np.exp(-(d / .016) ** 2)
            along = np.where(du < dv, s[k], x[k])
            thread(c, j, d, along, lin("a4a596"))
            pull = np.exp(-(d / .022) ** 2) * (fbm(P[k], 95, 2, 43) - .5)                                            # little puckers along the seams
            c.h[j] += .0011 * pull
            # bound edge with its own stitching and snap fasteners
            e = np.minimum(np.minimum(x[k] - lo, hi - x[k]), np.minimum(s[k] - s0, s1 - s[k]))
            t = 1 - smooth(.019, .0205, e)
            c.blend(j, lin("4b4e44"), t * .9, .88)
            groove(c, j, np.abs(e - .020), .002, .0012, .45)
            ii = np.flatnonzero(e < .03)
            snaps(c, j[ii], x[k][ii], s[k][ii], [(lo + .010, q) for q in np.arange(s0 + .07, s1, .21)] + [(hi - .010, q) for q in np.arange(s0 + .07, s1, .21)] + [(q, q2) for q2 in (s0 + .010, s1 - .010) for q in np.arange(lo + .12, hi - .05, .15)])
            # service history: oil soaking through, a taped repair, chalk marks
            for _ in range(r.integers(0, 3)):
                a, b, w = r.uniform(lo, hi), r.uniform(s0, s1), r.uniform(.03, .11)
                q = np.hypot((x[k] - a), (s[k] - b) * .62) + .05 * (fbm(P[k], 14, 3, seed) - .5)
                c.blend(j, lin("37342a"), (1 - smooth(w * .4, w, q)) * r.uniform(.25, .6), .72)
            if seed % 4 == 2:
                a, b = r.uniform(lo + .1, hi - .1), r.uniform(s0 + .08, s1 - .08)
                q = (np.abs(x[k] - a) < .045) & (np.abs(s[k] - b) < .075)
                c.blend(j[q], lin("a9aaa6"), .9, .42, .6)
                c.h[j[q]] += .0006 * (fbm(P[k][q], 60, 3, 9) - .2)
        # frames: rivet pairs, scuffed cap; structure: primer, rivets along the stringers
        i = c.at(f"Cab_Frames_{tag}")
        P = c.P[i]
        x, s = P[:, 0], s_of(P[:, 1], P[:, 2])
        c.blend(i, GREY, 1)
        dx = np.min([np.abs(x - f) for f in FRAMES], 0)
        rivets(c, i, dx, s, [.015], .052)
        c.cells(i, "x", [(a + b) / 2 for a, b in zip(FRAMES[:-1], FRAMES[1:])], .8)
        i = c.at(f"Cab_Structure_{tag}")
        P = c.P[i]
        x, s = P[:, 0], s_of(P[:, 1], P[:, 2])
        c.blend(i, PRIMER, np.where(s > .5, 1, .35 + .25 * smooth(.35, .65, fbm(P, 3, 3, 12))))
        c.blend(i, GREY, np.where(s <= .5, .6, 0))
        rivets(c, i, s, x, [.13, .29], .040)
        rivets(c, i, x, s, [f + q for f in FRAMES for q in (.012, -.012)], .040)
        up = np.flatnonzero(s > .9)
        rivets(c, i[up], s[up], x[up], [q + e for q in (1.12, 1.30, 1.48, 1.66, 1.86, 2.08, 2.30, 2.50) for e in (.0, )], .036)
        low = s < .16
        c.blend(i, lin("2c2a25"), np.where(low, .75 * smooth(.16, .0, s) * smooth(.25, .65, fbm(P, 9, 4, 13)), 0), .85)                                         # muck collects by the floor
        i = c.at(f"Cab_Trim_{tag}", mat="interior")
        P = c.P[i]
        x, s = P[:, 0], s_of(P[:, 1], P[:, 2])
        c.blend(i, lin("6d716c"), 1)
        k = np.flatnonzero((np.abs(s - RAIL_S) < .024))
        c.blend(i[k], lin("8f918e"), .6, .42, .65)
        rivets(c, i[k], np.abs(s[k] - RAIL_S), x[k], [.0], .127)
        k = np.flatnonzero(np.abs(s - LOW) < .03)
        rivets(c, i[k], s[k], x[k], [LOW + .002], .095)
        for q, xf, xa, kind in bays(side):
            if kind == "W":
                xc = (xf + xa) / 2
                k = np.flatnonzero((x > xa) & (x < xf) & (s > .97) & (s < 1.60))
                rr = np.hypot(x[k] - {0: 4.88, 4: 2.85, 8: .76, 12: -1.37, 16: -3.43}[q], c.P[i[k], 2] - D.WINDOW_Z)
                ang = np.arctan2(c.P[i[k], 2] - D.WINDOW_Z, x[k] - xc)
                rivets(c, i[k], rr, ang * .285, [.2695], .285 * math.tau / 20)
                wall_label(c, i, xc + (.02 if side > 0 else -.02), D.WINDOW_Z - .3005, side, (.215, .032), ["EMERGENCY EXIT - PULL TAB PUSH WINDOW OUT"], lin("b89a26"))
            if kind == "A":
                xc = (xf + xa) / 2
                e = np.minimum(np.abs(x - xa - .035), np.abs(x - xf + .035))
                k = np.flatnonzero((x > xa) & (x < xf) & (s > .97) & (s < 1.57))
                rivets(c, i[k], np.minimum(np.minimum(x[k] - xa - .035, xf - .035 - x[k]), np.minimum(s[k] - .984, 1.55 - s[k])), np.where(np.minimum(x[k] - xa, xf - x[k]) < .055, s[k], x[k]), [.014], .072)
                wall_label(c, i, xc, 2.40, side, (.19, .075), ["ACCESS", "FUEL QTY JUNCTION BOX"] if side > 0 else ["ACCESS", "HYD SHUTOFF VALVE"])
                c.text(i, ["CLOSE BEFORE FLIGHT"], (xc, 2.19), .013, "right" if side > 0 else "left", INK, .75)
    i = c.at("Cab_DoorFrame", mat="interior")
    c.blend(i, GREY, 1)
    c.image(i, placard(["DOOR EXIT", "PULL HANDLE DOWN AND IN"], (.30, .034), lin("b89a26"), INK), (sum(D.DOOR_X) / 2, 2.785), (.30, .034), "left", rough=.5)
    c.plane(i, "z", [1.35, 1.9, 2.35], rivets=.04, seam=False)


def snaps(c, i, x, s, pts):
    """Snap fasteners in (x, s) coordinates."""
    for a, b in pts:
        k = np.flatnonzero((np.abs(x - a) < .012) & (np.abs(s - b) < .012))
        if len(k):
            d = np.hypot(x[k] - a, s[k] - b)
            m = 1 - smooth(.0058, .0070, d)
            c.blend(i[k], lin("77756c"), m, .38, .9)
            c.h[i[k]] += .0016 * m - .0009 * (1 - smooth(.0015, .0028, d))
            c.col[i[k]] *= (1 - .5 * np.exp(-((d - .0074) / .0014) ** 2))[:, None]


# ------------------------------------------------------------ floor, ceiling
def grit(c, i, a, seed=5):
    """Non-skid coating: coarse sand in paint. a: how much of it is left."""
    P = c.P[i]
    n = fbm(P, 260, 2, seed)
    c.blend(i, lin("2b2c2c"), a * .92, .93, 0)
    c.h[i] += a * .0011 * (n - .5)
    c.col[i] *= (1 + a * .35 * (n - .5))[:, None]


def cabin(c):
    i = c.at("Cab_Floor", mat="floor")
    P = c.P[i]
    x, y = P[:, 0], P[:, 1]
    top = P[:, 2] > FZ - .004
    c.blend(i, lin("4d5052"), .85, .60, .1)
    edge = .46 + .010 * (fbm(P, 9, 3, 2) - .5)
    lane = (1 - smooth(edge - .004, edge + .004, np.abs(y))) * top
    door = (1 - smooth(.42, .43, np.abs(x - sum(D.DOOR_X) / 2))) * (y < -.3) * (y > -1.01) * top
    bare = .85 * smooth(.34, .0, np.abs(y + .03 * np.sin(1.7 * x))) * smooth(.30, .62, fbm(P, (2.6, 4.5, 4.5), 5, 7))                          # boots wear the middle through
    grit(c, i, np.clip(np.maximum(lane, door) * (1 - .72 * bare), 0, 1))
    # panel joints with countersunk screws
    flat = i[top & (np.abs(y) < 1.017)]
    c.plane(flat, "y", [-.508, .508], rivets=.075, inset=.013)
    c.plane(flat, "x", [FX0 + CELL * k for k in (3, 7, 9, 12, 15, 18)], rivets=.080, inset=.013)
    # rims and ratings of the tie-down fittings
    q = c.P[flat]
    fx, fy = (q[:, 0] - FX0) / CELL, (q[:, 1] + 1.016) / CELL
    gx, gy = (fx - np.floor(fx) - .5) * CELL, (fy - np.floor(fy) - .5) * CELL
    rr = np.hypot(gx, gy)
    inside = (fx < NX) & (fx > 0) & ~((q[:, 0] > HATCH[0]) & (q[:, 0] < HATCH[1]) & (np.abs(q[:, 1]) < .508))
    c.blend(flat, lin("8d8e8c"), np.where(inside, np.exp(-((rr - .053) / .004) ** 2) * .8, 0), .4, .8)
    for k in range(NX):
        cx = FX0 + (k + .5) * CELL
        for j, cy in enumerate((-.762, -.254, .254, .762)):
            if HATCH[0] < cx < HATCH[1] and abs(cy) < .5:
                continue
            big = j in (0, 3) and k % 4 == 1
            if big or (k + j) % 3 == 0:
                c.text(flat, ["10000 LB" if big else "5000 LB"], (cx - (.105 if big else .078), cy), .016 if big else .012, "top", YEL if big else PALE, .7)
    for k, st in enumerate(range(160, 482, 40)):                             # station marks along the left lane edge
        c.text(flat, [f"STA {st}"], (4.80 - k * 1.016, .565), .022, "top", PALE, .72)
        c.text(flat, [f"{st}"], (4.80 - k * 1.016, -.545), .022, "top", PALE, .6)
    line = np.abs(np.abs(q[:, 1]) - .490)
    worn = smooth(.30, .52, fbm(q, 22, 4, 31))
    c.blend(flat, YEL, (1 - smooth(.010, .012, line)) * worn * .8 * (np.abs(q[:, 1]) > .3), .7, 0)                                            # lane edge line, mostly worn off
    c.text(flat, ["CARGO HOOK", "RESCUE HATCH BELOW"], (HATCH[1] + .09, 0), .030, "top", YEL, .75)
    side_ = np.flatnonzero((np.abs(y) > 1.0165) & (np.abs(y) < 1.146))
    c.blend(i[side_], lin("8a8c8b"), .75, .45, .7)
    c.blend(i[np.abs(y) > 1.146], lin("2a2823"), .7, .85, 0)
    i = c.at("Cab_Hatch", mat="floor")
    P = c.P[i]
    grit(c, i, np.where(P[:, 2] > FZ - .003, .9 - .6 * smooth(.3, .1, np.abs(P[:, 1])) * smooth(.35, .6, fbm(P, 5, 4, 9)), 0))
    hx, hy = (HATCH[0] + HATCH[1]) / 2, HATCH[2]
    e = np.minimum(P[:, 0] - HATCH[0], np.minimum(HATCH[1] - P[:, 0], hy - np.abs(P[:, 1])))
    st = ((P[:, 0] + P[:, 1]) / .09) % 1 > .5
    on = (e < .038) * smooth(.28, .45, fbm(P, 16, 4, 11))
    c.blend(i, YEL, on * st * .9, .62, 0), c.blend(i, INK, on * ~st * .8, .62, 0)
    c.text(i, ["RESCUE HATCH"], (hx + .25, 0), .045, "top", PALE, .75)
    c.text(i, ["LIFT BOTH HANDLES"], (hx + .19, 0), .020, "top", PALE, .7)
    c.text(i, ["DO NOT STEP WHEN UNLATCHED"], (hx - .25, 0), .022, "top", YEL, .8)
    c.blend(c.at("Cab_FloorRings", mat="metal_dark"), lin("3a3a38"), .6, .45, .5)
    # ceiling
    i = c.at("Cab_Ceiling")
    P = c.P[i]
    c.blend(i, GREY, 1)
    deep = P[:, 2] > CZ + .02
    c.blend(i, PRIMER, deep * 1.0)
    c.plane(i, "x", FRAMES, rivets=.045, seam=False)
    b = np.flatnonzero((np.abs(np.abs(P[:, 1]) - TROUGH) < .06) & (P[:, 2] < CZ + .004))
    rivets(c, i[b], np.abs(P[b, 1]), P[b, 0], [TROUGH + .010], .045)
    i = c.at("Cab_CeilingCovers", mat="interior")
    c.blend(i, lin("71756f"), 1)
    c.cells(i, "x", FRAMES, 1.0)
    for k, x in enumerate((3.865, 2.30, .76, -.815, -2.40)):
        c.image(i, placard((["DRIVE SHAFT", "NO HAND HOLD"], ["FLT CONTROL TUBES", "KEEP CLEAR"])[k % 2], (.13, .045), lin("b03022") if k % 2 else PALE, PALE if k % 2 else INK), (0, 0), (.13, .045), ((x - .10, .16, CZ - .003), (0, -1, 0), (-1, 0, 0)), rough=.5)
    c.blend(c.at("Cab_FloorSill"), PRIMER, .8)


# ------------------------------------------------------------ gear, seats
def bands(c, i, xs, colour, w=.022, gap=None):
    """Identification tape round pipes that run fore and aft."""
    x = c.P[i, 0]
    for q in xs:
        k = np.abs(x - q) < w / 2
        c.blend(i[k], colour, .92, .5, 0)


def dial(kind):
    """Pressure gauge face."""
    n = 256
    im = Image.new("RGB", (n, n), (12, 12, 12))
    d = ImageDraw.Draw(im)
    for k in range(31):
        a = math.radians(225 - k * 9)
        r0 = .36 if k % 5 == 0 else .41
        d.line([(n / 2 + math.cos(a) * n * r0, n / 2 - math.sin(a) * n * r0), (n / 2 + math.cos(a) * n * .46, n / 2 - math.sin(a) * n * .46)], fill=(225, 225, 215), width=5 if k % 5 == 0 else 2)
    for a0, a1, col in ((-45, 0, (190, 30, 20)), (0, 60, (190, 150, 20)), (60, 170, (30, 140, 60))):
        d.arc([n * .02, n * .02, n * .98, n * .98], -a1, -a0, fill=col, width=8)
    a = np.asarray(im, np.float32) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    t, _, _ = lettering.render(kind, 30)
    y, x = int(n * .66), (n - t.shape[1]) // 2
    a[y:y + t.shape[0], x:x + t.shape[1]] = np.maximum(a[y:y + t.shape[0], x:x + t.shape[1]], t[..., None] * .7)
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    return np.concatenate([a, (np.hypot(u, v) < 1).astype(np.float32)[..., None]], 2).astype(np.float32)


def wall_view(x, z, side, off):
    """(origin, right, up) of a face standing `off` metres into the hold from the lining."""
    (y, zz), n = sec(z - FZ, -off)
    return (x, y * side, zz), (side, 0, 0), (0, side * -n[1] if n[1] else 0, -n[0] if n[1] else 1)


def gear(c):
    from ch47_cabin_gear import RAMP_CTL
    # seats: red nylon, faded unevenly, olive webbing with stitched seams
    for n, e, x, v in SEATS:
        i = c.at(f"Seat_{n}_*", mat="cushion")
        r = np.random.default_rng(int(n[1:]) * 7 + (e > 0) * 101)
        P = c.P[i]
        f = r.uniform(0, 1)
        col = FABRIC * (1 - .30 * f) + lin("94402f") * .30 * f
        if n in ("R05", "L11"):
            col = lin("55553f")                                              # replacements in olive
        c.blend(i, col, 1, .86)
        c.blend(i, col * .55, .35 * smooth(.45, .75, fbm(P, 7, 4, 50 + v)))
        c.h[i] += .0016 * (fbm(P, (22, 9, 9), 3, 60 + int(n[1:])) - .5)
        c.blend(i, lin("a88073"), .22 * smooth(.5, .8, fbm(P, 11, 4, 70)))                                                                    # sun and wear bleach it
        c.blend(i, lin("2a2018"), .55 * smooth(.55, .85, fbm(P, 5, 4, 33 + int(n[1:]) * 3)), .8)                                               # sweat, oil, mud
        u = P[:, 0] - x
        for s_ in (.212, .206):
            d = np.abs(np.abs(u) - s_)
            groove(c, i, d, .0018, .0008, .30)
            thread(c, i, d, P[:, 2] + P[:, 1], lin("c08a78"), .010)
        back = c.at(f"Seat_{n}_Back", mat="cushion")
        c.text(back, ["SEAT " + n], (x - e * .0, FZ + .885), .040, "right" if e > 0 else "left", PALE, .75)
        c.text(back, ["CAPACITY 250 LB"], (x, FZ + .835), .019, "right" if e > 0 else "left", PALE, .7)
        i = c.at(f"Seat_{n}_*", mat="webbing")
        c.blend(i, (lin("4c4b3d"), lin("3b3c36"), lin("57523f"))[int(r.integers(0, 3))], 1, .9)
    i = c.at("Seat_*", mat="webbing")
    P = c.P[i]
    c.h[i] += .00035 * np.sin(P[:, 0] * 900) * np.sin((P[:, 1] + P[:, 2]) * 900)
    i = c.at("Seat_*", mat="metal_bare")
    c.blend(i, lin("9c9d9a"), .8, .40, .9)
    # pipes: identification tape; ducts: wrap seams
    i = c.at("Cab_Services", "RampBay_Lines")
    P = c.P[i]
    tr = i[(np.abs(P[:, 1]) < .3) & (P[:, 1] > -.03)]
    for k, q in enumerate(np.arange(-3.9, 5.4, .77)):
        bands(c, tr, [q], lin("234f86")), bands(c, tr, [q + .024], lin("c0a01e"))
    rt = i[P[:, 1] < -.6]
    for q in np.arange(-3.6, 4.0, .93):
        bands(c, rt, [q], lin("234f86")), bands(c, rt, [q + .024], lin("c0a01e"))
    ft = i[(P[:, 1] < -.05) & (P[:, 1] > -.26) & (P[:, 2] > 3.03)]
    c.blend(ft, lin("7c7f5e"), .85, .55, 0)                                  # push rods in primer green
    i = c.at("Cab_HeaterDuct", mat="liner")
    P = c.P[i]
    c.blend(i, lin("85867c"), 1, .78)
    d = np.abs(((P[:, 0] + .10 * np.arctan2(P[:, 2] - 2.85, P[:, 1] - .95)) / .11) % 1 - .5) * .11
    groove(c, i, d, .0022, .0009, .22)
    c.h[i] += .002 * (fbm(P, 24, 3, 8) - .5)
    for k, q in enumerate((2.6, -.9, -2.9)):
        c.image(i, placard(["HOT AIR >"], (.12, .03), lin("a9511c"), PALE), (0, 0), (.12, .03), ((q, .945, 2.80), (1, 0, 0), (0, .55, .83)), rough=.5)
    # boxes on the walls
    i = c.at("Cab_WallGear", mat="metal_dark")
    P = c.P[i]
    c.blend(i, lin("303331"), 1, .5)
    lab = lambda x, z, side, off, size, lines, bg=INK, fg=PALE: c.image(i, placard(lines, size, bg, fg, border=False), (0, 0), size, wall_view(x, z, side, off), rough=.45)
    for x, z, e, o_ in ((4.34, 2.22, 1, -.010), (-3.905, 2.42, -1, -.002), (-3.90, 2.25, 1, -.002)):
        lab(x, z + .062, e, .0635 + o_, (.10, .017), ["ICS STATION"])
        lab(x, z - .042, e, .0635 + o_, (.10, .014), ["PVT  1  2  3"])
        lab(x, z + .012, e, .0635 + o_, (.09, .014), ["VOL    SEL"])
    zc, xc = RAMP_CTL[2] - .02, RAMP_CTL[0]
    lab(xc, zc + .098, -1, .0715, (.125, .020), ["RAMP CONTROL"], lin("a5231a"))
    for dz, t in ((.070, "UP"), (.030, "STOP"), (-.035, "DOWN")):
        lab(xc - .012, zc + dz, -1, .0715, (.040, .016), [t])
    lab(xc, zc - .062, -1, .0715, (.13, .014), ["TOE FLAPS IN BEFORE UP"])
    xc, zc = -2.40, 2.345
    faces = (("UTIL", "PSI"), ("NO 1", "PSI"), ("NO 2", "PSI"), ("ACC", "PSI"), ("OIL", "TEMP"))
    for (a, b, q), t in zip(((-.125, .135, .037), (0, .135, .037), (.125, .135, .037), (-.125, .015, .029), (-.02, .015, .029)), faces):
        o_, r_, u_ = wall_view(xc - a, zc + b, -1, .055 - .012)
        c.image(c.at("Cab_WallGear", mat="metal_dark"), dial(list(t)), (0, 0), (2 * q, 2 * q), (o_, r_, u_), rough=.15)
        lab(xc - a, zc + b - .055, -1, .036, (.075, .016), [" ".join(t[:1]) + " " + t[1]])
    lab(xc, zc + .203, -1, .036, (.28, .020), ["HYDRAULIC MAINTENANCE PANEL"])
    for a, t in ((-.13, "FILL"), (-.04, "BYPASS"), (.05, "DRAIN")):
        lab(xc - a, zc - .137, -1, .036, (.060, .016), [t])
    lab(xc - .02, zc - .205, -1, .036, (.24, .016), ["HAND PUMP - UTILITY SYSTEM"])
    i = c.at("Cab_WallGear", mat="red")
    for x, e in ((-2.90, 1), (4.20, -1)):
        q = i[np.abs(c.P[i, 0] - x) < .05]
        c.image(q, placard(["FIRE", "PULL PIN"], (.066, .060), PALE, REDI), (x, 2.33 - .01 if e > 0 else 2.23), (.066, .060), "right" if e > 0 else "left", rough=.4)
    q = i[(c.P[i, 0] < -3.8) & (np.abs(c.P[i, 1]) < .2)]
    c.image(q, placard(["EXIT"], (.20, .036), REDI, PALE, border=False), (0, CZ - .030), (.20, .036), "fwd", rough=.35, glow=.35)
    i = c.at("Cab_SoftGear", mat="tarp")
    c.blend(i, lin("4f5440"), .8)
    for x, z, e in ((1.81, 2.36, 1), (-.30, 2.40, -1), (3.39, 2.36, 1)):
        q = i[(np.abs(c.P[i, 0] - x) < .15) & (np.abs(c.P[i, 1]) > .9)]
        c.text(q, ["FIRST AID"], (x, z - .038), .9, "right" if e > 0 else "left", PALE, .9, width=.135)
        for w, h in ((.060, .020), (.020, .060)):
            c.image(q, np.ones((8, 8), np.float32), (x, z + .052), (w, h), "right" if e > 0 else "left", REDI, .95)
    # companionway
    i = c.at("Cab_Companionway", mat="interior")
    c.blend(i, GREY, 1)
    c.plane(i, "z", [1.40, 1.545, 2.06], rivets=.05, seam=False)
    for z, t in ((1.90, ["HEATER"]), (2.89, ["CIRCUIT BREAKERS - UTILITY"])):
        c.image(i, placard(t, (.30, .030), INK, PALE, border=False), (-.785, z), (.30, .030), "aft", rough=.45)
    c.image(i, placard(["CAUTION", "HEATER EXHAUST HOT", "KEEP COVER CLOSED"], (.17, .09), lin("b89a26"), INK), (-.94, 1.72), (.17, .09), "aft", rough=.5)
    i = c.at("Cab_Avionics", mat="metal_dark")
    P = c.P[i]
    c.blend(i, lin("2b2d2d"), 1, .52)
    rows = [(1.05, .30), (1.40, .22), (1.72, .30), (2.02, .42), (2.36, .26), (2.66, .30)]
    names = (("AFCS NO 1", "AFCS NO 2"), ("RT-1523", "KY-58"), ("DATA CONC", "ICS CTRL"), ("GPS/INU", "XPNDR"), ("RECT 1", "RECT 2"), ("HF PWR", "MAINT REC"))
    for (z, w), t in zip(rows, names):
        for k, y in enumerate((.46 + w / 2, .46 + w + .15)):
            c.image(i, placard([t[k]], (.13, .024), lin("9a9b96"), INK, border=False), (y, z + .175), (.11, .018), "aft", rough=.4)
    q = i[P[:, 1] < -.4]
    for k in range(7):
        c.text(q, [("FUEL 1", "FUEL 2", "HYD UTIL", "RAMP PWR", "CABIN LT", "ICS", "WINCH")[k]], (-.785 - .0, 2.26 + k * .072 - .026), .0135, "aft", PALE, .9)
    # winch, tools, straps
    c.blend(c.at("Winch", mat="metal_dark"), lin("3b3f33"), .8, .5)
    i = c.at("Winch", mat="metal_dark")
    c.text(i, ["CAPACITY 3000 LB"], (4.165, FZ + .235), .016, "left", PALE, .8)
    c.blend(c.at("Cargo_Straps*", mat="webbing"), lin("a5761c"), .9, .85)
    c.blend(c.at("Litter_Rack", mat="tarp"), lin("4c5038"), .9)
    c.blend(c.at("Litter_Rack", mat="webbing"), lin("2f2f2b"), .8)
    i = c.at("Cab_Curtain", mat="cushion")
    c.blend(i, lin("23251f"), .8)
    c.blend(c.at("RampBay_Hydraulics", mat="metal_dark"), lin("4a4d49"), .8, .5)
    i = c.at("RampBay_Hydraulics", mat="metal_dark")
    c.image(i, placard(["HYD RESERVOIR", "MIL-PRF-83282"], (.17, .05), lin("234f86"), PALE), (0, 0), (.17, .05), ((-5.05, -.13, 2.868), (0, -1, 0), (.63, 0, -.63)), rough=.5)


# ------------------------------------------------------------ ramp
def to_ramp(P):
    q = P - np.array(RH, np.float32)
    return q @ np.array(RU, np.float32), P[:, 1], q @ np.array(RW, np.float32)


def ramp(c):
    i = c.at("Ramp_Floor", mat="floor")
    P = c.P[i]
    u, y, w = to_ramp(P)
    top = w > -.004
    c.blend(i, lin("4d5052"), .85, .60, .1)
    lane = (1 - smooth(.955, .960, np.abs(y))) * smooth(.045, .05, u) * top
    wear = smooth(.55, .1, np.abs(np.abs(y) - .12 * np.sin(2 * u))) * smooth(.34, .66, fbm(P, (1.8, 4.5, 1.8), 4, 7))
    grit(c, i, np.clip(lane * (1 - .75 * wear), 0, 1))
    cle = w > .003
    c.blend(i, lin("8b8c8a"), np.where(cle, .35 + .5 * smooth(.35, .65, fbm(P, 30, 3, 4)), 0), .42, .8)                                          # cleat tops polished bright
    org, rt, up = rp(0, 0, 0), (0, -1, 0), tuple(-RU)
    im = lambda a, u0, y0, size, **k: c.image(i, a, (0, 0), size, (tuple(rp(u0, y0, 0)), rt, up), **k)
    im(stripes(1.9, .05, 20), .072, 0, (1.90, .045), rough=.7)
    for yy in (-.76, .26):
        t, lw, lh = lettering.render(["5000 LB"], 60)
        im(t, .40, yy, (.012 * lw, .012 * lh), colour=PALE, alpha=.7)
    for yy, tx in ((-.52, ["NO STEP ON", "FOLDED FLAPS"]), (.52, ["LOAD LIMIT", "SEE T.O. TABLE 6-2"])):
        t, lw, lh = lettering.render(tx, 60)
        im(t, 1.61, yy, (.026 * lw, .026 * lh), colour=YEL, alpha=.75)
    i = c.at("Ramp_ToeFlaps", mat="floor")
    P = c.P[i]
    u, y, w = to_ramp(P)
    c.blend(i, lin("4a4d4c"), .9, .62, .1)
    down = c.N[i] @ np.array(RW, np.float32) < -.5                           # this side is walked on once the flaps are out
    grit(c, i, np.where(down, 1 - .6 * smooth(.35, .65, fbm(P, 6, 4, 9)), 0))
    e = u - (D.RAMP_LEN - TOE_L)
    st = ((y + u) / .10) % 1 > .5
    k = (e < .055)
    c.blend(i[k & st], YEL, .85, .6, 0), c.blend(i[k & ~st], INK, .8, .6, 0)
    for yy in (0, .645, -.645):
        t, lw, lh = lettering.render(["UNFOLD AFT", "HOOK BEFORE FLIGHT"], 60)
        c.image(i, t, (0, 0), (.022 * lw, .022 * lh), (tuple(rp(D.RAMP_LEN - .20, yy + .12, .026)), rt, up), colour=PALE, alpha=.8)
    # skin outside
    i = c.at("Ramp_Skin", "Ramp_SideBeams", "Ramp_CargoDoor", "Ramp_Ears", mat="paint")
    dn = i[c.N[i, 2] < -.3]
    c.plane(dn, "x", [-4.45, -5.05, -5.65, -6.17], rivets=.045, inset=.014)
    c.plane(dn, "x", [-6.72, -7.18], rivets=.045, inset=.014)
    c.plane(dn, "y", [-.62, 0, .62], rivets=.045, inset=.014)
    c.cells(dn, "y", [-.62, 0, .62], .7)
    j = c.at("Ramp_CargoDoor", mat="interior")
    c.blend(j, GREY, 1)
    c.plane(j, "y", [-.436, -.404, .404, .436], rivets=.06, seam=False)
    for yy, tx in ((.0, ["CARGO DOOR", "STOW BEFORE LOWERING RAMP"]),):
        q = j[c.N[j, 2] > .3]
        p = Vector((-6.95, 0, under(-6.95, 0)))
        n = Vector((-4.533 - p.x, 0, 5.443 - p.z)).normalized()
        o_ = p + n * .0225
        c.image(q, placard(tx, (.30, .07), lin("b89a26"), INK), (0, 0), (.30, .07), (tuple(o_ + Vector((0, -.21, 0))), (0, -1, 0), tuple(Vector((0, 1, 0)).cross(n))), rough=.5)
    j = c.at("Ramp_SideBeams", "Ramp_Skin", mat="interior")
    c.blend(j, GREY, 1)
    yb = np.flatnonzero((np.abs(c.P[j, 1]) > .98) & (c.N[j, 2] > .5))
    st = ((c.P[j[yb], 0]) / .16) % 1 > .5
    edge = np.abs(np.abs(c.P[j[yb], 1]) - 1.000) < .014
    c.blend(j[yb[edge & st]], YEL, .8, .6, 0), c.blend(j[yb[edge & ~st]], INK, .7, .6, 0)
    # bay above the ramp
    i = c.at("RampBay_Skin", mat="interior")
    P = c.P[i]
    c.blend(i, PRIMER, 1)
    c.blend(i, GREY, .55 * smooth(.42, .58, fbm(P, 2.2, 3, 19)))
    from ch47_cabin_ramp import AFT
    c.plane(i, "x", [q + e for q in AFT for e in (.013, -.013)], rivets=.045, seam=False)
    i = c.at("RampBay_Frames")
    c.blend(i, GREY, 1)
    dx = np.min([np.abs(c.P[i, 0] - f) for f in AFT], 0)
    P = c.P[i]
    rivets(c, i, dx, np.where(np.abs(c.N[i, 2]) > .7, P[:, 1], P[:, 2]), [.010], .05)
    i = c.at("RampBay_Blankets")
    P = c.P[i]
    c.blend(i, lin("696c60"), 1)
    c.h[i] += .0022 * (fbm(P, 9, 3, 41) - .5)
    st = [-4.085] + AFT
    for a, b in zip(st[1:4], st[:3]):
        lo, hi = a + .026, b - .026
        for t in np.linspace(lo, hi, 5):
            groove(c, i, np.abs(P[:, 0] - t), .0042, .003, .4)
    for z in np.arange(1.6, 3.0, .125):
        groove(c, i, np.where(np.abs(c.N[i, 2]) < .8, np.abs(P[:, 2] - z), 9), .0042, .003, .4)
    i = c.at("Ramp_RamBarrel_*", mat="metal_dark")
    c.blend(i, lin("4b4e48"), .9, .48)


def floor_wear(c, i, mud=.0, Q=None):
    """Weathering of the walked surfaces: finer and quieter than the general one, because the player looks at it all the time."""
    P, up = c.P[i], np.clip(c.N[i, 2], 0, 1)
    Q = P if Q is None else Q                                                # positions in the plane of the floor, so that scratches run along it
    b, f, cav = fbm(P, 1.6, 4, 1), fbm(P, 46, 3, 3), 1 - c.ao[i]
    c.col[i] *= (1 + .26 * (b - .5) + .14 * (f - .5))[:, None]
    c.blend(i, lin("6f6d66"), (.30 + mud) * smooth(.45, .8, fbm(P, 7, 4, 19)) * up, .88, 0)
    for sc, seed, a in (((5, 190, 190), 23, .45), ((190, 7, 190), 24, .13), ((30, 150, 150), 25, .30)):                                         # drag marks: mostly fore and aft
        c.blend(i, lin("9b9c9a"), a * smooth(.745, .80, fbm(Q, sc, 3, seed)) * smooth(.45, .65, fbm(P, 1.9, 3, seed)) * up, .40, .8)
    c.blend(i, lin("24211c"), np.clip(1.2 * cav, 0, .75), .85, 0)
    c.col[i] *= (1 - np.clip(.6 * cav ** 1.5, 0, .5))[:, None]
    c.rough[i] = np.clip(c.rough[i] + .16 * (f - .5) + .08 * (b - .5), .2, 1)


def paint(c):
    if c.set not in SETS:
        return
    if c.set in ("cabin", "ramp"):                                           # floor_wear() does the walked surfaces
        c.kind = np.array(["walked" if x == "floor" else k for x, k in zip(c.g["mats"], c.kind)])
    with level(c):
        {"cabin": cabin, "liner": liner, "cabin_gear": gear, "ramp": ramp}[c.set](c)


def late(c):
    """Traffic, grease and spills, over the general weathering."""
    if c.set not in SETS:
        return
    with level(c):
        i = c.at("Cab_Floor", "Cab_Hatch", mat="floor")
        if len(i):
            floor_wear(c, i)
            c.footwear(i, [(-4.1, .05), (-2.0, -.08), (.3, .06), (2.4, -.05), (4.6, .04), (5.7, 0)], .34, .32)
            c.footwear(i, [(4.75, 0), (4.79, -1.1)], .26, .32)
            P = c.P[i]
            for x, y, r in ((-2.9, -.55, .16), (-3.8, .35, .22), (-3.6, -.2, .10), (1.9, .62, .09), (4.1, -.62, .15), (.9, -.15, .06)):               # hydraulic drips and oil
                d = np.hypot(P[:, 0] - x, P[:, 1] - y) + .10 * (fbm(P, 11, 4, 77) - .5)
                c.blend(i, lin("15130f"), (1 - smooth(r * .45, r, d)) * .62, .30, 0)
            c.blend(i, lin("1a1713"), .6 * smooth(-3.98, -4.10, P[:, 0]) * smooth(.3, .6, fbm(P, 18, 3, 5)), .45, 0)                                   # grease by the hinge
            for y in (-.72, -.40, .43, .75):                                 # long scars from pallets and skids
                d = np.abs(P[:, 1] - y - .012 * np.sin(P[:, 0] * 1.1 + y * 9))
                c.blend(i, lin("a5a6a4"), (1 - smooth(.002, .0055, d)) * smooth(.54, .66, fbm(P, (1.1, 3, 3), 3, 61 + int(y * 10))) * .6, .35, .9)
        i = c.at("Ramp_Floor", mat="floor")
        if len(i):
            P = c.P[i]
            u, y, w = to_ramp(P)
            floor_wear(c, i, .15, np.stack([u, y, w], 1).astype(np.float32))
            c.blend(i, lin("8b887f"), .30 * smooth(.62, .15, np.abs(y)) * smooth(.36, .68, fbm(P, (4, 12, 4), 4, 33)), .55, .4)
            c.blend(i, lin("7b6f5e"), .38 * smooth(.6, 2.3, u) * smooth(.3, .75, fbm(P, 6, 4, 8)), .9, 0)                                              # dried mud carried up from outside
            c.blend(i, lin("1a1713"), .65 * smooth(.13, .04, u) * smooth(.25, .6, fbm(P, 18, 3, 5)), .42, 0)
        i = c.at("Ramp_ToeFlaps", mat="floor")
        if len(i):
            floor_wear(c, i, .25, np.stack(to_ramp(c.P[i]), 1).astype(np.float32))
        for pat in (("Ramp_HingeFixed",), ("Ramp_Hardware",), ("Ramp_ToeHardware",)):
            j = c.at(*pat, mat="metal_dark")
            c.blend(j, lin("1b1712"), .5 * smooth(.35, .7, fbm(c.P[j], 26, 3, 15)), .38, 0)
        j = c.at("Ramp_RamRod_*", mat="metal_bare")
        c.blend(j, lin("c9c9c6"), .8, .16, 1)
        j = c.at("Cab_Frames_*")
        if len(j):                                                           # shoulders and cargo rub the frames at waist to head height
            P = c.P[j]
            a = smooth(1.2, 1.5, P[:, 2]) * smooth(2.5, 2.1, P[:, 2]) * (np.abs(P[:, 1]) < W + .004)
            c.blend(j, lin("9d9f9b"), .6 * a * smooth(.55, .70, fbm(P, (40, 40, 9), 4, 21)), .40, .7)
