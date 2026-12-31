"""CH-47 hold: floor, frames, blankets, ceiling, window reveals, companionway and the bay above the ramp."""
from ch47_cabin_base import *                                                # noqa: F401,F403

# How each bay between frames is dressed above the seat rail. Q quilted blanket, H two blankets with a strap between, B bare structure,
# P blanket with a document pocket, A access panel under a short blanket, W window, D the cabin door, N narrow bay full of conduits
BAYS_L = "WQHPWQBQWHAQWQBPWN"
BAYS_R = "DNQHWAQPWQQBWPHBWN"
WIN = {0: 4.88, 4: 2.85, 8: .76, 12: -1.37, 16: -3.43}
LOW = .41                                                                    # top of the uncovered strip along the floor
DOOR_S = float(s_of(1.1, D.DOOR_Z[1] + .02))
CELL, FX0, NX = .508, -4.105, 18                                             # tie-down grid: 20 inches
HATCH = (FX0 + 7 * CELL, FX0 + 9 * CELL, .508)                               # rescue hatch over the cargo hook


def bays(side):
    """(index, x_front, x_aft, letter) of every bay, front to back."""
    for i, c in enumerate(BAYS_L if side > 0 else BAYS_R):
        yield i, FRAMES[i], FRAMES[i + 1], c


def arc_s(a, b, extra=()):
    """Sample points along the section: ends, and enough in the rounded corner."""
    q = [a, b, *extra] + [S1 + (S2 - S1) * k / 7 for k in range(8)]
    return sorted({round(s, 5) for s in q if a <= s <= b})


# ------------------------------------------------------------ frames and longitudinal members
def rib(x, side, s0=0.0, s1=S3, web=.026, half=CAP, mat=0):
    prof = [(half - .001, web), (half - .001, .004), (half - .004, 0), (-half + .004, 0), (-half + .001, .004), (-half + .001, web)]
    ss = arc_s(s0, s1)
    P = [[(x + dx, *sec(s, o)[0]) for s in ss] for dx, o in prof]
    o = grid(P[::-1], mat)
    return o if side > 0 else flip_y(o)


def web(x, side, s0, s1, a=.004, b=SKIN):
    """The frame's web, seen from both sides where no blanket hides it."""
    ss = arc_s(s0, s1)
    P = [[(x + e, *sec(s, o)[0]) for s in ss] for e, o in ((.0015, b), (.0015, a), (-.0015, a), (-.0015, b))]
    o = grid(P[::-1])
    return o if side > 0 else flip_y(o)


def stringer(x0, x1, s, side, off=SKIN, h=.022, w=.018):
    """Hat-section stringer riveted to the skin."""
    prof = [(-w * 1.7, .001), (-w, .002), (-w * .7, h), (w * .7, h), (w, .002), (w * 1.7, .001)]
    P = [[(x, *sec(s + d, off - o)[0]) for d, o in prof] for x in (x0, x1)]
    o = grid(P)
    return o if side > 0 else flip_y(o)


def blanket_specs(side):
    """Every blanket as (x0, x1, s0, s1, seed, puff, kind); the painter stitches along the same cells."""
    out, right = [], side < 0
    for i, xf, xa, c in bays(side):
        seed = i * 7 + (3 if right else 0)
        if c in "DN":
            continue
        out.append((xa, xf, LOW + .012 * (seed % 3), RAIL_S - .010, seed + 100, .9, "low"))
        if c in "WA":
            out.append((xa, xf, 1.588 if c == "W" else 1.562, S3 - .012, seed, 1.0, c))
        elif c in "QP":
            out.append((xa, xf, .982, S3 - .012, seed, 1.0 if c == "Q" else .8, c))
        elif c == "H":
            sm = 1.80 + .05 * (seed % 3)
            out += [(xa, xf, .982, sm, seed, 1.0, c), (xa, xf, sm + .02, S3 - .012, seed + 50, 1.0, c)]
    return out


def quilt_cells(x0, x1, s0, s1):
    lo, hi = min(x0, x1) + .012, max(x0, x1) - .012
    return lo, hi, max(2, round((hi - lo) / .118)), max(1, round((s1 - s0) / .125))


def blanket(x0, x1, s0, s1, side, seed, puff=1.0):
    """Quilted acoustic blanket: vertices on the stitch lines and in the middle of the pockets, plus a hand-made sag."""
    r = random.Random(seed)
    lo, hi, nx, ns = quilt_cells(x0, x1, s0, s1)
    xs, ss = np.linspace(lo, hi, 2 * nx + 1), np.linspace(s0, s1, 2 * ns + 1)
    amp = [[r.uniform(.6, 1.25) for _ in range(ns)] for _ in range(nx)]
    lump = [r.uniform(-.003, .003) for _ in range(6)]
    O = {}
    for i, x in enumerate(xs):
        for j, s in enumerate(ss):
            edge = i in (0, 2 * nx) or j in (0, 2 * ns)
            a = amp[min(i // 2, nx - 1)][min(j // 2, ns - 1)]
            f = {0: 0, 1: .42, 2: 1}[(i % 2) + (j % 2)]
            u, v = (x - lo) / (hi - lo), (s - s0) / (s1 - s0)
            sag = .006 * math.sin(math.pi * u) + lump[0] * math.sin(5 * u + 3 * v) + lump[1] * math.sin(9 * v + 2)
            o = .0215 - puff * .016 * f * a - sag * (0 if edge else 1)
            O[i, j] = .013 + r.uniform(-.001, .001) if edge else max(.0015, o)
    ix, js = {round(float(x), 6): i for i, x in enumerate(xs)}, {round(float(s), 6): j for j, s in enumerate(ss)}
    return lining(list(xs), list(ss), lambda x, s: O[ix[round(float(x), 6)], js[round(float(s), 6)]], 0, .05, side)


def window_panel(xc, side, x0, x1):
    """Rigid trim panel with the round reveal that runs out to the pane."""
    lo, hi, s0, s1 = min(x0, x1) + .015, max(x0, x1) - .015, .983, 1.594
    sc, o, r = D.WINDOW_Z - FZ, .016, .2625
    put = lambda u, v, d: (u, sec(min(v, S1), o + d)[0][0], FZ + v)
    p = flat_hole((lo, hi, s0, s1), (xc, sc), r, 36, put)                    # (x, z) grid looks towards -y: the inside of the left wall
    ring = lambda rr, y: [(xc + rr * math.cos(t), y, D.WINDOW_Z + rr * math.sin(t)) for t in np.linspace(0, math.tau, 48, endpoint=False)]
    prof = [(.262, W + o + .001), (.276, W + o + .001), (.276, W + .010), (.272, W + .006), (.254, W + .006), (.249, W + .010), (.241, W + .040), (.2385, W + SKIN + .006)]
    loops = [ring(*q) for q in prof[1:]]
    n = 48
    v = [q for l in loops for q in l]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(loops) - 1) for j in range(n)]
    q = raw(v, f)
    seal = K.lathe([(.2385, 0), (.2385, .012), (.230, .012), (.226, .006), (.230, 0)], (xc, W + SKIN - .004, D.WINDOW_Z), (0, 1, 0), 40, SEAL)
    o = [p, q]
    if side < 0:
        flip_y(p), flip_y(q), flip_y(seal)
    return o + [seal]


def walls(m):
    for side, tag in ((1, "L"), (-1, "R")):
        ribs, blankets, bare, trims = [], [], [], []
        right = side < 0
        for i, x in enumerate(FRAMES):
            if right and i == 0:
                continue                                                     # the door's front jamb is made with the door frame
            s0 = DOOR_S if right and i == 1 else 0
            ribs.append(rib(x, side, s0))
            if s0 == 0:
                bare.append(web(x, side, -.008, LOW + .02))
                y = side * (W + .045)
                bare.append(bx((x, y, FZ + .035), (.034, .088, .055), .003, 0))                                     # foot of the frame on the floor beam
        for i, xf, xa, c in bays(side):
            seed = i * 7 + (3 if right else 0)
            if c == "D":
                # above the door: header structure, no blanket, because the hatch swings up here
                bare += [lining([xa, xf], arc_s(DOOR_S, S3), SKIN * .55, side=side)]
                bare += [stringer(4.33, xf, s, side, SKIN * .55, .02) for s in (1.95, 2.18, 2.42)]
            elif c == "N":
                bare.append(lining([xa, 4.30 if right and i == 1 else xf], arc_s(LOW, S3), SKIN, side=side))
            elif c == "W":
                trims += window_panel(WIN[i], side, xf, xa)
            elif c == "H":
                sm = 1.80 + .05 * (seed % 3)
                trims.append(lining([xa + .02, xf - .02], [sm - .012, sm + .032], .0075, 0, .03, side))
            elif c == "A":
                trims.append(lining([xa + .035, xf - .035], [.984, 1.55], .012, 0, .035, side))
            elif c == "B":
                bare.append(lining([xa, xf], arc_s(.66, S3), SKIN, side=side))
                bare += [stringer(xa, xf, s, side) for s in (1.12, 1.30, 1.48, 1.66, 1.86, 2.08, 2.30, 2.50)]
                bare += [web(x, side, .9, S3) for x in (xa, xf)]
        blankets = [blanket(*q[:4], side, *q[4:6]) for q in blanket_specs(side)]
        # strip along the floor: skin, two stringers and the floor-beam angle
        x_front = 4.30 if right else 5.20
        bare += [lining([-4.075, x_front], [-.012, LOW + .03], SKIN, side=side)]
        bare += [stringer(-4.075, x_front, s, side) for s in (.13, .29)]
        # seat and litter rail, a slotted extrusion on top of the frame caps
        prof = [(0, -.022), (.024, -.022), (.026, -.020), (.026, -.007), (.014, -.006), (.014, .006), (.026, .007), (.026, .020), (.024, .022), (0, .022)]
        for a, b in ((-4.09, -1.68), (-1.66, 1.05), (1.07, 3.14), (3.16, 4.30 if right else 5.14)):
            P = [[(x, W - d, FZ + RAIL_S + h) for d, h in prof] for x in (a, b)]
            g = grid(P)
            trims.append(g if side > 0 else flip_y(g))
        # lower retaining strip of the blankets
        for a, b in ((-4.06, -.56), (-.55, 3.15), (3.16, 4.28 if right else 5.14)):
            trims.append(lining([a, b], [LOW - .012, LOW + .016], -.003, 0, .02, side))
        m.part(f"Cab_Frames_{tag}", ribs, "Fuselage", "interior", "liner")
        m.part(f"Cab_Structure_{tag}", bare, "Fuselage", "interior", "liner")
        m.part(f"Cab_Blankets_{tag}", blankets, "Fuselage", "liner", "liner")
        m.part(f"Cab_Trim_{tag}", trims, "Fuselage", "interior", "liner")


# ------------------------------------------------------------ ceiling
COVERS = (1, 4, 6, 8, 11, 12, 15)                                            # bays whose service trough is closed by a panel; lights hang from these


def ceiling(m):
    o, cov, x0, x1 = [], [], -4.075, 5.69
    zt, t = 3.172, TROUGH
    g = grid([[(x, t, zt), (x, -t, zt)] for x in (x0, x1)])
    o.append(g)
    for e in (1, -1):
        # beam along the trough: cap below, web up to the roof
        prof = [(t + .034, CZ + .012), (t + .034, CZ - .003), (t + .030, CZ - .006), (t - .010, CZ - .006), (t - .014, CZ - .003), (t - .014, CZ + .003), (t - .002, CZ + .006), (t - .002, zt)]
        b = grid([[(x, y, z) for y, z in prof] for x in (x0, x1)], flip=False)
        o.append(b if e > 0 else flip_y(b))
    for x in FRAMES + [5.62]:                                                # cross ties over the pipes
        P = [[(x + dx, y, z) for y in (t, -t)] for dx, z in ((-.022, zt), (-.022, 3.120), (.022, 3.120), (.022, zt))]
        o.append(grid(P))
    # trough bays ahead of the last frame: companionway ceiling out to the walls
    ss = arc_s(1.55, S3)
    for side in (1, -1):
        a = 5.20 if side > 0 else 5.24
        o.append(lining([a, 5.69], ss, .02, side=side))
    for i in COVERS:
        a, b = FRAMES[i + 1] + .032, FRAMES[i] - .032
        c = bx(((a + b) / 2, 0, CZ + .002), (b - a, 2 * t - .034, .010), .003)
        cov.append(drop_faces(c, lambda p, n: n.z > .5))
        for y in (.17, -.17):
            c = bx(((a + b) / 2, y, CZ - .005), (b - a - .06, .028, .006), .0025)                                    # stiffening beads
            cov.append(drop_faces(c, lambda p, n: n.z > .5))
        cov += [K.cyl((x, y, CZ - .001), (x, y, CZ - .0075), .008, seg=8, bev=.002, mat=BARE) for x in (a + .025, b - .025) for y in (t - .035, 0.09, -.09, -t + .035)]
    m.part("Cab_Ceiling", o, "Fuselage", "interior", "cabin")
    m.part("Cab_CeilingCovers", cov, "Fuselage", "interior", "cabin")


# ------------------------------------------------------------ door frame on the right
def door_frame(m):
    (xf, xa), (z0, z1) = D.DOOR_X, D.DOOR_Z
    y0, y1 = -W, -(W + SKIN + .004)
    ym = (y0 + y1) / 2
    zs = sec(DOOR_S, 0)[0]
    o = [bx((xa - .031, ym + .002, (FZ + 2.80) / 2), (.058, SKIN + .010, 2.80 - FZ), .004),
         bx((xf + .025, ym + .002, (FZ + 2.80) / 2), (.046, SKIN + .010, 2.80 - FZ), .004),
         bx(((xa + xf) / 2, -(zs[0] + SKIN * .45), z1 + .026), (xf - xa + .02, SKIN + .03, .048), .004),
         bx(((xa + xf) / 2, ym + .006, z0 - .010), (xf - xa, SKIN + .03, .024), .003)]                             # sill, flush with the airstair hinge
    o += [K.box(((xa + xf) / 2 + dx, ym, z0 + .003), (.012, SKIN, .005), .0015, BARE, None, 1) for dx in np.linspace(-.38, .38, 11)]
    # hold-open catches and a grab handle on the aft jamb
    o += [bx((xa - .031, y0 + .012, z), (.030, .022, .05), .003, DARK) for z in (1.60, 2.42)]
    h = [(xa - .045, y0 + .004, 1.92), (xa - .045, y0 + .055, 1.94), (xa - .045, y0 + .062, 2.02), (xa - .045, y0 + .062, 2.18), (xa - .045, y0 + .055, 2.26), (xa - .045, y0 + .004, 2.28)]
    o += [tube(h, .010, 10, YELLOW), K.cyl((xa - .045, y0, 1.92), (xa - .045, y0 + .008, 1.92), .02, seg=12, mat=YELLOW), K.cyl((xa - .045, y0, 2.28), (xa - .045, y0 + .008, 2.28), .02, seg=12, mat=YELLOW)]
    m.part("Cab_DoorFrame", o, "Fuselage", "interior", "liner")


# ------------------------------------------------------------ floor
def dring(p, r, big=False, turn=0.0, lift=.0):
    """D ring lying in its cup, with the swivel bolt."""
    t = .0052 if not big else .0075
    c, s = math.cos(turn), math.sin(turn)
    pts = [(r * .70 * math.cos(a), r * .70 * math.sin(a)) for a in np.linspace(-2.45, 2.45, 11)]
    q = [(p[0] + x * c - y * s, p[1] + x * s + y * c, p[2] - .014 + lift * (x / r + .7)) for x, y in pts]
    q.append(q[0])
    o = [K.pipe(q, t, 5, BARE)]
    a = Vector(q[0]).lerp(Vector(q[10]), .5)
    o += [K.cyl((a.x, a.y, p[2] - .030), (a.x, a.y, p[2] - .008), r * .26, seg=8, mat=DARK, bev=.003)]
    return o


def floor(m):
    top, rings, put = [], [], (lambda u, v, d: (u, v, FZ - d))
    ys = (-1.016, -.508, 0, .508, 1.016)
    r = random.Random(3)
    for i in range(NX):
        a, b = FX0 + i * CELL, FX0 + (i + 1) * CELL
        for j in range(4):
            c, dd = ys[j], ys[j + 1]
            if HATCH[0] - .01 < a < HATCH[1] - .01 and abs(c + dd) < 1:
                continue
            ctr = ((a + b) / 2, (c + dd) / 2)
            big = j in (0, 3) and i % 4 == 1
            rr = .064 if big else .046
            top.append(flat_hole((a, b, c, dd), ctr, rr, 14 if big else 12, put, 0, .036 if big else .030, DARK))
            rings += dring((*ctr, FZ), rr, big, r.uniform(-.5, .5) + (math.pi if r.random() < .3 else 0), r.choice((0, 0, 0, .006)))
            if big:
                rings.append(K.lathe([(rr + .001, 0), (rr + .016, 0), (rr + .015, .0022), (rr + .002, .0022)], (*ctr, FZ), (0, 0, 1), 20, YELLOW))
    xe = FX0 + NX * CELL
    top.append(grid([[(x, y, FZ) for y in ys] for x in (xe, 5.70)]))
    # guide rails of the roller system, stowed flush, and the gutter to the wall
    prof = [(1.016, 1.020), (1.0175, 1.010), (1.028, 1.010), (1.030, 1.0225), (1.033, 1.024), (1.086, 1.024), (1.089, 1.0225), (1.090, 1.008), (1.112, 1.008), (1.114, 1.034),
            (1.117, 1.037), (1.140, 1.037), (1.143, 1.034), (1.145, 1.010), (1.236, 1.010)]
    cuts = [-4.105, -1.70, .74, 3.18, 5.70]
    for a, b in zip(cuts[:-1], cuts[1:]):
        g = grid([[(x, y, z) for y, z in prof] for x in (a + .002, b - .002)])
        top += [g, flip_y(K.copy(g))]
    # locks on the rails
    for x in np.arange(-3.6, 5.0, 1.016):
        for e in (1, -1):
            if e < 0 and x > 4.2:
                continue
            rings += [bx((x, e * 1.060, FZ + .0065), (.085, .030, .009), .003, DARK), K.cyl((x + .02, e * 1.060, FZ + .008), (x + .02, e * 1.060, FZ + .0145), .007, seg=8, mat=BARE, bev=.0015)]
    # aft edge: beam under the hinge line
    x = FX0
    sill = [bx((x + .012, 0, .915), (.026, 2 * 1.10, .20), .004)]
    sill += [bx((x - .004, y, .985), (.03, .05, .055), .004) for y in np.arange(-.98, 1.0, .28)]
    # rescue hatch: frame, two doors, seal, latches
    hx0, hx1, hy = HATCH
    o = []
    fr = .042
    P = [(hx0, -hy), (hx1, -hy), (hx1, hy), (hx0, hy)]
    Q = [(hx0 + fr, -hy + fr), (hx1 - fr, -hy + fr), (hx1 - fr, hy - fr), (hx0 + fr, hy - fr)]
    v = [(a, b, FZ) for a, b in P] + [(a, b, FZ) for a, b in Q] + [(a, b, FZ - .035) for a, b in Q]
    f = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)] + [(8, 9, 10, 11)]
    o.append(raw(v, f, [0] * 8 + [SEAL]))
    mid = (hx0 + hx1) / 2
    for a, b in ((hx0 + fr + .006, mid - .003), (mid + .003, hx1 - fr - .006)):
        d = K.prism(K.round_poly([(a, -hy + fr + .006), (b, -hy + fr + .006), (b, hy - fr - .006), (a, hy - fr - .006)], .02, 3), "xy", FZ - .02, FZ - .0005)
        o.append(drop_faces(K.bevel(d, .003, 1, 50), lambda p, n: n.z < -.5))
        c = (a + b) / 2
        for y in (.30, -.30):                                                # recessed lift handles
            o += [K.lathe([(0, .0006), (.034, .0006), (.036, .0022), (.042, .0022), (.043, 0), (0, 0)], (c, y, FZ), (0, 0, 1), 16, DARK), tube([(c - .024, y, FZ + .003), (c - .02, y, FZ + .0055), (c + .02, y, FZ + .0055), (c + .024, y, FZ + .003)], .0035, 6, BARE)]
        for y in np.linspace(-.38, .38, 5):
            e = hx0 + fr if a < mid - .1 else hx1 - fr
            o.append(K.cyl((e, y - .03, FZ + .001), (e, y + .03, FZ + .001), .006, seg=8, mat=BARE, bev=.001))        # hinge knuckles
    for y in (.36, 0, -.36):
        o += [bx((mid, y, FZ + .003), (.075, .034, .009), .003, DARK), K.cyl((mid, y, FZ + .006), (mid, y, FZ + .011), .009, seg=10, mat=YELLOW, bev=.002)]
    # threshold at the cockpit walk-through
    o.append(bx((5.685, 0, FZ + .002), (.05, .74, .008), .003, BARE))
    m.part("Cab_Floor", top, "Fuselage", "floor", "cabin")
    m.part("Cab_FloorRings", rings, "Fuselage", "metal_dark", "cabin", lod=1)
    m.part("Cab_FloorSill", sill, "Fuselage", "interior", "cabin")
    m.part("Cab_Hatch", o, "Fuselage", "floor", "cabin")


# ------------------------------------------------------------ companionway
def avbox(c, s, face, seed, mat=0):
    """Avionics box on a tray: front plate, handle, connectors, thumb screws. face: '-x', '-y' or '+y'."""
    r = random.Random(seed)
    rz = {"-x": 0, "+y": -90, "-y": 90}[face]                               # built looking along -x, then turned
    T = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rz), 4, "Z")
    d, w, h = s
    o = [drop_faces(bx((0, 0, 0), (d, w, h), .004, mat), lambda p, n: abs(n.x) > .9 or n.z < -.9), bx((-d / 2 - .003, 0, 0), (.008, w - .012, h - .012), .002, mat)]
    f = -d / 2 - .007
    n = r.choice((1, 2)) if w > .2 else 1
    for k in range(n):
        y = 0 if n == 1 else (-1) ** k * w * .30
        o.append(tube([(f, y, -h * .28), (f - .028, y, -h * .24), (f - .028, y, h * .24), (f, y, h * .28)], .0045, 6, BARE))
    for k in range(r.randint(2, 4)):
        y, z = (r.random() - .5) * w * .7, r.choice((-1, 1)) * h * .32
        q = r.uniform(.010, .016)
        o += [K.cyl((f, y, z), (f - .016, y, z), q, seg=10, mat=DARK, bev=.002)]
        if r.random() < .7:
            o.append(tube(K.spline([(f - .014, y, z), (f - .042, y, z - .01), (f - .046, y + .02, z - .06), (f - .01, y + .03, z - .11)], 7), q * .55, 6, SEAL))
    if r.random() < .6:
        o += [bx((f - .001, (r.random() - .5) * w * .3, h * .12), (.003, w * .28, h * .2), .001, r.choice((DARK, DARK, BARE)))]
    o += [K.cyl((f, e * (w / 2 - .016), g * (h / 2 - .016)), (f - .007, e * (w / 2 - .016), g * (h / 2 - .016)), .005, seg=6, mat=BARE, bev=.001) for e in (1, -1) for g in (1, -1)]
    return [K.transform(q, T) for q in o]


def companionway(m):
    o, box = [], []
    x1, yi, yo = 5.675, .425, 1.145
    # left rack: open shelves facing the hold
    xa = 5.20
    posts = [(xa + .014, yi + .014), (xa + .014, yo - .014), (x1 - .014, yi + .014)]
    o += [bx((x, y, (FZ + CZ) / 2), (.028, .028, CZ - FZ), .003) for x, y in posts]
    levels = [1.05, 1.40, 1.72, 2.02, 2.36, 2.66]
    for z in levels:
        o += [bx(((xa + x1) / 2, (yi + yo) / 2, z), (x1 - xa, yo - yi, .014), .003), bx((xa + .004, (yi + yo) / 2, z + .004), (.008, yo - yi - .06, .034), .002)]
    fill = [((.40, .30, .27), (.38, .30, .24)), ((.38, .22, .24), (.40, .34, .25)), ((.36, .30, .22), (.36, .28, .18)), ((.38, .42, .23), (.34, .20, .20)), ((.40, .26, .21), (.36, .32, .19)), ((.34, .30, .20), (.36, .26, .22))]
    for k, (z, pair) in enumerate(zip(levels, fill)):
        y = yi + .035
        for q, (d, w, h) in enumerate(pair):
            box += avbox((xa + .035 + d / 2, y + w / 2, z + .009 + h / 2), (d, w, h), "-x", 11 * k + q, 0 if (k + q) % 3 else DARK)
            y += w + .022
    # its side towards the walk-through: shear panel with openings and a cable run
    for z0, z1 in ((1.06, 1.39), (1.73, 2.01), (2.37, 2.65)):
        o.append(bx(((xa + x1) / 2, yi + .002, (z0 + z1) / 2), (x1 - xa - .05, .004, z1 - z0), .001))
    o.append(bx((x1 + .004, (yi + 1.235) / 2, (FZ + CZ) / 2 + .04), (.012, 1.235 - yi, CZ - FZ + .09), 0))
    for side in (1, -1):                                                     # skin behind the racks
        o.append(lining([5.20 if side > 0 else 5.26, 5.685], [-.01, 1.60], SKIN, side=side))
    cut = len(o)
    # right: heater closet with louvres below, circuit breakers above
    xr = 5.275
    ym = -(yi + yo) / 2
    o += [bx(((xr + x1) / 2, ym, FZ + .52), (x1 - xr, yo - yi, 1.04), .006), bx(((xr + x1) / 2, ym, 2.53), (x1 - xr, yo - yi, .94), .006), bx(((xr + x1) / 2, ym, 1.81), (x1 - xr - .006, yo - yi - .006, .52), 0)]
    for q in o[cut:]:                                                        # only its front and the side along the walk-through can be seen
        drop_faces(q, lambda p, n: n.x > .5 or n.y < -.5 or abs(n.z) > .7)
    o += [bx((xr - .003, ym, FZ + .55), (.008, yo - yi - .07, .88), .003)]
    for z in np.linspace(FZ + .22, FZ + .60, 11):
        o.append(K.box((xr - .012, ym, z), (.022, .46, .006), .002, 0, rot("Y", 38), 1))
    o += [bx((xr - .014, ym + s * .27, FZ + z), (.018, .026, .05), .003, DARK) for s in (1, -1) for z in (.90, .16)]
    for y in (ym - .24, ym + .24):                                           # quarter-turn latches of the closet's upper door
        o += [K.cyl((xr - .001, y, z), (xr - .008, y, z), .013, seg=12, mat=BARE, bev=.002) for z in (1.66, 1.98)]
    o += [bx((xr - .003, ym, 1.815), (.008, yo - yi - .07, .46), .003), bx((xr - .010, ym + .17, 1.80), (.014, .030, .095), .004, DARK), bx((xr - .010, ym - .10, 1.86), (.010, .20, .12), .002, DARK)]
    # breaker panel: rows of push-pull breakers
    box.append(bx((xr - .004, ym, 2.48), (.012, .62, .62), .003, DARK))
    r = random.Random(9)
    for i in range(7):
        for j in range(14):
            if (i, j) in ((3, 5), (3, 6), (3, 7), (6, 12)):
                continue
            y, z = ym - .27 + j * .0415, 2.26 + i * .072
            out = .018 if r.random() < .04 else .010
            box += [K.cyl((xr - .009, y, z), (xr - .013, y, z), .0085, seg=6, mat=BARE, bev=0), K.cyl((xr - .012, y, z), (xr - .012 - out, y, z), .0055, seg=6, mat=SEAL, bev=.0015)]
    o.append(bx((x1 + .004, -(yi + 1.235) / 2, (FZ + CZ) / 2 + .04), (.012, 1.235 - yi, CZ - FZ + .09), 0))
    # bulkhead around the opening: header, trim and a rolled black-out curtain
    zh = 2.93
    o += [bx((x1 + .004, 0, (zh + 3.14) / 2), (.012, 2 * yi + .02, 3.14 - zh), .0)]
    for e in (1, -1):
        o += [bx((x1 - .002, e * (yi - .012), (FZ + zh) / 2), (.030, .024, zh - FZ), .006, SEAL)]
    o += [bx((x1 - .002, 0, zh - .008), (.030, 2 * yi, .022), .006, SEAL)]
    roll = [K.cyl((x1 - .045, -yi + .03, 2.965), (x1 - .045, yi - .03, 2.965), .030, seg=14, mat=0, bev=.008)]
    straps = [K.strap([(x1 - .045 + .0325 * math.cos(a), y, 2.965 + .0325 * math.sin(a)) for a in np.linspace(0, math.tau, 13)], .022, .002, 0, (0, 1, 0)) for y in (-.24, .22)]
    m.part("Cab_Companionway", o, "Fuselage", "interior", "cabin_gear")
    m.part("Cab_Avionics", box, "Fuselage", "metal_dark", "cabin_gear", lod=2)
    m.part("Cab_Curtain", roll + [K.set_mat(s, WEB) for s in straps], "Fuselage", "cushion", "cabin_gear", lod=1)


def build(m):
    walls(m), ceiling(m), door_frame(m), floor(m), companionway(m)
