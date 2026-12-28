"""AH-64E static airframe. Curves were traced from TM 1-1520-238-10 Figs 2-2 to 2-4 and fitted to the shared spec.

Frame and face material indices are the same as for the UH-60M (see common/shapes.py).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from common import kit as k
from common.shapes import BARE, DARK, GREEN, INTERIOR, RED, SEAL, WHITE, blade_antenna, body_loft, pilot, seat

# ---------------------------------------------------------------- fuselage: an eight-cornered section, corner by corner
#  x,     top z, w    sill z, w   side z, w   belly z, w
ST = np.array([
    (4.45, 1.93, .20, 1.76, .36, 1.52, .38, 1.36, .18), (4.24, 2.04, .27, 1.84, .47, 1.50, .49, 1.265, .24), (3.92, 2.12, .31, 1.84, .56, 1.46, .58, 1.19, .29),
    (3.62, 2.19, .33, 1.82, .60, 1.44, .62, 1.14, .32), (3.32, 2.475, .32, 1.86, .63, 1.42, .64, 1.115, .34), (2.70, 2.72, .32, 1.96, .65, 1.38, .65, 1.07, .36),
    (2.27, 2.895, .33, 2.06, .65, 1.34, .65, 1.03, .38), (1.84, 2.96, .35, 2.14, .65, 1.30, .65, .985, .38), (1.20, 2.96, .42, 2.24, .65, 1.28, .65, .945, .40),
    (.90, 2.88, .56, 2.52, .65, 1.28, .65, .925, .42), (-.50, 2.84, .56, 2.52, .65, 1.24, .65, .79, .42), (-1.80, 2.55, .48, 2.20, .64, 1.20, .64, .695, .40),
    (-2.60, 2.12, .38, 1.80, .61, 1.15, .60, .67, .38), (-3.45, 1.71, .27, 1.44, .50, 1.04, .51, .66, .33), (-4.30, 1.57, .22, 1.36, .43, 1.00, .44, .655, .28),
    (-6.10, 1.36, .17, 1.19, .33, .90, .34, .63, .21), (-7.80, 1.17, .13, 1.02, .24, .80, .25, .57, .16), (-8.80, 1.05, .09, .95, .165, .75, .17, .54, .11)])
CANOPY = (1.20, 3.62)          # stations between which the skin is flat panels rather than curves
TAIL_X = -3.45
TADS_SWEEP = .515             # radius kept clear around the targeting turret


def _st(x):
    c = ST[::-1]
    f = (lambda j: float(np.interp(x, c[:, 0], c[:, j]))) if CANOPY[0] <= x <= CANOPY[1] else (lambda j: float(k.pchip(c[:, 0], c[:, j], x)))
    return [f(j) for j in range(1, 9)]


def _soft(poly, ds, seg=5, mid=3):
    """Round every corner with the same number of points, so sections always loft one to one."""
    p, n, out = [np.array(q, float) for q in poly], len(poly), []
    lim = lambda i, j: .45 * np.linalg.norm(p[i] - p[j])
    ends = []
    for i in range(n):
        a, b = p[i - 1] - p[i], p[(i + 1) % n] - p[i]
        ends.append((p[i] + a / np.linalg.norm(a) * min(ds[i], lim(i, i - 1)), p[i] + b / np.linalg.norm(b) * min(ds[i], lim(i, (i + 1) % n))))
    for i in range(n):
        (s, e), nxt = ends[i], ends[(i + 1) % n][0]
        out += [tuple(s * (1 - t) ** 2 + p[i] * 2 * t * (1 - t) + e * t * t) for t in np.linspace(0, 1, seg + 1)]
        out += [tuple(e + (nxt - e) * t) for t in np.linspace(0, 1, mid + 2)[1:-1]]
    return out


def section(x, off=0.0):
    zt, wt, zs, ws, zl, wl, zb, wb = _st(x)
    zt, zs, zl, zb = zt + off, zs + .35 * off, zl - .35 * off, zb - off
    wt, ws, wl, wb = wt + .6 * off, ws + off, wl + off, wb + .6 * off
    c = [(wt, zt), (-wt, zt), (-ws, zs), (-wl, zl), (-wb, zb), (wb, zb), (wl, zl), (ws, zs)]
    d = [.07, .07, .16, .20, .16, .16, .20, .16]
    return [(x, y, z) for y, z in _soft(c, d)]


def hull(x0, x1, off=0.0, mat=0, step=.07):
    xs = set(np.linspace(x0, x1, max(3, int((x0 - x1) / step))))
    for kx in (3.62, 3.32, 2.70, 2.27, 1.84, 1.20):      # tight stations either side of each canopy frame keep the panels flat
        for e in (-.012, .012):
            if x1 < kx + e < x0:
                xs = {x for x in xs if abs(x - kx) > .03 or abs(abs(x - kx) - .012) < 1e-6} | {kx + e}
    return k.loft([section(x, off) for x in sorted(xs, reverse=True)], mat, name="hull")


def hull_y(x, z, off=0.0):
    """Half-width of the skin at height z."""
    s = np.array([(p[1], p[2]) for p in section(x, off)])
    best = 0
    for a, b in zip(s, np.roll(s, -1, 0)):
        if (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]:
            best = max(best, a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return best


# ---------------------------------------------------------------- openings
FRONT_PANE = [(3.545, 1.875), (3.545, 2.12), (3.31, 2.345), (2.72, 2.60), (2.335, 2.76), (2.335, 2.27), (3.14, 1.89)]
REAR_PANE = [(2.205, 2.80), (1.84, 2.86), (1.13, 2.86), (1.13, 2.70), (1.53, 2.23), (2.205, 2.15)]
TOP_PANES = [((3.585, 3.355), .265), ((3.275, 2.335), .265), ((2.205, 1.43), .285)]


def side_cut(poly, r, s, grow=0.0):
    p = k.round_poly(k.offset_poly(poly, grow) if grow else poly, max(r + grow, .001))
    return k.prism(p, "xz", *((.20, 1.4) if s > 0 else (-1.4, -.20)))


def top_cut(span, hw, grow=0.0):
    x1, x0 = span
    return k.prism(k.round_poly([(x1 + grow, hw + grow), (x0 - grow, hw + grow), (x0 - grow, -hw - grow), (x1 + grow, -hw - grow)], .03 + grow), "xy", 1.95, 3.3)


def glazing():
    out = [lambda g, a=a, w=w: top_cut(a, w, g) for a, w in TOP_PANES]
    for s in (1, -1):
        out += [lambda g, s=s: side_cut(FRONT_PANE, .05, s, g), lambda g, s=s: side_cut(REAR_PANE, .06, s, g)]
    return out


def paint(ob, mat):
    for f in ob.data.polygons:
        f.material_index = mat
    return ob


def grooves(shell, x0, x1, bands, width=.007, depth=.010):
    """Cut thin panel gaps. bands: functions of a grow distance that return a cutter solid."""
    skin = k.boolean(hull(x0, x1, .02), hull(x0 - .02, x1 - .2, -depth))
    for make in bands:
        k.boolean(shell, k.boolean(k.copy(skin), k.boolean(make(width / 2), make(-width / 2)), "INTERSECT"))
    k.delete(skin)
    return shell


def rect(x0, x1, z0, z1):
    return [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]


def ring(x):
    return lambda g: k.box((x, 0, 1.7), (.05 + 2 * g, 4, 4))


def fuselage(ac):
    shell = k.boolean(hull(4.45, TAIL_X), hull(3.655, 1.03, -.040, INTERIOR))
    ty, py = ac.head("tads_yaw"), ac.head("pnvs_yaw")
    # Scoop behind the targeting turret so its barrels can swing 120 degrees, and a flat for the night-vision turret
    k.boolean(shell, k.cyl((ty[0], 0, 1.315), (ty[0], 0, 1.90), TADS_SWEEP, seg=96, bev=0, mat=0))
    k.boolean(shell, k.cyl((py[0], 0, 1.925), (py[0], 0, 2.4), .245, seg=64, bev=0, mat=0))
    skin = k.boolean(hull(3.70, .95, -.010), hull(3.66, .90, -.021))
    lip = k.boolean(hull(3.70, .95, .007), hull(3.66, .90, -.028))
    glass, trims = [], []
    for make in glazing():
        glass.append(k.boolean(k.copy(skin), make(.004), "INTERSECT"))
        trims.append(paint(k.boolean(k.copy(lip), k.boolean(make(.022), make(0)), "INTERSECT"), 0))
        k.boolean(shell, make(0))
    k.delete(skin), k.delete(lip)
    side = lambda poly, r: [lambda g, s=s: side_cut(poly, r, s, g) for s in (1, -1)]
    grooves(shell, 4.449, TAIL_X, [ring(4.18), ring(.62), ring(-1.02), ring(-2.72),
            *side(rect(-2.62, -1.92, .90, 1.52), .07), *side(rect(-3.36, -2.86, .88, 1.24), .06), *side(rect(-.02, .44, 2.12, 2.50), .04), *side(rect(3.95, 4.14, 1.72, 1.92), .04)])
    parts = [shell, *trims]
    for s in (1, -1):
        parts += side_details(s)
    return parts + nose_and_belly(ac) + lights(ac, {"searchlight"}), glass


def handle(x, y, z, s, h=.09, along="z"):
    a = (0, h) if along == "z" else (h, 0)
    q = lambda t, out: (x + a[0] * t, s * (y + out), z + a[1] * t)
    return k.pipe([q(-1, -.012), q(-.85, .038), q(.85, .038), q(1, -.012)], .008, 8, DARK)


def side_details(s):
    o = []
    for x, z in ((3.02, 1.76), (1.92, 2.02)):            # canopy door latches
        o.append(k.box((x, s * (hull_y(x, z) + .010), z), (.13, .022, .032), .008, DARK))
    for x, z in ((.82, 1.95), (.82, 2.45), (-3.05, 1.42), (-1.30, 1.75)):
        o.append(handle(x, hull_y(x, z), z, s))
    for x in (3.44, 2.95, 2.52, 2.05, 1.70, 1.36):       # canopy hinges along the roof edge
        zt, wt = _st(x)[:2]
        o.append(k.box((x, s * (wt + .012), zt - .015), (.075, .035, .028), .008, DARK))
    # Cockpit air vent grille, fuel cap, static port, hoist points
    for i in range(6):          # each slat follows the skin at its own height
        z = 2.20 + i * .045
        ya, yb = hull_y(1.08, z), hull_y(.92, z)
        o.append(k.box((1.0, s * ((ya + yb) / 2 + .003), z), (math.hypot(.16, ya - yb), .018, .022), .004, DARK, Matrix.Rotation(s * math.atan2(ya - yb, .16), 3, "Z")))
    for x, z, r in ((-.72, 1.62, .06), (4.02, 1.55, .022), (.25, 1.70, .035)):
        yy = hull_y(x, z)
        o.append(k.cyl((x, s * (yy - .02), z), (x, s * (yy + .007), z), r, mat=DARK, seg=28))
    # Missile-warning sensors by the tail joint and under the nose, countermeasure dispenser
    yy = hull_y(-3.0, 1.33)
    o += [k.cyl((-3.10, s * (yy - .05), 1.36), (-3.20, s * (yy + .10), 1.38), .055, .048, mat=DARK, bev=.012), k.cyl((4.15, s * .46, 1.42), (4.24, s * .56, 1.40), .045, .040, mat=DARK, bev=.010)]
    # Upper half of the main gear shock strut
    o += [k.cyl((1.50, s * .62, 1.12), (1.36, s * .775, .74), .050, bev=.01), k.cyl((1.367, s * .768, .76), (1.352, s * .784, .72), .058, mat=DARK), k.box((1.52, s * .60, 1.06), (.18, .16, .14), .03)]
    return o


def cutter_blade(x, z, up, h=.30, lean=.12, c=.10):
    """Wire-strike cutter: a thin raked blade."""
    return k.loft([[(x, y, z), (x + c, y, z), (x + c - lean, y, z + up * h), (x - lean, y, z + up * h)] for y in (-.011, .011)], DARK)


def nose_and_belly(ac):
    o = [cutter_blade(3.72, 2.12, 1, .26, .10), cutter_blade(3.30, 1.14, -1, .24, -.16), cutter_blade(1.42, 2.93, 1, .32, .16)]
    # Shelf and collar that carry the pilot's night-vision turret above the targeting turret
    p = Vector(ac.head("pnvs_yaw"))
    o += [k.loft([[(x, y, z) for y, z in _soft([(w, 1.92), (-w, 1.92), (-w, zb), (w, zb)], [.012] * 4, 4, 1)] for x, w, zb in ((4.36, .27, 1.888), (4.52, .24, 1.888), (4.66, .19, 1.888), (4.74, .11, 1.890))]),
          k.lathe([(0, 1.888), (.217, 1.888), (.225, 1.896), (.225, 1.915), (.215, 1.925), (0, 1.925)], (p.x, 0, 0), (0, 0, 1), 44, 0)]
    o += [k.box((3.90, y, 2.125), (.20, .16, .012), .004, DARK) for y in (.17, -.17)]
    # Windscreen wiper
    o += [k.cyl((3.60, .0, 2.20), (3.60, .0, 2.245), .02, mat=DARK), k.pipe([(3.60, 0, 2.24), (3.47, .10, 2.355), (3.36, .14, 2.46)], .007, 6, DARK)]
    # Belly: Doppler fairing, blade antennas, tie-downs
    o += [body_loft([(-2.10, 0, .70, .10, .05, .02, 2.4, 2.4), (-2.45, 0, .70, .20, .05, .11, 2.6, 2.8), (-3.35, 0, .69, .20, .05, .125, 2.6, 2.8), (-3.85, 0, .69, .16, .05, .095, 2.5, 2.6), (-4.25, 0, .685, .06, .04, .04, 2.2, 2.2)], 40),
          blade_antenna(-1.55, 0, .72, .20, .20, -1), blade_antenna(1.0, 0, .95, .16, .18, -1)]
    return o


# ---------------------------------------------------------------- equipment bays on the lower forward fuselage
def avionics_bay(ac, s):
    hw = ac.dim("avionics_bay_width_e") / 2
    y0 = hw - .275
    row = lambda x, y, z, w, u, d, n: (x, s * y, z, w, u, d, n, n)
    b = body_loft([row(4.00, .58, 1.40, .02, .02, .02, 2), row(3.93, .60, 1.40, .075, .08, .09, 2.2), row(3.75, .67, 1.39, .15, .155, .165, 2.8), row(3.45, .755, 1.375, .225, .215, .22, 3.6),
                   row(3.10, y0, 1.365, .272, .25, .25, 4.6), row(2.70, y0, 1.36, .275, .258, .255, 5), row(1.30, y0, 1.345, .275, .262, .262, 5), row(1.00, y0 - .02, 1.345, .25, .25, .25, 4.4),
                   row(.70, .70, 1.345, .15, .20, .20, 3.4), row(.45, .62, 1.345, .05, .09, .09, 2.6)], 72)
    shrunk = k.copy(b)
    c = Vector((2.2, s * y0, 1.36))
    shrunk.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((1.05, .965, .965, 1)) @ Matrix.Translation(-c))
    outer = k.copy(b)
    outer.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((1.05, 1.05, 1.05, 1)) @ Matrix.Translation(-c))
    skin = k.boolean(outer, shrunk)
    for x0, x1 in ((3.02, 2.42), (2.34, 1.56), (1.48, .98)):      # hinged access doors
        band = k.boolean(side_cut(rect(x1, x0, 1.16, 1.565), .05, s, .0035), side_cut(rect(x1, x0, 1.16, 1.565), .05, s, -.0035))
        k.boolean(b, k.boolean(k.copy(skin), band, "INTERSECT"))
    k.delete(skin)
    o = [b]
    for x in (2.92, 2.54, 2.16, 1.74, 1.34, 1.12):
        o.append(k.box((x, s * (hw - .004), 1.20), (.055, .016, .028), .005, DARK))
    o += [handle(1.52, hw - .006, 1.40, s, .06), k.box((2.66, s * (hw - .16), 1.622), (.42, .16, .014), .005, DARK), k.box((1.90, s * (hw - .16), 1.622), (.42, .16, .014), .005, DARK)]
    return o


# ---------------------------------------------------------------- upper deck
def transmission_fairing(ac):
    d = body_loft([(1.40, 0, 2.86, .16, .06, .1, 2.4, 3), (1.34, 0, 2.84, .30, .19, .15, 2.6, 3), (1.20, 0, 2.80, .42, .315, .2, 3.0, 3), (.95, 0, 2.76, .50, .39, .25, 3.8, 3), (.5, 0, 2.74, .53, .40, .3, 4.4, 3),
                   (-.80, 0, 2.70, .53, .355, .3, 4.4, 3), (-1.25, 0, 2.62, .51, .345, .3, 4.0, 3), (-1.80, 0, 2.48, .47, .275, .35, 3.6, 3), (-2.45, 0, 2.28, .42, .32, .4, 3.4, 3), (-2.585, 0, 2.24, .40, .335, .4, 3.4, 3)], 80)
    k.boolean(d, k.cyl((0, 0, 2.86), (0, 0, 3.6), .36, seg=48, bev=0, mat=DARK))
    for x in (.60, -.62, -1.50, -2.20):
        inner = k.copy(d)
        inner.data.transform(Matrix.Translation((0, 0, 2.5)) @ Matrix.Diagonal((1, .982, .982, 1)) @ Matrix.Translation((0, 0, -2.5)))
        k.boolean(d, k.boolean(k.box((x, 0, 2.6), (.007, 3, 3)), inner))
    spine = body_loft([(-2.50, 0, 1.90, .34, .47, .3, 2.8, 3), (-2.75, 0, 1.85, .32, .44, .3, 2.7, 3), (-3.20, 0, 1.72, .25, .36, .2, 2.6, 3), (-3.60, 0, 1.62, .17, .31, .2, 2.6, 3), (TAIL_X - .5, 0, 1.55, .135, .30, .1, 2.8, 3)], 56)
    o = [d, spine]
    # Cooling-air scoop at the front, oil-cooler grilles, forward-facing antennas
    o += [k.ellipsoid((1.22, 0, 3.06), (.15, .13, .09), 24, DARK), blade_antenna(-1.05, 0, 3.00, .20, .22), blade_antenna(-2.95, 0, 2.20, .20, .24)]
    for s in (1, -1):
        for i in range(6):
            o.append(k.box((-1.62 - i * .075, s * (.468 - i * .004), 2.60 - i * .014), (.045, .025, .17), .006, DARK, Matrix.Rotation(math.radians(s * 5), 3, "Z")))
        o.append(handle(.30, .528, 2.95, s, .10, "x"))
    return o


NY, NZ = 1.0, 2.28        # engine nacelle centre


def engine(ac, s):
    """Cowl, inlet and exhaust for one side."""
    y = s * NY
    hw = ac.dim("nacelle_width") / 2 - NY
    cowl = body_loft([(-.38, y, NZ, hw - .065, .365, .365, 3.4, 3.4), (-.41, y, NZ, hw - .025, .405, .405, 3.6, 3.6), (-.50, y, NZ, hw, .43, .43, 4, 4), (-1.2, y, NZ, hw, .43, .43, 4.4, 4.4), (-1.88, y, NZ, hw, .42, .425, 4.4, 4.4)], 72)
    k.boolean(cowl, k.cyl((-.80, y, 2.34), (-.20, y, 2.34), .245, seg=48, bev=0, mat=DARK))
    for x in (-.86, -1.42):
        inner = body_loft([(x + .1, y, NZ, hw - .010, .420, .420, 4.4, 4.4), (x - .1, y, NZ, hw - .010, .420, .420, 4.4, 4.4)], 72)
        k.boolean(cowl, k.boolean(k.box((x, y, NZ), (.007, 1.2, 1.2)), inner))
    cowls = [cowl] + [k.box((x, s * (NY + hw + .002), z), (.075, .02, .03), .006, DARK) for x in (-.70, -1.05, -1.28, -1.60) for z in (2.02,)]
    cowls += [k.box((-1.14, s * (NY + hw - .002), 2.42), (.38, .018, .17), .008, DARK)] + [k.box((-1.14, s * (NY + hw + .008), 2.36 + i * .03), (.36, .012, .008), .002, 0) for i in range(5)]
    inlet = [k.lathe([(.245, -.20), (.245, 0), (.255, .03), (.275, .042), (.298, .034), (.306, .01), (.302, -.03)], (-.39, y, 2.34), (1, 0, 0), 48, 0),
             k.lathe([(0, 0), (.245, 0), (.245, .01), (0, .01)], (-.62, y, 2.34), (1, 0, 0), 48, SEAL),
             k.ellipsoid((-.31, y, 2.34), (.20, .150, .150), 32, 0), k.cyl((-.62, y, 2.34), (-.30, y, 2.34), .115, .145, seg=32),    # nose gearbox in the airflow
             k.cyl((-.26, s * .58, 2.36), (-.29, s * .92, 2.345), .085, .070, seg=24),                                              # drive shaft fairing
             k.lathe([(.075, 0), (.105, 0), (.105, .02), (.075, .02)], (-.265, s * .70, 2.354), (0, s, 0), 24, BARE)]
    for i in range(14):
        a = math.tau * i / 14
        inlet.append(k.box((-.56, y + .18 * math.cos(a), 2.34 + .18 * math.sin(a)), (.09, .010, .125), .003, 0, Matrix.Rotation(a - math.pi / 2, 3, "X") @ Matrix.Rotation(.35, 3, "Z")))
    # Infrared suppressor: a plenum feeding three tall ducts that fan outboard
    ex = [body_loft([(-1.885, y, NZ, hw - .006, .415, .42, 4.4, 4.4), (-1.96, y, NZ, hw - .004, .41, .41, 4.6, 4.6), (-2.10, y, NZ, hw - .02, .385, .385, 5, 5)], 72)]
    for j, (ya, yb, h) in enumerate(((.755, .800, .345), (1.00, 1.085, .335), (1.245, 1.365, .315))):
        rows = [(-2.04, ya, .112), (-2.20, ya + .006, .112), (-2.42, (ya + yb) / 2 + .004, .108), (-2.62, yb, .098), (-2.70, yb + (yb - ya) * .45, .092)]
        duct = body_loft([(x, s * yy, NZ + .01, w, h, h, 5, 5) for x, yy, w in rows], 48)
        lean = math.atan2(yb - ya, .30)
        bore = k.box((0, 0, 0), (.44, .150, 2 * h - .05), .03, SEAL)
        k.transform(bore, Matrix.Translation((-2.70, s * (yb + (yb - ya) * .30), NZ + .01)) @ Matrix.Rotation(-s * lean, 4, "Z"))
        ex.append(k.boolean(duct, bore))
        for i in range(4):          # turning vanes
            v = k.box((0, 0, 0), (.12, .15, .010), .003, 0)
            ex.append(k.transform(v, Matrix.Translation((-2.60, s * (yb + (yb - ya) * .05), NZ - .19 + i * .13)) @ Matrix.Rotation(-s * lean, 4, "Z")))
    return cowls, inlet, ex


# ---------------------------------------------------------------- tail
def tail_boom(ac):
    b = hull(TAIL_X - .004, -8.80)
    grooves(b, TAIL_X - .005, -8.79, [ring(-5.35), ring(-7.35)])
    spine = body_loft([(TAIL_X - .02, 0, 1.55, .15, .345, .1, 2.8, 3), (-4.3, 0, 1.50, .125, .29, .1, 2.8, 3), (-6.1, 0, 1.31, .115, .275, .1, 2.8, 3), (-7.75, 0, 1.13, .105, .26, .1, 2.8, 3)], 44)
    o = [b, spine, hull(TAIL_X + .03, TAIL_X - .03, -.008, DARK)]
    for x in (-4.35, -5.15, -5.95, -6.75, -7.4):         # shaft cover clamps
        z = float(np.interp(x, (-7.75, -6.1, -4.3), (1.13, 1.31, 1.50)))
        o.append(body_loft([(x + .025, 0, z, .125, .287, .05, 2.8, 3), (x - .025, 0, z, .125, .285, .05, 2.8, 3)], 44, DARK))
    for x, h in ((-4.75, .10), (-6.25, .10), (-7.05, .10)):
        o.append(blade_antenna(x, 0, _st(x)[6] + .02, h, .14, -1))
    # Countermeasure dispenser on the left, whip antenna standoffs on the right
    y = hull_y(-5.75, 1.05)
    o.append(k.box((-5.75, y + .02, 1.05), (.32, .11, .24), .012, DARK, Matrix.Rotation(math.radians(-4), 3, "Z")))
    o += [k.box((-5.86 + i * .056, y + .077 + i * .004, .97 + j * .054), (.040, .010, .040), .004, SEAL, Matrix.Rotation(math.radians(-4), 3, "Z")) for i in range(5) for j in range(4)]
    pts = [(x, -(hull_y(x, 1.10) + .08), 1.10) for x in np.linspace(-4.0, -7.2, 5)]
    o.append(k.pipe(pts, .010, 8, DARK))
    o += [k.cyl((p[0], p[1] + .11, p[2]), p, .009, mat=DARK) for p in pts]
    # Tail gear mounts
    o += [k.box((-8.80, 0, .80), (.10, .24, .16), .025), k.box((-8.81, 0, 1.02), (.10, .14, .10), .02)]
    return o + lights(ac, {"formation_3"})


FIN_LE = [(.95, -7.50), (1.38, -7.80), (1.87, -8.13), (2.90, -8.77), (3.41, -9.05), (3.71, -9.27)]
FIN_TE = [(.95, -8.72), (1.375, -8.95), (2.86, -9.79), (3.355, -9.985), (3.60, -9.95), (3.71, -9.90)]
FIN_T = [(.95, .30), (1.6, .29), (2.9, .24), (3.71, .17)]


def _fin(tab, z):
    return float(k.pchip(*zip(*tab), z))


def fin(ac):
    def sec(z, g=0.0):
        le, te = _fin(FIN_LE, z) + g, _fin(FIN_TE, z) - g
        t = _fin(FIN_T, z) + 2 * g
        return [(le + x, y, z) for x, y in k.airfoil(le - te, t / (le - te), n=26)]
    f = k.loft([sec(z) for z in np.linspace(.95, 3.665, 48)] + [sec(3.70, -.02), sec(3.712, -.06)])
    # Fixed trailing-edge panel joint
    line = k.loft([[(x + dx, y, z) for dx, y in ((-.0035, -.3), (.0035, -.3), (.0035, .3), (-.0035, .3))] for x, z in ((_fin(FIN_TE, 1.5) + .27, 1.5), (_fin(FIN_TE, 3.3) + .27, 3.3))])
    core = k.loft([sec(z, -.008) for z in np.linspace(.96, 3.70, 24)])
    k.boolean(f, k.boolean(line, core))
    o = [f, k.box((-8.90, 0, 1.19), (.30, .11, .13), .03), k.box((-9.62, 0, 3.60), (.10, .20, .05), .012, DARK)]
    return o + lights(ac, {"nav_tail", "formation_4"})


def intermediate_gearbox():
    return [body_loft([(-7.60, 0, 1.12, .115, .285, .1, 2.8, 3), (-7.78, 0, 1.12, .150, .34, .1, 2.6, 3), (-8.02, 0, 1.12, .165, .52, .1, 2.4, 3), (-8.22, 0, 1.12, .145, .72, .1, 2.3, 3), (-8.40, 0, 1.12, .10, .92, .1, 2.2, 3)], 48),
            k.box((-7.86, 0, 1.52), (.12, .13, .03), .010, DARK, Matrix.Rotation(math.radians(40), 3, "Y"))]


def tail_gearbox(ac):
    c = Vector(ac.head("tail_rotor_hub"))
    b = Vector((c.x, 0, c.z))
    o = [k.ellipsoid(b + Vector((0, .08, 0)), (.20, .16, .25), 32, 0, Matrix.Rotation(math.radians(30), 3, "Y")), k.lathe([(0, .10), (.155, .10), (.155, .20), (.115, .25), (.10, .40), (.085, .43), (0, .43)], b, (0, 1, 0), 36)]
    for i in range(8):
        t = math.tau * i / 8
        p = b + Vector((.135 * math.cos(t), .20, .135 * math.sin(t)))
        o.append(k.cyl(p, p + Vector((0, .022, 0)), .011, seg=8, mat=BARE, bev=.002))
    return o


# ---------------------------------------------------------------- wings and stores
WX, WZ = .43, 1.72


def stub_wing(ac, s):
    half, f = ac.dim("wing_span") / 2 - .036, k.airfoil(1, .175, n=20)
    span = np.concatenate([np.linspace(.56, half - .05, 22), [half - .018, half]])
    loops = []
    for y in span:
        t = (y - .56) / (half - .56)
        c, le = 1.15 - .18 * t, WX - .025 * t
        e = 1 if y < half - .04 else (.86 if y < half - .005 else .55)
        loops.append([(le - (1 - e) * .05 + x * (c - (1 - e) * .1), s * y, WZ + z * c * e) for x, z in f])
    w = k.loft(loops)
    for x0, x1, y0, y1 in ((.20, -.30, .85, 1.35), (.05, -.45, 1.88, 2.28)):    # top access panels
        ringb = lambda g: k.prism(k.round_poly(k.offset_poly([(x0, s * y0), (x0, s * y1), (x1, s * y1), (x1, s * y0)], g), .04), "xy", WZ, WZ + .2)
        core = k.copy(w)
        core.data.transform(Matrix.Translation((0, 0, -.007)))
        k.boolean(w, k.boolean(k.boolean(ringb(.003), ringb(-.003)), core))
    side = "left" if s > 0 else "right"
    return [w, k.box((.02, s * .665, WZ - .02), (1.10, .06, .24), .025)] + lights(ac, {f"nav_{side}", f"anticollision_{side}", "formation_1" if s > 0 else "formation_2"})


def pylon(ac, i):
    y = ac.dim("pylon_y")[i - 1]
    f = k.airfoil(1, .15, n=14)
    o = [k.loft([[(.33 - .10 * t + x * (.86 - .08 * t), y + yy * .86, z) for x, yy in f] for z, t in ((1.70, 0), (1.52, .4), (1.38, 1))]), k.box((-.06, y, 1.345), (.80, .105, .10), .022, DARK)]
    for dx in (-.24, .12):
        o += [k.box((-.06 + dx, y, 1.285), (.05, .19, .035), .008, DARK), k.box((-.06 + dx, y, 1.30), (.035, .035, .07), .006, BARE)]
    return o


def missile(x, y, z):
    """Hellfire: 1.63 m long, 0.178 m diameter."""
    r, L = .089, 1.63
    o = [k.lathe([(0, 0), (r * .80, 0), (r * .84, .012), (r, .03), (r, L - .20), (r * .97, L - .13), (r * .82, L - .065), (r * .56, L - .022), (r * .25, L - .003), (0, L)], (x - L, y, z), (1, 0, 0), 28, 0),
         k.lathe([(0, 0), (r * .60, 0), (r * .52, -.02), (0, -.02)], (x - L, y, z), (1, 0, 0), 20, SEAL), k.lathe([(r * .99, 0), (r * 1.012, 0), (r * 1.012, .05), (r * .99, .05)], (x - .42, y, z), (1, 0, 0), 28, DARK)]
    for i in range(4):
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(45 + 90 * i), 4, "X")
        for x0, x1, h in ((-1.24, -1.56, .072), (-.46, -.57, .045)):
            o.append(k.transform(k.loft([[(x0, t, r * .9), (x1, t, r * .9), (x1, t, r + h), (x0 - .55 * (x0 - x1), t, r + h)] for t in (-.004, .004)], DARK), m))
    return o


def hellfire_launcher(ac, i):
    y = ac.dim("pylon_y")[i - 1]
    o = [k.box((-.02, y, 1.20), (1.05, .11, .16), .02), k.box((-.05, y, 1.02), (.90, .05, .40), .012), k.box((-.42, y, 1.07), (.22, .16, .30), .02, SEAL)]
    for dy in (.165, -.165):
        for z in (1.215, .945):
            o += [k.box((.02, y + dy, z), (1.42, .055, .045), .010, DARK), k.box((-.02, y + dy / 2, z), (.12, abs(dy), .040), .010, DARK), k.box((-.36, y + dy / 2, z), (.12, abs(dy), .040), .010, DARK)]
            o += missile(.92, y + dy, z - .115)
    return o


def rocket_pod(ac, i):
    """M261 launcher: 19 tubes."""
    y, z, r, x0, L = ac.dim("pylon_y")[i - 1], 1.055, .203, .86, 1.65
    body = k.lathe([(0, 0), (r * .86, 0), (r, .05), (r, L - .05), (r * .97, L - .01), (r * .94, L), (0, L)], (x0 - L, y, z), (1, 0, 0), 56, 0)
    pts = [(0, 0)] + [(.0745 * math.cos(math.radians(60 * a)), .0745 * math.sin(math.radians(60 * a))) for a in range(6)] + [(.147 * math.cos(math.radians(30 * a + 15)), .147 * math.sin(math.radians(30 * a + 15))) for a in range(12)]
    tubes = k.join([k.cyl((x0 - .20, y + a, z + b), (x0 + .05, y + a, z + b), .0335, seg=20, bev=0, mat=SEAL) for a, b in pts], "tubes")
    k.boolean(body, tubes)
    o = [body]
    o += [k.cyl((x0 - .17, y + a, z + b), (x0 - .035, y + a, z + b), .030, .007, seg=16, bev=.002, mat=DARK) for a, b in pts]     # rocket noses
    o += [k.lathe([(r * .99, 0), (r * 1.02, 0), (r * 1.02, .03), (r * .99, .03)], (x, y, z), (1, 0, 0), 56, DARK) for x in (.40, -.36)]
    return o


# ---------------------------------------------------------------- mast-top equipment
def mast_static(ac):
    z = ac.head("main_rotor_hub")[2]
    return [k.cyl((0, 0, 2.80), (0, 0, z + .42), .085, seg=32, mat=0), k.lathe([(0, 0), (.13, 0), (.13, .03), (.10, .06), (.085, .16), (0, .16)], (0, 0, z + .26), (0, 0, 1), 32)]


def longbow_radome(ac):
    r, top, z0 = ac.dim("radome_diameter") / 2, ac.dim("height_with_radome"), 4.33
    h = top - z0
    dome = [(0, 0), (r * .55, 0), (r * .82, .035), (r * .95, .10), (r, .19), (r, .27), (r * .965, .36), (r * .86, .45), (r * .68, .525), (r * .42, .578), (r * .18, h - .004), (0, h)]
    o = [k.lathe(dome, (0, 0, z0), (0, 0, 1), 72, 0), k.lathe([(0, 0), (.16, 0), (.16, .10), (.20, .16), (.30, .30), (.31, .335), (0, .335)], (0, 0, 4.0), (0, 0, 1), 40, 0),
         k.lathe([(r * .994, 0), (r * 1.006, 0), (r * 1.006, .02), (r * .994, .02)], (0, 0, z0 + .215), (0, 0, 1), 72, DARK), k.box((-.24, 0, 4.17), (.22, .30, .22), .04)]
    return o


def air_data_sensor(ac):
    top = ac.dim("height_without_radome")
    o = [k.cyl((0, 0, 4.0), (0, 0, top - .03), .045, .030, 24), k.cyl((0, -.27, top - .04), (0, .27, top - .04), .013, seg=12), k.ellipsoid((0, 0, top - .035), (.05, .05, .035), 20)]
    return o + [k.cyl((-.05, s * .27, top - .04), (.06, s * .27, top - .04), .028, seg=16, mat=BARE) for s in (1, -1)]


# ---------------------------------------------------------------- lights
def lights(ac, names):
    """Housings and lenses at the light positions in the spec, which are lens centres."""
    col, o = {"red": RED, "green": GREEN, "white": WHITE, "red_white": RED}, []
    for n in sorted(names):
        l = ac.lights[n]
        x, y, z = l["pos"]
        c, s = col[l["color"]], 1 if y >= 0 else -1
        if l["kind"] == "nav" and y:
            o += [k.box((x, y - s * .030, z), (.13, .05, .055), .015, DARK), k.ellipsoid((x, y, z), (.045, .024, .022), 16, c)]
        elif l["kind"] == "nav":
            o += [k.box((x + .05, y, z), (.07, .05, .07), .012, DARK), k.ellipsoid((x, y, z), (.035, .022, .03), 16, c)]
        elif l["kind"] == "strobe":
            o += [k.cyl((x, y, z - .10), (x, y, z - .012), .045, mat=DARK, seg=24), k.lathe([(.038, -.012), (.037, .02), (.026, .042), (0, .050)], (x, y, z), (0, 0, 1), 24, c)]
        elif l["kind"] == "searchlight":
            o += [k.lathe([(0, -.10), (.09, -.10), (.09, .012), (.078, .012), (.078, 0), (0, 0)], (x, y, z), (0, 0, -1), 32, DARK), k.lathe([(0, .004), (.070, .002), (.074, -.006), (0, -.006)], (x, y, z), (0, 0, -1), 32, c)]
        else:
            o += [k.box((x, y, z - .010), (.36, .07, .014), .004, DARK), k.box((x, y, z), (.32, .045, .008), .003, c)]
    return o


# ---------------------------------------------------------------- cockpit
def interior():
    o = [k.box((2.94, 0, 1.235), (1.36, 1.10, .04), .01), k.box((1.62, 0, 1.47), (1.10, 1.14, .04), .01), k.box((2.20, 0, 1.64), (.05, 1.12, .84), .015), k.box((1.045, 0, 2.0), (.03, 1.12, 1.4), .01)]
    for x, z in ((2.78, 1.62), (1.60, 1.86)):
        o += seat(x, 0, z - .12)
    # Front cockpit: glareshield, two displays and the targeting grip; rear: panel over the blast shield
    for x, z, w in ((3.42, 1.98, .84), (2.22, 2.17, .86)):
        t = Matrix.Rotation(math.radians(-16), 3, "Y")
        o += [k.box((x, 0, z), (.15, w, .36), .04, 0, t), k.box((x + .02, 0, z + .195), (.26, w - .04, .03), .012, SEAL)]
        o += [k.box((x - .083, y, z + .01), (.015, .22, .22), .008, SEAL, t) for y in (.20, -.20)] + [k.box((x - .083, 0, z + .03), (.015, .10, .16), .006, DARK, t)]
        o += [k.box((x - .62, s * .46, z - .30), (.72, .14, .16), .02, DARK) for s in (1, -1)]
    o += [k.pipe([(3.05, 0, 1.28), (3.08, 0, 1.62), (3.11, 0, 1.78)], .015, 10, DARK), k.pipe([(1.88, 0, 1.52), (1.90, 0, 1.86), (1.93, 0, 2.02)], .015, 10, DARK)]
    return o


def crew():
    return pilot(2.78, 0, 1.62, 1) + pilot(1.60, 0, 1.86, 1)
