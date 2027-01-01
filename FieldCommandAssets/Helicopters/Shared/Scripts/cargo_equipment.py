"""Stand-alone cargo handling equipment."""
import math

import numpy as np
from mathutils import Matrix, Vector

import cargo_items as I
import cargo_loads as LD
from cargo_kit import CORD_LONG, Hull, Item, Load, R, T, chain, cord, grid, lib, merge, net_mesh, relax, ribbon, text
from fc import kit as K
from fc.model import BARE, DARK, SEAL, WEB

V = Vector
E1, E2, E3 = 4.4, 8.0, 11.2
HANG = 2.35                                                      # height of the apex of the hanging sling set in the layout
# name: (x, y, z of the pivot in the layout, size, kg, what it is)
LIST = {
    "Pallet_Wood": (0, E1, 0, (1.2, 1.0, .144), 24, "four-way timber pallet"),
    "Pallet_463L_Half": (2.4, E1, 0, (2.24, 1.37, .058), 85, "aluminium half pallet with fourteen tie-down rings; rated 2270 kg here"),
    "Net_Internal": (5.6, E1, 0, (2.06, 1.36, 1.44), 14, "cargo net draped over a full 2.0 x 1.2 m load; same pivot as the load"),
    "Net_Sling": (9.0, E1, 0, (2.05, 1.32, 1.59), 22, "sling net closed round a full 2.0 x 1.2 m load; same pivot as the load"),
    "Container_Small": (0, E2, 0, (2.4, 1.9, 2.0), 1180, "steel container; too tall for the cabin, underslung only"),
    "Fuel_Bladder": (3.1, E2, 0, (1.6, 1.32, 1.26), 1680, "500 US gal collapsible drum, full"),
    "Crate_Large": (5.4, E2, 0, (1.2, 1.0, 1.0), 420, "timber-framed plywood crate"),
    "Crate_Small": (7.2, E2, 0, (.8, .6, .55), 120, "timber-framed plywood crate with rope handles"),
    "Drum_208L": (8.5, E2, 0, (.59, .59, .88), 195, "steel drum, full of oil"),
    "Jerrycan_20L": (9.5, E2, 0, (.36, .17, .46), 21, "steel can, full"),
    "Sling_Set_4Leg": (0, E3, HANG, (.71, .6, 2.32), 26, "four-leg sling hanging free from its apex link"),
    "Sling_Hook": (1.6, E3, 0, (.11, .05, .29), 3.2, "swivel load hook with latch, standing on its point"),
    "Strap_Ratchet": (3.9, E3, 0, (3.0, .08, .06), 2.1, "50 mm ratchet strap, 3 m between the hooks, tensioned along X"),
    "Chain_Binder": (6.9, E3, 0, (1.87, .05, .07), 7.5, "10 mm chain with a lever binder, tensioned along X"),
    "Tiedown_Ring": (8.6, E3, 0, (.14, .14, .08), .9, "floor fitting with a hinged D-ring"),
}


def spec(m):
    for n, (x, y, z, s, kg, use) in LIST.items():
        m.socket(n, (x, y, z), use=f"pivot of {n}" + (": apex ring" if z else ""))
        m.module(n, n, f"{use}; about {kg} kg")
        if n in ("Net_Internal", "Net_Sling", "Sling_Set_4Leg", "Strap_Ratchet", "Chain_Binder"):
            continue                                              # soft goods do not collide
        m.box_collision(n, (x, y, z + s[2] / 2), s, module=n, use="whole part")
    at = lambda n, p: tuple(a + b for a, b in zip(LIST[n][:3], p))
    for a, sa in (("F", 1), ("A", -1)):
        for b, sb in (("L", 1), ("R", -1)):
            m.socket(f"Container_Small_Lift_{a}{b}", at("Container_Small", (sa * 1.11, sb * .87, 2.0)), use="top corner casting: foot of one sling leg")
            m.socket(f"Pallet_463L_Half_Ring_{a}{b}", at("Pallet_463L_Half", (sa * .96, sb * .69, .06)), (0, 0, 90 * sb), use="tie-down ring near the corner")
            m.socket(f"Sling_Set_4Leg_{a}{b}", at("Sling_Set_4Leg", (sa * .34, sb * .26, -2.23)), use="end of one hanging leg")
    m.socket("Container_Small_Apex", at("Container_Small", (0, 0, 3.6)), use="where the apex link of a sling set sits above the container")
    m.socket("Pallet_Wood_Load", at("Pallet_Wood", (0, 0, .144)), use="deck: put a load here")
    m.socket("Pallet_463L_Half_Load", at("Pallet_463L_Half", (0, 0, .057)), use="deck: put a load here")
    m.socket("Sling_Hook_Eye", at("Sling_Hook", (0, 0, .2875)), use="inside top of the eye")
    m.socket("Net_Sling_Apex", at("Net_Sling", (0, 0, 3.0)), use="where the apex link of a sling set sits above the net")
    for n, h in (("Strap_Ratchet", 1.5), ("Chain_Binder", .95)):
        for a, s in (("F", 1), ("A", -1)):
            m.socket(f"{n}_End_{a}", at(n, (s * h, 0, .03)), (0, 0, 0 if s > 0 else 180), use="hook end")
    m.config("Equipment", list(LIST), "cargo handling equipment")


def strap3m():
    ld = Load("Strap_Ratchet")
    z, h = .0335, 1.5
    hk = lib("fhook", I.flat_hook)
    ld.put(hk, T((-h + .086, 0, z)))
    ld.put(hk, T((h - .086, 0, z)) @ R(180))
    n = V((0, 0, 1))
    a, b = -h + .096, h - .096
    def band(p, **k):
        ob, reg = ribbon([(V(q), n) for q in p], (0, 1, 0), .05, .0028, "web_olive", False, look="strap", col=LD.STRAP["olive"])
        ld.put(Item(ob, "webbing", set="cargo_equip", regions=reg))
    x0 = -.62
    band([(a, 0, z + .002), (x0 - .046, 0, z - .002)])
    band([(x0 + .046, 0, z - .002), (b, 0, z + .002)])
    band([(x0 + .046, 0, z + .001), (x0 + .058, 0, z + .0020), (x0 + .30, 0, z + .0030), (x0 + .42, 0, z + .0032)])          # doubled, sewn-back run and the free tail
    for x, s in ((a, 1), (b, -1)):                                 # webbing turned round the hook bar and stitched
        band([(x + s * .16, 0, z - .0014), (x + s * .02, 0, z - .0034), (x - s * .004, 0, z - .0050)])
        band([(x - s * .003, 0, z + .0050), (x + s * .02, 0, z + .0034), (x + s * .16, 0, z + .0038)])
    ld.put(lib("ratchet", I.ratchet), T((x0, 0, z - .011)))
    return ld


def binder():
    """Lever load binder in the middle of a tensioned chain."""
    ld = Load("Chain_Binder")
    z = .040
    rod = lambda r, n=9: [(math.cos(q) * r, math.sin(q) * r) for q in np.linspace(0, math.tau, n, endpoint=False)]
    def hook(m, open_=1):
        p = K.spline([(0, 0, 0), (.022, 0, .002), (.044, 0, .016), (.062, 0, .016), (.070, 0, 0), (.058, 0, -.016), (.040, 0, -.016)], 16)
        o = [K.sweep(rod(.0085, 8), p, 0, (0, 1, 0), scale=list(np.linspace(1, .8, 16))), K.cyl((-.004, -.014, 0), (-.004, .014, 0), .013, seg=12, mat=0)]
        return Item([K.transform(x, m) for x in o], "steel", "forged", "cargo_equip", 9, col="8c2f1e", scale=1.4)
    for s in (1, -1):
        a, b = V((s * .215, 0, z)), V((s * .86, 0, z))
        ob, reg = chain(a, b, .054, .038, .0056, seg=(10, 5))
        ld.put(Item(ob, "steel", set="cargo_equip", regions=reg, scale=1.4))
        ld.put(hook(T((s * .858, 0, z)) @ R(0 if s > 0 else 180) @ R(90, "X")))
        ld.put(hook(T((s * .150, 0, z)) @ R(0 if s > 0 else 180)))
    o = [K.sweep([(-.011, -.010), (.011, -.010), (.011, .010), (-.011, .010)], [(.146, 0, z), (.05, 0, z + .001), (-.04, 0, z + .004)], 0, (0, 0, 1)),
         K.pipe(K.spline([(-.040, 0, z + .004), (.03, .0, z + .026), (.12, 0, z + .034), (.33, 0, z + .030)], 14), .0125, 10, 0), K.cyl((.325, 0, z + .0302), (.415, 0, z + .0292), .0150, seg=12, bev=.004, mat=SEAL)]
    o += [K.cyl((x, -.021, z + dz), (x, .021, z + dz), .0135, seg=14, bev=.003, mat=DARK) for x, dz in ((-.040, .004), (.022, .014))]
    o += [K.prism(K.round_poly([(-.150, z - .010), (.030, z + .002), (.036, z + .016), (.018, z + .026), (-.150, z + .010)], .008, 2), "xz", s * .0145 - .003, s * .0145 + .003, 0) for s in (1, -1)]
    ld.put(Item(o, "steel", "forged", "cargo_equip", 10, [text("LOAD BINDER 10-13MM", (.22, -.0126, z + .033), (1, 0, 0), (0, 0, 1), .009, "d8c9a0", .6, tol=.01)], col="8c2f1e", scale=1.4))
    return ld


def net_internal(tri):
    """Net thrown over a load, corners gathered, hem pulled down with eight adjuster straps to the pallet."""
    ld = Load("Net_Internal")
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    s, hull = hi - lo, Hull(tri, .0075)
    c = LD.CELL
    n = [2 * round((s[k] + 2 * (s[2] - .34)) / c / 2) for k in (0, 1)]
    x, idx, E, L = grid(n[0] * 2 + 1, n[1] * 2 + 1, n[0] * c, n[1] * c)
    x[:, 2] = hi[2] + .012
    nx, ny = idx.shape
    hem = np.unique(np.concatenate([idx[0], idx[-1], idx[:, 0], idx[:, -1]]))
    prev = x.copy()
    for k in range(520):
        v = (x - prev) * .93
        prev = x.copy()
        x += v + np.array([0, 0, -.0016])
        x[hem, 2] -= .0016
        if k > 200:                                                # lace the hem in towards the load, as the adjusters do
            d = np.array([0, 0, .18]) - x[hem]
            d[:, 2] = np.minimum(d[:, 2], 0)
            x[hem] += d * .0045
        for _ in range(8):
            for e, l in zip(E, L):
                a, b = e[:, 0], e[:, 1]
                dd = x[b] - x[a]
                ln = np.linalg.norm(dd, axis=1)
                q = (np.maximum(ln - l, 0) / 2 / np.maximum(ln, 1e-9))[:, None] * dd
                x[a] += q
                x[b] -= q
            hull.push(x)
        x[:, 2] = np.maximum(x[:, 2], .02)
    obs, reg = net_mesh(x, idx, 2, hull, .0055, .0085)
    ld.put(Item(obs, "webbing", set="cargo_equip", regions=reg))
    hk = lib("fhook", I.flat_hook)
    mid = lambda a: a[len(a) // 2]
    P = x[idx]
    ks = [(P[i, 0], (0, -1)) for i in (nx // 4 // 2 * 2 + 2, nx - 1 - (nx // 4 // 2 * 2 + 2))] + [(P[i, -1], (0, 1)) for i in (nx // 4 // 2 * 2 + 2, nx - 1 - (nx // 4 // 2 * 2 + 2))] + [(P[0, j], (-1, 0)) for j in (ny // 2 - 4, ny // 2 + 4)] + [(P[-1, j], (1, 0)) for j in (ny // 2 - 4, ny // 2 + 4)]
    for p, o in ks:
        p, o = V(p), V((*o, 0))
        foot = V((p.x, p.y, 0)) if False else V((p.x if o.x == 0 else o.x * (hi[0] + .012), p.y if o.y == 0 else o.y * (hi[1] + .012), .120))
        t = o.cross(V((0, 0, 1)))
        top, bot = p + V((0, 0, .004)), foot + V((0, 0, .080))
        ob, reg = ribbon([(top + o * .012, o), (bot, o)], t, .044, .0026, "web_olive", False, look="strap", col=LD.STRAP["olive"])
        ld.put(Item(ob, "webbing", set="cargo_equip", regions=reg))
        ob, reg = ribbon([(p + o * -.012 + V((0, 0, -.004)), -o), (p + V((0, 0, .013)), V((0, 0, 1))), (p + o * .013 + V((0, 0, .002)), o)], t, .044, .0026, "web_olive", False, look="strap", col=LD.STRAP["olive"], step=.5)
        ld.put(Item(ob, "webbing", set="cargo_equip", regions=reg))
        d = (top - bot).normalized()
        m = Matrix((d, o.cross(d), o)).transposed().to_4x4()
        m.translation = bot + V((0, 0, -.006))
        ld.put(hk, m)
        m = m.copy()
        m.translation = top.lerp(bot, .5) + o * .0015
        ld.put(lib("cambuckle", cam_buckle), m)
    return ld


def cam_buckle(w=.046):
    o = [K.box((0, s * (w / 2 + .003), .006), (.050, .003, .014), .001, 0, seg=1) for s in (1, -1)] + [K.box((-.006, 0, .013), (.034, w - .002, .005), .002, 0, seg=1), K.cyl((.020, -w / 2 - .004, .006), (.020, w / 2 + .004, .006), .0035, seg=8, bev=.001, mat=BARE), K.cyl((-.020, -w / 2 - .004, .006), (-.020, w / 2 + .004, .006), .0035, seg=8, bev=.001, mat=BARE)]
    return Item(o, "steel", "zinc", "cargo_equip", 11, scale=1.4)


def net_sling(tri):
    ld = Load("Net_Sling")
    obs, reg, cor = LD.sling_net(tri)
    ld.put(Item(obs, "webbing", set="cargo_equip", regions=reg))
    ap = V((0, 0, float(tri[:, :, 2].max()) + 1.75))
    for c in cor:
        ld.put(LD.corner_ring(c, (ap - c).normalized()))
    return ld


def sling_set():
    ld = Load("Sling_Set_4Leg")
    ld.put(lib("link", LD.master_link))
    k = 0
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        foot = V((sx * .34, sy * .26, -2.20 - .03 * (k % 2)))
        for it in LD.leg(V((0, 0, 0)), foot, k, .42, fine=True, sag=V((-sx * .035, -sy * .03, 0))):
            ld.put(it)
        d = V((sx * .16, sy * .12, -1)).normalized()
        m = K._frame(d)
        ld.put(LD.corner_ring(foot + d * .026, -d, .030, .0062))
        k += 1
    return ld


def build(m):
    stat = {}
    def one(ld, **k):
        lo, hi = ld.bounds()
        n = ld.finish(m, ld.name, **k)
        stat[ld.name] = (*(round(float(b - a), 3) for a, b in zip(lo, hi)), n)
    single = lambda name, it, mt=None: Load(name).put(it, mt)
    one(single("Pallet_Wood", LD.pallet(0)), cull=False)
    one(single("Pallet_463L_Half", I.pallet_463l()), cull=False)
    one(sling_set(), cull=False)
    one(single("Sling_Hook", I.sling_hook(), T((0, 0, .2875))), cull=False)
    one(strap3m(), cull=False)
    one(binder(), cull=False)
    one(single("Tiedown_Ring", I.tiedown_ring()), cull=False)
    one(single("Crate_Large", I.crate(1.2, 1.0, 1.0, 1, stencil=("GENERATOR SET", "GROSS 420 KG", "NSN 6115-01-274")), ), ground=True)
    one(single("Crate_Small", I.crate(.8, .6, .55, 2, stencil=("SPARE PARTS", "GROSS 120 KG"))), ground=True)
    one(single("Container_Small", I.container()), ground=False)
    one(single("Drum_208L", lib(("drum", 0), I.drum, 0)), ground=False)
    one(single("Jerrycan_20L", lib(("can", 0), I.jerrycan, 0, "6b1c14", "DIESEL")), cull=False)
    one(single("Fuel_Bladder", lib("fueldrum", I.fuel_drum)), ground=False)
    tri = LD.food(100).tri()
    one(net_sling(tri), cull=False)
    one(net_internal(tri), cull=False)
    return stat


def _views():
    v = {"equipment": ((4.6, 21.5, 7.0), (4.6, 7.6, .4), 34, None, {"config": "Equipment"})}
    near = {"Pallet_Wood": 2.1, "Pallet_463L_Half": 3.0, "Net_Internal": 3.4, "Net_Sling": 3.8, "Container_Small": 4.6, "Fuel_Bladder": 2.8, "Crate_Large": 2.5, "Crate_Small": 1.8, "Drum_208L": 1.8, "Jerrycan_20L": 1.0, "Sling_Set_4Leg": 4.2, "Sling_Hook": .75, "Strap_Ratchet": 1.6, "Chain_Binder": 1.5, "Tiedown_Ring": .40}
    for n, d in near.items():
        x, y, z, s, _, _ = LIST[n]
        zc = z - s[2] / 2 if n == "Sling_Set_4Leg" else s[2] / 2
        v[n] = ((x + d * .62, y + d * .66, zc + d * .42), (x, y, zc), 35, None, {"config": "Equipment"})
    x, y, *_ = LIST["Container_Small"]
    v["Container_door"] = ((x + 3.1, y + .7, 1.7), (x + 1.1, y, 1.0), 32, None, {"config": "Equipment"})
    x, y, *_ = LIST["Strap_Ratchet"]
    v["Strap_close"] = ((x - .55 + .18, y + .42, .30), (x - .62, y, .03), 38, None, {"config": "Equipment"})
    x, y, z, *_ = LIST["Sling_Set_4Leg"]
    v["Sling_apex"] = ((x + .55, y + .65, z - .02), (x, y, z - .22), 38, None, {"config": "Equipment"})
    return v


VIEWS = _views()
