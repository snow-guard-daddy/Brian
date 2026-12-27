"""UH-60M static airframe. Curves were traced from NASA CR-166309 Fig 4.3 and fitted to the shared spec.

Frame: +X forward, +Y left, +Z up, origin under the main rotor hub at main-wheel ground level.
Face material index: 0 part material, 1 interior, 2 seal black, 3 dark metal, 4 red lens, 5 green lens, 6 white lens, 7 bare metal.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from common import kit as k

INTERIOR, SEAL, DARK, RED, GREEN, WHITE, BARE = 1, 2, 3, 4, 5, 6, 7

# ---------------------------------------------------------------- fuselage control curves: (x, value)
Z_TOP = [(4.711, 1.06), (4.69, 1.14), (4.64, 1.22), (4.50, 1.35), (4.20, 1.53), (3.86, 1.65), (3.74, 1.72), (3.10, 2.26), (2.92, 2.34),
         (2.6, 2.375), (2.0, 2.37), (0, 2.36), (-1.6, 2.32), (-3.0, 2.16), (-4.15, 2.01), (-6, 1.89), (-7.95, 1.80), (-9.0, 1.72), (-9.9, 1.62)]
Z_BOT = [(4.711, 1.02), (4.69, .94), (4.62, .86), (4.45, .775), (4.2, .705), (3.8, .645), (3.4, .605), (2.6, .57), (1.3, .555), (0, .545),
         (-1.2, .54), (-2.4, .56), (-3.6, .63), (-4.85, .70), (-6.64, .78), (-7.5, .84), (-8.2, .98), (-9.0, 1.19), (-9.9, 1.44)]
HALF_W = [(4.711, .03), (4.69, .15), (4.62, .30), (4.5, .47), (4.3, .66), (4.1, .78), (3.9, .87), (3.6, .97), (3.2, 1.06), (2.8, 1.125),
          (2.4, 1.16), (2.0, 1.181), (-1.45, 1.181), (-2.2, 1.09), (-3.0, .87), (-3.65, .69), (-4.5, .56), (-6, .44), (-7.95, .30), (-9.0, .20), (-9.9, .10)]
Z_MID = [(4.711, 1.04), (4.2, 1.08), (3.6, 1.16), (3.0, 1.24), (2.0, 1.30), (-1.5, 1.32), (-3.6, 1.36), (-7.95, 1.32), (-9.9, 1.53)]
N_UP = [(4.711, 2.0), (4.2, 2.3), (3.8, 2.7), (3.1, 3.0), (2.4, 3.6), (1.8, 4.0), (-1.5, 4.0), (-3.0, 2.8), (-4.2, 2.3), (-9.9, 2.1)]
N_DN = [(4.711, 2.0), (4.2, 2.6), (3.6, 3.2), (2.6, 4.2), (1.6, 4.8), (-1.5, 4.8), (-3.0, 3.4), (-4.2, 2.6), (-9.9, 2.1)]


NOSE_TRIM = .091   # the traced curves above run this much long forward of the cockpit doors


def trim_nose(objs):
    """Slide everything ahead of the cockpit doors aft onto the measured nose station, blending out by x = 2.3."""
    for ob in objs:
        co = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", co)
        t = np.clip((co[0::3] - 2.3) / .8, 0, 1)
        co[0::3] -= NOSE_TRIM * t * t * (3 - 2 * t)
        ob.data.vertices.foreach_set("co", co)
        ob.data.update()
    return objs


def _c(tab, x):
    return float(k.pchip(*zip(*tab), x))


def hull_section(x, off=0.0, count=112):
    hw, zm, zt, zb = _c(HALF_W, x), _c(Z_MID, x), _c(Z_TOP, x), _c(Z_BOT, x)
    f = lambda v: max(v + off, 0.004)
    return [(x, y, z) for y, z in k.section(f(hw), f(zt - zm), f(zm - zb), zm, _c(N_UP, x), _c(N_DN, x), count)]


def hull(x0, x1, off=0.0, mat=0, step=0.055):
    """Solid loft of the fuselage between two stations, optionally offset along the section."""
    xs = np.linspace(x0, x1, max(3, int(abs(x0 - x1) / step)))
    if x0 > 4.4:   # pack stations toward the nose where curvature is high
        head = x0 - (x0 - 4.0) * (1 - np.cos(np.linspace(0, math.pi / 2, 26)))
        xs = np.concatenate([head, np.linspace(4.0, x1, int((4.0 - x1) / step))[1:]])
    return k.loft([hull_section(x, off) for x in xs], mat, name="hull")


def hull_y(x, z, off=0.0):
    """Half-width of the hull surface at a side point, for placing details."""
    pts = np.array([(p[1], p[2]) for p in hull_section(x, off, 400)])
    pts = pts[pts[:, 0] > 0]
    return float(pts[np.argmin(np.abs(pts[:, 1] - z)), 0])


# ---------------------------------------------------------------- openings
TAIL_X, FOLD_X = -3.65, -7.95
DOOR_X, DOOR_Z = (-0.795, 0.957), (0.655, 2.125)
# Windshield panes are drawn in the plane of the glass: (y, distance up the slope from its base)
GLASS_BASE, GLASS_UP, GLASS_OUT = Vector((3.74, 0, 1.72)), Vector((-.764, 0, .645)), Vector((.645, 0, .764))
WINDSHIELD = [(.255, .065), (.80, .085), (.84, .34), (.74, .70), (.255, .745)]
CENTER_PANE = [(-.185, .065), (.185, .065), (.185, .75), (-.185, .75)]
COCKPIT_DOOR = [(3.40, 1.40), (3.30, .80), (2.44, .72), (2.44, 2.13), (3.00, 2.13)]
DOOR_WINDOW = [(3.19, 1.42), (2.52, 1.42), (2.52, 2.06), (2.94, 2.06)]
QUARTER = [(3.52, 1.46), (3.30, 1.44), (3.06, 2.05), (3.12, 2.05)]
GUNNER = [[(1.98, 1.40), (1.98, 2.02), (1.69, 2.02), (1.69, 1.40)], [(1.60, 1.40), (1.60, 2.02), (1.31, 2.02), (1.31, 1.40)]]
CHIN = [(4.33, 1.20), (4.22, .80), (3.55, .69), (3.55, 1.42), (4.05, 1.42)]
CHIN_R = [.16, .42, .09, .09, .42]
DOOR_PANES = [[(.80, 1.385), (.80, 2.01), (.145, 2.01), (.145, 1.385)], [(-.02, 1.385), (-.02, 2.01), (-.675, 2.01), (-.675, 1.385)]]
EYEBROW = [(2.93, .30), (2.93, .72), (2.62, .82), (2.62, .30)]


def side_cut(poly, r, side, grow=0.0):
    rs = [v + max(grow, 0) for v in r] if isinstance(r, list) else r + max(grow, 0)
    p = k.round_poly(k.offset_poly(poly, grow) if grow else poly, rs, 12 if isinstance(r, list) else 6)
    return k.prism(p, "xz", *((0.35, 1.9) if side > 0 else (-1.9, -0.35)))


def pane_cut(poly, r, grow=0.0):
    """Cutter for a windshield pane, extruded square to the glass."""
    p = k.round_poly(k.offset_poly(poly, grow) if grow else poly, r + max(grow, 0))
    return k.loft([[GLASS_BASE + Vector((0, y, 0)) + GLASS_UP * s + GLASS_OUT * w for y, s in p] for w in (-.55, .25)], name="prism")


def glazing():
    """List of (cutter factory, glass part) for every fuselage window. The factory takes a grow distance."""
    out = [(lambda g: pane_cut(CENTER_PANE, .05, g), "cockpit")]
    for s in (1, -1):
        ws = [(s * y, u) for y, u in WINDSHIELD]
        eb = [(x, s * y) for x, y in EYEBROW]
        out += [(lambda g, p=ws: pane_cut(p, .06, g), "cockpit"),
                (lambda g, p=eb: k.prism(k.round_poly(k.offset_poly(p, g) if g else p, .05 + g), "xy", 2.0, 2.7), "cockpit"),
                (lambda g, s=s: side_cut(DOOR_WINDOW, .06, s, g), "cockpit"),
                (lambda g, s=s: side_cut(QUARTER, .03, s, g), "cockpit"),
                (lambda g, s=s: side_cut(CHIN, CHIN_R, s, g), "cockpit")]
        out += [(lambda g, p=p, s=s: side_cut(p, .075, s, g), "cabin") for p in GUNNER]
    return out


def ring_groove(poly, r, side, width=.007, depth=.010):
    """Solid whose subtraction leaves a thin panel gap following a side polygon."""
    band = k.boolean(side_cut(poly, r, side, width / 2), side_cut(poly, r, side, -width / 2))
    skin = k.boolean(hull(4.711, TAIL_X, .02), hull(4.60, TAIL_X - .2, -depth))
    return k.boolean(skin, band, "INTERSECT")


def fuselage(ac):
    shell = k.boolean(hull(4.711, TAIL_X), hull(4.56, -2.30, -.045, INTERIOR))
    glass = {"cockpit": [], "cabin": []}
    trims = []
    skin = k.boolean(hull(4.70, TAIL_X, -.012), hull(4.60, TAIL_X - .2, -.024))
    lip = k.boolean(hull(4.705, TAIL_X, .005), hull(4.60, TAIL_X - .2, -.03))
    for make, kind in glazing():
        glass[kind].append(k.boolean(k.copy(skin), make(.004), "INTERSECT"))
        ring = k.boolean(make(.020), make(0))
        for f in ring.data.polygons:
            f.material_index = SEAL
        t = k.boolean(k.copy(lip), ring, "INTERSECT")
        for f in t.data.polygons:
            f.material_index = SEAL
        trims.append(t)
        k.boolean(shell, make(0))
    k.delete(skin), k.delete(lip)

    x0, x1 = DOOR_X
    z0, z1 = DOOR_Z
    door = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    for s in (1, -1):
        k.boolean(shell, side_cut(door, .05, s, -.03))
        k.boolean(shell, ring_groove(COCKPIT_DOOR, .10, s))
        k.boolean(shell, ring_groove([(2.05, 1.33), (2.05, 2.09), (1.24, 2.09), (1.24, 1.33)], .05, s))
        k.boolean(shell, ring_groove([(-1.15, 1.35), (-1.15, 1.95), (-1.75, 1.95), (-1.75, 1.35)], .06, s))   # aft equipment bay
    nose_door = k.boolean(k.prism(k.round_poly([(4.90, -.40), (4.90, .40), (4.00, .50), (4.00, -.50)], .08), "xy", 1.05, 1.9),
                          k.prism(k.round_poly([(4.95, -.393), (4.95, .393), (4.007, .493), (4.007, -.493)], .073), "xy", 1.0, 2.0))
    sk = k.boolean(hull(4.711, 3.5, .02), hull(4.70, 3.4, -.01))
    k.boolean(shell, k.boolean(sk, nose_door, "INTERSECT"))

    parts = [shell, *trims]
    for s in (1, -1):
        parts += side_details(s)
    parts += belly_and_nose()
    parts += lights(ac, {"nav_left", "nav_right"})
    return parts, glass


def cabin_door(s):
    """Sliding door, sitting just proud of the hull. Returns (panel pieces, glass pieces)."""
    x0, x1 = DOOR_X
    z0, z1 = DOOR_Z
    out = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    panel = k.boolean(hull(1.3, -1.2, .030), hull(1.4, -1.3, .004))
    k.boolean(panel, side_cut(out, .07, s, .015), "INTERSECT")
    glass_skin = k.boolean(hull(1.3, -1.2, .018), hull(1.4, -1.3, .008))
    lip = k.boolean(hull(1.3, -1.2, .035), hull(1.4, -1.3, .000))
    glass, trim = [], []
    for p in DOOR_PANES:
        glass.append(k.boolean(k.copy(glass_skin), side_cut(p, .085, s, .004), "INTERSECT"))
        ring = k.boolean(side_cut(p, .085, s, .022), side_cut(p, .085, s))
        t = k.boolean(k.copy(lip), ring, "INTERSECT")
        for f in t.data.polygons:
            f.material_index = SEAL
        trim.append(t)
        k.boolean(panel, side_cut(p, .085, s))
    k.delete(glass_skin), k.delete(lip)
    y = hull_y(.8, 1.25, .035)
    trim += [k.box((.80, s * y, 1.22), (.13, .012, .055), .005, DARK), k.cyl((.76, s * y, 1.22), (.76, s * (y + .035), 1.22), .012, mat=DARK),
             k.box((.80, s * (y + .035), 1.22), (.13, .014, .026), .006, DARK)]
    for x in (.62, -.45):   # rollers riding the upper rail
        yy = hull_y(x, 2.12, .03)
        trim.append(k.box((x, s * yy, 2.135), (.11, .05, .04), .008, DARK))
    return [panel, *trim], glass


def side_details(s):
    o = []
    # Door rails
    for z, xa, xb, r in ((2.155, 1.02, -2.32, .016), (.635, 1.02, -2.32, .013)):
        pts = [(x, s * hull_y(x, z, .004), z) for x in np.linspace(xa, xb, 36)]
        o.append(k.pipe(pts, r, 8, DARK))
    # Landing gear fairing with step, ahead of the wheel
    xs = np.linspace(0, math.pi, 22)
    o.append(k.loft([[(2.62 + .60 * math.cos(a), s * 1.10 + y, .665 + z) for y, z in k.section(max(.004, .235 * math.sin(a) ** .7), max(.004, .15 * math.sin(a) ** .7), max(.004, .15 * math.sin(a) ** .7), 0, 2.4, 2.6, 40)] for a in xs]))
    o.append(k.pipe([(2.92, s * 1.12, .60), (2.98, s * 1.24, .44), (2.86, s * 1.24, .44), (2.80, s * 1.12, .60)], .013, 8, DARK))
    # Upper half of the main shock strut and its attachment
    o += [k.cyl((1.235, s * 1.285, 1.02), (1.235, s * 1.245, 1.90), .058, mat=0, bev=.01), k.cyl((1.235, s * 1.286, 1.00), (1.235, s * 1.284, 1.05), .068, mat=DARK),
          k.box((1.235, s * 1.19, 1.90), (.20, .16, .16), .03), k.cyl((1.15, s * 1.245, 1.88), (1.32, s * 1.245, 1.88), .026, mat=BARE),
          k.box((1.235, s * 1.22, 1.45), (.15, .10, .05), .01)]
    # Cockpit door handle, hinges, steps, grab handles
    y = hull_y(2.56, 1.24)
    o.append(k.box((2.58, s * (y + .010), 1.24), (.15, .022, .035), .008, DARK))
    for z in (1.02, 1.62):
        yy = hull_y(3.32 if z < 1.3 else 3.24, z)
        o.append(k.cyl((3.33 if z < 1.3 else 3.24, s * (yy + .004), z - .04), (3.33 if z < 1.3 else 3.24, s * (yy + .004), z + .04), .011, mat=DARK))
    for x, z in ((2.24, 1.10), (2.24, 1.75), (-1.0, 1.05), (-1.0, 1.60)):
        yy = hull_y(x, z)
        o.append(k.pipe([(x, s * (yy - .01), z - .09), (x, s * (yy + .035), z - .075), (x, s * (yy + .035), z + .075), (x, s * (yy - .01), z + .09)], .008, 8, DARK))
    # Pitot tube on the cockpit roof, windscreen wiper
    o += [blade_antenna(2.84, s * .55, 2.30, .15, .13), k.cyl((2.72, s * .55, 2.455), (3.06, s * .55, 2.455), .012, .008, mat=BARE)]
    o += [k.cyl((3.93, s * .42, 1.655), (3.93, s * .42, 1.70), .022, mat=DARK), k.pipe([(3.93, s * .42, 1.695), (3.62, s * .60, 1.93), (3.42, s * .60, 2.075)], .007, 6, DARK),
          k.pipe([(3.70, s * .52, 1.86), (3.40, s * .66, 2.06)], .010, 6, SEAL)]
    # Static ports, fuel filler, tie-down, ECS vent
    for x, z, r in ((2.2, .95, .03), (-2.1, 1.55, .075)):
        yy = hull_y(x, z)
        o.append(k.cyl((x, s * (yy - .02), z), (x, s * (yy + .006), z), r, mat=DARK, seg=28))
    return o


def blade_antenna(x, y, z, h, c, up=1, mat=0):
    f = k.airfoil(1, .12, n=10)
    return k.loft([[(x + px * c * (1 - .35 * t) - .35 * h * t, y + pz * c, z + up * h * t) for px, pz in f] for t in (0, .5, .92, 1)], mat, name="antenna")


def belly_and_nose():
    o = [blade_antenna(1.9, 0, .575, .24, .24, -1), blade_antenna(-1.9, .25, .56, .20, .22, -1), blade_antenna(-2.7, 0, .60, .22, .26, -1)]
    # Wire-strike cutters above and below the cockpit
    o += [k.loft([[(2.62 + a, y, 2.36), (2.62 + a + .10, y, 2.36), (2.50 + a + .10, y, 2.74), (2.50 + a, y, 2.74)] for a, y in ((0, -.012), (0, .012))], DARK),
          k.loft([[(3.30, y, .62), (3.44, y, .62), (3.62, y, .36), (3.55, y, .36)] for y in (-.012, .012)], DARK),
          k.loft([[(3.86, y, 1.66), (3.90, y, 1.66), (3.13, y, 2.285), (3.13, y, 2.245)] for y in (-.010, .010)], DARK)]
    # Cargo hook, landing and search lights, chin sensors
    o += [k.box((0, 0, .53), (.34, .22, .07), .02, DARK), k.pipe([(.05, 0, .50), (.05, 0, .42), (-.03, 0, .39), (-.06, 0, .45)], .016, 8, BARE)]
    for y in (.33, -.33):
        o += [k.lathe([(0, 0), (.095, 0), (.10, .012), (.10, .09), (0, .09)], (3.62, y, .56), (0, 0, 1), 28, DARK),
              k.lathe([(0, 0), (.06, .003), (.082, .012), (.082, .02), (0, .02)], (3.62, y, .553), (0, 0, 1), 28, WHITE)]
    for y in (.52, -.52):   # radar warning receivers either side of the nose
        x = 4.40
        o.append(k.cyl((x - .10, y, 1.02), (x + .055, y * 1.10, 1.02), .052, .042, mat=DARK, bev=.012))
    o += [k.cyl((4.66, 0, .98), (4.735, 0, .975), .035, mat=DARK), k.box((-3.1, 0, .59), (.5, .3, .05), .02)]
    return o


# ---------------------------------------------------------------- upper deck
def body_loft(rows, count=64, mat=0, ycurve=1.0):
    """rows: (x, y_center, z_center, half_w, h_up, h_dn, n_up, n_dn), interpolated smoothly along x."""
    rows = np.array(rows, float)
    xs = np.linspace(rows[0, 0], rows[-1, 0], max(12, int(abs(rows[0, 0] - rows[-1, 0]) / .06)))
    cols = [k.pchip(rows[:, 0], rows[:, i], xs) for i in range(1, 8)]
    return k.loft([[(x, y0 + y, z) for y, z in k.section(hw, hu, hd, z0, nu, nd, count)] for x, y0, z0, hw, hu, hd, nu, nd in zip(xs, *cols)], mat)


def transmission_fairing(ac):
    d = body_loft([(2.62, 0, 2.25, .20, .10, .1, 2.2, 3), (2.52, 0, 2.25, .40, .21, .1, 2.4, 3), (2.25, 0, 2.25, .56, .36, .1, 2.7, 3), (1.7, 0, 2.25, .68, .50, .1, 3.0, 3),
                   (1.0, 0, 2.22, .77, .62, .15, 3.4, 3), (.5, 0, 2.20, .80, .67, .15, 3.6, 3), (-.9, 0, 2.20, .80, .675, .15, 3.6, 3), (-1.7, 0, 2.15, .78, .70, .15, 3.2, 3),
                   (-2.5, 0, 2.0, .66, .74, .15, 2.8, 3), (-3.3, 0, 1.85, .48, .62, .15, 2.5, 3), (-4.1, 0, 1.75, .28, .42, .15, 2.3, 3), (-4.7, 0, 1.70, .15, .31, .1, 2.1, 3)], 80)
    # Rotor mast well
    k.boolean(d, k.cyl((-.02, 0, 2.60), (.02, 0, 3.2), .47, seg=48, bev=0, mat=DARK))
    # Sliding front cover joint and access panel gaps
    for x in (1.12, -1.25):
        outer = body_loft([(x + .004, 0, 2.2, 1.2, 1.2, .2, 3, 3), (x - .004, 0, 2.2, 1.2, 1.2, .2, 3, 3)], 40)
        inner = k.copy(d)
        inner.data.transform(Matrix.Translation((0, 0, 2.2)) @ Matrix.Diagonal((1, .985, .985, 1)) @ Matrix.Translation((0, 0, -2.2)))
        k.boolean(d, k.boolean(outer, inner))
    o = [d]
    # Front intakes for the environmental control system, aft oil-cooler exhaust, IR jammer pedestal, antennas
    for s in (1, -1):
        o += [k.box((2.30, s * .36, 2.52), (.16, .17, .11), .03, DARK, Matrix.Rotation(math.radians(24), 3, "Y"))]
        for i in range(6):
            x = -1.95 - i * .085
            o.append(k.box((x, s * (.745 - (i * .021)), 2.38 - i * .01), (.055, .02, .24), .006, DARK, Matrix.Rotation(math.radians(s * 24), 3, "Z")))
    o += [k.lathe([(0, 0), (.17, 0), (.17, .05), (.13, .07), (.13, .13), (0, .13)], (-1.62, 0, 2.82), (0, 0, 1), 32, 0),
          k.lathe([(0, 0), (.115, 0), (.12, .02), (.12, .22), (.10, .25), (0, .255)], (-1.62, 0, 2.95), (0, 0, 1), 32, DARK)]
    for i in range(12):   # jammer lens ribs
        a = math.pi * 2 * i / 12
        o.append(k.box((-1.62 + .119 * math.cos(a), .119 * math.sin(a), 3.08), (.012, .012, .18), .003, BARE))
    o += lights(ac, {"formation_1"})
    o += [blade_antenna(1.62, 0, 2.71, .20, .22), blade_antenna(-2.55, 0, 2.70, .22, .24)]
    return o


def engine(s):
    """Engine cowl, inlet and exhaust for one side. Returns three lists of pieces."""
    y = s * 1.0
    cowl = body_loft([(.60, y, 2.50, .315, .315, .315, 2, 2), (.50, y, 2.50, .345, .345, .345, 2, 2), (.2, y, 2.50, .372, .375, .375, 2.1, 2.1), (-.4, y * .985, 2.50, .385, .385, .38, 2.4, 2.4),
                      (-1.1, y * .98, 2.50, .385, .38, .38, 2.5, 2.5), (-1.72, y * .99, 2.49, .37, .37, .37, 2.4, 2.4)], 64)
    k.boolean(cowl, k.cyl((.35, y, 2.50), (.75, y, 2.50), .262, seg=48, bev=0, mat=DARK))
    for x in (.12, -.78):
        ring = k.boolean(k.cyl((x - .0035, y, 2.5), (x + .0035, y, 2.5), .8, seg=48, bev=0),
                         body_loft([(x + .1, y * .985, 2.5, .372, .374, .374, 2.35, 2.35), (x - .1, y * .985, 2.5, .374, .374, .372, 2.4, 2.4)], 64))
        k.boolean(cowl, ring)
    cowls = [cowl]
    for x, z in ((-.05, 2.36), (-.45, 2.36), (-.95, 2.36), (-1.35, 2.36)):
        cowls.append(k.box((x, s * 1.352, z), (.075, .02, .028), .006, DARK))
    cowls.append(k.box((-.35, s * 1.0, 2.13), (1.1, .34, .12), .04))        # lower mount fairing onto the deck
    inlet = [k.lathe([(.262, -.23), (.262, .0), (.272, .035), (.292, .048), (.312, .040), (.322, .012), (.318, -.02)], (.60, y, 2.50), (1, 0, 0), 48, 0),
             k.lathe([(0, .02), (.055, .005), (.10, -.045), (.125, -.13), (.13, -.24), (0, -.24)], (.60, y, 2.50), (1, 0, 0), 40, 0)]
    for i in range(18):
        a = math.tau * i / 18
        inlet.append(k.box((.42, y + .195 * math.cos(a), 2.50 + .195 * math.sin(a)), (.10, .012, .135), .003, 0, Matrix.Rotation(a - math.pi / 2, 3, "X") @ Matrix.Rotation(.35, 3, "Z")))
    inlet.append(k.lathe([(0, 0), (.262, 0), (.262, .01), (0, .01)], (.375, y, 2.50), (1, 0, 0), 48, SEAL))
    # Hover infrared suppressor: boxy duct turning outboard, open at the back and outboard side
    hirss = body_loft([(-1.66, y * .99, 2.49, .345, .345, .345, 2.4, 2.4), (-1.80, y * 1.0, 2.49, .365, .37, .36, 2.8, 2.8), (-2.15, y * 1.03, 2.49, .375, .37, .35, 4.2, 4.2),
                       (-2.60, y * 1.12, 2.48, .36, .35, .33, 5.5, 5.5), (-2.98, y * 1.24, 2.47, .33, .32, .30, 6, 6), (-3.12, y * 1.29, 2.47, .30, .30, .28, 6, 6)], 72)
    ang = Matrix.Rotation(math.radians(-s * 28), 4, "Z")
    mouth = k.box((0, 0, 0), (.9, .46, .46), .05, SEAL)
    k.transform(mouth, Matrix.Translation((-3.10, s * 1.33, 2.475)) @ ang)
    k.boolean(hirss, mouth)
    ex = [hirss]
    for i in range(5):   # louvres across the mouth
        v = k.box((0, 0, 0), (.20, .44, .014), .004, 0)
        k.transform(v, Matrix.Translation((-2.90, s * 1.23, 2.31 + i * .083)) @ ang @ Matrix.Rotation(math.radians(-16), 4, "Y"))
        ex.append(v)
    ex.append(k.cyl((-1.655, y * .99, 2.49), (-1.70, y * .99, 2.49), .372, seg=48, mat=DARK, bev=.01))
    return cowls, inlet, ex


def apu():
    return [k.lathe([(.075, 0), (.085, .005), (.085, .22), (.070, .22), (.070, .06), (0, .06)], (-2.575, .335, 2.515), (-.35, .50, .79), 28, 0)]


# ---------------------------------------------------------------- tail
def tail_boom(ac):
    b = hull(TAIL_X - .004, FOLD_X + .004)
    cover = body_loft([(-3.6, 0, 1.92, .10, .22, .1, 2.4, 3), (-4.6, 0, 1.92, .115, .165, .1, 2.6, 3), (-6, 0, 1.83, .115, .155, .1, 2.6, 3), (FOLD_X + .01, 0, 1.74, .115, .155, .1, 2.6, 3)], 40)
    o = [b, cover]
    for x in (TAIL_X, FOLD_X):     # collar behind each joint, so the panel gap is dark instead of letting daylight through
        o.append(hull(x + .03, x - .03, -.008, DARK))
    for x in (-4.55, -5.35, -6.15, -6.95):
        z = _c(Z_TOP, x)
        o.append(body_loft([(x + .035, 0, z - .08, .122, .175, .05, 2.6, 3), (x - .035, 0, z - .08, .122, .173, .05, 2.6, 3)], 40, DARK))
    for s in (1, -1):    # HF antenna standoffs and wire on the left, chaff dispenser on the right
        if s > 0:
            pts = [(x, .02 + hull_y(x, 1.55) + .09, 1.55) for x in np.linspace(-3.9, -7.6, 6)]
            o.append(k.pipe(pts, .012, 8, DARK))
            for p in pts:
                o.append(k.cyl((p[0], p[1] - .12, p[2]), p, .010, mat=DARK))
        else:
            y = hull_y(-4.6, 1.25)
            o.append(k.box((-4.6, -y - .02, 1.25), (.34, .12, .26), .012, DARK, Matrix.Rotation(math.radians(5), 3, "Z")))
            for i in range(5):
                for j in range(4):
                    o.append(k.box((-4.72 + i * .06, -y - .083 + i * .005, 1.16 + j * .06), (.042, .01, .042), .004, SEAL, Matrix.Rotation(math.radians(5), 3, "Z")))
    o += lights(ac, {"anticollision_lower", "formation_2"})
    o += [blade_antenna(-5.6, 0, .74, .16, .20, -1)]
    return o


FIN_LE = [(1.30, -8.00), (1.78, -8.05), (3.52, -9.70), (4.02, -10.12)]
FIN_TE = [(1.30, -9.62), (1.85, -9.92), (2.75, -9.95), (3.68, -10.68), (4.02, -10.81)]
FIN_T = [(1.30, .40), (1.9, .36), (2.6, .30), (3.6, .26), (4.02, .22)]


def fin_section(z, grow=0.0):
    le, te, t = _c(FIN_LE, z) + grow, _c(FIN_TE, z) - grow, _c(FIN_T, z) + 2 * grow
    c = le - te
    f = k.airfoil(c, t / c, n=26)
    return [(le + x, y, z) for x, y in f]


def tail_pylon(ac):
    zs = np.linspace(1.30, 3.98, 46)
    fin = k.loft([fin_section(z) for z in zs] + [fin_section(4.02, -.03), fin_section(4.045, -.09)])
    base = hull(FOLD_X - .004, -9.86)
    o = [fin, base]
    # Fold hinges, drive shaft fairing up the leading edge
    for s in (1, -1):
        o.append(k.box((FOLD_X, s * .285, 1.52), (.16, .04, .10), .012, DARK))
        o.append(k.box((FOLD_X, s * .255, 1.05), (.16, .04, .08), .012, DARK))
    # Stabilator actuator fairing and trailing-edge step
    o.append(k.box((-9.62, 0, 1.92), (.34, .16, .16), .05))
    o += lights(ac, {"anticollision_upper", "nav_tail"})
    return o


def intermediate_gearbox():
    """Fairing where the drive shaft turns up the fin."""
    return [body_loft([(-7.66, 0, 1.72, .115, .175, .1, 2.6, 3), (-7.80, 0, 1.72, .135, .235, .1, 2.5, 3), (-8.00, 0, 1.72, .145, .315, .1, 2.4, 3), (-8.20, 0, 1.72, .140, .40, .1, 2.3, 3), (-8.42, 0, 1.72, .110, .46, .1, 2.2, 3)], 44),
            k.box((-7.83, 0, 1.975), (.07, .09, .03), .010, DARK, Matrix.Rotation(math.radians(24), 3, "Y"))]


def tail_gearbox(ac):
    c = Vector(ac.head("tail_rotor_hub"))
    a = Vector(ac.axis("tail_rotor_hub"))
    base = c - a * .44
    o = [k.ellipsoid(base + Vector((-.02, .03, -.03)), (.21, .17, .34), 32, 0, Matrix.Rotation(math.radians(-42), 3, "Y")),
         k.lathe([(.165, 0), (.16, .08), (.12, .14), (.105, .24), (.095, .27), (0, .27)], base, a, 36)]
    for i in range(8):
        t = math.tau * i / 8
        u, w, _ = k._frame(a)
        p = base + a * .09 + (u * math.cos(t) + w * math.sin(t)) * .145
        o.append(k.cyl(p, p + a * .03, .012, seg=8, mat=BARE, bev=.002))
    return o


# ---------------------------------------------------------------- lights, optional wings
def lights(ac, names):
    """Housings and lenses at the light positions in the spec, which are lens centres."""
    col = {"red": RED, "green": GREEN, "white": WHITE, "red_white": RED}
    o = []
    for n in sorted(names):
        l = ac.lights[n]
        x, y, z = l["pos"]
        c = col[l["color"]]
        if n in ("nav_left", "nav_right"):
            s = 1 if y > 0 else -1
            fwd = NOSE_TRIM * .3    # trim_nose slides this station aft by about this much
            o += [k.box((x + fwd, y - s * .03, z), (.11, .05, .05), .015, DARK), k.ellipsoid((x + fwd, y, z), (.04, .026, .02), 16, c)]
        elif l["kind"] == "strobe":
            up = 1 if n.endswith("upper") else -1
            base = z - up * .07
            o += [k.cyl((x, y, base - up * .03), (x, y, base + up * .03), .07, mat=DARK, seg=28), k.lathe([(.058, 0), (.056, .05), (.04, .078), (0, .088)], (x, y, base + up * .03), (0, 0, up), 28, c)]
        elif l["kind"] == "formation":
            o += [k.box((x, y, z - .010), (.36, .07, .012), .004, DARK), k.box((x, y, z), (.32, .045, .008), .003, c)]
        else:
            o += [k.box((x + .05, y, z), (.07, .05, .07), .012, DARK), k.ellipsoid((x, y, z), (.035, .022, .03), 16, c)]
    return o


def esss(s):
    """Optional external stores wing: returns (wing pieces, pylon pieces)."""
    f = k.airfoil(1, .16, n=14)
    w = k.loft([[(.98 - .02 * t + x * (.62 - .10 * t), s * (1.02 + 1.95 * t), 2.10 - .22 * t + z * (.62 - .10 * t)) for x, z in f] for t in np.linspace(0, 1, 12)])
    wing = [w, k.pipe([(.74, s * 1.20, .92), (.72, s * 2.02, 1.92)], .035, 14, 0), k.pipe([(.45, s * 1.20, .92), (.50, s * 2.02, 1.92)], .030, 14, 0), k.box((.60, s * 1.20, .92), (.46, .07, .14), .02)]
    pyl = []
    for y in (1.88, 2.62):
        z = 2.10 - .22 * (y - 1.02) / 1.95
        pyl += [k.loft([[(.93 + x * .58, s * y + yy * .58, z - .02 - h) for x, yy in k.airfoil(1, .15, n=14)] for h in (0, .14, .26)]), k.box((.64, s * y, z - .30), (.52, .075, .06), .015, DARK)]
        for dx in (-.18, .18):
            pyl.append(k.box((.64 + dx, s * y, z - .345), (.05, .17, .03), .008, DARK))
    return wing, pyl


# ---------------------------------------------------------------- interior and crew
def seat(x, y, z, armoured=True):
    o = [k.box((x, y, z + .06), (.46, .48, .12), .035, SEAL), k.box((x - .25, y, z + .46), (.10, .48, .82), .035, SEAL, Matrix.Rotation(math.radians(-9), 3, "Y")), k.box((x, y, z - .10), (.36, .34, .20), .02, DARK)]
    if armoured:
        o += [k.box((x - .02, y + e * .285, z + .30), (.50, .035, .50), .015, 0) for e in (1, -1)] + [k.box((x - .30, y, z + .52), (.035, .56, .96), .015, 0, Matrix.Rotation(math.radians(-9), 3, "Y"))]
    return o


def interior():
    o = [k.box((1.2, 0, .74), (4.9, 1.90, .05), .01), k.box((2.20, 0, 1.02), (.06, 1.7, .55), .02), k.box((-2.24, 0, 1.4), (.05, 1.9, 1.5), .02)]
    for s in (1, -1):
        o += seat(2.72, s * .50, 1.06)
        o += [k.pipe([(3.18, s * .50, .77), (3.12, s * .50, 1.12), (3.05, s * .50, 1.34)], .016, 10, DARK), k.box((3.05, s * .50, 1.37), (.045, .04, .13), .015, SEAL),
              k.pipe([(2.55, s * .24, .95), (2.95, s * .24, 1.14)], .015, 10, DARK), k.box((3.52, s * .50, .86), (.10, .30, .16), .02, DARK)]
        # Four main displays, two per pilot
        o += [k.box((3.548 - .012, s * y, 1.52), (.02, .185, .235), .008, SEAL, Matrix.Rotation(math.radians(-14), 3, "Y")) for y in (.40, .62)]
    o += [k.box((3.62, 0, 1.50), (.16, 1.52, .34), .05, 0, Matrix.Rotation(math.radians(-14), 3, "Y")), k.box((3.66, 0, 1.69), (.32, 1.50, .035), .015, SEAL), k.box((3.08, 0, 1.05), (.95, .30, .42), .03, DARK),
          k.box((3.10, 0, 1.268), (.80, .26, .012), .004, SEAL), k.box((2.70, 0, 2.20), (.62, .46, .09), .02, DARK)]
    for x, face in ((1.62, -1), (-.55, 1), (-1.55, 1)):          # troop seats
        for y in (-.66, -.22, .22, .66):
            o += [k.box((x, y, 1.12), (.40, .40, .035), .012, SEAL), k.box((x - face * .20, y, 1.50), (.03, .40, .62), .012, SEAL)]
            o += [k.cyl((x + dx, y + dy, .76), (x + dx, y + dy, 1.11), .010, seg=8, mat=BARE) for dx in (-.17, .17) for dy in (-.18, .18)]
    return o


def crew():
    """Two seated pilots: enough shape and colour break-up to read through the canopy."""
    o = []
    for s in (1, -1):
        x, y, z = 2.72, s * .50, 1.18
        t = Matrix.Rotation(math.radians(-7), 3, "Y")
        o += [k.ellipsoid((x - .10, y, z + .30), (.135, .205, .33), 24, 0, t), k.box((x - .02, y, z + .34), (.20, .34, .34), .07, DARK, t), k.ellipsoid((x - .05, y, z + .03), (.19, .20, .13), 20, 0)]
        hx, hz = x - .09, z + .80
        o += [k.ellipsoid((hx, y, hz), (.150, .128, .150), 28, SEAL), k.ellipsoid((hx + .055, y, hz + .005), (.115, .112, .080), 24, DARK), k.ellipsoid((hx + .06, y, hz - .075), (.075, .066, .072), 18, 0),
              k.cyl((hx, y, hz - .20), (hx, y, hz - .05), .055, seg=16), k.pipe([(hx + .06, y - s * .10, hz - .10), (hx + .15, y - s * .05, hz - .115), (hx + .16, y, hz - .115)], .006, 6, SEAL)]
        for e in (1, -1):
            hand = (3.05, y - e * .02, 1.33) if e == s else (2.92, y - s * .25, 1.16)
            sh, el = (x - .08, y + e * .22, z + .50), (x + .10, y + e * .27, z + .18)
            o += [k.pipe([sh, el, hand], .050, 14), k.ellipsoid(hand, (.05, .045, .05), 14, DARK), k.ellipsoid(sh, (.075, .075, .08), 16),
                  k.pipe([(x, y + e * .09, z + .02), (x + .42, y + e * .13, z + .08), (x + .60, y + e * .11, z - .32)], .072, 14), k.ellipsoid((x + .42, y + e * .13, z + .08), (.082, .080, .082), 14), k.box((x + .68, y + e * .11, z - .36), (.27, .10, .10), .035, SEAL)]
    return o
