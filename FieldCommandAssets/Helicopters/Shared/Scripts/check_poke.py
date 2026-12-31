#!/usr/bin/env python3
"""Find interior parts that stick out through the outer skin:  python check_poke.py ch47

From every vertex of an interior part, rays go outwards in five directions. A vertex is outside when most of them never meet the hull."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from fc import paths

key = sys.argv[1]
SKIN = {"ch47": ("Hull*", "Glass*", "Nose*", "Pylon*", "Tail*"), "lb": ("Shell", "Shell_inner", "Glass*", "NoseFairing*")}
bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend(key)))
import fnmatch
obs = [o for o in bpy.data.objects if o.type == "MESH"]
ext = {"hull_fwd", "hull_mid", "hull_aft", "glass", "hull"}
if len(sys.argv) > 2:
    print({s: sorted(o["part"] for o in obs if o["set"] == s) for s in {o["set"] for o in obs}})
V, F = [], []
for o in obs:
    if o["set"] in ext and not o["module"]:
        b = len(V)
        V += [v.co.copy() for v in o.data.vertices]
        F += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
T = BVHTree.FromPolygons(V, F)
D = [Vector(d).normalized() for d in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1))]
for o in obs:
    if o["set"] in ext or o["set"] in ("fx", "rotor", "gear", "engine") or o["module"] and "Seat" in o["module"]:
        continue
    out = []
    me = o.data.vertices
    step = max(1, len(me) // 1500)
    for v in list(me)[::step]:
        c = v.co
        # outside: some direction pointing away from the centreline escapes, and so do its neighbours
        free = [T.ray_cast(c + d * .004, d, 6)[0] is None for d in D]
        if sum(free) >= 4 or (free[0] and c.y > 0 and (free[4] or free[6]) and sum(free) >= 3) or (free[1] and c.y < 0 and (free[5] or free[7]) and sum(free) >= 3):
            out.append(c)
    if out:
        a = np.array(out)
        print(f"{o['part']:28s} {o['set']:10s} {len(out):5d} of {len(me) // step}  {a.min(0).round(2)} {a.max(0).round(2)}")
