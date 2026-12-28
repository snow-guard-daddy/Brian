"""UH-60M panel lines, rivets and markings. Positions are metres in the shared aircraft frame."""
import numpy as np

from common import livery as L
from common.canvas import BLACK, lin

MOUTHS = [(-3.0, 1.30, 2.475), (-3.0, -1.30, 2.475)]


def rect(x0, x1, z0, z1):
    return [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]


def paint(c):
    side = lambda P, N: np.abs(N[:, 1]) > .45
    top = lambda P, N: N[:, 2] > .5
    f, painted = c.at("fuselage", mat="paint_*"), lambda P, N: P[:, 0] < 2.30
    fs, ft = c.at("fuselage", mat="paint_*", where=side), c.at("fuselage", mat="paint_*", where=top)
    aft = c.at("fuselage", mat="paint_*", where=painted)
    frames = [1.17, -.93, -1.98, -2.82]
    c.plane(aft, "x", frames)
    c.plane(aft, "x", [2.22, .70, .22, -.26, -1.46, -2.42, -3.22], seam=False, rivets=.055)
    c.cells(f, "x", frames + [2.42, 4.1])
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: side(P, N) & (P[:, 0] < 2.40)), "z", [.93, 2.19], rivets=.045)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: (np.abs(N[:, 2]) > .6) & (P[:, 0] < 2.2)), "y", [.42, -.42], rivets=.05)
    c.plane(c.at("fuselage", mat="paint_*", where=lambda P, N: P[:, 0] > 3.6), "x", [3.78], rivets=.05)
    c.outline(fs, rect(-2.72, -2.08, 1.05, 1.62), rivets=.075)
    c.outline(fs, rect(-3.46, -2.94, 1.20, 1.60), rivets=.075)
    c.outline(fs, rect(-1.86, -1.05, .98, 1.26), rivets=.06)
    c.outline(ft, [(1.05, -.30), (1.05, .30), (.40, .30), (.40, -.30)], "top", rivets=.06)
    d = c.at("cabin_door_?", mat="paint_*", where=side)
    c.plane(d, "x", [.90, .16, -.68], seam=False, rivets=.045)
    c.plane(d, "z", [.95, 1.30, 2.14], seam=False, rivets=.045)
    # Upper deck and engines
    t = c.at("transmission_fairing", mat="paint_*")
    c.plane(t, "x", [1.90, .45, -.45, -2.05, -2.90, -3.70], rivets=.05)
    c.plane(c.at("transmission_fairing", mat="paint_*", where=top), "y", [.34, -.34], rivets=.055)
    c.cells(t, "x", [1.90, 1.12, .45, -.45, -1.25, -2.05, -2.90, -3.70])
    e = c.at("engine_cowl_?", mat="paint_*")
    c.plane(e, "x", [-.33, -1.30], rivets=.05)
    c.plane(c.at("engine_cowl_?", mat="paint_*", where=side), "z", [2.50], rivets=.07)
    c.cells(e, "x", [.12, -.33, -.78, -1.30])
    # Tail
    b = c.at("tail_boom", mat="paint_*")
    bays = [-4.30, -4.95, -5.60, -6.25, -6.90, -7.50]
    c.plane(b, "x", bays[::2] , rivets=.04)
    c.plane(b, "x", bays[1::2], seam=False, rivets=.04)
    c.plane(c.at("tail_boom", mat="paint_*", where=side), "z", [1.58], rivets=.045)
    c.plane(c.at("tail_boom", mat="paint_*", where=side), "z", [.92, 1.24], seam=False, rivets=.055)
    c.cells(b, "x", bays[::2])
    p = c.at("tail_pylon", mat="paint_*", where=side)
    c.plane(p, "z", [1.75, 2.35, 2.95, 3.55], rivets=.045)
    c.plane(p, "z", [2.05, 2.65, 3.25], seam=False, rivets=.05)
    c.cells(p, "z", [1.75, 2.35, 2.95, 3.55])
    s = c.at("stabilator", mat="paint_*", where=lambda P, N: np.abs(N[:, 2]) > .5)
    c.plane(s, "y", [-1.75, -1.10, -.45, .45, 1.10, 1.75], rivets=.045)
    c.plane(s, "x", [-9.05, -9.55], seam=False, rivets=.05)
    w = c.at("esss_wing_?", mat="paint_*", where=lambda P, N: np.abs(N[:, 2]) > .4)
    c.plane(w, "y", [1.5, 2.1, 2.7, -1.5, -2.1, -2.7], rivets=.04)

    # Markings: low-visibility black, as on current US Army aircraft. The serial is invented.
    for v in ("left", "right"):
        c.text(b, "UNITED STATES ARMY", (-6.30, 1.045), .19, v)
        c.text(p, "26714", (-9.47, 2.62), .17, v)
        c.text(fs, "RESCUE >" if v == "right" else "< RESCUE", (1.80, 1.02), .040, v, L.YELLOW)
        c.text(p, ["DANGER", "KEEP CLEAR OF", "TAIL ROTOR"], (-8.36, 1.45), .038, v, L.WARN)
        c.text(c.at("cabin_door_?", mat="paint_*"), ["TO OPEN", "TURN HANDLE", "SLIDE AFT"], (.66, 1.12), .022, v)
        c.text(fs, ["EXTERNAL POWER", "28 V DC  115 V AC"], (-1.46, 1.12), .020, v)
        c.text(fs, ["HYDRAULIC", "SERVICE"], (-2.40, 1.34), .024, v)
        c.text(e, ["NO", "STEP"], (-.55, 2.62), .05, v)
        c.text(e, ["OIL LEVEL", "CHECK DAILY"], (.02, 2.42), .018, v)
    c.text(c.at("fuselage", mat="paint_*"), ["FUEL JP-8", "USABLE 360 GAL"], (-2.40, 1.90), .024, "left")
    for y in (1.45, -1.45):
        c.text(s, "NO STEP", (-9.32, y), .07, "top")
    for y in (.85, -.85):
        c.text(ft, "NO STEP", (.95, y), .05, "top")
    # Cockpit
    i = c.at("interior", mat="seal_black", where=lambda P, N: (P[:, 0] > 3.4) & (N[:, 0] < -.7))
    for y, k in ((.62, 0), (.40, 1), (-.40, 2), (-.62, 0)):
        c.image(i, L.screen(k), (y, 1.52), (.155, .20), "aft", glow=1.0)
    L.crew(c)


def late(c):
    L.blades(c, (.20, .995), (.22, .99))
    L.wheels(c)
    for m in MOUTHS:
        s = 1 if m[1] > 0 else -1
        c.soot(c.at("tail_boom", "fuselage", "transmission_fairing", "tail_pylon", mat="paint_*"), (m[0], m[1] - s * .25, m[2] - .25), 3.2, .42, .55)
        c.soot(c.at("exhaust_*"), (m[0] + .35, m[1], m[2]), .8, .38, .75)
    c.soot(c.at("apu_exhaust"), tuple(c.P[c.at("apu_exhaust")].mean(0)) if len(c.at("apu_exhaust")) else (0, 0, 0), .5, .2, .6)
    L.heat(c, MOUTHS, (-.4, 1.6))
