"""CH-47 ramp, sliding cargo door, loading flaps, rams and the bay above the ramp. Built shut; (u, y, w) are ramp coordinates: aft along the floor, left, up.

The outer skin of ramp and door is the shell's own underside surface. That surface is close to an arc, so the door runs into the ramp by turning
about one far axis (DOOR_AXIS); axis and angle were searched so that the stowed door clears the floor above it and the skin below it."""
from ch47_cabin_base import *                                                # noqa: F401,F403
from ch47_cabin_shell import dring
from fc import rig

L = D.RAMP_LEN
DOOR_AXIS, DOOR_TURN = (-4.533, 5.443), 23.85                                # (x, z) and degrees
DOOR_X, DOOR_T, DOOR_HALF = (TIP_X - .004, -7.700), .040, 1.0                # shut position, thickness, widest half width
FLOOR_HALF, CURB = .98, .046                                                 # flat floor between the side beams, height of the beams
TOE_L, TOE_T = .66, .024                                                     # loading flaps
PIN = (.95, 1.030, .098)                                                     # ram eye on the ramp (u, y, w)
RAM_TOP = (-4.76, 1.030, 2.56)                                               # ram eye on the fuselage
BARREL, ROD = .93, 1.00                                                      # from each eye


def skin_pt(x, y, lift=0.0):
    return Vector((x, y, under(round(x, 4), round(abs(y), 4)) + lift))


def door_half(x):
    return min(DOOR_HALF, ramp_half(x))


def _ground():
    """Ramp and flap angles that just touch the ground at the parked stance, from the geometry above."""
    st = math.radians(D.STANCE)
    hz = D.RAMP_HINGE[0] * math.sin(st) + D.RAMP_HINGE[2] * math.cos(st)
    low = [skin_pt(x, 0) - RH for x in np.linspace(TIP_X, -5.0, 12)]
    low = [(p.dot(RU), p.dot(RW)) for p in low]
    lo, hi = 0, .8
    for _ in range(50):
        a = (lo + hi) / 2
        lo, hi = (a, hi) if min(hz - u * math.sin(a) + w * math.cos(a) for u, w in low) > .003 else (lo, a)
    tip = hz - L * math.sin(a)                                               # height of the flap hinge
    t = math.asin((tip - TOE_T * .55) / TOE_L)
    return math.degrees(a) + CLOSED - D.STANCE, 180 + math.degrees(t - a), math.degrees(a), math.degrees(t), tip


RAMP_DOWN, TOE_DOWN, SLOPE_DOWN, SLOPE_TOE, TIP_H = _ground()
if abs(RAMP_DOWN - D.RAMP_DOWN_DEG) > .06:
    print(f"  ramp: set RAMP_DOWN_DEG in ch47_dims.py to {RAMP_DOWN:.2f}")


def spec(m):
    m.bone("Ramp_Rear", "Fuselage", D.RAMP_HINGE, (0, -1, 0), .5)
    m.bone("Ramp_Door", "Ramp_Rear", (DOOR_AXIS[0], 0, DOOR_AXIS[1]), (0, -1, 0), .4)
    m.bone("Ramp_Toe", "Ramp_Rear", rp(L, 0, 0), (0, -1, 0), .3)
    m.channel("ramp", ("Ramp_Rear", "rot", None, 1), lo=0, hi=D.RAMP_DOWN_DEG)
    m.channel("ramp_door", ("Ramp_Door", "rot", None, 1), lo=0, hi=DOOR_TURN)
    m.channel("ramp_toe", ("Ramp_Toe", "rot", None, 1), lo=0, hi=round(TOE_DOWN, 2))
    for e, s in ((1, "L"), (-1, "R")):
        top, pin = Vector((RAM_TOP[0], e * RAM_TOP[1], RAM_TOP[2])), rp(PIN[0], e * PIN[1], PIN[2])
        m.bone(f"Ramp_Ram_{s}", "Fuselage", top, pin - top, .5)
        m.bone(f"Ramp_Rod_{s}", "Ramp_Rear", pin, top - pin, .5)

    def rams(arm, m, unit):
        for e, s in ((1, "L"), (-1, "R")):
            top, pin = Vector((RAM_TOP[0], e * RAM_TOP[1], RAM_TOP[2])), rp(PIN[0], e * PIN[1], PIN[2])
            rig.aim(arm, f"Ramp_Ram_{s}", rig.carried(arm, m, "Ramp_Rear", pin, unit))
            rig.aim(arm, f"Ramp_Rod_{s}", rig.carried(arm, m, "Fuselage", top, unit))
    m.links.append(rams)
    q, down, toe = rig.ramp, D.RAMP_DOWN_DEG, round(TOE_DOWN, 2)
    m.clip("Ramp_Open", 8.0, lambda t: {"ramp_door": DOOR_TURN * q(t, 0, 2.4), "ramp": down * q(t, 1.8, 6.3), "ramp_toe": toe * q(t, 6.1, 8.0)}, use="cargo door in, ramp to the ground, flaps out")
    m.clip("Ramp_Close", 8.0, lambda t: {"ramp_door": DOOR_TURN * q(8 - t, 0, 2.4), "ramp": down * q(8 - t, 1.8, 6.3), "ramp_toe": toe * q(8 - t, 6.1, 8.0)}, use="reverse of Ramp_Open")
    m.clip("Ramp_Open_Level", 5.0, lambda t: {"ramp_door": DOOR_TURN * q(t, 0, 2.4), "ramp": CLOSED * q(t, 1.8, 5.0), "ramp_toe": 0}, use="ramp level with the hold floor, flaps folded")


# ------------------------------------------------------------ ramp
def ramp_floor():
    """Floor panels with tie-down cups and cleats."""
    o, rings = [], []
    put = lambda u, v, d: rp(u, -v, -d)                                      # (u, -y) grid looks up
    us = [.026, .24] + [.24 + .47 * k for k in range(1, 5)] + [L - .008]
    cols, lim = (-FLOOR_HALF, -.52, 0, .52, FLOOR_HALF), FLOOR_HALF
    r = random.Random(8)
    for i, (a, b) in enumerate(zip(us[:-1], us[1:])):
        if not 0 < i < 5:
            o.append(raw([put(a, -lim, 0), put(b, -lim, 0), put(b, lim, 0), put(a, lim, 0)], [(0, 1, 2, 3)]))
            continue
        for j in range(4):
            c = ((a + b) / 2, (-.76, -.26, .26, .76)[j])
            if i == 4:                                                       # the folded flaps lie here
                o.append(raw([put(a, cols[j], 0), put(b, cols[j], 0), put(b, cols[j + 1], 0), put(a, cols[j + 1], 0)], [(0, 1, 2, 3)]))
                continue
            o.append(flat_hole((a, b, cols[j], cols[j + 1]), c, .046, 12, put, 0, .030, DARK))
            q = dring((0, 0, 0), .046, False, r.uniform(-.6, .6) + (math.pi if r.random() < .3 else 0), r.choice((0, 0, .006)))
            M = Matrix.Translation(rp(c[0], -c[1], 0)) @ RM_H.to_4x4()
            rings += [K.transform(k, M) for k in q]
    cle = []
    cups = [(p + q) / 2 for p, q in zip(us[1:4], us[2:5])]
    for u in np.arange(.36, L - TOE_L - .05, .157):
        for a, b in ((-.93, -.60), (-.42, -.06), (.06, .42), (.60, .93)):    # cleats leave the cups and a drain gap free
            if any(abs(u - c) < .062 and a < y < b for c in cups for y in (-.76, -.26, .26, .76)):
                continue
            c = rbox((u, (a + b) / 2, .0025), (.022, b - a, .007), .0025)
            cle.append(drop_faces(c, lambda p, n: n.dot(RW) < -.5))
    return o, rings, cle


def curb_w(x):
    """Top of the side beams above the floor plane: level, but never lower than the skin's edge."""
    e = (skin_pt(x, ramp_half(x)) - Vector((x, 0, fl(x)))).dot(RW)
    return max(CURB, e + .016)


def wings(h, n=9):
    """Points across the width, crowded where the underside turns up."""
    return [h * t for t in (0, .35, .6, .75, .84, .90, .945, .98, 1)]


def ramp(m):
    xs = [-4.140, -4.30, -4.55, -4.85, -5.15, -5.45, -5.75, -6.0, -6.2, TIP_X]
    skin, hard, seals, ins = [], [], [], []
    ys = lambda x: wings(ramp_half(x))[:0:-1] + [0] + [-y for y in wings(ramp_half(x))[1:]]
    skin.append(grid([[skin_pt(x, y) for y in ys(x)] for x in xs[::-1]][::-1], 0))                                # aft x left-to-right looks down
    for e in (1, -1):                                                        # side beams: outside, top, inside down to the floor
        rows = []
        for x in xs:
            h, p, t = ramp_half(x), Vector((x, 0, fl(x))), curb_w(x)
            f = lambda y, w: p + RW * w + Vector((0, y, 0))
            rows.append([skin_pt(x, h), f(h, t - .003), f(h - .003, t), f(FLOOR_HALF + .004, t), f(FLOOR_HALF + .001, t - .004), f(FLOOR_HALF, -.002)])
        g = grid(rows, [0, 1, 1, 1, 1] * (len(rows) - 1))
        ins.append(g if e > 0 else flip_y(g))
    # closing plate behind the hinge, and the lip that slides up inside the shell when the ramp is down
    y0 = ramp_half(-4.14)
    f = lambda y: [skin_pt(-4.140, y), skin_pt(-4.140, y, .012), Vector((-4.146, y, min(fl(-4.146) - .035, under(-4.14, round(abs(y), 4)) + .19)))]
    skin.append(grid([f(y) for y in wings(y0)[:0:-1] + [0] + [-y for y in wings(y0)[1:]]], INTERIOR, flip=True))
    ins.append(raw([rp(.026, -FLOOR_HALF, 0), rp(.026, FLOOR_HALF, 0), rp(.026, FLOOR_HALF, -.045), rp(.026, -FLOOR_HALF, -.045)], [(0, 1, 2, 3)], BARE))
    # tip: end frame with the slot the cargo door runs in
    x, sl = TIP_X, DOOR_HALF + .006
    lo = lambda y: skin_pt(x, y, .004)
    hi = lambda y: Vector((x, y, fl(x) - .012 - .085 * (1 - (y / sl) ** 2)))
    floor_ = lambda y: Vector((x, y, fl(x)))
    yy = wings(1.0) + [sl]
    yy = yy[:0:-1] + [-y for y in yy]
    for a, b, mt in ((lambda y: skin_pt(x, y), lo, 0), (hi, floor_, INTERIOR)):
        skin.append(grid([[a(y), b(y)] for y in yy], mt))
    for e in (1, -1):
        h, t = ramp_half(x), curb_w(x)
        p = floor_(0)
        c = [skin_pt(x, e * sl), skin_pt(x, e * (sl + h) / 2), skin_pt(x, e * h), p + RW * t + Vector((0, e * h, 0)), p + RW * t + Vector((0, e * FLOOR_HALF, 0)), floor_(e * sl)]
        o = raw(c, [tuple(range(6))[::e]], INTERIOR)
        skin.append(o)
    ax = Vector((DOOR_AXIS[0], 0, DOOR_AXIS[1]))                              # inside of the slot, as far as one can look in
    turn = lambda v, d: ax + rot("Y", -d) @ (Vector((v.x, 0, v.z)) - ax) + Vector((0, v.y, 0))
    skin.append(grid([[turn(lo(y), d) for y in yy] for d in (0, 2.5, 5)], DARK, flip=True))
    skin.append(grid([[hi(y) - RU * d for y in yy] for d in (0, .10, .20)], DARK))                                # runs along the floor panels
    m.part("Ramp_Skin", skin, "Ramp_Rear", "paint", "ramp")
    m.part("Ramp_SideBeams", ins, "Ramp_Rear", "paint", "ramp")
    fl_p, rings, cle = ramp_floor()
    m.part("Ramp_Floor", fl_p + cle, "Ramp_Rear", "floor", "ramp")
    # hinge: knuckles in turn on the floor beam and the ramp, one pin
    hx, hz = D.RAMP_HINGE[0], D.RAMP_HINGE[2]
    fix, y, k = [], -1.09, 0
    while y < 1.08:
        w = .134 if k % 2 else .146
        c = K.cyl((hx, y + .002, hz - .003), (hx, min(y + w, 1.095) - .002, hz - .003), .0145, seg=10, mat=0, bev=.002)
        (fix if k % 2 else hard).append(c)
        mid = min(y + w / 2, 1.02)
        if k % 2 == 0:
            hard.append(rbox((.038, mid, -.006), (.050, w - .010, .012), .002))
            hard += [K.cyl(rp(.044, mid + q, .0), rp(.044, mid + q, .0045), .007, seg=6, mat=BARE, bev=.001) for q in (.036, -.036)]
        else:
            fix.append(bx((hx + .032, y + w / 2, hz - .009), (.044, w - .010, .016), .002))
            fix += [K.cyl((hx + .040, y + q, hz - .003), (hx + .040, y + q, hz + .0025), .007, seg=6, mat=BARE, bev=.001) for q in (.035, w - .035)]
        y += w
        k += 1
    fix += [K.cyl((hx, e * 1.095, hz - .003), (hx, e * 1.108, hz - .003), .010, seg=8, mat=BARE, bev=.003) for e in (1, -1)]
    # brackets from the floor beam to the hinge line, clear of the lip's sweep
    for y in np.arange(-.95, 1.0, .38):
        fix.append(K.plate([(-3.945, .885), (-3.945, .995), (hx + .012, .998), (hx + .012, .980)], "xz", float(y), .012, .002))
    fix.append(bx((-3.935, 0, .915), (.02, 2.2, .165), .003))
    fix.append(raw([(-3.945, -1.1, .990), (hx + .010, -1.1, .990), (hx + .010, 1.1, .990), (-3.945, 1.1, .990)], [(0, 1, 2, 3)]))
    m.part("Ramp_HingeFixed", fix, "Fuselage", "metal_dark", "ramp")
    # ram lugs, uplock strikers, side seals
    for e in (1, -1):
        u, y, w = PIN
        hard.append(rbox((u, e * y, CURB + .005), (.20, .092, .010), .003, INTERIOR))
        for d in (.026, -.026):
            p = K.round_poly([(-.075, 0), (.075, 0), (.030, w - CURB + .024), (-.030, w - CURB + .024)], .024, 4)
            t = K.prism(p, "xz", e * y + d - .005, e * y + d + .005, INTERIOR)
            K.bevel(t, .002, 1)
            t.data.transform(Matrix.Translation(rp(u, 0, CURB + .008)) @ RM_H.to_4x4() @ Matrix.Scale(-1, 4, (0, 1, 0)))
            t.data.flip_normals()
            hard.append(t)
        hard += [K.cyl(rp(u, e * y - .040, w), rp(u, e * y + .040, w), .0125, seg=10, mat=BARE, bev=.003)]
        hard += [K.cyl(rp(u + du, e * (y + dy), CURB + .009), rp(u + du, e * (y + dy), CURB + .016), .008, seg=6, mat=BARE, bev=.001) for du in (-.085, .085) for dy in (-.030, .030)]
        for uu in (1.50, 2.12):                                              # uplock strikers
            t = curb_w(rp(uu, 0, 0).x)
            hard += [rbox((uu, e * 1.055, t + .012), (.07, .030, .028), .004, DARK), K.cyl(rp(uu, e * 1.065, t + .016), rp(uu, e * 1.105, t + .016), .009, seg=8, mat=BARE, bev=.002)]
        for uu in np.arange(.3, 2.2, .235):                                  # lightening and lashing slots along the beam
            if abs(uu - u) > .13 and min(abs(uu - q) for q in (1.50, 2.12)) > .07:
                hard.append(rbox((uu, e * 1.050, curb_w(rp(uu, 0, 0).x) + .0005), (.085, .030, .004), .0015, DARK))
        hs = [skin_pt(x, ramp_half(x) + .004, .03) for x in xs]
        seals.append(K.pipe([Vector((p.x, e * p.y, p.z)) for p in hs], .0085, 6, SEAL))
    m.part("Ramp_Hardware", hard + rings, "Ramp_Rear", "metal_dark", "ramp", lod=2)
    m.part("Ramp_Seals", seals, "Ramp_Rear", "rubber", "ramp", lod=2)


def cargo_door(m):
    """Curved panel with stiffeners inside; outside painted, inside interior colour."""
    x0, x1 = DOOR_X
    xs = list(np.linspace(x0, x1, 15))
    ins = .012

    def P(x, y, t):
        """Point t metres inboard of the skin, measured towards the turning axis."""
        p = skin_pt(x, y)
        n = (Vector((DOOR_AXIS[0], p.y, DOOR_AXIS[1])) - p).normalized()
        return p + n * (t + ins)
    ys = lambda x: wings(door_half(x))[:0:-1] + [0] + [-y for y in wings(door_half(x))[1:]]
    sheet = lambda t, mt, fl_: grid([[P(x, y, t) for y in ys(x)] for x in xs], mt, flip=fl_)
    o = [sheet(0, 0, False), sheet(.010, INTERIOR, True)]
    T = DOOR_T
    edge = lambda pts, mt, fl_=False: grid(pts, mt, flip=fl_)
    for e in (1, -1):                                                        # side members
        g = edge([[P(x, door_half(x) - q, t) for q, t in ((0, 0), (0, T - .015), (.003, T - .012), (.040, T - .012), (.043, T - .015), (.043, .010))] for x in xs], [0, 1, 1, 1, 1] * 14)
        o.append(g if e > 0 else flip_y(g))

    def beam(x, wd, h, a=1.0):                                               # crosswise, following the curve
        yy = [y * a for y in ys(x)]
        pr = [(-wd / 2, .010), (-wd / 2, h - .003), (-wd / 2 + .003, h), (wd / 2 - .003, h), (wd / 2, h - .003), (wd / 2, .010)]
        o.append(grid([[P(x + dx, y, t) for y in yy] for dx, t in pr], INTERIOR))
    for x in np.linspace(x0 - .16, x1 + .16, 6):
        beam(x, .034, T - .013, .96)
    for x, s in ((x0, 1), (x1, -1)):                                         # end members
        yy = ys(x)
        o.append(grid([[P(x, y, t) for y in yy] for t in (0, T)], INTERIOR if s > 0 else 0, flip=s < 0))
        o.append(grid([[P(x + d, y, t) for y in yy] for d, t in (((-.045, .010), (-.045, T), (0, T)) if s > 0 else ((0, T), (.045, T), (.045, .010)))], INTERIOR))
    for yf in (0, .42, -.42):                                                # fore and aft
        xx = list(np.linspace(x0 - .046, x1 + .046, 14))
        o.append(grid([[P(x, yf + d, t) for d, t in ((.016, .010), (.016, T - .009), (.014, T - .007), (-.014, T - .007), (-.016, T - .009), (-.016, .010))] for x in xx], INTERIOR))
    hw = [K.pipe([P(x1 - .004, y, T - .006) for y in ys(x1)], .011, 6, SEAL)]
    for y in (.21, -.21):                                                    # pull handles and the latch
        x = x1 + .30
        hw.append(tube([P(x, y - .06, .010), P(x, y - .055, T + .002), P(x, y + .055, T + .002), P(x, y + .06, .010)], .006, 6, YELLOW))
    q = P(x1 + .023, 0, T + .002)
    n = (Vector((DOOR_AXIS[0], 0, DOOR_AXIS[1])) - q).normalized()
    hw += [K.box(q, (.034, .12, .006), .002, DARK, rot("Y", math.degrees(math.atan2(n.x, n.z))), 1), K.cyl(q, q + n * .010, .011, seg=10, mat=BARE, bev=.003)]
    m.part("Ramp_CargoDoor", o, "Ramp_Door", "paint", "ramp")
    m.part("Ramp_CargoDoorHardware", hw, "Ramp_Door", "metal_dark", "ramp", lod=2)
    # ears of the ramp: they fill the opening beside the cargo door, where it is wider than the door, and end the side beams when the ramp is down
    xs = [x for x in np.linspace(TIP_X - .001, -7.02, 9) if A.OPENING(x) - DOOR_HALF > .024]
    led = []
    for e in (1, -1):
        rows = []
        for x in xs:
            a, b = DOOR_HALF + .008, A.OPENING(x) - .010
            rows.append([skin_pt(x, a, .050), skin_pt(x, a, .003), skin_pt(x, a, .001)] + [skin_pt(x, a + (b - a) * t, .001 * (1 - t)) for t in (.35, .7, 1)] + [skin_pt(x, b, .055)])
        g = grid(rows, [1, 0, 0, 0, 0, 1] * (len(rows) - 1), flip=True)
        top = grid([[r[0], r[-1]] for r in rows], INTERIOR)
        cap = raw(rows[0], [tuple(range(7))], INTERIOR)
        for q in (g, top, cap):
            led.append(q if e > 0 else flip_y(q))
    m.part("Ramp_Ears", led, "Ramp_Rear", "paint", "ramp")


def toe(m):
    """Three loading flaps folded forward onto the ramp floor."""
    o, hw = [], []
    for y, w in ((0, .60), (.645, .60), (-.645, .60)):
        u0, u1 = L - TOE_L, L - .016
        poly = K.round_poly([(u0, .003), (u0 + .07, .002), (u1, .002), (u1, .002 + TOE_T), (u0 + .12, .002 + TOE_T), (u0, .011)], 0)
        p = K.prism(poly, "xz", y - w / 2, y + w / 2, 0)
        K.bevel(p, .002, 1, 30)
        p.data.transform(Matrix.Translation(RH) @ RM_H.to_4x4() @ Matrix.Scale(-1, 4, (0, 1, 0)))
        p.data.flip_normals()
        o.append(p)
        for q in (-.17, .17):                                                # lift handles on the side that ends up underneath
            hw.append(tube([rp(u0 + .15, y + q - .05, TOE_T), rp(u0 + .15, y + q - .046, TOE_T + .010), rp(u0 + .15, y + q + .046, TOE_T + .010), rp(u0 + .15, y + q + .05, TOE_T)], .0045, 6, BARE))
        for d in (-.24, 0, .24):                                             # stiffening beads
            c = rbox(((u0 + u1) / 2 + .06, y + d, .002 + TOE_T + .003), (TOE_L - .22, .030, .007), .0025, 0)
            o.append(drop_faces(c, lambda p, n: n.dot(RW) < -.5))
        for k in range(4):
            a = y - w / 2 + .03 + k * .15
            hw.append(K.cyl(rp(L, a, 0), rp(L, a + .088, 0), .0115, seg=8, mat=0, bev=.002))
            hw.append(rbox((L - .017, a + .044, .010), (.032, .080, .014), .002))
    m.part("Ramp_ToeFlaps", o, "Ramp_Toe", "floor", "ramp")
    m.part("Ramp_ToeHardware", hw, "Ramp_Toe", "metal_dark", "ramp", lod=2)


def rams(m):
    for e, s in ((1, "L"), (-1, "R")):
        top, pin = Vector((RAM_TOP[0], e * RAM_TOP[1], RAM_TOP[2])), rp(PIN[0], e * PIN[1], PIN[2])
        d = (pin - top).normalized()
        at = lambda q: top + d * q
        o = [K.cyl(top - Vector((0, .019, 0)), top + Vector((0, .019, 0)), .030, seg=14, mat=0, bev=.004), K.cyl(at(.015), at(.07), .020, .034, 14, .003),
             K.lathe([(0, .06), (.034, .06), (.040, .068), (.040, .115), (.034, .122), (.034, BARREL - .085), (.042, BARREL - .078), (.042, BARREL - .012), (.036, BARREL - .002), (.024, BARREL), (.0195, BARREL), (.0195, BARREL - .02), (0, BARREL - .02)], top, d, 16)]
        side = Vector((0, 1, 0)).cross(d).normalized()                       # ports, lines and clamp bands on the forward face
        if side.x < 0:
            side = -side
        for q in (.090, BARREL - .045):
            o.append(K.cyl(at(q) + side * .034, at(q) + side * .062, .011, seg=8, mat=BARE, bev=.002))
        o.append(tube([at(BARREL - .045) + side * .058, at(BARREL - .10) + side * .060, at(.20) + side * .056, at(.14) + side * .056], .0062, 8, BARE))
        o += [K.lathe([(.0345, -.008), (.0375, -.008), (.0375, .008), (.0345, .008)], at(q), d, 14, BARE) for q in (.30, .58)]
        o += [K.box(at(q) + side * .046, (.022, .022, .022), .003, DARK, None, 1) for q in (.30, .58)]
        m.part(f"Ramp_RamBarrel_{s}", o, f"Ramp_Ram_{s}", "metal_dark", "ramp")
        r = [K.cyl(pin - d * .035, pin - d * ROD, .0175, seg=14, mat=BARE, bev=.004), K.cyl(pin - Vector((0, .019, 0)), pin + Vector((0, .019, 0)), .026, seg=14, mat=0, bev=.004), K.cyl(pin - d * .015, pin - d * .062, .019, .024, 12, .003)]
        m.part(f"Ramp_RamRod_{s}", r, f"Ramp_Rod_{s}", "metal_dark", "ramp")


# ------------------------------------------------------------ bay above the ramp
AFT = [-4.62, -5.12, -5.62, -6.12, -6.62, -7.12, -7.60]


def zceil(x):
    return float(np.interp(x, [-7.75, -7.2, -6.7, -5.9, -4.1], [2.665, 2.835, 2.94, 3.035, 3.05]))


@lru_cache(None)
def bay_line(x, d, n=14):
    """The shell's own section moved d metres inboard, from beside the ramp opening up to the bay's ceiling. Returns [(y, z)], foot first."""
    p = A.section(x)[::-1]                                                   # keel to roof
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    q = p + np.column_stack([-t[:, 1], t[:, 0]]) * d
    zc = zceil(x) + .100 - d
    foot = under(round(x, 4), round(A.OPENING(x), 4)) + .036
    keep = (p[:, 0] > A.OPENING(x) + .004) & (q[:, 1] < zc) | ((q[:, 1] < zc) & (p[:, 1] > 2.2))
    q = q[keep & (q[:, 1] > foot)]
    # carry the curve on to the ceiling height
    i = np.argmax(q[:, 1])
    q = q[:i + 1]
    q = np.vstack([[min(q[0, 0], A.OPENING(x) + .02 + d * .25), foot], q])
    y1 = min(q[-1, 0], A.half_width(x, zc) - d * .9)
    q = np.vstack([q, [y1 - .02, zc]])
    return tuple(map(tuple, K._resample(q, n)))


def bay_sec(x, off):
    """off: metres outboard of the frame caps."""
    d = float(np.interp(x, [-7.7, -4.12], [.100, D.HALF_W - W])) - off
    a = list(bay_line(round(x, 4), round(d, 4)))
    y, z = a[-1]
    return a + [(y * t, z) for t in (.66, .33, 0)]


def _solid(rows):
    """Closed bar through a row of equal outlines."""
    n = len(rows[0])
    V = [p for r in rows for p in r]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
    F += [tuple(range(n)), tuple((len(rows) - 1) * n + j for j in reversed(range(n)))]
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in V]
    for f in F:
        bm.faces.new([vs[i] for i in f])
    return K.from_bm("bar", bm)


def aft_bay(m):
    sk, ribs, bl, hard = [], [], [], []
    stations = [-4.085] + AFT + [-7.70]
    P = [[(x, *q) for q in bay_sec(x, .050)] for x in reversed(stations)]    # x ascending
    g = grid(P)
    sk += [g, flip_y(K.copy(g))]
    for x in AFT:
        ends = [(x + dx, o) for dx, o in ((-.021, .050), (-.021, .003), (-.018, 0), (.018, 0), (.021, .003), (.021, .050))]
        g = grid([[(xx, *q) for q in bay_sec(x, o)] for xx, o in ends])
        ribs += [g, flip_y(K.copy(g))]
    for a, b in zip(stations[1:], stations[:-1]):                            # stringers
        for k in (1.5, 3.5, 5.5, 7.5, 9.5, 11.5, 14.4):
            i, t = int(k), k - int(k)
            qa, qb = bay_sec(a, .050), bay_sec(b, .050)
            pa, pb = (Vector((x, *(np.array(q[i]) * (1 - t) + np.array(q[i + 1]) * t))) for x, q in ((a, qa), (b, qb)))
            c = Vector(((pa.x + pb.x) / 2, 0, zceil((a + b) / 2) - .45))
            up = (c - pa)
            up.x = 0
            s = K.sweep([(-.016, .001), (-.008, .020), (.008, .020), (.016, .001)], [pa, pb], 0, up)
            sk += [s, K.mirror_y(s)]
    # foot of the wall: seal face the ramp and door press against
    J = [[Vector((x, *bay_sec(x, .050)[0])), Vector((x, A.OPENING(x) + .003, under(round(x, 4), round(A.OPENING(x), 4)) + .024))] for x in reversed(stations)]
    g = grid(J, flip=True)
    sk += [g, flip_y(K.copy(g))]
    # deep frame that joins the hold's lining to this bay
    F_ = [[Vector((x, *sec(s, o)[0])) for s in np.linspace(-.02, S3 + .001, 26)] for x, o in ((-4.050, .004), (-4.050, -.006), (-4.112, -.006), (-4.112, .125))]
    g = grid(F_, flip=True)
    ribs += [g, flip_y(K.copy(g))]
    # longeron along the opening: ribs and skin end on it
    for a, b in zip(stations[1:], stations[:-1]):
        E = [[Vector((x, *bay_sec(x, o)[0])) + Vector((0, 0, dz)) for o, dz in ((-.012, .070), (-.012, -.004), (.030, -.010))] for x in (a, b)]
        g = grid(E)
        t = grid([[p[0], Vector((p[0].x, p[0].y + .05, p[0].z + .012))] for p in E][::-1])
        sk += [g, flip_y(K.copy(g)), t, flip_y(K.copy(t))]
    # header over the opening: beam the cargo door closes against
    xt, zt = D.CARGO_DOOR_TOP
    zd = under(-7.72, 0) + DOOR_T + .012                                     # top edge of the shut door
    w = A.OPENING(xt) + .02
    prof = [(xt + .065, zd + .10), (xt + .065, zceil(xt) + .05), (xt - .030, zceil(xt) + .05), (xt - .045, zd + .02), (xt - .024, zd - .004), (xt + .026, zd + .030)]
    drop = lambda y: under(xt, round(min(abs(y), w), 3)) - under(xt, 0)        # its lower edge follows the curve of the belly
    yy = np.linspace(-w - .03, w + .03, 11)
    rows = [[Vector((x, y, z + (drop(y) if z < zceil(xt) else 0))) for x, z in prof] for y in yy]
    sk.append(_solid(rows))
    # blankets high on the walls of the first bays, left and right different
    r = random.Random(4)
    for e, cells in ((1, (0, 1, 2)), (-1, (0, 2, 3))):
        for k in cells:
            a, b = stations[k + 1] + .026, stations[k] - .026
            n1 = 5
            P = []
            for i, x in enumerate(np.linspace(a, b, 2 * n1 - 1)):
                q = [Vector((0, *t)) for t in bay_sec(x, .020)][4:13]
                q = [q[0].lerp(q[0], 0)] + q[1:]
                row = []
                for j, p in enumerate(q):
                    inner = 0 < i < 2 * n1 - 2 and 0 < j < len(q) - 1
                    c = Vector((0, 0, zceil(x) - .5))
                    d = (c - p).normalized()
                    row.append(Vector((x, p.y, p.z)) + d * (.012 * ((i % 2) * .5 + (j % 2) * .5) + r.uniform(0, .004) if inner else 0))
                P.append(row)
            g = grid(P, 0, rim=lambda p: Vector((p.x, p.y + .03 * (1 if p.y > .5 else 0), p.z + .02)))
            bl.append(g if e > 0 else flip_y(g))
    # ram brackets
    for e in (1, -1):
        x, y, z = RAM_TOP
        yw = aft_wall(x) + .045
        hard.append(bx((x, e * (yw - .012), z + .01), (.20, .035, .24), .005, INTERIOR))
        for d in (.027, -.027):
            hard.append(K.plate(K.round_poly([(x - .06, z + .10), (x + .06, z + .10), (x + .035, z - .035), (x - .035, z - .035)], .025, 4), "xz", e * (y + d), .010, .002, INTERIOR))
        hard.append(bx((x, e * (y + .018), z + .088), (.13, .15, .014), .003, INTERIOR))
        hard.append(K.cyl((x, e * (y - .042), z), (x, e * (y + .044), z), .013, seg=10, mat=BARE, bev=.003))
        hard += [K.cyl((x + dx, e * (yw - .030), z + dz), (x + dx, e * (yw - .038), z + dz), .009, seg=6, mat=BARE, bev=.001) for dx in (-.08, .08) for dz in (-.09, .03, .11)]
    m.part("RampBay_Skin", sk, "Fuselage", "interior", "ramp")
    m.part("RampBay_Frames", ribs, "Fuselage", "interior", "ramp")
    m.part("RampBay_Blankets", bl, "Fuselage", "liner", "ramp")
    m.part("RampBay_Fittings", hard, "Fuselage", "metal_dark", "ramp")


def build(m):
    ramp(m), cargo_door(m), toe(m), rams(m), aft_bay(m)
