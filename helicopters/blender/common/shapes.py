"""Shapes both helicopters use: tapered bodies, antennas, seats, pilots, wheels, rotor discs.

Face material index: 0 part material, 1 interior, 2 seal black, 3 dark metal, 4 red lens, 5 green lens, 6 white lens, 7 bare metal.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from common import kit as k

INTERIOR, SEAL, DARK, RED, GREEN, WHITE, BARE = 1, 2, 3, 4, 5, 6, 7


def blade_antenna(x, y, z, h, c, up=1, mat=0):
    f = k.airfoil(1, .12, n=10)
    return k.loft([[(x + px * c * (1 - .35 * t) - .35 * h * t, y + pz * c, z + up * h * t) for px, pz in f] for t in (0, .5, .92, 1)], mat, name="antenna")


def body_loft(rows, count=64, mat=0, ycurve=1.0):
    """rows: (x, y_center, z_center, half_w, h_up, h_dn, n_up, n_dn), interpolated smoothly along x."""
    rows = np.array(rows, float)
    xs = np.linspace(rows[0, 0], rows[-1, 0], max(12, int(abs(rows[0, 0] - rows[-1, 0]) / .06)))
    cols = [k.pchip(rows[:, 0], rows[:, i], xs) for i in range(1, 8)]
    return k.loft([[(x, y0 + y, z) for y, z in k.section(hw, hu, hd, z0, nu, nd, count)] for x, y0, z0, hw, hu, hd, nu, nd in zip(xs, *cols)], mat)


def seat(x, y, z, armoured=True):
    o = [k.box((x, y, z + .06), (.46, .48, .12), .035, SEAL), k.box((x - .25, y, z + .46), (.10, .48, .82), .035, SEAL, Matrix.Rotation(math.radians(-9), 3, "Y")), k.box((x, y, z - .10), (.36, .34, .20), .02, DARK)]
    if armoured:
        o += [k.box((x - .02, y + e * .285, z + .30), (.50, .035, .50), .015, 0) for e in (1, -1)] + [k.box((x - .30, y, z + .52), (.035, .56, .96), .015, 0, Matrix.Rotation(math.radians(-9), 3, "Y"))]
    return o


def pilot(x, y, z, s=1):
    """One seated pilot at a seat reference point: enough shape and colour break-up to read through the canopy.

    s picks which hand holds the cyclic stick (1 = left-seat pose, -1 = right)."""
    o = []
    t = Matrix.Rotation(math.radians(-7), 3, "Y")
    o += [k.ellipsoid((x - .10, y, z + .30), (.135, .205, .33), 24, 0, t), k.box((x - .02, y, z + .34), (.20, .34, .34), .07, DARK, t), k.ellipsoid((x - .05, y, z + .03), (.19, .20, .13), 20, 0)]
    hx, hz = x - .09, z + .80
    o += [k.ellipsoid((hx, y, hz), (.150, .128, .150), 28, SEAL), k.ellipsoid((hx + .055, y, hz + .005), (.115, .112, .080), 24, DARK), k.ellipsoid((hx + .06, y, hz - .075), (.075, .066, .072), 18, 0),
          k.cyl((hx, y, hz - .20), (hx, y, hz - .05), .055, seg=16), k.pipe([(hx + .06, y - s * .10, hz - .10), (hx + .15, y - s * .05, hz - .115), (hx + .16, y, hz - .115)], .006, 6, SEAL)]
    for e in (1, -1):
        hand = (x + .33, y - e * .02, z + .15) if e == s else (x + .20, y - s * .25, z - .02)
        sh, el = (x - .08, y + e * .22, z + .50), (x + .10, y + e * .27, z + .18)
        o += [k.pipe([sh, el, hand], .050, 14), k.ellipsoid(hand, (.05, .045, .05), 14, DARK), k.ellipsoid(sh, (.075, .075, .08), 16),
              k.pipe([(x, y + e * .09, z + .02), (x + .42, y + e * .13, z + .08), (x + .60, y + e * .11, z - .32)], .072, 14), k.ellipsoid((x + .42, y + e * .13, z + .08), (.082, .080, .082), 14), k.box((x + .68, y + e * .11, z - .36), (.27, .10, .10), .035, SEAL)]
    return o


def basis(d, up):
    """Matrix mapping local (x along d, z along up) to aircraft space."""
    x, z = Vector(d).normalized(), Vector(up).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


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


def blur_disc(center, axis, r0, r1, seg=96):
    """Flat annulus with UVs added later: u = radius, v = azimuth."""
    c, a = Vector(center), Vector(axis)
    u, w, _ = k._frame(a)
    ring = lambda r: [c + (u * math.cos(t) + w * math.sin(t)) * r for t in np.linspace(0, math.tau, seg, endpoint=False)]
    return [k.loft([ring(r0), ring((r0 + r1) / 2), ring(r1)], cap=False)]
