"""Neutral grey 1.80 m infantry soldier: a scale reference for renders, never exported.

    figure(pose, kit=True, z=0) -> list of kit objects, facing +X. Face index 0 is the uniform (use mat="mannequin").
    envelope(pose)              -> (size x, size y, size z, centre) of the bounding box, metres.

Poses and their origin:
    stand       on the floor between the boots; rifle held at the low ready, assault pack on the back
    sit         midpoint between the hip joints; seat top is SEAT_TOP = -.095, soles FLOOR = -.525 (z); rifle upright between the knees, muzzle down
    sit_pilot   same seat; flight helmet, right hand on a cyclic between the knees, left hand on a collective at the left hip; heels forward on the pedals
    sit_pilot_low  the same for the Little Bird: legs nearly level, 1.73 m tall instead of 1.80 m
    sit_bench   same origin; leaning back 8 degrees, soles on a rail RAIL = -.545 (.45 m below the seat top); rifle held across the lap
Seated soldiers carry no pack on the back (it does not fit between a man in armour and a seat): `pack()` returns it alone, to stand on a floor.
Turn or move a figure with kit.transform(ob, matrix) on every returned object.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from fc import kit as K
from fc.model import BARE, CUSHION, DARK, RUBBER, SCREEN, SEAL, WEB

V = Vector
SEAT_TOP, FLOOR, RAIL = -.095, -.525, -.545
UPPER_ARM, FOREARM, THIGH, SHIN = .295, .262, .430, .418
SHOULDER, HIP = (-.015, .190, .515), .092        # relative to the hip centre, torso upright
POSES = ("stand", "sit", "sit_pilot", "sit_pilot_low", "sit_bench")
LOW = .96                                       # the Little Bird crew member is 1.73 m tall; 1.80 m with a helmet touches the roof


def _basis(x, z):
    """Rotation with local X along x and local Z as near to z as it can be."""
    x = V(x).normalized()
    z = (V(z) - x * V(z).dot(x)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def _at(p, r):
    return Matrix.Translation(p) @ r.to_4x4()


def _ik(a, b, l1, l2, pole):
    """Middle joint of a two-bone chain from a to b, bent towards pole. Pulls b in when it is out of reach."""
    a, b = V(a), V(b)
    d = b - a
    ln = min(d.length, (l1 + l2) * .995)
    d.normalize()
    k = (l1 * l1 - l2 * l2 + ln * ln) / (2 * ln)
    h = math.sqrt(max(l1 * l1 - k * k, 0))
    p = V(pole) - d * V(pole).dot(d)
    return a + d * k + p.normalized() * h, a + d * ln


def _limb(points, radii, seg=20, n=14, flat=1.0, side=None):
    """Round limb through joints with a smoothly changing radius."""
    ps = K.spline(points, n) if len(points) > 2 else [V(points[0]).lerp(V(points[1]), t) for t in np.linspace(0, 1, n)]
    s = np.linspace(0, 1, len(radii))
    r = K.pchip(s, radii, np.linspace(0, 1, n))
    t = V(points[-1]) - V(points[0])
    u = V(side) if side else (V((0, 1, 0)) if abs(t.normalized().y) < .8 else V((1, 0, 0)))
    loops = []
    for i, p in enumerate(ps):
        d = (ps[min(i + 1, n - 1)] - ps[max(i - 1, 0)]).normalized()
        a = (u - d * u.dot(d)).normalized()
        b = d.cross(a)
        loops.append([p + (a * math.cos(q) * flat + b * math.sin(q)) * r[i] for q in np.linspace(0, math.tau, seg, endpoint=False)])
    o = [K.loft(loops)]
    return o + [K.ellipsoid(points[0], (radii[0],) * 3, 16), K.ellipsoid(points[-1], (radii[-1],) * 3, 16)]


def _stack(rows, seg=36):
    """Torso-like body from (z, x centre, half width, front depth, back depth, exponent)."""
    rows = np.array(rows, float)
    zs = np.linspace(rows[0, 0], rows[-1, 0], 22)
    c = [K.pchip(rows[:, 0], rows[:, i], zs) for i in range(1, 6)]
    loops = []
    for z, x0, hw, f, b, n in zip(zs, *c):
        lp = []
        for q in np.linspace(0, math.tau, seg, endpoint=False):
            cx, sy = math.cos(q), math.sin(q)
            e = lambda v: math.copysign(abs(v) ** (2 / n), v)
            lp.append((x0 + e(cx) * (f if cx > 0 else b), e(sy) * hw, z))
        loops.append(lp)
    return K.loft(loops)


def _skin(objs, voxel=.0095, target=4300, relax=5):
    """Melt overlapping shapes into one smooth cloth-covered body."""
    import bpy
    ob = K.join(objs, "body")
    for kind, kw in (("REMESH", dict(mode="VOXEL", voxel_size=voxel, use_smooth_shade=True)), ("SMOOTH", dict(factor=.5, iterations=relax))):
        md = ob.modifiers.new(kind, kind)
        for k, v in kw.items():
            setattr(md, k, v)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = 1
    n = sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).to_mesh().polygons)
    ob.evaluated_get(dg).to_mesh_clear()
    md.ratio = min(1, target / max(n, 1))
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    return K.set_mat(ob, 0)


def _lighten(obs, over=200, keep=.55):
    """Collapse the needlessly fine flat parts of cushions and pouches."""
    import bpy
    todo = [x for x in obs if K.tris(x) > over]
    for x in todo:
        md = x.modifiers.new("d", "DECIMATE")
        md.ratio = keep
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    for x in todo:
        me = bpy.data.meshes.new_from_object(x.evaluated_get(dg))
        x.modifiers.clear()
        old, x.data = x.data, me
        bpy.data.meshes.remove(old)


def hand(m, side=1, curl=(25, 40, 25), thumb=30, mat=CUSHION, spread=0):
    """Gloved hand. m maps local space (wrist at 0, fingers +X, back of the hand +Z) to the figure. side: 1 left, -1 right (thumb towards -Y * side)."""
    o = [K.superbox((.052, 0, 0), (.108, .088, .038), 3.2, mat, seg=16), K.cyl((-.022, 0, 0), (.012, 0, 0), .034, .031, 14, .006, mat)]
    for i in range(4):
        y, ln, r = (i - 1.5) * .0215 * (1 + spread), (.92, 1, .95, .78)[i if side > 0 else i] * .044, .0108 - .0006 * abs(i - 1)
        y *= -side
        p, a, pts = V((.098 - .004 * abs(i - 1), y, .003)), 0, []
        pts.append(p.copy())
        for c, k in zip(curl, (1.0, .66, .52)):
            a += math.radians(c)
            p = p + V((math.cos(a), 0, -math.sin(a))) * ln * k
            pts.append(p.copy())
        o.append(K.pipe([pts[0] - V((.02, 0, 0)), *pts], r, 7, mat))
        o.append(K.ellipsoid(pts[-1], (r, r, r), 8, mat))
    t = math.radians(thumb)
    a, b = V((.020, -side * .036, -.006)), V((.058, -side * (.036 + .028 * math.cos(t)), -.012 - .034 * math.sin(t)))
    c = b + V((.030, side * .004, -.012 * math.sin(t)))
    o += [K.pipe([a, b, c], .0125, 7, mat), K.ellipsoid(c, (.0125,) * 3, 8, mat)]
    for x in o:
        K.transform(x, m)
    return o


def boot(m):
    """Combat boot: ankle joint at 0, toes +X, sole .107 below."""
    rows = [(-.082, .030, .030), (-.070, .043, .062), (-.02, .046, .088), (.045, .047, .080), (.095, .050, .058), (.145, .048, .050), (.180, .036, .040), (.196, .018, .026)]
    z0, loops = -.088, []
    for x, hw, h in rows:
        loops.append([(x, y, z0 + z) for y, z in K.section(hw, h * .66, h * .32, h * .34, 2.4, 4, 18)])
    o = [K.loft(loops, SEAL)]
    o += [K.loft([[(-.018 + sx + math.cos(q) * r * 1.12, math.sin(q) * r * .92, z) for q in np.linspace(0, math.tau, 18, endpoint=False)] for z, r, sx in ((-.055, .056, .010), (-.02, .052, .004), (.05, .050, 0), (.115, .056, -.002), (.128, .054, -.002))], SEAL)]
    prof = [(-.088, -.026), (-.060, -.042), (.0, -.041), (.05, -.047), (.12, -.053), (.175, -.043), (.202, -.016), (.202, .014), (.175, .040), (.12, .050), (.05, .044), (0, .040), (-.060, .042), (-.088, .026)]
    o += [K.prism(prof, "xy", -.107, -.083, RUBBER)]
    o += [K.box((.052 - i * .016, 0, -.046 + i * .017), (.007, .060 - i * .003, .006), .002, CUSHION, Matrix.Rotation(math.radians(-35), 3, "Y")) for i in range(5)]
    return [K.transform(x, m) for x in o]


def rifle(m):
    """Carbine, .84 m long. Local space: +X towards the muzzle, +Z up, origin at the top of the pistol grip."""
    D = DARK
    o = [K.box((.030, 0, .045), (.205, .030, .046), .005, D), K.box((.005, 0, .018), (.150, .026, .030), .005, D),
         K.box((-.012, 0, -.045), (.034, .027, .100), .010, SEAL, Matrix.Rotation(math.radians(18), 3, "Y")),
         K.sweep([(-.011, -.030), (.011, -.030), (.011, .030), (-.011, .030)], [(.082, 0, .015), (.090, 0, -.060), (.106, 0, -.135)], D, (1, 0, 0)),
         K.cyl((.13, 0, .048), (.40, 0, .048), .024, .023, 12, .004, D), K.cyl((.38, 0, .048), (.54, 0, .048), .0085, seg=10, mat=D), K.cyl((.535, 0, .048), (.575, 0, .048), .0125, seg=10, bev=.002, mat=D),
         K.cyl((-.075, 0, .045), (-.225, 0, .045), .0145, seg=12, mat=D),
         K.prism([(-.130, .066), (-.262, .066), (-.262, -.052), (-.242, -.052), (-.205, .012), (-.130, .022)], "xz", -.017, .017, SEAL),
         K.box((.135, 0, .076), (.41, .021, .010), .002, D), K.box((.385, 0, .090), (.012, .010, .034), .002, D),
         K.box((.045, 0, .088), (.070, .034, .018), .004, D), K.cyl((.000, 0, .113), (.092, 0, .113), .021, .024, 14, .003, D), K.cyl((.0915, 0, .113), (.093, 0, .113), .019, seg=14, bev=0, mat=SCREEN),
         K.pipe([(.052, 0, .004), (.045, 0, -.020), (.008, 0, -.024)], .0035, 6, D), K.box((.27, 0, .006), (.022, .024, .060), .008, SEAL), K.box((.34, .030, .058), (.07, .022, .028), .005, D)]
    return [K.transform(x, m) for x in o]


def pack(m=None):
    """Assault pack .46 high, standing on its base: origin under its centre, the wearer's side is +X."""
    w = WEB
    o = [K.superbox((0, 0, .235), (.185, .315, .46), 5.5, w, seg=26), K.superbox((-.100, 0, .150), (.075, .245, .245), 5, w, seg=20), K.superbox((-.090, 0, .345), (.055, .230, .110), 5, w, seg=18)]
    for e in (1, -1):
        o += [K.superbox((0, e * .170, .130), (.115, .050, .200), 5, w, seg=16), K.strap([(.075, e * .070, .440), (.125, e * .075, .36), (.130, e * .085, .22), (.085, e * .100, .06)], .055, .012, CUSHION, (1, 0, 0)),
              K.strap([(.02, e * .160, .30), (-.075, e * .150, .285), (-.139, e * .08, .275)], .022, .003, CUSHION)]
    o += [K.pipe([(.05, -.04, .46), (.03, -.03, .490), (.03, .03, .490), (.05, .04, .46)], .008, 8, CUSHION)]
    o += [K.box((-.128 - .012 * (z < .3), 0, z), (.006, .20, .020), .002, CUSHION) for z in (.10, .15, .20)]
    return [K.transform(x, m) for x in o] if m else o


def _head(m, flight, kit):
    """Head with the skull base joint at 0; the eyes are .115 above and .085 ahead."""
    o = [K.ellipsoid((.008, 0, .125), (.099, .077, .112), 28), K.superbox((.030, 0, .055), (.120, .108, .110), 2.6, seg=18), K.ellipsoid((.080, 0, .018), (.028, .030, .022), 14),
         K.sweep([(-.013, -.010), (.013, -.010), (.006, .013), (-.006, .013)], [(.098, 0, .132), (.110, 0, .105), (.121, 0, .078), (.100, 0, .066)], 0, (1, 0, 0), scale=[.55, .75, 1, .8]),
         K.ellipsoid((.086, 0, .137), (.018, .052, .012), 14)]
    o += [K.superbox((-.004, e * .078, .098), (.034, .016, .060), 2.4, seg=12) for e in (1, -1)]
    face = [_skin(o, .0055, 1300, 3)]
    g = []
    if flight:
        shell = K.superbox((-.004, 0, .150), (.265, .232, .235), 2.35, 0, seg=36)
        cut = K.box((.150, 0, .040), (.21, .19, .215), .05, SEAL, seg=3)
        g += [K.set_mat(K.boolean(shell, cut), DARK)]
        g += [K.superbox((.062, 0, .172), (.170, .238, .110), 2.5, SCREEN, seg=26), K.superbox((-.010, .112, .085), (.095, .040, .110), 3.5, SEAL, seg=18), K.superbox((-.010, -.112, .085), (.095, .040, .110), 3.5, SEAL, seg=18),
              K.pipe([(.03, .124, .055), (.11, .095, .022), (.142, .03, .040)], .0045, 7, SEAL), K.superbox((.143, .012, .042), (.018, .034, .022), 3, SEAL, seg=12), K.box((.118, 0, .235), (.045, .060, .035), .008, SEAL)]
    elif kit:
        n = 32
        shell = K.superbox((-.004, 0, .148), (.268, .218, .222), 2.25, WEB, seg=n)
        cut = K.sweep([(-.2, -.2), (.2, -.2), (.2, 0), (-.2, 0)], [(-.25, 0, .100), (-.03, 0, .100), (.02, 0, .135), (.25, 0, .152)], WEB)
        g += [K.boolean(shell, cut)]
        g += [K.box((.122, 0, .196), (.018, .044, .040), .005, DARK, Matrix.Rotation(math.radians(-22), 3, "Y"))]
        for e in (1, -1):                    # ear defenders, side rails, goggles strap, chin strap
            g += [K.superbox((-.002, e * .098, .090), (.074, .044, .100), 3.4, SEAL, seg=18), K.box((.0, e * .110, .150), (.110, .010, .022), .003, DARK, Matrix.Rotation(math.radians(-4), 3, "Y")),
                  K.strap([(-.035, e * .092, .100), (-.005, e * .082, .045), (.062, e * .050, .004), (.092, e * .012, -.006)], .017, .003, CUSHION, (0, e, .3)),
                  K.strap([(.045, e * .092, .100), (.040, e * .080, .060), (.056, e * .055, .010)], .015, .003, CUSHION, (0, e, .3))]
        g += [K.pipe([(.03, .115, .070), (.090, .085, .032), (.118, .035, .040)], .0035, 6, SEAL), K.superbox((.117, .025, .042), (.014, .026, .018), 3, SEAL, seg=12)]
        g += [K.superbox((.112, 0, .118), (.030, .150, .052), 3.2, SCREEN, seg=20)]          # eye protection
    return [K.transform(x, m) for x in face + g]


def _armour(m, seated, pilot):
    """Plate carrier, pouches and belt on the upright torso."""
    w = WEB
    g = [K.superbox((.134, 0, .345), (.070, .305, .345), 6, w, seg=26), K.superbox((-.136, 0, .345), (.062, .305, .360), 6, w, seg=26)]
    band = [(math.cos(q), math.sin(q)) for q in np.linspace(0, math.tau, 40, endpoint=False)]
    g.append(K.sweep([(-.006, -.065), (.006, -.065), (.006, .065), (-.006, .065)], [(-.002 + a * .140, b * .186, .270) for a, b in band], w, closed=True))
    for e in (1, -1):
        g.append(K.strap([(.135, e * .095, .500), (.085, e * .100, .575), (.0, e * .108, .605), (-.085, e * .100, .580), (-.135, e * .095, .515)], .062, .016, w))
    if not pilot:
        for i in (-1, 0, 1):
            g += [K.superbox((.187, i * .080, .262), (.044, .074, .150), 5.5, w, seg=16), K.box((.190, i * .080, .335), (.050, .060, .016), .004, CUSHION)]
        g += [K.superbox((.178, 0, .430), (.026, .200, .075), 5, w, seg=16), K.superbox((.040, .196, .290), (.095, .046, .165), 5, w, seg=16), K.pipe([(.05, .200, .36), (.03, .185, .50), (-.03, .165, .640)], .004, 6, SEAL),
              K.superbox((.030, -.196, .280), (.120, .050, .130), 4.5, w, seg=16)]
    else:
        g += [K.superbox((.180, .070, .270), (.040, .105, .130), 5, w, seg=16), K.superbox((.180, -.070, .270), (.040, .105, .130), 5, w, seg=16), K.superbox((.172, .085, .43), (.030, .07, .11), 5, w, seg=14)]
    g.append(K.sweep([(-.006, -.024), (.006, -.024), (.006, .024), (-.006, .024)], [(-.004 + a * .134, b * .182, .095) for a, b in band], CUSHION, closed=True))
    if not pilot:
        for y, z, s in ((.176, .07, (.085, .050, .130)), (.115, .07, (.050, .080, .120))) if not seated else ((.182, .10, (.080, .046, .100)),):
            g.append(K.superbox((.02 if y > .15 else .118, y, z), s, 5, w, seg=16))
    return [K.transform(x, m) for x in g]


def _holster(a, b, m_side):
    """Pistol holster on the right thigh, along the bone a to b."""
    r = _basis(V(b) - V(a), (0, m_side, 0))
    m = _at(V(a).lerp(V(b), .42), r)
    o = [K.superbox((.0, 0, .098), (.190, .070, .036), 5, SEAL, seg=16), K.box((-.110, .018, .102), (.085, .036, .024), .008, DARK, Matrix.Rotation(math.radians(20), 3, "Z"))]
    o += [K.sweep([(-.011, -.002), (.011, -.002), (.011, .002), (-.011, .002)], [(x, math.cos(q) * .093, math.sin(q) * .093) for q in np.linspace(0, math.tau, 24, endpoint=False)], CUSHION, (1, 0, 0), closed=True) for x in (-.045, .05)]
    return [K.transform(x, m) for x in o]


def _kneepad(knee, fwd, down):
    m = _at(knee, _basis(fwd, -V(down)))
    o = [K.superbox((.052, 0, 0), (.052, .125, .180), 3.6, SEAL, seg=20), K.superbox((.070, 0, .005), (.030, .090, .110), 3.2, DARK, seg=16)]
    return [K.transform(x, m) for x in o]


def figure(pose="stand", kit=True, z=0):
    """One soldier in the given pose. kit=False leaves only the clothed body, boots and gloves."""
    if pose not in POSES:
        raise ValueError(f"pose must be one of {POSES}")
    low = pose == "sit_pilot_low"               # flat floor and pedals close to seat height, as in the Little Bird
    pose = "sit_pilot" if low else pose
    seated, pilot = pose != "stand", pose == "sit_pilot"
    lean = {"stand": 2, "sit": -5, "sit_pilot": -13, "sit_bench": -8}[pose]        # degrees, forward positive
    H = V((0, 0, .107 + SHIN + THIGH - .010)) if not seated else V((0, 0, 0))
    B = Matrix.Translation(H) @ Matrix.Rotation(math.radians(lean), 4, "Y")
    neck, nod = B @ V((-.012, 0, .612 if low else .632 if pilot else .650)), {"stand": 6, "sit": 4, "sit_pilot": 3, "sit_bench": 10}[pose]
    HM = _at(neck, (Matrix.Rotation(math.radians(nod), 3, "Y") @ Matrix.Rotation(math.radians({"stand": 10, "sit_bench": -14}.get(pose, 0)), 3, "Z")))
    sh = {s: B @ V((SHOULDER[0], s * SHOULDER[1], SHOULDER[2])) for s in (1, -1)}
    hip = {s: B @ V((0, s * HIP, 0)) for s in (1, -1)}

    # ---- legs
    legs, feet = {}, {}
    if pose == "stand":
        ankle = {1: V((.075, .150, .107)), -1: V((-.095, -.140, .107))}
        toes = {1: 10, -1: -24}
        for s in (1, -1):
            kn, an = _ik(hip[s], ankle[s], THIGH, SHIN, (1, s * .25, 0))
            legs[s], feet[s] = (kn, an), Matrix.Rotation(math.radians(toes[s]), 3, "Z")
    else:
        for s in (1, -1):
            wide = {"sit": .185, "sit_pilot": .140, "sit_bench": .165}[pose]
            kn = V((math.sqrt(THIGH ** 2 - (wide - HIP) ** 2 - .012 ** 2), s * wide, .012 if pose == "sit" else {"sit_pilot": .055, "sit_bench": .0}[pose]))
            kn = hip[s] + (kn - hip[s]).normalized() * THIGH
            if pose == "sit":
                an = V((kn.x + (.02 if s > 0 else -.05), s * .175, FLOOR + .107))
            elif pose == "sit_pilot":
                an = V((.49, s * .092, -.425))
            else:
                an = V((kn.x + (.03 if s > 0 else -.025), s * .150, RAIL + .107))
            kn, an = _ik(hip[s], an, THIGH, SHIN, (.3, s * .10, 1))
            if low:
                kn, an = _ik(hip[s], V((.590, s * .085, -.165)) / LOW, THIGH, SHIN, (.2, s * .25, 1))
            legs[s] = (kn, an)
            feet[s] = Matrix.Rotation(math.radians(s * 7), 3, "Z") @ Matrix.Rotation(math.radians(-38 if pose == "sit_pilot" else 0), 3, "Y")

    # ---- rifle and hands: (wrist, finger direction, back of the hand), elbow pole
    gun = None
    if pose == "stand":
        R = _basis((.42, .74, -.56), (.28, .30, .90))
        gun = _at(B @ V((.205, -.105, .235)), R)
    elif pose == "sit":
        R = _basis((.10, .02, -1), (1, .12, .1))
        gun = _at(V((.345, -.010, .170)), R)
    elif pose == "sit_bench":
        R = _basis((.36, .90, -.20), (-.1, .2, .97))
        gun = _at(V((.235, -.165, .165)), R)
    grip = {}
    if gun and kit:
        g3 = gun.to_3x3()
        gx, gy, gz = g3 @ V((1, 0, 0)), g3 @ V((0, 1, 0)), g3 @ V((0, 0, 1))
        # right hand round the pistol grip: palm on the weapon's right side, fingers forward and wrapping to the left
        grip[-1] = (gun @ V((-.093, -.036, -.030)), gx * .96 + gy * .22 - gz * .10, -gy + gx * .15, (36, 78, 60), 40, (-.25, -1, -.35))
        if pose == "sit":                   # left hand round the stock
            grip[1] = (gun @ V((-.150, .062, -.045)), gz * .80 - gy * .58 + gx * .12, gy * .80 + gz * .58, (45, 70, 50), 40, (-.25, 1, -.45))
        else:                               # left hand under the handguard, fingers up the far side
            grip[1] = (gun @ V((.215, .070, .012)), gx * .55 - gy * .80 + gz * .10, -gz + gy * -.25, (30, 62, 45), 35, (-.1, .6, -1))
    elif pilot:
        grip[-1] = (V((.268, -.052, .172)), V((.55, .55, -.10)), V((.55, -.80, .25)), (45, 70, 50), 40, (-.3, -1, -.5))
        grip[1] = (V((.130, .262, .020)), V((.86, -.22, -.42)), V((.30, .35, .90)), (55, 75, 50), 45, (-.6, .8, -.2))
    else:
        for s in (1, -1):
            grip[s] = (V((.30, s * .16, .115)), V((1, -s * .1, -.22)), V((.2, 0, 1)), (12, 18, 12), 15, (-.3, s, -.2)) if seated else (sh[s] + V((.06, s * .075, -.545)), V((.12, 0, -1)), V((0, s, 0)), (14, 20, 14), 15, (-1, s * .35, 0))

    arms = {}
    for s in (1, -1):
        w, fd, back, curl, th, pole = grip[s]
        el, wr = _ik(sh[s], w, UPPER_ARM, FOREARM, pole)
        arms[s] = (el, wr, _at(wr, _basis(fd, back)), curl, th)

    # ---- clothed body, melted into one skin
    p = [K.transform(_stack([(-.085, .000, .120, .085, .095, 2.2), (-.03, .0, .166, .108, .122, 2.3), (.05, -.002, .172, .116, .124, 2.4), (.15, .002, .158, .112, .106, 2.4), (.24, .004, .157, .112, .104, 2.4),
                                 (.36, .006, .170, .124, .116, 2.5), (.46, .000, .176, .112, .118, 2.5), (.535, -.006, .148, .080, .098, 2.3), (.585, -.010, .085, .062, .068, 2.1), (.61, -.010, .060, .055, .056, 2)]), B)]
    p += _limb([B @ V((-.018, 0, .56)), B @ V((-.010, 0, .640)), neck + V((.004, 0, .035))], (.064, .058, .056), n=8)
    for s in (1, -1):
        kn, an = legs[s]
        el, wr, *_ = arms[s]
        p += _limb([B @ V((-.012, s * .055, .555)), sh[s] + V((0, 0, .010))], (.055, .066), n=6)
        p += _limb([sh[s], el], (.070, .066, .060, .053), n=10) + _limb([el, wr], (.053, .056, .049, .040), n=10)
        p += _limb([hip[s] + (V((0, 0, 0)) if not seated else V((.0, 0, -.004))), kn], (.092, .094, .083, .070), n=12)
        if seated:                           # buttocks pressed on the seat
            p += [K.superbox((-.020, s * .085, -.030), (.215, .165, .128), 2.8, seg=20)]
        shin = (an - kn)
        calf = kn + shin * .32 - feet[s] @ V((.010, 0, 0))
        p += _limb([kn, calf, kn + shin * .80], (.069, .073, .066, .060), n=10)
        p += [K.lathe([(.040, 0), (.064, .004), (.069, .030), (.060, .052), (.040, .056)], kn + shin * .80, -shin, 18)]
    o = [_skin(p)]
    for s in (1, -1):
        kn, an = legs[s]
        *_, hm, curl, th = arms[s]
        o += boot(_at(an, feet[s])) + hand(hm, s, curl, th)
    o += _head(HM, pilot, kit)

    # ---- equipment
    if kit:
        o += _armour(B, seated, pilot)
        if gun:
            o += rifle(gun)
        for s in (1, -1):
            if not pilot:
                kn, an = legs[s]
                f = (kn - hip[s]).normalized() * (.62 if seated else 0) + (feet[s] @ V((1, 0, 0))) * (.5 if seated else 1) + V((0, 0, .45 if seated else 0))
                o += _kneepad(kn, f, (an - kn).normalized() + (V((-.4, 0, 0)) if seated else V((0, 0, 0))))
        if not pilot:
            o += _holster(hip[-1], legs[-1][0], -1)
        if pose == "stand":
            o += pack(B @ Matrix.Translation((-.262, 0, .135)))
    _lighten(o[1:])
    if low:
        for x in o:
            K.transform(x, Matrix.Scale(LOW, 4))
    if z:
        for x in o:
            K.transform(x, Matrix.Translation((0, 0, z)))
    return o


def envelope(pose="stand", kit=True):
    """(size x, size y, size z, centre) of the figure, measured."""
    o = figure(pose, kit)
    lo, hi = np.full(3, 9.), np.full(3, -9.)
    for x in o:
        c = np.array([v.co for v in x.data.vertices])
        lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0))
        K.delete(x)
    s = hi - lo
    return float(s[0]), float(s[1]), float(s[2]), tuple(float(q) for q in (lo + hi) / 2)
