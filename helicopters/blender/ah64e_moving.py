"""AH-64E moving parts. Every piece is modelled in place, in aircraft space, at the bind pose."""
import math

import numpy as np
from mathutils import Matrix, Vector

from ah64e_airframe import _soft
from common import kit as k
from common.shapes import BARE, DARK, SEAL, basis


def hub_frame(ac, i):
    """Local x runs out along blade i, y toward its leading edge, z up the shaft."""
    h, ax = Vector(ac.head("main_rotor_hub")), Vector(ac.axis("main_rotor_hub"))
    return Matrix.Translation(h) @ basis(Vector(ac.axis(f"main_blade_{i}_pitch")), ax)


def main_hub(ac):
    h, ax = Vector(ac.head("main_rotor_hub")), Vector(ac.axis("main_rotor_hub"))
    o = [k.cyl(h - ax * .74, h - ax * .10, .125, .14, 40, .004, DARK), k.lathe([(.10, -.13), (.25, -.13), (.27, -.11), (.27, -.075), (.17, -.06), (.17, .06), (.27, .075), (.27, .11), (.25, .13), (.10, .13)], h, ax, 56),
         k.lathe([(.10, .13), (.16, .13), (.16, .22), (.13, .25), (.10, .25)], h, ax, 40, DARK)]
    for j in range(16):
        a = math.tau * j / 16
        p = h + Vector((.225 * math.cos(a), .225 * math.sin(a), .13))
        o.append(k.cyl(p, p + ax * .018, .011, seg=8, mat=BARE, bev=.002))
    for i in range(1, 5):
        m, q = hub_frame(ac, i), []
        for z in (.092, -.092):          # hub arms
            q.append(k.loft([[(x, y, z + dz) for x, y in ((.10, .20), (.34, .115), (.40, .06), (.40, -.06), (.34, -.115), (.10, -.20))] for dz in (-.022, .022)]))
        for y in (.075, -.075):
            q.append(k.cyl((.35, y, -.125), (.35, y, .125), .020, seg=14, mat=BARE))
        q += [k.box((.60, 0, z), (.56, .10, .006), .002, BARE) for z in (.016, .004, -.008, -.020)]       # strap pack
        for s in (1, -1):                # two elastomeric lead-lag dampers per blade
            q += [k.cyl((.44, s * .165, .012), (.78, s * .150, .012), .046, seg=22, mat=DARK, bev=.010), k.cyl((.30, s * .170, .012), (.46, s * .165, .012), .020, seg=14, mat=BARE), k.cyl((.76, s * .150, .012), (.88, s * .140, .012), .020, seg=14, mat=BARE),
                  k.box((.27, s * .165, .012), (.08, .06, .10), .012)]
        o += [k.transform(x, m) for x in q]
    return o


def main_blade(ac, i):
    """Pitch case, pitch horn and blade with a 20 degree swept tip."""
    m = hub_frame(ac, i)
    R, c, tw = ac.dim("main_rotor_diameter") / 2, ac.dim("main_rotor_chord"), ac.dim("main_rotor_twist")
    sweep, f, loops = math.tan(math.radians(ac.dim("main_rotor_tip_sweep"))), k.airfoil(1, .095, .010, 22), []
    root, full, tip = 1.28, 2.25, .915 * R
    for r in np.concatenate([[root, root + .02], np.linspace(1.4, full, 10), np.linspace(full + .12, tip, 32), np.linspace(tip, R, 9)[1:]]):
        g = np.clip((r - 1.34) / (full - 1.34), 0, 1)
        ch = c * (.60 + .40 * g * g * (3 - 2 * g)) * (.94 if r == root else 1)
        t = max(0, r - tip) / (R - tip)
        le = .25 * c - (c - ch) * .30 - sweep * t * (R - tip)
        a, th = math.radians(tw * (r / R - .75)), 1 - .35 * t
        loops.append([(r, (le + x * ch) * math.cos(a) - z * ch * th * math.sin(a), (le + x * ch) * math.sin(a) + z * ch * th * math.cos(a)) for x, z in f])
    last = loops[-1]
    cy, cz = np.mean([p[1] for p in last]), np.mean([p[2] for p in last])
    loops.append([(R, cy + (p[1] - cy) * .95, cz + (p[2] - cz) * .55) for p in last])
    loops[-2] = [(R - .012, p[1], p[2]) for p in last]
    o = [k.loft(loops)]
    rot = Matrix.Rotation(math.radians(tw * (1.2 / R - .75)), 4, "X")
    # Hollow-looking pitch case around the strap pack, then the lead-lag link and blade root fitting
    sec = lambda x, w, t, n: [(x, y * w, z * t) for y, z in k.section(1, 1, 1, 0, n, n, 36)]
    o += [k.loft([sec(.43, .078, .060, 4), sec(.52, .092, .066, 3.6), sec(.74, .095, .066, 3.6), sec(.84, .085, .060, 4)], DARK), k.cyl((.876, 0, -.105), (.876, 0, .105), .042, seg=24, mat=BARE),
          k.transform(k.loft([sec(.80, .080, .078, 5), sec(.95, .080, .076, 5), sec(1.12, .105, .058, 5), sec(1.42, .120, .034, 5)], DARK), rot)]
    for x in (1.16, 1.34):
        for y in (.060, -.060):
            o.append(k.transform(k.cyl((x, y, -.066), (x, y, .066), .019, seg=14, mat=BARE), rot))
    horn = m.inverted() @ Vector(ac.bones[f"main_pitch_link_{i}"]["aim_point"])
    o.append(k.loft([[(.62, .05, z), (.50, .05, z), (horn.x - .035, horn.y - .01, z - .01), (horn.x + .005, horn.y + .032, z - .01), (horn.x + .05, horn.y + .02, z - .01)] for z in (-.038, .022)], DARK))
    o.append(k.cyl(horn - Vector((0, 0, .02)), horn + Vector((0, 0, .075)), .021, seg=14, mat=BARE))
    o.append(k.transform(k.box((.70 * R, -.75 * c - .018, 0), (.50, .05, .004), .001, DARK), Matrix.Rotation(math.radians(tw * -.05), 4, "X")))
    return [k.transform(x, m) for x in o]


def swash_fixed(ac):
    c = Vector(ac.head("swashplate_fixed"))
    o = [k.lathe([(.145, -.05), (.24, -.05), (.265, -.035), (.265, -.004), (.145, -.004)], c, (0, 0, 1), 48)]
    for a in (60, 180, 300):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        o += [k.cyl(c + d * .25 - Vector((0, 0, .03)), c + d * .24 - Vector((0, 0, .40)), .020, seg=14), k.box(c + d * .262 - Vector((0, 0, .028)), (.06, .06, .05), .012, DARK)]
    return o


def swash_rotating(ac):
    c = Vector(ac.head("swashplate_rotating"))
    o = [k.lathe([(.145, 0), (.27, 0), (.29, .014), (.29, .038), (.22, .055), (.145, .060)], c, (0, 0, 1), 48)]
    for i in range(1, 5):
        d = (Vector(ac.head(f"main_pitch_link_{i}")) - c).normalized()
        o.append(k.transform(k.box((.31, 0, .012), (.12, .065, .045), .013), Matrix.Translation(c) @ basis(d, (0, 0, 1))))
    for a in (100, 280):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        up = Vector((0, 0, 1))
        o.append(k.pipe([c + d * .20 + up * .045, c + d * .27 + up * .11, c + d * .15 + up * .19], .015, 10, DARK))
    return o


def pitch_link(ac, i):
    p = Vector(ac.head(f"main_pitch_link_{i}"))
    d = Vector(ac.bones[f"main_pitch_link_{i}"]["aim_point"]) - p
    return [k.cyl(p + d * .02, p + d * .98, .014, seg=14), k.cyl(p + d * .30, p + d * .70, .020, seg=14), k.ellipsoid(p + d * .02, (.027, .027, .027), 14, DARK), k.ellipsoid(p + d * .99, (.027, .027, .027), 14, DARK)]


# ---------------------------------------------------------------- tail rotor: two teetering pairs 55 degrees apart
def tail_hub(ac):
    c, b, a = Vector(ac.head("tail_rotor_hub")), Vector(ac.head("tail_teeter_b")), Vector(ac.axis("tail_rotor_hub"))
    out = -a       # outboard
    o = [k.cyl(c - out * .24, b + out * .07, .042, seg=28, mat=BARE), k.lathe([(0, -.10), (.085, -.10), (.095, -.08), (.095, -.055), (.05, -.045), (0, -.045)], c, out, 32), k.lathe([(0, .055), (.07, .055), (.07, .085), (.05, .10), (0, .10)], b, out, 28)]
    for i in range(1, 5):        # pitch links from the outboard spider
        d = Vector(ac.axis(f"tail_blade_{i}"))
        lead = a.cross(d)
        o += [k.cyl(b + out * .085 + d * .03, b + out * .085 + d * .13 + lead * .04, .013, seg=10, mat=0), k.cyl(b + out * .085 + d * .12 + lead * .04, Vector(ac.head(f"tail_blade_{i}")) + d * .07 + lead * .085, .008, seg=10, mat=BARE)]
    return o


def tail_teeter(ac, pair):
    c, a = Vector(ac.head(f"tail_teeter_{pair}")), Vector(ac.axis("tail_rotor_hub"))
    m = Matrix.Translation(c) @ basis(Vector(ac.axis(f"tail_blade_{1 if pair == 'a' else 3}")), a)
    return [k.transform(x, m) for x in (k.box((0, 0, 0), (.36, .085, .050), .012), k.cyl((0, -.065, 0), (0, .065, 0), .024, seg=16, mat=BARE), *(k.cyl((s * .15, 0, -.036), (s * .15, 0, .036), .014, seg=12, mat=BARE) for s in (1, -1)))]


def tail_blade(ac, i):
    c, a = Vector(ac.head("tail_teeter_a" if i < 3 else "tail_teeter_b")), Vector(ac.axis("tail_rotor_hub"))
    m = Matrix.Translation(c) @ basis(Vector(ac.axis(f"tail_blade_{i}")), a)
    R, ch, f, loops = ac.dim("tail_rotor_diameter") / 2, ac.dim("tail_rotor_chord"), k.airfoil(1, .12, .01, 16), []
    for r in np.concatenate([[.33, .35], np.linspace(.42, R - .05, 14), [R - .02, R]]):
        cc = ch * (.80 if r < .34 else .93 if r > R - .01 else 1)
        an = math.radians(-8 * (r / R - .75))
        loops.append([(r, (.25 * ch - .1 * (ch - cc) + x * cc) * math.cos(an) - z * cc * math.sin(an), (.25 * ch - .1 * (ch - cc) + x * cc) * math.sin(an) + z * cc * math.cos(an)) for x, z in f])
    sec = lambda x, w, t, n: [(x, y * w, z * t) for y, z in k.section(1, 1, 1, 0, n, n, 28)]
    o = [k.loft(loops), k.loft([sec(.13, .052, .032, 4), sec(.24, .062, .032, 4), sec(.36, .085, .024, 3.6), sec(.48, .078, .017, 3)], DARK), k.box((.20, .065, .0), (.06, .07, .022), .006, DARK)]
    return [k.transform(x, m) for x in o]


def stabilator(ac):
    p, half = Vector(ac.head("stabilator")), ac.dim("stabilator_span") / 2
    f, loops = k.airfoil(1, .13, n=22), []
    for y in np.concatenate([[-half, -half + .012, -half + .04], np.linspace(-half + .1, half - .1, 25), [half - .04, half - .012, half]]):
        t = abs(y) / half
        ch, e = 1.02 - .16 * t, half - abs(y)
        th = 1 if e > .035 else .35 if e < .005 else .75
        loops.append([(p.x + .31 - .05 * t + x * ch, y, p.z + z * ch * th) for x, z in f])
    return [k.loft(loops), k.cyl((p.x, -.16, p.z), (p.x, .16, p.z), .040, seg=20, mat=DARK), k.box((p.x - .10, 0, p.z - .075), (.30, .08, .07), .02)] + [k.box((p.x - .10, s * .32, p.z), (.72, .012, .135), .004) for s in (1, -1)]


# ---------------------------------------------------------------- landing gear
def gear_main(ac, s):
    side = "l" if s > 0 else "r"
    p, w = Vector(ac.head(f"gear_main_{side}")), Vector(ac.head(f"wheel_main_{side}"))
    inb = Vector((w.x, w.y - s * .155, w.z))
    pts = [(p + Vector((.05, 0, 0)), .085, .080), (p.lerp(inb, .25), .072, .072), (p.lerp(inb, .7), .058, .060), (inb + Vector((.02, 0, .02)), .050, .062), (inb + Vector((-.05, 0, 0)), .040, .048)]
    arm = k.loft([[Vector((c.x, c.y + yy, c.z + zz)) for yy, zz in k.section(hw, h, h, 0, 2.6, 2.6, 32)] for c, hw, h in pts])
    axis = Vector((0, .15 * s, 0))
    return [arm, k.cyl(p - axis, p + axis, .058, seg=24, mat=DARK), k.cyl(inb - Vector((0, .04 * s, 0)), w + Vector((0, .07 * s, 0)), .034, seg=20, mat=BARE),
            k.cyl((1.39, s * .742, .82), (1.262, s * .885, .40), .034, seg=22, mat=BARE), k.box((1.262, s * .875, .40), (.10, .09, .10), .02), k.lathe([(.07, 0), (.125, 0), (.13, .01), (.13, .045), (.07, .05)], w - Vector((0, .155 * s, 0)), (0, s, 0), 36, DARK),
            k.pipe([p.lerp(inb, t) + Vector((0, 0, h)) for t, h in ((.12, .088), (.25, .084), (.45, .078), (.70, .073), (.92, .072))], .009, 8, SEAL)]


def gear_tail(ac):
    p, sw = Vector(ac.head("gear_tail")), Vector(ac.head("gear_tail_swivel"))
    o = [k.pipe([p + Vector((0, s * .09, 0)), p.lerp(sw, .6) + Vector((0, s * .045, 0)), sw + Vector((0, 0, .01))], .032, 14, 0) for s in (1, -1)]
    top = Vector((p.x - .03, 0, 1.03))
    return o + [k.cyl(p - Vector((0, .13, 0)), p + Vector((0, .13, 0)), .038, seg=20, mat=DARK), k.cyl(sw + Vector((0, 0, -.06)), sw + Vector((0, 0, .10)), .050, seg=24), k.cyl(top, top.lerp(sw, .62), .044, seg=22, bev=.008), k.cyl(top.lerp(sw, .55), sw + Vector((.01, 0, .08)), .028, seg=18, mat=BARE)]


def gear_tail_fork(ac):
    sw, w = Vector(ac.head("gear_tail_swivel")), Vector(ac.head("wheel_tail"))
    o = [k.cyl(sw + Vector((0, 0, -.10)), sw + Vector((0, 0, -.05)), .038, seg=20, mat=BARE), k.box(sw + Vector((-.02, 0, -.055)), (.12, .21, .045), .016)]
    for s in (1, -1):
        o.append(k.loft([[Vector((x, s * .092 + yy, c.z)) for x, yy in ((c.x + h, -.012), (c.x + h, .012), (c.x - h, .012), (c.x - h, -.012))] for c, h in ((sw + Vector((-.01, 0, -.04)), .044), (w.lerp(sw, .5) + Vector((-.01, 0, 0)), .034), (w + Vector((0, 0, -.032)), .028))]))
    return o + [k.cyl(w - Vector((0, .115, 0)), w + Vector((0, .115, 0)), .019, seg=16, mat=BARE)]


# ---------------------------------------------------------------- 30 mm chain gun
def gun_turret(ac):
    y, g = Vector(ac.head("gun_yaw")), Vector(ac.head("gun_pitch"))
    o = [k.lathe([(0, .14), (.235, .14), (.245, .125), (.245, .06), (.215, .035), (.13, .026), (.13, .018), (0, .018)], y, (0, 0, 1), 48)]
    for s in (1, -1):
        o += [k.loft([[(x, s * yy, z) for x, yy in ((x0, .150), (x1, .150), (x1, .185), (x0, .185))] for z, x0, x1 in ((y.z + .04, g.x - .15, g.x + .13), (y.z - .10, g.x - .10, g.x + .09), (g.z - .055, g.x - .055, g.x + .055))]), k.cyl((g.x, s * .135, g.z), (g.x, s * .200, g.z), .050, seg=24, mat=BARE)]
    o += [k.cyl((g.x - .10, -.205, y.z + .03), (g.x - .05, -.205, g.z + .02), .024, seg=16, mat=BARE)]
    return o


def gun_m230(ac):
    g = Vector(ac.head("gun_pitch"))
    P = lambda x, y=0, z=0: g + Vector((x, y, z))
    o = [k.box(P(.015), (.49, .185, .185), .022), k.box(P(-.245, 0, -.01), (.07, .150, .150), .020), k.box(P(-.02, 0, .095), (.34, .10, .04), .012), k.cyl(P(-.22, -.112, .0), P(.05, -.112, .0), .045, seg=22),                        # drive motor
         k.lathe([(0, 0), (.070, 0), (.070, .10), (.052, .13), (.052, .30), (.040, .33), (.036, .62), (.030, .64), (.029, 1.03), (.042, 1.035), (.044, 1.16), (.036, 1.175), (.017, 1.175), (.017, 1.06), (0, 1.06)], P(.25), (1, 0, 0), 28)]
    for s in (1, -1):            # recoil springs and cradle rails
        o += [k.cyl(P(.10, s * .080, -.045), P(.52, s * .066, -.030), .018, seg=14, mat=BARE), k.box(P(0, s * .115, 0), (.16, .05, .11), .012)]
    for j in range(6):           # muzzle brake ports
        a = math.tau * j / 6
        o.append(k.box(P(1.37, .0425 * math.cos(a), .0425 * math.sin(a)), (.055, .012, .012), .003, SEAL))
    # Flexible ammunition chute, short enough to stay clear in elevation
    o += [k.box(P(-.10 - i * .012, .118 + .008 * i, .02 + i * .034), (.10, .045, .026), .005, SEAL, Matrix.Rotation(math.radians(-6 * i), 3, "X")) for i in range(5)]
    return o


# ---------------------------------------------------------------- sensors
SY = .225           # lateral offset of the day and night barrels


def tads_turret(ac):
    y, p = Vector(ac.head("tads_yaw")), Vector(ac.head("tads_pitch"))
    o = [k.lathe([(0, -.215), (.095, -.215), (.105, -.205), (.105, -.19), (.125, -.17), (.125, .17), (.105, .19), (.105, .225), (.15, .232), (.15, .248), (0, .248)], y, (0, 0, 1), 40)]
    o += [k.cyl((p.x, -.115, p.z), (p.x, .115, p.z), .115, seg=32), k.box((y.x + .10, 0, y.z), (.16, .16, .30), .035)]
    # Round housing behind the barrels. It turns with them inside the scoop in the nose.
    r, w = .488, .385
    a0 = math.pi - math.asin(w / r)
    arc = [(y.x + r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, math.tau - a0, 40)]
    o.append(k.bevel(k.prism([(y.x - .225, w), *arc, (y.x - .225, -w)], "xy", y.z - .290, y.z + .240), .030, 3))
    o.append(k.bevel(k.prism([(y.x - .135, .335), (y.x - .26, .335), (y.x - .26, -.335), (y.x - .135, -.335)], "xy", y.z - .205, y.z + .205), .030, 3))
    return o


def tads_sensor(ac):
    p, o = Vector(ac.head("tads_pitch")), []
    drum = [(0, .118), (.180, .118), (.196, .134), (.200, .155), (.200, .335), (.190, .365), (.160, .385), (0, .388)]
    for s in (1, -1):
        o += [k.lathe([(r, h) for r, h in drum], p, (0, s, 0), 48), k.lathe([(.150, 0), (.200, 0), (.203, .004), (.203, .014), (.150, .014)], p + Vector((0, s * .25, 0)), (0, s, 0), 48, DARK)]
        o += [k.cyl(p + Vector((0, s * .385, 0)), p + Vector((0, s * .398, 0)), .075, seg=28, mat=DARK)]
    # Left barrel: large round night-sensor aperture. Right barrel: tall day-sensor window above a laser window
    o.append(k.lathe([(0, .196), (.135, .196), (.135, .226), (.152, .232), (.162, .222), (.166, .10), (.156, .04), (0, .04)], p + Vector((0, SY, 0)), (1, 0, 0), 44))
    o.append(k.cyl(p + Vector((.190, SY, 0)), p + Vector((.199, SY, 0)), .134, seg=44, bev=.001, mat=SEAL))
    box = k.box(p + Vector((.107, -SY, 0)), (.245, .245, .340), .035)
    for z, h in ((.060, .160), (-.100, .090)):
        k.boolean(box, k.box(p + Vector((.237, -SY, z)), (.080, .175, h), .010, SEAL))
    return o + [box]


def tads_glass(ac):
    p = Vector(ac.head("tads_pitch"))
    return [k.cyl(p + Vector((.212, SY, 0)), p + Vector((.220, SY, 0)), .134, seg=44, bev=.002), k.box(p + Vector((.213, -SY, .060)), (.008, .173, .158), .002), k.box(p + Vector((.213, -SY, -.100)), (.008, .173, .088), .002)]


def pnvs_turret(ac):
    y, p = Vector(ac.head("pnvs_yaw")), Vector(ac.head("pnvs_pitch"))
    o = [k.lathe([(0, -.024), (.190, -.024), (.198, -.016), (.198, .000), (.188, .010), (.155, .010), (.150, .004), (.150, -.021), (0, -.021)], y, (0, 0, 1), 44)]
    for s in (1, -1):
        o.append(k.loft([[(x, s * yy, z) for x, yy in ((x0, .128), (x1, .128), (x1, .160), (x0, .160))] for z, x0, x1 in ((y.z - .005, p.x - .11, p.x + .09), (p.z, p.x - .06, p.x + .055), (p.z + .05, p.x - .035, p.x + .03))]))
    return o


def pnvs_sensor(ac):
    p = Vector(ac.head("pnvs_pitch"))
    o = [k.lathe([(0, -.120), (.090, -.120), (.118, -.095), (.126, -.06), (.126, .06), (.118, .095), (.090, .120), (0, .120)], p, (0, 1, 0), 44),
         k.lathe([(0, .100), (.066, .100), (.066, .124), (.074, .127), (.080, .121), (.084, .03), (0, .03)], p, (1, 0, 0), 36)]
    return o


def pnvs_glass(ac):
    p = Vector(ac.head("pnvs_pitch"))
    return [k.cyl(p + Vector((.111, 0, 0)), p + Vector((.118, 0, 0)), .065, seg=36, bev=.002)]
