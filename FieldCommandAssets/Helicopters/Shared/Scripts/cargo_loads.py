"""How the items are stacked, lashed and slung. Each function returns a cargo_kit.Load whose pivot is the bottom centre (or the apex ring)."""
import math

import numpy as np
from mathutils import Matrix, Vector

import cargo_items as I
from cargo_kit import (Hull, Item, Load, R, T, blob, chain, cord, grid, hull2, lib, loop_round, merge, net_mesh, region, relax, ribbon, text)
from fc import kit as K
from fc.model import BARE, DARK, SEAL

V = Vector
STRAP = {"olive": "6b6440", "orange": "b8541a", "blue": "2d5686", "grey": "6e7274", "green": "3f6a3a", "yellow": "b8921f", "red": "8a2a1c", "cyan": "2f7f8c"}


def pallet(v=0):
    return lib(("pallet", v), I.pallet_wood, v)


def lash(ld, axis, v, base=(), width=.05, colour="olive", side=1, zmin=0.0, gear=True, thick=.0028, step=30, at=.5):
    """Ratchet strap (or steel band) pulled tight round everything that lies in its plane.

    axis: normal of the plane; v: where it cuts; base: extra (a, z) points, the underside of the pallet deck the strap runs through."""
    steel = colour == "steel"
    t = ld.tri(only=lambda i, m: not i.fixed)
    if base:
        k = {"x": lambda a, z: (v, a, z), "y": lambda a, z: (a, v, z), "z": lambda a, z: (a, z, v)}[axis]
        pts = [k(*b) for b in base]
        t = np.concatenate([t, np.array([[pts[i], pts[(i + 1) % len(pts)], pts[i]] for i in range(len(pts))], float)])
    pn = loop_round(t, axis, v, width / 2, thick / 2 + .0007, step)
    ax = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    ob, reg = ribbon(pn, ax, width, thick, "band" if steel else "web_" + colour, look="band" if steel else "strap", col="9a9da0" if steel else STRAP[colour])
    ld.put(Item(ob, "steel" if steel else "webbing", set="cargo_equip", regions=reg))
    if gear:                                                      # buckle on the longest run on the chosen side
        best = None
        for i in range(len(pn)):
            (a, na), (b, nb) = pn[i], pn[(i + 1) % len(pn)]
            s = na @ V((0, 0, 1)) if axis == "y" else na @ V((1, 1, 0)) if axis == "x" else na @ V((0, 1, 0))      # along the load the buckle sits on top, inside the 2 m limit
            if na.dot(nb) > .99 and s * side > .5 and (best is None or (b - a).length > best[0]):
                best = ((b - a).length, a, b, na)
        if best:
            _, a, b, n = best
            d = (b - a).normalized()
            if d.z < -.2 or axis != "x" and d.x < 0:
                d = -d
            m = Matrix((d, n.cross(d), n)).transposed().to_4x4()
            m.translation = a.lerp(b, at) + n * (thick / 2 + .0002)
            ld.put(lib("clip", I.seal_clip, width) if steel else lib("ratchet", I.ratchet), m)
            if not steel:                                          # free tail tucked down along the strap
                p = m.translation
                tail = [(p - d * .055 + n * .010, n), (p - d * .085 + n * .007, n), (p - d * .16 + n * .0035, n), (p - d * min(.36, best[0] * (.5 - abs(at - .5)) * .94) + n * .0035, n)]
                ob, reg = ribbon(tail, ax, width * .98, .0022, "web_" + colour, False, look="strap", col=STRAP[colour])
                ld.put(Item(ob, "webbing", set="cargo_equip", regions=reg))
    return ld


# deck undersides the straps can pass through: one pallet (1.2 along X) or two in line with 1.2 along Y
def one(axis):
    return [(-.5, .1215), (.5, .1215), (.5, .143), (-.5, .143)] if axis == "x" else [(-.6, .0992), (.6, .0992), (.6, .143), (-.6, .143)]


def two(axis):
    return [(-.6, .0992), (.6, .0992), (.6, .143), (-.6, .143)] if axis == "x" else [(-.993, .1215), (.993, .1215), (.993, .143), (-.993, .143)]


D = .1445                                                        # top of a pallet deck, with a hair of clearance


def base2(ld):
    s = Matrix.Diagonal((1, .988, 1, 1))                            # two in line have to stay inside 2.0 m
    ld.put(pallet(0), T((-.4985, 0, 0)) @ R(90) @ s), ld.put(pallet(1), T((.4985, 0, 0)) @ R(-90) @ s)
    return ld


# ---------------------------------------------------------------- construction materials
def construction(level):
    ld = Load(f"Cargo_ConstructionMaterials_{level}")
    sk = lambda i: lib(("sack", i), I.sack, i)
    bd = lambda i, L=1.18: lib(("stud", i, L), I.board, L, .089, .038, 400 + i, stain=(i * 37 % 10) / 14)
    ply = lambda i: lib(("ply", i), I.plywood, 1.18, .98, .018, i)
    if level < 100:
        ld.put(pallet(0))
        n = 2 if level == 33 else 4
        for i, m in I.sack_layers(n):
            ld.put(sk(i), T((0, 0, D)) @ m)
        z = D + n * .106 + .006
        q = I.rng(5)
        if level == 66:
            for i in range(8):
                ld.put(ply(i), T((q.uniform(-.006, .006), q.uniform(-.006, .006), z + i * .0181)) @ R(q.uniform(-.4, .4)))
            z += 8 * .0181
        rows = [(5, 0), (3, 1)] if level == 33 else [(8, 0), (6, 1)]
        k = 0
        for c, r in rows:
            for i in range(c):
                ld.put(bd(k), T((q.uniform(-.008, .008), .43 - i * .0915 - r * .045, z + r * .0382)) @ R(q.uniform(-.3, .3)))
                k += 1
        for x in (-.26, .26):
            lash(ld, "x", x, one("x"), colour="orange", side=1 if x < 0 else -1)
        if level == 66:
            lash(ld, "y", -.21, one("y"), colour="orange")
        return ld
    base2(ld)
    A, B = T((-.496, 0, D)) @ R(90), T((.496, 0, D)) @ R(90)
    for i, m in I.sack_layers(6):
        ld.put(sk(i), A @ m)
    q = I.rng(6)
    for i in range(20):
        ld.put(ply(i), B @ T((q.uniform(-.006, .006), q.uniform(-.006, .006), i * .0181)) @ R(q.uniform(-.4, .4)))
    z, k = 20 * .0181, 0
    for r in range(7):
        for i in range(11):
            if r == 6 and i in (0, 10):
                continue
            ld.put(bd(k), B @ T((q.uniform(-.010, .010), (i - 5) * .0893, z + r * .0382)) @ R(q.uniform(-.2, .2)))
            k += 1
    z = D + .640
    for i, x in enumerate((-.78, 0, .78)):
        ld.put(lib(("bat", i), I.board, 1.16, .07, .045, 380 + i, set="cargo_a", stain=.5), T((x, 0, z)) @ R(90))
    z += .0455
    k = 0
    for r, c in ((0, 5), (1, 4)):
        for i in range(c):
            ld.put(lib(("plank", k), I.board, 1.965, .140, .038, 450 + k, stain=(k * 3 % 7) / 9, secs=4, warp=.002), T((q.uniform(-.008, .008), -.495 + i * .143 + r * .07, z + r * .0385)) @ R(q.uniform(-.15, .15)))
            k += 1
    ld.put(lib("conduit", I.conduit_bundle), T((0, .32, z + .001)))
    ld.put(lib("rebar0", I.rebar_bundle, 1.94, 19, .016, 0), T((0, .465, z + .001)))
    ld.put(lib("rebar1", I.rebar_bundle, 1.94, 19, .016, 1), T((0, .550, z + .001)))
    for x in (-.70, -.29, .29, .70):
        lash(ld, "x", x, two("x"), colour="orange", side=1 if x in (-.70, .29) else -1)
    lash(ld, "y", -.20, two("y"), colour="orange")
    return ld


# ---------------------------------------------------------------- steel
def steel(level):
    ld = Load(f"Cargo_Steel_{level}")
    co = lambda i: lib(("coil", i), I.coil, .298, .150, .22, i)
    q = I.rng(8)
    if level < 100:
        ld.put(pallet(1))
        n = 3 if level == 33 else 5
        for i in range(n):
            ld.put(lib(("plate", i), I.plate, 1.16, .96, .012, i), T((q.uniform(-.008, .008), q.uniform(-.008, .008), D + i * .0122)) @ R(q.uniform(-.3, .3)))
        z = D + n * .0122 + .0003
        sp = lambda i: lib(("spacer", i), I.board, .46, .06, .022, 350 + i, set="cargo_equip", stain=.4)
        ld.put(co(0), T((-.285, -.165, z + .001)) @ R(-30))
        if level == 66:
            ld.put(co(1), T((.322, -.165, z + .001)) @ R(200))
        bm = lambda i: lib(("beam", i), I.ibeam, 1.16, seed=i)
        for r in range(1 if level == 33 else 2):
            for i in range(3):
                ld.put(bm(r * 3 + i), T((q.uniform(-.008, .008), .200 + i * .1035, z + r * .2004)))
        for x in (-.285, .285):
            lash(ld, "x", x, one("x"), .032, "steel", 1, thick=.0012)
        lash(ld, "y", .305, one("y"), .032, "steel", 1, thick=.0012)
        for x in ((-.30, .30) if level == 66 else ()):
            pass
        return ld
    for i, x in enumerate((-.78, 0, .78)):                       # bearers under the whole width
        ld.put(lib(("bearer", i), I.dunnage, 1.50, .09, i), T((x, 0, 0)) @ R(90))
    z = .0903
    for i in range(4):
        ld.put(lib(("lplate", i), I.plate, 1.975, .74, .012, 20 + i, "S355  12X1980X740"), T((q.uniform(-.006, .006), -.365 + q.uniform(-.006, .006), z + i * .0122)) @ R(q.uniform(-.15, .15)))
    zp = z + 4 * .0122 + .0003
    for i, x in enumerate((-.655, 0, .655)):
        ld.put(co(i), T((x + .01 * i, -.365, zp + .001)) @ R((-30, 200, 75)[i]))
    k = 0
    for r in range(2):
        for i in range(6):
            ld.put(lib(("lbeam", k), I.ibeam, 1.97, seed=30 + k), T((q.uniform(-.010, .010), .085 + i * .1035 + .055, z + r * .2224)))
            k += 1
        if r == 0:
            for j, x in enumerate((-.70, .70)):
                ld.put(lib(("lath", j), I.board, .62, .06, .022, 360 + j, set="cargo_equip", stain=.4), T((x, .40, z + .2002)) @ R(90))
    zt = z + 2 * .2002 + .0222
    for i, y in enumerate((.215, .315, .415, .515)):
        ld.put(lib(("srebar", i), I.rebar_bundle, 1.94, 19, .016, 10 + i, "cargo_b"), T((q.uniform(-.01, .01), y, zt + .0012)))
    U = [(-.75, .089), (.75, .089)]
    for x in (-.66, 0.12, .66):
        lash(ld, "x", x, [], .032, "steel", 1, thick=.0012)
    lash(ld, "x", -.36, [], .05, "blue", 1), lash(ld, "x", .40, [], .05, "blue", 1)
    return ld


# ---------------------------------------------------------------- aluminium
def aluminum(level):
    ld = Load(f"Cargo_Aluminum_{level}")
    ing = lambda i: lib(("ingot", i), I.ingot, i)
    q = I.rng(9)
    if level < 100:
        ld.put(pallet(0))
        n = 4 if level == 33 else 8
        for i, m in I.ingot_layers(n, 0):
            ld.put(ing(i), T((-.235, 0, D)) @ m)
        t = T((.34, 0, D)) @ R(90)
        ld.put(lib("xbox", I.extrusion_stack, "box", 4, 3, .97, 0), t @ T((0, .05, 0)))
        if level == 66:
            ld.put(lib("xtube", I.extrusion_stack, "tube", 4, 4, .97, 1), t @ T((0, .05, .1515)))
            ld.put(lib("xslot", I.extrusion_stack, "tslot", 5, 4, .97, 2), t @ T((0, .05, .353)))
        ld.put(lib("xchan", I.channel_stack, 6 if level == 33 else 6, .97, 3), t @ T((0, -.155, .0)))
        for y in (-.21, .21):
            lash(ld, "y", y, one("y"), .05, "grey", 1, at=.70)
        lash(ld, "x", -.26, one("x"), .05, "grey", 1)
        return ld
    base2(ld)
    for s, x in enumerate((-.515, .515)):
        for i, m in I.ingot_layers(8, s):
            ld.put(ing(i), T((x, -.225, D)) @ m)
    t = T((0, .365, D))
    ld.put(lib("xbox2", I.extrusion_stack, "box", 7, 5, 1.97, 4), t)
    ld.put(lib("xslot2", I.extrusion_stack, "tslot", 8, 2, 1.97, 5), t @ T((0, 0, .2525)))
    ld.put(lib("xtube2", I.extrusion_stack, "tube", 6, 2, 1.97, 6), t @ T((0, 0, .3332)))
    z = D + 8 * .0772 + .001
    for i, x in enumerate((-.75, -.28, .28, .75)):                     # battens across the ingot stacks
        ld.put(lib(("abat", i), I.board, .66, .06, .035, 370 + i, set="cargo_equip", stain=.3), T((x, -.225, z)) @ R(90))
    z += .0352
    ld.put(lib("xchan2", I.channel_stack, 7, 1.97, 7), T((0, -.46, z)))
    ld.put(lib("xchan3", I.channel_stack, 7, 1.97, 8), T((0, -.39, z)))
    for i in range(5):
        ld.put(lib(("xang", i), I.extrusion, "angle", 1.97, 400 + i), T((q.uniform(-.01, .01), -.05 - i * .0065, z + i * .0062)))
    ld.put(lib("xbox3", I.extrusion_stack, "box", 4, 2, 1.97, 9), T((0, -.225, z)))
    for x in (-.71, -.30, .30, .71):
        lash(ld, "x", x, two("x"), .05, "grey", 1 if x in (-.30, .71) else -1)
    return ld


# ---------------------------------------------------------------- food
def carton_layer(k, H):
    """Ten 0.40 x 0.30 cartons on 1.2 x 1.0; odd layers are turned round so the joints bond."""
    q, out, f = I.rng(60 + k), [], 1 if k % 2 == 0 else -1
    a, b = .3975, .2975
    for j in range(2):
        for i in range(3):
            out.append(T(((i - 1) * .4005 + q.uniform(-.002, .002), f * (-.35 + j * .3005) + q.uniform(-.002, .002), k * H)) @ R(180 * (j % 2) + q.uniform(-.5, .5)))
    for i in range(4):
        out.append(T(((i - 1.5) * .3005 + q.uniform(-.002, .002), f * .301 + q.uniform(-.002, .002), k * H)) @ R(90 * f + q.uniform(-.5, .5)))
    return out


KINDS = ("ration", "ration", "ration", "beans", "ration", "rice", "ration", "beans", "ration", "rice")


def food(level):
    ld = Load(f"Cargo_Food_{level}")
    ct = lambda i: lib(("carton", i), I.carton, .395, .295, .248, i, KINDS[(i * 7 + i // 10) % 10])
    cr = lambda i: lib(("fcrate", i), I.food_crate, i)
    wc = lambda i: lib(("wcan", i), I.water_can, i)
    q = I.rng(10)
    H = .2492
    if level < 100:
        ld.put(pallet(1))
        n = 1 if level == 33 else 2
        k = 0
        for r in range(n):
            for m in carton_layer(r, H):
                ld.put(ct(k), T((0, 0, D)) @ m)
                k += 1
        z = D + n * H
        ld.put(cr(0), T((-.285, .21, z)) @ R(1.2))
        if level == 66:
            ld.put(cr(1), T((-.28, -.21, z)) @ R(-.8))
            for i in range(3):
                ld.put(ct(50 + i), T((.38, -.33 + .302 * i, z)) @ R(q.uniform(-1, 1)))
        for i in range(2 if level == 33 else 3):
            ld.put(wc(i), T((.12 if level == 66 else .15 + i * .19, .29 - (i * .001) if level == 33 else .28 - i * .28, z + .0004)) @ R(90 + q.uniform(-2, 2)))
        for x in (-.28, .27):
            lash(ld, "x", x, one("x"), .05, "green", 1 if x > 0 else -1)
        if level == 66:
            lash(ld, "y", .21, one("y"), .05, "green", 1)
        return ld
    base2(ld)
    A, B = T((-.4965, 0, D)) @ R(90), T((.4965, 0, D)) @ R(90)
    k = 0
    for r in range(4):
        for m in carton_layer(r, H):
            ld.put(ct(k), A @ m)
            k += 1
    for r in range(2):
        for m in carton_layer(r + 1, H):
            ld.put(ct(k), B @ T((0, 0, -H)) @ m)
            k += 1
    z = 2 * H + .0005
    for i, m in I.sack_layers(1, 7):
        ld.put(cr(i), B @ T((0, 0, z)) @ m)
    z += .3
    for i in range(8):
        ld.put(wc(i), B @ T((-.44 + (i % 4) * .292 + q.uniform(-.004, .004), -.235 + (i // 4) * .47, z + .001)) @ R(90 + q.uniform(-1.5, 1.5) + 180 * (i // 4)))
    for x in (-.71, -.28, .29, .72):
        lash(ld, "x", x, two("x"), .05, "green", 1 if x in (-.71, .29) else -1)
    lash(ld, "y", .22, two("y"), .05, "green", 1)
    return ld


# ---------------------------------------------------------------- oil
def oil(level):
    ld = Load(f"Cargo_Oil_{level}")
    dr = lambda i: lib(("drum", i), I.drum, i)
    pl = lambda i: lib(("pail", i), I.pail, i)
    q = I.rng(11)
    if level < 100:
        ld.put(pallet(0))
        for i in range(1 if level == 33 else 2):
            ld.put(dr(i), T((-.298 + i * .598, -.200, D)) @ R((100, 250)[i]))
        k = 0
        for r in range(1 if level == 33 else 2):
            for i in range(4):
                ld.put(pl(k), T((-.447 + i * .300, .345, D + r * .3605)) @ R(q.uniform(0, 360)))
                k += 1
        if level == 33:
            for i in range(2):
                ld.put(pl(8 + i), T((.18 + i * .302, .035 - .30 * 0, D)) @ R(q.uniform(0, 360)))
        z = D + .88 * .5
        lash(ld, "z", D + (.24 if level == 33 else .52), (), .05, "yellow", -1)
        lash(ld, "x", -.298, one("x"), .05, "yellow", -1)
        lash(ld, "x", .300, one("x"), .05, "yellow", 1)
        return ld
    base2(ld)
    k = 0
    for i in range(3):
        for j in range(2):
            ld.put(dr(k), T(((i - 1) * .600, (j - .5) * .600, D)) @ R((100, 250, 15, 190, 320, 75)[k]))
            k += 1
    for h in (.30, .64):
        lash(ld, "z", D + h, (), .05, "yellow", -1 if h > .5 else 1)
    z = D + .8806
    ld.put(lib("oply", lambda: Item(K.box((0, 0, .009), (1.42, 1.02, .018)), "wood", "ply", "cargo_equip", 3, th=.018)), T((0, 0, z)))
    z += .0185
    for i in range(8):
        ld.put(pl(i), T((-.47 + (i % 4) * .313, -.157 + (i // 4) * .314, z)) @ R(q.uniform(0, 360)))
    for x in (-.62, -.19, .60):
        lash(ld, "x", x, two("x"), .05, "yellow", 1 if x == -.19 else -1)
    return ld


# ---------------------------------------------------------------- fuel
def fuel(level):
    ld = Load(f"Cargo_Fuel_{level}")
    CC = ("6b1c14", "6b1c14", "5b5438", "6b1c14", "6b1c14", "5b5438")
    jc = lambda i: lib(("can", i), I.jerrycan, i, CC[i % 6], "DIESEL" if CC[i % 6] == "6b1c14" else "GASOLINE")
    q = I.rng(12)
    if level < 100:
        ld.put(pallet(1))
        H = .56
        for r in range(1 if level == 33 else 2):
            z = D + r * (H + .0005)
            ld.put(lib("rack", I.can_rack, 4, .765, .78, H), T((-.205, 0, z)))
            for i in range(8):
                ld.put(jc(r * 8 + i), T((-.205 + (i % 4 - 1.5) * .168, (-.178, .178)[i // 4], z + .0635)) @ R((90, -90)[i // 4] + q.uniform(-.8, .8)))
        ld.put(lib("pump", I.pump), T((.390, -.175, D)) @ R(-90))
        ld.put(lib("hose", I.hose, 3, .019, .130), T((.392, .315, D)) @ R(20))
        lash(ld, "x", -.205 - .168, one("x"), .05, "red", 1)
        lash(ld, "x", -.205 + .168, one("x"), .05, "red", -1)
        lash(ld, "x", .30, one("x"), .05, "red", -1)
        return ld
    # timber skid 1.98 x 1.80 with a deck
    for i, x in enumerate((-.80, 0, .80)):
        ld.put(lib(("fbearer", i), I.dunnage, 1.80, .09, 10 + i), T((x, 0, 0)) @ R(90))
    for i in range(12):
        ld.put(lib(("deck", i), I.board, 1.98, .143, .028, 480 + i, set="cargo_equip", stain=(i * 5 % 9) / 12, nails=[(x + d, 0) for x in (-.80, 0, .80) for d in (-.02, .02)]), T((0, (i - 5.5) * .150, .0903)))
    z = .1186
    ld.put(lib("fueldrum", I.fuel_drum), T((-.150, .235, z)))
    ld.put(lib("chocks", I.chocks), T((-.150, .235, z)))
    for i in range(6):
        ld.put(jc(i), T((.805, -.30 + i * .190 + .02, z + .0005)) @ R(180 + q.uniform(-1.5, 1.5)))
    ld.put(lib("pump", I.pump), T((-.15, -.655, z)) @ R(180))
    ld.put(lib("hose", I.hose, 3, .019, .130), T((-.74, -.68, z)) @ R(0))
    ld.put(jc(6), T((.40, -.70, z + .0005)) @ R(3)), ld.put(jc(8), T((.40, -.52, z + .0005)) @ R(-2))
    for x in (-.56, .26):
        lash(ld, "x", x, [(-.90, .0895), (.90, .0895)], .05, "red", -1)
    lash(ld, "z", z + .23, (), .05, "red", 1) if False else None
    cans = Load("tmp")
    for i in range(6):
        cans.put(jc(i), ld.placed[-1][1]) if False else None
    sub = Load("c")
    sub.placed = [(i, m) for i, m in ld.placed if i.regions and i.regions[0]["look"] == "can" and abs(m.translation.x - .805) < .01]
    n0 = len(sub.placed)
    lash(sub, "x", .74, [(-.88, .0895), (.88, .0895)], .05, "red", 1)
    for p in sub.placed[n0:]:
        ld.put(*p)
    return ld


# ---------------------------------------------------------------- electronics
def electronics(level):
    ld = Load(f"Cargo_Electronics_{level}")
    NM = ("RADIO SET", "SATCOM TERMINAL", "SENSOR KIT", "DISPLAY UNIT", "UAV CONTROL", "POWER SUPPLY")
    C1 = ("33383d", "3b4147", "2c3135", "33383d")
    big = lambda i: lib(("case", i), I.case, .80, .575, .395, i, C1[i % 4], .30, NM[i % 6])
    small = lambda i: lib(("scase", i), I.case, .56, .40, .30, 20 + i, ("5f6a70", "3b4147", "5f6a70")[i % 3], .34, NM[(i + 2) % 6], 3)
    rk = lambda i: lib(("rack_case", i), I.rack_case, i, .76, .585, .70)
    esd = lambda i: lib(("esd", i), I.carton, .38, .28, .24, 200 + i, "esd", .002, "cargo_c", "white", col="b9b6bd")
    q = I.rng(13)
    if level < 100:
        ld.put(pallet(0))
        if level == 33:
            ld.put(big(0), T((-.285, -.08, D)) @ R(90))
            ld.put(small(0), T((.285, -.27, D)) @ R(1)), ld.put(small(1), T((.288, .16, D)) @ R(-1))
            ld.put(esd(0), T((.29, -.26, D + .3022)) @ R(3))
        else:
            ld.put(rk(0), T((-.297, -.115, D)) @ R(-90))
            ld.put(big(0), T((.305, -.09, D)) @ R(90)), ld.put(big(1), T((.302, -.09, D + .3965)) @ R(-90))
            ld.put(small(0), T((-.30, -.27, D + .7235)) @ R(1)), ld.put(esd(0), T((-.31, .10, D + .7235)) @ R(-3))
            ld.put(esd(1), T((.30, -.27, D + .793)) @ R(92)), ld.put(esd(2), T((.30, .07, D + .793)) @ R(0)) 
        for x in (-.29, .29):
            lash(ld, "x", x, one("x"), .05, "cyan", 1 if x > 0 else -1)
        return ld
    base2(ld)
    for i, y in enumerate((-.302, .302)):
        ld.put(rk(i), T((-.610, y, D)) @ R(180))
        ld.put(big(i), T((-.575, y, D + .7235)) @ R(180 * i))
    ld.put(esd(3), T((-.105, -.40, D)) @ R(90)), ld.put(esd(4), T((-.105, -.40, D + .2415)) @ R(-90)), ld.put(esd(5), T((-.105, 0, D)) @ R(90)), ld.put(esd(6), T((-.105, 0, D + .2415)) @ R(90)), ld.put(esd(7), T((-.105, .40, D)) @ R(-90)), ld.put(esd(8), T((-.105, .40, D + .2415)) @ R(88))
    for i in range(4):
        ld.put(big(2 + i), T((.565, (-.302, .302)[i % 2], D + (i // 2) * .3965)) @ R(180 * (i % 2)))
    z = D + 2 * .3965
    ld.put(small(0), T((.70, -.27, z)) @ R(90)), ld.put(small(1), T((.70, .32, z)) @ R(-90)), ld.put(esd(2), T((.28, .33, z)) @ R(88))
    ld.put(esd(0), T((.29, -.37, z)) @ R(1)), ld.put(esd(1), T((.29, -.08, z)) @ R(-2)), 
    for x in (-.80, -.36, .33, .73):
        lash(ld, "x", x, two("x"), .05, "cyan", 1 if x in (-.80, .33) else -1)
    return ld


# ---------------------------------------------------------------- slings and nets
CELL = .30


def master_link():
    """Forged apex link: the inside top of the bar is the origin."""
    r = .0125
    a, b = .062, .046
    pts = [V((b * math.cos(t), 0, -a + .046 + b * math.sin(t))) for t in np.linspace(0, math.pi, 9)] + [V((-(b + .012) if t < 0 else 0, 0, 0)) for t in ()]
    top = [V((.046 * math.cos(t), 0, -.046 + r + .046 * math.sin(t))) for t in np.linspace(0, math.pi, 9)]
    bot = [V((.058 * math.cos(t), 0, -.150 + .058 * math.sin(t))) for t in np.linspace(math.pi, math.tau, 11)]
    o = K.sweep([(math.cos(q) * r, math.sin(q) * r) for q in np.linspace(0, math.tau, 10, endpoint=False)], top + bot, 0, (0, 1, 0), closed=True)
    return Item(o, "steel", "forged", "cargo_equip", 6, col="8c2f1e", scale=1.5)


LINK_BOTTOM = -.196                                              # inside bottom of the link, where the leg eyes sit


def leg(apex, foot, k, chain_len=.18, sag=0.0, fine=False):
    """One sling leg: spliced eye on the apex link, rope, thimble, grab chain. Returns items."""
    a, f = V(apex) + V((0, 0, LINK_BOTTOM + .010)), V(foot)
    d = (f - a).normalized()
    L = (f - a).length
    side = K._frame(d)[0]
    c0 = f - d * chain_len
    out = []
    eye = [a + V((0, 0, .004)) + side * .000, a + d * .035 + side * .026, a + d * .10 + side * .028, a + d * .19 + side * .010, a + d * .24]
    back = [a + d * .24, a + d * .19 - side * .010, a + d * .10 - side * .028, a + d * .035 - side * .026, a + V((0, 0, .004))]
    r = .0125
    ps = K.spline(eye, 9 if fine else 6) + K.spline(back, 9 if fine else 6)[1:]
    ob, reg = cord(ps, r, "leg", 8 if fine else 6, look="cord", step=.10, col="3c3f33")
    out.append(Item(ob, "webbing", set="cargo_equip", regions=reg))
    ob, reg = cord([a + d * .22, a + d * .46], r * 1.75, "sleeve", 9 if fine else 6, look="sleeve", col="1f2021", step=.25)
    out.append(Item(ob, "webbing", set="cargo_equip", regions=reg))
    mid = [a + d * .44, c0 - d * .30] if not sag else K.arc(a + d * .44, c0 - d * .30, sag, 9)
    ob, reg = cord(mid, r, "leg", 8 if fine else 6, look="cord", col="3c3f33")
    out.append(Item(ob, "webbing", set="cargo_equip", regions=reg))
    ob, reg = cord([c0 - d * .32, c0 - d * .10], r * 1.75, "sleeve", 9 if fine else 6, look="sleeve", col="1f2021", step=.25)
    out.append(Item(ob, "webbing", set="cargo_equip", regions=reg))
    e = c0 - d * .10
    ps = K.spline([e, e + d * .030 + side * .020, e + d * .068 + side * .021, e + d * .090, e + d * .068 - side * .021, e + d * .030 - side * .020, e], 15 if fine else 9)
    ob, reg = cord(ps, r * .95, "leg", 8 if fine else 6, look="cord", step=.10, col="3c3f33")
    out.append(Item(ob, "webbing", set="cargo_equip", regions=reg))
    ob, reg = chain(c0 - d * .022, f, .054, .038, .0056, roll=20 * k, seg=(10, 6) if fine else (8, 4))
    out.append(Item(ob, "steel", set="cargo_equip", regions=reg, scale=1.4))
    return out


def corner_ring(p, d, r=.034, t=.0065):
    """Steel ring where a leg meets the load."""
    d = V(d).normalized()
    u, w, _ = K._frame(d)
    path = [V(p) + d * (r * math.cos(q) - r * .2) + u * r * math.sin(q) for q in np.linspace(0, math.tau, 14, endpoint=False)]
    return Item(K.sweep([(math.cos(q) * t, math.sin(q) * t) for q in np.linspace(0, math.tau, 5, endpoint=False)], path, 0, w, closed=True), "steel", "zinc", "cargo_equip", 7, scale=1.4)


def sling_net(tri, margin=.52, seedless=True):
    """Settle a square-mesh net under and round a load and pull its corners towards the hook. Returns (objects, regions, corner points)."""
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    s = hi - lo
    ctr = (lo + hi) / 2
    hull = Hull(tri, .0085)
    cells = [max(8, 2 * round((s[k] + 2 * s[2] * margin + .20) / CELL / 2)) for k in (0, 1)]
    sub = 2
    x, idx, E, L = grid(cells[0] * sub + 1, cells[1] * sub + 1, cells[0] * CELL, cells[1] * CELL)
    x += (ctr[0], ctr[1], lo[2] - .010)
    nx, ny = idx.shape
    cor = [idx[0, 0], idx[-1, 0], idx[-1, -1], idx[0, -1]]
    start, top = x[cor].copy(), lo[2] + s[2]
    apex = np.array([ctr[0], ctr[1], top + 1.9])
    # carry the corners up beside the load, then in over it
    sgn = np.sign(start - [ctr[0], ctr[1], 0])[:, :2]
    up = np.column_stack([ctr[0] + sgn[:, 0] * (s[0] / 2 + .16), ctr[1] + sgn[:, 1] * (s[1] / 2 + .16), np.full(4, top + .10)])
    ins = np.column_stack([ctr[0] + sgn[:, 0] * s[0] * .32, ctr[1] + sgn[:, 1] * s[1] * .32, np.full(4, top + .50)])
    n1, n2 = 160, 120

    def drive(k, y):
        if k < n1:
            t = k / n1
            y[cor] = start + (up - start) * t
        else:
            t = min(1, (k - n1) / n2)
            y[cor] = up + (ins - up) * t
    x = relax(x, E, L, hull, cor, n1 + n2, (0, 0, -.0008), on_step=drive)
    # let go of the fixed path: now only tension towards the hook holds the corners
    prev = x.copy()
    hem = np.zeros(len(x), bool)
    hem[np.concatenate([idx[0], idx[-1], idx[:, 0], idx[:, -1]])] = True
    for k in range(420):
        v = (x - prev) * .90
        if k < 200:                                               # draw the hem rope in, so the mouth of the net closes round the load
            f = 1 - .30 * (k + 1) / 200
        prev = x.copy()
        x += v
        x[:, 2] += np.where(x[:, 2] < lo[2] + .05, .0005, -.00004)         # the weight of the load presses it into the net
        d = apex - x[cor]
        x[cor] += d / np.linalg.norm(d, axis=1)[:, None] * .050
        for _ in range(8):
            for e, l in zip(E, L):
                a, b = e[:, 0], e[:, 1]
                dd = x[b] - x[a]
                ln = np.linalg.norm(dd, axis=1)
                c = (np.maximum(ln - np.where(hem[a] & hem[b], l * f, l), 0) / 2 / np.maximum(ln, 1e-9))[:, None] * dd
                x[a] += c
                x[b] -= c
            hull.push(x)
    obs, reg = net_mesh(x, idx, sub, hull, .0065, .0095, .0065)
    return obs, reg, [V(x[c]) for c in cor]


def rig(ld, H=1.75, name=None, spread=None):
    """Turn a full load into the underslung version: net, corner rings, four legs, apex link. The pivot moves to the apex."""
    out = Load(name or ld.name.rsplit("_", 1)[0] + "_Sling")
    lo, hi = ld.bounds()
    obs, reg, cor = sling_net(ld.tri())
    up = T((0, 0, -(hi[2] + H)))
    for it, m in ld.placed:
        out.put(it, up @ m)
    out.put(Item(obs, "webbing", set="cargo_equip", regions=reg, col=None), up)
    ap = V((0, 0, hi[2] + H))
    for k, c in enumerate(cor):
        d = (ap - c).normalized()
        out.put(corner_ring(c, d), up)
        for it in leg(ap, c + d * .030, k):
            out.put(it, up)
    out.put(lib("link", master_link))
    out.apex = hi[2] + H
    return out
