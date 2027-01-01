"""Everything bolted, strapped or clipped into the hold: services along the ceiling, boxes and panels on the walls, cargo gear modules, sockets, collision."""
from ch47_cabin_base import *                                                # noqa: F401,F403
from ch47_cabin_ramp import BARREL, CURB, PIN, RAM_TOP, bay_sec, zceil       # noqa: F401
from ch47_cabin_seats import SEATS, sling
from ch47_cabin_shell import CELL, COVERS, FX0, bays

RINGX = lambda i: FX0 + (i + .5) * CELL                                      # tie-down stations, i = 0 at the ramp
LIGHTS = [(FRAMES[i] + FRAMES[i + 1]) / 2 for i in COVERS]
RAMP_CTL = (-3.905, -W, 2.14)
WINCH = (4.165, -.90)
PALLETS = [(-3.10, 0), (-1.75, 0), (-.40, 0), (.95, 0)]                      # 1.2 x 1.0 m
ROLLER_TOP = .055
LARGE = [(-2.55, 0), (.05, 0), (2.20, 0)]                                               # 2.0 x 1.9 m


def spec(m):
    f, s = "Fuselage", m.socket
    for i, x in enumerate(LIGHTS):
        s(f"CabinLight_{i + 1:02d}", (x, 0, CZ - .06), (0, 90, 0), f, "dome light, shines down")
    s("Ramp_Entry", m.level((-7.35, 0, 0)), (0, 0, 0), "Root", "on the ground behind the lowered ramp, facing in")
    s("Ramp_Top", (-3.75, 0, FZ), (0, 0, 0), f, "hold floor just ahead of the ramp hinge")
    s("Aisle_Front", (4.70, 0, FZ), (0, 0, 180), f, "front end of the aisle, facing aft")
    s("Cockpit_Entry", (5.45, 0, FZ), (0, 0, 0), f, "in the companionway, facing the cockpit")
    s("Cabin_Center", (.48, 0, FZ), (0, 0, 0), f, "middle of the hold floor")
    for i, p in enumerate(PALLETS):
        s(f"Cargo_{i + 1:02d}", (*p, FZ), (0, 0, 0), f, "floor position for a 1.2 x 1.0 m pallet (long side along the aircraft)")
        s(f"Cargo_{i + 1:02d}_OnRollers", (*p, FZ + ROLLER_TOP), (0, 0, 0), f, "the same place when the roller conveyor is fitted: its rollers stand 5.5 cm above the floor")
    for i, p in enumerate(LARGE):
        s(f"CargoLarge_{i + 1:02d}", (*p, FZ), (0, 0, 0), f, "floor position for a load up to 2.0 x 1.9 m, seats folded or removed")
        s(f"CargoLarge_{i + 1:02d}_OnRollers", (*p, FZ + ROLLER_TOP), (0, 0, 0), f, "the same place when the roller conveyor is fitted")
    s("RampControl_Interact", (RAMP_CTL[0], RAMP_CTL[1] + .10, RAMP_CTL[2]), (0, 0, -90), f, "ramp control valve handle")
    s("Audio_Ramp", rp(1.0, 0, 0), (0, 0, 180), "Ramp_Rear", "ramp motor and hydraulics sound")
    s("Crew_Chief", (-3.45, -.45, FZ), (0, 0, 180), f, "crew chief's standing place, facing the ramp")
    s("Crew_Gunner_Door", (4.79, -.55, FZ), (0, 0, -90), f, "at the right-hand cabin door, facing out")
    s("Winch_Mount", (WINCH[0], WINCH[1], FZ), (0, 0, 0), f, "pivot of the cargo winch")
    s("Winch_Hook", (3.42, -.254, FZ + .03), (0, 0, 180), f, "parked cable hook; cable runs to the winch")
    for i, y in enumerate((0, .9, -.9)):
        s(f"PassengerExit_{i + 1:02d}", m.level((-8.3 - .9 * i, y, 0)), (0, 0, 180), "Root", "where passengers go after leaving over the ramp")
    s("Gear_Floor", (0, 0, FZ), (0, 0, 0), f, "pivot of the floor-mounted cargo gear")
    s("Litter_Mount", (-2.62, W, FZ), (0, 0, -90), f, "pivot of the litter rack")
    mod = m.module
    mod("Winch", "Winch_Mount", "3,000 lb cargo winch with cable to its parked hook")
    mod("Roller_Conveyor", "Gear_Floor", "four roller rails over the full hold floor")
    mod("Cargo_Chains", "Gear_Floor", "tie-down chains and binders lying ready at their floor rings")
    mod("Cargo_Chains_Tight", "Gear_Floor", "chains tightened onto a load standing at CargoLarge_01")
    mod("Cargo_Straps", "Gear_Floor", "ratchet straps lying ready at their floor rings")
    mod("Cargo_Straps_Tight", "Gear_Floor", "straps over a 1.2 x 1.0 x 1.1 m pallet load at Cargo_01 and Cargo_02")
    mod("Litter_Rack", "Litter_Mount", "three-tier litter station, left side aft")
    mod("Stowage_Aft", "Gear_Floor", "kit bag, tool case and water can strapped down aft of the left seats")
    seats = [f"Seat_{n}" for n, *_ in SEATS]
    m.config("B_Personnel", seats + ["Winch", "Stowage_Aft"], "all 24 seats deployed")
    m.config("A_HeavyCargo", ["Winch", "Roller_Conveyor", "Cargo_Chains"], "seats out, roller rails and chains in")
    m.config("C_Mixed", [q for q in seats if int(q[-2:]) <= 6] + ["Winch", "Cargo_Chains", "Cargo_Straps"], "twelve seats forward, floor free for cargo aft")
    m.config("D_Medevac", [q for q in seats if q[5] == "R" or int(q[-2:]) <= 9] + ["Winch", "Litter_Rack"], "litters aft on the left, seats elsewhere")
    collision(m)


# ------------------------------------------------------------ collision
def collision(m):
    f, B, H = "Fuselage", m.box_collision, m.hull_collision
    B("Hold_Floor", ((-4.10 + 5.70) / 2, 0, FZ - .06), (9.80, 2.46, .12), bone=f, use="hold floor")
    for e, s, x1 in ((1, "L", 5.20), (-1, "R", 4.32)):
        c, ln = (x1 - 4.10) / 2, x1 + 4.10
        B(f"Wall_{s}_Low", (c, e * 1.195, 1.52), (ln, .10, 1.0), bone=f, use="wall up to the window sills")
        H(f"Wall_{s}_Corner", [(x, e * y, z) for x in (-4.10, 5.68) for y, z in ((1.145, 2.62), (1.03, 2.88), (.75, 3.0), (.75, 3.12), (1.25, 2.62), (1.10, 3.05))], bone=f)
        edges = [x1 if x1 < 5 else 5.17] + [q for w in ((4.88, 2.85, .76, -1.37, -3.43) if e > 0 else (2.85, .76, -1.37, -3.43)) for q in (w + .23, w - .23)] + [-4.10]
        for i in range(0, len(edges), 2):                                                              # piers between the windows
            a, b = edges[i + 1], edges[i]
            if b - a > .02:
                B(f"Wall_{s}_Pier_{i // 2 + 1}", ((a + b) / 2, e * 1.195, 2.32), (b - a, .10, .60), bone=f)
    B("Door_Jamb_Front", (5.245, -1.19, 1.92), (.05, .11, 1.80), bone=f)
    B("Ceiling", (.80, 0, 3.05), (9.80, 1.56, .10), bone=f)
    B("Rack_L", (5.44, .80, 2.0), (.50, .76, 1.98), bone=f)
    B("Rack_R", (5.475, -.80, 2.0), (.42, .76, 1.98), bone=f)
    B("Companionway_Header", (5.68, 0, 3.03), (.04, .84, .20), bone=f)
    for e, s in ((1, "L"), (-1, "R")):                                       # bay above the ramp: one convex slab per side and span, and the ceiling
        for i, (a, b) in enumerate(((-4.10, -5.12), (-5.12, -6.12), (-6.12, -7.12), (-7.12, -7.70))):
            p = []
            for x in (a, b):
                q = bay_sec(x, 0)[:14]
                p += [(x, e * q[0][0], q[0][1]), (x, e * q[5][0], q[5][1]), (x, e * q[9][0], q[9][1]), (x, e * (q[0][0] + .10), q[0][1]), (x, e * (q[9][0] + .10), q[9][1])]
            H(f"RampBay_{s}_{i + 1}", p, bone=f)
    for i, (a, b) in enumerate(((-4.10, -5.9), (-5.9, -7.75))):
        H(f"RampBay_Ceiling_{i + 1}", [(x, y, zceil(x) + dz) for x in (a, b) for y in (.8, -.8) for dz in (.02, .12)], bone=f)
    L = D.RAMP_LEN
    H("Ramp_Deck", [rp(u, y, w) for u, d in ((0, -.05), (L, -.26)) for y in (.98, -.98) for w in (0, d)], "Ramp_Rear", use="walkable ramp")
    for e, s in ((1, "L"), (-1, "R")):
        H(f"Ramp_Beam_{s}", [rp(u, e * y, w) for u, t in ((.03, CURB), (L, CURB + .01)) for y in (.98, 1.11) for w in (-.02, t)], "Ramp_Rear")
    H("Ramp_Flaps", [rp(u, y, w) for u, w1 in ((L - .66, .012), (L, .026)) for y in (.94, -.94) for w in (.002, w1)], "Ramp_Toe", use="walkable once folded out")
    xs = np.linspace(TIP_X, -7.70, 4)
    for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
        H(f"Ramp_CargoDoor_{i + 1}", [(x, y * min(.95, A.OPENING(x) - .03), under(round(x, 4), 0) + dz) for x in (float(a), float(b)) for y in (1, -1) for dz in (.01, .06)], "Ramp_Door")
    B("Winch_Body", (WINCH[0], WINCH[1], FZ + .17), (.32, .40, .34), bone=f, module="Winch")
    B("Litter_Rack_Box", (-2.62, .83, 1.95), (2.15, .56, 1.75), bone=f, module="Litter_Rack")
    B("Stowage_Aft_Box", (-2.98, .88, 1.20), (1.25, .40, .36), bone=f, module="Stowage_Aft")


# ------------------------------------------------------------ small parts
def clamp(p, axis, r, mount, mat=BARE):
    """Cushioned loop clamp round a pipe, with its tab and screw towards `mount`."""
    p, a, d = Vector(p), Vector(axis).normalized(), Vector(mount).normalized()
    t = p + d * (r + .010)
    M = Matrix((a, d.cross(a), d)).transposed()
    return [K.lathe([(r + .0003, -.0065), (r + .0034, 0), (r + .0003, .0065)], p, a, 8, SEAL),
            K.box(t, (.013, .010, .020), 0, mat, M, 1), K.cyl(t - d.cross(a) * .008, t + d.cross(a) * .008, .004, seg=5, mat=mat, bev=0)]


def run(points, r, mat=0, seg=8, n=None):
    return K.pipe(K.spline(points, n) if n else points, r, seg, mat)


def dome_light(x, y, z, red):
    o = [K.lathe([(0, 0), (.088, 0), (.090, -.004), (.086, -.020), (.074, -.024), (.070, -.020), (.0, -.020)], (x, y, z), (0, 0, 1), 28, 0),
         K.lathe([(.069, -.019), (.066, -.030), (.045, -.040), (.0, -.043), (0, -.019)], (x, y, z), (0, 0, 1), 24, WHITE)]
    o += [K.cyl((x + .078 * math.cos(a), y + .078 * math.sin(a), z - .020), (x + .078 * math.cos(a), y + .078 * math.sin(a), z - .027), .006, seg=6, mat=BARE, bev=.001) for a in (.5, 2.6, 4.7)]
    o += [bx((x + .125, y, z - .012), (.060, .055, .024), .004, 0), K.lathe([(.017, -.022), (.016, -.032), (.009, -.037), (0, -.038), (0, -.022)], (x + .125, y, z), (0, 0, 1), 12, RED if red else GREEN)]
    return o + [tube([(x + .155, y, z - .010), (x + .185, y, z - .010), (x + .20, y, z + .012)], .006, 6, DARK)]


# ------------------------------------------------------------ fixed services
def ceiling_services(m):
    o, w, cl = [], [], []
    x0, x1 = -4.40, 5.64
    fr = FRAMES[:-1]
    # flight-control tubes: three push rods in hangers, each a little off the others
    for y, z in ((-.215, 3.062), (-.150, 3.078), (-.085, 3.062)):
        cuts = [x1, 3.20, .70, -1.80, x0]
        for a, b in zip(cuts[:-1], cuts[1:]):
            o += [K.cyl((a - .05, y, z), (b + .05, y, z), .0165, seg=12, mat=0, bev=.004), K.cyl((a - .012, y, z), (a - .056, y, z), .009, .0165, 8, 0, BARE), K.cyl((b + .056, y, z), (b + .012, y, z), .0165, .009, 8, 0, BARE)]
    for x in (3.20, .70, -1.80):
        o += [bx((x, y, 3.105), (.030, .010, .12), .003, DARK) for y in (-.235, -.180, -.120, -.062)] + [K.cyl((x, -.245, 3.068), (x, -.052, 3.068), .008, seg=8, mat=BARE, bev=.002)]
    # hydraulic lines with unions, and the main wire loom
    lines = [(.000, 3.052, .0125), (.036, 3.060, .0095), (.066, 3.052, .0095), (.094, 3.066, .0065)]
    for k, (y, z, q) in enumerate(lines):
        o.append(run([(x1, y, z), (x0, y, z)], q, BARE if k in (0, 2) else 0, 10))
        for x in ((2.3, -2.4), (.9, -.8), (3.9, -3.3), (1.8,))[k]:
            o += [K.cyl((x - .022, y, z), (x + .022, y, z), q * 1.55, seg=6, mat=BARE, bev=.002), K.cyl((x + .024, y, z), (x + .040, y, z), q * 1.35, seg=6, mat=DARK, bev=.001)]
    w.append(run([(x, .190 + .012 * math.sin(i * 1.3), 3.058 - .012 * abs(math.sin(i * math.pi / 2.2))) for i, x in enumerate(np.linspace(x1, x0, 41))], .024, SEAL, 9))
    w.append(run([(x, .238 + .006 * math.sin(i * 1.9 + 1), 3.046 - .006 * math.cos(i * 1.7)) for i, x in enumerate(np.linspace(4.9, x0, 34))], .013, DARK, 7))
    for x in fr:
        for y, z, q in lines:
            cl += clamp((x, y, z), (1, 0, 0), q, (0, 0, 1))
        cl += clamp((x, .19, 3.055), (1, 0, 0), .025, (0, 0, 1))
        cl += [K.lathe([(.0245, -.003), (.0268, -.003), (.0268, .003), (.0245, .003)], (x - .16 - .16 * k, .190, 3.052), (1, 0, 0), 8, WEB) for k in range(2)]
    # warm-air duct along the upper left corner
    a0, ds = math.radians(47), .072
    yc, zc = W - CR + (CR - ds) * math.cos(a0), CZ - CR + (CR - ds) * math.sin(a0)
    duct = []
    prof = lambda r: [(yc + r * math.cos(t), zc + r * math.sin(t)) for t in np.linspace(0, math.tau, 14, endpoint=False)]
    stops = [4.42] + [f_ for f_ in FRAMES if -3.6 < f_ < 4.3] + [-3.62]
    for k, (a, b) in enumerate(zip(stops[:-1], stops[1:])):
        rr = .064 if k % 2 else .066
        duct.append(K.loft([[(xx, y, z) for y, z in prof(q)] for xx, q in ((a, .056), (a - .035, .056), (a - .05, rr), ((a + b) / 2, rr + .002), (b + .05, rr), (b + .035, .056), (b, .056))], 0))
    for f_ in stops[1:-1]:
        cl.append(K.lathe([(.0575, -.012), (.060, -.012), (.060, .012), (.0575, .012)], (f_, yc, zc), (1, 0, 0), 14, BARE))
        cl.append(K.strap([(f_, yc + .058, zc + .02), (f_, W - .012, zc + .035)], .020, .003, BARE, (1, 0, 0)))
    for x in (3.36, 1.80, .20, -1.90, -3.36):                                # outlets
        duct.append(K.lathe([(.030, .055), (.032, .085), (.040, .098), (.040, .104), (.030, .104), (.028, .080), (.0, .080)], (x, yc, zc), (0, -.62, -.78), 12, DARK))
    duct.append(K.cyl((4.42, yc, zc), (4.50, yc, zc), .058, .046, 14, .006))
    duct.append(run([(4.49, yc, zc), (4.75, yc + .01, zc + .004), (5.05, yc - .02, zc + .010), (5.19, yc - .05, zc + .004)], .046, 0, 12, 10))
    # right side: hydraulic lines and looms along the corner
    for k, (ang, q, mt) in enumerate(((30, .010, 0), (36, .008, BARE), (42, .010, 0), (51, .016, SEAL), (59, .011, SEAL))):
        a, off = math.radians(ang), -(q + .007)
        y, z = -(W - CR + (CR + off) * math.cos(a)), CZ - CR + (CR + off) * math.sin(a)
        if mt == SEAL:
            w.append(run([(x, y + .004 * math.sin(5 * x), z - .008 * abs(math.sin(6.2 * x + k))) for x in np.linspace(4.22, -4.0, 36)], q, SEAL if k == 3 else DARK, 8))
        else:
            o.append(run([(4.22, y, z), (-4.0, y, z)], q, mt, 9))
            x = 1.2 + .8 * k
            o.append(K.cyl((x, y, z), (x + .045, y, z), q * 1.5, seg=6, mat=BARE, bev=.002))
            xx = 4.235 - .035 * k                                            # turning down the narrow bay by the door
            o.append(run([(4.22, y, z), (xx + .004, y - .012, z - .05), (xx, -1.17, 2.60), (xx, -1.195, 2.40), (xx, -1.190, 1.7), (xx, -1.150, 1.25), (xx, -1.138, 1.00)], q, mt, 8, 16))
        for f_ in FRAMES[2:-1]:
            cl += clamp((f_, y, z), (1, 0, 0), q, (0, -math.cos(a), math.sin(a)))
    # slim loom on the frames above the windows, left
    w.append(run([(x, W - .014 - .010 * abs(math.sin(5.8 * x)), 2.655 - .010 * abs(math.sin(6.1 * x))) for x in np.linspace(4.56, -4.0, 40)], .009, DARK, 6))
    for f_ in FRAMES[1:-1]:
        cl += clamp((f_, W - .012, 2.655), (1, 0, 0), .0095, (0, 1, 0))
    # conduits in the open bays by the ramp
    for x, q, mt in ((-3.80, .016, 0), (-3.85, .012, DARK), (-3.90, .012, 0), (-3.96, .009, BARE), (-4.01, .014, DARK)):
        for e in (1, -1):
            if e < 0 and x in (-3.90, -4.01):
                continue
            pp = [sec(s, SKIN - q - .004)[0] for s in (.5, 1.0, 1.5, S1 + .16, S1 + .32, S2 - .12, S2, S2 + .2, S3 - .02)]
            pp = [(1.138 - q, FZ - .004), (1.140 - q, FZ + .08), (pp[0][0] - .015, FZ + .27)] + pp                # the hull narrows towards the floor, so they lean inboard
            o.append(run([(x, e * yy, zz) for yy, zz in pp], q, mt, 8))
            for s in (.52, 1.12, 1.62, 2.30):
                (yy, zz), n = sec(s, SKIN - q - .004)
                cl += clamp((x, e * yy, zz), (0, e * -n[1], n[0]) if s > S1 else (0, 0, 1), q, (0, -n[0] * e, -n[1]))
    m.part("Cab_Services", o, "Fuselage", "metal_dark", "cabin_gear", lod=2)
    m.part("Cab_Wiring", w, "Fuselage", "rubber", "cabin_gear", lod=2)
    m.part("Cab_Clamps", cl, "Fuselage", "metal_dark", "cabin_gear", lod=0)
    m.part("Cab_HeaterDuct", duct, "Fuselage", "liner", "cabin_gear")
    li = []
    for i, x in enumerate(LIGHTS):
        li += dome_light(x, 0, CZ - .0035, i % 2 == 0)
    m.part("Cab_DomeLights", li, "Fuselage", "white", "cabin_gear", lod=2)


def on_wall(x, z, side, off=0.0):
    """Frame on the lining at height z: x along the wall, y up it, z into the hold."""
    (y, zz), n = sec(z - FZ, off)
    c = Vector((0, n[0] * side, n[1]))
    a = Vector((side, 0, 0))
    return Matrix.Translation((x, y * side, zz)) @ Matrix((a, c.cross(a), c)).transposed().to_4x4()


def placed(M, objs):
    return [K.transform(q, M) for q in objs]


def ics_box(M, seed):
    """Intercom station: volume and selector knobs, switches, jack and a curled cord."""
    o = [bx((0, 0, .030), (.13, .15, .060), .005, 0), bx((0, 0, .0615), (.115, .135, .004), .0015, DARK)]
    for a, b in ((-.03, .035), (.03, .035)):
        o += [K.cyl((a, b, .062), (a, b, .080), .014, .012, 12, .002, SEAL), bx((a, b + .008, .081), (.003, .009, .002), 0, WHITE)]
    for a in (-.04, -.015, .01, .035):
        o += [K.cyl((a, -.02, .062), (a, -.02, .069), .0055, seg=8, mat=BARE, bev=.001), K.cyl((a, -.02, .068), (a, -.013, .084), .0025, seg=6, mat=BARE, bev=0)]
    o.append(K.cyl((-.03, -.075, .035), (-.03, -.098, .035), .010, seg=8, mat=BARE, bev=.002))
    pts = [Vector((-.03 + .010 * math.cos(1.9 * i) + (.03 + .01 * seed) * math.sin(i / 34 * math.pi), -.10 - .0055 * i, .035 + .010 * math.sin(1.9 * i))) for i in range(38)]
    o.append(K.pipe(pts, .0032, 5, SEAL))
    return placed(M, o)


def first_aid(M):
    o = [K.superbox((0, 0, .055), (.26, .19, .105), 7, 0, None, 20), bx((0, .055, .108), (.235, .080, .006), .002, 0)]
    for a in (-.075, .075):
        o += [K.strap([(a, .100, .004), (a, .098, .085), (a, .070, .1135), (a, 0, .112), (a, -.070, .1105), (a, -.098, .085), (a, -.100, .004)], .026, .0025, WEB, (1, 0, 0)), bx((a, .018, .115), (.034, .026, .006), .002, DARK)]
    return placed(M, o + [bx((0, 0, .002), (.30, .23, .004), .001, DARK)])


def extinguisher(M):
    """Bottle on its bracket; local y is up."""
    o = [K.lathe([(0, -.20), (.050, -.20), (.062, -.185), (.064, -.17), (.064, .10), (.056, .135), (.034, .155), (.024, .165), (.024, .185), (0, .185)], (0, 0, .078), (0, 1, 0), 20, REDPAINT)]
    o += [bx((0, .205, .078), (.034, .045, .040), .004, BARE), bx((0, .238, .105), (.022, .010, .115), .003, DARK), bx((0, .222, .118), (.020, .008, .085), .003, DARK, rot("X", -14)), K.cyl((.017, .205, .078), (.034, .205, .078), .016, seg=12, mat=WHITE, bev=.002)]
    o += [K.pipe(K.spline([(-.017, .20, .078), (-.060, .19, .082), (-.082, .10, .085), (-.078, -.04, .090), (-.076, -.10, .092)], 12), .009, 8, SEAL), K.cyl((-.076, -.10, .092), (-.076, -.17, .094), .010, .016, 10, .002, SEAL)]
    o += [bx((0, 0, .006), (.055, .42, .012), .003, DARK), bx((0, -.206, .055), (.075, .012, .11), .003, DARK)]
    for b in (-.09, .06):
        o += [K.lathe([(.0645, -.012), (.0675, -.012), (.0675, .012), (.0645, .012)], (0, b, .078), (0, 1, 0), 20, BARE), bx((.0, b, .147), (.030, .024, .008), .002, BARE)]
    return placed(M, o + [K.lathe([(.007, -.002), (.010, -.002), (.010, .002), (.007, .002)], (.0, .232, .172), (1, 0, 0), 10, YELLOW)])


def ramp_control(M):
    """Valve box with the long lever and its guard, hoses going down."""
    o = [bx((0, 0, .035), (.17, .25, .070), .006, 0), bx((0, .02, .0715), (.145, .185, .004), .0015, DARK)]
    o += [K.cyl((-.035, .02, .070), (-.035, .02, .092), .021, seg=14, mat=BARE, bev=.003), bx((-.035, .075, .098), (.016, .13, .010), .003, BARE), K.cyl((-.035, .135, .092), (-.035, .175, .114), .012, seg=12, mat=REDPAINT, bev=.005)]
    o += [tube([(.030, -.055, .072), (.030, -.055, .125), (.030, .105, .125), (.030, .105, .072)], .005, 8, YELLOW)]
    o += [K.cyl((.052, y, .072), (.052, y, .084), .009, seg=10, mat=q, bev=.002) for y, q in ((.075, GREEN), (.045, RED))]
    for k, a in enumerate((-.055, -.018, .020, .055)):
        o += [K.cyl((a, -.125, .035), (a, -.150, .035), .0105, seg=6, mat=BARE, bev=.001), K.pipe(K.spline([(a, -.148, .035), (a + .004, -.22, .035), (a * .8 + .01, -.40, .018), (a * .6 + .01, -.62, -.030), (a * .5 + .01, -.80, -.070)], 9), .0062, 7, BARE if k % 2 else SEAL)]
    return placed(M, o)


def maintenance_panel(M):
    """Hydraulic servicing panel: gauges, selector valves, hand pump, warning lights."""
    o = [bx((0, 0, .022), (.43, .46, .044), .005, 0), bx((0, 0, .0455), (.40, .43, .005), .0015, DARK)]
    for i, (a, b, q) in enumerate(((-.125, .135, .046), (0, .135, .046), (.125, .135, .046), (-.125, .015, .038), (-.02, .015, .038))):
        o.append(K.lathe([(q, .047), (q, .060), (q - .004, .064), (q - .008, .062), (q - .009, .055), (0, .055), (0, .047)], (a, b, 0), (0, 0, 1), 20, 0))
        t = 2.4 - i * .85
        o.append(bx((a + math.cos(t) * q * .28, b + math.sin(t) * q * .28, .0565), (q * .72, .0025, .001), 0, WHITE, rot("Z", math.degrees(t))))
        o += [K.cyl((a + j * q * .92, b + g * q * .92, .046), (a + j * q * .92, b + g * q * .92, .051), .004, seg=6, mat=BARE, bev=0) for j in (1, -1) for g in (1, -1)]
    for k in range(6):
        a, b = .085 + (k % 2) * .065, .035 - (k // 2) * .035
        o.append(K.cyl((a, b, .047), (a, b, .056), .010, seg=10, mat=(GREEN, RED, YELLOW, GREEN, RED, GREEN)[k], bev=.003))
    for a in (-.13, -.04, .05):
        o += [K.cyl((a, -.105, .046), (a, -.105, .068), .013, seg=10, mat=BARE, bev=.002), bx((a, -.090, .071), (.014, .052, .008), .003, REDPAINT if a < -.1 else DARK)]
    o += [K.cyl((-.16, -.18, .046), (-.16, -.18, .075), .016, seg=12, mat=DARK, bev=.003), K.cyl((-.16, -.18, .068), (.09, -.175, .068), .009, seg=10, mat=0, bev=.003), K.cyl((.03, -.176, .068), (.12, -.174, .068), .0125, seg=10, mat=SEAL, bev=.004)]
    o += [K.cyl((a * .195, b * .21, .046), (a * .195, b * .21, .054), .007, seg=6, mat=BARE, bev=.001) for a in (1, -1) for b in (1, -1)]
    return placed(M, o)


def wall_gear(m):
    o, soft, ww = [], [], on_wall
    o += ics_box(ww(4.34, 2.22, 1, .010), 1) + ics_box(ww(-3.905, 2.42, -1, .002), 2) + ics_box(ww(-3.90, 2.25, 1, .002), 3)
    o += ramp_control(ww(RAMP_CTL[0], RAMP_CTL[2] - .02, -1, .002)) + maintenance_panel(ww(-2.40, 2.345, -1, .012))
    for k, a in enumerate((-2.53, -2.47, -2.42)):                            # its lines go up the wall to the corner bundle
        o.append(run([(a, -W + .012, 2.575), (a, -W + .010, 2.64), (a + .01, -1.120, 2.74), (a + .02, -1.095, 2.80)], .007, BARE if k else 0, 7, 9))
    o += extinguisher(ww(-2.90, 2.33, 1, .012)) + extinguisher(ww(4.200, 2.24, -1, .060))
    soft += first_aid(ww(1.81, 2.36, 1, .010)) + first_aid(ww(-.30, 2.40, -1, .010)) + first_aid(ww(3.39, 2.36, 1, .010))
    for e in (1, -1):                                                        # mounting strips across the open bays carry the boxes
        o += [bx((-3.905, e * (W + .006), z), (.32, .012, .034), .002, DARK) for z in ((1.98, 2.28, 2.50) if e < 0 else (2.16, 2.34))]
    o += [bx((4.202, -(W + .070), z), (.19, .022, .030), .003, DARK) for z in (2.08, 2.38)]
    # litter-strap fittings under the ceiling frames; some straps rolled up and hanging
    r = random.Random(12)
    for i, f_ in enumerate(FRAMES[1:-1]):
        for e in (1, -1):
            if (i + (e < 0)) % 2 or (e < 0 and f_ > 4.2):
                continue
            y = e * .60
            o += [bx((f_, y, CZ - .004), (.050, .085, .008), .002, DARK), K.pipe([(f_, y - .022, CZ - .006), (f_, y - .022, CZ - .026), (f_, y - .010, CZ - .038), (f_, y + .010, CZ - .038), (f_, y + .022, CZ - .026), (f_, y + .022, CZ - .006)], .0045, 6, BARE)]
            if r.random() < .45:
                ln, rr = r.uniform(.04, .09), r.uniform(.020, .028)
                soft.append(K.strap([(f_, y, CZ - .030), (f_ + .012, y, CZ - .034), (f_ + .014, y, CZ - .05 - ln), (f_ + .010, y, CZ - .06 - ln)], .038, .0025, WEB, (0, 1, 0)))
                c = Vector((f_ - .012, y, CZ - .082 - ln))
                soft.append(K.cyl(c - Vector((0, .019, 0)), c + Vector((0, .019, 0)), rr, seg=12, mat=WEB, bev=.002))
                soft.append(K.strap([c + Vector((math.cos(a) * (rr + .002), 0, math.sin(a) * (rr + .002))) for a in np.linspace(0, math.tau, 11)], .012, .002, SEAL, (0, 1, 0)))
    # exit light over the aft end, grab handles by the ramp
    x = -3.93
    o += [bx((x, 0, CZ - .030), (.05, .26, .055), .006, 0), bx((x + .026, 0, CZ - .030), (.004, .22, .038), .001, REDPAINT)]
    for e in (1, -1):
        xx, yy = -4.075, e * (W - .004)
        o += [tube([(xx, yy, 2.08), (xx, yy - e * .05, 2.095), (xx, yy - e * .055, 2.13), (xx, yy - e * .055, 2.42), (xx, yy - e * .05, 2.445), (xx, yy, 2.46)], .0115, 10, YELLOW)]
        o += [K.cyl((xx, yy, z), (xx, yy - e * .008, z), .022, seg=12, mat=YELLOW, bev=.002) for z in (2.08, 2.46)]
    for i, xf, xa, c in bays(1):                                             # pocket for documents
        if c == "P":
            soft += placed(ww((xf + xa) / 2 + .01, 2.27, 1, .008), [bx((0, 0, .010), (.30, .24, .022), .008, 0), bx((0, .085, .024), (.30, .085, .005), .002, 0), bx((-.05, .05, .012), (.18, .20, .005), .001, WHITE)])
    a = np.linspace(.15, math.pi - .15, 9)                                   # headset left hanging by the crew chief's box
    soft += placed(ww(-3.80, 2.30, 1, -.01), [K.strap([(.075 * math.cos(t), .085 * math.sin(t) - .05, .035) for t in a], .022, .003, DARK, (0, 0, 1))] + [K.superbox((e * .078, -.055, .035), (.034, .080, .062), 3, SEAL, None, 14) for e in (1, -1)]
                   + [K.pipe([(-.080, -.075, .06), (-.070, -.115, .085), (-.030, -.135, .100)], .003, 6, SEAL), K.superbox((-.022, -.137, .102), (.026, .016, .016), 3, SEAL, None, 10)])
    m.part("Cab_WallGear", o, "Fuselage", "metal_dark", "cabin_gear", lod=2)
    m.part("Cab_SoftGear", soft, "Fuselage", "tarp", "cabin_gear", lod=2)


def ramp_bay_gear(m):
    """Utility hydraulics over the ramp: reservoir, filters, manifold, accumulators and the lines that feed the rams."""
    o, li = [], []
    c = Vector((-4.98, -.30, 2.925))                                         # reservoir on two cradles
    o += [K.lathe([(0, 0), (.060, 0), (.088, .018), (.092, .035), (.092, .335), (.088, .352), (.060, .370), (0, .370)], c, (0, 1, 0), 22, 0)]
    for y in (.08, .29):
        o += [K.lathe([(.0925, -.012), (.0955, -.012), (.0955, .012), (.0925, .012)], c + Vector((0, y, 0)), (0, 1, 0), 22, BARE), bx((c.x, c.y + y, 3.030), (.13, .030, .05), .003, DARK)]
    o += [K.cyl(c + Vector((0, .37, 0)), c + Vector((0, .42, 0)), .020, seg=10, mat=BARE, bev=.003), K.cyl(c + Vector((-.092, .19, 0)), c + Vector((-.112, .19, 0)), .026, seg=16, mat=WHITE, bev=.003)]
    o += [bx((-5.36, .22, 2.955), (.12, .34, .075), .006, BARE)]             # filter bowls under the manifold
    for y in (.10, .22, .34):
        o += [K.lathe([(0, 0), (.026, 0), (.032, .010), (.032, .105), (.038, .108), (.038, .130), (0, .130)], (-5.36, y, 2.800), (0, 0, 1), 14, 0), K.cyl((-5.36, y, 2.79), (-5.36, y, 2.80), .010, seg=6, mat=BARE, bev=.001)]
    o += [bx((-5.36, y, 3.015), (.03, .03, .05), .002, DARK) for y in (.08, .36)]
    for x, y, ln in ((-5.92, -.28, .34), (-5.92, -.44, .34)):                # accumulators
        o += [K.lathe([(0, 0), (.022, .004), (.044, .028), (.050, .060), (.050, ln - .06), (.044, ln - .028), (.022, ln - .004), (0, ln)], (x + ln / 2, y, 2.925), (-1, 0, 0), 16, YELLOW if y < -.4 else 0)]
        o += [K.lathe([(.0505, -.009), (.053, -.009), (.053, .009), (.0505, .009)], (x + d, y, 2.925), (1, 0, 0), 16, BARE) for d in (-.09, .09)] + [bx((x + d, y, 2.995), (.025, .03, .07), .002, DARK) for d in (-.09, .09)]
        o += [K.cyl((x - ln / 2, y, 2.925), (x - ln / 2 - .035, y, 2.925), .011, seg=6, mat=BARE, bev=.002)]
    P = lambda *q: li.append(run(q[2:], q[0], q[1], 8, 4 * len(q[2:])))      # lines from the hold's trough to the parts, on to the rams
    P(.0125, BARE, (-4.38, .0, 3.052), (-4.60, .0, 3.04), (-4.80, .06, 2.99), (-4.90, .10, 2.955), (-4.98, .115, 2.925))
    P(.0095, 0, (-4.38, .036, 3.060), (-4.70, .10, 3.045), (-5.10, .16, 3.01), (-5.28, .18, 2.975))
    P(.0095, BARE, (-4.38, .066, 3.052), (-4.72, .20, 3.045), (-5.05, .26, 3.01), (-5.29, .28, 2.965))
    P(.0065, 0, (-4.38, .094, 3.066), (-4.8, .30, 3.03), (-5.2, .42, 2.99), (-5.6, .45, 2.985), (-6.2, .42, 2.95), (-6.9, .40, 2.86))
    P(.009, 0, (-5.42, .20, 2.95), (-5.60, .05, 2.955), (-5.70, -.20, 2.95), (-5.72, -.28, 2.93), (-5.76, -.28, 2.925))
    P(.009, BARE, (-5.42, .28, 2.95), (-5.64, .10, 2.975), (-5.70, -.20, 2.985), (-5.72, -.43, 2.93), (-5.76, -.44, 2.925))
    for e in (1, -1):
        y0, yw = (.38 if e > 0 else .08), aft_wall(-5.0) - .03
        P(.0085, 0 if e > 0 else BARE, (-5.32, y0, 2.955), (-5.22, e * .55, 2.985), (-5.06, e * .80, 2.955), (-4.98, e * (yw - .045), 2.80), (-4.955, e * (yw - .01), 2.66), (-4.90, e * (yw - .015), 2.52), (-4.80, e * 1.045, 2.47))
        P(.0085, BARE if e > 0 else 0, (-5.34, y0 - .02, 2.94), (-5.27, e * .56, 2.965), (-5.12, e * .82, 2.935), (-5.04, e * (yw - .045), 2.78), (-5.015, e * (yw - .01), 2.60), (-4.98, e * (yw - .01), 2.40), (-4.92, e * 1.06, 2.35))
    li += [run([(-4.38, .19, 3.05), (-4.75, .33, 3.02), (-5.2, .56, 2.985), (-5.9, .62, 2.955), (-6.6, .58, 2.87), (-7.2, .52, 2.77), (-7.6, .45, 2.70)], .020, SEAL, 8, 26), run([(-4.38, .238, 3.046), (-4.8, .42, 3.01), (-5.6, .66, 2.96), (-6.4, .70, 2.87)], .011, DARK, 7, 18)]
    o += [bx((-6.62, -.10, 2.890), (.62, .60, .018), .004, 0, rot("Y", -9))]  # drip pan under the aft gearbox, with its drain
    o += [K.cyl((-6.62 + dx, -.10 + dy, 2.876 + dx * .158), (-6.62 + dx, -.10 + dy, 2.888 + dx * .158), .008, seg=6, mat=BARE, bev=.001) for dx in (-.26, .26) for dy in (-.26, 0, .26)]
    o += [K.cyl((-6.80, .02, 2.860), (-6.80, .02, 2.815), .012, seg=8, mat=BARE, bev=.002)]
    P(.007, SEAL, (-6.80, .02, 2.82), (-6.88, .15, 2.78), (-7.02, .50, 2.70), (-7.05, .80, 2.55))
    for y in (.55, -.62):                                                    # ramp work lights
        x, z = -7.10, zceil(-7.10) - .012
        o += [bx((x, y, z), (.12, .16, .020), .004, DARK), K.lathe([(0, 0), (.038, 0), (.046, .010), (.046, .040), (.038, .052), (0, .052)], (x + .01, y, z - .055), (-.55, 0, 1), 14, 0), K.lathe([(0, 0), (.038, -.001), (.030, -.010), (0, -.014)], (x + .01, y, z - .055), (-.55, 0, 1), 14, WHITE)]
    m.part("RampBay_Hydraulics", o, "Fuselage", "metal_dark", "cabin_gear", lod=2)
    m.part("RampBay_Lines", li, "Fuselage", "metal_dark", "cabin_gear", lod=2)


# ------------------------------------------------------------ removable cargo gear
def winch(m):
    x, y = WINCH
    o = [bx((x, y, FZ + .010), (.31, .40, .020), .004, 0)]
    o += [K.cyl((x + dx, y + dy, FZ + .019), (x + dx, y + dy, FZ + .030), .012, seg=6, mat=BARE, bev=.002) for dx in (-.13, .13) for dy in (-.17, .17)]
    ax = FZ + .155
    for e in (-.075, .115):
        o.append(K.plate(K.round_poly([(x - .12, FZ + .02), (x + .12, FZ + .02), (x + .085, FZ + .25), (x - .085, FZ + .25)], .03, 3), "xz", y + e, .014, .003, 0))
    o += [K.lathe([(0, -.082), (.098, -.082), (.098, -.070), (.055, -.068), (.055, .068), (.098, .070), (.098, .082), (0, .082)], (x, y + .02, ax), (0, 1, 0), 24, BARE)]
    o += [K.lathe([(.056, -.0065), (.0635, -.006), (.066, 0), (.0635, .006), (.056, .0065)], (x, y + .02 - .054 + k * .0135, ax), (0, 1, 0), 16, DARK if k % 2 else BARE) for k in range(9)]       # cable turns
    o += [K.lathe([(0, 0), (.062, 0), (.070, .010), (.070, .115), (.060, .125), (0, .125)], (x, y - .083, ax), (0, -1, 0), 20, 0), bx((x, y - .13, ax + .085), (.085, .10, .055), .006, DARK)]
    o += [K.lathe([(.0705, -.004), (.074, -.004), (.074, .004), (.0705, .004)], (x, y - .10 - .02 * k, ax), (0, 1, 0), 16, 0) for k in range(5)]
    o += [K.lathe([(0, 0), (.080, 0), (.086, .008), (.086, .045), (.076, .055), (0, .055)], (x, y + .123, ax), (0, 1, 0), 20, 0), tube([(x - .06, y + .18, ax), (x - .06, y + .205, ax), (x + .02, y + .215, ax + .10)], .007, 8, REDPAINT)]
    o += [K.cyl((x - .16, y - .05, FZ + h), (x - .16, y + .09, FZ + h), .012, seg=10, mat=BARE, bev=.002) for h in (.062, .092)]      # fairlead
    o += [bx((x - .155, y + q, FZ + .065), (.05, .012, .09), .003, DARK) for q in (-.056, .096)]
    o.append(run([(x + .03, y - .165, ax + .085), (x + .06, y - .20, ax + .02), (x + .03, y - .225, FZ + .20), (x - .03, y - .235, FZ + .30)], .012, SEAL, 8, 12))
    o.append(run([(x - .055, y + .01, ax - .02), (x - .16, y + .02, FZ + .077), (3.92, -.70, FZ + .030), (3.76, -.44, FZ + .018), (3.62, -.30, FZ + .010), (3.51, -.262, FZ + .0095)], .0055, BARE, 7, 22))
    h = Vector((3.42, -.254, FZ + .0095))
    o += [K.cyl(h + Vector((.095, -.008, 0)), h + Vector((.050, -.002, 0)), .013, .010, 10, .003, DARK)]
    o.append(K.pipe(K.spline([h + Vector(q) for q in ((.052, 0, 0), (.020, .012, 0), (-.010, .040, .0), (-.050, .030, 0), (-.062, -.004, 0), (-.042, -.034, 0), (-.012, -.034, 0))], 14), .0105, 8, YELLOW))
    o += [bx(h + Vector((.006, -.012, .002)), (.060, .006, .010), .002, BARE, rot("Z", 55))]
    m.part("Winch", o, "Fuselage", "metal_dark", "cabin_gear", module="Winch")


def rollers(m):
    """Four rails of 2.4 m sections: U channel with rollers, pinned into the floor rings."""
    o, rol = [], []
    for y in (-.762, -.354, .354, .762):
        for a, b in ((-4.02, -1.62), (-1.60, .80), (.82, 3.22), (3.24, 4.62)):
            prof = [(-.058, .004), (-.058, .052), (-.054, .052), (-.054, .008), (.054, .008), (.054, .052), (.058, .052), (.058, .004)]
            o.append(grid([[(x, y + d, FZ + h) for d, h in prof] for x in (a, b)], 0))
            o += [raw([(x, y + d, FZ + h) for d, h in ((-.058, .004), (.058, .004), (.058, .012), (-.058, .012))], [(0, 1, 2, 3)[::s]], BARE) for x, s in ((a, -1), (b, 1))]
            n = int((b - a) / .152)
            for k in range(n):
                x = a + .076 + k * (b - a - .152) / (n - 1)
                rol.append(K.cyl((x, y - .049, FZ + .036), (x, y + .049, FZ + .036), .0195, seg=10, mat=0, bev=.002))
                q = .062 if k % 3 == 0 else .0562                            # axle, every third one pinned through the channel
                rol += [K.cyl((x, y + e * .048, FZ + .036), (x, y + e * q, FZ + .036), .006, seg=5, mat=DARK, bev=0) for e in (1, -1)]
            for x in (a + .25, b - .25):
                o += [bx((x, y, FZ + .010), (.05, .13, .012), .003, DARK)] + [K.cyl((x, y + e * .066, FZ + .012), (x, y + e * .066, FZ + .030), .008, seg=8, mat=YELLOW, bev=.002) for e in (1, -1)]
    m.part("RollerRails", o, "Fuselage", "aluminum", "cabin_gear", module="Roller_Conveyor")
    m.part("RollerRollers", rol, "Fuselage", "steel", "cabin_gear", module="Roller_Conveyor", lod=2)


def chain(points, turn0=0.0):
    """Chain laid along a polyline: links alternate flat and upright."""
    ps, s, pitch = [Vector(p) for p in points], [0], .0275
    for a, b in zip(ps[:-1], ps[1:]):
        s.append(s[-1] + (b - a).length)
    at = lambda q: next(ps[i].lerp(ps[i + 1], (q - s[i]) / (s[i + 1] - s[i])) for i in range(len(ps) - 1) if q <= s[i + 1] + 1e-6)
    vs, F, k, q = [], [], 0, pitch / 2
    while q < s[-1] - pitch / 2:
        c, d = at(q), (at(min(q + .01, s[-1])) - at(max(q - .01, 0))).normalized()
        u, w, _ = K._frame(d)
        a = turn0 + (math.pi / 2 if k % 2 else 0) + (.5 if k % 4 == 0 else .25)
        side = u * math.cos(a) + w * math.sin(a)
        n, b = d.cross(side), len(vs)
        for x, y in ((1.25, 0), (.7, .0105), (-.7, .0105), (-1.25, 0), (-.7, -.0105), (.7, -.0105)):
            p = d * .0145 * x + side * y
            rad = p.normalized()
            vs += [c + p + (rad * math.cos(t) + n * math.sin(t)) * .0042 for t in (0, math.tau / 3, 2 * math.tau / 3)]
        F += [(b + i * 3 + j, b + i * 3 + (j + 1) % 3, b + ((i + 1) % 6) * 3 + (j + 1) % 3, b + ((i + 1) % 6) * 3 + j) for i in range(6) for j in range(3)]
        q += pitch
        k += 1
    return K.new_obj("chain", vs, F, 0)


def along(c, d, up):
    d, up = Vector(d).normalized(), Vector(up)
    s = up.cross(d).normalized()
    return Matrix.Translation(c) @ Matrix((d, s, d.cross(s))).transposed().to_4x4()


def binder(c, d, up):
    """Adjustable tie-down device: body, ring nut, hook."""
    return placed(along(c, d, up), [K.cyl((-.075, 0, 0), (.055, 0, 0), .017, seg=10, mat=0, bev=.004), K.lathe([(.017, -.014), (.030, -.012), (.030, .012), (.017, .014)], (.015, 0, 0), (1, 0, 0), 12, YELLOW), K.cyl((.055, 0, 0), (.105, 0, 0), .009, seg=8, mat=BARE, bev=.002),
                  bx((-.095, 0, .004), (.055, .040, .022), .005, 0), tube([(-.085, .016, .012), (-.055, .030, .020), (.03, .030, .022)], .005, 6, REDPAINT), K.pipe(K.spline([(.10, 0, 0), (.125, .012, 0), (.145, .004, 0), (.142, -.014, 0), (.124, -.018, 0)], 8), .0065, 6, BARE)])


def ratchet(c, d, up):
    return placed(along(c, d, up), [bx((0, e * .031, .012), (.115, .004, .030), .001, 0) for e in (1, -1)] + [K.cyl((x, -.034, .014), (x, .034, .014), .009, seg=8, mat=BARE, bev=.001) for x in (-.040, .035)] +
                  [K.box((.01, 0, .030), (.135, .056, .008), .003, 0, rot("Y", -6), 1), K.cyl((.078, -.030, .038), (.078, .030, .038), .007, seg=8, mat=YELLOW, bev=.002), K.lathe([(.009, -.021), (.018, -.020), (.018, .020), (.009, .021)], (.0, 0, .016), (0, 1, 0), 10, WEB)])


def strap_x(p, w=.046):
    """Webbing across the aircraft: its width lies along x."""
    loops, w, t = [], w / 2, .0015
    for i, q in enumerate(p):
        d = (Vector(p[min(i + 1, len(p) - 1)]) - Vector(p[max(i - 1, 0)])).normalized()
        n = Vector((1, 0, 0)).cross(d).normalized()
        loops.append([Vector(q) + Vector((a, 0, 0)) + n * b for a, b in ((-w, -t), (w, -t), (w, t), (-w, t))])
    return K.loft(loops, WEB)


def ringpt(i, y):
    return Vector((RINGX(i), y, FZ + .004))


def cargo_gear(m):
    r, o = random.Random(21), []
    for i, y, s in ((1, .762, 1), (1, -.762, 1), (5, .762, -1), (5, -.762, -1), (6, .762, 1), (6, -.762, 1)):      # chains lying ready
        a, e = ringpt(i, y), 1 if y > 0 else -1
        d = Vector((s * .8, -e * .45, 0)).normalized()
        c = a + d * .20 + Vector((0, 0, .020))
        o += binder(c, d, (0, 0, 1))
        path, ang = [c + d * .13], math.atan2(d.y, d.x)
        for k in range(16):                                                  # wandering slack, off the middle of the aisle
            ang += r.uniform(-.55, .55) + .24 * s * e
            n = path[-1] + Vector((math.cos(ang), math.sin(ang), 0)) * .07
            n.y, n.z = e * min(max(abs(n.y), .40), .95), FZ + .010
            path.append(n)
        o += [chain(K.spline(path, 48), r.random()), chain([a, c - d * .11], .3)]
        h = Vector((path[-1].x, path[-1].y, FZ + .0065))
        o.append(K.pipe(K.spline([h, h + Vector((.03, .01, 0)), h + Vector((.05, -.01, 0)), h + Vector((.04, -.035, 0)), h + Vector((.015, -.035, 0))], 8), .0075, 6, BARE))
    m.part("Cargo_ChainsReady", o, "Fuselage", "steel", "cabin_gear", module="Cargo_Chains")
    o, cx = [], LARGE[0][0]                                                  # tight on a load at CargoLarge_01: hook points .5 m up on its end faces
    for sx, i in ((1, 5), (-1, 0)):
        for e in (1, -1):
            a, b = ringpt(i, e * .254), Vector((cx + sx * 1.0, e * .62, FZ + .50))
            d = (b - a).normalized()
            o += [chain([a, a + d * .12])] + binder(a + d * .24, d, (0, 0, 1)) + [chain([a + d * .37, b])]
            o.append(K.pipe(K.spline([b - d * .02, b + Vector((-sx * .01, 0, .02)), b + Vector((-sx * .03, 0, .01)), b + Vector((-sx * .03, 0, -.02))], 7), .008, 6, BARE))
    m.part("Cargo_ChainsTight", o, "Fuselage", "steel", "cabin_gear", module="Cargo_Chains_Tight")
    o = []
    for i, y, s in ((2, .762, 1), (2, -.762, -1), (7, .762, -1), (4, -.762, 1)):
        e, a = 1 if y > 0 else -1, ringpt(i, y)
        d = Vector((s, -e * .15, 0)).normalized()
        o += ratchet(a + d * .20 + Vector((0, 0, .008)), d, (0, 0, 1))
        o += [K.strap([a, a + d * .15 + Vector((0, 0, .012))], .046, .003, WEB), tube([a + Vector((0, -.022, .004)), a + Vector((.012, 0, .008)), a + Vector((0, .022, .004))], .005, 6, BARE)]
        p = [a + d * .25 + Vector((0, 0, .012)), a + d * .42 + Vector((0, 0, .006)), a + d * .60 + Vector((0, e * .06, .004)), a + d * .76 + Vector((0, -e * .02, .004)), a + d * .90 + Vector((0, -e * .10, .005))]
        o.append(K.strap(K.spline(p, 14), .046, .003, WEB))
        o.append(K.lathe([(0, 0), (.048, 0), (.050, .004), (.050, .042), (.048, .046), (.030, .044), (.012, .046), (0, .046)], p[-1] + Vector((.0, -e * .05, 0)), (0, 0, 1), 18, WEB))
    m.part("Cargo_StrapsReady", o, "Fuselage", "metal_dark", "cabin_gear", module="Cargo_Straps")
    o = []
    for px, py in PALLETS[:2]:
        for sx in (-.32, .32):
            x, h = px + sx, FZ + 1.10
            i = min(range(18), key=lambda k: abs(RINGX(k) - x))
            a, b = ringpt(i, .762), ringpt(i, -.762)
            p = [a, Vector((x, .505, FZ + .32)), Vector((x, .503, h - .02)), Vector((x, .485, h + .004)), Vector((x, 0, h + .006)), Vector((x, -.485, h + .004)), Vector((x, -.503, h - .02)), Vector((x, -.505, FZ + .32)), b]
            o.append(strap_x(p))
            d = p[1] - a
            o += ratchet(a + d * .55 + Vector((0, .012, .004)), d, (0, 1, 1))
    m.part("Cargo_StrapsTight", o, "Fuselage", "metal_dark", "cabin_gear", module="Cargo_Straps_Tight")


def litters(m):
    o, x0, x1, yi, yo = [], -3.66, -1.58, .57, 1.09
    for x in (x0 + .16, x1 - .16):
        o += [K.cyl((x, yi + .02, FZ + .004), (x, yi + .02, CZ - .04), .017, seg=10, mat=BARE, bev=.003), K.cyl((x, yi + .02, FZ + .002), (x, yi + .02, FZ + .024), .038, seg=12, mat=DARK, bev=.003), K.cyl((x, yi + .02, CZ - .050), (x, yi + .02, CZ - .012), .026, seg=10, mat=DARK, bev=.003)]
    for k, z in enumerate((1.36, 1.90, 2.42)):
        for y in (yi + .045, yo - .045):
            o += [K.cyl((x0, y, z), (x1, y, z), .017, seg=10, mat=BARE, bev=.004)] + [K.cyl((x, y, z), (x + s * .13, y, z), .021, seg=10, mat=RUBBER, bev=.004) for x, s in ((x0, 1), (x1, -1))]
        r = random.Random(k)
        P = [[Vector((x, y, z + .019 - .045 * math.sin(math.pi * (j / 6)) * (.85 + .15 * math.sin(3 * i + k)) + r.uniform(-.002, .002))) for j, y in enumerate(np.linspace(yo - .045, yi + .045, 7))] for i, x in enumerate(np.linspace(x1 - .15, x0 + .15, 11))]
        o.append(sling(P, .003))
        for x in (x0 + .16, x1 - .16):
            o += [bx((x, yi + .032, z - .010), (.050, .055, .046), .004, DARK), bx((x, yo, z - .010), (.050, .11, .046), .004, DARK)]
        for x in (x0 + .62, x1 - .55):
            p = [Vector((x, yo - .03, z + .022)), Vector((x, (yi + yo) / 2 + .08, z - .005)), Vector((x, (yi + yo) / 2 - .07, z - .008)), Vector((x, yi + .03, z + .022)), Vector((x, yi + .012, z - .05 - .06 * (k % 2)))]
            o += [strap_x(p), bx((x, (yi + yo) / 2 + .05, z + .002), (.052, .062, .008), .002, BARE)]
    m.part("Litter_Rack", o, "Fuselage", "tarp", "cabin_gear", module="Litter_Rack")


def stowage(m):
    """Kit bag, tool case and water can under one strap hooked to the outer floor rings."""
    o = [K.superbox((-2.62, .87, FZ + .175), (.52, .36, .33), 3.4, 0, rot("Z", 3), 26)]
    o += [strap_x([Vector((x, .682, FZ + .16)), Vector((x, .70, FZ + .29)), Vector((x, .80, FZ + .352)), Vector((x, .95, FZ + .352)), Vector((x, 1.045, FZ + .28))]) for x in (-2.76, -2.48)]
    o += [K.pipe(K.spline([(-2.76, .72, FZ + .345), (-2.70, .70, FZ + .40), (-2.55, .70, FZ + .395), (-2.48, .72, FZ + .345)], 10), .011, 7, WEB)]
    c = Vector((-3.13, .88, FZ + .135))
    o += [bx(c, (.44, .34, .25), .012, DARK), bx(c + Vector((0, 0, .052)), (.448, .348, .008), .002, BARE)] + [bx(c + Vector((dx, -.176, .05)), (.040, .014, .055), .003, BARE) for dx in (-.14, .14)]
    o += [tube([c + Vector(v) for v in ((-.07, -.172, -.01), (-.06, -.195, -.02), (.06, -.195, -.02), (.07, -.172, -.01))], .006, 7, SEAL)]
    b = Vector((-3.475, .88, FZ + .185))
    o += [bx(b, (.165, .345, .35), .022, INTERIOR, None, 2), bx(b + Vector((0, -.045, .200)), (.022, .11, .018), .006, INTERIOR)] + [bx(b + Vector((0, dy, .183)), (.026, .018, .030), .005, INTERIOR) for dy in (-.10, .005)] + [K.cyl(b + Vector((0, .105, .172)), b + Vector((0, .105, .205)), .030, seg=14, mat=SEAL, bev=.004)]
    o += [K.strap([Vector((-2.345, .762, FZ + .012)), Vector((-2.352, .690, FZ + .13)), Vector((-2.60, .676, FZ + .185)), Vector((-2.90, .690, FZ + .190)), Vector((-3.13, .698, FZ + .205)), Vector((-3.38, .700, FZ + .215)), Vector((-3.565, .700, FZ + .20)), Vector((-3.59, .75, FZ + .02))], .046, .003, WEB, (0, 0, 1))]
    m.part("Stowage_Aft", o, "Fuselage", "tarp", "cabin_gear", module="Stowage_Aft")


def build(m):
    ceiling_services(m), wall_gear(m), ramp_bay_gear(m), winch(m), rollers(m), cargo_gear(m), litters(m), stowage(m)
