"""AH-6 Killer Egg, light attack: the shared airframe plus stores planks, guns, rocket pods, ammunition feed, sensor ball and armour.
Every weapon is a visual shell only: no mechanism, no function."""
import math

import numpy as np
from mathutils import Matrix, Vector

import lb
import lb_airframe as A
from fc import kit as K
from fc.model import BARE, COPPER, DARK, RED, RUBBER, SEAL, WHITE, YELLOW, Model

SIDES = {"Left": 1, "Right": -1}
R = K.round_poly
PX, PZ = -.15, .905                      # stores plank: centreline station and height
GUN_Y, POD_Y, STORE_Z = .93, 1.36, PZ - .055
X = Vector((1, 0, 0))


def spec():
    m = Model("ah6", "AH6_", "AH-6 Killer Egg")
    m.base = "lb"
    lb.spec(m)
    m.texset("stores", 4096, "Planks, guns, pods, ammunition, armour")
    m.texset("sensor", 2048, "Sensor ball")
    d = m.dim
    d("Stores plank span", 2 * 1.52, "scaled from the AH-6 front photo (outer store 1.33 m from the centreline)", "estimate")
    d("Rocket pod", 1.26, "seven-tube 70 mm launcher class: about 1.26 x .25 m, unnamed generic design", "estimate")
    d("Rotary gun length", .80, "six-barrel 7.62 mm class: about .80 m, generic design", "estimate")
    so, mo = m.socket, m.module
    so("Planks_Mount", (PX, 0, PZ), (0, 0, 0), "Fuselage", "Stores plank through the rear cabin; carries every wing store")
    mo("Stores_Planks", "Planks_Mount", "Cross beam with four stations. Needed for guns and pods; rear doors must be off")
    for side, s in SIDES.items():
        b = f"GunBarrels_{side}"
        m.bone(b, "Fuselage", (.42, s * GUN_Y, GUN_Z), (1, 0, 0), .3)
        m.channel(f"gun_spin_{side.lower()}", (b, "rot", None, 1), unit="deg")
        so(f"Station_Inner_{side}", (PX, s * GUN_Y, STORE_Z), (0, 0, 0), "Fuselage", f"{side} inner station: gun")
        so(f"Station_Outer_{side}", (PX, s * POD_Y, STORE_Z), (0, 0, 0), "Fuselage", f"{side} outer station: rocket pod or guided weapon rack")
        so(f"Muzzle_Gun_{side}", (.80, s * GUN_Y, GUN_Z), (0, 0, 0), "Fuselage", f"{side} gun muzzle, firing direction along +X. Visual reference only")
        so(f"CaseEject_{side}", (.10, s * (GUN_Y + .0), GUN_Z - .14), (0, -90, 0), "Fuselage", f"{side} case ejection, pointing down")
        so(f"Muzzle_Pod_{side}", (PX + .66, s * POD_Y, STORE_Z - .20), (0, 0, 0), "Fuselage", f"{side} rocket pod face")
        so(f"Muzzle_Rail_{side}", (PX + .75, s * POD_Y, STORE_Z - .24), (0, 0, 0), "Fuselage", f"{side} guided weapon rack, forward end")
        mo(f"Gun_{side}", f"Station_Inner_{side}", "Six-barrel gun with motor, cradle and feed chute. The barrel cluster turns on its own bone")
        mo(f"RocketPod_{side}", f"Station_Outer_{side}", "Seven-tube rocket pod")
        mo(f"MissileRack_{side}", f"Station_Outer_{side}", "Two-rail rack with two guided weapon shapes")
        so(f"Armor_{side}_Mount", (.56, s * .70, .92), (0, 0, 0), "Fuselage", "Crew side armour panel")
        mo(f"Armor_{side}", f"Armor_{side}_Mount", "Bolt-on ballistic side panel for the crew, used with the front doors off")
    so("Ammo_Mount", (-.40, 0, .80), (0, 0, 0), "Fuselage", "Rear cabin floor")
    mo("Ammo_Containers", "Ammo_Mount", "Two ammunition containers with feed chutes to the guns, on the cabin floor")
    m.bone("Sensor_Yaw", "Fuselage", SENSOR, (0, 0, 1), .15)
    m.bone("Sensor_Pitch", "Sensor_Yaw", (SENSOR[0], 0, SENSOR[2] - .19), (0, 1, 0), .12)
    m.channel("sensor_yaw", ("Sensor_Yaw", "rot", None, 1), lo=-170, hi=170)
    m.channel("sensor_pitch", ("Sensor_Pitch", "rot", None, 1), lo=-20, hi=100)
    so("Sensor_Mount", SENSOR, (0, 0, 0), "Fuselage", "Sensor ball under the nose")
    mo("Sensor_Ball", "Sensor_Mount", "Stabilised day and infrared sensor ball")
    so("SensorCamera", (SENSOR[0] + .165, 0, SENSOR[2] - .19), (0, 0, 0), "Sensor_Pitch", "View through the sensor")
    seats = [x for x in ("Seat_Pilot", "Seat_Copilot") if x in m.modules]
    rear, front = ["Door_Left_Rear", "Door_Right_Rear"], ["Door_Left", "Door_Right"]
    both = lambda n: [f"{n}_Left", f"{n}_Right"]
    guns = seats + ["Stores_Planks", "Ammo_Containers", "Sensor_Ball"]
    m.config("Clean", seats + front + rear + ["Sensor_Ball"], "Configuration 1: attack airframe without stores")
    m.config("Gun", guns + both("Gun") + both("Armor"), "Configuration 2: a gun on both inner stations")
    m.config("Mixed", guns + both("Gun") + both("Armor") + ["RocketPod_Right", "MissileRack_Left"], "Configuration 3: guns inside, rocket pod on the right and guided weapon rack on the left")
    m.config("Rockets", guns + both("Gun") + both("Armor") + both("RocketPod"), "Guns inside, rocket pods on both sides")
    m.clip("Gun_Spin", 1, lambda t: {"gun_spin_left": 1440 * t, "gun_spin_right": -1440 * t}, True, "Barrel clusters turning, loop. Visual only")
    m.clip("Sensor_Scan", 6, lambda t: {"sensor_yaw": 60 * math.sin(math.tau * t / 6), "sensor_pitch": 12 + 10 * math.sin(math.tau * t / 3)}, True, "Sensor ball searching left and right")
    c = m.box_collision
    for side, s in SIDES.items():
        c(f"Plank_{side}", (PX, s * 1.08, PZ), (.30, .92, .06), module="Stores_Planks", use="Plank")
        c(f"Gun_{side}", (.22, s * GUN_Y, GUN_Z), (1.16, .20, .24), module=f"Gun_{side}", use="Gun")
        c(f"Pod_{side}", (PX, s * POD_Y, STORE_Z - .20), (1.28, .26, .26), module=f"RocketPod_{side}", use="Rocket pod")
        c(f"Missiles_{side}", (PX - .05, s * POD_Y, STORE_Z - .22), (1.65, .40, .30), module=f"MissileRack_{side}", use="Guided weapon rack")
    c("SensorBall", (SENSOR[0], 0, SENSOR[2] - .17), (.34, .34, .36), module="Sensor_Ball", use="Sensor ball")
    c("Ammo", (-.42, 0, .98), (.56, .96, .36), module="Ammo_Containers", use="Ammunition")
    return m


GUN_Z = STORE_Z - .150
SENSOR = (1.53, 0, .690)


def flip(o):
    c = K.mirror_y(o)
    K.delete(o)
    return c


def lug(x, y, z):
    """Suspension hook with its pin."""
    return [K.box((x, y, z), (.045, .024, .050), .005, DARK), K.cyl((x, y - .020, z - .006), (x, y + .020, z - .006), .007, seg=12, mat=BARE)]


def planks():
    """Two extruded spars side by side through the cabin, tied by ribs, with a station fitting at each store."""
    o, Y = [], 1.52
    for dx in (-.115, .115):
        P = R([(-.036, -.026), (.036, -.026), (.036, .026), (-.036, .026)], .006, 3)
        spar = K.loft([[(PX + dx + a, y, PZ + b * k) for a, b in P] for y, k in ((-Y, .72), (-1.05, 1), (1.05, 1), (Y, .72))], 0)
        o.append(spar)
        for s in (1, -1):
            o.append(K.box((PX + dx, s * (Y + .004), PZ), (.080, .010, .044), .003, DARK))
    for y in np.concatenate([np.linspace(-1.44, -.80, 6), np.linspace(.80, 1.44, 6)]):
        w = K.plate(R([(-.085, -.020), (.085, -.020), (.085, .020), (-.085, .020)], .004, 3), "xz", 0, .012, .002, 0)
        w = K.boolean(w, K.cyl((0, -.05, 0), (0, .05, 0), .012, seg=16, bev=0, mat=0))
        o.append(K.transform(w, Matrix.Translation((PX, y, PZ))))
    o.append(K.box((PX, 0, PZ + .030), (.31, 1.18, .005), .001, DARK))
    for s in (1, -1):
        # saddle clamps on the door sill, tying the plank to the airframe hard points
        for dx in (-.115, .115):
            y = A.half_width(PX + dx, .84) - .012
            o += [K.box((PX + dx, s * y, PZ - .045), (.094, .070, .040), .006, DARK), K.box((PX + dx, s * y, PZ + .031), (.094, .050, .010), .003, DARK)]
            o += K.bolts([(PX + dx + k, s * y, PZ + .037) for k in (-.040, .040)], (0, 0, 1), .007, .007)
        a, b = Vector((PX, s * 1.12, PZ - .024)), A.surf(PX, .70, s)[0]
        o += [K.cyl(a, b, .013, seg=14, mat=DARK), K.superbox(a, (.050, .040, .034), 4, DARK), K.cyl(b - Vector((0, s * .012, 0)), b + Vector((0, s * .012, 0)), .026, seg=18, mat=DARK)]
        for y0 in (GUN_Y, POD_Y):                        # station: strongback, sway braces with pads, electrical connector
            y = s * y0
            o.append(K.box((PX, y, PZ - .036), (.44, .058, .032), .006, DARK))
            for k in (-1, 1):
                o += [K.box((PX + k * .150, y, PZ - .046), (.030, .150, .016), .004, DARK)]
                for e in (-1, 1):
                    q = Vector((PX + k * .150, y + e * .066, PZ - .054))
                    o += [K.cyl(q + Vector((0, 0, .022)), q + Vector((0, 0, -.014)), .0062, seg=12, mat=BARE), K.cyl(q + Vector((0, 0, -.014)), q + Vector((0, 0, -.020)), .012, seg=14, mat=RUBBER), K.cyl(q + Vector((0, 0, .008)), q + Vector((0, 0, .015)), .010, seg=6, mat=BARE)]
                o += K.bolts([(PX + k * .085, y + e * .020, PZ + .026 * (1 - .28 * max(0, abs(y + e * .020) - 1.05) / .47)) for e in (-1, 1)], (0, 0, 1), .007, .007)
        # cable run along the front spar with clips
        run = K.spline([(PX + .160, s * .50, PZ + .01), (PX + .163, s * .75, PZ + .006), (PX + .161, s * 1.0, PZ + .010), (PX + .162, s * 1.25, PZ + .004), (PX + .10, s * POD_Y, PZ - .03)], 26)
        o.append(K.pipe(run, .0065, 8, RUBBER))
        for y in (.80, 1.05, 1.22):
            o.append(K.box((PX + .157, s * y, PZ + .008), (.012, .012, .024), .002, BARE))
    return o


def gun(s):
    """Fixed body and turning barrels of a generic six-barrel gun, built on the left; returns (body, barrels)."""
    y, z = GUN_Y, GUN_Z
    c = Vector((0, y, z))
    o = [K.lathe([(0, -.10), (.040, -.10), (.046, -.09), (.046, -.03), (.066, -.02), (.070, -.01), (.070, .115), (.064, .13), (.064, .235), (.070, .245), (.070, .275), (.052, .285), (0, .285)], c, X, 40, DARK)]
    # drive motor, gearbox, feeder with chute mouth, front support ring
    o += [K.cyl((-.075, y + .072, z + .040), (.095, y + .072, z + .040), .031, seg=26, mat=DARK), K.lathe([(0, 0), (.024, 0), (.024, .018), (.016, .026), (0, .026)], (-.075, y + .072, z + .040), (-1, 0, 0), 22, DARK), K.superbox((.110, y + .040, z + .025), (.050, .120, .105), 5, DARK)]
    for k in range(5):
        o.append(K.lathe([(.0305, 0), (.034, 0), (.034, .005), (.0305, .005)], (-.050 + k * .026, y + .072, z + .040), X, 24, DARK))
    o += [K.superbox((.045, y - .070, z - .012), (.170, .085, .125), 5, DARK), K.box((.045, y - .112, z + .006), (.105, .020, .078), .004, DARK)]
    o += [K.superbox((.10, y, z - .088), (.120, .070, .065), 5, DARK), K.box((.10, y, z - .122), (.092, .052, .012), .002, DARK)]          # case chute
    # cradle: front and rear mounts up to the station
    for x in (-.03, .215):
        o += [K.box((x, y, z + .080), (.036, .064, .034), .005, DARK), K.cyl((x, y - .040, z + .092), (x, y + .040, z + .092), .008, seg=12, mat=BARE)]
    o += [K.box((.0925, y, z + .112), (.330, .044, .022), .005, DARK), *lug(PX + .10 + .02, y, z + .130), *lug(PX + .30, y, z + .130)]
    o += [K.lathe([(.060, 0), (.074, 0), (.074, .020), (.060, .020)], (.200, y, z), X, 36, BARE)]
    o += K.bolts(K.ring_points((.2855, y, z), X, .040, 0), X) + K.bolts([(x, y + .022, z + .115) for x in (-.05, .02, .16, .23)], (0, 1, 0), .005, .004)
    # flexible feed chute: overlapping links from the feeder back over the door sill into the cabin
    path = K.spline([(.045, y - .118, z + .008), (.060, y - .165, z + .070), (.062, .748, PZ + .015), (.005, .690, PZ + .085), (-.075, .615, PZ + .108), (-.165, .53, PZ + .110), (-.24, .44, PZ + .090)], 48)
    o += chute(path)
    o.append(K.pipe(K.spline([(-.075, y + .072, z + .072), (-.12, y + .06, z + .12), (PX + .05, y + .035, PZ - .025)], 12), .0048, 8, RUBBER))
    b = [K.lathe([(0, .25), (.050, .25), (.050, .335), (.044, .345), (0, .345)], c, X, 36, DARK)]
    for x, r in ((.44, .046), (.60, .044), (.742, .043)):
        d = K.lathe([(0, 0), (r, 0), (r + .001, .002), (r + .001, .010), (r, .012), (0, .012)], (x, y, z), X, 36, DARK)
        b.append(d)
    for i in range(6):
        a = math.tau * i / 6
        q = c + Vector((0, math.cos(a) * .029, math.sin(a) * .029))
        b.append(K.lathe([(.0045, .80), (.0045, .74), (0, .74), (0, .33), (.0098, .33), (.0098, .62), (.0084, .63), (.0084, .780), (.0098, .784), (.0098, .80)], q, X, 14, BARE if False else DARK))
    b.append(K.cyl((.33, y, z), (.76, y, z), .012, seg=14, mat=DARK))
    return o, b


def chute(path, w=.094, t=.026, step=2):
    """Flexible ammunition chute: ribbed links along a path."""
    o = []
    lp = R([(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], .005, 2)
    o.append(K.sweep([(a * .93, b * .82) for a, b in lp], path, DARK))
    for i in range(1, len(path) - 1, step):
        d = (path[i + 1] - path[i - 1]).normalized()
        o.append(K.sweep(lp, [path[i] - d * .0045, path[i] + d * .0045], BARE))
    return o


def pod():
    y, z, x0, r = POD_Y, STORE_Z - .200, PX - .63, .124
    body = K.lathe([(0, 0), (r - .022, 0), (r - .006, .018), (r, .040), (r, 1.215), (r - .004, 1.250), (r - .012, 1.262), (0, 1.262)], (x0, y, z), X, 56, 0)
    holes = [(0, 0)] + [(math.cos(math.tau * i / 6) * .078, math.sin(math.tau * i / 6) * .078) for i in range(6)]
    for a, b in holes:
        body = K.boolean(body, K.cyl((x0 + .80, y + a, z + b), (x0 + 1.40, y + a, z + b), .0355, seg=26, mat=DARK, bev=0))
        body = K.boolean(body, K.cyl((x0 - .10, y + a, z + b), (x0 + .16, y + a, z + b), .030, seg=24, mat=DARK, bev=0))
    o = [body]
    for i, (a, b) in enumerate(holes):
        # tube lips; five tubes hold rounds, two stand empty
        o.append(K.lathe([(.0348, 0), (.0385, 0), (.0385, .006), (.0348, .006)], (x0 + 1.262, y + a, z + b), X, 26, BARE))
        if i not in (2, 5):
            o.append(K.lathe([(0, -.36), (.0335, -.36), (.0340, -.10), (.0300, -.055), (.0190, -.015), (.0100, .002), (.0070, .004), (0, .004)], (x0 + 1.262 - .012, y + a, z + b), X, 24, (0, YELLOW, 0, 0, DARK, YELLOW, 0)[i]))
        o += [K.lathe([(0, 0), (.022, 0), (.024, .010), (.012, .022), (0, .022)], (x0 + .161, y + a, z + b), (-1, 0, 0), 18, BARE)]
    for x in (.16, .52, .90):
        o.append(K.lathe([(r - .001, 0), (r + .0035, .002), (r + .0035, .020), (r - .001, .022)], (x0 + x, y, z), X, 56, 0))
    for x in (.46, .82):
        o += [K.box((x0 + x, y, z + r + .018), (.060, .036, .048), .006, DARK), *lug(x0 + x, y, z + r + .056)]
    o += [K.superbox((x0 + .64, y, z + r + .006), (.22, .050, .030), 5, 0), K.cyl((x0 + .60, y + .010, z + r + .015), (x0 + .60, y + .010, z + r + .045), .012, seg=16, mat=DARK)]
    return o


def missiles():
    """Two-rail rack with generic guided-weapon shapes."""
    y, z = POD_Y, STORE_Z - .060
    o = [K.box((PX, y, z), (.62, .070, .070), .010, DARK), *lug(PX - .10, y, z + .045), *lug(PX + .10, y, z + .045), K.box((PX, y, z - .050), (.22, .40, .040), .008, DARK), K.box((PX - .22, y, z - .010), (.12, .11, .10), .010, DARK)]
    for e in (-1, 1):
        q = y + e * .150
        o += [K.box((PX + .02, q, z - .085), (1.12, .040, .034), .005, DARK), K.box((PX, q, z - .066), (.14, .055, .030), .005, DARK)]
        c, r = Vector((PX - .74, q, z - .185)), .0765
        o.append(K.lathe([(0, 0), (.050, 0), (.058, .012), (r - .004, .020), (r, .03), (r, 1.36), (r - .006, 1.42), (r - .022, 1.475), (r - .045, 1.510), (0, 1.530)], c, X, 44, 0))
        o.append(K.lathe([(0, 1.452), (.0555, 1.462), (.052, 1.484), (.032, 1.517), (0, 1.537)], c, X, 36, DARK))
        for x in (.20, .44, 1.02, 1.30):
            o.append(K.lathe([(r - .001, 0), (r + .0016, .001), (r + .0016, .011), (r - .001, .012)], c + X * x, X, 44, DARK if x != 1.02 else YELLOW))
        for x in (.36, .92):
            o.append(K.box(c + Vector((x, 0, r + .008)), (.060, .030, .022), .003, DARK))
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            M = Matrix.Translation(c) @ Matrix.Rotation(a, 4, "X")
            o.append(K.transform(K.plate(R([(.05, .070), (.33, .070), (.25, .175), (.05, .175)], [.0, .0, .02, .006], 4), "xz", 0, .008, .002, 0), M))
            o.append(K.transform(K.plate(R([(1.15, .070), (1.235, .070), (1.19, .118), (1.155, .118)], [.0, .0, .01, .004], 4), "xz", 0, .007, .002, 0), M))
    o.append(K.pipe(K.spline([(PX - .26, y, z + .03), (PX - .24, y - .03, z + .07), (PX - .10, y - .045, PZ - .02)], 12), .006, 8, RUBBER))
    return o


def ammo():
    o = []
    for s in (1, -1):
        c = Vector((-.46, s * .245, .975))
        o += [K.box(c, (.420, .440, .330), .014, 0), K.box(c + Vector((0, 0, .172)), (.432, .452, .020), .006, 0)]
        for k in (-.15, 0, .15):
            o += [K.box(c + Vector((k, s * .223, 0)), (.022, .010, .290), .004, 0), K.box(c + Vector((.213, k, 0)), (.010, .022, .290), .004, 0)]
        for k in (-.13, .13):                       # over-centre latches and carrying handles
            o += [K.box(c + Vector((k, s * .232, .135)), (.034, .012, .062), .003, BARE), K.box(c + Vector((k, s * .238, .165)), (.026, .010, .018), .002, DARK)]
        o.append(K.pipe([c + Vector((.206, -.07, .06)), c + Vector((.246, -.065, .06)), c + Vector((.246, .065, .06)), c + Vector((.206, .07, .06))], .007, 10, DARK))
        o += [K.superbox(c + Vector((.10, s * .06, .196)), (.130, .130, .055), 5, DARK)]
        o += chute(K.spline([c + Vector((.10, s * .06, .20)), c + Vector((.13, s * .09, .245)), (-.27, s * .41, PZ + .175), (-.245, s * .438, PZ + .095)], 24))
        for a in (-.17, .17):
            o += [K.box((c.x + a, s * .485, .822), (.050, .040, .040), .005, DARK), *K.bolts([(c.x + a, s * .492, .842)], (0, 0, 1), .009, .008)]
    o.append(K.strap(K.spline([(-.46, -.485, .84), (-.46, -.480, 1.14), (-.46, -.20, 1.166), (-.46, .20, 1.166), (-.46, .480, 1.14), (-.46, .485, .84)], 40), .045, .003, 8, up=(0, 0, 1)))
    o.append(K.box((-.46, .05, 1.172), (.060, .090, .016), .004, BARE))
    return o


def sensor():
    x, _, z = SENSOR
    base = [K.lathe([(0, .055), (.150, .055), (.150, .020), (.142, .008), (0, .0)], (x, 0, z), (0, 0, -1) if False else (0, 0, 1), 48, 0), K.box((x - .02, 0, z + .055), (.30, .24, .05), .012, 0)]
    base += K.bolts(K.ring_points((x, 0, z + .014), (0, 0, -1), .134, 0), (0, 0, -1))
    c = Vector((x, 0, z - .19))
    yaw = [K.lathe([(0, 0), (.135, 0), (.140, -.006), (.140, -.050), (.128, -.066), (.090, -.070), (0, -.070)], (x, 0, z - .004), (0, 0, 1), 52, DARK)]
    for s in (1, -1):
        yaw.append(K.plate(R([(x - .060, z - .02), (x - .062, z - .20), (x - .030, z - .258), (x + .030, z - .258), (x + .062, z - .20), (x + .060, z - .02)], [.0, .04, .03, .03, .04, 0], 6), "xz", s * .150, .034, .008, DARK))
        yaw += [K.lathe([(0, 0), (.042, 0), (.042, .006), (.030, .012), (0, .012)], (x, s * .167, z - .19), (0, s, 0), 30, DARK), *K.bolts(K.ring_points((x, s * .174, z - .19), (0, s, 0), .034, 6), (0, s, 0), .004, .003)]
    ball = K.ellipsoid(c, (.150, .131, .150), 56, DARK)
    P = [((.040, .052), .052), ((-.058, .058), .030), ((-.060, -.018), .034), ((.030, -.062), .036), ((-.030, -.078), .016)]
    lens = []
    for (y, h), r in P:
        ball = K.boolean(ball, K.cyl(c + Vector((.095, y, h)), c + Vector((.20, y, h)), r, seg=36, mat=DARK, bev=0))
        lens += [K.lathe([(r - .001, .0), (r - .001, .018), (r - .006, .020), (r - .008, .002)], c + Vector((.108, y, h)), X, 36, BARE), K.lathe([(0, .003), (r * .6, .0025), (r - .006, .0), (r - .006, -.003), (0, -.003)], c + Vector((.113, y, h)), X, 32, 9)]
    seam = K.lathe([(.1315, -.003), (.1330, -.003), (.1330, .003), (.1315, .003)], c - Vector((.045, 0, 0)), X, 56, DARK)
    K.delete(seam)
    return base, yaw, [ball] + lens


def build(m):
    p = m.part
    p("Stores_Planks", planks(), "Fuselage", "paint_dark", "stores", module="Stores_Planks")
    for side, s in SIDES.items():
        f = (lambda q: [flip(x) for x in q]) if s < 0 else (lambda q: q)
        body, bar = gun(1)
        p(f"Gun_{side}", f(body), "Fuselage", "metal_dark", "stores", module=f"Gun_{side}")
        p(f"GunBarrels_{side}", f(bar), f"GunBarrels_{side}", "metal_dark", "stores", module=f"Gun_{side}")
        p(f"RocketPod_{side}", f(pod()), "Fuselage", "paint", "stores", module=f"RocketPod_{side}")
        p(f"MissileRack_{side}", f(missiles()), "Fuselage", "paint", "stores", module=f"MissileRack_{side}")
        from mh6 import armor
        p(f"Armor_{side}", armor(s), "Fuselage", "paint", "stores", module=f"Armor_{side}")
    p("Ammo_Containers", ammo(), "Fuselage", "crate", "stores", module="Ammo_Containers")
    base, yaw, ball = sensor()
    p("Sensor_Base", base, "Fuselage", "paint", "sensor", module="Sensor_Ball")
    p("Sensor_Yaw", yaw, "Sensor_Yaw", "metal_dark", "sensor", module="Sensor_Ball")
    p("Sensor_Pitch", ball, "Sensor_Pitch", "metal_dark", "sensor", module="Sensor_Ball")


VIEWS = {**lb.VIEWS, "gun": ((1.6, 2.4, 1.3), (.15, .95, .78), 48, None, {"config": "Gun"}), "gun_front": ((2.6, 1.0, .95), (.3, .75, .80), 55, None, {"config": "Mixed"}), "pod": ((1.5, -2.8, 1.2), (-.1, -1.2, .72), 48, None, {"config": "Mixed"}),
         "missile": ((1.7, 2.7, 1.1), (-.1, 1.2, .70), 48, None, {"config": "Mixed"}), "sensor": ((2.5, .8, .7), (1.5, 0, .56), 55, None, {"config": "Mixed"}), "ammo": ((-.15, 1.9, 1.6), (-.45, .1, 1.0), 40, None, {"config": "Gun"}),
         "mixed34": ((4.6, 3.4, 1.6), (0, 0, 1.2), 42, None, {"config": "Mixed"}), "under": ((2.2, 2.6, .25), (-.1, .7, .8), 42, None, {"config": "Mixed"})}
PARKED = dict(lb.PARKED)
