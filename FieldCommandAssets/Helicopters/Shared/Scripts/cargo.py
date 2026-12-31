"""Air cargo: seven resources as 33 / 66 / 100 % loads and as slung loads, and the equipment that goes with them. No rig: every deliverable
is a module with its own pivot (bottom centre on the floor, forward +X; the apex ring for anything that hangs), laid out on a grid."""
import math

import cargo_equipment as EQ
import cargo_items as I
import cargo_loads as LD
from cargo_kit import Load, reset, share_uvs
from fc.model import Model

RES = {"ConstructionMaterials": LD.construction, "Steel": LD.steel, "Aluminum": LD.aluminum, "Food": LD.food, "Oil": LD.oil, "Fuel": LD.fuel, "Electronics": LD.electronics}
USES = {"ConstructionMaterials": "timber, plywood, cement, rebar and conduit", "Steel": "I-beams, plate, strip coil and reinforcing bar", "Aluminum": "ingots and extrusions",
        "Food": "ration cartons, crates and drinking water", "Oil": "208 L drums and 20 L pails of lubricant", "Fuel": "jerrycans, 500 gal collapsible drum and transfer pump", "Electronics": "server racks, transit cases and antistatic cartons"}
MASS = {"ConstructionMaterials": (290, 660, 1430), "Steel": (770, 1420, 2420), "Aluminum": (360, 720, 1480), "Food": (190, 370, 1010), "Oil": (330, 560, 1430), "Fuel": (250, 440, 2010), "Electronics": (150, 330, 820)}
GX, GY = {33: 0.0, 66: 2.6, 100: 5.6, "Sling": 9.2}, 3.4
LIFT = .55                                                        # slung loads hang this far off the ground in the layout


def row(i):
    return -GY * i


def apex_heights():
    """Apex above the underside of each slung load; fixed so sockets can be declared without building."""
    return {"ConstructionMaterials": 2.70, "Steel": 2.31, "Aluminum": 2.55, "Food": 2.92, "Oil": 3.17, "Fuel": 3.09, "Electronics": 2.98}


def spec():
    m = Model("cargo", "CG_", "Air cargo set")
    m.texset("cargo_a", 4096, "construction materials and food: timber, plywood, sacks, cartons, crates, water cans", .5)
    m.texset("cargo_b", 4096, "steel, aluminium and oil", .5)
    m.texset("cargo_c", 4096, "fuel, electronics, crates and the container", .5)
    m.texset("cargo_equip", 4096, "pallets, dunnage, nets, slings, straps, chains, tie-down hardware", .5)
    ap = apex_heights()
    for i, r in enumerate(RES):
        for k, lv in enumerate((33, 66, 100)):
            n = f"Cargo_{r}_{lv}"
            m.socket(n, (GX[lv], row(i), 0), use=f"pivot of {n}")
            m.module(n, n, f"{USES[r]}; {lv} % load, about {MASS[r][k]} kg")
        n = f"Cargo_{r}_Sling"
        m.socket(n, (GX["Sling"], row(i), LIFT + ap[r]), use=f"pivot of {n}: apex ring, hang it on the aircraft's cargo hook")
        m.module(n, n, f"the full load in a cargo net on a four-leg sling, about {MASS[r][2] + 60} kg")
        m.config(r, [f"Cargo_{r}_{x}" for x in (33, 66, 100, "Sling")], USES[r])
    EQ.spec(m)
    m.config("All", list(m.modules), "everything, for the overview")
    m.configs.move_to_end("All", last=False)
    LD_sockets(m)
    return m


def LD_sockets(m):
    from cargo_data import SIZES
    for i, r in enumerate(RES):
        for lv in (33, 66, 100):
            n = f"Cargo_{r}_{lv}"
            x, y = GX[lv], row(i)
            sx, sy, sz = SIZES.get(n, (1.2, 1.0, .8))
            m.socket(n + "_Base", (x, y, 0), use="floor contact, centre of the footprint")
            m.socket(n + "_Lift", (x, y, sz), use="centre of the top face: sling or forklift effects, resource marker")
            for a, sa in (("F", 1), ("A", -1)):
                for b, sb in (("L", 1), ("R", -1)):
                    m.socket(f"{n}_Tie_{a}{b}", (x + sa * sx * .5, y + sb * sy * .5, .11), (0, 0, 45 * sb if sa > 0 else 135 * sb), use="lashing point on the pallet corner for a tie-down strap or chain")
            m.box_collision(n, (x, y, sz / 2), (sx, sy, sz), module=n, use="whole load")
        n = f"Cargo_{r}_Sling"
        sx, sy, sz = SIZES.get(n, (2.1, 1.3, 1.2))
        z0 = LIFT
        m.socket(n + "_Lift", (GX["Sling"], row(i), z0 + apex_heights()[r]), use="apex ring, same place as the pivot")
        m.socket(n + "_Base", (GX["Sling"], row(i), z0), use="underside of the load: touchdown height")
        m.box_collision(n, (GX["Sling"], row(i), z0 + sz / 2), (sx, sy, sz), module=n, use="load only; the sling legs do not collide")


def build(m):
    reset()
    share_uvs()
    stat = {}
    only = m.only
    if not only or "equipment" in only:
        stat.update(EQ.build(m))
    for r, fn in RES.items():
        if only and r not in only and r.lower() not in only:
            continue
        lds = {}
        for lv in (33, 66, 100):
            ld = lds[lv] = fn(lv)
            lo, hi = ld.bounds()
            n = ld.finish(m, ld.name)
            stat[ld.name] = (*(round(float(b - a), 2) for a, b in zip(lo, hi)), n)
        if not only or "nosling" not in only:
            H = apex_heights()[r] - float(lds[100].bounds()[1][2])
            sl = LD.rig(lds[100], H)
            lo, hi = sl.bounds()
            n = sl.finish(m, sl.name, ground=False)
            stat[sl.name] = (*(round(float(b - a), 2) for a, b in zip(lo, hi)), n)
    for k, v in stat.items():
        print("STAT", k, *v, flush=True)


def _views():
    v = {"overview": ((-8.5, 9.5, 8.0), (4.6, -10.2, .4), 30, None, {"config": "All"}), "top": ((4.5, -10.2, 40), (4.5, -10.2, 0), 50, 26, {"config": "All"})}
    for i, r in enumerate(RES):
        y = row(i)
        v[r] = ((4.9, y + 9.2, 3.4), (4.9, y, 1.05), 33, None, {"config": r})
        v[r + "_top"] = ((4.6, y, 14), (4.6, y, 0), 50, 11.5, {"config": r})
        for lv, x in ((33, GX[33]), (66, GX[66]), (100, GX[100])):
            v[f"{r}_{lv}"] = ((x + 1.75, y + 1.9, 1.45), (x, y, .42 if lv < 100 else .55), 34 if lv < 100 else 27, None, {"config": r})
            v[f"{r}_{lv}b"] = ((x - 1.75, y - 1.9, 1.35), (x, y, .42 if lv < 100 else .55), 34 if lv < 100 else 27, None, {"config": r})
        v[f"{r}_close"] = ((GX[100] + .95, y + 1.25, 1.25), (GX[100] + .25, y + .30, .72), 32, None, {"config": r})
        v[f"{r}_close2"] = ((GX[66] - .95, y + 1.05, 1.05), (GX[66] - .10, y + .15, .50), 32, None, {"config": r})
        v[f"{r}_close3"] = ((GX[100] - 1.35, y - 1.15, 1.35), (GX[100] - .35, y - .20, .75), 32, None, {"config": r})
        v[f"{r}_sling"] = ((GX["Sling"] + 3.4, y + 3.6, 2.2), (GX["Sling"], y, 1.95), 30, None, {"config": r})
        v[f"{r}_slingc"] = ((GX["Sling"] + 1.4, y + 1.5, 1.9), (GX["Sling"] + .2, y + .2, 1.25), 32, None, {"config": r})
    v.update(EQ.VIEWS)
    return v


VIEWS = _views()
