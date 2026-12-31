"""Paint for the AH-6's stores. The airframe's sets belong to the shared Little Bird."""
import numpy as np

import ah6 as M


def paint(c):
    from fc.canvas import RED_INK, WHITE_INK, YELLOW_INK, fbm, lin, smooth
    for side, s in M.SIDES.items():
        v = side.lower()
        i = c.at(f"RocketPod_{side}", mat="paint", where=lambda P, N: np.abs(N[:, 0]) < .5)
        c.plane(i, "x", [M.PX - .40, M.PX + .44], rivets=.034)
        c.text(i, ["LAUNCHER 70 MM 7 TUBE"], (M.PX - .02, M.STORE_Z - .175), .020, v, colour=YELLOW_INK), c.text(i, ["LOADED WT 218 LB", "INERT TRAINING"], (M.PX - .02, M.STORE_Z - .215), .013, v, colour=YELLOW_INK)
        c.text(i, ["LIFT HERE"], (M.PX + .53, M.STORE_Z - .20), .011, v, colour=WHITE_INK)
        i = c.at(f"MissileRack_{side}", mat="paint")
        c.text(i, ["GUIDED WEAPON", "INERT"], (M.PX - .10, M.STORE_Z - .245), .020, v, colour=YELLOW_INK), c.text(i, ["LOT 07-114  SER 0218"], (M.PX + .33, M.STORE_Z - .245), .010, v, colour=WHITE_INK)
        i = c.at(f"Armor_{side}", mat="paint")
        c.text(i, ["CREW ARMOR"], (.54, .955), .018, v)
        i = c.at("Ammo_Containers", mat="crate")
        c.text(i, ["7.62 MM", "LINKED"], (-.46 + .085, 1.02), .024, v, colour=YELLOW_INK), c.text(i, ["1500", "RDS"], (-.46 - .085, 1.02), .024, v, colour=YELLOW_INK)
        c.text(i, ["DUMMY", "AMMUNITION"], (-.46 + .085, .900), .012, v, colour=WHITE_INK), c.text(i, ["BOX 2 OF 4"], (-.46 - .085, .900), .012, v, colour=WHITE_INK)
        i = c.at(f"GunBarrels_{side}")
        c.blend(i, lin("3a3f4a"), .5 * smooth(.45, .8, c.P[i, 0]), .40)                      # heat-tinted muzzles
        c.blend(i, lin("12110f"), .8 * smooth(.74, .80, c.P[i, 0]), .8)
    pl = c.at("Stores_Planks", mat="paint_dark", where=lambda P, N: N[:, 2] > .8)
    for s in (1, -1):
        c.text(pl, ["NO STEP"], (M.PX + .115, s * 1.16), .026, "top", colour=WHITE_INK)
    i = c.at("RocketPod_*", mat="paint", where=lambda P, N: P[:, 0] > M.PX + .60)
    c.blend(i, lin("1b1916"), .55 * smooth(.35, .7, fbm(c.P[i], 14, 4, 71)), .8)
    c.text(c.at("Sensor_Yaw"), ["CAUTION", "LASER OFF ON GROUND"], (M.SENSOR[0], M.SENSOR[2] - .035), .010, "left", colour=YELLOW_INK)


def late(c):
    from fc.canvas import fbm, lin, smooth
    i = c.at("Sensor_*", mat="screen")
    c.blend(i, lin("1d2b33"), .8, .06)
    i = c.at("Gun_*", mat="metal_dark")
    c.blend(i, lin("23201b"), .5 * smooth(.5, .75, fbm(c.P[i], 14, 4, 72)), .36)             # oil film
