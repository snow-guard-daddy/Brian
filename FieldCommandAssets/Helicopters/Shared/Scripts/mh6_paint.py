"""Paint for the MH-6's own kit. The airframe's sets belong to the shared Little Bird."""
import numpy as np

import mh6 as M


def paint(c):
    from fc.canvas import WHITE_INK, YELLOW_INK, fbm, lin, smooth
    i = c.at("Bench_Left", "Bench_Right", mat="metal_dark", where=lambda P, N: (N[:, 2] > .8) & (P[:, 2] > .80) & (P[:, 2] < .825))
    q = c.P[i]
    c.h[i] += .0005 * smooth(.4, .6, fbm(q, 260, 2, 61))                    # grit in the non-slip paint
    c.rough[i] = .9
    for side, s in M.SIDES.items():
        for w, x in M.SEATS.items():
            c.text(c.at(f"Bench_{side}", mat="metal_dark"), ["MAX 2 MEN  450 LB" if w == "Front" else "ATTACH LANYARD"], (x, .7875), .012, side.lower(), colour=WHITE_INK) if False else None
        c.text(c.at(f"Armor_{side}", mat="paint"), ["REMOVE BEFORE", "CLOSING DOOR"], (.54, .955), .018, side.lower())
        c.outline(c.at(f"Armor_{side}", mat="paint"), [(.17, .875), (.17, 1.18), (.31, 1.25), (.70, 1.25), (.89, 1.13), (.91, .92), (.82, .875)], rivets=.070, inset=0, tone=False)
    c.text(c.at("Rope_Bar", mat="paint"), ["FAST ROPE", "1500 LB"], (-.38, .84), .012, "top", colour=YELLOW_INK)
    # cushions: stitched channels
    i = c.at("Bench_*", mat="cushion", where=lambda P, N: N[:, 2] > .3)
    for x in M.SEATS.values():
        for dx in (-.11, 0, .11):
            j = i[np.abs(c.P[i, 0] - x - dx) < .012]
            d = np.abs(c.P[j, 0] - x - dx)
            c.h[j] -= .0016 * smooth(.010, .0, d)
            c.blend(j, lin("6a6b60"), .8 * (d < .0012) * (np.modf(np.abs(c.P[j, 1]) * 160)[0] < .6))


def late(c):
    from fc.canvas import fbm, lin, smooth
    i = c.at("Bench_*", mat="metal_dark", where=lambda P, N: (N[:, 2] > .6))
    c.blend(i, lin("93918a"), .6 * smooth(.56, .74, fbm(c.P[i], (7, 16, 16), 4, 62)), .42, .9)            # paint worn through by boots and kit
    i = c.at("Bench_*_Foot", mat="rubber")
    c.blend(i, lin("7a6f5b"), .5 * smooth(.42, .7, fbm(c.P[i], 18, 4, 63)), .9)
