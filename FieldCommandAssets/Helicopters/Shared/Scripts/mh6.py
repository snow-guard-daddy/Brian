"""MH-6 Little Bird, light transport: the shared airframe plus external benches and utility kit."""
import math

import numpy as np
from mathutils import Matrix, Vector

import lb
import lb_airframe as A
from fc import kit as K
from fc.model import BARE, CUSHION, DARK, RUBBER, SEAL, WEB, WHITE, YELLOW, Model

BX0, BX1, BY0, BY1, BZ = -.86, .94, .755, 1.145, .815       # bench plank: length, inner and outer edge, top face
SEATS = {"Front": .47, "Rear": -.39}
HINGE_Y, HINGE_Z = .740, .795
FOOT = (1.135, .785, 1.245, .355)                            # pivot y, z and foot rail y, z
STAY_X = (-.42, .12)                                         # over the fuselage hard points
GRIP, GRIP_X = (BY0 + .012, BZ + .012), (BX0 + .115, (BX0 + BX1) / 2, BX1 - .115)     # folding handholds
SIDES = {"Left": 1, "Right": -1}
R = K.round_poly


def spec():
    m = Model("mh6", "MH6_", "MH-6 Little Bird")
    m.base = "lb"
    lb.spec(m)
    m.texset("kit", 4096, "Benches, racks, armour, rope bars, searchlight")
    d = m.dim
    d("External bench length", BX1 - BX0, "sized for two equipped soldiers side by side, checked with figures", "estimate")
    d("Bench height above ground", BZ, "level with the door sill", "estimate")
    for side, s in SIDES.items():
        n = f"Bench_{side}"
        m.bone(n, "Fuselage", (.04, s * HINGE_Y, HINGE_Z), (1, 0, 0), .3)
        m.bone(n + "_Stays", n, (.04, s * 1.09, .775), (1, 0, 0), .2)
        m.bone(n + "_Foot", n, (.04, s * FOOT[0], FOOT[1]), (1, 0, 0), .2)
        m.bone(n + "_Grips", n, (.04, s * GRIP[0], GRIP[1]), (1, 0, 0), .2)
        k = side.lower()
        m.channel(f"bench_{k}_grips", (n + "_Grips", "rot", None, -s), lo=0, hi=80)
        m.channel(f"bench_{k}", (n, "rot", None, s), lo=0, hi=86)
        m.channel(f"bench_{k}_stays", (n + "_Stays", "rot", None, -s), lo=0, hi=stay_fold())
        m.channel(f"bench_{k}_foot", (n + "_Foot", "rot", None, -s), lo=0, hi=93)
        m.socket(n + "_Mount", m.bones[n]["head"], (0, 0, 0), "Fuselage", f"{side} external bench, or the equipment rack in its place")
        m.module(n, n + "_Mount", "Two-man external bench with footrest, handholds and restraints. Folds up through its bones")
        for i, (w, x) in enumerate(SEATS.items()):
            tag = f"Passenger_{side}_{w}"
            m.socket(tag, (x, s * .955, BZ + .035), (0, 0, 90 * s), n, f"Seated passenger, hip point on the cushion, facing outwards ({side.lower()} {w.lower()})")
            m.socket(tag + "_Camera", (x, s * 1.06, BZ + .035 + .76), (0, 0, 90 * s), n, "Eye point of the seated passenger")
            m.socket(tag + "_Exit", (x, s * 1.78, 0), (0, 0, 90 * s), "Root", "Where the passenger stands after getting off, and boards from")
            m.socket(tag + "_Feet", (x, s * FOOT[2], FOOT[3] + .03), (0, 0, 90 * s), n + "_Foot", "Foot rail")
        m.module(f"Rack_{side}", n + "_Mount", "Tubular cargo rack carried instead of the bench")
        m.socket(f"Rack_{side}_Load", (.04, s * .955, BZ + .02), (0, 0, 0), "Fuselage", "Centre of the rack floor, 1.70 x .36 m")
        m.socket(f"Armor_{side}_Mount", (.56, s * .70, .92), (0, 0, 0), "Fuselage", "Crew side armour panel, lower edge of the front door opening")
        m.module(f"Armor_{side}", f"Armor_{side}_Mount", "Bolt-on ballistic side panel for the crew, used with the front doors off")
    m.socket("RopeBar_Mount", (-.38, 0, 1.94), (0, 0, 0), "Fuselage", "Fast-rope bar across the cabin roof")
    m.module("Rope_Bar", "RopeBar_Mount", "Fast-rope bar with a hanging point on both sides")
    for side, s in SIDES.items():
        m.socket(f"FastRope_{side}", (-.38, s * 1.02, 1.93), (0, 0, 90 * s), "Fuselage", "Rope hanging point")
    m.socket("Searchlight_Mount", (1.02, 0, .672), (0, 0, 0), "Fuselage", "Belly hard point under the nose")
    m.module("Searchlight", "Searchlight_Mount", "Steerable infrared and white searchlight")
    m.socket("Searchlight_Beam", (1.14, 0, .505), (0, 8, 0), "Fuselage", "Searchlight beam origin")
    m.socket("CabinStore_Mount", (-.40, 0, .80), (0, 0, 0), "Fuselage", "Rear cabin floor, for stowage")
    seats = ["Seat_Pilot", "Seat_Copilot"]
    seats = [x for x in seats if x in m.modules] + ["WireCutter_Lower"]
    front, rear = ["Door_Left", "Door_Right"], ["Door_Left_Rear", "Door_Right_Rear"]
    m.config("Transport", seats + ["Bench_Left", "Bench_Right", "Rope_Bar", "Searchlight"], "Doors off, four soldiers on the external benches")
    m.config("Enclosed", seats + front + rear, "All doors fitted, no external kit")
    m.config("Utility", seats + front + ["Rack_Left", "Bench_Right", "Searchlight"], "Front doors on, cargo rack on the left and a bench on the right")
    m.config("Protected", seats + ["Bench_Left", "Bench_Right", "Armor_Left", "Armor_Right", "Searchlight"], "Transport with crew side armour")
    for side in ("left", "right"):
        S = side.title()

        def fold(u, k=side):
            a = A.ease(min(1, u / .45))
            b = A.ease(max(0, (u - .40) / .60))
            return {f"bench_{k}_foot": 93 * a, f"bench_{k}_stays": stay_fold() * a, f"bench_{k}_grips": 80 * a, f"bench_{k}": 86 * b}
        m.clip(f"Bench_{S}_Fold", 2, lambda t, f=fold: f(t / 2), use=f"{S} bench: footrest, stays and handholds swing in, then the bench folds up")
        m.clip(f"Bench_{S}_Deploy", 2, lambda t, f=fold: f(1 - t / 2), use=f"{S} bench comes down into use")
        s = SIDES[S]
        m.box_collision(f"Bench_{S}", ((BX0 + BX1) / 2, s * (BY0 + BY1) / 2, BZ - .03), (BX1 - BX0, BY1 - BY0, .07), bone=f"Bench_{S}", module=f"Bench_{S}", use="Seat")
        m.box_collision(f"BenchFoot_{S}", (.04, s * FOOT[2], FOOT[3]), (1.60, .08, .06), bone=f"Bench_{S}_Foot", module=f"Bench_{S}", use="Foot rail")
        m.box_collision(f"Rack_{S}", (.04, s * .955, BZ + .02), (1.76, .40, .20), module=f"Rack_{S}", use="Cargo rack")
    return m


def stay_vec():
    return Vector((0, .575 - 1.09, .690 - .775))


def stay_fold():
    """Angle that lays a stay flat under the plank."""
    return -math.degrees(math.atan2(.085, .515)) + 0.0


def bench():
    """Left bench as {bone suffix: objects}: plank, stays, footrest, folding handholds."""
    o, L = [], BX1 - BX0
    xm = (BX0 + BX1) / 2
    # frame: rounded-rectangle tube with cross members, plank of extruded slats with a non-slip top
    c = R([(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1)], .055, 7)
    o.append(K.sweep([(math.cos(a) * .0135, math.sin(a) * .0135) for a in np.linspace(0, math.tau, 13)[:-1]], [(x, y, BZ - .022) for x, y in c], DARK, closed=True))
    for i, y in enumerate(np.linspace(BY0 + .034, BY1 - .034, 6)):
        o.append(K.box((xm, y, BZ - .011), (L - .030, .052, .014), .003, 0))
    for x in np.linspace(BX0 + .12, BX1 - .12, 6):
        o.append(K.box((x, (BY0 + BY1) / 2, BZ - .027), (.030, BY1 - BY0 - .02, .020), .003, DARK))
        o += K.bolts([(x, y, BZ - .004) for y in np.linspace(BY0 + .034, BY1 - .034, 6)], (0, 0, 1), .0048, .0025)
    # cushions with a welt, one per man; slightly different set
    for k, x in enumerate(SEATS.values()):
        rot = Matrix.Rotation(math.radians(.8 - 1.5 * k), 3, "Z")
        o.append(K.superbox((x, .952, BZ + .016), (.440, .345, .040), 6, CUSHION, rot, 40))
        q = [Vector((x, .952, BZ + .014)) + rot @ Vector((a, b, 0)) for a, b in R([(-.219, -.1715), (.219, -.1715), (.219, .1715), (-.219, .1715)], .045, 5)]
        o.append(K.sweep([(math.cos(a) * .0035, math.sin(a) * .0035) for a in np.linspace(0, math.tau, 7)[:-1]], q, SEAL, closed=True))
        # lap belt: two webs from anchors on the inner rail, one lying across the cushion, buckle, tail hanging over the edge
        z = BZ + .040
        a1, a2 = Vector((x - .235, BY0 + .012, BZ + .004)), Vector((x + .235, BY0 + .012, BZ + .004))
        mid = Vector((x + (.03 if k else -.05), .93, z + .004))
        w1 = K.spline([a1, a1 + Vector((.01, .03, .030)), Vector((x - .13, .86, z + .003)), mid], 16)
        w2 = K.spline([a2, a2 + Vector((-.012, .04, .034)), Vector((x + .15, .90, z + .003)), Vector((x + .12, 1.02, z + .002)), Vector((x + .10, 1.10, z - .006)), Vector((x + .11, 1.158, BZ - .03)), Vector((x + .105, 1.165, BZ - .12))], 26)
        o += [K.strap(w1, .045, .0026, WEB), K.strap(w2, .045, .0026, WEB)]
        o += [K.box(mid, (.066, .058, .013), .004, BARE, Matrix.Rotation(.35, 3, "Z")), K.box(mid + Vector((.004, .002, .008)), (.036, .040, .006), .002, DARK, Matrix.Rotation(.35, 3, "Z")), K.box(w2[-1] + Vector((0, 0, -.008)), (.052, .006, .034), .002, BARE)]
        for a in (a1, a2):
            o += [K.plate(R([(-.022, -.013), (.022, -.013), (.022, .020), (-.022, .020)], .008, 4), "xy", 0, .004, .001, BARE)]
            K.transform(o[-1], Matrix.Translation(a + Vector((0, .004, .0))))
            o += K.bolts([a + Vector((0, -.004, .002))], (0, 0, 1), .007, .005, DARK)
        # retention lanyard: coiled cord with a snap hook, clipped to a ring at the inner edge
        c0 = Vector((x + .285 * (1 if k == 0 else -1) * .98, BY0 + .045, BZ + .002))
        coil = [c0 + Vector((math.cos(t) * (.030 + .0014 * t), math.sin(t) * (.024 + .001 * t), .004 + .0011 * t)) for t in np.linspace(0, 5 * math.tau, 110)]
        o += [K.pipe(coil, .0032, 6, YELLOW), K.lathe([(.010, -.0025), (.016, -.0025), (.016, .0025), (.010, .0025)], c0 + Vector((0, -.034, .014)), (1, 0, 0), 16, BARE), K.box(c0 + Vector((.052, .022, .012)), (.055, .016, .008), .003, BARE, Matrix.Rotation(.5, 3, "Z"))]
    # handholds: hoops at both ends and between the men, wrapped grips
    gr = []
    for x in GRIP_X:
        y, z0 = GRIP
        p = K.spline([(x - .07, y, z0), (x - .07, y - .006, z0 + .12), (x - .045, y - .008, z0 + .195), (x, y - .008, z0 + .215), (x + .045, y - .008, z0 + .195), (x + .07, y - .006, z0 + .12), (x + .07, y, z0)], 30)
        gr += [K.pipe(p, .0105, 12, DARK), K.pipe(p[10:20], .0142, 14, RUBBER)]
        for e in (p[0], p[-1]):
            gr.append(K.cyl((e.x - .013, y, z0), (e.x + .013, y, z0), .0115, seg=14, mat=DARK))
            for dx in (-.0185, .0185):
                o.append(K.box((e.x + dx, y, z0 - .003), (.007, .026, .026), .002, DARK))
            o.append(K.cyl((e.x - .025, y, z0), (e.x + .025, y, z0), .0045, seg=10, mat=BARE))
    # hinge barrels and arms to the hard points (moving half)
    for x in STAY_X:
        o += [K.cyl((x - .016, HINGE_Y, HINGE_Z), (x + .016, HINGE_Y, HINGE_Z), .017, seg=18, mat=DARK), K.box((x, HINGE_Y + .015, HINGE_Z - .002), (.030, .030, .022), .004, DARK)]
        o += [K.box((x, 1.09, .782), (.050, .034, .030), .004, DARK)]                                        # stay lug
    for x in (BX0 + .10, xm - .01, BX1 - .10):
        o.append(K.box((x, FOOT[0], FOOT[1] + .006), (.046, .030, .026), .004, DARK))                      # footrest lugs
    st = []
    for x in STAY_X:
        a, b = Vector((x, 1.09, .772)), Vector((x, 1.09, .772)) + stay_vec()
        d = b - a
        st += [K.cyl(a + d * .05, a + d * .62, .013, seg=16, mat=DARK), K.cyl(a + d * .60, b, .0095, seg=14, mat=BARE), K.lathe([(.0095, 0), (.0165, 0), (.0165, .022), (.0095, .022)], a + d * .60, d, 16, BARE), K.cyl(a - Vector((.031, 0, 0)), a + Vector((.031, 0, 0)), .007, seg=12, mat=BARE), K.superbox(a + d * .02, (.030, .034, .028), 4, DARK), K.ellipsoid(b, (.015, .015, .015), 16, BARE)]
        st += [K.cyl(b + Vector((-.026, .018, .0)), b + Vector((.03, .018, .0)), .0045, seg=10, mat=BARE), K.lathe([(.007, -.0015), (.011, -.0015), (.011, .0015), (.007, .0015)], b + Vector((.040, .018, 0)), (0, 1, 0), 14, BARE)]
    # footrest: rail with grip sleeves on three drop arms
    f = []
    y0, z0, y1, z1 = FOOT
    xs = (BX0 + .10, xm - .01, BX1 - .10)
    f += [K.pipe([(BX0 + .04, y1, z1), (BX1 - .04, y1, z1)], .0165, 18, DARK), *[K.cyl((x - .15, y1, z1), (x + .15, y1, z1), .0215, seg=20, mat=RUBBER) for x in SEATS.values()], *[K.ellipsoid((x, y1, z1), (.018, .018, .018), 14, DARK) for x in (BX0 + .04, BX1 - .04)]]
    for x in xs:
        p = K.spline([(x, y0, z0), (x, y0 + .034, z0 - .09), (x, y1 - .006, z1 + .18), (x, y1, z1)], 14)
        f += [K.pipe(p, .0115, 12, DARK), K.cyl((x - .030, y0, z0), (x + .030, y0, z0), .0065, seg=12, mat=BARE), K.superbox((x, y0, z0), (.024, .030, .032), 4, DARK)]
        f.append(K.lathe([(.0165, -.020), (.0225, -.020), (.0225, .020), (.0165, .020)], (x, y1, z1), (1, 0, 0), 20, DARK))
    f += [K.cyl(Vector((xs[0], y0 + .05, z0 - .16)), Vector((xs[1], y1 - .004, z1 + .10)), .006, seg=10, mat=DARK), K.cyl(Vector((xs[2], y0 + .05, z0 - .16)), Vector((xs[1], y1 - .004, z1 + .10)), .006, seg=10, mat=DARK)]
    return {"": o, "_Stays": st, "_Foot": f, "_Grips": gr}


def brackets(s, reach=0.0):
    """Fixed half of the mounts: arms from the fuselage hard points out to the hinge, and the cups the stays lock into."""
    o = []
    for x in STAY_X:
        p, f, u, n = A.on_surf(x, A.PLANK_Z, s)
        y = abs(p.y) + .012
        for dx in (-.026, .026):
            o.append(K.transform(K.plate(R([(y, .762), (y, .838), (HINGE_Y + .010, .816), (HINGE_Y + .020, HINGE_Z), (HINGE_Y + .010, .776)], [.004, .004, .015, .018, .012], 5), "yz", 0, .009, .002, DARK), Matrix.Translation((x + dx, 0, 0)) @ Matrix.Scale(1, 4)))
            if s < 0:
                o[-1] = flip(o[-1])
        o += [K.cyl((x - .038, s * HINGE_Y, HINGE_Z), (x + .038, s * HINGE_Y, HINGE_Z), .0085, seg=14, mat=BARE), K.cyl((x + .036, s * HINGE_Y, HINGE_Z), (x + .044, s * HINGE_Y, HINGE_Z), .015, seg=6, mat=BARE)]
        b = Vector((x, 1.09, .772)) + stay_vec()
        q, f, u, n = A.on_surf(x, .690, s)
        b = Vector((b.x, s * b.y, b.z))
        o += [K.cyl(q - n * .006, b - n * .004, .021, .024, seg=20, mat=DARK), K.lathe([(.0155, 0), (.026, 0), (.026, .014), (.0155, .014)], b - n * .010, n, 20, BARE), K.box(q + n * .004, (.080, .055, .010), .003, DARK, Matrix((f, u, n)).transposed()), *K.bolts([q + n * .008 + f * a for a in (-.030, .030)], n, .006, .005)]
    return o


def flip(o):
    c = K.mirror_y(o)
    K.delete(o)
    return c


def rack():
    """Tubular basket hung on the bench brackets."""
    o, tube = [], lambda p, r=.010, mat=DARK: K.pipe(p, r, 10, mat)
    x0, x1, y0, y1, z0, z1 = BX0 + .04, BX1 - .04, .775, 1.135, BZ - .005, BZ + .185
    for z, r in ((z0, .0125), (z1, .0125), ((z0 + z1) / 2, .007)):
        o.append(K.sweep([(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, math.tau, 11)[:-1]], [(x, y, z) for x, y in R([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .05, 6)], DARK, closed=True))
    for x in np.linspace(x0 + .06, x1 - .06, 12):
        o.append(tube([(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)], .0065))
    for y in np.linspace(y0 + .05, y1 - .05, 5):
        o.append(tube([(x0, y, z0 - .004), (x1, y, z0 - .004)], .0045))
    o.append(K.box(((x0 + x1) / 2, (y0 + y1) / 2, z0 + .010), (x1 - x0 - .03, y1 - y0 - .03, .003), 0, 0))
    for x in STAY_X:
        o += [K.cyl((x - .016, HINGE_Y, HINGE_Z), (x + .016, HINGE_Y, HINGE_Z), .017, seg=18, mat=DARK), K.box((x, (HINGE_Y + y1) / 2, z0 - .020), (.034, y1 - HINGE_Y, .022), .004, DARK)]
        a = Vector((x, 1.09, z0 - .026))
        b = Vector((x, 1.09, .772)) + stay_vec()
        o += [K.cyl(a, b, .011, seg=14, mat=DARK), K.ellipsoid(b, (.015, .015, .015), 16, BARE)]
    # two lashing straps with cam buckles
    for x in (-.45, .50):
        p = K.spline([(x, y0 - .012, z0 + .03), (x, y0 - .004, z1 + .012), (x + .01, (y0 + y1) / 2, z1 + .004), (x, y1 + .004, z1 + .012), (x, y1 + .013, z0 + .03)], 20)
        o += [K.strap(p, .035, .0026, WEB, up=(0, .3, 1)), K.box(p[14] + Vector((0, 0, .006)), (.045, .055, .012), .003, BARE)]
    return o


def armor(s):
    """Curved ballistic panel on stand-offs over the lower front door opening, with an edge trim and lifting loop."""
    P = R([(.14, .845), (.13, 1.20), (.30, 1.285), (.72, 1.285), (.93, 1.15), (.95, .90), (.84, .845)], [.04, .06, .08, .1, .1, .06, .05], 6)
    lo, hi = (.2, 1.2) if s > 0 else (-1.2, -.2)
    a = K.boolean(A.layer(.052, .034), A.side_prism(P, lo, hi, 0), "INTERSECT")
    t = K.boolean(K.boolean(A.layer(.056, .030, RUBBER), A.side_prism(K.offset_poly(P, .004), lo, hi, RUBBER), "INTERSECT"), A.side_prism(K.offset_poly(P, -.008), lo - .01, hi + .01, RUBBER))
    o = [K.bevel(a, .003, 1, 60), t]
    for x, z in ((.22, .885), (.55, .875), (.86, .895), (.115, 1.14), (.955, 1.02)):
        p, f, u, n = A.on_surf(x, z, s)
        M = Matrix((f, u, n)).transposed()
        if .13 < x < .95:
            o += [K.cyl(p - n * .004, p + n * .036, .011, seg=14, mat=DARK), *K.bolts([p + n * .054], n, .010, .006)]
        else:
            o += [K.box(p + n * .021, (.052, .050, .046), .004, DARK, M), *K.bolts([p + n * .046 + u * k for k in (-.014, .014)], n, .005, .004)]
    p, f, u, n = A.on_surf(.52, 1.235, s)
    o.append(K.pipe([p + n * .050 - f * .06, p + n * .078 - f * .045, p + n * .078 + f * .045, p + n * .050 + f * .06], .006, 10, DARK))
    return o


def rope_bar():
    """Beam over the cabin roof behind the mast base, reaching out on both sides, with braces, rope releases and pads."""
    x, z = -.38, 1.935
    o = []
    for s in (1, -1):
        p = K.spline([(x, s * .19, 2.075), (x, s * .40, 2.030), (x, s * .72, 1.965), (x, s * 1.06, 1.950)], 16)
        o.append(K.sweep(R([(-.022, -.026), (.022, -.026), (.022, .026), (-.022, .026)], .007, 3), p, 0, up=(1, 0, 0)))
        q, f, u, n = A.on_surf(x, 1.80, s)
        # foot on the frame between roof and door, bolted
        o += [K.cyl(q - n * .003, Vector((x, s * .62, 1.965)), .013, seg=14, mat=DARK), K.box(q + n * .005, (.085, .060, .012), .003, DARK, Matrix((f, u, n)).transposed()), *K.bolts([q + n * .010 + f * a + u * b for a in (-.030, .030) for b in (-.018, .018)], n, .005, .004)]
        for dx in (-.30, .30):
            r, f, u, n = A.on_surf(x + dx, 1.86, s)
            o += [K.cyl(r - n * .003, Vector((x + dx * .06, s * .84, 1.945)), .0095, seg=12, mat=DARK), K.box(r + n * .004, (.055, .045, .010), .003, DARK, Matrix((f, u, n)).transposed()), *K.bolts([r + n * .008 + f * a for a in (-.018, .018)], n, .005, .004)]
        # release hook, pin and lanyard
        e = Vector((x, s * 1.02, 1.918))
        o += [K.box(e + Vector((0, 0, .006)), (.040, .070, .040), .006, DARK), K.lathe([(.016, -.008), (.030, -.008), (.030, .008), (.016, .008)], e + Vector((0, 0, -.036)), (1, 0, 0), 24, BARE), K.cyl(e + Vector((-.034, 0, .004)), e + Vector((.034, 0, .004)), .007, seg=12, mat=BARE), K.pipe(K.spline([e + Vector((.034, 0, .004)), e + Vector((.055, -s * .10, -.03)), Vector((x + .03, s * .80, 1.925))], 12), .0026, 6, YELLOW)]
        o.append(K.superbox((x, s * 1.085, 1.950), (.055, .056, .062), 5, RUBBER))
    return o


def searchlight():
    c = Vector((1.05, 0, .520))
    o = [K.lathe([(0, 0), (.060, 0), (.060, .012), (.034, .022), (.030, .055), (0, .055)], (1.02, 0, .650), (0, 0, -1), 32, DARK)]
    for s in (1, -1):
        o += [K.plate(R([(-.022, -.012), (-.026, .085), (.026, .085), (.022, -.012)], [.018, .006, .006, .018], 5), "xz", 0, .008, .002, DARK)]
        K.transform(o[-1], Matrix.Translation((c.x, s * .086, c.z)))
        o += [K.cyl((c.x, s * .070, c.z), (c.x, s * .098, c.z), .013, seg=16, mat=BARE)]
    o.append(K.box((c.x, 0, c.z + .082), (.050, .180, .010), .003, DARK))
    ax = Vector((1, 0, -.14)).normalized()
    o += [K.lathe([(0, -.105), (.040, -.100), (.062, -.075), (.074, -.02), (.076, .060), (.080, .064), (.080, .078), (.072, .080), (.070, .062), (.045, .020), (0, .004)], c, ax, 44, DARK), K.lathe([(0, .060), (.070, .060), (.070, .066), (0, .070)], c, ax, 44, WHITE)]
    for k in range(5):
        o.append(K.lathe([(.0745, -.055 + k * .017), (.082, -.055 + k * .017), (.082, -.050 + k * .017), (.0745, -.050 + k * .017)], c, ax, 36, DARK))
    o += [K.pipe(K.spline([c - ax * .10, c - ax * .15 + Vector((0, 0, .02)), Vector((.93, .02, .60)), Vector((.96, .03, .690))], 16), .006, 8, RUBBER)]
    o += K.bolts(K.ring_points((1.02, 0, .639), (0, 0, -1), .048, 6), (0, 0, -1), .005, .005)
    return o


def build(m):
    for side, s in SIDES.items():
        n = f"Bench_{side}"
        for suf, objs in bench().items():
            m.part(n + suf, [flip(x) if s < 0 else x for x in objs], n + suf, "metal_dark", "kit", module=n)
        m.part(n + "_Brackets", brackets(s), "Fuselage", "metal_dark", "kit", module=n)
        r = f"Rack_{side}"
        m.part(r, [flip(x) if s < 0 else x for x in rack()], "Fuselage", "metal_dark", "kit", module=r)
        m.part(r + "_Brackets", brackets(s), "Fuselage", "metal_dark", "kit", module=r)
        m.part(f"Armor_{side}", armor(s), "Fuselage", "paint", "kit", module=f"Armor_{side}")
    m.part("Rope_Bar", rope_bar(), "Fuselage", "paint", "kit", module="Rope_Bar")
    m.part("Searchlight", searchlight(), "Fuselage", "metal_dark", "kit", module="Searchlight")


VIEWS = {**lb.VIEWS,
         "bench": ((2.3, 3.1, 1.6), (.05, .9, .72), 45, None), "bench_top": ((.4, 1.9, 2.0), (.05, .95, .8), 40, None), "bench_under": ((1.6, 2.4, .25), (0, .8, .65), 40, None),
         "bench_fold": ((2.3, 3.1, 1.6), (.05, .9, .85), 45, None, {"pose": {"bench_left": 86, "bench_left_foot": 93, "bench_left_stays": stay_fold(), "bench_left_grips": 80}}),
         "rack": ((2.3, 3.1, 1.6), (.05, .9, .75), 45, None, {"config": "Utility"}), "armor": ((2.6, 2.6, 1.5), (.4, .5, 1.0), 45, None, {"config": "Protected"}), "ropebar": ((1.0, 3.0, 2.7), (-.3, .5, 1.9), 45, None), "searchlight": ((2.0, .9, .6), (1.0, 0, .58), 50, None)}
PARKED = dict(lb.PARKED)
