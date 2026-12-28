"""AH-64E panel lines, rivets and markings. Positions are metres in the shared aircraft frame."""
import numpy as np

from common import livery as L
from common.canvas import BLACK, fbm, lin, smooth

MOUTHS = [(-2.70, s * y, 2.29) for s in (1, -1) for y in (.80, 1.10, 1.38)]


def rect(x0, x1, z0, z1):
    return [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]


def paint(c):
    side = lambda P, N: np.abs(N[:, 1]) > .45
    flat = lambda P, N: np.abs(N[:, 2]) > .5
    f = c.at("fuselage", mat="paint_*")
    fs = c.at("fuselage", mat="paint_*", where=side)
    mid = c.at("fuselage", mat="paint_*", where=lambda P, N: P[:, 0] < 1.0)
    c.plane(mid, "x", [-.46, -1.75], rivets=.042)
    c.plane(mid, "x", [.90, .08, -.74, -1.38, -2.10, -2.42, -3.06], seam=False, rivets=.05)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: P[:, 0] > 3.6), "x", [3.70], rivets=.045)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: side(P, N) & (P[:, 0] < .95)), "z", [1.66, 2.02], rivets=.045)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: side(P, N) & (P[:, 0] > .95) & (P[:, 0] < 3.6)), "z", [1.70], rivets=.045)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: N[:, 2] < -.6), "y", [.20, -.20], rivets=.05)
    c.cells(f, "x", [4.18, 3.70, .62, -.46, -1.02, -1.75, -2.72])
    c.outline(fs, rect(-1.70, -1.10, .92, 1.46), rivets=.07)
    c.outline(fs, rect(-.96, -.52, .95, 1.40), rivets=.07)
    c.outline(fs, rect(.50, .86, 1.74, 2.44), rivets=.06)
    c.outline(fs, rect(-3.36, -2.80, 1.36, 1.62), rivets=.06)
    a = c.at("avionics_bay_?", mat="paint_*", where=side)
    c.plane(c.at("avionics_bay_?", mat="paint_*", where=lambda P, N: P[:, 0] > 3.0), "x", [3.32, 3.70], rivets=.045)
    c.plane(a, "x", [2.98, 2.46, 2.30, 1.60, 1.44], seam=False, rivets=.06)
    c.cells(c.at("avionics_bay_?", mat="paint_*"), "x", [3.32, 2.38, 1.52])
    # Upper deck and engines
    t = c.at("transmission_fairing", mat="paint_*")
    c.plane(t, "x", [1.02, 0.02, -1.05, -1.95, -2.92, -3.30], rivets=.05)
    c.plane(c.at("transmission_fairing", mat="paint_*", where=lambda P, N: N[:, 2] > .6), "y", [.24, -.24], rivets=.055)
    c.cells(t, "x", [1.02, .60, .02, -.62, -1.05, -1.50, -1.95, -2.20])
    e = c.at("engine_cowl_?", mat="paint_*")
    c.plane(e, "x", [-.60, -1.70], rivets=.045)
    c.plane(c.at("engine_cowl_?", mat="paint_*", where=side), "z", [2.10, 2.56], rivets=.06)
    c.cells(e, "x", [-.60, -.86, -1.42, -1.70])
    # Tail
    b = c.at("tail_boom", mat="paint_*")
    c.plane(b, "x", [-4.10, -6.35], rivets=.04)
    c.plane(b, "x", [-3.78, -4.70, -5.02, -5.68, -6.02, -6.70, -7.02, -7.70, -8.10, -8.50], seam=False, rivets=.04)
    c.plane(c.at("tail_boom", mat="paint_*", where=side), "z", [.80], rivets=.045)
    c.cells(b, "x", [-4.10, -5.35, -6.35, -7.35])
    n = c.at("fin", mat="paint_*", where=side)
    c.plane(n, "z", [1.55, 2.10, 2.65, 3.30], rivets=.045)
    c.plane(n, "z", [1.82, 2.38, 2.96], seam=False, rivets=.05)
    c.cells(n, "z", [1.55, 2.10, 2.65, 3.30])
    s = c.at("stabilator", mat="paint_*", where=flat)
    c.plane(s, "y", [-1.40, -.90, -.36, .36, .90, 1.40], rivets=.045)
    c.plane(s, "x", [-8.86, -9.30], seam=False, rivets=.05)
    # Wings and stores
    w = c.at("stub_wing_?", mat="paint_*", where=flat)
    c.plane(w, "y", [.80, 1.60, 2.36, -.80, -1.60, -2.36], rivets=.042)
    c.plane(w, "x", [.18, -.36], seam=False, rivets=.045)
    r = c.at("rocket_pod_?", mat="paint_*")
    c.plane(r, "x", [.02, -.68], rivets=.05)
    c.text(r, "2.75 IN", (.20, 1.06), .045, "left"), c.text(r, "2.75 IN", (.20, 1.06), .045, "right")
    for y0 in (1.71, -1.71):              # Hellfire bodies with their live-round colour bands
        for y in (y0 + .165, y0 - .165):
            for z in (1.10, .83):
                i = c.at("hellfire_launcher_?", where=lambda P, N: np.hypot(P[:, 1] - y, P[:, 2] - z) < .0905)
                if len(i):
                    x = c.P[i, 0]
                    c.blend(i, lin("30322a"), .92 * (x < .66), .55)
                    c.blend(i, lin("191a19"), .9 * (x >= .66), .30)
                    c.blend(i, L.YELLOW, .85 * ((x > .28) & (x < .315)), .55)
                    c.blend(i, L.BROWN, .9 * ((x > -.24) & (x < -.205)), .55)
                    c.line[i] = np.minimum.reduce([c.line[i], np.abs(x - .66), np.abs(x + .05)])
    # Turrets and radar
    c.plane(c.at("longbow_radome", mat="paint_*"), "z", [4.62], rivets=0)

    for v in ("left", "right"):
        c.text(b, "UNITED STATES ARMY", (-4.62, .96 if v == "left" else .93), .135, v)
        c.text(n, "27045", (-8.86, 2.32), .15, v)
        c.text(b, ["DANGER", "KEEP CLEAR OF", "TAIL ROTOR"], (-7.62, .92), .032, v, L.WARN)
        c.text(fs, "RESCUE >" if v == "right" else "< RESCUE", (1.38, 1.90), .036, v, L.YELLOW)
        c.text(fs, ["CANOPY JETTISON", "BREAK GLASS - PULL"], (2.62, 1.79), .017, v)
        c.text(a, ["AVIONICS BAY", "NO HANDHOLD"], (2.72, 1.50), .020, v)
        c.text(a, ["COOLING AIR", "KEEP CLEAR"], (1.95, 1.50), .020, v)
        c.text(e, ["NO", "STEP"], (-1.56, 2.30), .045, v)
        c.text(e, ["OIL LEVEL", "CHECK DAILY"], (-.72, 2.32), .016, v)
        c.text(fs, ["HYDRAULIC", "GROUND TEST"], (-1.40, 1.36), .020, v)
    c.text(fs, ["FUEL JP-8", "PRESSURE 55 PSI"], (-.72, 1.76), .022, "left")
    for y in (1.62, -1.62):
        c.text(w, "NO STEP", (.06, y * .80), .06, "top")
    for y in (1.12, -1.12):
        c.text(s, "NO STEP", (-9.10, y), .06, "top")
    # Cockpit
    for x0, z in ((3.25, 1.99), (2.05, 2.18)):
        i = c.at("interior", mat="seal_black", where=lambda P, N: (np.abs(P[:, 0] - x0 - .08) < .09) & (N[:, 0] < -.7))
        for y, k in ((.20, 1 if x0 > 3 else 0), (-.20, 2 if x0 > 3 else 1)):
            c.image(i, L.screen(k), (y, z), (.19, .19), "aft", glow=1.0)
    L.crew(c)


def late(c):
    L.blades(c, (.16, .995), (.30, .99))
    L.wheels(c)
    for s in (1, -1):
        c.soot(c.at("tail_boom", "fuselage", "transmission_fairing", "fin", mat="paint_*"), (-2.70, s * .70, 1.95), 3.4, .40, .55)
        for y in (.80, 1.10, 1.38):
            c.soot(c.at("exhaust_*"), (-2.45, s * y, 2.29), .5, .30, .6)
    i = c.at("gun_m230", where=lambda P, N: P[:, 0] > 3.6)       # heat-blued, sooty muzzle
    c.blend(i, lin("201d1c"), .7, .55)
    if len(i):
        c.heat[i] = .75
    i = c.at("stub_wing_?", "avionics_bay_?", mat="paint_*", where=lambda P, N: N[:, 2] > .6)      # boot scuffs where crews climb
    if len(i):
        c.blend(i, lin("6a6a5c"), .14 * smooth(.45, .80, fbm(c.P[i], 22, 5, 70)), .5)
    L.heat(c, MOUTHS, (.6, 1.8))
