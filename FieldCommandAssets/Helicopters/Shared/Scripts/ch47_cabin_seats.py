"""Troop seats: one sling seat, built in three variants, hung 12 times along each wall. Pan and leg frame have their own fold bones."""
from ch47_cabin_base import *                                                # noqa: F401,F403

PITCH, Z_PAN, Y_REAR, Y_FRONT = .50, FZ + .425, W - .075, W - .505           # one person; rear tube at the wall, front tube over the legs
SECTION_GAP = .055                                                           # between three-person sections
TUBE = .0135
FOLD, LEG_FOLD = 87.0, 87.0


def _row(first):
    out, x = [], first
    for k in range(12):
        out.append(round(x, 4))
        x -= PITCH + (SECTION_GAP if k % 3 == 2 else 0)
    return out


SEATS = [("L%02d" % (i + 1), 1, x, (0, 2, 1, 1, 0, 2, 0, 1, 2, 2, 0, 1)[i]) for i, x in enumerate(_row(4.66))] \
      + [("R%02d" % (i + 1), -1, x, (1, 0, 2, 0, 1, 0, 2, 2, 1, 0, 1, 2)[i]) for i, x in enumerate(_row(3.70))]


def spec(m):
    for n, e, x, v in SEATS:
        m.bone(f"Seat_{n}_Fold", "Fuselage", (x, e * Y_REAR, Z_PAN), (-e, 0, 0), .12)
        m.bone(f"Seat_{n}_Leg", f"Seat_{n}_Fold", (x, e * Y_FRONT, Z_PAN + .018), (e, 0, 0), .08)
        m.socket(f"SeatMount_{n}", (x, e * W, FZ), (0, 0, -90 * e), "Fuselage", "pivot of the removable seat")
        m.module(f"Seat_{n}", f"SeatMount_{n}", "sling troop seat, one person")
        c = lambda y, z: (x, e * y, z)
        m.box_collision(f"Seat_{n}_Pan", c((Y_REAR + Y_FRONT) / 2, Z_PAN - .01), (.48, .45, .05), (0, 0, 0), f"Seat_{n}_Fold", f"Seat_{n}")
        m.box_collision(f"Seat_{n}_Back", c(W - .035, FZ + .73), (.48, .06, .52), (0, 0, 0), "Fuselage", f"Seat_{n}")
    for side in "LR":
        ns = [n for n, *_ in SEATS if n[0] == side]
        m.channel("seats_" + side.lower(), *[(f"Seat_{n}_Fold", "rot", None, 1) for n in ns], *[(f"Seat_{n}_Leg", "rot", None, LEG_FOLD / FOLD) for n in ns], lo=0, hi=FOLD)
    from fc.rig import ramp
    m.clip("Seats_Fold", 2.0, lambda t: {"seats_l": FOLD * ramp(t, 0, 1.7), "seats_r": FOLD * ramp(t, .3, 2.0)}, use="fold both seat rows against the walls")
    m.clip("Seats_Deploy", 2.0, lambda t: {"seats_l": FOLD * (1 - ramp(t, 0, 1.7)), "seats_r": FOLD * (1 - ramp(t, .3, 2.0))}, use="lower both seat rows")
    for i, (n, e, x, v) in enumerate(SEATS):
        m.socket(f"Passenger_{i + 1:02d}", (x, e * (W - .22), Z_PAN + .055), (0, 0, -90 * e), "Fuselage", f"hip point of the passenger on Seat_{n}, facing inwards")


def pt(y, z):
    return lambda x: Vector((x, y, z))


def sling(P, thick, mat=0):
    """Closed cloth panel from a grid of points: both faces plus the hem."""
    n, k = len(P), len(P[0])
    N = [[None] * k for _ in range(n)]
    for i in range(n):
        for j in range(k):
            a = P[min(i + 1, n - 1)][j] - P[max(i - 1, 0)][j]
            b = P[i][min(j + 1, k - 1)] - P[i][max(j - 1, 0)]
            N[i][j] = a.cross(b).normalized() * thick
    v = [p for row in P for p in row] + [P[i][j] - N[i][j] for i in range(n) for j in range(k)]
    q = n * k
    f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]
    f += [tuple(q + a for a in t[::-1]) for t in f]
    b = [i * k for i in range(n)] + [(n - 1) * k + j for j in range(1, k)] + [i * k + k - 1 for i in range(n - 2, -1, -1)] + [j for j in range(k - 2, 0, -1)]
    f += [(b[(i + 1) % len(b)], b[i], q + b[i], q + b[(i + 1) % len(b)]) for i in range(len(b))]
    return raw(v, f, mat)


def buckle(c, d, up, mat=BARE):
    """Lift-lever lap-belt buckle: plate, lever, slot bar. d: along the belt."""
    M = Matrix.Translation(c) @ Matrix((Vector(d).normalized(), Vector(up).cross(Vector(d)).normalized(), Vector(up).normalized())).transposed().to_4x4()
    o = [bx((0, 0, .004), (.062, .052, .009), .003, mat), bx((.006, 0, .0105), (.044, .042, .005), .002, mat), K.cyl((-.024, -.024, .008), (-.024, .024, .008), .0045, seg=6, mat=DARK, bev=0)]
    return [K.transform(q, M) for q in o]


def unit(v, e):
    """Pieces of one seat, centred on x = 0 on the left wall: (fixed back, folding pan, leg frame)."""
    r = random.Random(100 + v)
    h = PITCH / 2 - .008
    back, pan, leg = [], [], []
    zr, zt = Z_PAN, FZ + RAIL_S
    # --- back rest: cloth hung from the litter rail down to the rear tube
    nx, nz = 6, 8
    P = []
    for i in range(nx + 1):
        a, row = i / nx, []
        for j in range(nz + 1):
            b = j / nz
            z = zr + .035 + (zt - .015 - zr - .035) * b
            wd = h - .012 - .010 * math.sin(math.pi * b)                    # hems pull in between the fittings
            belly = .020 * math.sin(math.pi * a) ** .8 * math.sin(math.pi * b) ** .7
            fold = .004 * math.sin(3 * math.pi * a + v) * (1 - b) + r.uniform(-.0012, .0012)
            row.append(Vector(((2 * a - 1) * wd, W - .050 - .012 * b + belly - fold, z)))
        P.append(row)
    back.append(sling(P, .004))
    yt = W - .060
    back.append(tube([(-h, yt, zt - .010), (h, yt, zt - .010)], .0105, 8, BARE))
    for x in (-.17, .17):                                                    # clips over the rail, webbing loops down the back
        back += [bx((x, W - .038, zt + .008), (.030, .046, .008), .002, DARK), bx((x, yt - .012, zt - .002), (.030, .005, .030), .0015, DARK)]
        pts = [(x, yt - .012, zt + .004), (x, W - .068 + .010, zt - .10)] + [(x, W - .0625 + .0155 * math.sin(math.pi * b) - .012 * b, zr + .035 + (zt - .05 - zr) * b) for b in (.75, .5, .25, .04)]
        back.append(K.strap(pts, .042, .0024, WEB, (0, -1, 0)))
    pts = [Vector((-h + .004, W - .066, FZ + .74)), Vector((-.17, W - .054, FZ + .735)), Vector((0, W - .050, FZ + .732)), Vector((.17, W - .054, FZ + .735)), Vector((h - .004, W - .066, FZ + .74))]
    back.append(K.strap(pts, .042, .0024, WEB, (0, -1, 0)))
    # wall fittings that carry the rear tube
    for x in (-.20, .20):
        back += [bx((x, W - .030, zr - .012), (.034, .058, .040), .004, DARK), bx((x, W - .003, zr - .012), (.055, .008, .075), .003, DARK)]
        back.append(K.cyl((x - .021, Y_REAR, zr), (x + .021, Y_REAR, zr), .0195, seg=10, mat=DARK, bev=.003))
    # --- pan
    zf = Z_PAN + .018
    for y, z in ((Y_REAR, zr), (Y_FRONT, zf)):
        pan.append(tube([(-h, y, z), (h, y, z)], TUBE, 8, BARE))
    for x in (-h + .012, h - .012):
        pan.append(tube([(x, Y_REAR, zr), (x, Y_FRONT, zf)], .0105, 8, BARE))
        pan += [K.cyl((x - .0145, y, z), (x + .0145, y, z), .0175, seg=8, mat=DARK, bev=.002) for y, z in ((Y_FRONT, zf),)]
    nx, ny, P = 6, 6, []
    sag = (.026, .034, .020)[v]
    L = Y_REAR - Y_FRONT
    for i in range(nx + 1):
        a, row = i / nx, []
        for j in range(ny + 1):
            b = j / ny
            wd = h - .034 + .012 * abs(2 * b - 1) ** 2
            z = zr + (zf - zr) * (1 - b) + TUBE + .0015
            z -= sag * math.sin(math.pi * a) ** .6 * math.sin(math.pi * b) ** .6 + (r.uniform(-.0015, .0015) + .0025 * math.sin(7 * b + 5 * a + v)) * (0 < j < ny)
            row.append(Vector(((2 * a - 1) * wd, Y_FRONT + L * b, z)))
        P.append(row)
    pan.append(sling(P, .0045))
    for y, z, s in ((Y_FRONT, zf, 1), (Y_REAR, zr, -1)):                     # cloth wrapped round the tubes
        loops = [[(x, y + (TUBE + t) * math.cos(a) * -s, z + (TUBE + t) * math.sin(a)) for a in np.linspace(math.radians(88), math.radians(290), 7)] for x, t in ((-h + .036, .0022), (h - .036, .0022))]
        g = grid([[Vector(q) for q in l] for l in loops], 0, flip=s < 0)
        pan.append(g)
    for x in (-.115, .115):                                                  # webbing under the cloth takes the load
        pan.append(K.strap([(x, Y_FRONT + .012, zf - .006), (x, Y_FRONT + L * .3, zr - sag * .75 + .012), (x, Y_FRONT + L * .7, zr - sag * .75 + .004), (x, Y_REAR - .012, zr - .006)], .044, .003, WEB))
    # --- lap belt, three ways of being left behind
    def on(x, y, up=.0055):
        b, a = (y - Y_FRONT) / L, (x + h - .034) / (2 * (h - .034))
        a, b = min(max(a, 0), 1), min(max(b, 0), 1)
        return Vector((x, y, zr + (zf - zr) * (1 - b) + TUBE + up - sag * max(0, math.sin(math.pi * a)) ** .6 * max(0, math.sin(math.pi * b)) ** .6))
    yb = Y_REAR - .02
    anchors = [Vector((x, Y_REAR + .004, zr + TUBE + .004)) for x in (-.205, .205)]
    for x in (-.205, .205):
        pan.append(bx((x, Y_REAR, zr + TUBE + .003), (.036, .024, .008), .002, DARK))
    if v == 0:                                                               # buckled across the pan
        mid = on(.02, Y_REAR - .20, .012)
        for a, q in ((anchors[0], -.035), (anchors[1], .045)):
            s = 1 if q > 0 else -1
            pan.append(K.strap(K.spline([a, on(s * .17, yb - .07), on(s * .11, yb - .145), Vector((mid.x + q * .6, mid.y, mid.z))], 9), .044, .003, WEB))
        pan += buckle(mid, (1, 0, 0), (0, 0, 1))
        pan.append(K.strap(K.spline([on(.0, Y_REAR - .20, .013), on(-.05, Y_REAR - .235, .012), on(-.10, Y_REAR - .30, .008), on(-.11, Y_REAR - .34, .008)], 6), .044, .003, WEB))
    elif v == 1:                                                             # both halves laid open over the front tube
        for a, x, y1 in ((anchors[0], -.13, .36), (anchors[1], .10, .40)):
            q = K.spline([a, on(x * 1.35, yb - .08), on(x, yb - .20), on(x * .9, Y_REAR - y1)], 9)
            pan.append(K.strap(q, .044, .003, WEB))
            pan += buckle(on(x * .9, Y_REAR - y1, .010), (0, -1, 0), (0, 0, 1)) if x > 0 else [bx(on(x * .9, Y_REAR - y1, .008), (.046, .055, .005), .002, BARE)]
    else:                                                                    # one half folded on itself, the other pushed back along the tube
        q = K.spline([anchors[1], on(.16, yb - .08), on(.09, yb - .16), on(.0, yb - .19), on(-.05, yb - .15, .010), on(-.01, yb - .11, .014)], 13)
        pan.append(K.strap(q, .044, .003, WEB))
        pan += buckle(on(-.01, yb - .11, .018), (.8, .5, 0), (0, 0, 1))
        q = K.spline([anchors[0], on(-.20, yb - .10), on(-.16, yb - .20), on(-.17, yb - .30)], 8)
        pan += [K.strap(q, .044, .003, WEB), bx(on(-.17, yb - .32, .008), (.046, .055, .005), .002, BARE)]
    # --- leg frame, folds flat under the pan
    zl = zf - .004
    for x in (-h + .045, h - .045):
        leg += [tube([(x, Y_FRONT, zl), (x * .985, Y_FRONT + .004, FZ + .012)], .0105, 8, BARE), bx((x * .985, Y_FRONT + .004, FZ + .007), (.044, .050, .010), .003, SEAL),
                K.cyl((x - .013, Y_FRONT, zf), (x + .013, Y_FRONT, zf), .0185, seg=8, mat=DARK, bev=.002)]
    leg.append(tube([(-h + .046, Y_FRONT + .003, FZ + .13), (h - .046, Y_FRONT + .003, FZ + .13)], .0085, 6, BARE))
    leg.append(tube([(-h + .05, Y_FRONT + .003, FZ + .14), (h - .05, Y_FRONT + .003, zf - .06)], .0060, 6, BARE))
    return back, pan, leg


def build(m):
    made = {}
    for n, e, x, v in SEATS:
        if v not in made:
            made[v] = [K.join(q, f"seat{v}{i}") for i, q in enumerate(unit(v, 1))]
        for src, bone, tag in zip(made[v], ("Fuselage", f"Seat_{n}_Fold", f"Seat_{n}_Leg"), ("Back", "Pan", "Leg")):
            q = K.copy(src)
            if e < 0:
                flip_y(q)
            q.data.transform(Matrix.Translation((x, 0, 0)))
            o = m.part(f"Seat_{n}_{tag}", [q], bone, "cushion", "cabin_gear", module=f"Seat_{n}")
            o["uv_scale"] = .8
    for q in made.values():
        for o in q:
            K.delete(o)
