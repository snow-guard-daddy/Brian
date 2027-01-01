#!/usr/bin/env python3
"""Does every load fit?  python check_cargo_fit.py
Each load, as a box of its real size, is moved from the ground up the lowered ramp to its place in the hold of the heavy cargo fit, tilting with the surface under it.
Reports the least side gap and the least gap above, and whether the real meshes cross at any of the cargo positions. The box is turned with its long side along the aircraft."""
import importlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy                                             # noqa: E402
import numpy as np                                     # noqa: E402
from mathutils import Matrix, Vector                   # noqa: E402
from mathutils.bvhtree import BVHTree                  # noqa: E402

import ch47_cabin_check as C                           # noqa: E402
from fc import paths, rig                              # noqa: E402

LIFT = .056                                            # the heavy cargo fit has rollers that stand 5.5 cm above the floor


def main():
    bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend("ch47")))
    m, arm = importlib.import_module("ch47").spec(), bpy.data.objects["Armature"]
    parts = [o for o in bpy.data.objects if o.type == "MESH" and "part" in o]
    on = set(m.configs["A_HeavyCargo"]["modules"]) - {"Cargo_Chains"}
    rig.pose(arm, m, C.POSES["down"])
    V, F, own = C.tris([o for o in parts if not o["fx"] and o["set"] != "glass" and (not o["module"] or o["module"] in on)], arm)
    hull = BVHTree.FromPolygons(V, F)
    s = m.stance_matrix()
    with bpy.data.libraries.load(str(paths.work_blend("cargo"))) as (src, dst):
        dst.objects = src.objects
    cm = importlib.import_module("cargo").spec()
    cargo = [o for o in dst.objects if o and o.type == "MESH"]
    down = lambda p: next((q for q in [hull.ray_cast(p, Vector((0, 0, -1)))] if q[0]), None)
    bad = 0
    for hook in [k for k in m.sockets if k.startswith("CargoHook_")]:            # slung loads: upright, apex on the hook, nothing of the load against the belly
        H = m.socket_matrix(hook)
        for n in [k for k in cm.modules if k.startswith("Cargo_") and k.endswith("_Sling")]:
            inv = cm.socket_matrix(cm.modules[n]["socket"]).inverted()
            p = np.array([H @ inv @ o.matrix_world @ v.co for o in cargo if o["module"] == n for v in o.data.vertices]) - np.array(H.translation)
            body = p[p[:, 2] < p[:, 2].min() + 1.0]                                # the pallet and its goods
            gap = min((h[3] for h in (hull.find_nearest(Vector(q) + H.translation) for q in body[::7]) if h[0]), default=9)
            ok = p[:, 2].max() < .25 and p[:, 2].min() < -2.0 and abs(body[:, 0].mean()) < .35 and gap > .5
            bad += not ok
            print(f"{hook} {n}: hangs {-p[:, 2].min():.2f} m, goods {gap:.2f} m clear of the aircraft {'ok' if ok else 'WRONG'}")
    for n in cm.modules:
        if not n.endswith(("_33", "_66", "_100")):
            continue
        inv = cm.socket_matrix(cm.modules[n]["socket"]).inverted()
        pts, faces = [], []
        for o in cargo:
            if o["module"] == n:
                k = len(pts)
                pts += [inv @ o.matrix_world @ v.co for v in o.data.vertices]
                faces += [[k + i for i in p.vertices] for p in o.data.polygons]
        a = np.array(pts)
        lo, hi = a.min(0), a.max(0)
        big = n.endswith("_100")
        seat = m.socket_matrix("CargoLarge_03" if big else "Cargo_04")
        end = seat.translation
        side, top = 9, 9
        for x in np.arange(-9.2, end.x + .01, .10):
            # rest on the highest floor points under the front and rear edges
            z = []
            for ex in (lo[0], hi[0]):
                q = [down(Vector((x + ex, y, 2.2 if x + ex > -4.3 else 1.75))) for y in (-.5, 0, .5)]
                z.append(max([h[0].z for h in q if h] + [0]))
            tilt = math.atan2(z[1] - z[0], hi[0] - lo[0])
            mid = down(Vector((x + (lo[0] + hi[0]) / 2, 0, 2.2 if x > -4.3 else 1.75)))
            base = max((z[0] + z[1]) / 2, mid[0].z if mid and mid[0].z > 0 else 0)
            M = Matrix.Translation((x + (lo[0] + hi[0]) / 2, 0, base + LIFT)) @ Matrix.Rotation(-tilt, 4, "Y") @ Matrix.Translation((-(lo[0] + hi[0]) / 2, 0, 0))
            for u in np.linspace(lo[0], hi[0], 7):
                for w in np.linspace(.12, hi[2], 7):
                    for e, y in ((1, hi[1]), (-1, lo[1])):
                        q = hull.ray_cast(M @ Vector((u, 0, w)), Vector((0, e, 0)))
                        if q[0]:
                            side = min(side, abs(q[0].y) - abs(y))
                for v in np.linspace(lo[1], hi[1], 7):
                    p = M @ Vector((u, v, (hi[2] + .3) / 2))
                    q = hull.ray_cast(p, Vector((0, 0, 1)))
                    if q[0]:
                        top = min(top, q[0].z - (M @ Vector((u, v, hi[2]))).z)
        names = set()
        for place in [k for k in m.sockets if k.startswith("CargoLarge_" if big else "Cargo_0") and k.endswith("_OnRollers")]:
            M = m.socket_matrix(place) @ Matrix.Translation((0, 0, LIFT - .055))
            names |= {own[b] for _, b in BVHTree.FromPolygons([M @ p for p in pts], faces).overlap(hull)}
        names = sorted(names)
        ok = side > 0 and top > 0 and not names
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {n:34s} side gap {side * 100:5.0f} cm   above {top * 100:5.0f} cm   {'touches ' + ', '.join(names) if names else ''}")
    print("every load fits" if not bad else f"{bad} loads do not fit")
    return bad


if __name__ == "__main__":
    sys.exit(bool(main()))
