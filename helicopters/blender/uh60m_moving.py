"""UH-60M moving parts. Every piece is modelled in place, in aircraft space, at the bind pose."""
import math

import numpy as np
from mathutils import Matrix, Vector

from common import kit as k
from uh60m_airframe import BARE, DARK, GREEN, SEAL, body_loft


def basis(d, up):
    """Matrix mapping local (x along d, z along up) to aircraft space."""
    x, z = Vector(d).normalized(), Vector(up).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


def blade_dir(ac, i):
    b = ac.bones[f"main_blade_{i}_pitch"]
    return Vector(b["dofs"][0]["axis"])


def main_hub(ac):
    h, ax = Vector(ac.head("main_rotor_hub")), Vector(ac.axis("main_rotor_hub"))
    at = lambda z: h + ax * z
    o = [k.cyl(at(-1.10), at(-.08), .105, .115, 40, .004, DARK), k.lathe([(.12, -.16), (.20, -.12), (.235, -.075), (.235, .075), (.17, .11), (.13, .14), (0, .14)], h, ax, 48)]
    for i in range(1, 5):
        m = Matrix.Translation(h) @ basis(blade_dir(ac, i), ax)
        # Arm: two plates around the elastomeric bearing
        for z in (.085, -.085):
            o.append(k.transform(k.box((.27, 0, z), (.32, .235, .035), .012), m))
        o.append(k.transform(k.box((.17, 0, 0), (.10, .21, .15), .02), m))
        o.append(k.transform(k.box((.285, -.175, .01), (.065, .15, .115), .014), m))    # lag damper lug
        for y in (.095, -.095):
            o.append(k.transform(k.cyl((.385, y, -.115), (.385, y, .115), .016, seg=12, mat=BARE), m))
        # Lag damper: stays with the hub because the real one does not turn with blade pitch
        o += [k.transform(q, m) for q in (k.cyl((.68, -.075, .010), (.46, -.155, .010), .040, seg=20, mat=DARK, bev=.01), k.cyl((.48, -.148, .010), (.285, -.215, .010), .020, seg=14, mat=BARE))]
    # Bifilar vibration absorber: four-armed plate with tuned weights
    o.append(k.lathe([(.16, 0), (.16, .025), (.06, .035), (0, .035)], at(.15), ax, 40, DARK))
    for i in range(4):
        a = Matrix.Rotation(math.radians(45 + 90 * i), 4, "Z")
        m = Matrix.Translation(at(.165)) @ basis(blade_dir(ac, 1), ax) @ a
        o.append(k.transform(k.loft([[(x, y * w, z) for x, w in ((.10, .085), (.30, .045), (.40, .075), (.44, .05)) for y in (1,)] + [(x, -w, z) for x, w in ((.44, .05), (.40, .075), (.30, .045), (.10, .085))] for z in (-.011, .011)]), m))
        o.append(k.transform(k.box((.39, 0, 0), (.085, .17, .07), .02, BARE), m))
    o.append(k.lathe([(0, 0), (.075, 0), (.075, .05), (.055, .07), (0, .075)], at(.18), ax, 32, DARK))
    return o


def main_blade(ac, i):
    """Spindle, pitch horn and wide-chord blade with swept, drooped tip. Local x runs out along the span."""
    h, ax = Vector(ac.head("main_rotor_hub")), Vector(ac.axis("main_rotor_hub"))
    m = Matrix.Translation(h) @ basis(blade_dir(ac, i), ax)       # local +y points toward the leading edge (rotation direction)
    R, c = ac.dim("main_rotor_diameter") / 2, ac.dim("main_rotor_chord")
    sweep, twist = math.radians(ac.dim("main_rotor_tip_sweep")), ac.dim("main_rotor_twist")
    root, tip_start = 1.30, .925 * R
    tip_len = R - tip_start
    f = k.airfoil(1, .095, .012, 22)
    loops = []
    rs = np.concatenate([[root, root + .02], np.linspace(1.45, tip_start, 40), np.linspace(tip_start, R, 10)[1:]])
    for r in rs:
        t = max(0, r - tip_start) / tip_len
        ch = c * (1 - .34 * t ** 1.3) * (.80 if r == root else 1)
        le = .25 * c - math.tan(sweep) * t * tip_len * (1 if t else 0)
        dz = -.10 * t ** 2 * 1.0                         # UH-60M anhedral tip
        a = math.radians(twist * (r / R - .75))
        thick = 1 - .35 * t
        lp = []
        for x, z in f:
            y0, z0 = le + x * ch, z * ch * thick * (.7 if r == root else 1)
            yq = y0 - .0
            lp.append((r, yq * math.cos(a) - z0 * math.sin(a), yq * math.sin(a) + z0 * math.cos(a) + dz))
        loops.append(lp)
    last = loops[-1]
    cy, cz = np.mean([p[1] for p in last]), np.mean([p[2] for p in last])
    loops.append([(R + .0, cy + (p[1] - cy) * .93, cz + (p[2] - cz) * .55) for p in last])
    loops[-2] = [(R - .012, p[1], p[2]) for p in last]
    o = [k.loft(loops)]
    e = ac.dim("main_rotor_hinge_offset")
    a0 = math.radians(twist * (1.2 / R - .75))
    rot = Matrix.Rotation(a0, 4, "X")
    # Cuff joining the round spindle to the blade root
    o.append(k.loft([[(x, y * w, z * t) for y, z in k.section(1, 1, 1, 0, n, n, 40)] for x, w, t, n in ((e + .06, .075, .075, 2), (.62, .080, .078, 2), (.74, .095, .070, 2.6), (.95, .125, .048, 3.4), (1.22, .150, .036, 4), (1.42, .145, .030, 4))], DARK))
    k.transform(o[-1], rot)
    o += [k.lathe([(0, -.05), (.07, -.05), (.085, -.02), (.085, .05), (.075, .09), (0, .09)], (e, 0, 0), (1, 0, 0), 32, SEAL)]
    for x in (1.10, 1.30):
        for y in (.055, -.055):
            o.append(k.transform(k.cyl((x, y, -.062), (x, y, .062), .018, seg=12, mat=BARE), rot))
    # Pitch horn to the leading edge
    o += [k.loft([[(e + .10, .04, z), (e + .24, .05, z), (e + .02, .235, z), (e - .06, .225, z)] for z in (-.035, .025)], DARK),
          k.cyl((e - .02, .215, -.06), (e - .02, .215, .03), .024, seg=14, mat=BARE)]
    # Trim tab and leading edge abrasion strip seam
    tw = math.radians(twist * (.70 - .75))
    o.append(k.transform(k.box((.70 * R, -.75 * c - .018, 0), (.55, .05, .004), .001, DARK), Matrix.Rotation(tw, 4, "X")))
    for ob in o:
        k.transform(ob, m)
    return o


def swash_fixed(ac):
    c, ax = Vector(ac.head("swashplate_fixed")), Vector(ac.axis("swashplate_fixed", 2))
    o = [k.lathe([(.13, -.05), (.25, -.05), (.27, -.035), (.27, -.005), (.13, -.005)], c, ax, 48)]
    u = Vector((1, 0, 0))
    for a in (90, 210, 330):   # servo links down to the bridge
        d = Matrix.Rotation(math.radians(a), 3, ax) @ u
        o += [k.cyl(c + d * .255 - ax * .03, c + d * .255 - ax * .34, .018, seg=14), k.box(c + d * .27 - ax * .03, (.06, .06, .05), .012, DARK)]
    return o


def swash_rotating(ac):
    c, ax = Vector(ac.head("swashplate_rotating")), Vector(ac.axis("swashplate_rotating"))
    o = [k.lathe([(.12, 0), (.28, 0), (.30, .015), (.30, .04), (.22, .06), (.12, .065)], c, ax, 48)]
    for i in range(1, 5):
        p = Vector(ac.head(f"main_pitch_link_{i}"))
        d = (p - c).normalized()
        o.append(k.transform(k.box((.30, 0, .03), (.13, .07, .05), .014), Matrix.Translation(c) @ basis(d, ax)))
    for a in (45, 225):        # scissors to the hub
        d = Matrix.Rotation(math.radians(a), 3, ax) @ Vector((1, 0, 0))
        o += [k.pipe([c + d * .20 + ax * .05, c + d * .30 + ax * .22, c + d * .13 + ax * .40], .016, 10, DARK)]
    return o


def pitch_link(ac, i):
    p = Vector(ac.head(f"main_pitch_link_{i}"))
    d = Vector(ac.bones[f"main_pitch_link_{i}"]["aim_point"]) - p
    return [k.cyl(p + d * .02, p + d * .98, .015, seg=14), k.cyl(p + d * .28, p + d * .72, .021, seg=14), k.ellipsoid(p + d * .02, (.028, .028, .028), 14, DARK), k.ellipsoid(p + d * .99, (.028, .028, .028), 14, DARK)]


def tail_hub(ac):
    c, a = Vector(ac.head("tail_rotor_hub")), Vector(ac.axis("tail_rotor_hub"))
    o = [k.cyl(c - a * .30, c + a * .02, .055, seg=28, mat=BARE), k.lathe([(0, -.03), (.13, -.03), (.145, -.015), (.145, .04), (.10, .06), (.06, .09), (0, .095)], c, a, 40)]
    for i in range(1, 5):       # pitch beam and links
        d = Vector(ac.axis(f"tail_blade_{i}"))
        m = Matrix.Translation(c) @ basis(d, a)
        o += [k.transform(k.box((.17, 0, .0), (.16, .16, .05), .014), m), k.transform(k.box((.11, .0, .125), (.20, .05, .022), .008, DARK), m), k.transform(k.cyl((.20, .02, .12), (.27, .10, .02), .009, seg=10, mat=BARE), m)]
    o.append(k.cyl(c + a * .09, c + a * .15, .06, seg=28, mat=DARK))
    return o


def tail_blade(ac, i):
    c, a = Vector(ac.head("tail_rotor_hub")), Vector(ac.axis("tail_rotor_hub"))
    m = Matrix.Translation(c) @ basis(Vector(ac.axis(f"tail_blade_{i}")), a)
    R, ch, tw = ac.dim("tail_rotor_diameter") / 2, ac.dim("tail_rotor_chord"), ac.dim("main_rotor_twist")
    f, loops = k.airfoil(1, .095, .01, 16), []
    for r in np.concatenate([[.40, .42], np.linspace(.50, R - .10, 18), [R - .05, R - .02, R]]):
        t = max(0, r - (R - .10)) / .10
        cc = ch * (1 - .25 * t) * (.85 if r < .41 else 1)
        an = math.radians(tw * (r / R - .75))
        loops.append([(r, (.25 * ch - .3 * t * ch * .4 + x * cc) * math.cos(an) - z * cc * math.sin(an), (.25 * ch - .3 * t * ch * .4 + x * cc) * math.sin(an) + z * cc * math.cos(an)) for x, z in f])
    o = [k.loft(loops), k.loft([[(x, y * w, z * t) for y, z in k.section(1, 1, 1, 0, n, n, 28)] for x, w, t, n in ((.20, .060, .026, 4), (.32, .075, .028, 4), (.44, .095, .024, 3.4), (.56, .085, .014, 3))], DARK)]
    # White/red tip band is a decal; add the counterweight arms here
    o.append(k.pipe([(.30, .06, .02), (.29, .10, .03)], .010, 8, BARE))
    for ob in o:
        k.transform(ob, m)
    return o


def stabilator(ac):
    p, half = Vector(ac.head("stabilator")), ac.dim("stabilator_span") / 2
    cr, ct = ac.dim("stabilator_root_chord"), ac.dim("stabilator_tip_chord")
    f, loops = k.airfoil(1, .14, n=22), []
    ys = np.concatenate([[-half, -half + .012, -half + .04], np.linspace(-half + .10, half - .10, 25), [half - .04, half - .012, half]])
    for y in ys:
        c = cr + (ct - cr) * abs(y) / half
        edge = half - abs(y)
        t = 1 if edge > .035 else (.35 if edge < .005 else .75)
        loops.append([(p.x + .25 * c + x * c, y, p.z + z * c * t) for x, z in f])
    o = [k.loft(loops)]
    for s in (1, -1):
        l = ac.lights["formation_3" if s < 0 else "formation_4"]
        o += [k.box(l["pos"], (.32, .045, .008), .003, GREEN), k.box((p.x + .02, s * .25, p.z), (.30, .035, .20), .012)]
    return o


def gear_main(ac, s):
    side = "l" if s > 0 else "r"
    p, w = Vector(ac.head(f"gear_main_{side}")), Vector(ac.head(f"wheel_main_{side}"))
    axle_in = Vector((w.x, s * 1.245, w.z + .03))
    beam = k.loft([[Vector((x, y0 + yy, z0 + zz)) for yy, zz in k.section(hw, h, h, 0, 3, 3, 32)] for x, y0, z0, hw, h in
                   ((p.x + .05, p.y, p.z, .09, .075), (p.x - .25, s * 1.03, .575, .080, .070), (p.x - .60, s * 1.14, .47, .068, .062), (w.x, s * 1.235, w.z + .045, .058, .068), (w.x - .06, s * 1.24, w.z + .04, .045, .055))])
    o = [beam, k.cyl(p + Vector((0, -.12 * s, 0)), p + Vector((0, .12 * s, 0)), .060, seg=24, mat=DARK),
         k.cyl((w.x, s * 1.19, w.z), (w.x, s * 1.40, w.z), .038, seg=20, mat=BARE),
         k.cyl((1.255, s * 1.283, w.z + .06), (1.237, s * 1.284, 1.10), .040, seg=24, mat=BARE),                 # chrome piston
         k.box((1.255, s * 1.275, w.z + .06), (.11, .11, .13), .02, 0),
         k.lathe([(.075, 0), (.135, 0), (.14, .01), (.14, .045), (.075, .05)], (w.x, s * 1.222, w.z), (0, s, 0), 36, DARK),   # brake
         k.pipe([(p.x - .15, s * 1.02, .66), (p.x - .5, s * 1.14, .56), (w.x + .05, s * 1.215, w.z + .14), (w.x + .02, s * 1.225, w.z + .08)], .009, 8, SEAL)]
    # Torque link
    o.append(k.pipe([(1.30, s * 1.283, .48), (1.375, s * 1.283, .66), (1.285, s * 1.283, .86)], .014, 8, DARK))
    return o


def tyre(c, r, width, s=1, rim=.52, tread=4):
    """Tyre with circumferential grooves plus a dished rim. Axis is Y."""
    hw = width / 2
    prof = [(rim * r, -hw * .80), (rim * r + .012, -hw * .90)]
    for a in np.linspace(-78, -28, 7):
        prof.append((r - hw * .62 + hw * .62 * math.cos(math.radians(a)), hw * math.sin(math.radians(a)) / math.sin(math.radians(78))))
    gw = .010
    for g in np.linspace(-hw * .42, hw * .42, tread):
        prof += [(r, g - gw), (r - .011, g - gw * .6), (r - .011, g + gw * .6), (r, g + gw)]
    prof += [(rr, -h) for rr, h in reversed(prof[2:9])] + [(rim * r + .012, hw * .90), (rim * r, hw * .80)]
    t = k.lathe(prof + [], c, (0, 1, 0), 64, 0)
    q = rim * r
    wheel = k.lathe([(0, -hw * .55), (q * .92, -hw * .55), (q, -hw * .86), (q + .008, -hw * .92), (q + .008, -hw * .84), (q + .002, -hw * .7), (q + .002, hw * .7), (q + .008, hw * .84), (q + .008, hw * .92), (q, hw * .86), (q * .88, hw * .45), (q * .45, hw * .30), (q * .40, hw * .62), (q * .2, hw * .70), (0, hw * .70)],
                    c, (0, s, 0), 48, DARK)
    o = [t, wheel]
    for i in range(8):
        a = math.tau * i / 8
        p = Vector(c) + Vector((math.cos(a) * q * .66, s * hw * .36, math.sin(a) * q * .66))
        o.append(k.cyl(p, p + Vector((0, s * .022, 0)), .011, seg=8, mat=BARE, bev=.002))
    return o


def gear_tail(ac):
    p, sw = Vector(ac.head("gear_tail")), Vector(ac.head("gear_tail_swivel"))
    return [k.pipe([p, p.lerp(sw, .6), sw + Vector((0, 0, .02))], .045, 18, 0), k.cyl(p + Vector((0, -.13, 0)), p + Vector((0, .13, 0)), .045, seg=20, mat=DARK), k.cyl(sw + Vector((0, 0, -.06)), sw + Vector((0, 0, .11)), .052, seg=24),
            k.cyl(sw + Vector((-.02, 0, .08)), sw + Vector((-.10, 0, .34)), .034, seg=20, mat=BARE)]


def gear_tail_fork(ac):
    sw, w = Vector(ac.head("gear_tail_swivel")), Vector(ac.head("wheel_tail"))
    o = [k.cyl(sw + Vector((0, 0, -.12)), sw + Vector((0, 0, -.05)), .040, seg=20, mat=BARE), k.box(sw + Vector((-.02, 0, -.045 - .02)), (.12, .22, .05), .018)]
    for s in (1, -1):
        o.append(k.loft([[Vector((x, s * y0 + yy, z)) for x, yy, z in ((c.x + h, -.012, c.z), (c.x + h, .012, c.z), (c.x - h, .012, c.z), (c.x - h, -.012, c.z))]
                         for c, y0, h in ((sw + Vector((-.01, 0, -.05)), .098, .045), (w.lerp(sw, .5) + Vector((-.01, 0, -.02)), .098, .036), (w + Vector((0, 0, -.035)), .098, .030))]))
    o.append(k.cyl(w + Vector((0, -.12, 0)), w + Vector((0, .12, 0)), .020, seg=16, mat=BARE))
    return o


def blur_disc(center, axis, r0, r1, seg=96):
    """Flat annulus with UVs added later: u = radius, v = azimuth."""
    c, a = Vector(center), Vector(axis)
    u, w, _ = k._frame(a)
    ring = lambda r: [c + (u * math.cos(t) + w * math.sin(t)) * r for t in np.linspace(0, math.tau, seg, endpoint=False)]
    return [k.loft([ring(r0), ring((r0 + r1) / 2), ring(r1)], cap=False)]
